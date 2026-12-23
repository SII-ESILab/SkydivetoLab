import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
import {summarizeRun,groupRuns} from '../dist/modules/metrics.mjs';
const transfer=(s,from,to,volume)=>s.apply({type:'transfer',from,to,volume});
const mix=(s,well)=>s.apply({type:'mix',well});
const measure=(s,well)=>s.apply({type:'measure',well});
function chain(s,early=false){
  for(const [from,to] of [['S1','A1'],['A1','A2'],['A2','A3']]){
    transfer(s,from,to,100);transfer(s,'B0',to,100);mix(s,to);
    if(early)measure(s,to);
  }
  return s;
}
const readings=s=>{for(const well of ['A1','A2','A3'])measure(s,well);return s;};
const submit=s=>{s.apply({type:'submit'});return s;};
function direct(s){
  for(const [to,stock,buffer] of [['A1',50,50],['A2',25,75],['A3',12.5,87.5]]){
    transfer(s,'S1',to,stock);transfer(s,'B0',to,buffer);mix(s,to);measure(s,to);
  }
  return s;
}

test('v2 serial chain conserves liquid and analyte, finishes in budget, and replays all measurement states',()=>{
  for(const seed of [0,401,402,403,4294967295]){
    const s=new LabSession('serial',seed),mass=Object.values(s.wells).reduce((n,w)=>n+w.mass,0);
    submit(readings(chain(s)));
    assert.equal(s.result.success,true);assert.equal(s.steps,13);assert.equal(s.result.route.passed,true);
    assert.deepEqual(s.result.checks.map(c=>[c.actual_um,c.volume_ul,c.measurement_fresh]),[[40,100,true],[20,100,true],[10,200,true]]);
    assert.ok(Math.abs(Object.values(s.wells).reduce((n,w)=>n+w.mass,0)-mass)<1e-8);
    assert.equal(Object.values(s.wells).reduce((n,w)=>n+w.volume,0),6500);
    assert.equal(replay(s.export()).success,true);
    assert.equal(Object.hasOwn(s.observe().wells.A1,'mass'),false);
  }
});
test('correct endpoints prepared directly from stock fail the v2 route check but retain the original v1 outcome',()=>{
  const old=submit(direct(new LabSession('dilution',401))),current=submit(direct(new LabSession('serial',401)));
  assert.equal(old.result.success,true);assert.equal(replay(old.export()).success,true);
  assert.equal(current.result.success,false);assert.ok(current.result.checks.every(c=>c.passed));
  assert.equal(current.result.route.passed,false);assert.equal(current.result.route.violations.length,2);
  assert.equal(current.result.score,0.75);
  assert.equal(createHash('sha256').update(readFileSync(new URL('../dist/modules/engine.mjs',import.meta.url))).digest('hex'),
    'd9b3adc68d57b6398cf3389b53353a4549ad8f92991abf1865a1eb142b5dd1f7');
});
test('a valid reading before removing liquid is stale even when final concentration is unchanged; remeasurement repairs it',()=>{
  const s=chain(new LabSession('serial',401),true);
  assert.deepEqual(s.observe().readings.map(r=>r.current),[false,false,true]);
  assert.deepEqual(s.grade().checks.map(c=>c.measurement_fresh),[false,false,true]);
  assert.equal(s.grade().success,false);readings(s);submit(s);
  assert.equal(s.result.success,true);assert.equal(replay(s.export()).success,true);
});
test('mixing again invalidates a previous reading and forged reading revisions do not replay',()=>{
  const s=readings(chain(new LabSession('serial',402)));mix(s,'A1');submit(s);
  assert.equal(s.result.success,false);assert.equal(s.result.checks[0].measurement_fresh,false);
  const run=s.export();run.actions.find(e=>e.action.type==='measure').receipt.well_revision++;
  assert.throws(()=>replay(run),/Replay mismatch/);
});
test('invalid liquid actions do not change revision counters, readings or history',()=>{
  const s=readings(chain(new LabSession('serial',401))),before=JSON.stringify(s.export()),view=JSON.stringify(s.observe());
  assert.throws(()=>transfer(s,'S1','A1',300),/overflow/);
  assert.equal(JSON.stringify(s.export()),before);assert.equal(JSON.stringify(s.observe()),view);
  assert.throws(()=>replay({...s.export(),version:'0.1.0'}),/Unsupported serial/);
});
test('v2 metrics count the route separately and keep versions in distinct groups',()=>{
  const meta={operator:'scripted development control',trial_kind:'development'};
  const raw={...submit(direct(new LabSession('serial',401))).export(meta),run_id:'v2-control',trial_revision:'browser-serial-v2'};
  const row=summarizeRun(raw);assert.equal(row.required,4);assert.equal(row.passed,3);assert.equal(row.success,false);
  const old={...submit(direct(new LabSession('dilution',401))).export(meta),run_id:'v1-control',trial_revision:'browser-experiments-v1'};
  assert.equal(groupRuns([row,summarizeRun(old)]).length,2);
});
