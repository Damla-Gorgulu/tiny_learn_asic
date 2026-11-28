# Run v3.2: electrical closure 2, max fanout 6

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.1** | `"MAX_FANOUT_CONSTRAINT": 6` added to the `pdk::sky130A` block (default 10) |
| **Vulkos run** | `RUN_2026-11-28_23-33-24` |
| **Logbook** | [Section 7.2](../../5B2_logbook.md#72-run-v32-max-fanout-6) |

## Result: slew violations 214 → 75

| Metric | v3.1 | **v3.2** |
|---|---:|---:|
| Standard cells | 1,306 | **1,380** |
| Standard-cell area | 13,541.70 µm² | **14,358.80 µm²** |
| Utilisation | 82.10 % | **87.06 %** |
| Worst setup / hold slack | +72.88 / +0.106 ns | +69.69 / +0.134 ns |
| Power (typical / worst corner) | 433.4 / 509.5 µW | 464.6 / 547.8 µW |
| Wire length | 33,287 µm | 41,300 µm |
| Slew violations (worst corner) | 214 | **75** (0 at the typical corner) |
| Fanout violations | 1 (16 > 10) | 1 (16 > 6) |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

**Post-placement repair** ([log](reports/repair_design_post_placement.log)): it found 10 slew and 49 fanout violations, and inserted **157 buffers in 55 nets** (v3.1: 81 in 34). That is +15.3 % area.

**Remaining violations.** The 75 slew violations come from 10 nets, **all driven by the weak delay cell `clkdlybuf4s25_1`**. The design now contains 169 of these cells (v3.1: 74). The nets carry:
- the `ui_in` data inputs
- the stored label
- internal decode signals

The fanout violation is still the clock root `clkbuf_0_clk`, which drives 16 branches.

## Files

The same set as the other runs: `config.json`, `layout.png`, `reports/` (metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, post-placement repair log, flow logs).
