"""Validate wait durations, unchanged prefixes and descent contacts."""
from pathlib import Path
import itertools, json, statistics, sys
from verify_rack_clearance import audit,OUTPUT,passed,flagged
ARMS=[(0,0),(100,0),(0,100),(250,0),(0,250)]
PATHS=[(s,'58') for s in range(1501,1509)]+[(1507,'57'),(1507,'59')]
DATA=OUTPUT.with_name('descent-wait-20261220.json')

def verify(rows):
    refs=audit(json.loads(OUTPUT.read_text()))['fine']
    grid={(r['seed'],r['mode'],r['pre'],r['post']):r for r in rows}
    assert len(rows)==len(grid)==50
    for (s,m),(a,b) in itertools.product(PATHS,ARMS):
        ref=refs[s,m]
        r=grid[s,m,a,b]
        e=r['events']
        d=r['descent']
        assert r['step_s']==.002 and r['source_sha256']==ref['source_sha256']
        assert r['before']==ref['before'] and e[:3]==ref['events'][:3]
        if a==0:assert e[:5]==ref['events'][:5]
        if a==b==0:assert {k:r[k] for k in ref}==ref
        assert e[3]['steps']-ref['events'][3]['steps']==a
        assert d['steps']-e[4]['steps']==b
        if b==0:assert d['state_sha256']==e[4]['state_sha256']
        contacts=r['lower_contacts']
        hit=r['first_hit']
        assert (hit is None)==(not contacts)
        if hit:assert contacts[0][0]==hit['step']
        end=-1
        for left,right in contacts:
            assert end+1<left<=right<=e[5]['steps']-d['steps']
            end=right
        assert e[-1]['submitted'] and not flagged(r)
        assert passed(r)==(829<e[-1]['height']<831 and e[-1]['body_xy']<15)
    for a,b in ARMS:
        group=[grid[s,m,a,b] for s,m in PATHS]
        failed=[(r['seed'],r['mode']) for r in group if not passed(r)]
        assert failed==([(1507,'58')] if (a,b) in [(0,0),(0,250)] else [])
        r=grid[1507,'58',a,b]
        print(a,b,10-len(failed),'of 10, median XY',round(statistics.median(v['descent']['body_xy'] for v in group),3),
              '1507 at 58 mm final z',round(r['events'][-1]['height'],3))
        if a==0:assert r['first_hit']['step']==62 and 7.29<r['descent']['body_xy']<7.31

if __name__=='__main__':
    if len(sys.argv)>1:
        data=[json.loads(f.read_text()) for f in sorted(Path(sys.argv[1]).glob('*.json'))]
        verify(data)
        if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:verify(json.loads(DATA.read_text()))
