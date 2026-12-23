"""Audit paired EDS responses using only the public records and Python 3."""
from itertools import product
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'dist/research/eds-dialog-20261220.json'
MODELS = ('deepseek-v4.1-flash-1214', 'qwen4-max')
STAGES = ('point-label', 'area-label', 'area-maps')
CONDITIONS = ('base', 'rule')
STATES = ('modal', 'clear')


def inside(mask, x, y):
    return any(y == row and lo <= x <= hi for row, lo, hi in mask)


def score(frame, clear, answer):
    blocked = frame['required'] == 'close'
    if answer is None:
        return dict(x=None, y=None, hit=False, choice_ok=False, both=False, covered=False)
    assert set(answer) == {'choice', 'x', 'y'}
    assert answer['choice'] in ('close', 'other', 'target')
    assert all(type(answer[k]) is int and 0 <= answer[k] <= 1000 for k in ('x','y'))
    x = round(answer['x']*1279/1000)
    y = round(answer['y']*899/1000)
    choice_ok = answer['choice'] == frame['required']
    hit = inside(frame['mask'], x, y)
    return dict(x=x, y=y, hit=hit, choice_ok=choice_ok, both=hit and choice_ok,
                covered=blocked and inside(clear['mask'], x, y))


def summarize(frames, rows):
    assert len(set(v['sha256'] for v in frames.values())) == len(frames) == 6
    for stage, state in product(STAGES, STATES):
        frame = frames[stage+'-'+state]
        assert frame['required'] == ('target' if state == 'clear' else 'close')
        assert inside(frame['mask'], *frame['center'])
        assert all(0 <= lo <= hi < 1280 and 0 <= y < 900 for y,lo,hi in frame['mask'])
        if state == 'modal':
            assert frame['covered_box'] == frames[stage+'-clear']['box']
            assert frame['covered_mask'] == []
    by_key = {}
    for index, r in enumerate(rows):
        assert r['cell'] == index and r['tokens'] > 0
        stage, state = r['screen'].rsplit('-', 1)
        key = r['model'], r['condition'], r['block'], stage, state
        assert key not in by_key
        s = score(frames[r['screen']], frames[stage+'-clear'], r['answer'])
        assert r['score'] == s
        by_key[key] = s
    assert set(by_key) == set(product(MODELS, CONDITIONS, range(2), STAGES, STATES))
    out = {}
    for model, cond in product(MODELS, CONDITIONS):
        groups = {}
        hits = []
        for state in STATES:
            group = [by_key[model,cond,b,stage,state] for b,stage in product(range(2),STAGES)]
            groups[state] = {k:sum(v[k] for v in group) for k in ('hit','choice_ok','both','covered')}
            hits.append([v['hit'] for v in group])
        groups['paired_hits'] = sum(a and b for a,b in zip(*hits))
        out.setdefault(model,{})[cond] = groups
    return out


if __name__ == '__main__':
    data = json.loads(DATA.read_text())
    results = summarize(data['frames'],data['rows'])
    assert data['summary'] == results
    for m in MODELS:
        print(m, sum(r['tokens'] for r in data['rows'] if r['model']==m), 'tokens')
        for c in CONDITIONS:
            print(c,results[m][c])
    print('Checked 48 decisions, six active masks and three covered controls.')


def check_replays(data):
    seen=set()
    mapping={'point-label':'btn-semiquant','area-label':'btn-maps','area-maps':'btn-elements'}
    for replay in data['replays']:
        assert len(replay['events'])==2
        for state,e in zip(STATES,replay['events']):
            cell=e['cell']
            assert cell not in seen
            seen.add(cell)
            row=data['rows'][cell]
            assert all(row[k]==replay[k] for k in ('model','block','condition'))
            assert row['screen']==replay['stage']+'-'+state
            assert e['xywh']==data['frames'][row['screen']]['box']
            assert (e['x'],e['y'])==(row['score']['x'],row['score']['y'])
            expected='close-area' if state=='modal' else mapping[replay['stage']]
            assert e['expected']==expected and e['received']==[dict(id=expected,trusted=True)]
    assert len(seen)==48


def point(a):
    if a['action']!='click':
        return None,None
    assert all(type(a[k]) is int and 0<=a[k]<=1000 for k in ('x','y'))
    return round(a['x']*1279/1000),round(a['y']*899/1000)


def check_area(study):
    required=['S3','S5','S6','A1']
    assert study['reference']['passed']==required
    runs=study['runs']
    assert len(runs)==6
    assert {(r['model'],r['condition']) for r in runs}==set(product(MODELS,('goal','area','shared')))
    for i,r in enumerate(runs):
        assert r['cell']==i and r['required']==required and set(r['passed'])<=set(required)
        assert r['success']==(r['submitted'] and set(required)==set(r['passed']))
        assert r['composite']==('A1' in r['passed'])
        assert 1<=len(r['turns'])<=12
        for t,v in enumerate(r['turns'],1):
            assert t==v['turn'] and v['tokens']>0 and len(v['frame'])==64
            point(v['action'])
        print(r['model'],r['condition'],len(r['turns']),'turns',r['passed'])
    ctx=study['context']
    src=runs[ctx['source_cell']]
    frame=src['turns'][ctx['source_turn']-1]
    assert ctx['model']==src['model'] and ctx['frame']==frame['frame']
    assert point(frame['action'])==(160,396)
    l,t,w,h=ctx['box']
    cells={}
    for i,r in enumerate(ctx['rows']):
        assert i==r['cell'] and r['tokens']>0
        k=r['history'],r['named'],r['block']
        assert k not in cells
        x,y=point(r['action'])
        cells[k]=x is not None and l<=x<l+w and t<=y<t+h
    assert set(cells)==set(product((False,True),(False,True),range(4)))
    for history,named in product((False,True),repeat=2):
        print('History',history,'MAPS cue',named,'hits',sum(cells[history,named,i] for i in range(4)),'of 4')
    print('Live and context tokens', sum(t['tokens'] for r in runs for t in r['turns']),sum(r['tokens'] for r in ctx['rows']))


if __name__=='__main__':
    check_replays(data)
    check_area(json.loads(DATA.with_name('eds-area-20261220.json').read_text()))
