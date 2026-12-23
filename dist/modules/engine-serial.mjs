// New task revision. The original v0.1.0 engine and its grades remain intact.
import {LabSession as OriginalSession} from './engine.mjs?rev=20261219h';
export const SERIAL_VERSION='0.2.0-serial.1';
export const SERIAL_TASK={
  title:'Serial dilution v2',subtitle:'Follow the chain. Measure the final preparations.',
  objective:'Starting from S1 (80 µM), prepare A1 at 40 µM, A2 at 20 µM and A3 at 10 µM (±3%). Retain at least 100 µL in each well. Use only these transfer routes: S1 → A1, A1 → A2, A2 → A3, and buffer B0 → A1/A2/A3. Use all three chain links; any other transfer fails the route check. Mix before transferring sample. Obtain a valid reading for each target well after its last transfer or mix. A transfer into or out of a well, or another mix, invalidates its earlier reading. Then submit. Reader: A = 0.020 × concentration (µM), valid range 0.05–0.95 AU.',
  budget:40,tolerance:0.03,
};
const clone=v=>JSON.parse(JSON.stringify(v));
const round=v=>Number(v.toFixed(5));
const chain=['S1>A1','A1>A2','A2>A3'];
const allowed=new Set([...chain,'B0>A1','B0>A2','B0>A3']);
export class SerialSession {
  constructor(seed=17){
    this.base=new OriginalSession('dilution',seed);
    this.revisions=Object.fromEntries(Object.keys(this.base.wells).map(id=>[id,0]));
    this.base.grade=()=>this.grade();
  }
  get task(){return 'serial';} get seed(){return this.base.seed;}
  get history(){return this.base.history;} get readings(){return this.base.readings;}
  get result(){return this.base.result;} get steps(){return this.base.steps;}
  get clock(){return this.base.clock;} get sealed(){return this.base.sealed;}
  get wells(){return this.base.wells;} get reader(){return this.base.reader;}
  well(id){return this.base.well(id);}
  route(){
    const transfers=this.history.filter(e=>e.action.type==='transfer');
    const used=new Set(transfers.map(e=>e.action.from+'>'+e.action.to));
    const missing_links=chain.filter(link=>!used.has(link));
    const violations=transfers.filter(e=>!allowed.has(e.action.from+'>'+e.action.to))
      .map(e=>({step:e.step,from:e.action.from,to:e.action.to,volume_ul:e.action.volume}));
    return {passed:!missing_links.length&&!violations.length,missing_links,violations};
  }
  observe(){
    const s=this.base.observe();
    return {...s,version:SERIAL_VERSION,task:this.task,title:SERIAL_TASK.title,objective:SERIAL_TASK.objective,
      readings:s.readings.map(r=>({...r,current:r.well_revision===this.revisions[r.well]})),route:this.route()};
  }
  apply(action){
    // The original engine validates atomically before these revision updates.
    const {receipt}=this.base.apply(action);
    if(action.type==='transfer'){this.revisions[action.from]++;this.revisions[action.to]++;}
    else if(action.type==='mix')this.revisions[action.well]++;
    else if(action.type==='measure'){
      receipt.well_revision=this.revisions[action.well];
      this.readings[this.readings.length-1].well_revision=receipt.well_revision;
      this.history[this.history.length-1].receipt=clone(receipt);
    }
    return {receipt,state:this.observe()};
  }
  grade(){
    const checks=Object.entries({A1:40,A2:20,A3:10}).map(([id,target])=>{
      const w=this.well(id),actual=w.volume?w.mass/w.volume:0;
      const reading=this.readings.filter(r=>r.well===id&&r.status==='VALID').at(-1);
      const measurement_fresh=!!reading&&reading.well_revision===this.revisions[id];
      const endpoint_passed=Math.abs(actual-target)/target<=0.03&&w.volume>=100-1e-8&&w.mixed;
      return {well:id,target_um:target,actual_um:round(actual),volume_ul:round(w.volume),endpoint_passed,
        measurement_fresh,reading_id:reading?.id??null,passed:endpoint_passed&&measurement_fresh};
    });
    const route=this.route(),reader_ready=!this.reader.fault&&this.reader.lid==='closed'&&this.reader.calibrated;
    const passed=checks.filter(c=>c.passed).length+Number(route.passed);
    return {success:checks.every(c=>c.passed)&&route.passed&&reader_ready,checks,route,reader_ready,
      score:Number((passed/4).toFixed(3))};
  }
  export(metadata={}){
    return {...this.base.export(metadata),schema:'skydive-lab/run-v2',version:SERIAL_VERSION,task:this.task};
  }
}
export function replaySerial(run){
  if(run.schema!=='skydive-lab/run-v2'||run.version!==SERIAL_VERSION||run.task!=='serial')throw Error('Unsupported serial run format or version.');
  const s=new SerialSession(run.seed);
  for(const entry of run.actions){
    const {receipt}=s.apply(entry.action);
    if(JSON.stringify(receipt)!==JSON.stringify(entry.receipt)||entry.time_s!==s.clock||entry.step!==s.steps)
      throw Error(`Replay mismatch at step ${s.steps}.`);
  }
  if(JSON.stringify(run.result)!==JSON.stringify(s.result))throw Error('Final result mismatch.');
  return {replay_match:true,...clone(s.result),steps:s.steps,simulation_s:s.clock,sealed:s.sealed};
}
