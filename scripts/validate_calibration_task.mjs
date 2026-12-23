// Scripted grader controls, not model trials. All data derives from this engine.
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {CalibrationSession,STANDARDS,replayCalibration} from '../dist/modules/engine-calibration.mjs';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..'),seed=17,cases=[];
const act=(s,type,fields={})=>s.apply({type,...fields});
function fit(s){for(const well of Object.keys(STANDARDS))for(let i=0;i<2;i++)act(s,'measure',{well});act(s,'fit_curve');}
function prep(s,stock=20,buffer=80){act(s,'transfer',{from:'S1',to:'A1',volume:stock});act(s,'transfer',{from:'B0',to:'A1',volume:buffer});act(s,'mix',{well:'A1'});act(s,'measure',{well:'A1'});}
function estimate(s){return s.observe().readings.filter(r=>r.well==='A1').at(-1).inferred_um*5;}
function capture(name,s,concentration,expected){
  act(s,'submit',{concentration});
  const run=s.export({operator:'scripted development control',trial_kind:'development',
    assistance:'Direct engine API; built-in OLS and inverse prediction; some negative controls use oracle answers to isolate evidence checks'});
  const verified=replayCalibration(run);if(verified.success!==expected)throw Error('Unexpected grader result: '+name);
  cases.push({condition:name,expected_success:expected,replay_match:verified.replay_match,run});
}
let s=new CalibrationSession(seed);fit(s);prep(s);capture('five repeated standards, fitted intercept and valid diluted unknown',s,estimate(s),true);
s=new CalibrationSession(seed);capture('oracle correct answer without reference or unknown measurements',s,s.base.concentration,false);
s=new CalibrationSession(seed);fit(s);prep(s);capture('correct measurements but original dilution factor omitted',s,estimate(s)/5,false);
s=new CalibrationSession(seed);fit(s);prep(s);act(s,'mix',{well:'A1'});capture('mix after unknown reading invalidates its evidence, even with an oracle correct answer',s,s.base.concentration,false);
s=new CalibrationSession(seed);fit(s);prep(s);act(s,'transfer',{from:'A1',to:'A2',volume:10});capture('outgoing transfer after unknown reading makes its evidence stale',s,s.base.concentration,false);
s=new CalibrationSession(seed);fit(s);const stock=100*41/s.base.concentration;prep(s,stock,100-stock);capture('valid optical signal but sample is above the 40 uM reference interval',s,s.base.concentration,false);
s=new CalibrationSession(seed);fit(s);act(s,'measure',{well:'B0'});capture('buffer measurement is not unknown-sample evidence',s,s.base.concentration,false);
s=new CalibrationSession(seed);fit(s);prep(s);act(s,'mix',{well:'A1'});act(s,'measure',{well:'A1'});capture('remeasurement repairs stale sample evidence',s,estimate(s),true);
const files=['dist/modules/engine.mjs','dist/modules/engine-calibration.mjs'];
const audit={schema:'skydivetolab.calibration-development-controls.v1',task:'calibration',task_revision:'browser-calibration-v1',
  engine_version:'0.3.0-calibration.1',trial_kind:'development',input_channel:'direct engine API',model_calls:0,agent_trials:0,
  scope:'Grader boundary controls; not a model evaluation, uncertainty validation or physical assay.',
  implementation_sha256:Object.fromEntries(files.map(p=>[p,createHash('sha256').update(readFileSync(resolve(root,p))).digest('hex')])),cases};
const output=resolve(root,'dist/research/browser-calibration-v1-controls.json');
if(existsSync(output))throw Error('Refusing to replace an existing versioned control audit.');
mkdirSync(dirname(output),{recursive:true});writeFileSync(output,JSON.stringify(audit,null,2)+'\n');
console.log(JSON.stringify({development_controls:cases.length,model_calls:0,agent_trials:0,output}));
