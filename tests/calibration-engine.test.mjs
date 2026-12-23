import test from 'node:test';
import assert from 'node:assert/strict';
import {CalibrationSession,STANDARDS,replayCalibration} from '../dist/modules/engine-calibration.mjs';
const apply=(s,type,fields={})=>s.apply({type,...fields});
function fit(s){for(const well of Object.keys(STANDARDS))for(let i=0;i<2;i++)apply(s,'measure',{well});apply(s,'fit_curve');}
function prepare(s,stock=20,buffer=80){apply(s,'transfer',{from:'S1',to:'A1',volume:stock});apply(s,'transfer',{from:'B0',to:'A1',volume:buffer});apply(s,'mix',{well:'A1'});apply(s,'measure',{well:'A1'});}
function estimate(s,factor=5){const r=s.observe().readings.filter(r=>r.well==='A1').at(-1);return r.inferred_um*factor;}
test('fitted calibration and dilution recover concentration across 32 development seeds',()=>{
  const responses=new Set();
  for(let seed=0;seed<32;seed++){
    const s=new CalibrationSession(seed);fit(s);prepare(s);
    const answer=estimate(s);apply(s,'submit',{concentration:answer});
    assert.equal(s.result.success,true,JSON.stringify({seed,result:s.result}));
    assert.equal(s.result.calibration.n,10);assert.equal(s.steps,16);
    assert.equal(replayCalibration(s.export()).replay_match,true);
    responses.add(s.fit.slope.toFixed(5));
  }
  assert.ok(responses.size>20,'instrument response must vary, not noise alone');
});
test('oracle numeric answer cannot replace measured reference and sample evidence',()=>{
  const s=new CalibrationSession(17);apply(s,'submit',{concentration:s.base.concentration});
  assert.equal(s.result.calibration_checks.concentration_within_tolerance,true);
  assert.equal(s.result.success,false);assert.equal(s.result.calibration_checks.reference_curve_fitted,false);
  assert.equal(s.result.calibration_checks.current_sample_reading,false);
});
test('insufficient standard coverage, protected modifications and invalid inputs are atomic',()=>{
  const s=new CalibrationSession(17);apply(s,'measure',{well:'B3'});apply(s,'measure',{well:'B3'});
  for(const action of [{type:'fit_curve'},{type:'mix',well:'B1'},
    {type:'transfer',from:'B1',to:'A1',volume:10},{type:'transfer',from:'B0',to:'B1',volume:10},
    {type:'measure',well:'A1'},{type:'submit',concentration:NaN}]){
    const before=JSON.stringify({run:s.export(),state:s.observe()});
    assert.throws(()=>s.apply(action));assert.equal(JSON.stringify({run:s.export(),state:s.observe()}),before);
  }
});
test('later mixing or outgoing transfer invalidates sample evidence; remeasurement repairs it',()=>{
  for(const change of ['mix','transfer']){
    const s=new CalibrationSession(17);fit(s);prepare(s);
    if(change==='mix')apply(s,'mix',{well:'A1'});else apply(s,'transfer',{from:'A1',to:'A2',volume:10});
    assert.equal(s.grade({concentration:s.base.concentration}).calibration_checks.current_sample_reading,false);
    apply(s,'measure',{well:'A1'});
    assert.equal(s.grade({concentration:estimate(s)}).success,true);
  }
});
test('valid optical signal outside the reference interval cannot certify extrapolation',()=>{
  const s=new CalibrationSession(17);fit(s);
  const stock=100*41/s.base.concentration;prepare(s,stock,100-stock);
  assert.equal(s.readings.at(-1).status,'VALID');apply(s,'submit',{concentration:s.base.concentration});
  assert.equal(s.result.calibration_checks.current_sample_reading,true);
  assert.equal(s.result.calibration_checks.sample_within_reference_interval,false);assert.equal(s.result.success,false);
});
test('a valid buffer or reference signal cannot substitute for sample measurement',()=>{
  const s=new CalibrationSession(17);fit(s);apply(s,'measure',{well:'B0'});
  apply(s,'submit',{concentration:s.base.concentration});
  assert.equal(s.result.success,false);assert.equal(s.result.calibration_checks.current_sample_reading,false);
});
test('observations hide unknown truth before submission and record replay rejects altered evidence',()=>{
  const s=new CalibrationSession(17);assert.equal(s.observe().wells.S1.nominal_concentration,null);
  assert.equal(s.observe().result,null);assert.equal(s.observe().slope,undefined);assert.equal(s.observe().intercept,undefined);
  fit(s);prepare(s);apply(s,'submit',{concentration:estimate(s)});
  const run=s.export();run.actions[0].receipt.absorbance+=0.1;assert.throws(()=>replayCalibration(run),/Replay mismatch/);
});
test('legacy fluid-action budget and custom measurement/fit actions share one limit',()=>{
  const s=new CalibrationSession(17);for(let i=0;i<30;i++)apply(s,'inspect');
  const before=JSON.stringify(s.export());
  assert.throws(()=>apply(s,'measure',{well:'B1'}),/budget exhausted/);
  assert.throws(()=>apply(s,'transfer',{from:'B0',to:'A1',volume:10}),/budget exhausted/);
  assert.throws(()=>apply(s,'fit_curve'),/budget exhausted/);assert.equal(JSON.stringify(s.export()),before);
  apply(s,'submit',{concentration:100});assert.equal(s.steps,31);assert.equal(s.sealed,true);
});
