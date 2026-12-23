"""Check controller contacts, replay endpoints and the crossed slot design."""
import json, math
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'dist/research'
READ=lambda p:json.loads(p.read_text())
PHASES=('transfer_tube','release_tube','submit')
CELLS=((-128,236),(-164,200),(-128,200),(-164,236))

def validate_replays(rows,triplets):
    ref={(v['seed'],v['arm']):v['events'] for v in triplets['runs']
         if v['arm'] in ('lift','omit') and v['seed'] not in triplets['flagged_seeds']}
    assert len(rows)==len(ref)==46
    assert {(v['seed'],v['arm']) for v in rows}==set(ref)
    for r in rows:
        key=r['seed'],r['arm']
        events=ref[key]
        assert abs(math.dist(r['source'],r['target'])-events[0]['body_xy'])<1e-5
        assert set(r['ends'])==set(r['times'])=={e['skill'] for e in events[1:]}
        for e in events[1:]:
            op=e['skill']
            pads,tool,cap,body=r['ends'][op]
            assert pads in (0,1,2) and tool>=0
            assert abs(cap-e['cap_xy'])<.0001 and abs(body-e['body_xy'])<.0001
            assert r['times'][op]==round(e['sim_s']*1000)
        assert r['ends']['grip_tube'][0]==2 and r['ends']['release_tube'][0]==0
        changes=r['changes']
        assert all(a[0]<b[0] and a[1]!=b[1] for a,b in zip(changes,changes[1:]))
        assert all(p in (0,1,2) for _,p in changes)
        assert changes[-1][1]==r['ends']['transfer_tube'][0]
        assert changes[-1][0]<=r['times']['transfer_tube']
        assert all(a[0]<=b[0] for a,b in zip(r['trace'],r['trace'][1:]))
        for op in ('transfer_tube','lower_tube','release_tube'):
            point=next(t for t in r['trace'] if t[0]==r['times'][op])
            assert all(abs(a-b)<.0051 for a,b in zip(point[1:],r['ends'][op][1:]))
    for arm in ('lift','omit'):
        group=[r for r in rows if r['arm']==arm]
        print(arm,'contact at transfer by source y',Counter((r['source'][1],r['ends']['transfer_tube'][0]) for r in group))
        print('Near cap',*[sum(r['ends'][op][2]<15 for r in group) for op in PHASES])
        print('Pinch maximum mm',max(r['ends']['transfer_tube'][1] for r in group))
        for r in group:
            if r['ends']['transfer_tube'][0]==0:
                print('No pad until Transfer ended (ms)',r['seed'],r['times']['transfer_tube']-r['changes'][-1][0])
            elif r['ends']['transfer_tube'][2]<15<=r['ends']['release_tube'][2]:
                print('Moved outside during release',r['seed'],[r['ends'][op][2] for op in ('lower_tube','release_tube')])

def flagged(r):
    return r['reversed'] or r['maxsep']>1000

def count(r):
    return r['events'][3]['pads']

def validate_slots(rows,triplets):
    x=((282,282),(318,318),(282,318),(318,282))
    assert len(rows)==32
    assert len({r['arm_sha256'] for r in rows})==8
    lookup={(r['seed'],r['cell']):r for r in rows}
    assert len(lookup)==32
    expected=[e['skill'] for e in next(a for a in triplets['runs'] if a['arm']=='omit')['events']]
    for seed in range(1301,1309):
        g=[lookup[seed,k] for k in range(4)]
        assert len({r['arm_sha256'] for r in g})==1
        assert g[0]['events'][0]['body_xy']==g[1]['events'][0]['body_xy']
        for i,r in enumerate(g):
            assert r['mujoco']=='3.3.0' and r['source_sha256']==triplets['source_sha256']
            assert (r['source'][0],r['target'][0])==x[(seed-1301)%4]
            assert (r['source'][1],r['target'][1])==CELLS[i]
            sr,sc,tr,tc=r['slots']
            assert r['source']==[318-36*sr,-128-36*sc]
            assert r['target']==[318-36*tr,272-36*tc]
            ev=r['events']
            assert [e['skill'] for e in ev]==expected
            assert abs(math.dist(r['source'],r['target'])-ev[0]['body_xy'])<1e-5
            assert ev[2]['pads']==2 and ev[-1]['submitted']
            assert all(e['pads'] in (0,1,2) and e['pinch_xy']>=0 for e in ev)
    print('Flagged',[(r['seed'],r['cell']) for r in rows if flagged(r)])
    print('Controller exceptions',Counter(e['error'] for r in rows for e in r['events'] if e['error']))
    for cell in range(4):
        g=[r for r in rows if r['cell']==cell]
        print('Cell',cell,'pads',Counter(map(count,g)),'pinch max',max(r['events'][3]['pinch_xy'] for r in g))
        for op in PHASES:
            e=[v for r in g for v in r['events'] if v['skill']==op]
            print(op,'near cap/body, native',sum(a['cap_xy']<15 for a in e),sum(a['body_xy']<15 for a in e),sum(a['predicate'] for a in e))
    for left,right in [(0,1),(0,3),(2,1),(0,2),(3,1)]:
        pairs=[(lookup[s,left],lookup[s,right]) for s in range(1301,1309)]
        print(left,right,'all',Counter((count(a),count(b)) for a,b in pairs),'eligible',
              Counter((count(a),count(b)) for a,b in pairs if not flagged(a) and not flagged(b)))

if __name__=='__main__':
    d=READ(DATA/'pads-20261220.json')
    ref=READ(DATA/'triplets-20261220.json')
    for p in d['plans']:
        assert sha256(p['text'].encode()).hexdigest()==p['digest']
    for f,h in d['scripts'].items():
        assert sha256((ROOT/'scripts'/f).read_bytes()).hexdigest()==h
    validate_replays(d['controllers'],ref)
    validate_slots(d['slots'],ref)

