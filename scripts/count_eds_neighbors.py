"""Enumerate horizontal retries on the EDS simulator raster and select two browser probes."""
from pathlib import Path
from PIL import Image
import math,json,numpy as np
import sys
M,D=map(Path,sys.argv[1:])
D.mkdir(parents=True,exist_ok=True)
scale=1000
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
 def encode(t,dim):
  return np.array([round(round(int(i)*scale/(dim-1))*(dim-1)/scale) for i in t])
 xx=encode(x,width);yy=encode(y,height)
 rr,c=sample(xx,yy)
 inside=((xx>=min(x))&(xx<=max(x)))[None,:]&((yy>=min(y))&(yy<=max(y)))[:,None]
 moved=(xx!=x)[None,:]|(yy!=y)[:,None]
 masks={'change':(c>0)&(c!=a),'loss':c==0,'same':c==a}
 counts={k:int((v&inside&moved&(a!=0)).sum()) for k,v in masks.items()}
 assert sum(counts.values())==int((inside&moved&(a!=0)).sum())



 mask=inside & (a>0) & (c==0)
 assert mask.sum()==counts['loss']
 def neighbor(delta):
  off=np.array([round((round(int(i)*1000/(width-1))+delta)*(width-1)/1000) for i in x])
  good=(off>=min(x)) & (off<=max(x))
  z=sample(np.clip(off,min(x),max(x)),yy)[1]
  z[:,~good]=0
  return z[mask]
 left=neighbor(-1)
 right=neighbor(1)
 actual=a[mask]
 flags=[left,right,np.where(left>0,left,right),np.where(right>0,right,left),np.where(left==right,left,0)]
 import collections
 def classify(v):
  return dict(correct=int((v==actual).sum()),wrong=int(((v>0)&(v!=actual)).sum()),blank=int((v==0).sum()))
 hist=collections.Counter(zip(actual.tolist(),left.tolist(),right.tolist()))
 table={key:classify(v) for key,v in zip(['left','right','leftFirst','rightFirst','agree'],flags)}
 rows.append(dict(width=width,height=height,loss=counts['loss'],results=table,hist=[[*k,c] for k,c in sorted(hist.items())]))
 print(width,counts['loss'],table)
 if width==1280:
  jj,ii=np.nonzero(mask)
  dist=(x[ii]-b['x']-b['width']/2)**2+(y[jj]-b['y']-b['height']/2)**2
  for correct in [False,True]:
   candidates=(left>0)&(left==right)&((left==actual)==correct)
   k=int(np.argmin(np.where(candidates,dist,np.inf)))
   assert candidates[k]
   j,i=jj[k],ii[k]
   px,py=int(x[i]),int(y[j])
   gx=round(px*1000/(width-1))
   gy=round(py*1000/(height-1))
   for arm,u,v in [('target',px,py),('grid',int(xx[i]),int(yy[j])),('left',round((gx-1)*(width-1)/1000),py),('right',round((gx+1)*(width-1)/1000),py)]:
    val=int(sample(np.array([u]),np.array([v]))[0][0,0])
    pairs.append(dict(width=width,height=height,x=u,y=v,arm=arm,kind='correct' if correct else 'wrong',colors=[None,f'{val:06x}',None],code=[gx,gy]))
    print(pairs[-1])
(D/'neighbors.json').write_text(json.dumps(rows,indent=1)+'\n')
(D/'points.json').write_text(json.dumps(pairs,indent=1)+'\n')
