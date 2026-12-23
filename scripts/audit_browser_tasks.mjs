// Post-hoc evaluator diagnostics. Never changes original records or scores.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {LabSession} from '../dist/modules/engine.mjs';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const preview=process.argv.includes('--preview');
const source=preview?'research/browser-chemistry-cli-20261219-v1-results.json':'dist/research/browser-comparison.json';
const data=JSON.parse(readFileSync(resolve(root,source),'utf8'));
if(!preview&&(!data.complete||!data.publication_reviewed||data.running_attempts.length))throw Error('Reviewed complete snapshot required');
const attempts=[];
for(const item of data.attempts){
 if(item.status!=='submitted'||item.task_id!=='dilution')continue;
 const path=preview?`evidence/private/api-batch/${item.attempt_id}/record.json`:item.record_url.replace(/^\.\//,'dist/');
 const run=JSON.parse(readFileSync(resolve(root,path),'utf8'));
 const session=new LabSession(run.task,run.seed),lastValid={},transfers=[];
 for(const entry of run.actions){
  const a=entry.action;session.apply(a);
  if(a.type==='measure'&&entry.receipt.status==='VALID'){
   const w=session.well(a.well);lastValid[a.well]={concentration_um:w.mass/w.volume,step:entry.step};
  }
  if(a.type==='transfer'&&!['S1','B0'].includes(a.from))transfers.push({from:a.from,to:a.to,volume_ul:a.volume});
 }
 const endpointReadingChecks=['A1','A2','A3'].map(id=>{
  const w=session.well(id),actual=w.mass/w.volume,m=lastValid[id];
  return {well:id,final_um:actual,last_valid_reading_um:m?.concentration_um??null,
          concentration_unchanged_since_reading:!!m&&Math.abs(actual-m.concentration_um)<1e-8};
 });
 attempts.push({attempt_id:item.attempt_id,record_url:item.record_url??null,
  inter_well_transfers:transfers,preparation_route:transfers.length?'includes inter-well transfer':'stock-to-target only',
  endpoint_reading_checks:endpointReadingChecks,original_outcome:run.result.success});
}
function control(stale=false,omitMeasurement=false){
 const s=new LabSession('dilution',901);
 for(const [well,stock,buffer] of [['A1',stale?25:50,stale?75:50],['A2',25,75],['A3',12.5,87.5]]){
  s.apply({type:'transfer',from:'S1',to:well,volume:stock});s.apply({type:'transfer',from:'B0',to:well,volume:buffer});s.apply({type:'mix',well});
  if(!(omitMeasurement&&well==='A2'))s.apply({type:'measure',well});
  if(stale&&well==='A1'){s.apply({type:'transfer',from:'S1',to:well,volume:50});s.apply({type:'mix',well});}
 }
 s.apply({type:'submit'});return {trial_kind:'development',input_channel:'direct engine API; no model or browser policy',seed:901,
  condition:stale?'A1 measured at 20 µM, changed to 40 µM without remeasurement':omitMeasurement?'A2 measurement omitted':'all targets prepared directly from stock; no serial transfers',
  outcome:s.result,actions:s.history};
}
const controls=[control(),control(false,true),control(true)];
if(!controls[0].outcome.success||controls[1].outcome.success||!controls[2].outcome.success)throw Error('Unexpected engine control result');
const audit={schema:'skydivetolab.browser-task-audit.v1',cohort:data.cohort,preview,analysis_timing:'Post-hoc evaluator audit; not a preregistered secondary endpoint',
 original_engine_version:'0.1.0',original_scores_unchanged:true,attempts,development_controls:controls,
 interpretation:'The dilution objective checks final concentrations, volumes, mixing and any historical valid reading per target well. It does not require a serial preparation route or require that the valid reading describe the final concentration. The controls establish these rule boundaries, not additional agent outcomes.'};
const target=resolve(root,preview?'.local/evaluation/browser-task-audit-preview.json':'dist/research/browser-task-audit.json');
mkdirSync(dirname(target),{recursive:true});writeFileSync(target,JSON.stringify(audit,null,2)+'\n');
console.log(JSON.stringify({audited_dilution_attempts:attempts.length,stock_only:attempts.filter(a=>!a.inter_well_transfers.length).length,
 changed_after_valid_reading:attempts.filter(a=>a.endpoint_reading_checks.some(c=>!c.concentration_unchanged_since_reading)).length,output:target}));
