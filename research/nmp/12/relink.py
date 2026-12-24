"""Optional fast rebuild from the existing Run 11 CMake objects on the same Linux host."""
import sys,subprocess,shlex
from pathlib import Path
old=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(exist_ok=True)
if not (out/'python').exists():(out/'python').symlink_to(old/'python')
src=old/'src/ramulator/frontend/impl/memory_trace/loadstore_trace.cpp'
(out/'front.cpp').write_text(src.read_text().replace('#include "streams.inc"','#include "'+str(Path('streams.inc').resolve())+'"'))
subprocess.run(['g++','-fPIC','-std=c++20','-O1','-DNDEBUG',*['-I'+str(old/d) for d in ['ext/yaml-cpp/include','ext/fmt/include','src']],'-c',str(out/'front.cpp'),'-o',str(out/'front.o')],check=True)
cmd=shlex.split((old/'build/CMakeFiles/ramulator.dir/link.txt').read_text())
cmd[cmd.index('-o')+1]=str(out/'libramulator.so')
cmd=[str(out/'front.o') if a.endswith('/loadstore_trace.cpp.o') else a for a in cmd if not a.startswith('-Wl,--dependency-file')]
assert str(out/'front.o') in cmd
subprocess.run(cmd,cwd=old/'build',check=True)
