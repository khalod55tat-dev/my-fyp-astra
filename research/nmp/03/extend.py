"""Generate the new C++ frontend from the verified session 02 source."""
from pathlib import Path
s=Path('../02/streams.inc').read_text()
def edit(old,new):
    global s
    assert s.count(old)==1
    s=s.replace(old,new)
edit('reduce[2]={0,0}', 'reduce[6]={}')
edit('size_t total=0, used=0;', '''size_t total=0, used=0, left[6]={};
int nt=0, quantum=1, streak=0, prev=-1;
long finish[6]={}, end_tick=0, parity_wait=0, fg_latency=0, bg_latency=0;
int background_due(){
  if(s[4].v.empty()) return 0;
  long horizon=end_tick ? std::min(now,end_tick-1) : now;
  return int(horizon/pace+1);
}''')
edit('streams=true;', '''streams=true;
  quantum=std::stoi(getenv("BS_Q"));
  if(quantum<1) throw std::runtime_error("bad quantum");''')
edit('tile>1','tile>5')
edit('add(k); total+=4;', '''add(k); total+=4; ++left[tile]; nt=std::max(nt,tile+1);''')
edit('s[4].v.size()!=2048','s[4].v.size()!=65536')
edit('    // Two group banks.', '''    if(x.tile>=2 && (!finish[x.tile-2] || now<finish[x.tile-2])){
       ++parity_wait; continue;
    }
    // Two group banks.''')
edit('  // One FIFO per slice.', '''  // Each tile finishes once all its groups have launched their drains.
  // left counts bursts, decremented on each fourth line below.
  for(int t=0;t<nt;t++) {
    if(left[t]) break;
    if(!finish[t]) finish[t]=std::max(reduce[t], t?finish[t-1]:0L)+260*5;
  }
  end_tick=finish[nt-1];
  // One FIFO per slice.''')
edit('++h.used; ++used;', '''++h.used; ++used;
    if(h.used%4==0) --left[x.tile];''')
edit('if (s[4].sent<s[4].v.size() && long(s[4].sent/4)*pace<=now) src=4;', '''if (4*background_due()>int(s[4].v.size())) throw std::runtime_error("background exhausted");
    if (int(s[4].sent)<4*background_due()) src=4;''')
edit('src=k;rr=(k+1)%4;break;', '''src=k;
          streak=(prev==k ? streak+1:1); prev=k;
          if(streak>=quantum){ rr=(k+1)%4; streak=0; } else rr=k;
          break;''')
edit('r.ready=true;', '''r.ready=true;
      if(k==4) bg_latency+=now-long(i/4)*pace;
      else fg_latency+=now-r.when;''')
edit('++reads_pending; ++h.sent;', 'x.when=now; ++reads_pending; ++h.sent;')
edit('''  if (used!=total || reads_pending || s[4].sent!=s[4].v.size()) return false;
  long end=reduce[0]+260*5;
  if (reduce[1]) end=std::max(end,reduce[1])+260*5;
  if (now<=end) return false;''','''  long end=end_tick;
  if (!end || now<=end || used!=total || reads_pending || int(s[4].sent)!=4*background_due()) return false;''')
edit('  std::cout<<std::endl;', '''  std::cout<<" "<<parity_wait<<" "<<fg_latency<<" "<<bg_latency<<std::endl;''')
Path('streams.inc').write_text(s)
