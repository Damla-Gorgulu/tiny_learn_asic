# Run v3.11: electrical closure 11, buffer wires longer than 150 µm

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.10** | `"DESIGN_REPAIR_MAX_WIRE_LENGTH": 150`, `"GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH": 150` (default 0 = off); `"DRT_ANTENNA_REPAIR_MARGIN": 1` |
| **Vulkos run** | `RUN_2026-11-29_17-59-18` |
| **Logbook** | [Section 7.11](../../5B2_logbook.md#711-run-v311-buffer-wires-longer-than-150-µm) |

## Result: fanout violation gone, slew 5 → 2 pins (1 net, 16 ps over, worst corner only)

| Metric | v3.9 / v3.10 | **v3.11** |
|---|---:|---:|
| Standard cells | 1,605 | 1,618 |
| Standard-cell area / utilisation | 14,023.40 µm² / 85.03 % | 14,123.50 µm² / 85.63 % |
| Antenna diodes | 13 | **10** |
| Wire length (met5) | 42,954 µm (0) | 46,621 µm (0) |
| Worst setup / hold slack | +71.53 / +0.107 ns | +71.29 / +0.108 ns |
| Power (typical / worst corner) | 465.2 / 545.1 µW | 469.6 / 550.8 µW |
| **Slew / fanout / capacitance violations** | 5 / 1 / 0 | **2 / 0 / 0** |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

**What changed** ([`repair_design_post_routing.log`](reports/repair_design_post_routing.log)): the repair after global routing found 14 wires over 150 µm and inserted 15 buffers in 15 nets. This split `_0277_`, which had the worst slew, and `net210`, which had the fanout violation.
- After detailed routing, 9 pins broke the antenna rule, the same as in v3.9 ([`detailed_routing.log`](reports/detailed_routing.log)). This time the repair inserted 9 diodes, and a second pass added 1 more. No net ends up over the fanout limit of 6.
- The antenna repair still ran with `-ratio_margin 10`. `DRT_ANTENNA_REPAIR_MARGIN` does not reach this command at all, with 0 or with 1. The fix came from the shorter wires, not from the margin.

**Remaining violation** ([`drv_checks_max_ss_100C_1v60.rpt`](reports/drv_checks_max_ss_100C_1v60.rpt), only at `max_ss_100C_1v60`; the other 8 corners are clean):
- `_0765_/Y` → `wire44/A`, net `_0295_`: 0.766 ns against 0.75 ns.
- The driver `_0765_` is an `a2111oi_2`, an AND-OR-invert gate with 4 transistors in series on the pull-up, so its rising output is slow. It drives a 58 µm wire, which is too short to be split at 150 µm.
- Before detailed routing, the estimated rising slew was 0.587 ns. That is above the 30 % repair target of 0.525 ns, but the repair resized no cells and did not fix it.

![Layout](layout.png)

## Files

`config.json`, `pnr_maxfanout5.sdc`, `signoff_maxfanout6.sdc`, `layout.png`, and `reports/`: metrics, all-corner timing summary, violation list, power (typical and worst corner), cell counts, sign-off summary, antenna summaries (after global routing and final), repair logs (after placement and after global routing), CTS log, detailed-routing log, flow logs.
