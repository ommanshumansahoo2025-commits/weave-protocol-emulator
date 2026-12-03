"""Collect measured results without treating pending work as a passing check."""
from pathlib import Path
import hashlib,json,re,shutil,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parents[1]/'work'
OUT=ROOT/'reports'; OUT.mkdir(exist_ok=True)
def normalized(text):
    for prefix in (str(ROOT).replace('\\','/'),str(ROOT),'/mnt/c/'+str(ROOT)[3:].replace('\\','/')):
        text=text.replace(prefix,'<repository>')
    text=re.sub(r'/mnt/c/Users/[^\s\"\']+/work/py311','<python-env>',text)
    return text
def xml_report(source,name):
    if not source.exists(): return {'state':'not_run'}
    tree=ET.parse(source); cases=tree.findall('.//testcase')
    failures=tree.findall('.//failure')+tree.findall('.//error')
    for case in cases:
        if 'file' in case.attrib:
            path=case.attrib['file']; match=re.search(r'/(verification|test)/[^/]+$',path)
            case.attrib['file']=match[0][1:] if match else Path(path).name
    tree.write(OUT/name,encoding='unicode')
    return {'state':'pass' if cases and not failures else 'fail','tests':len(cases),'failures':len(failures)}
status={'date':'2026-12-03','repository':'https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator'}
status['rtl']=xml_report(ROOT/'test/results.xml','rtl-results.xml')
status['engine']=xml_report(ROOT/'build/engine-results.xml','engine-results.xml')
status['fpga_simulation']=xml_report(ROOT/'build/fpga-results.xml','fpga-results.xml')
engine=(WORK/'engine-test.log').read_text(errors='replace')
m=re.search(r'Compared (\d+) engine cycles across (\d+) programs',engine)
if m: status['engine'].update(cycles=int(m[1]),programs=int(m[2]),seed='0x57564153')
formal=(WORK/'fifo-formal.log').read_text(errors='replace')
formal_lines=re.findall(r'##[^\r\n]*',formal)
(OUT/'fifo-formal.log').write_text('\n'.join(formal_lines)+'\n')
status['fifo_formal']={'state':'pass' if formal.count('Status: PASSED')==6 and 'FAILED' not in formal else 'incomplete',
    'ordering_bmc_steps':16,'ordering_depth':4,'data_bits':8,'cover_reached_step':6,
    'occupancy_induction_depths':[8,64],'whole_design_formally_proved':False}
mut=WORK/'mutations/results.json'
if mut.exists():
    mutations=json.loads(mut.read_text()); (OUT/'mutations.json').write_text(json.dumps(mutations,indent=2)+'\n')
    status['mutations']={'state':'pass' if all(m['detected'] for m in mutations) else 'fail','detected':sum(m['detected'] for m in mutations),'total':len(mutations)}
fit=ROOT/'fpga/build/xen10.fit.summary'; sta=ROOT/'fpga/build/xen10.sta.summary'
if fit.exists() and sta.exists():
    fit_text=fit.read_text(); sta_text=sta.read_text()
    (OUT/'xen10-fit.txt').write_text(fit_text); (OUT/'xen10-timing.txt').write_text(sta_text)
    n=re.search(r'Total logic elements\s*:\s*([\d,]+)',fit_text)
    slacks=[float(x) for x in re.findall(r'Slack : (-?[\d.]+)',sta_text)]
    status['quartus']={'state':'pass' if 'Successful' in fit_text and slacks and min(slacks)>=0 else 'fail',
        'device':'10M25SAE144C8G','clock_hz':50000000,'logic_elements':int(n[1].replace(',','')),
        'minimum_reported_slack_ns':min(slacks)}
sof=ROOT/'fpga/build/xen10.sof'
if sof.exists(): status['fpga_bitstream_sha256']=hashlib.sha256(sof.read_bytes()).hexdigest()
status['rtl_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'src').glob('*.v'))}
board_report = OUT/'xen10-board.json'
if board_report.exists():
    board = json.loads(board_report.read_text())
    status['physical_fpga_test'] = {key: board[key] for key in
        ('state', 'check', 'samples', 'decoded_payload_or_measured_timing')}
    status['physical_fpga_test']['report'] = board_report.name
else:
    status['physical_fpga_test'] = {'state': 'not_run'}
unit = WORK/'tools-test.log'
if unit.exists():
    result = re.search(r'\b(\d+) passed\b', unit.read_text(errors='replace'))
    if result:
        status['host_tool_tests'] = {'state': 'pass', 'tests': int(result[1])}
asic_report = OUT/'asic.json'
status['asic']=json.loads(asic_report.read_text()) if asic_report.exists() else {'state':'pending','pdk':'ihp-sg13cmos5l','pdk_commit':'89d42ee6d2fd9b50b86a1aada6fee6673c3e6008',
    'librelane':'3.1.0.dev4','gds':False,'precheck':False,'gate_level_simulation':False,
    'workflow':'https://github.com/ommanshumansahoo2025-commits/weave-protocol-emulator/actions/workflows/gds.yaml'}
(OUT/'status.json').write_text(json.dumps(status,indent=2)+'\n')
print(json.dumps(status,indent=2))
