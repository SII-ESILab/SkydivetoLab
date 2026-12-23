const instrumentParameters=new URL(location.href).searchParams;document.body.classList.toggle('instrument-focus',instrumentParameters.get('view')==='focus');
const $=id=>document.getElementById(id);
let catalog,task,available=[],live=false,backend='none',active=false,ready=false,run,record,started,timer;
const frame=$('instrument-frame');
let documentSessions=[],eventStream=new Map();
for(const key of ['operator','assistance'])if(instrumentParameters.get(key))$(`instrument-${key}`).value=instrumentParameters.get(key).slice(0,key==='operator'?100:200);
if(['agent_trial','human_trial','development'].includes(instrumentParameters.get('kind')))$('instrument-kind').value=instrumentParameters.get('kind');
function choose(id){
  if(active && !record && !confirm('End the active run and choose another task?'))return;
  document.body.classList.remove('instrument-running');
  task=catalog.tasks.find(t=>t.id===id)||catalog.tasks[0];active=false;ready=false;record=null;
  frame.hidden=true;frame.removeAttribute('src');$('instrument-placeholder').hidden=false;
  $('instrument-title').textContent=task.name;$('instrument-category').textContent=task.category;
  $('instrument-brief').textContent=task.brief;$('instrument-result').hidden=true;
  $('instrument-start').disabled=!live||!available.includes(task.instrument);
  $('instrument-submit').disabled=true;$('instrument-export').disabled=true;
  $('instrument-feedback').textContent=live&&available.includes(task.instrument)?'Start a new run, then use the original instrument controls.':'This task is available through the local adapter. Follow Local setup below.';
  $('instrument-counter').textContent='No active run';clearInterval(timer);
  for(const id of ['instrument-operator','instrument-kind','instrument-assistance'])$(id).disabled=false;
  document.querySelectorAll('[data-instrument-task]').forEach(b=>{b.classList.toggle('active',b.dataset.instrumentTask===task.id);b.setAttribute('aria-pressed',String(b.dataset.instrumentTask===task.id));});
  const url=new URL(location.href);url.searchParams.set('task',task.id);history.replaceState(null,'',url);
}
function download(name,value,type='application/json'){
  const url=URL.createObjectURL(new Blob([typeof value==='string'?value:JSON.stringify(value,null,2)],{type}));
  const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function prompt(){return `Task: ${task.name}\n\n${task.brief}\n\nOperate only the visible scientific instrument interface with mouse and keyboard. Do not use developer tools, files, console, hidden state or APIs. The task page may include upstream tutorial hints; report this tutorial-assisted interface in results. When done, click Submit and check in the workbench. Do not reset the run.\n`;}
async function saveRecord(draft){
  if(backend==='local'){
    const response=await fetch('./api/labos/records',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(draft)});
    const result=await response.json();if(!response.ok)throw new Error(result.error||'Could not save record');return result;
  }
  const subtasks=[...(draft.upstream.subtasks||[]),...(draft.adapter_checks||[])];
  const passed=task.required.filter(id=>subtasks.some(s=>s.subtask_id===id&&s.success===true));
  if(task.required.some(id=>!subtasks.some(s=>s.subtask_id===id)))throw new Error('Incomplete upstream subtask results');
  const saved={...draft,evaluation:{source:'LabOSBench frontend subtask checker',required:task.required,passed,
    success:passed.length===task.required.length,upstream_scope_success:draft.upstream.success===true,
    verification:'Browser-reported checker output; not an independent replay verification'}};
  try{localStorage.setItem('skydive-lab.last-instrument-run',JSON.stringify(saved));}catch{}
  return {saved:'Browser record · export to keep a copy',record:saved};
}
$('instrument-prompt').onclick=()=>download(task.id+'.txt',prompt(),'text/plain');
$('instrument-start').onclick=()=>{
  if(active&&!record&&!confirm('Replace the active run? Export a submitted run first to keep it.'))return;
  document.body.classList.add('instrument-running');
  run=crypto.randomUUID();record=null;active=true;ready=false;started=Date.now();documentSessions=[];eventStream=new Map();
  $('instrument-operator').disabled=true;$('instrument-kind').disabled=true;$('instrument-assistance').disabled=true;
  frame.src=`./static/simulator/${task.path}?skydive_run=${encodeURIComponent(run)}`;
  frame.hidden=false;$('instrument-placeholder').hidden=true;$('instrument-result').hidden=true;
  $('instrument-submit').disabled=true;$('instrument-export').disabled=true;
  $('instrument-feedback').textContent='Loading the original instrument and checker…';
  clearInterval(timer);timer=setInterval(()=>{$('instrument-counter').textContent=`${Math.floor((Date.now()-started)/1000)} s elapsed`;},1000);
};
$('instrument-submit').onclick=()=>{
  if(!active||!ready||record)return;
  $('instrument-submit').disabled=true;
  frame.contentWindow.postMessage({type:'submit',run,grader:task.grader,adapter_version:task.adapter_version},location.origin);
};
$('instrument-export').onclick=()=>{if(record)download(`${task.id}-${run}.json`,record);};
window.addEventListener('message',async event=>{
  if(event.source!==frame.contentWindow||event.origin!==location.origin||event.data?.source!=='skydive-lab-frame'||event.data.run!==run||!active)return;
  const data=event.data;
  if(data.type==='activity'&&data.event&&data.document_id){
    const key=`${data.document_id}/${data.event_index}`;
    if(!eventStream.has(key))eventStream.set(key,{...data.event,document_id:data.document_id,at_run_s:Math.round((Date.now()-started)/10)/100});
  }
  if(data.type==='ready'){
    if(data.document_id&&!documentSessions.some(x=>x.document_id===data.document_id))documentSessions.push({document_id:data.document_id,ready_at_wall_s:Math.round((Date.now()-started)/10)/100});
    if(data.grader!==task.grader){$('instrument-feedback').textContent='Unexpected upstream checker. Start a fresh run.';return;}
    ready=true;$('instrument-submit').disabled=false;$('instrument-feedback').textContent='Original interface ready. Operate the instrument, then submit.';
  }
  if(data.type==='error'){$('instrument-feedback').textContent=data.error;$('instrument-submit').disabled=false;}
  if(data.type!=='result'||record)return;
  clearInterval(timer);
  const draft={schema:'skydive-lab.instrument-run.v1',project:'LabOSBench',upstream_commit:catalog.upstream_commit,
    task_id:task.id,instrument:task.instrument,run_id:run,started_at:new Date(started).toISOString(),
    wall_s:Math.round((Date.now()-started)/10)/100,
    metadata:{operator:$('instrument-operator').value,trial_kind:$('instrument-kind').value,assistance:$('instrument-assistance').value,
      interface:'Original browser controls with upstream tutorial hints',official_skydive:false},
    task_revision:task.revision||'original-scope-v1',adapter_version:task.adapter_version||null,
    adapter_checks:data.adapter_checks||[],logging_version:'cross-document-v2',document_sessions:documentSessions,events:eventStream.size?[...eventStream.values()]:data.events,upstream:data.upstream};
  try{
    const result=await saveRecord(draft);
    record=result.record;$('instrument-export').disabled=false;
    const e=record.evaluation;const panel=$('instrument-result');panel.replaceChildren();panel.hidden=false;
    const title=document.createElement('h3');title.textContent=e.success?'Task checks passed':'Task incomplete';panel.append(title);
    const summary=document.createElement('p');summary.textContent=`${e.passed.length} / ${e.required.length} declared task checks · ${record.wall_s} s · ${record.events.length} recorded input events`;panel.append(summary);
    const checks=document.createElement('div');checks.className='instrument-checks';
    for(const id of e.required){const c=document.createElement('span');c.textContent=`${id} ${e.passed.includes(id)?'Passed':'Incomplete'}`;c.className=e.passed.includes(id)?'passed':'';checks.append(c);}panel.append(checks);
    if(result.download_url){const a=document.createElement('a');a.className='text-link';a.href=result.download_url;a.download=result.saved;a.textContent='Download saved record';panel.append(a);}
    $('instrument-feedback').textContent=`${result.saved}. Export the JSON to share this run.`;
    $('instrument-counter').textContent=`${record.wall_s} s · submitted`;
  }catch(error){record={...draft,save_error:error.message};$('instrument-export').disabled=false;$('instrument-feedback').textContent=`Local save failed: ${error.message}. Export the raw record to keep it.`;}
  $('instrument-operator').disabled=false;$('instrument-kind').disabled=false;$('instrument-assistance').disabled=false;
});
try{
  const response=await fetch('./instruments.json',{cache:'no-store'});if(!response.ok)throw new Error('Task catalog unavailable');catalog=await response.json();
  try{const r=await fetch('./api/labos/status');if(r.ok){const s=await r.json();live=s.project==='LabOSBench'&&s.commit===catalog.upstream_commit;available=s.instruments||[];if(live)backend='local';}}catch{}
  if(!live)try{const r=await fetch('./instrument-runtime.json');if(r.ok){const s=await r.json();live=s.upstream_commit===catalog.upstream_commit;available=s.instruments||[];if(live)backend='static';}}catch{}
  $('instrument-connection').textContent=live?`${backend==='local'?'Local adapter connected':'Browser instruments ready'} · ${available.length} instrument families available`:'Task directory · Start the local adapter for live instruments';
  for(const family of [...new Set(catalog.tasks.map(x=>x.instrument))]){
    const group=document.createElement('section');group.className='instrument-family';
    const heading=document.createElement('h3');heading.className='family-code';heading.textContent=family.toUpperCase();
    const workflows=document.createElement('div');workflows.className='family-workflows';
    for(const task of catalog.tasks.filter(x=>x.instrument===family)){
      const b=document.createElement('button');b.className='instrument-task';b.dataset.instrumentTask=task.id;
      const name=document.createElement('strong');name.textContent=task.name;
      const label=document.createElement('small');label.textContent=`${task.required.length} checks · ${available.includes(task.instrument)?'Ready to run':'Local setup'}`;
      b.append(name,label);b.onclick=()=>choose(task.id);workflows.append(b);
    }
    group.append(heading,workflows);$('instrument-picker').append(group);
  }
  choose(new URLSearchParams(location.search).get('task'));
}catch(error){$('instrument-connection').textContent=error.message;}
