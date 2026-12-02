# 实验 2 记录：第 6 组

仓库：<https://github.com/S1mpleWind/ops-lab2-6>。我们在华为云 Linux 主机上完成实验并记录实测结果。原始 `steps.csv`、资源日志与 metrics 快照不修改；`red.csv/use.csv` 由官方脚本查询生成。表格全部由 `scripts/table.sh` 输出。计算过程见 `analysis/calculations.json`，自动化过程见 `analysis/experiment-driver.log` 及执行脚本。

预测原文在 `runs/predictions/`，均在相应测量之前写入当时的 LAB2.md；最终整理只重排位置，原预测保留，不以实测回填预测。任务0为指导书要求单独采集的基线，其余正式负载均由未改动的 `scripts/run.sh` 采集。阶段默认30秒，查询去掉前5秒。


报告与指导书填写项对应如下（各节保留实测值、数据出处和适用条件）：

| 报告节号 | 指导书填写内容 |
|---|---|
| 1 | 基本信息 |
| 2 | Task 0 基线 |
| 3 | Task 1 指标流水线 |
| 4.1–4.4 | Task 2 读路径：预测、R1、剖析、R2 |
| 5.1–5.5 | Task 3 写路径：W1/W2预测与三种提交方式 |
| 6 | 四道分析题 |
| 7 | O1–O4 |
| 8 | 成员分工 |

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

```text
2026-10-26T14:56:44+08:00
Architecture:                            x86_64
CPU op-mode(s):                          32-bit, 64-bit
Address sizes:                           42 bits physical, 48 bits virtual
Byte Order:                              Little Endian
CPU(s):                                  2
On-line CPU(s) list:                     0,1
Vendor ID:                               GenuineIntel
Model name:                              Intel(R) Xeon(R) Platinum 8378C CPU @ 2.80GHz
CPU family:                              6
Model:                                   106
Thread(s) per core:                      2
Core(s) per socket:                      1
Socket(s):                               1
Stepping:                                6
BogoMIPS:                                5600.00
Flags:                                   fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ss ht syscall nx pdpe1gb rdtscp lm constant_tsc rep_good nopl xtopology nonstop_tsc cpuid tsc_known_freq pni pclmulqdq ssse3 fma cx16 pcid sse4_1 sse4_2 x2apic movbe popcnt tsc_deadline_timer aes xsave avx f16c rdrand hypervisor lahf_lm abm 3dnowprefetch cpuid_fault invpcid_single ssbd ibrs ibpb stibp ibrs_enhanced fsgsbase tsc_adjust bmi1 avx2 smep bmi2 erms invpcid avx512f avx512dq rdseed adx smap avx512ifma clflushopt clwb avx512cd sha_ni avx512bw avx512vl xsaveopt xsavec xgetbv1 xsaves wbnoinvd arat avx512vbmi umip avx512_vbmi2 gfni vaes vpclmulqdq avx512_vnni avx512_bitalg avx512_vpopcntdq fsrm md_clear arch_capabilities
Hypervisor vendor:                       KVM
Virtualization type:                     full
L1d cache:                               48 KiB (1 instance)
L1i cache:                               32 KiB (1 instance)
L2 cache:                                1.3 MiB (1 instance)
L3 cache:                                57 MiB (1 instance)
NUMA node(s):                            1
NUMA node0 CPU(s):                       0,1
Vulnerability Gather data sampling:      Unknown: Dependent on hypervisor status
Vulnerability Indirect target selection: Mitigation; Aligned branch/return thunks
Vulnerability Itlb multihit:             Not affected
Vulnerability L1tf:                      Not affected
Vulnerability Mds:                       Not affected
Vulnerability Meltdown:                  Not affected
Vulnerability Mmio stale data:           Vulnerable: Clear CPU buffers attempted, no microcode; SMT Host state unknown
Vulnerability Reg file data sampling:    Not affected
Vulnerability Retbleed:                  Not affected
Vulnerability Spec rstack overflow:      Not affected
Vulnerability Spec store bypass:         Mitigation; Speculative Store Bypass disabled via prctl and seccomp
Vulnerability Spectre v1:                Mitigation; usercopy/swapgs barriers and __user pointer sanitization
Vulnerability Spectre v2:                Mitigation; Enhanced / Automatic IBRS; IBPB conditional; PBRSB-eIBRS SW sequence; BHI SW loop, KVM SW loop
Vulnerability Srbds:                     Not affected
Vulnerability Tsa:                       Not affected
Vulnerability Tsx async abort:           Not affected
Vulnerability Vmscape:                   Not affected
CPU NODE SOCKET CORE L1d:L1i:L2:L3 ONLINE
  0    0      0    0 0:0:0:0          yes
  1    0      0    0 0:0:0:0          yes
               total        used        free      shared  buff/cache   available
Mem:            3719         428         344           2        2946        2998
Swap:              0           0           0
5.15.0-186-generic
PRETTY_NAME="Ubuntu 22.04.5 LTS"
NAME="Ubuntu"
VERSION_ID="22.04"
VERSION="22.04.5 LTS (Jammy Jellyfish)"
VERSION_CODENAME=jammy
ID=ubuntu
ID_LIKE=debian
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=jammy
TARGET SOURCE    FSTYPE OPTIONS
/      /dev/vda1 ext4   rw,relatime
NAME   MAJ:MIN RM   SIZE RO TYPE MOUNTPOINTS
loop0    7:0    0    62M  1 loop /snap/core20/1587
loop1    7:1    0  79.9M  1 loop /snap/lxd/22923
loop3    7:3    0  63.8M  1 loop /snap/core20/2922
loop4    7:4    0    74M  1 loop /snap/core22/2955
loop5    7:5    0 115.2M  1 loop /snap/lxd/40911
loop6    7:6    0  44.7M  1 loop /snap/snapd/28254
vda    252:0    0    40G  0 disk
└─vda1 252:1    0    40G  0 part /
vdb    252:16   0   100G  0 disk
go version go1.26.0 linux/amd64
```

## 2. 任务0：基线

连续三次 `bin/enrolld -bench-fsync 2000`（`runs/t0-baseline/fsync-three.txt`）：

```text
fsync 次数 2000，总耗时 2.55 s，数据目录 data
fsync 耗时（毫秒）：mean 1.271  p50 1.193  p90 1.407  p99 3.387  max 12.300
按平均值推算，一个写者串行 fsync 每秒最多约 787 次（= 1000 / 1.271）
fsync 次数 2000，总耗时 2.50 s，数据目录 data
fsync 耗时（毫秒）：mean 1.245  p50 1.174  p90 1.412  p99 2.715  max 5.344
按平均值推算，一个写者串行 fsync 每秒最多约 803 次（= 1000 / 1.245）
fsync 次数 2000，总耗时 2.52 s，数据目录 data
fsync 耗时（毫秒）：mean 1.257  p50 1.170  p90 1.414  p99 3.481  max 6.127
按平均值推算，一个写者串行 fsync 每秒最多约 795 次（= 1000 / 1.257）
```
三次均值的算术平均=1.257667ms，推算串行上限=795.123次/秒；最快与最慢平均耗时相差2.09%。以下为原始日志典型秒，排除开机以来平均行；fsync观察命令及时间见 `runs/t0-baseline/fsync-observation.txt`。

