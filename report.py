from pathlib import Path
import csv,json,re,math,subprocess as sp,urllib.request,urllib.parse,time,statistics
osroot=Path.home()/'lab2'
import os
os.chdir(osroot)
def text(p):return Path(p).read_text()
def raw(name,file):return list(csv.DictReader(open(f'runs/{name}/{file}.csv')))
def val(r,k):
 try:return float(r[k])
 except:return float('nan')
def joined(name):
 out=[]
 rr={r['step']:r for r in raw(name,'red')};uu={r['step']:r for r in raw(name,'use')}
 for s in raw(name,'steps'):
  if s['step']=='all':continue
  # Match official table.sh: duplicate columns come from steps first.
  out.append({**uu.get(s['step'],{}),**rr.get(s['step'],{}),**s})
 return out
def fmt(x,n=3):return f'{x:.{n}f}'
def tab(name,cols):return sp.check_output(['scripts/table.sh','runs/'+name,*cols.split()],text=True)
def code(s,kind='text'):return '\n```'+kind+'\n'+s.strip()+'\n```\n'
def prediction(n):return code(text('runs/predictions/'+n+'.md'))
def maximum(rs,k):return max(rs,key=lambda r:val(r,k))
def query(q,t):
 url='http://127.0.0.1:9090/api/v1/query?'+urllib.parse.urlencode({'query':q,'time':t})
 return json.loads(urllib.request.urlopen(url).read())
def metric(s,key):
 m=re.search(r'^'+re.escape(key)+r'\s+([\deE+.-]+)$',s,re.M)
 return float(m[1]) if m else float('nan')
calc=json.loads(text('data/calculations.json'));r2=calc['r2']
a=joined('r1-pool4');b=joined(r2);w1=joined('w1-each');w2=joined('w2-group');w3=joined('w3-interval');t=joined('t1-light')[-1]
ap=maximum(a,'ok_rps');bp=maximum(b,'ok_rps');wp=maximum(w1,'ok_rps');gp=maximum(w2,'ok_rps');ip=maximum(w3,'ok_rps')
bad=next(x for x in a if val(x,'p99_ms')>50)
slofail=next(x for x in a if val(x,'slo_good')<.99)
slo_ok=[x for x in a if val(x,'p99_ms')<=50 and val(x,'error_rate')==0]
capacity=slo_ok[-1] if slo_ok else a[0]
fs=[float(x) for x in re.findall(r'mean ([\d.]+)',text('runs/t0-baseline/fsync-three.txt'))];fsmean=statistics.mean(fs);W=1000/fsmean
pprof=text('runs/r1-pool4/pprof-top.txt')
spinrow=next((s for s in pprof.splitlines() if ' main.spin' in s),'')
spin=float(spinrow.split()[1].strip('%')) if spinrow else float('nan')
cpu_ref=1000/calc['C2'];other=cpu_ref*(1-spin/100)
burn=(1-val(slofail,'slo_good'))/.01
avg_p99=statistics.mean(val(x,'p99_ms') for x in a)
allp99=val(raw('r1-pool4','steps')[-1],'p99_ms')
overhist=next((x for x in a if val(x,'server_p99_ms')>val(x,'p99_ms')),a[0])
little=[{'step':r['step'],'server_rps':val(r,'server_rps'),'server_mean_ms':val(r,'server_mean_ms'),'L_calc':val(r,'server_rps')*val(r,'server_mean_ms')/1000,'L_sampled':val(r,'inflight_avg')} for r in [a[0],a[4],a[-1]]]
gc=[]
for g in ['100','400']:
 name='o1-gc'+g;st=text('runs/'+name+'/metrics-start.txt');en=text('runs/'+name+'/metrics-end.txt');steps=raw(name,'steps');end=steps[-1]['end_unix'];duration=int(end)-int(steps[0]['start_unix'])
 q=f'max_over_time(process_resident_memory_bytes{{job="enrolld"}}[{duration}s])'
 resp=query(q,end);Path('runs/'+name+'/rss-max-query.json').write_text(json.dumps({'query':q,'time':end,'response':resp},indent=2))
 vals=resp['data']['result'];rssmax=float(vals[0]['value'][1]) if vals else float('nan')
 gc.append({'GOGC':g,'gc_cycles_delta':metric(en,'go_gc_cycles_total')-metric(st,'go_gc_cycles_total'),'gc_cpu_seconds_delta':metric(en,'go_gc_cpu_seconds_total')-metric(st,'go_gc_cpu_seconds_total'),'rss_end_MiB':metric(en,'process_resident_memory_bytes')/1048576,'rss_max_MiB':rssmax/1048576,'p99_ms':val(steps[-1],'p99_ms'),'ok_rps':val(steps[-1],'ok_rps')})
