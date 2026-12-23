import {t} from './i18n.mjs';
let data;
const $=id=>document.getElementById(id);
const names={'eds-point':'EDS point analysis','eds-area-maps':'EDS area composite','sem-scan':'SEM full acquisition','xrd-scan':'XRD full acquisition'};
const systems={skydive:'Skydive service','gpt-5.6-terra':'Codex session · requested gpt-5.6-terra','gpt-5.6-sol':'Codex session · requested gpt-5.6-sol'};
const make=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;return e;};
function render(){
 if(!data)return;
 $('model-stats').replaceChildren();
 for(const [value,label] of [[data.tasks.length,'matched workflows'],[3,'scored agent systems'],[12+data.cli_attempts,'actual comparison attempts'],[data.cli_infrastructure_errors,'infrastructure errors']]){
  const box=make('div','');box.append(make('b',value),make('span',t(label)));$('model-stats').append(box);
 }
 $('model-rows').replaceChildren();
 for(const task of data.tasks){
  const rows=data.rows.filter(r=>r.task_id===task);
  rows.forEach((r,i)=>{
   const tr=document.createElement('tr');
   if(!i){const name=make('th',t(names[task]||task));name.scope='rowgroup';name.rowSpan=rows.length;tr.append(name);}
   const score=r.scored_attempts?`${r.successes} / ${r.scored_attempts}`:'—';
   const ci=r.wilson95?r.wilson95.map(v=>(100*v).toFixed(1)+'%').join(' – '):'—';
   const wall=r.median_submitted_wall_s===null?'—':`${r.median_submitted_wall_s.toFixed(2)} s (n=${r.submitted_time_n})`;
   for(const value of [t(systems[r.system]||r.system),score,ci,wall,r.infrastructure_errors,r.median_policy_calls??'—'])tr.append(make('td',value));
   $('model-rows').append(tr);
  });
 }
 $('model-note').textContent=t('Infrastructure outcomes are unknown and excluded from scored denominators. Two Luna attempts failed with HTTP 429 and have no scored result.')+' '+t('Not-run planned cells')+`: ${data.cli_not_run}. `+t('CLI identifiers are requested model names; internal identities are not independently verified. Policy calls exclude hidden transport retries.')+' '+t('Infrastructure failures may depend on service and task behavior; intervals do not correct this selection.');
}
try{
 const r=await fetch('./research/model-comparison.json');if(!r.ok)throw new Error();data=await r.json();
 if(data.preview||data.schema!=='skydivetolab.system-comparison.v1')throw new Error();render();
}catch{$('model-note').textContent=t('Model comparison snapshot unavailable. Reload to try again.');}
window.addEventListener('languagechange',render);
