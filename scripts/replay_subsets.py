"""Enumerate every point/letter choice on the twelve traces that change outcome."""
from pathlib import Path
from itertools import combinations
import sys, json, gc
from collections import Counter
from replay_mismatch import tasks as original, events, replay

def plans(r):
    pairs={t['turn']:tuple(r['layout'][t[k]][0] if t[k] else None for k in ('hit','label')) for t in r['turns']}
    diff=[t for t,(x,y) in pairs.items() if x!=y]
    assert 1<=len(diff)<=7
    def seq(chosen):
        out=[]
        for t,pair in pairs.items():
            action=pair[t in chosen]
            if action:out.append((t,action))
            if action=='submit':break
        return tuple(out)
    return {c:seq(c) for n in range(len(diff)+1) for c in combinations(diff,n)}

def tasks():
    base=Path(__file__).resolve().parents[1]/'dist/research/mismatch-20261220.json'
    sims=json.loads(base.read_text())['simulations']
    n=0
    for key,r,known,old,extra in original():
        def score(seq):
            return known[seq]['success'] if seq and seq[-1][1]=='submit' else False
        if score(old['xy'])==score(old['id']):continue
        assert score(old['xy']) is False and score(old['id']) is True
        for i,s in enumerate(extra):
            rec=sims[f'{key}-{i:02d}']
            assert tuple(events(rec))==s
            known[s]=rec
        p=plans(r)
        assert p[()]==old['xy'] and list(p.values())[-1]==old['id']
        extra=[s for s in dict.fromkeys(p.values()) if s and s[-1][1]=='submit' and s not in known]
        n+=1
        yield key,r,known,p,extra
    assert n==12
if __name__=='__main__':
    todo=[(f'{k}-{i:02d}',r,seq) for k,r,_,_,extras in tasks() for i,seq in enumerate(extras)]
    print('new simulations',len(todo),Counter((r['task'],r['method']) for _,r,_ in todo),flush=True)
    if len(sys.argv)==1:sys.exit()
    base=Path(sys.argv[1]).resolve()
    base.mkdir(parents=True,exist_ok=True)
    for i,(name,r,seq) in enumerate(todo):
        if (base.parent/'STOP').exists():break
        dest=base/(name+'.json')
        if dest.exists():continue
        print('start',i,name,flush=True)
        v=replay(r,seq)
        dest.with_suffix('.tmp').write_text(json.dumps(v)+'\n')
        dest.with_suffix('.tmp').replace(dest)
        print('end',i,v.get('abort','ok'),v['success'],flush=True)
        gc.collect()

