from pathlib import Path
import os,sys
from cocotb_tools.runner import get_runner
ROOT=Path(__file__).resolve().parents[1]
os.environ['PYTHONPATH']=str(ROOT/'verification')+os.pathsep+str(ROOT/'tools')
sys.path.insert(0,str(ROOT/'verification'))
runner=get_runner('icarus')
runner.build(sources=[ROOT/'src/weave_engine.v'],hdl_toplevel='weave_engine',
             build_dir=ROOT/'build/engine',always=True,build_args=['-g2012'],timescale=('1ns','1ps'))
runner.test(hdl_toplevel='weave_engine',test_module='test_engine',test_dir=ROOT/'verification',results_xml=str(ROOT/'build/engine-results.xml'))
