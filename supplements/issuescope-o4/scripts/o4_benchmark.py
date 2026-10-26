"""Isolated open-loop measurement of IssueScope's real issue classification API."""
from pathlib import Path
import csv,datetime,hashlib,json,math,os,re,signal,socket,subprocess as sp,sys,time,urllib.request,urllib.parse

ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT=ROOT/'docs/lab2/runs'/('o4-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
OUT.mkdir(parents=True)
TOOLS=ROOT/'tools/lab2'
PY=ROOT/'backend/.venv/bin/python'
CPUS=sorted(os.sched_getaffinity(0));SVC=CPUS[4] if len(CPUS)>4 else CPUS[-1];GEN=CPUS[0]
def available_port(start):
 for port in range(start,start+100):
  try:
   with socket.socket() as sock:sock.bind(('127.0.0.1',port))
  except OSError:continue
  return port
 raise RuntimeError('No free loopback port in requested range')
PORT=available_port(18080);PROMPORT=available_port(19091)
BASE=f'http://127.0.0.1:{PORT}';PROM=f'http://127.0.0.1:{PROMPORT}'
URL=BASE+'/api/issues/analyze'
def fetch(url,timeout=5):return urllib.request.urlopen(url,timeout=timeout).read()
def snapshot(p):p.write_bytes(fetch(BASE+'/metrics'))
def query(q,t):
 return json.loads(fetch(PROM+'/api/v1/query?'+urllib.parse.urlencode({'query':q,'time':t})))
def value(q,t):
 result=query(q,t)
 return float(result['data']['result'][0]['value'][1]) if result['data']['result'] else None
def shell(args):return sp.check_output(args,text=True)
env=os.environ.copy()
# Override .env without reading or copying credentials; avoid DB/LLM/GitHub calls.
env.update(DATABASE_URL='',LLM_API_KEY='',GITHUB_TOKEN='',EMBEDDING_API_KEY='',LOCAL_EMBEDDING_ENABLED='false',PYTHONHASHSEED='0')
body={'title':'Bug: application crash when opening a repository','body':('Reproduction context: zyxwvutsrqponmlkjihgfedcba.\n'*1400),'labels':['bug']}
BODY=json.dumps(body);(OUT/'payload.json').write_text(BODY)
meta={'started':datetime.datetime.now().astimezone().isoformat(),'endpoint':'POST /api/issues/analyze','body_bytes':len(BODY.encode()),'workers':1,'service_cpu':SVC,'generator_cpu':GEN,'git_commit':shell(['git','rev-parse','HEAD']).strip(),'git_status':shell(['git','status','--short']),'python':shell([str(PY),'--version']).strip(),'kernel':shell(['uname','-sr']),'environment':'WSL; in-memory repository store; no external integrations; single uvicorn worker','service_command':['taskset','-c',str(SVC),str(PY),'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(PORT),'--workers','1','--no-access-log']}
(OUT/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
(OUT/'host.txt').write_text(shell(['lscpu'])+'\n'+shell(['lscpu','-e'])+'\n'+shell(['free','-m']))
(OUT/'source.diff').write_text(shell(['git','diff','--','backend/app/main.py']))
for path in ['backend/app/core/metrics.py','backend/app/main.py']:
 (OUT/(Path(path).name+'.sha256')).write_text(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()+'  '+path+'\n')
config=OUT/'prometheus.yml';config.write_text('global:\n  scrape_interval: 1s\n  scrape_timeout: 1s\nscrape_configs:\n  - job_name: issuescope\n    static_configs:\n      - targets: ["127.0.0.1:'+str(PORT)+'"]\n')
service=prom=load=None
try:
 service=sp.Popen(meta['service_command'],cwd=ROOT/'backend',env=env,stdout=(OUT/'service.log').open('w'),stderr=sp.STDOUT)
 for _ in range(100):
  try:fetch(BASE+'/api/health');break
  except Exception:time.sleep(.1)
 else:raise RuntimeError('Service did not start; inspect service.log')
 prom=sp.Popen(['taskset','-c',str(GEN),str(TOOLS/'prometheus'),'--config.file='+str(config),'--storage.tsdb.path=/dev/shm/'+OUT.name,'--web.listen-address=127.0.0.1:'+str(PROMPORT),'--web.enable-admin-api'],stdout=(OUT/'prometheus.log').open('w'),stderr=sp.STDOUT)
 time.sleep(4)
 # All test input is synthetic, deterministic, and stays in this local service.
 request=urllib.request.Request(URL,data=BODY.encode(),headers={'Content-Type':'application/json'})
 (OUT/'sample-response.json').write_bytes(urllib.request.urlopen(request).read())
 def run(name,rates):
  d=OUT/name;d.mkdir();snapshot(d/'metrics-start.txt')
  args=['taskset','-c',str(GEN),str(TOOLS/'loadgen'),'-url',URL,'-body',BODY,'-rates',rates,'-step','30s','-out',str(d/'steps.csv')]
  (d/'command.json').write_text(json.dumps({'args':args,'body_file':'../payload.json'},ensure_ascii=False,indent=2))
  print('START',name,rates,flush=True)
  process=sp.Popen(args,stdout=(d/'loadgen.log').open('w'),stderr=sp.STDOUT)
  samples=[]
  while process.poll() is None:
   try:
    stat=Path(f'/proc/{service.pid}/stat').read_text().rsplit(')',1)[1].split()
    samples.append({'unix':time.time(),'user_ticks':int(stat[11]),'system_ticks':int(stat[12]),'cpu':int(stat[36]),'rss_pages':int(stat[21])})
   except FileNotFoundError:break
   time.sleep(1)
  assert process.wait()==0
  (d/'process-samples.json').write_text(json.dumps({'clock_ticks_per_second':os.sysconf('SC_CLK_TCK'),'samples':samples},indent=2))
  snapshot(d/'metrics-end.txt');time.sleep(1)
  steps=list(csv.DictReader((d/'steps.csv').open()));reds=[]
  for step in steps:
   if step['step']=='all':continue
   end=step['end_unix'];window=str(int(end)-int(step['start_unix'])-5)+'s'
   route='route="/api/issues/analyze"'
   total=f'sum(rate(http_requests_total{{{route}}}[{window}]))'
   queries={'server_rps':total,'server_error_rate':f'(sum(rate(http_requests_total{{{route},code=~"5.."}}[{window}])) or vector(0)) / '+total,'server_p99_ms':f'1000 * histogram_quantile(0.99,sum by (le)(rate(http_request_duration_seconds_bucket{{{route}}}[{window}])))','cpu_cores':f'rate(process_cpu_seconds_total[{window}])','cpu_ms_per_req':f'1000 * sum(rate(process_cpu_seconds_total[{window}])) / '+total,'scrapes_ok':f'sum_over_time(up{{job="issuescope"}}[{window}])'}
   responses={k:query(q,end) for k,q in queries.items()};(d/('queries-step-'+step['step']+'.json')).write_text(json.dumps({'time':end,'queries':queries,'responses':responses},indent=2))
   row={'step':step['step'],'target_rps':step['target_rps']}
   for k,res in responses.items():
    result=res['data']['result'];row[k]=float(result[0]['value'][1]) if result else None
   reds.append(row)
  with (d/'red.csv').open('w') as f:
   writer=csv.DictWriter(f,fieldnames=list(reds[0]));writer.writeheader();writer.writerows(reds)
  print('DONE',name,reds,flush=True)
  return steps,reds
 low,red=run('baseline','100')
 cost=red[-1]['cpu_ms_per_req'];assert cost and cost>0
 predicted=1000/cost
 rates=','.join(str(round(predicted*x)) for x in [.3,.6,.8,1,1.2,1.5])
 prediction={'time':datetime.datetime.now().astimezone().isoformat(),'baseline_cpu_ms_per_req':cost,'capacity_cpu_cores':1,'predicted_rps':predicted,'rates':rates,'hypothesis':'One pinned uvicorn worker reaches CPU capacity, then throughput flattens and client latency/timeouts rise; no network/disk/LLM capacity claim.'}
 (OUT/'prediction-before-sweep.json').write_text(json.dumps(prediction,indent=2))
 sweep,red=run('sweep',rates)
 if max(r['cpu_cores'] or 0 for r in red)<.9:
  last=next(r for r in reversed(red) if r['cpu_ms_per_req'])
  adjusted=1000/last['cpu_ms_per_req'];newrates=','.join(str(round(adjusted*x)) for x in [1,1.3,1.6])
  (OUT/'prediction-before-confirm.json').write_text(json.dumps({'time':time.time(),'cpu_cost':last['cpu_ms_per_req'],'adjusted_rps':adjusted,'rates':newrates},indent=2))
  run('confirm',newrates)
 (OUT/'targets.json').write_bytes(fetch(PROM+'/api/v1/targets'))
 snapshot(OUT/'metrics-final.txt')
 request=urllib.request.Request(PROM+'/api/v1/admin/tsdb/snapshot',method='POST')
 snap=json.loads(urllib.request.urlopen(request).read());(OUT/'snapshot.json').write_text(json.dumps(snap,indent=2))
 import tarfile
 with tarfile.open(OUT/'prometheus-snapshot.tar.gz','w:gz') as tar:tar.add('/dev/shm/'+OUT.name+'/snapshots/'+snap['data']['name'],arcname='.')
 print('BENCHMARK_DONE',OUT,flush=True)
finally:
 for proc in [prom,service]:
  if proc and proc.poll() is None:
   proc.terminate()
   try:proc.wait(timeout=10)
   except sp.TimeoutExpired:proc.kill();proc.wait()
