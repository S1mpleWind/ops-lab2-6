# 实验2复现与备份说明

所有操作在 `ssh huawei` 的 `/home/sbse/lab2` 内完成。正式负载采集脚本 `scripts/run.sh`、`table.sh`、`rates.sh` 未修改。

## 阅读顺序

1. `LAB2.md`：环境、测量前预测、全部表格与分析。
2. `runs/<名字>/meta.txt`：该次参数、接口、SLO、核绑定、命令与源代码提交。
3. `steps.csv / red.csv / use.csv`：客户端、服务层、资源层；其余文件为原始证据。
4. `analysis/calculations.json`、`r2-scrape-diagnostics.json`：计算来源与缺样诊断。
5. `analysis/validation.json`、`runs.sha256`：完整性检查、警告与原始结果哈希。

## 现场复测

```bash
cd ~/lab2
export PATH="$HOME/.local/go/bin:$PATH"
export GEN_CPUS=0
taskset -c 1 bin/enrolld -pool 4
```

另一个终端运行（仅监听回环地址；Prometheus数据放内存盘）：

```bash
cd ~/lab2
taskset -c 0 tools/node_exporter --web.listen-address=127.0.0.1:9100 > data/node_exporter.log 2>&1 &
taskset -c 0 tools/prometheus --config.file=deploy/prometheus.yml --storage.tsdb.path=/dev/shm/lab2-prom --web.listen-address=127.0.0.1:9090
```

第三个终端按目标meta.txt重跑；**必须换新名字**，例如：

```bash
cd ~/lab2
GEN_CPUS=0 scripts/run.sh check-r1-new -url http://127.0.0.1:8080/api/courses/1 -rates 231,308,384
```

R2用池大小46。写路径需换sync模式、先备份并移走旧`data/enroll.log`，设置`SLO=0.02`；回读路径先`unset SLO`。O1在启动服务前设置`GOGC=100`或`400`。具体负载以每次meta.txt为准。

本机建立隧道 `ssh -L 9090:127.0.0.1:9090 huawei` 后，访问 `http://127.0.0.1:9090/consoles/enrolld.html` 查看三行九格；`/alerts` 查看告警。无需放通公网端口。当前会话用于验收的本机转发端口为19090，后续可自行重新建隧道。

## 自动化与原始数据

`experiment.py`按低负载、R1、pprof、R2、W1/W2/W3、O1顺序执行，并在测量前保存预测。`run_o3.py/setup_o3.py`建立规则与看板、触发并保存告警；`report.py`从CSV整理报告，`diagnose.py`保存R2抓取完整性，`verify.py`检查证据。它们含固定的本次实验名字，不能直接重复运行覆盖历史；复测用官方run.sh和新名字。

`prepare.py`填入四条PromQL。原始负载采集脚本不变，所有原始输出保留；预测原文也保留。`report.py`只整理报告与派生计算，不改steps.csv或日志。

## 备份与恢复

主机备份位于`~/backup/lab2-<时间>/`：

- `lab2-full.tar.gz`：仓库、原始结果、源代码、bin、tools、日志与配置。
- `prometheus-snapshot.tar.gz`：通过Prometheus管理API制作的一致性快照；可解压到新的TSDB目录，用相同版本Prometheus启动查询。
- `write-data.tar.gz`：各服务重启前的原始选课日志。
- `SHA256SUMS`：上述归档的校验清单。

快照完成且所有查询已保存之后停止本次采集进程；不删除bin/tools/data或内存盘数据。检查前不要释放主机。完整归档另下载到本机任务目录。恢复前先选一个空目录，避免覆盖现有实验；运行`sha256sum -c SHA256SUMS`核对归档。

主机商品规格和成员实际分工须由组内核实。指导书两处截止日期不一致，以课程平台公告为准。代码与报告注明自动化协助，不冒充任何成员的独立工作。
