import re,pathlib
for arm in ('compact','both'):
    rtl=pathlib.Path(f'work/{arm}/rtl/bs_router.sv').read_text()
    push=re.search(r'push_data = (.*?);',rtl)[1]
    pop=re.search(r' h = (.*?);',rtl)[1].replace("q[rp]","stored")
    pathlib.Path(f'work/{arm}.sv').write_text(f"""module packtest(input [37:0] tq_tag,output ok,legal);
wire [19:0] stored = {push};
wire [37:0] h = {pop};
assign legal=(tq_tag[37:26]<6 && tq_tag[24:20]==16 && tq_tag[3:0]==0 && tq_tag[19:18]!=3);
assign ok=h==tq_tag;
endmodule
""")
