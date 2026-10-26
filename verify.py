import os,csv,json,re,hashlib,math
from pathlib import Path
os.chdir(Path.home()/'lab2')
required=['t1-light','r1-pool4','w1-each','w2-group','w3-interval','o1-gc100','o1-gc400','o3-burn-overload']
required+=[json.loads(Path('data/calculations.json').read_text())['r2']]
files=['meta.txt','steps.csv','red.csv','use.csv','vmstat.log','mpstat.log','iostat.log','pidstat.log','metrics-start.txt','metrics-end.txt','loadgen.log']
result=[]
for n in required:
 d=Path('runs')/n
 for f in files:assert (d/f).stat().st_size>0,(n,f)
 st=list(csv.DictReader((d/'steps.csv').open()));rr=list(csv.DictReader((d/'red.csv').open()));uu=list(csv.DictReader((d/'use.csv').open()))
 assert st[-1]['step']=='all',n
 assert [s['step'] for s in st[:-1]]==[r['step'] for r in rr]==[u['step'] for u in uu],n
 for s in st:
  sent=int(s['sent']);ok=int(s['ok']);errors=sum(int(s[k]) for k in ['http_err','timeout','net_err'])
  assert ok+errors==sent,(n,s)
  if sent:assert abs(float(s['error_rate'])-errors/sent)<.00011,(n,s)
 result.append({'name':n,'stages':len(rr),'warnings':[{'step':s['step'],'warn':s['warn']} for s in st if s['warn']]})
assert Path('runs/r1-pool4/cpu.pprof').stat().st_size>0
assert 'main.spin' in Path('runs/r1-pool4/pprof-top.txt').read_text()
alert=json.loads(Path('runs/o3-burn-overload/alerts-firing.json').read_text())
assert any(a['state']=='firing' and a['labels']['alertname']=='EnrolldReadSLOBurnRateHigh' for a in alert['data']['alerts'])
for p in Path('runs/o3-burn-overload').glob('panel-*.json'):
 assert json.loads(p.read_text())['status']=='success',str(p)
report=Path('LAB2.md').read_text();assert '<填写>' not in report
# Scan submission artifacts for secrets and public IP values. Loopback/version strings are allowed.
bad=[]
for p in [Path('LAB2.md'),*Path('runs').rglob('*.txt'),*Path('runs').rglob('*.log'),*Path('runs').rglob('*.json')]:
 s=p.read_text(errors='replace')
 if re.search(r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]+',s):bad.append(str(p))
 for ip in re.findall(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])',s):
  parts=list(map(int,ip.split('.')))
  if max(parts)>255:continue
  if parts[0]==127 or ip=='0.0.0.0':continue
  # Go version/OS package version numbers aren't IP addresses; report candidates for review.
  bad.append(str(p)+': possible IP '+ip)
Path('analysis/validation.json').write_text(json.dumps({'runs':result,'sensitive_scan_candidates':bad},ensure_ascii=False,indent=2))
assert not bad,bad
manifest=[]
for p in sorted(Path('runs').rglob('*')):
 if p.is_file():manifest.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.as_posix())
Path('analysis/runs.sha256').write_text('\n'.join(manifest)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2));print('VALIDATION_OK',len(manifest),'run files')
