"""Download pinned LabUtopia source and assets for two native Isaac Sim tasks.

This does not install Isaac Sim. Assets retain upstream terms. Source/asset
objects are checked against Git hashes and, for LFS, their SHA-256 and size.
"""
import argparse,concurrent.futures,hashlib,json,pathlib,re,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--manifest',type=pathlib.Path,default=ROOT/'adapters/labutopia/native.lock.json');p.add_argument('--dest',type=pathlib.Path,default=ROOT/'.local/labutopia/native');a=p.parse_args();manifest=json.loads(a.manifest.read_text());a.dest.mkdir(parents=True,exist_ok=True)
def fetch(item):
 name=item['path'];rel=pathlib.PurePosixPath(name)
 if rel.is_absolute() or '..' in rel.parts:raise ValueError('Invalid manifest path')
 out=a.dest/name;out.parent.mkdir(parents=True,exist_ok=True);commit=manifest['commit']
 with urllib.request.urlopen(f'https://raw.githubusercontent.com/Rui-li023/LabUtopia/{commit}/{name}',timeout=40) as r:raw=r.read()
 git_hash=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 if git_hash!=item['sha']:raise ValueError('Git hash mismatch: '+name)
 if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
  text=raw.decode();oid=re.search(r'oid sha256:([a-f0-9]{64})',text).group(1);size=int(re.search(r'size (\d+)',text).group(1))
  if out.exists() and out.stat().st_size==size and hashlib.sha256(out.read_bytes()).hexdigest()==oid:return name
  temporary=out.with_name(out.name+'.partial');h=hashlib.sha256();count=0
  with urllib.request.urlopen(f'https://media.githubusercontent.com/media/Rui-li023/LabUtopia/{commit}/{name}',timeout=90) as r,temporary.open('wb') as f:
   while chunk:=r.read(1024*1024):f.write(chunk);h.update(chunk);count+=len(chunk)
  if count!=size or h.hexdigest()!=oid:raise ValueError('LFS hash mismatch: '+name)
  temporary.replace(out)
 else:out.write_bytes(raw)
 return name
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for index,name in enumerate(pool.map(fetch,manifest['files']),1):print(f'{index}/{len(manifest["files"])} {name}',flush=True)
(a.dest/'.skydive-source.json').write_text(json.dumps({'commit':manifest['commit'],'files':len(manifest['files'])},indent=2));print('LabUtopia source/assets ready:',a.dest)
