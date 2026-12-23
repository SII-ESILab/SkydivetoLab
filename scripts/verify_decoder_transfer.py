"""Audit fixed-screen hits, unit selection and coordinate replay schedules."""
from collections import Counter
import json
from pathlib import Path
import sys
from replay_decoder_transfer import calibrate, jobs, schedule, events
from verify_coordinates import ROOT, read, match, decode

SCREENS = ROOT/'coordinates-20261220'
DEEP = 'deepseek-v4.1-flash-1214'


def screen_rows():
    params=calibrate()
    original=read(SCREENS/'screens.json')
    rows=[]
    frames={(r['model'],r['seed'],t['frame_sha256'])
            for r in read(ROOT/'screen-20261220/api-robots.json')['attempts'] for t in r['turns'] if t['label']}
    def record(group,cell,model,stim,ans,board,menu,swap=None):
        target=stim['target']
        assert board[target][0]==stim['skill']
        assert (model,423-menu,stim['sha256']) not in frames
        vals=[match(board,ans,'normalized')]
        for mode,test in [('affine',menu),('pixels',menu),('affine',stim['scene'])]:
            vals.append(decode(board,ans['x'],ans['y'],mode,params[model,test]['fit']) if ans else None)
        rows.append(dict(group=group,cell=cell,model=model,scene=stim['scene'],menu=menu,target=target,
                        skill=stim['skill'],swap=swap,sha=stim['sha256'],hits=[int(v==target) for v in vals],landed=vals))

    def board(r):
        return original['layouts'][r['task']+str(r['menu'])]

    index={}
    for i,r in enumerate(original['rows']):
        assert r['cell']==i
        index[r['model'],r['skill'],r['scene'],r['menu'],r['units']]=r
        if r['units']=='normalized':
            record('named',i,r['model'],r,r['answer'],board(r),r['menu'])
    assert len(index)==96
    assert [r['cell'] for r in original['rows'] if r['answer'] is None]==[51]
    for i,r in enumerate(read(SCREENS/'repeats.json')['rows']):
        s=original['rows'][r['source']]
        assert s['model']==DEEP and r['cell']==i and s['sha256']==r['sha256']
        if s['units']=='normalized':
            record('repeat',i,DEEP,s,r['answer'],board(s),s['menu'])
    swap=read(ROOT/'button-swap-20261220.json')
    for i,r in enumerate(swap['rows']):
        s=swap['screens'][r['screen']]
        raw=index[DEEP,s['skill'],s['scene'],211,'normalized']
        assert r['cell']==i and raw['sha256']==s['source']
        ref=board(raw)
        moved={key:[ref[key][0],ref[chr(65+j)][1]] for j,key in enumerate(s['order'])}
        assert set(moved)==set(ref)
        record('move',i,DEEP,s,r['answer'],moved,211,s['swap'])
    assert len(rows)==208 and Counter(Counter(r['sha'] for r in rows).values())=={3:24,7:8,10:8}
    for r in rows:
        mode=params[r['model'],r['menu']]['choice']
        r['selected']=r['hits'][2 if mode=='pixels' else 0]
        if r['group']=='named':
            px=index[r['model'],r['skill'],r['scene'],r['menu'],'pixels']
            assert r['sha']==px['sha256'] and r['target']==px['target']
            r['pixel_prompt']=int(match(board(px),px['answer'],'pixels')==r['target'])
    return rows


def replay_rows(files):
    assert len(files)==72
    traces=[]
    for (tag,r,spec,prior),item in zip(jobs(),files):
        assert (tag,r['cell'])==(item['source'],item['cell'])
        assert events(prior['point'])==schedule(r,'normalized',spec)
        scores={'point':prior['point']['success'],'label':prior['label']['success']}
        sequences={'point':events(prior['point'])}
        for mode in ('affine','pixels'):
            seq=schedule(r,mode,spec)
            ref=item['refs'][mode]
            if mode in item['simulations']:
                assert ref==mode and all(seq!=events(v) for v in prior.values())
                result=item['simulations'][mode]
                prior[ref]=result
                if 'abort' in result:
                    assert result['abort']=='ik_unreachable' and result['success'] is None and not result['submitted']
                else:
                    assert result['submitted']==bool(seq and seq[-1][1]=='submit')
                    assert result['success']==bool(result['submitted'] and result['events'][-1]['passed'])
                    assert all(e['error'] in (None,'ValueError','AttributeError','TypeError') for e in result['events'])
                    times=[e['sim_s'] for e in result['events']]
                    assert times==sorted(times)
            else:
                result=prior[ref]
            assert events(result)==seq
            sequences[mode]=seq
            scores[mode]=result['success']
        selected='pixels' if spec['choice']=='pixels' else 'point'
        assert item['refs']['selected']==item['refs'].get(selected,selected)
        scores['selected']=scores[selected]
        sequences['selected']=sequences[selected]
        changed={k:v!=sequences['point'] for k,v in sequences.items()}
        traces.append(dict(source=tag,cell=r['cell'],seed=r['seed'],model=r['model'],
                           task=r['task'],origin=r['method'],changed=changed,scores=scores))
    assert len(traces)==72
    return traces


def build(files):
    fits=[dict(model=m,menu=s,**v) for (m,s),v in calibrate().items()]
    return dict(fits=fits,screens=screen_rows(),traces=replay_rows(files),replays=files)


def summarize(data):
    for key in sorted({(r['model'],r['group']) for r in data['screens']}):
        a=[r for r in data['screens'] if (r['model'],r['group'])==key]
        print(key,'Grid, fitted, raw, camera fit',list(map(sum,zip(*(r['hits'] for r in a)))),
              'Grid to fit',Counter(tuple(r['hits'][:2]) for r in a))
    print('Fresh schedules',sum(len(r['simulations']) for r in data['replays']))
    for key in ('affine','pixels','selected'):
        print(key,Counter((r['scores']['point'],r['scores'][key]) for r in data['traces']),
              'changed',sum(r['changed'][key] for r in data['traces']))


if __name__=='__main__':
    if len(sys.argv)==3:
        folder=Path(sys.argv[1])
        files=[read(folder/f"{tag}-{r['cell']:02d}.json") for tag,r,_,_ in jobs()]
        d=build(files)
        Path(sys.argv[2]).write_text(json.dumps(d,separators=(',',':'))+'\n')
    else:
        d=read(ROOT/'decoder-transfer-20261220.json')
        assert json.loads(json.dumps(build(d['replays'])))==d
    summarize(d)