| 工具与列 | 空载典型值 | fsync期间典型值 | 含义 |
|---|---|---|---|
| vmstat r,b | 0, 0 | 0, 1 | 可运行任务数、不可中断等待任务数 |
| vmstat us,sy,id,wa,st | 0, 0, 100, 0, 0 | 1, 2, 50, 48, 0 | 用户CPU、内核CPU、空闲、I/O等待、被宿主机抢走时间（%） |
| iostat w/s,wkB/s | 0.00, 0.00 | 2414.00, 13136.00 | 每秒完成写I/O、每秒写KiB |
| iostat w_await,f/s,f_await | 0.00, 0.00, 0.00 | 0.40, 1602.00, 0.04 | 写I/O平均等待ms、每秒flush、flush平均等待ms |
| iostat aqu-sz,%util | 0.00, 0.00 | 1.04, 100.40 | 平均I/O队列长度、设备有I/O的时间比例 |

fsync时CPU用户态与内核态占用较低，wa升高且b出现非零，说明主要在等I/O；高wa不表示CPU在执行计算。vmstat与iostat按各自秒采样，典型行不要求恰好同一秒；原始全量日志保留，具体读数可核对。

## 3. 任务1：指标流水线

`runs/t0-baseline/targets.json` 两个目标均为up。四条查询与部署文件一致：

```promql
server_rps   sum(rate(http_requests_total{route="${route}"}[${window}]))
server_error_rate   (sum(rate(http_requests_total{route="${route}",code=~"5.."}[${window}])) or vector(0)) / sum(rate(http_requests_total{route="${route}"}[${window}]))
server_p99_ms   1000 * histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{route="${route}"}[${window}])))
server_slo_good   sum(rate(http_request_duration_seconds_bucket{route="${route}",code="200",le="${slo}"}[${window}])) / sum(rate(http_requests_total{route="${route}"}[${window}]))
```
| step | target_rps | ok_rps | mean_ms | p99_ms | server_rps | server_mean_ms | server_p99_ms | cpu_ms_per_req | db_query_mean_ms |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.0 | - | - | - | - | - | - | NaN |
| 2 | 50 | 50.5 | 11.38 | 12.70 | 51.6667 | 10.6763 | 19.9 | 0.480913 | 10.2746 |
| 3 | 100 | 97.8 | 11.54 | 15.33 | 95.75 | 10.8466 | 19.9043 | 0.475573 | 10.4035 |
| all | - | 74.2 | 11.48 | 14.30 | - | - | - | - | - |

100rps阶段实际连接占用=10.4035ms，每请求CPU=0.475573ms；来源 `runs/t1-light/red.csv` 第3阶段。服务端直方图为累计桶，+Inf等于count，sum为耗时之和；空载分母为0得到空值属于预期。

## 4. 任务2：读路径

### 4.1 R1测量前预测

```text
2026-10-26T15:01:13+0800
依据 t1-light/red.csv 的100 rps阶段：连接占用 10.4035 ms，CPU 0.475573 ms/请求；池上限4/(db/1000)=384.486 rps，CPU上限=2102.727 rps。预测连接池先饱和，约0.8倍池上限即 307.6 rps 起 p99 超50ms（泊松到达导致排队）。R1 rates=77,154,231,269,308,346,384,423,461。
```

### 4.2 R1：pool=4

来源：`runs/r1-pool4/`。

| step | target_rps | ok_rps | error_rate | p99_ms | server_p99_ms | server_mean_ms | inflight_avg | cpu_ms_per_req | pool_in_use_avg | pool_wait_p99_ms | sched_wait_p99_ms | svc_cpu_busy | procs_running_avg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 77 | 79.0 | 0.0000 | 13.20 | 19.9 | 10.7767 | 0.68 | 0.482637 | 0.68 | 1.166 | 0.48777 | 0.041 | 2.8 |
| 2 | 154 | 152.8 | 0.0000 | 18.28 | 19.9296 | 11.16 | 2.28 | 0.47229 | 2.08 | 7.77154 | 0.490425 | 0.085 | 2.6 |
| 3 | 231 | 230.8 | 0.0000 | 22.61 | 33.3091 | 11.9508 | 2.24 | 0.468305 | 2.16 | 13.1933 | 0.490134 | 0.104 | 3.4 |
| 4 | 269 | 273.9 | 0.0000 | 31.50 | 47.0827 | 13.8333 | 3.64 | 0.465248 | 2.6 | 21.3971 | 0.489869 | 0.1315 | 3.2 |
| 5 | 308 | 312.3 | 0.0000 | 46.94 | 49.3971 | 16.2368 | 5.12 | 0.459892 | 3.28 | 44.8654 | 0.488649 | 0.134 | 3.6 |
| 6 | 346 | 341.9 | 0.0000 | 63.86 | 88.0951 | 21.9899 | 7.84 | 0.454495 | 3.64 | 71.3125 | 0.488038 | 0.151 | 3.4 |
| 7 | 384 | 384.8 | 0.0062 | 1008.04 | 1534.46 | 548.287 | 209.16 | 0.450709 | 4 | 994.15 | 0.490165 | 0.1615 | 3.4 |
| 8 | 423 | 373.6 | 0.1076 | 1011.87 | 1982.69 | 998.071 | 414.36 | 0.438631 | 4 | 1906.06 | 0.490195 | 0.1815 | 3.8 |
| 9 | 461 | 375.1 | 0.1890 | 1012.00 | 1987.14 | 1002.29 | 463.28 | 0.439345 | 4 | 1948.02 | 0.493534 | 0.2145 | 3.6 |
| all | - | 280.5 | 0.0507 | 1011.20 | - | - | - | - | - | - | - | - | - |

最高成功吞吐=384.8rps（第7阶段）；客户端p99首次超过50ms在第6阶段，目标346rps。最高目标461rps已超过预测池上限384.486rps；是否饱和同时核对池占用与等待，而非只看目标到达率。

### 4.3 CPU剖析与拆分

在约0.8倍池上限采集20秒；辅助负载40秒，完整参数、客户端结果见 `runs/r1-pool4/profile-loadgen.log`、`profile-steps.csv`；原始剖析为 `cpu.pprof`。

