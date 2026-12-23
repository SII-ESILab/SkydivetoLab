"""Recompute the December six-model tables without a model, network or simulator."""
from collections import Counter
import json
from pathlib import Path
import sys

def verify(folder):
    def read(name):
        return json.loads((folder / (name + '.json')).read_text())
    summary = read('study-summary')
    base, sop, instrument = [read('api-' + n)['attempts'] for n in ['robots','procedure','paired']]
    assert [len(x) for x in [base,sop,instrument]] == [48,24,48]
    def scored(rows):
        return [r for r in rows if r['status'] in ('submitted','unsubmitted')]
    def ratio(rows):
        valid = scored(rows)
        return f"{sum(r['success'] for r in valid)}/{len(valid)}" if valid else '--'
    for data,counts in [(base,'robot_summary'),(sop,'procedure_summary'),(instrument,'instrument_summary')]:
        for r in data:
            assert (r.get('success') is None) == (r['status'] in ('preflight','infrastructure_error'))
            assert not r.get('success') or r['status']=='submitted'
            assert (r['status']=='preflight') == (r['requests']==0)
            assert len(r['turns']) <= r['requests']
            for t in r['turns']:
                assert t['returned']==r['model'] and len(t['frame_sha256'])==64
        u=summary[counts]
        assert Counter(x['status'] for x in data)==u['status']
        assert ratio(data)==u['completed']
        assert sum(r['requests'] for r in data)==u['requests']
        assert sum(t['tokens'] for r in data for t in r['turns'])==u['tokens']
        print(counts,ratio(data),'requests',u['requests'],'reported tokens',u['tokens'])
    for r in base+sop:
        assert r['success']==bool(r['status']=='submitted' and r['executed'][-1]['passed'])
        if 'baseline' in r:
            assert all(r[k]==base[r['baseline']][k] for k in ('model','method','seed','task','layout'))
        for t in r['turns']:
            if not t['label']:continue
            x=round(t['x']*1023/1000)
            y=round(t['y']*639/1000)
            chosen=next((l for l,(_, (u,v,w,h)) in r['layout'].items() if u<=x<=w and v<=y<=h),None)
            assert chosen==t['hit']
            k=t['label'] if r['method']=='label' else chosen
            assert t['skill']==(r['layout'][k][0] if k else None)
    for row in summary['models']:
        def subset(data):
            return [r for r in data if r['model']==row['id']]
        for key,group in [('robot',base),('guided',sop)]:
            rows=subset(group)
            for task,col in [('transfer','tube'),('unscrew','cap')]:
                assert row[key][col]==[ratio([r for r in rows if r['task']==task and r['method']==m]) for m in ('point','label')]
            turns=[t for r in rows for t in r['turns'] if t['label']]
            assert len(turns)==row[key]['valid']
            assert sum(t['hit']==t['label'] for t in turns)==row[key]['match']
        cells={}
        for r in subset(instrument):
            if r['status']=='submitted':
                assert r['success']==set(r['required']).issubset(r['passed'])
                val=f"{len(r['passed'])}/{len(r['required'])}"
            else:val={'preflight':'P','unsubmitted':'N','infrastructure_error':'U'}[r['status']]
            cells[(r['task'],r['notes'])]=val
        assert len(cells)==8
        assert row['instrument']['checks']==[cells[(task,n)] for task in ['eds-point','eds-area-maps','sem-scan','xrd-scan'] for n in [False,True]]
    wrong=[(r['model'],ord(t['hit'])-ord(t['label'])) for r in base for t in r['turns']
           if t['label'] and t['hit'] and t['label']!=t['hit']]
    assert (len(wrong),sum(d<0 for _,d in wrong),len(set(m for m,_ in wrong)))==(67,64,3)
    path=folder.parent/'eds-checks-20261220.json'
    if path.exists():
        audit=json.loads(path.read_text())
        expected={r['cell']:r for r in instrument if r['status']=='submitted' and r['task'].startswith('eds-')}
        assert len(expected)==len(audit['attempts'])==6
        assert set(expected)=={a['cell'] for a in audit['attempts']}
        for a in audit['attempts']:
            r=expected[a['cell']]
            assert a['record_sha256']==r['hashes']['record.json']
            assert a['passed']==r['passed'] and a['task']==r['task']
            if a['task']=='eds-area-maps':
                assert 'S6' in a['passed'] and 'A1' not in a['passed']
                assert not set(a['click_targets']) & {'btn-elements','btn-composite','Si','mini-si'}
            else:
                assert 'btn-semiquant' not in a['click_targets']
        tests={a['case']:a for a in audit['controls']}
        assert len(tests)==6 and all(len(set(a['record_hashes']))==2 for a in tests.values())
        for k in ('area-gap','area-label-covered'):
            steps=tests[k]['steps']
            pos=next(i for i,t in enumerate(steps) if t['s6'])
            assert pos>0 and steps[pos]['target']==('buttons-div' if k=='area-gap' else 'modal-area')
        assert tests['area-covered']['passed']==['S3','S5']
        assert tests['area-finish']['passed']==['S3','S5','S6','A1']
        for k in ('point-covered','point-covered-finish'):
            last=tests[k]['steps'][-1]
            assert last['table']==last['s4']==k.endswith('finish')
        print('EDS audit verified against six submissions and six paired control summaries.')
    controls=read('release-controls')['records']
    for key in ['lower_tube','release_tube','withdraw']:
        print(key, sum(x[key]['check'] for x in controls),'passes,',
              sum(sum('pad' in part for part in x[key]['cap_contacts'])==2 for x in controls),'with both pads touching')
    print('All model rows and dispatch checks agree.')

if __name__=='__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'dist/research/screen-20261220')

