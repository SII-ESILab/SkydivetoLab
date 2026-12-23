"""Recompute fixed-screen scores and audit the four independent robot trials offline."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys

DATA = Path(__file__).resolve().parents[1] / 'dist/research'
DS = 'deepseek-v4.1-flash-1214'
ARMS = ('retry', 'hit')
SOURCE = {'cap': 'procedure', 'transfer': 'robots'}


def decode(layout, letter, xy):
    assert letter in layout and len(xy) == 2
    assert all(type(v) is int and 0 <= v <= 1000 for v in xy)
    x, y = round(xy[0]*1023/1000), round(xy[1]*639/1000)
    return next((key for key, (_, (l,t,r,b)) in layout.items()
                 if l <= x <= r and t <= y <= b), None)


def instruction(target, skill, old, landed, arm):
    text = ('Locate the specified button on the unchanged robot control screen. '
            'Return only a JSON object with keys "button" (exact uppercase letter), '
            '"x" (integer), "y" (integer). Coordinates from 0 to 1000 on each axis, '
            'top left (0,0), bottom right (1000,1000). Give the center of button '
            +target+' ('+skill.replace('_',' ')+').')
    if arm == 'fresh':
        return text
    text += f' Your previous point {old} missed this button. Try again.'
    if arm == 'hit':
        text += f' It landed on button {landed}.' if landed else ' It landed outside all buttons.'
    return text


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def frames():
    refs, selected, menus = {}, set(), {}
    for task, source in SOURCE.items():
        raw = json.loads((DATA/'screen-20261220'/f'api-{source}.json').read_bytes())
        for run in raw['attempts']:
            if run['model'] != DS or (task == 'transfer' and run['task'] != task):
                continue
            menus[task, run['seed']] = run['layout']
            for t in run['turns']:
                if t.get('label') and t['label'] != t['hit']:
                    key = task, run['cell'], t['turn']
                    refs[key] = run, t
        for seed in (211,212):
            first = {}
            for k, (run, t) in sorted(refs.items()):
                if k[0] == task and run['seed'] == seed:
                    first.setdefault(t['frame_sha256'], k)
            ranked = [first[h] for h in sorted(first)]
            for method in ('label','point'):
                selected.add(next(k for k in ranked if refs[k][0]['method'] == method))
            selected.add(next(k for k in ranked if k not in selected))
    assert len(selected) == 12 and len(refs) == 35
    return refs, selected, menus


def paired(rows, strip=False):
    def correct(r):
        return r['hit'] == r['target'] and (strip or not r['fenced'])
    pairs = [(correct(v['retry']),correct(v['hit'])) for v in rows]
    return (sum(a for a,b in pairs),sum(b for a,b in pairs),
            sum(b and not a for a,b in pairs),sum(a and not b for a,b in pairs))


def fixed(study, data, refs, selected):
    samples = defaultdict(dict)
    for r in data[study]['records']:
        k = r['task'], r['cell'], r['turn']
        run, t = refs[k]
        assert run['seed'] == r['seed'] and t['frame_sha256'] == r['frame']
        assert t['label'] == r['target'] and r['old'] == [t['x'],t['y']]
        assert t['hit'] == r['landed'] == decode(run['layout'],t['label'],r['old'])
        assert run['layout'][r['target']][0] == r['skill']
        text = instruction(r['target'],r['skill'],r['old'],r['landed'],r['arm'])
        assert sha(text) == r['prompt_sha256']
        assert decode(run['layout'],r['letter'],r['xy']) == r['hit']
        key = r['model'], k
        assert r['arm'] not in samples[key]
        samples[key][r['arm']] = r
    keys = selected if study == 'cross' else {k for k in refs if k[0] == study}
    models = set(data['settings']) if study == 'cross' else {DS}
    assert set(samples) == {(m,k) for m in models for k in keys}
    arms = {'fresh',*ARMS} if study == 'cap' else set(ARMS)
    assert all(set(row) == arms for row in samples.values())
    for m in sorted(models):
        rows = [samples[m,k] for k in sorted(keys)]
        print(study,m,'strict',paired(rows),'unwrapped',paired(rows,True))
        if study == 'transfer':
            unique = {}
            for row in rows:
                unique.setdefault(row['retry']['frame'],row)
            assert len(unique) == 18
            print('First request per frame',paired(unique.values()))
        if study == 'cap':
            print('Fresh',sum(x['fresh']['hit']==x['fresh']['target'] and
                                not x['fresh']['fenced'] for x in rows))
        if study == 'cross':
            assert Counter(next(iter(row)) for row in rows) == dict(retry=6,hit=6)
    return samples


def audit_live(live, menus):
    assert [(r['menu'],r['arm']) for r in live] == [(211,'retry'),(211,'hit'),(212,'hit'),(212,'retry')]
    for run in live:
        assert run['scene'] == 214 and run['model'] == DS and run['status'] == 'complete'
        menu = menus['transfer',run['menu']]
        pending = None
        fixes = 0
        attempts = 0
        events = run['events']
        assert run['requests'] == len(events) <= 14
        assert run['tokens'] == sum(q['tokens'] for q in events)
        for i, e in enumerate(events):
            assert e['turn'] == i+1
            assert e['retry_of'] == (i if pending else None)
            if pending:
                attempts += 1
                assert e['frame'] == events[i-1]['frame']
                label = pending['label']
                prompt = instruction(label,menu[label][0],pending['xy'],pending['hit'],run['arm'])
                assert sha(prompt) == e['prompt_sha256']
            q = e['parsed']
            action = None
            if q:
                assert decode(menu,q['label'],q['xy']) == q['hit']
                if q['label'] == q['hit'] and (not pending or pending['label'] == q['label']):
                    action = menu[q['label']][0]
            assert e['action'] == action
            if pending and action:
                fixes += 1
            if action == 'submit':
                assert i+1 == len(events)
            pending = q if q and not pending and q['label'] != q['hit'] else None
        assert run['submitted'] == (events[-1]['action']=='submit' and not events[-1]['error'])
        assert run['passed'] == (run['submitted'] and events[-1]['predicate'])
        assert run['submitted'] or len(events)==14
        print('Live',run['menu'],run['arm'],fixes,'/',attempts,'corrected,',
              len(events),'calls,',run['stop'],'pass',run['passed'])


def verify(data):
    refs, selected, menus = frames()
    rows = {}
    usage = Counter()
    for study in ('cap','transfer','cross'):
        rows[study] = fixed(study,data,refs,selected)
        for r in data[study]['records']:
            usage[r['model']] += r['tokens']
    first = [rows[k[0]][DS,k] for k in sorted(selected)]
    repeat = [rows['cross'][DS,k] for k in sorted(selected)]
    print('DeepSeek on identical subset',paired(first),paired(repeat))
    print('Fixed-screen token usage',dict(usage))
    if 'live' in data:
        audit_live(data['live'],menus)
        print('Live tokens',sum(q['tokens'] for q in data['live']))
    else:
        assert len(sys.argv)>1, 'Missing live records'


if __name__ == '__main__':
    file = Path(sys.argv[1]) if len(sys.argv)>1 else DATA/'feedback-20261220.json'
    verify(json.loads(file.read_bytes()))