```text
File: enrolld
Build ID: 02335bf76259e967bc5809fa0dd663f778f14f99
Type: cpu
Time: 2026-10-26 15:05:56 CST
Duration: 20s, Total samples = 2430ms (12.15%)
Showing nodes accounting for 2360ms, 97.12% of 2430ms total
Dropped 49 nodes (cum <= 12.15ms)
Showing top 15 nodes out of 31
      flat  flat%   sum%        cum   cum%
    2250ms 92.59% 92.59%     2250ms 92.59%  main.spin (inline)
     110ms  4.53% 97.12%      110ms  4.53%  internal/runtime/syscall/linux.Syscall6
         0     0% 97.12%       30ms  1.23%  bufio.(*Reader).Peek
         0     0% 97.12%       30ms  1.23%  bufio.(*Reader).fill
         0     0% 97.12%       80ms  3.29%  bufio.(*Writer).Flush
         0     0% 97.12%       30ms  1.23%  internal/poll.(*FD).Read
         0     0% 97.12%       80ms  3.29%  internal/poll.(*FD).Write
         0     0% 97.12%      110ms  4.53%  internal/poll.ignoringEINTRIO (inline)
         0     0% 97.12%     2260ms 93.00%  main.(*server).handleCourse
         0     0% 97.12%     2260ms 93.00%  main.(*server).instrument.func1
         0     0% 97.12%       30ms  1.23%  net.(*conn).Read
         0     0% 97.12%       80ms  3.29%  net.(*conn).Write
         0     0% 97.12%       30ms  1.23%  net.(*netFD).Read
         0     0% 97.12%       80ms  3.29%  net.(*netFD).Write
         0     0% 97.12%     2260ms 93.00%  net/http.(*ServeMux).ServeHTTP
```

按pprof **flat**占比，main.spin=92.59%。取R1第6阶段CPU=0.454495ms/请求，近似拆为spin=0.420817ms、其余=0.033678ms。该拆分将约0.8倍负载剖析时比例应用于约0.9倍负载阶段，是估计，不是逐请求追踪；其余包括HTTP读写、系统调用、运行时调度及指标埋点。

### 4.4 R2预测与实测

```text
2026-10-26T15:06:26+0800
选取 R1 第6阶段（低于0.9倍池上限），CPU=0.454495ms/请求，C=1000/0.454495=2200.244rps；P2=ceil(2*C*10.4035/1000)=46。预测CPU先饱和；R2 rates=660,1320,1760,1980,2200,2420,2750,3300。
```

来源：`runs/r2-pool46/`。

| step | target_rps | ok_rps | error_rate | p99_ms | server_p99_ms | inflight_avg | cpu_cores | cpu_ms_per_req | cpu_wait_threads | sched_wait_p99_ms | pool_in_use_avg | svc_cpu_busy | procs_running_avg | cpu_psi_some |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 660 | 666.5 | 0.0000 | 13.51 | 19.9006 | 7.08 | 0.292553 | 0.440343 | 0.264759 | 0.531324 | 7.08 | 0.2995 | 4.2 | 0.22997 |
| 2 | 1320 | 1321.5 | 0.0000 | 13.80 | 19.9 | 15.36 | 0.558254 | 0.42212 | 0.515996 | 1.42215 | 15.36 | 0.5365 | 3.8 | 0.456407 |
| 3 | 1760 | 1756.2 | 0.0000 | 15.85 | 19.9 | 18.72 | 0.729109 | 0.413825 | 0.687333 | 2.93448 | 18.72 | 0.7245 | 4 | 0.609037 |
| 4 | 1980 | 1971.3 | 0.0000 | 16.69 | 19.9 | 20.12 | 0.811876 | 0.410609 | 0.758787 | 4.05389 | 20.12 | 0.806 | 4.6 | 0.671936 |
| 5 | 2200 | 2195.6 | 0.0000 | 22.95 | 19.9024 | 21.56 | 0.896161 | 0.40767 | 0.823599 | 7.85832 | 21.56 | 0.886 | 4.4 | 0.722238 |
| 6 | 2420 | 2420.1 | 0.0000 | 77.61 | 19.9184 | 24.72 | 0.979481 | 0.4045 | 0.536024 | 41.3596 | 24.72 | 0.9815 | 5.2 | 0.441032 |
| 7 | 2750 | 500.2 | 0.8180 | 1991.73 | 1989.96 | 2393.5 | 0.0754254 | 0.42703 | 0.0123413 | 975.479 | 44 | 0.9995 | 4.2 | 0.199961 |
| all | - | 1547.3 | 0.1719 | 1522.84 | - | - | - | - | - | - | - | - | - | - |

最大成功吞吐2420.1rps，相对预测C=2200.244rps偏差9.99%。

R2在第7阶段目标2750rps时，成功比例不足一半而主动停止，因此原计划3300rps阶段未执行。第7阶段lag_p99=14.05ms有发送滞后警告，客户端精确延迟比较不可信；同时Prometheus在25秒窗口内仅成功抓取2次（共25次尝试，见 `analysis/r2-scrape-diagnostics.json`），故该行进程CPU=0.0754254核及RED指标受严重缺样影响，不能据此判断CPU空闲。节点指标svc_cpu_busy=0.9995仍显示整核满载。上限判断优先依据第6阶段完整25次抓取：cpu_cores=0.979481、svc_cpu_busy=0.9815，再结合第7阶段超时崩溃；不把第7阶段作为稳态容量或Little定律样本。

## 5. 任务3：写路径

全部采用SLO=20ms；同一主机、同一分核、请求体与阶段时长相同，重启前将旧enroll.log移入主机备份以从空文件开始。

### 5.1 W1预测

```text
2026-10-26T15:10:02+0800
三次fsync均值为1.257667ms，串行TPS预测1000/1.257667=795.123；pprof spin占比=92.59%；用R1非spin开销0.033678ms估计写CPU，达到上限需要0.027核，预测磁盘持久化串行路径先饱和。W1 rates=159,318,477,636,716,795,875,954。
```

预测中的spin比例来自4.3节pprof的flat占比92.59%。写路径与读路径非spin部分并不完全等价，此CPU预测仅用于判断是否可能先撞CPU，未用后续写路径测量倒改预测。

### 5.2 W1：each

