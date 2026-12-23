"""Verify all switches on the twelve XY failures that pass by ID."""
from pathlib import Path
from collections import Counter
import json
import sys
from replay_subsets import tasks, events
from verify_mismatch import action_pairs

DATA = Path(__file__).resolve().parents[1] / 'dist/research'
FILE = DATA / 'switches-20261220.json'


def load_simulations(directory):
    return {f.stem: json.loads(f.read_bytes()) for f in sorted(directory.glob('*.json'))}


def replay_pairs(pairs, edits):
    path = []
    for turn, point, letter in pairs:
        chosen = letter if turn in edits else point
        if chosen:
            path.append((turn, chosen))
        if chosen == 'submit':
            break
    return tuple(path)


def audit(simulations, partial=False):
    original = json.loads((DATA/'mismatch-20261220.json').read_bytes())['traces']
    changed = {r['key'] for r in original if r['scores']['xy'] != r['scores']['id']}
    used, records = set(), []
    for key, r, cache, plans, extra in tasks():
        pairs = list(action_pairs(r))
        choices = [i for i, x, y in pairs if x != y]
        assert len(plans) == 2**len(choices)
        missing = False
        for i, seq in enumerate(extra):
            name = f'{key}-{i:02d}'
            assert seq not in cache and name not in used
            used.add(name)
            if partial and name not in simulations:
                missing = True
                continue
            rec = simulations[name]
            assert tuple(events(rec)) == seq and seq[-1][1] == 'submit'
            assert rec['submitted'] and rec['success'] == rec['events'][-1]['passed']
            times = [e['sim_s'] for e in rec['events']]
            assert times == sorted(times)
            cache[seq] = rec
        if missing:
            continue
        wins = []
        for bits in range(2**len(choices)):
            pick = tuple(t for i,t in enumerate(choices) if bits & (1 << i))
            seq = replay_pairs(pairs, pick)
            assert plans[pick] == seq
            if not seq or seq[-1][1] != 'submit':
                continue
            rec = cache[seq]
            assert tuple(events(rec)) == seq and rec['submitted']
            if rec['success']:
                wins.append(list(pick))
        assert [] not in wins and choices in wins
        minimum = min(map(len,wins))
        reversals = [[w,t] for w in wins for t in choices if t not in w and sorted(w+[t]) not in wins]
        records.append(dict(key=key, model=r['model'], seed=r['seed'], origin=r['method'],
                            task='procedure' if key.startswith('procedure') else r['task'],
                            choices=choices, minimum=minimum, wins=wins, reversals=reversals,
                            required=sorted(set.intersection(*map(set,wins))),
                            schedules=len(set(plans.values())),
                            submitted=len({s for s in plans.values() if s and s[-1][1]=='submit'})))
    assert len(used) == 144 and simulations.keys() <= used
    if not partial:
        assert used == simulations.keys() and {r['key'] for r in records} == changed
    return records


def report(rows):
    print('Minimum switches by trace', [(r['key'], r['minimum']) for r in rows])
    print('Minimum distribution', sorted(Counter(r['minimum'] for r in rows).items()))
    print('Assignments, schedules, submitted, winning assignments',
          sum(2**len(r['choices']) for r in rows), sum(r['schedules'] for r in rows),
          sum(r['submitted'] for r in rows), sum(len(r['wins']) for r in rows))
    print('Reversals', [(r['key'], r['reversals']) for r in rows if r['reversals']])


if __name__ == '__main__':
    if len(sys.argv) > 1:
        sims = load_simulations(Path(sys.argv[1]))
        partial = '--partial' in sys.argv
        rows = audit(sims, partial)
        if not partial:
            FILE.write_text(json.dumps(dict(simulations=sims, traces=rows), separators=(',',':'))+'\n')
    else:
        data = json.loads(FILE.read_bytes())
        rows = audit(data['simulations'])
        assert rows == data['traces']
    report(rows)
