# Run v3.7: electrical closure 7, clock tree

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.6** | `"CTS_DISTANCE_BETWEEN_BUFFERS": 40`, `"CTS_BALANCE_LEVELS": true` |
| **Vulkos run** | `RUN_2026-11-29_15-54-05` |
| **Logbook** | [Section 7.7](../../5B2_logbook.md#77-run-v37-clock-tree) |

## Result: fanout violations 1 → 0, antenna violations 2 → 1

| Metric | v3.6 | **v3.7** |
|---|---:|---:|
| Standard cells | 1,425 | 1,432 |
| Standard-cell area / utilisation | 13,092.60 µm² / 79.38 % | 13,180.10 µm² / 79.91 % |
| Clock buffers (whole clock network) | 60 | 66 |
| Clock path depth (buffers from root to flip-flop) | 3 | 5 |
| Worst setup / hold slack | +72.40 / +0.106 ns | +72.64 / +0.106 ns |
| Power (typical / worst corner) | 422.5 / 493.9 µW | 429.8 / 502.4 µW |
| **Slew / fanout / capacitance violations** | 0 / 1 / 0 | **0 / 0 / 0** |
| DRC / LVS | 0 / 0 | 0 / 0 |
| **Antenna violations** | 2 | **1** |

**Remaining antenna violation** (`reports/antenna_summary.rpt`): `net139`, ending at pin `_0707_/A` on metal 3, has an antenna ratio of 426.9 against an allowed 400 (**1.07×**). The net is driven by `fanout139` (`buf_2`) and has exactly 6 loads, the fanout limit.

Jumper repair failed on this net at both the global-routing stage (3 violations found, 2 fixed with jumpers) and the detailed-routing stage (3 attempts).

![Layout](layout.png)

## Files

The same set as the other runs: `config.json`, `layout.png`, `reports/` (metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, antenna summary, CTS log, detailed-routing log, flow logs).
