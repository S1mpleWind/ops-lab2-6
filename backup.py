from pathlib import Path
import os,subprocess as sp,urllib.request,json,datetime,hashlib,signal,time
base=Path.home()/'lab2';os.chdir(base)
assert 'REPORT_DONE' in Path('data/follow-on.log').read_text()
sp.run(['python3','verify.py'],check=True)
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
dst=Path.home()/'backup'/('lab2-'+stamp);dst.mkdir()
for src,name in [('data/experiment-driver.log','experiment-driver.log'),('data/follow-on.log','follow-on.log')]:
 (Path('analysis')/name).write_bytes(Path(src).read_bytes())
Path('analysis/tool-archives.sha256').write_bytes(Path('tool-archives.sha256').read_bytes())
req=urllib.request.Request('http://127.0.0.1:9090/api/v1/admin/tsdb/snapshot',method='POST')
snapshot=json.loads(urllib.request.urlopen(req,timeout=30).read());assert snapshot['status']=='success'
Path('analysis/prometheus-snapshot.json').write_text(json.dumps(snapshot,indent=2))
snap=Path('/dev/shm/lab2-prom/snapshots')/snapshot['data']['name']
sp.run(['tar','-czf',str(dst/'prometheus-snapshot.tar.gz'),'-C',str(snap),'.'],check=True)
# Stop only monitoring processes launched by this session, after all queries and snapshot finish.
pids=json.loads(Path('data/monitor-pids.json').read_text())
for name,pid in pids.items():
 comm=Path(f'/proc/{pid}/comm')
 if comm.exists() and comm.read_text().strip() in ['prometheus','node_exporter']:os.kill(pid,signal.SIGTERM)
time.sleep(3)
sp.run(['tar','-czf',str(dst/'lab2-full.tar.gz'),'-C',str(base),'.'],check=True)
write=Path.home()/'backup/lab2-write-data'
if write.exists():sp.run(['tar','-czf',str(dst/'write-data.tar.gz'),'-C',str(write),'.'],check=True)
manifest=[]
for p in sorted(dst.glob('*.tar.gz')):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 manifest.append(h.hexdigest()+'  '+p.name)
(dst/'SHA256SUMS').write_text('\n'.join(manifest)+'\n')
Path('data/last-backup-path.txt').write_text(str(dst)+'\n')
print(dst,flush=True)
