from pathlib import Path
import os,subprocess as sp,hashlib
base=Path.home()/'lab2';os.chdir(base)
assert 'REPORT_DONE' in Path('data/follow-on.log').read_text()
dst=Path(Path('data/last-backup-path.txt').read_text().strip())
paths=['.gitignore','LAB2.md','REPRODUCE.md','analysis','runs','deploy','consoles','tool-archives.sha256']+[p.name for p in Path('.').glob('*.py')]
# Preserve raw tool output byte-for-byte; normalize only generated documentation.
for p in [Path('LAB2.md'),Path('deploy/dashboard.md'),Path('analysis/tool-archives.sha256'),Path('tool-archives.sha256')]:
 p.write_text('\n'.join(l.rstrip() for l in p.read_text().splitlines()).rstrip()+'\n')
sp.run(['git','add','--',*paths],check=True)
sp.run(['git','diff','--cached','--check','--','.',':(exclude)runs/**',':(exclude)analysis/*.log'],check=True)
sp.run(['git','-c','user.name=Codex','-c','user.email=codex@openai.com','commit','-m','Record Lab 2 measurements, analysis, GC and SLO alerting'],check=True)
commit=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
(dst/'COMMIT.txt').write_text(commit+'\n')
sp.run(['tar','-czf',str(dst/'lab2-full.tar.gz'),'-C',str(base),'.'],check=True)
sp.run(['tar','-czf',str(dst/'lab2-evidence.tar.gz'),*paths,'scripts'],check=True)
manifest=[]
for p in sorted([*dst.glob('*.tar.gz'),dst/'COMMIT.txt']):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 manifest.append(h.hexdigest()+'  '+p.name)
(dst/'SHA256SUMS').write_text('\n'.join(manifest)+'\n')
print('FINAL_COMMIT',commit);print('BACKUP',dst)
