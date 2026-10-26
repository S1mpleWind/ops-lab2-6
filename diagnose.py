import json,csv,urllib.request,urllib.parse
from pathlib import Path
import os
os.chdir(Path.home()/'lab2');Path('analysis').mkdir(exist_ok=True)
steps=list(csv.DictReader(open('runs/r2-pool46/steps.csv')))
out=[]
for s in steps:
 if s['step'] not in ['5','6','7']:continue
 for q in ['count_over_time(process_cpu_seconds_total{job="enrolld"}[25s])','sum_over_time(up{job="enrolld"}[25s])','count_over_time(up{job="enrolld"}[25s])','max_over_time(scrape_duration_seconds{job="enrolld"}[25s])']:
  url='http://127.0.0.1:9090/api/v1/query?'+urllib.parse.urlencode({'query':q,'time':s['end_unix']})
  out.append({'step':s['step'],'query':q,'time':s['end_unix'],'response':json.loads(urllib.request.urlopen(url).read())})
Path('analysis/r2-scrape-diagnostics.json').write_text(json.dumps(out,indent=2))
for x in out:print(x['step'],x['query'],x['response']['data']['result'])