| step | target_rps | ok_rps | error_rate | p99_ms | server_p99_ms | cpu_cores | fsync_per_s | fsync_mean_ms | batch_mean | svc_cpu_busy | cpu_iowait | disk_w_per_s | disk_w_await_ms | disk_f_per_s | disk_f_await_ms | disk_aqu_sz | disk_util |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 159 | 156.9 | 0.0000 | 5.41 | 4.94895 | 0.0142809 | 157.083 | 1.3168 | 1 | 0.0175 | 0.095 | 472.1 | 0.425545 | 313.9 | 0.0374323 | 0.21265 | 0.563 |
| 2 | 318 | 319.6 | 0.0000 | 7.24 | 8.22793 | 0.025992 | 318.292 | 1.27694 | 1 | 0.036 | 0.18225 | 947.6 | 0.412146 | 631.6 | 0.0377612 | 0.41475 | 0.8364 |
| 3 | 477 | 486.1 | 0.0000 | 10.89 | 9.94124 | 0.0380203 | 486.417 | 1.2618 | 1 | 0.042 | 0.27775 | 1465.9 | 0.408179 | 976.9 | 0.0351622 | 0.63275 | 0.943 |
| 4 | 636 | 633.6 | 0.0000 | 18.48 | 19.5238 | 0.0483978 | 633.917 | 1.25992 | 1 | 0.0535 | 0.35675 | 1909.45 | 0.411218 | 1265.2 | 0.0348166 | 0.82925 | 0.9836 |
| 5 | 716 | 714.6 | 0.0000 | 44.57 | 40.9804 | 0.0559008 | 710.292 | 1.23906 | 1 | 0.0465 | 0.39325 | 2128 | 0.400893 | 1417.8 | 0.0346311 | 0.9022 | 0.9944 |
| 6 | 795 | 792.6 | 0.0000 | 172.32 | 196.803 | 0.0629582 | 788.625 | 1.23331 | 1 | 0.057 | 0.43275 | 2367.8 | 0.398746 | 1577.35 | 0.035249 | 0.9998 | 1 |
| 7 | 875 | 501.0 | 0.4256 | 1982.13 | 4924.78 | 0.0816722 | 798.5 | 1.24583 | 1 | 0.0755 | 0.42525 | 2402.35 | 0.401544 | 1600.35 | 0.0353985 | 1.0213 | 0.999 |
| 8 | 954 | 0.0 | 1.0000 | - | 5000 | 0.112691 | 786.25 | 1.26486 | 1 | 0.1035 | 0.40725 | 2367.6 | 0.404988 | 1577.15 | 0.0358875 | 1.01545 | 0.9984 |
| all | - | 450.6 | 0.2686 | 1894.43 | - | - | - | - | - | - | - | - | - | - | - | - | - |

### 5.3 W2预测

```text
2026-10-26T15:14:09+0800
在预测W1上限795.123rps下，组提交预计吞吐接近到达率，batch约1.5–2，p99约10–20ms；到达密集时合并fsync，但低负载不主动等待凑批、收益有限。W2 rates=318,636,795,1193,1590,2385,3180。
```

### 5.4 W2：group

| step | target_rps | ok_rps | error_rate | p99_ms | server_p99_ms | cpu_cores | fsync_per_s | fsync_mean_ms | batch_mean | svc_cpu_busy | cpu_iowait | disk_w_per_s | disk_w_await_ms | disk_f_per_s | disk_f_await_ms | disk_aqu_sz | disk_util |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 318 | 317.4 | 0.0000 | 4.85 | 4.90892 | 0.0266511 | 289.625 | 1.27345 | 1.09107 | 0.024 | 0.16625 | 865.6 | 0.412257 | 576 | 0.0367188 | 0.37805 | 0.8096 |
| 2 | 636 | 645.2 | 0.0000 | 5.55 | 4.97445 | 0.045448 | 496.75 | 1.28021 | 1.30708 | 0.0485 | 0.28325 | 1495.5 | 0.414811 | 995.1 | 0.0374334 | 0.6576 | 0.968 |
| 3 | 795 | 794.7 | 0.0000 | 5.78 | 4.9601 | 0.0504809 | 567.792 | 1.24059 | 1.39862 | 0.05 | 0.311 | 1705.2 | 0.400041 | 1136.5 | 0.0345799 | 0.72145 | 0.9852 |
| 4 | 1193 | 1184.9 | 0.0000 | 5.48 | 4.97625 | 0.065174 | 687.917 | 1.2359 | 1.71757 | 0.0715 | 0.37125 | 2065.1 | 0.40124 | 1375.55 | 0.0342772 | 0.87575 | 0.9978 |
| 5 | 1590 | 1590.9 | 0.0000 | 5.68 | 4.99165 | 0.076161 | 753.417 | 1.22539 | 2.10989 | 0.0675 | 0.39975 | 2270.3 | 0.395476 | 1512.45 | 0.0335879 | 0.9486 | 0.9992 |
| 6 | 2385 | 2376.5 | 0.0000 | 5.96 | 4.9984 | 0.09886 | 783.75 | 1.24739 | 3.03083 | 0.095 | 0.41375 | 2346.25 | 0.403601 | 1562.15 | 0.0343437 | 1.0006 | 0.9988 |
| 7 | 3180 | 3176.3 | 0.0000 | 6.66 | 6.29639 | 0.117135 | 792.417 | 1.24145 | 4.00547 | 0.1265 | 0.40775 | 2377.95 | 0.400513 | 1580.6 | 0.0347969 | 1.0074 | 0.9974 |
| all | - | 1440.8 | 0.0000 | 5.99 | - | - | - | - | - | - | - | - | - | - | - | - | - |

### 5.5 W3：interval

| step | target_rps | ok_rps | error_rate | p99_ms | server_p99_ms | cpu_cores | fsync_per_s | fsync_mean_ms | batch_mean | svc_cpu_busy | cpu_iowait | disk_w_per_s | disk_w_await_ms | disk_f_per_s | disk_f_await_ms | disk_aqu_sz | disk_util |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 318 | 317.4 | 0.0000 | 1.16 | 0.99 | 0.0154052 | 1 | 1.9755 | 316.625 | 0.0195 | 0.001 | 3.65 | 0.575342 | 2 | 0.025 | 0.00225 | 0.008 |
| 2 | 1193 | 1198.8 | 0.0000 | 1.18 | 0.990034 | 0.0438741 | 1 | 2.43196 | 1199.58 | 0.043 | 0.00125 | 8.45 | 0.923077 | 2 | 0.05 | 0.00785 | 0.009 |
| 3 | 3180 | 3175.3 | 0.0000 | 1.29 | 0.990026 | 0.0900046 | 1 | 3.09776 | 3170.96 | 0.092 | 0.00125 | 4.45 | 0.88764 | 2 | 0.025 | 0.004 | 0.0092 |
| all | - | 1563.8 | 0.0000 | 1.26 | - | - | - | - | - | - | - | - | - | - | - | - | - |

W1第8阶段全部请求超时，没有成功样本，因此客户端延迟分位数为空；lag_p99=2.38ms出现发送滞后警告，不能用于精确延迟比较。原始输出完整保留。服务端仍可能继续处理客户端已放弃的写入，server_error_rate=0不表示客户端全部成功。

共同到达率对照（从上述官方表按target_rps关联，所有数值仍来自原CSV）：

|目标rps|each成功rps/p99ms/util|group成功rps/p99ms/util|group/each成功吞吐比|
|---|---|---|---|
|318|319.6/7.24/0.8364|317.4/4.85/0.8096|0.993|
|636|633.6/18.48/0.9836|645.2/5.55/0.968|1.018|
|795|792.6/172.32/1|794.7/5.78/0.9852|1.003|

低负载三模式同到达率对照：

目标318rps，each p99=7.24ms、interval p99=1.16ms，延迟比=6.241倍；吞吐各为319.6和317.4rps。低负载吞吐由到达率限制，不能把不同最高负载的吞吐比直接称作优化倍数。

组提交预测核对：在W1最高成功吞吐对应的共同目标795rps下，W2成功794.7rps、batch=1.39862、客户端p99=5.78ms。吞吐接近到达率的预测成立，batch比预测1.5–2略小，尾延迟也低于预测10–20ms；原因是后台及时处理、积压较小而不主动等凑批。

