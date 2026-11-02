from pathlib import Path
import datetime,json,os,subprocess as sp,time,urllib.request
root=Path.home()/'lab2';os.chdir(root)
out=root/'runs/o2-vpc-confirm-20261102';out.mkdir(parents=True,exist_ok=False)
prediction='''# O2 测量前预测

每个成功响应体 256 KiB = 2,097,152 bit，不含HTTP、TCP/IP和重传。
600、800、1000、1200 请求/秒对应响应体带宽需求约 1258.29、1677.72、2097.15、2516.58 Mbit/s；实际线速更高。
假设一方的内网带宽配额最先达到上限，则达到瓶颈后发送速率和成功吞吐趋于平台，同时在途请求、客户端p99或错误率上升；如果CPU或压测机先达到上限，不能把该平台直接断言为网络上限。
实际ECS内网规格上限目前未知，sysfs网络速度显示-1；通过sar的eth0 txkB/s、客户端吞吐、CPU与ss重传联合判断。两台各2 vCPU、约4GiB内存，同一VPC的192.168.0.35与192.168.0.7；仅绑定服务端内网地址。最终结论写明样本条件与不足。
'''
(out/'prediction-before.txt').write_text('Recorded '+datetime.datetime.now().astimezone().isoformat()+'\n'+prediction)
(out/'host.txt').write_text(sp.check_output(['lscpu'],text=True)+sp.check_output(['free','-m'],text=True)+sp.check_output(['ip','-br','addr'],text=True)+sp.check_output(['ip','route','get','192.168.0.7'],text=True))
(out/'git-head.txt').write_text(sp.check_output(['git','rev-parse','HEAD'],text=True))
log=(out/'service.log').open('w')
svc=sp.Popen(['bin/enrolld','-addr','192.168.0.35:8080'],stdout=log,stderr=sp.STDOUT)
sar=sp.Popen(['sar','-n','DEV','1'],stdout=(out/'sar-dev.log').open('w'),stderr=sp.STDOUT,env={**os.environ,'LC_ALL':'C','S_TIME_FORMAT':'ISO'})
try:
 time.sleep(3)
 (out/'config.json').write_bytes(urllib.request.urlopen('http://192.168.0.35:8080/config',timeout=5).read())
 (out/'READY').write_text(datetime.datetime.now().astimezone().isoformat())
 with (out/'ss-tin.log').open('w') as sockets,(out/'process-samples.jsonl').open('w') as samples:
  deadline=time.monotonic()+600
  while not (out/'STOP').exists() and time.monotonic()<deadline:
   sockets.write('\nTIME '+datetime.datetime.now().astimezone().isoformat()+'\n')
   sockets.write(sp.run(['ss','-tin','dst','192.168.0.7'],capture_output=True,text=True).stdout);sockets.flush()
   try:
    fields=Path(f'/proc/{svc.pid}/stat').read_text().rsplit(')',1)[1].split()
    samples.write(json.dumps({'unix':time.time(),'utime':int(fields[11]),'stime':int(fields[12]),'clock_ticks':os.sysconf('SC_CLK_TCK')})+'\n');samples.flush()
   except FileNotFoundError:break
   time.sleep(1)
finally:
 for p in (sar,svc):
  p.terminate()
  try:p.wait(timeout=10)
  except sp.TimeoutExpired:p.kill();p.wait()
 log.close()
 (out/'service-stopped.txt').write_text(datetime.datetime.now().astimezone().isoformat())
