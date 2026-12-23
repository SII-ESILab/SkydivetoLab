import {t} from './i18n.mjs';

const $=id=>document.getElementById(id);
const names={quantify:'Unknown concentration',dilution:'Dilution targets',recovery:'Reader fault recovery'};
const make=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e;};
let data;
function render(){
 if(!data)return;
 const scored=data.attempts.filter(a=>a.status!=='infrastructure_error');
 const infra=data.attempts.length-scored.length;
 $('browser-stats').replaceChildren();
 for(const [value,label] of [[data.groups.length/2,'matched browser tasks'],[data.completed_cells,'actual browser attempts'],[scored.length,'scored browser attempts'],[infra,'infrastructure errors']]){
  const box=make('div','');box.append(make('b',value),make('span',t(label)));$('browser-stats').append(box);
 }
 $('browser-rows').replaceChildren();
 for(const task of ['quantify','dilution','recovery']){
  const rows=data.groups.filter(r=>r.task_id===task).sort((a,b)=>a.model_requested.localeCompare(b.model_requested));
  rows.forEach((r,i)=>{
   const tr=document.createElement('tr');
   if(!i){const th=make('th',t(names[task]));th.scope='rowgroup';th.rowSpan=rows.length;tr.append(th);}
   const observed=data.attempts.filter(a=>a.task_id===task&&a.model_requested===r.model_requested&&a.relative_error!==null);
   const maxError=observed.length?`${(100*Math.max(...observed.map(a=>a.relative_error))).toFixed(2)}% (n=${observed.length})`:'—';
   const values=[t('Codex session · requested '+r.model_requested),`${r.successes} / ${r.scored}`,
    r.wilson95?r.wilson95.map(x=>(100*x).toFixed(1)+'%').join(' – '):'—',
    r.median_submitted_wall_s===null?'—':`${r.median_submitted_wall_s.toFixed(2)} s (n=${r.submitted_time_n})`,
    r.median_policy_calls??'—',maxError,r.infrastructure];
   for(const v of values)tr.append(make('td',v));$('browser-rows').append(tr);
  });
 }
 $('browser-note').textContent=t('One fresh attempt per matched seed and model; 360 seconds, 80 policy requests, 40 seconds per request. Fixed task order and alternating model order; no whole-trial retries.')+' '+t('Infrastructure outcomes remain unknown. Confidence intervals are conditional on scored attempts and do not correct availability bias. These locally authored simulations do not validate a real physical assay.')+' '+t('CLI identifiers are requested model names; internal identities are not independently verified. Policy calls exclude hidden transport retries.');
}
if($('browser-stats')){
 try{
  const response=await fetch('./research/browser-comparison.json');if(!response.ok)throw new Error();
  data=await response.json();
  if(data.schema!=='skydivetolab.browser-comparison.v1'||!data.complete||!data.publication_reviewed||data.running_attempts.length)throw new Error();
  render();
 }catch{data=null;$('browser-note').textContent=t('Browser comparison snapshot unavailable. Reload to try again.');}
 window.addEventListener('languagechange',render);
}
