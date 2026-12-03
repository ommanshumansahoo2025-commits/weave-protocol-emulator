`default_nettype none
`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,ena=1;
  reg [7:0] ui_in=4, external_pins=255;
  wire [7:0] uo_out,uio_out,uio_oe;
  wire [7:0] uio_in=(uio_out & uio_oe) | (external_pins & ~uio_oe);
  tt_um_weave user_project(.*);
  initial begin $dumpfile("tb.fst"); $dumpvars(0,tb); end
endmodule
