# 5B2 Logbook — TinyLearn: an on-chip-learning perceptron ASIC

This logbook is written while each project stage is replicated cleanly in this repository. Every entry records **date · motivation · setup · results · decision**, and the commit/tag that holds the matching files.

---

## 0. Technology constraints

| Parameter | Value |
|---|---|
| PDK / standard cells | `sky130A` / `sky130_fd_sc_hd` |
| Die (Tiny Tapeout 1×1 tile) | `0 0 161.00 111.52` µm |
| Top-level interface | `ui_in[7:0]`, `uo_out[7:0]`, `uio_in/out/oe[7:0]`, `ena`, `clk`, `rst_n` |

**Project goal.** Build a chip that **learns on chip**: it starts with zero weights, receives labelled examples, and updates its own weight registers. A host only supplies data. It never computes predictions or weight updates.

---

## Results at a glance: physical runs

Every Vulkos run in the project, in order. Each run has its own folder under `physical/` with the config, reports and layout. Utilisation is the fraction of the core filled by standard cells: utilisation = standard-cell area / core area, where the core area is fixed by the tile at 16,493.3 µm². Slack and violation counts are the worst over all 9 timing corners.

| Run | Date | RTL | What changed | Clock period (ns) | Std cells | Cell area (µm²) | Utilisation | Setup slack (ns) | Hold slack (ns) | Power, worst corner (µW) | Slew viol. | Fanout viol. | DRC / LVS / antenna |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| [v1](physical/2026-10-28_v1_inference_baseline/) | 28 Oct | v1 inference | Default Vulkos config (baseline) | 100 | 910 | 8,784.68 | 53.26 % | +70.53 | +0.136 | 268.9 | 115 | 1 | 0 / 0 / 0 |
| [v2](physical/2026-10-30_v2_training/) | 30 Oct | v2 training | RTL only: on-chip learning added; config unchanged | 100 | 1,009 | 9,854.45 | 59.75 % | +72.57 | +0.116 | 366.3 | 166 | 1 | 0 / 0 / 0 |
| [v3](physical/2026-11-06_v3_preprocessing/) | 6 Nov | v3 preprocessing | RTL only: on-chip 8×8 → 4×4 preprocessing added; config unchanged | 100 | 1,306 | 13,541.70 | 82.10 % | +72.88 | +0.108 | 509.5 | 214 | 1 | 0 / 0 / 0 |
| [v3.1](physical/2026-11-11_v3.1_repair_at_slow_corner/) | 11 Nov | v3 | `DEFAULT_CORNER` = slow corner (`max_ss_100C_1v60`) | 100 | 1,306 | 13,541.70 | 82.10 % | +72.88 | +0.106 | 509.5 | 214 | 1 | 0 / 0 / 0 |
| [v3.2](physical/2026-11-11_v3.2_max_fanout_6/) | 11 Nov | v3 | + `MAX_FANOUT_CONSTRAINT` 10 → 6 | 100 | 1,380 | 14,358.80 | 87.06 % | +69.69 | +0.134 | 547.8 | 75 | 1 | 0 / 0 / 0 |
| [v3.3](physical/2026-11-11_v3.3_exclude_weak_buffers/) | 11 Nov | v3 | + exclude weak delay/low-drive cells (`EXTRA_EXCLUDED_CELLS`) | 100 | 1,421 | 13,055.00 | 79.15 % | +72.54 | +0.107 | 493.0 | 6 | 1 | 0 / 0 / 0 |
| [v3.4](physical/2026-11-11_v3.4_repair_after_routing/) | 11 Nov | v3 | + repair design and timing again after global routing | 100 | 1,421 | 13,055.00 | 79.15 % | +72.54 | +0.107 | 493.1 | 6 | 1 | 0 / 0 / 0 |
| [v3.5](physical/2026-11-11_v3.5_slew_margin_30/) | 11 Nov | v3 | + `DESIGN_REPAIR_MAX_SLEW_PCT` 20 → 30 | 100 | 1,427 | 13,097.60 | 79.41 % | +72.36 | +0.106 | 493.9 | **0** | 3 | 0 / 0 / 0 |
| [v3.6](physical/2026-11-11_v3.6_antenna_jumpers_only/) | 11 Nov | v3 | + antenna repair with jumpers only (no diodes) | 100 | 1,425 | 13,092.60 | 79.38 % | +72.40 | +0.106 | 493.9 | 0 | 1 | 0 / 0 / **2** |
| [v3.7](physical/2026-11-11_v3.7_clock_tree/) | 11 Nov | v3 | + clock tree: buffer every 40 µm, balanced levels | 100 | 1,432 | 13,180.10 | 79.91 % | +72.64 | +0.106 | 502.4 | 0 | **0** | 0 / 0 / **1** |
| [v3.8](physical/2026-11-11_v3.8_fanout5_pnr_diodes/) | 11 Nov | v3 | + place-and-route SDC with max fanout 5; diodes allowed in detailed-routing antenna repair | 100 | 1,611 | 14,043.50 | 85.15 % | +71.88 | +0.107 | 542.8 | 0 | 1 | 0 / 0 / **0** |
| [v3.9](physical/2026-11-12_v3.9_met4_clk100/) | 12 Nov | v3 | + signal routing on met1–met4 only (Tiny Tapeout rule); separate sign-off SDC with fanout limit 6 | 100 | 1,605 | 14,023.40 | 85.03 % | +71.53 | +0.107 | 545.1 | 5 | 1 | 0 / 0 / 0 |
| [v3.10](physical/2026-11-12_v3.10_slew30_antenna_margin0/) | 12 Nov | v3 | + 30 % slew margin after global routing; antenna repair margin 0 (not applied) | 100 | 1,605 | 14,023.40 | 85.03 % | +71.53 | +0.107 | 545.1 | 5 | 1 | 0 / 0 / 0 |
| [v3.11](physical/2026-11-12_v3.11_wirelength150_antenna_margin1/) | 12 Nov | v3 | + buffer every signal wire longer than 150 µm | 100 | 1,618 | 14,123.50 | 85.63 % | +71.29 | +0.108 | 550.8 | 2 | **0** | 0 / 0 / 0 |
| [v3.12](physical/2026-11-12_v3.12_no_small_a2111oi/) | 12 Nov | v3 | + no small `a2111oi` gates (sizes 0/1/2 excluded) | 100 | 1,637 | 14,139.80 | 85.73 % | +72.45 | +0.109 | 546.2 | **0** | **0** | 0 / 0 / 0 |
| [v3.13](physical/2026-11-12_v3.13_clk20/) | 12 Nov | v3 | Clock period 100 → 20 ns (50 MHz); nothing else changed | **20** | 1,641 | 14,157.30 | 85.84 % | +7.32 | +0.111 | 2,728.1 | **0** | **0** | 0 / 0 / 0 |

---

## 1. Python feasibility study — can one perceptron tell 0 from 1?

| | |
|---|---|
| **Original date** | 22 Oct 2026 |
| **Replicated** | 28 Nov 2026, in `python/` (tag `v0-python`) |
| **Replication check** | Every regenerated CSV/JSON/hex file is **byte-identical** to the original run; 14/14 tests pass |

### 1.1 Motivation — why test in Python before writing RTL

The chip can afford only **one neuron**. A single perceptron is a *linear* classifier: it can only separate classes that a hyperplane can split. Before spending weeks on RTL and physical design, I needed evidence for four questions:

1. **Information.** Does a 4×4 binary image (16 pixels, the most the chip can process cheaply) still hold enough information to tell a handwritten 0 from a 1?
2. **Linearity.** Are the two classes linearly separable, or close enough that one perceptron can classify most images correctly?
3. **Hardware precision.** Does learning still work with the exact hardware arithmetic: 4-bit weights, 6-bit bias, integer saturating updates, starting from zero?
4. **Small-data teaching.** Can it learn from about 20 examples per class, as in a live demonstration, and generalise to images it has never seen?

Python is the right place to answer these questions. Experiments take seconds, and every design choice (precision, training order, preprocessing) can be varied cheaply. If the answer were "no", no amount of RTL work would fix it.

The same Python code also becomes the **golden reference model**: the RTL must later reproduce it bit for bit.

**Alternatives considered first, and why they were not chosen:**

| Alternative | Reason not chosen |
|---|---|
| Swipe-gesture classifier (4 sensors × 4 time steps) | Linearly separable by construction, so it shows less |
| 8×8 "MicroResNet" (inference only) | Residual blocks give little at 4×4; large area risk; learning would happen off chip |
| Multilayer network with backpropagation | Too much storage and verification effort for one tile |

### 1.2 Test setup

**Data.**
- scikit-learn `load_digits()`: 8×8 grayscale images with values 0–16.
- All **178 zeros and 182 ones** (360 images) were used, with no hand-picking or relabelling.

**Preprocessing (fixed in advance, later moved on chip).**
1. Split each 8×8 image into 16 non-overlapping 2×2 blocks.
2. Average each block.
3. Pixel = 1 if the block mean is ≥ 8.
4. Flatten row-major, so pixel 0 (top-left) = bit 0.

**Hardware-equivalent model** (`src/integer_perceptron.py`):

| Item | Specification |
|---|---|
| Weights | 16 signed INT4, range [−8, 7] |
| Bias | signed INT6, range [−32, 31] |
| Reset | all parameters 0 |
| Score | s = b + Σ wᵢxᵢ (binary inputs, so no multipliers) |
| Prediction | 1 if s ≥ 0 (a tie maps to class 1) |
| Update | δ = y − ŷ, using the prediction *before* the update. If δ ≠ 0: wᵢ ← clamp(wᵢ + δxᵢ) for active pixels, b ← clamp(b + δ). Saturating, never wrapping |
| Accumulator | signed 10-bit is safe, since s ∈ [−160, 143] |

**Analyses and experiments** (all seeds fixed and recorded; no test-set result was used to choose any setting):

| # | What | Why |
|---|---|---|
| R | Count unique 4×4 patterns and opposite-label collisions | Measures information lost by going to 4×4: the accuracy ceiling for *any* classifier |
| S | Linear-programming and bounded-integer (MILP) separability tests | Checks whether a perfect linear separator exists, with real weights and with INT4/INT6 weights |
| A | General: 10 stratified 270/90 train/test splits, 60 epochs | Baseline learnability with plenty of data |
| B | **Teaching demo: 30 trials, 20 zeros + 20 ones for training, 320 held out**, shuffled each epoch | The realistic live-demo scenario (headline experiment) |
| C | Weight precision: INT3 vs INT4 vs INT5 (bias always INT6) | Area vs accuracy trade-off for the weight registers |
| D | Ablation: class-blocked order (all 0s, then all 1s) | Effect of presentation order on online learning |
| E | Robustness: 0, 1 or 2 random pixel flips on held-out images | Sensitivity to corrupted inputs |
| F | Alternative preprocessing (mean/max pooling, thresholds 5–10) chosen on a validation split | Checks whether the fixed preprocessing is far from optimal |
| — | References: majority class, float logistic regression | Floor and a "best linear model" comparison |

