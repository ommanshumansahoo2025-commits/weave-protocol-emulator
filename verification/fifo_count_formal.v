`default_nettype none
module fifo_count_formal #(parameter LOG_DEPTH=3)(input wire clk);
    localparam DEPTH=1<<LOG_DEPTH;
    reg initialized=0;
    always @(posedge clk) initialized<=1;
    (* anyseq *) reg push,pop,clear;
    wire empty,full;
    wire [7:0] unused_data;
    wire [LOG_DEPTH:0] count;
    weave_fifo #(.LOG_DEPTH(LOG_DEPTH)) dut(.clk(clk),.rst_n(initialized),.clear(clear),
        .push(push),.din(8'b0),.pop(pop),.dout(unused_data),.empty(empty),.full(full),.count(count));
    reg [LOG_DEPTH:0] expected;
    wire remove=pop && expected!=0;
    wire add=push && (expected<DEPTH || remove);
    always @(posedge clk) begin
        if (!initialized || clear) expected<=0;
        else expected<=expected + (add?1'b1:1'b0) - (remove?1'b1:1'b0);
        if (initialized) begin
            assert(count==expected);
            assert(count<=DEPTH);
            assert(empty==(expected==0));
            assert(full==(expected==DEPTH));
        end
    end
endmodule
