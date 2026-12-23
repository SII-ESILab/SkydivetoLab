"""Recompute repeat and intervention disagreements from published coordinates."""
from collections import defaultdict
from itertools import combinations, product
from statistics import median
from verify_coordinates import ROOT, match, read

MODEL = 'deepseek-v4.1-flash-1214'
DIR = ROOT/'coordinates-20261220'


def summarize(rows, screens):
    base = {r['cell']: r for r in screens['rows'] if r['model'] == MODEL}
    assert len(base) == 32
    repeats = {}
    for index, reply in enumerate(rows):
        cell = reply['source']
        assert reply['block'] == index//32 and cell in base
        assert reply['cell'] == index and reply['tokens'] > 0
        assert reply['sha256'] == base[cell]['sha256']
        pair = (cell, reply['block'])
        assert pair not in repeats
        repeats[pair] = reply['answer']
    assert len(repeats) == len(rows) == 128
    results = {}
    for unit in ('normalized', 'pixels'):
        hits = {}
        letters = 0
        errors = defaultdict(list)
        for i,r in base.items():
            if r['units'] != unit:
                continue
            board = screens['layouts'][r['task']+str(r['menu'])]
            goal = r['target']
            assert board[goal][0] == r['skill']
            center = sum(board[goal][1][1::2])/2
            key = (r['skill'], r['scene'], r['menu'])
            assert key not in hits
            hits[key] = []
            for block in range(4):
                a = repeats[i,block]
                hits[key].append(match(board,a,unit) == goal)
                if a is not None:
                    letters += a['button'] == goal
                    y = a['y'] if unit == 'pixels' else round(a['y']*639/1000)
                    errors[key].append(y-center)
        assert len(hits) == 16
        def compare(axis):
            pairs = []
            aligned = []
            for (skill, scene, menu), a in hits.items():
                if axis == 'same':
                    pairs.extend(combinations(a, 2))
                    continue
                if axis == 'scene' and scene == 211:
                    b = hits[skill, 212, menu]
                elif axis == 'menu' and menu == 211:
                    b = hits[skill, scene, 212]
                else:
                    continue
                pairs.extend(product(a,b))
                aligned.extend(zip(a,b))
            assert len(pairs) == (96 if axis == 'same' else 128)
            out = dict(disagreements=sum(x!=y for x,y in pairs), pairs=len(pairs))
            if aligned:
                assert len(aligned) == 32
                out['within_block'] = sum(x!=y for x,y in aligned)
            return out
        results[unit] = dict(
            hits=sum(sum(a) for a in hits.values()), letters=letters,
            variable=sum(0<sum(a)<4 for a in hits.values()),
            contrasts={k:compare(k) for k in ('same','scene','menu')},
            cells=[dict(skill=k[0],scene=k[1],menu=k[2],hits=sum(hits[k]),
                        median_error_y=median(errors[k]) if errors[k] else None)
                   for k in sorted(hits)])
    return results


if __name__ == '__main__':
    screens = read(DIR/'screens.json')
    obs = read(DIR/'repeats.json')
    assert obs['model'] == MODEL and obs['settings'] == screens['settings'][MODEL]
    assert obs['source_plan'] == screens['plan_sha256']
    results = summarize(obs['rows'],screens)
    assert results == obs['summary']
    for unit, result in results.items():
        print(unit, result['hits'], 'hits and', result['letters'], 'correct letters in 64 requests')
        for name, rate in result['contrasts'].items():
            print(name, rate)
    print('Tokens',sum(row['tokens'] for row in obs['rows']))
