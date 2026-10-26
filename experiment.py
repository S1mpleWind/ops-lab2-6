import subprocess as sp, os, time, json, csv, math, re, urllib.request
from pathlib import Path
os.chdir(Path.home()/'lab2')
os.environ['PATH']=str(Path.home()/'.local/go/bin')+':'+os.environ['PATH']
os.environ['GEN_CPUS']='0'
root=Path('runs'); root.mkdir(exist_ok=True)
def sh(cmd):
 print(time.strftime('%FT%T'),cmd,flush=True)
 return sp.check_output(cmd,shell=True,text=True,executable='/bin/bash')
def fetch(url): return urllib.request.urlopen(url,timeout=10).read()
def save(p,data): Path(p).write_bytes(data)
svc=None
def start(*args,gogc='100',name='service'):
 global svc
 if svc:
  svc.terminate(); svc.wait(timeout=20)
 log=Path('data/enroll.log')
 if log.exists():
  dst=Path.home()/'backup/lab2-write-data'; dst.mkdir(parents=True,exist_ok=True)
  log.rename(dst/(str(time.time_ns())+'-enroll.log'))
 env=os.environ.copy(); env['GOGC']=gogc
 svc=sp.Popen(['taskset','-c','1','bin/enrolld',*args],env=env,stdout=open('data/'+name+'.log','w'),stderr=sp.STDOUT)
 time.sleep(3)
 save('data/current-config.json',fetch('http://127.0.0.1:8080/config'))
def rows(name,file='red'):
 return list(csv.DictReader(open(f'runs/{name}/{file}.csv')))
def num(r,k):
 try:return float(r[k])
 except:return 0.
def run(name,rates,url='/api/courses/1',body=None,step=None):
 args=['scripts/run.sh',name,'-url','http://127.0.0.1:8080'+url,'-rates',rates]
 if body:args+=['-body',body]
 if step:args+=['-step',step]
 print('START',name,rates,flush=True)
 with open('data/'+name+'-driver.log','w') as f:sp.run(args,stdout=f,stderr=sp.STDOUT,check=True)
 print('DONE',name,flush=True)
def rates(base,factors):return ','.join(str(int(base*x+.5)) for x in factors)
def predict(section,text):
 stamp=time.strftime('%FT%T%z')
 p=root/'predictions';p.mkdir(exist_ok=True)
 (p/(section+'.md')).write_text(stamp+'\n'+text+'\n')
 with open('LAB2.md','a') as f:f.write('\n\n### '+section+' 测量前预测（'+stamp+'）\n\n'+text+'\n')
