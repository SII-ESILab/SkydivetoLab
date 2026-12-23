import { LabSession, TASKS, replay } from './engine-registry.mjs';
import {getLanguage} from './i18n.mjs';
import { benchSVG, chartSVG } from './bench.mjs';
const $ = id => document.getElementById(id);
const escape = s => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let session, selected = 'A1', startedAt, metadata;
const params = new URLSearchParams(location.search);
const evaluationRun = /^[a-zA-Z0-9_-]{8,100}$/.test(params.get('eval_run')||'') ? params.get('eval_run') : null;
let currentTask = Object.hasOwn(TASKS, params.get('task')) ? params.get('task') : 'quantify';
const ids = ['S1','B0',...['A','B'].flatMap(r=>Array.from({length:6},(_,i)=>r+(i+1)))];
for (const name of ['from','to','well']) $(name).innerHTML = ids.map(id=>`<option value="${id}">${id}${id==='S1'?' · stock':id==='B0'?' · buffer':''}</option>`).join('');
$('from').value='S1';$('to').value='A1';$('well').value='A1';
const save = () => {
  const run=session.export({...metadata,elapsed_wall_s:Number(((Date.now()-startedAt)/1000).toFixed(3))});
  if(evaluationRun){
    fetch('./api/browser-eval/'+encodeURIComponent(evaluationRun),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(run)})
      .then(r=>{if(!r.ok)throw Error();}).catch(()=>{feedback('Evaluation recorder unavailable. This run has not been verified.',true);});
  }else{try {localStorage.setItem('skydive-lab.session.v1',JSON.stringify(run));}catch{}}
};
function start(task=currentTask, seed=Number($('seed').value)) {
  try { session=new LabSession(task,seed); } catch(e) { feedback(e.message,true); return; }
  if(evaluationRun){$('new-run').disabled=true;$('seed').disabled=true;document.querySelectorAll('[data-task]').forEach(b=>{b.disabled=true;});}
  currentTask=task; startedAt=Date.now();metadata={operator:'unassigned',interface:'browser-controls',assistance:'not recorded',started_at:new Date().toISOString()};
  selected='A1';$('well').value='A1';$('from').value='S1';$('to').value='A1';$('volume').value=20;$('estimate').value='';$('seed').value=seed;
  document.querySelectorAll('[data-task]').forEach(b=>b.classList.toggle('active',b.dataset.task===task));
  const url=new URL(location);url.searchParams.set('task',task);url.searchParams.set('seed',seed);history.replaceState(null,'',url);
  feedback('New run. Read the task and choose your first action.');render();save();
}
function feedback(message,error=false){$('feedback').textContent=message;$('feedback').classList.toggle('error',error);}
function render() {
  const s=session.observe(), task=TASKS[currentTask];
  $('task-title').textContent=s.title;$('task-brief').textContent=getLanguage()==='zh'&&s.objective_zh?s.objective_zh:s.objective;
  $('steps').textContent=s.steps;$('sim-time').textContent=s.simulation_s;$('budget').textContent=`${s.remaining} actions left`;
  $('run-status').textContent=s.sealed?(s.result.success?'Completed':'Finished'):s.reader.fault?'Needs attention':'Ready';
  $('device-label').textContent=s.reader.fault?'READER · '+s.reader.fault.replaceAll('_',' '):'READER READY';
  $('reader-state').textContent=s.reader.fault?'Fault':s.reader.calibrated?'Ready':'Calibration needed';
  $('bench').innerHTML=benchSVG(s,selected);$('chart').innerHTML=chartSVG(s.readings.filter(r=>r.current!==false));
  $('readings').innerHTML=s.readings.length?s.readings.slice().reverse().map(r=>`<div class="reading"><b>${escape(r.well)}</b><span class="value">${r.absorbance===null?escape(r.message):r.absorbance.toFixed(4)+' AU'}</span><span class="range ${r.status==='VALID'&&r.current!==false?'valid':''}">${r.current===false?'STALE':r.status.replaceAll('_',' ')}</span></div>`).join(''):'<p class="empty">Your measurements will appear here.</p>';
  const w=s.wells[selected];$('well-info').textContent=`${selected}: ${w.volume} µL · ${w.mixed?'mixed':'not mixed'} · capacity ${w.capacity} µL`;
  $('estimate-label').hidden=['dilution','serial','serial-flex'].includes(currentTask);$('log-count').textContent=`${s.steps} recorded actions`;
  $('events').innerHTML=session.history.map(e=>`<li><b>${e.time_s}s</b> · ${escape(e.receipt.message||e.action.type)}</li>`).join('');
  $('evaluation').hidden=!s.sealed;
  if(s.sealed){
    const r=s.result;$('evaluation').classList.toggle('failed',!r.success);
    $('evaluation').innerHTML=`<h4>${r.success?'Experiment completed.':'Experiment finished — target not reached.'}</h4><p>${r.checks?r.checks.map(c=>`${c.well}: ${c.actual_um.toFixed(2)} µM, ${c.volume_ul} µL (${c.passed?'pass':'fail'})`).join(' · '):`Submitted: ${r.submitted_um.toFixed(2)} µM · Actual: ${r.actual_um.toFixed(2)} µM · Error: ${(r.relative_error*100).toFixed(2)}%`}</p>${r.route?`<p><span>${r.route.passed?'Serial route: passed.':'Serial route: failed.'}</span> <span>${r.checks.every(c=>c.measurement_fresh)?'Final-state readings: passed.':'Final-state readings: missing or stale.'}</span></p>`:''}<p>${s.steps} actions · ${s.simulation_s} s simulated. Export the run to replay and verify it.</p>`;
  }
  document.querySelectorAll('.controls button,.controls input,.controls select').forEach(el=>{el.disabled=s.sealed;});
  document.querySelectorAll('#bench [data-well]').forEach(el=>{
    const select=()=>{selected=el.dataset.well;$('well').value=selected;if(!['S1','B0'].includes(selected))$('to').value=selected;render();};
    el.addEventListener('click',select);el.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}});
  });
}
function act(action) {
  try {const {receipt}=session.apply(action);feedback(receipt.message||'Action completed.');render();save();window.dispatchEvent(new CustomEvent('skydive-lab-action',{detail:{action,step:session.steps}}));}
  catch(e){feedback(e.message,true);}
}
$('transfer').onclick=()=>act({type:'transfer',from:$('from').value,to:$('to').value,volume:Number($('volume').value)});
$('mix').onclick=()=>act({type:'mix',well:$('well').value});$('measure').onclick=()=>act({type:'measure',well:$('well').value});
$('well').onchange=()=>{selected=$('well').value;render();};
document.querySelectorAll('[data-action]').forEach(b=>b.onclick=()=>act({type:b.dataset.action}));
$('submit').onclick=()=>{
  if(!['dilution','serial','serial-flex'].includes(currentTask)&&$('estimate').value.trim()===''){feedback('Enter an estimate before submitting.',true);return;}
  act({type:'submit',...(['dilution','serial','serial-flex'].includes(currentTask)?{}:{concentration:Number($('estimate').value)})});
};
$('new-run').onclick=()=>{if(!session.steps||session.sealed||confirm('Start a new run? The current run will be replaced. Export it first if you want to keep it.'))start();};
document.querySelectorAll('[data-task]').forEach(b=>b.onclick=()=>{if(b.dataset.task!==currentTask){if(!session.steps||session.sealed||confirm('Switch experiment and start a new run?'))start(b.dataset.task);}});
function download(data,name){const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('export').onclick=()=>download(session.export({...metadata,elapsed_wall_s:Math.round((Date.now()-startedAt)/1000),ended_at:new Date().toISOString()}),`skydive-lab-${currentTask}-seed${session.seed}.json`);


let restored=false;
try {
  const run=JSON.parse(localStorage.getItem('skydive-lab.session.v1'));
  if(!evaluationRun&&run&&run.task===currentTask&&(!params.has('seed')||run.seed===Number(params.get('seed')))&&!params.has('fresh')){
    replay(run);session=new LabSession(run.task,run.seed);for(const e of run.actions)session.apply(e.action);
    metadata=run.metadata;startedAt=Date.now()-(metadata.elapsed_wall_s||0)*1000;$('seed').value=run.seed;
    document.querySelectorAll('[data-task]').forEach(b=>b.classList.toggle('active',b.dataset.task===currentTask));
    feedback(session.sealed?'Previous completed run restored. Export it or start a new run.':'Previous run restored. You can continue where you left off.');render();restored=true;
  }
}catch{}
if(!restored)start(currentTask,params.has('seed')?Number(params.get('seed')):17);

window.addEventListener('languagechange',()=>{if(session)render();});
