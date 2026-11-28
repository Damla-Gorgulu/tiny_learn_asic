# Run v2: inference + on-chip training

| | |
|---|---|
| **Design** | [`rtl/v2_training/tt_um_tinylearn.v`](../../rtl/v2_training/tt_um_tinylearn.v) |
| **Testbench** | [`tb/tb_v2_training.v`](../../tb/tb_v2_training.v): 23/23 transactions pass ([`simulation.log`](simulation.log)) |
| **Config** | [`config.json`](config.json): identical to v1 (default Vulkos Tiny Tapeout config) |
| **Original run** | 30 Oct 2026 |
| **Replicated run** | Vulkos `RUN_2026-11-28_22-13-57`; all metrics identical to the original |
| **Logbook** | [Section 3](../../5B2_logbook.md#3-on-chip-training-rtl-and-physical-run-v2) |

## Result

The trainable design still fits one Tiny Tapeout tile. It passes DRC, LVS and antenna checks and has no timing violations. Slew violations rose from 115 to 166. The single clock-root fanout violation is unchanged.

| Metric | v1 inference | **v2 training** | Change |
|---|---:|---:|---:|
| Clock period | 100 ns | 100 ns | — |
| Standard cells (after place & route) | 910 | **1,009** | +99 (+10.9 %) |
| Standard-cell area | 8,784.68 µm² | **9,854.45 µm²** | +1,069.77 µm² (+12.18 %) |
| **Core utilisation** | 53.26 % | **59.75 %** | +6.49 points |
| Cells / area after synthesis only | 481 / 6,474.96 µm² | 564 / 7,427.12 µm² | +83 / +14.7 % |
| Flip-flops | 111 | 116 | +5 |
| Worst setup slack | +70.53 ns | +72.57 ns | +2.04 ns |
| Worst hold slack | +0.136 ns | +0.116 ns | −0.020 ns |
| Power, typical corner (`nom_tt_025C_1v80`) | 227.9 µW | 311.3 µW | +37 % |
| Power, worst corner (`max_ff_n40C_1v95`) | 268.9 µW | 366.3 µW | +36 % |
| Wire length | 20,751 µm | 22,716 µm | +9.5 % |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 | — |
| Max slew violations | 115 | **166** | +51 |
| Max fanout violations | 1 | 1 | — |

**Where the 1,009 cells come from.** Synthesis produces 564 logic cells. Place and route adds:
- 99 hold-fixing delay cells
- 72 fanout delay buffers (`clkdlybuf4s25_1`)
- 34 clock-tree buffers
- 19 other buffers
- 16 tie cells

**Violations.**
- **Slew (166 pins).** These come from 15 nets, all driven by weak `clkdlybuf4s25_1` fanout buffers. The nets carry the pixel counter (`index`), the state register, the reset input, and decoded control signals feeding the weight-register multiplexers. The violations appear only at the slow `ss_100C_1v60` corners. The worst is 1.18 ns against the 0.75 ns limit.
- **Fanout (1).** The root clock buffer `clkbuf_0_clk` drives 16 branches; the limit is 10.

![Layout](layout.png)

## Files in this folder

| File | Contents |
|---|---|
| `config.json` | Exact configuration used for this run |
| `simulation.log` | Testbench output (23 PASS lines) |
| `layout.png` | Rendered final layout |
| `reports/metrics.json`, `metrics.csv` | Every metric reported by LibreLane |
| `reports/sta_summary_all_corners.rpt` | Setup/hold slack and violation counts for all 9 timing corners |
| `reports/drv_checks_max_ss_100C_1v60.rpt` | List of every slew/fanout violation at the worst corner |
| `reports/power_nom_tt_025C_1v80.rpt`, `power_max_ff_n40C_1v95.rpt` | Power breakdown, typical and worst corner |
| `reports/synthesis_cell_stats.rpt` | Cells and area straight after synthesis |
| `reports/final_cell_counts.rpt` | Cells by type after place and route |
| `reports/drc_lvs_antenna_summary.rpt` | Sign-off check summary |
| `reports/flow.log`, `warning.log` | Full flow log and all warnings |
