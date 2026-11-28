# Pixel-count baseline study

Asks whether the chip is really using **where** pixels are, or could be replaced by simply **counting** how many pixels are on.

Run from `python/`: `.venv/bin/python -m src.pixel_count_study` (under a minute). The chip model is not retrained: the study reuses the 30 trained states from the golden vectors and checks that every prediction matches them.

| File | Contents |
|---|---|
| `summary.csv`, `per_trial.csv` | Balanced accuracy of the chip model and each baseline, per trial |
| `paired_differences.csv`, `paired_statistics.csv` | Chip minus baseline for each trial, with bootstrap interval and Wilcoxon test |
| `equal_count_results.csv` | Accuracy on test images whose pixel count appears in both classes |
| `permutation_results.csv` | Accuracy after shuffling pixel positions (same count, different layout) |
| `weights.csv`, `spatial_summary.csv` | Learned weights per trial and their spatial pattern |
| `exploratory_*` | The same comparison for other digit pairs (3/8, 4/9, 0/8) |
| `report.md` | Full auto-generated report with all definitions |
| `plots/` | Figures |

A plain summary is in the logbook, section 5.
