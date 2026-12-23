import {t} from './i18n.mjs';
const $=id=>document.getElementById(id);
const parameters=new URL(location.href).searchParams;document.body.classList.toggle('locked-trial',parameters.get('trial')==='1');document.body.classList.toggle('focus-task',parameters.get('view')==='focus');
if(parameters.get('operator'))$('robot-operator').value=parameters.get('operator').slice(0,100);
if(['agent_trial','human_trial'].includes(parameters.get('kind')))$('robot-kind').value=parameters.get('kind');
const labels={approach_object:'Approach object',descend:'Lower gripper',grasp:'Grasp object',lift:'Lift object',move_target:'Move above target',lower_target:'Lower onto target',release:'Release object',retreat:'Withdraw gripper',open_door:'Open balance door',close_door:'Close balance door',tare:'Press tare',submit:'Submit run',x_plus:'X +20 mm',x_minus:'X −20 mm',y_plus:'Y +20 mm',y_minus:'Y −20 mm',z_plus:'Z +20 mm',z_minus:'Z −20 mm',open_gripper:'Open gripper',close_gripper:'Close gripper'};
let tasks=[],task,state,record,live=false,busy=false,frameTimer,mode=parameters.get('control')==='direct'?'direct':'skills',wallBase=0,wallSince=performance.now();
const assistance=()=>mode==='direct'?'Cartesian direction steps; proximity-gated grasp weld':'high-level skills; proximity-gated grasp weld';
const el=(tag,text,cls)=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;return e;};
async function api(route,body){const r=await fetch(`./api/ports/${route}`,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});const data=await r.json();if(!r.ok)throw new Error(data.error||'Request failed');return data;}
function refreshFrame(){if(live){$('robot-frame').src=`./api/ports/frame.jpg?t=${Date.now()}`;$('robot-top-frame').src=`./api/ports/frame.jpg?view=top&t=${Date.now()}`;}}
function remember(s){state=s;wallBase=s.wall_s;wallSince=performance.now();}
function clock(){if(!state)return;const wall=wallBase+(state.sealed?0:(performance.now()-wallSince)/1000);$('robot-wall').textContent=`${wall.toFixed(1)} s`;}
setInterval(clock,100);
function controls(){
  const skills=['approach_object','descend','grasp','lift','move_target','lower_target','release','retreat'];
  if(task.id==='labimus-balance')skills.unshift('open_door','close_door','tare');
  $('robot-skills').replaceChildren(...skills.map(name=>{const b=el('button',labels[name]);b.dataset.skill=name;b.onclick=()=>act(name);return b;}));
  $('robot-directions').replaceChildren(...['x_minus','x_plus','y_minus','y_plus','z_minus','z_plus'].map(name=>{const b=el('button',`${name[0].toUpperCase()} ${name.endsWith('plus')?'+':'−'}`,`direction-button axis-${name[0]}`);b.dataset.skill=name;b.onclick=()=>act(name);return b;}));
  $('robot-gripper').replaceChildren(...['open_gripper','close_gripper'].map(name=>{const b=el('button',labels[name]);b.onclick=()=>act(name);return b;}));
  $('robot-jogs').replaceChildren(...['x_minus','x_plus','y_minus','y_plus','z_minus','z_plus'].map(name=>{const b=el('button',labels[name]);b.onclick=()=>act(name);return b;}));
}
function render(){
  if(!state)return;
  $('robot-direct').hidden=mode!=='direct';$('robot-skill-panel').hidden=mode==='direct';document.querySelector('.robot-jog').hidden=mode==='direct';
  for(const x of ['direct','skills']){$(`mode-${x}`).classList.toggle('active',mode===x);$(`mode-${x}`).setAttribute('aria-pressed',String(mode===x));$(`mode-${x}`).disabled=busy||(!live&&task.id==='labutopia-transport'&&x==='direct');}
  $('robot-command-count').textContent=state.history.filter(x=>x.action!=='submit').length;
  $('robot-grip-status').textContent=state.grasped?'Holding':(state.gripper_open===false?'Closed':'Open');
  $('robot-last-action').textContent=state.sealed?(state.success?'Task passed':'Task incomplete'):(busy?'Executing movement…':(state.history.at(-1)?.label||'Observe → decide → act'));$('robot-last-action').classList.toggle('task-passed',state.sealed&&state.success);
  $('robot-task-note').hidden=task.id!=='labimus-balance';$('robot-title').textContent=task.name;$('robot-goal').textContent=task.goal;$('robot-project').textContent=task.project;$('robot-source').href=task.source;
  $('robot-time').textContent=`${state.sim_s} s simulated`;$('robot-actions').textContent=`${state.actions} / ${state.budget} actions`;
  $('robot-outcome').textContent=state.sealed?(state.success?'Task passed':'Task incomplete'):'Not submitted';
  $('robot-checks').replaceChildren(...state.checks.map(c=>{const row=el('div','',c.passed?'robot-check passed':'robot-check');const text=el('span',c.label);row.append(el('b',c.passed?'✓':'○'),text);if(c.value!==undefined)row.append(el('small',`${c.value} ${c.unit||''}`));return row;}));
  $('robot-history').replaceChildren(...state.history.map(e=>{const li=el('li','');li.append(el('span',`${e.after_sim_s.toFixed(2)} s · `),el('span',e.label||labels[e.action]||e.action));if(e.error)li.append(el('span',` · ${t(e.error)}`,'record-fail'));return li;}));
  document.querySelectorAll('#robot-skills button,#robot-jogs button,#robot-directions button,#robot-gripper button,#robot-submit').forEach(b=>b.disabled=!live||busy||state.sealed);
  for(const id of ['robot-reset','robot-seed'])$(id).disabled=!live||busy;
  for(const id of ['robot-operator','robot-kind'])$(id).disabled=!live||busy||state.actions>0;
  $('robot-export').disabled=busy;$('robot-stop').disabled=!live||!busy;$('robot-step').disabled=busy||state.sealed;clock();
  document.querySelectorAll('[data-robot-task]').forEach(b=>{b.classList.toggle('active',b.dataset.robotTask===task.id);b.disabled=busy;b.setAttribute('aria-pressed',String(b.dataset.robotTask===task.id));});
}
async function choose(id){
  if(busy)return;
  const next=tasks.find(x=>x.id===id)||tasks[0];
  if(live&&state?.actions&&!state.sealed&&!confirm(t('Replace the current run? Export it first to keep a copy.')))return;
  task=next;const nextUrl=new URL(location.href);nextUrl.searchParams.set('task',task.id);history.replaceState(null,'',nextUrl);controls();
  if(live)await newRun();
  else{
    const transport=task.id==='labutopia-transport',agent=task.id==='labutopia-pick'||transport;
    if(transport)mode='skills';const direct=mode==='direct';
    const recordUrl=transport?'./records/skydive-beaker-transport-seed17.json':agent?(direct?'./records/skydive-direct-pick-seed17.json':'./records/skydive-labutopia-pick-seed17.json'):task.record;
    record=await (await fetch(recordUrl)).json();remember(record);
    $('robot-video').src=transport?'./media/beaker-transport-preview.mp4':agent?(direct?'./media/bottle-pickup-preview.mp4':'./media/skydive-labutopia-pick-seed17.mp4'):'./media/balance-reference-preview.mp4';
    $('robot-mode').textContent=agent?(transport||direct?'Skydive command replay':'Recorded Skydive trial'):'2× reference preview · Partial workflow';
    $('robot-export').textContent=agent?'Download agent record':'Download reference record';
    if(transport||direct)$('robot-video').poster=transport?'./media/beaker-transport-preview.jpg':'./media/bottle-pickup-preview.jpg';else $('robot-video').removeAttribute('poster');
    $('robot-original').hidden=false;$('robot-original').href=transport?'./media/skydive-beaker-transport-seed17-1x.mp4':agent?(direct?'./media/skydive-direct-pick-seed17-1x.mp4':'./media/skydive-labutopia-pick-seed17.mp4'):task.video;
    render();if(transport)$('mode-direct').disabled=true;
  }
}
async function newRun(){
  if(busy)return;busy=true;render();$('robot-feedback').textContent='Starting a new simulation…';
  try{remember(await api('reset',{task:task.id,seed:Number($('robot-seed').value),control_mode:mode}));remember(await api('metadata',{metadata:{operator:$('robot-operator').value.trim()||'Unassigned',trial_kind:$('robot-kind').value,assistance:assistance()}}));$('robot-feedback').textContent='Ready. Inspect the camera and choose a skill.';refreshFrame();}
  catch(e){$('robot-feedback').textContent=e.message;}finally{busy=false;render();}
}
async function act(action){
  if(!live||busy)return;busy=true;render();$('robot-feedback').textContent='Robot is moving…';
  frameTimer=setInterval(refreshFrame,140);
  try{if(!state.actions)await api('metadata',{metadata:{operator:$('robot-operator').value.trim()||'Unassigned',trial_kind:$('robot-kind').value,assistance:assistance()}});const s=await api('action',{action,step_mm:Number($('robot-step').value)});remember(s);$('robot-feedback').textContent=state.sealed?(state.success?'Task passed':'Task incomplete'):(s.history.at(-1)?.error||'Action completed. Inspect the camera.');}
  catch(e){$('robot-feedback').textContent=e.message;}finally{clearInterval(frameTimer);busy=false;render();refreshFrame();}
}
$('robot-reset').onclick=()=>{if(!state.actions||state.sealed||confirm(t('Replace the current run? Export it first to keep a copy.')))newRun();};
$('robot-submit').onclick=()=>act('submit');
$('robot-stop').onclick=async()=>{try{await api('stop',{});$('robot-feedback').textContent='Motion stopped';}catch(e){$('robot-feedback').textContent=e.message;}};
for(const x of ['direct','skills'])$(`mode-${x}`).onclick=async()=>{if(x===mode||busy)return;if(state.actions&&!state.sealed&&!confirm(t('Changing control mode starts a new run. Export this run first.')))return;mode=x;const u=new URL(location.href);u.searchParams.set('control',mode);history.replaceState(null,'',u);if(live)await newRun();else await choose(task.id);};
$('robot-export').onclick=async()=>{try{const data=live?await api('export'):record;const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=el('a','');a.href=url;a.download=`${task.id}-${data.run_id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){$('robot-feedback').textContent=e.message;}};
try{
  tasks=(await (await fetch('./robots.json')).json()).tasks;
  $('robot-picker').replaceChildren(...tasks.map(x=>{const b=el('button','','robot-task-card');b.dataset.robotTask=x.id;b.append(el('span',x.project,'project-category'),el('strong',x.name),el('small','MuJoCo task port'));b.onclick=()=>choose(x.id);return b;}));
  try{const s=await api('state');if(s.schema!=='skydive-lab.task-port.v1')throw new Error();remember(s);live=true;}catch{}
  $('runtime-notice').hidden=live;document.body.classList.toggle('offline-runtime',!live);
  const desired=new URL(location.href).searchParams.get('task');
  task=tasks.find(x=>x.id===(live?state.task:desired))||tasks[0];controls();
  if(live&&desired&&desired!==task.id&&tasks.some(x=>x.id===desired))await choose(desired);
  if(live){if(parameters.get('control')==='direct'&&state.control_mode!=='direct'&&(!state.actions||state.sealed))await newRun();else mode=state.control_mode||'skills';}
  if(live){$('robot-mode').textContent='Live simulation';$('robot-top-view').hidden=false;$('robot-camera-hud').hidden=false;$('robot-video').hidden=true;$('robot-frame').hidden=false;$('robot-export').textContent='Export current run';$('robot-connection').textContent='Connected · Live robot simulation';$('robot-seed').value=state.seed;render();refreshFrame();}
  else{$('robot-connection').textContent='Recorded replay · Start the local server for a new run.';await choose(task.id);}
}catch(e){$('robot-connection').textContent=`Could not load robot task: ${e.message}`;}
window.addEventListener('languagechange',()=>render());
