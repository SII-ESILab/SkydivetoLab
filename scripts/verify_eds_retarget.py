"""Check consecutive simulated EDS point readings against independent first clicks."""
from hashlib import sha256
from pathlib import Path
from itertools import permutations
from collections import Counter
from statistics import median
import json, sys
from verify_eds_grid import data, read, PHASE

out=data/'eds-retarget-20261220.json'
parents={'near':read(data/'eds-neighbors-20261220.json'),'grid':read(data/'eds-grid-20261220.json')}
sets=['direct','reopen','replicate','restore']
def design(kind):
    if kind=='direct':
        return [(a,b,p) for a,b in permutations([1,2,3],2) for p in (100,4000)]
    if kind=='reopen':
        return [(a,b,0) for a,b in permutations([1,2,3],2)]
    return [(a+i,b+i,0) for i in (0,6,12) for a,b in [(1,4),(2,4),(1,2),(2,1)]]

def source(kind):
    return parents['grid' if kind in ('replicate','restore') else 'near']

def extract(kind,folder,pairs=None):
    rows=[]
    for f in sorted((folder/'runs').glob('*.json')):
        r=read(f)
        a,b,pause=(design(kind) if pairs is None else pairs)[r['site']-1]
        assert not r['errors'] and r['screen']==sha256(f.with_name(f.stem+'-start.png').read_bytes()).hexdigest()
        order=[r] if pause else [r['first'],r['next']]
        if pause:
            assert r['box']==r['visibleBox'] and r['pause']==pause
        else:
            assert all(order[0]['box'][k]==order[1]['box'][k] for k in ['width','height'])
        events=order[-1]['events']
        assert all(e['trusted'] for e in events)
        downs=[e for e in events if e['type']=='mousedown']
        j=1 if pause else 6
        assert len(downs)==(5 if pause else 10)
        pair=[downs[0],downs[j]]
        row={k:r[k] for k in ['block','site','screen','passed','sha256']}
        row['shift']=[order[-1]['box'][k]-order[0]['box'][k] for k in ('x','y')]
        row.update(first=a,second=b,pause=pause,elapsed=round(pair[1]['ts']-pair[0]['ts'],2),
                   presses=[dict(target=e['target'],press=[e['x'],e['y']],color=e.get('color'),pixel=e.get('pixel')) for e in pair],
                   clicks=[e['target'] for e in events if e['type']=='click'],
                   results=[dict(name=v['name'],size=v['size'],curve_hash=sha256(v['path'].encode()).hexdigest(),
                                 labels_sha256=sha256(v['label'].encode()).hexdigest()) for v in order])
        rows.append(row)
    return rows

def audit(records,partial=False):
    digests=set()
    labels={}
    for kind in sets:
        parent=source(kind)
        old={(v['block'],v['site']):v for v in parent['controls']}
        expected=design(kind)
        cohort=records[kind]
        pairs={(v['block'],v['site']) for v in cohort}
        required={(block,site) for block in [1,2] for site in range(1,len(expected)+1)}
        assert len(cohort)==len(pairs) and pairs<=required and (partial or pairs==required)
        counts=Counter()
        for v in cohort:
            a,b,pause=expected[v['site']-1]
            assert (a,b,pause)==(v['first'],v['second'],v['pause'])
            assert v['sha256'] not in digests
            digests.add(v['sha256'])
            assert v['passed']==['S1','S2','S3','S4']
            first,second=[old[v['block'],i] for i in (a,b)]
            assert v['screen']==first['screen']==second['screen']
            w=parent['points'][b-1]['width']
            shift={1024:[65,49],1280:[0,0],1440:[0,10]}[w] if kind=='replicate' else [0,0]
            assert v['shift']==shift
            for j,ref in enumerate([first,second]):
                e=v['presses'][j]
                if j==1 and any(shift):
                    assert e['target']==ref['down'] and e['pixel']!=ref['rgb_xy']
                    assert e['press']==[pos-d for pos,d in zip(ref['press'],shift if w==1024 else [0,0])]
                    continue
                assert e['press']==ref['press']
                if j==1 and pause:
                    assert e['target']=='map-title' and e['color'] is None and e['pixel'] is None
                else:
                    assert e['target']==ref['down'] and e['color']==ref['color'] and e['pixel']==ref['rgb_xy']
            if pause:
                assert v['clicks']==['BODY','map-title']+first['clicks'][1:]
                assert v['elapsed']>=pause-1
                counts[pause]+=1
                refs=[first]
            else:
                assert v['clicks']==first['clicks']+['close-area','map-div']+second['clicks']
                color=v['presses'][1]['color']
                delivered=PHASE.get(color)
                if any(shift):
                    counts['shifted']+=1
                    counts['wrong class']+=str(delivered)!=second['name']
                else:
                    counts['mapped' if second['curve'] else 'blank']+=1
                target=next(r for r in parent['controls'] if r['name']==str(delivered)) if delivered else first
                refs=[first,target]
            assert len(v['results'])==len(refs)
            for value,ref in zip(v['results'],refs):
                assert all(value[k]==ref[k] for k in ('name','size','curve_hash'))
                label=labels.setdefault(value['name'],value['labels_sha256'])
                assert value['labels_sha256']==ref.get('labels_sha256',label)==label
        print(kind,len(cohort),dict(counts))
        if kind=='direct':
            for p in [100,4000]:
                times=[v['elapsed'] for v in cohort if v['pause']==p]
                print(p,'actual ms',min(times),median(times),max(times))

if __name__=='__main__':
    if sys.argv[1:2]==['--design']:
        for k in sets:
            folder=Path(sys.argv[2])/k
            folder.mkdir(parents=True,exist_ok=True)
            p=source(k)['points']
            (folder/'points.json').write_text(json.dumps([dict(p[a-1],second=p[b-1],pause=t) for a,b,t in design(k)],indent=1))
    elif sys.argv[1:2]==['--extract']:
        d={k:extract(k,Path(f)) for k,f in zip(sets,sys.argv[2:6])}
        audit(d,'--partial' in sys.argv)
        if '--partial' not in sys.argv:
            out.write_text(json.dumps(d,indent=1)+'\n')
    else:
        audit(read(out))
