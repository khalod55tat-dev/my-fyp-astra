"""Specialize the prior software stream model for up to 149 physical tiles."""
from pathlib import Path
s=Path('../03/streams.inc').read_text()
def edit(a,b,n=1):
    global s
    assert s.count(a)==n
    s=s.replace(a,b)
edit('[6]={}', '[149]={}',3)
edit('int nt=0','int next_tile=0;\nint nt=0')
edit('tile>5','tile>148')
edit('now>2000000','now>60000000')
edit('s[4].v.size()!=65536','s[4].v.size()!=3145728')
edit('for(int t=0;t<nt;t++) {','for(;next_tile<nt;next_tile++) {\n    int t=next_tile;')
edit('  return true;', '''  std::cout<<"TILES";
  for(int t=0;t<nt;t++) std::cout<<" "<<finish[t];
  std::cout<<std::endl;
  return true;''')
Path('streams.inc').write_text(s)
