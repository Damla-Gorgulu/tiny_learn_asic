// TinyLearn milestone 1: serial 16-input perceptron, INFERENCE ONLY.
// Compatible with the Tiny Tapeout SKY130 digital top-level port convention.
// Weights are temporarily programmable via pin commands for verification.
// Milestone 2 will replace/extend the weight management with on-chip learning.
module tt_um_tinylearn (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
    localparam [1:0] S_IDLE = 2'd0,
                     S_ACC  = 2'd1,
                     S_DEC  = 2'd2;

    reg [1:0] state;
    reg [15:0] pixels;
    reg signed [3:0] weights [0:15];
    reg signed [5:0] bias;
    reg signed [9:0] acc;
    reg [3:0] index;
    reg [3:0] selected_weight;
    reg prediction, busy, done;
    reg strobe_prev;
    integer i;

    wire command_edge = uio_in[3] && !strobe_prev && ena;
    wire signed [3:0] weight_now = weights[index];
    wire signed [9:0] extended_weight = {{6{weight_now[3]}}, weight_now};
    wire signed [9:0] extended_bias   = {{4{bias[5]}}, bias};

    // [7:4] selected weight readback; [3] reserved update flag (0 for now).
    // [2] done (sticky), [1] busy, [0] prediction.
    assign uo_out = {weights[selected_weight], 1'b0, done, busy, prediction};
    assign uio_out = 8'h00;
    assign uio_oe  = 8'h00;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state           <= S_IDLE;
            pixels          <= 16'h0000;
            bias            <= 6'sd0;
            acc             <= 10'sd0;
            index           <= 4'd0;
            selected_weight <= 4'd0;
            prediction      <= 1'b0;
            busy            <= 1'b0;
            done            <= 1'b0;
            strobe_prev     <= 1'b0;
            for (i = 0; i < 16; i = i + 1)
                weights[i] <= 4'sd0;
        end else begin
            strobe_prev <= uio_in[3];
            case (state)
                S_IDLE: begin
                    if (command_edge) begin
                        case (uio_in[2:0])
                            3'b001: pixels[7:0]  <= ui_in;       // LOAD_LOW
                            3'b010: pixels[15:8] <= ui_in;       // LOAD_HIGH
                            3'b011: begin                        // EXECUTE
                                if (!uio_in[5]) begin           // Training mode not implemented yet
                                    acc   <= extended_bias;
                                    index <= 4'd0;
                                    busy  <= 1'b1;
                                    done  <= 1'b0;
                                    state <= S_ACC;
                                end
                            end
                            3'b100: selected_weight <= ui_in[3:0];
                            3'b101: weights[selected_weight] <= ui_in[3:0];
                            3'b110: bias <= ui_in[5:0];
                            3'b111: begin                        // CLEAR_MODEL
                                bias <= 6'sd0;
                                for (i = 0; i < 16; i = i + 1)
                                    weights[i] <= 4'sd0;
                            end
                            default: ;
                        endcase
                    end
                end
                S_ACC: begin
                    if (pixels[index])
                        acc <= acc + extended_weight;
                    if (index == 4'd15)
                        state <= S_DEC;
                    else
                        index <= index + 4'd1;
                end
                S_DEC: begin
                    // S_DEC is one cycle AFTER the last registered accumulation.
                    prediction <= ~acc[9];
                    busy <= 1'b0;
                    done <= 1'b1;
                    state <= S_IDLE;
                end
                default: state <= S_IDLE;
            endcase
        end
    end
endmodule
