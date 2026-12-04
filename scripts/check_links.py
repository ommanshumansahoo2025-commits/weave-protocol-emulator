from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
errors=[]
for doc in [ROOT/'README.md',*(ROOT/'docs').glob('*.md'),ROOT/'fpga/README.md',ROOT/'verification/README.md',ROOT/'test/README.md']:
    for target in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
        if '://' in target or target.startswith('#'): continue
        path=(doc.parent/target.split('#')[0]).resolve()
        if not path.exists(): errors.append(f'{doc.relative_to(ROOT)}: {target}')
if errors: raise SystemExit('\n'.join(errors))
print('Repository documentation links resolve')
