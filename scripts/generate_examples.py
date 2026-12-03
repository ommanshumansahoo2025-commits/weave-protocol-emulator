from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from weave import assemble,frame

for mode in range(4):
    idle=(mode>>1)&1; phase=mode&1
    lead=1-idle
    lines=[f'# SPI mode {mode}; 500 kHz at 50 MHz; SCLK0 MOSI1 MISO2 CS_n3.',
           f'drive {8|idle} 11','again: pull','patch 8 0','set x 7 50']
    if not phase:
        lines += ['bit: out 1 msb pp 48',f'patch 1 {lead}','in 2 msb 49',f'patch 1 {idle}','jmp xdec bit']
    else:
        lines += [f'bit: patch 1 {lead}','out 1 msb pp 49',f'patch 1 {idle}','in 2 msb 48','jmp xdec bit']
    lines += ['patch 8 8','push','jmp always again']
    (ROOT/f'examples/spi_mode{mode}.wv').write_text('\n'.join(lines)+'\n')

# JTAG TAP reset -> idle -> select-DR -> capture-DR -> shift-DR.
lines=['# JTAG controller: TCK0 TDI1 TDO2 TMS3. Shift one eight-bit DR.',
       'drive 8 11','set x 4','reset: patch 1 0 25','patch 1 1 24','jmp xdec reset',
       'patch 1 0','patch 8 0 25','patch 1 1 25',
       'patch 1 0','patch 8 8 25','patch 1 1 25',
       'patch 1 0','patch 8 0 25','patch 1 1 25',
       'patch 1 0 25','patch 1 1 25','patch 1 0',
       'pull','set x 6','bit: out 1 lsb pp 24','patch 1 1','in 2 lsb 24','patch 1 0 24','jmp xdec bit',
       'out 1 lsb pp','patch 8 8 24','patch 1 1','in 2 lsb 24','patch 1 0',
       'patch 1 1 25','patch 1 0','patch 8 0 25','patch 1 1 25','patch 1 0','push','idle: jmp always idle']
(ROOT/'examples/jtag_dr.wv').write_text('\n'.join(lines)+'\n')

for source in (ROOT/'examples').glob('*.wv'):
    source.with_suffix('.hex').write_text(''.join(f'{w:08x}\n' for w in assemble(source.read_text())))

# Autonomous Xen-10 demo uses the SAME CRC-protected loader as the ASIC.
p0=assemble((ROOT/'examples/spi_mode0.wv').read_text())
p1=assemble((ROOT/'examples/uart_tx.wv').read_text().replace('drive 1 1','drive 16 16').replace('drive 0 1','drive 0 16').replace('out 0 ','out 4 ').replace('patch 1 1','patch 16 16'))
requests=[frame(3,data=0x79c)] # stop, trace-stop, clear faults/errors, flush FIFOs
for lane,program in enumerate((p0,p1)):
    for address,word in enumerate(program): requests.append(frame(1+lane,address,word))
requests += [frame(6,data=0xa5),frame(7,data=0x55),frame(3,data=3)]
repeat=len(requests)
requests += [frame(8),frame(6,data=0xa5),frame(7,data=0x55)]
(ROOT/'fpga').mkdir(exist_ok=True)
(ROOT/'fpga/demo_frames.hex').write_text(''.join(r.hex()+'\n' for r in requests))
(ROOT/'fpga/demo_constants.vh').write_text(f'localparam FRAME_COUNT={len(requests)};\nlocalparam REPEAT_FRAME={repeat};\n')
print(f'Generated protocol images and {len(requests)} Xen-10 loader frames')
