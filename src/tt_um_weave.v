`default_nettype none
module tt_um_weave (
    input wire [7:0] ui_in, output wire [7:0] uo_out,
    input wire [7:0] uio_in, output wire [7:0] uio_out,uio_oe,
    input wire ena,clk,rst_n
);
    (* async_reg="true" *) reg [7:0] pins_meta,pins_sync;
    (* async_reg="true" *) reg [1:0] kill_sync;
    always @(posedge clk) begin
        if (!rst_n) begin pins_meta<=0; pins_sync<=0; kill_sync<=0; end
        else begin pins_meta<=uio_in; pins_sync<=pins_meta; kill_sync<={kill_sync[0],ui_in[3]}; end
    end
    wire [63:0] request;
    wire request_valid,frame_error,miso;
    reg [55:0] reply;
    function [7:0] crc56;
        input [55:0] value;
        reg [7:0] crc;
        integer i;
        begin
            crc=0;
            for (i=55;i>=0;i=i-1) crc={crc[6:0],1'b0} ^ ((crc[7]^value[i])?8'h07:8'h00);
            crc56=crc;
        end
    endfunction
    weave_spi host(.clk(clk),.rst_n(rst_n),.sclk(ui_in[0]),.mosi(ui_in[1]),.cs_n(ui_in[2]),
        .miso(miso),.response({reply,crc56(reply)}),.request(request),.request_valid(request_valid),.frame_error(frame_error));
    wire [7:0] cmd=request[55:48],addr=request[47:40];
    wire [31:0] wdata=request[39:8];
    reg [1:0] start,stop,prog_we,tx_push,rx_pop,fifo_clear;
    reg clear_fault,trace_arm,trace_clear,trace_stop,trace_pop;
    reg [7:0] mask0,mask1,events;
    reg [23:0] trace_config;
    reg transport_error;
    wire [1:0] running,tx_empty,tx_full,rx_empty,rx_full,tx_pop,rx_push;
    wire [7:0] rx0,rx1,tx0,tx1,from0,from1,out0,out1,oe0,oe1,set0,set1,clr0,clr1;
    wire [3:0] fault0,fault1;
    wire [31:0] read0,read1,debug0,debug1;
    wire [3:0] tx_count0,tx_count1,rx_count0,rx_count1;
    wire trace_empty,trace_full,trace_armed,trace_triggered,trace_overflow;
    wire [6:0] trace_count;
    wire [31:0] trace_data;
    wire kill=kill_sync[1] || !ena;
    wire safe=rst_n && ena && !ui_in[3];
    assign uio_out=(out0 & mask0) | (out1 & mask1);
    assign uio_oe=safe?((oe0 & mask0) | (oe1 & mask1)):8'b0;
    wire any_fault=transport_error || (|fault0) || (|fault1) || trace_overflow;
    assign uo_out={1'b0,trace_armed,any_fault,trace_full,running[1],running[0],(!rx_empty[0] || !rx_empty[1] || any_fault),miso};
    task respond;
        input [7:0] status;
        input [31:0] data;
        begin reply<={8'h5a,status,addr,data}; end
    endtask
    always @(posedge clk) begin
        if (!rst_n) begin
            reply<={8'h5a,8'b0,8'b0,32'h57560100};
            start<=0; stop<=0; prog_we<=0; tx_push<=0; rx_pop<=0; fifo_clear<=0;
            clear_fault<=0; trace_arm<=0; trace_clear<=0; trace_stop<=0; trace_pop<=0;
            mask0<=8'h0f; mask1<=8'hf0; events<=0; trace_config<=24'h0000ff; transport_error<=0;
        end else begin
            start<=0; stop<=0; prog_we<=0; tx_push<=0; rx_pop<=0; fifo_clear<=0;
            clear_fault<=0; trace_arm<=0; trace_clear<=0; trace_stop<=0; trace_pop<=0;
            events<=(events & ~(clr0|clr1)) | set0 | set1;
            if (frame_error) begin transport_error<=1; reply<={8'h5a,8'h01,8'b0,32'b0}; end
            if (request_valid) begin
                respond(0,0);
                case (cmd)
                    8'h00:respond(0,32'h57560100);
                    8'h01,8'h02:begin
                        if (addr>=64) respond(4,0);
                        else if (running[cmd==2]) respond(3,0);
                        else prog_we[cmd==2]<=1;
                    end
                    8'h03:begin
                        if (addr>=64 || wdata[31:11]!=0 || (wdata[0]&&wdata[2]) || (wdata[1]&&wdata[3])) respond(4,0);
                        else if ((wdata[0]&&running[0]) || (wdata[1]&&running[1]) ||
                                 (wdata[8]&&running[0]) || (wdata[9]&&running[1])) respond(3,0);
                        else if (kill && |wdata[1:0]) respond(3,0);
                        else begin
                            start<=wdata[1:0]; stop<=wdata[3:2]; clear_fault<=wdata[4];
                            trace_arm<=wdata[5]; trace_clear<=wdata[6]; trace_stop<=wdata[7];
                            fifo_clear<=wdata[9:8];
                            if (wdata[4]) events<=0;
                            if (wdata[10]) transport_error<=0;
                        end
                    end
                    8'h04,8'h05:begin
                        if (addr!=0 || wdata[31:8]!=0) respond(4,0);
                        else if (|running) respond(3,0);
                        else if ((wdata[7:0] & ((cmd==4)?mask1:mask0))!=0) respond(7,0);
                        else if (cmd==4) mask0<=wdata[7:0]; else mask1<=wdata[7:0];
                    end
                    8'h06,8'h07:begin
                        if (addr!=0 || wdata[31:8]!=0) respond(4,0);
                        else if (tx_full[cmd==7]) respond(6,0);
                        else tx_push[cmd==7]<=1;
                    end
                    8'h08,8'h09:begin
                        if (rx_empty[cmd==9]) respond(5,0);
                        else begin respond(0,{24'b0,cmd==8?rx0:rx1}); rx_pop[cmd==9]<=1; end
                    end
                    8'h0a:case (addr)
                        0:respond(0,{events,trace_count,trace_armed,trace_triggered,trace_overflow,transport_error,
                            fault1,fault0,3'b0,running});
                        1:respond(0,{16'b0,tx_count1,tx_count0,rx_count1,rx_count0});
                        2:respond(0,{16'b0,mask1,mask0});
                        default:respond(4,0);
                    endcase
                    8'h0b:begin
                        if (trace_empty) respond(5,0);
                        else begin respond(0,trace_data); trace_pop<=1; end
                    end
                    8'h0c:begin
                        if (trace_armed) respond(3,0);
                        else if (wdata[31:24]!=0) respond(4,0);
                        else trace_config<=wdata[23:0];
                    end
                    8'h0d:respond(0,debug0);
                    8'h0e:respond(0,debug1);
                    8'h10,8'h11:begin
                        if (addr>=64) respond(4,0);
                        else if (running[cmd==8'h11]) respond(3,0);
                        else respond(0,(cmd==8'h10) ? read0 : read1);
                    end
                    default:respond(2,0);
                endcase
            end
        end
    end
    weave_fifo txfifo0(.clk(clk),.rst_n(rst_n),.clear(fifo_clear[0]),.push(tx_push[0]),.din(wdata[7:0]),.pop(tx_pop[0]),.dout(tx0),.empty(tx_empty[0]),.full(tx_full[0]),.count(tx_count0));
    weave_fifo txfifo1(.clk(clk),.rst_n(rst_n),.clear(fifo_clear[1]),.push(tx_push[1]),.din(wdata[7:0]),.pop(tx_pop[1]),.dout(tx1),.empty(tx_empty[1]),.full(tx_full[1]),.count(tx_count1));
    weave_fifo rxfifo0(.clk(clk),.rst_n(rst_n),.clear(fifo_clear[0]),.push(rx_push[0]),.din(from0),.pop(rx_pop[0]),.dout(rx0),.empty(rx_empty[0]),.full(rx_full[0]),.count(rx_count0));
    weave_fifo rxfifo1(.clk(clk),.rst_n(rst_n),.clear(fifo_clear[1]),.push(rx_push[1]),.din(from1),.pop(rx_pop[1]),.dout(rx1),.empty(rx_empty[1]),.full(rx_full[1]),.count(rx_count1));
    weave_engine lane0(.clk(clk),.rst_n(rst_n),.start(start[0]),.stop(stop[0]||kill),.clear_fault(clear_fault),.start_pc(addr[5:0]),
        .prog_we(prog_we[0]),.prog_addr(addr[5:0]),.prog_data(wdata),.prog_read(read0),.pins(pins_sync),.events(events),.event_set(set0),.event_clear(clr0),
        .tx_empty(tx_empty[0]),.tx_data(tx0),.tx_pop(tx_pop[0]),.rx_full(rx_full[0]),.rx_data(from0),.rx_push(rx_push[0]),
        .running(running[0]),.fault(fault0),.pin_out(out0),.pin_oe(oe0),.debug(debug0));
    weave_engine lane1(.clk(clk),.rst_n(rst_n),.start(start[1]),.stop(stop[1]||kill),.clear_fault(clear_fault),.start_pc(addr[5:0]),
        .prog_we(prog_we[1]),.prog_addr(addr[5:0]),.prog_data(wdata),.prog_read(read1),.pins(pins_sync),.events(events),.event_set(set1),.event_clear(clr1),
        .tx_empty(tx_empty[1]),.tx_data(tx1),.tx_pop(tx_pop[1]),.rx_full(rx_full[1]),.rx_data(from1),.rx_push(rx_push[1]),
        .running(running[1]),.fault(fault1),.pin_out(out1),.pin_oe(oe1),.debug(debug1));
    weave_trace trace(.clk(clk),.rst_n(rst_n),.clear(trace_clear),.arm(trace_arm),.stop(trace_stop||kill),
        .pins(pins_sync),.change_mask(trace_config[7:0]),.trigger_mask(trace_config[15:8]),.trigger_value(trace_config[23:16]),
        .pop(trace_pop),.data(trace_data),.empty(trace_empty),.full(trace_full),.count(trace_count),
        .armed(trace_armed),.triggered(trace_triggered),.overflow(trace_overflow));
    wire _unused=&{1'b0,ui_in[7:4],request[63:56],request[7:0]};
endmodule
