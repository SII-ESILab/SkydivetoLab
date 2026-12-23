import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp,writeFile,readFile,rm} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import net from 'node:net';
import {LabSession} from '../dist/modules/engine-registry.mjs';
async function fixture(task){
 const folder=await mkdtemp(path.join(os.tmpdir(),'sky-browser-'));
 const socket=net.createServer();await new Promise(r=>socket.listen(0,'127.0.0.1',r));const port=socket.address().port;await new Promise(r=>socket.close(r));
 const config={task,seed:902,run_id:'control_'+task,port,output_dir:folder,metadata:{operator:'server-owned-control',trial_kind:'development'}};
 await writeFile(path.join(folder,'config.json'),JSON.stringify(config));
 const child=spawn(process.execPath,['scripts/browser_eval_server.mjs',path.join(folder,'config.json')],{stdio:['ignore','pipe','pipe']});
 await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('server startup timeout')),5000);child.stdout.once('data',()=>{clearTimeout(timer);resolve();});child.once('exit',()=>{clearTimeout(timer);reject(Error('server exited'));});});
 const base=`http://127.0.0.1:${port}`;
 return {folder,config,async post(run,origin=base){return fetch(base+'/api/browser-eval/'+config.run_id,{method:'POST',headers:{Origin:origin,'Content-Type':'application/json'},body:JSON.stringify(run)});},async close(){child.kill();await new Promise(r=>child.once('exit',r));await rm(folder,{recursive:true,force:true});}};
}
const prep=s=>{s.apply({type:'transfer',from:'S1',to:'A1',volume:20});s.apply({type:'transfer',from:'B0',to:'A1',volume:180});s.apply({type:'mix',well:'A1'});return s.apply({type:'measure',well:'A1'}).receipt;};
test('browser receiver independently replays real quantitative and fault-recovery submissions',async()=>{
 for(const task of ['quantify','recovery']){
  const f=await fixture(task);
  try{
   const response=await fetch(`http://127.0.0.1:${f.config.port}/sandbox.html`);assert.equal(response.status,200);assert.match(await response.text(),/Interactive laboratory/);
   const s=new LabSession(task,902);
   if(task==='recovery'){s.apply({type:'close_lid'});s.apply({type:'calibrate'});s.apply({type:'clear_fault'});}
   const reading=prep(s);s.apply({type:'submit',concentration:reading.absorbance/0.02*10});
   const run=s.export({operator:'spoofed',trial_kind:'agent_trial',elapsed_wall_s:12.3});
   assert.equal((await f.post(run)).status,200);
   const record=JSON.parse(await readFile(path.join(f.folder,'record.json'),'utf8'));
   assert.equal(record.verification.success,true);assert.equal(record.metadata.operator,'server-owned-control');assert.equal(record.metadata.trial_kind,'development');
   assert.equal((await f.post(run)).status,400); // Sealed runs cannot be replaced.
  }finally{await f.close();}
 }
});
test('receiver retains failed submissions and rejects tampering, identity changes and cross-origin input',async()=>{
 const f=await fixture('quantify');
 try{
  const s=new LabSession('quantify',902);s.apply({type:'submit',concentration:100});const bad=s.export();
  const altered=structuredClone(bad);altered.result.success=true;assert.equal((await f.post(altered)).status,400);
  assert.equal((await f.post({...bad,seed:903})).status,400);
  assert.equal((await f.post(bad,'http://untrusted.invalid')).status,403);
  assert.equal((await f.post(bad)).status,200);
  const record=JSON.parse(await readFile(path.join(f.folder,'record.json'),'utf8'));assert.equal(record.verification.success,false);
 }finally{await f.close();}
});
test('receiver binds v2 serial submissions to their separate task and version',async()=>{
 const f=await fixture('serial');
 try{
  const s=new LabSession('serial',902);
  for(const [from,to] of [['S1','A1'],['A1','A2'],['A2','A3']]){
   s.apply({type:'transfer',from,to,volume:100});s.apply({type:'transfer',from:'B0',to,volume:100});s.apply({type:'mix',well:to});
  }
  for(const well of ['A1','A2','A3'])s.apply({type:'measure',well});
  s.apply({type:'submit'});const run=s.export();
  assert.equal((await f.post({...run,schema:'skydive-lab/run-v1',version:'0.1.0'})).status,400);
  assert.equal((await f.post(run)).status,200);
  const record=JSON.parse(await readFile(path.join(f.folder,'record.json'),'utf8'));
  assert.equal(record.verification.success,true);assert.equal(record.result.route.passed,true);
  assert.equal(record.trial_revision,'browser-serial-v2');assert.equal(record.schema,'skydive-lab/run-v2');
 }finally{await f.close();}
});
test('receiver binds calibration measurements, fitted coefficients and failure checks by v3 replay',async()=>{
 const f=await fixture('calibration');
 try{
  assert.equal((await fetch(`http://127.0.0.1:${f.config.port}/calibration.html`)).status,200);
  const s=new LabSession('calibration',902);
  for(const well of ['B1','B2','B3','B4','B5'])for(let i=0;i<2;i++)s.apply({type:'measure',well});
  s.apply({type:'fit_curve'});
  s.apply({type:'transfer',from:'S1',to:'A1',volume:20});s.apply({type:'transfer',from:'B0',to:'A1',volume:80});s.apply({type:'mix',well:'A1'});s.apply({type:'measure',well:'A1'});
  const estimate=s.observe().readings.at(-1).inferred_um*5;s.apply({type:'submit',concentration:estimate});
  const run=s.export(),changed=structuredClone(run);changed.result.calibration.slope+=0.001;
  assert.equal((await f.post(changed)).status,400);assert.equal((await f.post(run)).status,200);
  const record=JSON.parse(await readFile(path.join(f.folder,'record.json'),'utf8'));
  assert.equal(record.schema,'skydive-lab/run-v3');assert.equal(record.trial_revision,'browser-calibration-v1');
  assert.equal(record.verification.success,true);assert.equal(record.result.calibration.n,10);
 }finally{await f.close();}
});
test('adaptive serial receiver rejects changed task initialization and binds v4 separately',async()=>{
 const f=await fixture('serial-flex');
 try{
  const s=new LabSession('serial-flex',902);let from='S1',source=s.problem.stock_um;
  for(const {well:to,target_um:target} of s.problem.targets){
   const sample=300*target/source;
   s.apply({type:'transfer',from,to,volume:sample});s.apply({type:'transfer',from:'B0',to,volume:300-sample});
   s.apply({type:'mix',well:to});from=to;source=target;
  }
  for(const well of s.problem.route)s.apply({type:'measure',well});s.apply({type:'submit'});
  const run=s.export(),changed=structuredClone(run);changed.problem.targets[0].target_um++;
  assert.equal((await f.post(changed)).status,400);assert.equal((await f.post(run)).status,200);
  const record=JSON.parse(await readFile(path.join(f.folder,'record.json'),'utf8'));
  assert.equal(record.schema,'skydive-lab/run-v4');assert.equal(record.trial_revision,'browser-serial-flex-v1');
  assert.equal(record.verification.success,true);assert.deepEqual(record.problem,s.problem);
 }finally{await f.close();}
});
