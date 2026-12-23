"""Leave one camera seed out. Choose one whole menu per task from normalized clicks."""
from collections import Counter
from itertools import product
from verify_coordinates import read, ROOT
from verify_replicates import summarize, DIR, MODEL


def compute():
    screens, draws = read(DIR/'screens.json'), read(DIR/'repeats.json')
    swap = read(ROOT/'button-swap-20261220.json')
    natural = summarize(draws['rows'],screens)
    assert natural==draws['summary']
    skills = {s['skill']:s['task'] for s in swap['screens']}
    assert len(skills)==4 and Counter(skills.values())=={'transfer':2,'unscrew':2}
    counts = Counter()
    for units,data in natural.items():
        for r in data['cells']:
            counts[units,skills[r['skill']],r['scene'],r['menu']]+=r['hits']
    trials = Counter()
    sources = {r['sha256']:r for r in screens['rows'] if r['model']==MODEL and r['units']=='normalized'}
    for a in swap['rows']:
        s = swap['screens'][a['screen']]
        task,scene = s['task'],s['scene']
        assert set(swap['settings'])=={MODEL} and task==skills[s['skill']]
        old = sources[s['source']]
        assert old['scene']==scene and old['menu']==211 and old['skill']==s['skill']
        # Only the vertical position is matched to the second menu.
        menu = 211+s['swap']
        board = screens['layouts'][task+str(menu)]
        box, = [box for skill,box in board.values() if skill==s['skill']]
        i = s['order'].index(s['target'])
        assert box==[711,40+66*i,1007,97+66*i]
        x,y = round(a['answer']['x']*1023/1000),round(a['answer']['y']*639/1000)
        key = ('rotate' if s['rotate'] else 'keep',task,scene,menu)
        trials[key]+=1
        counts[key]+=int(box[0]<=x<=box[2] and box[1]<=y<=box[3])
    assert len(trials)==16 and set(trials.values())=={6}
    result = []
    for task,test in product(sorted(set(skills.values())),[211,212]):
        train = 423-test
        def pair(k,seed):
            return [counts[k,task,seed,m] for m in (211,212)]
        fit = pair('normalized',train)
        result.append(dict(task=task,train=train,test=test,fit=fit,
                           tests={k:pair(k,test) for k in ['normalized','pixels','keep','rotate']}))
    return result


def compare(rows,tie):
    def choice(r):
        a,b = r['fit']
        return tie-211 if a==b else int(b>a)
    print('Ties to',tie,'menu selection',[211+choice(r) for r in rows])
    stats = {}
    for k in rows[0]['tests']:
        scores = [sum(r['tests'][k][idx(r)] for r in rows) for idx in
                  (choice,lambda r:1-choice(r),lambda r:0,lambda r:1)]
        print(k,'chosen / other / 211 / 212',scores)
        stats[k]=scores
    return stats


if __name__=='__main__':
    rows = compute()
    for r in rows:
        print(r)
    a = compare(rows,211)
    b = compare(rows,212)
    assert a['normalized']==[24,16,24,16] and a['pixels']==[21,21,22,20]
    assert [sum(v) for v in zip(a['keep'],a['rotate'])]==[42,29,37,34]
    assert b['normalized']==[27,13,24,16] and b['pixels']==[22,20,22,20]
    assert [sum(v) for v in zip(b['keep'],b['rotate'])]==[45,26,37,34]
    assert rows==read(ROOT/'menu-selection-20261220.json')
