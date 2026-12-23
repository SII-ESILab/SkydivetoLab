"""Verify the eight two-point EDS endings, each in two fresh browser sessions."""
from pathlib import Path
from hashlib import sha256
import sys
import json

ROOT=Path(__file__).resolve().parents[1]/'dist/research'
SOURCE=ROOT/'eds-ending-20261220.json'


def check(rows):
    orig=json.loads((ROOT/'screen-20261220/api-paired.json').read_text())
    row=next(r for r in orig['attempts'] if r['cell']==35)
    assert row['task']=='eds-area-maps' and row['passed']==['S3','S5','S6']
    xy=[(t['params']['x'],t['params']['y']) for t in row['turns'][36:38]]
    assert xy==[(815,381),(143,316)]
    assert len(rows)==len({r['sha256'] for r in rows})==16
    assert len({r['before'] for r in rows})==1
    assert {r['block'] for r in rows}=={'1','2'}
    for block in ['1','2']:
        group={r['code']:r for r in rows if r['block']==block}
        for code in ['GG','GP','PG','PP']:
            for extra in [0,1]:
                r=group[code+str(extra)]
                base=r['start']
                assert base['enabled']==[True,False] and base['s6']
                assert [e[1] for e in base['clicks'] if e[0]=='click']==['buttons-div','btn-maps']
                assert r['steps'][:2]==group[code+'0']['steps']
                end=r['steps'][-1]
                assert all(e[4] for e in end['clicks'])
                presses=[e[1:4] for e in end['clicks'][len(base['clicks']):] if e[0]=='pointerup']
                assert len(presses)==2+extra
                for (target,x,y),u,(a,b) in zip(presses,code,xy):
                    x0,y0=(round(1279*a/1000),round(899*b/1000)) if u=='G' else (a,b)
                    assert (int(x)+33,int(y)+129)==(x0,y0)
                expected=['modal-area','modal-area','modal-area'] if code[0]=='G' else [
                    'close-area','btn-elements' if code=='PG' else 'btn-composite','btn-composite']
                assert [e[0] for e in presses]==expected[:2+extra]
                success=code=='PG' and extra==1
                assert r['passed']==row['passed']+(['A1'] if success else [])
                assert end['title']==('Composite' if success else 'BSE Image')
                assert r['decoded']==([1024,739] if success else None)
                assert end['s6']
    print('16 matched endings, one start image, two decoded composites')


if __name__=='__main__':
    if len(sys.argv)==1:
        check(json.loads(SOURCE.read_text()))
    else:
        rows=[]
        for f in sorted(Path(sys.argv[1]).glob('*.json')):
            r=json.loads(f.read_text())
            for suffix in ['before','end']:
                assert sha256(f.with_name(f.stem+'-'+suffix+'.png').read_bytes()).hexdigest()==r[suffix]
            rows.append(r)
        check(rows)
        if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(rows,separators=(',',':'))+'\n')
