# TinyLearn — an on-chip-learning perceptron ASIC (SKY130, Tiny Tapeout 1×1 tile)

TinyLearn is a 16-input binary perceptron that **trains itself on-chip**. It distinguishes handwritten 0s from 1s using 16 signed 4-bit weights, a signed 6-bit bias and a saturating online perceptron update rule. The final version also downsamples an 8×8 grayscale image to the 4×4 binary input on chip.

| Item | Value |
|---|---|
| Course | 5B2 Integrated Electronic Devices (2026/27), Cambridge |
| Technology | SKY130A, `sky130_fd_sc_hd` |
| Area budget | one Tiny Tapeout tile, die `0 0 161.00 111.52` µm |
| Flow | Vulkos (hosted LibreLane: Yosys → OpenROAD → Magic/Netgen) |
| Clock | 20 ns (50 MHz), clean at all 9 corners |
| Final design | [`5B2_final/`](5B2_final/): v3.13, setup +7.32 ns, 0 DRC / LVS / antenna / slew / fanout violations, 85.8 % utilisation |
| Logbook | [`5B2_logbook.md`](5B2_logbook.md) |

## Repository layout

```
tiny_learn_asic/
├── README.md                  this file: layout + how to reproduce
├── 5B2_logbook.md             dated record of every iteration, metric and decision
│
├── python/                    STAGE 0 — bit-exact software reference model
│   ├── README.md              how to run the experiments, tests and GUI
│   ├── requirements.txt
│   ├── src/                   model, dataset, experiments, golden-vector export, studies, GUI
│   ├── tests/                 pytest suite (arithmetic, encoding, vectors, GUI)
│   ├── data/                  4×4 dataset exports + split manifests
│   ├── results/               feasibility + pixel-count study outputs and plots
│   ├── golden_vectors/        .mem files consumed by the RTL golden testbench
│   └── report/                feasibility report, golden-vector format
│
├── rtl/                       one folder per architectural version
│   ├── v1_inference/          serial inference only (weights written over pins)
│   ├── v2_training/           + on-chip saturating perceptron learning
│   └── v3_preprocessing/      + streamed 8×8 grayscale → 4×4 binary preprocessing
│
├── tb/                        self-checking Verilog testbenches
│   ├── tb_v1_inference.v      8 directed inference cases
│   ├── tb_v2_training.v       23 directed inference + training transactions
│   ├── tb_v2_golden.v         33,630-transaction Python-vs-RTL regression (reads python/golden_vectors/*.mem)
│   ├── tb_v3_preprocess.v     10 preprocessing + training checks
│   └── logs/                  output of long regressions (e.g. the golden-vector run)
│
├── physical/                  one folder per Vulkos/LibreLane run
│   └── <date>_<id>_<name>/    one run: README.md (summary + metrics), config.json (+ any .sdc),
│                              simulation.log, layout.png, reports/ (key LibreLane reports)
│
└── 5B2_final/                 final design (v3.13) used for "Achievement"
    ├── README.md              final metrics, verification results, provenance
    ├── src/                   final RTL
    ├── config/                config.json, PnR + sign-off .sdc, resolved.json
    ├── test/                  testbenches, golden vectors, simulation logs
    ├── layout/                final GDSII, LEF, gate-level netlists, layout images
    └── reports/               STA, power, DRV, antenna, CTS; signoff/ = DRC, LVS, IR drop
```

## Versioning

Each project stage is one commit (or a few), tagged in chronological order so the history follows the logbook:

| Tag | Stage | Date |
|---|---|---|
| `v0-python` | Python feasibility study + reference model | 22 Oct 2026 |
| `v1-inference` | Inference-only RTL, first physical run | 28 Oct 2026 |
| `v2-training` | On-chip learning RTL + physical run | 30 Oct 2026 |
| `v2.1-golden` | Golden-vector Python ↔ RTL equivalence | 30 Oct 2026 |
| `v2.2-baseline-study` | Pixel-count baseline study | 3 Nov 2026 |
| `v3-preprocessing` | On-chip 8×8 preprocessing + physical run | 6 Nov 2026 |
| `v3.1` … `v3.13` | Electrical-closure runs and the 50 MHz clock study | 11–12 Nov 2026 |

Physical-design experiments change only `config.json` (or `.sdc`), so each one is a separate commit containing that run's config, reports and metrics. Intermediate step folders are not stored; they can be regenerated from the RTL and config. The final GDS is in `5B2_final/layout/`. A table of all runs is at the top of the logbook.

## Reproducing

**Python reference** (from `python/`):

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.experiments        # feasibility study
.venv/bin/python -m pytest -q              # test suite
```

**RTL simulation and hardening (Vulkos):** create a project, place one `rtl/vX_*/tt_um_tinylearn.v` in `src/tt_um_tinylearn.v` and the matching testbench in `tb/` (e.g. `tb/tt_um_tinylearn_tb.v`), then paste that run's `physical/*/config.json`. Run the simulation first, then the flow. Locally: `iverilog -g2012 -o sim.vvp rtl/v1_inference/tt_um_tinylearn.v tb/tb_v1_inference.v && vvp sim.vvp`. Golden-vector regression: `iverilog -g2012 -o gold.vvp rtl/v3_preprocessing/tt_um_tinylearn.v tb/tb_v2_golden.v && vvp gold.vvp +VECTORS=python/golden_vectors/golden_vectors.mem`.

## Data attribution

Handwritten digits: scikit-learn `load_digits()`, the test portion of the UCI Optical Recognition of Handwritten Digits dataset (E. Alpaydin, C. Kaynak, 1998, CC BY 4.0, doi:10.24432/C50P49).