def main():
 start()
 node=sp.Popen(['taskset','-c','0','tools/node_exporter','--web.listen-address=127.0.0.1:9100'],stdout=open('data/node_exporter.log','w'),stderr=sp.STDOUT)
 prom=sp.Popen(['taskset','-c','0','tools/prometheus','--config.file=deploy/prometheus.yml','--storage.tsdb.path=/dev/shm/lab2-prom','--web.listen-address=127.0.0.1:9090','--web.enable-admin-api'],stdout=open('data/prometheus.log','w'),stderr=sp.STDOUT)
 Path('data/monitor-pids.json').write_text(json.dumps({'node':node.pid,'prom':prom.pid}))
 time.sleep(12)
 save('runs/t0-baseline/targets.json',fetch('http://127.0.0.1:9090/api/v1/targets'))
 run('t1-light','0,50,100')
 t=rows('t1-light')[-1]; db=num(t,'db_query_mean_ms'); cpu=num(t,'cpu_ms_per_req'); pool=4000/db; C=1000/cpu
 r=rates(min(pool,C),[.2,.4,.6,.7,.8,.9,1,1.1,1.2])
 predict('4.1',f'依据 t1-light/red.csv 的100 rps阶段：连接占用 {db} ms，CPU {cpu} ms/请求；池上限4/(db/1000)={pool:.3f} rps，CPU上限={C:.3f} rps。预测连接池先饱和，约0.8倍池上限即 {pool*.8:.1f} rps 起 p99 超50ms（泊松到达导致排队）。R1 rates={r}。')
 run('r1-pool4',r)
 print('PPROF',flush=True)
 lg=sp.Popen(['taskset','-c','0','bin/loadgen','-url','http://127.0.0.1:8080/api/courses/1','-rates',rates(pool,[.8]),'-step','40s','-out','runs/r1-pool4/profile-steps.csv'],stdout=open('runs/r1-pool4/profile-loadgen.log','w'),stderr=sp.STDOUT)
 time.sleep(10)
 save('runs/r1-pool4/cpu.pprof',fetch_profile())
 Path('runs/r1-pool4/pprof-top.txt').write_text(sh('go tool pprof -top -nodecount=15 bin/enrolld runs/r1-pool4/cpu.pprof'))
 lg.wait()
 rr=rows('r1-pool4'); ss=rows('r1-pool4','steps')
 good=[i for i,s in enumerate(ss) if s['step']!='all' and num(s,'target_rps')<pool*.9]
 idx=good[-1]; chosen=rr[idx]; cpu2=num(chosen,'cpu_ms_per_req'); C2=1000/cpu2; P2=math.ceil(2*C2*db/1000)
 r2=rates(C2,[.3,.6,.8,.9,1,1.1,1.25,1.5])
 predict('4.4',f'选取 R1 第{chosen["step"]}阶段（低于0.9倍池上限），CPU={cpu2}ms/请求，C=1000/{cpu2}={C2:.3f}rps；P2=ceil(2*C*{db}/1000)={P2}。预测CPU先饱和；R2 rates={r2}。')
 start('-pool',str(P2),name='r2-service')
 run('r2-pool'+str(P2),r2)
 Path('data/calculations.json').write_text(json.dumps({'db':db,'cpu':cpu,'pool':pool,'C':C,'C2':C2,'P2':P2,'r2':'r2-pool'+str(P2)},indent=2))
 # A second stronger run is required only if the measured CPU did not saturate.
 r2rows=rows('r2-pool'+str(P2)); last=max(num(x,'cpu_cores') for x in r2rows)
 if last<.92:
  predict('R2-retry',f'第一次R2最高 cpu_cores={last}，未证实CPU饱和；保留该次数据，额外以原C的1.5、2、2.5倍复测。')
  run('r2-cpu-confirm',rates(C2,[1.5,2,2.5]))
 fs=[float(x) for x in re.findall(r'mean ([\d.]+)',Path('runs/t0-baseline/fsync-three.txt').read_text())]; mean=sum(fs)/len(fs); W=1000/mean
 pprof=Path('runs/r1-pool4/pprof-top.txt').read_text(); match=re.search(r'([\d.]+)ms\s+([\d.]+)%.*main.spin',pprof)
 spin=float(match[2])/100 if match else .7
 other=cpu2*(1-spin)
 w1=rates(W,[.2,.4,.6,.8,.9,1,1.1,1.2])
 predict('5.1',f'三次fsync均值为{mean:.6f}ms，串行TPS预测1000/{mean:.6f}={W:.3f}；pprof spin占比={spin*100}%；用R1非spin开销{other:.6f}ms估计写CPU，达到上限需要{W*other/1000:.3f}核，预测磁盘持久化串行路径先饱和。W1 rates={w1}。')
 os.environ['SLO']='0.02'; body='{"student":"s{{seq}}","course":"c1"}'
 start('-sync','each',name='w1-service');run('w1-each',w1,'/api/enroll',body)
 predict('5.3',f'在预测W1上限{W:.3f}rps下，组提交预计吞吐接近到达率，batch约1.5–2，p99约10–20ms；到达密集时合并fsync，但低负载不主动等待凑批、收益有限。W2 rates={rates(W,[.4,.8,1,1.5,2,3,4])}。')
 start('-sync','group',name='w2-service');run('w2-group',rates(W,[.4,.8,1,1.5,2,3,4]),'/api/enroll',body)
 start('-sync','interval',name='w3-service');run('w3-interval',rates(W,[.4,1.5,4]),'/api/enroll',body)
 os.environ.pop('SLO',None)
 predict('O1','相同100rps、每请求分配4MB，GOGC=400预计降低GC次数及GC CPU，但提高RSS；p99可能改善，也可能受CPU与GC节奏影响。各运行2个30秒阶段。')
 for gc in ['100','400']:
  start(gogc=gc,name='o1-gc'+gc);run('o1-gc'+gc,'100,100','/api/report?mb=4')
 svc.terminate();svc.wait(timeout=20)
 print('MANDATORY_AND_O1_DONE',flush=True)
def fetch_profile():
 return urllib.request.urlopen('http://127.0.0.1:8080/debug/pprof/profile?seconds=20',timeout=40).read()
if __name__=='__main__':main()
