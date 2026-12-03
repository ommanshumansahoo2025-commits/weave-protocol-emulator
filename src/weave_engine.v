`default_nettype none
module weave_engine(
    input wire clk, rst_n, start, stop, clear_fault,
    input wire [5:0] start_pc,
    input wire prog_we, input wire [5:0] prog_addr,
    input wire [31:0] prog_data, output wire [31:0] prog_read,
    input wire [7:0] pins, events,
    output wire [7:0] event_set, event_clear,
    input wire tx_empty, input wire [7:0] tx_data, output wire tx_pop,
    input wire rx_full, output wire [7:0] rx_data, output wire rx_push,
    output reg running, output reg [3:0] fault,
    output reg [7:0] pin_out, pin_oe,
    output wire [31:0] debug
);
    reg [31:0] program_mem [0:63];
    reg [63:0] valid;
    reg [5:0] pc;
    reg [7:0] x,y,osr,isr;
    reg [11:0] delay_left,waited;
    wire [31:0] insn=program_mem[pc];
    wire [3:0] op=insn[31:28];
    wire [11:0] timing=insn[27:16];
    wire [15:0] arg=insn[15:0];
    wire execute=running && !stop && delay_left==0 && valid[pc];
    wire pins_match=(pins & arg[15:8])==(arg[7:0] & arg[15:8]);
    wire event_match=(events & arg[7:0])==arg[7:0];
    wire blocking=(op==2 || op==7 || op==8 || (op==9 && arg[15:12]==2));
    wire ready=(op==2)?pins_match:(op==7)?!tx_empty:(op==8)?!rx_full:event_match;
    wire timeout=timing!=0 && waited==timing-1'b1;
    wire out_bit=arg[3]?osr[7]:osr[0];
    wire [7:0] bit_mask=8'b1 << arg[2:0];
    wire [7:0] alu_input=arg[15:12]==0?x:arg[15:12]==1?y:arg[15:12]==2?osr:isr;
    wire [7:0] move_source=arg[1:0]==0?x:arg[1:0]==1?y:arg[1:0]==2?osr:isr;
    reg [7:0] alu_result;
    reg take_branch;
    always @* begin
        case (arg[11:8])
            0:alu_result=alu_input ^ arg[7:0];
            1:alu_result=alu_input & arg[7:0];
            2:alu_result=alu_input | arg[7:0];
            3:alu_result=alu_input + arg[7:0];
            4:alu_result={alu_input[0],alu_input[7:1]};
            5:alu_result=~alu_input;
            default:alu_result=alu_input;
        endcase
        case (arg[15:12])
            0:take_branch=1;
            1,2:take_branch=x!=0;
            3,4:take_branch=y!=0;
            5:take_branch=osr!=0;
            6:take_branch=isr!=0;
            7:take_branch=pins[arg[11:9]]==arg[8];
            default:take_branch=0;
        endcase
    end
    assign tx_pop=execute && op==7 && !tx_empty;
    assign rx_push=execute && op==8 && !rx_full;
    assign rx_data=isr;
    assign event_set=execute && op==9 && arg[15:12]==0?arg[7:0]:8'b0;
    assign event_clear=execute && op==9 && arg[15:12]==1?arg[7:0]:8'b0;
    assign prog_read=valid[prog_addr]?program_mem[prog_addr]:32'b0;
    assign debug={fault,running,5'b0,pc,osr,isr};
    // Memory contents are not reset. A reset valid bitmap guards every fetch.
    always @(posedge clk) begin
        if (prog_we && !running && rst_n) program_mem[prog_addr]<=prog_data;
        if (!rst_n) begin
            valid<=0; pc<=0; x<=0; y<=0; osr<=0; isr<=0;
            delay_left<=0; waited<=0; running<=0; fault<=0; pin_out<=0; pin_oe<=0;
        end else begin
            if (prog_we && !running) valid[prog_addr]<=1;
            if (clear_fault) fault<=0;
            if (stop) begin running<=0; pin_oe<=0; delay_left<=0; waited<=0; end
            else if (start && !running) begin
                pc<=start_pc; running<=1; fault<=0; delay_left<=0; waited<=0;
                x<=0; y<=0; osr<=0; isr<=0; pin_out<=0; pin_oe<=0;
            end else if (running) begin
                if (delay_left!=0) delay_left<=delay_left-1'b1;
                else if (!valid[pc]) begin running<=0; fault<=1; pin_oe<=0; end
                else if (blocking && !ready) begin
                    if (timeout) begin running<=0; fault<=3; pin_oe<=0; end
                    else waited<=waited+1'b1;
                end else begin
                    pc<=pc+1'b1; waited<=0;
                    delay_left<=blocking?12'b0:timing;
                    case (op)
                        0:begin end
                        1:begin pin_out<=arg[7:0]; pin_oe<=arg[15:8]; end
                        2:begin end
                        3:begin
                            pin_out<=(pin_out & ~bit_mask) | ((arg[4]?1'b0:out_bit)?bit_mask:8'b0);
                            pin_oe<=(pin_oe & ~bit_mask) | ((arg[4]?!out_bit:1'b1)?bit_mask:8'b0);
                            osr<=arg[3]?{osr[6:0],1'b0}:{1'b0,osr[7:1]};
                        end
                        4:isr<=arg[3]?{isr[6:0],pins[arg[2:0]]}:{pins[arg[2:0]],isr[7:1]};
                        5:begin
                            if (take_branch) pc<=arg[5:0];
                            if (arg[15:12]==2 && x!=0) x<=x-1'b1;
                            if (arg[15:12]==4 && y!=0) y<=y-1'b1;
                            if (arg[15:12]>7) begin running<=0; fault<=2; pin_oe<=0; end
                        end
                        6:begin
                            case (arg[15:12])
                                0:x<=arg[7:0]; 1:y<=arg[7:0];
                                2:osr<=arg[7:0]; 3:isr<=arg[7:0];
                                4:x<=move_source; 5:y<=move_source;
                                6:osr<=move_source; 7:isr<=move_source;
                                default:begin running<=0; fault<=2; pin_oe<=0; end
                            endcase
                        end
                        7:osr<=tx_data;
                        8:begin end
                        9:if (arg[15:12]>2) begin running<=0; fault<=2; pin_oe<=0; end
                        10:begin
                            case (arg[15:12])
                                0:x<=alu_result; 1:y<=alu_result;
                                2:osr<=alu_result; 3:isr<=alu_result;
                                default:begin running<=0; fault<=2; pin_oe<=0; end
                            endcase
                            if (arg[11:8]>5) begin running<=0; fault<=2; pin_oe<=0; end
                        end
                        11:pin_out<=(pin_out & ~arg[15:8]) | (arg[7:0] & arg[15:8]);
                        12:isr<=pins & arg[7:0];
                        13:if (!pins_match) begin running<=0; fault<=4; pin_oe<=0; end
                        14:pin_oe<=(pin_oe & ~arg[15:8]) | (arg[7:0] & arg[15:8]);
                        15:begin running<=0; pin_oe<=0; end
                        default:begin running<=0; fault<=2; pin_oe<=0; end
                    endcase
                end
            end
        end
    end
endmodule
