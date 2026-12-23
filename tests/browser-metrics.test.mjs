import {test} from 'node:test';
import assert from 'node:assert/strict';
import {LabSession} from '../dist/modules/engine.mjs';
import {summarizeRun,groupRuns} from '../dist/modules/metrics.mjs';
import {CalibrationSession} from '../dist/modules/engine-calibration.mjs';
function record(seed=901){
 const s=new LabSession('quantify',seed);
 s.apply({type:'transfer',from:'S1',to:'A1',volume:20});s.apply({type:'transfer',from:'B0',to:'A1',volume:180});s.apply({type:'mix',well:'A1'});
 const r=s.apply({type:'measure',well:'A1'}).receipt;s.apply({type:'submit',concentration:r.absorbance/0.02*10});
 return {...s.export({operator:'test-policy',trial_kind:'agent_trial',elapsed_wall_s:12.34,model_id:'model-a',cohort:'test-cohort'}),run_id:'test-'+seed,trial_revision:'browser-experiments-v1'};
}
test('browser summaries recompute grading, retain scientific quantities and distinguish simulator actions from model calls',()=>{
 const raw=record();const s=summarizeRun(raw);
 assert.equal(s.success,true);assert.equal(s.simulator_actions,5);assert.equal(s.sim_s,50);assert.equal(s.wall_s,12.34);
 assert.equal(s.model_calls,null);assert.equal(s.input_tokens,null);assert.equal(s.clicks,null);assert.equal(s.task_id,'browser-quantify');
 const altered=structuredClone(raw);altered.result.success=false;assert.throws(()=>summarizeRun(altered),/mismatch/i);
 const hiddenEdit=structuredClone(raw);hiddenEdit.actions[0].action.volume=21;assert.throws(()=>summarizeRun(hiddenEdit),/mismatch/i);
 const spoofedVerification={...raw,verification:{success:false}};assert.equal(summarizeRun(spoofedVerification).success,true);
 const [g]=groupRuns([s]);assert.equal(g.median_simulator_actions,5);assert.equal(g.median_model_calls,null);
});
test('unsubmitted browser attempts are explicit failures with no invented submission time',()=>{
 const s=new LabSession('recovery',902),meta={operator:'test-policy',trial_kind:'agent_trial'};
 const raw={...s.export(meta),run_id:'unsubmitted-test',attempt_status:'unsubmitted',evaluation_notes:{attempt_id:'unsubmitted-test'}};
 const summary=summarizeRun(raw);assert.equal(summary.success,false);assert.equal(summary.wall_s,null);assert.equal(summary.simulator_actions,0);
 assert.equal(summary.passed,null);assert.equal(groupRuns([summary])[0].check_fraction,null);
 assert.equal(groupRuns([summary])[0].check_fraction_observed_attempts,0);
 assert.throws(()=>summarizeRun({...raw,attempt_status:undefined}),/not submitted/);
 assert.throws(()=>summarizeRun({...record(),attempt_status:'unsubmitted',evaluation_notes:{attempt_id:'wrong'}}),/Invalid unsubmitted/);
});
test('browser model, revision, engine and cohort groups stay separate while different instance seeds form repeated trials',()=>{
 const a=record(901),b=record(902),rows=[a,b].map(summarizeRun);assert.equal(groupRuns(rows).length,1);assert.equal(groupRuns(rows)[0].attempts,2);
 const changes=[{...a,trial_revision:'changed'},{...a,engine_sha256:'different-engine'},
  {...a,metadata:{...a.metadata,cohort:'other-cohort'}},{...a,metadata:{...a.metadata,model_id:'model-b'}}];
 assert.equal(groupRuns([summarizeRun(a),...changes.map(summarizeRun)]).length,5);
 const measured=summarizeRun({...a,telemetry:{model_calls:[{latency_s:2,input_tokens:3,output_tokens:5},{latency_s:3,input_tokens:null,output_tokens:7}]}});
 assert.equal(measured.model_calls,2);assert.equal(measured.input_tokens,null);assert.equal(measured.output_tokens,12);
});
test('calibration reports five replayed checks and never assigns missing checks to an unsubmitted trial',()=>{
 const s=new CalibrationSession(17),m={operator:'calibration-test',trial_kind:'agent_trial',cohort:'calibration-dev'};
 const unsubmitted={...s.export(m),run_id:'calibration-unsubmitted',attempt_status:'unsubmitted',evaluation_notes:{attempt_id:'calibration-unsubmitted'}};
 assert.equal(summarizeRun(unsubmitted).required,5);assert.equal(summarizeRun(unsubmitted).passed,null);
 s.apply({type:'submit',concentration:s.base.concentration});
 const raw={...s.export(m),run_id:'calibration-failed'};
 const summary=summarizeRun(raw);assert.equal(summary.task_id,'browser-calibration');
 assert.equal(summary.required,5);assert.equal(summary.passed,2);assert.equal(summary.success,false);
 const tampered=structuredClone(raw);tampered.result.calibration_checks.current_sample_reading=true;
 assert.throws(()=>summarizeRun(tampered),/mismatch/i);
});
