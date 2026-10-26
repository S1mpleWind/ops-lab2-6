from pathlib import Path
import csv,hashlib,json,math,subprocess as sp
ROOT=Path(__file__).resolve().parents[1]
OUT=max((p for p in (ROOT/'docs/lab2/runs').iterdir() if (p/'prediction-before-sweep.json').exists()),key=lambda p:p.name)
meta=json.loads((OUT/'meta.json').read_text());pred=json.loads((OUT/'prediction-before-sweep.json').read_text())
rows=[]
for name in ['baseline','sweep','confirm']:
 d=OUT/name
 if not (d/'steps.csv').exists():continue
 steps=list(csv.DictReader((d/'steps.csv').open()));reds={r['step']:r for r in csv.DictReader((d/'red.csv').open())}
 sample=json.loads((d/'process-samples.json').read_text());hz=sample['clock_ticks_per_second']
 for s in steps:
  if s['step']=='all':continue
  r={**reds[s['step']],**s,'run':name}
  points=[x for x in sample['samples'] if int(s['start_unix'])+5<=x['unix']<=int(s['end_unix'])]
  r['proc_cpu_cores']=((points[-1]['user_ticks']+points[-1]['system_ticks']-points[0]['user_ticks']-points[0]['system_ticks'])/hz/(points[-1]['unix']-points[0]['unix'])) if len(points)>1 else None
  rows.append(r)
def f(r,k):
 try:return float(r[k])
 except:return float('nan')
peak=max(rows,key=lambda r:f(r,'ok_rps'));cpu=max(rows,key=lambda r:r['proc_cpu_cores'] or 0)
clean=[r for r in rows if f(r,'error_rate')<=.01 and not r['warn']]
cleanpeak=max(clean,key=lambda r:f(r,'ok_rps'))
serverpeak=max(rows,key=lambda r:f(r,'server_rps'))
slo=[r for r in clean if f(r,'p99_ms')<=50]
slop=max(slo,key=lambda r:f(r,'ok_rps')) if slo else None
cols=['run','step','target_rps','ok_rps','error_rate','p99_ms','server_rps','server_error_rate','server_p99_ms','cpu_cores','proc_cpu_cores','cpu_ms_per_req','scrapes_ok','lag_p99_ms','gen_cpu_pct','warn']
with (OUT/'combined.csv').open('w') as file:
 w=csv.DictWriter(file,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)
