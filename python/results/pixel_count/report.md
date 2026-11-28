# TinyLearn versus active-pixel counting

## Main results

| Method | Median BA | Mean BA | Sample SD | Min | Max |
|---|---:|---:|---:|---:|---:|
| TinyLearn | 84.68% | 83.00% | 5.55% | 66.64% | 89.40% |
| Threshold | 67.95% | 66.21% | 5.88% | 40.73% | 69.17% |
| OnlineCount | 50.00% | 51.73% | 4.73% | 49.09% | 68.26% |
| Always0 | 50.00% | 50.00% | 0.00% | 50.00% | 50.00% |
| Always1 | 50.00% | 50.00% | 0.00% | 50.00% | 50.00% |

BA = balanced accuracy. All 30 original 40/320 source splits and saved states are unchanged. TinyLearn was **not retrained**. Every held-out prediction matches the original RTL vectors. The original 84.6772933271% median is reproduced.

## Protocol

The count-threshold baseline evaluates 36 training-only candidates: T = −1…16, both count ≤T and count ≥T predicting class 1. Ties choose ≤ first, then the lowest T. The threshold and direction are two fitted settings, not two continuous weights. No test scores influence selection. Constants have zero fitted parameters.

OnlineCount has two integer parameters, INT4 a [−8,7] and INT6 b [−32,31], initially zero. On each pre-update mistake, delta=label−prediction, a=clip(a+delta×count), b=clip(b+delta), learning rate 1. The tie rule is ≥0 →1. All 800 ordered presentations are taken from the original manifest. Its parameter precision matches TinyLearn, but its aggregate-feature update scale differs from each binary weight update. This convention was fixed before evaluation; a weak OnlineCount result does not discredit the training-optimized threshold baseline.

Per-trial CSV includes accuracy, BA, class-wise precision/recall, confusion counts (positive class is digit 1), updates and parameter counts. Undefined precision for unpredicted classes is reported as 0. Threshold fitting has no online update count. Original preprocessing remains mean 2×2 pooling, threshold ≥8, row-major.

Descriptive full-dataset mean active counts are 4.685 for digit 0 and 5.434 for digit 1: the initial expectation that zeros necessarily have more active pixels does not hold after this preprocessing. Selection frequencies are in `threshold_selection_counts.csv`. OnlineCount attempted 469 clipped shared-weight updates across 24,000 presentations; its coarse, count-scaled updates are a substantial constraint, not a tuned best count learner.

## Paired differences (TinyLearn minus baseline)

| Baseline | Mean pp | Median pp | Better / worse / equal | Bootstrap 95% CI, mean pp | Wilcoxon p |
|---|---:|---:|---:|---:|---:|
| Threshold | 16.789 | 17.513 | 28/2/0 | [14.236, 19.216] | 2.3534e-06 |
| OnlineCount | 31.270 | 32.540 | 30/0/0 | [28.759, 33.451] | 1.7344e-06 |
| Always0 | 33.000 | 34.677 | 30/0/0 | [30.880, 34.788] | 1.7333e-06 |
| Always1 | 33.000 | 34.677 | 30/0/0 | [30.880, 34.788] | 1.7333e-06 |

Bootstrap: 20,000 paired resamples of the 30 trial differences, seed 44000, percentile interval. Wilcoxon: two-sided signed-rank, zero differences removed, normal approximation with tie handling, no continuity correction; differences rounded to 12 decimal percentage points before ranking. The test assumes independent, symmetrically distributed differences for its usual interpretation. Repeated subsets reuse source images and writers are not separated. These intervals and unadjusted p-values describe conditional split/order variability on this dataset; they are **not** evidence from 30 independent handwriting populations. Threshold is the primary comparison; other comparisons are secondary and no multiplicity-adjusted claims are made. [SciPy assumptions](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html).

## Equal-count subsets

For each trial, include all held-out samples whose active count occurs in both true classes in that trial. This is a diagnostic test-label-defined subset, never used to select a classifier. It is not forcibly balanced within each count bin. Thus count can still exploit differing class frequencies across bins; equal counts in a pair guarantee identical count predictions, not 50% BA on the whole subset.

| Method | Median subset BA | Mean subset BA |
|---|---:|---:|
| TinyLearn | 84.62% | 83.03% |
| Threshold | 68.06% | 66.28% |
| OnlineCount | 50.00% | 51.78% |
| Always0 | 50.00% | 50.00% |
| Always1 | 50.00% | 50.00% |

