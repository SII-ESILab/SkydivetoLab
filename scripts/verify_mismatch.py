"""Rebuild the four dispatch rules and the one-reply edits from archived answers."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

from replay_mismatch import tasks, events

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'dist/research'
OUTPUT = BASE / 'mismatch-20261220.json'
ARMS = ('xy', 'stop', 'move', 'id')
INPUTS = ['screen-20261220/api-robots.json', 'screen-20261220/api-procedure.json',
          'dispatch-20261220.json', 'point-offsets-20261220.json', 'point-jitter-20261220.json']


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def action_pairs(row):
    layout = row['layout']
    for i, t in enumerate(row['turns'], 1):
        assert t['turn'] == i
        if not t['label']:
            assert not t['hit']
            continue
        x, y = round(t['x'] * 1023 / 1000), round(t['y'] * 639 / 1000)
        hit = next((b for b, (_, (l,u,r,d)) in layout.items() if l <= x <= r and u <= y <= d), None)
        assert hit == t['hit']
        yield i, (layout[hit][0] if hit else None), layout[t['label']][0]


def derive(row):
    pairs = list(action_pairs(row))
    different = {i for i,x,y in pairs if x != y}
    stop = {i for i,x,y in pairs if 'submit' in (x,y)}
    def sequence(labels):
        out = []
        for i,x,y in pairs:
            a = y if i in labels else x
            if a:
                out.append((i,a))
            if a == 'submit':
                break
        return tuple(out)
    plans = dict(xy=sequence(set()), stop=sequence(stop), move=sequence(different-stop),
                 id=sequence(different))
    for mode,base in [('xy', set()), ('id', different)]:
        for i in different:
            seq = sequence(base ^ {i})
            if seq != plans[mode]:
                plans[f'{mode}-{i}'] = seq
    return plans


def check(data):
    assert data['inputs'] == {s:checksum(BASE/s) for s in INPUTS}
    sims, flags = data['simulations'], data['numerics']
    assert len(flags) == 13 and set(flags) <= sims.keys()
    assert all(v == ['gimbal'] for v in flags.values())
    traces, used, errors = [], set(), Counter()
    for key,row,cache,plans,extra in tasks():
        assert plans == derive(row)
        for i,seq in enumerate(extra):
            name = f'{key}-{i:02d}'
            rec = sims[name]
            assert name not in used and seq not in cache
            assert rec['submitted'] and tuple(events(rec)) == seq and seq[-1][1] == 'submit'
            assert rec['success'] == rec['events'][-1]['passed']
            times = [v['sim_s'] for v in rec['events']]
            assert times == sorted(times)
            errors.update(v['error'] for v in rec['events'] if v['error'])
            cache[seq] = rec
            used.add(name)
        def outcome(s):
            if not s or s[-1][1] != 'submit':
                return False
            rec = cache[s]
            assert tuple(events(rec)) == s and rec['submitted'] and 'abort' not in rec
            return rec['success']
        def terminal(s):
            return s[-1][0] if s and s[-1][1] == 'submit' else None
        scores = {m:outcome(s) for m,s in plans.items()}
        assert scores[{'point':'xy','label':'id'}[row['method']]] == row['success']
        assert terminal(plans['xy']) == terminal(plans['move'])
        assert terminal(plans['id']) == terminal(plans['stop'])
        traces.append(dict(key=key, model=row['model'], seed=row['seed'], origin=row['method'],
                           task='procedure' if key.startswith('procedure') else row['task'],
                           flagged=any(k.startswith(key+'-') for k in flags),
                           scores=scores, actions={a:list(map(list,plans[a])) for a in ARMS}))
    assert len(used) == 152 and used == set(sims) and len(traces) == 72
    assert errors == {'ValueError':25,'AttributeError':27}
    assert len({t['key'] for t in traces}) == 72
    assert sum(t['flagged'] for t in traces) == 4
    for group in ('origin','model','seed','task'):
        for v in sorted({t[group] for t in traces}):
            rows = [t for t in traces if t[group] == v]
            print(group, v, len(rows), [sum(t['scores'][a] for t in rows) for a in ARMS])
    for omit in (False,True):
        rows = [t for t in traces if not (omit and t['flagged'])]
        counts = Counter(''.join(str(int(t['scores'][a])) for a in ARMS) for t in rows)
        assert counts == {'1111':22,'0000':34 if omit else 38,'0001':6,'0011':4,'0101':2}
        print(len(rows), counts)
        for start in ('xy','id'):
            stat = Counter()
            for t in rows:
                sc = t['scores']
                vals = [v for k,v in sc.items() if k.startswith(start+'-')]
                if vals:
                    stat['edits'] += len(vals)
                    stat['passes' if sc[start] else 'fails'] += 1
                    if any(v != sc[start] for v in vals):
                        stat['loss' if sc[start] else 'gain'] += 1
            print(start,stat)
            if start == 'xy':
                assert stat == dict(edits=120 if omit else 144, passes=1, fails=30 if omit else 34, gain=3)
            else:
                assert stat == dict(edits=128 if omit else 154, passes=13, fails=18 if omit else 22, loss=12)
    return traces


if __name__ == '__main__':
    if len(sys.argv)>1:
        data=json.loads(Path(sys.argv[1]).read_bytes())
        data['inputs']={s:checksum(BASE/s) for s in INPUTS}
        data['traces']=check(data)
        OUTPUT.write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        data=json.loads(OUTPUT.read_bytes())
        assert check(data)==data['traces']
