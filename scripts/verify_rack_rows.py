"""Within-seed source, target and diagonal rack comparisons."""
from pathlib import Path
from collections import Counter
import sys,json

root=Path(__file__).resolve().parents[1]/'dist/research'
seeds=range(1801,1809)
xs=[282,318]
pairs=[(282,282),(318,318),(282,318),(318,282)]
times=[0,150]

def passed(r):
    return r['events'][-2]['predicate']

def audit(old,new):
    cells=[0,4]
    grid,arms,grips={},{},{}
    for source,rows in enumerate([old,new]):
        for r in rows:
            s,c,d=r['seed'],r['cell'],r['delay']
            x,y=r['source']
            u,v=r['target']
            assert s in seeds and c in cells and d in times
            assert x in xs and u in xs and -y==v==[164,200][c//4]
            assert (pairs[(s-1801)%4]==(x,u)) == (source==0)
            assert r['source_sha256']==old[0]['source_sha256']
            assert arms.setdefault(s,r['arm_sha256'])==r['arm_sha256']
            e=r['events']
            assert 'abort' not in r and not any(r['warnings']) and all(not a['resets'] and not a['error'] for a in e)
            assert [a['skill'] for a in e]==[a['skill'] for a in old[0]['events']]
            assert e[3]['steps']-e[2]['steps']==d
            assert e[-1]['steps']-e[-2]['steps']==500 and e[-2]['submitted']
            assert grips.setdefault((s,c,x),e[2]['qpos_sha256'])==e[2]['qpos_sha256']
            for a in e[-2:]:
                assert a['predicate']==(a['body_xy']<15 and 829<a['height']<831)
            grid[s,c,d,x,u]=r
    assert len(grid)==len(old)+len(new)
    for (s,c,d,x,u),r in grid.items():
        if d and (s,c,0,x,u) in grid:
            assert r['events'][:3]==grid[s,c,0,x,u]['events'][:3]
    print('previous',len(old),'additional',len(new),'unique arm starts',len(set(arms.values())),'grips',len(set(grips.values())))
    assert (len(old),len(new),len(set(arms.values())),len(set(grips.values())))==(32,96,8,32)
    print('hold changes',sum(passed(r)!=r['events'][-1]['predicate'] for r in grid.values()))
    for c in cells:
        def value(s,d,x,u):
            return passed(grid[s,c,d,x,u])
        print('cell',c,'direct vs delayed',Counter((value(s,0,x,u),value(s,150,x,u)) for s in seeds for x,u in pairs))
        for d in times:
            print('delay',d)
            print('seed-wise (282 282, 318 318, 282 318, 318 282)')
            for s in seeds:
                print(s,''.join(str(int(value(s,d,x,u))) for x,u in pairs))
            print('passes by row pair',[sum(value(s,d,x,u) for s in seeds) for x,u in pairs])
            print('changed within seed',sum(len({value(s,d,x,u) for x,u in pairs})>1 for s in seeds))
            print('changed across seeds',sum(len({value(s,d,x,u) for s in seeds})>1 for x,u in pairs))
            print('source',Counter((value(s,d,282,u),value(s,d,318,u)) for s in seeds for u in xs))
            print('target',Counter((value(s,d,x,282),value(s,d,x,318)) for s in seeds for x in xs))
            print('diagonal',Counter((value(s,d,282,282),value(s,d,318,318)) for s in seeds))


def replication(rows,ref):
    grid,arms,grips={},{},{}
    fresh=range(1901,1909)
    for r in rows:
        s,d=r['seed'],r['delay']
        x,y=r['source']
        u,v=r['target']
        assert (x,u) in pairs[2:] and (y,v)==(-200,200) and r['cell']==4
        assert s in fresh and d in times and r['source_sha256']==ref['source_sha256']
        assert arms.setdefault(s,r['arm_sha256'])==r['arm_sha256']
        e=r['events']
        assert 'abort' not in r and not any(r['warnings']) and all(not a['resets'] and not a['error'] for a in e)
        assert [a['skill'] for a in e]==[a['skill'] for a in ref['events']]
        assert e[3]['steps']-e[2]['steps']==d and 0<=r['contact']<=d
        assert e[-1]['steps']-e[-2]['steps']==500 and e[-2]['submitted']
        assert grips.setdefault((s,x),e[2]['qpos_sha256'])==e[2]['qpos_sha256']
        for a in e[-2:]:
            assert a['predicate']==(a['body_xy']<15 and 829<a['height']<831)
        grid[s,x,d]=r
    assert len(rows)==len(grid)==32 and len(set(arms.values()))==8 and len(set(grips.values()))==16
    for x in xs:
        assert all(grid[s,x,0]['events'][:3]==grid[s,x,150]['events'][:3] for s in fresh)
        print('source x',x,'gap correct',sum((grid[s,x,150]['events'][3]['separation']<6.7604365)==passed(grid[s,x,150]) for s in fresh))
    for d in times:
        print('replication',d,Counter((passed(grid[s,282,d]),passed(grid[s,318,d])) for s in fresh))
        for s in fresh:
            print(s,[(x,passed(grid[s,x,d]),grid[s,x,d]['events'][3]['separation']) for x in xs])
    print('hold changes',sum(passed(r)!=r['events'][-1]['predicate'] for r in rows))

if __name__=='__main__':
    file=root/'rack-rows-20261220.json'
    old=[r for r in json.loads((root/'interior-20261220.json').read_text())['runs'] if r['cell'] in (0,4)]
    if len(sys.argv)>1:
        records=[json.loads(f.read_text()) for p in sys.argv[1:] if p!='--export' for f in sorted((Path(p)/'runs').glob('*.json'))]
    else:
        records=json.loads(file.read_text())['runs']
    assert len(records)==128
    audit(old,[r for r in records if r['seed']<1901])
    replication([r for r in records if r['seed']>=1901],old[0])
    comparison=[dict(seed=r['seed'],cell=r['cell'],delay=r['delay'],x=r['source'][0],passed=passed(r))
                for r in old+records if r['source'][0]!=r['target'][0]]
    assert len(comparison)==96
    if len(sys.argv)==1:
        assert comparison==json.loads(file.read_text())['comparison']
    if '--export' in sys.argv:
        file.write_text(json.dumps(dict(runs=records,comparison=comparison),separators=(',',':'))+chr(10))
