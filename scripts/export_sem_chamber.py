"""Extract only the simulated state, button timing, subtask results and file hashes."""
from pathlib import Path
import json,sys,hashlib
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def extract(path):
    d=read(path)
    f=path.parent
    d['study']=f.parent.name
    d['record_sha256']=sha(path)
    if d['study']=='full':
        record=read(f/'submission.json')
        steps=record['upstream']['steps']
        assert steps[-1]['subtask_id']=='S11'
        img=f/'image.bin'
        assert img.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
        save=steps[-1]['state_snapshot']
        d['save']={k:save[k] for k in ('chamber_open','sample_placed','ht_on','last_scan_mode')}
        d['sequence']=[[s['subtask_id'],s['target']['text']] for s in steps]
        d['passed']=record['evaluation']['passed']
        d['success']=record['evaluation']['success']
        d['png_sha256']=sha(img)
        d['png_bytes']=img.stat().st_size
        d['submission_sha256']=sha(f/'submission.json')
    return d
def inventory(folder):
    history=[]
    for p in sorted(folder.glob('*sem-scan*.json')):
        r=read(p)
        if r.get('task_id')!='sem-scan':continue
        steps=r['upstream']['steps']
        history.append(dict(file=p.name,sha256=sha(p),s3='S3' in r['evaluation']['passed'],
           events=[[s['subtask_id'],s['target']['text'],s['state_snapshot']['chamber_open'],s['state_snapshot']['sample_placed']]
                   for s in steps if s['target']['dom_selector'] in ['#btn-chamber','#btn-save']]))
    return history
def collect(d):
    return [extract(p) for study in ('trials','repeat','full') for p in sorted((d/study).glob('*/record.json'))]
if __name__=='__main__':
    print(json.dumps(collect(Path(sys.argv[1])),indent=2))

