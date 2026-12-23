import { readFile, readdir, access } from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {summarizeRun} from '../dist/modules/metrics.mjs';
const root = path.resolve('dist');
const failures = [];
const entries = await readdir(root);
const landing=await readFile(path.join(root,'index.html'),'utf8');
const ids=[...landing.matchAll(/\sid="([^"]+)"/g)].map(x=>x[1]);
if(new Set(ids).size!==ids.length)failures.push('Landing page contains duplicate element IDs');
for(const [,anchor] of landing.matchAll(/href="#([^"]+)"/g))if(!ids.includes(anchor))failures.push(`Missing landing anchor: ${anchor}`);
const previews=JSON.parse(await readFile(path.join(root,'media/previews.json'),'utf8'));
for(const preview of Object.values(previews)){
  for(const file of [preview.preview,preview.poster,preview.source_record])try{await access(path.join(root,file));}catch{failures.push(`Missing preview asset: ${file}`);}
  const record=await readFile(path.join(root,preview.source_record));
  if(createHash('sha256').update(record).digest('hex')!==preview.source_record_sha256)failures.push(`Preview references a changed run: ${preview.id}`);
  if(!(preview.duration_s>=10&&preview.duration_s<=20&&preview.reproduced_success))failures.push(`Invalid preview: ${preview.id}`);
}
for (const file of entries.filter(f=>f.endsWith('.html'))) {
  const html=await readFile(path.join(root,file),'utf8');
  for(const [,href] of html.matchAll(/(?:href|src)="([^"#]+)"/g)) {
    if(/^(?:https?:|data:|mailto:)/.test(href))continue;
    const target=path.resolve(root,href.split(/[?#]/)[0]);
    if(!target.startsWith(root+path.sep)) {failures.push(`${file}: invalid local path ${href}`);continue;}
    try {await access(target);}catch {failures.push(`${file}: missing ${href}`);}
  }
}
const catalog=JSON.parse(await readFile(path.join(root,'catalog.json'),'utf8'));
for(const p of catalog.projects) {
  if(!['native','ported','planned','watch'].includes(p.status))failures.push(`${p.id}: invalid status`);
  if(p.demo)try{await access(path.resolve(root,p.demo.split(/[?#]/)[0]));}catch{failures.push(`${p.id}: missing demo`);}
}
const manifest=JSON.parse(await readFile(path.join(root,'records/index.json'),'utf8'));
const runIds=new Set();
for(const url of manifest.records){
  try{
    if(!/^\.\/records\/[\w.-]+\.json$/.test(url))throw new Error('invalid record path');
    const record=JSON.parse(await readFile(path.join(root,url),'utf8'));
    const summary=summarizeRun(record);
    if(runIds.has(summary.run_id))throw new Error('duplicate run identifier');
    runIds.add(summary.run_id);
    if(await readFile(`evidence/${path.basename(url)}`,'utf8')!==await readFile(path.join(root,url),'utf8'))throw new Error('stale evidence copy');
  }catch(error){failures.push(`${url}: ${error.message}`);}
}
for (const name of ['autobio-reference-seed17.json','development-quantify-seed17.json']) {
  if(await readFile(`evidence/${name}`,'utf8')!==await readFile(path.join(root,'records',name),'utf8'))failures.push(`stale public record: ${name}`);
}
if(failures.length){console.error(failures.join('\n'));process.exitCode=1;}
else console.log(`Site assets, ${catalog.projects.length} project entries and ${runIds.size} indexed records verified.`);
