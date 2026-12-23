"""Offline integrity and measurement checks for the three fixed controller schedules."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'dist/research'
ORDER = ('lift', 'replace', 'omit')
SEEDS = range(1201, 1225)


def sha(file):
    return sha256(file.read_bytes()).hexdigest()


def unstable(events):
    # Exploratory check added after a MuJoCo warning and clock reversal.
    return (any(b['sim_s'] < a['sim_s'] for a, b in zip(events, events[1:]))
            or any(e['separation'] > 1000 for e in events))


def indicators(events):
    end = events[-1]
    return {
        'pass': end['submitted'] and end['predicate'],
        'cap_only': end['cap_xy'] < 15 <= end['body_xy'],
        'far_body': end['cap_xy'] < 15 and end['body_xy'] > 330,
        'error': any(e['error'] for e in events),
        'unstable': unstable(events),
    }


def summarize(runs):
    summary = {}
    for arm in ORDER:
        records = [r['events'] for r in runs if r['arm'] == arm]
        stats = {k: sum(indicators(t)[k] for t in records)
                 for k in indicators(records[0])}
        for k in ['body_xy', 'cap_xy', 'height', 'separation']:
            values = [t[-1][k] for t in records]
            stats[k] = [min(values), round(median(values), 6), max(values)]
        stats['exceptions'] = dict(Counter(
            e['error'] for t in records for e in t if e['error']))
        summary[arm] = stats
    return summary


def validate(data):
    runs = data['runs']
    assert [(r['seed'], r['arm']) for r in runs] == [(s, a) for s in SEEDS for a in ORDER]
    assert sha256(data['plan'].encode()).hexdigest() == data['plan_sha256']
    for filename, expected in data['scripts'].items():
        assert sha(ROOT/'scripts'/filename) == expected
    control = json.loads((DATA/'dispatch-20261220.json').read_text())['runs'][10]
    assert control['cell'] == 10 and control['seed'] == 211
    paths = {a: [e['skill'] for e in control['results'][k]['events']]
             for a, k in [('lift', 'label'), ('replace', 'point')]}
    assert paths['lift'][2] == 'lift_tube' and paths['replace'][2] == 'transfer_tube'
    paths['omit'] = paths['lift'][:2] + paths['lift'][3:]
    assert paths['omit'] == paths['replace'][:2] + paths['replace'][3:]
    for r in runs:
        assert r['mujoco'] == '3.3.0' and r['source'] == data['source_sha256']
        t = r['events']
        assert [e['skill'] for e in t] == ['reset'] + paths[r['arm']]
        assert [e['submitted'] for e in t] == [False]*(len(t)-1)+[True]
        assert t[0]['sim_s'] == 0 and not t[0]['predicate']
        for e in t:
            assert e['predicate'] == (e['body_xy'] < 15 and 829 < e['height'] < 831)
            assert min(e['body_xy'], e['cap_xy'], e['separation']) >= 0
            assert abs(e['body_xy']-e['cap_xy']) <= e['separation']+0.000002
            assert len(e['state_sha256']) == 64

        assert t[-1]['state_sha256'] == t[-2]['state_sha256'] and not t[-1]['error']
    assert len({r['events'][0]['state_sha256'] for r in runs}) == len(SEEDS)
    for i in range(0, len(runs), 3):
        a, b, c = (r['events'] for r in runs[i:i+3])
        assert a[:3] == b[:3] == c[:3]
        assert b[3] == c[3]
    assert data['summary'] == summarize(runs)
    rejected = sorted({r['seed'] for r in runs if unstable(r['events'])})
    assert rejected == data['flagged_seeds']
    matched = [r for r in runs if r['seed'] not in rejected]
    assert data['sensitivity'] == summarize(matched)
    assert rejected == [1210]
    checks = data['recheck']
    assert [r['arm'] for r in checks] == list(ORDER)
    for r in checks:
        assert r['seed'] == 1210 and r['match']
        assert bool(r['clock_reversals']) == (r['arm'] != 'lift')
        for before, after in r['clock_reversals']:
            assert before > after and 0 < r['first_sep_s'] < before
    for i in range(0, len(matched), 3):
        a, b, c = (r['events'] for r in matched[i:i+3])
        assert indicators(b)['cap_only'] == indicators(c)['cap_only']
        assert not indicators(a)['error'] and not indicators(c)['error']
        assert all(e['error'] is None or (j == 4 and e['error'] == 'AttributeError')
                   for j, e in enumerate(b))
    print('Flagged scenes:', rejected)
    print('All runs:', json.dumps(data['summary'], indent=2))
    print('Matched sensitivity:', json.dumps(data['sensitivity'], indent=2))


if __name__ == '__main__':
    path = Path(sys.argv[1]) if len(sys.argv)>1 else DATA/'triplets-20261220.json'
    validate(json.loads(path.read_bytes()))
