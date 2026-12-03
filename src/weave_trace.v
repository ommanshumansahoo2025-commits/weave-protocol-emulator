`default_nettype none
module weave_trace(
    input wire clk,rst_n,clear,arm,stop,
    input wire [7:0] pins,change_mask,trigger_mask,trigger_value,
    input wire pop, output wire [31:0] data,
    output wire empty,full, output wire [6:0] count,
    output reg armed,triggered,overflow
);
    reg [7:0] last;
    reg [15:0] elapsed;
    wire trigger_match=(pins & trigger_mask)==(trigger_value & trigger_mask);
    wire trigger_now=armed && !triggered && trigger_match;
    wire changed=|((pins ^ last) & change_mask);
    wire heartbeat=elapsed==16'hffff;
    wire capture=armed && (trigger_now || (triggered && (changed || heartbeat)));
    wire [31:0] record={heartbeat,trigger_now,6'b0,elapsed,pins};
    weave_fifo #(.WIDTH(32),.LOG_DEPTH(6)) storage(
        .clk(clk),.rst_n(rst_n),.clear(clear),.push(capture),.din(record),
        .pop(pop),.dout(data),.empty(empty),.full(full),.count(count));
    always @(posedge clk) begin
        if (!rst_n || clear) begin
            last<=0; elapsed<=0; armed<=0; triggered<=0; overflow<=0;
        end else if (stop) armed<=0;
        else if (arm) begin armed<=1; triggered<=0; elapsed<=0; last<=pins; overflow<=0; end
        else if (armed) begin
            if (capture) begin
                if (full && !pop) begin overflow<=1; armed<=0; end
                else begin last<=pins; elapsed<=0; if (trigger_now) triggered<=1; end
            end else if (triggered) elapsed<=elapsed+1'b1;
        end
    end
endmodule
