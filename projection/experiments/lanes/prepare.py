from pathlib import Path
import shutil,difflib,sys
d=Path(sys.argv[1])
src=Path('core/rtl/bs_lanes.sv').read_text()
ce=src
line=next(l for l in src.splitlines() if 'xq0 <=' in l)
ce=ce.replace(line+'\n    xcs <= i_col[1:0];',"""    // Only accepted operands consume xr. Keep the original synchronous read latency.
    if (i_valid && i_ready && i_kind != 2'd0) begin
      case (i_col[1:0])
        2'd0: xq0 <= xb0[i_col[11:2]];
        2'd1: xq1 <= xb1[i_col[11:2]];
        2'd2: xq2 <= xb2[i_col[11:2]];
        default: xq3 <= xb3[i_col[11:2]];
      endcase
      xcs <= i_col[1:0];
    end""").replace('registered read of every bank','registered bank reads')
ce=ce.replace('        yrd[gp][gq] <= ym[ra];',"""        // First drain overwrites this parity. Reduce must still read its last address.
        if ((e1_v && e1_p == gp && !e1_f) || (rr_en && rr_par == gp))
          yrd[gp][gq] <= ym[ra];""")
def share(s):
 a=s.index('      anew[AW')
 b=s.index(';',a)
 return s[:a]+"""      // For negative P, low nibble 15 + carry 1 advances bit 4 and preserves o[3:0].
      anew[AW*gl +: AW] = o + (aid ? {{(AW-12){cs[11]}}, cs}
                                   : {{(AW-16){cs[11]}}, cs, {4{neg}}})
                            + {{(AW-1){1'b0}}, neg}"""+s[b:]
for name,t in [('base',src),('ce',ce),('share',share(src)),('both',share(ce))]:
 p=d/name/'rtl'
 shutil.copytree('core/rtl',p)
 (p/'bs_lanes.sv').write_text(t)
 if name!='base':
  (d/(name+'.patch')).write_text(''.join(difflib.unified_diff(src.splitlines(True),t.splitlines(True),'a/rtl/bs_lanes.sv','b/rtl/bs_lanes.sv')))
 q=d/(name+'sim')/'rtl'
 shutil.copytree(p,q)
 for f,probe in [('bs_lanes','probe'),('bs_reduce','reduce')]:
  r=q/(f+'.sv')
  r.write_text(r.read_text().replace('endmodule',(Path(__file__).parent/(probe+'.svinc')).read_text()+'\nendmodule'))
