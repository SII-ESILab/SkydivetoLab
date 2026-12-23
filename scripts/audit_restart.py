"""Join browser-prompt observations to the original 44 instrument histories."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1] / 'dist/research'
FILE = ROOT / 'restart-20261220.json'
TRIALS = [r for r in json.loads((ROOT/'screen-20261220/api-paired.json').read_text())['attempts'] if r['turns']]
STARTS = json.loads((ROOT/'startup-20261220.json').read_text())
BOX = (425, 47, 850, 94)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def measure(source):
    from PIL import Image, ImageChops

    def get(r, t):
        file = source / f"{r['cell']:02d}" / r['attempt_id'] / f"frame-{t['turn']-1:03d}.png"
        assert digest(file.read_bytes()) == t['frame_sha256']
        return Image.open(file).convert('RGB')

    ref = get(TRIALS[0], TRIALS[0]['turns'][3]).crop(BOX).convert('L')
    for r in TRIALS:
        for t in r['turns']:
            screen = get(r, t)
            patch = screen.crop(BOX).convert('L')
            delta = sum(ImageChops.difference(patch, ref).histogram()[6:])
            blue = screen.crop((1080, 148, 1216, 204)).getcolors(7617)
            count = sum(n for n,(red,g,b) in blue if red < 32 and g < 110 and b > 185)
            yield [r['cell'], t['turn'], t['frame_sha256'], delta,
                   screen.getpixel((10,10))[0], screen.getpixel((856,12))[0], count]


def state(t, obs, blank):
    delta, bg, corner, blue = obs
    visible = delta <= 399
    assert visible == (bg == 99 and corner == 247)
    if blank:
        assert not visible
        return 'B'
    if t['action'] != 'click':
        assert not visible or t['action'] is None
        return 'I' if visible else '.'
    x, y = [round(t['params'][k]*n/1000) for k,n in zip('xy',(1279,899))]
    if visible:
        if 106 <= y <= 144:
            if 707 <= x <= 770:
                return 'C'
            if 779 <= x <= 842:
                return 'A'
        return 'X'
    return 'S' if blue > 2800 and 1086 <= x <= 1210 and 155 <= y <= 198 else '.'


def summarize(observations):
    rows = []
    assert len(TRIALS) == len(STARTS) == 44
    for r, start in zip(TRIALS, STARTS):
        assert r['cell'] == start['cell']
        ts = r['turns']
        assert len(ts)==len(start['frames'])
        raw, text = [], ''
        for t, frame in zip(ts, start['frames']):
            c,i,h,*pixel = next(observations)
            assert (c,i,h) == (r['cell'], t['turn'], t['frame_sha256'])
            assert h == frame['sha256']
            text += state(t, pixel, frame['interior_sd'] <= 8)
            raw.append(pixel)
        on = [s in 'ACXI' for s in text]
        episodes = [i for i,v in enumerate(on) if v and not on[i-1]]
        assert not on[0] and all(text[i-1]=='S' and 'S' in text[:i-1] for i in episodes)
        assert all(on[i+1] == (s in 'XI') for i,s in enumerate(text[:-1]) if on[i])
        assert 'S' in text
        rows.append(dict(cell=c, evidence=raw, actions=text, episodes=len(episodes),
                         frames=digest(''.join(t['frame_sha256'] for t in ts).encode())))
    assert next(observations, None) is None
    return rows


def controls(folder):
    rows = []
    for path in sorted(folder.glob('*.json')):
        r = json.loads(path.read_text())
        assert not r['err']
        rows.append({k:r[k] for k in ('cell','arm','block','center','dialogs','same','events','passed','sha256','signature')})
    return rows


def records(source):
    times = []
    for r in TRIALS:
        if r['status'] != 'submitted':
            continue
        path = source / f"{r['cell']:02d}" / r['attempt_id'] / 'record.json'
        assert digest(path.read_bytes()) == r['hashes']['record.json']
        times.append(dict(cell=r['cell'], seconds=json.loads(path.read_text())['wall_s'],
                          sha256=digest(path.read_bytes())))
    return times


def check(study):
    rows = study['traces']
    assert len(rows)==len(TRIALS)
    assert all(len(r['evidence'])==len(t['turns']) for r,t in zip(rows,TRIALS))
    observed = ([r['cell'], t['turn'], t['frame_sha256'], *pixel]
                for r, x in zip(TRIALS, rows)
                for t, pixel in zip(r['turns'], x['evidence']))
    assert summarize(observed) == rows
    groups = {}
    for trial, row in zip(TRIALS, rows):
        s = row['actions']
        hist = Counter(s)
        prompt = sum(hist[k] for k in 'ACXI')
        data = dict(starts=1, calls=len(s), exposed=int(prompt>0), prompts=row['episodes'],
                    modal=prompt, invalid=hist['I'], ok=hist['A'], cancel=hist['C'], outside=hist['X'],
                    accepted=int('A' in s), submitted=int(trial['status']=='submitted'),
                    blank=hist['B'], first_ready=int(s.lstrip('B')[0]=='S'))
        for group in (trial['model'], trial['status'], 'all'):
            groups.setdefault(group,Counter()).update(data)
    for k,v in groups.items():
        print(k,dict(v))
    totals = groups['all']
    assert [totals[k] for k in ('calls','modal','prompts','invalid','ok','cancel','outside')] == [1405,333,134,186,125,3,19]
    assert (totals['exposed'], totals['accepted']) == (31,26)
    assert sum(r['actions'].count('A') for r in rows) == 125
    outcomes = Counter()
    for r in rows:
        for i,ch in enumerate(r['actions']):
            if ch in 'ACXI':
                nxt=r['actions'][i+1:i+2]
                outcomes[ch,'end' if not nxt else 'visible' if nxt in 'ACXI' else 'gone'] += 1
    print('Follow-up observations',dict(outcomes))
    assert (outcomes['A','gone'],outcomes['C','gone'],outcomes['X','visible'],outcomes['I','visible'])==(121,3,18,181)
    assert sum(r['actions'].index('S') < 2 for r in rows)==38
    assert sum('A' not in r['actions'] and t['status'] in ('submitted','unsubmitted')
               for t,r in zip(TRIALS,rows))==14
    for symbols in ('B','ACXI','BACSXI.'):
        turns=[t for trial,row in zip(TRIALS,rows)
               for t,s in zip(trial['turns'],row['actions']) if s in symbols]
        print(symbols, len(turns), 'tokens',sum(t['tokens'] or 0 for t in turns),
              'request seconds',round(sum(t['latency_s'] for t in turns),3))
    submitted = [(t,r) for t,r in zip(TRIALS,rows) if t['status']=='submitted']
    assert len(submitted)==len(study['records'])==9
    for (t,r),obs in zip(submitted,study['records']):
        assert obs['cell']==t['cell'] and obs['sha256']==t['hashes']['record.json']
        elapsed=[v['elapsed_s'] for v in t['turns']]
        acts=r['actions']
        first=elapsed[acts.index('S')]
        final=elapsed[acts.rindex('A')] if 'A' in acts else first
        assert abs(elapsed[-1]-final-obs['seconds']) <= .033
        print(t['cell'],'clock',obs['seconds'],'from first Start',round(elapsed[-1]-first,3),'from last launch',round(elapsed[-1]-final,3))
    cases = study['controls']
    assert sorted((v['block'],v['cell'],v['arm']) for v in cases) == [(b,c,a) for b in '12' for c in (26,32) for a in 'ABCL']
    assert len({r['sha256'] for r in cases})==16
    for c in (26,32):
        assert len({r['signature'] for r in cases if r['cell']==c}) == 1
    for r in cases:
        a=r['arm']
        assert r['center']==[1148,177]
        expected=[['confirm','Replace the active run? Export a submitted run first to keep it.']]
        assert r['dialogs']==(expected if a in 'AC' else [])
        assert r['same']==(a!='A')
        assert r['passed']==([] if a=='A' else ['S1','S2','S3'])
        assert (r['events']==0)==(a=='A')
    print('Verified 16 submissions from matched Point states.')


if __name__ == '__main__':
    if len(sys.argv)==4:
        obj=dict(traces=summarize(measure(Path(sys.argv[1]))), records=records(Path(sys.argv[1])), controls=controls(Path(sys.argv[2])))
        check(obj)
        Path(sys.argv[3]).write_text(json.dumps(obj,separators=(',',':'))+'\n')
    else:
        check(json.loads(FILE.read_text()))
