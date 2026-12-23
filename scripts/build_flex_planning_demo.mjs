// Public scientific-state schematic; no private screen pixels or plans.
// Selection comes from the pre-inference master, never success or speed.
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
import {benchSVG} from '../dist/modules/bench.mjs';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const masterPath='docs/evaluation/serial-flex-planning-cli-20261219-v1.json';
const comparisonPath='dist/research/serial-flex-planning-comparison.json';
const masterBytes=await readFile(masterPath),master=JSON.parse(masterBytes);
const comparisonBytes=await readFile(comparisonPath),data=JSON.parse(comparisonBytes);
if(data.schema!=='skydivetolab.serial-flex-planning-comparison.v1'||
   data.study!==master.study||!data.complete||!data.publication_reviewed||
   data.completed_cells!==12||data.attempts.length!==12||data.master_plan_sha256!==sha(masterBytes))
  throw Error('Complete reviewed comparison bound to the frozen master required');
const selection=master.first_planning_demo_cell;
if(selection.condition!=='plan-act')throw Error('Unexpected prospective demo condition');
const candidates=data.attempts.filter(row=>row.condition===selection.condition&&
  row.model_requested===selection.model&&row.scene_seed===selection.seed);
if(candidates.length!==1)throw Error('Prospective demo cell missing or duplicated');
const selected=candidates[0];
// An unknown/non-submitted prespecified cell must never be silently replaced.
if(selected.status!=='submitted'||!/^\.\/records\/browser-[\w.-]+\.json$/.test(selected.record_url))
  throw Error('Prespecified cell has no submitted public record; no fallback selection');
const recordPath='dist/'+selected.record_url.slice(2),recordBytes=await readFile(recordPath);
const record=JSON.parse(recordBytes),verified=replay(record);
if(record.schema!=='skydive-lab/run-v4'||record.task!=='serial-flex'||
   record.run_id!==selected.attempt_id||record.seed!==selection.seed||
   record.metadata?.model_id!==selection.model||record.metadata?.cohort!==selected.cohort||
   record.metadata?.trial_kind!=='agent_trial'||!verified.sealed||
   verified.success!==selected.outcome||record.result.success!==selected.outcome)
  throw Error('Selected record identity or scientific replay mismatch');
const lab=new LabSession(record.task,record.seed);
for(const event of record.actions)lab.apply(event.action);
const state=lab.observe(),actions=record.actions.length,seconds=record.actions.at(-1).time_s;
const route=['S1',...record.problem.route].join(' → ');
const targets=record.problem.targets.map(t=>`${t.well}: ${t.target_um} µM`).join(' · ');
const scene=benchSVG(state,record.problem.route.at(-1))
  .replace('<svg ','<svg x="0" y="105" width="960" height="420" ')
  .replaceAll('role="button"','role="presentation"').replaceAll('tabindex="0"','');
const outcome=record.result.success?'Passed':'Submitted · failed';
const poster=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 640"><rect width="960" height="640" fill="#f6faff"/><g font-family="sans-serif" fill="#17364a"><text x="40" y="45" font-size="24" font-weight="bold">Planner + worker · Adaptive dilution</text><text x="40" y="78" font-size="19">${record.problem.stock_um} µM stock · ${route}</text>${scene}<text x="40" y="546" font-size="19">${targets}</text><text x="40" y="580" font-size="18">Prespecified Sol / ${record.seed} · ${outcome} · ${actions} lab actions / ${seconds} s simulated</text><text x="40" y="613" font-size="16" fill="#657b8b">Public-record state replay · not original screen video · policy waiting omitted</text></g></svg>`;
const provenance={schema:'skydivetolab.record-replay-demo.v1',
  source_comparison:comparisonPath.slice(5),source_comparison_sha256:sha(comparisonBytes),
  master_plan:masterPath,master_plan_sha256:sha(masterBytes),
  source_record:recordPath.slice(5),source_record_sha256:sha(recordBytes),
  selected_attempt_id:selected.attempt_id,selected_cell:selection,
  selection:'Prospective first planning cell declared in the pre-inference master. No success, speed or availability selection; no fallback.',
  method:'Reconstruct laboratory states from reviewed public scientific JSON using its versioned engine. Original screen recording and operational plans remain private.',
  outcome:selected.outcome,problem:record.problem,policy_waiting:'omitted',
  original_screen_recording:false,simulation_s:seconds,laboratory_actions:actions,
  poster_sha256:sha(poster)};
await writeFile('dist/media/flex-planning-serial-replay-poster.svg',poster);
await writeFile('dist/media/flex-planning-serial-replay.json',JSON.stringify(provenance,null,2)+'\n');
console.log(JSON.stringify({selected_attempt:selected.attempt_id,actions,simulation_s:seconds,outcome:selected.outcome,original_screen_pixels_published:false}));
