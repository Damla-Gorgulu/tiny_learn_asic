# Run v3.6: electrical closure 6, antenna repair with jumpers only

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.5** | `"GRT_ANTENNA_REPAIR_JUMPER_ONLY": true`, `"DRT_ANTENNA_REPAIR_JUMPER_ONLY": true` |
| **Vulkos run** | `RUN_2026-11-29_15-36-36` |
| **Logbook** | [Section 7.6](../../5B2_logbook.md#76-run-v36-antenna-repair-with-jumpers-only) |

## Result: fanout violations 3 → 1, but 2 antenna violations remain

| Metric | v3.5 | **v3.6** |
|---|---:|---:|
| Standard cells | 1,427 | 1,425 |
| Standard-cell area / utilisation | 13,097.60 µm² / 79.41 % | 13,092.60 µm² / 79.38 % |
| Worst setup / hold slack | +72.36 / +0.106 ns | +72.40 / +0.106 ns |
| Power (typical / worst corner) | 422.6 / 493.9 µW | 422.5 / 493.9 µW |
| Slew violations | 0 | 0 |
| **Fanout violations** | 3 | **1** (clock root only) |
| Antenna diodes inserted | 2 | 0 |
| DRC / LVS | 0 / 0 | 0 / 0 |
| **Antenna violations** | 0 | **2 nets / 2 pins** |

**The 2 antenna violations** (from `reports/antenna_summary.rpt`) are on the same two nets that received diodes in v3.5. Both end at inputs of the same 4-input OR gate `_0707_`, on metal 3.

| Net | Pin | Antenna ratio (actual / allowed) | |
|---|---|---:|---:|
| `net141` | `_0707_/B` | 1,212.3 / 400 | **3.03×** |
| `net139` | `_0707_/A` | 453.5 / 400 | 1.13× |

The detailed router ran 3 jumper-only repair iterations (`reports/detailed_routing.log`). Each one reported the same 2 violations, so no jumper could fix them.

![Layout](layout.png)

## Files

The same set as the other runs: `config.json`, `layout.png`, and `reports/` (metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, antenna summary, detailed-routing log, flow logs).
