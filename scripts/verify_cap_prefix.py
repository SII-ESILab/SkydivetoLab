"""Cap-removal adherence to the ordered procedure on paired recorded turns."""
import json
from collections import Counter
from pathlib import Path

src=Path(__file__).resolve().parents[1]/'dist/research/screen-20261220'
order=('open_grippers','approach_cap','grip_cap','lift_to_workspace',
       'support_tube','grip_tube','unscrew_cap','submit')

def load(name):
    rows=json.loads((src/f'api-{name}.json').read_text())['attempts']
    selected=[r for r in rows if r['task']=='unscrew']
    result={(r['model'],r['seed'],r['method']):r for r in selected}
    assert len(selected)==len(result)==24
    return result

def analyze(r):
    target={v[0]:k for k,v in r['layout'].items()}
    assert set(order)==set(target)
    turns=r['turns']
    assert all(i==t['turn'] for i,t in enumerate(turns,1))
    def matches(i,field):
        return i<len(turns) and turns[i][field]==target[order[i]]
    def prefix(field):
        return next((i for i in range(8) if not matches(i,field)),8)
    col='label' if r['method']=='label' else 'hit'
    n=prefix(col)
    if n==8:outcome='exact'
    elif n>=len(turns):outcome='truncated'
    elif not turns[n]['label']:outcome='invalid'
    elif matches(n,'label'):outcome='letter only'
    elif matches(n,'hit'):outcome='point only'
    else:outcome='neither'
    for t in turns:
        if t['label'] is None:continue
        hits=[letter for letter,(_, (a,b,c,d)) in r['layout'].items() if a<=round(t['x']*1023/1000)<=c and b<=round(t['y']*639/1000)<=d]
        assert len(hits)<=1 and (hits or [None])[0]==t['hit']
        assert t['skill']==(r['layout'][t[col]][0] if t[col] else None)
    return dict(seed=r['seed'],method=r['method'],model=r['model'],cell=r['cell'],
                letter=prefix('label'),point=prefix('hit'),sent=n,departure=outcome,success=r['success'])

def compare():
    goal=load('robots')
    sop=load('procedure')
    assert set(goal)==set(sop)
    pairs=[]
    for k,g in goal.items():
        p=sop[k]
        assert p['baseline']==g['cell'] and g['layout']==p['layout']
        pairs.append(dict(goal=analyze(g),sop=analyze(p),same_frame=p['turns'][0]['frame_sha256']==g['turns'][0]['frame_sha256'],delta=p['max_initial_pixel_delta']))
    return pairs

def report(pairs):
    print(len(pairs),'pairs, initial image hashes matched',sum(x['same_frame'] for x in pairs),'pixel deltas',Counter(x['delta'] for x in pairs))
    for key in ['goal','sop']:
        rows=[x[key] for x in pairs]
        print(key,'completion vs exact',Counter((x['success'],x['sent']==8) for x in rows),'first deviations',Counter(x['departure'] for x in rows))
        for f in ['letter','point','sent']:
            print(f,'reach 1…8',[sum(r[f]>=j for r in rows) for j in range(1,9)])
    for f in ['letter','point','sent']:
        deltas=[x['sop'][f]-x['goal'][f] for x in pairs]
        print(f,'longer/tied/shorter',sum(v>0 for v in deltas),deltas.count(0),sum(v<0 for v in deltas))

if __name__=='__main__':
    pairs=compare()
    report(pairs)
    for attr in ['method','model']:
        for v in sorted(set(x['goal'][attr] for x in pairs)):
            print(v)
            report([x for x in pairs if x['goal'][attr]==v])
