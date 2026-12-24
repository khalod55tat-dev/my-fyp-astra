"""Prove lane update from plane bits to 24-bit sum against a direct product.
Extract the actual decoder and datapath at gl=0. The generate body is shared.
Every input is free except the deployment fault parameter and fixed lane index.
"""
import subprocess,sys
from pathlib import Path
d=Path(sys.argv[1]);d.mkdir()
s=Path('core/rtl/bs_lanes.sv').read_text()
assert 'AW = 24' in s and 'L = 64' in s
bus=s[s.index('  wire  signed [7:0]  x8'):s.index('  wire [4:0] wadr')]
logic=s[s.index('    logic [1:0] code, sel;'):s.index('`ifdef BS_ASSERT')].replace('sgn[s1_b][gl]','sign_saved')
sv="""module plane(input [9:0] xr,input [1:0] s1_d,s1_pt,input sign_saved,wfresh,promo_en,
  input [23:0] aold,output ok);
  localparam integer AW=24, FAULT=0,gl=0;
  logic [23:0] anew;
  logic [0:0] snew;
"""+bus+logic+"""
  // Signed integer coefficients from the external plane definitions.
  integer coeff;
  always_comb case(s1_pt)
    0: coeff = s1_d[0] ? (s1_d[1] ? -64 : 64) : 0;
    1: coeff = (sign_saved ? -16 : 16) * integer'({1'b0,s1_d});
    2: coeff = 4 * $signed(s1_d);
    default: coeff = integer'({1'b0,s1_d});
  endcase
  wire signed [31:0] ref_sum = (wfresh ? $signed({{8{aold[23]}},aold}) : 32'sd0)
                                + coeff * $signed(xr[7:0]);
  wire want_keep = (s1_pt<2) ? (promo_en || xr[9:8]!=0) : (xr[9:8]==2);
  assign ok = (anew==ref_sum[23:0]) && (want_keep==keep) &&
              (snew[0]==((s1_pt==0)?s1_d[1]:sign_saved));
endmodule
"""
for a in ('lane','wrong_sign'):
 body=sv if a=='lane' else sv.replace('(FAULT == 7)',"(1'b1)")
 assert a=='lane' or body!=sv
 path=d/(a+'.sv');path.write_text(body)
 steps='; '.join(f'sat -set s1_pt {p} -prove ok 1 -show-ports' for p in range(4))
 log=d/(a+'.log')
 with log.open('w') as out:
  subprocess.run(['yowasp-yosys','-p',f'read_verilog -sv {path.name}; prep -top plane; check -assert; '+steps],cwd=d,stdout=out,stderr=subprocess.STDOUT,check=True)
 results=[l.split()[-1] for l in log.read_text().splitlines() if 'SAT proof finished' in l]
 assert results==['SUCCESS!',('SUCCESS!' if a=='lane' else 'FAIL!'),'SUCCESS!','SUCCESS!'],results
 print(a,results)
