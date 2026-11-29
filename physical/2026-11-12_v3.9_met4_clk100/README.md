# Run v3.9: electrical closure 9, route on met1–met4 only, sign-off fanout limit 6

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.8** | `"RT_MAX_LAYER": "met4"`; `"SIGNOFF_SDC_FILE": "dir::signoff_maxfanout6.sdc"` (same constraints, `set_max_fanout 6`) |
| **Vulkos run** | `RUN_2026-11-29_17-00-36` |
| **Logbook** | [Section 7.9](../../5B2_logbook.md#79-run-v39-route-on-met1met4-only-sign-off-fanout-limit-6) |

## Result: no met5 left, antenna 0, but 5 slew pins and 1 fanout violation

| Metric | v3.8 | **v3.9** |
|---|---:|---:|
| Wire on met5 | 304 µm | **0 µm** |
| Standard cells | 1,611 | 1,605 |
| Standard-cell area / utilisation | 14,043.50 µm² / 85.15 % | 14,023.40 µm² / 85.03 % |
| Antenna diodes | 12 | 13 |
| Worst setup / hold slack | +71.88 / +0.107 ns | +71.53 / +0.107 ns |
| Power (typical / worst corner) | 463.5 / 542.8 µW | 465.2 / 545.1 µW |
| Sign-off fanout limit | 5 (PnR SDC) | **6** (own sign-off SDC) |
| **Slew / fanout / capacitance violations** | 0 / 1 / 0 | **5 / 1 / 0** |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

**Remaining violations** ([`drv_checks_max_ss_100C_1v60.rpt`](reports/drv_checks_max_ss_100C_1v60.rpt), slow corners only):
- **Fanout:** `fanout210/X` drives 7 pins against the limit of 6. It is the same net as in v3.7 and v3.8, ending at the OR gate `_0707_`. It has 5 logic loads plus 2 diodes (`ANTENNA_9`, `ANTENNA_10`).
- **Slew, net `_0277_`** (XNOR gate `_0747_` → `_1224_/A0`, `fanout73/A`): 0.966 ns against 0.75 ns.
- **Slew, net `_0295_`** (`_0765_` → `wire44/A`): 0.7503 ns, 0.3 ps over the limit.

Neither slew net was flagged before detailed routing. The post-routing repair ([`repair_design_post_routing.log`](reports/repair_design_post_routing.log)) changed nothing.

![Layout](layout.png)

## Files

`config.json`, `pnr_maxfanout5.sdc`, `signoff_maxfanout6.sdc`, `layout.png`, and `reports/`: metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, antenna summaries (after global routing and final), repair logs (after placement and after global routing), CTS log, detailed-routing log, flow logs.
