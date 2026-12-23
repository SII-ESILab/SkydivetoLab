"""Cross the recorded rack-transfer skill lists with eight new scene seeds."""
import json
import sys
from pathlib import Path
from collections import Counter
from replay_scenes import SEEDS, catalog, check_original, order
ROOT=Path(__file__).resolve().parents[1]/'dist/research'
FILE=ROOT/'transfer-scenes-20261220.json'


def verify(data):
    groups,cells,refs=catalog()
    src={r['source_sha256'] for r in json.loads((ROOT/'screen-20261220/api-robots.json').read_text())['attempts'] if r['task']=='transfer'}
    assert len(src)==1
    assert data['cells']==cells and data['paths']==[list(p) for p in groups]
    rows={(r['seed'],r['key']):r for r in data['records']}
    assert len(rows)==len(data['records'])==128 and set(rows)==set(order())
    flagged=[]
    failed=[]
    starts={}
    for (seed,key),r in rows.items():
        assert r['source_sha256'] in src and r['step_s']==.002
        stages=r['events']
        assert stages[0]['skill']=='reset'
        state=(r['source'],r['target'],stages[0]['state_sha256'])
        assert starts.setdefault(seed,state)==state
        assert tuple(e['skill'] for e in stages[1:])==groups[key][:len(stages)-1]
        if seed not in SEEDS:check_original(r,refs[seed,key])
        if 'abort' in r:
            assert r['abort']==groups[key][len(stages)-1] and r['reason']=='constraint_stack'
            failed.append((seed,key))
            continue
        final=stages[-1]
        hold=r['after']
        assert final['submitted'] and final['skill']=='submit'
        assert hold['skill']=='hold' and hold['steps']==final['steps']+500
        for e in stages+[hold]:
            assert e['predicate']==(e['body_xy']<15 and 829<e['height']<831)
        if hold['peak_mm']>1000 or hold['resets']:flagged.append((seed,key))
    print('calibration',len(refs),'omitted submissions',sum(c['key'] is None for c in cells))
    print('aborted',failed,'flagged',flagged)
    print('distinct test placements',len(set((tuple(starts[s][0]),tuple(starts[s][1])) for s in SEEDS)))
    for key,path in enumerate(groups):
        done=[rows[s,key] for s in SEEDS if 'after' in rows[s,key]]
        print(key,len(done),'passed',sum(v['events'][-1]['predicate'] for v in done),'after',sum(v['after']['predicate'] for v in done))
    for origin in ['label','point']:
        for mode in ['label','point']:
            results=Counter()
            for cell in cells:
                if (cell['origin'],cell['mode'])!=(origin,mode):continue
                for s in SEEDS:
                    if cell['key'] is None:
                        results['no_submit']+=1
                        continue
                    r=rows[s,cell['key']]
                    if 'abort' in r:
                        results['unknown']+=1
                        continue
                    end=r['events'][-1]['predicate']
                    results['changed']+=end!=cell['original']
                    results['hold_change']+=end!=r['after']['predicate']
                    results['passed' if end else 'failed']+=1
            print(origin,mode,dict(results))


if __name__=='__main__':
    if len(sys.argv)>1:
        paths,cells,_=catalog()
        records=[]
        for s,k in order():
            raw=json.loads((Path(sys.argv[1])/f'{s}-{k:02d}.json').read_text())
            records.append(dict(raw,key=k))
        data=dict(cells=cells,paths=[list(p) for p in paths],records=records)
        verify(data)
        if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(data,separators=(',',':'))+'\n')
    else:
        verify(json.loads(FILE.read_text()))