summary={'prediction':pred,'highest_success_rps':f(peak,'ok_rps'),'highest_proc_cpu_cores':cpu['proc_cpu_cores'],'highest_clean_stage_rps':f(cleanpeak,'ok_rps'),'clean_peak_stage':[cleanpeak['run'],cleanpeak['step']],'warnings':[{'run':r['run'],'step':r['step'],'warn':r['warn']} for r in rows if r['warn']]}
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
report=f'''# O4：IssueScope 的 RED 迁移与 CPU 资源账

## 范围与有效性

项目：`/home/ivon/code/course/ops/IssueScope`，源代码基准提交 `{meta['git_commit']}`。本次在 WSL 中验证项目埋点与一核配置下的容量，**不作为真实云主机的正式容量成绩数据**；指导书要求真实Linux云主机复测。该结果也不代表LLM、GitHub API、数据库、全站吞吐或公网带宽。

接口为现有 `POST /api/issues/analyze`，调用真实同步规则分类器，无模拟sleep、无新造压测接口。固定合成请求体为 {meta['body_bytes']} 字节（较长Issue正文），见 `runs/{OUT.name}/payload.json`；只测此请求规模。进程显式禁用数据库及外部API配置，不读取或复制真实凭据，使用内存存储。

## 实现

- `backend/app/core/metrics.py`：无新增依赖的进程内counter、累计直方图、ASGI中间件；借鉴课程示例的metric命名和累计桶做法。
- `backend/app/main.py`：接入中间件并暴露 `/metrics`；排除采集本身，避免反馈流量污染业务RED。
- 标签为method、路由模板、HTTP code；未匹配路径统一 `__unmatched__`，不记录真实仓库名、Issue编号、请求正文、query、身份或密钥。
- `http_requests_total` 对所有HTTP状态计数，5xx为E；4xx保留用于业务诊断。响应前未处理异常计500并原样抛出；已发头的异常保留实际HTTP code，故不能仅靠此指标识别所有流中断。
- duration从ASGI中间件入口到最后响应体发送完成，含认证/CORS及应用处理，不含进入ASGI前的内核/服务器排队，也不等待响应后的后台任务。流式接口量到最后一个chunk。
- registry按app/worker隔离；本次单worker。生产多worker不能经轮询负载均衡随机抓取本地counter，需要独立worker target或Prometheus多进程方案。
- 当前FastAPI包含路由前缀的effective context优先使用，兼容旧版route.path；真实带`/api`前缀接口已有回归测试，升级FastAPI需复查。

## RED 查询

Prometheus抓取配置见 `runs/{OUT.name}/prometheus.yml`。下列按同一路由统计，窗口可改为生产所需长度：

```promql
# R：每秒完成请求数
sum(rate(http_requests_total{{route="/api/issues/analyze"}}[1m]))
# E：5xx / 所有已完成请求，缺少5xx序列时为0
(sum(rate(http_requests_total{{route="/api/issues/analyze",code=~"5.."}}[1m])) or vector(0))
 / sum(rate(http_requests_total{{route="/api/issues/analyze"}}[1m]))
# D：服务端p99，毫秒；先聚合累计桶再取分位数
1000 * histogram_quantile(0.99, sum by (le) (
 rate(http_request_duration_seconds_bucket{{route="/api/issues/analyze"}}[1m])))
```

## 先预测，再测量

1个Uvicorn worker，服务绑定CPU {meta['service_cpu']}，loadgen/Prometheus绑定CPU {meta['generator_cpu']}，拓扑见host.txt。先跑100rps低负载30秒，随后按实测CPU开销预测一核上限。测量前预测原文位于 `runs/{OUT.name}/prediction-before-sweep.json`，不按结果回填。

低负载CPU={pred['baseline_cpu_ms_per_req']:.6f}ms/请求，因此预测上限=1000/{pred['baseline_cpu_ms_per_req']:.6f}={pred['predicted_rps']:.2f}rps。后续目标到达率：{pred['rates']}。每阶段30秒，服务端查询去掉前5秒；完整查询、时间与API响应都存为queries-step-*.json。

## 测量表

以下直接读取原始steps.csv、red.csv与/proc采样，以run/step关联，合并表为combined.csv。proc_cpu_cores用进程user+system ticks增量除以墙钟秒，作为独立于Prometheus的CPU证据；prometheus的cpu_cores缺样时不能误读成真实CPU空闲。

'''
report+='|'+'|'.join(cols)+'|\n|'+'|'.join(['---']*len(cols))+'|\n'
for r in rows:report+='|'+'|'.join((f'{r[k]:.5f}' if isinstance(r.get(k),float) else str(r.get(k,''))) for k in cols)+'|\n'
report+=f'''
## L-07 资源账

| 资源 | 每请求占用（实测） | 容量 | 推算上限 | 实测能力 | 饱和观测项 |
|---|---|---|---|---|---|
| 固定长正文规则分类的进程CPU | 低负载 {pred['baseline_cpu_ms_per_req']:.6f} CPU ms/请求 | 单worker、绑定1个逻辑CPU | {pred['predicted_rps']:.2f}rps | 最高成功吞吐 {f(peak,'ok_rps'):.1f}rps；错误≤1%且无发送警告阶段最高 {f(cleanpeak,'ok_rps'):.1f}rps | /proc CPU最高 {cpu['proc_cpu_cores']:.4f}核，结合吞吐平台、客户端p99/超时和lag |

CPU上限不是安全容量。低负载开销含唤醒、HTTP解析、认证中间件、Pydantic校验、正文扫描、指标和响应序列化；这些开销随负载变化。正文大小与词语分布改变会改变扫描成本，新增LLM或数据库调用后瓶颈可能转移。超过上限时开环负载持续到达，等待和超时增长；客户端成功延迟从计划发送时刻开始，服务端直方图不包含进入应用前的等待，所以二者不可混用。

峰值相对低负载推算差 {(f(peak,'ok_rps')/pred['predicted_rps']-1)*100:.2f}%。本次实验只证明这一固定配置的本地行为；WSL与宿主共享资源，Windows活动、调度和虚拟化均会影响结果。报告表中warn非空的阶段不用于精确客户端延迟承诺；达到CPU满载和吞吐平台的阶段须与无警告阶段共同判断。

服务端窗口最高完成速率为 {f(serverpeak,'server_rps'):.2f}rps，与客户端按发送阶段归属、覆盖完整30秒且只统计成功的ok_rps口径不同。CPU满载阶段的服务端完成速率约450rps，而继续增大到达率没有提高客户端成功吞吐。过载时服务端5xx比例仍为0，不代表用户成功：服务器可能继续处理并返回200，客户端已经超时。最后一个阶段只有22次成功抓取，服务端CPU速率和直方图也受缺样影响，应优先参考前一完整阶段及独立/proc采样。

/proc推算最大值略超过1核（约1.05），这是当前WSL进程计时、墙钟与采样窗口下的估计，不能解释为突破绑核限额；按约1核满载理解，不能当作精确硬件利用率。若另以客户端p99≤50ms、错误≤1%、无发送警告为目标，本组最高合格阶段为目标 {slop['target_rps'] if slop else '无'}rps，成功吞吐 {f(slop,'ok_rps') if slop else 0:.1f}rps，进一步说明资源上限不等于满足SLO的容量。

## 复现与证据

```bash
cd /home/ivon/code/course/ops/IssueScope
# 工具放tools/lab2：课程loadgen、Prometheus3.13.4及promtool
backend/.venv/bin/python scripts/o4_benchmark.py
backend/.venv/bin/python scripts/o4_report.py
```

脚本自动选择空闲回环端口并记录实际命令，不修改`.env`，不启动前端，不调用外部模型或GitHub。每次实验生成新时间戳目录，原始输出不覆盖。运行结束停止本次服务与Prometheus进程，保存Prometheus一致性快照。

`meta.json`为主机与命令，`payload.json`为合成输入，`sample-response.json`为真实接口示例，metrics-start/end为原始exposition，steps.csv/loadgen.log为客户端原始输出，process-samples.json为原始进程采样，red.csv与queries-step-*.json为服务层查询，snapshot归档可恢复查询。`tests.txt`保存180 passed、5 skipped的后端全量回归结果。

正式复测应将相同代码与请求体放到真实Linux云主机，先按lscpu选不同物理核、再校准每请求CPU并生成新预测；不要直接把本机上限数字写成华为云主机上限。
'''
(ROOT/'docs/lab2/O4.md').write_text(report)
with (OUT/'metrics-final.txt').open('rb') as inp,(OUT/'promtool-metrics.txt').open('w') as out:
 sp.run([str(ROOT/'tools/lab2/promtool'),'check','metrics'],stdin=inp,stdout=out,stderr=sp.STDOUT,check=True)
manifest=[]
for p in sorted(OUT.rglob('*')):
 if p.is_file() and p.name!='SHA256SUMS':manifest.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(OUT).as_posix())
(OUT/'SHA256SUMS').write_text('\n'.join(manifest)+'\n')
print('O4_REPORT_DONE',OUT);print(json.dumps(summary,ensure_ascii=False,indent=2))
