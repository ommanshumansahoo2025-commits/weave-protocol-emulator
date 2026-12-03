`default_nettype none
// SPI mode 0, MSB first. SCLK <= clk/8, CS high >= 4 clk cycles.
// Frames commit on CS rising only when exactly 64 bits and a valid CRC arrived.
module weave_spi(
    input wire clk,rst_n,sclk,mosi,cs_n,
    output wire miso,
    input wire [63:0] response,
    output reg [63:0] request,
    output reg request_valid, frame_error
);
    (* async_reg="true" *) reg [1:0] sclk_sync,mosi_sync,cs_sync;
    reg sclk_old,cs_old;
    reg [6:0] bits;
    reg [63:0] rx,tx;
    reg [7:0] crc;
    wire crc_bit=crc[7]^mosi_sync[1];
    assign miso=cs_sync[1]?1'b0:tx[63];
    always @(posedge clk) begin
        if (!rst_n) begin
            sclk_sync<=0; mosi_sync<=0; cs_sync<=2'b11; sclk_old<=0; cs_old<=1;
            bits<=0; rx<=0; tx<=0; crc<=0; request<=0; request_valid<=0; frame_error<=0;
        end else begin
            sclk_sync<={sclk_sync[0],sclk}; mosi_sync<={mosi_sync[0],mosi}; cs_sync<={cs_sync[0],cs_n};
            sclk_old<=sclk_sync[1]; cs_old<=cs_sync[1];
            request_valid<=0; frame_error<=0;
            if (cs_old && !cs_sync[1]) begin bits<=0; rx<=0; tx<=response; crc<=0; end
            else if (!cs_sync[1]) begin
                if (!sclk_old && sclk_sync[1]) begin
                    rx<={rx[62:0],mosi_sync[1]};
                    if (bits<65) bits<=bits+1'b1;
                    if (bits<56) crc<={crc[6:0],1'b0} ^ (crc_bit?8'h07:8'h00);
                end
                if (sclk_old && !sclk_sync[1]) tx<={tx[62:0],1'b0};
            end
            if (!cs_old && cs_sync[1]) begin
                if (bits==64 && rx[63:56]==8'ha5 && rx[7:0]==crc) begin request<=rx; request_valid<=1; end
                else frame_error<=1;
            end
        end
    end
endmodule
