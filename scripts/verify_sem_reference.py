from pathlib import Path
import json,sys
from statistics import mean
DIR=Path(__file__).resolve().parent
def extract(base):
    rows=[]
    for i,k in enumerate([2,1,1,2],1):
        d=base/'runs'/f'{i}-{k}'
        a=json.loads((d/'record.json').read_text())
        b=json.loads((d/'submission.json').read_text())
        assert a['block']==i and a['arm']==k and a['scan']==a['save']
        assert a['save']['idx']==1 and a['save']['placed'] and not a['save']['open'] and a['save']['on']
        assert a['save']['contrast']==175
        assert b['upstream']['steps'][-1]['subtask_id']=='S11'
        rows.append(dict(session=i,coarse=a['save']['coarse'],browser=a['browser'],**a['filters']))
    return rows

def check(rows):
    assert len(rows)==4
    for i,r in enumerate(rows,1):
        assert r['session']==i and r['coarse']==[27,175,175,27][i-1]
        official=r['official']
        assert official['filter_baked'] and official['capture_mode']=='display_region'
        assert (official['compare_width'],official['compare_height'])==(745,529)
        assert [round(b,2) for b in r['radii']]==[2.57,5.71,0]
        index=int(r['coarse']==175)
        assert r['params']==dict(contrast=1.45,brightness=.2,blurPx=r['radii'][index])
        assert len(r['cells'])==2 and all(len(a)==3 for a in r['cells'])
        for name,v in r['cells'][index][index].items():
            assert official[name]==v
        for row in r['cells']:
            for q in row:
                score=100*(.45*(q['ssim_approx']+1)/2+.35*min(q['psnr']/40,1)+.20*min(q['sharpness_ratio'],1))
                assert abs(q['score']-score)<.067
    for j,col in enumerate(['fixed 2.57','fixed 5.71','fixed zero','both change']):
        delta=[]
        for r in rows:
            a,b=r['cells']
            delta.append(round(a[j if j<3 else 0]['score']-b[j if j<3 else 1]['score'],3))
        print(col,delta,round(mean(delta),3))
    for i in range(2):
        print('current',i,[round(mean(r['cells'][i][j]['score'] for r in rows),3) for j in range(3)])

if __name__=='__main__':
    if len(sys.argv)>1:
        base=Path(sys.argv[1])
        data=extract(base)
        check(data)
        (base/'reference.json').write_text(json.dumps(data,indent=2)+'\n')
    else:
        check(json.loads((DIR.parent/'dist/research/sem-reference-20261220.json').read_text()))
