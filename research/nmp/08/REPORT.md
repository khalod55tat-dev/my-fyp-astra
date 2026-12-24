# 08 · How much concurrency can a shared memory endpoint afford?

18 December 2026 AM · BitSieve pre-RTL research · Candidate 5, admission control

**Decision.** Carry a programmable global limit on outstanding foreground reads into stress testing. Start with 12 lines for shared service on the tested XOR layout, retain 16 as a throughput option and preserve bypass for isolation experiments. Keep the adaptive rule as a software comparator. No tested policy guarantees latency isolation. Hardware work remains out of scope.

## Motivation and falsification

[Run 07](../07/REPORT.md) found a placement gain once selected weight planes were distributed across banks. It also found longer waits for other users of the controller. A host accelerator experiences link backpressure, which limits how much pressure its gather engine places on DDR. A local consumer removes that restraint. Can the endpoint release a credit when the memory response arrives, independently of when the consumer releases its response buffer? The proposed limit should keep useful overlap while leaving room for competing reads. Give the same facility to the host gather engine.

[MemGuard](https://ittc.ku.edu/~heechul/papers/memguard-rtas13.pdf) studies bandwidth reservation and [MISE](https://users.ece.cmu.edu/~lsubrama/pubs/mise-hpca13.pdf) estimates interference-induced slowdown. These precedents rule out a broad novelty claim around throttling or fairness. The narrower experiment asks how separating read admission from ordered response storage changes placement gains on identical activation-selected traces. We measure competing burst delays directly. This does not estimate application slowdown.

**Engineering target chosen for this experiment.** Compare to the same workload on the unrestricted host. Require mean per-call competing p99 within 5% above that reference and no increase in the fraction of competing bursts taking over 256 controller ticks (213.3 ns). This is a relative design test, not a user service requirement. We also repeat against the host with the same control, report individual failures and run the competing client alone. Neither a favorable aggregate nor a bad reference proves isolation.

## Mechanism

* Keep session 07's round robin, 256 B burst lock, priority at boundaries for released competing work, four response FIFOs and ordered consumption. In the main timing comparison the only change is the admission rule. The plan selects the exact same base, residual and scale addresses. The same cap applies to host and NMP.
* **C12**, for example, permits a new foreground burst only when live + 4 ≤ 12. Live counts accepted 64 B foreground reads awaiting callback. Once selected, a burst holds the source through all four accepts, even through refusals. Competing requests bypass the cap. Foreground response storage still obeys the separate per-slice credits. C12 therefore admits up to 768 B awaiting completion without shrinking the physical buffers. On an AXI implementation the conservative equivalent would count outstanding 256 B reads until the last beat. A bridge exposing line completions is required for exact equivalence.
* **A96/A160** allow 24 lines until the oldest scheduled, incomplete competing burst is 96/160 ticks old, then allow 8. **G96/G64**, added after the first results, reduce 16 to 4 at ages 96/64. Recheck at burst boundaries, let earlier traffic drain and restore the normal limit when the condition clears. The simulator measures age from release and can see all callbacks. No future knowledge. Switching consumes no extra issue cycles in this optimistic model.
* Static cost is a global up/down counter, programmable bound, comparison and burst lock. An 8-bit counter covers even the physical 4 × 8 × 4 line window. Count multiple completions per tick and assert no overflow. A possible adaptive monitor uses a 32-entry ordered ring of four-bit completion masks, saturated age counters and head/tail pointers, about 50 B before tags and control. G96's largest observed span was 16 scheduled bursts. This is not a proof of a bound. On ring overflow conservatively signal urgency, and retire all old transactions before reset or reconfiguration. Neither the monitor nor a competing client's release timestamp is assured at a KV260 PL port. Favor the static control.
* At a 16-line cap, 13 live reads block a new four-line burst. A callback reducing live to 12 makes it eligible, subject to the slice's own space and any scheduled background burst. Completion releases admission capacity even if in-order retirement is waiting on an earlier address. This is the distinction from the four/eight response-slot sweep in Run 06.

## Calibration and challenges

[Calibration](calibration.csv) used just the four English layer-13 N3.0 projections with random seed 31 and fixed competing work. Of 8, 12, 16, 20 and 24 lines, C16 was fastest among the static limits satisfying both targets. A96 and A160 missed. Freeze C16 before the other tests. C12 full-token and G-series results are exploratory follow-ups. The 12-line option is a recommendation to validate independently.

The stricter held-out slice below uses the other two prompts, layers 21 and 27, all four projection shapes and seed 97. Each of the eight calls has a matched fixed competing trace, with four active burst credits per slice. Times include call overhead. The p99 column is the arithmetic mean of the nearest-rank burst p99 for each call. The final column pools burst counts. One burst finishes when its last outstanding line arrives, including all wait before acceptance.

| Placement and control | Mean kernel µs | Competing mean ticks | Competing p99 ticks | Over 256 ticks |
|---|---:|---:|---:|---:|
| Competing client alone | — | 80.4 | 389.5 | 2.85% |
| Host unrestricted | 173.45 | 107.7 | 442.9 | 5.31% |
| Host C12 | 174.16 | 99.4 | 432.0 | 3.95% |
| NMP unrestricted | 135.71 | 184.9 | 562.8 | 14.95% |
| NMP C16 | 141.94 | 117.0 | 456.9 | 4.89% |
| NMP C12 | 148.92 | 105.9 | 445.0 | 4.06% |
| NMP G96 | 145.23 | 112.2 | 453.4 | 4.10% |
| NMP C8 | 170.11 | 95.6 | 423.4 | 3.55% |

C16 preserves 1.223× against matched host C16 and 1.222× against the unrestricted host. C12 preserves 1.169× and 1.165× respectively. A four-line cap overcorrects. NMP C4 takes 265.59 µs, slower than unrestricted host. More throttling is not free.

### Where calibration fails

* With 16 successive bursts per page and equal fixed work, N3.0 C16 misses both criteria (476.3 vs 426.4 ticks and 9.03% vs 7.33%). C12 narrowly misses p99 at 451.7. G96 reaches 446.6 and 4.36%, with 1.202× matched placement. It also passes for sustained N3.0 page trains, but fails the D4 page-train criteria. This makes the adaptive rule interesting only if client-side age is available.
* When all competing bursts target distinct rows of bank zero, solo N3.0-trace background p99 is 423 ticks and 20.56% exceed 256. The unrestricted host reaches 942 ticks and 99.93%. NMP C16 reaches 941 ticks and 99.87%. Even C4 has 99.23% over threshold. Passing a comparison against a badly delayed host provides no usable guarantee. The priority rule cannot preempt an accepted or partially issued burst or command the FR-FCFS scheduler.
* In the mapping sensitivity with contiguous storage, fixed seed 97 and four credits, C16 gives 1.204× on RoBaRaCoCh and 1.081× on MOP4CLXOR for N3.0. On dense D4 MOP4CLXOR it loses at 0.944× against matched C16 and 0.739× against unrestricted host. In the ChRaBaRoCo XOR rate sweep, N3.0 fixed work at 6.4 GB/s offered gives 1.143× with C16, while 3.2 GB/s gives 1.315× but misses the relative interference target. See [trade.csv](trade.csv) and [individual comparisons](pairs.csv).

## Token scenario and attribution

All 112 projections use [Run 05](../05/prompts.json) position 31, the last Arabic teacher-forced position, and Run 06's non-overlapping addresses. Each uses a cold simulation and a distinct sustained interference stream. The full 149-tile INT8 head uses two interference seeds averaged separately. A common 1.8 ms allowance is added. These are software scenarios without persistent DDR state between calls, full system timing, dynamic KV traces or propagation of quantization error. No board measurements.

| Same rule on both sides, 8 active slots | Host ms | NMP projections ms | NMP head ms | NMP total ms | Placement |
|---|---:|---:|---:|---:|---:|
| Unrestricted | 37.423 | 14.972 | 11.680 | 28.452 | 1.315× |
| C16 | 37.422 | 15.746 | 12.129 | 29.675 | 1.261× |
| C12 | 37.441 | 16.791 | 12.998 | 31.589 | 1.185× |
| G96 | 37.425 | 16.191 | 12.589 | 30.581 | 1.224× |

**Averages hide individual failures.** For C12, mean projection p99 drops from 560.7 to 446.2 ticks. The unrestricted host is 447.2. The fraction over 256 drops from 13.40% to 3.88% compared with 5.20% at the unrestricted host. **111/112** projections meet both relative tests against that host. The exception is layer 20 down, with p99 of 469 versus 442 ticks. Only **30/112** pass versus a host also using C12. That host also benefits from throttling. C16 passes 72/112 and 1/112 respectively. G96 passes 103/112 and 6/112. For the head, C16 p99 of 471 exceeds the 467.25-tick limit. C12 gives 449.5 and G96 gives 461. Neither the controller nor these policies provides a per-request guarantee.

The C12 mean projection read queue shrinks from 28.48 to 10.59 entries at NMP. Mean row hit share rises from 86.10% to 87.09% and conflicts rise from 9.94% to 11.22%, including background reads. Useful projection bandwidth is 10.04 GB/s at NMP and 8.78 GB/s at the host. Host-link payload remains 326,546,048 B versus 1,764,544 B. Both read 326,354,944 B of foreground DDR/AXI data. C12 adds no per-burst metadata to the model. Assume one static configuration at initialization. The competing DDR data are 167,983,872 B at host and 139,105,408 B at NMP because faster calls admit fewer arrivals. Compare the equal-work tests before attributing improvements.

At 10 pJ per framed link bit, avoided link energy is 26.79 mJ (2.68–53.59 mJ at 1–20 pJ/bit), unchanged by admission. Over 31.589 ms, 0.85 W of extra endpoint power would consume this margin, all else equal. Unknown controller energy, monitor logic, leakage and the extra runtime of C12 preclude a system-energy claim.

## Audit and replay

* [Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da) with original read-completion patch and [extended software frontend](streams.inc). [Baseline replay](replay.txt) matched one read and all six D4/N3.0 cases. The old cross-precision ratios receive no placement credit. One DDR4-2400R x64 channel, one rank, open rows, FR-FCFS, all-bank refresh. The default is ChRaBaRoCo with Run 07 XOR addressing. Two mapping controls use contiguous layout. See [Run 07](../07/REPORT.md) for the 4 GiB aperture and allocation assumptions. KV260 PL access to PS DDR can only emulate this host boundary. Physical mapping control and in-DRAM compute are not implied.
* [Generator](bg.py) reuses hashes for random pages 31/97, page trains 531/597, head 131/197 and layers 31000–31111. The new 731/797 sequences use 16,384 distinct rows per seed, from physical rows 8192–32767 of bank zero, disjoint from the XOR image. Periodic releases start at tick zero. A 256 B burst every 64 controller ticks offers 4.8 GB/s. Fixed mode emits floor(80 × busiest slice burst count / period) bursts. Thus all releases occur before even the compute lower bound, with an unopposed tail possible. Rate mode releases through reduction and drains remaining requests. Solo mode serves precisely the fixed competing request list without injecting foreground. This is an open-loop load, not a dependent application.
* [Ledger](ledger.py) retains four 16 B slices per 240 MHz cycle, five 1.2 GHz controller ticks per cycle, four 64 B FIFO entries and eight physical response slots per slice. Group drain and ordered reduction take 259 and 260 accelerator cycles. Setup, plan transfer, host overlap, INT8 x, 36-bit layer results, greedy head and 64 B payload plus 2 B frame allowance follow session 07. Foreground times exclude trailing background drain. The effective link is 9.6 GB/s. Control signals and addresses are not separately charged to data bytes.
* 4,472 jobs, 236,235,792 completed aligned 64 B reads, zero writes and zero outstanding at stop. [Counts](summary.txt) exclude calibration repeats and smoke checks. Every job checks the decoded address, burst totals, response limits, groups and drain. 388 unrestricted controls matched session 07. [172 sampled jobs](verification.txt) reproduced all fields. The prior 9,216 integer outputs were rechecked on the same address transform. Timing changes do not alter the ordered streams. No new end-to-end language-quality evidence is inferred.
* From a disposable restored tree in research/nmp/08 use **python -B analyze.py** to rebuild saved tables or **bash reproduce.sh /tmp/bs08** with a fresh directory, upstream network access, GCC 14, CMake 3.31, Python 3.12 with headers, PyYAML and NumPy 2.3.5. The simulator was built fresh and relinked after the adaptive changes. The combined script was syntax checked. Large generated inputs are replaced by generators and hashes. Raw CSVs include burst quantiles, counters and tile timestamps. The analysis separates initial calibration from post-hoc exploration.

## Next decision

Run 09 should address the largest remaining evidence gap, propagated language quality. Compare frozen D4 and N3.0 with the same INT8 head on independent prompts and longer contexts, preserving teacher-forced FP32 references. Obtain actual activation plans after quantization and rerun representative placements with bypass and C12. No hardware work.
