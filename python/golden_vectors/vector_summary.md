# Original-trial RTL vectors

All 30 original trials reproduced. Median balanced accuracy: **84.6772933271%** (original 84.6772933271%; difference 0.0000000000%).

Full regression: 33,631 records. Seed-0 smoke: 1,122 records. Counts include resets and sentinel; both are below 65,536.

| Seed | Correct / 320 | Accuracy | Balanced accuracy |
|---:|---:|---:|---:|
| 0 | 255 | 79.687500% | 79.516331% |
| 1 | 246 | 76.875000% | 77.105798% |
| 2 | 272 | 85.000000% | 84.896078% |
| 3 | 261 | 81.562500% | 81.610408% |
| 4 | 254 | 79.375000% | 79.215502% |
| 5 | 285 | 89.062500% | 89.088139% |
| 6 | 276 | 86.250000% | 86.161900% |
| 7 | 268 | 83.750000% | 83.724019% |
| 8 | 281 | 87.812500% | 87.822316% |
| 9 | 277 | 86.562500% | 86.447101% |
| 10 | 284 | 88.750000% | 88.763869% |
| 11 | 279 | 87.187500% | 87.134709% |
| 12 | 258 | 80.625000% | 80.418815% |
| 13 | 279 | 87.187500% | 87.150336% |
| 14 | 215 | 67.187500% | 67.561338% |
| 15 | 279 | 87.187500% | 87.244101% |
| 16 | 259 | 80.937500% | 81.094702% |
| 17 | 276 | 86.250000% | 86.216596% |
| 18 | 212 | 66.250000% | 66.635412% |
| 19 | 268 | 83.750000% | 83.684951% |
| 20 | 275 | 85.937500% | 85.900141% |
| 21 | 286 | 89.375000% | 89.396781% |
| 22 | 279 | 87.187500% | 87.220659% |
| 23 | 246 | 76.875000% | 76.824504% |
| 24 | 261 | 81.562500% | 81.641663% |
| 25 | 271 | 84.687500% | 84.579622% |
| 26 | 271 | 84.687500% | 84.774965% |
| 27 | 259 | 80.937500% | 81.094702% |
| 28 | 276 | 86.250000% | 86.286920% |
| 29 | 258 | 80.625000% | 80.778247% |

Arithmetic differences: none. RESET payload is all zero, including prediction; it is not an inference at zero score. Python uses exact unbounded integer sums; all RTL partial and final sums fit signed 10 bits. Original study swept 60 epochs; headline is predeclared epoch 20. Export stops at that checkpoint. Read-only intermediate epoch evaluations are omitted; all 800 training presentations are unchanged. Old synthetic boundary traces requiring arbitrary initial states are excluded from this real-data regression. No RTL simulation or cycle/latency verification is performed by these scripts.

Source-disjoint trials can share compressed patterns. The manifest retains overlap counts, every source ID and all epoch orders. No samples were filtered or tuned.

These files establish an independently checked Python reference. Actual RTL equivalence remains to be established by running the hardware testbench.
