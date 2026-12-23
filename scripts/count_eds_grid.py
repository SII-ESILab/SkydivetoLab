from pathlib import Path
from PIL import Image
import math,json,numpy as np
import sys
M,D=map(Path,sys.argv[1:])
D.mkdir(parents=True,exist_ok=True)
codes=['fe010f','00ddfe','17fe2b','fdfe00','0109fe','fe8301','fe01b8']
pairs=[]
rows=[]
for width in (1280,1024,1440):
 f=M/f'{width}-1'
 for ext in ('.png','.json'):
  assert f.with_suffix(ext).read_bytes()==(M/f'{width}-2{ext}').read_bytes()
 m=json.loads(f.with_suffix('.json').read_text())
 b=m['box'];fr=m['frame'];r=m['rect'];height=m['vp']['height']
 image=np.array(Image.open(f.with_suffix('.png')).convert('RGB')).astype(int)
 palette=image[:,:,0]*65536+image[:,:,1]*256+image[:,:,2]
 x=np.arange(math.ceil(b['x']+4),math.floor(b['x']+b['width']-4)+1)
 y=np.arange(math.ceil(b['y']+4),math.floor(b['y']+b['height']-4)+1)
 def sample(x,y):
  u=np.floor(1816/m['w']*np.floor(x-round(fr['x'])-r['x'])).astype(int)
  v=np.floor(1270/m['h']*np.floor(y-round(fr['y'])-r['y'])).astype(int)
  raw=palette[v[:,None],u[None,:]]
  a=np.zeros_like(raw)
  for n,k in enumerate(codes):a[raw==int(k,16)]=n+1
  return raw,a
 raw,a=sample(x,y)
 for scale in (500,1000,2000,10000):
  def encode(t,dim):
   return np.array([round(round(int(i)*scale/(dim-1))*(dim-1)/scale) for i in t])
  xx=encode(x,width);yy=encode(y,height)
  rr,c=sample(xx,yy)
  inside=((xx>=min(x))&(xx<=max(x)))[None,:]&((yy>=min(y))&(yy<=max(y)))[:,None]
  moved=(xx!=x)[None,:]|(yy!=y)[:,None]
  masks={'change':(c>0)&(c!=a),'loss':c==0,'same':c==a}
  counts={k:int((v&inside&moved&(a!=0)).sum()) for k,v in masks.items()}
  assert sum(counts.values())==int((inside&moved&(a!=0)).sum())
  record=dict(width=width,height=height,scale=scale,eligible=a.size,unmapped=int((a==0).sum()),outside=int((~inside).sum()),moved=int(moved.sum()),mappedInside=int(((a!=0)&inside).sum()),recovered=int(((a==0)&(c!=0)&inside).sum()),**counts)
  print(record);rows.append(record)
  if scale!=1000:continue
  dist=(x[None,:]-b['x']-b['width']/2)**2+(y[:,None]-b['y']-b['height']/2)**2
  for cat,mask in masks.items():
   keep=mask&inside&moved&(a!=0)
   if not keep.any():continue
   j,i=np.unravel_index(np.where(keep,dist,np.inf).argmin(),a.shape)
   for arm,px,py,col in [('pixel',x[i],y[j],raw[j,i]),('grid',xx[i],yy[j],rr[j,i])]:
    pairs.append(dict(width=width,height=height,x=int(px),y=int(py),arm=arm,kind=cat,colors=[None,f'{col:06x}',None]))
(D/'points.json').write_text(json.dumps(pairs,indent=1))
(D/'counts.json').write_text(json.dumps(rows,indent=1))
