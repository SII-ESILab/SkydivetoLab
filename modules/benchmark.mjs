import {summarizeRun,groupRuns} from './metrics.mjs';
const $=id=>document.getElementById(id), records=new Map();
let kind='agent_trial',catalog;
const fmt=(v,suffix='')=>v===null?'—':`${Number(v.toFixed(2))}${suffix}`;
function element(tag,text,className){const e=document.createElement(tag);e.textContent=text;if(className)e.className=className;return e;}
function selected(){return [...records.values()].filter(x=>x.summary.trial_kind===kind);}
function render(){
  const entries=selected(), rows=groupRuns(entries.map(x=>x.summary));
  const titles={development:'Integration checks',agent_trial:'Agent trials',human_trial:'Human trials'};
  $('results-title').textContent=titles[kind];
  $('results-note').textContent=kind==='development'?'Controller reference runs and instrument integration checks. Download each record to inspect its task version and assistance.':'Inspect the run records for operator, task version and assistance';
  $('benchmark-empty').hidden=entries.length>0;$('benchmark-table').hidden=!entries.length;
  $('benchmark-stats').replaceChildren();
  for(const [value,label] of [[new Set(entries.map(x=>x.summary.task_id)).size,'tasks with records'],[entries.length,'recorded attempts'],[entries.filter(x=>x.summary.success).length,'completed attempts'],[entries.filter(x=>x.summary.service==='OpenAI Skydive').length,'Skydive-service trials']]){
    const box=element('div','');box.append(element('b',value),element('span',label));$('benchmark-stats').append(box);
  }
  $('benchmark-rows').replaceChildren();$('benchmark-records').replaceChildren();
  for(const row of rows){
    const tr=document.createElement('tr'),name=document.createElement('td');
    name.title=row.assistance;name.append(element('strong',catalog.tasks.find(t=>t.id===row.task_id)?.name||row.task_id),element('small',row.operator),element('small',row.assistance.length>65?row.assistance.slice(0,62)+'…':row.assistance));tr.append(name);
    for(const text of [`${row.successes} / ${row.attempts} · ${Math.round(row.success_rate*100)}%`,row.check_fraction===null?'—':`${Math.round(row.check_fraction*100)}%`,fmt(row.median_wall_s,' s'),`${fmt(row.median_clicks)} / ${fmt(row.median_keydowns)}`,fmt(row.median_robot_commands),fmt(row.median_sim_s,' s'),fmt(row.median_model_calls)])tr.append(element('td',text));
    $('benchmark-rows').append(tr);
  }
  for(const entry of entries){
    const r=entry.summary,box=element('article','','benchmark-record');
    box.append(element('span',r.task_validity==='invalid_task_definition'?'AUDIT ONLY · INVALID TASK':r.success?'CHECKS PASSED':'INCOMPLETE',r.success?'record-pass':'record-fail'),element('h3',catalog.tasks.find(t=>t.id===r.task_id)?.name||r.task_id),element('p',`${r.passed===null?'No submitted check result':`${r.passed}/${r.required} checks`} · ${fmt(r.wall_s,' s')} · ${r.implementation==='independent-browser-experiment'?`${r.simulator_actions} lab actions · ${fmt(r.sim_s,' s')} simulated`:typeof r.robot_commands==='number'?`${r.robot_commands} robot commands · ${fmt(r.sim_s,' s')} simulated`:`${fmt(r.clicks)} clicks · ${fmt(r.keydowns)} keydowns`}`),element('small',r.operator));
    const link=element('a','Download run JSON','text-link');link.href=entry.url;link.download=`${r.task_id}-${r.run_id}.json`;box.append(link);$('benchmark-records').append(box);
  }
  for(const b of document.querySelectorAll('[data-kind]')){b.classList.toggle('active',b.dataset.kind===kind);b.setAttribute('aria-pressed',String(b.dataset.kind===kind));}
}
for(const b of document.querySelectorAll('[data-kind]'))b.onclick=()=>{kind=b.dataset.kind;render();};
$('run-import').onchange=async event=>{
  let added=0,errors=[];
  for(const file of event.target.files){try{
    if(file.size>2_000_000)throw new Error('File exceeds 2 MB');
    const r=JSON.parse(await file.text()),s=summarizeRun(r);
    if(records.has(s.run_id))throw new Error('Run already loaded');
    records.set(s.run_id,{summary:s,url:URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}))});added++;kind=s.trial_kind;
  }catch(e){errors.push(`${file.name}: ${e.message}`);}}
  $('benchmark-status').textContent=`${added} imported. ${errors.join(' · ')}`;render();event.target.value='';
};
$('export-summary').onclick=()=>{
  const value={schema:'skydive-lab.task-summary.v1',trial_kind:kind,groups:groupRuns(selected().map(x=>x.summary)),runs:selected().map(x=>x.summary)};
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const a=element('a','');a.href=url;a.download='skydivetolab-task-summary.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
try{
  catalog=await (await fetch('./instruments.json')).json();const robots=await (await fetch('./robots.json')).json();catalog.tasks.push(...robots.tasks,{id:'browser-quantify',name:'Unknown sample concentration'},{id:'browser-dilution',name:'Dilution targets'},{id:'browser-recovery',name:'Instrument recovery'},{id:'browser-serial',name:'Serial dilution v2'},{id:'browser-serial-flex',name:'Adaptive serial dilution'},{id:'browser-calibration',name:'Calibrate, then quantify'},{id:'autobio-screw_loosen',name:'Dual-arm cap removal'},{id:'autobio-tube_transfer',name:'Tube rack transfer'},{id:'autobio-pipette',name:'Dual-arm pipetting'},{id:'autobio-thermal_cycler_close',name:'Thermal cycler lid closure'});
  const manifest=await (await fetch('./records/index.json')).json();
  const settled=await Promise.allSettled(manifest.records.map(async url=>{const response=await fetch(url);if(!response.ok)throw new Error(url);const r=await response.json(),summary=summarizeRun(r);records.set(summary.run_id,{summary,url});}));
  const errors=settled.filter(r=>r.status==='rejected');$('benchmark-status').textContent=errors.length?`${errors.length} records could not be loaded.`:'Published records loaded. Import an export to inspect your own run.';render();
}catch(error){$('benchmark-status').textContent=`Could not load results: ${error.message}`;}
