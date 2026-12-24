"""Add optional stream model to a disposable drain-patched Ramulator source."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'src/ramulator/frontend/impl/memory_trace/loadstore_trace.cpp'
s=p.read_bytes()
assert b'reads_pending' in s and b'streams.inc' not in s
for a,b in [('    init_trace(m_trace_path);','    if (getenv("BS_L")) {load_streams();return;}'),
            ('  void tick() override {','#include "streams.inc"')]:
    assert s.count(a.encode())==1
    s=s.replace(a.encode(),b.encode()+b'\r\n'+a.encode())
for a,b in [('  void tick() override {','    if (streams){cycle_streams();return;}'),
            ('  bool is_finished() override {','    if (streams) return done_streams();')]:
    assert s.count(a.encode())==1
    s=s.replace(a.encode(),a.encode()+b'\r\n'+b.encode())
p.write_bytes(s)
p.with_name('streams.inc').write_bytes(Path('streams.inc').read_bytes())
