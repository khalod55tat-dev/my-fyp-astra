# BitSieve | Projection engine implementation contract

This profile targets main commit f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56. It defines the new shell around existing RTL. All register offsets below belong to that proposed shell. They are separate from the PicoRV32 map in bs_soc.

## Build and ownership

Instantiate bs_core with S=4, OUT=16, AW=40, ORD=1, PF=0, TOPK=0, FAULT=FAULT_CTL=0. Keep bs_stream_merge in the file list. Reject modes other than M0, M1 and M3 before launch. Tie g_seed, g_seed_load, g_tok, g_scale, g_sh and v_ready low. Assert that sk_we and v_valid never rise. Connect one ordered read ID per port, INCR, ARSIZE=4, length from arlen, and 128-bit R. Start with one PL clock, synchronous reset release and a PS-to-PL register bridge. The 4 ns period is a target. Resolve physical HP paths, interconnect, clock domains and addresses in the actual block design.

Use a single active command. The PS preloads the weight image into a reserved, physically contiguous, device-accessible window below 4 GiB and synchronizes CPU caches. Keep weights resident. The PS writes x and the descriptor, fences, submits once, then waits for a matching sequence before reading y. Keep the current four-bank layout of bs_soc. Its CPU is excluded in the minimal build. Do not put two command owners on this scratchpad.

| Shell offset in bytes | Access | Meaning |
|---|---|---|
| 0x00 | W | START bit 0, ACK bit 1, mutually exclusive. Reject a second START until ACK. |
| 0x04 | R | bit 0 busy, 1 completion held, 2 error, 3 result valid, 4 isolation required |
| 0x08 / 0x0C | RW / R | 32-bit request sequence and held completion sequence |
| 0x10 / 0x14 | RW | DDR base and size in bytes. Configure while idle. Validate their sum at 33 bits or wider. |
| 0x18 / 0x1C | RW / R | watchdog cycle limit greater than zero and first failure code |
| 0x20–0x7F | R | 12 latched 64-bit bs_ctrl counters, low word at 0x20 + 8i, high at +4 |
| 0x80 / 0x84 | R | peak accepted pending bursts per port packed in four bytes, then accepted output beat count |
| 0x10000–0x1FFFF | RW | 64 KiB scratch window, accessed in 32-bit little-endian words. Host writes descriptor and x only. Read y only after successful completion. |

Use AXI-Lite independent AW/W capture and hold R/B payloads while stalled. Reject writes to locked or reserved fields with SLVERR. A rejected START during a job leaves its state intact. Latch sequence on START. Validation failures produce a held error with zero command traffic and clear the shell snapshots. Error codes 1 through 6 mean descriptor, range, RRESP, protocol, watchdog and accounting mismatch. Prioritize protocol over bus response on simultaneous errors. Keep the first fault. ACK clears the result and unlocks the host window only after quiescence.

## Scratch and descriptor

| Local byte interval, end exclusive | Owner and units |
|---|---|
| 0x0000–0x0020 | Eight little-endian 32-bit words at cmd_addr = 0 |
| 0x0020–0x1000 | Reserved |
| 0x1000–0x2000 | INT8 x, four per 32-bit word, x_src = 1024 |
| 0x2000–0x4000 | Reserved |
| 0x4000–0x10000 | Up to 6,144 results sign-extended to 64 bits, y_dst = 2048 |

Port A returns a 32-bit word one cycle after sa_re. Port B writes only when sb_we and sb_ready are both high. For lane k=0..3, q=sb_addr+16k in 64-bit words, bank=q[5:4], index={q[12:6],q[3:0]}. Use extended address arithmetic before slicing. The original SoC indexes the low 14 read and 13 write address bits. Its 16-bit logical addresses alone cannot prevent aliasing.

| Word | Encoding for this build |
|---|---|
| 0 | mode bits 1..0, 0=M0, 1=M1, 3=M3. Set interrupt bit 24. Keep informational fractions at 15..8 and 23..16. All other bits zero. |
| 1 | tile count in high 16 bits, D in low 16. D=128..4096 in multiples of 128. Tiles=1..6. |
| 2, 3, 4 | N0, N1 and SC byte bases. N1 is zero outside M1. Each used region starts on 4 KiB. |
| 5 | 0x08000400. High half y_dst in 64-bit words, low half x_src in 32-bit words. |
| 6 | Zero. No chaining or head padding. |
| 7 | N_hi bits 12..0, N_any bits 28..16. Other bits zero. Require 0 ≤ N_hi ≤ N_any ≤ D. M0 needs N_hi=0. M3 needs (0,D). |

