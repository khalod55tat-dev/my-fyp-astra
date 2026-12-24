# BitSieve A3.1 projection | 22 December 2026

**Keep OUT=16, ORD=1 and PF=0. Route split.patch first.** Moving only the tag write in bs_router into a synchronous process eliminated the isolated tool's 608 tag flip-flops and 570 generic muxes per router at the cost of three RAM32M16 primitives. No measured cycle change. This is a mapping opportunity until Vivado confirms it. No production change was made.

## Ranked decisions

1. **Adopt for the next controlled build** — split.patch, independent of policy and platform. Separate an unreset memory write from the asynchronously reset pointer logic, gating writes with rst_n and tq_push. Preserve the asynchronous read, pointer, occupancy, output register, credit timing and error handling. The 898 Yosys equivalence points all passed after memory lowering and async2sync. This is synchronous two-state equivalence with matched state, excluding reset recovery timing and physical mapping.
2. **Test later** — both.patch (split plus compact) only if routing or LUTRAM pressure remains. The extra saving over split is one RAM32M16, nine FDCE and three CARRY4 per isolated router. compact.patch alone is a separate control. Keep the projection-only define off elsewhere. Prefer split if the routed difference is negligible.
3. **Reject for this sprint** — halving OUT costs 18.56% more aggregate cycles and 44.19% more in seed 7. Doubling OUT saves 0.0099%, regresses three pairs and exceeds S04's monitor contract. PF1 and PF2 each save 16 cycles total, all on o_N40 seed 7. Keep the current plan port, dispatch order and two-tile guard.
4. **Test later** — any extra return buffering or earlier drain release. In few_cap seed 2, 777 port-cycles of R backpressure coincide in the same run with 1,175 stat7 stalls, but the final R is already at cycle 1,392 of 2,015. A FIFO can move waiting upstream without shortening the drain. Require end-of-command savings with identical output and fault behavior.

## Matched core simulation

S04 restored from S01. S=4, AW=40, TOPK=0, FAULT=FAULT_CTL=0, ORD=1 throughout. The default OUT=16 and PF=0 change one at a time. Original 24-bit group arithmetic and 36-bit outputs. Each arm passed 19 cases × 4 seeds, 184,320 signed rows, 371,040 bursts, 5,936,640 beats and 94,986,240 accepted bytes. The three code variants reproduced every baseline CSV field byte for byte. Each policy uses its own golden output. The suite includes D4, N3.0, N4.0, S2.5, optional zero caps, six tiles and 4,128 plan entries. No cross-policy speedup is credited.

|Arm|Cycles|Requested B/cycle|Rows/1k cycles|AR wait|R wait|Pending idle|Head not due|Faster/tied/slower|
|---|---:|---:|---:|---:|---:|---:|---:|---|
|S04, split, compact, both (each)|2,273,687|41.7763|81.0666|259,364|3,402|2,634,371|46,698|0/76/0|
|OUT8|2,695,610|35.2374|68.3778|258,055|2,980|4,290,085|1,699,396|0/7/69|
|OUT32|2,273,463|41.7804|81.0746|259,142|3,401|2,634,410|46,699|4/69/3|
|PF1|2,273,671|41.7766|81.0671|258,748|3,402|2,634,320|46,619|1/75/0|
|PF2|2,273,671|41.7766|81.0671|258,652|3,402|2,634,316|46,613|1/75/0|

Useful payload is the golden-requested AXI data including scales and strict-policy zeros. This aggregate weights long cases more heavily. Only 1.77% of baseline pending gaps precede the head's due cycle. Most reflect the imposed R service gaps. OUT8 exposes latency while OUT32 cannot improve imposed service. In gu_syn_N30 seed 7, identical 2,408,448 bytes take 112,143 / 77,625 / 77,533 cycles at depths 8 / 16 / 32. Four independent ordered ports are an abstraction. There is no shared DDR contention model here.

**Overlap.** bs_dispatch already grants while the plan is being built (300 of 1,776 grants observed before plan_done). Demand waited on the picker 1,083 cycles and on the tile window zero. bs_replay saw 1,517 plan-conflict cycles, just 0.067% of total cycles and potentially hidden by outstanding data. Even max_plan seed 2 has 273 conflicts and 88 picker waits in 85,728 cycles. bs_agu already starts claiming the next unit after issuing its final address. Keep bs_router credit release on accepted RLAST and bs_lanes group-end interlock. Full occupancy (7,834,797 port-cycles) is not a count of lost cycles.

**Controls.** Seeds 1, 2, 3 use 70% AR ready, 80% eligible R opportunity, 40–160 cycle due delay and always-ready output. Seed 7 uses 40%, 50%, 100–400 and 40%. Deterministic draws are indexed by cycle and port, delay by port and issue ordinal. Held R beats remain valid. This prevents one arm's handshake count from shifting subsequent random draws. The separate S04 direct shell replay uses its original memory model. See README.md for exact counters. The December 21 synthetic suite used different vectors and stimulus and is excluded from deltas.

## Structural and energy evidence

YoWASP Yosys 0.72, synth_xilinx xcup, one bs_router only, before LUT mapping, identical flags. All six structural checks passed. These counts cannot be summed as device LUTs or extrapolated to the full top. Vivado may already infer the original memory or prune tag bits across hierarchy.

|Variant|FDRE|FDCE|Generic mux|RAM32M16|CARRY4|
|---|---:|---:|---:|---:|---:|
|S04|608|182|590|0|13|
|split|0|182|20|3|13|
|compact|320|173|320|0|10|
|both|0|173|20|2|10|
|OUT8|304|179|286|0|12|
|OUT32|1,216|185|1,198|0|15|

Activity proxy only. Split retains 14,099,520 logical tag bit writes. Compact and both reduce that to 7,420,800 (38 to 20 bits per push). Constant fields may already have low switching. These are write opportunities, not measured transitions, capacitance or joules. No Vivado, KV260, Synopsys, post-route timing or power results.

[Source review](SOURCES.md) · [Build handoff](BUILD.md) · [Verification handoff](VERIFY.md) · [Replay](README.md)
