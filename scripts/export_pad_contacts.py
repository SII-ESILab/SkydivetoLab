"""Build derived measurements from the observer and the fixed rack intervention."""
from pathlib import Path
import json,math,sys

def export(f):
    record=json.loads(f.read_text())
    assert record['matched']
    rows=record['samples']
    target=rows[0]['target'][:2]
    def error(v,k):
        return round(math.dist(v[k][:2],target),4)
    def count(v):
        return sum(s.endswith(('left_pad','right_pad')) for s in set(v['cap_contacts']))
    assert all(count(r)==r['pads'] and r['target'][:2]==target for r in rows)
    ends={r['phase']:[count(r),error(r,'tcp'),error(r,'cap'),error(r,'body')]
          for r in rows if r['stage']=='end'}
    trace=[]
    for r in rows:
        if r['phase'] not in ('transfer_tube','lower_tube','release_tube'):continue
        ms=round(r['sim_s']*1000)
        if trace and ms-trace[-1][0]<49 and r['stage']!='end':continue
        trace.append([ms,*[round(error(r,k),2) for k in ('tcp','cap','body')]])
    times={r['phase']:round(r['sim_s']*1000) for r in rows if r['stage']=='end'}
    changes=[]
    for r in rows:
        if r['phase']!='transfer_tube':continue
        if not changes or changes[-1][1]!=count(r):
            changes.append([round(r['sim_s']*1000),count(r)])
    return dict(seed=record['seed'],arm=record['arm'],source=rows[0]['body'][:2],target=target,
                ends=ends,times=times,trace=trace,changes=changes)

def collect(k,z):
    controllers=[export(f) for f in sorted((k/'runs').glob('*.json'))]
    slots=[json.loads(f.read_text()) for f in sorted((z/'runs').glob('*.json'))]
    for row in slots:
        for event in row['events']:
            for key in ['height','separation','state_sha256']:
                del event[key]
    return dict(controllers=controllers,slots=slots)

if __name__=='__main__':
    print(json.dumps(collect(*map(Path,sys.argv[1:3])),separators=(',',':')))
