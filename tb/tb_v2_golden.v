`timescale 1ns/1ps
// TinyLearn v2 golden-vector testbench: Python <-> RTL equivalence.
//
// Replays the 30 original Python teaching-demo trials (python/golden_vectors/)
// through the chip's pins and checks, after EVERY transaction:
//   - pre-update score (dut.acc) and prediction (uo_out[0])
//   - update flag (uo_out[3]) and latency (17 cycles, or 34 if updated)
//   - all 16 weights, read back through the pins (SELECT_WEIGHT -> uo_out[7:4])
//   - the bias (dut.bias; there is no bias read-back pin)
// It also computes each trial's held-out balanced accuracy from the RTL's own
// predictions, and the median over all trials.
//
// Record format (128 bits, 32 hex digits per line):
//   [100:99] op (0 = TEST, 1 = TRAIN, 2 = RESET)   [98] label
//   [97:82]  image          [81:72] score (signed)  [71] prediction
//   [70]     update flag    [69:64] bias after      [63:0] weights after (w[i] = [4i+3:4i])
// The file ends with an all-ones sentinel line.
//
// Default file: tb/golden_vectors.mem. Override with +VECTORS=<path>.

module tt_um_tinylearn_tb;

    localparam MAX_RECORDS = 65536;
    localparam MAX_TRIALS  = 64;
    localparam [127:0] SENTINEL = {128{1'b1}};

    reg  [7:0] ui_in  = 8'h00;
    reg  [7:0] uio_in = 8'h00;
    wire [7:0] uo_out, uio_out, uio_oe;
    reg  ena = 1'b1, clk = 1'b0, rst_n = 1'b0;

    tt_um_tinylearn dut (
        .ui_in(ui_in), .uo_out(uo_out), .uio_in(uio_in),
        .uio_out(uio_out), .uio_oe(uio_oe),
        .ena(ena), .clk(clk), .rst_n(rst_n)
    );

    always #5 clk = ~clk;

    reg [127:0] vectors [0:MAX_RECORDS-1];
    reg [8*256-1:0] vector_file;

    // Fields of the current record
    reg [1:0]  op;
    reg        label, exp_pred, exp_update;
    reg [15:0] image;
    reg signed [9:0] exp_score;
    reg signed [5:0] exp_bias;
    reg [63:0] exp_weights;

    // Counters
    integer n, k, cycles;
    integer trials, trial_train, trial_test, trial_updates;
    integer total_train, total_test, total_updates;
    integer tp, tn, fp, fn;
    real    ba [0:MAX_TRIALS-1];
    real    tmp, median;
    integer i, j;

    // ------------------------------------------------------------------
    // Pin-level helpers (same protocol as tb_v2_training.v)
    // ------------------------------------------------------------------
    task send_command;
        input [2:0] opcode;
        input [7:0] payload;
        begin
            @(negedge clk);
            ui_in  = payload;
            uio_in = {4'b0000, 1'b1, opcode};   // strobe high
            @(negedge clk);
            uio_in = 8'h00;                     // strobe low
            @(negedge clk);
        end
    endtask

    task fail;
        input [8*80-1:0] what;
        begin
            $display("MISMATCH at record %0d (trial %0d): %0s", n + 1, trials, what);
            $display("  record = %032h", vectors[n]);
            $fatal(1, "Python-RTL golden-vector mismatch");
        end
    endtask

    task check_model;   // read back all 16 weights through the pins, then the bias
        reg [3:0] got;
        begin
            for (k = 0; k < 16; k = k + 1) begin
                send_command(3'b100, {4'h0, k[3:0]});     // SELECT_WEIGHT k
                got = uo_out[7:4];
                if (got !== exp_weights[4*k +: 4]) begin
                    $display("  weight %0d: expected %0d, RTL %0d", k,
                             $signed(exp_weights[4*k +: 4]), $signed(got));
                    fail("weight read-back");
                end
            end
            if (dut.bias !== exp_bias) begin
                $display("  bias: expected %0d, RTL %0d", exp_bias, dut.bias);
                fail("bias");
            end
        end
    endtask

    task run_transaction;   // load image, EXECUTE, wait for done, check outputs
        input train;
        begin
            send_command(3'b001, image[7:0]);    // LOAD_LOW
            send_command(3'b010, image[15:8]);   // LOAD_HIGH
            @(negedge clk);
            ui_in  = 8'h00;
            uio_in = {2'b00, train, label, 1'b1, 3'b011};   // EXECUTE
            @(posedge clk); #1;
            if (uo_out[1] !== 1'b1 || uo_out[2] !== 1'b0) fail("EXECUTE handshake");
            @(negedge clk);
            uio_in = 8'h00;
            cycles = 0;
            while (uo_out[2] !== 1'b1 && cycles < 40) begin
                @(posedge clk); #1;
                cycles = cycles + 1;
            end
            if (cycles != (exp_update ? 34 : 17)) begin
                $display("  latency: expected %0d, RTL %0d", exp_update ? 34 : 17, cycles);
                fail("latency");
            end
            if ($signed(dut.acc) !== exp_score) begin
                $display("  score: expected %0d, RTL %0d", exp_score, $signed(dut.acc));
                fail("score");
            end
            if (uo_out[0] !== exp_pred)   fail("prediction");
            if (uo_out[3] !== exp_update) fail("update flag");
            if (uo_out[1] !== 1'b0)       fail("busy still high");
        end
    endtask

    task end_trial;   // print the trial's held-out confusion matrix and balanced accuracy
        begin
            if (trials > 0) begin
                if (tp + fn == 0 || tn + fp == 0) fail("trial has a test set with only one class");
                ba[trials-1] = 50.0 * ((1.0 * tp) / (tp + fn) + (1.0 * tn) / (tn + fp));
                $display("TRIAL %0d PASSED: train=%0d updates=%0d test=%0d TP=%0d TN=%0d FP=%0d FN=%0d balanced_accuracy=%.4f%%",
                         trials, trial_train, trial_updates, trial_test, tp, tn, fp, fn, ba[trials-1]);
            end
        end
    endtask

    // ------------------------------------------------------------------
    // Main sequence
    // ------------------------------------------------------------------
    initial begin
        if (!$value$plusargs("VECTORS=%s", vector_file))
            vector_file = "tb/golden_vectors.mem";
        for (n = 0; n < MAX_RECORDS; n = n + 1) vectors[n] = {128{1'bx}};
        $display("Loading golden vectors: %0s", vector_file);
        $readmemh(vector_file, vectors);
        if (vectors[0] === {128{1'bx}}) $fatal(1, "Could not read %0s", vector_file);

        trials = 0; total_train = 0; total_test = 0; total_updates = 0;
        repeat (3) @(negedge clk);
        rst_n = 1'b1;

        for (n = 0; vectors[n] !== SENTINEL; n = n + 1) begin
            if (n == MAX_RECORDS - 1 || ^vectors[n] === 1'bx)
                $fatal(1, "Missing sentinel or unreadable record at line %0d", n + 1);
            op          = vectors[n][100:99];
            label       = vectors[n][98];
            image       = vectors[n][97:82];
            exp_score   = vectors[n][81:72];
            exp_pred    = vectors[n][71];
            exp_update  = vectors[n][70];
            exp_bias    = vectors[n][69:64];
            exp_weights = vectors[n][63:0];

            case (op)
                2'd2: begin                                // RESET: start a new trial
                    end_trial;
                    trials = trials + 1;
                    if (trials > MAX_TRIALS) $fatal(1, "Too many trials");
                    trial_train = 0; trial_test = 0; trial_updates = 0;
                    tp = 0; tn = 0; fp = 0; fn = 0;
                    send_command(3'b111, 8'h00);           // CLEAR_MODEL
                    check_model;                           // all zero
                end
                2'd1: begin                                // TRAIN
                    if (trials == 0) fail("TRAIN before first RESET");
                    run_transaction(1'b1);
                    check_model;
                    trial_train   = trial_train + 1;
                    trial_updates = trial_updates + exp_update;
                end
                2'd0: begin                                // TEST (must not change the model)
                    if (trials == 0) fail("TEST before first RESET");
                    if (exp_update) fail("TEST record marked as update");
                    run_transaction(1'b0);
                    check_model;
                    trial_test = trial_test + 1;
                    if (label && uo_out[0])        tp = tp + 1;
                    else if (!label && !uo_out[0]) tn = tn + 1;
                    else if (!label && uo_out[0])  fp = fp + 1;
                    else                           fn = fn + 1;
                end
                default: fail("invalid op code 3");
            endcase

            if (op != 2'd2) begin
                total_train   = total_train   + (op == 2'd1);
                total_test    = total_test    + (op == 2'd0);
                total_updates = total_updates + exp_update;
            end
        end
        end_trial;

        // Median balanced accuracy over trials (insertion sort)
        for (i = 1; i < trials; i = i + 1) begin
            tmp = ba[i];
            for (j = i - 1; j >= 0 && ba[j] > tmp; j = j - 1) ba[j+1] = ba[j];
            ba[j+1] = tmp;
        end
        if (trials % 2) median = ba[trials/2];
        else            median = (ba[trials/2 - 1] + ba[trials/2]) / 2.0;

        $display("ALL PYTHON-RTL GOLDEN VECTORS PASSED: trials=%0d training=%0d testing=%0d updates=%0d",
                 trials, total_train, total_test, total_updates);
        $display("Median held-out balanced accuracy over %0d trials: %.4f%%", trials, median);
        $finish;
    end

endmodule
