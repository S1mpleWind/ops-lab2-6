from pathlib import Path
import json,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'lab2'
rows=json.loads((root/'analysis/member-assignments.json').read_text(encoding='utf-8'))
old='成员GitHub用户名和实际分工须由组内确认，本次自动化不推断或编造成员贡献。'
block='按用户要求随机分配如下，成员负责检查对应实现、核对数据、理解原理及准备现场讲解。\n\n| GitHub 用户名 | 角色 | 负责任务 | 具体内容 |\n|---|---|---|---|\n'
for row in rows:block+='| {username} | {role} | {tasks} | {details} |\n'.format(**row)
block+='\nA（用户）负责 Task 0、O2、O4，GitHub 用户名待补充。B、C、D 将各自核对后的表格和结论交给 E 汇总。'
oldnote='主机商品规格与成员分工没有系统证据，明确保留待核对项。'
newnote='主机商品规格与A成员GitHub用户名仍待补充；B–E责任分工已按用户要求随机确定。'
p=root/'LAB2.md';s=p.read_text(encoding='utf-8');assert old in s;s=s.replace(old,block).replace(oldnote,newnote);p.write_text(s,encoding='utf-8')
p=root/'report.py';s=p.read_text(encoding='utf-8');marker="Path('LAB2.md').write_text("
assert marker in s
addition='report=report.replace('+repr(old)+','+repr(block)+').replace('+repr(oldnote)+','+repr(newnote)+')\n'
s=s.replace(marker,addition+marker,1);p.write_text(s,encoding='utf-8')
print('Updated member assignments in',root)
