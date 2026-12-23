import {getLanguage} from './i18n.mjs';
const root=document.querySelector('#cli-timing');
const source='./research/cli-timing-20261220.json';
const {pairs}=await (await fetch(source)).json();
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const signed=v=>(v>0?'+':'')+v.toFixed(1);
const calls=v=>(v>0?'+':'')+v;
const median=rows=>{
  const s=rows.map(v=>v.seconds).sort((a,b)=>a-b);
  return (s[Math.floor((s.length-1)/2)]+s[Math.floor(s.length/2)])/2;
};
let task='plan',start='all';
function render(){
  const labels={fixed:t('Fixed route','固定路线'),variable:t('Variable route','可变路线'),
    calibration:t('Calibration notes','校准笔记'),lookup:t('XRD skill lookup','XRD 技能检索')};
  const options=(list,val)=>Object.entries(list).map(([k,v])=>`<option value="${k}" ${k===val?'selected':''}>${v}</option>`).join('');
  const full=pairs.filter(r=>task==='plan'?['fixed','variable'].includes(r.task):r.task===task);
  const complete=full.filter(r=>r.seconds!==null);
  const rows=complete.filter(r=>start==='all'||(start==='same'?r.low[0]===r.low[1]:!r.low.some(Boolean)));
  const longer=rows.filter(r=>r.seconds>0).length;
  const plan=['plan','fixed','variable'].includes(task);
  const sum=k=>rows.reduce((s,r)=>s+r[k],0);
  const size=rows.length;
  const n=rows.filter(r=>r.low.every(Boolean)).length;
  const missing=full.length-complete.length;
  const first=low=>low?t('Blank','近空白'):t('Other','其他');
  root.innerHTML=`
  <div class="c-heading"><div><p class="c-kicker">CLI &nbsp; / &nbsp; ${t('Matched runs','配对实验')}</p>
    <h2>${t('Does guidance save time?','额外指导能省时间吗？')}</h2></div>
    <p>${t('Each pair uses the same client and task instance. Positive times mean the guided run submitted later. Filter by the first frame to check how much the comparison depends on startup.','每对运行使用相同的客户端和任务实例。正值代表有指导时提交得更晚。可按首帧筛选，查看启动状态对比较的影响。')}</p></div>
  <div class="ct-controls">
    <label>${t('Guidance','指导方式')}<select id="ct-task">${options({plan:t('Planner · both routes','规划器 · 两种路线'),...labels},task)}</select></label>
    <label>${t('First frames','首帧状态')}<select id="ct-start">${options({all:t('All submitted pairs','两侧均提交'),same:t('Same contrast class','首帧类别相同'),clear:t('Neither nearly blank','两侧均非空白')},start)}</select></label>
  </div>
  <div class="ct-box" aria-live="polite"><div class="ct-sum">
    <span>${t('Both submitted','两侧均提交')} <b>${complete.length}/${full.length}</b></span>
    <span>${t('After filter','筛选后')} <b>${size}</b></span>
    <span>${t('Guided run slower','有指导时更慢')} <b>${size?longer+'/'+size:'—'}</b></span>
    <span>${t('Median change','中位变化')} <b>${size?signed(median(rows))+' s':'—'}</b></span>
  </div>
  ${size?`<div class="ct-head"><span>${t('Client · case','客户端 · 编号')}</span><span>${t('Direct / guided','直接 / 指导')}</span><span>${t('Change in submission time','提交时间差')}</span><span>${t('Δ Calls','请求变化')}</span></div>
  ${rows.map(r=>`<div class="ct-row"><b>${r.model==='sol'?'Sol':'Terra'} · ${r.instance}</b>
    <span>${r.low.map(first).join(' / ')}</span>
    <span class="ct-change"><i><em style="left:${50+Math.min(r.seconds,0)/3}%;width:${Math.abs(r.seconds)/3}%;background:${r.seconds<0?'#007a73':'#b44d2d'}"></em></i><b>${signed(r.seconds)} s</b></span>
    <span>${calls(r.calls)}</span></div>`).join('')}
    <div class="ct-total">${plan?
      t(`Across these pairs, the change in worker requests was ${calls(sum('worker_calls'))} calls (${signed(sum('worker_s'))} s). Planners added ${sum('calls')-sum('worker_calls')} calls (+${sum('planner_s').toFixed(1)} s).`,
        `这些配对中，执行模型的请求数变化为 ${calls(sum('worker_calls'))} 次（${signed(sum('worker_s'))} 秒）。规划器额外调用 ${sum('calls')-sum('worker_calls')} 次（+${sum('planner_s').toFixed(1)} 秒）。`):
      t(`The total change was ${calls(sum('calls'))} calls in total relative to direct runs.`,`有指导时，相对直接执行的总请求数变化为 ${calls(sum('calls'))} 次。`)}
      ${t('Request durations and task submission times use separate clocks.','模型请求耗时与任务提交时间分别计时。')}</div>`:
    `<p>${t('No submitted pair matches this filter.','该筛选条件下没有两侧均提交的配对。')}</p>`}
  </div>
  <p class="ct-foot">${t(`“Blank” means near-uniform contrast inside the window. ${n} selected pairs started this way on both sides. ${missing} planned pairs lacked two submissions. These small subsets differ in composition.`,`近空白指窗口内画面近乎纯色。当前筛选中有 ${n} 对的两侧均为近空白。原计划中另有 ${missing} 对缺少一侧或两侧提交。各子集规模小，任务组成也不同。`)}
  <a href="${source}">${t('View measurements','查看测量数据')} ↗</a></p>`;
  for(const id of ['ct-task','ct-start'])root.querySelector('#'+id).onchange=e=>{
    if(id==='ct-task')task=e.target.value;else start=e.target.value;
    render();root.querySelector('#'+id).focus({preventScroll:true});
  };
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#cli-timing')root.scrollIntoView({behavior:'instant'});
