# Golden vectors: Python → RTL test data

These files let the Verilog testbench [`tb/tb_v2_golden.v`](../../tb/tb_v2_golden.v) check that the chip learns **exactly** like the Python model.

They contain the 30 original teaching-demo trials from the feasibility study:
- each trial learns from 40 images for 20 shuffled passes
- then it classifies the 320 held-out images

For every step, the files record what the Python model computed: score, prediction, whether it updated, and the new weights and bias. The testbench feeds the same images to the chip and compares every value.

## Files

| File | Contents |
|---|---|
| `golden_vectors.mem` | All 30 trials: 33,631 lines (30 resets + 24,000 training + 9,600 test records + end marker) |
| `golden_vectors_smoke_seed0.mem` | Trial 0 only (1,122 lines), for a quick first test |
| `trial_metrics.csv`, `vector_summary.md` | Python accuracy for each trial; median balanced accuracy 84.6773 % |
| `golden_vector_manifest.json` | Full audit trail: seeds, training/test image IDs, the order of every pass, final weights per trial |
| `validation_report.json` | Output of the independent checker (`src/validate_rtl_vectors.py`) |

## Regenerate and check (from `python/`)

```sh
.venv/bin/python -m src.export_rtl_vectors          # writes this folder
.venv/bin/python src/validate_rtl_vectors.py --report golden_vectors/validation_report.json
```

**What the export checks.** It rebuilds each trial from the original seeds and confirms that:
- the training/test splits match `data/split_manifest.json`
- the final weights match the original training run
- every trial's accuracy matches `results/seed_results.csv`

If anything differs, the export stops with an error instead of writing files.

**What the checker does.** `validate_rtl_vectors.py` doesn't use the model code at all. It decodes every line and recomputes all scores, predictions, updates, weights and biases from scratch.

## Record format (one line = 128 bits = 32 hex digits)

| Bits | Field |
|---|---|
| 127:101 | Always 0 |
| 100:99 | Operation: 0 = TEST (inference), 1 = TRAIN, 2 = RESET (start of a new trial) |
| 98 | True label |
| 97:82 | 16-pixel image; top-left pixel is bit 0 |
| 81:72 | Score before any update (signed 10-bit) |
| 71 | Prediction before any update |
| 70 | 1 if the model updated (TRAIN and prediction wrong) |
| 69:64 | Bias after the step (signed 6-bit) |
| 63:0 | 16 weights after the step (signed 4-bit each); weight *i* in bits [4i+3 : 4i] |

Negative numbers use two's complement. The last line is all `f` and marks the end of the file.

## Using them in Vulkos

The testbench reads `tb/golden_vectors.mem` by default. In Vulkos:
1. Create `tb/golden_vectors.mem`.
2. Paste the smoke file into it first, to check that loading works.
3. Then paste the full file.

Locally, any path can be passed with `+VECTORS=<path>`.
