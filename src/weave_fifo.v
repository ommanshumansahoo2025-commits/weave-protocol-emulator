`default_nettype none
// Non-fallthrough FIFO. A full FIFO accepts a replacement on a concurrent pop.
module weave_fifo #(parameter WIDTH=8, parameter LOG_DEPTH=3)(
    input wire clk, rst_n, clear,
    input wire push, input wire [WIDTH-1:0] din,
    input wire pop, output wire [WIDTH-1:0] dout,
    output wire empty, full, output reg [LOG_DEPTH:0] count
);
    localparam DEPTH=1<<LOG_DEPTH;
    reg [WIDTH-1:0] mem [0:DEPTH-1];
    reg [LOG_DEPTH-1:0] rd, wr;
    assign empty=(count==0);
    assign full=(count==DEPTH);
    assign dout=mem[rd];
    wire take_pop=pop && !empty;
    wire take_push=push && (!full || take_pop);
    always @(posedge clk) begin
        if (take_push && !clear && rst_n) mem[wr]<=din;
        if (!rst_n || clear) begin rd<=0; wr<=0; count<=0; end
        else begin
            if (take_pop) rd<=rd+1'b1;
            if (take_push) wr<=wr+1'b1;
            case ({take_push,take_pop})
                2'b10: count<=count+1'b1;
                2'b01: count<=count-1'b1;
                default: count<=count;
            endcase
        end
    end
endmodule
