"""Replay three models' points on common input frames. No inference or simulation."""
from collections import defaultdict, Counter
from statistics import mean, median
from verify_coordinates import ROOT, read, match
from replay_decoder_transfer import calibrate

MODELS = ('glm-5.4','qwen4-max','deepseek-v4.1-flash-1214')
CONDITIONS = ('normalized', 'selected', 'pixels')


def point(answer, units):
    if answer is None:
        return None
    x, y = answer['x'], answer['y']
    if units == 'normalized':
        return round(x*1023/1000), round(y*639/1000)
    assert units == 'pixels'
    return x,y


def combine(points, fn, required):
    valid = [p for p in points if p is not None]
    if len(valid) >= required:
        return tuple(round(fn(axis)) for axis in zip(*valid))


def replay():
    data = read(ROOT/'coordinates-20261220/screens.json')
    assert len(data['rows']) == 96
    spec = calibrate()
    train = {(r['model'],r['seed'],t['frame_sha256'])
             for r in read(ROOT/'screen-20261220/api-robots.json')['attempts']
             for t in r['turns'] if t['label']}
    groups = defaultdict(dict)
    for r in data['rows']:
        assert r['status']=='response' and r['model'] in MODELS
        key = r['scene'],r['menu'],r['task'],r['stage'],r['target'],r['sha256']
        m, u = r['model'],r['units']
        assert (m,u) not in groups[key] and (m,423-r['menu'],key[-1]) not in train
        board = data['layouts'][r['task']+str(r['menu'])]
        assert board[r['target']][0]==r['skill']
        match(board,r['answer'],u)
        groups[key][m,u] = r['answer']
    assert len(groups)==len({key[-1] for key in groups})==16
    rows = []
    for (scene, menu, task, stage, target, sha), answers in sorted(groups.items()):
        left, top, right, bottom = data['layouts'][task+str(menu)][target][1]
        for cond in CONDITIONS:
            coords = []
            for m in MODELS:
                u = spec[m,menu]['choice'] if cond=='selected' else cond
                a = answers[m,'normalized' if cond=='selected' else cond]
                coords.append(point(a,u))
            group = dict(zip(MODELS,coords))
            for n in (3,2):
                for fn in (mean,median):
                    group[fn.__name__+str(n)] = combine(coords,fn,n)
            for i,m in enumerate(MODELS):
                group['omit_'+m] = combine(coords[:i]+coords[i+1:],mean,2)
            hits = {k:int(p is not None and left<=p[0]<=right and top<=p[1]<=bottom)
                    for k,p in group.items()}
            dy = {k:p[1]-(top+bottom)/2 for k,p in group.items() if p is not None}
            rows.append(dict(units=cond,scene=scene,menu=menu,task=task,stage=stage,
                             target=target,sha=sha,hits=hits,dy=dy))
    return rows


def counts(rows):
    return [sum(r['hits'][m] for r in rows) for m in rows[0]['hits']]


def report(rows):
    print(*rows[0]['hits'])
    for cond in CONDITIONS:
        block = [r for r in rows if r['units']==cond]
        assert len(block)==16
        for attr,val in [('units',cond),('scene',211),('scene',212),('menu',211),('menu',212)]:
            g = [r for r in block if r[attr]==val]
            print(attr,val,'n',len(g),'hits',*counts(g))
        for m in (*MODELS,'mean3','median3'):
            errors = [r['dy'][m] for r in block if m in r['dy']]
            print(m,'valid',len(errors),'mean signed Y',round(mean(errors),2))
    for stat in ('mean3','median3'):
        triples = [tuple(i['hits'][stat] for i in rows[j:j+3]) for j in range(0,len(rows),3)]
        print(stat,'grid, selected, new pixels',dict(Counter(triples)))


if __name__ == '__main__':
    report(replay())

