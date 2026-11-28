`timescale 1ns/1ps

module tt_um_tinylearn_tb;

    reg [7:0] ui_in = 8'h00;
    wire [7:0] uo_out;

    reg [7:0] uio_in = 8'h00;
    wire [7:0] uio_out;
    wire [7:0] uio_oe;

    reg ena = 1'b1;
    reg clk = 1'b0;
    reg rst_n = 1'b0;

    integer cases = 0;
    integer cycles;
    integer k;

    tt_um_tinylearn dut (
        .ui_in(ui_in),
        .uo_out(uo_out),
        .uio_in(uio_in),
        .uio_out(uio_out),
        .uio_oe(uio_oe),
        .ena(ena),
        .clk(clk),
        .rst_n(rst_n)
    );

    always #5 clk = ~clk;

    // -----------------------------
    // Failure handler
    // -----------------------------

    task fail;
        input [8*160-1:0] message;
        begin
            $display("FAIL: %0s at t=%0t", message, $time);
            $fatal(1, "TinyLearn regression failed");
        end
    endtask

    // -----------------------------
    // Reset chip
    // -----------------------------

    task pulse_reset;
        begin

            @(negedge clk);
            rst_n = 1'b0;
            uio_in = 8'b0;
            ui_in = 8'b0;

            repeat (2) @(negedge clk);

            if (uo_out[3:0] !== 4'b0)
                fail("Reset did not clear status");

            rst_n = 1'b1;
            @(negedge clk);

        end
    endtask

    // -----------------------------
    // Send command
    // -----------------------------

    task send_command;
        input [2:0] opcode;
        input [7:0] payload;

        begin

            @(negedge clk);

            ui_in = payload;

            uio_in = {
                2'b00,
                1'b0,
                1'b0,
                1'b1,
                opcode
            };

            @(negedge clk);
            uio_in = 8'h00;

            @(negedge clk);

        end
    endtask

    // -----------------------------
    // Load image
    // -----------------------------

    task load_image;
        input [15:0] image_bits;

        begin

            send_command(
                3'b001,
                image_bits[7:0]
            );

            send_command(
                3'b010,
                image_bits[15:8]
            );

        end
    endtask

    // -----------------------------
    // Weight access
    // -----------------------------

    task select_weight;
        input [3:0] slot;

        begin
            send_command(
                3'b100,
                {4'h0, slot}
            );
        end
    endtask

    task check_weight;
        input [3:0] slot;
        input [3:0] expected;

        begin

            select_weight(slot);

            if (uo_out[7:4] !== expected) begin

                $display(
                    "Weight %0d expected %h got %h",
                    slot,
                    expected,
                    uo_out[7:4]
                );

                fail("Weight mismatch");

            end

        end
    endtask

    task set_weight;
        input [3:0] slot;
        input [3:0] value;

        begin

            select_weight(slot);

            send_command(
                3'b101,
                {4'h0, value}
            );

            check_weight(slot, value);

        end
    endtask

    // -----------------------------
    // Bias access
    // -----------------------------

    task set_bias;
        input [5:0] value;

        begin

            send_command(
                3'b110,
                {2'b00, value}
            );

        end
    endtask

    task check_bias;
        input [5:0] expected;

        begin

            if (dut.bias !== $signed(expected)) begin

                $display(
                    "Bias expected %0d got %0d",
                    $signed(expected),
                    dut.bias
                );

                fail("Bias mismatch");

            end

        end
    endtask

    // -----------------------------
    // Run inference or training
    // -----------------------------

    task run_image;

        input [15:0] image_bits;
        input train_enable;
        input target;

        input integer expected_score;
        input expected_prediction;
        input expected_update;
        input integer expected_cycles;

        begin

            load_image(image_bits);

            @(negedge clk);

            ui_in = 8'h00;

            uio_in = {
                2'b00,
                train_enable,
                target,
                1'b1,
                3'b011
            };

            @(posedge clk);
            #1;

            if (
                uo_out[1] !== 1'b1 ||
                uo_out[2] !== 1'b0
            )
                fail("EXECUTE handshake incorrect");

            if (uo_out[3] !== 1'b0)
                fail("Update flag not cleared");

            @(negedge clk);
            uio_in = 8'h00;

            cycles = 0;

            while (
                uo_out[2] !== 1'b1 &&
                cycles < 40
            ) begin

                @(posedge clk);
                #1;

                cycles = cycles + 1;

            end

            if (cycles >= 40)
                fail("Operation timed out");

            if (cycles != expected_cycles) begin

                $display(
                    "Expected %0d cycles, got %0d",
                    expected_cycles,
                    cycles
                );

                fail("Incorrect operation latency");

            end

            if (uo_out[0] !== expected_prediction)
                fail("Prediction mismatch");

            if ($signed(dut.acc) !== expected_score) begin

                $display(
                    "Expected score %0d got %0d",
                    expected_score,
                    dut.acc
                );

                fail("Accumulator mismatch");

            end

            if (uo_out[3] !== expected_update)
                fail("Update flag mismatch");

            if (uo_out[1] !== 1'b0)
                fail("Busy did not clear");

            @(negedge clk);

            if (uo_out[2] !== 1'b1)
                fail("Done not sticky");

            cases = cases + 1;

            $display(
                "PASS case %0d: x=%04h train=%0b target=%0b score=%0d pred=%0b updated=%0b cycles=%0d",
                cases,
                image_bits,
                train_enable,
                target,
                expected_score,
                expected_prediction,
                expected_update,
                cycles
            );

        end

    endtask

    // -----------------------------
    // Main test sequence
    // -----------------------------

    initial begin

        repeat (3) @(negedge clk);
        rst_n = 1'b1;

        send_command(3'b111, 8'h00);

        if (
            uio_out !== 8'h00 ||
            uio_oe !== 8'h00
        )
            fail("Bidirectional pins incorrect");

        // ======================================
        // TEST GROUP 1: Original inference tests
        // ======================================

        set_weight(4'd0, 4'hE); // -2
        set_weight(4'd1, 4'h3); // +3
        set_bias(6'h3F);       // -1

        run_image(16'h0000,0,0,-1,0,0,17);
        run_image(16'h0001,0,0,-3,0,0,17);
        run_image(16'h0002,0,0, 2,1,0,17);
        run_image(16'h0003,0,0, 0,1,0,17);

        send_command(3'b111, 8'h00);

        set_weight(4'd0, 4'h0);
        run_image(16'h0000,0,0,0,1,0,17);

        // Minimum score = -160

        for (k=0; k<16; k=k+1)
            set_weight(k[3:0],4'h8);

        set_bias(6'h20);

        run_image(16'hFFFF,0,0,-160,0,0,17);

        // Maximum score = 143

        for (k=0; k<16; k=k+1)
            set_weight(k[3:0],4'h7);

        set_bias(6'h1F);

        run_image(16'hFFFF,0,0,143,1,0,17);

        pulse_reset();

        run_image(16'h0000,0,0,0,1,0,17);

        // ======================================
        // TEST GROUP 2: Correct training example
        // ======================================

        // Zero score predicts class 1.
        // Correct label = 1 => no update.

        run_image(16'h8000,1,1,0,1,0,17);

        check_weight(4'd15,4'h0);
        check_bias(6'h00);

        // ======================================
        // TEST GROUP 3: Negative weight update
        // ======================================

        // Prediction = 1, true label = 0.
        // Only pixel 15 active.

        run_image(16'h8000,1,0,0,1,1,34);

        check_weight(4'd15,4'hF); // -1
        check_weight(4'd14,4'h0);
        check_bias(6'h3F);        // -1

        // Inference should now produce class 0.

        run_image(16'h8000,0,0,-2,0,0,17);

        // Training same correctly classified
        // input must not change the weights.

        run_image(16'h8000,1,0,-2,0,0,17);

        check_weight(4'd15,4'hF);
        check_bias(6'h3F);

        // ======================================
        // TEST GROUP 4: Bias-only update
        // ======================================

        pulse_reset();

        // Empty input => only bias changes.

        run_image(16'h0000,1,0,0,1,1,34);

        check_weight(4'd0,4'h0);
        check_weight(4'd15,4'h0);
        check_bias(6'h3F);

        // ======================================
        // TEST GROUP 5: Positive weight update
        // ======================================

        pulse_reset();

        set_weight(4'd0,4'hE); // -2
        set_bias(6'h3F);      // -1

        // Score = -3 => predicts 0.
        // True class = 1.
        // Both active weights increment.

        run_image(16'h0003,1,1,-3,0,1,34);

        check_weight(4'd0,4'hF); // -1
        check_weight(4'd1,4'h1); // +1
        check_weight(4'd2,4'h0);
        check_bias(6'h00);

        // ======================================
        // TEST GROUP 6: Weight saturation +7
        // ======================================

        pulse_reset();

        set_weight(4'd0,4'h7);
        set_bias(6'h20); // -32

        run_image(16'h0001,1,1,-25,0,1,34);

        // +7 cannot increase further.
        check_weight(4'd0,4'h7);
        check_bias(6'h21); // -31

        // ======================================
        // TEST GROUP 7: Weight saturation -8
        // ======================================

        pulse_reset();

        set_weight(4'd0,4'h8);
        set_bias(6'h1F); // +31

        run_image(16'h0001,1,0,23,1,1,34);

        // -8 cannot decrease further.
        check_weight(4'd0,4'h8);
        check_bias(6'h1E); // +30

        // ======================================
        // TEST GROUP 8: Upper bias saturation
        // ======================================

        pulse_reset();

        for (k=0; k<16; k=k+1)
            set_weight(k[3:0],4'h8);

        set_bias(6'h1F); // +31

        run_image(16'hFFFF,1,1,-97,0,1,34);

        // Bias must remain +31.
        check_bias(6'h1F);

        // Weight -8 should become -7.
        check_weight(4'd0,4'h9);

        // ======================================
        // TEST GROUP 9: Lower bias saturation
        // ======================================

        pulse_reset();

        for (k=0; k<16; k=k+1)
            set_weight(k[3:0],4'h7);

        set_bias(6'h20); // -32

        run_image(16'hFFFF,1,0,80,1,1,34);

        // Bias must remain -32.
        check_bias(6'h20);

        // Weight +7 should become +6.
        check_weight(4'd0,4'h6);

        // ======================================
        // TEST GROUP 10: Multistep training
        // ======================================

        pulse_reset();

        // Step 1
        run_image(16'h0001,1,0,0,1,1,34);

        check_weight(4'd0,4'hF);
        check_bias(6'h3F);

        // Step 2
        run_image(16'h0002,1,1,-1,0,1,34);

        check_weight(4'd1,4'h1);
        check_bias(6'h00);

        // Step 3
        run_image(16'h0003,1,0,0,1,1,34);

        check_weight(4'd0,4'hE);
        check_weight(4'd1,4'h0);
        check_bias(6'h3F);

        // Step 4
        run_image(16'h0002,1,1,-1,0,1,34);

        check_weight(4'd0,4'hE);
        check_weight(4'd1,4'h1);
        check_bias(6'h00);

        // Inference after learning
        run_image(16'h0001,0,0,-2,0,0,17);

        // ======================================
        // COMPLETE
        // ======================================

        $display(
            "ALL RTL INFERENCE AND TRAINING TESTS PASSED (%0d transactions)",
            cases
        );

        $finish;

    end

endmodule
