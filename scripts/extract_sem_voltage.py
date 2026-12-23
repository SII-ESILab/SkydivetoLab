"""Read the actual saved PNGs and compare simulated output across labeled voltage stops."""
from PIL import Image
from pathlib import Path
from itertools import combinations
from hashlib import sha256
from statistics import mean
import json,sys
import numpy as np

levels=[10,15,20,30]
orders=[[1,2,4,3],[2,3,1,4],[3,4,2,1],[4,1,3,2]]
blocks=range(1,5)
indices=range(1,5)
folder=Path(sys.argv[1]).resolve()

def digest(f):
    return sha256(f.read_bytes()).hexdigest()

def inspect(p):
    r=json.loads((p/'record.json').read_text())
    b,k=r['block'],r['arm']
    assert p.name==f'{b}-{k}'
    rec=json.loads((p/'submission.json').read_text())
    steps=rec['upstream']['steps']
    passed=rec['evaluation']['passed']
    assert r['scan']==r['save']==dict(idx=k,labels=['0Kv','10Kv','15Kv','20Kv','30Kv'],open=False,placed=True,on=True)
    assert steps[-1]['subtask_id']=='S11'
    state=steps[-1]['state_snapshot']
    assert state['ht_on'] and state['sample_placed'] and not state['chamber_open']
    assert state['last_scan_mode']=='scan1'
    assert state['acc_voltage_kv']==[0,.1,.3,1.5,1.9][k]
    actions=[(s['subtask_id'],s['target']['text']) for s in steps]
    for action in [('S5','WOOD'),('S7',f'value: {k}'),('S8','value: 175'),('S9','value: 175'),('S10','SLOW SCAN 1'),('S11','SAVE IMAGE')]:
        assert action in actions,(p.name,action,actions)
    f=p/'image.bin'
    with Image.open(f) as im:
        assert im.format=='PNG'
        rgb=np.asarray(im.convert('RGB'))
        gray=np.asarray(im.convert('L'))
    hist=np.bincount(gray.ravel(),minlength=256)
    return dict(block=b,position=orders[b-1].index(k)+1,index=k,kv=levels[k-1],browser=r['browser'],
                passed=passed,actions=actions,times=[a['timestamp_offset_sec'] for a in steps],internal=state['acc_voltage_kv'],settings=r['scan'],
                size=list(im.size),gray_counts=hist.tolist(),mean=float(gray.mean()),black=int(hist[0]),white=int(hist[-1]),
                rgb=sha256(rgb.tobytes()).hexdigest(),png=digest(f),submission=digest(p/'submission.json'),record=digest(p/'record.json')),rgb

def audit(complete=False):
    items,images={},{}
    for b,order in enumerate(orders,1):
        for k in order:
            p=folder/'runs'/f'{b}-{k}'
            if not (p/'record.json').exists():continue
            r,image=inspect(p)
            items[b,k]=r
            images[b,k]=image
            print(b,k,r['kv'],len(r['passed']),r['size'],round(r['mean'],3),r['black'],r['white'])
    print(len(items),'complete')
    if not complete:return
    assert len(items)==16
    pairs=[]
    def difference(i,j):
        n=int(np.abs(images[i].astype('int16')-images[j]).sum())
        pairs.append(dict(a=i,b=j,absolute_rgb=n))
        return round(n/images[i].size,5)
    for k in indices:
        vals=[items[b,k]['mean'] for b in blocks]
        print(k,'within',mean(vals),min(vals),max(vals),[difference((i,k),(j,k)) for i,j in combinations(blocks,2)])
        if k>1:
            diffs=[items[b,k]['mean']-items[b,1]['mean'] for b in blocks]
            print('versus 10',diffs,mean(diffs))
    for i,j in combinations(indices,2):
        print(i,j,'within block MAE RGB',[difference((b,i),(b,j)) for b in blocks])
    (folder/'metrics.json').write_text(json.dumps(dict(runs=list(items.values()),pairs=pairs),separators=(',',':'))+'\n')

if __name__=='__main__':
    audit(True)
