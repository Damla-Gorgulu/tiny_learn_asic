`timescale 1ns/1ps
module tt_um_tinylearn_tb;
    reg [7:0] ui_in = 8'h00;
    wire [7:0] uo_out;
    reg [7:0] uio_in = 8'h00;
    wire [7:0] uio_out, uio_oe;
    reg ena = 1'b1;
    reg clk = 1'b0;
    reg rst_n = 1'b0;
    integer errors = 0;
    integer cases = 0;
    integer k;

    tt_um_tinylearn dut (
        .ui_in(ui_in), .uo_out(uo_out), .uio_in(uio_in),
        .uio_out(uio_out), .uio_oe(uio_oe),
        .ena(ena), .clk(clk), .rst_n(rst_n)
    );
    always #5 clk = ~clk;

    task fail;
      input [8*120-1:0] msg;
      begin
        $display("FAIL: %0s at t=%0t", msg, $time);
        errors = errors + 1;
        $fatal(1, "TinyLearn testbench failure");
      end
    endtask

    // uio_in[3] must be high for a sampled rising edge, then sampled low.
    task send_command;
      input [2:0] opcode;
      input [7:0] payload;
      begin
        @(negedge clk);
        ui_in = payload;
        uio_in = {4'b0000, 1'b1, opcode};
        @(negedge clk);
        uio_in[3] = 1'b0;
        @(negedge clk); // leave a sampled low cycle before the next command
      end
    endtask

    task load_image;
      input [15:0] image_bits;
      begin
        send_command(3'b001, image_bits[7:0]);
        send_command(3'b010, image_bits[15:8]);
      end
    endtask

    task set_weight;
      input [3:0] slot;
      input [3:0] value;
      begin
        send_command(3'b100, {4'b0000,slot});
        send_command(3'b101, {4'b0000,value});
        if (uo_out[7:4] !== value)
          fail("Weight write/readback mismatch");
      end
    endtask

    task check_image;
      input [15:0] image_bits;
      input integer expected_score;
      input expected_label;
      integer timeout;
      begin
        load_image(image_bits);
        send_command(3'b011, 8'h00);
        if (uo_out[1] !== 1'b1)
          fail("Busy did not assert");
        timeout = 0;
        while (uo_out[2] !== 1'b1 && timeout < 32) begin
          @(negedge clk);
          timeout = timeout + 1;
        end
        if (timeout >= 32) fail("Inference timed out");
        if (uo_out[0] !== expected_label)
          fail("Prediction mismatch");
        if ($signed(dut.acc) !== expected_score)
          fail("Accumulator score mismatch");
        if (uo_out[1] !== 1'b0)
          fail("Busy did not clear");
        @(negedge clk);
        if (uo_out[2] !== 1'b1)
          fail("Done not sticky");
        cases = cases + 1;
        $display("PASS case %0d: image=%04h score=%0d class=%0d", cases,
                 image_bits, expected_score, expected_label);
      end
    endtask

    initial begin
      repeat (3) @(negedge clk);
      rst_n = 1'b1;
      send_command(3'b111, 8'h00);
      if (uio_out !== 8'h00 || uio_oe !== 8'h00)
        fail("Bidirectional pins not disabled");

      // w[0]=-2, w[1]=+3, all others zero, bias=-1.
      set_weight(4'd0, 4'hE);
      set_weight(4'd1, 4'h3);
      send_command(3'b110, 8'h3F);
      check_image(16'h0000, -1, 1'b0);
      check_image(16'h0001, -3, 1'b0);
      check_image(16'h0002,  2, 1'b1);
      check_image(16'h0003,  0, 1'b1);

      // Reset learned model contents by command (not a power reset).
      send_command(3'b111, 8'h00);
      set_weight(4'd0, 4'h0);
      check_image(16'h0000, 0, 1'b1);

      // Test both numeric extrema (10-bit accumulator must not overflow).
      for (k = 0; k < 16; k = k + 1)
        set_weight(k, 4'h8); // -8
      send_command(3'b110, 8'h20); // -32
      check_image(16'hFFFF, -160, 1'b0);

      for (k = 0; k < 16; k = k + 1)
        set_weight(k, 4'h7); // +7
      send_command(3'b110, 8'h1F); // +31
      check_image(16'hFFFF, 143, 1'b1);

      // Asynchronous reset must clear weights, bias, done and busy.
      @(negedge clk);
      rst_n = 1'b0;
      repeat (2) @(negedge clk);
      if (uo_out[2:0] !== 3'b000 || uo_out[7:4] !== 4'h0)
        fail("Asynchronous reset failed");
      rst_n = 1'b1;
      check_image(16'h0000, 0, 1'b1);

      if (errors == 0)
        $display("ALL RTL INFERENCE TESTS PASSED (%0d cases)",cases);
      $finish;
    end
endmodule
