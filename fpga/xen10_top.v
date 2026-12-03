`default_nettype none
module xen10_top(
    input wire clk50,
    input wire [7:0] sw,
    input wire emergency_stop,
    input wire host_sclk,host_mosi,host_cs_n,
    output wire host_miso,
    inout wire [7:0] proto,
    output wire [7:0] led
);
    // FPGA-only power-on reset. The ASIC uses the dedicated reset pad.
    reg [7:0] power_on=0;
    (* async_reg="true" *) reg [1:0] reset_release=0;
    always @(posedge clk50) begin
        if (!(&power_on)) power_on<=power_on+1'b1;
        if (sw[7] || !(&power_on)) reset_release<=0;
        else reset_release<={reset_release[0],1'b1};
    end
    wire rst_n=reset_release[1];
    `include "demo_constants.vh"
    reg [63:0] frames [0:FRAME_COUNT-1];
    initial $readmemh("demo_frames.hex",frames);
    reg [5:0] frame_index;
    reg [63:0] shift;
    reg [5:0] bit_index;
    reg [3:0] phase;
    reg [13:0] gap;
    reg cs_n,sclk,demo_ready;
    reg active;
    always @(posedge clk50) begin
        if (!rst_n) begin
            frame_index<=0; shift<=0; bit_index<=63; phase<=0; gap<=32;
            cs_n<=1; sclk<=0; demo_ready<=0; active<=0;
        end else if (!sw[0]) begin
            if (!active) begin
                if (gap!=0) gap<=gap-1'b1;
                else begin
                    active<=1; cs_n<=0; sclk<=0; shift<=frames[frame_index]; bit_index<=63; phase<=0;
                end
            end else begin
                phase<=phase+1'b1;
                if (phase==7) sclk<=1;
                if (phase==15) begin
                    sclk<=0;
                    if (bit_index!=0) begin bit_index<=bit_index-1'b1; shift<={shift[62:0],1'b0}; end
                    else begin
                        cs_n<=1; active<=0;
                        if (frame_index==FRAME_COUNT-1) begin frame_index<=REPEAT_FRAME; gap<=8192; demo_ready<=1; end
                        else begin frame_index<=frame_index+1'b1; gap<=16; end
                    end
                end
            end
        end else begin cs_n<=1; sclk<=0; active<=0; end
    end
    wire [7:0] uio_out,uio_oe,uo;
    wire [7:0] ui={4'b0,emergency_stop,sw[0]?host_cs_n:cs_n,sw[0]?host_mosi:shift[63],sw[0]?host_sclk:sclk};
    genvar pin;
    generate for (pin=0;pin<8;pin=pin+1) begin:pads
        assign proto[pin]=uio_oe[pin]?uio_out[pin]:1'bz;
    end endgenerate
    tt_um_weave core(.clk(clk50),.rst_n(rst_n),.ena(1'b1),.ui_in(ui),.uo_out(uo),.uio_in(proto),.uio_out(uio_out),.uio_oe(uio_oe));
    assign host_miso=uo[0];
    assign led={demo_ready,sw[0],uo[5:1],rst_n};
    wire _unused=&{1'b0,sw[6:1],uo[7:6]};
endmodule
