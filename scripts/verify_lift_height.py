"""Check the six transfer scripts per seed without a simulator or API access."""
from pathlib import Path
from collections import Counter
from statistics import median
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[1]
MODES=['0','wait','25','50','75','100']
SEEDS=range(1401,1413)
ACTIONS=['reset','approach_tube','grip_tube','intervention','transfer_tube',
         'lower_tube','release_tube','withdraw','submit']
SOURCE=ROOT/'dist/research/lift-height-20261220.json'


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def passed(r):
    return r['events'][-1]['predicate'] if 'abort' not in r else None


def flagged(r):
    ev=r['events'][-1]
    return ev['resets']>0 or ev['peak_mm']>1000


def check(data):
    assert data['script']==sha(ROOT/'scripts/lift_height.py')
    assert hashlib.sha256(data['design'].encode()).hexdigest()==data['plan']
    runs=data['runs']
    rows={(r['seed'],r['mode']):r for r in runs}
    assert len(runs)==len(rows)==72 and set(rows)=={(s,m) for s in SEEDS for m in MODES}
    earlier=json.loads((ROOT/'dist/research/triplets-20261220.json').read_text())['runs'][0]
    for r in runs:
        assert r['mujoco']==earlier['mujoco'] and r['source_sha256']==earlier['source']
        assert r['step_s']==.002
        events=r['events']
        assert [e['skill'] for e in events]==ACTIONS[:len(events)]
        if 'abort' in r:
            assert len(events)<9 and r['abort']==ACTIONS[len(events)]
        else:
            assert len(events)==9 and events[-1]['submitted']
            assert events[-1]['state_sha256']==events[-2]['state_sha256']
        assert abs(math.dist(r['source'],r['target'])-events[0]['body_xy'])<1e-5
        for e in events:
            assert not e['error'] and e['pads'] in (0,1,2)
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
            assert e['submitted']==(e['skill']=='submit')
            assert e['peak_mm']+.00001>=e['separation']
            if not e['resets']:assert abs(e['sim_s']-.002*e['steps'])<1e-5
        for key in ('resets','steps','peak_mm'):
            seq=[e[key] for e in events]
            assert seq==sorted(seq)
    for s in SEEDS:
        ref=rows[s,'100']['events']
        for m in MODES:
            r=rows[s,m]
            assert r['events'][:3]==ref[:3]
            assert r['source']==rows[s,'100']['source'] and r['target']==rows[s,'100']['target']
        omit=rows[s,'0']['events']
        assert omit[2]['state_sha256']==omit[3]['state_sha256']
        assert omit[2]['steps']==omit[3]['steps']
        pause=rows[s,'wait']['events'][3]
        assert pause['steps']==ref[3]['steps']>ref[2]['steps']
        assert pause['sim_s']==ref[3]['sim_s']
    return rows


def describe(rows):
    clean=[s for s in SEEDS if all(not flagged(rows[s,m]) and 'abort' not in rows[s,m] for m in MODES)]
    print('Clean blocks',clean)
    for m in MODES:
        rr=[rows[s,m] for s in SEEDS]
        ev=[r['events'] for r in rr if 'abort' not in r]
        print(m,'passes',Counter(passed(r) for r in rr),'clean',sum(passed(rows[s,m]) for s in clean),
              'flagged',[r['seed'] for r in rr if flagged(r)],'resets',sum(bool(x[-1]['resets']) for x in ev),
              'dz',round(median(x[3]['height']-x[2]['height'] for x in ev),2),
              'body/cap near after traverse',[sum(x[4][k]<15 for x in ev) for k in ['body_xy','cap_xy']])
    for a,b in [('wait','100'),('0','25'),('25','50'),('50','75'),('75','100')]:
        print(a,b,Counter((passed(rows[s,a]),passed(rows[s,b])) for s in SEEDS))


if __name__=='__main__':
    if len(sys.argv)==2:
        folder=Path(sys.argv[1])
        data=dict(script=sha(ROOT/'scripts/lift_height.py'),plan=sha(folder/'design.txt'),
                  design=(folder/'design.txt').read_text(),
                  runs=[json.loads((folder/'runs'/f'{s}-{m}.json').read_text()) for s in SEEDS for m in MODES])
        rows=check(data)
        (folder/'summary'/SOURCE.name).write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        rows=check(json.loads(SOURCE.read_text()))
    describe(rows)
