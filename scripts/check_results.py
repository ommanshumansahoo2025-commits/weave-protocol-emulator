from pathlib import Path
import sys,xml.etree.ElementTree as ET
for arg in sys.argv[1:]:
    path=Path(arg); root=ET.parse(path)
    cases=root.findall('.//testcase')
    failures=root.findall('.//failure')+root.findall('.//error')
    if not cases or failures: raise SystemExit(f'{path}: {len(cases)} cases, {len(failures)} failures')
    print(f'{path}: {len(cases)} cases passed')
