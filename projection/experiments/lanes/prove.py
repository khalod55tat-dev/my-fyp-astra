from pathlib import Path
import sys,re,subprocess
d=Path(sys.argv[1])
def expr(a):
 t=(d/a/'rtl/bs_lanes.sv').read_text()
 return re.search(r'anew\[AW\*gl \+: AW\] = ([^;]+);',t).group(1)
assert expr('base')==expr('ce') and expr('both')==expr('share')
for mode in ['proof','mutant']:
 e=expr('share')
 if mode=='mutant':
  e=e.replace('{4{neg}}',"4'b0000")
 f=d/(mode+'.sv')
 f.write_text("""module compare(input signed [23:0] o,input signed [11:0] cs,input aid,neg,output ok);
localparam integer AW=24;
wire [23:0] lhs="""+expr('base')+';\nwire [23:0] rhs='+e+""";
assign ok=(lhs==rhs);
endmodule
""")
 log=d/(mode+'.txt')
 with log.open('w') as out:
  subprocess.run(['yowasp-yosys','-p',f'read_verilog -sv {f}; prep -top compare; sat -prove ok 1 -show-ports'],stdout=out,stderr=subprocess.STDOUT,check=True)
 assert ('SUCCESS!' if mode=='proof' else 'FAIL!') in log.read_text()
