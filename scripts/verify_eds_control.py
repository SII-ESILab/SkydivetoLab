"""Reconstruct EDS Area activation order and outcome from the published record."""
from collections import Counter
from pathlib import Path
import json

path = Path(__file__).resolve().parents[1]/'dist/research/eds-control-20261220.json'
data = json.loads(path.read_bytes())
assert list(data['settings']) == ['deepseek-v4.1-flash-1214']
required = {'S3', 'S5', 'S6', 'A1'}
prefix = ['area-btn','close-area','btn-label','close-area','btn-maps','close-area']
order = ['sequence','procedure','visual']
assert len(data['runs'])==9
frames, totals, next_click = [], {}, Counter()
for i,r in enumerate(data['runs']):
    arm = r['condition']
    assert r['cell']==i and r['block']==i//3 and arm==order[(i+i//3)%3]
    turns = r['turns']
    assert 1<=len(turns)<=12 and all(t['tokens']>0 and len(t['frame'])==64 for t in turns)
    assert r['post_submit_screenshot_timeout']==(i==4)
    clicks = [x for t in turns for x in t['clicked']]
    displayed = turns[-1]['image'] and turns[-1]['title']=='Composite'
    assert bool(r['record'])==r['submitted']==(r['passed'] is not None)
    assert r['submitted']==(turns[-1]['target']['id']=='instrument-submit')
    assert not r['submitted'] or ('A1' in r['passed'])==(displayed and 'btn-composite' in clicks)
    assert r['success']==(set(r['passed'] or [])==required)
    if len(turns)>=7:
        assert [t['clicked'] for t in turns[:6]]==[[k] for k in prefix]
        t = turns[6]
        frames.append(t['frame'])
        next_click[t['target']['id']] += 1
        if t['target'].get('disabled'):
            assert not t['clicked']
    c = totals.setdefault(arm,Counter())
    c.update(runs=1,calls=len(turns),tokens=sum(t['tokens'] for t in turns),
             submitted=r['submitted'],passes=r['success'],**{k:int(k in clicks)
             for k in ('btn-label','btn-maps','btn-elements','btn-composite')})
assert len(frames)==8 and len(set(frames))==1
print('Shared observation',frames[0],dict(next_click))
for arm in order:
    print(arm,dict(totals[arm]))
print('Total',dict(sum(totals.values(),Counter())))