Subset counts across trials: digit 0 157–158; digit 1 161–162. Total appearances 9551/9600 (reused sources, not unique images). `count_overlap.csv` provides every count bin and class count; `equal_count_results.csv` gives exact per-trial denominators.

The image gallery uses predeclared seed 0 and the lowest source ID of each class at **every** shared count, with no correctness-based filtering. Labels and both predictions are shown, including failures.

## Permutation and weights

Independent position permutations use seed 43000+trial seed in held-out source order. TinyLearn changed 4693/9600 predictions. Mean BA changes from 83.00% to 50.38%, a mean loss of 32.62 pp; median permuted BA 50.10%. All count-based and constant predictions are bit-identical before/after permutation. This is a distribution-shift diagnostic: altered images may no longer represent the labelled digit.

All 30/30 learned weight arrays are nonuniform. Mean within-trial spatial weight SD is 2.946; correlation of mean weight with empirical digit-1-minus-digit-0 pixel activation rate is 0.839. The mean map has positive central pixels in the middle two rows and negative top/bottom central pixels, consistent with central strokes favouring 1 and top/bottom structure favouring 0. Several outer pixels remain zero. It is plainly not a uniform negative count weight. This is descriptive, with no independent per-pixel significance claim. Heatmaps use blue for positive/1, red for negative/0, centered at zero. SD uses a separate nonnegative colour scale. Activation differences use the full dataset only for interpretation, not training or tuning.

## Exploratory alternative pairs

| Pair (class 0 / class 1) | TinyLearn median BA | Threshold median BA | Mean paired advantage pp |
|---|---:|---:|---:|
| 3/8 | 92.14% | 72.37% | 19.33 |
| 4/9 | 96.42% | 66.61% | 30.63 |
| 0/8 | 84.64% | 74.38% | 8.81 |

All three proposed pairs were evaluated, not selected by a high-scoring trial: same pooling, hardware model, 30 subset/order seeds, 20+20 training sources and 20 epochs; remaining sample count varies with class totals. These are explicitly exploratory comparisons on reused public data. A chosen new benchmark needs a fresh external held-out evaluation; this table is not an unbiased estimate after pair selection.

## Midterm interpretation: five questions

1. **How well does counting work?** Training-selected count thresholds achieve 67.95% median and 66.21% mean held-out BA. TinyLearn achieves 84.68% median. Compare paired differences, not only differences of these medians.
2. **Is the advantage meaningful?** TinyLearn's paired mean advantage is 16.79 pp (median 17.51 pp); it wins 28/30 trials and loses 2/30. This is a substantial advantage on this fixed dataset, supported by the conditional signed-rank test and bootstrap interval, rather than a marginal numerical improvement. The two losses and variable performance still matter. The conditional p-value alone cannot establish broad handwriting superiority.
3. **Is spatial information used?** Nonuniform weights and changed predictions establish position dependence. The 32.62 pp mean drop under count-preserving permutation tests whether original positions helped; the equal-count subset and paired comparison assess whether this buys a useful advantage over counting. Together, the large count-baseline advantage, retained equal-count performance and collapse toward chance under permutation support useful spatial discrimination on this dataset, beyond position dependence alone.
4. **Is there still a hardware contribution if performance is similar?** Yes: programmable on-chip, mistake-driven learning and bit-exact implementation are distinct engineering contributions. A competitive count heuristic would weaken an accuracy-based motivation for 16 spatial weights, not erase the training implementation. No count-baseline area/power advantage has been measured here; a physical comparison would require its own RTL implementation and flow.
5. **Would another pair be stronger?** The strongest exploratory mean spatial advantage is for **4/9**: TinyLearn median BA 96.42% versus threshold 66.61%, with 30.63 pp mean paired advantage. This suggests a follow-up spatial benchmark, not an inherently harder task, and requires fresh confirmation. The exploratory table quantifies both attainable accuracy and advantage over counting. A candidate should have a useful accuracy level and a consistent spatial-model advantage, not merely low count accuracy. The same 16-bit representation and update rule need no classifier-architecture change, but labels/presentation data change. Any primary benchmark recommendation remains provisional pending fresh evaluation.

## Reproduce

`python -m src.pixel_count_study` writes only this separate study directory. Use `--output PATH` for a fresh copy; `--skip-exploratory` omits alternative pairs. Original source data, study results, reports and RTL vectors are hash-checked before and after execution. `provenance.json` records hashes, versions and predeclared conventions.