**Metric and schedule.**
- The metric is **balanced accuracy** (BA, the mean of the per-class recalls), so 50% = chance.
- The headline schedule of **20 epochs** was fixed before running (checkpoints were also kept at 1, 2, 5, 10, 40 and 60 epochs).
- Pass mark set beforehand: **feasible** if the median BA in experiment B is ≥ 80%, borderline (design changes needed) if 65–80%, not feasible below that.

**Software verification** (`tests/`, 14 tests):
- zero reset; tie rule; positive, negative and zero scores
- no update when the prediction is correct
- ±1 updates and saturation at −8 / +7 / −32 / +31
- inference never changes state
- bit packing round trips; worst-case score bounds; no floating point inside the model
- split integrity; golden-trace consistency

### 1.3 Results

**R/S — Information loss and separability.**
- The 360 images collapse to **91 unique 4×4 patterns** (41 zero-patterns, 57 one-patterns).
- **7 patterns occur with both labels**. Even a perfect lookup table must make 18 errors, so the **accuracy ceiling is 95.0%**.
- As a consequence, the full dataset is **not linearly separable** (LP and MILP both infeasible). Only 5 of the 30 small demo training sets are exactly separable.

![Opposite-label collisions](python/results/plots/collisions.png)

**A/B/C/D — Held-out balanced accuracy at 20 epochs:**

| Experiment | Model | Trials | Mean BA | Median BA | P10–P90 |
|---|---|---:|---:|---:|---:|
| **B: teaching demo (20+20)** | **INT4 (chip)** | 30 | **83.00%** | **84.68%** | 77.08–87.92% |
| B | INT3 | 30 | 81.33% | 83.78% | 73.59–87.81% |
| B | INT5 | 30 | 82.59% | 83.04% | 77.08–88.41% |
| B | logistic regression (float) | 30 | 85.36% | 85.90% | 82.66–87.25% |
| B | majority class | 30 | 50.00% | 50.00% | — |
| D: blocked order | INT4 | 30 | 75.81% | 77.13% | 66.08–84.98% |
| A: general (270/90) | INT4 | 10 | 84.09% | 83.33% | 74.44–91.02% |
| A | logistic regression | 10 | 90.21% | 90.61% | 86.32–94.44% |
| F: validation-selected preprocessing | INT4 | 10 | 86.07% | 89.97% | 73.44–93.33% |

Additional observations:
- In the demo test sets, 155–223 of the 320 held-out images have a 4×4 pattern already seen in training. Accuracy is 88.41% on those and **73.47% on genuinely novel patterns**.
- Demo seed 0 confusion matrix (rows = true 0/1, columns = predicted): `[[104, 54], [11, 151]]`.

![Learning curves and precision comparison](python/results/plots/learning_curves.png)

**C — Saturation behaviour** (30 trials × 20 epochs × 40 presentations):

| Precision | Weight-clip attempts | Bias-clip attempts | Mistakes / 40 at epoch 20 |
|---|---:|---:|---:|
| INT3 | 1,035 | 0 | 6.33 |
| **INT4** | **60** | **0** | **4.00** |
| INT5 | 0 | 0 | 4.43 |

**E — Robustness:** mean BA is 83.00% with 0 flipped pixels, 79.23% with 1, and 73.90% with 2.

![Precision box plot and noise](python/results/plots/variation_noise.png)

### 1.4 Interpretation

- **Yes, one perceptron can do it, within the limits of 4×4.** The exact chip arithmetic reaches a **84.68% median BA** from only 40 training images. That is far above chance (50%), and only about 1 point below a floating-point logistic regression trained on the same data.
- The **main limit is the 4×4 image**, not the hardware arithmetic. Collisions cap accuracy at 95%, and images with a pattern not seen in training are harder (73% vs 88%).
- **INT4 is the right precision.** INT3 saturates 17× more often and is about 1 point worse. INT5 gives no gain and would cost 16 more flip-flops.
- The **6-bit bias never saturated**.
- **Training order matters.** Class-blocked presentation loses about 8 points (median), so the demo host must **shuffle** examples.
- Preprocessing chosen automatically on validation data was not reliably better: better in 4 of 10 repeats, equal in 3, worse in 3 (once by 26 points), and the repeats disagreed on the best setting (max ≥ 5 in 4 of 10, mean ≥ 8 in 3). The mean ≥ 8 rule is kept. Max pooling with a fixed threshold of 5 is noted as a candidate for a later iteration.
- **Limits.** This is a public dataset used as a proxy, not drawings made directly on a 4×4 grid. The claim is "learns a simple 0/1 distinction", not general handwriting recognition.

### 1.5 Decision

**Feasible: proceed to RTL.** The median of 84.68% is above the 80% pass mark. Specification frozen for the hardware:
- 16 binary row-major inputs
- INT4 weights, INT6 bias, signed 10-bit accumulator
- prediction s ≥ 0 → 1
- saturating update δ = y − ŷ applied before the next transaction
- zero reset; inference never changes state

Deliverables handed to the RTL stage:
- `src/integer_perceptron.py` as the reference model
- `results/rtl_golden_vectors.{json,hex}`: the seed-0 teaching sequence, held-out inferences and boundary cases
- `report/golden_vectors_format.md`: what the vectors contain and their file format

**Next:** an inference-only RTL with a Tiny Tapeout pin interface, checked against this model, then a first physical run to measure how much of the tile inference alone uses.

---

## 2. Inference-only RTL and first physical run (v1)

| | |
|---|---|
| **Original date** | 28 Oct 2026 |
| **Replicated** | 28 Nov 2026, Vulkos run `RUN_2026-11-28_21-18-01` (tag `v1-inference`) |
| **Files** | [`rtl/v1_inference/`](rtl/v1_inference/tt_um_tinylearn.v), [`tb/tb_v1_inference.v`](tb/tb_v1_inference.v), [`physical/2026-10-28_v1_inference_baseline/`](physical/2026-10-28_v1_inference_baseline/) |
| **Replication check** | All physical metrics identical to the original run |

### 2.1 Motivation

Build the simplest hardware that runs the model frozen in section 1, **without learning yet**, for three reasons:

1. **Measure the fixed cost.** The 64 weight bits, the bias, the input register and the adder are needed whether or not the chip learns. Measuring them first shows how much of the tile is left for the learning logic.
2. **Check the flow end to end.** Confirm that a design with the Tiny Tapeout pin interface goes through Vulkos (synthesis → place & route → sign-off) before adding complexity.
3. **Fix the pin interface early.** The training version keeps the same commands, so the interface is tested once and reused.

If inference alone fills most of the tile, the plan changes (for example to 3-bit weights or fewer inputs) before any learning logic is written.

### 2.2 Verilog design (`rtl/v1_inference/tt_um_tinylearn.v`)

**Serial architecture.**
- One 10-bit adder processes **one pixel per clock cycle**, instead of 16 adders working in parallel. This is much smaller.
- At 10 MHz a full classification takes 1.7 µs, which is far faster than needed.

**Registers (111 flip-flops):**
- 16 input pixels
- 16 × 4-bit weights
- 6-bit bias
- 10-bit accumulator
- pixel counter, weight-select pointer, state machine and status bits

**State machine:**
- `IDLE`: wait for a command.
- `ACC`: 16 cycles; add the weight of every pixel that is on.
- `DECIDE`: 1 cycle; prediction = sign bit of the accumulator, inverted, so a score ≥ 0 gives class 1.

A classification therefore takes **17 clock cycles**.

```mermaid
flowchart LR
    IDLE((IDLE)) -- "EXECUTE command:<br/>acc ← bias, i ← 0, busy ← 1" --> ACC((ACC))
    ACC -- "pixels 0–14:<br/>add wᵢ if pixel i is on, i ← i + 1" --> ACC
    ACC -- "pixel 15 added" --> DECIDE((DECIDE))
    DECIDE -- "prediction ← (acc ≥ 0)<br/>busy ← 0, done ← 1" --> IDLE
    IDLE -- "load / write / clear commands" --> IDLE
```

**Pin interface** (standard Tiny Tapeout ports; `uio` pins are all inputs):

| Pin | Use |
|---|---|
| `ui_in[7:0]` | Data byte for the command |
| `uio_in[2:0]` | Command code (opcode) |
| `uio_in[3]` | Strobe: a rising edge issues the command |
| `uio_in[5]` | Training enable. Reserved; EXECUTE is ignored if it is set |
| `uo_out[0]` / `[1]` / `[2]` | Prediction / busy / done |
| `uo_out[7:4]` | Read-back of the selected weight |

| Opcode | Command | Effect |
|---|---|---|
| 001 / 010 | LOAD_LOW / LOAD_HIGH | Load pixels 0–7 / 8–15 |
| 011 | EXECUTE | Start a classification |
| 100 / 101 | SELECT_WEIGHT / WRITE_WEIGHT | Choose a weight / write it |
| 110 | WRITE_BIAS | Write the bias |
| 111 | CLEAR_MODEL | Set all weights and the bias to 0 |

In this version the weights are written over the pins, so the arithmetic can be tested.

### 2.3 Testbench (`tb/tb_v1_inference.v`)

**How it works.**
- It drives the chip only through its pins, as a real host would.
- Each command is issued with a strobe pulse.
- Every check stops the simulation with an error if it fails.

**What each check confirms:**
- the prediction, the exact accumulator score, busy going high then low, and done staying high
- every weight written is read back correctly

| Case | Weights / bias | Image | Expected score → class | Checks |
|---:|---|---|---|---|
| 1 | w₀ = −2, w₁ = +3, b = −1 | no pixels | −1 → 0 | Bias alone |
| 2 | same | pixel 0 | −3 → 0 | Negative weight |
| 3 | same | pixel 1 | +2 → 1 | Positive weight |
| 4 | same | pixels 0, 1 | 0 → 1 | Tie rule (score 0 is class 1) |
| 5 | after CLEAR_MODEL | no pixels | 0 → 1 | Clear command |
| 6 | all w = −8, b = −32 | all 16 | −160 → 0 | Smallest possible score, no overflow |
| 7 | all w = +7, b = +31 | all 16 | +143 → 1 | Largest possible score, no overflow |
| 8 | after reset | no pixels | 0 → 1 | Reset clears weights, bias, busy and done |

