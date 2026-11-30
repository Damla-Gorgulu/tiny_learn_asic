# Run v3.13: clock period 20 ns (50 MHz)

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.12** | `"CLOCK_PERIOD": 20` (was 100). Everything else is identical. |
| **Vulkos runs** | `RUN_2026-11-30_12-19-33` (zip, reports below) and `RUN_2026-11-30_02-17-49` (no zip). The two runs gave identical metrics: all 324 values match. |
| **Logbook** | [Section 7.13](../../5B2_logbook.md#713-run-v313-clock-period-20-ns-50-mhz) |

## Result: 5× the clock frequency, still clean at all 9 corners

| Metric | v3.12 · 100 ns | **v3.13 · 20 ns** |
|---|---:|---:|
| Synthesised netlist | 789 cells, 9,914.51 µm² | **identical** |
| Standard cells | 1,637 | 1,641 |
| Standard-cell area / utilisation | 14,139.80 µm² / 85.73 % | 14,157.30 µm² / 85.84 % |
| Antenna diodes | 22 | 24 |
| Wire length (met5) | 46,782 µm (0) | 46,909 µm (0) |
| Worst setup slack (`max_ss_100C_1v60`) | +72.45 ns | **+7.32 ns** |
| Worst hold slack (`min_ff_n40C_1v95`) | +0.109 ns | +0.111 ns |
| Power (typical / worst corner) | 465.7 / 546.2 µW | **2,326.2 / 2,728.1 µW** (×5.0) |
| **Slew / fanout / capacitance violations** | 0 / 0 / 0 | **0 / 0 / 0** |
| Setup / hold violations | 0 / 0 | 0 / 0 |
| DRC / LVS / antenna | 0 / 0 / 0 | **0 / 0 / 0** |

**What changed** ([`reports/flow.log`](reports/flow.log)):
- **Synthesis is unaffected by the clock.** The netlist is cell-for-cell the same as v3.12 (789 cells, 9,914.51 µm²). Every difference comes from place-and-route.
- **No setup repair was needed.** Both timing-repair passes report "No setup violations found". The 174 hold buffers are the same as in v3.12, because hold does not depend on the clock period.
- **Electrical repairs as before.**
  - After placement ([`repair_design_post_placement.log`](reports/repair_design_post_placement.log)), 261 buffers were inserted in 78 nets (9 slew, 72 fanout violations).
  - After global routing ([`repair_design_post_routing.log`](reports/repair_design_post_routing.log)), 23 buffers were added: 19 wires were longer than 150 µm, plus 1 slew violation.
  - After detailed routing ([`detailed_routing.log`](reports/detailed_routing.log)), 19 nets broke the antenna rule. 24 diodes fixed them.
- **Power scales with frequency.** 5× the frequency gives 5.0× the power at both corners. Leakage is only 8 nW (typical) to 19 nW (worst corner), so almost all of the power is dynamic.

**Worst setup path** ([`worst_setup_path_max_ss.rpt`](reports/worst_setup_path_max_ss.rpt), slow corner):
- Register to register, `_1262_` (`index[0]`) → `_1315_` (a weight register).
- Data arrival time is 13.59 ns, of which 12.09 ns is data path and 1.50 ns is clock latency. The required time is 20.91 ns, giving **+7.32 ns** slack.
- This is the training update path. The weight index drives the weight-select decoder through a chain of fanout buffers (`and4bb`, `or4`, `or4b`). It then goes through the compare logic and a `mux2` into the weight register.
- **The same path already existed at 100 ns.** There it had about 87 ns of slack, but the STA report lists one path per endpoint: the worst one.
  - At 100 ns, the 20 ns input delay made the input-port paths into these registers the worst ones. For example, `uio_in[0]` → `_1315_` had +74.49 ns slack.
  - That is why the register-to-register slack in v3.12 (96.09 ns) came from a different, shorter path.
  - At 20 ns the input delay is only 4 ns, so this register-to-register path becomes the worst one.
- On this path alone, the shortest possible clock period at the slow corner is about 12.7 ns, roughly 79 MHz.

**Sign-off** ([`sta_summary_all_corners.rpt`](reports/sta_summary_all_corners.rpt), [`drc_lvs_antenna_summary.rpt`](reports/drc_lvs_antenna_summary.rpt), [`metrics.json`](reports/metrics.json)):
- 0 slew, fanout and capacitance violations at all 9 corners. The violator lists are empty.
- No setup or hold violations.
  - Worst setup slack is +7.32 ns at `max_ss_100C_1v60`; at the typical corner it is +12.35 ns.
  - Worst hold slack is +0.111 ns at `min_ff_n40C_1v95`.
- Magic DRC 0, LVS "circuits match uniquely", antenna 0, routing DRC 0.
- 0 µm of wire on met5.

![Layout](layout.png)

## Files

`config.json`, `pnr_maxfanout5.sdc`, `signoff_maxfanout6.sdc`, `layout.png`, and `reports/`:
- metrics and the all-corner timing summary;
- the worst setup path at the slow corner and the violator checks;
- power (typical and worst corner) and cell counts;
- the sign-off summary and antenna summaries (after global routing and final);
- repair logs (after placement and after global routing), the CTS log and the detailed-routing log;
- flow logs.
