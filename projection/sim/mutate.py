"""Instrument a disposable copy of the DUT at the core/shell boundary."""
from pathlib import Path
import sys
s=Path('rtl/bs_projection.sv').read_text()
def replace(old,new):
    global s
    assert s.count(old)==1
    s=s.replace(old,new)
replace('.stat_data(stat)', '.stat_data(raw_stat)')
replace('    wire [63:0] stat;', '''    wire [63:0] raw_stat;
    wire [63:0] stat=seq==32'hbaad0005 ?
        {28'h8000abc,selector,raw_stat[31:0]} : raw_stat;''')
replace('.araddr(m_araddr)', '.araddr(raw_ar)')
replace('.sb_we,.sb_addr,.sb_wdata', '.sb_we,.sb_addr(raw_sb),.sb_wdata')
replace('    bs_core #','''    wire [159:0] raw_ar;
    wire [15:0] raw_sb;
    // Exclusive end of the last possible AW=40 burst needs a 41st bit.
    assign m_araddr=seq==32'hbaad0001 ? {4{40'hff_ffff_ff00}} : raw_ar;
    assign sb_addr=stores!=1 ? raw_sb :
        seq==32'hbaad0002 ? 16'd2048 :
        seq==32'hbaad0003 ? 16'd2050 :
        seq==32'hbaad0004 ? raw_sb | 16'h2000 : raw_sb;
    bs_core #''')
Path(sys.argv[1]).write_text(s)
