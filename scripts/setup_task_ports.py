"""Download pinned Apache-2.0 Panda assets; verify every Git object hash."""
import pathlib,json,hashlib,urllib.request,concurrent.futures,time
root=pathlib.Path(__file__).resolve().parents[1];m=json.loads((root/'adapters/task-ports/panda.lock.json').read_text());dest=root/'.local/menagerie'
def fetch(item):
 p=dest/item['path'];p.parent.mkdir(parents=True,exist_ok=True)
 for attempt in range(3):
  try:
   if p.exists(): data=p.read_bytes()
   else:
    with urllib.request.urlopen(f'https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{m["commit"]}/{item["path"]}',timeout=25) as r:data=r.read()
   if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=item['sha']:raise ValueError('git hash mismatch')
   p.write_bytes(data);return len(data)
  except Exception:
   if attempt==2:raise
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:sizes=list(pool.map(fetch,m['files']))
print('Verified Panda asset download:',len(sizes),'files',sum(sizes),'bytes',flush=True)
