"""Compare the EDS Area checker against button clicks and paired text controls."""
from pathlib import Path
import hashlib
import json
from itertools import product

BASE = Path(__file__).resolve().parents[1]
DATA = BASE/'dist/research'


def read(key):
    return json.loads((DATA/f'eds-{key}-20261220.json').read_bytes())


def submissions(upstream):
    attempts = json.loads((DATA/'screen-20261220/api-paired.json').read_bytes())['attempts']
    main = {a['cell']:a for a in attempts if a['task']=='eds-area-maps' and a['status']=='submitted'}
    for r in read('checks')['attempts']:
        if r['task']=='eds-area-maps':
            a = main.pop(r['cell'])
            assert a['hashes']['record.json']==r['record_sha256'] and a['passed']==r['passed']
            yield 'main', r['cell'], r['record_sha256'], r['passed'], r['click_targets']
    assert not main
    for study, data in [('area',read('area')),*read('followup').items(),
                        ('control',read('control')),('index',read('index'))]:
        assert data['upstream']==upstream
        for r in data['runs']:
            if r['submitted']:
                clicks = r['clicks'] if study=='area' else [c for t in r['turns'] for c in t['clicked']]
                yield study, r['cell'], r['record'], r['passed'], clicks


def audit(data):
    samples = {s['record']:s for s in data['samples']}
    assert len(samples)==len(data['samples'])==33
    rows = []
    for study, cell, digest, passed, clicks in submissions(data['upstream']):
        r = samples.pop(digest)
        assert (study,cell)==(r['study'],r['cell']) and len(digest)==64
        assert not {'Si','mini-si'}.intersection(clicks)
        assert ('S3' in passed)==('btn-label' in clicks)
        assert ('S5' in passed)==('btn-maps' in clicks)
        assert ('A1' in passed)==('btn-composite' in clicks and r['title'] and r['image'])
        assert len(set(passed))==len(passed) and set(passed)<={'S3','S5','S6','A1'}
        # Change only the S6 criterion for this sensitivity calculation.
        observed = 'btn-elements' in clicks
        alt = len(passed)-int('S6' in passed)+int(observed)
        assert (alt==4)==(len(passed)==4)
        rows.append([study,int('S6' in passed),int(observed),int(r['s7']),int('A1' in passed),
                     len(passed),alt,int(alt==4)])
    assert not samples
    print('Study        N  S6  Elements  S7  A1  checks  alternate  complete')
    for group in ('main','area','history','pace','control','index','all'):
        sub = [r[1:] for r in rows if r[0]==group or group=='all']
        values = [len(sub)]+list(map(sum,zip(*sub)))
        print(f'{group:10}',*values)
    assert values==[33,13,5,0,4,49,41,4]


def controls(data):
    script = BASE/'scripts/eds_text_controls.cjs'
    assert hashlib.sha256(script.read_bytes()).hexdigest()==data['script']
    rows = data['controls']
    assert len(rows)==len({r['record'] for r in rows})==12
    for i,(block,site) in enumerate(product([1,2],['gap','label','composite'])):
        pair = rows[2*i:2*i+2]
        assert [r['split'] for r in pair]==[block==2,block==1]
        a,b = sorted(pair,key=lambda r:r['split'])
        assert all(a[k]==b[k] for k in ('screen','x','y','text','pre'))
        for r in pair:
            assert r['site']==site and r['block']==block
            assert r['event']==dict(trusted=True,si=not r['split'],
                id={'gap':'buttons-div','label':'modal-area','composite':'btn-composite'}[site])
            on = site=='composite'
            assert r['pre']==dict(elements='on' if on else 'off',compositeEnabled=on,s6=on,s7=False)
            assert r['post']==dict(elements=r['pre']['elements'],compositeEnabled=False,
                                   s6=on or not r['split'],s7=on and r['split'])
            expected = ['S3','S5','S6','A1'] if on else ['S3']*(site=='label')+['S6']*(not r['split'])
            assert r['passed']==expected
        print(block,site,a['screen'][:12],a['passed'],b['passed'],'S7',a['post']['s7'],b['post']['s7'])


if __name__=='__main__':
    d = read('credit')
    audit(d)
    controls(d)
