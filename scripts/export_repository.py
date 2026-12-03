"""Export only intended source/evidence files for a GitHub tree or source ZIP."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
paths=[ROOT/p for p in ['README.md','LICENSE','info.yaml','Makefile','.gitignore','.gitattributes']]
for folder in ['.github/workflows','src','docs','tools','examples','test','scripts','verification','reports','fpga']:
    for p in (ROOT/folder).iterdir():
        if not p.is_file(): continue
        if folder=='src' and p.name in ('user_config.json','config_merged.json'): continue
        if folder=='test' and p.name not in ('Makefile','tb.v','test_weave.py','requirements.txt','README.md'): continue
        if folder=='verification' and p.suffix not in ('.py','.v','.md'): continue
        if folder=='fpga' and p.suffix not in ('.v','.vh','.qpf','.qsf','.sdc','.hex','.md'): continue
        if p.suffix in ('.pyc','.fst','.vcd','.qws'): continue
        paths.append(p)
entries=[{'path':p.relative_to(ROOT).as_posix(),'mode':'100644','type':'blob','content':p.read_text()} for p in sorted(set(paths))]
if len(sys.argv)>1: Path(sys.argv[1]).write_text(json.dumps(entries))
else: print(json.dumps(entries))
