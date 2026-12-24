# Proposed design amendment and later verification plan

This document supersedes only the credit and timing assumptions of [Run 12](../12/DESIGN.md). Use the [updated editable diagrams](BitSieve_B3.drawio) with the Run 12 memory layout, arithmetic and slot sizing. The A3.1 source and earlier reports stay frozen. No hardware activity is authorized.

## Endpoint-visible admission

* Pick mode at design time or at quiescence. Global budget B in complete 256 B reads. The conservative point is B3. The controller-internal C12 design needs a different observable event. Never describe C12 and B3 as equal just because both have a nominal maximum of 768 B.
* Reserve the global credit at request acceptance. In the software bridge this is the first accepted line of the locked burst. Reserve a per-slice slot too. The latter lasts until all four lines have transferred onward. These are distinct counters. A blocked issue retains its source and address. No additional foreground request may pass the cap. Background priority operates at a burst boundary only.
* Four logical ordered 128-bit ports. A returned line occupies four 240 MHz cycles per port, beginning no earlier than the first edge after it becomes available, including that edge if aligned. Overlapping ports share the one DDR channel. Release global credit after the fourth line's last beat transfers into the reserved endpoint slot. No release on mere data validity, completion of the first line, or compute consumption. The host then receives the selected stream through its own shared link. Local execution consumes it through the same four-line FIFO limit.
* Slot accounting reuses the 8 × 256 B per slice reservation. No extra matrix cache. A proposed 3-bit global count for B3–B6, 4-bit per-slice occupancy, per-port 4-bit beat counter and slot validity/sequence state fit within the logical control allowance. The simulator tracks completion history for verification. Timing, FPGA memory packing, signal crossing, ready propagation and area have not been established.
* Do not infer a runtime migration path from the comparison. A deployed one-cluster design cannot switch sites without another engine. For unknown shared traffic, a conservative policy is to stop admitting new foreground work and wait for a scheduled exclusive interval. No latency bound or performance benefit is claimed for this unmodeled fallback. If the other client misses its own requirement in isolation, changing foreground placement cannot provide the guarantee.

## Stop conditions for a future design review

| Test family | Stimulus and acceptance |
|---|---|
| Numeric equivalence | Recheck all 18,432 archived projection words, exhaustive activation/code pairs, zero, −128, ties, all refined, all skipped and decoder tail groups. Require exact row order, partial sums, integer output, head score order and masked winner against the golden model. |
| Address and invalid input | Recreate every logical pair and inverse-XOR address, including last valid and first invalid range, 4 KiB boundary and plan overflow. Reject malformed descriptors before issuing. Verify physical ownership and mapper independently. |
| Admission and return | Sweep 1–8 credits, synchronized completions and repeated backpressure on every beat including the final one. Check 0 ≤ live ≤ B, monotonic per-port retirement, unique slot ownership, no dropped or duplicated lines, no double credit, and exact counts after drain. Compare to raw timestamps and callbacks, not issue counts alone. |
| Error and reset | Inject data error, short/long response, late response after cancellation, invalid epoch and timeout. Suppress committed output on failure, drain or isolate before reuse and block ambiguous append retries. A missing response requires an independently specified watchdog. |
| Shared service | Collect complete distributions under read/write overlap, refresh, disjoint random traffic, concentrated bank traffic, phase shifts and a dependent client. Compare to solo service and an agreed absolute objective. Repeat with an equally provisioned host and include queue drain. No approval on a favorable average alone. |
| Physical costs | Determine actual host boundary, PL to PS contention including shared XPI, available memory aperture, address mapping, CPU cache/coherence overhead, local storage ports, clock separation and extra power. Test the 6.4 and 9.6 GB/s assumptions before promising a speedup. |
| Model quality | Expand to independent multilingual and long-context target sequences. Compare actual generation, loss and paired winner changes against FP and matched quantized baselines. Numerical equivalence within a kernel cannot certify model quality. |

The above is a verification specification only. The next deliverable is the final software design review, without implementing a bench, changing HDL or running hardware tools.
