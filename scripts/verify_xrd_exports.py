"""Recompute scan and save agreement from the previously released XRD traces."""
from pathlib import Path
from collections import Counter
import hashlib
import json
from xrd_save_state import save_state, COMMIT

DIST = Path(__file__).resolve().parents[1]/'dist'
READ = lambda p: json.loads(p.read_bytes())
FIELDS = ('start_angle','end_angle','step_val','steptime_val')


def settings(r):
    assert r['task_id']=='xrd-scan' and r['upstream_commit']==COMMIT
    steps = r['upstream']['steps']
    specimen, = [s['chosen_text'] for s in steps if s['subtask_id']=='S1']
    start, = [s['state_snapshot'] for s in steps if s['subtask_id']=='S7']
    end, = [s['state_snapshot'] for s in steps if s['subtask_id']=='S8']
    order = [s['subtask_id'] for s in steps]
    assert order.index('S7')<order.index('S8')
    assert start['scan_ready'] and not start['scanning']
    assert save_state(r)['consistent_save_state']
    assert all(start[k]==end[k] for k in FIELDS)
    return [specimen]+[start[k] for k in FIELDS]


def history():
    rows = []
    comparison = READ(DIST/'research/xrd-resource-comparison.json')
    resource = {Path(a['record_url']).name:a for a in comparison['attempts'] if a['status']=='submitted'}
    assert len(resource)==9
    for f in sorted((DIST/'records').glob('*xrd-scan*.json')):
        r = READ(f)
        spec = settings(r)
        grade = r['evaluation']
        missing = set(grade['required'])-set(grade['passed'])
        assert missing in (set(),{'S4'}) and grade['success']==(not missing)
        if f.name in resource:
            q = resource.pop(f.name)
            assert hashlib.sha256(f.read_bytes()).hexdigest()==q['record_sha256']
            assert not q['outcome'] and not grade['success']
            group = 'lookup' if 'library' in q['agent_method'] else 'goal'
        else:
            group = 'skydive' if f.name.startswith('prospective-') else 'earlier-cli'
        rows.append(dict(source=f.name,group=group,settings=spec,score=len(grade['passed'])))
    assert not resource and len(rows)==20
    assert Counter(a['score'] for a in rows)=={8:17,9:3}
    assert all(r['settings'][1]==(5 if r['score']==8 else 10) for r in rows)
    return rows

def verify(data):
    assert data['upstream']==COMMIT and data['history']==history()
    source = DIST.parent/'scripts/xrd_artifacts.cjs'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==data['protocols'][1]['script']
    cases = [('Aluminium',.01),('Salt NaCl',.01),('Aluminium',.02),('316 Powder',.01),
             ('316 Powder',.02),('Salt NaCl',.005),('Salt NaCl',.02)]
    recipes = {'omit':([],[]),'lower':(['dw'],[5]),'restore':(['up','dw'],[5,10]),'raise':(['up'],[5])}
    expected = {(i,b,a) for i in range(7) for b in (1,2)
                for a in (recipes if i<2 else ('omit','lower'))}
    rows = {(r['id'],r['block'],r['arm']):r for r in data['runs']}
    assert len(rows)==len(data['runs'])==len({r['record'] for r in rows.values()})==36
    assert set(rows)==expected
    assert {tuple(r['settings']) for r in data['history'] if r['score']==8}=={
        (spec,5,80,step,.2) for spec,step in cases}
    results = Counter()
    for (i,b,arm),r in rows.items():
        name,step = cases[i]
        angle = 10 if arm=='raise' else 5
        assert r['settings']==[name,angle,80,step,.2]
        for stage in ['scan','save']:
            snap = r[stage]
            assert [snap[k] for k in FIELDS]==r['settings'][1:]
            assert not snap['scanning'] and not snap['doors_open'] and snap['power_ready']
            assert snap['angle_range_valid'] and snap['scan_rate_configured'] and snap['step_configured']
        assert r['scan']['scan_ready'] and r['save']['save_enabled']
        dirs,before = recipes[arm]
        assert r['buttons']==['#btn-start-'+v for v in dirs] and r['before']==before
        assert r['passed']==['S1','S2','S2a','S3']+['S4']*bool(dirs)+['S5','S6','S7','S8']
        assert r['success']==bool(dirs)
        assert r['size']>0 and r['blue']>200
        assert len(data['profiles'][r['rgb']])==112 and max(data['profiles'][r['rgb']])>100
        ref = rows[i,b,'omit']
        for key in ('file','rgb'):
            assert len(r[key])==64 and all(c in '0123456789abcdef' for c in r[key])
            assert (r[key]==ref[key])==(arm!='raise')
        results[arm,r['success'],r['file']==ref['file']]+=1
    for key in ('file','rgb'):
        assert len({r[key] for r in rows.values()})==5
        for a in rows.values():
            for b in rows.values():
                assert (a[key]==b[key])==(a['settings'][:2]==b['settings'][:2])
    print('Earlier submissions',Counter((r['group'],r['score']) for r in data['history']))
    print('History, passed, identical to omit',results)
    print('All 14 minimum-angle pairs match. All four reversals match. All four raised starts differ.')
    print('36 controlled downloads, five distinct files and five decoded RGB arrays.')


if __name__=='__main__':
    verify(READ(DIST/'research/xrd-exports-20261220.json'))
