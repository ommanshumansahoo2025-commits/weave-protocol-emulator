"""Exercise the production SPI RTL with host-generated CRC frames."""
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from weave import crc8


def test_production_spi_crc_accepts_valid_frames_and_rejects_corruption(tmp_path):
    if not shutil.which('iverilog') or not shutil.which('vvp'):
        pytest.skip('Icarus Verilog is required for the production RTL CRC check')
    rng = random.Random(0x57564153)
    bodies = [bytes([0xA5, byte, 0, 0, 0, 0, 0]) for byte in range(256)]
    bodies += [bytes([0xA5]) + rng.randbytes(6) for _ in range(1000)]
    frames = [body + bytes([crc8(body)]) for body in bodies]
    (tmp_path / 'frames.hex').write_text(''.join(frame.hex() + '\n' for frame in frames))
    tb = r'''
`timescale 1ns/1ps
module crc_tb;
  reg clk=0, rst_n=0, sclk=0, mosi=0, cs_n=1;
  wire miso, request_valid, frame_error;
  wire [63:0] request;
  reg [63:0] vectors[0:1255];
  integer accepted=0, rejected=0, i;
  always #10 clk=~clk;
  weave_spi dut(.clk(clk),.rst_n(rst_n),.sclk(sclk),.mosi(mosi),.cs_n(cs_n),
    .miso(miso),.response(64'b0),.request(request),
    .request_valid(request_valid),.frame_error(frame_error));
  always @(posedge clk) begin
    if (request_valid) accepted=accepted+1;
    if (frame_error) rejected=rejected+1;
  end
  task transfer(input [63:0] value, input good);
    integer bit_number, old_accepted, old_rejected;
    begin
      old_accepted=accepted; old_rejected=rejected;
      cs_n=0; #200;
      for(bit_number=63;bit_number>=0;bit_number=bit_number-1) begin
        mosi=value[bit_number]; #100; sclk=1; #100; sclk=0;
      end
      #100; cs_n=1; #200;
      if(good) begin
        if(accepted!==old_accepted+1 || rejected!==old_rejected || request!==value)
          $fatal(1,"Valid frame not accepted exactly once: %h",value);
      end else begin
        if(accepted!==old_accepted || rejected!==old_rejected+1)
          $fatal(1,"Corrupt frame not rejected exactly once: %h",value);
      end
    end
  endtask
  initial begin
    $readmemh("frames.hex",vectors);
    #100; rst_n=1; #200;
    for(i=0;i<1256;i=i+1) begin
      transfer(vectors[i],1'b1);
      transfer(vectors[i] ^ (64'h1 << (i%8)),1'b0);
    end
    for(i=0;i<64;i=i+1) transfer(vectors[0] ^ (64'h1 << i),1'b0);
    if(accepted!==1256 || rejected!==1320) $fatal(1,"Incorrect total frame counts");
    $display("SPI_CRC_EQUIVALENCE_PASS valid=1256 corrupt=1320");
    $finish;
  end
  initial begin #100000000; $fatal(1,"SPI CRC test timed out"); end
endmodule
'''
    (tmp_path / 'crc_tb.v').write_text(tb)
    build = subprocess.run(['iverilog', '-g2012', '-s', 'crc_tb', '-o', 'crc.vvp',
                            str(ROOT / 'src/weave_spi.v'), 'crc_tb.v'],
                           cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert build.returncode == 0, build.stdout + build.stderr
    run = subprocess.run(['vvp', 'crc.vvp'], cwd=tmp_path, capture_output=True,
                         text=True, timeout=60)
    assert run.returncode == 0, run.stdout + run.stderr
    assert 'SPI_CRC_EQUIVALENCE_PASS valid=1256 corrupt=1320' in run.stdout