**Result: 8/8 pass.**

### 2.4 Configuration (`config.json`)

This run uses the **unmodified default Vulkos Tiny Tapeout configuration**. Only the design name and source file were filled in. This makes it the reference point for all later config changes.

| Setting | Value | Meaning |
|---|---|---|
| `DIE_AREA` | `0 0 161.00 111.52` | One 1×1 Tiny Tapeout tile |
| `CLOCK_PERIOD` | 100 ns | 10 MHz target |
| `PL_TARGET_DENSITY_PCT` | 60 | How tightly the placer packs cells |
| PDK / cell library | `sky130A` / `sky130_fd_sc_hd` | Set by Vulkos |
| Below the "do not change" line | Tiny Tapeout hardening rules | Margins, power grid, pin layout. Never edited in this project |

Default limits applied by the flow: maximum slew 0.75 ns, maximum fanout 10.

### 2.5 Results

| Metric | Value |
|---|---|
| Standard cells / area | 910 cells / 8,784.68 µm² |
| **Core utilisation** | **53.26 %** of the 16,493.3 µm² core |
| After synthesis only | 481 cells / 6,474.96 µm²; 45 % of that area is flip-flops |
| Worst setup / hold slack | +70.53 ns / +0.136 ns. No timing violations at any corner |
| Power | 227.9 µW typical corner; 268.9 µW worst corner (fast, −40 °C) |
| DRC / LVS / antenna | 0 / 0 / 0 |
| Slew violations | **115** |
| Fanout violations | **1** |

**Where the area goes.** Place and route almost doubles the cell count, from 481 to 910. The added cells are:
- 107 delay cells to fix hold time
- 54 buffers for high-fanout and input nets
- 38 clock-tree buffers
- 17 tie cells

![v1 layout](physical/2026-10-28_v1_inference_baseline/layout.png)

### 2.6 Interpretation

- **The design fits comfortably.** Just over half the tile is used, and the cost of storing the weights is now known. About 47 % of the core remains for the learning logic.
- **Timing is not a concern.** The longest path uses under 30 ns of the 100 ns clock.
- **The 115 slew violations are an electrical-rule issue, not a functional one.**
  - They appear only at the slow corner (`ss`, 100 °C, 1.60 V).
  - All 115 come from about 11 nets: the reset input, one opcode input, and internal control signals that fan out to the weight-register write multiplexers.
  - Each of these nets is driven by a small delay buffer (`clkdlybuf4s25_1`) that the flow inserted. Its signal edges are too slow: the worst is 1.17 ns against the 0.75 ns limit.
- **The fanout violation is in the clock tree.** The root clock buffer `clkbuf_0_clk` drives 16 branches, but the limit is 10.
- **One lint warning:** `uio_in[4]`, `[6]` and `[7]` are unused. They are reserved for the label and later stages, so this is expected.

### 2.7 Decision

- **Keep v1 as the inference-only baseline** and move straight to adding on-chip learning.
- **Leave the slew and fanout violations for now.** Learning will add logic and change how the cells are placed and connected, so fixing these violations now could be wasted effort. They will be addressed on the complete design.

---

## 3. On-chip training RTL and physical run (v2)

| | |
|---|---|
| **Original date** | 30 Oct 2026 |
| **Replicated** | 28 Nov 2026, Vulkos run `RUN_2026-11-28_22-13-57` (tag `v2-training`) |
| **Files** | [`rtl/v2_training/`](rtl/v2_training/tt_um_tinylearn.v), [`tb/tb_v2_training.v`](tb/tb_v2_training.v), [`physical/2026-10-30_v2_training/`](physical/2026-10-30_v2_training/) |
| **Replication check** | All physical metrics identical to the original run |

### 3.1 Motivation

The v1 run used 53.26 % of the tile, which leaves about 47 % free. This iteration adds the feature that makes the project an *on-chip learning* chip: the chip updates its own weights when it makes a mistake. Two questions:

1. **Function.** Does the hardware update rule behave exactly like the Python model? That means updating only on a wrong prediction, ±1 steps, and saturation at −8/+7 and −32/+31.
2. **Cost.** How much area, power and timing does learning add on top of inference? Does the design still fit one tile?

The config is kept **identical to v1**, so every change in the metrics is caused by the learning logic alone.

### 3.2 Verilog design (`rtl/v2_training/tt_um_tinylearn.v`)

**Same pins and commands as v1.** EXECUTE now also reads two pins:
- `uio_in[5]`: train enable
- `uio_in[4]`: true label

**Learning reuses the inference datapath:**
- The prediction is made first, exactly as in v1.
- If training is enabled and the prediction is wrong, the chip walks through the 16 pixels again. For each pixel that is on, it adds +1 (label 1) or −1 (label 0) to that pixel's weight. A weight that is already at its limit is left unchanged.
- One more cycle updates the bias in the same way.
- Updates happen one weight per cycle using the same pixel counter, so there is a single small ±1 adder rather than 16.

**New registers (+5 flip-flops, 116 in total):**
- a wider state register (5 states)
- train mode
- the true label
- an update flag, shown on `uo_out[3]`

**Latency:**
- inference or a correctly classified training example: **17 cycles**
- a misclassified training example: **34 cycles**

The reported prediction is always the one made *before* the update, as in the Python model.

```mermaid
flowchart LR
    IDLE((IDLE)) -- "EXECUTE:<br/>acc ← bias, i ← 0, busy ← 1" --> ACC((ACC))
    ACC -- "pixels 0–14:<br/>add wᵢ if pixel i is on" --> ACC
    ACC -- "pixel 15 added" --> DEC((DECIDE))
    DEC -- "inference, or<br/>prediction correct:<br/>done ← 1" --> IDLE
    DEC -- "training and<br/>prediction wrong:<br/>i ← 0" --> UW((UPDATE<br/>WEIGHTS))
    UW -- "pixels 0–14:<br/>wᵢ ← wᵢ ± 1 if on<br/>(saturating)" --> UW
    UW -- "pixel 15 updated" --> UB((UPDATE<br/>BIAS))
    UB -- "b ← b ± 1 (saturating)<br/>update flag ← 1, done ← 1" --> IDLE
    IDLE -- "load / write / clear" --> IDLE
```

### 3.3 Testbench (`tb/tb_v2_training.v`)

**How it works.** As in v1, the testbench drives the chip only through its pins. For every transaction it checks:
- the score
- the prediction
- whether an update happened (`uo_out[3]`)
- the **exact latency** (17 or 34 cycles)
- the busy/done handshake

After each training step it also reads back the affected weights and the bias.

| Cases | Group | What it checks |
|---|---|---|
| 1–8 | v1 inference tests | Inference is unchanged by the new logic |
| 9 | Correct training example | No update when the prediction is already right |
| 10–12 | Negative update | Wrong prediction for label 0: active weight −1, bias −1, inactive weights unchanged. The image is then classified 0, and retraining it changes nothing |
| 13 | Bias-only update | Empty image: only the bias changes |
| 14 | Positive update | Wrong prediction for label 1: both active weights +1, bias +1 |
| 15–16 | Weight saturation | A weight at +7 stays at +7; a weight at −8 stays at −8; the bias still moves |
| 17–18 | Bias saturation | The bias stays at +31 / −32 while the weights still move |
| 19–23 | Multi-step training | Four consecutive training examples, with weights and bias checked after each step, then one inference check |

**Result: 23/23 pass.**

### 3.4 Configuration

Unchanged from v1: the default Vulkos Tiny Tapeout config, 100 ns clock, `PL_TARGET_DENSITY_PCT` 60, 1×1 tile.

### 3.5 Results

| Metric | v1 inference | **v2 training** | Change |
|---|---:|---:|---:|
| Standard cells | 910 | **1,009** | +99 (+10.9 %) |
| Standard-cell area | 8,784.68 µm² | **9,854.45 µm²** | **+1,069.77 µm² (+12.18 %)** |
| Core utilisation | 53.26 % | **59.75 %** | +6.49 points |
| After synthesis only | 481 cells / 6,474.96 µm² | 564 cells / 7,427.12 µm² | +83 cells / +14.7 % |
| Flip-flops | 111 | 116 | +5 |
| Worst setup / hold slack | +70.53 / +0.136 ns | +72.57 / +0.116 ns | No violations |
| Power, typical / worst corner | 227.9 / 268.9 µW | 311.3 / 366.3 µW | +37 % / +36 % |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 | — |
| Slew violations | 115 | **166** | +51 |
| Fanout violations | 1 | 1 | — |

![v2 layout](physical/2026-10-30_v2_training/layout.png)

### 3.6 Interpretation

- **On-chip learning costs about 12 % more cell area,** which is about 6.5 % of the tile. This is small because learning reuses the existing weight registers, pixel counter and control. It only adds a ±1 adder with saturation checks, two extra states and a few control flip-flops.
- **Timing is still not a concern.** The setup slack even improved slightly, by 2 ns, most likely because cells were placed differently. The critical path still uses under 30 % of the clock period.
- **Power rose more than area (+36 % against +12 %).** These figures are the flow's estimates with default switching activity, not measurements. They are useful for comparing runs, not as absolute values.
- **Slew violations grew from 115 to 166.** The cause is the same as in v1: weak `clkdlybuf4s25_1` buffers on high-fanout nets. These nets now include the pixel counter and state bits, which drive both the accumulate path and the update path. Violations still appear only at the slow corner. The clock-root fanout violation (16 branches against a limit of 10) is unchanged.
- **Limitation of this testbench.** The 23 hand-written cases cover every rule of the update, but not long training sequences on real data. Equivalence with the Python model over full training runs still needs to be shown.

### 3.7 Decision

- **Keep v2 as the trainable design.** It fits the tile with about 40 % of the core still free, and it passes all directed tests.
- **Check bit-exact equivalence with the Python model before changing the design further,** by replaying the Python training sequences through the RTL.

---

## 4. Golden-vector equivalence: Python ↔ RTL (v2)

