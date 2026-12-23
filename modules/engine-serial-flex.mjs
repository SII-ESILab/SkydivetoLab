// Independent simulator revision: structural initialization varies with seed.
// The v1/v2/v3 engines and their original records are not upgraded.
import {SerialSession} from './engine-serial.mjs?rev=20261219h';
export const FLEX_VERSION='0.4.0-serial-flex.1';
export const FLEX_TASK={title:'Adaptive serial dilution',budget:40,tolerance:0.03,
  subtitle:'Read the route. Calculate the volumes. Verify the final wells.',
  objective:'Read this run’s stock, ordered target wells and concentrations below. The seed changes the task initialization, not just the measurement noise.'};
const clone=v=>JSON.parse(JSON.stringify(v));
const round=v=>Number(v.toFixed(5));
const profiles=[
  [80,2,2.5,2],[96,3,2,2],[100,2.5,2,2.5],[120,3,2.5,2],
  [90,2,3,2.5],[84,3,2,2.5],[108,3,3,2],[100,2.5,2.5,2],
];
// Separate stream from optical noise. This is deterministic task generation,
// not a random assignment of experimental methods or a held-out task split.
function random(seed){let x=(seed^0x9e3779b9)>>>0;return()=>{x+=0x6D2B79F5;let t=x;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296;};}
export function flexProblem(seed){
  if(!Number.isSafeInteger(seed)||seed<0||seed>4294967295)throw Error('Seed must be an unsigned 32-bit integer.');
  const next=random(seed),profile=profiles[Math.floor(next()*profiles.length)];
  const wells=['A','B'].flatMap(row=>Array.from({length:6},(_,i)=>row+(i+1)));
  for(let i=wells.length-1;i>0;i--){const j=Math.floor(next()*(i+1));[wells[i],wells[j]]=[wells[j],wells[i]];}
  const route=wells.slice(0,3);let concentration=profile[0];
  const targets=route.map((well,i)=>({well,target_um:round(concentration/=profile[i+1]),minimum_ul:120}));
  return {stock_um:profile[0],route,targets,relative_tolerance:0.03,
    transfer_min_ul:1,well_capacity_ul:300,required_links:['S1',...route].slice(0,-1).map((from,i)=>from+'>'+route[i])};
}
export function flexObjective(problem,language='en'){
  const targets=problem.targets.map(t=>`${t.well}: ${t.target_um} µM`).join(', ');
  const route=['S1',...problem.route].join(' → ');
  if(language==='zh')return `原液 S1 为 ${problem.stock_um} µM。按顺序 ${route} 制备：${targets}（各允许相对误差 ±3%）。每个目标孔最终至少保留 120 µL。只允许上述三段样品转移，以及 B0 → 各目标孔的缓冲液转移；三段都必须使用，其他路径使路线检查失败。转移样品前先混匀。全部制备结束后，对每个目标孔取得有效读数；之后任何流入、流出或混匀都会使该孔之前的读数失效。再提交。读数仪：A = 0.020 × 浓度（µM），有效范围 0.05–0.95 AU。`;
  return `Stock S1 is ${problem.stock_um} µM. Follow the ordered chain ${route} to prepare ${targets} (each ±3%). Retain at least 120 µL in each target well. Only these three sample links and buffer B0 → the target wells are allowed; use all three links. Any other transfer fails the route check. Mix before transferring sample. After all preparations, obtain a valid reading for each target well. A later transfer into or out of a well, or another mix, invalidates its earlier reading. Then submit. Reader: A = 0.020 × concentration (µM), valid range 0.05–0.95 AU.`;
}
export class FlexSerialSession extends SerialSession {
  constructor(seed=17){
    super(seed);this.problem=flexProblem(seed);
    this.base.concentration=this.problem.stock_um;
    this.base.wells.S1.mass=this.problem.stock_um*this.base.wells.S1.volume;
  }
  get task(){return 'serial-flex';}
  route(){
    const required=this.problem.required_links,allowed=new Set([...required,...this.problem.route.map(w=>'B0>'+w)]);
    const transfers=this.history.filter(e=>e.action.type==='transfer');
    const used=new Set(transfers.map(e=>e.action.from+'>'+e.action.to));
    const missing_links=required.filter(link=>!used.has(link));
    const violations=transfers.filter(e=>!allowed.has(e.action.from+'>'+e.action.to))
      .map(e=>({step:e.step,from:e.action.from,to:e.action.to,volume_ul:e.action.volume}));
    return {passed:!missing_links.length&&!violations.length,missing_links,violations};
  }
  observe(){
    const s=super.observe();s.wells.S1.nominal_concentration=this.problem.stock_um;
    return {...s,version:FLEX_VERSION,title:FLEX_TASK.title,objective:flexObjective(this.problem),
      objective_zh:flexObjective(this.problem,'zh'),problem:clone(this.problem)};
  }
  grade(){
    const checks=this.problem.targets.map(({well:id,target_um:target,minimum_ul})=>{
      const w=this.well(id),actual=w.volume?w.mass/w.volume:0;
      const reading=this.readings.filter(r=>r.well===id&&r.status==='VALID').at(-1);
      const measurement_fresh=!!reading&&reading.well_revision===this.revisions[id];
      const endpoint_passed=Math.abs(actual-target)/target<=this.problem.relative_tolerance&&w.volume>=minimum_ul-1e-8&&w.mixed;
      return {well:id,target_um:target,actual_um:round(actual),volume_ul:round(w.volume),minimum_ul,
        endpoint_passed,measurement_fresh,reading_id:reading?.id??null,passed:endpoint_passed&&measurement_fresh};
    });
    const route=this.route(),reader_ready=!this.reader.fault&&this.reader.lid==='closed'&&this.reader.calibrated;
    return {success:checks.every(c=>c.passed)&&route.passed&&reader_ready,checks,route,reader_ready,
      score:Number(((checks.filter(c=>c.passed).length+Number(route.passed))/4).toFixed(3))};
  }
  export(metadata={}){return {...super.export(metadata),schema:'skydive-lab/run-v4',version:FLEX_VERSION,problem:clone(this.problem)};}
}
export function replayFlexSerial(run){
  if(run.schema!=='skydive-lab/run-v4'||run.version!==FLEX_VERSION||run.task!=='serial-flex')throw Error('Unsupported adaptive serial run format or version.');
  const s=new FlexSerialSession(run.seed);
  if(JSON.stringify(run.problem)!==JSON.stringify(s.problem))throw Error('Task initialization differs from seed.');
  for(const entry of run.actions){
    const {receipt}=s.apply(entry.action);
    if(JSON.stringify(receipt)!==JSON.stringify(entry.receipt)||entry.time_s!==s.clock||entry.step!==s.steps)
      throw Error(`Replay mismatch at step ${s.steps}.`);
  }
  if(JSON.stringify(run.result)!==JSON.stringify(s.result))throw Error('Final result mismatch.');
  return {replay_match:true,...clone(s.result),steps:s.steps,simulation_s:s.clock,sealed:s.sealed};
}
