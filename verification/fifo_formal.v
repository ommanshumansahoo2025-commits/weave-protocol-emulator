`default_nettype none
module fifo_formal(input wire clk);
    reg past_valid=0;
    always @(posedge clk) past_valid<=1;
    (* anyseq *) reg push,pop,clear;
    (* anyseq *) reg [7:0] data;
    wire [7:0] dout;
    wire empty,full;
    wire [2:0] count;
    weave_fifo #(.LOG_DEPTH(2)) dut(.clk(clk),.rst_n(past_valid),.clear(clear),
        .push(push),.din(data),.pop(pop),.dout(dout),.empty(empty),.full(full),.count(count));
    reg [7:0] queue [0:3];
    reg [2:0] used;
    integer i;
    wire remove=pop && used>0;
    wire add=push && (used<4 || remove);
    always @(posedge clk) begin
        if (!past_valid || clear) used<=0;
        else begin
            if (remove) for (i=0;i<3;i=i+1) queue[i]<=queue[i+1];
            if (add) queue[used-(remove?1:0)]<=data;
            case ({add,remove})
                2'b10:used<=used+1'b1;
                2'b01:used<=used-1'b1;
                default:used<=used;
            endcase
        end
        if (past_valid) begin
            assert(count==used);
            assert(empty==(used==0));
            assert(full==(used==4));
            if (used>0) assert(dout==queue[0]);
            cover(full && push && pop && !clear);
        end
    end
endmodule