| | |
|---|---|
| **Original date** | 30 Oct 2026 |
| **Replicated** | 28 Nov 2026, Vulkos simulation (Verilator 5.052) (tag `v2.1-golden`) |
| **Files** | [`tb/tb_v2_golden.v`](tb/tb_v2_golden.v), [`python/golden_vectors/`](python/golden_vectors/), [`python/src/export_rtl_vectors.py`](python/src/export_rtl_vectors.py), [`python/src/validate_rtl_vectors.py`](python/src/validate_rtl_vectors.py), [`tb/logs/tb_v2_golden_full.log`](tb/logs/tb_v2_golden_full.log) |
| **Design under test** | `rtl/v2_training/tt_um_tinylearn.v`, unchanged. No physical run is needed |

### 4.1 Motivation

The 23 directed tests in section 3 show that each rule of the update works on its own. They don't show that the chip behaves like the Python model over a real training run. In a real run:
- thousands of updates build on each other
- a single off-by-one or saturation error would change every later weight and the final accuracy

The 84.68 % result from section 1 only applies to the chip if the chip is **bit-exact** with the Python model. This stage tests exactly that, on the same data, splits and training order as the feasibility study.

### 4.2 Test setup

**Golden vectors (Python side).** `export_rtl_vectors.py` replays the 30 original teaching-demo trials:
- the same seeds
- the same 20 + 20 training images
- the same shuffled order for each of the 20 passes
- the same 320 test images

It writes one 128-bit record per step, holding:
- the image and label
- the score and prediction before any update
- whether an update happened
- the weights and bias after the step

| Record type | Count |
|---|---:|
| RESET (start of a trial) | 30 |
| TRAIN | 24,000 (30 trials × 20 passes × 40 images) |
| TEST | 9,600 (30 trials × 320 images) |
| End marker | 1 |

**Two safeguards on the Python side:**
- The export rebuilds every trial and confirms that it gives the same splits, final weights and per-trial accuracy as the original study. If anything differs, it stops.
- A separate checker (`validate_rtl_vectors.py`) does not use the model code. It decodes every record and recomputes every value from scratch.

The regenerated `.mem` files are byte-identical to the original 30 Oct export.

**Testbench (RTL side, `tb/tb_v2_golden.v`).** It reads the records and drives the chip **only through its pins**:
- **RESET:** issue CLEAR_MODEL, then check that all weights and the bias are 0.
- **TRAIN / TEST:** load the image, then EXECUTE with the train bit and label. Check:
  - the score and prediction before the update
  - the update flag
  - the exact latency (17 cycles, or 34 with an update)
- **After every record:** read back all 16 weights through the pins (SELECT_WEIGHT → `uo_out[7:4]`) and check the bias. TEST records must leave the model unchanged.
- **At the end of each trial:** compute the confusion matrix and balanced accuracy from the **chip's own predictions**. At the end of the run, compute the median over the trials.

The first mismatch stops the simulation and prints the record. As a sanity check, one bit was deliberately flipped in an expected weight, and the testbench stopped at that record.

### 4.3 Results

| Check | Result |
|---|---|
| Records compared | 33,630 (30 trials, 24,000 training, 9,600 test) |
| Mismatches | **0**: score, prediction, update flag, latency, all 16 weights and bias agree on every record |
| Learning updates performed on chip | 3,368 |
| Median held-out balanced accuracy, RTL | **84.6773 %** |
| Median held-out balanced accuracy, Python (section 1) | 84.6773 % |
| Per-trial balanced accuracy | All 30 trials identical to Python |
| Simulators | Verilator 5.052 (Vulkos), plus Icarus Verilog and Verilator 5.054 (local) |

Vulkos output:
```
TRIAL 30 PASSED: train=800 updates=169 test=320 TP=111 TN=147 FP=11 FN=51 balanced_accuracy=80.7782%
ALL PYTHON-RTL GOLDEN VECTORS PASSED: trials=30 training=24000 testing=9600 updates=3368
Median held-out balanced accuracy over 30 trials: 84.6773%
```

### 4.4 Interpretation

- **The v2 RTL is bit-exact with the Python model** across 30 complete training runs on real data, including every saturation event that occurs in them. The accuracy measured in Python is therefore the accuracy of the chip, at RTL level.
- **What this does not cover:**
  - the gate-level netlist and the timing after layout
  - preprocessing, which is still done by the host at this stage
  - the arithmetic corner cases that never occur in these 30 trials; the directed tests in section 3 cover those
- **The bias check reads the internal register directly** (`dut.bias`), because the chip has no bias read-back pin. All weights are checked through the real pins.

### 4.5 Decision

The v2 learning engine is verified both functionally and against the reference model. It is the base for all further changes.

---

## 5. Pixel-count baseline study: is the chip just counting pixels?

| | |
|---|---|
| **Original date** | 3 Nov 2026 |
| **Replicated** | 28 Nov 2026, in `python/` (tag `v2.2-baseline-study`) |
| **Files** | [`python/src/pixel_count_study.py`](python/src/pixel_count_study.py), [`python/results/pixel_count/`](python/results/pixel_count/) |
| **Replication check** | All result tables byte-identical to the original run |

### 5.1 Motivation

A 0 and a 1 can differ in how much "ink" they contain. If counting how many pixels are on were enough to tell them apart, the chip wouldn't need 16 separate weights. A single counter and one comparison would do, at a fraction of the area. So before committing area to on-chip preprocessing and the final design, this study asks:

1. How well does pixel counting alone classify 0 vs 1?
2. Is the 16-weight perceptron clearly better?
3. Does it actually use pixel **positions**?

### 5.2 Test setup

- **Same data as before.** It uses the 30 original teaching-demo trials: the same 40 training images and 320 test images per trial.
- **The chip model is not retrained.** The trained weights come from the golden vectors in section 4, and every test prediction is checked against them.

**Baselines compared with the chip model:**

| Baseline | How it works |
|---|---|
| **Count threshold** | Predict 1 if the number of on pixels is ≤ T (or ≥ T). The best T and direction are chosen using **only the 40 training images** |
| **Online count learner** | A perceptron with one shared 4-bit weight for the pixel count plus a 6-bit bias. It uses the same update rule and the same 800 training steps as the chip |
| **Always 0 / always 1** | Lower bound (50 %) |

**Extra checks:**
- **Equal-count test.** Keep only test images whose pixel count occurs in both classes. Counting can't separate those images.
- **Position shuffle.** Randomly rearrange the pixels of each test image. The count stays the same, but the shape is destroyed.
- **Weight map.** Look at which pixels get positive or negative weights.
- **Other digit pairs** (exploratory): 3/8, 4/9 and 0/8.

### 5.3 Results

| Method | Median balanced accuracy | Mean |
|---|---:|---:|
| **Chip model (16 weights)** | **84.68 %** | 83.00 % |
| Count threshold | 67.95 % | 66.21 % |
| Online count learner | 50.00 % | 51.73 % |
| Always 0 / always 1 | 50.00 % | 50.00 % |

- **The chip model beats the count threshold in 28 of 30 trials.** The mean advantage is **16.8 percentage points** (bootstrap 95 % interval 14.2–19.2).
- **Equal-count images:** the chip model still reaches 84.62 % median, against 68.06 % for counting.
- **Position shuffle:** the chip model's accuracy drops from 83.0 % to **50.4 %**, which is chance. The count baselines are unaffected, because the count doesn't change.
- **Surprise:** after the 4×4 reduction, 1s have slightly **more** on pixels than 0s on average (5.43 vs 4.69). The expected "0s have more ink" doesn't hold.
- **Other digit pairs:** 4/9 shows the largest advantage. The chip model gets 96.4 % median, against 66.6 % for counting.

![Chip model vs counting, per trial](python/results/pixel_count/plots/paired_accuracy.png)

**Learned weights, averaged over 30 trials:**
- Centre pixels are positive (favouring "1").
- Top and bottom middle pixels are negative (favouring "0").
- Most outer pixels stay at 0; the exception is the bottom-right pixel (+4.0).

This matches where 1s and 0s actually differ (right-hand map).

![Mean weights and where the digits differ](python/results/pixel_count/plots/weight_summary.png)

### 5.4 Interpretation

- **Counting pixels is not enough.** The best count rule reaches about 68 %. The online count learner, which has the same hardware style as the chip but only one shared weight, fails completely (50 %).
- **The chip model uses shape.** Its weights form a clear "vertical stroke vs ring" pattern. When positions are shuffled but the count is kept, its accuracy falls to chance. When counts are equal, its accuracy is unaffected.
- **The 16 trainable weights are justified.** They add about 17 points of accuracy over the cheapest alternative.
- **Limits.** All 30 trials reuse the same public dataset, so the statistics describe variation across splits on this data, not independent handwriting populations. The other digit pairs are exploratory only.

### 5.5 Decision

- **Keep the 16-weight spatial perceptron** and the 0 vs 1 task.
- **Note 4/9 as a stronger demonstration pair for future work.** It needs no hardware change, only different training data.

---

## 6. On-chip preprocessing RTL and physical run (v3)

| | |
|---|---|
| **Original date** | 6 Nov 2026 |
| **Replicated** | 28 Nov 2026, Vulkos run `RUN_2026-11-28_23-11-06` (tag `v3-preprocessing`) |
| **Files** | [`rtl/v3_preprocessing/`](rtl/v3_preprocessing/tt_um_tinylearn.v), [`tb/tb_v3_preprocess.v`](tb/tb_v3_preprocess.v), [`physical/2026-11-06_v3_preprocessing/`](physical/2026-11-06_v3_preprocessing/) |
| **Replication check** | All physical metrics identical to the original run |

### 6.1 Motivation

Until now the host had to shrink each 8×8 grayscale image to 4×4 binary itself (2×2 average, threshold 8) before sending it. That leaves part of the classification pipeline off chip. This iteration moves the preprocessing **onto the chip**, so the host only sends raw pixel values.

There are two questions:
1. **Exactness.** Is the on-chip preprocessing *exactly* the Python rule?
2. **Cost.** Does the complete pipeline (preprocessing, inference and learning) still fit one tile? v2 left about 40 % of the core free.

### 6.2 Verilog design (`rtl/v3_preprocessing/tt_um_tinylearn.v`)

**Exact integer rule.** The Python rule "mean of a 2×2 block ≥ 8" is the same as "**sum of the 4 values ≥ 32**". This needs no division and has no rounding.

**Streaming, not storing.** The 64 grayscale pixels (0–16) arrive one per command, row by row. The chip does not store the image. It keeps:
- the previous pixel (5 bits)
- four 2-pixel sums for the upper row of the current block row (4 × 6 bits)
- a 6-bit pixel counter

In total that is 35 bits, instead of the 320 bits needed to hold the whole image.

