import {t} from './i18n.mjs';
let snapshot;
const $=id=>document.getElementById(id);
const format=(value,suffix='')=>value===null?'—':`${Number(value.toFixed(2))}${suffix}`;
function render(){
 if(!snapshot)return;
 $('research-rows').replaceChildren();
 for(const row of snapshot.groups){
  if(row.task_validity==='invalid_task_definition')continue;
  const tr=document.createElement('tr'),name=document.createElement('td');
  const strong=document.createElement('strong');strong.textContent=t(row.name);
  const small=document.createElement('small');small.textContent=t(row.guidance==='static-notes'?'Static procedural notes':'Goal only')+(row.logging_version==='cross-document-v2'?' · '+t('cross-document logging'):'');name.append(strong,small);tr.append(name);
  const ci=row.wilson95.map(x=>`${(100*x).toFixed(1)}%`).join(' – ');
  for(const text of [`${row.successes} / ${row.attempts}`,ci,`${Math.round(row.mean_check_fraction*100)}%`,format(row.median_wall_s,' s'),format(row.median_clicks)]){const td=document.createElement('td');td.textContent=text;tr.append(td);}
  $('research-rows').append(tr);
 }
 const valid=snapshot.attempts.filter(x=>x.status!=='infrastructure_error');
 const audit=valid.filter(x=>x.task_validity==='invalid_task_definition');
 $('research-note').textContent=`${valid.length-audit.length} ${t('valid prospective instrument attempts')} · ${audit.length} ${t('retired-task attempts retained for audit; excluded from comparison')} · ${snapshot.infrastructure_errors} ${t('infrastructure-only errors')}. ${t('Intervals: Wilson 95%; wall time includes loading and waits.')}`;
 const robots=snapshot.robot_attempts||[];
 const trials=6+valid.length+robots.filter(x=>x.status!=='infrastructure_error').length;
 const robotNote=document.getElementById('research-robot-note');
 if(robotNote){const transfer=robots.filter(x=>x.task_id==='autobio-tube_transfer'),caps=robots.filter(x=>x.task_id==='autobio-screw_loosen');robotNote.textContent=t(`Tube rack transfer: ${transfer.filter(x=>x.outcome===true).length} / ${transfer.length} submitted successes across prespecified seeds 101–105. Unsubmitted attempts count as failures.`)+(caps.length?' '+t(`Dual-arm cap removal: ${caps.filter(x=>x.outcome===true).length} / ${caps.length} submitted successes across prespecified seeds 101–105.`):'');}
 const count=document.querySelector('.hero-counts span:last-child b');if(count)count.textContent=trials;
}
try{const r=await fetch('./research/results.json');if(!r.ok)throw new Error('Snapshot unavailable');snapshot=await r.json();render();}
catch{$('research-note').textContent=t('Evaluation snapshot unavailable. Reload to try again.');}
window.addEventListener('languagechange',render);
