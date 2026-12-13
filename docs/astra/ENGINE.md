# Matrix engine and test guide

## Contract

The host writes INT8 x into a synchronous 1,024 × 32 scratchpad. On a rising clock edge with busy low, pulse start for one cycle with desc, region_base and region_bytes stable. Word 0 occupies the least significant 32 bits. An accepted command latches everything. Keep x immutable until done. Supply x_rdata one clock after x_re, column 4a in the lowest byte. Active-low reset must deassert synchronously. Only one matrix is in flight.

| Input | Definition |
|---|---|
| w0 | Mode [1:0], promotion bit 2, gap threshold [5:3]. Use threshold 0 for primary comparisons. |
| w1 | d_in [15:0] in 128-column groups through 4,096. Tile count [31:16] from 1 to 4,096 within the allocation. |
| w2–4 | N0, N1 and SC byte offsets aligned to 16 bytes. N1 is required for M1. |
| w5–6 | Reserved for system integration. This module uses direct x and y ports. |
| w7 | N_hi [12:0], N_any [28:16]. N_hi ≤ N_any ≤ d_in. M0 expects N_hi = 0. M3 ignores both fields. |
| Memory region | 40-bit physical base aligned to 4 KiB, length up to 2³² bytes. Host provides disjoint valid subregions and translates physical addresses for the board. |

M0 selects base or skip. M1 adds nested refinement. M3 reads every base. Mode 2 remains a separate STREAM service in bs_engine. The wrapper rejects unsupported modes, sizes, budgets and out-of-window spans before any read. The simulated high address tests arithmetic only. The board must map its own valid physical range.

The four independent read channels need an integration wrapper with AXI INCR, ARSIZE 4, a single ordered ID per port, and platform-specific sidebands. OUT must be a power of two, tested at 4, 8 and 16. Keep response payload and RLAST stable while RVALID is blocked. A nonzero accepted RRESP raises sticky err. Discard **all** results of an errored job. Responses must still drain with correct framing. A missing response or malformed RLAST may need a system watchdog, bus quiescence and reset. There is no internal timeout or recovery engine.

y_valid and y_ready transfer four 36-bit signed integers. Row k is 1024 × y_tau + y_row + 16k for k from 0 through 3. Preserve the scale metadata downstream for the final FP conversion. A stalled beat remains stable. tiles_done releases internal parity buffers, while done waits for FIFO retirement. done pulses once. Check err and read counters after done, before issuing another command. That freeze interval allows RV32 to read low and high 32-bit halves consistently. PCPI and a memory-mapped register bank remain future work.

## Why the fixes work

1. Each group has at most 64 base runs, 64 residual runs and one scale entry. Alternating refine and skip simultaneously reaches both maxima. 32 × 129 = 4,128. All plan addresses, the unit table and the AGU cursor now use 13 bits. Full rejects further writes. An enabled synchronous BRAM port sees one preselected read address.
2. The planner retains busy while the last valid word waits for ready. An empty plan raises a separate pulse. Replay then reports zero units, and reduction emits correctly indexed zeros for every tile without any reads.
3. Each tier transaction carries the original 32-bit activation word and 10-bit address through the FIFO. A single handshake stores four pairs in every slice and advances the planner. The dispatcher requires a completed group. Consequently a fetched group already has immutable activations.
4. Each slice retains the last 40-bit activation word. On a matching word index only the byte selector changes. Start invalidates the tag. A beat is counted only on an accepted operand. This is local reuse. It does not reduce DDR bytes.
5. The reducer reserves a FIFO slot per issued BRAM read. The sum of occupied slots and the pending read never exceeds four. Pending data lands before its parity is reused. An output stall cannot overwrite the last result.

![One lane](../../diagrams/astra/S7_Lane.png)

At the full signed activation limit the conservative group bound is 128 × 128 × 120 = 1,966,080. The full 32-group bound is 16,043,212,800 after scaling by 255. Both fit the implemented widths. Tests include −128 and +127, all-high runs and a maximum-length alternating plan. They do not exhaust all operand combinations.

## Regression commands

See the [raw records](../../sim/astra/results). Matrix tests compare every tier pair, plan word, burst start and length, output row, traffic counter and error status. The original bench additionally checks dispatch order and per-unit exclusivity. The integrated bench checks four-state outputs before conversion and holds stalled read responses stable.

```bash
bash scripts/ci_sv.sh
bash sim/astra/test.sh
python3 sim/astra/vectors.py
bash sim/astra/matrix.sh
bash sim/astra/matrix.sh generated/negative generated/maxplan
for n in 4 8 16; do
  OUT=$n SEED=7 bash sim/astra/matrix.sh real_L0_qkv_N30 generated/D4
done
PY=35 SEED=4 PAR=50 PRV=65 LMIN=20 LMAX=300 bash sim/astra/matrix.sh shift/syn_m1_d256 real_L0_qkv_N30 real_L27_down_S25
ERR=1 bash sim/astra/matrix.sh syn_m1_d256
REUSE_X=0 bash sim/astra/matrix.sh real_L0_qkv_N30
python3 sim/astra/compare.py
yosys -s sim/astra/synth.ys
```

The AXI model accepts addresses with 90% probability and offers responses with 95% probability by default. Latency is 40–160 clocks. PY controls consumer readiness. Seeds control the random sequence, so different request schedules can see different delays even with equal seeds. Legacy CI requires exactly 30 positive reports and 29 expected failures. Deliberate faults are in simulation only. Use the default FAULT=0 for hardware.

## Standalone vocabulary-row experiment

[bs_refine_agu](../../rtl/bs_refine_agu.sv) consumes a winner ID and a validated 16-byte-aligned allocation base. Check that the full allocation fits the address range upstream. Read responses, tags, arbitration, a VU unpacker and result association are outside this module. The last address handshake is early relative to data completion. Keep the legacy STREAM protocol unchanged until the variable burst lengths have a return path.

A row contains 1,024 q8, eight s8, two FP16 scale bytes and six reserved bytes. Its byte address is base + (ID << 10) + (ID << 4). At 65 beats, a 4 KiB boundary can split only once. If the two pieces contain a and 65−a beats, the sum of their ceiling divisions by 16 is always five. The 256 starting phases cover all alignments because 65 and 256 are coprime.

## Optional exact-zero test

Set ZERO_ELIDE=1 at elaboration for M0/M1 at gap threshold zero. Tier selection and tie breaking stay unchanged. If a selected INT8 activation equals zero, replace its physical tier with skip before both the x write and the planner. All its contributions vanish identically. The read budget becomes a ceiling, and scale blocks can disappear. The useful-byte counter uses the final physical count at completion. M3 and nonzero thresholds bypass this option. Strict A3.1 remains the default.

```bash
python3 sim/astra/vectors.py
ZERO_ELIDE=1 bash sim/astra/matrix.sh generated/zero_real_L0_qkv_N30 generated/zero_real_L13_o_N35 generated/zero_real_L27_down_S25
python3 sim/astra/zero_study.py
yosys -s sim/astra/zero.ys
```

The generator keeps the exact original y.hex values. The local traffic study covers 12 input snapshots at four configurations from Run 19. Every row is charged for one tile. Repeated modes share the same input. Treat totals as sensitivity checks only.
