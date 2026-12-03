"""Check that selected black-box tests reject deliberate RTL defects.

Run outside the source tree: python scripts/mutation_check.py --work /path/scratch.
This never edits the production RTL. Compile errors do not count as detection.
"""
from pathlib import Path
import argparse,json,shutil,subprocess,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
MUTATIONS=[
 ('short_dwell','weave_engine.v','blocking?12\'b0:timing','blocking?12\'b0:(timing-1\'b1)','exact_uart'),
 ('wrong_bit_order','weave_engine.v','arg[3]?osr[7]:osr[0]','arg[3]?osr[0]:osr[7]','exact_uart'),
 ('ignore_crc','weave_spi.v','rx[7:0]==crc','1\'b1','loader_rejects'),
 ('ignore_ownership','tt_um_weave.v',"((cmd==4)?mask1:mask0)","8'b0",'loader_rejects'),
 ('open_drain_pushpull','weave_engine.v',"arg[4]?!out_bit:1'b1","arg[4]?1'b1:1'b1",'i2c_open_drain'),
 ('off_by_one_trace','weave_trace.v','6\'b0,elapsed,pins','6\'b0,(elapsed+16\'b1),pins','trace_to_replay'),
]
def main():
    p=argparse.ArgumentParser(); p.add_argument('--work',type=Path,required=True); a=p.parse_args()
    a.work.mkdir(parents=True,exist_ok=True); results=[]
    for name,filename,before,after,test in MUTATIONS:
        target=a.work/name
        if target.exists(): raise RuntimeError(f'use fresh scratch directory: {target}')
        for folder in ('src','test','tools','examples'):
            shutil.copytree(ROOT/folder,target/folder,ignore=shutil.ignore_patterns('sim_build','*.fst','*.xml','__pycache__','gate_level_netlist.v'))
        src=target/'src'/filename; text=src.read_text()
        if text.count(before)!=1: raise RuntimeError(f'mutation anchor mismatch: {name}')
        src.write_text(text.replace(before,after))
        completed=subprocess.run(['make',f'COCOTB_TEST_FILTER={test}'],cwd=target/'test',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        (target/'run.log').write_text(completed.stdout)
        xml=target/'test/results.xml'
        if not xml.exists(): raise RuntimeError(f'compile/harness failure in {name}; not a detected mutant')
        cases=ET.parse(xml).findall('.//testcase')
        failed=sum(c.find('failure') is not None for c in cases)
        if not cases: raise RuntimeError('no selected tests')
        detected=failed>0
        results.append({'name':name,'detected':detected,'tests':len(cases),'failures':failed})
        print(f'{name}: {"DETECTED" if detected else "SURVIVED"}',flush=True)
    (a.work/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    if not all(r['detected'] for r in results): raise SystemExit(1)
if __name__=='__main__': main()
