"""Check paired EDS outcomes. Optionally re-extract the public fields from local runs."""
from pathlib import Path
from hashlib import sha256
import json, sys
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'dist/research/eds-point-20261220.json'
PHASE=dict(zip('fe010f 00ddfe 17fe2b fdfe00 0109fe fe8301 fe01b8'.split(),[6,7,8,9,10,11,13]))
def extract(folder):
    rows=[]
    for f in sorted(folder.glob('*.json')):
        r=json.loads(f.read_text())
        assert not r['errors'] and all(e['trusted'] for e in r['events'])
        assert r['screen']==sha256(f.with_name(f.stem+'-start.png').read_bytes()).hexdigest()
        down=r['events'][0]
        assert down['type']=='mousedown' and down['target']=='micrograph-canvas'
        assert down['color']==r['expected']
        clicks=[e['target'] for e in r['events'] if e['type']=='click']
        assert clicks==['BODY','btn-label','close-area','btn-semiquant']
        row={k:r[k] for k in ('block','site','dx','screen','passed','name','size','sha256')}
        row.update(color=down['color'],rgb_xy=down['pixel'],press=[down['x'],down['y']],
                   down=down['target'],clicks=clicks,curve_hash=sha256(r['path'].encode()).hexdigest(),
                   curve=r['path'].startswith('M') and 'undefined' not in r['path'])
        rows.append(row)
    return rows

def audit(rows):
    grid={(r['block'],r['site'],r['dx']):r for r in rows}
    assert len(rows)==len(grid)==len({r['sha256'] for r in rows})==36
    assert len({r['screen'] for r in rows})==1
    for i in range(1,7):
        center=grid[1,i,0]['press']
        for dx in [-1,0,1]:
            r=grid[1,i,dx]
            assert all(grid[2,i,dx][k]==v for k,v in r.items() if k not in ('sha256','block'))
            assert r['press']==[center[0]+dx,center[1]]
            assert r['down']=='micrograph-canvas'
            assert r['clicks']==['BODY','btn-label','close-area','btn-semiquant']
            assert r['passed']==['S1','S2','S3','S4']
            assert r['curve']==bool(dx)
            if dx:
                assert r['name']==str(PHASE[r['color']]) and r['size']==[1652,678]
            else:
                assert r['color'] not in PHASE and r['name']=='undefined' and r['size'] is None
        assert grid[1,i,-1]['curve_hash']!=grid[1,i,1]['curve_hash']
        assert grid[1,i,-1]['name']!=grid[1,i,1]['name']
    print('36/36 full credit. Tables decoded at 24/24 flanks and 0/12 centers.')
    print('Six locations repeated in reverse order. All presses on canvas, all sample clicks on BODY.')

if __name__=='__main__':
    if len(sys.argv)>1:
        data=extract(Path(sys.argv[1]))
        audit(data)
        if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(data,indent=2)+'\n')
    else:audit(json.loads(SOURCE.read_text()))
