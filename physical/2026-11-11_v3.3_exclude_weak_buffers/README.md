# Run v3.3: electrical closure 3, exclude weak buffer cells

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.2** | `EXTRA_EXCLUDED_CELLS`: `clkdlybuf*`, `dlygate*`, `dlymetal*`, `clkinvlp*`, `lpflow*`, `buf_1`, `clkbuf_1` |
| **Vulkos run** | `RUN_2026-11-28_23-56-53` |
| **Logbook** | [Section 7.3](../../5B2_logbook.md#73-run-v33-exclude-weak-buffer-cells) |

## Result: slew violations 75 → 6, with less area and power

| Metric | v3.2 | **v3.3** |
|---|---:|---:|
| Standard cells | 1,380 | 1,421 |
| Standard-cell area | 14,358.80 µm² | **13,055.00 µm²** |
| Utilisation | 87.06 % | **79.15 %** |
| Worst setup / hold slack | +69.69 / +0.134 ns | +72.54 / +0.107 ns |
| Power (typical / worst corner) | 464.6 / 547.8 µW | **421.7 / 493.0 µW** |
| Wire length | 41,300 µm | 33,949 µm |
| Slew violations (worst corner) | 75 | **6** (0 at the typical corner) |
| Fanout violations | 1 | 1 (clock root, 16 > 6) |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

**What changed in the cells.** No delay cells are left in the netlist.
- The 17 input buffers are now `buf_2` (previously `clkdlybuf4s25_1`).
- The 157 repair buffers are normal buffers.
- The 174 hold-fix cells are now `buf_2`/`clkbuf_2` instead of 133 `dlygate4sd3_1`.

There are more cells than in v3.2, but they are much smaller, so the total area fell by 1,304 µm².

**Remaining violations.**
- **Slew (6 pins on 2 nets).** The nets are driven by logic gates: a `a2111oi_2` (AND-OR-INVERT) gate and a `nor4_2` (4-input NOR) gate. Each drives a long wire through a small buffer the flow inserted (`wire35`, `max_cap59`). The worst is 0.83 ns against the 0.75 ns limit.
- **Fanout (1).** The clock root `clkbuf_0_clk` still drives 16 branches.

## Files

The same set as the other runs: `config.json`, `layout.png`, `reports/` (metrics, all-corner timing summary, violation list, power, cell counts, sign-off summary, post-placement repair log, flow logs).
