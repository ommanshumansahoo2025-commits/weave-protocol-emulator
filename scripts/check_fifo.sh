#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
LOWER=''
if [[ "$(yosys -Q -T -p 'help chformal')" == *'-lower'* ]]; then LOWER='async2sync; chformal -lower;'; fi
yosys -Q -T -p "read_verilog -formal src/weave_fifo.v verification/fifo_formal.v; prep -top fifo_formal; $LOWER memory_map; opt; dffunmap; write_smt2 -wires build/fifo.smt2" > build/fifo-yosys.log
python3 -c "from pathlib import Path; s=Path('build/fifo.smt2').read_text(); assert s.count('yosys-smt2-assert') == 4 and s.count('yosys-smt2-cover') == 1, 'missing formal properties'"
yosys-smtbmc -s z3 -t 16 --dump-vcd build/fifo-counterexample.vcd build/fifo.smt2
yosys-smtbmc -s z3 -t 12 -c build/fifo.smt2
for depth in 3 6; do
    # Inline the FIFO before pruning. The occupancy properties do not use its
    # data output; retaining that hierarchy makes older Z3 versions reason
    # about an unused 64-entry data store during temporal induction.
    yosys -Q -T -p "read_verilog -formal src/weave_fifo.v verification/fifo_count_formal.v; chparam -set LOG_DEPTH $depth fifo_count_formal; prep -flatten -top fifo_count_formal; $LOWER memory_map; opt; dffunmap; write_smt2 build/fifo-count-$depth.smt2" > "build/fifo-count-$depth-yosys.log"
    python3 -c "from pathlib import Path; assert Path('build/fifo-count-$depth.smt2').read_text().count('yosys-smt2-assert')==4"
    yosys-smtbmc -s z3 --unroll -t 4 "build/fifo-count-$depth.smt2"
    yosys-smtbmc -s z3 --unroll -i -t 4 "build/fifo-count-$depth.smt2"
done
