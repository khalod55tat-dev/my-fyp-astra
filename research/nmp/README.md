# BitSieve | pre-RTL study log

This directory preserves the December 14–21 software study. Its implementation holds and planning notes are historical. See the [S06 handoff](../../projection/HANDOFF.md) for the separate projection RTL.

| Session | Evidence and decision | Next question |
|---|---|---|
| [01](01/REPORT.md) · 14 Dec 2026 | All six Ramulator replays matched. Ordered response credits expose a link-dependent placement crossover. Keep the matched host gather control. | Does this survive realistic burst admission, matrix shape, group stalls and asymmetric traffic? |
| [02](02/REPORT.md) · 15 Dec 2026 | Four ordered streams, 504 Ramulator jobs. Wider windows reversed the QKV placement win on ChRaBaRoCo. | Isolate scheduling order and sustained traffic. Audit available token traces. |
| [03](03/REPORT.md) · 15 Dec 2026 PM | 1,004 jobs, 24 full-shape plans. Tuned N3.0 loaded 1.114× layer time, 1.058× with shared host head in a repeated-layer scenario. | Move an identical INT8 head first. Isolate local reduction and quality costs. |
| [04](04/REPORT.md) · 16 Dec 2026 AM | Full INT8 head timed over 149 tiles. 1.170× tuned under load, 1.182× with four slots on both sides. Local greedy saved another 1.75 µs. Stripe filter rejected as default. | Test capacity-limited selected-plane reuse against equal host storage and full-token reuse distance. |
| [05](05/REPORT.md) · 16 Dec 2026 PM | 540 jobs and 44 positions across all 28 layers. Reject persistent plane caching. At 256 KiB, scale pinning saves 0.1403% of held-out N3.0 projection bytes. Full INT8 saved-input winner 7407 verified. | Test conflict-aware scheduling against equally capable host gather and static limits. |
| [06](06/REPORT.md) · 17 Dec 2026 AM | 4,128 jobs. Drop the credit/row arbiter for N3.0. All 112 projections plus prior INT8 head give 1.076× equal-eight and 1.143× equal-four modeled token ratios. ChRaBaRoCo still loses. | Can a matched page layout rescue single-bank calls? |
| [07](07/REPORT.md) · 17 Dec 2026 PM | 3,437 jobs. On ChRaBaRoCo the reversible XOR layout recovered 1.315× modeled token placement at equal eight credits. Other mappings regressed with XOR. Competing reads slowed down. | Test shared-client latency and bounded admission under fixed-work and equal-rate interference. |
| [08](08/REPORT.md) · 18 Dec 2026 AM | 4,472 jobs. A 12-line cap retained 1.185× modeled placement. Competing-client targets passed on 111/112 calls vs open host but only 30/112 vs capped host. Single-bank contention remains unresolved. | Test propagated quality and timing with quantized activation plans. |
| [09](09/REPORT.md) · 18 Dec 2026 PM | 2,540 jobs and 288 labels. Propagated N4.0 mean log loss 2.561 vs D4 2.926 at equal foreground DDR. C12 placement 1.187×, half the time saved comes from the head. Only 23/112 pass against the capped host. | Price host vector and KV work by context and stress first positions. |
| [10](10/REPORT.md) · 19 Dec 2026 AM | 1,152 jobs. Moving attention saves 0.138–4.189 ms over 128–4,096 positions. At 4,096, 64-position blocks are fastest but change 60/384 later predictions vs 256. C12 passes just 1/28 distinct-stream tests there. | Test shared SRAM and compute under matched quality and competing-client constraints. |
| [11](11/REPORT.md) · 19 Dec 2026 PM | 1,172 jobs. One KV head at a time preserves 256-position arithmetic. At 4,096, C12 attention falls from 25.005 to 20.594 ms but passes 1/28 sustained and 0/28 fixed-work service tests. Keep optional only. | Specify core and optional attention, draw interfaces and test bank ports, stalls and mode transitions in software. |
| [12](12/REPORT.md) · 20 Dec 2026 AM | 1,790 jobs. Two 512 B slots per slice recover 1.144× N4.0 projection placement. Serialized vector work reduces attention to 1.001×. Matched 4,096-position scenario 1.109×. Editable diagrams and port specification included. | Audit command accounting, absolute shared service and novelty before the review. |
| [13](13/REPORT.md) · 20 Dec 2026 PM | 4,971 jobs. A three-burst limit gives 1.141× at 6.4 GB/s and 0.996× at 9.6 GB/s on matched N4.0. Both sites pass 142/142 ordinary jobs at both rates and fail all six concentrated-bank probes. | Reproduce the key comparison, challenge feasibility and finish the PDF design review. |
| [14](14/REPORT.md) · 21 Dec 2026 AM | 984 new jobs. B3 crossover 6.982–7.680 GB/s. Equal competing work preserves the speed reversal. At 2.743 GB/s a one-bank client passes 6/6 alone and 0/6 with either engine. [Final PDF](14/BitSieve_Design_Review.pdf) · [Editable diagrams](13/BitSieve_B3.drawio) | Study closed. Hold RTL approval pending physical boundary, costs, service and quality evidence. No hardware work without later instruction. |


## Local inputs

The public release contains the 14 study reports, code and saved results. The final audit runs offline with `(cd 14 && bash offline.sh)` from this directory. The S06 verification suite is independent of the study captures.

The original research notes describe a working copy with six local NPZ files. These model-derived arrays and the pretrained weights are excluded from Git. The following prerequisites apply to a fresh timing simulation or inference replay.

- Runs 05–08 use the Run 05 captures. Follow the [capture instructions](05/REPORT.md) with authorized local model files. The capture and capacity scripts produce the local arrays.
- Runs 09–14 use captured plans for full replay. Follow the [Run 09](09/METHODS.md) and [Run 10](10/METHODS.md) inference instructions with a local model directory. The quality and later-position scripts generate the plans. The Run 09 capture is also needed for the optional design-kit trace test.
- Check any locally generated captures from this directory with `sha256sum -c LOCAL_INPUTS.sha256`. These are the historical input hashes. Differences in floating-point libraries can change the selections. The main SHA256SUMS covers only published material.

Use a disposable checkout for full simulation. See the per-run instructions for the pinned Ramulator version and build dependencies.