| Pixel position | Action |
|---|---|
| Even column | Store the pixel |
| Odd column, upper row of a block | Add it to the stored pixel and save the pair sum for that block |
| Odd column, lower row of a block | Pair sum + saved upper pair sum = block sum. Write bit = (sum ≥ 32) into the 4×4 pixel register |

```mermaid
flowchart LR
    P["grayscale pixel<br/>(0–16)"] --> E{"column<br/>even?"}
    E -- yes --> F["store as<br/>first pixel"]
    E -- no --> S["pair sum =<br/>first + this"]
    S --> R{"upper row<br/>of block?"}
    R -- yes --> T["save pair sum<br/>for this block"]
    R -- no --> B["block sum =<br/>saved + pair sum"]
    B --> C["4×4 bit =<br/>block sum ≥ 32"]
```

**Protocol.** It uses the previously unused opcode 000:
- with `uio_in[6] = 1`: START_FRAME
- with `uio_in[6] = 0`: push the next pixel on `ui_in[4:0]`

**Safety rules:**
- EXECUTE is ignored until all 64 pixels have arrived.
- A value above 16 is rejected, and the same pixel can be sent again.
- A direct 4×4 load cancels an unfinished frame.

**Compatibility.** The old 4×4 commands, learning and the state machine are unchanged.

**Registers:** 116 → 152 flip-flops (+36), all of them for preprocessing.

### 6.3 Testbench (`tb/tb_v3_preprocess.v`)

| # | Check | What it shows |
|---:|---|---|
| 1 | All-zero frame | Every 4×4 bit is 0 |
| 2 | All-16 frame | Every 4×4 bit is 1 |
| 3 | Block sums of 31 and 32 | Threshold is exactly ≥ 32 |
| 4 | Only the bottom-right block bright | Lands in bit 15 (correct ordering) |
| 5 | EXECUTE during an unfinished frame | Ignored |
| 6 | Value 17 sent | Rejected; frame continues correctly |
| 7 | New START_FRAME after an aborted frame | Clean restart |
| 8 | Training on a grayscale frame | Learning works through the new input path |
| 9 | Inference after training | Model kept and used |
| 10 | Old direct 4×4 load | Still works |

**Result: 10/10 pass in Vulkos.**

**Regression checks, run locally on v3:**
- the v2 directed testbench: 23/23 pass
- the full golden-vector testbench: 0 mismatches over 33,630 records, median 84.6773 %

So adding preprocessing did not change inference or learning.

### 6.4 Configuration

Unchanged from v1 and v2: the default Vulkos config, 100 ns clock, `PL_TARGET_DENSITY_PCT` 60, 1×1 tile.

### 6.5 Results

| Metric | v2 training | **v3 preprocessing** | Change |
|---|---:|---:|---:|
| Standard cells | 1,009 | **1,306** | +297 (+29.4 %) |
| Standard-cell area | 9,854.45 µm² | **13,541.70 µm²** | **+3,687.25 µm² (+37.4 %)** |
| Core utilisation | 59.75 % | **82.10 %** | +22.35 points |
| After synthesis only | 564 cells / 7,427.12 µm² | 788 cells / 9,903.25 µm² | +224 cells / +33.3 % |
| Flip-flops | 116 | 152 | +36 |
| Worst setup / hold slack | +72.57 / +0.116 ns | +72.88 / +0.108 ns | No violations |
| Power, typical / worst corner | 311.3 / 366.3 µW | 433.4 / 509.5 µW | +39 % |
| Wire length | 22,716 µm | 33,305 µm | +46.6 % |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 | — |
| Slew violations | 166 | **214** | +48; 11 now also at the typical corner |
| Fanout violations | 1 | 1 | — |

![v3 layout](physical/2026-11-06_v3_preprocessing/layout.png)

### 6.6 Interpretation

- **The complete pipeline fits one tile.** Preprocessing, inference and on-chip learning together use 82.10 % of the core. Compared with v1 (inference only), the total area grew by 54 %. Learning added +1,070 µm² and preprocessing +3,687 µm².
- **Preprocessing costs more area than learning.** It is mostly the adders, the comparator and the 29 sum and pixel registers. Place and route also had to add more buffers (136 hold cells, against 99 in v2) and more wiring (+47 %).
- **Timing is still not a concern.** About 73 ns of the 100 ns clock is unused, so the clock can later be made faster.
- **The electrical violations are now the main problem.**
  - There are 214 slew violations on 20 nets. They now include the grayscale input pins and the preprocessing output index, as well as the pixel counter, state bits and control decodes.
  - Some pins fail even at the **typical** corner, not only at the slow one.
  - The clock root still drives 16 branches against a limit of 10.
- **Less room to fix them.** At 82 % utilisation there is less free area for the bigger buffers and extra cells a fix needs.

### 6.7 Decision

- **v3 is the final functional design.** No further RTL features will be added.
- **Next, fix the slew and fanout violations through config changes only,** keeping this RTL fixed, and record each change as a separate run.
- **Then try a shorter clock period,** to use the large setup slack.

---

## 7. Electrical closure: removing the slew and fanout violations (v3.x)

**Goal.** Bring v3 to **0 slew, 0 fanout, 0 capacitance violations**, with DRC, LVS and antenna still clean, inside the same 1×1 tile.

**Method.**
- The RTL stays fixed at v3; only the config changes.
- Each run adds **one** change on top of the previous run, so its effect can be measured on its own.
- Each change is chosen from what the previous run's reports show.
- Every run has its own folder under `physical/` and its own row in the results table at the top.

The violation limits are not relaxed. `MAX_TRANSITION_CONSTRAINT` (0.75 ns) and the sign-off fanout limit stay as they are, so a lower count means a better layout, not a looser check.

**Starting point (v3).**
- **214 slew violations on 20 nets.** All are driven by small buffers that the flow inserted, mostly the weak delay cell `clkdlybuf4s25_1`. They appear mainly at the slow corner (`ss`, 100 °C, 1.60 V), and 11 also appear at the typical corner.
- **1 fanout violation.** The clock root `clkbuf_0_clk` drives 16 branches against a limit of 10.

### 7.1 Run v3.1: repair at the slow corner

**Change.** `"pdk::sky130A": { "DEFAULT_CORNER": "max_ss_100C_1v60" }` (the default was `nom_tt_025C_1v80`).

**Motivation.** Almost all the violations are at the slow corner, while the flow's default corner is the typical one. If the repair steps were sizing buffers at the typical corner, they would leave nets that are fine there but too slow at the slow corner. Making the slow corner the default should make the repair target the worst case.

**Result: no effect.** Cells, area and utilisation are identical, and the counts are still 214 slew and 1 fanout. Slack and wire length changed only in the last digits.

| | v3 | v3.1 |
|---|---:|---:|
| Slew violations (worst corner / `nom_ss` corner) | 214 / 183 | 214 / 192 |
| Fanout violations | 1 | 1 |
| Post-placement repair | 13 slew + 24 fanout found; 81 buffers in 34 nets; 0 left | identical |

**Why it did not work.**
- **The assumption was wrong.** The repair step (`repair_design`, after placement) already loads **all 9 corners** and checks the limits at each of them, in both runs. Changing the default corner therefore did not change what it repaired. The setting only matters for steps that work on a single corner.
- **The real problem is when and with what the repair is done.**
  - *When:* the repair runs **after placement but before routing**, so it uses *estimated* wire lengths. At that point it reports 0 violations remaining. The 214 violations only appear at sign-off, once the real routed wires are extracted.
  - *What:* to fix nets it inserts 81 buffers, plus 17 input buffers, mostly the weak `clkdlybuf4s25_1`. These are exactly the cells that drive the failing nets after routing.

**Decision.**
- Keep the setting. It is harmless and makes the reports focus on the worst corner.
- Next, attack the buffering itself. First, lower the maximum fanout, so that each inserted buffer drives fewer pins and leaves more margin for the real wire load.

### 7.2 Run v3.2: max fanout 6

**Change.** `"MAX_FANOUT_CONSTRAINT": 6` in the `pdk::sky130A` block (default 10). The v3.1 setting is kept.

**Motivation.** v3.1 showed that the post-placement repair already fixes every violation it can see, but with estimated wires. Each buffer it inserts may drive up to 10 pins, which leaves little margin once the real routed wires add their load.

With a limit of 6, the repair must split each large net into more, smaller branches. Each buffer then drives less load, and its output edge stays faster even after routing. The limit also applies at sign-off, so this makes the check **stricter**, not looser.

**Result: slew violations 214 → 75 (−65 %).** None remain at the typical corner.

| | v3.1 | v3.2 |
|---|---:|---:|
| Slew violations (worst corner / typical corner) | 214 / 11 | **75 / 0** |
| Fanout violations | 1 (clock root 16 > 10) | 1 (clock root 16 > 6) |
| Buffers inserted by the post-placement repair | 81 in 34 nets | **157 in 55 nets** |
| `clkdlybuf4s25_1` cells in the design | 74 | 169 |
| Standard cells / utilisation | 1,306 / 82.10 % | 1,380 / **87.06 %** |
| Wire length | 33,287 µm | 41,300 µm (+24 %) |
| Power (worst corner) | 509.5 µW | 547.8 µW (+7.5 %) |
| Worst setup slack | +72.88 ns | +69.69 ns |

**Why it worked, and why only partly.**
- **It worked** because smaller fanout per buffer means less capacitance on each net, and slew grows with load. The repair now handles 55 nets instead of 34.
- **The remaining 75 violations sit on just 10 nets, and every one is driven by the weak delay cell `clkdlybuf4s25_1`.** The repair keeps choosing this cell for buffering; the design now has 169 of them. It is a *delay* cell, built to be slow, with a weak output stage. Even with 6 loads, it cannot meet 0.75 ns once real wires are attached.
- **The clock-root violation is untouched.** It belongs to the clock tree, which this setting does not control, and it is now measured against the stricter limit of 6.
- **The cost:** +4.96 points of utilisation, +24 % wire length and +7.5 % power, all from the extra buffers. Utilisation of 87 % leaves little room for further buffering.

**Decision.**
- Keep max fanout 6.
- Next, stop the flow from using weak delay cells as buffers, so that it has to use proper buffers that can drive the load.

### 7.3 Run v3.3: exclude weak buffer cells

**Change.** Add `EXTRA_EXCLUDED_CELLS` with:
- the delay-cell families `clkdlybuf*`, `dlygate*` and `dlymetal*`
- the low-power and low-drive families `clkinvlp*` and `lpflow*`
- the weakest buffers `buf_1` and `clkbuf_1`

