# enrolld 三行九格看板

这是 Prometheus 原生 console 页面 `/consoles/enrolld.html`，通过同源 API 查询，无外部依赖。每5秒刷新，回看最近15分钟；无序列时显示“无数据”，不伪装为0。业务行按本示例实际埋点替代讲义中未实现的在线人数与完成率。

## 1. 业务 · 读请求达标率（目标99%）

成功且≤50ms / 全部完成请求；服务端代理，不能替代用户侧SLI

```promql
sum(rate(http_request_duration_seconds_bucket{route="/api/courses/{id}",code="200",le="0.05"}[1m])) / sum(rate(http_requests_total{route="/api/courses/{id}"}[1m]))
```

```promql
vector(0.99)
```

## 2. 业务 · 选课提交成功率

提交成功率；本示例无业务拒绝分类

```promql
(sum(rate(http_requests_total{route="/api/enroll",code="200"}[1m])) or vector(0)) / sum(rate(http_requests_total{route="/api/enroll"}[1m]))
```

## 3. 业务 · 已确认选课记录

累计已确认提交量；示例未提供在线人数或10分钟完成目标分母，不能伪造

```promql
enroll_commits_total
```

## 4. 服务 · QPS与5xx率

不同量纲分曲线读数，详情显示每条当前值

```promql
sum(rate(http_requests_total{route="/api/courses/{id}"}[1m]))
```

```promql
(sum(rate(http_requests_total{route="/api/courses/{id}",code=~"5.."}[1m])) or vector(0)) / sum(rate(http_requests_total{route="/api/courses/{id}"}[1m]))
```

## 5. 服务 · p50与p99（ms）

直方图先聚合桶，再取分位数

```promql
1000 * histogram_quantile(0.5, sum by (le) (rate(http_request_duration_seconds_bucket{route="/api/courses/{id}"}[1m])))
```

```promql
1000 * histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{route="/api/courses/{id}"}[1m])))
```

## 6. 服务 · 在途与连接池等待

在途请求（个）/连接池等待p99（ms）

```promql
http_inflight_requests{route="/api/courses/{id}"}
```

```promql
1000 * histogram_quantile(0.99, sum by (le)(rate(db_pool_wait_seconds_bucket[1m])))
```

## 7. 资源 · CPU排队与可用内存

CPU核数 / PSI比例 / 内存MiB；各曲线独立标度

```promql
rate(process_cpu_seconds_total{job="enrolld"}[1m])
```

```promql
rate(node_pressure_cpu_waiting_seconds_total[1m])
```

```promql
node_memory_MemAvailable_bytes / 1048576
```

## 8. 资源 · 磁盘等待与利用率

写await（ms）/磁盘util（比例）

```promql
1000 * rate(node_disk_write_time_seconds_total{device="vda"}[1m]) / rate(node_disk_writes_completed_total{device="vda"}[1m])
```

```promql
rate(node_disk_io_time_seconds_total{device="vda"}[1m])
```

## 9. 资源 · 网络与连接

回环发送KiB/s / TCP连接 / listen溢出每秒；必做不测公网带宽

```promql
rate(node_network_transmit_bytes_total{device="lo"}[1m]) / 1024
```

```promql
node_sockstat_TCP_inuse
```

```promql
rate(node_netstat_TcpExt_ListenOverflows[1m])
```