## 6. 数据与分析

> 原模板要求：每题先列出所用数据（引用上面的表或 `runs/` 中的文件），再写结论，并说明结论的成立条件；每题 300～600 字。

以下推导数值和所用原始列均见 `analysis/calculations.json` 及所引CSV；条件限定为本台云主机、单进程、回环请求及模拟数据库。

### 问题1：上限由什么决定

> **原题：** **问题 1：上限由什么决定。** 按 L-07 第 25 页资源账的格式，为 enrolld 的读路径编制一份资源账：资源、每个请求占用（实测）、容量、推算的上限、实测的最大吞吐量、饱和观测项。预测与实测相差多少，差异来自何处？`cpu_ms_per_req` 随负载如何变化，原因是什么？这对“在低负载下测量每请求开销，再推算上限”的做法意味着什么？`db_query_mean_ms` 为什么大于 `-db-ms`？以“p99 ≤ 50 ms”为目标，R1 能承受的最大阶段相当于上限的多少比例？与 L-07 第 6 页“容量 = 上限 × 0.7”比较，为什么尚未达到上限延迟就已上升？R2 调大连接池后，瓶颈转移到了哪个资源？

**本组数据与分析：**

| 资源 | 每请求占用 | 容量 | 预测上限rps | 实测最高成功rps | 饱和证据 |
|---|---|---|---|---|---|
| 连接池R1 | 10.4035ms | 4个 | 384.486 | 384.8 | pool_in_use_avg、pool_wait_p99_ms |
| CPU R2 | 0.454495ms | 1逻辑核 | 2200.244 | 2420.1 | cpu_cores、调度等待、p99 |

数据取第3、4节及 `runs/r1-pool4/red.csv`、`runs/r2-pool46/red.csv`。R1最高成功吞吐384.8rps，比池预测384.5rps差0.1%；R2最高2420.1rps，与CPU预测差10.0%。低负载CPU开销0.475573ms，R1高负载阶段为0.450709ms，并非固定常数；唤醒、节能状态、缓存局部性和运行时成本随并发变化，低负载推算可能偏保守，也会受超线程竞争影响。连接占用大于10ms，是定时器与恢复执行的调度延迟，CPU过载后更明显。以客户端p99≤50ms且无错误计，R1最高合格阶段为目标308rps，约预测上限的80.1%。0.7是容量预留经验值，泊松到达的短时波动可在平均利用率未满时排队。增大连接池后，连接名额约束放宽，CPU与Go调度成为下一处限制；模拟数据库不消耗CPU，结论不代表真实数据库扩大连接后仍不变慢。

资源账的上限应取各条约束中的最小值，但对外容量还必须受成功率和尾延迟目标约束。一次提高连接池只能解除该项限制，不能增加处理器能力；因此调参之后必须重新测量，而不能把池大小增加比例当成吞吐提升比例。

### 问题2：利用率不等于饱和

> **原题：** **问题 2：利用率不等于饱和。** R1 达到上限时，enrolld 所在核的 CPU 利用率是多少？哪个数值最先表明资源已经饱和？R2 中 CPU 利用率接近 100% 时，内核层的 `procs_running_avg`、`cpu_psi_some`、`cpu_wait_threads` 和 Go 运行时层的 `sched_wait_p99_ms` 分别如何变化？为什么内核层几乎观察不到排队，排队发生在哪里？这与 L-06 第 16、17 页 Tomcat 的线程池有何相同之处？最后用 Little's Law 核对：从 R1 选取三个阶段，用 `server_rps × server_mean_ms` 计算在途请求数，并与 `inflight_avg` 比较；W 为什么必须用平均值而不能用 p99？哪个阶段不一致，原因是什么？

**本组数据与分析：**

Little定律核对（同一阶段去掉前5秒；L=server_rps×server_mean_ms/1000）：

|阶段|server_rps|server_mean_ms|L计算|inflight_avg|
|---|---|---|---|---|
|1|80.5833|10.7767|0.868|0.68|
|5|313.667|16.2368|5.093|5.12|
|9|461.542|1002.29|462.599|463.28|

证据取R1、R2的red/use.csv及上表。R1最高吞吐阶段服务核利用率16.2%，池占用4/4，等池p99为994.15ms；先出现的是连接等待，CPU未必忙满。R2高吞吐阶段CPU=0.979481核，内核等待线程=0.536024，运行队列=5.2，PSI=0.441032，Go调度p99=41.3596ms。GOMAXPROCS=1时，大量goroutine可在Go运行队列等待，未形成同等数量的内核可运行线程；因此不能要求每个内核指标都随请求队列同比增长。本机两个超线程共享物理核，PSI还包含监控与压测争用，不能全归因于服务。与Tomcat相同的是有限执行容量满后请求排队，不同的是排队对象从平台线程变为goroutine。Little定律要求稳态和平均停留时间，p99不是总停留时间除以请求数，不能代入。低并发时1秒采样漏掉短请求会偏差；过载阶段窗口两端有未完成请求与跨阶段积压，也不满足稳定流量守恒，计算L和采样L不一致不意味着定律失效。

本机内核层并非完全没有排队：R2第6阶段cpu_wait_threads=0.536024、procs_running_avg=5.2、cpu_psi_some=0.441032，不能机械照抄“内核几乎观察不到”的预期。Linux调度、运行时系统线程和同核其他任务均会产生内核等待；观察到的事实是请求数量级的积压主要体现在Go调度与在途数，内核队列仅为几个任务。

### 问题3：持久性以延迟为代价

> **原题：** **问题 3：持久性以延迟为代价。** W1 实测的最大 TPS 与 1000 ÷ fsync 平均耗时相比如何？W1 达到上限时 CPU、内存、磁盘的指标各是多少，哪几列表明磁盘饱和？应用测得的 `fsync_mean_ms` 与 `disk_w_await_ms`、`disk_f_await_ms` 为什么不同？一次 fsync 大约对应几次写和几次 flush？W1 与 W2 在 `disk_util` 相近时吞吐量相差多少，`%util` 接近 100% 能否说明磁盘已经饱和？组提交的 `batch_mean` 如何随负载变化，低负载时是否有收益，本组的预测是否正确？W3 快了多少，代价是什么？选课记录应采用哪一种方式，在什么条件下 interval 可以接受？

**本组数据与分析：**

证据为5.2～5.5表、对应red/use.csv。W1最大TPS=792.6，相对基线预测795.1差-0.3%；该阶段CPU=0.0629582核、可用内存=2900.43MiB、I/O等待=0.43275、disk_util=1、队列=0.9998，需连同fsync耗时和吞吐平台判断串行提交受限。应用fsync平均1.23331ms，写await=0.398746ms、flush await=0.035249ms：前者包住文件系统与多个块层动作，后两者逐个设备请求计时，不能直接相等。该阶段每fsync约对应3.00次写、2.00次flush，含后台写入噪声。W2最高吞吐3176.3，batch=4.00547；应比较共同到达率及相近util，不能只比较两个最高负载。group在积压时合并记录减少每条的fsync成本，低负载batch接近1则收益小。util是设备非空闲时间，并不表示并行盘已耗尽全部能力。W3最高3175.3rps、p99=1.29ms，快的代价是确认时数据仍在页缓存；通常有约1秒丢失窗口，但调度、慢盘可能延长。选课应采用each或group保证返回前落盘；只有业务接受已确认记录丢失、具备重试与对账时才考虑interval。

