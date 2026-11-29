# Run v3.5: electrical closure 5, slew margin 30 %

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.4** | `"DESIGN_REPAIR_MAX_SLEW_PCT": 30` (default 20) |
| **Vulkos run** | `RUN_2026-11-29_15-18-11` |
| **Logbook** | [Section 7.5](../../5B2_logbook.md#75-run-v35-slew-margin-30-) |

## Result: slew violations 6 → 0; fanout violations 1 → 3

| Metric | v3.4 | **v3.5** |
|---|---:|---:|
| Standard cells | 1,421 | 1,427 |
| Standard-cell area / utilisation | 13,055.00 µm² / 79.15 % | 13,097.60 µm² / 79.41 % |
| Worst setup / hold slack | +72.54 / +0.107 ns | +72.36 / +0.106 ns |
| Power (typical / worst corner) | — / 493.1 µW | 422.6 / 493.9 µW |
| Wire length | 33,975 µm | 34,078 µm |
| **Slew violations** | 6 | **0** (all 9 corners) |
| **Fanout violations** | 1 | **3** |
| Capacitance violations | 0 | 0 |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

**What the repair did.** The post-placement repair inserted 161 buffers in 55 nets and resized 2 cells (v3.4: 157 buffers, 0 resized). That is +4 buffers and +2 upsized gates, all of it aimed at the nets that were marginal.

**The 3 fanout violations:**
- `clkbuf_0_clk`: the clock root drives 16 branches, as in every run so far.
- `fanout139`, `fanout141` (`buf_2`): each drives **7** pins against the limit of 6. Each net has 6 logic loads plus 1 **antenna diode** (`ANTENNA_1`, `ANTENNA_2`). The detailed router inserted these diodes to fix 2 antenna violations (see `reports/detailed_routing.log`: "Found 2 net violations … Inserted 2 diodes").

![Layout](layout.png)

## Files

The same set as the other runs: `config.json`, `layout.png`, and `reports/` (metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, post-placement repair log, detailed-routing log, flow logs).
