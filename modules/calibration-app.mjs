import {CalibrationSession,CALIBRATION_TASK,STANDARDS,replayCalibration} from './engine-calibration.mjs';
import {benchSVG} from './bench.mjs';
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const params=new URLSearchParams(location.search);
const evaluationRun=/^[a-zA-Z0-9_-]{8,100}$/.test(params.get('eval_run')||'')?params.get('eval_run'):null;
let session,selected='A1',startedAt,metadata;
const ids=['S1','B0',...['A','B'].flatMap(row=>Array.from({length:6},(_,i)=>row+(i+1)))];
for(const name of ['from','to','well'])$(name).innerHTML=ids.filter(id=>name==='well'||name==='from'&&(['S1','B0'].includes(id)||/^A/.test(id))||name==='to'&&/^A/.test(id))
  .map(id=>`<option value="${id}">${id}${Object.hasOwn(STANDARDS,id)?' · '+STANDARDS[id]+' µM':id==='S1'?' · unknown':id==='B0'?' · buffer':''}</option>`).join('');
$('from').value='S1';$('to').value='A1';$('well').value='A1';
function feedback(message,error=false){$('feedback').textContent=message;$('feedback').classList.toggle('error',error);}
function record(){return session.export({...metadata,elapsed_wall_s:Number(((Date.now()-startedAt)/1000).toFixed(3))});}
function save(){
  if(evaluationRun)fetch('./api/browser-eval/'+encodeURIComponent(evaluationRun),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(record())})
    .then(r=>{if(!r.ok)throw Error();}).catch(()=>feedback('Evaluation recorder unavailable. This run has not been verified.',true));
  else try{localStorage.setItem('skydive-lab.calibration.v1',JSON.stringify(record()));}catch{}
}
function start(seed=Number($('seed').value)){
  try{session=new CalibrationSession(seed);}catch(e){feedback(e.message,true);return;}
  selected='A1';startedAt=Date.now();metadata={operator:'unassigned',interface:'browser-controls',assistance:'Built-in OLS fit with intercept and per-well inverse prediction',started_at:new Date().toISOString()};
  $('seed').value=seed;$('from').value='S1';$('to').value='A1';$('well').value='A1';$('volume').value=20;$('estimate').value='';
  if(evaluationRun){$('new-run').disabled=true;$('seed').disabled=true;}
  const url=new URL(location);url.searchParams.set('seed',seed);history.replaceState(null,'',url);
  feedback('New run. Measure the five reference standards, then fit the curve.');render();save();
}
function curveSVG(s){
  const valid=s.readings.filter(r=>Object.hasOwn(STANDARDS,r.well)&&r.status==='VALID');
  const x=c=>45+c/45*540,y=a=>180-a*160;
  const grid=[0,0.5,1].map(a=>`<path d="M45 ${y(a)}H590" stroke="#e1e8f0"/><text x="35" y="${y(a)+4}" text-anchor="end" font-size="11" fill="#63758a">${a}</text>`).join('');
  const ticks=[0,10,20,30,40].map(c=>`<text x="${x(c)}" y="198" text-anchor="middle" font-size="11" fill="#63758a">${c}</text>`).join('');
  const line=s.calibration?`<path d="M${x(5)} ${y(s.calibration.intercept+s.calibration.slope*5)}L${x(40)} ${y(s.calibration.intercept+s.calibration.slope*40)}" stroke="#278d7a" stroke-width="2"/>`:'';
  const dots=valid.map(r=>`<circle cx="${x(STANDARDS[r.well])}" cy="${y(r.absorbance)}" r="3" fill="#1260cf" opacity=".65"/>`).join('');
  return `<svg viewBox="0 0 640 225" role="img" aria-label="Reference concentration in micromolar versus measured absorbance; fitted line includes intercept">${grid}${ticks}${line}${dots}<text x="315" y="220" text-anchor="middle" font-size="11" fill="#63758a">Reference concentration (µM)</text><text x="10" y="12" font-size="11" fill="#63758a">Absorbance (AU)</text></svg>`;
}
function render(){
  const s=session.observe();$('task-title').textContent=CALIBRATION_TASK.title;$('task-brief').textContent=CALIBRATION_TASK.objective;
  $('steps').textContent=s.steps;$('sim-time').textContent=s.simulation_s;$('budget').textContent=`${s.remaining} actions left`;
  $('run-status').textContent=s.sealed?(s.result.success?'Completed':'Finished'):'Ready';$('device-label').textContent='READER READY';
  $('bench').innerHTML=benchSVG(s,selected);$('chart').innerHTML=curveSVG(s);
  $('reference-counts').textContent=Object.keys(STANDARDS).map(id=>id+': '+s.readings.filter(r=>r.well===id&&r.status==='VALID').length+'/2').join(' · ');
  const f=s.calibration;
  $('fit-summary').textContent=f?`A = ${f.intercept.toFixed(6)} + ${f.slope.toFixed(6)} × C; n=${f.n}; residual SD ${f.residual_sd_au.toFixed(5)} AU; R² ${f.r_squared.toFixed(5)}. Fit coefficients are measured estimates.`:'No fit. Measure B1–B5 at least twice.';
  $('readings').innerHTML=s.readings.length?s.readings.slice().reverse().map(r=>`<div class="reading"><b>${esc(r.well)}</b><span class="value">${r.absorbance===null?esc(r.message):r.absorbance.toFixed(4)+' AU'}${r.inferred_um===null||!/^A/.test(r.well)?'':` · fitted ${r.inferred_um.toFixed(3)} µM${r.within_fitted_interval?'':' (outside reference interval)'}`}</span><span class="range ${r.status==='VALID'&&r.current?'valid':''}">${!r.current?'STALE':r.status.replaceAll('_',' ')}</span></div>`).join(''):'<p class="empty">Your measurements will appear here.</p>';
  const w=s.wells[selected];$('well-info').textContent=`${selected}: ${w.volume} µL · ${w.mixed?'mixed':'not mixed'}${w.protected?' · protected standard '+w.nominal_concentration+' µM':''}`;
  $('log-count').textContent=`${s.steps} recorded actions`;$('events').innerHTML=session.history.map(e=>`<li><b>${e.time_s}s</b> · ${esc(e.receipt.message||e.action.type)}</li>`).join('');
  $('evaluation').hidden=!s.sealed;
  if(s.sealed){const r=s.result;$('evaluation').classList.toggle('failed',!r.success);$('evaluation').innerHTML=`<h4>${r.success?'Experiment completed.':'Experiment finished — target not reached.'}</h4><p>Submitted: ${r.submitted_um.toFixed(2)} µM · Actual: ${r.actual_um.toFixed(2)} µM · Error: ${(r.relative_error*100).toFixed(2)}%</p><p>${Object.entries(r.calibration_checks).map(([k,v])=>esc(k.replaceAll('_',' '))+': '+(v?'pass':'fail')).join(' · ')}</p><p>${s.steps} actions · ${s.simulation_s} s simulated. Export the run to replay and verify it.</p>`;}
  document.querySelectorAll('.controls button,.controls input,.controls select').forEach(el=>{el.disabled=s.sealed;});
  for(const element of document.querySelectorAll('#bench [data-well]')){const select=()=>{selected=element.dataset.well;if(ids.includes(selected))$('well').value=selected;render();};element.addEventListener('click',select);element.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}});}
}
function act(action){try{const {receipt}=session.apply(action);feedback(receipt.message||'Action completed.');render();save();window.dispatchEvent(new CustomEvent('skydive-lab-action',{detail:{action,step:session.steps}}));}catch(e){feedback(e.message,true);}}
$('transfer').onclick=()=>act({type:'transfer',from:$('from').value,to:$('to').value,volume:Number($('volume').value)});
$('mix').onclick=()=>act({type:'mix',well:$('well').value});$('measure').onclick=()=>act({type:'measure',well:$('well').value});
$('fit-curve').onclick=()=>act({type:'fit_curve'});$('well').onchange=()=>{selected=$('well').value;render();};
$('submit').onclick=()=>{if(!$('estimate').value.trim()){feedback('Enter the original concentration before submitting.',true);return;}act({type:'submit',concentration:Number($('estimate').value)});};
$('new-run').onclick=()=>{if(!session.steps||session.sealed||confirm('Start a new run? Export the current run first if you want to keep it.'))start();};
$('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(record(),null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`skydive-lab-calibration-seed${session.seed}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
let restored=false;
try{const run=JSON.parse(localStorage.getItem('skydive-lab.calibration.v1'));if(!evaluationRun&&run&&(!params.has('seed')||run.seed===Number(params.get('seed')))&&!params.has('fresh')){replayCalibration(run);session=new CalibrationSession(run.seed);for(const e of run.actions)session.apply(e.action);metadata=run.metadata;startedAt=Date.now()-(metadata.elapsed_wall_s||0)*1000;$('seed').value=run.seed;feedback('Previous calibration run restored.');render();restored=true;}}catch{}
if(!restored)start(params.has('seed')?Number(params.get('seed')):17);
