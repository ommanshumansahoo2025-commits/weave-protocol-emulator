`timescale 1ns/1ps
`default_nettype none
module tb_fpga;
    reg clk50=0;
    reg [7:0] sw=0;
    reg emergency_stop=0,host_sclk=0,host_mosi=0,host_cs_n=1;
    wire host_miso;
    tri1 [7:0] proto;
    wire [7:0] led;
    xen10_top board(.*);
endmodule
