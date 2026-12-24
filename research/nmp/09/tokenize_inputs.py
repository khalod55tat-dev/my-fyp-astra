from pathlib import Path
import json,sys,hashlib
from tokenizers import Tokenizer
p=Path(sys.argv[1])/'tokenizer.json'
t=Tokenizer.from_file(str(p))
if hasattr(t,'compile'): t=t.compile()
rows=json.load(open('texts.json'))
ids={k:t.encode(v).ids for k,v in rows.items()}
print({k:len(v) for k,v in ids.items()})
assert min(map(len,ids.values()))>=129
Path('ids.json').write_text(json.dumps({k:v[:129] for k,v in ids.items()},indent=1)+'\n')
