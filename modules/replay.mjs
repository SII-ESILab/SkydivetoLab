import {LabSession,replay} from './engine-registry.mjs';
import {benchSVG,chartSVG} from './bench.mjs';
import {t,getLanguage} from './i18n.mjs';
import {calibrationChartSVG} from './calibration-replay-chart.mjs';
const $=id=>document.getElementById(id);
let run,states=[],index=0,time=0,total=0,playing=false,lastFrame=0;
function render(){
 const current=states[index],s=current.state,action=current.entry?.action;
 const zh=getLanguage()==='zh';
 $('replay-bench').innerHTML=benchSVG(s,action?.well||action?.to||'A1').replaceAll('role="button"','role="presentation"').replaceAll('tabindex="0"','');
 $('replay-chart').innerHTML=s.task==='calibration'?calibrationChartSVG(s):chartSVG(s.readings.filter(r=>r.current!==false));
 $('replay-counter').textContent=`${index} / ${states.length-1} actions · ${time.toFixed(1)} / ${total} s simulated`;
 $('replay-action').textContent=current.entry?.receipt.message||t('Initial laboratory state.');
 $('replay-readings').textContent=s.readings.map(r=>`${r.well}: ${r.absorbance===null?r.status:r.absorbance.toFixed(4)+' AU'}${r.current===false?' · STALE':''}`).join(' · ')||t('No recorded readings yet.');
 $('replay-result').classList.toggle('incomplete',!s.result?.success);
 $('replay-result').textContent=s.sealed?(s.result.success?t('Recorded task passed.'):t('Recorded task incomplete.')):
    run.attempt_status==='unsubmitted'?t('Unsubmitted attempt: no submitted check result.'):
    t('Replay in progress; the recorded final result is shown only at submission.');
 if(s.sealed&&s.result.checks)$('replay-result').textContent+=' '+s.result.checks.map(c=>`${c.well}: ${c.actual_um} µM, ${c.volume_ul} µL`).join(' · ');
 if(s.sealed&&s.result.calibration_checks){
  const names={reference_curve_fitted:'标准曲线已拟合',current_sample_reading:'当前样品读数有效',sample_within_reference_interval:'样品处于标准区间',concentration_within_tolerance:'浓度误差达标',reader_ready:'仪器就绪'};
  $('replay-result').textContent+=(zh?` 提交 ${s.result.submitted_um.toFixed(2)} µM；实际 ${s.result.actual_um.toFixed(2)} µM；相对误差 ${(100*s.result.relative_error).toFixed(2)}%。 `:` Submitted ${s.result.submitted_um.toFixed(2)} µM; actual ${s.result.actual_um.toFixed(2)} µM; relative error ${(100*s.result.relative_error).toFixed(2)}%. `)+Object.entries(s.result.calibration_checks).map(([name,passed])=>(zh?names[name]:name.replaceAll('_',' '))+': '+(zh?(passed?'通过':'未通过'):(passed?'pass':'fail'))).join(' · ');
 }
 if(s.calibration)$('replay-readings').textContent+=` · Fitted A = ${s.calibration.intercept.toFixed(6)} + ${s.calibration.slope.toFixed(6)} × C; ${s.calibration.n} reference readings.`;
 if(run.task==='calibration'){
  const scene=$('replay-bench').parentElement;
  if($('replay-chart').parentElement!==scene)scene.append($('replay-chart'));
  const counts=Object.keys(s.standards).map(well=>well+' × '+s.readings.filter(r=>r.well===well&&r.status==='VALID').length).join(' · ');
  const sample=s.readings.filter(r=>/^A/.test(r.well)).at(-1);
  const parts=[(zh?'标准测量次数：':'Reference reading counts: ')+counts];
  if(sample)parts.push(`${sample.well}: ${sample.absorbance===null?sample.status:sample.absorbance.toFixed(4)+' AU'}${sample.current===false?' · STALE':''}`);
  if(s.calibration)parts.push(`Fitted A = ${s.calibration.intercept.toFixed(6)} + ${s.calibration.slope.toFixed(6)} × C; n=${s.calibration.n}.`);
  $('replay-readings').textContent=parts.join(' ');
  $('replay-audit').href='https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/evaluation/CALIBRATION_TASK.md';
  $('replay-audit').textContent=zh?'校准任务与判分说明':'Calibration task and grading scope';
 }
 if(['browser-serial-direct-cli-20261219-v3','browser-serial-plan-act-cli-20261219-v1'].includes(run.metadata?.cohort)){
  $('replay-audit').href='./research/serial-planning-comparison.json';
  $('replay-audit').textContent=zh?'规划对照与基础设施记录':'Planning comparison and infrastructure ledger';
 }
 if(['browser-serial-flex-direct-cli-20261219-v1','browser-serial-flex-plan-act-cli-20261219-v1'].includes(run.metadata?.cohort)){
  $('replay-audit').href='./research/serial-flex-planning-comparison.json';
  $('replay-audit').textContent=zh?'自适应规划对照与全部结果':'Adaptive planning comparison and all outcomes';
 }
 if(run.metadata?.trial_kind==='development'){
  $('replay-model').textContent=zh?'无模型调用（开发对照）':'No model calls (development)';
  $('replay-validation').textContent=t('Receipts and final result independently replayed.')+' '+(zh?'脚本开发对照；不属于 Agent 测评。':'Scripted development control; not an agent trial.');
  $('replay-scope').textContent=zh?'本开发对照从公开 JSON 重建，没有模型调用，不附带 Agent 屏幕录像。':'This scripted development control is reconstructed from public JSON, with no model calls or attached agent screen recording.';
 }
 $('replay-timeline').value=time;$('replay-prev').disabled=index===0;$('replay-next').disabled=index===states.length-1;
 $('replay-play').disabled=total===0;$('replay-play').textContent=t(playing?'Pause':'Play');
}
function stop(){playing=false;render();}
function seek(value){time=Math.max(0,Math.min(total,value));index=0;while(index+1<states.length&&states[index+1].state.simulation_s<=time)index++;render();}
function animate(now){
 if(!playing)return;
 const elapsed=Math.min(0.25,(now-lastFrame)/1000);lastFrame=now;
 seek(time+elapsed*Number($('replay-speed').value));
 if(time>=total){playing=false;render();return;}requestAnimationFrame(animate);
}
$('replay-play').onclick=()=>{if(playing){stop();return;}if(time>=total)seek(0);playing=true;lastFrame=performance.now();render();requestAnimationFrame(animate);};
$('replay-prev').onclick=()=>{playing=false;index=Math.max(0,index-1);time=states[index].state.simulation_s;render();};
$('replay-next').onclick=()=>{playing=false;index=Math.min(states.length-1,index+1);time=states[index].state.simulation_s;render();};
$('replay-timeline').oninput=event=>{playing=false;seek(Number(event.target.value));};
try{
 const file=new URLSearchParams(location.search).get('record')||'browser-20261218T235631-serial-r1-0c8675.json';
 if(!/^browser-[a-zA-Z0-9_-]+\.json$/.test(file))throw Error('Invalid public record filename');
 const response=await fetch('./records/'+file);if(!response.ok)throw Error('Public record unavailable');run=await response.json();
 if(!['skydive-lab/run-v1','skydive-lab/run-v2','skydive-lab/run-v3','skydive-lab/run-v4'].includes(run.schema))throw Error('Unsupported replay record');
 replay(run);
 const s=new LabSession(run.task,run.seed);states=[{state:s.observe(),entry:null}];
 for(const entry of run.actions){s.apply(entry.action);states.push({state:s.observe(),entry});}
 total=states.at(-1).state.simulation_s;
 $('replay-record').href='./records/'+file;$('replay-record').download=file;
 $('replay-version').textContent=run.trial_revision||run.version;$('replay-model').textContent=run.metadata?.model_id||'Not recorded';
 $('replay-actions').textContent=run.actions.length;$('replay-validation').textContent=t('Receipts and final result independently replayed.');
 $('replay-timeline').max=Math.max(1,total);$('replay-timeline').disabled=total===0;render();
 window.addEventListener('languagechange',render);
}catch(error){$('replay-counter').textContent='Replay unavailable: '+error.message;}
