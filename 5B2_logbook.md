# 5B2 Logbook — TinyLearn: an on-chip-learning perceptron ASIC

This logbook is written while each project stage is replicated cleanly in this repository. Every entry records **date · motivation · setup · results · decision**, and the commit/tag that holds the matching files.

---

## 0. Project requirements and constraints

**Coursework brief (5B2 IDE-26):**
- Practise the digital IC flow (RTL → GDSII) and evaluate power, performance and area (PPA) with open-source EDA tools.
- Make good use of one fixed tile of about 160 × 100 µm on the SKY130 Tiny Tapeout shuttle (`ttsky-verilog-template`).
- Tools: Vulkos (hosted LibreLane). GitHub is used for version control.
- Recommended strategy: start small, then add function until the area is used, optimising primarily for area.
- Assessment: Knowledge 25%, Technicality 25%, Communication 20%, Achievement 30%. Achievement covers sign-off PPA, DRC/LVS and how thoroughly the design was tested.

**Key dates:**

| Event | Date |
|---|---|
| Midterm checkpoint | ~4 Nov 2026 |
| Final interview (15 min, one slide, live repo and logbook) | 4 Dec 2026, 13:45 |
| Submission (archive with `5B2_logbook.*` and `5B2_final/`) | 5 Dec 2026, 16:00 |

**Technology constraints:**

| Parameter | Value |
|---|---|
| PDK / standard cells | `sky130A` / `sky130_fd_sc_hd` |
| Die (Tiny Tapeout 1×1 tile) | `0 0 161.00 111.52` µm |
| Top-level interface | `ui_in[7:0]`, `uo_out[7:0]`, `uio_in/out/oe[7:0]`, `ena`, `clk`, `rst_n` |

**Project goal.** Build a chip that **learns on chip**: it starts with zero weights, receives labelled examples, and updates its own weight registers. A host only supplies data. It never computes predictions or weight updates.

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
