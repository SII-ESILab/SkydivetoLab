"""Check all archived passes and all matched simulations, without MuJoCo."""
import json
from pathlib import Path
from statistics import median
import sys
from replay_scenes import catalog,SEEDS

DATA=Path(__file__).resolve().parents[1]/'dist/research'
FILE=DATA/'release-motion-20261220.json'
ARMS=('lower','wait','skip')

def measure(r):
    e=r['events']
    names=[v['skill'] for v in e]
    a=names.index('transfer_tube')
    b=names.index('withdraw')-1
    assert names[b] in ('release_tube','open_gripper')
    z=r['z_mm']
    assert len(z)==e[b]['steps']-e[a]['steps']+1
    assert r['step_s']==.002 and r['mujoco']=='3.3.0'
    assert e[-2]['submitted'] and e[-1]['steps']==e[-2]['steps']+500
    assert not e[-1]['resets'] and e[-1]['peak_mm']<1000
    for t in e:
        assert t['predicate']==(t['body_xy']<15 and 829<t['height']<831)
    for t in e[a:b+1]:
        assert abs(z[t['steps']-e[a]['steps']]-t['height'])<1e-6
    speed=[(x-y)/(r['step_s']*1000) for x,y in zip(z,z[1:])]
    j=e[a+1]['steps']-e[a]['steps'] if names[a+1] in ('wait','lower_tube') else 0
    assert j==r.get('release_index',j)
    return dict(peak=max(speed),opening=max(speed[j:]),drop=z[j]-z[-1],
                lower='lower_tube' in names,passed=e[-2]['predicate'],hold=e[-1]['predicate'])

def verify(rows):
    paths,cells,_=catalog()
    reference=json.loads((DATA/'transfer-scenes-20261220.json').read_text())
    prior={(r['seed'],r['key']):r for r in reference['records']}
    chosen=[c for c in cells if c['mode']==c['origin'] and c['original']]
    runs={(r['seed'],r['key'] if 'key' in r else r['arm']):r for r in rows}
    assert len(rows)==len(runs)==32
    assert len(chosen)==17 and len(set((r['seed'],r['key']) for r in chosen))==8
    assert paths[2][:4]+paths[2][5:]==paths[7]
    scores={}
    for (seed,k),r in runs.items():
        key=k if isinstance(k,int) else 7 if k=='skip' else 2
        base=prior[seed,key]
        assert r['source_sha256']==base['source_sha256']
        exp=base['events']+[base['after']]
        if k=='wait':
            assert seed in SEEDS
            assert r['events'][:5]==exp[:5] and r['events'][5]['skill']=='wait'
            assert [e['skill'] for e in r['events'][6:]]==[e['skill'] for e in exp[6:]]
            assert r['events'][5]['steps']==exp[5]['steps']
        else:assert r['events']==exp
        scores[seed,k]=measure(r)
    for seed in SEEDS:
        assert runs[seed,'lower']['events'][:5]==runs[seed,'skip']['events'][:5]
        for arm in ('wait','skip'):
            assert scores[seed,arm]['peak']>scores[seed,'lower']['peak']
    for arm in ARMS:
        records=[scores[s,arm] for s in SEEDS]
        print(arm,'submit',sum(r['passed'] for r in records),'hold',sum(r['hold'] for r in records))
        for key in ['peak','opening','drop']:
            values=[r[key] for r in records]
            print(key,*(round(fn(values),5) for fn in [min,median,max]))
    assert [(s,k) for (s,k),v in scores.items() if not v['passed']]==[(1604,'wait')]
    assert all(v['hold'] for v in scores.values())
    lowered=[]
    skipped=[]
    for c in chosen:
        m=scores[c['seed'],c['key']]
        (lowered if m['lower'] else skipped).append((c['cell'],m['peak']))
    assert sorted(i for i,p in skipped)==[24,25] and len(lowered)==15
    print('original with Lower',len(lowered),min(p for i,p in lowered),max(p for i,p in lowered))
    print('original direct',skipped)
    return scores

def settling(rows,series):
    case,=[v for v in rows if not v['events'][-2]['predicate']]
    assert case['seed']==1604 and case['arm']=='wait'
    end=case['events'][-1]
    assert len(series)==500 and series[-1]==[end['body_xy'],end['height'],end['predicate']]
    prev=False
    changes=[]
    for step,(xy,z,status) in enumerate(series,1):
        assert status==(xy<15 and 829<z<831)
        if status!=prev:changes.append((step*2,status))
        prev=status
    assert changes==[(296,True),(302,False),(364,True)]
    print('Changes after submission (ms)',changes)

if __name__=='__main__':
    if len(sys.argv)==1:
        rows=json.loads(FILE.read_text())
        verify(rows)
        settling(rows,json.loads((DATA/'release-settling-20261220.json').read_text()))
    else:
        rows=[json.loads(f.read_text()) for d in sys.argv[1:3] for f in sorted(Path(d).glob('*.json'))]
        verify(rows)
        Path(sys.argv[3]).write_text(json.dumps(rows,separators=(',',':'))+'\n')
