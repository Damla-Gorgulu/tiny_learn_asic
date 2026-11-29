# Run v3.10: electrical closure 10, 30 % slew margin after global routing, antenna repair margin 0

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.9** | `"GRT_DESIGN_REPAIR_MAX_SLEW_PCT": 30` (default 10); `"DRT_ANTENNA_REPAIR_MARGIN": 0` (default 10) |
| **Vulkos run** | `RUN_2026-11-29_17-34-39` |
| **Logbook** | [Section 7.10](../../5B2_logbook.md#710-run-v310-30--slew-margin-after-global-routing-antenna-repair-margin-0) |

## Result: no effect, the layout is identical to v3.9

Every metric matches v3.9 exactly: 1,605 cells, 13 diodes, 42,954 µm of wire, +71.53 ns setup slack, 545.1 µW worst-corner power. The violations are the same too: **5 slew pins, 1 fanout violation**, and DRC/LVS/antenna 0/0/0. [`reports/metrics.json`](reports/metrics.json) is byte-for-byte the same as v3.9's.

**What the log shows** ([`reports/flow.log`](reports/flow.log)):
- **Slew margin, applied but no effect.** The repair after global routing now runs with `-slew_margin 30.0` (v3.9: 10.0). It found 1 slew violation, but it inserted no buffers and resized no cells. The re-routed design and the detailed routing are therefore the same as in v3.9.
- **Antenna margin, not applied.** The detailed-routing antenna repair still ran with `-ratio_margin 10`. It again found 12 violations and inserted 13 diodes. The config value `0` did not reach the command. A value of 0 is most likely treated as "not set" and replaced by the default.

Vulkos did not produce a zip for this run. The folder holds the config, the two SDCs, the metrics and the full run log.

## Files

`config.json`, `pnr_maxfanout5.sdc`, `signoff_maxfanout6.sdc`, `reports/metrics.json`, `reports/flow.log`.
