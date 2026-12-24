"""Patch the session 03 software frontend, retaining its miss and PE timing."""
from pathlib import Path
s=Path('../03/streams.inc').read_text()
def change(a,b):
    global s
    assert s.count(a)==1
    s=s.replace(a,b)
change('long when=0;','long when=0; bool local=false;')
change('long now=0,','long port=0, hits=0, port_stalls=0;\nlong now=0,')
change('bool(end && w==3)','bool((end&1) && w==3),false,0,bool(end&2)')
change('    if (L && wire>now){++link_wait; break;}', '''    if(h.v[h.pushed].local){
      if(now<port){++port_stalls; continue;}
      port=now+5;
      h.v[h.pushed++].when=port;
      tx=(k+1)%4;
      continue;
    }
    if (L && wire>now){++link_wait; continue;}''')
change('    if (L) break;','    // Other slices may use the local port while the link is busy.')
change('    Request req(x.addr,Request::Type::Read);','''    if(x.local){
      if(src==4 || x.addr%64 || x.ready) throw std::runtime_error("invalid local line");
      x.ready=true; ++hits; ++h.sent;
      h.peak=std::max(h.peak,(h.sent+3)/4-h.pushed/4);
      if(h.peak>size_t(depth)) throw std::runtime_error("credit overflow");
      if(h.sent%4==0) src=-1;
      ++now;
      return;
    }
    Request req(x.addr,Request::Type::Read);''')
change('<<bg_latency<<std::endl;', '<<bg_latency<<" "<<hits<<" "<<port_stalls<<std::endl;')
Path('streams.inc').write_text(s)
