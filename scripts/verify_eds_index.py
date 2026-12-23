"""Verify the paired EDS checklist runs and the one-click browser replay."""
import json
from pathlib import Path
from collections import Counter

data = json.loads((Path(__file__).resolve().parents[1]/'dist/research/eds-index-20261220.json').read_bytes())
runs = data['runs']
reference = ['area-btn','close-area','btn-label','close-area','btn-maps',
             'close-area','btn-elements','btn-composite','instrument-submit']
assert [r['condition'] for r in runs] == ['index','list','list','index','index','list']
assert [r['cell'] for r in runs if r['restored']] == [3]
assert data['prompt'].split('Ordered checklist:')[1].strip().count('\n') == 8
assert data['suffix'] == '\nCurrent step number: {turn}'


def verify(r):
    turns = r['turns']
    assert len(turns) in range(1,13)
    for t in turns:
        assert len(t['frame'])==64
        if t['target'].get('disabled'): assert not t['clicked']
    posted = turns[-1]['target']['id']=='instrument-submit'
    assert posted == bool(r['record']) == (r['passed'] is not None)
    checks = set(r['passed'] or [])
    assert r['success'] == (checks == {'S3','S5','S6','A1'})
    if posted:
        assert ('A1' in checks) == (turns[-1]['image'] and turns[-1]['title']=='Composite'
                                   and any('btn-composite' in t['clicked'] for t in turns))


stats = {'index':Counter(), 'list':Counter()}
for i,r in enumerate(runs):
    verify(r)
    assert i==r['cell'] and i//2==r['block']
    targets = [t['target']['id'] for t in r['turns']]
    assert r['submitted']==bool(r['record'])
    first = next((k for k,(hit,expected) in enumerate(zip(targets,reference),1) if hit!=expected),None)
    assert first==[6,2,3,4,4,5][i] and r['submitted'] and not r['success']
    print(i,r['condition'],'first deviation',first,'submitted checks',r['passed'])
    stats[r['condition']].update(calls=len(targets),tokens=sum(t['tokens'] for t in r['turns']),
        completed=r['success'],submitted=r['submitted'],composite=any(t['image'] for t in r['turns']))
for key,counts in stats.items():print(key,dict(counts))
print('total',dict(sum(stats.values(),Counter())))

a,b = data['replay']
for run in (a,b):verify(run)
assert a['kind']=='recorded' and b['kind']=='close'
x,y = a['turns'],b['turns']
assert len(x)==len(y)==9
assert x==[{k:v for k,v in t.items() if k!='tokens'} for t in runs[0]['turns']]
assert [n for n in range(9) if x[n]['action']!=y[n]['action']]==[5]
assert x[:5]==y[:5] and x[5]['frame']==y[5]['frame']
assert [t['target']['id'] for t in x[5:8]]==['modal-area']*3
assert [t['target']['id'] for t in y]==reference
assert a['passed']==['S3','S5'] and b['success']
for before,after in zip(x[5:],y[5:]):
    for t in (before,after):
        click=t['action']
        print((round(click['x']*1279/1000),round(click['y']*899/1000)),t['target']['id'],end='  ')
    print()

assert [item['cell'] for item in data['other_replays']]==[3,4]
for item in data['other_replays']:
    i=item['cell']
    base,repair=item['comparison']
    verify(base)
    verify(repair)
    x,y=base['turns'],repair['turns']
    assert len(x)==len(y)==9
    assert x==[{k:v for k,v in t.items() if k!='tokens'} for t in runs[i]['turns']]
    assert [j for j in range(9) if x[j]['action']!=y[j]['action']]==[3]
    assert x[:3]==y[:3] and x[3]['frame']==y[3]['frame']
    assert x[3]['clicked']==['modal-area'] and y[3]['clicked']==['close-area']
    assert not repair['success'] and repair['passed']==(['S3'] if i==3 else ['S3','S5'])
    print(i,'after moving turn four',repair['passed'],[t['target']['id'] for t in y[4:]])