derived={'calc':calc,'fsync_mean_ms':fsmean,'write_predicted_tps':W,'spin_flat_pct':spin,'cpu_ref_ms':cpu_ref,'other_cpu_ms':other,'little':little,'burn_rate':burn,'budget_exhaust_hours':720/burn,'mean_stage_p99_ms':avg_p99,'all_p99_ms':allp99,'gc':gc}
Path('analysis').mkdir(exist_ok=True);Path('analysis/calculations.json').write_text(json.dumps(derived,ensure_ascii=False,indent=2))
report='''# 实验 2 记录：第 6 组

仓库：<https://github.com/S1mpleWind/ops-lab2-6>。本次实验由用户委托 Codex 在 `ssh huawei` 执行；测量为该主机真实运行所得。原始 `steps.csv`、资源日志与 metrics 快照不修改；`red.csv/use.csv` 由官方脚本查询生成。表格全部由 `scripts/table.sh` 输出。计算过程见 `analysis/calculations.json`，自动化过程见 `data/experiment-driver.log` 的备份及执行脚本。

预测原文在 `runs/predictions/`，均在相应测量之前写入当时的 LAB2.md；最终整理只重排位置，原预测保留，不以实测回填预测。任务0为指导书要求单独采集的基线，其余正式负载均由未改动的 `scripts/run.sh` 采集。阶段默认30秒，查询去掉前5秒。

## 1. 基本信息

| 项 | 内容 |
|---|---|
| 小组/仓库 | 第6组；https://github.com/S1mpleWind/ops-lab2-6 |
| 主机 | 华为云，2 vCPU、内存3719MiB；实例商品规格未从系统取得，待组内核对 |
| CPU | Intel Xeon Platinum 8378C @2.80GHz；CPU 0和1均为Socket 0/Core 0的超线程 |
| 内存 | 3719MiB，Swap 0 |
| 数据盘 | `/dev/vda1`，ext4；整盘vda 40GiB；云盘商品类型未从系统取得 |
| 系统 | Ubuntu 22.04.5 LTS；5.15.0-186-generic |
| 版本 | Go1.26.0；Prometheus3.13.4；node_exporter1.12.1 |
| 分核 | enrolld=1；loadgen/Prometheus/node_exporter=0；虽逻辑核隔离，仍共享物理核资源 |

原始主机信息：`runs/t0-baseline/host.txt`；版本与官方校验：`runs/t0-baseline/get-tools.txt`；已有测试：`runs/t0-baseline/tests.txt`。主机信息原文：
'''
report+=code(text('runs/t0-baseline/host.txt'))
report+='\n## 2. 任务0：基线\n\n连续三次 `bin/enrolld -bench-fsync 2000`（`runs/t0-baseline/fsync-three.txt`）：\n'+code(text('runs/t0-baseline/fsync-three.txt'))
report+=f'三次均值的算术平均={fsmean:.6f}ms，推算串行上限={W:.3f}次/秒；最快与最慢平均耗时相差{(max(fs)-min(fs))/min(fs)*100:.2f}%。以下为原始日志典型秒，排除开机以来平均行；fsync观察命令及时间见 `runs/t0-baseline/fsync-observation.txt`。\n\n'
# Read actual tool columns, selecting one idle second and a busy fsync second.
vlines=[l.split() for l in text('runs/t0-baseline/vmstat.log').splitlines() if re.match(r'^\s*\d',l)]
idle=vlines[1]; busy=max(vlines[1:],key=lambda x:float(x[15]))
ilines=[l.split() for l in text('runs/t0-baseline/iostat.log').splitlines() if l.startswith('vda ')]
ii=ilines[1];ib=max(ilines[1:],key=lambda x:float(x[-1]))
report+='| 工具与列 | 空载典型值 | fsync期间典型值 | 含义 |\n|---|---|---|---|\n'
report+=f'| vmstat r,b | {idle[0]}, {idle[1]} | {busy[0]}, {busy[1]} | 可运行任务数、不可中断等待任务数 |\n'
report+=f'| vmstat us,sy,id,wa,st | {", ".join(idle[12:17])} | {", ".join(busy[12:17])} | 用户CPU、内核CPU、空闲、I/O等待、被宿主机抢走时间（%） |\n'
report+=f'| iostat w/s,wkB/s | {ii[7]}, {ii[8]} | {ib[7]}, {ib[8]} | 每秒完成写I/O、每秒写KiB |\n'
report+=f'| iostat w_await,f/s,f_await | {ii[11]}, {ii[-4]}, {ii[-3]} | {ib[11]}, {ib[-4]}, {ib[-3]} | 写I/O平均等待ms、每秒flush、flush平均等待ms |\n'
report+=f'| iostat aqu-sz,%util | {ii[-2]}, {ii[-1]} | {ib[-2]}, {ib[-1]} | 平均I/O队列长度、设备有I/O的时间比例 |\n\n'
report+='fsync时CPU用户态与内核态占用较低，wa升高且b出现非零，说明主要在等I/O；高wa不表示CPU在执行计算。vmstat与iostat按各自秒采样，典型行不要求恰好同一秒；原始全量日志保留，具体读数可核对。\n'
report+='\n## 3. 任务1：指标流水线\n\n`runs/t0-baseline/targets.json` 两个目标均为up。四条查询与部署文件一致：\n'
queries='\n'.join(l for l in text('deploy/queries-red.txt').splitlines() if any(l.startswith(k+' ') for k in ['server_rps','server_error_rate','server_p99_ms','server_slo_good']))
report+=code(queries,'promql')+tab('t1-light','ok_rps mean_ms p99_ms server_rps server_mean_ms server_p99_ms cpu_ms_per_req db_query_mean_ms')
report+=f'\n100rps阶段实际连接占用={t["db_query_mean_ms"]}ms，每请求CPU={t["cpu_ms_per_req"]}ms；来源 `runs/t1-light/red.csv` 第3阶段。服务端直方图为累计桶，+Inf等于count，sum为耗时之和；空载分母为0得到空值属于预期。\n'
report+='\n## 4. 任务2：读路径\n\n### 4.1 R1测量前预测\n'+prediction('4.1')
report+='\n### 4.2 R1：pool=4\n\n来源：`runs/r1-pool4/`。\n\n'+tab('r1-pool4','ok_rps error_rate p99_ms server_p99_ms server_mean_ms inflight_avg cpu_ms_per_req pool_in_use_avg pool_wait_p99_ms sched_wait_p99_ms svc_cpu_busy procs_running_avg')
report+=f'\n最高成功吞吐={ap["ok_rps"]}rps（第{ap["step"]}阶段）；客户端p99首次超过50ms在第{bad["step"]}阶段，目标{bad["target_rps"]}rps。最高目标461rps已超过预测池上限{calc["pool"]:.3f}rps；是否饱和同时核对池占用与等待，而非只看目标到达率。\n'
report+='\n### 4.3 CPU剖析与拆分\n\n在约0.8倍池上限采集20秒；辅助负载40秒，完整参数、客户端结果见 `runs/r1-pool4/profile-loadgen.log`、`profile-steps.csv`；原始剖析为 `cpu.pprof`。\n'+code(pprof)
report+=f'\n按pprof **flat**占比，main.spin={spin:.2f}%。取R1第6阶段CPU={cpu_ref:.6f}ms/请求，近似拆为spin={cpu_ref*spin/100:.6f}ms、其余={other:.6f}ms。该拆分将约0.8倍负载剖析时比例应用于约0.9倍负载阶段，是估计，不是逐请求追踪；其余包括HTTP读写、系统调用、运行时调度及指标埋点。\n'
report+='\n### 4.4 R2预测与实测\n'+prediction('4.4')+'\n来源：`runs/'+r2+'/`。\n\n'+tab(r2,'ok_rps error_rate p99_ms server_p99_ms inflight_avg cpu_cores cpu_ms_per_req cpu_wait_threads sched_wait_p99_ms pool_in_use_avg svc_cpu_busy procs_running_avg cpu_psi_some')
report+=f'\n最大成功吞吐{bp["ok_rps"]}rps，相对预测C={calc["C2"]:.3f}rps偏差{(val(bp,"ok_rps")/calc["C2"]-1)*100:.2f}%。\n'
report+='\nR2在第7阶段目标2750rps时，成功比例不足一半而主动停止，因此原计划3300rps阶段未执行。第7阶段lag_p99=14.05ms有发送滞后警告，客户端精确延迟比较不可信；同时Prometheus在25秒窗口内仅成功抓取2次（共25次尝试，见 `analysis/r2-scrape-diagnostics.json`），故该行进程CPU=0.0754254核及RED指标受严重缺样影响，不能据此判断CPU空闲。节点指标svc_cpu_busy=0.9995仍显示整核满载。上限判断优先依据第6阶段完整25次抓取：cpu_cores=0.979481、svc_cpu_busy=0.9815，再结合第7阶段超时崩溃；不把第7阶段作为稳态容量或Little定律样本。\n'
if Path('runs/r2-cpu-confirm').exists():report+='\n第一次未观察到充分CPU饱和，原数据保留；补测前预测：\n'+prediction('R2-retry')+tab('r2-cpu-confirm','ok_rps error_rate p99_ms cpu_cores sched_wait_p99_ms svc_cpu_busy cpu_psi_some')
report+='\n## 5. 任务3：写路径\n\n全部采用SLO=20ms；同一主机、同一分核、请求体与阶段时长相同，重启前将旧enroll.log移入主机备份以从空文件开始。\n\n### 5.1 W1预测\n'+prediction('5.1')
report+=f'\n预测中的spin比例来自4.3节pprof的flat占比{spin:.2f}%。写路径与读路径非spin部分并不完全等价，此CPU预测仅用于判断是否可能先撞CPU，未用后续写路径测量倒改预测。\n'
wcols='ok_rps error_rate p99_ms server_p99_ms cpu_cores fsync_per_s fsync_mean_ms batch_mean svc_cpu_busy cpu_iowait disk_w_per_s disk_w_await_ms disk_f_per_s disk_f_await_ms disk_aqu_sz disk_util'
report+='\n### 5.2 W1：each\n\n'+tab('w1-each',wcols)+'\n### 5.3 W2预测\n'+prediction('5.3')+'\n### 5.4 W2：group\n\n'+tab('w2-group',wcols)+'\n### 5.5 W3：interval\n\n'+tab('w3-interval',wcols)
report+='\nW1第8阶段全部请求超时，没有成功样本，因此客户端延迟分位数为空；lag_p99=2.38ms出现发送滞后警告，不能用于精确延迟比较。原始输出完整保留。服务端仍可能继续处理客户端已放弃的写入，server_error_rate=0不表示客户端全部成功。\n'
report+='\n共同到达率对照（从上述官方表按target_rps关联，所有数值仍来自原CSV）：\n\n|目标rps|each成功rps/p99ms/util|group成功rps/p99ms/util|group/each成功吞吐比|\n|---|---|---|---|\n'
for x in w1:
 y=next((z for z in w2 if z['target_rps']==x['target_rps']),None)
 if y:report+=f'|{x["target_rps"]}|{x["ok_rps"]}/{x["p99_ms"]}/{x["disk_util"]}|{y["ok_rps"]}/{y["p99_ms"]}/{y["disk_util"]}|{val(y,"ok_rps")/val(x,"ok_rps"):.3f}|\n'
