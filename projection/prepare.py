"""Restore local test inputs and optionally reconstruct the original design-kit core."""
import argparse
from pathlib import Path
import hashlib
import shutil
import subprocess

root = Path(__file__).resolve().parent
core = root / 'core'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--baseline', action='store_true', help='also build work/run31 in a fresh directory')
args = parser.parse_args()
def check(tree, profile):
    subprocess.run(['sha256sum', '--quiet', '-c', root / 'provenance' / profile], cwd=tree, check=True)

for line in (root / 'provenance/profile.sha256').read_text().splitlines():
    digest, name = line.split()
    target = core / name
    if not target.exists() and name.startswith('./sim/'):
        data = (root.parent / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit('Run 8 input mismatch: ' + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write(data)
check(core, 'profile.sha256')
print('PASS S06 core and Run 8 fixtures')
if args.baseline:
    dest = root / 'work/run31'
    shutil.copytree(core, dest)
    for patch, profile in [('lanes_20261223','s05/profile'), ('router','s04/profile'), ('widths','upstream')]:
        subprocess.run(['patch','--batch','--fuzz=0','-R','-p1','-i',
                        root/'provenance'/(patch+'.patch')],cwd=dest,check=True)
        check(dest, profile+'.sha256')
    print('PASS original design-kit inputs in work/run31')
