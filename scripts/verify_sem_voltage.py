"""Recompute the SEM scores and grayscale statistics from the published extracts."""
from collections import Counter
from pathlib import Path
from statistics import mean
from math import isclose
import sys,json

def verify(data):
    runs=data['runs']
    grid={(r['block'],r['index']):r for r in runs}
    assert len(grid)==len(runs)==16
    assert len(set(r['record'] for r in runs))==16
    order=[[1,2,4,3],[2,3,1,4],[3,4,2,1],[4,1,3,2]]
    indices=range(1,5)
    for (block,k),r in grid.items():
        assert order[block-1][r['position']-1]==k
        assert r['settings']==dict(idx=k,labels=['0Kv','10Kv','15Kv','20Kv','30Kv'],open=False,placed=True,on=True)
        assert r['kv']==[0,10,15,20,30][k] and r['internal']==[0,.1,.3,1.5,1.9][k]
        assert r['times']==sorted(r['times']) and len(r['actions'])==len(r['times'])
        for check,label in [(3,'CLOSE'),(5,'WOOD'),(7,f'value: {k}'),(8,'value: 175'),(9,'value: 175'),(10,'SLOW SCAN 1'),(11,'SAVE IMAGE')]:
            assert [f'S{check}',label] in r['actions']
        assert r['size']==[1024,726]
        h=r['gray_counts']
        assert len(h)==256 and min(h)>=0 and sum(h)==1024*726
        assert (h[0],h[255])==(r['black'],r['white'])
        assert isclose(sum(i*n for i,n in enumerate(h))/sum(h),r['mean'])
    print('S7',sum('S7' in r['passed'] for r in runs),'full',sum(len(r['passed'])==11 for r in runs))
    for k in indices:
        sample=[grid[b,k] for b in indices]
        v=[r['mean'] for r in sample]
        delta=[grid[b,k]['mean']-grid[b,1]['mean'] for b in indices]
        print(sample[0]['kv'],'mean min max',mean(v),min(v),max(v),'vs 10',mean(delta),'positive',sum(x>0 for x in delta))
        for field in ('black','white'):
            print(field,mean(r[field] for r in sample)/(1024*726))
    # Pairwise RGB sums require the original arrays. Check coverage and reported pixel distances.
    dist={}
    for row in data['pairs']:
        a,b=tuple(row['a']),tuple(row['b'])
        assert a<b and ((a[0]==b[0]) != (a[1]==b[1]))
        val=row['absolute_rgb']
        assert 0<=val<=255*1024*726*3
        assert (val==0)==(grid[a]['rgb']==grid[b]['rgb'])
        dist[a,b]=val/(1024*726*3)
    assert len(dist)==len(data['pairs'])==48
    print('different RGB',len({r['rgb'] for r in runs}))
    for k in indices:
        for j in range(k,5):
            ds=[v for (a,b),v in dist.items() if a[1]==k and b[1]==j]
            assert len(ds)==(6 if k==j else 4)
            print(k,j,'mean absolute channel difference',mean(ds),min(ds),max(ds))

if __name__=='__main__':
    file=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'dist/research/sem-voltage-20261220.json'
    verify(json.loads(file.read_text()))
