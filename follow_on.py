from pathlib import Path
import os,time,subprocess as sp
os.chdir(Path.home()/'lab2')
while True:
 s=Path('data/experiment-driver.log').read_text()
 if 'Traceback' in s:raise RuntimeError('Main experiment failed; inspect experiment-driver.log')
 if 'MANDATORY_AND_O1_DONE' in s:break
 time.sleep(10)
lock=Path('data/o3-start-lock');lock.mkdir()
sp.run(['python3','-u','run_o3.py'],check=True)
sp.run(['tools/prometheus-3.13.4.linux-amd64/promtool','check','config','deploy/prometheus.yml'],check=True)
sp.run(['python3','report.py'],check=True)
print('REPORT_DONE',flush=True)
