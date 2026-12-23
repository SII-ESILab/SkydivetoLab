"""Audit rack contact counts, elapsed time, and paired outcomes offline."""
from collections import Counter
from pathlib import Path
from statistics import median
import hashlib
import json
import sys

from verify_lift_height import ROOT, SOURCE, ACTIONS, passed, flagged, check, sha

OUTPUT=ROOT/'dist/research/rack-clearance-20261220.json'
GROUPS={
    'coarse':(range(1401,1413),['50','55','60','65','70','75']),
    'fine':(range(1501,1509),['55','56','57','58','59','60','75'])
}


def audit(data):
    previous=check(json.loads(SOURCE.read_text()))
    assert data['script']==sha(ROOT/'scripts/rack_clearance.py')
    assert data['previous']==sha(SOURCE)
    groups={}
    for name,(seeds,modes) in GROUPS.items():
        plan=data[name]['design']
        assert hashlib.sha256(plan.encode()).hexdigest()==data[name]['sha256']
        records=data[name]['runs']
        rows={(r['seed'],r['mode']):r for r in records}
        assert len(records)==len(rows)==len(seeds)*len(modes)
        assert set(rows)=={(s,m) for s in seeds for m in modes}
        groups[name]=rows
        for (seed,mode),r in rows.items():
            assert r['mujoco']==previous[1401,'75']['mujoco']
            assert r['source_sha256']==previous[1401,'75']['source_sha256']
            assert r['step_s']==.002 and 'abort' not in r
            ref=rows[seed,'75']
            ev=r['events']
            assert [e['skill'] for e in ev]==ACTIONS
            assert ev[:3]==ref['events'][:3]
            assert (r['source'],r['target'])==(ref['source'],ref['target'])
            assert ev[3]['steps']==ref['events'][3]['steps']
            assert ev[3]['sim_s']==ref['events'][3]['sim_s']
            assert r['pause']==ev[3]['steps']-r['before']['steps']>=0
            if mode=='75':
                assert r['pause']==0 and r['before']==ev[3]
            if name=='coarse':
                if mode=='75':assert all(r[k]==v for k,v in previous[seed,mode].items())
                if mode=='50':assert r['before']==previous[seed,mode]['events'][3]
            assert ev[-1]['state_sha256']==ev[-2]['state_sha256']
            expanded=ev[:3]+[r['before']]+ev[3:]
            for e in expanded:
                assert e['submitted']==(e['skill']=='submit') and e['error'] is None
                assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
                assert e['pads'] in (0,1,2)
                assert e['peak_mm']+.00001>=e['separation']
                if not e['resets']:assert abs(e['sim_s']-.002*e['steps'])<1e-5
            for key in ('steps','peak_mm','resets'):
                vals=[e[key] for e in expanded]
                assert vals==sorted(vals)
            length=ev[4]['steps']-ev[3]['steps']
            assert set(r['contacts'])=={'source','target','gap'}
            for label,(n,first,last) in r['contacts'].items():
                if n:assert 1<=first<=last<=length and 0<n<=last-first+1
                else:assert first is None and last is None
                if name=='fine':
                    intervals=r['intervals'][label]
                    assert all(1<=a<=b<=length for a,b in intervals)
                    assert all(a[1]+1<b[0] for a,b in zip(intervals,intervals[1:]))
                    assert n==sum(b-a+1 for a,b in intervals)
                    if n:assert intervals[0][0]==first and intervals[-1][1]==last
            assert (ev[4]['separation']>15)==(r['contacts']['gap'][2]==length)
    assert len({r['events'][0]['state_sha256'] for rows in groups.values() for r in rows.values()})==20
    return groups


def report(groups):
    for name,(seeds,modes) in GROUPS.items():
        rows=groups[name]
        clean=[s for s in seeds if all(not flagged(rows[s,m]) for m in modes)]
        print(name,'unflagged seeds',clean)
        print('mm  source  target  gap  cap-near  body-near  pass  pass-clean  median-source-ms')
        for m in modes:
            rr=[rows[s,m] for s in seeds]
            print(m,*(sum(bool(r['contacts'][k][0]) for r in rr) for k in ['source','target','gap']),
                  *(sum(r['events'][4][k]<15 for r in rr) for k in ['cap_xy','body_xy']),
                  sum(map(passed,rr)),sum(passed(rows[s,m]) for s in clean),
                  2*median(r['contacts']['source'][0] for r in rr))
        print('source contact vs pass',Counter((bool(r['contacts']['source'][0]),passed(r)) for r in rows.values()))
        for lo,hi in zip(modes,modes[1:]):
            print(lo,hi,Counter((passed(rows[s,lo]),passed(rows[s,hi])) for s in seeds))
        print('first passing height',[(s,next((m for m in modes if passed(rows[s,m])),None)) for s in seeds])


if __name__=='__main__':
    if len(sys.argv)==2:
        folder=Path(sys.argv[1])
        data=dict(script=sha(ROOT/'scripts/rack_clearance.py'),previous=sha(SOURCE))
        for name,(seeds,modes) in GROUPS.items():
            plan=folder/('plan.txt' if name=='coarse' else 'fine.txt')
            out=folder/('runs' if name=='coarse' else 'fine')
            data[name]=dict(design=plan.read_text(),sha256=sha(plan),
                runs=[json.loads((out/f'{s}-{m}.json').read_text()) for s in seeds for m in modes])
        groups=audit(data)
        (folder/'summary'/OUTPUT.name).write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        groups=audit(json.loads(OUTPUT.read_text()))
    report(groups)
