import {t} from './i18n.mjs';
const $=id=>document.getElementById(id);
const make=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e;};
const COHORT='browser-serial-cli-20261219-v2';
let data;
function render(){
 if(!data)return;
 const scored=data.attempts.filter(a=>a.status!=='infrastructure_error');
 const observed=data.attempts.filter(a=>a.serial_procedure);
 const fresh=observed.reduce((n,a)=>n+a.serial_procedure.fresh_measurement_wells,0);
 $('serial-stats').replaceChildren();
 for(const [value,label] of [[data.completed_cells,'actual serial-v2 attempts'],[scored.length,'scored serial-v2 attempts'],
    [observed.filter(a=>a.serial_procedure.route_passed).length,'submitted runs passing the route'],
    [observed.length?`${fresh}/${3*observed.length}`:'—','target wells with final-state readings']]){
  const box=make('div','');box.append(make('b',value),make('span',t(label)));$('serial-stats').append(box);
 }
 $('serial-rows').replaceChildren();
 for(const model of ['gpt-5.6-sol','gpt-5.6-terra']){
  const g=data.groups.find(r=>r.model_requested===model);if(!g)throw Error('Missing serial model group');
  const rows=observed.filter(a=>a.model_requested===model),n=rows.length;
  const route=rows.filter(a=>a.serial_procedure.route_passed).length;
  const fresh=rows.reduce((total,a)=>total+a.serial_procedure.fresh_measurement_wells,0);
  const tr=document.createElement('tr');
  const values=[t('Codex session · requested '+model),`${g.successes} / ${g.scored}`,
   g.wilson95?g.wilson95.map(v=>(100*v).toFixed(1)+'%').join(' – '):'—',
   n?`${route} / ${n}`:'—',n?`${fresh} / ${3*n}`:'—',
   g.median_submitted_wall_s===null?'—':`${g.median_submitted_wall_s.toFixed(2)} s (n=${g.submitted_time_n})`,
   g.median_policy_calls??'—',g.infrastructure];
  for(const value of values)tr.append(make('td',value));$('serial-rows').append(tr);
 }
 $('serial-note').textContent=t('One fresh attempt per model and seed (401–403); 360 seconds, 80 policy requests, 40 seconds per request. Goal-only instructions and a separately frozen task revision; no whole-trial retries.')+' '+t('Route and fresh-reading counts use submitted runs and their target wells. Well counts are not independent trials. Seeds vary optical noise only; this is an exploratory known-task study, not a randomized or held-out comparison.')+' '+t('Infrastructure outcomes remain unknown. Confidence intervals are conditional on scored attempts and do not correct availability bias. These locally authored simulations do not validate a real physical assay.');
}
if($('serial-stats')){
 try{
  const response=await fetch('./research/'+COHORT+'.json');if(!response.ok)throw Error();
  data=await response.json();
  if(data.schema!=='skydivetolab.browser-comparison.v1'||data.cohort!==COHORT||!data.complete||!data.publication_reviewed||data.running_attempts.length)throw Error();
  render();
 }catch{data=null;$('serial-note').textContent=t('Serial-v2 results unavailable. Reload to try again.');}
 window.addEventListener('languagechange',render);
}
