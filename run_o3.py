import experiment as e
import subprocess as sp,time,json,urllib.parse
from pathlib import Path
e.predict('O3','读路径SLO=99%请求成功且≤50ms；错误预算1%。以连接池上限1.4倍过载，预期1m与5m燃烧率均超过14.4并持续30s而触发；预算约50小时耗尽。创建原生Prometheus三行九格console并保存各格API响应。')
sp.run(['python3','setup_o3.py'],check=True)
pid=json.loads(Path('data/monitor-pids.json').read_text())['prom']
sp.run(['kill','-HUP',str(pid)],check=True);time.sleep(3)
e.start(name='o3-service')
calc=json.loads(Path('data/calculations.json').read_text()); rate=int(calc['pool']*1.4)
name='o3-burn-overload'
driver=sp.Popen(['scripts/run.sh',name,'-url','http://127.0.0.1:8080/api/courses/1','-rates',','.join([str(rate)]*4)],stdout=open('data/'+name+'-driver.log','w'),stderr=sp.STDOUT)
time.sleep(2)
out=Path('runs')/name
while driver.poll() is None:
 data=e.fetch('http://127.0.0.1:9090/api/v1/alerts'); stamp=time.strftime('%Y%m%dT%H%M%S')
 (out/('alerts-'+stamp+'.json')).write_bytes(data)
 if b'"state":"firing"' in data:(out/'alerts-firing.json').write_bytes(data)
 time.sleep(5)
if driver.returncode:raise RuntimeError('O3 load failed')
e.save(out/'rules-api.json',e.fetch('http://127.0.0.1:9090/api/v1/rules'))
e.save(out/'console-rendered.html',e.fetch('http://127.0.0.1:9090/consoles/enrolld.html'))
panels=json.loads(Path('deploy/dashboard-panels.json').read_text())
for i,(title,qs,note) in enumerate(panels,1):
 for j,q in enumerate(qs,1):
  url='http://127.0.0.1:9090/api/v1/query?'+urllib.parse.urlencode({'query':q})
  e.save(out/f'panel-{i}-query-{j}.json',e.fetch(url))
e.svc.terminate();e.svc.wait(timeout=20)
print('O3_DONE firing=',(out/'alerts-firing.json').exists(),flush=True)
