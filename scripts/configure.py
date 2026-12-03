"""Update Tiny Tapeout template metadata without changing the shuttle defaults."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
names=["weave_fifo.v","weave_engine.v","weave_spi.v","weave_trace.v","tt_um_weave.v"]
lines=['project:', '  title: "Weave protocol emulator"',
       '  author: "ommanshumansahoo2025-commits"', '  discord: ""',
       '  description: "Two timed engines with triggered trace and replay"',
       '  language: "Verilog"', '  clock_hz: 50000000', '  tiles: "8x4"',
       '  top_module: "tt_um_weave"','  source_files:']
lines += [f'    - "{name}"' for name in names]
lines += ['pinout:']
for group,labels in [('ui',['HOST_SCLK','HOST_MOSI','HOST_CS_n','EMERGENCY_STOP','','','','']),
                     ('uo',['HOST_MISO','IRQ','RUN0','RUN1','TRACE_FULL','FAULT','TRACE_ARMED','']),
                     ('uio',[f'PROTO{i}' for i in range(8)])]:
    lines += [f'  {group}[{i}]: "{label}"' for i,label in enumerate(labels)]
lines += ['yaml_version: 6']
(ROOT/'info.yaml').write_text('\n'.join(lines)+'\n')
makefile=ROOT/'test/Makefile'
text=makefile.read_text()
text=text.replace('PROJECT_SOURCES = project.v','PROJECT_SOURCES = '+' '.join(names))
makefile.write_text(text)
(ROOT/'test/tb.v').write_text('''`default_nettype none
`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,ena=1;
  reg [7:0] ui_in=4, external_pins=255;
  wire [7:0] uo_out,uio_out,uio_oe;
  wire [7:0] uio_in=(uio_out & uio_oe) | (external_pins & ~uio_oe);
  tt_um_weave user_project(
    .clk(clk), .rst_n(rst_n), .ena(ena), .ui_in(ui_in), .uo_out(uo_out),
    .uio_in(uio_in), .uio_out(uio_out), .uio_oe(uio_oe)
  );
  // Pad-level evidence stays small enough to record after physical synthesis.
  initial begin $dumpfile("tb.fst"); $dumpvars(1,tb); end
endmodule
''')
config=ROOT/'src/config.json'
cfg=json.loads(config.read_text())
config.write_text(json.dumps(cfg,indent=2)+'\n')
