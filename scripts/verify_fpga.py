from pathlib import Path
import os,sys
from cocotb_tools.runner import get_runner
ROOT=Path(__file__).resolve().parents[1]
os.environ['PYTHONPATH']=str(ROOT/'verification')
sys.path.insert(0,str(ROOT/'verification'))
runner=get_runner('icarus')
runner.build(sources=list((ROOT/'src').glob('*.v'))+[ROOT/'fpga/xen10_top.v',ROOT/'verification/tb_fpga.v'],
    includes=[ROOT/'fpga'],hdl_toplevel='tb_fpga',build_dir=ROOT/'build/fpga-sim',always=True,build_args=['-g2012'])
runner.test(hdl_toplevel='tb_fpga',test_module='test_fpga',test_dir=ROOT/'fpga',results_xml=str(ROOT/'build/fpga-results.xml'))
