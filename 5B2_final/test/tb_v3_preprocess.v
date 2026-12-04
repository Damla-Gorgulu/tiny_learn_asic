`timescale 1ns/1ps
// Focused regression of 8x8 preprocessing AND the existing training path.
// Can run with iverilog -g2012 or Verilator --binary --timing.
module tt_um_tinylearn_preprocess_tb;
    reg clk = 1'b0;
    always #5 clk = ~clk;
    reg rst_n = 1'b0;
    reg ena = 1'b1;
    reg [7:0] ui_in = 0;
    reg [7:0] uio_in = 0;
    wire [7:0] uo_out, uio_out, uio_oe;
    reg [4:0] img [0:63];
    integer i;

    tt_um_tinylearn dut (
        .ui_in(ui_in), .uo_out(uo_out), .uio_in(uio_in),
        .uio_out(uio_out), .uio_oe(uio_oe),
        .ena(ena), .clk(clk), .rst_n(rst_n)
    );

    // ctrl contains extra control bits 4..7; strobe is generated here.
    task automatic cmd;
        input [2:0] opcode;
        input [7:0] data;
        input [7:0] ctrl;
        begin
            @(negedge clk);
            ui_in = data;
            uio_in = (ctrl & 8'hF0) | 8'h08 | {5'b0,opcode};
            @(posedge clk); #1;
            @(negedge clk);
            uio_in = 8'h00;
            @(posedge clk); #1;
        end
    endtask

    task automatic start_frame;
        begin
            cmd(3'b000, 8'h00, 8'h40);
        end
    endtask

    task automatic send_frame;
        begin
            start_frame();
            for (integer k=0; k<64; k=k+1)
                cmd(3'b000, {3'b000,img[k]}, 8'h00);
            if (dut.raw_frame_active !== 1'b0 ||
                dut.raw_frame_ready !== 1'b1)
                $fatal(1,"Frame did not complete");
        end
    endtask

    task automatic expect_pixels;
        input [15:0] expected;
        begin
            if (dut.pixels !== expected)
                $fatal(1, "PREPROCESS mismatch: got %04h expected %04h",
                       dut.pixels, expected);
        end
    endtask

    task automatic wait_done;
        integer t;
        begin
            t = 0;
            while (uo_out[2] !== 1'b1 && t < 40) begin
                @(posedge clk); #1;
                t=t+1;
            end
            if (uo_out[2] !== 1'b1)
                $fatal(1,"Timeout waiting for TinyLearn");
        end
    endtask

    initial begin
        repeat (3) @(negedge clk);
        rst_n = 1'b1;

        // 1. All zero 8x8 values -> 16 zero output pixels.
        for(i=0;i<64;i=i+1) img[i] = 5'd0;
        send_frame();
        expect_pixels(16'h0000);
        $display("PASS: zero frame");

        // 2. All 16 -> each 2x2 sum is 64 >= 32.
        for(i=0;i<64;i=i+1) img[i] = 5'd16;
        send_frame();
        expect_pixels(16'hFFFF);
        $display("PASS: full-on frame");

        // 3. Boundary: top-left block = 32 -> 1;
        //    adjacent block = 31 -> 0; all others = 0.
        for(i=0;i<64;i=i+1) img[i] = 5'd0;
        img[0]=5'd16; img[1]=5'd16;
        img[2]=5'd16; img[3]=5'd15;
        send_frame();
        expect_pixels(16'h0001);
        $display("PASS: exact threshold boundary (31 vs 32)");

        // 4. Last 2x2 block (row 6-7, col 6-7) -> bit 15.
        for(i=0;i<64;i=i+1) img[i] = 5'd0;
        img[54]=5'd16; img[55]=5'd16;
        img[62]=5'd16; img[63]=5'd16;
        send_frame();
        expect_pixels(16'h8000);
        $display("PASS: bottom-right block produces bit15");

        // 5. Incomplete raw frame must block EXECUTE.
        start_frame();
        cmd(3'b000,8'd16,8'h00);
        cmd(3'b011,8'h00,8'h00);
        if (dut.state !== 3'd0 || dut.raw_frame_active !== 1'b1)
            $fatal(1,"Incomplete frame incorrectly executed");
        $display("PASS: incomplete frame blocks execute");

        // 6. Invalid grayscale 17 is rejected; index does not advance.
        if (dut.raw_pixel_index !== 6'd1)
            $fatal(1,"Unexpected raw pixel index");
        cmd(3'b000,8'd17,8'h00);
        if (dut.raw_pixel_index !== 6'd1 || dut.raw_input_error !== 1'b1)
            $fatal(1,"Invalid pixel not rejected");
        $display("PASS: invalid grayscale rejected");

        // 7. Starting a fresh frame cancels unfinished reception.
        for(i=0;i<64;i=i+1) img[i] = 5'd0;
        send_frame();
        expect_pixels(16'h0000);
        if (dut.raw_input_error !== 1'b0)
            $fatal(1,"Fresh frame did not clear error");
        $display("PASS: fresh frame after aborted reception");

        // 8. Train on image with only pixel15 active.
        //    Reset model; default score0 predicts 1. Teaching label0 must
        //    decrement w15 and bias to -1.
        cmd(3'b111,8'h00,8'h00); // CLEAR_MODEL
        for(i=0;i<64;i=i+1) img[i] = 5'd0;
        img[54]=5'd16; img[55]=5'd16;
        img[62]=5'd16; img[63]=5'd16;
        send_frame();
        cmd(3'b011,8'h00,8'h20); // train=1, label=0
        wait_done();
        if (uo_out[0] !== 1'b1 || uo_out[3] !== 1'b1 ||
            dut.weights[15] !== 4'hF || dut.bias !== 6'h3F)
            $fatal(1,"On-chip training through raw 8x8 path failed");
        $display("PASS: on-chip training through raw grayscale input");

        // 9. Inference with same raw image yields 0 and does not modify model.
        send_frame();
        cmd(3'b011,8'h00,8'h00); // infer mode
        wait_done();
        if (uo_out[0] !== 1'b0 || dut.acc !== -10'sd2 ||
            dut.weights[15] !== 4'hF || dut.bias !== 6'h3F)
            $fatal(1,"Post-training inference failed");
        $display("PASS: post-training inference and retained model");

        // 10. Existing direct 4x4 2-byte input path remains functional.
        cmd(3'b001, 8'h00,8'h00);
        cmd(3'b010, 8'h80,8'h00);
        expect_pixels(16'h8000);
        cmd(3'b011, 8'h00,8'h00);
        wait_done();
        if (uo_out[0] !== 1'b0)
            $fatal(1,"Direct 4x4 mode regression");
        $display("PASS: old direct 4x4 mode preserved");

        $display("ALL 10 PREPROCESS + TRAINING CHECKS PASSED");
        $finish;
    end
endmodule
