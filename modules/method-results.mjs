import {t} from './i18n.mjs';
let data;
const $=id=>document.getElementById(id);
const make=(tag,text)=>{const node=document.createElement(tag);node.textContent=text;return node;};
function render(){
 if(!data)return;
 $('method-rows').replaceChildren();
 for(const task of ['sem-scan','xrd-scan']){
  data.rows.filter(r=>r.task_id===task).forEach((r,i)=>{
   const tr=document.createElement('tr');
   if(!i){const h=make('th',t(task==='sem-scan'?'SEM full acquisition':'XRD full acquisition'));h.scope='rowgroup';h.rowSpan=2;tr.append(h);}
   const ci=r.wilson95?r.wilson95.map(x=>(100*x).toFixed(1)+'%').join(' – '):'—';
   const time=r.median_submitted_wall_s===null?'—':r.median_submitted_wall_s.toFixed(2)+' s (n='+r.submitted_time_n+')';
   for(const text of [t(r.condition==='goal-only'?'Goal only':'Static procedural notes'),r.successes+' / '+r.scored_attempts,ci,time,r.infrastructure_errors])tr.append(make('td',text));
   $('method-rows').append(tr);
  });
 }
 $('method-note').textContent=t('Six additional note-conditioned attempts; all retained. Notes are a separate baseline, not a ScienceCUA reproduction. No held-out or randomized claim.');
}
try{const response=await fetch('./research/method-comparison.json');if(!response.ok)throw new Error();data=await response.json();if(data.schema!=='skydivetolab.static-note-comparison.v1')throw new Error();render();}
catch{$('method-note').textContent=t('Guidance snapshot unavailable. Reload to try again.');}
window.addEventListener('languagechange',render);