以相近磁盘util作容量对照：each第6阶段util=1、成功吞吐792.6；group第7阶段util=0.9974、成功吞吐3176.3，约为4.007倍。二者到达率不同，这是util近似相同条件下的已验证能力比较，不能代替共同到达率的延迟对照。

### 问题4：延迟的测量位置与方法

> **原题：** **问题 4：延迟数值的测量位置与方法。** 同一阶段中，客户端与服务端的平均值、p99 各相差多少？列出只计入客户端的时间组成。找出一个服务端 p99 大于客户端 p99 的阶段，并解释原因（L-08 第 10 页）。比较服务端的 `server_slo_good` 与客户端的 `slo_good`；若存在过载阶段，二者为何相差很大？SLI 应在何处测量（L-08 第 19 页）？用 R1 的 `steps.csv`，将各阶段的 p99 求平均，与 `all` 行的 p99 比较，说明百分位数为什么不能平均，以及正确的合并方法。最后计算错误预算：SLO 为“30 天内 99% 的读请求在 50 ms 内成功返回”，若 R1 中第一个不达标阶段的负载持续下去，燃烧率是多少，30 天的预算多久耗尽（L-08 第 21 页）？

**本组数据与分析：**

证据为R1 steps/red.csv。第1阶段客户端均值11.45ms、服务端均值10.7767ms，差0.673ms；客户端p99=13.20ms、服务端p99=19.9ms。客户端包含计划发送到实际发送的滞后、连接/内核/网络、进入handler前Go调度以及读取响应体；服务端只包handler。服务端p99反而更高，是累计桶内线性插值、采样窗口和样本集合差异，并不证明服务端真实逐请求耗时更长。过载时客户端SLI把超时和非2xx计为坏，服务端只看到已完成handler请求，且不含进入handler前等待，因此服务端代理SLI可能过于乐观；承诺应尽量在用户或网关侧衡量。各阶段p99算术平均=358.700ms，而all行p99=1011.200ms，不能平均分位数；正确做法是合并原始样本排序，或先合并同桶边界的桶计数再估分位数。以第6阶段首个未达到99%目标的客户端slo_good=0.9650计，燃烧率=(1-good)/0.01=3.500倍，30天预算按同等流量与坏请求比例持续约205.714小时耗尽。此换算假设评估期请求量分布相近；只看一小段突发不能断言整月预算必定如此消耗。

本组R1第7阶段服务端SLI为0.0122482、客户端为0.0518，服务端反而更低：服务查询排除阶段前5秒，客户端覆盖全阶段，且按发送批次归属请求；过载爬升时两者窗口与完成集合不同，差异方向不固定。

## 7. 选做记录

| 选做 | 完成情况 | 证据与结论 |
|---|---|---|
| O1 内存与 GC | 已完成云主机测量 | `runs/o1-gc100/`、`runs/o1-gc400/`；提高 GOGC 后本次 GC 次数和 CPU 消耗降低，RSS 上升。 |
| O2 同 VPC 网络 | 已完成两台云主机测量和补测 | `runs/o2-vpc-20261102/`、`runs/o2-vpc-confirm-20261102/`；本次观察到约 1.67 Gbit/s 端到端发送平台，存在压测端和在途上限限制。 |
| O3 告警与看板 | 已完成规则、看板和触发验证 | `deploy/rules.yml`、`consoles/enrolld.html`、`runs/o3-burn-overload/alerts-firing.json`。 |
| O4 迁移 IssueScope | RED 埋点和 WSL 本地测量已完成；云主机正式容量测量待复测 | [O4 完整记录](supplements/issuescope-o4/docs/lab2/O4.md)；已建立单核 CPU 资源账，WSL 数据不能作为课程要求的正式云主机容量数据。 |

### O1：内存与GC

```text
2026-10-26T15:19:23+0800
相同100rps、每请求分配4MB，GOGC=400预计降低GC次数及GC CPU，但提高RSS；p99可能改善，也可能受CPU与GC节奏影响。各运行2个30秒阶段。
```

两次均为100rps、每请求4MB、2×30s，分核与服务其他参数相同。counter差值来自各目录metrics-start/end，最大RSS查询及响应保存在rss-max-query.json。

|GOGC|GC次数增量|GC CPU秒增量|结束RSS MiB|窗口最大RSS MiB|客户端all p99 ms|all ok_rps|
|---|---|---|---|---|---|---|
|100|5989.0|1.017896|9.90625|12.726562|3.47|99.8|
|400|1497.0|0.332058|24.9375|24.929688|1.93|99.8|

本次GOGC400相对100：GC次数变化-4492次，GC CPU变化-0.685838秒，窗口最大RSS变化12.203MiB，客户端p99变化-1.540ms。结束RSS受采样时处于哪一轮回收影响，因此同时报告窗口最大值。

提高GOGC会允许相对于存活堆更大的分配空间，通常减少GC频率，以更高内存占用换取更少回收工作；是否降低尾延迟应以本次p99比较，而非先验保证。RSS不仅含Go堆，也含运行时、栈和驻留页；GC CPU估计与进程CPU不是同一口径。窗口最大RSS是每秒抓取样本的最大值，结束快照稍晚于阶段末，因此可能略高于窗口采样最大值。与L-06第12页JVM“堆越大越好不成立”一致：堆、回收频率、停顿和内存预算需一起权衡。本次仅60秒、单一分配模式，不能推广到长期服务或其他回收器。

### O3：燃烧率告警与三行九格看板

```text
2026-10-26T15:21:31+0800
读路径SLO=99%请求成功且≤50ms；错误预算1%。以连接池上限1.4倍过载，预期1m与5m燃烧率均超过14.4并持续30s而触发；预算约50小时耗尽。创建原生Prometheus三行九格console并保存各格API响应。
```

规则：`deploy/rules.yml`，`deploy/prometheus.yml` 通过rule_files引用。短/长窗口1m与5m均超14.4倍并持续30s触发，属于教学演示窗口；99% SLO的预算为1%，14.4倍对应约50小时耗尽30天预算。生产需评估5m/1h等窗口并配置通知路由，本实验只验证告警状态，不发送外部通知。

实际触发记录（完整API响应在 `runs/o3-burn-overload/alerts-firing.json`）：