For T tiles, each used weight region occupies 512DT bytes and scales occupy 8DT bytes. Check disjoint, wide, half-open ranges against the physical window, including the exclusive end. The core zero-extends 32-bit addresses to AW. Offset zero in the test image is a simulation address. Relocate all used bases for deployment. For tile t and column j, pair address is base + 512(tD+j). Scale group g begins at SC + 1024(tD/128+g). Each active group transfers 1,024 B once per tile. Never count passively allocated N1 bytes as reads.

## Arithmetic and policy

Use post-quantization signed INT8 x. Group size is 128. Rank by the existing 15 magnitude bins, with lower column index breaking ties within a bin. Round with the repository's budgets() rule. For N3.0, B=3 and r=0.05. For N4.0, B=4 and r=0.15. Compute f=B/(4+4r), N_any=round(fD), N_hi=round(rfD). At D=1024, N3.0 uses 37 high, 694 base-only and 293 skipped columns. N4.0 uses 134 high, 756 base-only and 134 skipped. D4 forces all 1,024 base columns.

Each pair holds two consecutive 256 B planes. P0/P1 encode sign-magnitude t in [-7,7]. R0/R1 encode two's-complement r in [-8,7]. A lane accumulates 16xt on each retained base and xr on refined columns in signed 24 bits. Multiply the group sum by unsigned s8, then reduce across groups and slices into signed 36-bit y. The bound 4096 × 128 × 120 × 255 = 16,043,212,800 fits. The reference floating result is y × s_x × S_i / 16. Keep the row scale S_i and activation scale s_x on the host. Include scale conversion and host transport in end-to-end measurements.

Optional cap for M0 and M1 only, with theta=0 and promotion off. While packing the same x, count its nonzero INT8 entries Z and replace both budgets with min(original,Z). Bin zero contains exactly zero. Every nonzero ranks ahead of every zero. Clipping either prefix removes only zero products, including cases where Z < N_hi. Preserve all strict baselines. Count Z on the existing packing pass, measure its overhead, and disable the option if the data is already resident and would need another scan. An entirely zero vector still writes every zero output. Empty scale groups can change traffic even at fixed budgets.

## Shell sequencing and verification

1. Lock inputs, clear held snapshots and validate. Pulse cmd_cfg for one cycle, then cmd_run on a separate cycle. Require busy to rise. Count accepted AR and R events per port. Reserve one credit per AR transfer and release only on accepted RLAST. Track expected beat indices independently. Hold AR while stalled. Never clamp an already asserted ARVALID because a limit changed.
2. Hold output address and data stable across stalls. Count successful four-row beats and treat all writes as provisional. Latch err throughout the command. A failing response may follow earlier writes. A late err cannot be repaired by suppressing only future stores. Never publish a partial y.
3. Wait for busy to fall after observed activity and all accepted reads to retire. Check job_done count=1, all R lengths and terminations correct, no pending requests or held writes, outputs=256T, counters 2 and 3 equal accepted R beats, counter 5 equals AR count and 11 equals one. Snapshot counter selectors 0..11 over consecutive idle cycles. Hold DONE, status and sequence until ACK. A job_done pulse by itself can accompany a failed job.
4. With a validly framed RRESP failure, allow drain, invalidate all data and forbid chaining. On missing responses, timeout or framing loss, quarantine the core and require verified isolation and outstanding-transaction recovery before reset or reuse. Do not reset only the master while the fabric can return old reads.
5. Test invalid shapes, overlap, 32-bit wrap, simultaneous writes, START while busy, delayed ACK, late SLVERR, early/missing RLAST, watchdog and a clean job after each recoverable error. Check exactly-once stores with a scoreboard. These are prospective shell tests. The included simulation tests the existing core.

## Physical evidence to collect

Run an out-of-context build, inspect width warnings, RAM inference, routing, unconstrained paths, WNS/TNS and hold slack. Constrain and time the complete board shell separately. Use one port first for a traffic generator, then four logical slices through the actual interconnect. Compare OUT=8 and 16. For a placement experiment put a separate optional global cap of three accepted bursts across all ports on both matched paths. This requires arbitration and stall-safe reservations. It cannot be modeled by setting OUT=3 in the current tag FIFOs.

Alternate D4, N3.0 and N4.0 at matched frequency, layout, workload and competing load. Warm up, then collect at least 30 paired windows per condition. Record rail, sample rate, clock, matrix count, actual accepted bytes, useful payload, elapsed time and integrated joules. Report actual AXI GB/s = bytes / seconds / 1e9, equivalent dense GB/s = matched D4 bytes / seconds / 1e9, and gross mJ/matrix = 1000 × joules / completed matrices. Report idle-adjusted energy separately. Count failures. Show individual matrix latency p50 and p95 only with individual timings. Repeat with host setup, cache operations, output readback and scale conversion included. Report host crossing separately. A physical placement result needs the same policy and weights with equivalent host gather and a specified real or emulated link.
