"""Enumerate one displaced click and independent displacements on successful replays."""
import json
import sys
from pathlib import Path
from collections import Counter
from verify_point_offsets import FILE, read, jobs, variants, grid, events
from replay_point_offsets import replay


def options(r,k):
 for t in r['turns']:
    if not t['label']:continue
    x,y=grid(t['x'],t['y'])
    for skill,(l,u,rgt,d) in r['layout'].values():
        assert len(set(l<=x+dx<=rgt for dx in range(-k,k+1)))==1
    v={}
    for dy in range(-k,k+1):
        v[dy]=next((skill for skill,(l,u,rgt,d) in r['layout'].values() if l<=x<=rgt and u<=y+dy<=d),None)
    yield t['turn'],v

def plans(r,k,single):
 a={(): (0,1)}
 for t,d in options(r,k):
    b={}
    for seq,(cost,weight) in a.items():
        if seq and seq[-1][1]=='submit':
            b[seq]=(cost,weight*len(d))
            continue
        for skill,times in Counter(d.values()).items():
            c=cost+(skill!=d[0])
            if single and c>1:continue
            new=seq+((t,skill),) if skill else seq
            assert new not in b
            b[new]=(c,weight*times)
    a=b
 if not single:assert sum(v[1] for v in a.values())==(2*k+1)**sum(bool(t['label']) for t in r['turns'])
 return a

def records():
 data=read(FILE)
 for j in jobs():
    tag,r,_,old=j
    results={tuple(events(o)):o for o in old.values()}
    for i,seq in enumerate(variants(j)[1]):
        row=data['simulations'][f"{tag}-{r['cell']:02d}-{i:02d}"]
        assert tuple(events(row))==seq
        results[seq]=row
    zero=tuple(events(old['point']))
    assert set(plans(r,0,False))=={zero}
    allseq=plans(r,8,not old['point']['success'])
    extra=[s for s in allseq if s not in results and s and s[-1][1]=='submit']
    yield tag,r,old,results,extra

def workload():
 for tag,r,old,known,extra in records():
    for i,seq in enumerate(extra):
        yield f"{tag}-{r['cell']:02d}-{i:02d}",r,seq

if __name__=='__main__':
 import gc
 cases=list(workload())
 print('pending pool',len(cases),Counter((k.split('-')[0],r['cell']) for k,r,s in cases))
 folder=Path(sys.argv[1]).resolve()
 folder.mkdir(exist_ok=True,parents=True)
 workers,part=map(int,sys.argv[2:4]) if len(sys.argv)>2 else (1,0)
 for n,(name,r,seq) in enumerate(cases):
    if (folder/'STOP').exists():break
    f=folder/(name+'.json')
    if n%workers!=part or f.exists():continue
    val=replay(r,seq)
    f.with_suffix('.part').write_text(json.dumps(val)+'\n')
    f.with_suffix('.part').replace(f)
    print(name,val.get('abort','done'),val['success'],flush=True)
    gc.collect()
