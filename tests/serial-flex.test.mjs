import {test} from 'node:test';
import assert from 'node:assert/strict';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
import {flexProblem} from '../dist/modules/engine-serial-flex.mjs';
import {summarizeRun} from '../dist/modules/metrics.mjs';
const act=(s,type,rest={})=>s.apply({type,...rest});
function prepare(s,{direct=false,early=false}={}){
  let from='S1',source=s.problem.stock_um;
  for(const {well:to,target_um:target} of s.problem.targets){
    if(direct){from='S1';source=s.problem.stock_um;}
    const sample=300*target/source;
    act(s,'transfer',{from,to,volume:sample});act(s,'transfer',{from:'B0',to,volume:300-sample});
    act(s,'mix',{well:to});if(early)act(s,'measure',{well:to});from=to;source=target;
  }
  return s;
}
const measure=s=>{for(const well of s.problem.route)act(s,'measure',{well});return s;};
const submit=s=>{act(s,'submit');return s;};
test('every generated profile/route is solvable with finite resources and conservative liquid bookkeeping',()=>{
  const profiles=new Set(),routes=new Set();
  for(let seed=0;seed<256;seed++){
    const s=new LabSession('serial-flex',seed),mass=Object.values(s.wells).reduce((n,w)=>n+w.mass,0);
    profiles.add(s.problem.stock_um+':'+s.problem.targets.map(t=>t.target_um).join(','));routes.add(s.problem.route.join('>'));
    submit(measure(prepare(s)));
    assert.equal(s.result.success,true);assert.equal(s.steps,13);assert.equal(s.clock,150);
    assert.ok(s.result.checks.every(c=>c.volume_ul>=120&&c.measurement_fresh));
    assert.ok(Math.abs(Object.values(s.wells).reduce((n,w)=>n+w.mass,0)-mass)<1e-7);
    assert.ok(Math.abs(Object.values(s.wells).reduce((n,w)=>n+w.volume,0)-6500)<1e-7);
    assert.equal(replay(s.export()).success,true);
  }
  assert.equal(profiles.size,8);assert.ok(routes.size>200);
});
test('structural seeds vary wells and concentrations; task view exposes the declared problem but no hidden mass',()=>{
  const scenes=[700,701,702,703].map(seed=>new LabSession('serial-flex',seed));
  assert.equal(new Set(scenes.map(s=>s.problem.route.join('>'))).size,4);
  assert.ok(new Set(scenes.map(s=>s.problem.stock_um)).size>1);
  for(const s of scenes){const o=s.observe();assert.equal(o.wells.S1.nominal_concentration,s.problem.stock_um);
    assert.ok(o.objective.includes(s.problem.required_links[0].replace('>',' → ')));
    assert.equal(Object.hasOwn(o.wells.S1,'mass'),false);assert.equal(Object.hasOwn(o.wells.S1,'dilution'),false);}
  assert.throws(()=>flexProblem(-1),/unsigned/);assert.throws(()=>flexProblem(NaN),/unsigned/);
});
test('correct concentrations from direct stock still fail the declared chain, not the endpoint checks',()=>{
  const s=submit(measure(prepare(new LabSession('serial-flex',700),{direct:true})));
  assert.equal(s.result.success,false);assert.ok(s.result.checks.every(c=>c.passed));
  assert.equal(s.result.route.violations.length,2);assert.equal(s.result.score,0.75);
});
test('early readings become stale at their actual variable wells; late remeasurement repairs them',()=>{
  const s=prepare(new LabSession('serial-flex',700),{early:true});
  assert.deepEqual(s.grade().checks.map(c=>c.measurement_fresh),[false,false,true]);
  assert.equal(s.grade().success,false);submit(measure(s));assert.equal(s.result.success,true);
});
test('minimum retained volume fails independently of exact concentration and fresh readings',()=>{
  const s=prepare(new LabSession('serial-flex',700));
  const well=s.problem.route[0];act(s,'transfer',{from:well,to:s.problem.route[1],volume:100});
  act(s,'mix',{well:s.problem.route[1]});measure(s);submit(s);
  assert.ok(s.result.checks.find(c=>c.well===well).volume_ul<120);
  assert.equal(s.result.checks.find(c=>c.well===well).endpoint_passed,false);
  assert.equal(s.result.success,false);
});
test('replay binds seed, visible problem, receipts, result, schema and original task revision',()=>{
  const s=submit(measure(prepare(new LabSession('serial-flex',700)))),run=s.export();
  assert.equal(replay(run).sealed,true);
  assert.throws(()=>replay({...run,seed:701}),/initialization/);
  assert.throws(()=>replay({...run,problem:{...run.problem,stock_um:1}}),/initialization/);
  assert.throws(()=>replay({...run,version:'0.2.0-serial.1'}),/Unsupported adaptive/);
  const forged=structuredClone(run);forged.actions[0].receipt.moved_ul++;assert.throws(()=>replay(forged),/Replay mismatch/);
  const meta={operator:'scripted development control',trial_kind:'development'};
  const row=summarizeRun({...s.export(meta),run_id:'flex-control',trial_revision:'browser-serial-flex-v1'});
  assert.equal(row.required,4);assert.equal(row.passed,4);assert.equal(row.task_id,'browser-serial-flex');
  const partial={...new LabSession('serial-flex',700).export({operator:'fixture',trial_kind:'agent_trial'}),
    run_id:'flex-unsubmitted',attempt_status:'unsubmitted',evaluation_notes:{attempt_id:'flex-unsubmitted'}};
  const missing=summarizeRun(partial);assert.equal(missing.required,4);assert.equal(missing.passed,null);
  assert.equal(missing.wall_s,null);assert.equal(missing.success,false);
});
