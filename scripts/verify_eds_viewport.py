"""Check the three EDS frame geometries, totals, and paired browser observations."""
import json, math, sys
from pathlib import Path
from verify_eds_point import PHASE,ROOT
SOURCE=ROOT/'dist/research/eds-viewport-20261220.json'


def check(study,raw=None):
    views=study['views']
    assert set(views)=={'1024','1280','1440'}
    for w,view in views.items():
        box,s=view['box'],view['summary']
        def span(a,b):
            return math.floor(box[a]+box[b]-4)-math.ceil(box[a]+4)+1
        nx,ny=span('x','width'),span('y','height')
        assert nx*ny==s['total']
        assert 0<=(nx-2)*(ny-2)-s['valid']<=s['missing']
        assert max(s['one_missing'],s['one_change'])<=s['either']<=s['one_missing']+s['one_change']
        assert s['steps_lost']+s['steps_change']<=4*s['either']
        print(w,s['missing'],'/',s['total'],'unmapped,',s['either'],'/',s['valid'],'neighbors can change result')
    rows=study['probes']
    assert len(rows)==len({r['sha256'] for r in rows})==18
    assert len({(r['width'],r['x'],r['y']) for r in rows})==15
    by={(r['width'],r['arm'],r['kind']):r for r in rows}
    assert len(by)==18
    for i,r in enumerate(rows,1):
        v=views[str(r['width'])]
        assert r['passed']==['S1','S2','S3','S4']
        assert str(PHASE.get(r['color'],'undefined'))==r['table']
        assert (r['table']=='undefined')==(r['decoded'] is None)
        # The event log stores pageX/Y inside the frame, including scroll.
        client=[r[k]-round(v['frame'][k]) for k in 'xy']
        scroll={1024:49,1280:23,1440:0}[r['width']]
        assert [client[0],client[1]+scroll]==r['press']
        expected=[math.floor(scale/v[size]*math.floor(loc-v['rect'][axis]))
                  for scale,size,axis,loc in zip((1816,1270),'wh','xy',client)]
        assert expected==r['pixel']
        if raw:
            sample=json.loads((raw/f'viewport-{i}-1.json').read_text())
            down=sample['events'][0]
            assert not sample['errors'] and down['type']=='mousedown'
            assert [down['x'],down['y']]==r['press']
            assert down['trusted'] and down['target']=='micrograph-canvas'
            assert down['color']==r['color'] and down['pixel']==r['pixel']
            assert sample['passed']==r['passed'] and sample['size']==r['decoded']
            assert sample['name']==r['table'] and sample['path'].startswith('M')==bool(r['decoded'])
    for w in map(int,views):
        group=[r for r in rows if r['width']==w]
        assert len(group)==6 and len({r['screen'] for r in group})==1
        for k in ('change','near'):
            a,b=by[w,'sites',k],by[w,'neighbors',k]
            assert sum(abs(x-y) for x,y in zip(a['press'],b['press']))==1
            assert a['table']!=b['table'] and a['curve']!=b['curve']
            assert a['decoded'] and bool(b['decoded'])==(k=='change')
        assert by[w,'sites','stable']['decoded'] and not by[w,'sites','missing']['decoded']
    print('18 full scores at 15 distinct locations, six one-pixel comparisons')

if __name__=='__main__':
    study=json.loads(SOURCE.read_text())
    if len(sys.argv)>1:
        assert json.loads(Path(sys.argv[1]).read_text())==study['views']
    check(study,Path(sys.argv[2]) if len(sys.argv)>2 else None)