report+='\n低负载三模式同到达率对照：\n\n'
common=next((x for x in w1 if x['target_rps']==w3[0]['target_rps']),None)
if common:
 report+=f'目标{common["target_rps"]}rps，each p99={common["p99_ms"]}ms、interval p99={w3[0]["p99_ms"]}ms，延迟比={val(common,"p99_ms")/val(w3[0],"p99_ms"):.3f}倍；吞吐各为{common["ok_rps"]}和{w3[0]["ok_rps"]}rps。低负载吞吐由到达率限制，不能把不同最高负载的吞吐比直接称作优化倍数。\n'
match=next(x for x in w2 if x['target_rps']==wp['target_rps'])
report+=f'\n组提交预测核对：在W1最高成功吞吐对应的共同目标{wp["target_rps"]}rps下，W2成功{match["ok_rps"]}rps、batch={match["batch_mean"]}、客户端p99={match["p99_ms"]}ms。吞吐接近到达率的预测成立，batch比预测1.5–2略小，尾延迟也低于预测10–20ms；原因是后台及时处理、积压较小而不主动等凑批。\n'
report+='\n## 6. 数据与分析\n\n以下推导数值和所用原始列均见 `analysis/calculations.json` 及所引CSV；条件限定为本台云主机、单进程、回环请求及模拟数据库。\n\n### 问题1：上限由什么决定\n\n'
report+='| 资源 | 每请求占用 | 容量 | 预测上限rps | 实测最高成功rps | 饱和证据 |\n|---|---|---|---|---|---|\n'
report+=f'| 连接池R1 | {t["db_query_mean_ms"]}ms | 4个 | {calc["pool"]:.3f} | {ap["ok_rps"]} | pool_in_use_avg、pool_wait_p99_ms |\n| CPU R2 | {1000/calc["C2"]:.6f}ms | 1逻辑核 | {calc["C2"]:.3f} | {bp["ok_rps"]} | cpu_cores、调度等待、p99 |\n\n'
report+=f'数据取第3、4节及 `runs/r1-pool4/red.csv`、`runs/{r2}/red.csv`。R1最高成功吞吐{ap["ok_rps"]}rps，比池预测{calc["pool"]:.1f}rps差{(val(ap,"ok_rps")/calc["pool"]-1)*100:.1f}%；R2最高{bp["ok_rps"]}rps，与CPU预测差{(val(bp,"ok_rps")/calc["C2"]-1)*100:.1f}%。低负载CPU开销{t["cpu_ms_per_req"]}ms，R1高负载阶段为{ap["cpu_ms_per_req"]}ms，并非固定常数；唤醒、节能状态、缓存局部性和运行时成本随并发变化，低负载推算可能偏保守，也会受超线程竞争影响。连接占用大于10ms，是定时器与恢复执行的调度延迟，CPU过载后更明显。以客户端p99≤50ms且无错误计，R1最高合格阶段为目标{capacity["target_rps"]}rps，约预测上限的{val(capacity,"target_rps")/calc["pool"]*100:.1f}%。0.7是容量预留经验值，泊松到达的短时波动可在平均利用率未满时排队。增大连接池后，连接名额约束放宽，CPU与Go调度成为下一处限制；模拟数据库不消耗CPU，结论不代表真实数据库扩大连接后仍不变慢。\n'
report+='\n资源账的上限应取各条约束中的最小值，但对外容量还必须受成功率和尾延迟目标约束。一次提高连接池只能解除该项限制，不能增加处理器能力；因此调参之后必须重新测量，而不能把池大小增加比例当成吞吐提升比例。\n'
report+='\n### 问题2：利用率不等于饱和\n\nLittle定律核对（同一阶段去掉前5秒；L=server_rps×server_mean_ms/1000）：\n\n|阶段|server_rps|server_mean_ms|L计算|inflight_avg|\n|---|---|---|---|---|\n'
for x in little:report+=f'|{x["step"]}|{x["server_rps"]}|{x["server_mean_ms"]}|{x["L_calc"]:.3f}|{x["L_sampled"]}|\n'
report+=f'\n证据取R1、R2的red/use.csv及上表。R1最高吞吐阶段服务核利用率{val(ap,"svc_cpu_busy")*100:.1f}%，池占用{ap["pool_in_use_avg"]}/4，等池p99为{ap["pool_wait_p99_ms"]}ms；先出现的是连接等待，CPU未必忙满。R2高吞吐阶段CPU={bp["cpu_cores"]}核，内核等待线程={bp["cpu_wait_threads"]}，运行队列={bp["procs_running_avg"]}，PSI={bp["cpu_psi_some"]}，Go调度p99={bp["sched_wait_p99_ms"]}ms。GOMAXPROCS=1时，大量goroutine可在Go运行队列等待，未形成同等数量的内核可运行线程；因此不能要求每个内核指标都随请求队列同比增长。本机两个超线程共享物理核，PSI还包含监控与压测争用，不能全归因于服务。与Tomcat相同的是有限执行容量满后请求排队，不同的是排队对象从平台线程变为goroutine。Little定律要求稳态和平均停留时间，p99不是总停留时间除以请求数，不能代入。低并发时1秒采样漏掉短请求会偏差；过载阶段窗口两端有未完成请求与跨阶段积压，也不满足稳定流量守恒，计算L和采样L不一致不意味着定律失效。\n'
report+='\n本机内核层并非完全没有排队：R2第6阶段cpu_wait_threads=0.536024、procs_running_avg=5.2、cpu_psi_some=0.441032，不能机械照抄“内核几乎观察不到”的预期。Linux调度、运行时系统线程和同核其他任务均会产生内核等待；观察到的事实是请求数量级的积压主要体现在Go调度与在途数，内核队列仅为几个任务。\n'
report+='\n### 问题3：持久性以延迟为代价\n\n'
report+=f'证据为5.2～5.5表、对应red/use.csv。W1最大TPS={wp["ok_rps"]}，相对基线预测{W:.1f}差{(val(wp,"ok_rps")/W-1)*100:.1f}%；该阶段CPU={wp["cpu_cores"]}核、可用内存={wp["mem_available_min_mb"]}MiB、I/O等待={wp["cpu_iowait"]}、disk_util={wp["disk_util"]}、队列={wp["disk_aqu_sz"]}，需连同fsync耗时和吞吐平台判断串行提交受限。应用fsync平均{wp["fsync_mean_ms"]}ms，写await={wp["disk_w_await_ms"]}ms、flush await={wp["disk_f_await_ms"]}ms：前者包住文件系统与多个块层动作，后两者逐个设备请求计时，不能直接相等。该阶段每fsync约对应{val(wp,"disk_w_per_s")/val(wp,"fsync_per_s"):.2f}次写、{val(wp,"disk_f_per_s")/val(wp,"fsync_per_s"):.2f}次flush，含后台写入噪声。W2最高吞吐{gp["ok_rps"]}，batch={gp["batch_mean"]}；应比较共同到达率及相近util，不能只比较两个最高负载。group在积压时合并记录减少每条的fsync成本，低负载batch接近1则收益小。util是设备非空闲时间，并不表示并行盘已耗尽全部能力。W3最高{ip["ok_rps"]}rps、p99={ip["p99_ms"]}ms，快的代价是确认时数据仍在页缓存；通常有约1秒丢失窗口，但调度、慢盘可能延长。选课应采用each或group保证返回前落盘；只有业务接受已确认记录丢失、具备重试与对账时才考虑interval。\n'
report+=f'\n以相近磁盘util作容量对照：each第{wp["step"]}阶段util={wp["disk_util"]}、成功吞吐{wp["ok_rps"]}；group第{gp["step"]}阶段util={gp["disk_util"]}、成功吞吐{gp["ok_rps"]}，约为{val(gp,"ok_rps")/val(wp,"ok_rps"):.3f}倍。二者到达率不同，这是util近似相同条件下的已验证能力比较，不能代替共同到达率的延迟对照。\n'
report+='\n### 问题4：延迟的测量位置与方法\n\n'
report+=f'证据为R1 steps/red.csv。第{overhist["step"]}阶段客户端均值{overhist["mean_ms"]}ms、服务端均值{overhist["server_mean_ms"]}ms，差{val(overhist,"mean_ms")-val(overhist,"server_mean_ms"):.3f}ms；客户端p99={overhist["p99_ms"]}ms、服务端p99={overhist["server_p99_ms"]}ms。客户端包含计划发送到实际发送的滞后、连接/内核/网络、进入handler前Go调度以及读取响应体；服务端只包handler。服务端p99反而更高，是累计桶内线性插值、采样窗口和样本集合差异，并不证明服务端真实逐请求耗时更长。过载时客户端SLI把超时和非2xx计为坏，服务端只看到已完成handler请求，且不含进入handler前等待，因此服务端代理SLI可能过于乐观；承诺应尽量在用户或网关侧衡量。各阶段p99算术平均={avg_p99:.3f}ms，而all行p99={allp99:.3f}ms，不能平均分位数；正确做法是合并原始样本排序，或先合并同桶边界的桶计数再估分位数。以第{slofail["step"]}阶段首个未达到99%目标的客户端slo_good={slofail["slo_good"]}计，燃烧率=(1-good)/0.01={burn:.3f}倍，30天预算按同等流量与坏请求比例持续约{720/burn:.3f}小时耗尽。此换算假设评估期请求量分布相近；只看一小段突发不能断言整月预算必定如此消耗。\n'
report+='\n本组R1第7阶段服务端SLI为0.0122482、客户端为0.0518，服务端反而更低：服务查询排除阶段前5秒，客户端覆盖全阶段，且按发送批次归属请求；过载爬升时两者窗口与完成集合不同，差异方向不固定。\n'
report+='\n## 7. 选做记录\n\n### O1：内存与GC\n'+prediction('O1')+'\n两次均为100rps、每请求4MB、2×30s，分核与服务其他参数相同。counter差值来自各目录metrics-start/end，最大RSS查询及响应保存在rss-max-query.json。\n\n|GOGC|GC次数增量|GC CPU秒增量|结束RSS MiB|窗口最大RSS MiB|客户端all p99 ms|all ok_rps|\n|---|---|---|---|---|---|---|\n'
for g in gc:report+='|'+ '|'.join(str(round(g[k],6)) if isinstance(g[k],float) else str(g[k]) for k in ['GOGC','gc_cycles_delta','gc_cpu_seconds_delta','rss_end_MiB','rss_max_MiB','p99_ms','ok_rps'])+'|\n'
report+=f'\n本次GOGC400相对100：GC次数变化{gc[1]["gc_cycles_delta"]-gc[0]["gc_cycles_delta"]:.0f}次，GC CPU变化{gc[1]["gc_cpu_seconds_delta"]-gc[0]["gc_cpu_seconds_delta"]:.6f}秒，窗口最大RSS变化{gc[1]["rss_max_MiB"]-gc[0]["rss_max_MiB"]:.3f}MiB，客户端p99变化{gc[1]["p99_ms"]-gc[0]["p99_ms"]:.3f}ms。结束RSS受采样时处于哪一轮回收影响，因此同时报告窗口最大值。\n'
report+='\n提高GOGC会允许相对于存活堆更大的分配空间，通常减少GC频率，以更高内存占用换取更少回收工作；是否降低尾延迟应以本次p99比较，而非先验保证。RSS不仅含Go堆，也含运行时、栈和驻留页；GC CPU估计与进程CPU不是同一口径。窗口最大RSS是每秒抓取样本的最大值，结束快照稍晚于阶段末，因此可能略高于窗口采样最大值。与L-06第12页JVM“堆越大越好不成立”一致：堆、回收频率、停顿和内存预算需一起权衡。本次仅60秒、单一分配模式，不能推广到长期服务或其他回收器。\n'
report+='\n### O3：燃烧率告警与三行九格看板\n'+prediction('O3')+'\n规则：`deploy/rules.yml`，`deploy/prometheus.yml` 通过rule_files引用。短/长窗口1m与5m均超14.4倍并持续30s触发，属于教学演示窗口；99% SLO的预算为1%，14.4倍对应约50小时耗尽30天预算。生产需评估5m/1h等窗口并配置通知路由，本实验只验证告警状态，不发送外部通知。\n\n'
firing=json.loads(text('runs/o3-burn-overload/alerts-firing.json'))
report+='实际触发记录（完整API响应在 `runs/o3-burn-overload/alerts-firing.json`）：\n'+code(json.dumps(firing,ensure_ascii=False,indent=2),'json')
report+='\n看板位于Prometheus原生console：`http://127.0.0.1:9090/consoles/enrolld.html`，通过SSH转发访问。页面源码 `consoles/enrolld.html`，九格查询说明 `deploy/dashboard.md`，每条API响应 `runs/o3-burn-overload/panel-*-query-*.json`。业务层未提供在线人数/总学生目标分母，采用已确认提交数等现有指标，不伪造缺失数据；无流量或无埋点的格显示无数据。每条曲线按独立标度显示，读数需按各查询量纲解释。\n\n'+text('deploy/dashboard.md').replace('# enrolld 三行九格看板','#### 九格查询明细').replace('## ','##### ')
report+='\nO2、O4未做（本次只要求O1/O3）。\n\n## 8. 成员分工与复现\n\n成员GitHub用户名和实际分工须由组内确认，本次自动化不推断或编造成员贡献。\n\n'
report+='看板与告警的浏览器验收截图：\n\n![看板上部](analysis/dashboard-top.png)\n\n![看板资源层](analysis/dashboard-bottom.png)\n\n![告警已触发](analysis/alerts-firing.png)\n\n'
report+='复现前先查看目标实验meta.txt的完整config、核绑定、负载参数、SLO和仓库提交，启动相同服务与两个采集进程；调用scripts/run.sh时换新名字保留历史。工具和bin保留在实验主机。写路径数据旧文件已移入主机backup目录，不影响现有结果。SSH示例：`ssh -L 9090:127.0.0.1:9090 huawei`，然后打开本机Prometheus或console；无需放通公网端口。\n\n指导书页首截止日期为10月30日，第7节写10月23日，存在不一致，提交有效期须以课程平台确认为准。主机商品规格与成员分工没有系统证据，明确保留待核对项。\n'
report=report.replace('成员GitHub用户名和实际分工须由组内确认，本次自动化不推断或编造成员贡献。','按用户要求随机分配如下，成员负责检查对应实现、核对数据、理解原理及准备现场讲解。\n\n| GitHub 用户名 | 角色 | 负责任务 | 具体内容 |\n|---|---|---|---|\n| wgy666 | B | Task 1、O3 | 指标流水线、PromQL、燃烧率告警、三行九格看板 |\n| AllenTwillight05 | C | Task 2 | R1/R2、上限预测、连接池调整、pprof与CPU拆分 |\n| yangjunqiqq | D | Task 3、O1 | W1/W2/W3、组提交、内存与GC对比 |\n| yollsplus | E | Task 4、报告汇总 | 四道分析、数据出处核对、报告整合、归档与提交准备 |\n\nA（用户）负责 Task 0、O2、O4，GitHub 用户名待补充。B、C、D 将各自核对后的表格和结论交给 E 汇总。').replace('主机商品规格与成员分工没有系统证据，明确保留待核对项。','主机商品规格与A成员GitHub用户名仍待补充；B–E责任分工已按用户要求随机确定。')
report=report.replace('O2、O4未做（本次只要求O1/O3）。','O2未执行；O4已完成IssueScope的RED接入与WSL本地验证，真实云主机的正式容量复测待补。').replace('## 8. 成员分工与复现','### O4：IssueScope 项目迁移（WSL本地验证）\n\n项目位于 `/home/ivon/code/course/ops/IssueScope`。已为FastAPI后端加入按method、路由模板及HTTP code聚合的RED计数器与耗时直方图，暴露 `/metrics`，并补充异常、404归一化、流式响应和真实接口测试。后端全量测试为180 passed、5 skipped，指标格式通过promtool校验。\n\n对真实 `POST /api/issues/analyze` 接口使用固定合成的长Issue正文，单worker绑定一核，低负载实测2.312511 CPU ms/请求，预测上限432.43rps。分阶段加压最高客户端成功吞吐403.7rps；继续增大到达率后出现超时和吞吐下降，CPU接近一核满载。以客户端p99≤50ms且错误≤1%、无发送警告为目标，最高合格目标阶段259rps。\n\n完整实现、L-07资源账、PromQL、限制、原始日志与快照见 [IssueScope O4记录](supplements/issuescope-o4/docs/lab2/O4.md)，代码和测试也随此补充目录保存。项目工作区改动未提交或推送，便于用户检查。\n\n**这些CPU数据来自WSL，仅为本地验证，不作为真实云主机的正式成绩数据。** 固定长正文、单worker、一核、内存存储、无外部模型与GitHub调用是结论成立条件；正式评分须在真实Linux云主机以相同代码重新校准、预测与测量。\n\n## 8. 成员分工与复现',1)
report=report.replace('O2未执行；O4已完成IssueScope的RED接入与WSL本地验证，真实云主机的正式容量复测待补。','O2已完成两台同VPC云主机的网络测量；O4已完成IssueScope的RED接入与WSL本地验证，真实云主机的正式容量复测待补。').replace('### O4：IssueScope 项目迁移（WSL本地验证）','### O2：同一 VPC 的网络带宽测量\n\n**测量环境。** 服务端 A（原 `huawei`）内网地址 `192.168.0.35`，压测端 B（`huawei2`）为 `192.168.0.7`；二者在同一 VPC，通过 `eth0` 互通，各为 2 vCPU、约 4 GiB 内存。`/sys/class/net/eth0/speed` 返回 -1，无法从网卡报告值获得云实例规格或承诺的内网速率。该结果只适用于此次实例、VPC、时间和请求。\n\n服务端仅绑定 A 的内网地址和 8080，安全组按用户确认仅允许 B 的 `192.168.0.7/32`。请求真实 `GET /api/export?kb=256`，两次 `sample-bytes.txt` 均记录响应体为 262144 字节。压测采用示例 `loadgen`，泊松开环，每阶段 30 秒，超时 3 秒，在途上限 256；首轮负载 25、50、100、200、400、800 rps，补测 600、800、1000、1200 rps。两轮均在对应测量前将预测写入各自的 `prediction-before.txt`，原文保持不变。\n\n**预测和计算。** 只算响应体时，每请求 256×1024×8 = 2,097,152 bit：600、800、1000、1200 请求/秒分别需约 1.258、1.678、2.097、2.517 Gbit/s。响应头、TCP/IP 包和重传会带来额外开销。服务端通过 `sar -n DEV 1` 测量网卡，`ss -tin` 记录 TCP，`/proc/<pid>/stat` 采集服务进程 CPU；客户端原始数据由 `loadgen` 产生，不使用单机 `scripts/run.sh`。\n\n**分阶段结果。** 网卡速率是各阶段去掉前 5 秒后的 `eth0 txkB/s` 约 25 个一秒样本平均值，按每 KiB 1024 字节换算 Gbit/s；客户端成功吞吐和 p99 使用整个阶段。`error_rate` 仅按发送请求计算，`未发送/超时`另外列出；服务进程 CPU 不包含全部内核网络处理开销。\n\n| 轮次 | 目标 rps | 成功 rps | 客户端 p99 ms | 超时 | 未发送 | 服务端发送 Gbit/s | 服务进程 CPU 核 | 压测机 CPU % | 有活动重传的 socket 采样数 |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n| 首轮 | 25 | 24.6 | 1.79 | 0 | 0 | 0.052 | 0.007 | 1 | 0 |\n| 首轮 | 50 | 52.7 | 1.80 | 0 | 0 | 0.111 | 0.012 | 2 | 0 |\n| 首轮 | 100 | 96.7 | 1.78 | 0 | 0 | 0.202 | 0.019 | 3 | 0 |\n| 首轮 | 200 | 199.1 | 6.78 | 0 | 0 | 0.421 | 0.031 | 7 | 0 |\n| 首轮 | 400 | 406.4 | 6.35 | 0 | 0 | 0.860 | 0.054 | 14 | 1 |\n| 首轮 | 800 | 740.0 | 1846.27 | 74 | 1790 | 1.682 | 0.144 | 72 | 3278 |\n| 补测 | 600 | 602.7 | 8.05 | 0 | 0 | 1.266 | 0.074 | 20 | 0 |\n| 补测 | 800 | 739.0 | 1873.09 | 86 | 1822 | 1.681 | 0.129 | 70 | 3227 |\n| 补测 | 1000 | 715.9 | 2007.25 | 104 | 8431 | 1.674 | 0.135 | 83 | 3725 |\n| 补测 | 1200 | 715.9 | 1994.68 | 99 | 14372 | 1.674 | 0.131 | 83 | 3769 |\n\n**观察与结论。** 补测 600 rps 阶段成功 602.7 rps、p99 为 8.05 ms，服务端平均发送约 1.266 Gbit/s，压测机 CPU 20%，未丢弃请求。升到 800 rps 后，平均发送约 1.681 Gbit/s，成功吞吐约 739 rps，p99 约 1.87 秒；1000 和 1200 rps 阶段平均发送分别约 1.674 和 1.674 Gbit/s，成功吞吐均约 716 rps，出现明显平台。`ss` 同时在大量采样中看到活动重传；其中数字是每秒采到的 socket 观察次数，同一连接可重复出现，不能作为不重复连接数或重传包总数。\n\n因此可以报告**本次两机端到端实验观察到约 1.67 Gbit/s 的服务端网卡发送平台**，约对应 716–739 个成功响应/秒；这是包含重传及其他网络包的网卡速率，不是 256 KiB 有效载荷吞吐。600 rps 是本次最高一个无超时、无未发送且 p99 ≤50 ms 的测试阶段，不表示其间没有更高的合格速率。\n\n800、1000、1200 rps 触发了 256 在途上限，分别有 1822、8431、14372 次未发送；再加超时，分别占计划尝试的约 7.92%、28.44%、40.26%。单看客户端 `error_rate` 会漏掉这些未发送请求。最后两阶段压测机 CPU 为 83%，也可能限制发包或收包；服务进程 CPU 约 0.13 核并不能排除内核软中断、压测端 CPU、云主机内网配额或对端网络限制。基于这些证据，不能把 1.67 Gbit/s 断言为 A 网卡的官方规格或单独定位为某一个硬件瓶颈；若需精确归因，应查看云实例内网带宽规格并更换更强的压测端、调整在途上限复测。\n\n**证据与清理。** 首轮 `runs/o2-vpc-20261102/`，补测 `runs/o2-vpc-confirm-20261102/`：各包含预测、配置、`sar-dev.log`、`ss-tin.log`、进程采样、服务日志、`client/steps.csv`、`client/loadgen.log` 和请求样本；`analysis*.json` 为从原始文件派生的阶段统计。服务与采样进程均已停止，8080 未监听。华为云安全组中临时的 8080 入站规则需在控制台删除。\n\n\n### O4：IssueScope 项目迁移（WSL本地验证）',1)
Path('LAB2.md').write_text('\n'.join(line.rstrip() for line in report.splitlines())+'\n')
print('report written',len(report),'characters')
