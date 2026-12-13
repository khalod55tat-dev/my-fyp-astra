# Astra experiments

Start at [ENGINE.md](../../docs/astra/ENGINE.md) for commands and [EVIDENCE.md](../../docs/astra/EVIDENCE.md) for interpretation. All test programs run from the repository root. No network or external weights are needed for these tests.

| Record in results | Provenance |
|---|---|
| legacy.txt | Icarus 12.0, 30 positive reports and 29 expected failures. Text paths normalized to repository root. |
| smoke.txt | Boundary, planner, winner ID, shifted, RRESP and QKV tests. |
| matrix.txt | Seven baseline cases and generated/D4. Default randomization with seed 1. |
| limits.txt | Generated signed extremes including alternating two-tile maxplan. |
| out4.txt, out8.txt, out16.txt | Matched seed 7 QKV sweep. |
| stress.txt | Randomized stalls, deliberate RRESP error, activation reuse disabled. |
| ablation.txt | Exact magnitude versus histogram at equal AXI bytes, then winner layouts. |
| zero_rtl.txt | Optional ZERO_ELIDE=1 RTL cases using unchanged expected y values. |
| zero_summary.txt, zero_by_vector.csv | Sampled one-tile traffic using the golden model only. |
| xcup_before.txt | Original 4,128-word read implementation, commit 8f4f1e7. |
| xcup_bram.txt | BRAM read-port change at 3f3d698. |
| xcup.txt, xcup_zero.txt | Current default and optional Yosys 0.52 mapping. |

The seed 7 and stress comparisons were obtained on the strict policy before adding the default-off zero mask. The matrix and boundary checks cover the default build. The winner address source is a separate module. It is excluded from the bs_matrix area.