All v3.1 and v3.2 settings are kept.

**Motivation.** In v3.2 every remaining violating net was driven by `clkdlybuf4s25_1`. The flow was using this cell for three jobs:
- input buffers
- fanout buffers
- (as `dlygate4sd3_1`) hold fixing

Delay cells are built to be *slow*. They have a weak output stage, so they cannot drive several pins plus a routed wire within 0.75 ns. Removing them from the list of allowed cells forces the flow to use real buffers (`buf_2` and larger), which have a stronger output.

**Result: slew violations 75 → 6 (−92 %). Area and power also fell.**

| | v3.2 | v3.3 |
|---|---:|---:|
| Slew violations (worst corner / typical corner) | 75 / 0 | **6 / 0** |
| Fanout violations | 1 | 1 (clock root 16 > 6) |
| Delay cells in the netlist | 169 `clkdlybuf4s25_1` + 133 `dlygate4sd3_1` | **0** |
| Hold-fix cells | 133 (`dlygate4sd3_1`) | 174 (`buf_2` / `clkbuf_2`) |
| Standard cells / area | 1,380 / 14,358.80 µm² | 1,421 / **13,055.00 µm²** (−9.1 %) |
| Utilisation | 87.06 % | **79.15 %** |
| Power (worst corner) | 547.8 µW | **493.0 µW** (−10 %) |
| Wire length | 41,300 µm | 33,949 µm (−18 %) |
| Worst setup / hold slack | +69.69 / +0.134 ns | +72.54 / +0.107 ns |

**Why it worked.**
- **Stronger drivers.** Each repair buffer and input buffer is now a normal buffer. Its output edge is fast enough even with the routed wire attached.
- **Less area despite more cells.** Delay cells are physically large. Replacing about 300 of them with small `buf_2`/`clkbuf_2` cells saves 1,304 µm², even though hold fixing needed 41 more cells. Less area also meant shorter wiring and lower power.
- **Hold timing is still met** (+0.107 ns). The hold fix used plain buffers instead of delay cells, which simply takes a few more of them.

**What is left.**
- **6 slew pins on 2 nets**, now driven by **logic gates**, not buffers: an `a2111oi_2` and a `nor4_2`. Both are complex gates with weak pull-up, driving a long wire through a small buffer the flow added (worst 0.83 ns against 0.75 ns). The repair that sized them ran *after placement*, using estimated wire lengths. After routing, the real wires turned out a little longer.
- **The clock-root fanout violation** (16 branches) is a clock-tree problem, still not addressed.

**Decision.**
- Keep the exclusion list.
- Next, run the design repair again **after global routing**, when the wire routes, and so their load, are known much more accurately. This should fix the last 2 nets.

### 7.4 Run v3.4: repair again after global routing

**Change.**
- `"RUN_POST_GRT_DESIGN_REPAIR": true`
- `"RUN_POST_GRT_RESIZER_TIMING": true`

All earlier settings are kept.

**Motivation.** In v3.3 the last 6 violations sat on 2 gate-driven nets. Their real routed wires turned out longer than the post-placement repair had estimated. A second design repair *after global routing* sees the planned wire routes, so it should estimate those loads better and upsize or buffer the 2 nets. Timing repair was re-enabled at the same point so that setup and hold are re-checked after any change.

**Result: no effect.** Every metric is identical to v3.3:
- 1,421 cells
- 79.15 % utilisation
- 6 slew violations and 1 fanout violation
- the same slack

Vulkos did not produce the usual run archive for this run. The results come from the run's `metrics.json` and full log, which are saved in the run folder.

**Why it did not work.** The log shows that both new steps ran, but found nothing to do:
- **Post-routing design repair.** It checked all 1,231 nets with a **10 %** slew margin and judged none of them to be violating: 0 buffers, 0 resized cells. The *global*-routing estimate of the two nets' wires is still more optimistic than the *detailed* routing and extraction used at sign-off, where the worst net reaches 0.83 ns. The two violations are only 3–10 % over the limit, which is within the error of that estimate.
- **Post-routing timing repair.** It found no setup or hold violations, as expected with about 72 ns of slack.
- **Side note.** About 2,000 "missing route to pin" warnings appear when the flow re-estimates the wires after this repair step. Since the repair made no change, they had no effect on the result.

In short, repairing at a later stage does not help when the repair still uses a slightly optimistic wire model and only a small safety margin.

**Decision.**
- Keep both settings. They are harmless, and they will act if a later change creates violations visible at that stage.
- Next, increase the safety margin of the main post-placement repair (`DESIGN_REPAIR_MAX_SLEW_PCT` 20 → 30 %). It will then size every net for 0.525 ns instead of 0.6 ns, leaving room for the extra wire load that only appears after detailed routing.

### 7.5 Run v3.5: slew margin 30 %

**Change.** `"DESIGN_REPAIR_MAX_SLEW_PCT": 30` (default 20). All earlier settings are kept.

**Motivation.** v3.4 showed that the remaining problem is the *size of the safety margin*, not the stage at which the repair runs. The post-placement repair aims each net at 0.6 ns, which is 20 % below the 0.75 ns limit. After detailed routing, the 2 marginal nets came out at up to 0.83 ns. A 30 % margin aims at **0.525 ns**, giving about twice the headroom for wire load that only appears after routing.

**Result: all slew violations removed (6 → 0, at every corner), but fanout violations rose from 1 to 3.**

| | v3.4 | v3.5 |
|---|---:|---:|
| Slew violations | 6 | **0** |
| Fanout violations | 1 | **3** |
| Buffers inserted / cells resized by the repair | 157 / 0 | 161 / 2 |
| Standard cells / utilisation | 1,421 / 79.15 % | 1,427 / 79.41 % |
| Power (worst corner) | 493.1 µW | 493.9 µW |
| Worst setup / hold slack | +72.54 / +0.107 ns | +72.36 / +0.106 ns |

**Why it worked.**
- With the tighter target, the repair treated the 2 marginal nets as violations already at placement. It upsized 2 cells and added 4 buffers.
- After routing, these nets now meet 0.75 ns with room to spare.
- The cost is tiny: +6 cells, +42.6 µm² (+0.26 points of utilisation) and +0.8 µW.

**Why the fanout count went up.**
- The 2 new fanout violations are **not** caused by the margin change. They are on buffers `fanout139` and `fanout141`, which each drive 7 pins against the limit of 6.
- During detailed routing, the flow found 2 **antenna violations** and fixed them by inserting antenna **diodes** (`ANTENNA_1`, `ANTENNA_2`). Each diode adds a pin to a net that already had exactly 6 loads.

  An antenna violation is a long metal wire, connected only to a transistor gate, that collects charge during manufacturing and can damage the gate oxide. A diode gives that charge a safe path to the substrate.
- The repair that enforces the fanout limit of 6 ran *before* routing, so it could not know about these later diodes.
- Small layout differences change which nets need diodes, which explains why this did not happen in v3.3 or v3.4.
- The clock root (`clkbuf_0_clk`, 16 branches) is unchanged.

**Decision.**
- Keep the 30 % margin. Slew is now closed.
- Next, fix antenna violations **without diodes**, using routing *jumpers* instead. A jumper briefly moves the wire to a higher metal layer, which breaks the long antenna wire into shorter pieces and adds no pin to the net. This should remove the 2 diode-caused fanout violations.
- The clock-root fanout comes after that, as a separate clock-tree change.

### 7.6 Run v3.6: antenna repair with jumpers only

**Change.**
- `"GRT_ANTENNA_REPAIR_JUMPER_ONLY": true`
- `"DRT_ANTENNA_REPAIR_JUMPER_ONLY": true`

All earlier settings are kept.

**Motivation.** In v3.5, two of the three fanout violations were caused by antenna diodes. Each diode added a 7th pin to a net that the repair had sized for 6 loads. The flow can fix antenna violations in a second way, with **jumpers**: a short hop of the wire up to a higher metal layer. This splits the long wire that collects charge, and it adds no pin to the net, so it cannot cause a fanout violation.

**Result: fanout violations 3 → 1, but 2 antenna violations appeared.**

| | v3.5 | v3.6 |
|---|---:|---:|
| Fanout violations | 3 | **1** (clock root only) |
| Antenna diodes | 2 | 0 |
| Antenna violations at sign-off | 0 | **2** |
| Slew violations | 0 | 0 |
| Standard cells / utilisation | 1,427 / 79.41 % | 1,425 / 79.38 % |
| Worst setup / hold slack | +72.36 / +0.106 ns | +72.40 / +0.106 ns |

**Why it only partly worked.**
- **The fanout part worked exactly as intended.** No diodes were inserted, so `fanout139` and `fanout141` are back to 6 loads.
- **The jumpers could not fix these two nets.**
  - The violations are on the same two nets that needed diodes in v3.5: `net139` and `net141`. Both are long metal-3 wires that end at inputs of one 4-input OR gate, `_0707_`.
  - Their antenna ratios are 1.13× and **3.03×** the allowed value.
  - The detailed router tried jumper-only repair 3 times, and each time the same 2 violations were left.
  - A jumper only helps if there is free space on a higher metal layer at the right spot. These wires probably end in a congested area near the gate, where no usable jumper position was found. Net141 is also 3× over the limit, so one short jump would not be enough anyway.
- **Global routing reported 0 antenna violations** for these nets. The long metal-3 segments only appear in detailed routing, so the earlier repair stage could not see them.

**Trade-off at this point.**
- *Diodes* fix the antenna violations but add pins, which causes 2 fanout violations.
- *Jumpers* keep the fanout correct but leave 2 antenna violations.

Neither config alone fixes both, because the two nets are routed as long wires into one gate.

**Decision.**
- Keep jumper-only repair for now, and fix the last fanout violation, the clock root, with a clock-tree change.
- A different clock tree also changes where cells are placed and how these nets are routed, so it may remove these antenna violations as well. The next run will show whether it does.

### 7.7 Run v3.7: clock tree

**Change.**
- `"CTS_DISTANCE_BETWEEN_BUFFERS": 40`
- `"CTS_BALANCE_LEVELS": true`

All earlier settings are kept.

**Motivation.** The last fanout violation has been the same in every run: the clock root buffer `clkbuf_0_clk` drives 16 second-level clock buffers directly. This is a clock-tree problem, so the signal-net repair settings used so far could not touch it.
- `CTS_DISTANCE_BETWEEN_BUFFERS = 40` makes the clock-tree tool insert a buffer at least every 40 µm along the clock wires. This adds intermediate levels, so no single buffer has to drive all 16 branches.
- `CTS_BALANCE_LEVELS` keeps every clock path the same number of buffers deep, so the extra level does not create clock skew.

