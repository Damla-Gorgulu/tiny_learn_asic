# Run v3.8: electrical closure 8, fanout 5 in place-and-route, diodes allowed

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.7** | `"PNR_SDC_FILE": "dir::pnr_maxfanout5.sdc"` (same constraints as the default, with `set_max_fanout 5`), `"DRT_ANTENNA_REPAIR_JUMPER_ONLY": false` |
| **Vulkos run** | `RUN_2026-11-29_16-45-29` |
| **Logbook** | [Section 7.8](../../5B2_logbook.md#78-run-v38-fanout-5-in-place-and-route-diodes-allowed) |

## Result: antenna violations 1 → 0, but fanout violations 0 → 1

| Metric | v3.7 | **v3.8** |
|---|---:|---:|
| Standard cells | 1,432 | 1,611 |
| Standard-cell area / utilisation | 13,180.10 µm² / 79.91 % | 14,043.50 µm² / **85.15 %** |
| Repair buffers (fanout, slew, hold) | 353 | 457 |
| Clock buffers (incl. dummy loads) | 66 | 129 |
| Wire length | 34,303 µm | 42,948 µm |
| Worst setup / hold slack | +72.64 / +0.106 ns | +71.88 / +0.107 ns |
| Power (typical / worst corner) | 429.8 / 502.4 µW | 463.5 / 542.8 µW |
| Slew / fanout / capacitance violations | 0 / 0 / 0 | 0 / **1** / 0 |
| DRC / LVS | 0 / 0 | 0 / 0 |
| **Antenna violations** | 1 | **0** |

**Antenna repair** ([`detailed_routing.log`](reports/detailed_routing.log)): after detailed routing the check found 8 nets (9 pins) over the limit. Diode repair inserted 12 diodes, and the final check ([`antenna_summary.rpt`](reports/antenna_summary.rpt)) is empty.

**Remaining fanout violation** ([`drv_checks_max_ss_100C_1v60.rpt`](reports/drv_checks_max_ss_100C_1v60.rpt)): `fanout214/X` drives 7 pins against a limit of **5**.
- `net214` has 5 logic loads, the most the repair allows. It is the same net that was `net139` in v3.7 (it ends at the OR gate `_0707_`).
- It had **two** antenna violations: one on `via4` at `_0707_/A`, one on metal 3 at `_0724_/B`. The repair adds one diode per violating pin, so it received two diodes (`ANTENNA_7`, `ANTENNA_8`): 5 + 2 = 7.
- The limit shown is 5, not 6: with no `SIGNOFF_SDC_FILE` set, LibreLane signs off with the place-and-route SDC too. Even against 6, 7 loads would still fail.

![Layout](layout.png)

## Files

`config.json`, `pnr_maxfanout5.sdc`, `layout.png`, and `reports/`: metrics, all-corner timing summary, violation list, power (typical and worst corner), cell counts, sign-off summary, antenna summaries (after global routing and final), post-placement repair log, CTS log, detailed-routing log, flow logs.
