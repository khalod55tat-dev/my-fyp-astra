# Run 13 | Software replay and provenance

Use a disposable restored tree. Work in research/nmp/13. The [report](REPORT.md), [design changes](REVIEW.md) and [overlap review](NOVELTY.md) interpret these experiments. The numbered sibling directories are inputs. No external model download is needed.

## Offline audit

Run the following commands with Python 3.12, NumPy, PyYAML, Pillow and DejaVu Sans. They reconstruct the matched results from the retained CSVs and regenerate the editable diagrams and SVG previews.

    python -B report.py >summary.txt
    python -B update_diagrams.py
    sha256sum -c SHA256SUMS

[Audit](audit.py) checks the nine raw suites. [Ledger](ledger.py) rebuilds the prior twelve matched token totals before adjusting normalization, selection time and mode changes. See [reconstruction](reconstruction.csv), [command costs](commands.csv), [token results](tokens.csv) and [service sensitivity](frontier.csv). These checks can detect altered inputs or inconsistent accounting. They do not rerun the simulator.

## New simulation

Use Linux, Git, unzip, GNU ld, GCC 14, CMake 3.31.6, Python 3.12.16 with development headers and NumPy 2.3.5, plus the above packages. From a fresh restore use a nonexistent build directory with internet access for the simulator and build dependencies.

    bash reproduce.sh /tmp/bs13

The [script](reproduce.sh) consolidates the capture steps. Capture used a fresh pinned clone and built the original simulator first, then built the extensions and ran the phases separately. The combined shell recipe was syntax checked. For an incremental check after simulation, run `python -B audit.py /tmp/bs13` with the built libraries and regenerated inputs present. [Verification](verification.txt) gives zero-based row indices for 55 exact repeat checks. These and calibration replays are excluded from the new job count.

* [Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da) at 7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da. [Build](build.sh) extracts the [archived package](../01/BitSieve_Ramulator.zip), applies drain.patch and installs the earlier stream and attention models. [Relink](relink.sh) uses the [generated bridge](bridge.py) and the [Run 12 linker](../12/relink.py) to vary just the frontend. [Calibration](replay.txt) includes the one-line check and D4 and N3.0 with RoBaRaCoCh, ChRaBaRoCo and MOP4CLXOR. Baseline ratios change precision.
* [Run 11 generation](../11/generate.py) and [Run 12 preparation](../12/prepare.py) reconstruct the input and trace trees. [Jobs](jobs.py) adapts those runners in memory and checks the archived trace digests, transaction counts, address alignment, issues, callbacks, group completion and end state. Main inputs are the [Run 09 plans](../README.md#local-inputs), [projection manifest](../09/manifest.json), [full head](../04/cases.json) and [competing streams](../08/bg.py). Use the stored 128-position Arabic plan at index 1. The 4,096 and 512 lengths vary KV traffic independently of the activation plan.
* [Configuration](probe.py) uses one DDR4-2400R x64 channel, one rank of 4 Gb x8 devices, open rows, FR-FCFS and all-bank refresh. New sweeps hold ChRaBaRoCo and the Run 07 foreground XOR layout fixed. This assumes control over address placement. The model starts cold for each command. One 256 B request comprises four aligned 64 B reads locked through acceptance. The competing stream has priority at burst boundaries, one burst every 64 controller ticks through foreground execution, followed by a checked drain. Fixed mode sets a quota of floor(80 × busiest slice burst count / 64) shared across sites.
* Each accelerated cycle spans five controller ticks. There are 1,200 ticks per µs. A modeled 128-bit port takes 80 ticks per complete ordered burst. The global B credit returns after the final beat. A per-slice slot remains reserved until onward transfer. An enabled bridge checks peak reservations, exact foreground burst retirements and total port occupation. C12 instead bounds lines awaiting controller completion. Raw bridge 0 bypasses the port model with C12. Raw 32 in ports.csv retains C12 with otherwise nonbinding burst slots. Values 3–8 use the specified burst cap. See [design amendment](REVIEW.md).
* L is the period in ticks per host payload line. For L positive, effective payload throughput is 76.8/L decimal GB/s. Zero indicates local execution. One local trace can be priced at multiple host command and return rates. Per-command times include setup, framing, result packing and ranking when applicable. The token ledger combines 112 projection jobs (seeds 31000–31111), 28 stride KV jobs (41000–41027) and the mean of two full INT8 head runs (131 and 197). The per-job service test checks both head runs. Existing [Run 10 append results](../10/append.csv) cover the separate 64,512 B of writes per token. All new traces are read-only. No service guarantee is inferred for writes or idle intervals.

## Raw suites

| CSV | Generator and changed factor |
|---|---|
| pilot | jobs.py, layer 13 QKV, O, gate/up, down and one KV job. Fixed work at B3/4/5/6/8, L 0/8/4 and seeds 31, 97 and bank-concentrated 731. |
| full | jobs.py, N4.0 at 4,096, C12 L 4/6/7 and B4–6 L 8/0/4. Reuse Run 12 primary.csv two-slot and kv.csv width-16 C12 L 8/0 rows separately. |
| controls | extra.py, D4 and N3.0 projections B4/5 L 8/0. |
| short | extra.py, KV alone at 512, B4–6 L 8/0/4. |
| additional | follow.py, five additional saved layer 13 O inputs B3–6 L 0/8 with pilot seeds. The pilot summary fixed.csv includes multiple kernel types. |
| lower | follow.py, N4.0 at B3 L 0/8/12, B4 L 12 and B5 L 7. |
| ports | isolate.py, C12 with ordered returns, L 8/0. |
| held | validate_fixed.py, all six saved layer 13 O inputs at B3 L 0/8/12, fixed seeds 31003, 31019, 31048, 31085, 31104 and concentrated 797. Disjoint from pilot seeds. This varies contention on existing vectors. |
| precision | precision.py, D4 and N3.0 B3 L 0/8/12. Reuse identical attention and head jobs for all policies. |

[Counts](counts.csv) distinguish foreground and background requests. The competing-client targets are exploratory. For each job require p99 ≤512 ticks and at most 4% over 256 ticks. The aggregate late share weights bursts. A single failing job excludes a configuration from the all-pass set.
