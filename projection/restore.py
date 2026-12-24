"""Populate omitted, unchanged files only, from the S01 ZIP or a pinned Run 31 tree."""
from pathlib import Path
from hashlib import sha256
import sys, zipfile, tempfile, subprocess
root=Path(__file__).resolve().parent
def manifest(name):
    return {path.removeprefix('./'):digest for digest,path in
            (line.split() for line in (root/'provenance'/name).read_text().splitlines())}
def verify(data,digest,name):
    if sha256(data).hexdigest()!=digest:
        raise SystemExit('SHA256 mismatch: '+name)
def patch(tree,reverse=False):
    subprocess.run(['patch','--batch','--fuzz=0','-p1','-R' if reverse else '-N',
                    '-i',str(root/'provenance/widths.patch')],cwd=tree,check=True)
original=manifest('upstream.sha256')
profile=manifest('profile.sha256')
s05=manifest('s05/profile.sha256')
previous=manifest("s04/profile.sha256")
if original.keys()!=profile.keys() or len(original)!=25: raise SystemExit('manifest disagreement')
if len(sys.argv)!=2: raise SystemExit('usage: python3 restore.py PATH_TO_S01_ZIP_OR_RUN31_ROOT')
source=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    def stage(path,data):
        dst=tmp/path
        dst.parent.mkdir(exist_ok=True,parents=True)
        dst.write_bytes(data)
    if source.is_file():
        verify(source.read_bytes(),'703a965107ac3fbbc4d4131e34d120756147f7c0c1f48d9a835f4af62815fc27',source.name)
        with zipfile.ZipFile(source) as z:
            for path in profile:
                data=z.read('core/'+path)
                verify(data,previous[path],path)
                stage(path,data)
        patch(tmp,True)
    else:
        for path in original: stage(path,(source/path).read_bytes())
    for path in original: verify((tmp/path).read_bytes(),original[path],path)
    patch(tmp)
    for path in profile: verify((tmp/path).read_bytes(),previous[path],path)
    subprocess.run(["patch","--batch","--fuzz=0","-p1","-N","-i",str(root/"provenance/router.patch")],cwd=tmp,check=True)
    for path in profile: verify((tmp/path).read_bytes(),s05[path],path)
    subprocess.run(["patch","--batch","--fuzz=0","-p1","-N","-i",str(root/"provenance/lanes_20261223.patch")],cwd=tmp,check=True)
    missing=[]
    for path in profile:
        data=(tmp/path).read_bytes()
        verify(data,profile[path],path)
        dst=root/'core'/path
        if dst.exists(): verify(dst.read_bytes(),profile[path],path)
        elif original[path]!=profile[path]: raise SystemExit('Missing modified RTL: '+path)
        else: missing.append((dst,data))
    for dst,data in missing:
        dst.parent.mkdir(exist_ok=True,parents=True)
        with dst.open('xb') as f: f.write(data)
print('PASS 25 Run 31 inputs, 25 S04 hashes, 25 S05 hashes, 25 candidate hashes, restored',len(missing),'unchanged inputs')
