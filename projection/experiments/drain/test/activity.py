# Instrument only the baseline. Count transitions of the physical accm bits
# that the exact 22-bit representation would remove. Ignore uninitialized slots.
from pathlib import Path
import shutil
shutil.copytree('base','mon')
p=Path('mon/rtl/bs_lanes.sv')
s=p.read_text().replace('  // ---------------- s8 buffer',"""  // Simulation only, one report per slice per process.
  longint unsigned changed=0, upper=0, writes=0, revisits=0;
  bit [31:0] written='0;
  always @(posedge clk) if (s1_v && !s1_sc && keep) begin
    writes++;
    if (written[wadr]) begin
      revisits++;
      changed += $countones(aold ^ anew);
      for (int j=0;j<64;j++) begin
        if (anew[24*j+23 -: 2] != {2{anew[24*j+21]}}) $fatal(1,"22 bit bound");
        upper += $countones(aold[24*j+23 -: 2] ^ anew[24*j+23 -: 2]);
      end
    end
    written[wadr]=1;
  end
  final $display("ACT,%0d,%0d,%0d,%0d",writes,revisits,changed,upper);
  // ---------------- s8 buffer""")
p.write_text(s)