**Result: fanout violations 1 → 0. Slew, fanout and capacitance are now all clean. One antenna violation remains.**

| | v3.6 | v3.7 |
|---|---:|---:|
| Slew / fanout / capacitance violations | 0 / 1 / 0 | **0 / 0 / 0** |
| Clock path depth (buffers root → flip-flop) | 3 | **5** |
| Clock buffers | 60 | 66 |
| Worst clock skew | 0.28 ns | 0.30 ns |
| Antenna violations | 2 | **1** |
| Standard cells / utilisation | 1,425 / 79.38 % | 1,432 / 79.91 % |
| Power (worst corner) | 493.9 µW | 502.4 µW |
| Worst setup / hold slack | +72.40 / +0.106 ns | +72.64 / +0.106 ns |

**Why it worked.**
- The clock tree now has 5 levels instead of 3. The root drives only a few intermediate buffers, and each of those drives a few more.
- The cost is 6 extra clock buffers, +0.53 points of utilisation and +8.5 µW, because more buffers switch every clock cycle.
- Timing is unaffected.

**What is left: one antenna violation.**
- The new clock tree moved cells, which re-routed `net141`; it is now clean.
- `net139` is still a long metal-3 wire into the OR gate `_0707_`. Its antenna ratio is **1.07×** the limit.
- Jumpers failed on it at both routing stages.
- A diode would fix it, but the net already has exactly **6** loads, so a diode would make it 7 and bring back a fanout violation, as in v3.5.

**Decision.** Give the fanout repair one pin of headroom for diodes:
- **Placement, clock-tree synthesis and routing** use a separate SDC with a maximum fanout of **5**.
- **Sign-off** keeps the normal limit of **6**.
- **Diodes are allowed again** in detailed-routing antenna repair. A net repaired to ≤ 5 loads can take one diode and still pass the sign-off limit of 6.

This does not relax any sign-off check. It makes the earlier repair stricter, so that the later antenna fix fits within the limit.

### 7.8 Run v3.8: fanout 5 in place-and-route, diodes allowed

**Change.**
- `"PNR_SDC_FILE": "dir::pnr_maxfanout5.sdc"`: a copy of the constraints LibreLane generates by default (clock, I/O delays, loads, derates, slew limit) with `set_max_fanout 5`.
- `"DRT_ANTENNA_REPAIR_JUMPER_ONLY": false`: detailed-routing antenna repair may insert diodes again. Global-routing repair still uses jumpers only.

All earlier settings are kept.

**Motivation.** In v3.7 the last antenna violation sat on a net that already had 6 loads, the fanout limit. A diode adds a load, so fixing the antenna would break the fanout limit. Repairing every net to at most 5 loads during placement leaves one free pin for a diode.

**Result: antenna violations 1 → 0, but one fanout violation is back (7 loads on one net).**

| | v3.7 | v3.8 |
|---|---:|---:|
| Antenna violations | 1 | **0** (12 diodes inserted) |
| Slew / fanout / capacitance violations | 0 / 0 / 0 | 0 / **1** / 0 |
| Repair buffers (fanout, slew, hold) | 353 | 457 |
| Clock buffers (incl. dummy loads) | 66 | 129 |
| Wire length | 34,303 µm | 42,948 µm |
| Standard cells / utilisation | 1,432 / 79.91 % | 1,611 / **85.15 %** |
| Power (worst corner) | 502.4 µW | 542.8 µW |
| Worst setup / hold slack | +72.64 / +0.106 ns | +71.88 / +0.107 ns |

**Why it only partly worked.**
- The antenna part worked. After detailed routing, 8 nets were over the antenna limit, and 12 diodes fixed all of them.
- The violating net is `net214` (it was `net139` in v3.7, ending at the OR gate `_0707_`). It has 5 logic loads.
- It had **two** antenna violations, one on `via4` and one on metal 3. The repair adds one diode per violating pin, not per net, so it got two diodes: 5 + 2 = **7** loads.
- The report shows a limit of **5**, not 6. With no `SIGNOFF_SDC_FILE` set, LibreLane uses the place-and-route SDC for sign-off as well. Even against the intended limit of 6, 7 loads would fail.

**Side effects of fanout 5.**
- Repair inserted 262 buffers in 76 nets, against 157 in 55 nets at fanout 6 (v3.2). Utilisation rose by 5.2 points and wire length by 25 %.
- The clock-tree tool also follows the fanout limit. It clustered at most 5 flip-flops per buffer: 87 clock buffers plus 42 dummy loads, against 55 and 11 in v3.7. Together with the extra repair buffers, power rises by 40 µW at the worst corner.
- Timing is unaffected: setup slack is still above +71 ns.

**Decision.**
- The `via4` violation is on the via from metal 4 to metal 5. Tiny Tapeout does not allow signal routing on metal 5 (the Tiny Tapeout template sets `RT_MAX_LAYER` to `met4`), and every run so far has routed some wires on it. The next run limits routing to metal 4, which is a requirement anyway and also removes that via.
- Sign-off gets its own SDC with the real limit of 6 (`SIGNOFF_SDC_FILE`). Place-and-route keeps the limit of 5, so a net that needs one diode still passes.

### 7.9 Run v3.9: route on met1–met4 only, sign-off fanout limit 6

**Change.**
- `"RT_MAX_LAYER": "met4"`: signals may only be routed on metal 1 to metal 4.
- `"SIGNOFF_SDC_FILE": "dir::signoff_maxfanout6.sdc"`: sign-off uses its own copy of the constraints with the real fanout limit of 6. Place-and-route keeps the limit of 5.

All earlier settings are kept.

**Motivation.**
- **met5 is not allowed.** The Tiny Tapeout precheck fails any layout that contains shapes on `met5.drawing`, `met5.pin` or `met5.label` (`forbidden_layers` in the Tiny Tapeout precheck). The Vulkos config did not set a maximum routing layer, and v3.8 had 304 µm of wire on met5. This is a hard requirement, not an optimisation.
- One of the two antenna violations on the problem net in v3.8 was on `via4`, the via up to met5. Removing met5 removes that via.
- v3.8 showed that without `SIGNOFF_SDC_FILE`, sign-off reuses the place-and-route SDC, so it checked a fanout limit of 5 instead of 6.

**Result: no met5 left and antenna is still clean, but 5 slew pins and 1 fanout violation remain.**

| | v3.8 | v3.9 |
|---|---:|---:|
| Wire on met5 | 304 µm | **0 µm** |
| Sign-off fanout limit | 5 | **6** |
| Antenna violations / diodes | 0 / 12 | 0 / 13 |
| Slew / fanout / capacitance violations | 0 / 1 / 0 | 5 / 1 / 0 |
| Standard cells / utilisation | 1,611 / 85.15 % | 1,605 / 85.03 % |
| Power (worst corner) | 542.8 µW | 545.1 µW |
| Worst setup / hold slack | +71.88 / +0.107 ns | +71.53 / +0.107 ns |

**Why it only partly worked.**
- **met5 rule:** met5 wire went from 304 µm to 0. The remaining met5 entries in the layout are routing-track definitions, not shapes.
- **Fanout:** the same net (now `net210`, ending at `_0707_`) again has 5 logic loads and 2 diodes, 7 in total, against the limit of 6.
  - After detailed routing, the check found **9** pins over the antenna limit. The repair uses a 10 % safety margin (`DRT_ANTENNA_REPAIR_MARGIN` = 10), so it treated **12** pins as violating and inserted 13 diodes.
  - So the margin added diodes on 3 pins that were within the real limit. The report does not say which pins those were, but if one of the two diodes on this net is among them, removing the margin leaves 5 + 1 = 6 loads, which passes.
- **Slew:** two nets that were fine in v3.8 are over the limit at the slow corners. `_0277_` (XNOR gate → mux and buffer) reaches 0.966 ns, and `_0295_` reaches 0.7503 ns.
  - Without met5, some long wires take longer detours on the lower layers, which are more resistive.
  - Neither net was flagged before detailed routing. The repair after global routing uses only a 10 % slew margin (`GRT_DESIGN_REPAIR_MAX_SLEW_PCT`), and it changed nothing.

**Decision.**
- **Slew:** raise the post-routing repair margin to 30 % (`GRT_DESIGN_REPAIR_MAX_SLEW_PCT` = 30). The same change after placement removed the last slew violations in v3.5.
- **Fanout:** set the detailed-routing antenna repair margin to 0 % (`DRT_ANTENNA_REPAIR_MARGIN` = 0), so diodes go only on pins that really break the antenna rule. The sign-off antenna check is unchanged and still uses the full limit, and the repair can run up to 3 iterations if a ratio creeps back over the limit after re-routing.
- The two changes target different violations, so each one's effect can still be read off the result.

### 7.10 Run v3.10: 30 % slew margin after global routing, antenna repair margin 0

**Change.**
- `"GRT_DESIGN_REPAIR_MAX_SLEW_PCT": 30` (default 10): the design repair after global routing aims for 30 % below the slew limit, the same margin as after placement.
- `"DRT_ANTENNA_REPAIR_MARGIN": 0` (default 10): the detailed-routing antenna repair should only add diodes to pins that really break the antenna rule.

**Motivation.** The two changes follow from the v3.9 analysis: two nets over the slew limit that the repair after global routing did not catch, and one net with 5 logic loads plus 2 diodes against a fanout limit of 6.

**Result: no effect. The layout is identical to v3.9.**

Every metric matches v3.9: 1,605 cells, 13 diodes, 42,954 µm of wire, +71.53 ns setup slack, 545.1 µW worst-corner power, 5 slew pins and 1 fanout violation. The metrics file is byte-for-byte the same as v3.9's.

**Why it did not work.** The run log shows what each setting did.
- **Slew margin, applied but no effect.** The repair after global routing ran with `-slew_margin 30.0` (v3.9: 10.0). It found 1 slew violation, but it inserted no buffers and resized no cells. With nothing changed, global and detailed routing gave the same result as v3.9.
  - The real problem is the wire, not the margin. `_0277_` is 208 µm long, and `net210` (the fanout net) is 279 µm, the longest in the design. Before detailed routing, the estimated wire load on `_0277_` stays under the limit, so a bigger margin only helps if the estimate is close. Here it is not.
