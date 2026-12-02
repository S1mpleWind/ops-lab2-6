# O2 补测：ss -tin TCP 重传采样

本文件从同目录已保存的 `ss-tin.log` 中筛选，未重新运行压测，也未修改原始日志。时间为 2026-11-02 UTC+8；按 `client/steps.csv` 的阶段时间匹配，并跳过每阶段开始 5 秒。仅保留 A 的 8080 到 B 的连接。

| 阶段 | 目标 rps | 活动重传 socket 采样数 | 客户端超时 | 客户端未发送 |
|---:|---:|---:|---:|---:|
| 1 | 600 | 0 | 0 | 0 |
| 2 | 800 | 3227 | 86 | 1822 |
| 3 | 1000 | 3725 | 104 | 8431 |
| 4 | 1200 | 3769 | 99 | 14372 |

以上数字为逐秒快照中符合条件的 socket 观测次数，同一连接可重复计数，不是重传数据包总数或独立连接数。此处沿用原分析脚本 `analyze-confirm.py` 的统计口径。

## 原始输出摘录

### 第 1 阶段：目标 600 rps

```text
TIME 2026-11-02T20:25:17.765276+08:00
ESTAB 0      0       192.168.0.35:8080   192.168.0.7:34734
cubic wscale:7,7 rto:204 rtt:0.161/0.045 ato:40 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:88 ssthresh:86 bytes_sent:86581696 bytes_retrans:296840 bytes_acked:86284856 bytes_received:30268 segs_out:60085 segs_in:3564 data_segs_out:60084 data_segs_in:329 send 6331627329bps lastsnd:104 lastrcv:104 lastack:104 pacing_rate 7574429720bps delivery_rate 7178816896bps delivered:59880 busy:368ms retrans:0/205 reordering:56 rcv_space:14480 rcv_ssthresh:64088 minrtt:0.066
```

### 第 2 阶段：目标 800 rps

```text
TIME 2026-11-02T20:25:48.894544+08:00
ESTAB 0      136536  192.168.0.35:8080   192.168.0.7:47444
cubic wscale:7,7 rto:204 rtt:0.404/0.335 ato:40 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:1 ssthresh:2 bytes_sent:148648 bytes_retrans:18576 bytes_acked:125728 bytes_received:92 segs_out:104 segs_in:54 data_segs_out:103 data_segs_in:1 send 28673267bps lastsnd:168 lastrcv:172 lastack:168 pacing_rate 103191832bps delivery_rate 59102040bps delivered:89 busy:172ms unacked:3 retrans:1/13 lost:2 sacked:1 reordering:56 rcv_space:14480 rcv_ssthresh:64088 notsent:132192 minrtt:0.134
```

### 第 3 阶段：目标 1000 rps

```text
TIME 2026-11-02T20:26:17.124889+08:00
ESTAB    0      226064  192.168.0.35:8080   192.168.0.7:47444
cubic wscale:7,7 rto:408 backoff:1 rtt:1.803/0.602 ato:68 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:1 ssthresh:2 bytes_sent:36680192 bytes_retrans:2283064 bytes_acked:34392784 bytes_received:12144 segs_out:25454 segs_in:11497 data_segs_out:25453 data_segs_in:132 send 6424847bps lastsnd:364 lastrcv:592 lastack:576 pacing_rate 23118224bps delivery_rate 10379928bps delivered:23869 busy:27472ms unacked:3 retrans:1/1583 lost:2 sacked:1 reordering:56 rcv_space:14480 rcv_ssthresh:64088 notsent:221720 minrtt:0.067
```

### 第 4 阶段：目标 1200 rps

```text
TIME 2026-11-02T20:26:47.368857+08:00
ESTAB 0      156808  192.168.0.35:8080   192.168.0.7:47444
cubic wscale:7,7 rto:204 rtt:1.998/1.643 ato:84 mss:1448 pmtu:1500 rcvmss:536 advmss:1448 cwnd:2 ssthresh:2 bytes_sent:74075800 bytes_retrans:4725408 bytes_acked:69343152 bytes_received:24380 segs_out:51403 segs_in:23241 data_segs_out:51402 data_segs_in:265 send 11595596bps lastsnd:188 lastrcv:228 lastack:188 pacing_rate 27829424bps delivery_rate 20612096bps delivered:48125 busy:57352ms unacked:5 retrans:1/3276 lost:1 sacked:3 reordering:56 rcv_space:14480 rcv_ssthresh:64088 notsent:149568 minrtt:0.067
```

## 读法与限制

- `ss -tin`：`-t` 为 TCP，`-i` 为 TCP 详细信息，`-n` 为数字地址和端口。输出是当时活跃连接的快照。
- `Recv-Q` / `Send-Q` 为该连接接收和发送队列相关字节数；`rtt` 为 TCP 往返时间估计，单位毫秒；`cwnd` 为拥塞窗口，单位按 TCP 段计。
- `retrans:a/b` 的前项是当前未确认的重传相关数量，后项是此连接累计重传段数；它们是连接级瞬时/累计信息，不应将不同快照的累计数相加。
- 600 rps 阶段原分析未观测到前项大于 0 的样本，不证明完全没有重传；高负载阶段观察数增加，也不能单凭它断定是哪块网卡或哪个网络环节造成。
- 结合 `sar-dev.log`、`client/steps.csv`、`client/loadgen.log` 和 `analysis-confirm.json` 阅读。原始脚本最初筛选到 B 的所有 TCP 连接；本摘要只摘录 A:8080 的业务连接。