```json
{
  "status": "success",
  "data": {
    "alerts": [
      {
        "labels": {
          "alertname": "EnrolldReadSLOBurnRateHigh",
          "severity": "warning"
        },
        "annotations": {
          "description": "Server-side proxy SLI: code=200 and duration <=50ms; verify user-side failures too.",
          "summary": "Read SLO error budget is burning above 14.4x"
        },
        "state": "firing",
        "activeAt": "2026-10-26T07:21:43.283539458Z",
        "value": "1e+02"
      }
    ]
  }
}
```

看板位于Prometheus原生console：`http://127.0.0.1:9090/consoles/enrolld.html`，通过SSH转发访问。页面源码 `consoles/enrolld.html`，九格查询说明 `deploy/dashboard.md`，每条API响应 `runs/o3-burn-overload/panel-*-query-*.json`。业务层未提供在线人数/总学生目标分母，采用已确认提交数等现有指标，不伪造缺失数据；无流量或无埋点的格显示无数据。每条曲线按独立标度显示，读数需按各查询量纲解释。

#### 九格查询明细

这是 Prometheus 原生 console 页面 `/consoles/enrolld.html`，通过同源 API 查询，无外部依赖。每5秒刷新，回看最近15分钟；无序列时显示“无数据”，不伪装为0。业务行按本示例实际埋点替代讲义中未实现的在线人数与完成率。

##### 1. 业务 · 读请求达标率（目标99%）

成功且≤50ms / 全部完成请求；服务端代理，不能替代用户侧SLI

```promql
sum(rate(http_request_duration_seconds_bucket{route="/api/courses/{id}",code="200",le="0.05"}[1m])) / sum(rate(http_requests_total{route="/api/courses/{id}"}[1m]))
```

```promql
vector(0.99)
```

##### 2. 业务 · 选课提交成功率

提交成功率；本示例无业务拒绝分类

```promql
(sum(rate(http_requests_total{route="/api/enroll",code="200"}[1m])) or vector(0)) / sum(rate(http_requests_total{route="/api/enroll"}[1m]))
```

##### 3. 业务 · 已确认选课记录

累计已确认提交量；示例未提供在线人数或10分钟完成目标分母，不能伪造

```promql
enroll_commits_total
```

##### 4. 服务 · QPS与5xx率

不同量纲分曲线读数，详情显示每条当前值

```promql
sum(rate(http_requests_total{route="/api/courses/{id}"}[1m]))
```

```promql
(sum(rate(http_requests_total{route="/api/courses/{id}",code=~"5.."}[1m])) or vector(0)) / sum(rate(http_requests_total{route="/api/courses/{id}"}[1m]))
```

##### 5. 服务 · p50与p99（ms）

直方图先聚合桶，再取分位数

```promql
1000 * histogram_quantile(0.5, sum by (le) (rate(http_request_duration_seconds_bucket{route="/api/courses/{id}"}[1m])))
```

```promql
1000 * histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{route="/api/courses/{id}"}[1m])))
```

##### 6. 服务 · 在途与连接池等待

在途请求（个）/连接池等待p99（ms）

```promql
http_inflight_requests{route="/api/courses/{id}"}
```

```promql
1000 * histogram_quantile(0.99, sum by (le)(rate(db_pool_wait_seconds_bucket[1m])))
```

##### 7. 资源 · CPU排队与可用内存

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

##### 8. 资源 · 磁盘等待与利用率

写await（ms）/磁盘util（比例）

```promql
1000 * rate(node_disk_write_time_seconds_total{device="vda"}[1m]) / rate(node_disk_writes_completed_total{device="vda"}[1m])
```

```promql
rate(node_disk_io_time_seconds_total{device="vda"}[1m])
```

##### 9. 资源 · 网络与连接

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


### O2：同一 VPC 的网络带宽测量

**测量环境。** 服务端 A（原 `huawei`）内网地址 `192.168.0.35`，压测端 B（`huawei2`）为 `192.168.0.7`；二者在同一 VPC，通过 `eth0` 互通，各为 2 vCPU、约 4 GiB 内存。`/sys/class/net/eth0/speed` 返回 -1，无法从网卡报告值获得云实例规格或承诺的内网速率。该结果只适用于此次实例、VPC、时间和请求。

服务端仅绑定 A 的内网地址和 8080，安全组按当时记录仅允许 B 的 `192.168.0.7/32`。请求真实 `GET /api/export?kb=256`，两次 `sample-bytes.txt` 均记录响应体为 262144 字节。压测采用示例 `loadgen`，泊松开环，每阶段 30 秒，超时 3 秒，在途上限 256；首轮负载 25、50、100、200、400、800 rps，补测 600、800、1000、1200 rps。两轮均在对应测量前将预测写入各自的 `prediction-before.txt`，原文保持不变。

**预测和计算。** 只算响应体时，每请求 256×1024×8 = 2,097,152 bit：600、800、1000、1200 请求/秒分别需约 1.258、1.678、2.097、2.517 Gbit/s。响应头、TCP/IP 包和重传会带来额外开销。服务端通过 `sar -n DEV 1` 测量网卡，`ss -tin` 记录 TCP，`/proc/<pid>/stat` 采集服务进程 CPU；客户端原始数据由 `loadgen` 产生，不使用单机 `scripts/run.sh`。

**分阶段结果。** 网卡速率是各阶段去掉前 5 秒后的 `eth0 txkB/s` 约 25 个一秒样本平均值，按每 KiB 1024 字节换算 Gbit/s；客户端成功吞吐和 p99 使用整个阶段。`error_rate` 仅按发送请求计算，`未发送/超时`另外列出；服务进程 CPU 不包含全部内核网络处理开销。

| 轮次 | 目标 rps | 成功 rps | 客户端 p99 ms | 超时 | 未发送 | 服务端发送 Gbit/s | 服务进程 CPU 核 | 压测机 CPU % | 有活动重传的 socket 采样数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 首轮 | 25 | 24.6 | 1.79 | 0 | 0 | 0.052 | 0.007 | 1 | 0 |
| 首轮 | 50 | 52.7 | 1.80 | 0 | 0 | 0.111 | 0.012 | 2 | 0 |
| 首轮 | 100 | 96.7 | 1.78 | 0 | 0 | 0.202 | 0.019 | 3 | 0 |
| 首轮 | 200 | 199.1 | 6.78 | 0 | 0 | 0.421 | 0.031 | 7 | 0 |
| 首轮 | 400 | 406.4 | 6.35 | 0 | 0 | 0.860 | 0.054 | 14 | 1 |
| 首轮 | 800 | 740.0 | 1846.27 | 74 | 1790 | 1.682 | 0.144 | 72 | 3278 |
| 补测 | 600 | 602.7 | 8.05 | 0 | 0 | 1.266 | 0.074 | 20 | 0 |
| 补测 | 800 | 739.0 | 1873.09 | 86 | 1822 | 1.681 | 0.129 | 70 | 3227 |
| 补测 | 1000 | 715.9 | 2007.25 | 104 | 8431 | 1.674 | 0.135 | 83 | 3725 |
| 补测 | 1200 | 715.9 | 1994.68 | 99 | 14372 | 1.674 | 0.131 | 83 | 3769 |

