// TinyLearn v2: 16-input INT4 perceptron with ON-CHIP TRAINING.
// Uses the same Tiny Tapeout pin protocol as v1 (inference only).

// Pixel 0 is bit 0; pixel 15 is bit 15.
// Class 1 is predicted for score >= 0.

module tt_um_tinylearn (
    input  wire [7:0] ui_in, //8-bit input for loading image data or programming weights
    output wire [7:0] uo_out, //8-bit output for prediction, status and weight readback
    input  wire [7:0] uio_in, //Commands, training mode and target label
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena, //Enables command acceptance
    input  wire       clk, 
    input  wire       rst_n
);

    localparam [2:0] S_IDLE  = 3'd0, //Wait for commands and load images
                     S_ACC   = 3'd1, //Calculate the weighted sum
                     S_DEC   = 3'd2, //Determine prediction and whether training is needed
                     S_UPD_W = 3'd3, //Modify active weights if prediction is wrong
                     S_UPD_B = 3'd4; //Modify the bias and finish training

    reg [2:0] state;

    reg [15:0] pixels; //Current 4×4 input image
    reg signed [3:0] weights [0:15]; //16 trainable weights, −8 to +7
    reg signed [5:0] bias; //Trainable bias, −32 to +31
    reg signed [9:0] acc; //Current weighted sum

    reg [3:0] index; //Tracks which of the 16 pixels is currently being processed.
    reg [3:0] selected_weight; //Chooses a weight for manual programming or readback.

    reg prediction; //Stores the predicted class (0 or 1).
    reg busy; //Indicates an operation is in progress.
    reg done; //Indicates the operation has finished.
    reg update_flag; //Indicates that a learning update occurred.

    reg train_mode; //Stores whether the current operation is training or inference.
    reg target_label; //Stores the correct class supplied by the host.
    reg strobe_prev; // Detects  a new incoming command.

    integer i;

    wire command_edge =
        uio_in[3] && !strobe_prev && ena; //This detects when the command strobe changes from 0 to 1. (It prevents a command from being repeatedly executed while its strobe remains high)

    wire signed [3:0] weight_now =
        weights[index]; //selects the weight corresponding to the current pixel.

    wire signed [9:0] extended_weight =
        {{6{weight_now[3]}}, weight_now}; //performs sign extension from 4 bits to 10 bits. (preserves the signed value when adding it to the 10-bit accumulator)

    wire signed [9:0] extended_bias =
        {{4{bias[5]}}, bias}; //performs sign extension from 6 bits to 10 bits.

    // uo_out[7:4] = selected weight
    // uo_out[3]   = update occurred
    // uo_out[2]   = done
    // uo_out[1]   = busy
    // uo_out[0]   = prediction (pre-update)

    assign uo_out = {
        weights[selected_weight], //Currently selected 4-bit weight
        update_flag, //Whether a learning update occurred
        done, //Operation completed
        busy, //Operation in progress
        prediction //	Predicted class
    }; //concatenates signals into one 8-bit output bus.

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

            for (i = 0; i < 16; i = i + 1)
                weights[i] <= 4'sd0;

        end else begin

            strobe_prev <= uio_in[3];

            case (state)

                // ----------------------------
                // IDLE: accept commands
                // ----------------------------

                S_IDLE: begin

                    if (command_edge) begin

                        case (uio_in[2:0])

                            // Load pixels 0-7
                            3'b001:
                                pixels[7:0] <= ui_in;

                            // Load pixels 8-15
                            3'b010:
                                pixels[15:8] <= ui_in;

                            // Execute inference or training
                            3'b011: begin

                                train_mode   <= uio_in[5]; //Record whether this is training or inference.
                                target_label <= uio_in[4]; //Record the true label for training.

                                acc   <= extended_bias; //Initialise the accumulator to the current bias.
                                index <= 4'd0; //Set the pixel index to zero.

                                busy        <= 1'b1;
                                done        <= 1'b0;
                                update_flag <= 1'b0;

                                state <= S_ACC;

                            end

                            // Select weight for read/write
                            3'b100:
                                selected_weight <= ui_in[3:0];

                            // Write weight manually
                            3'b101:
                                weights[selected_weight] <= ui_in[3:0];

                            // Write bias manually
                            3'b110:
                                bias <= ui_in[5:0];

                            // Reset weights and bias
                            3'b111: begin

                                bias <= 6'sd0;
                                update_flag <= 1'b0;

                                for (i = 0; i < 16; i = i + 1)
                                    weights[i] <= 4'sd0;

                            end

                            default: ;

                        endcase

                    end

                end

                // ----------------------------
                // INFERENCE: accumulate score
                // ----------------------------

                S_ACC: begin

                    if (pixels[index])
                        acc <= acc + extended_weight; //If pixels[index] = 1, add the corresponding signed weight.

                    if (index == 4'd15)
                        state <= S_DEC;
                    else
                        index <= index + 4'd1; //Move to the next index.

                end

                // ----------------------------
                // DECIDE: predict and compare
                // ----------------------------

                S_DEC: begin

                    prediction <= ~acc[9]; //Sign bit = 0 → score is nonnegative → predict 1, Sign bit = 1 → score is negative → predict 0.

                    if (
                        train_mode &&
                        (target_label != (~acc[9]))
                    ) begin

                        // Incorrect prediction:
                        // start weight-update pass.

                        index <= 4'd0;
                        state <= S_UPD_W;

                    end else begin

                        // Inference-only, or correct
                        // training prediction.

                        busy  <= 1'b0;
                        done  <= 1'b1;
                        state <= S_IDLE;

                    end

                end

                // ----------------------------
                // TRAINING: update weights
                // ----------------------------

                S_UPD_W: begin

                    if (pixels[index]) begin

                        if (target_label) begin

                            // True class = 1
                            // Wrong prediction = 0
                            // Therefore delta = +1

                            // Saturate at +7
                            if (weights[index] != 4'h7)
                                weights[index] <=
                                    weights[index] + 4'd1;

                        end else begin

                            // True class = 0
                            // Wrong prediction = 1
                            // Therefore delta = -1

                            // Saturate at -8
                            if (weights[index] != 4'h8)
                                weights[index] <=
                                    weights[index] - 4'd1;

                        end

                    end

                    if (index == 4'd15)
                        state <= S_UPD_B;
                    else
                        index <= index + 4'd1;

                end

                // ----------------------------
                // TRAINING: update bias
                // ----------------------------

                S_UPD_B: begin

                    if (target_label) begin

                        // Bias saturation at +31
                        if (bias != 6'h1F)
                            bias <= bias + 6'd1;

                    end else begin

                        // Bias saturation at -32
                        if (bias != 6'h20)
                            bias <= bias - 6'd1;

                    end

                    update_flag <= 1'b1;

                    busy  <= 1'b0;
                    done  <= 1'b1;
                    state <= S_IDLE;

                end

                default:
                    state <= S_IDLE;

            endcase

        end
    end

endmodule

