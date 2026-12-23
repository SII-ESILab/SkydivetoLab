"""Evaluate alternative coordinate decoders on fixed replies, without new inference."""
from collections import Counter
from pathlib import Path
import json
import sys
from verify_coordinates import ROOT, decode, fit, read
from replay_dispatch import simulate


def calibrate():
    base = read(ROOT/'screen-20261220/api-robots.json')['attempts']
    result = {}
    for model in sorted({r['model'] for r in base}):
        for test in (211,212):
            train = [(r,t) for r in base if r['model']==model and r['seed']!=test
                     for t in r['turns'] if t['label']]
            assert {r['seed'] for r,t in train} == {423-test}
            counts = {mode:sum(decode(r['layout'],t['x'],t['y'],mode)==t['label']
                               for r,t in train) for mode in ('normalized','pixels')}
            result[model,test] = dict(n=len(train), **counts, fit=fit(train),
                        choice='pixels' if counts['pixels']>counts['normalized'] else 'normalized')
    return result


def schedule(row, mode, spec):
    steps=[]
    for t in row['turns']:
        if not t['label']:
            continue
        button=decode(row['layout'],t['x'],t['y'],mode,spec['fit'])
        if button:
            skill=row['layout'][button][0]
            steps.append((t['turn'],skill))
            if skill=='submit':
                break
    return steps


def events(result):
    if 'abort' in result:
        return [tuple(p) for p in result['requested']]
    return [(e['turn'],e['skill']) for e in result['events']]


def jobs():
    spec=calibrate()
    old=read(ROOT/'dispatch-20261220.json')
    past={(r['source'],r['cell']):dict(r['results']) for r in old['runs']}
    for r in old['glm_pixels']:
        past[r['source'],r['cell']]['raw']=r['as_pixels']
    for tag in ('robots','procedure'):
        for row in read(ROOT/f'screen-20261220/api-{tag}.json')['attempts']:
            yield tag,row,spec[row['model'],row['seed']],past[tag,row['cell']]


def replay(job):
    tag,row,spec,previous=job
    simulations={}
    refs={}
    for mode in ('affine','pixels'):
        seq=schedule(row,mode,spec)
        ref=next((k for k,result in previous.items() if events(result)==seq),None)
        if ref is None:
            skills=[dict(seq).get(t['turn']) for t in row['turns']]
            if seq and seq[-1][1]=='submit':
                skills=skills[:seq[-1][0]]
            try:
                result=simulate(row,skills)
            except AssertionError as exc:
                if not str(exc).startswith('Near unreachable:'):
                    raise
                result=dict(abort='ik_unreachable',requested=seq,submitted=False,success=None)
            previous[mode]=simulations[mode]=result
            assert events(previous[mode])==seq
            ref=mode
        refs[mode]=ref
    refs['selected']=refs['pixels'] if spec['choice']=='pixels' else 'point'
    return dict(source=tag,cell=row['cell'],refs=refs,simulations=simulations)


if __name__=='__main__':
    import gc
    out=Path(sys.argv[1]).resolve()
    out.mkdir(exist_ok=True,parents=True)
    parts=int(sys.argv[2]) if len(sys.argv)>2 else 1
    part=int(sys.argv[3]) if len(sys.argv)>3 else 0
    for i,job in enumerate(jobs()):
        if i%parts!=part:
            continue
        tag,row,_,_=job
        if (out/'STOP').exists():
            break
        file=out/f"{tag}-{row['cell']:02d}.json"
        if file.exists():
            continue
        item=replay(job)
        temp=file.with_suffix('.tmp')
        temp.write_text(json.dumps(item)+'\n')
        temp.replace(file)
        print(file.stem,len(item['simulations']),flush=True)
        gc.collect()
