# Run v3: on-chip 8×8 preprocessing + inference + training

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) |
| **Testbench** | [`tb/tb_v3_preprocess.v`](../../tb/tb_v3_preprocess.v): 10/10 checks pass in Vulkos ([`simulation.log`](simulation.log)) |
| **Config** | [`config.json`](config.json): identical to v1 and v2 (default Vulkos Tiny Tapeout config) |
| **Original run** | 6 Nov 2026 |
| **Replicated run** | Vulkos `RUN_2026-11-28_23-11-06`; all metrics identical to the original |
| **Logbook** | [Section 6](../../5B2_logbook.md#6-on-chip-preprocessing-rtl-and-physical-run-v3) |

## Result

The full design still fits one tile and passes DRC, LVS and antenna checks with no timing violations. Utilisation is now high, at 82.10 %. Slew violations rose to 214, and for the first time some appear at the typical corner too.

| Metric | v2 training | **v3 preprocessing** | Change |
|---|---:|---:|---:|
| Clock period | 100 ns | 100 ns | — |
| Standard cells (after place & route) | 1,009 | **1,306** | +297 (+29.4 %) |
| Standard-cell area | 9,854.45 µm² | **13,541.70 µm²** | +3,687.25 µm² (+37.4 %) |
| **Core utilisation** | 59.75 % | **82.10 %** | +22.35 points |
| Cells / area after synthesis only | 564 / 7,427.12 µm² | 788 / 9,903.25 µm² | +224 / +33.3 % |
| Flip-flops | 116 | 152 | +36 |
| Worst setup slack | +72.57 ns | +72.88 ns | +0.31 ns |
| Worst hold slack | +0.116 ns | +0.108 ns | −0.008 ns |
| Power, typical corner (`nom_tt_025C_1v80`) | 311.3 µW | 433.4 µW | +39 % |
| Power, worst corner (`max_ff_n40C_1v95`) | 366.3 µW | 509.5 µW | +39 % |
| Wire length | 22,716 µm | 33,305 µm | +46.6 % |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 | — |
| Max slew violations | 166 | **214** (11 of them also at the typical corner) | +48 |
| Max fanout violations | 1 | 1 | — |

**Where the 1,306 cells come from.** Synthesis produces 788 logic cells. Place and route adds:
- 136 hold-fixing delay cells
- 74 fanout delay buffers (`clkdlybuf4s25_1`)
- about 65 clock-tree and other clock buffers
- 22 other buffers
- 16 tie cells

**Violations.**
- **Slew (214 pins).** These come from 20 nets:
  - two grayscale input pins (`ui_in[3]`, `ui_in[4]`)
  - the pixel counter and state bits
  - the preprocessing output index
  - decoded control signals feeding the weight and pixel registers

  Most are driven by weak `clkdlybuf4s25_1` buffers. The worst is 1.26 ns against the 0.75 ns limit. 11 pins now also fail, narrowly (0.752 ns), at the typical corner.
- **Fanout (1).** The root clock buffer `clkbuf_0_clk` drives 16 branches; the limit is 10.

![Layout](layout.png)

## Files in this folder

| File | Contents |
|---|---|
| `config.json` | Exact configuration used for this run |
| `simulation.log` | Vulkos testbench output (10 PASS lines) |
| `layout.png` | Rendered final layout |
| `reports/metrics.json`, `metrics.csv` | Every metric reported by LibreLane |
| `reports/sta_summary_all_corners.rpt` | Setup/hold slack and violation counts for all 9 timing corners |
| `reports/drv_checks_max_ss_100C_1v60.rpt` | List of every slew/fanout violation at the worst corner |
| `reports/power_nom_tt_025C_1v80.rpt`, `power_max_ff_n40C_1v95.rpt` | Power breakdown, typical and worst corner |
| `reports/synthesis_cell_stats.rpt` | Cells and area straight after synthesis |
| `reports/final_cell_counts.rpt` | Cells by type after place and route |
| `reports/drc_lvs_antenna_summary.rpt` | Sign-off check summary |
| `reports/flow.log`, `warning.log` | Full flow log and all warnings |
