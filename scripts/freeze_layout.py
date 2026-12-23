"""Freeze panels and cameras separately for a future matched perception probe."""
import hashlib, json, itertools, sys
from pathlib import Path
from PIL import Image
D=Path(sys.argv[1]).resolve()
F=D/'matched';F.mkdir(exist_ok=True)
manifest=[]
for task in ('transfer','unscrew'):
 n=9 if task=='transfer' else 8
 for stage in range(n):
  def image(a,b):
   p=D/f'{task}-{a}-{b}'/f'{stage:02d}.png'
   return Image.open(p).convert('RGB')
  fixtures={}
  for a,b in itertools.product([211,212],repeat=2):
   frame=image(a,211)
   panel=image(211,b)
   assert panel.crop((704,0,1024,640)).tobytes()==image(a,b).crop((704,0,1024,640)).tobytes()
   frame.paste(panel.crop((704,0,1024,640)),(704,0))
   name=f'{task}-{a}-{b}-{stage:02d}.png'
   frame.save(F/name)
   fixtures[a,b]=frame
   manifest.append(dict(file=name,camera_source=f'{task}-{a}-211/{stage:02d}.png',menu_source=f'{task}-211-{b}/{stage:02d}.png',sha256=hashlib.sha256((F/name).read_bytes()).hexdigest()))
  for s in (211,212):
   assert fixtures[s,211].crop((0,0,704,640)).tobytes()==fixtures[s,212].crop((0,0,704,640)).tobytes()
   assert fixtures[211,s].crop((704,0,1024,640)).tobytes()==fixtures[212,s].crop((704,0,1024,640)).tobytes()
assert len(manifest)==68
(F/'manifest.json').write_text(json.dumps(dict(kind='Derived matched fixtures for offline perception, not closed-loop agent trials',cameras='left 704 pixels',panels='remaining 320 pixels',records=manifest),indent=2))
print(len(manifest),'matched derived screens')