**观察与结论。** 补测 600 rps 阶段成功 602.7 rps、p99 为 8.05 ms，服务端平均发送约 1.266 Gbit/s，压测机 CPU 20%，未丢弃请求。升到 800 rps 后，平均发送约 1.681 Gbit/s，成功吞吐约 739 rps，p99 约 1.87 秒；1000 和 1200 rps 阶段平均发送分别约 1.674 和 1.674 Gbit/s，成功吞吐均约 716 rps，出现明显平台。`ss` 同时在大量采样中看到活动重传；其中数字是每秒采到的 socket 观察次数，同一连接可重复出现，不能作为不重复连接数或重传包总数。

因此可以报告**本次两机端到端实验观察到约 1.67 Gbit/s 的服务端网卡发送平台**，约对应 716–739 个成功响应/秒；这是包含重传及其他网络包的网卡速率，不是 256 KiB 有效载荷吞吐。600 rps 是本次最高一个无超时、无未发送且 p99 ≤50 ms 的测试阶段，不表示其间没有更高的合格速率。

800、1000、1200 rps 触发了 256 在途上限，分别有 1822、8431、14372 次未发送；再加超时，分别占计划尝试的约 7.92%、28.44%、40.26%。单看客户端 `error_rate` 会漏掉这些未发送请求。最后两阶段压测机 CPU 为 83%，也可能限制发包或收包；服务进程 CPU 约 0.13 核并不能排除内核软中断、压测端 CPU、云主机内网配额或对端网络限制。基于这些证据，不能把 1.67 Gbit/s 断言为 A 网卡的官方规格或单独定位为某一个硬件瓶颈；若需精确归因，应查看云实例内网带宽规格并更换更强的压测端、调整在途上限复测。

**证据与清理。** 首轮 `runs/o2-vpc-20261102/`，补测 `runs/o2-vpc-confirm-20261102/`：各包含预测、配置、`sar-dev.log`、`ss-tin.log`、进程采样、服务日志、`client/steps.csv`、`client/loadgen.log` 和请求样本；`analysis*.json` 为从原始文件派生的阶段统计。原 O2 测量结束时服务与采样进程已停止、8080 不再监听；之后若有复现或重启，当前进程状态需重新检查。华为云安全组中为 O2 临时添加的 8080 入站规则应在实验后删除，当前是否已删除需在控制台核实。


### O4：IssueScope 项目迁移（WSL本地验证）

项目位于 `/home/ivon/code/course/ops/IssueScope`。已为FastAPI后端加入按method、路由模板及HTTP code聚合的RED计数器与耗时直方图，暴露 `/metrics`，并补充异常、404归一化、流式响应和真实接口测试。后端全量测试为180 passed、5 skipped，指标格式通过promtool校验。

对真实 `POST /api/issues/analyze` 接口使用固定合成的长Issue正文，单worker绑定一核，低负载实测2.312511 CPU ms/请求，预测上限432.43rps。分阶段加压最高客户端成功吞吐403.7rps；继续增大到达率后出现超时和吞吐下降，CPU接近一核满载。以客户端p99≤50ms且错误≤1%、无发送警告为目标，最高合格目标阶段259rps。

**本地验证流程与资源账。** 以 `POST /api/issues/analyze` 的固定 71492 字节合成请求体测试同步规则分类；单 worker 绑定一个逻辑 CPU，禁用数据库和外部 API，先在 100 rps 低负载阶段测每请求 CPU，再在加压前保存预测，随后以 130、259、346、432、519、649 rps 分阶段测试。记录客户端 `steps.csv`、服务 RED 查询、进程 CPU 采样和发送警告；输入及时间窗口等见补充材料中的 `meta.json`、`prediction-before-sweep.json` 和 `combined.csv`。

| 资源及工作负载 | 每请求占用 | 容量 | 预测上限 | 本地实测与饱和现象 |
|---|---:|---:|---:|---|
| 固定长正文同步规则分类的进程 CPU | 低负载 2.312511 CPU ms/请求 | 单 worker、1 个逻辑 CPU | 约 432.43 rps | 最高客户端成功吞吐 403.7 rps；满载阶段进程 CPU 约 1 核，客户端延迟与错误上升。 |

以上 403.7 rps 所在阶段客户端错误率约 6.92%、p99 约 593.67 ms，不能作为满足服务目标的容量。以 p99≤50 ms、错误率≤1% 且无发送警告为条件，最高符合条件的已测目标阶段为 259 rps，实际成功吞吐 257.4 rps；未测试的中间速率不能由此推断。各 worker 的进程内指标独立，多 worker 部署需逐 worker 抓取或配置多进程聚合。

完整实现、L-07资源账、PromQL、限制、原始日志与快照见 [IssueScope O4记录](supplements/issuescope-o4/docs/lab2/O4.md)，代码和测试也随此补充目录保存。本次测量所用代码、测试和原始证据保存在本仓库的 `supplements/issuescope-o4/`；项目上游工作区的提交状态不作为本仓库证据是否归档的依据。

**这些CPU数据来自WSL，仅为本地验证，不作为真实云主机的正式成绩数据。** 固定长正文、单worker、一核、内存存储、无外部模型与GitHub调用是结论成立条件；正式评分须在真实Linux云主机以相同代码重新校准、预测与测量。

## 8. 成员分工与复现

本组按下表分工核对实现、分析数据并准备现场演示。

| GitHub 用户名 | 角色 | 负责任务 | 具体内容 |
|---|---|---|---|
| S1mpleWind | A | Task 0、O2、O4 | 环境与 fsync 基线、两机网络测试、IssueScope RED 指标迁移与容量验证 |
| wgy666 | B | Task 1、O3 | 指标流水线、PromQL、燃烧率告警、三行九格看板 |
| AllenTwillight05 | C | Task 2 | R1/R2、上限预测、连接池调整、pprof与CPU拆分 |
| yangjunqiqq | D | Task 3、O1 | W1/W2/W3、组提交、内存与GC对比 |
| yollsplus | E | Task 4、报告汇总 | 四道分析、数据出处核对、报告整合、归档与提交准备 |

A（S1mpleWind）负责 Task 0、O2、O4。B、C、D 将各自核对后的表格和结论交给 E 汇总。

看板与告警的浏览器验收截图：

![看板上部](analysis/dashboard-top.png)

![看板资源层](analysis/dashboard-bottom.png)

![告警已触发](analysis/alerts-firing.png)

复现前先查看目标实验meta.txt的完整config、核绑定、负载参数、SLO和仓库提交，启动相同服务与两个采集进程；调用scripts/run.sh时换新名字保留历史。工具和bin保留在实验主机。写路径数据旧文件已移入主机backup目录，不影响现有结果。SSH示例：`ssh -L 9090:127.0.0.1:9090 huawei`，然后打开本机Prometheus或console；无需放通公网端口。

指导书页首截止日期为10月30日，第7节写10月23日，存在不一致，提交有效期须以课程平台确认为准。主机商品规格仍待补充；成员按第8节分工核对证据与准备演示。
