"""Recompute the button, history and pacing contrasts with Python 3."""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[1] / 'dist/research'
DS = 'deepseek-v4.1-flash-1214'
QW = 'qwen4-max'


def read(path):
    return json.loads(path.read_text())


def buttons(data):
    originals = {(r['skill'],r['scene'],r['menu']):r
                 for r in read(DATA/'coordinates-20261220/screens.json')['rows']
                 if r['model']==DS and r['units']=='normalized'}
    screens = data['screens']
    assert len(screens)==len({r['sha256'] for r in screens})==32
    for index, s in enumerate(screens):
        assert s['id']==index
        old, alt = [originals[s['skill'],s['scene'],menu] for menu in (211,212)]
        assert old['target']==s['target'] and old['sha256']==s['source']
        order = list('ABCDEFGHI' if s['task']=='transfer' else 'ABCDEFGH')
        a,b = (order.index(k['target']) for k in (old,alt))
        if s['swap']:
            order[a],order[b] = order[b],order[a]
        if s['rotate']:
            fixed = [i for i in range(len(order)) if i not in (a,b)]
            order_old = order.copy()
            for i,j in zip(fixed,fixed[2:]+fixed[:2]):
                order[i] = order_old[j]
        assert ''.join(order)==s['order']
    outcomes, claims, offsets, stale = {}, Counter(), {}, 0
    for cell, row in enumerate(data['rows']):
        s = screens[row['screen']]
        assert row['cell']==cell and row['block']==cell//32 and row['tokens']>0
        ans = row['answer']
        assert all(type(ans[k])==int and 0<=ans[k]<=1000 for k in ('x','y'))
        x,y = round(ans['x']*1023/1000),round(ans['y']*639/1000)
        k = s['skill'],s['scene'],s['swap'],s['rotate'],row['block']
        assert k not in outcomes
        def inside(i):
            return 711<=x<=1007 and 40+66*i<=y<=97+66*i
        target = s['order'].index(s['target'])
        outcomes[k] = inside(target)
        offsets[k] = y-(68.5+66*target)
        claims[ans['button']==s['target']] += 1
        stale += s['swap'] and inside(ord(s['target'])-65)
    skills = sorted({s['skill'] for s in screens})
    assert len(skills)==4 and set(outcomes)==set(product(skills,(211,212),range(2),range(2),range(3)))
    print('Robot queries',len(outcomes),'tokens',sum(r['tokens'] for r in data['rows']))
    print('Hits',sum(outcomes.values()),'letters',claims[True],'old row after swap',stale,'of 48')
    for skill in skills:
        for swap in (0,1):
            keys = [k for k in outcomes if k[0]==skill and k[2]==swap]
            print(skill,swap,sum(outcomes[k] for k in keys),'of',len(keys),'median dy',median(offsets[k] for k in keys))
    for index,label in enumerate(('repeat','camera','swap','rotation')):
        pairs = []
        for a,b in combinations(outcomes,2):
            diff = [i for i in range(4) if a[i]!=b[i]]
            if diff==([index] if index else []):
                pairs.append(outcomes[a]!=outcomes[b])
        assert len(pairs)==(144 if index else 96)
        print(label,sum(pairs),'of',len(pairs))


def instrument(data):
    required = {'S3','S5','S6','A1'}
    ref = ['area-btn','close-area','btn-label','close-area','btn-maps',
           'close-area','btn-elements','btn-composite','instrument-submit']
    for kind in ('history','pace'):
        study = data[kind]
        assert study['prompt']==data['history']['prompt'].replace(
            ' A click or wait is followed by a 1.65 second pause.' if kind=='pace' else '', '')
        rows = study['runs']
        counts = Counter()
        seen = set()
        for i,r in enumerate(rows):
            key = (r['model'],r['block'],r['history'],r['pause'])
            assert i==r['cell'] and key not in seen
            seen.add(key)
            turns = r['turns']
            assert 3<=len(turns)<=12
            assert r['submitted']==bool(r['record'])==(r['passed'] is not None)
            assert r['success']==(set(r['passed'] or [])==required)
            assert all(t['tokens']>0 and len(t['frame'])==64 for t in turns)
            clicks = [q for t in turns for q in t['clicked']]
            assert clicks[:2]==ref[:2]
            composite = any(t['title']=='Composite' and t['image'] for t in turns)
            if r['submitted']:
                assert ('A1' in r['passed'])==(composite and 'btn-composite' in clicks)
            actual = [t['target']['id'] for t in turns]
            assert r['submitted']==(actual[-1]=='instrument-submit')
            assert r['submitted'] or len(turns)==12
            counts[r['model']] += sum(t['tokens'] for t in turns)
            dev = next((n for n,(a,b) in enumerate(zip(actual,ref),1) if a!=b),None)
            print(kind,key,'first deviation',dev,'turn 3',actual[2],
                  'Maps click', 'btn-maps' in clicks, 'composite',composite,'checks',r['passed'])
        assert seen==set(product([DS,QW],range(2),[True,False],[1650]) if kind=='history'
                         else product([QW],range(2),[True],[1650,8000]))
        print(kind,sum(len(r['turns']) for r in rows),'requests',dict(counts))


if __name__=='__main__':
    buttons(read(DATA/'button-swap-20261220.json'))
    instrument(read(DATA/'eds-followup-20261220.json'))
