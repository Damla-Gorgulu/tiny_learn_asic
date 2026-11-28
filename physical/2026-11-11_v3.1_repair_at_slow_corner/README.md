# Run v3.1: electrical closure 1, repair at the slow corner

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3** | `"pdk::sky130A": { "DEFAULT_CORNER": "max_ss_100C_1v60" }` |
| **Vulkos run** | `RUN_2026-11-28_23-24-49` |
| **Logbook** | [Section 7.1](../../5B2_logbook.md#71-run-v31-repair-at-the-slow-corner) |

## Result: no effect

| Metric | v3 | **v3.1** |
|---|---:|---:|
| Standard cells | 1,306 | 1,306 |
| Standard-cell area | 13,541.70 µm² | 13,541.70 µm² |
| Utilisation | 82.10 % | 82.10 % |
| Worst setup / hold slack | +72.88 / +0.108 ns | +72.88 / +0.106 ns |
| Power (typical / worst corner) | 433.4 / 509.5 µW | 433.4 / 509.5 µW |
| Slew violations (worst corner) | 214 | **214** |
| Fanout violations | 1 | **1** |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

The post-placement repair did exactly the same work in both runs (see [`reports/repair_design_post_placement.log`](reports/repair_design_post_placement.log)):
- It found 13 slew and 24 fanout violations.
- It inserted 81 buffers in 34 nets and resized 3 cells.
- It left 0 violations remaining.

It already loads all 9 timing corners, so the default-corner setting does not change what it repairs.

## Files

The same set as the other runs: `config.json`, `layout.png`, and `reports/` (metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, logs). This run also includes the post-placement repair log.
