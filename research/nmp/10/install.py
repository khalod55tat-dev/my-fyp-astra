"""Extend the disposable simulator only, after the archived smoke replay."""
from pathlib import Path
import sys
base=Path(sys.argv[1])/'src/ramulator'
d=base/'frontend/impl/memory_trace'
p=d/'streams.inc'
s=p.read_text()
assert s==Path('../08/streams.inc').read_text()
s=s.replace('nt==149?2097152:65536','nt==149?2097152:262144')
s=s.replace('long now=', '''int work=std::stoi(getenv("KV_COST")),slots=std::stoi(getenv("KV_SLOTS"));
long now=''')
s=s.replace('x.tile>=2','x.tile>=slots').replace('x.tile-2','x.tile-slots')
a=s.index('    // Two group banks')
b=s.index('    ++h.used;',a)
s=s[:a]+s[b:]
s=s.replace('h.drain=h.pe+259*5;', 'h.drain=h.pe;')
s=s.replace('260*5;', 'work*5;')
p.write_text(s)
# Additional ordinary ST trace. Force long guard and independently check final WR issues.
p=d/'loadstore_trace.cpp'
s=p.read_text().replace('size_t reads_pending = 0;', 'size_t reads_pending = 0; long elapsed=0;')
s=s.replace('if (m_trace_count >= m_trace_length) return;', '++elapsed; if (m_trace_count >= m_trace_length) return;')
s=s.replace('if (!t.is_write) req.callback', 'if(req.size_bytes!=64 || t.addr%64)throw std::runtime_error("size");\n    if (!t.is_write) req.callback')
s=s.replace('&& reads_pending == 0;', '&& reads_pending == 0 && (!getenv("KV_STORE") || elapsed>=8192);')
# Avoid null getenv in ordinary trace mode
(d/'streams.inc').write_text((d/'streams.inc').read_text().replace('std::stoi(getenv("KV_COST"))','(getenv("KV_COST")?std::stoi(getenv("KV_COST")):0)').replace('std::stoi(getenv("KV_SLOTS"))','(getenv("KV_SLOTS")?std::stoi(getenv("KV_SLOTS")):2)'))
p.write_text(s)
p=base/'controller/impl/generic_ddr_controller.cpp'
s=p.read_text()
needle='retire_request(cand.it, *cand.buffer);'
assert s.count(needle)==1
s='#include <iostream>\n'+s.replace(needle,'''if(cand.it->type_id==Request::Type::Write && getenv("KV_STORE"))
        std::cout<<"WRITE "<<cand.it->addr<<" "<<m_clk<<std::endl;
      '''+needle)
p.write_text(s)