- **Antenna margin, not applied.** The detailed-routing antenna repair still ran with `-ratio_margin 10`. It again found 12 violations and inserted 13 diodes. The config value `0` did not reach the command. A value of 0 is most likely treated as "not set" and replaced by the default.

**Decision.**
- **Wire length:** set `DESIGN_REPAIR_MAX_WIRE_LENGTH` and `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH` to 150 µm (default 0, meaning off). The repair then buffers every signal wire longer than 150 µm, after placement and again after global routing.
  - This splits `_0277_`, which should remove its slew violation.
  - It also splits `net210`. The antenna ratio grows with wire length, so a shorter wire should need fewer diodes on that net.
  - About 10 nets are over 150 µm, so the area cost is small.
- **Antenna margin:** use 1 % instead of 0, so that the value is actually applied.
- The second slew net, `_0295_` (47 µm, 0.3 ps over the limit), is too short to be split. Its margin is small enough that the changes around it may clear it. If it stays, it is the next target.

### 7.11 Run v3.11: buffer wires longer than 150 µm

**Change.**
- `"DESIGN_REPAIR_MAX_WIRE_LENGTH": 150` and `"GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH": 150` (default 0, meaning off): the repairs after placement and after global routing insert a buffer in every signal wire longer than 150 µm.
- `"DRT_ANTENNA_REPAIR_MARGIN": 1`, to test whether a non-zero value reaches the antenna repair.

**Motivation.** Both remaining problem nets are among the longest wires in the design: `net210`, the fanout net, is 279 µm and the longest of all, and `_0277_`, the worst slew net, is 208 µm. A bigger slew margin did not help in v3.10, because the repair underestimates the load on these wires before detailed routing. Splitting a long wire fixes the slew directly. It also cuts the metal area each gate input sees, which lowers the antenna ratio and so the number of diodes.

**Result: fanout violation fixed, slew 5 → 2 pins, all other checks still clean.**

| | v3.9 / v3.10 | v3.11 |
|---|---:|---:|
| Slew / fanout / capacitance violations | 5 / 1 / 0 | **2 / 0 / 0** |
| Antenna violations / diodes | 0 / 13 | 0 / **10** |
| Standard cells / utilisation | 1,605 / 85.03 % | 1,618 / 85.63 % |
| Wire length | 42,954 µm | 46,621 µm |
| Power (worst corner) | 545.1 µW | 550.8 µW |
| Worst setup / hold slack | +71.53 / +0.107 ns | +71.29 / +0.108 ns |

**Why it worked, and what is left.**
- The repair after global routing found 14 wires over 150 µm and inserted 15 buffers. These included `_0277_` and `net210`. The area cost was 0.7 %.
- 9 pins still broke the antenna rule after detailed routing. The repair placed 9 diodes, then 1 more on a second pass, and no net goes over the fanout limit of 6.
- The antenna repair ran with `-ratio_margin 10` again. `DRT_ANTENNA_REPAIR_MARGIN` does not reach this command in this LibreLane version, with 0 or with 1. The fix therefore came from the shorter wires alone.
- **Remaining slew:** one net, `_0295_`, is 0.766 ns against 0.75 ns, and only at the slowest corner (`max_ss_100C_1v60`). The other 8 corners are clean.
  - Its driver is an `a2111oi_2`, a gate with 4 transistors in series on the pull-up, so its rising output is slow.
  - It drives a 58 µm wire, too short to split.
  - The repair after global routing estimated 0.587 ns, above its 30 % target, but it resized no cells.
  - The same cell type (`a2111oi_2`) and the related `nor4_2` drove the remaining slew nets in v3.3 as well.

**Decision.**
- Exclude only the smaller sizes of the one gate type that drives this net (`a2111oi_0`, `a2111oi_1`, `a2111oi_2`). Synthesis can then still use `a2111oi_4`, the same logic with twice the drive strength.
- Because the logic function stays the same, the netlist structure (and so the placement) should hardly change. The repair already upsized one of the two `a2111oi_2` gates to `_4` in this run, so the larger size is known to fit.
- Remove `DRT_ANTENNA_REPAIR_MARGIN` again, since it has no effect.

### 7.12 Run v3.12: no small a2111oi gates

**Change.** `a2111oi_0`, `a2111oi_1` and `a2111oi_2` are added to `EXTRA_EXCLUDED_CELLS`. `DRT_ANTENNA_REPAIR_MARGIN` is removed. Everything else is as in v3.11.

**Motivation.** The last slew net in v3.11 was driven by an `a2111oi_2`. This gate has 4 pull-up transistors in series, so its rising output is slow. The same gate was over the limit in v3.9 (0.750 ns) and v3.11 (0.766 ns), so the cause was the gate and not the placement. Excluding only the small sizes of this one gate keeps the change to the netlist as small as possible.

**Result: electrical closure reached. Every check passes at all 9 corners.**

| | v3.11 | v3.12 |
|---|---:|---:|
| Slew / fanout / capacitance violations | 2 / 0 / 0 | **0 / 0 / 0** |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |
| Antenna diodes | 10 | 22 |
| Standard cells / utilisation | 1,618 / 85.63 % | 1,637 / 85.73 % |
| Power (typical / worst corner) | 469.6 / 550.8 µW | 465.7 / 546.2 µW |
| Worst setup / hold slack | +71.29 / +0.108 ns | +72.45 / +0.109 ns |
| Wire on met5 | 0 | 0 |

**Why it worked.**
- Synthesis did not pick `a2111oi_4`. It mapped the logic to other gates instead, including one `a2111o_2`, whose built-in output stage drives strongly. No `a2111oi` is left in the netlist.
- The synthesised area hardly changed (9,915 vs 9,903 µm²).
- The settings from the earlier runs still handle the rest:
  - weak buffers excluded (v3.3)
  - 30 % slew margin (v3.5, v3.10)
  - extra clock-tree levels (v3.7)
  - fanout 5 for place-and-route and 6 at sign-off (v3.8, v3.9)
  - met1–met4 routing (v3.9)
  - buffering of wires over 150 µm (v3.11)
- After detailed routing, 21 antenna pins got 22 diodes, and no net exceeded the fanout limit of 6.
- The power and setup slack even improved slightly.

**Decision.** v3.12 is the electrically clean baseline. The clock-period study (v3.13) uses this configuration with only `CLOCK_PERIOD` changed.

### 7.13 Run v3.13: clock period 20 ns (50 MHz)

**Change.** `CLOCK_PERIOD` 100 → 20 ns. Everything else is identical to v3.12.

**Motivation.**
- 20 ns (50 MHz) is the default clock of the Tiny Tapeout template.
- In v3.12 the worst setup path was an input path: 20 ns input delay plus about 8.5 ns of logic. The input and output delays are 20 % of the period. At 20 ns they become 4 ns, so the expected slack at the slow corner was about +8 ns.

**Result: clean at all 9 corners at 5× the clock frequency.**

| | v3.12 · 100 ns | v3.13 · 20 ns |
|---|---:|---:|
| Worst setup slack (slow corner / typical corner) | +72.45 / +76.32 ns | **+7.32 / +12.35 ns** |
| Worst hold slack | +0.109 ns | +0.111 ns |
| Slew / fanout / capacitance violations | 0 / 0 / 0 | **0 / 0 / 0** |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |
| Standard cells / utilisation | 1,637 / 85.73 % | 1,641 / 85.84 % |
| Antenna diodes | 22 | 24 |
| Power (typical / worst corner) | 465.7 / 546.2 µW | 2,326.2 / 2,728.1 µW |

**Why.**
- **Synthesis does not depend on the clock period.** The netlist is cell-for-cell identical to v3.12 (789 cells, 9,914.51 µm²). Only place-and-route changed, by +4 cells and +2 diodes.
- **No setup repair was needed.** Both timing-repair passes found no setup violations, so no extra buffers were added for timing.
- **Hold is unchanged.** It depends on clock skew, not on the period, so the same 174 hold buffers were inserted.
- **Power scales with frequency.** Dynamic power is P = α·C·V²·f, and leakage is only 19 nW. 5× the frequency gives 5.0× the power.
- **The slew and fanout repairs from v3.3 to v3.12 still work at the new period.** The repair after placement and the repair after global routing handled the same kinds of nets as before.

**Worst path.** At the slow corner the worst setup path is register to register: `index[0]` → weight-select decoder → compare logic → `mux2` → a weight register. This is the training update path. It has 12.09 ns of data path and +7.32 ns of slack.
- The path already existed at 100 ns, with about 87 ns of slack. It did not show up because the STA report keeps only the worst path per endpoint.
- At 100 ns the 20 ns input delay made the input-port paths into the same registers worse. For example, `uio_in[0]` → `_1315_` had +74.49 ns slack. The register-to-register value reported in v3.12 (96.09 ns) therefore came from a shorter path.
- At 20 ns the input delay is only 4 ns, so this register-to-register path becomes the critical one.
- On this path alone, the shortest possible clock period at the slow corner is about 12.7 ns, roughly 79 MHz.

**Reproducibility.** The flow was run twice at 20 ns (`RUN_2026-11-30_02-17-49` and `RUN_2026-11-30_12-19-33`). All 324 metrics were identical, so the flow is deterministic.

**Intermediate period, 50 ns (not kept).** 50 ns (20 MHz) was also run twice (`RUN_2026-11-30_12-31-40` and an earlier run). Both runs gave **6 max-slew violations at `nom_ss_100C_1v60` and `max_ss_100C_1v60`**, 0 at every other corner. Everything else was clean: setup / hold / fanout / capacitance 0, DRC / LVS / antenna 0, worst setup slack +32.34 ns, power 1,093.5 µW (2.0× v3.12).
- Synthesis and the repair after placement were identical to 20 ns. The runs diverge after global routing: at 50 ns, 22 long wires were found and 27 buffers inserted (20 ns: 19 and 23). The likely cause is that hold repair, which must preserve setup slack and therefore depends on the period, places its 174 buffers differently.
- The repair after global routing works on estimated parasitics. Sign-off uses the extracted wires after detailed routing, where a few nets close to the 0.75 ns limit tip over at the slow corner.
- **Lesson:** a slower clock does not guarantee a cleaner layout. Slew is an electrical check, independent of timing slack, and it depends on where place-and-route puts the cells. Under the project rule, failed runs are not kept, so 50 ns has no folder.

**Decision.** v3.13 is the candidate for the final design. It is as clean as v3.12, runs at the Tiny Tapeout default of 50 MHz, and costs only 17.5 µm² of extra cell area. Next step: area optimisation.
