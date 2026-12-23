"""Join first-frame measurements to the original CLI outcomes and paired wall times."""
from collections import Counter
from pathlib import Path
from statistics import median
import json
import sys

DATA = Path(__file__).resolve().parents[1] / 'dist/research'
SOURCES = [
    'browser-comparison', 'browser-serial-cli-20261219-v2',
    'codex-session-comparison-20261219-v2', 'codex-session-static-notes-20261219-v1',
    'codex-session-sol-supplement-20261219-v1', 'calibration-memory-comparison',
    'serial-planning-comparison', 'serial-flex-planning-comparison', 'xrd-resource-comparison'
]
STUDIES = [
    ('calibration', 'calibration-paired-description', 'note_minus_direct_wall_s', 'note_minus_direct_policy_requests'),
    ('fixed', 'serial-planning-comparison', 'submitted_wall_delta_planner_minus_direct_s', 'policy_request_delta_planner_minus_direct'),
    ('variable', 'serial-flex-planning-comparison', 'submitted_wall_delta_planner_minus_direct_s', 'policy_request_delta_planner_minus_direct'),
    ('lookup', 'xrd-resource-comparison', 'submitted_time_library_minus_goal_s', 'policy_requests_library_minus_goal'),
]


def source(name):
    return json.loads((DATA / (name + '.json')).read_text())


def roster():
    rows = [v for name in SOURCES for v in source(name)['attempts']]
    out = {a['attempt_id']: a for a in rows}
    assert len(rows) == len(out) == 104
    assert Counter(a['status'] for a in rows) == dict(submitted=88, unsubmitted=1, infrastructure_error=15)
    return out


def build_pairs(obs):
    people = roster()
    assert set(people) == set(obs)
    result = []
    for task, name, time_key, calls_key in STUDIES:
        study = source(name)
        for pair in study.get('pairs', study.get('paired_outcomes')):
            model = pair['model_requested']
            instance = pair.get('scene_seed', pair.get('repeat'))
            if task == 'calibration':
                ids = [pair['direct_attempt_id'], pair['note_attempt_id']]
            elif task == 'lookup':
                ids = [pair['goal_attempt_id'], pair['library_attempt_id']]
            else:
                matches = [a for a in study['attempts'] if a['model_requested'] == model and a['scene_seed'] == instance]
                ids = [a['attempt_id'] for a in sorted(matches, key=lambda a: a['agent_method'] != 'codex-session-screen-json-v2')]
            a, b = (people[k] for k in ids)
            assert a['agent_method'] == 'codex-session-screen-json-v2' != b['agent_method']
            assert a['model_requested'] == b['model_requested'] == model
            field = 'repeat' if task == 'lookup' else 'scene_seed'
            assert a[field] == b[field] == instance
            assert a['task_id'] == b['task_id']
            flags = [obs[k]['first']['interior_sd'] <= 8 for k in ids]
            row = dict(task=task, model=model.split('-')[-1], instance=instance, ids=ids,
                       low=flags, seconds=pair[time_key], calls=pair[calls_key])
            complete = a['status'] == b['status'] == 'submitted'
            assert complete == (row['seconds'] is not None)
            if complete:
                assert abs(b['submitted_wall_s'] - a['submitted_wall_s'] - row['seconds']) < .002
                assert b['requests'] - a['requests'] == row['calls']
                u, v = [obs[k]['timing'] for k in ids]
                assert u['plan_calls'] == 0
                assert v['plan_calls'] == b.get('planner_requests', 0)
                row['planner_s'] = v['plan_s']
                row['worker_s'] = round(v['worker_s'] - u['worker_s'], 3)
                row['worker_calls'] = row['calls'] - v['plan_calls']
                row['later_requests_s'] = round(row['worker_s'] + v['plan_s'] - v['first_s'] + u['first_s'],3)
            result.append(row)
    assert len(result) == 24 and len({k for row in result for k in row['ids']}) == 48
    return result


def check(data):
    obs = data['observations']
    pairs = build_pairs(obs)
    assert pairs == data['pairs']
    assert sum(o['setup']['interior_sd'] <= 8 for o in obs.values()) == 67
    low = [o for o in obs.values() if o['first']['interior_sd'] <= 8]
    assert len(low) == 60 and all(o['first']['dominant_fraction'] > .999 for o in low)
    assert sum(o['first_elapsed_s'] is not None for o in obs.values()) == 100
    assert sum(o['first_elapsed_s'] is not None for o in low) == 57
    assert sum(o['second'] is not None for o in obs.values()) == 99
    assert all(o['second'] is None or o['second']['interior_sd'] > 8 for o in obs.values())
    assert Counter(o['event'] for o in low) == {'wait': 50, 'planner': 7, None: 3}
    assert Counter(o['event'] for o in obs.values() if o['first']['interior_sd']>8) == {
        'click': 36, 'scroll': 3, 'planner': 3, 'done': 1, None: 1}
    for r in pairs:
        if r['seconds'] is None:
            continue
        a, b = (obs[k] for k in r['ids'])
        assert (b['event'] == 'planner') == (r['task'] in ('fixed', 'variable'))
        assert a['event'] != 'planner'
    planned = [r for r in pairs if r['seconds'] is not None and r['task'] in ('fixed','variable')]
    assert len(planned) == 8 and sum(r['seconds'] > 0 for r in planned) == 7
    assert sum(r['worker_calls'] for r in planned) == -14
    assert sum(r['calls'] for r in planned) == 33
    assert round(sum(r['planner_s'] for r in planned), 3) == 529.520
    assert round(sum(r['worker_s'] for r in planned), 3) == -164.946
    assert sum(r['worker_s'] < 0 for r in planned) == 7
    assert sum(r['worker_s'] + r['planner_s'] > 0 for r in planned) == 7
    assert sum(r['later_requests_s'] > 0 for r in planned) == 7
    print('First response on low-contrast inputs:', Counter(o['event'] for o in low))
    print('First response on other inputs:', Counter(o['event'] for o in obs.values() if o not in low))
    for family in [('calibration',), ('fixed',), ('variable',), ('fixed','variable'), ('lookup',)]:
        rows = [r for r in pairs if r['task'] in family and r['seconds'] is not None]
        same = [r for r in rows if r['low'][0] == r['low'][1]]
        for label, group in [('all',rows), ('same',same), ('both clear',[r for r in same if not any(r['low'])])]:
            if not group:
                print(family,label,'empty')
                continue
            print(family,label, len(group), 'longer',sum(r['seconds']>0 for r in group),
                  'longer subsequent requests',sum(r['later_requests_s']>0 for r in group),
                  'medians (s, calls, subsequent request s)',[round(median(r[k] for r in group),3)
                  for k in ('seconds','calls','later_requests_s')])


if __name__ == '__main__':
    check(json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else source('cli-timing-20261220'))
