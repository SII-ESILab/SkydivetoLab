// Scripted development controls. No model, browser policy, or agent score.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const seed=401,cases=[];
const transfer=(s,from,to,volume)=>s.apply({type:'transfer',from,to,volume});
const mix=(s,well)=>s.apply({type:'mix',well});
const measure=(s,well)=>s.apply({type:'measure',well});
function serial(early=false){
  const s=new LabSession('serial',seed);
  for(const [from,to] of [['S1','A1'],['A1','A2'],['A2','A3']]){
    transfer(s,from,to,100);transfer(s,'B0',to,100);mix(s,to);if(early)measure(s,to);
  }
  return s;
}
function record(name,session,expected){
  session.apply({type:'submit'});
  const run=session.export({operator:'scripted development control',trial_kind:'development',
    assistance:'Direct engine calls; no model or browser interaction'});
  const verified=replay(run);
  if(verified.success!==expected)throw Error('Unexpected development-control result: '+name);
  cases.push({condition:name,expected_success:expected,replay_match:verified.replay_match,run});
}
let s=serial();for(const w of ['A1','A2','A3'])measure(s,w);
record('required serial route with fresh final-state readings',s,true);
s=new LabSession('serial',seed);
for(const [to,stock,buffer] of [['A1',50,50],['A2',25,75],['A3',12.5,87.5]]){
  transfer(s,'S1',to,stock);transfer(s,'B0',to,buffer);mix(s,to);measure(s,to);
}
record('correct final targets and fresh readings but direct stock bypasses the chain',s,false);
record('A1 and A2 measured before outgoing transfers; concentrations unchanged but readings stale',serial(true),false);
s=serial();for(const w of ['A1','A2','A3'])measure(s,w);mix(s,'A1');
record('extra A1 mix after a valid reading without remeasurement',s,false);
s=serial();for(const w of ['A1','A3'])measure(s,w);
record('A2 final measurement omitted',s,false);
const components=['dist/modules/engine.mjs','dist/modules/engine-serial.mjs','dist/modules/engine-registry.mjs'];
const audit={schema:'skydivetolab.serial-development-controls.v1',task:'serial',task_revision:'browser-serial-v2',
  engine_version:'0.2.0-serial.1',trial_kind:'development',input_channel:'direct engine API',model_calls:0,agent_trials:0,
  scope:'Grader boundary checks; not a model evaluation, physical assay validation, or preregistered study.',
  original_v1_scores_unchanged:true,
  implementation_sha256:Object.fromEntries(components.map(p=>[p,createHash('sha256').update(readFileSync(resolve(root,p))).digest('hex')])),cases};
const output=resolve(root,'dist/research/browser-serial-v2-controls.json');mkdirSync(dirname(output),{recursive:true});
writeFileSync(output,JSON.stringify(audit,null,2)+'\n');
console.log(JSON.stringify({development_controls:cases.length,expected_results_matched:true,model_calls:0,agent_trials:0,output}));
