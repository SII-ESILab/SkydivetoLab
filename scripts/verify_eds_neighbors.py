"""Audit neighboring integer codes and two matched EDS browser examples."""
from hashlib import sha256
from pathlib import Path
import json, sys
from verify_eds_point import PHASE, extract
from verify_eds_grid import data, read

output = data/'eds-neighbors-20261220.json'


def audit(d):
    source = {r['width']:r for r in read(data/'eds-grid-20261220.json')['counts'] if r['scale']==1000}
    views = read(data/'eds-viewport-20261220.json')['views']
    assert sorted(r['width'] for r in d['census'])==sorted(source)
    for row in d['census']:
        w = row['width']
        assert row['loss']==source[w]['loss'] and row['height']==source[w]['height']
        names = ('left','right','leftFirst','rightFirst','agree')
        counts = {k:dict(correct=0,wrong=0,blank=0) for k in names}
        assert sum(g[-1] for g in row['hist'])==row['loss']
        for original, left, right, n in row['hist']:
            assert 1<=original<=7 and 0<=left<=7 and 0<=right<=7 and n>0
            predicted = (left,right,left or right,right or left,left if left==right else 0)
            for name, value in zip(names,predicted):
                counts[name]['correct' if value==original else 'wrong' if value else 'blank']+=n
        assert counts==row['results']
        print(w, row['loss'], 'right first', counts['rightFirst'], 'agree', counts['agree'])

    points = d['points']
    rows = {(r['block'],r['site']):r for r in d['controls']}
    assert len(points)==8 and len(rows)==len(d['controls'])==16
    assert len({r['screen'] for r in rows.values()})==1
    assert len({r['sha256'] for r in rows.values()})==16
    frame = views['1280']['frame']
    for i,p in enumerate(points,1):
        a,b=rows[1,i],rows[2,i]
        assert all(b[k]==v for k,v in a.items() if k not in ('sha256','block'))
        assert (p['width'],p['height'],a['dx'])==(1280,900,0)
        assert a['press']==[p['x']-round(frame['x']), p['y']-round(frame['y'])+23]
        assert a['passed']==['S1','S2','S3','S4'] and a['down']=='micrograph-canvas'
        assert a['clicks']==['BODY','btn-label','close-area','btn-semiquant']
        assert a['color']==p['colors'][1]
        table=PHASE.get(a['color'])
        assert a['name']==(str(table) if table else 'undefined')
        assert a['size']==([1652,678] if table else None) and a['curve']==bool(table)
    for start,kind in [(0,'wrong'),(4,'correct')]:
        p=points[start]
        code=[round(p['x']*1000/1279),round(p['y']*1000/899)]
        for j,(arm,delta) in enumerate([('target',None),('grid',0),('left',-1),('right',1)]):
            pt=points[start+j]
            assert (pt['kind'],pt['arm'],pt['code'])==(kind,arm,code)
            if delta is not None:
                assert (pt['x'],pt['y'])==(round((code[0]+delta)*1279/1000),round(code[1]*899/1000))
        target,grid,left,right=[rows[1,start+i] for i in range(1,5)]
        assert target['curve'] and not grid['curve'] and left['curve']
        for k in ['name','curve_hash','labels_sha256']:
            assert left[k]==right[k] and (left[k]==target[k])==(kind=='correct')
        print(kind,code,'target/grid/left/right',*[a['name'] for a in (target,grid,left,right)])


if __name__=='__main__':
    if sys.argv[1:2]==['--extract']:
        root=Path(sys.argv[2])
        d=dict(census=read(root/'neighbors.json'),points=read(root/'points.json'),controls=extract(root/'runs'))
        for row in d['controls']:
            raw=read(root/'runs'/f"{row['block']}-{row['site']}-1.json")
            assert raw['box']==raw['visibleBox'] and raw['label']
            row['labels_sha256']=sha256(raw['label'].encode()).hexdigest()
        audit(d)
        output.write_text(json.dumps(d,indent=1)+'\n')
    else:
        audit(read(output))

