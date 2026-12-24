# Reproduction from clean saved inputs

Use a fresh Linux workspace with Python 3.12, numpy 2.3.5, verilator 5.54.0 (verilator-cli 5.054), yowasp-yosys 0.72.0.0.post1310, make, C++20, patch, unzip, Bash and GNU coreutils. Put the S01 and S05 ZIPs alongside this unzipped report directory named opt. Match hashes in archives.sha256 by basename. Optionally restore S04 separately with the identical commands using S04 instead of S05.

```bash
set -euo pipefail
(cd opt && sha256sum --quiet -c SHA256SUMS)
unzip -q BitSieve_RTL_S05.zip -d restored
cd restored
sha256sum --quiet -c SHA256SUMS
python3 restore.py ../BitSieve_RTL_S01.zip
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
p=$(realpath ../opt)
d=$PWD/../work
bash "$p/start.sh" "$d"
for a in base ce share both; do
 python3 "$p/check.py" "$d" "$a" | tee "$d/$a.stats"
 bash "$p/map.sh" "$d/$a" "$d/$a.map"
done
bash "$p/mask.sh" "$d"
bash "$p/board.sh" "$d"
bash "$p/maskboard.sh" "$d"
bash "$p/activitypins.sh" "$d"
bash "$p/pins.sh" "$d"
python3 "$p/prove.py" "$d"
bash "$p/depth.sh" "$d"
python3 "$p/summary.py" "$d" > "$d/summary.txt"
for a in base ce share both mask; do
 cmp "$d/$a.csv" "$p/evidence/$a.csv"
 cmp <(grep '^PASS' "$d/$a.log") <(grep '^PASS' "$d/base.log")
 grep -q 'Found and reported 0 problems' "$d/$a.map"
done
for a in ce share both mask; do cmp "$d/$a.patch" "$p/$a.patch"; done
for a in base mask; do cmp "$d/$a-mon.csv" "$p/evidence/$a-mon.csv"; done
```

Use a shell with python and python3 pointing at the same environment. Full ABC9 attempt lut.sh is optional and excluded from the comparison. Check for final statistics even if its process exits successfully. Direct tests add simulation-only counters to both modules in separate copies. The pins functional builds are clean. Pins monitor builds are additional copies. Every patch applies independently with patch -p1 from a COPY of the restored core directory. Do not stack the patches. mask includes both earlier edits. Never synthesize the probe files.

## Data definitions

- reference/S05-direct.csv is the common expected table. check.py requires an exact metrics match to this archived checkpoint table for every process. The CSV includes all 12 hardware counters. Every metrics process also runs the original C++ result, address, credit, response and accounting checks with assertions enabled. The regenerated vectors use S05 sim/cases.py and the restored Python model. board.sh and maskboard.sh compare the pins CSV and edge logs byte for byte. Each *.log has additional direct tests. Its final counters span multiple commands and are excluded from the activity comparisons.
- Direct and pins tests use S05 sim/shell.cpp. AR offers have 78% readiness and due reads have 85% offer probability, reduced to 38% and 48% for seed 7. Due delay is 20–149 cycles. Stalled offers hold. The direct model drives store_ready at 85% or 35% for seed 7. Pins hardwire readiness. Same seeded draw order within each comparison. No shared DDR scheduler. EXEC includes one observation cycle per job. stat6 counts non-idle ports without RVALID over the controller window. stat7 counts blocked router outputs. Stall counts overlap.
- *.csv excluding board and reference tables contain monitor events. slice_cycles = four times EXEC. operands counts accepted non-scale beats. drain and first count e1_v and its fresh subset. reduce counts rr_en over slices. Logical x bank reads are 4 per slice-cycle or 1 per operand. Logical y bank reads are 8 per slice-cycle or 4 × (drain − first + reduce). These are calculated from measured events and the RTL predicates. They exclude writes. The monitor asserts no simultaneous e1 and reduction access to the same parity. The issue reservation assertion checks queue occupancy plus in-flight data.
- *_flips are pre-edge Hamming distances to the previous sample during EXEC, including invalid cycles. x covers four 10-bit xq registers per slice. y covers eight 36-bit yrd outputs per slice. rr covers four 144-bit partial buses. sum covers one 144-bit combinational reduction result. valid_sum is a1 cycles. y_stall is valid without ready at bs_reduce. Counts overlap electrically and must not be added. Two-state initialization, retained stale data and the precise test mix affect results. No glitch, capacitance, clock-tree, address-path or internal RAM energy is captured. summary.txt columns are arm, seed, signal, before, after, percentage change, lower, tied and higher counts.
- Record of a discarded harness invocation — the first local call supplied 7 as a race ID. Only IDs 1 through 6 are defined in S05 sim/regress.py. ID 7 applied the wrong expected response after RVALID. The corrected runner tests all six valid scenarios on every arm. No source fixture or RTL adjustment was made to pass the test.
