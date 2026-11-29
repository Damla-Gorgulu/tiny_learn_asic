# Run v3.4: electrical closure 4, repair again after global routing

| | |
|---|---|
| **Design** | [`rtl/v3_preprocessing/tt_um_tinylearn.v`](../../rtl/v3_preprocessing/tt_um_tinylearn.v) (unchanged) |
| **Config change vs v3.3** | `"RUN_POST_GRT_DESIGN_REPAIR": true`, `"RUN_POST_GRT_RESIZER_TIMING": true` |
| **Vulkos run** | `RUN_2026-11-29_00-48-42` |
| **Logbook** | [Section 7.4](../../5B2_logbook.md#74-run-v34-repair-again-after-global-routing) |

## Result: no effect

| Metric | v3.3 | **v3.4** |
|---|---:|---:|
| Standard cells | 1,421 | 1,421 |
| Standard-cell area / utilisation | 13,055.00 µm² / 79.15 % | 13,055.00 µm² / 79.15 % |
| Worst setup / hold slack | +72.54 / +0.107 ns | +72.54 / +0.107 ns |
| Power (worst corner) | 493.0 µW | 493.1 µW |
| Slew violations (worst corner) | 6 | **6** |
| Fanout violations | 1 | 1 |
| DRC / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |

Both new steps ran (see `reports/run.log`):
- **Repair Design (post-global-routing)** checked all 1,231 nets with a 10 % slew margin and changed nothing: 0 buffers, 0 resized, 0 nets repaired.
- **Resizer Timing (post-global-routing)** found no setup or hold violations.

## Files

Vulkos did not produce the usual `run.zip` for this run (only 7 files were saved). This folder therefore holds only:

| File | Contents |
|---|---|
| `config.json` | Exact configuration used for this run |
| `reports/metrics.json` | Every metric reported by LibreLane |
| `reports/run.log` | Full flow log, including the post-routing repair steps |

The detailed per-corner reports and layout image are not available for this run.
