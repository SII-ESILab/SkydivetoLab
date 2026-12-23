import {replay} from './engine-registry.mjs';
// Shared by the browser dashboard and the offline report command.
const finite = x => typeof x === 'number' && Number.isFinite(x) && x >= 0;
export function summarizeRun(record) {
  if(['skydive-lab/run-v1','skydive-lab/run-v2','skydive-lab/run-v3','skydive-lab/run-v4'].includes(record?.schema)) {
    const m=record.metadata, unsubmitted=record.attempt_status==='unsubmitted'&&m?.trial_kind==='agent_trial'&&!!record.evaluation_notes?.attempt_id;
    if(!record.run_id||!m?.operator||!['development','agent_trial','human_trial'].includes(m.trial_kind))throw new Error('Incomplete browser experiment metadata');
    const verified=replay(record);
    if(!verified.sealed&&!unsubmitted)throw new Error('Browser experiment was not submitted');
    if(unsubmitted&&(verified.sealed||record.result!==null))throw new Error('Invalid unsubmitted browser experiment');
    const calls=Array.isArray(record.telemetry?.model_calls)?record.telemetry.model_calls:null;
    const latencies=calls?.filter(c=>finite(c.latency_s)).map(c=>c.latency_s)||[];
    const tokens=key=>calls?.every(c=>Number.isInteger(c[key])&&c[key]>=0)?calls.reduce((n,c)=>n+c[key],0):null;
    const required=verified.calibration_checks?Object.keys(verified.calibration_checks).length:verified.checks?verified.checks.length+Number(!!verified.route):record.task==='calibration'?5:record.task==='serial-flex'?4:['dilution','serial'].includes(record.task)?(record.task==='serial'?4:3):1;
    const passed=unsubmitted?null:verified.calibration_checks?Object.values(verified.calibration_checks).filter(Boolean).length:verified.checks?verified.checks.filter(c=>c.passed).length+Number(verified.route?.passed??false):verified.success?1:0;
    return {run_id:record.run_id,task_id:'browser-'+record.task,scene_seed:record.seed,operator:m.operator,
      trial_kind:m.trial_kind,official_skydive:false,service:m.service||null,client:m.client||null,
      model_id:m.model_id||null,agent_method:m.agent_method||null,cohort:m.cohort||'not-recorded',
      task_revision:record.trial_revision||record.version,adapter_version:'independent-engine-replay-v1',
      implementation:'independent-browser-experiment',implementation_sha256:record.engine_sha256||null,
      assistance:m.assistance||'Not recorded',success:!unsubmitted&&verified.success,passed,required,
      wall_s:!unsubmitted&&finite(m.elapsed_wall_s)?m.elapsed_wall_s:null,
      sim_s:verified.simulation_s,simulator_actions:verified.steps,relative_error:verified.relative_error??null,
      clicks:null,keydowns:null,input_events:null,
      model_calls:calls?.length??null,model_latency_s:calls&&latencies.length===calls.length?latencies:null,
      input_tokens:tokens('input_tokens'),output_tokens:tokens('output_tokens')};
  }
  if(record?.schema==='skydive-lab.native.v1') {
    const m=record.metadata;
    const unsubmitted=record.attempt_status==='unsubmitted'&&record.sealed===false&&m?.trial_kind==='agent_trial'&&!!record.evaluation_notes?.attempt_id;
    if(record.project!=='AutoBio'||!record.run_id||!record.task||(!record.sealed&&!unsubmitted)||typeof record.native_success!=='boolean'||!finite(record.sim_s)||!Array.isArray(record.history)||!m?.operator||!['development','agent_trial','human_trial'].includes(m.trial_kind))throw new Error('Incomplete native task record');
    return {run_id:record.run_id,task_id:`autobio-${record.task}`,operator:m.operator,trial_kind:m.trial_kind,official_skydive:m.official_skydive===true,service:m.service||null,client:m.client||null,control_mode:'skills',cohort:m.cohort||'historical',upstream_commit:record.upstream_commit,implementation:'autobio-native',implementation_sha256:record.implementation_sha256,assistance:m.assistance||'Not recorded',success:!unsubmitted&&record.native_success,passed:!unsubmitted&&record.native_success?1:0,required:1,wall_s:!unsubmitted&&finite(record.wall_s)?record.wall_s:null,sim_s:record.sim_s,robot_commands:record.history.filter(e=>e.action!=='submit').length,clicks:null,keydowns:null,input_events:null,model_calls:null,model_latency_s:null,input_tokens:null,output_tokens:null};
  }

  if (record?.schema === 'skydive-lab.task-port.v1') {
    const m=record.metadata, checks=record.checks;
    if(!record.run_id||!record.task||!m?.operator||!record.sealed||!finite(record.wall_s)||!finite(record.sim_s)||!Array.isArray(record.history)||!Array.isArray(checks)||!checks.length||checks.some(c=>typeof c.passed!=='boolean')||typeof record.success!=='boolean')throw new Error('Incomplete robot task record');
    if(record.success!==checks.every(c=>c.passed))throw new Error('Outcome and checks disagree');
    if(!['development','agent_trial','human_trial'].includes(m.trial_kind))throw new Error('Unknown run type');
    if(record.upstream_native!==false||record.implementation!=='mujoco-task-port')throw new Error('Invalid task port provenance');
    return {run_id:record.run_id,task_id:record.task,operator:m.operator,trial_kind:m.trial_kind,official_skydive:m.official_skydive===true,
      service:m.service||null,client:m.client||null,control_mode:record.control_mode||'skills',upstream_commit:record.task_source_revision,implementation:'mujoco-task-port',implementation_sha256:record.implementation_sha256,
      assistance:m.assistance||'Not recorded',success:record.success,passed:checks.filter(c=>c.passed).length,required:checks.length,
      wall_s:record.wall_s,sim_s:record.sim_s,robot_commands:record.history.filter(e=>e.action!=='submit').length,
      clicks:null,keydowns:null,input_events:null,model_calls:null,model_latency_s:null,input_tokens:null,output_tokens:null};
  }
  if (record?.schema !== 'skydive-lab.instrument-run.v1') throw new Error('Unsupported instrument record');
  const e = record.evaluation, m = record.metadata;
  if (!record.run_id || !record.task_id || !m?.operator || !Array.isArray(record.events) ||
      !finite(record.wall_s) || !Array.isArray(e?.required) || !e.required.length ||
      !Array.isArray(e.passed) || typeof e.success !== 'boolean') throw new Error('Incomplete instrument record');
  const required = [...new Set(e.required)];
  const passed = required.filter(id => e.passed.includes(id));
  if (e.success !== (passed.length === required.length)) throw new Error('Outcome and checks disagree');
  if (!['development','agent_trial','human_trial'].includes(m.trial_kind)) throw new Error('Unknown run type');
  const telemetry = record.telemetry;
  const calls = Array.isArray(telemetry?.model_calls) ? telemetry.model_calls : null;
  const callTimes = calls?.filter(c => finite(c.latency_s)).map(c => c.latency_s) || [];
  const inputTokens = calls?.every(c=>Number.isInteger(c.input_tokens)&&c.input_tokens>=0) ? calls.reduce((s,c)=>s+c.input_tokens,0) : null;
  const outputTokens = calls?.every(c=>Number.isInteger(c.output_tokens)&&c.output_tokens>=0) ? calls.reduce((s,c)=>s+c.output_tokens,0) : null;
  return {run_id:record.run_id,task_id:record.task_id,operator:m.operator,
    model_id:m.model_id||null,agent_method:m.agent_method||null,task_revision:record.task_revision||null,adapter_version:record.adapter_version||null,
    task_validity:record.evaluation_notes?.task_validity||(record.task_id==='eds-maps'?'invalid_task_definition':'active'),
    trial_kind:m.trial_kind || 'unassigned',official_skydive:m.official_skydive === true,service:m.service||null,client:m.client||null,
    upstream_commit:record.upstream_commit,cohort:m.cohort||'historical',logging_version:record.logging_version||'final-document-v1',assistance:m.assistance || 'Not recorded',
    success:e.success,passed:passed.length,required:required.length,wall_s:record.wall_s,
    clicks:record.evaluation_notes?.input_counts_reliable===false?null:record.events.filter(x=>x.type==='click').length,
    keydowns:record.evaluation_notes?.input_counts_reliable===false?null:record.events.filter(x=>x.type==='keydown').length,
    input_events:record.evaluation_notes?.input_counts_reliable===false?null:record.events.length,
    model_calls:calls?.length ?? null,model_latency_s:callTimes.length===calls?.length ? callTimes : null,
    input_tokens:inputTokens,output_tokens:outputTokens};
}
export function median(values) {
  if (!values.length) return null;
  const v=[...values].sort((a,b)=>a-b), n=v.length;
  return n%2?v[(n-1)/2]:(v[n/2-1]+v[n/2])/2;
}
export function groupRuns(runs) {
  const groups=new Map();
  for(const r of runs){
    if(r.task_validity==='invalid_task_definition')continue;
    // Different task versions, operators and assistance conditions stay separate.
    const key=JSON.stringify([r.task_id,r.operator,r.trial_kind,r.official_skydive,r.upstream_commit,r.assistance,r.implementation,r.implementation_sha256,r.control_mode,r.service,r.client,r.cohort,r.logging_version,r.model_id,r.agent_method,r.task_revision,r.adapter_version]);
    if(!groups.has(key))groups.set(key,[]);groups.get(key).push(r);
  }
  return [...groups.values()].map(rows=>({task_id:rows[0].task_id,operator:rows[0].operator,
    trial_kind:rows[0].trial_kind,official_skydive:rows[0].official_skydive,service:rows[0].service,client:rows[0].client,control_mode:rows[0].control_mode,model_id:rows[0].model_id,agent_method:rows[0].agent_method,
    cohort:rows[0].cohort,logging_version:rows[0].logging_version,task_revision:rows[0].task_revision,adapter_version:rows[0].adapter_version,upstream_commit:rows[0].upstream_commit,assistance:rows[0].assistance,implementation:rows[0].implementation,implementation_sha256:rows[0].implementation_sha256,
    attempts:rows.length,successes:rows.filter(r=>r.success).length,
    success_rate:rows.filter(r=>r.success).length/rows.length,
    check_fraction:rows.every(r=>finite(r.passed)&&r.required>0)?rows.reduce((s,r)=>s+r.passed/r.required,0)/rows.length:null,
    check_fraction_observed_attempts:rows.filter(r=>finite(r.passed)&&r.required>0).length,
    median_wall_s:rows.every(r=>finite(r.wall_s))?median(rows.map(r=>r.wall_s)):null,
    median_success_wall_s:rows.filter(r=>r.success).every(r=>finite(r.wall_s))?median(rows.filter(r=>r.success).map(r=>r.wall_s)):null,
    median_clicks:rows.every(r=>finite(r.clicks))?median(rows.map(r=>r.clicks)):null,median_keydowns:rows.every(r=>finite(r.keydowns))?median(rows.map(r=>r.keydowns)):null,
    median_robot_commands:rows.every(r=>finite(r.robot_commands))?median(rows.map(r=>r.robot_commands)):null,median_sim_s:rows.every(r=>finite(r.sim_s))?median(rows.map(r=>r.sim_s)):null,
    median_simulator_actions:rows.every(r=>finite(r.simulator_actions))?median(rows.map(r=>r.simulator_actions)):null,
    median_model_calls:rows.every(r=>r.model_calls!==null)?median(rows.map(r=>r.model_calls)):null,
    median_model_latency_s:rows.every(r=>r.model_latency_s!==null)?median(rows.flatMap(r=>r.model_latency_s)):null}));
}
