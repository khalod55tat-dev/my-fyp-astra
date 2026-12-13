"""Summarize one rail and one matrix configuration per CSV. Use non-overlapping runs.
Required headers: cycles,clock_hz,bytes,useful_bytes,matrices,seconds,joules,idle_w
Seconds and joules must cover exactly the completed matrices. Report the rail and method separately.
"""
import csv
import math
import statistics
import sys

def summarize(rows):
    count = 0
    gross = idle = wall = total = payload = 0.
    times = []
    for record in rows:
        cycles, clock, got, useful, n, elapsed, energy, idle_w = [
            float(record[k]) for k in 'cycles clock_hz bytes useful_bytes matrices seconds joules idle_w'.split()]
        if not all(math.isfinite(v) for v in (cycles,clock,got,useful,n,elapsed,energy,idle_w)):
            raise ValueError('Nonfinite observation')
        if (min(cycles,clock,n,elapsed)<=0 or min(useful,energy,idle_w)<0 or got<useful or
            not all(v.is_integer() for v in (n,cycles,got,useful))):
            raise ValueError('Invalid counters')
        count+=int(n)
        wall+=elapsed
        gross+=energy
        idle+=idle_w*elapsed
        total+=got
        payload+=useful
        times.append(cycles/clock/n*1e6)
    if not count: raise ValueError('No completed matrices')
    return dict(matrices=count, run_mean_median_us=statistics.median(times),
                run_mean_p95_us=sorted(times)[math.ceil(.95*len(times))-1],
                axi_GB_s=total/wall/1e9, useful_GB_s=payload/wall/1e9,
                gross_mJ_matrix=1000*gross/count, dynamic_mJ_matrix=1000*(gross-idle)/count)
if __name__=='__main__':
    with open(sys.argv[1],newline='') as fp:
        for k,v in summarize(csv.DictReader(fp)).items(): print(k,v)
