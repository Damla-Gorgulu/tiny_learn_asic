# Run v3.12: electrical closure 12, no small a2111oi gates (closure reached)

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.11** | `EXTRA_EXCLUDED_CELLS` + `a2111oi_0`, `a2111oi_1`, `a2111oi_2`; `DRT_ANTENNA_REPAIR_MARGIN` removed (it had no effect) |
| **Vulkos run** | `RUN_2026-11-29_21-33-36` |
| **Logbook** | [Section 7.12](../../5B2_logbook.md#712-run-v312-no-small-a2111oi-gates) |

## Result: all violations cleared, every check passes at all 9 corners

| Metric | v3.11 | **v3.12** |
|---|---:|---:|
| Standard cells | 1,618 | 1,637 |
| Standard-cell area / utilisation | 14,123.50 µm² / 85.63 % | 14,139.80 µm² / 85.73 % |
| Antenna diodes | 10 | 22 |
| Wire length (met5) | 46,621 µm (0) | 46,782 µm (0) |
| Worst setup / hold slack | +71.29 / +0.108 ns | **+72.45 / +0.109 ns** |
| Power (typical / worst corner) | 469.6 / 550.8 µW | 465.7 / 546.2 µW |
| **Slew / fanout / capacitance violations** | 2 / 0 / 0 | **0 / 0 / 0** |
| Setup / hold violations | 0 / 0 | 0 / 0 |
| DRC / LVS / antenna | 0 / 0 / 0 | **0 / 0 / 0** |

**What changed.**
- With the small `a2111oi` sizes excluded, synthesis did not switch to `a2111oi_4`. Instead it mapped that logic to other gates: one `a2111o_2`, which has its own output stage and so drives strongly, plus simpler gates. The final netlist contains no `a2111oi` at all.
- The synthesised area hardly changed: 9,915 µm² against 9,903 µm².
- The weak driver that stayed over the slew limit in v3.9 and v3.11 is gone.
- **The other settings still do their job.**
  - The repair after placement fixed 9 slew and 72 fanout violations.
  - The repair after global routing buffered 18 wires over 150 µm.
  - After detailed routing, 21 pins broke the antenna rule. 22 diodes fixed them, and no net goes over the fanout limit of 6.
- The `nor4` gates in the netlist (4 × `nor4_2`, 2 × `nor4b_2`, 1 × `nor4b_1`) cause no violations.
- The net names differ from v3.11 because the netlist changed.

**Sign-off** ([`sta_summary_all_corners.rpt`](reports/sta_summary_all_corners.rpt), [`drv_checks_max_ss_100C_1v60.rpt`](reports/drv_checks_max_ss_100C_1v60.rpt), [`drc_lvs_antenna_summary.rpt`](reports/drc_lvs_antenna_summary.rpt)):
- 0 slew, fanout and capacitance violations at all 9 corners.
- No setup or hold violations. The worst slacks are +72.45 ns setup at `max_ss_100C_1v60` and +0.109 ns hold at `min_ff_n40C_1v95`.
- Magic DRC 0, LVS "circuits match uniquely", antenna 0, routing DRC 0.
- 0 µm of wire on met5, so the layout meets the Tiny Tapeout layer rule.

This configuration is the closure baseline for the clock-period study.

![Layout](layout.png)

## Files

`config.json`, `pnr_maxfanout5.sdc`, `signoff_maxfanout6.sdc`, `layout.png`, and `reports/`: metrics, all-corner timing summary, violation list, power (typical and worst corner), cell counts, sign-off summary, antenna summaries (after global routing and final), repair logs (after placement and after global routing), CTS log, detailed-routing log, flow logs.
