# Run v1 — inference-only baseline

| | |
|---|---|
| **Design** | [`rtl/v1_inference/tt_um_tinylearn.v`](../../rtl/v1_inference/tt_um_tinylearn.v) |
| **Testbench** | [`tb/tb_v1_inference.v`](../../tb/tb_v1_inference.v): 8/8 cases pass ([`simulation.log`](simulation.log)) |
| **Config** | [`config.json`](config.json): unmodified default Vulkos Tiny Tapeout config |
| **Original run** | 28 Oct 2026 |
| **Replicated run** | Vulkos `RUN_2026-11-28_21-18-01`; all metrics identical to the original |
| **Logbook** | [Section 2](../../5B2_logbook.md#2-inference-only-rtl-and-first-physical-run-v1) |

## Result

The design fits one Tiny Tapeout tile and passes DRC, LVS and antenna checks with no timing violations. Two electrical-rule warnings remain: 115 slew violations and 1 fanout violation.

| Metric | Value |
|---|---|
| Standard cells (after place & route) | 910 |
| Standard-cell area | 8,784.68 µm² |
| Core area (fixed by the 1×1 tile) | 16,493.3 µm² |
| **Core utilisation** | **53.26 %** |
| Cells / area after synthesis only | 481 cells / 6,474.96 µm² (45 % of it flip-flops) |
| Flip-flops | 111 |
| Clock | 100 ns (10 MHz) |
| Worst setup slack (all corners) | +70.53 ns |
| Worst hold slack (all corners) | +0.136 ns |
| Total power, typical corner (`nom_tt_025C_1v80`) | 227.9 µW |
| Total power, worst corner (`max_ff_n40C_1v95`, the value in `metrics.json`) | 268.9 µW |
| Wire length | 20,751 µm |
| DRC / LVS / antenna | 0 / 0 / 0 |
| Max slew violations | 115 (slow `ss_100C_1v60` corners only) |
| Max fanout violations | 1 (`clkbuf_0_clk` drives 16 loads; limit 10) |
| Max capacitance violations | 0 |

**Where the 910 cells come from.** Synthesis produces 481 logic cells. Place and route adds the rest:
- 107 hold-fixing delay cells
- 54 fanout/input buffers
- 38 clock-tree buffers
- 17 tie cells

![Layout](layout.png)

## Files in this folder

| File | Contents |
|---|---|
| `config.json` | Exact configuration used for this run |
| `simulation.log` | Testbench output (8 PASS lines) |
| `layout.png` | Rendered final layout |
| `reports/metrics.json`, `metrics.csv` | Every metric reported by LibreLane |
| `reports/sta_summary_all_corners.rpt` | Setup/hold slack and violation counts for all 9 timing corners |
| `reports/drv_checks_max_ss_100C_1v60.rpt` | List of every slew/fanout violation at the worst corner |
| `reports/power_nom_tt_025C_1v80.rpt`, `power_max_ff_n40C_1v95.rpt` | Power breakdown, typical and worst corner |
| `reports/synthesis_cell_stats.rpt` | Cells and area straight after synthesis |
| `reports/final_cell_counts.rpt` | Cells by type after place and route |
| `reports/drc_lvs_antenna_summary.rpt` | Sign-off check summary |
| `reports/flow.log`, `warning.log` | Full flow log and all warnings |

The GDS layout and intermediate step folders are not stored, to keep the repository small. They can be regenerated from `config.json` and the RTL.
