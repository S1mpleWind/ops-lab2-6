import csv,datetime,json,re,statistics
from pathlib import Path
root=Path(__file__).resolve().parent
steps=list(csv.DictReader((root/'client/steps.csv').open(encoding='utf-8')))
samples=[json.loads(s) for s in (root/'process-samples.jsonl').read_text().splitlines()]
tz=datetime.timezone(datetime.timedelta(hours=8))
network=[]
for line in (root/'sar-dev.log').read_text().splitlines():
 parts=line.split()
 if len(parts)>6 and parts[1]=='eth0' and re.match(r'^\d\d:\d\d:\d\d$',parts[0]):
  hh,mm,ss=map(int,parts[0].split(':'))
  timestamp=datetime.datetime(2026,11,2,hh,mm,ss,tzinfo=tz).timestamp()
  network.append((timestamp,float(parts[5])))
results=[]
for row in steps:
 if row['step']=='all':continue
 start=int(row['start_unix']);end=int(row['end_unix'])
 tx=[v for t,v in network if start+5<=t<end]
 cpu=[x for x in samples if start+5<=x['unix']<end]
 cpucore=None
 if len(cpu)>1:cpucore=((cpu[-1]['utime']+cpu[-1]['stime'])-(cpu[0]['utime']+cpu[0]['stime']))/cpu[0]['clock_ticks']/(cpu[-1]['unix']-cpu[0]['unix'])
 sent=int(row['sent']);dropped=int(row['dropped']);timeouts=int(row['timeout'])
 results.append({'step':row['step'],'target_rps':int(row['target_rps']),'ok_rps':float(row['ok_rps']),'p99_ms':float(row['p99_ms']) if row['p99_ms'] else None,'error_rate':float(row['error_rate']),'dropped':dropped,'timeout':timeouts,'offered_failure_fraction':(timeouts+dropped)/(sent+dropped),'gen_cpu_pct':int(row['gen_cpu_pct']),'tx_kib_s_avg':statistics.mean(tx) if tx else None,'tx_kib_s_max':max(tx) if tx else None,'tx_mbit_s_avg':statistics.mean(tx)*8192/1e6 if tx else None,'tx_samples':len(tx),'svc_cpu_cores':cpucore,'warn':row['warn']})
tcp=(root/'ss-tin.log').read_text(errors='replace')
chunks=re.split(r'\nTIME ',tcp)
for row,step in zip(results,[s for s in steps if s['step']!='all']):
 start=int(step['start_unix']);end=int(step['end_unix']);retrans=[];sockets=0
 for block in chunks:
  try:t=datetime.datetime.fromisoformat(block.splitlines()[0]).timestamp()
  except (ValueError,IndexError):continue
  if not start+5<=t<end:continue
  lines=block.splitlines()
  for i,line in enumerate(lines[:-1]):
   if re.search(r'192\.168\.0\.35:8080\s+192\.168\.0\.7:',line):
    sockets+=1;m=re.search(r'\bretrans:(\d+)/(\d+)',lines[i+1])
    if m:retrans.append((int(m.group(1)),int(m.group(2))))
 row['ss_socket_observations']=sockets;row['ss_retrans_observations']=len(retrans);row['ss_max_cumulative_retrans']=max((v[1] for v in retrans),default=0);row['ss_active_retrans_samples']=sum(v[0]>0 for v in retrans)
(root/'analysis-confirm.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(results,ensure_ascii=False,indent=2))
