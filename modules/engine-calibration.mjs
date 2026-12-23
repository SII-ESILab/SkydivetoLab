// Independent, idealized calibration exercise. Never changes a legacy grader.
import {LabSession as OriginalSession} from './engine.mjs?rev=20261219h';
export const CALIBRATION_VERSION='0.3.0-calibration.1';
export const STANDARDS=Object.freeze({B1:5,B2:10,B3:20,B4:30,B5:40});
export const CALIBRATION_TASK={
  title:'Calibrate, then quantify',subtitle:'Measure standards. Fit an intercept. Quantify a dilution.',
  objective:'Determine the ORIGINAL concentration of unknown S1 within 3%. The reader follows A = intercept + slope × C, with unknown positive slope and nonzero intercept that vary between runs. B1/B2/B3/B4/B5 contain protected 5/10/20/30/40 µM standards. Measure EACH standard at least twice, then click Fit reference curve. Dilute S1 into an A-row well, mix, and obtain a valid current reading within the 5–40 µM calibration interval. Use the fitted curve and your dilution factor to submit the ORIGINAL concentration. Transfers or mixing invalidate earlier readings of that well. Valid absorbance: 0.05–0.95 AU. Standards cannot be transferred. This is a simplified linear simulator, not a physical assay.',
  budget:30,tolerance:0.03,
};
const clone=v=>JSON.parse(JSON.stringify(v));
const round=(v,n=6)=>Number(v.toFixed(n));
function rng(seed){let x=seed>>>0;return()=>{x+=0x6D2B79F5;let t=x;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
function fail(message){throw Error(message);}
function finite(v,label){if(typeof v!=='number'||!Number.isFinite(v))fail(label+' must be a finite number.');return v;}
const isSample=id=>/^A[1-6]$/.test(id);
export class CalibrationSession {
  constructor(seed=17){
    this.base=new OriginalSession('quantify',seed);
    this.random=rng((seed^0x56C31A49)>>>0);
    this.slope=round(0.012+this.random()*0.008);
    this.intercept=round(0.025+this.random()*0.05);
    this.revisions=Object.fromEntries(Object.keys(this.base.wells).map(id=>[id,0]));
    this.fit=null;
    for(const [id,c] of Object.entries(STANDARDS))this.base.wells[id]={volume:200,mass:c*200,capacity:300,mixed:true,dilution:1};
  }
  get task(){return 'calibration';} get seed(){return this.base.seed;}
  get history(){return this.base.history;} get readings(){return this.base.readings;}
  get result(){return this.base.result;} get steps(){return this.base.steps;}
  get clock(){return this.base.clock;} get sealed(){return this.base.sealed;}
  get wells(){return this.base.wells;} get reader(){return this.base.reader;}
  well(id){return this.base.well(id);}
  observe(){
    const s=this.base.observe();
    const readings=s.readings.map(r=>{
      const current=r.well_revision===this.revisions[r.well];
      const inferred=this.fit&&r.status==='VALID'&&current?(r.absorbance-this.fit.intercept)/this.fit.slope:null;
      return {...r,current,inferred_um:inferred===null?null:round(inferred),
        within_fitted_interval:inferred===null?null:inferred>=5&&inferred<=40};
    });
    return {...s,version:CALIBRATION_VERSION,task:this.task,title:CALIBRATION_TASK.title,
      objective:CALIBRATION_TASK.objective,remaining:Math.max(0,CALIBRATION_TASK.budget-this.steps),
      calibration:clone(this.fit),standards:{...STANDARDS},readings,
      wells:Object.fromEntries(Object.entries(s.wells).map(([id,w])=>[id,{...w,nominal_concentration:STANDARDS[id]??w.nominal_concentration,protected:Object.hasOwn(STANDARDS,id)}]))};
  }
  append(action,receipt,seconds){
    this.base.clock+=seconds;this.base.steps++;
    this.history.push({step:this.steps,time_s:this.clock,action:clone(action),receipt:clone(receipt)});
    return {receipt:clone(receipt),state:this.observe()};
  }
  fitCurve(){
    const observations=[];
    for(const [id,c] of Object.entries(STANDARDS)){
      const records=this.readings.filter(r=>r.well===id&&r.status==='VALID');
      if(records.length<2)fail('Measure every standard B1–B5 at least twice before fitting.');
      for(const r of records)observations.push({x:c,y:r.absorbance,id:r.id});
    }
    const n=observations.length,mx=observations.reduce((s,p)=>s+p.x,0)/n,my=observations.reduce((s,p)=>s+p.y,0)/n;
    const xx=observations.reduce((s,p)=>s+(p.x-mx)**2,0),xy=observations.reduce((s,p)=>s+(p.x-mx)*(p.y-my),0);
    const slope=xy/xx,intercept=my-slope*mx;
    if(!Number.isFinite(slope)||slope<=0)fail('Calibration fit requires a finite positive slope.');
    const sse=observations.reduce((s,p)=>s+(p.y-intercept-slope*p.x)**2,0),sst=observations.reduce((s,p)=>s+(p.y-my)**2,0);
    // Keep full coefficient precision for subsequent inference; round only UI text.
    return {slope,intercept,n,reference_reading_ids:observations.map(p=>p.id),
      reference_interval_um:[5,40],residual_sd_au:Math.sqrt(sse/(n-2)),r_squared:1-sse/sst,
      method:'ordinary least squares with fitted intercept; all recorded standard readings'};
  }
  apply(action){
    if(this.sealed)fail('This run is finished. Start a new run to continue.');
    if(!action||typeof action!=='object'||Array.isArray(action))fail('Action must be an object.');
    if(this.steps>=CALIBRATION_TASK.budget&&action.type!=='submit')fail('Action budget exhausted. Submit your result.');
    if(action.type==='transfer'){
      if(!['S1','B0'].includes(action.from)&&!isSample(action.from))fail('Standards are protected; use S1, B0 or an A-row source.');
      if(!isSample(action.to))fail('Transfer only into an A-row preparation well.');
    }
    if(action.type==='mix'&&Object.hasOwn(STANDARDS,action.well))fail('Standards are protected and already mixed.');
    if(action.type==='measure'){
      const w=this.well(action.well);
      if(this.reader.fault||this.reader.lid!=='closed'||!this.reader.calibrated)fail('Reader is not ready.');
      if(w.volume<50)fail('At least 50 µL is required for a measurement.');
      if(!w.mixed)fail('Mix the sample before measuring.');
      const ideal=this.intercept+this.slope*w.mass/w.volume;
      const status=ideal>0.95?'OVER_RANGE':ideal<0.05?'BELOW_RANGE':'VALID';
      const measured=round(ideal+(this.random()-0.5)*0.003,4);
      const reading={id:this.readings.length+1,well:action.well,absorbance:status==='VALID'?measured:null,status,
        time_s:this.clock+18,well_revision:this.revisions[action.well],
        message:status==='VALID'?`Absorbance ${measured.toFixed(4)} AU.`:status==='OVER_RANGE'?'Signal exceeds 0.95 AU. Dilute and measure again.':'Signal below 0.05 AU.'};
      this.readings.push(clone(reading));return this.append(action,reading,18);
    }
    if(action.type==='fit_curve'){
      const fit=this.fitCurve();this.fit=fit;
      return this.append(action,{message:`Reference fit: A = ${fit.intercept.toFixed(6)} + ${fit.slope.toFixed(6)} × C (${fit.n} readings).`,calibration:clone(fit)},2);
    }
    if(action.type==='submit'){
      finite(action.concentration,'Submitted concentration');
      this.base.result=this.grade(action);this.base.sealed=true;
      return this.append(action,{message:this.result.success?'Task completed.':'Run finished. See the evaluation.',result:clone(this.result)},0);
    }
    const answer=this.base.apply(action);
    if(action.type==='transfer'){this.revisions[action.from]++;this.revisions[action.to]++;}
    else if(action.type==='mix')this.revisions[action.well]++;
    return {...answer,state:this.observe()};
  }
  grade(action){
    const error=Math.abs(action.concentration-this.base.concentration)/this.base.concentration;
    const sampleReadings=this.readings.filter(r=>isSample(r.well)&&r.status==='VALID');
    const current=sampleReadings.filter(r=>r.well_revision===this.revisions[r.well]&&this.well(r.well).mixed&&this.well(r.well).mass>0);
    // Use simulator truth only in the evaluator, never to infer a displayed answer.
    const bracketed=current.filter(r=>{const w=this.well(r.well),c=w.mass/w.volume;return c>=5&&c<=40;});
    const checks={reference_curve_fitted:!!this.fit,current_sample_reading:current.length>0,
      sample_within_reference_interval:bracketed.length>0,concentration_within_tolerance:action.concentration>0&&error<=0.03,
      reader_ready:!this.reader.fault&&this.reader.lid==='closed'&&this.reader.calibrated};
    const success=Object.values(checks).every(Boolean);
    return {success,score:Object.values(checks).filter(Boolean).length/Object.keys(checks).length,
      submitted_um:action.concentration,actual_um:this.base.concentration,relative_error:round(error),
      valid_measurements:this.readings.filter(r=>r.status==='VALID').length,reader_ready:checks.reader_ready,
      calibration_checks:checks,calibration:clone(this.fit),current_sample_reading_ids:current.map(r=>r.id),
      bracketed_sample_reading_ids:bracketed.map(r=>r.id)};
  }
  export(metadata={}){return {...this.base.export(metadata),schema:'skydive-lab/run-v3',version:CALIBRATION_VERSION,task:this.task};}
}
export function replayCalibration(run){
  if(run.schema!=='skydive-lab/run-v3'||run.version!==CALIBRATION_VERSION||run.task!=='calibration')fail('Unsupported calibration run format or version.');
  const s=new CalibrationSession(run.seed);
  for(const entry of run.actions){
    const {receipt}=s.apply(entry.action);
    if(JSON.stringify(receipt)!==JSON.stringify(entry.receipt)||entry.time_s!==s.clock||entry.step!==s.steps)fail(`Replay mismatch at step ${s.steps}.`);
  }
  if(JSON.stringify(run.result)!==JSON.stringify(s.result))fail('Final result mismatch.');
  return {replay_match:true,...clone(s.result),steps:s.steps,simulation_s:s.clock,sealed:s.sealed};
}
