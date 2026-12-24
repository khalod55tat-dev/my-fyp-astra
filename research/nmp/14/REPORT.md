# 14 · Final design review | 21 December 2026

**Hold RTL approval.** Keep A3.1 frozen and B3 as a software design reference. The host-link saving is robust under the stated transfer contract. A speedup depends on the link and a service guarantee is unsupported. This closes the 14 sessions. Khalid must give a later instruction before any hardware work.

[Final PDF](BitSieve_Design_Review.pdf) · [Editable diagrams](../13/BitSieve_B3.drawio) · [Detailed datapath](../12/DESIGN.md) · [Credit amendment and verification](../13/REVIEW.md) · [Replay](REPLAY.md)

## New evidence

1. **Placement crossover.** The [matched N4.0 results](comparison.csv) narrow the sustained-demand crossover from 6.4–9.6 to 6.982–7.680 GB/s. All 112 projections win at the lower new point and all lose at the upper. The modeled 4,096-position token improves from 98.807 to 86.581 ms at 6.4 GB/s, yet slows from 86.186 to 86.560 ms at 9.6 GB/s. Foreground DDR/AXI remains 620,020,736 B. The host-link payload falls from 620,206,528 to 1,949,120 B. [Stage attribution](delta.csv) assigns only 3.564 ms of the 12.226 ms saved to the steered projections. The full INT8 head and dense attention supply the balance.
2. **Equal competing work.** Fixed background quotas give 198,822,144 B of competing reads at each site. At 6.4 GB/s, host/near time is 1.196×. At 9.6 GB/s it is 0.995×. The sign survives. All 142 ordinary read jobs passed the exploratory service rule in every pair. The competing stream stops earlier in fixed mode.
3. **Failure attribution.** [Single-bank tests](service.csv) show 20.90% late when alone at 4.8 GB/s. With B3 this rises to 98.79%. At 2.743 GB/s the client passes all six quotas alone and none alongside either engine. It passes all six at 1.92 GB/s across all three conditions. These are different prefixes of seed 797. No universal rate limit follows.
4. **Can faster output repair the loss?** [Early packing](retire.csv) issues four provisional rows per cycle during reduction. It saves 0.358 ms at each tested period and still loses at 9.6 GB/s. At 6.4 GB/s the modeled ratio becomes 1.146×. A 40-tick block can overflow the assumed buffer. Keep whole-output staging.
5. **Repeatability.** [Validation](verified.txt) and [raw counts](summary.txt) cover 984 new jobs, 110,989,832 checked 64 B reads and zero new writes. All 438 repeated Run 13 jobs and all six original precision replays matched. Software-only pair checks repeated against [saved outputs](../12/checks.txt). No fresh language labels. All model timing, energy and feasibility limitations in the PDF apply.

## Evidence limits

The [prior-art review](../13/NOVELTY.md) and PDF page 13 bound the claim. [GRINQH](https://arxiv.org/abs/2606.23419) precedes the precision concept, [SC26](https://sc26.supercomputing.org/proceedings/posters/poster_pages/src_post129.html) and [LATTIX](https://spice.cs.umd.edu/2026_papers/LATTIX.pdf) cover sparse PIM, and [UMDAM](https://arxiv.org/abs/2511.03293) covers mapping. The contribution is the matched placement study including ordered credit release. [AMD UG1085](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics) limits the KV260 interpretation to an emulated boundary. The physical map, continuous mixed traffic, real host costs, extra power and independent long-context quality remain unresolved. No implementation is authorized.
