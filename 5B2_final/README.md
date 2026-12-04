# 5B2_final — TinyLearn final design (v3.13)

This folder holds the final design that should be used to evaluate **Achievement**. It is a self-contained copy of the final RTL, tool configuration, tests, sign-off layout and reports. The full history of every iteration is in [`../5B2_logbook.md`](../5B2_logbook.md) (Section 7.13 for this run) and [`../physical/`](../physical/).

**Design.** `tt_um_tinylearn` is a 16-input binary perceptron with 16 signed 4-bit weights and a signed 6-bit bias. It **trains itself on chip**: when a training prediction is wrong, it updates its own weights and bias, saturating at the limits. It also accepts a raw 8×8 grayscale image and pools 2×2 blocks into the 4×4 binary input as the pixels stream in. Target: SKY130A, `sky130_fd_sc_hd`, one Tiny Tapeout 1×1 tile. Flow: Vulkos (hosted LibreLane: Yosys → OpenROAD → Magic / KLayout / Netgen).

## Final results (sign-off, all 9 corners)

| Metric | Value |
|---|---|
| Clock | 20 ns (**50 MHz**) |
| Worst setup slack (`max_ss_100C_1v60`) | **+7.316 ns** (fmax ≈ 79 MHz) |
| Worst hold slack (`min_ff_n40C_1v95`) | **+0.111 ns** |
| Setup / hold violations | 0 / 0 |
| Max slew / fanout / capacitance violations | **0 / 0 / 0** |
| DRC (Magic) / LVS (Netgen) / antenna | **0 / 0 / 0** |
| Die | 161.00 × 111.52 µm (17,954.7 µm², TT 1×1 tile) |
| Standard cells (logic) / all instances | 1,641 / 2,457 |
| Utilisation | **85.8 %** |
| Flip-flops | 152 |
| Power (typical / worst corner) | 2.33 mW / **2.73 mW** |
| Clock tree | 152 sinks, 5 buffer levels, skew 0.30 ns |
| Wire length | 46,909 µm (no met5) |
| Worst IR drop | 0.271 mV |

Source: [`reports/metrics.json`](reports/metrics.json) and [`reports/signoff/`](reports/signoff/).

## Functional verification

| Test | What it checks | Result |
|---|---|---|
| [`test/tb_v2_golden.v`](test/tb_v2_golden.v) on the **final** RTL | 33,630 transactions (30 trials × (800 train + 320 test + 1 reset)) from the bit-exact Python model ([`../python/`](../python/)). Every transaction compares score, prediction, update flag, latency, all 16 weights and the bias. It stops with `$fatal` on the first mismatch. | **All passed**, median held-out balanced accuracy **84.68 %**, identical to Python. [Log](test/logs/golden_vectors_on_v3_rtl.log) |
| [`test/tb_v3_preprocess.v`](test/tb_v3_preprocess.v) | 10 directed checks of the 8×8 → 4×4 streaming preprocessing, error handling and training through the raw-input path | **All 10 passed**. [Log](test/logs/tb_v3_preprocess.log) |

Run them from this folder with Icarus Verilog:
```
iverilog -g2012 -o golden test/tb_v2_golden.v src/tt_um_tinylearn.v
vvp golden +VECTORS=test/vectors/golden_vectors.mem
iverilog -g2012 -o pre test/tb_v3_preprocess.v src/tt_um_tinylearn.v && vvp pre
```

## Contents

| Path | Contents |
|---|---|
| `src/` | Final RTL, `tt_um_tinylearn.v` |
| `config/config.json` | LibreLane / Vulkos configuration used for the run |
| `config/pnr_maxfanout5.sdc`, `config/signoff_maxfanout6.sdc` | Timing constraints: max fanout 5 during place-and-route (headroom for antenna diodes), 6 at sign-off |
| `config/resolved.json` | Every configuration value as resolved by LibreLane |
| `test/` | Testbenches, golden vectors and simulation logs |
| `layout/tt_um_tinylearn.gds` | **Final GDSII** |
| `layout/*.lef`, `*.nl.v`, `*.pnl.v` | Abstract view, gate-level netlist, and power-aware netlist |
| `layout/layout_render.png`, `layout/layout_vulkos.png` | Layout images |
| `reports/` | Curated reports from v3.13: STA summary, worst setup path, DRV checks, power, cell counts, antenna, CTS and repair logs |
| `reports/signoff/` | Sign-off reports from the reproduction run: STA (all corners), IR drop, Magic DRC, Netgen LVS, manufacturability summary |

## Provenance

- v3.13 was run on Vulkos as `RUN_2026-11-30_12-19-33` and `RUN_2026-11-30_02-17-49`.
- It was reproduced cleanly as `RUN_2026-12-01_14-49-33`. The layout files and `reports/signoff/` come from this run.
- All three runs give identical metrics.
