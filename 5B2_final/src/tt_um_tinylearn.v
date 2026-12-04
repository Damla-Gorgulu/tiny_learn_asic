// Extension: native 8x8 grayscale (pixel values 0..16) streaming preprocessor.
// Existing 4x4 load, inference, training, and manual-parameter opcodes unchanged.
// Raw input protocol: opcode 000, uio_in[6]=1 START_FRAME;
//                     opcode 000, uio_in[6]=0 PUSH_PIXEL (ui_in[4:0]).
// Push 64 pixels in 8x8 row-major order; one command strobe per pixel.
// On each 2x2 block, output is 1 iff the FOUR input values sum to >= 32.
// 4x4 pixel 0 is bit 0, pixel 15 is bit 15 (row-major 4x4).
// Class 1 is predicted for a score >= 0.
// An unfinished frame blocks EXECUTE. Any direct 4x4 load cancels it.
// An out-of-range grayscale value (>16) is ignored; retry same pixel.
// raw_frame_ready and raw_input_error are internal observability registers,
// NOT externally exposed through the Tiny Tapeout outputs.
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
    localparam [2:0] S_IDLE  = 3'd0,
                     S_ACC   = 3'd1,
                     S_DEC   = 3'd2,
                     S_UPD_W = 3'd3,
                     S_UPD_B = 3'd4;

    reg [2:0] state;
    reg [15:0] pixels;
    reg signed [3:0] weights [0:15];
    reg signed [5:0] bias;
    reg signed [9:0] acc;
    reg [3:0] index;
    reg [3:0] selected_weight;
    reg prediction, busy, done, update_flag;
    reg train_mode, target_label;
    reg strobe_prev;

    // Streamed 8x8 grayscale preprocessing. We never store the entire 8x8
    // frame: only the first pixel of a horizontal pair and four sums from
    // the first row of each 2-row group are needed.
    reg raw_frame_active;
    reg raw_frame_ready;
    reg raw_input_error;
    reg [5:0] raw_pixel_index;       // 0..63, row-major
    reg [4:0] raw_first_pixel;       // a 5-bit grayscale value (0..16)
    reg [5:0] raw_top_pairs [0:3]; // 2-pixel sums, range 0..32

    // The 2-pixel sum is at most 32 (6 bits); the 2x2 sum at most 64
    // (7 bits). Comparing a sum to 32 is EXACTLY mean(2x2) >= 8.
    wire [5:0] raw_pair_sum =
        {1'b0, raw_first_pixel} + {1'b0, ui_in[4:0]};
    wire [6:0] raw_block_sum =
        {1'b0, raw_top_pairs[raw_pixel_index[2:1]]} +
        {1'b0, raw_pair_sum};
    // Output pixel index = (row / 2) * 4 + (column / 2).
    wire [3:0] raw_output_index =
        {raw_pixel_index[5:4], raw_pixel_index[2:1]};

    integer i;

    wire command_edge = uio_in[3] && !strobe_prev && ena;
    wire signed [3:0] weight_now = weights[index];
    wire signed [9:0] extended_weight = {{6{weight_now[3]}}, weight_now};
    wire signed [9:0] extended_bias   = {{4{bias[5]}}, bias};

    // Weight readback plus status: update_flag, done, busy, prediction.
    // The prediction reported for TRAIN is the PRE-UPDATE prediction.
    assign uo_out  = {weights[selected_weight], update_flag, done, busy, prediction};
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
            update_flag     <= 1'b0;
            train_mode      <= 1'b0;
            target_label    <= 1'b0;
            strobe_prev     <= 1'b0;
            raw_frame_active <= 1'b0;
            raw_frame_ready  <= 1'b0;
            raw_input_error  <= 1'b0;
            raw_pixel_index  <= 6'd0;
            // raw_first_pixel and raw_top_pairs need no reset: every
            // valid 8x8 frame writes them before using their values.
            for (i = 0; i < 16; i = i + 1)
                weights[i] <= 4'sd0;
        end else begin
            strobe_prev <= uio_in[3];
            case (state)
                S_IDLE: begin
                    if (command_edge) begin
                        case (uio_in[2:0])
                            // RAW_8X8: START_FRAME or PUSH_PIXEL.
                            // START_FRAME clears the *image* only, not the
                            // learned weights or bias.
                            3'b000: begin
                                if (uio_in[6]) begin
                                    raw_frame_active <= 1'b1;
                                    raw_frame_ready  <= 1'b0;
                                    raw_input_error  <= 1'b0;
                                    raw_pixel_index  <= 6'd0;
                                    pixels           <= 16'h0000;
                                end else if (raw_frame_active) begin
                                    if (ui_in[7:5] != 3'b000 ||
                                        ui_in[4:0] > 5'd16) begin
                                        // Bad input: ignore this pixel.
                                        // A corrected pixel may be resent.
                                        raw_input_error <= 1'b1;
                                    end else begin
                                        // Even column: cache first pixel.
                                        // Odd column: finish horizontal pair.
                                        if (!raw_pixel_index[0]) begin
                                            raw_first_pixel <= ui_in[4:0];
                                        end else if (!raw_pixel_index[3]) begin
                                            // First row within 2-row group.
                                            raw_top_pairs[raw_pixel_index[2:1]]
                                                <= raw_pair_sum;
                                        end else begin
                                            // Second row: finish 2x2 block.
                                            pixels[raw_output_index] <=
                                                (raw_block_sum >= 7'd32);
                                        end

                                        if (raw_pixel_index == 6'd63) begin
                                            raw_frame_active <= 1'b0;
                                            raw_frame_ready  <= 1'b1;
                                        end else begin
                                            raw_pixel_index <=
                                                raw_pixel_index + 6'd1;
                                        end
                                    end
                                end
                            end
                            3'b001: begin // LOAD_LOW (direct 4x4 mode)
                                pixels[7:0] <= ui_in;
                                raw_frame_active <= 1'b0;
                                raw_frame_ready  <= 1'b0;
                            end
                            3'b010: begin // LOAD_HIGH (direct 4x4 mode)
                                pixels[15:8] <= ui_in;
                                raw_frame_active <= 1'b0;
                                raw_frame_ready  <= 1'b0;
                            end
                            3'b011: if (!raw_frame_active) begin // EXECUTE
                                train_mode   <= uio_in[5];
                                target_label <= uio_in[4];
                                acc          <= extended_bias;
                                index        <= 4'd0;
                                busy         <= 1'b1;
                                done         <= 1'b0;
                                update_flag  <= 1'b0;
                                state        <= S_ACC;
                            end
                            3'b100: selected_weight <= ui_in[3:0];
                            3'b101: weights[selected_weight] <= ui_in[3:0];
                            3'b110: bias <= ui_in[5:0];
                            3'b111: begin                        // CLEAR_MODEL
                                bias        <= 6'sd0;
                                update_flag <= 1'b0;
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
                    // DECIDE happens one cycle after the final accumulation.
                    prediction <= ~acc[9];
                    if (train_mode && (target_label != (~acc[9]))) begin
                        // A mistake: do one more pass to update all active inputs.
                        index <= 4'd0;
                        state <= S_UPD_W;
                    end else begin
                        busy  <= 1'b0;
                        done  <= 1'b1;
                        state <= S_IDLE;
                    end
                end
                S_UPD_W: begin
                    if (pixels[index]) begin
                        if (target_label) begin
                            // Mispredicted class 1 as class 0 => delta = +1.
                            // Signed INT4 max is +7 (0111).
                            if (weights[index] != 4'h7)
                                weights[index] <= weights[index] + 4'd1;
                        end else begin
                            // Mispredicted class 0 as class 1 => delta = -1.
                            // Signed INT4 min is -8 (1000).
                            if (weights[index] != 4'h8)
                                weights[index] <= weights[index] - 4'd1;
                        end
                    end
                    if (index == 4'd15)
                        state <= S_UPD_B;
                    else
                        index <= index + 4'd1;
                end
                S_UPD_B: begin
                    if (target_label) begin
                        // Signed 6-bit bias max is +31 (011111).
                        if (bias != 6'h1F)
                            bias <= bias + 6'd1;
                    end else begin
                        // Signed 6-bit bias min is -32 (100000).
                        if (bias != 6'h20)
                            bias <= bias - 6'd1;
                    end
                    update_flag <= 1'b1; // misclassification triggered training
                    busy        <= 1'b0;
                    done        <= 1'b1;
                    state       <= S_IDLE;
                end
                default: state <= S_IDLE;
            endcase
        end
    end
endmodule
