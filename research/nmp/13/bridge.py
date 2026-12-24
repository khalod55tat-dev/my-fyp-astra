"""Software-only bridge. Each slice: one ordered 128-bit channel at 240 MHz."""
from pathlib import Path
import sys
def patch(src):
    s=src.read_text()
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    edit('struct Slice {','''struct Slice {
  size_t arriving=0, delivered=0;
  long ready_at=0;''')
    edit('bool streams=false;', '''bool streams=false;
int bridge=0, booked=0, high=0, limit=0;
long credits_out=0, credits_back=0, port_busy=0;''')
    edit('  streams=true;', '''  streams=true;
  bridge=std::stoi(getenv("BRIDGE"));
  limit=std::stoi(getenv("SLOTS13"));''')
    edit('  const int first=tx;', '''  // Address-side credit is released on final ordered beat in the endpoint.
  // One 64-byte line may be in transit per slice. Reservation owned from first accept.
  // Receive into the original 8 burst slots. Forward only fully received lines.
  if(bridge && now%5==0){
    for(int k=0;k<4;k++){
      auto& h=s[k];
      if(h.arriving>h.delivered && now>=h.ready_at){
        if(++h.delivered%4==0){
          if(--booked<0)throw std::runtime_error("underflow 13");
          ++credits_back;
        }
      }
      if(h.arriving==h.delivered && h.arriving<h.sent && h.v[h.arriving].ready){
        ++h.arriving;h.ready_at=now+20;
      }
      if(h.arriving>h.delivered)port_busy+=5;
    }
  }
  const int first=tx;''')
    edit('if (h.pushed>=h.sent ||','if ((bridge && h.pushed>=h.delivered) || h.pushed>=h.sent ||')
    edit('else if(bound && live+4>bound)', 'else if(bridge ? (booked>=limit) : (bound && live+4>bound))')
    edit('peak=std::max(peak,++live);','''if(bridge && h.sent%4==0){
          high=std::max(high,++booked);++credits_out;
          if(booked>limit)throw std::runtime_error("overflow 13");
        }
        peak=std::max(peak,++live);''')
    edit('  delays.resize(cnt);','''  if(bridge && (booked || credits_out!=credits_back || credits_back*4!=long(total) ||
         port_busy!=long(total)*20))throw std::runtime_error("bridge drain");
  std::cout<<"BRIDGE "<<high<<" "<<credits_back<<" "<<port_busy<<std::endl;
  delays.resize(cnt);''')
    return s
for kind,p in [('pair',Path('../12/streams.inc')),('kv',Path(sys.argv[1])/'src/ramulator/frontend/impl/memory_trace/streams.inc')]:
    d=Path(kind);d.mkdir(exist_ok=True)
    (d/'streams.inc').write_text(patch(p))
