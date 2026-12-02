# O2 新复测：TCP 重传与网络速率

日期：2026-11-05。huawei 192.168.0.35:8080 为服务端，huawei2 192.168.0.7 为客户端。每阶段 30 秒，sar 与 ss 分析去掉每阶段开头 5 秒；客户端按完整阶段统计。

| 目标 rps | 成功 rps | p99 ms | 超时 | 未发送 | eth0 平均发送 Gbit/s | 有活动重传的 socket 采样数 |
|---:|---:|---:|---:|---:|---:|---:|
| 600 | 602.7 | 7.38 | 0 | 0 | 1.265 | 0 |
| 800 | 739.5 | 1807.69 | 75 | 1818 | 1.680 | 3167 |
| 1000 | 715.7 | 1932.96 | 95 | 8445 | 1.675 | 3625 |
| 1200 | 716.1 | 1886.35 | 81 | 14383 | 1.674 | 3600 |

活动重传 socket 采样数是相邻快照中 `retrans` 前项大于 0 的业务连接观察次数；同一连接可能重复出现，不能当作重传包总数。无活动重传采样不等于没有历史重传。

## 每阶段的 ss -tin 原始样本

### 目标 600 rps

```text
TIME 2026-11-05T13:02:46.112799+08:00
ESTAB 0      0       192.168.0.35:8080   192.168.0.7:50620
cubic wscale:7,7 rto:204 rtt:0.155/0.112 ato:44 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:25 ssthresh:23 bytes_sent:141709264 bytes_retrans:348968 bytes_acked:141360296 bytes_received:49588 segs_out:98343 segs_in:6718 data_segs_out:98342 data_segs_in:539 send 1868387097bps lastsnd:4 lastrcv:4 lastack:4 pacing_rate 2242064512bps delivery_rate 2791325296bps delivered:98102 busy:512ms retrans:0/241 reordering:4 reord_seen:2 rcv_space:14480 rcv_ssthresh:64088 minrtt:0.061
```

### 目标 800 rps

```text
TIME 2026-11-05T13:03:18.193863+08:00
ESTAB 0      114816  192.168.0.35:8080   192.168.0.7:39138
cubic wscale:7,7 rto:204 rtt:0.28/0.224 ato:40 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:2 ssthresh:2 bytes_sent:185096 bytes_retrans:31856 bytes_acked:147448 bytes_received:92 segs_out:129 segs_in:80 data_segs_out:128 data_segs_in:1 send 82742857bps lastsnd:148 lastrcv:152 lastack:148 pacing_rate 198140576bps delivery_rate 130157296bps delivered:105 busy:152ms unacked:4 retrans:1/22 lost:1 sacked:2 rcv_space:14480 rcv_ssthresh:64088 notsent:109024 minrtt:0.12
```

### 目标 1000 rps

```text
TIME 2026-11-05T13:03:46.352892+08:00
CLOSE-WAIT 0      140456  192.168.0.35:8080   192.168.0.7:40402
cubic wscale:7,7 rto:1632 backoff:3 rtt:1.602/0.631 ato:40 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:1 ssthresh:4 bytes_sent:14725032 bytes_retrans:1282960 bytes_acked:13433384 bytes_received:4785 segs_out:10219 segs_in:4953 data_segs_out:10217 data_segs_in:52 send 7230961bps lastsnd:1612 lastrcv:3092 lastack:92 pacing_rate 86730928bps delivery_rate 31139784bps delivered:9326 busy:27048ms unacked:6 retrans:1/889 lost:3 sacked:3 rcv_space:14480 rcv_ssthresh:64088 notsent:131768 minrtt:0.066
```

### 目标 1200 rps

```text
TIME 2026-11-05T13:04:16.533922+08:00
ESTAB      0      12008   192.168.0.35:8080   192.168.0.7:53860
cubic wscale:7,7 rto:208 rtt:6.383/10.456 ato:84 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:1 ssthresh:2 bytes_sent:21807360 bytes_retrans:1882960 bytes_acked:19920056 bytes_received:6992 segs_out:15133 segs_in:7510 data_segs_out:15132 data_segs_in:76 send 1814821bps lastsnd:112 lastrcv:252 lastack:112 pacing_rate 6532584bps delivery_rate 242088bps delivered:13825 busy:46212ms unacked:3 retrans:1/1306 lost:2 sacked:1 rcv_space:14480 rcv_ssthresh:64088 notsent:7664 minrtt:0.128
```

## 文件和解释

- `ss-tin.log`：huawei 每秒 TCP 快照；`sar-dev.log`：网卡采样；`client/steps.csv`、`client/loadgen.log`：huawei2 原始结果。
- `Recv-Q`、`Send-Q` 是连接队列相关字节；`rtt` 是往返时间估计（毫秒）；`retrans:a/b` 是当前重传相关状态和该连接累计重传段数。
- 客户端在途上限为 256，出现未发送；高负载压测端 CPU 较高。发送平台和重传不能单独证明某一网卡的官方上限。
- 测试服务已停止；本机原有回环服务未停止。临时云安全组规则是否已删除需在控制台确认。
