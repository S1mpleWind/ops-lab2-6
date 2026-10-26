from pathlib import Path
import sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'lab2'
old='O2、O4未做（本次只要求O1/O3）。'
new='O2未执行；O4已完成IssueScope的RED接入与WSL本地验证，真实云主机的正式容量复测待补。'
section='''### O4：IssueScope 项目迁移（WSL本地验证）

项目位于 `/home/ivon/code/course/ops/IssueScope`。已为FastAPI后端加入按method、路由模板及HTTP code聚合的RED计数器与耗时直方图，暴露 `/metrics`，并补充异常、404归一化、流式响应和真实接口测试。后端全量测试为180 passed、5 skipped，指标格式通过promtool校验。

对真实 `POST /api/issues/analyze` 接口使用固定合成的长Issue正文，单worker绑定一核，低负载实测2.312511 CPU ms/请求，预测上限432.43rps。分阶段加压最高客户端成功吞吐403.7rps；继续增大到达率后出现超时和吞吐下降，CPU接近一核满载。以客户端p99≤50ms且错误≤1%、无发送警告为目标，最高合格目标阶段259rps。

完整实现、L-07资源账、PromQL、限制、原始日志与快照见 [IssueScope O4记录](supplements/issuescope-o4/docs/lab2/O4.md)，代码和测试也随此补充目录保存。项目工作区改动未提交或推送，便于用户检查。

**这些CPU数据来自WSL，仅为本地验证，不作为真实云主机的正式成绩数据。** 固定长正文、单worker、一核、内存存储、无外部模型与GitHub调用是结论成立条件；正式评分须在真实Linux云主机以相同代码重新校准、预测与测量。

'''
p=root/'LAB2.md';s=p.read_text(encoding='utf-8');assert old in s;s=s.replace(old,new).replace('## 8. 成员分工与复现',section+'## 8. 成员分工与复现',1);p.write_text(s,encoding='utf-8')
p=root/'report.py';s=p.read_text(encoding='utf-8');marker="Path('LAB2.md').write_text(";assert marker in s
s=s.replace(marker,'report=report.replace('+repr(old)+','+repr(new)+').replace('+repr('## 8. 成员分工与复现')+','+repr(section+'## 8. 成员分工与复现')+',1)\n'+marker,1);p.write_text(s,encoding='utf-8')
print('O4 record updated',root)
