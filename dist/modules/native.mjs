const nativeParameters=new URL(location.href).searchParams;document.body.classList.toggle('native-focus',nativeParameters.get('view')==='focus');
const pipette=document.body.dataset.nativeTask==='pipette';
const transfer=document.body.dataset.nativeTask==='tube_transfer';
const unscrew=document.body.dataset.nativeTask==='screw_loosen';
const apiPrefix=pipette?'pipette/':transfer?'transfer/':unscrew?'unscrew/':'';
const $ = id => document.getElementById(id);
let live = false, busy = false, state, reference;
function refreshFrame(){if(live&&$('native-frame').complete)$('native-frame').src=`./api/${apiPrefix}frame.png?t=${Date.now()}`;}
function render(s) {
  state = s;
  if(!live) $('native-seed').value=s.seed;
  if((transfer||unscrew)&&s.instruction)$('native-goal').textContent=s.instruction;
  $('native-time').textContent = `${s.sim_s} s`;
  $('native-actions').textContent = `${s.actions} / ${s.budget}`;
  $('native-result').textContent = s.sealed ? (s.native_success ? 'Passed' : 'Target not reached') : 'Not submitted';
  $('native-result').textContent += live ? '' : reference?.metadata?.trial_kind==='development'?' · reference controller':' · agent trial';
  $('native-skills').querySelectorAll('button').forEach(b => b.disabled = !live || busy || s.sealed);
  $('native-reset').disabled = !live || busy;
  $('native-seed').disabled = !live || busy;
  $('native-export').disabled = busy;
  $('native-history').replaceChildren(...s.history.map(e => {
    const item = document.createElement('li');
    item.textContent = `${e.after_sim_s.toFixed(3)} s · ${e.action.replaceAll('_', ' ')}`;
    return item;
  }));
  if (live) $('native-frame').src = `./api/${apiPrefix}frame.png?t=${Date.now()}`;
}
async function request(route, body) {
  const r = await fetch(`./api/${apiPrefix}${route}`, body ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {cache:'no-store'});
  if (!r.ok) { const data = await r.json().catch(() => ({})); throw new Error(data.error || `Request failed (${r.status})`); }
  return r.json();
}
async function act(route, body) {
  if (!live || busy) return;
  busy = true; render(state); const frameTimer=setInterval(refreshFrame,70); $('native-feedback').textContent = 'Running in the original simulator…';
  try { state = await request(route, body); $('native-feedback').textContent = state.sealed ? `Submitted. ${state.native_success ? 'Original task grader passed.' : 'Target not reached.'}` : 'Action completed. Inspect the updated camera.'; }
  catch (e) { $('native-feedback').textContent = e.message; try { state = await request('state'); } catch {} }
  finally { clearInterval(frameTimer); busy = false; render(state); }
}
document.querySelectorAll('[data-skill]').forEach(b => b.onclick = () => act('action', {action:b.dataset.skill}));
$('native-reset').onclick = () => {
  if (!state.actions || state.sealed || confirm('Replace the current run? Export it first to keep a copy.')) act('reset',{seed:Number($('native-seed').value)});
};
$('native-export').onclick = async () => {
  try {
    const data = live ? await request('export') : reference;
    if (!data) throw new Error('Reference record could not be loaded. Reload the page.');
    const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}));
    const a = document.createElement('a'); a.href=url; a.download=`autobio-${live?'run':'agent'}-seed${data.seed}.json`; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
  } catch(e) { $('native-feedback').textContent=e.message; }
};
try {
  const s = await request('state');
  if (s.project !== 'AutoBio'||s.task!==(pipette?'pipette':transfer?'tube_transfer':unscrew?'screw_loosen':'thermal_cycler_close')) throw new Error('No AutoBio server');
  live = true; $('mode').textContent = 'Live native environment';
  $('reference-video').hidden = true; $('native-frame').hidden = false;
  $('connection').textContent = 'Connected to the local MuJoCo server. Every action updates the original scene.';
  $('native-export').textContent = 'Export current run'; $('native-seed').value=s.seed; render(s);
} catch {
  $('mode').textContent='Skydive command replay'; $('connection').textContent = unscrew?'Motion replay of logged Skydive commands · 2× simulation speed · agent waiting omitted. Start the local server for new actions.':'Motion replay of logged commands · Agent waiting omitted. Start the local server for new actions.';
  try { const r = await fetch(pipette?'./records/skydive-autobio-pipette-seed17.json':transfer?'./records/prospective-tube-transfer-seed101.json':unscrew?'./records/prospective-cap-removal-seed101.json':'./records/skydive-autobio-thermal-seed17.json'); if(!r.ok) throw new Error(); reference=await r.json(); render(reference); }
  catch { $('native-feedback').textContent='Reference record unavailable. Reload to try again.'; }
}

$('runtime-notice').hidden=live;document.body.classList.toggle('offline-runtime',!live);
