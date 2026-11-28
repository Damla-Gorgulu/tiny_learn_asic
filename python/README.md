# TinyLearn — Python feasibility study and reference model

A bit-exact software model of the TinyLearn chip, plus the experiments that tested whether a single low-precision perceptron can learn to tell handwritten 0s from 1s. The RTL is later checked against this model.

## Run (from this folder)

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m src.experiments     # about 1 min; regenerates data/, results/, report/feasibility_report.md
.venv/bin/python -m pytest -q           # 14 tests
.venv/bin/python -m src.export_rtl_vectors          # golden vectors for the RTL testbench
.venv/bin/python src/validate_rtl_vectors.py         # independent check of those vectors
```

Seeds are fixed, so a re-run gives byte-identical CSV/JSON outputs. `--output DIR` writes a separate copy.

## Files

| Path | Purpose |
|---|---|
| `src/integer_perceptron.py` | Canonical chip model: INT4 weights, INT6 bias, saturating online update, bit packing |
| `src/dataset.py` | Loads digits 0/1 from `sklearn.datasets.load_digits`; 8×8 → 2×2 mean pooling → binary (≥8) → 16 bits |
| `src/separability.py` | Pattern collisions, accuracy ceiling, LP / bounded-integer MILP separability |
| `src/baselines.py` | Majority-class and logistic-regression references |
| `src/experiments.py` | Full study: splits, training, precision/order/noise/preprocessing experiments, plots, report |
| `src/pixel_count_study.py` | Baseline study: chip model vs pixel counting (results in `results/pixel_count/`) |
| `src/export_rtl_vectors.py` | Exports the 30 original teaching trials as golden test vectors for the RTL |
| `src/validate_rtl_vectors.py` | Independent checker: decodes the vectors and recomputes every value without using the model code |
| `golden_vectors/` | The exported vectors (`.mem`), per-trial accuracy and audit manifest; see its README |
| `tests/` | Arithmetic limits, tie rule, inference immutability, encoding round trips, separability, artefact integrity |
| `data/` | 4×4 dataset with source IDs, split manifests, fixed 40-image demo set and 320-image held-out set |
| `results/` | Per-seed metrics, learning curves, noise, separability, plots, first RTL golden traces (`rtl_golden_vectors.*`) |
| `report/feasibility_report.md` | Readable summary of the study: setup, results, verdict (auto-generated) |
| `report/golden_vectors_format.md` | What the golden test vectors are and how to read the `.hex` file |

## Model contract (what the RTL must reproduce)

- Pixel `i = 4*row + col`; pixel 0 (top-left) is bit 0.
- Score s = b + Σ wᵢxᵢ. Predict 1 if s ≥ 0.
- When teaching, δ = label − prediction (prediction taken before the update). Each active weight and the bias change by δ, each saturating independently: weights clamp to [−8, 7], bias to [−32, 31].
- Inference never changes state. Reset sets everything to 0.
- The score lies in [−160, 143], so a 10-bit signed accumulator is enough.

Data: scikit-learn `load_digits` (UCI Optical Recognition of Handwritten Digits, Alpaydin & Kaynak 1998, CC BY 4.0).
