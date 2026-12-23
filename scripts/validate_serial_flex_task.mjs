// Scripted development controls, not an agent evaluation or demonstration.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
const seed=700,cases=[],act=(s,type,rest={})=>s.apply({type,...rest});
function prepare({direct=false,early=false}={}){
 const s=new LabSession('serial-flex',seed);let from='S1',source=s.problem.stock_um;
 for(const {well:to,target_um:target} of s.problem.targets){
  if(direct){from='S1';source=s.problem.stock_um;}
  const sample=300*target/source;
  act(s,'transfer',{from,to,volume:sample});act(s,'transfer',{from:'B0',to,volume:300-sample});
  act(s,'mix',{well:to});if(early)act(s,'measure',{well:to});from=to;source=target;
 }
 return s;
}
function readings(s,omit=null){for(const well of s.problem.route)if(well!==omit)act(s,'measure',{well});return s;}
function record(condition,s,expected){
 act(s,'submit');const run=s.export({operator:'scripted development control',trial_kind:'development',
   assistance:'Direct engine calls; no model or browser policy'});
 const verified=replay(run);if(verified.success!==expected)throw Error('Unexpected control result: '+condition);
 cases.push({condition,expected_success:expected,replay_match:verified.replay_match,run});
}
record('declared variable route and targets, fresh final readings',readings(prepare()),true);
record('exact endpoints via direct stock, bypassing chain',readings(prepare({direct:true})),false);
record('readings before outgoing transfers, no final remeasurement',prepare({early:true}),false);
let s=readings(prepare());act(s,'mix',{well:s.problem.route[0]});record('extra mix invalidates final reading',s,false);
s=prepare();readings(s,s.problem.route[1]);record('middle final reading omitted',s,false);
s=new LabSession('serial-flex',seed);
for(const [from,to] of [['S1','A1'],['A1','A2'],['A2','A3']]){
 act(s,'transfer',{from,to,volume:100});act(s,'transfer',{from:'B0',to,volume:100});act(s,'mix',{well:to});
}
for(const well of ['A1','A2','A3'])act(s,'measure',{well});record('old fixed 80/40/20/10 route reused on new problem',s,false);
const components=['dist/modules/engine.mjs','dist/modules/engine-serial.mjs','dist/modules/engine-serial-flex.mjs','dist/modules/engine-registry.mjs'];
const audit={schema:'skydivetolab.serial-flex-development-controls.v1',task:'serial-flex',task_revision:'browser-serial-flex-v1',
 engine_version:'0.4.0-serial-flex.1',trial_kind:'development',input_channel:'direct engine API',model_calls:0,agent_trials:0,
 scope:'Authored variable-initialization simulator and grader controls; not a held-out benchmark, real assay or agent evaluation.',
 implementation_sha256:Object.fromEntries(components.map(p=>[p,createHash('sha256').update(readFileSync(p)).digest('hex')])),cases};
writeFileSync('dist/research/browser-serial-flex-v1-controls.json',JSON.stringify(audit,null,2)+'\n');
console.log(JSON.stringify({development_controls:cases.length,all_expected_results_matched:true,model_calls:0,agent_trials:0}));
