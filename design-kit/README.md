# BitSieve | Final design and verification kit

**Target** — Qwen3-0.6B batch-one projections on Kria KV260. This package selects a build of the existing core, adds a descriptor generator and verification tools, and specifies the next RTL wrapper. This historical kit uses the original Run 31 arithmetic. The integrated release is in [projection](../projection/README.md).

Start with the PDF and the two editable diagrams. See IMPLEMENTATION.md for the proposed register interface, address formulas, numeric rules, counters, error handling, and bring-up order. The first new module is the PS command and scratchpad wrapper. The NMP study's 64-byte outer message, paired-plane decoder and global credit pool are separate simulation choices. Do not substitute them for the live 32-byte descriptor and existing router.

## Reproduce the core simulation

Use Linux with a little-endian host, Python 3, NumPy, Verilator, a C++17 compiler, GNU Make, Bash and Git. The archived run used Python 3.12, NumPy 2.3.5 and Verilator 5.054. Keep LF line endings. Run from this folder in a clean checkout. The helper reconstructs and verifies the pinned inputs locally. No other repository or model download is required.

```bash
(cd ../projection && python3 prepare.py --baseline)
bash run.sh ../projection/work/run31
python3 test/placement.py ../research/nmp/14 > replay/placement.csv
diff -u results/placement.csv replay/placement.csv
```

For the optional historical trace comparison, first prepare the [Run 09 local inputs](../research/nmp/README.md#local-inputs). Then supply `../research/nmp/09` as the second argument to run.sh in a fresh replay directory. The retained trace.csv records the original comparison.

## Evidence

- results/rtl.csv contains 19 cases × 2 per-port depths × 4 seeds. All 152 passed. results/cases.txt gives case, burst count, plan words, high and any budgets. results/summary.txt provides comparison medians. The test checks an exact multiset of aligned 256 B addresses across ports, counts, row values, exactly-once writes, stable stalled output and address, interrupt and drain. A C++ model supplies the scratchpad and ordered responses. It does not model the full SoC, physical DDR arbitration, or the proposed shell.
- Seeds 1–3 offer 70% AR readiness, 80% return-beat eligibility and uniform integer delay of 40–160 cycles before a burst can start, with the sink ready. Seed 7 uses 40%, 50%, 100–400 cycles and a 40% ready sink. Each port is ordered. Counters start with descriptor processing and exclude host preparation. Output comparisons use the golden model for each policy. Saved QKV N3.0 and down S2.5 also use stored row references. Synthetic full QKV and gate/up use independent integer GEMV checks. max_plan uses an analytic constant output.
- qkv is a saved two-tile subset. o uses the stored layer 13 output image with regenerated policies. down uses a base-only S2.5 image, so its saving cannot stand in for N3.0. random zeros every other activation of the stored QKV image, few retains one -128 per group and empty is all zero. The cap cases use the same unmodified core. Tests include 4,128 plan words and a full 48 KiB result window. No pass count from earlier project reports is included in 152.
- results/trace.csv compares strict and clipped budgets using six saved last positions across 112 projections per policy. It checks that every nonzero column retains its tier and that planned bytes never increase. Only the 672 N3.0 records are used for that policy's reported mean. Results exclude the head, attention, row-scale conversion and host preparation. No fresh language scores were generated.
- results/placement.csv filters Run 14 to N4.0 projections only, using continuous competing reads. The original whole-token result includes attention and the dense head. The older study and the new RTL counter experiment have different memory contracts. Do not multiply their speedups.
- results/widths.txt lists the 25 Verilator width warnings in the OUT=16 build. Review dispatcher table indices, counter extensions and signed operand expansion before sign-off. Nonfatal warnings are retained in replay logs.

## Next Vivado experiment

Run from `projection/work/run31` after preparing the baseline above. Set K26_PART to the exact part from the installed K26 catalog. The Tcl file passed a syntax completeness check only. Outputs go under work/projection_ooc. The 4 ns clock is a goal.

```bash
vivado -mode batch -source ../../../design-kit/core_ooc.tcl -tclargs "$K26_PART" 4.000
```

Inspect hierarchical utilization, RAM inference, unconstrained paths, setup, hold, DRC and routing before choosing a board clock. Then integrate the physical ports. The 64 KiB simulation window models word addressing, not physical BRAM collision behavior. Board approval remains open.
