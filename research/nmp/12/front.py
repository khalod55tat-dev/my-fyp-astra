"""Generate only a Ramulator software frontend from archived Run 08."""
from pathlib import Path
s=Path('../08/streams.inc').read_text()
s=s.replace('struct Slice {','''struct Slice {
  long free_slot[2]={}, bank_free[2]={}, next_pair=0;
  int tile=-1, hdr=0, sc=16, part=0, next=0, bank=0;
''')
s=s.replace('long now=0','''int slots=0, period=0, tail=0;
long pair_wait=0, bank_wait=0, pairs=0, scales=0, headers=0, busy=0;
long now=0''')
s=s.replace('  streams=true;', '''  streams=true;
  slots=std::stoi(getenv("STAGES"));
  period=std::stoi(getenv("PERIOD"));
  tail=std::stoi(getenv("TAIL"));
  if(slots<1 || slots>2 || period<32 || tail<0)throw std::runtime_error("setup");''')
a=s.index('    // Two group banks')
b=s.index('  // Each tile finishes',a)
s=s[:a]+'''    // All slice actions launch only on 240 MHz edges. Other time is DDR ticks.
    if(now%5)continue;
    if(x.tile!=h.tile){
      if(h.part || h.sc!=16 || h.hdr)throw std::runtime_error("incomplete group");
      h.tile=x.tile; h.hdr=(nt==149?8:0);
    }
    if(h.hdr){--h.hdr; ++headers;}
    else if(h.sc){
      if(now<h.bank_free[h.bank]){bank_wait+=5;continue;}
      --h.sc; ++scales;
    } else {
      if(now<h.free_slot[h.next]){pair_wait+=5;continue;}
      if(++h.part==8){
        long launch=std::max(now+20,h.next_pair);
        busy+=launch-(now+20);
        h.free_slot[h.next]=launch+32*5;
        h.next_pair=launch+period*5;
        h.next=(h.next+1)%slots; h.part=0; ++pairs;
        if(x.end){
          long start=launch+(32+tail)*5;
          if(start<h.drain)drain_wait+=h.drain-start;
          h.drain=std::max(start,h.drain)+259*5;
          h.bank_free[h.bank]=h.drain;
          h.bank^=1; h.sc=16; ++groups;
          reduce[x.tile]=std::max(reduce[x.tile],h.drain);
        }
      } else if(x.end)throw std::runtime_error("split plane pair");
    }
    ++h.used; ++used;
    if(h.used%4==0) --left[x.tile];
    h.pe=now+20;
  }
''' +s[b:]
s=s.replace('  std::cout<<"QOS "', '''  if(scales!=16*groups || headers!=(nt==149?149*32:0) || pairs*8+scales+headers!=used)
    throw std::runtime_error("pair coverage");
  for(int k=0;k<4;++k)
    if(s[k].part || s[k].sc!=16 || s[k].hdr || s[k].drain>end)throw std::runtime_error("unfinished");
  std::cout<<"PAIRS "<<pairs<<" "<<scales<<" "<<headers<<" "<<pair_wait<<" "<<bank_wait<<" "<<busy<<std::endl;
  std::cout<<"QOS "''')
Path('streams.inc').write_text(s)
