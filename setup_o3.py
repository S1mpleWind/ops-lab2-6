from pathlib import Path
import json
r='route="/api/courses/{id}"'
total=f'sum(rate(http_requests_total{{{r}}}[1m]))'
good=f'sum(rate(http_request_duration_seconds_bucket{{{r},code="200",le="0.05"}}[1m])) / {total}'
panels=[
('业务 · 读请求达标率（目标99%）',[good,'vector(0.99)'],'成功且≤50ms / 全部完成请求；服务端代理，不能替代用户侧SLI'),
('业务 · 选课提交成功率',['(sum(rate(http_requests_total{route="/api/enroll",code="200"}[1m])) or vector(0)) / sum(rate(http_requests_total{route="/api/enroll"}[1m]))'],'提交成功率；本示例无业务拒绝分类'),
('业务 · 已确认选课记录',['enroll_commits_total'],'累计已确认提交量；示例未提供在线人数或10分钟完成目标分母，不能伪造'),
('服务 · QPS与5xx率',[total,f'(sum(rate(http_requests_total{{{r},code=~"5.."}}[1m])) or vector(0)) / {total}'],'不同量纲分曲线读数，详情显示每条当前值'),
('服务 · p50与p99（ms）',[f'1000 * histogram_quantile({q}, sum by (le) (rate(http_request_duration_seconds_bucket{{{r}}}[1m])))' for q in ['0.5','0.99']],'直方图先聚合桶，再取分位数'),
('服务 · 在途与连接池等待',[f'http_inflight_requests{{{r}}}','1000 * histogram_quantile(0.99, sum by (le)(rate(db_pool_wait_seconds_bucket[1m])))'],'在途请求（个）/连接池等待p99（ms）'),
('资源 · CPU排队与可用内存',['rate(process_cpu_seconds_total{job="enrolld"}[1m])','rate(node_pressure_cpu_waiting_seconds_total[1m])','node_memory_MemAvailable_bytes / 1048576'],'CPU核数 / PSI比例 / 内存MiB；各曲线独立标度'),
('资源 · 磁盘等待与利用率',['1000 * rate(node_disk_write_time_seconds_total{device="vda"}[1m]) / rate(node_disk_writes_completed_total{device="vda"}[1m])','rate(node_disk_io_time_seconds_total{device="vda"}[1m])'],'写await（ms）/磁盘util（比例）'),
('资源 · 网络与连接',['rate(node_network_transmit_bytes_total{device="lo"}[1m]) / 1024','node_sockstat_TCP_inuse','rate(node_netstat_TcpExt_ListenOverflows[1m])'],'回环发送KiB/s / TCP连接 / listen溢出每秒；必做不测公网带宽')]
Path('deploy/dashboard-panels.json').write_text(json.dumps(panels,ensure_ascii=False,indent=2))
doc='# enrolld 三行九格看板\n\n这是 Prometheus 原生 console 页面 `/consoles/enrolld.html`，通过同源 API 查询，无外部依赖。每5秒刷新，回看最近15分钟；无序列时显示“无数据”，不伪装为0。业务行按本示例实际埋点替代讲义中未实现的在线人数与完成率。\n\n'
for i,(title,qs,note) in enumerate(panels,1):doc+=f'## {i}. {title}\n\n{note}\n\n'+''.join('```promql\n'+q+'\n```\n\n' for q in qs)
Path('deploy/dashboard.md').write_text(doc)
html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>enrolld · 三行九格</title><style>
body{margin:24px;background:#101622;color:#e9edf4;font:14px system-ui}h1{font-size:24px}a{color:#91bbff}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.card{background:#1b2535;border:1px solid #344154;border-radius:8px;padding:16px;min-width:0}h2{font-size:16px;margin:0 0 12px}p{color:#aebed2}svg{width:100%;height:86px;display:block}pre{font-size:10px;white-space:pre-wrap;overflow-wrap:anywhere;color:#adbed4}.value{font:13px monospace}.time{color:#9aaac0}@media(max-width:900px){.grid{grid-template-columns:1fr}}</style>
<h1>enrolld / 业务 → 服务 → 资源</h1><p>第6组实验2 · 最近15分钟 · 每5秒刷新 · 每条曲线独立标度，具体量纲见说明 · <a href="/alerts">告警</a> · <a href="/query">PromQL</a></p><p class="time" id="time"></p><main class="grid" id="grid"></main><script>
const panels=PANELS;const colors=['#7db2ff','#f7c768','#65d5b0'];
const grid=document.getElementById('grid');
panels.forEach(([title,queries,note],i)=>{const c=document.createElement('section');c.className='card';const h=document.createElement('h2');h.textContent=title;c.append(h);const p=document.createElement('p');p.textContent=note;c.append(p);queries.forEach((q,j)=>{const d=document.createElement('div');d.id='p'+i+'q'+j;c.append(d);const pre=document.createElement('pre');pre.textContent=q;c.append(pre)});grid.append(c)});
async function update(){document.getElementById('time').textContent=new Date().toLocaleString();const end=Date.now()/1000;
await Promise.all(panels.flatMap(([title,qs],i)=>qs.map(async(q,j)=>{const d=document.getElementById('p'+i+'q'+j);try{const data=await(await fetch('/api/v1/query_range?'+new URLSearchParams({query:q,start:end-900,end,step:5}))).json();if(data.status!=='success')throw Error(data.error);const values=(data.data.result[0]?.values||[]).map(([t,v])=>[t,Number(v)]).filter(([t,v])=>Number.isFinite(v));d.replaceChildren();const label=document.createElement('span');label.className='value';label.style.color=colors[j%3];const age=values.length?Math.max(0,Math.round(end-values[values.length-1][0])):0;label.textContent=values.length?(age<=10?'当前 ':'最近样本（'+age+'秒前） ')+values[values.length-1][1].toPrecision(5):'无数据';d.append(label);if(!values.length)return;const ys=values.map(x=>x[1]),max=Math.max(...ys,1e-9),min=Math.min(0,...ys);const points=values.map(([t,v])=>((t-end+900)/900*400).toFixed(1)+','+(80-(v-min)/(max-min)*75).toFixed(1)).join(' ');const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 400 86');const line=document.createElementNS(svg.namespaceURI,'polyline');line.setAttribute('points',points);line.setAttribute('fill','none');line.setAttribute('stroke',colors[j%3]);line.setAttribute('stroke-width','2');svg.append(line);d.append(svg)}catch(e){d.textContent='查询失败 '+e.message}})))}update();setInterval(update,5000);
</script></html>'''.replace('PANELS',json.dumps(panels,ensure_ascii=False))
Path('consoles').mkdir(exist_ok=True);Path('consoles/enrolld.html').write_text(html)
def burn(window):
 return '(1 - sum(rate(http_request_duration_seconds_bucket{'+r+',code="200",le="0.05"}['+window+'])) / sum(rate(http_requests_total{'+r+'}['+window+']))) / 0.01'
rules='''# SLO: 99%读请求在50ms内成功；错误预算1%。14.4倍燃烧约50小时耗尽30天预算。
# 教学窗口1m/5m且持续30s；生产应按流量与响应需求评估5m/1h等窗口。
groups:
  - name: enrolld-slo
    interval: 5s
    rules:
      - alert: EnrolldReadSLOBurnRateHigh
        expr: ('''+burn('1m')+''') > 14.4 and ('''+burn('5m')+''') > 14.4
        for: 30s
        labels:
          severity: warning
        annotations:
          summary: "Read SLO error budget is burning above 14.4x"
          description: "Server-side proxy SLI: code=200 and duration <=50ms; verify user-side failures too."
'''
Path('deploy/rules.yml').write_text(rules)
p=Path('deploy/prometheus.yml');s=p.read_text();s+=('' if 'rule_files:' in s else '\nrule_files:\n  - rules.yml\n');p.write_text(s)
