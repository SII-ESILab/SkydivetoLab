"""Matched re-grasp controls following a simulated return."""
from pathlib import Path
from statistics import median
import json, sys

def check(parent, runs, partial=False):
    original=[r for r in parent if r['mode']=='recenter' and r['delay']>=200]
    assert len(original)==16
    assert all(2101<=r['seed']<=2108 or 2201<=r['seed']<=2208 for r in runs)
    assert all(r.get('variant') in ('settle','regrip') or (r['seed']>=2201 and 'variant' not in r) for r in runs)
    matched=[]
    for start in (2101,2201):
        group=[r for r in runs if start<=r['seed']<start+8]
        direct=original if start==2101 else [r for r in group if 'variant' not in r]
        print('Development' if start==2101 else 'Replication')
        matched.extend(block_check(start,direct,[r for r in group if 'variant' in r],partial))
    return matched

def block_check(start,parent,runs,partial):
    original = {(r['seed'],r['delay']):r for r in parent if r['mode']=='recenter' and r['delay']>=200}
    expected={(s,d) for s in range(start,start+8) for d in [200,225]}
    assert len(parent)==len(original)
    assert set(original)<=expected and (partial or set(original)==expected)
    prefixes={}
    for r in parent+runs:
        a=r['events']
        assert (r['seed'],r['delay']) in expected and r['cell']==4
        assert a[:3]==prefixes.setdefault(r['seed'],a[:3])
        assert a[-2]['submitted'] and a[-1]['steps']-a[-2]['steps']==500
        assert not any(e['error'] or e['resets'] for e in a)
        assert not any(r['warnings']) and 'abort' not in r
        for e in a[-2:]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
    grid={}
    for r in runs:
        key = r['seed'],r['delay']
        if partial and key not in original: continue
        old = original[key]
        tag = r['variant']
        assert tag in ('settle','regrip') and (key,tag) not in grid
        grid[key,tag]=r
        assert r['mode']=='recenter' and r['source_sha256']==old['source_sha256']
        a = r['events']
        assert a[:5]==old['events'][:5]
        assert a[5]['skill']==tag+'0' and a[6]['skill']==tag+'1'
        assert a[6]['steps']-a[5]['steps']==a[5]['steps']-a[4]['steps']==200
        assert [e['skill'] for e in a[7:]]==[e['skill'] for e in old['events'][5:]]
    matched=[]
    for key,old in sorted(original.items()):
        if partial and any((key,m) not in grid for m in ('settle','regrip')):
            continue
        a,b,c = old['events'],grid[key,'settle']['events'],grid[key,'regrip']['events']
        assert b[-2]['steps']>a[4]['steps'] and b[6]['steps']==c[6]['steps']
        matched.append(dict(seed=key[0],ms=key[1]*2,passed=[s[-2]['predicate'] for s in (a,b,c)],
                       held=[s[-1]['predicate'] for s in (a,b,c)],
                       gap=[s['separation'] for s in (a[4],b[6],c[6])],
                       pads=[s['pads'] for s in (a[4],b[6],c[5],c[6])]))
    for ms in [400,450]:
        block=[r for r in matched if r['ms']==ms]
        if not block:continue
        print(ms,'ms',len(block),'triples. Return / settle / regrip')
        for attr,fn in [('passed',sum),('held',sum),('gap',median)]:
            print(attr,*[round(fn(v),3) for v in zip(*(r[attr] for r in block))])
        for i in (0,1):
            ds=[r['passed'][2]-r['passed'][i] for r in block]
            print('vs',i,'gains',ds.count(1),'losses',ds.count(-1))
        print('pad counts',sorted({tuple(r['pads']) for r in block}))
    if not partial:
        assert len(grid)==32 and len(matched)==16
    return matched

if __name__=='__main__':
    base=Path(__file__).resolve().parents[1]/'dist/research'
    out=base/'regrip-20261220.json'
    if len(sys.argv)==1:
        parent=json.loads((base/'return-window-20261220.json').read_bytes())['runs']
        data=json.loads(out.read_bytes())
        assert check(parent,data['runs'])==data['matched']
    else:
        def load(dir):
            return [json.loads(f.read_bytes()) for f in sorted((Path(dir)/'runs').glob('*.json'))]
        parent=load(sys.argv[1]) if sys.argv[1]!='-' else json.loads((base/'return-window-20261220.json').read_bytes())['runs']
        runs=load(sys.argv[2])+load(sys.argv[3])
        matched=check(parent,runs,'--partial' in sys.argv)
        if '--export' in sys.argv:
            assert '--partial' not in sys.argv
            out.write_text(json.dumps(dict(runs=runs,matched=matched),separators=(',',':'))+'\n')

