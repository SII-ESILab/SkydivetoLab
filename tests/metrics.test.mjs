import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {summarizeRun,groupRuns} from '../dist/modules/metrics.mjs';
test('invalid EDS mixed-branch tasks remain auditable but cannot enter score groups',async()=>{
 const raw=JSON.parse(await readFile('evidence/skydive-eds-point.json','utf8'));
 const audit=summarizeRun({...raw,task_id:'eds-maps'});
 assert.equal(audit.task_validity,'invalid_task_definition');
 assert.equal(groupRuns([audit]).length,0);
 assert.equal(groupRuns([audit,summarizeRun(raw)]).length,1);
});
test('real successful and empty records retain failed attempts and do not double count pointerup',async()=>{
  const good=summarizeRun(JSON.parse(await readFile('evidence/labosbench-xrd-development.json','utf8')));
  const empty=summarizeRun(JSON.parse(await readFile('evidence/labosbench-xrd-empty-check.json','utf8')));
  const [group]=groupRuns([good,empty]);
  assert.equal(group.attempts,2);assert.equal(group.success_rate,.5);assert.equal(group.check_fraction,.5);
  assert.equal(group.median_success_wall_s,good.wall_s);assert.equal(group.median_model_calls,null);
  assert.ok(good.clicks<good.input_events);assert.equal(empty.clicks,0);
  assert.equal(groupRuns([good,{...good,operator:'Another operator'}]).length,2);
  assert.equal(groupRuns([good,{...good,assistance:'No tutorial'}]).length,2);
});
test('malformed outcomes are rejected and optional telemetry is only reported when measured',async()=>{
  const raw=JSON.parse(await readFile('evidence/labosbench-eds-development.json','utf8'));
  assert.throws(()=>summarizeRun({...raw,evaluation:{...raw.evaluation,success:false}}));
  assert.equal(summarizeRun(raw).model_calls,null);
  const measured=summarizeRun({...raw,telemetry:{model_calls:[{latency_s:2,input_tokens:15,output_tokens:3},{latency_s:4,input_tokens:20,output_tokens:5}]}});
  assert.equal(measured.input_tokens,35);assert.equal(groupRuns([measured])[0].median_model_latency_s,3);
});
test('robot task ports retain failures, separate robot commands from browser inputs, and reject unsubmitted records',async()=>{
  const good=JSON.parse(await readFile('evidence/labutopia-transport-port-seed17.json','utf8'));
  const bad=JSON.parse(await readFile('evidence/labimus-balance-port-seed17.json','utf8'));
  const a=summarizeRun(good),b=summarizeRun(bad);
  assert.equal(a.success,true);assert.equal(a.clicks,null);assert.equal(a.robot_commands,8);
  assert.equal(b.success,false);assert.ok(b.passed<b.required);
  const [g]=groupRuns([a]);assert.equal(g.median_robot_commands,8);assert.equal(g.median_clicks,null);
  assert.equal(g.median_sim_s,good.sim_s);
  assert.throws(()=>summarizeRun({...good,sealed:false}));
  assert.throws(()=>summarizeRun({...good,success:false}));
  assert.equal(groupRuns([a,{...a,implementation_sha256:'changed'}]).length,2);
});

test('Skydive direction and skill trials keep their interfaces separate without invented model telemetry', async()=>{
 const direct=JSON.parse(await readFile(new URL('../evidence/skydive-direct-pick-seed17.json',import.meta.url),'utf8'));
 const skills=JSON.parse(await readFile(new URL('../evidence/skydive-labutopia-pick-seed17.json',import.meta.url),'utf8'));
 const rows=[summarizeRun(direct),summarizeRun(skills)];
 assert.equal(groupRuns(rows).length,2);assert.equal(rows[0].robot_commands,68);assert.equal(rows[0].service,'OpenAI Skydive');assert.equal(rows[0].control_mode,'direct');assert.equal(rows[0].clicks,null);assert.equal(rows[0].model_calls,null);assert.equal(rows[0].official_skydive,false);
});

test('native Skydive trial reports original success while unmeasured task wall time stays missing',async()=>{
 const r=JSON.parse(await readFile('evidence/skydive-autobio-pipette-seed17.json','utf8'));
 const s=summarizeRun(r);assert.equal(s.success,true);assert.equal(s.robot_commands,8);assert.equal(s.wall_s,null);assert.equal(groupRuns([s])[0].median_wall_s,null);assert.equal(s.model_calls,null);
 assert.throws(()=>summarizeRun({...r,sealed:false}),/Incomplete native/);
});

test('actual EDS point trial retains selected scope, measured wall time and browser input counts',async()=>{
 const r=JSON.parse(await readFile('evidence/skydive-eds-point.json','utf8'));const s=summarizeRun(r);
 assert.equal(s.service,'OpenAI Skydive');assert.equal(s.success,true);assert.equal(s.required,4);assert.equal(s.wall_s,7.72);assert.equal(s.clicks,r.events.filter(e=>e.type==='click').length);assert.equal(r.evaluation.upstream_scope_success,false);assert.equal(s.model_calls,null);
});

test('unsubmitted prospective native attempts remain failures with no invented completion time',async()=>{
 const r=JSON.parse(await readFile('evidence/prospective-tube-transfer-seed103.json','utf8'));
 const s=summarizeRun(r);assert.equal(s.success,false);assert.equal(s.wall_s,null);assert.equal(s.robot_commands,1);
 const rows=[];for(const seed of [101,102,103,104,105])rows.push(summarizeRun(JSON.parse(await readFile(`evidence/prospective-tube-transfer-seed${seed}.json`,'utf8'))));
 const [group]=groupRuns(rows);assert.equal(group.attempts,5);assert.equal(group.successes,4);assert.equal(group.median_wall_s,null);
 assert.throws(()=>summarizeRun({...r,attempt_status:undefined}));
});

test('cross-document logging retains trusted instrument inputs across resets and separates logging versions',async()=>{
 const r=JSON.parse(await readFile('evidence/prospective-20261218T145730-eds-maps-r4-889d3f.json','utf8'));
 const s=summarizeRun(r);assert.equal(s.success,false);assert.equal(r.document_sessions.length,3);
 assert.equal(r.events.filter(e=>e.type==='click'&&e.target==='retake-txt').length,2);
 assert.equal(s.clicks,26);assert.equal(new Set(r.events.map(e=>e.document_id)).size,2);
 assert.equal(groupRuns([s]).length,0);
 const active={...s,task_id:'logging-regression-control',task_validity:'active'};
 assert.equal(groupRuns([active,{...active,logging_version:'final-document-v1'}]).length,2);
});

test('model comparisons never pool task revisions, adapter versions or requested models',async()=>{
 const r=JSON.parse(await readFile('evidence/skydive-eds-point.json','utf8'));
 const base={...r,task_revision:'scope-v1',adapter_version:'adapter-v1',metadata:{...r.metadata,operator:'same-policy',model_id:'model-a',agent_method:'screen-json'}};
 const cases=[base,{...base,task_revision:'scope-v2'},{...base,adapter_version:'adapter-v2'},{...base,metadata:{...base.metadata,model_id:'model-b'}}];
 assert.equal(groupRuns(cases.map(summarizeRun)).length,4);
});
