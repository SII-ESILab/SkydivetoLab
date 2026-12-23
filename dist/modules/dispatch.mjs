import {motionPanel} from './release-motion.mjs';
import {getLanguage} from './i18n.mjs';
const data=await (await fetch('./research/dispatch-20261220.json')).json();
const root=document.getElementById('dispatch');
const names={'gpt-6.3-astra':'GPT-6.3 Astra','gpt-5.6-sol':'GPT-5.6 Sol','gpt-5.6-terra':'GPT-5.6 Terra','qwen3-vl-plus':'Qwen3-VL-Plus','deepseek-v4.1-flash-1214':'DeepSeek-V4.1-Flash','gemini-3.1-flash-lite':'Gemini 3.1 Flash Lite','glm-5.4':'GLM-5.4','kimi-k3.1-pro':'Kimi K3.1 Pro','qwen4-max':'Qwen4-Max'};
const keys=['point','label'];
const extra=await (await fetch('./research/gpt-replay-20261220.json')).json();
extra.push(...await (await fetch('./research/astra-replay-20261221.json')).json());
const sources=await Promise.all(['gpt-panel','gpt-guided','gpt-astra'].map(async name=>
 (await (await fetch('./research/'+name+'-20261220.json')).json()).attempts));
for(const entry of extra){
 const r=sources[entry.source==='gpt-astra-20261220'?2:entry.source==='gpt-guided-20261220'?1:0][entry.index];
 const guided=entry.source==='gpt-guided-20261220'||r.guided;
 data.runs.push({model:r.model,task:r.task,seed:r.seed,source:guided?'procedure':'robots',
   origin:r.method,turn_count:r.turns.length,results:entry.results});
}
const lost=data.runs.filter(r=>r.origin==='label'&&r.results.label.success&&!r.results.point.success).length;
const recovered=data.runs.filter(r=>r.origin==='point'&&!r.results.point.success&&r.results.label.success).length;
const skills={approach_cap:'接近管盖',approach_tube:'接近试管',grip_cap:'夹住管盖',grip_tube:'夹住试管',lift_to_workspace:'提至工作区',lift_tube:'提起试管',lower_tube:'放低试管',open_gripper:'张开夹爪',open_grippers:'张开双爪',release_tube:'松开试管',submit:'提交',support_tube:'支撑试管',transfer_tube:'移动试管',unscrew_cap:'拧开管盖',withdraw:'撤回'};
const scenes=await (await fetch('./research/transfer-scenes-20261220.json')).json();
let interiorData,focusSeed=0,focusSlot=4,interiorOpen=location.hash==='#interior';
function interiorPanel(t){
 const pos=[164,200,236];
 const levels=[0,1,2];
 const seeds=Array.from({length:8},(_,i)=>1801+i);
 root.insertAdjacentHTML('beforeend',`<details id="interior" class="result-more" ${interiorOpen?'open':''}>
  <summary>${t('Can we predict recovery at the middle slots?','换到中间孔位，还能预测补救结果吗？')}</summary>
  <div class="ll-body">
   <p>${t('At the outer slots, the starting position and the cap–body gap made identical predictions. We tested three fixed rules on nine new routes per arm start. Choose a route to compare lifting immediately with lifting after 300 ms of sideways motion.','在两端孔位，起点位置和管盖与管身的间距给出相同预测。我们固定三种判据，对每个机械臂初始姿态测试九条新路线。点击格子，对比直接上提和提前横移 300 毫秒后上提的结果。')}</p>
   <div class="ll-controls"><label>${t('Arm start','初始姿态')} <select id="int-seed"><option value="0">${t('All eight','全部 8 个')}</option>${seeds.map(s=>`<option>${s}</option>`).join('')}</select></label></div>
   <div class="int-grid"><table><caption>${t('Passes after sideways motion','提前横移后通过次数')}</caption>
    <thead><tr><th>mm</th>${pos.map(y=>`<th scope="col">+${y}</th>`).join('')}</tr></thead>
    <tbody>${levels.map(i=>`<tr><th scope="row">−${pos[i]}</th>${levels.map(j=>`<td><button type="button" data-idx="${3*i+j}">…</button></td>`).join('')}</tr>`).join('')}</tbody></table>
    <div id="int-info" aria-live="polite"></div></div>
   <small>${t('Rows give the start and columns the destination along y. The three cells on the rising diagonal all span 400 mm.','行是起点，列是终点，均为 y 坐标。从左下到右上的三个格子位移都是 400 毫米。')}</small>
   <div id="int-score"></div>
   <small>${t('Rules predict a pass below each cutoff. Only the simulator can read the gap before lift. Balanced accuracy averages the hit rates for passes and failures. A dash means one class is absent.','低于阈值时预测通过。上提前的间距取自模拟器。平衡准确率为成功与失败两类各自命中率的平均值，缺少任一类别时用横线标记。')}</small>
   <p><a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/INTERIOR.md">${t('Protocol and exceptions','实验方法与异常')} ↗</a> · <a href="./research/interior-20261220.json" download>${t('144 runs','144 次试验')} ↓</a></p>
  </div></details>`);
 const panel=root.querySelector('#interior'),sel=panel.querySelector('select'),buttons=panel.querySelectorAll('button');
 const info=panel.querySelector('#int-info'),score=panel.querySelector('#int-score');
 const pass=r=>r.events.at(-2).predicate;
 const count=rows=>rows.filter(pass).length;
 sel.value=String(focusSeed);
 function draw(){
  const {runs,cuts}=interiorData;
  const data=runs.filter(r=>!focusSeed||r.seed===focusSeed);
  const delayed=data.filter(r=>r.delay===150);
  const runsAt=(cell,delay)=>data.filter(r=>r.cell===cell&&r.delay===delay);
  buttons.forEach((b,c)=>{
   const list=runsAt(c,150),n=count(list);
   b.textContent=n+'/'+list.length;
   b.setAttribute('aria-pressed',String(c===focusSlot));
   b.setAttribute('aria-label',`−${pos[Math.floor(c/3)]} → +${pos[c%3]} mm, ${b.textContent}`);
   b.style.backgroundColor=n*2===list.length?'#eff3f6':n*2>list.length?'#cbebe3':'#f8e2d4';
  });
  const direct=runsAt(focusSlot,0),move=runsAt(focusSlot,150);
  const gained=move.filter(r=>pass(r)&&!pass(direct.find(d=>d.seed===r.seed))).length;
  const lost=gained+count(direct)-count(move);
  const title=`${move[0].source[1]} → +${move[0].target[1]} mm`;
  const line=(label,v)=>`<div><span>${label}</span><b>${v}</b></div>`;
  const result=list=>focusSeed?(pass(list[0])?t('Pass','通过'):t('Fail','失败'))+' · '+list[0].events.at(-2).height.toFixed(2)+' mm':count(list)+'/'+list.length;
  info.innerHTML=`<b>${title}</b>${line(t('Lift now','直接上提'),result(direct))}${line(t('Move first','提前横移'),result(move))}
    ${focusSeed?line(t('Gap after move','横移后间距'),move[0].events[3].separation.toFixed(3)+' mm'):line(t('Pass → fail','由通过变失败'),lost)+line(t('Fail → pass','由失败变通过'),gained)}`;
  const rules=[
   [t('Gap','间距'),cuts.gap,r=>r.events[3].separation],
   [t('Start |y|','起点 |y|'),cuts.source,r=>Math.abs(r.source[1])],
   [t('Travel','位移'),cuts.distance,r=>Math.hypot(r.source[0]-r.target[0],r.source[1]-r.target[1])]
  ];
  const p=count(delayed),f=delayed.length-p;
  score.innerHTML=`<table><caption>${t('Predictions for all nine routes after 300 ms','提前横移 300 毫秒，全部九条路线的预测')}</caption>
   <thead><tr><th>${t('Rule','判据')}</th><th>${t('Cutoff (mm)','阈值 (mm)')}</th><th>${t('Correct','命中')}</th><th>${t('Balanced','平衡准确率')}</th></tr></thead>
   <tbody>${rules.map(([label,limit,get])=>{
    const hits=delayed.filter(r=>(get(r)<limit)===pass(r)),tp=count(hits);
    const balanced=p&&f?(50*(tp/p+(hits.length-tp)/f)).toFixed(1)+'%':'—';
    return `<tr><th scope="row">${label}</th><td>${Number(limit.toFixed(3))}</td><td>${hits.length}/${delayed.length}</td><td>${balanced}</td></tr>`;
   }).join('')}</tbody></table>`;
 }
 async function show(){
  if(!interiorData){
   try{
    const response=await fetch('./research/interior-20261220.json');
    interiorData=await response.json();
   }catch{
    info.textContent=t('Open the panel again to retry loading the runs.','重新展开可重试加载。');return;
   }
  }
  draw();
 }
 sel.onchange=()=>{focusSeed=Number(sel.value);show()};
 buttons.forEach((b,c)=>b.onclick=()=>{focusSlot=c;show()});
 panel.ontoggle=()=>{interiorOpen=panel.open;if(interiorOpen)show()};
}
const placements=await (await fetch('./research/lift-slots-20261220.json')).json();
let pairSeed=1701,pairMode=150,pairOpen=location.hash==='#lift-slots';
function placementPanel(t){
 const seeds=Array.from({length:8},(_,i)=>1701+i);
 const run=(s,c,d)=>placements.runs.find(r=>r.seed===s&&r.cell===c&&r.delay===d);
 const pass=r=>r.events.at(-2).predicate;
 const mark=v=>v?t('Pass','通过'):t('Fail','失败');
 const count=(c,d)=>seeds.filter(s=>pass(run(s,c,d))).length;
 const accuracy=placements.runs.filter(r=>r.delay===150&&pass(r)===(r.events[3].separation<placements.cut)).length;
 const differences=seeds.filter(s=>pass(run(s,1,150))!==pass(run(s,2,150))).length;
 root.insertAdjacentHTML('beforeend',`<details id="lift-slots" class="result-more" ${pairOpen?'open':''}>
 <summary>${t('Same transfer distance, different rack slots','位移相同，换个孔位还能成功吗？')}</summary>
 <div class="ll-body">
 <p>${t(`We shifted both endpoints 144 mm along the racks. The requested displacement stayed identical within each pair. After 300 ms of premature motion, the result changed in ${differences} of eight pairs.`,`将起点和终点沿孔位方向一起平移 144 毫米，每对轨迹的目标位移完全相同。提前横移 300 毫秒再纠正时，8 对中有 ${differences} 对的结果发生变化。`)}</p>
 <div class="ll-controls"><label>${t('Arm seed','机械臂种子')} <select id="ls-seed">${seeds.map(s=>`<option>${s}</option>`).join('')}</select></label>
 <label>${t('Before lifting','上提前')} <select id="ls-mode"><option value="150">${t('Move 300 ms','横移 300 毫秒')}</option><option value="0">${t('Lift immediately','直接上提')}</option></select></label></div>
 <div id="ls-pair" aria-live="polite"></div>
 <p id="ls-caption"></p>
 <div id="ls-summary"></div>
 <p>${t(`A rule fitted to eight earlier trials predicts success when the cap and body are under 6.76 mm apart before lift. It classified ${accuracy}/32 new delayed lifts correctly. Choosing by starting slot alone gives identical predictions here. Only the simulator exposes the separation.`,`用早期 8 次试验设定判据，上提前管盖与管身原点间距小于约 6.76 毫米时预测成功。新测的 32 次延迟上提中预测正确 ${accuracy} 次。单看起始孔位也能给出完全相同的预测。该间距来自模拟器，智能体无法直接读取。`)}</p>
 <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/LIFT_SLOTS.md">${t('Protocol','实验方法')} ↗</a> · <a href="./research/lift-slots-20261220.json" download>${t('Trial data','试验数据')} ↓</a>
 </div></details>`);
 const panel=root.querySelector('#lift-slots'),sel=panel.querySelector('#ls-seed'),mode=panel.querySelector('#ls-mode');
 panel.ontoggle=()=>{pairOpen=panel.open};
 sel.value=pairSeed;mode.value=pairMode;
 function plot(r){
  const px=y=>300+y,py=x=>48+x-282;
  const rack=sign=>`<rect x="${sign===1?405:5}" y="25" width="190" height="82" rx="8" fill="#e3ebf0"/>${[282,318].map(x=>[128,164,200,236,272].map(y=>`<circle cx="${px(sign*y)}" cy="${py(x)}" r="12" fill="white" stroke="#abbdc5" stroke-width="2"/>`).join('')).join('')}`;
  const [a,b]=r.source,[x,y]=r.target;
  const e=r.events.at(-2),color=pass(r)?'#00615c':'#a13d17';
  return `<div class="ls-line">
   <svg viewBox="-4 0 608 122" aria-hidden="true">${rack(-1)}${rack(1)}
    <path d="M${px(b)} ${py(a)}L${px(y)} ${py(x)}" stroke="${color}" stroke-width="5"/>
    <circle cx="${px(b)}" cy="${py(a)}" r="13" fill="${color}"/>
    <path d="M-14 -13L13 0L-14 13Z" fill="${color}" transform="translate(${px(y)},${py(x)})"/>
   </svg><div><b>${b} → +${y} mm</b><span class="${pass(r)?'ll-yes':'ll-no'}">${mark(pass(r))}</span></div>
   <div><span>${t('Gap before lift','上提前间距')} ${r.events[3].separation.toFixed(2)} mm</span><span>${t('Height','高度')} ${e.height.toFixed(1)} mm</span></div>
  </div>`;
 }
 function update(){
   pairSeed=Number(sel.value);pairMode=Number(mode.value);
   const a=run(pairSeed,1,pairMode),b=run(pairSeed,2,pairMode);
   panel.querySelector('#ls-pair').innerHTML=plot(a)+plot(b);
   panel.querySelector('#ls-caption').textContent=t('Top view. Dots mark the starting slots and arrows point to the intended destinations. Both transfers span 400 mm along y.','俯视示意。圆点标记起点，箭头指向目标孔位。两次转移的 y 方向位移均为 400 毫米。');
   panel.querySelector('#ls-summary').innerHTML=`<table><thead><tr><th>${t('Passes by slot','各孔位通过数')}</th><th>+128 mm</th><th>+272 mm</th></tr></thead><tbody>${[0,1].map(i=>`<tr><th scope="row">${i?'−272':'−128'} mm</th>${[0,1].map(j=>`<td class="${i!==j?'ls-same':''}">${count(i*2+j,pairMode)}/8</td>`).join('')}</tr>`).join('')}</tbody></table><small>${t('Rows give the starting y position and columns give the target. Shading marks the pair above.','行表示起点 y 坐标，列表示目标 y 坐标。底色标出上方比较的两组孔位。')}</small>`;
 }
 sel.onchange=mode.onchange=update;update();
}

const correction=await (await fetch('./research/late-lift-20261220.json')).json();
let armSeed=1602,armCut=200,armOpen=location.hash==='#late-lift';
function latePanel(t){
 const ds=[0,50,100,150,200,300];
 const seeds=Array.from({length:8},(_,i)=>1601+i);
 function run(s,k,n){return correction.recovery.find(x=>x.seed===s&&x.delay===n&&x.kind===(n?k:'direct'))}
 const passed=r=>r.events.at(-2).predicate;
 const score=(k,n)=>seeds.filter(s=>passed(run(s,k,n))).length;
 root.insertAdjacentHTML('beforeend',`<details id="late-lift" class="result-more" ${armOpen?'open':''}>
  <summary>${t('Can the arm recover after it starts moving sideways?','机械臂已经开始横移，还能补救吗？')}</summary>
  <div class="ll-body">
   <p>${t('The gripper holds a tube in the left rack. We either start the wrong horizontal move or wait for the same time. We then lift 100 mm and replan the transfer. Each column compares the same eight scenes.','夹爪在左侧试管架中夹住试管。我们让机械臂提前横移，或在原地等待相同时间，然后都上提 100 毫米并重新规划转移。每列比较相同的八个场景。')}</p>
   <div class="ll-matrix" role="group" aria-label="${t('Passes at submission by duration','各时长下提交时的通过数')}">
   <strong>${t('Time (ms)','毫秒')}</strong>${ds.map(n=>`<button type="button" data-cut="${n}" aria-label="${n*2} ms">${n*2}</button>`).join('')}
   ${['wait','move'].map((k,i)=>`<strong>${i?t('Move','横移'):t('Wait','等待')}</strong>${ds.map(n=>`<span data-tick="${n}" data-result="${score(k,n)}">${score(k,n)}/8</span>`).join('')}`).join('')}</div>
   <div class="ll-controls">
    <label>${t('Scene','场景')} <select id="ll-seed">${seeds.map(s=>`<option>${s}</option>`).join('')}</select></label>
    <span>${t('Select a time above to inspect both paths.','点上方时间，查看两条轨迹。')}</span>
   </div>
   <div id="ll-detail" aria-live="polite"></div>
   <p>${t('Passing requires a final horizontal error below 15 mm and a tube height strictly between 829 and 831 mm. The zero column shares one reference run per scene. These are scripted interventions in simulation time. No new model answers were requested.','通过条件为最终水平误差小于 15 毫米，且管身高度严格介于 829 和 831 毫米之间。零时长列共用每个场景的基准运行。控制器按脚本执行，时间仅指模拟运动时长。')}</p>
   <p>${t('Two original runs on scene 1602 ran out of simulation memory. Both reached submission and failed with 64 or 128 MiB. The original results remain unknown.','场景 1602 的两次原始运行因仿真内存耗尽而中断。把内存调至 64 或 128 MiB 后，两条轨迹均能提交，均未通过。原始记录仍标记为未知。')}</p>
   <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/LATE_LIFT.md">${t('Protocol','实验方法')} ↗</a> · <a href="./research/late-lift-20261220.json" download>${t('Paired data','配对数据')} ↓</a>
  </div></details>`);
 const box=root.querySelector('#late-lift'),select=box.querySelector('select');
 box.ontoggle=()=>{armOpen=box.open};
 select.value=String(armSeed);
 function show(){
  for(const b of box.querySelectorAll('button')) b.setAttribute('aria-pressed',String(Number(b.dataset.cut)===armCut));
  for(const tick of box.querySelectorAll('[data-tick]')) tick.classList.toggle('ll-chosen',Number(tick.dataset.tick)===armCut);
  const paths=['wait','move'].map(k=>run(armSeed,k,armCut));
  box.querySelector('#ll-detail').innerHTML=`<table><thead><tr><th>${armCut*2} ms · ${armSeed}</th><th>${t('Wait','等待')}</th><th>${t('Move','横移')}</th></tr></thead><tbody>
  ${[[t('Gap at lift (mm)','上提前盖身间距 (mm)'),r=>r.events[3].separation.toFixed(2)],
     [t('Final error (mm)','水平误差 (mm)'),r=>r.events.at(-2).body_xy.toFixed(2)],
     [t('Final height (mm)','管身高度 (mm)'),r=>r.events.at(-2).height.toFixed(2)],
     [t('At submission','提交时'),passed],[t('One second later','一秒后'),r=>r.events.at(-1).predicate]].map(([title,fn])=>`<tr><th scope="row">${title}</th>${paths.map(r=>{const v=fn(r);return typeof v==='boolean'?`<td class="${v?'ll-yes':'ll-no'}">${v?t('Pass','通过'):t('Fail','失败')}</td>`:`<td>${v}</td>`}).join('')}</tr>`).join('')}
   </tbody></table>`;
 }
 select.onchange=()=>{armSeed=Number(select.value);show()};
 box.querySelectorAll('button').forEach(b=>b.onclick=()=>{armCut=Number(b.dataset.cut);show()});
 show();
}

let trial=1602;
function scenePanel(t){
 root.insertAdjacentHTML('beforeend',`<details class="result-more" id="new-scenes"><summary>${t('Do the same actions work in eight new scenes?','换到 8 个新场景，同一组动作还能通过吗？')}</summary>
 <div class="bias-panel"><div>
 <label for="rs-seed">${t('Scene seed','场景种子')}</label><select id="rs-seed">${Array.from({length:8},(_,i)=>'<option>'+(1601+i)+'</option>').join('')}</select>
 <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/TRANSFER_SCENES.md">${t('Protocol','实验方法')} ↗</a> · <a href="./research/transfer-scenes-20261220.json" download>${t('Scene data','场景数据')} ↓</a></div>
 <div><div id="rs-score" role="status"></div>
 <p>${t('We ran 14 distinct submitted transfer sequences in each scene. All 110 completed runs kept the original result, even after one extra second. Two simulations exhausted the constraint stack. The agents did not see the new scenes.','每个场景回放 14 条不同的搬运提交序列。110 次完成的仿真均保留原判定，额外等待 1 秒后也没有变化。另两次耗尽模拟器约束求解的栈内存。模型没有看到新场景。')}</p></div></div>
 <p>${t('We also moved just one click at a time on the original screens. Of 123 alternative action sequences, only two changed completion. Both came from the same transfer.','我们还在原画面上每次只移动一次点击。123 条替代动作序列中，仅两条改变成败，均来自同一次搬运。')} <a href="./research/point-jitter-20261220.json" download>${t('Single-click data','单步数据')} ↓</a></p></details>`);
 const selector=root.querySelector('#rs-seed');
 selector.value=String(trial);
 function update(){
   const rows=scenes.records.filter(r=>r.seed===trial);
   const n=rows.filter(r=>r.after?.predicate).length, unknown=rows.filter(r=>r.abort).length;
   root.querySelector('#rs-score').innerHTML=t(`<b>${n}</b> passed · <b>${rows.length-unknown-n}</b> failed · <b>${unknown}</b> unknown`,`通过 <b>${n}</b> · 失败 <b>${rows.length-unknown-n}</b> · 未知 <b>${unknown}</b>`);
 }
 selector.onchange=()=>{trial=Number(selector.value);update()};
 update();
}
const offsets=(await (await fetch('./research/point-offsets-20261220.json')).json()).traces;
let shift=4;
function showShift(t){
 root.insertAdjacentHTML('beforeend',`<div class="bias-panel" id="offset-analysis">
 <div><label for="point-shift">${t('Move every click vertically','整段点击上下平移')} <b id="shift-px"></b></label>
 <input type="range" id="point-shift" min="-8" max="8" step="1" value="${shift}">
 <div class="bias-scale"><span>${t('↑ 8 px','上移 8 px')}</span><span>0</span><span>${t('↓ 8 px','下移 8 px')}</span></div>
 <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/POINT_OFFSETS.md">${t('Protocol','实验方法')} ↗</a> · <a href="./research/point-offsets-20261220.json" download>${t('Offset data','偏移数据')} ↓</a></div>
 <div><div id="shift-totals" role="status"></div>
 <p>${t('Across all shifts, 28 of the 72 click replays for six models change actions. Only one changes outcome. In DeepSeek’s transfer on seed 211, moving up four pixels misses Transfer. Moving down four misses Lift. Replies stay fixed.','合并所有偏移后，72 条坐标回放中有 28 条改变了动作，只有 1 条改变了成败。DeepSeek 在种子 211 上转移试管时，上移 4 像素漏掉移动，下移 4 像素漏掉抬升。模型回复保持不变。')}</p></div></div>`);
 const slider=root.querySelector('#point-shift');
 function update(){
   const idx=144+17*shift;
   const changed=offsets.filter(r=>r.ids[idx]!==0).length;
   const passed=offsets.filter(r=>r.outcomes[r.ids[idx]]).length;
   root.querySelector('#shift-px').textContent=(shift>0?'+':'')+shift+' px';
   root.querySelector('#shift-totals').innerHTML=`<b>${changed}/72</b> ${t('changed actions','条动作序列改变')}　<b>${passed}/72</b> ${t('passed','条通过')}`;
 }
 slider.oninput=()=>{shift=Number(slider.value);update()};
 update();
}
let selected=data.runs.findIndex(r=>r.model==='gpt-5.6-terra'&&r.seed===212&&r.origin==='point'&&r.task==='transfer');
const conflict = (await (await fetch('./research/mismatch-20261220.json')).json()).traces;
let conflictMode = 'xy', conflictGroup = 'origin';
function conflictPanel(t) {
 const modes = ['xy','stop','move','id'];
 const labels = [t('All clicks','全用坐标'),t('Letters for Submit','提交用字母'),t('Letters for others','其余用字母'),t('All letters','全用字母')];
 const explanations = [
   t('Turn 4. The point selects Transfer before the grip closes. Lower is rejected and the next point submits.','第 4 步提交。夹爪还未闭合，坐标就选中了转移。控制器拒绝下降，下一次点击触发提交。'),
   t('Turn 8. The arm now finishes the sequence but never grips the tube. It stays in the left rack.','第 8 步提交。机械臂走完了流程，但始终没有夹住试管。试管仍留在左架。'),
   t('Turn 4. The gripper lifts the tube. The point for Transfer still lands on Submit.','第 4 步提交。夹爪提起了试管，但转移动作的坐标仍落在提交按钮上。'),
   t('Turn 8. The gripper closes, lifts the tube and carries it to the right rack before submission.','第 8 步提交。夹爪夹紧并提起试管，将它移至右侧架后再提交。')
 ];
 const groups = {origin:t('Original rule','采集方式'),task:t('Task','任务'),model:t('Model','模型'),seed:t('Scene and menu','场景与菜单')};
 const display = {...names,point:t('Click runs','坐标采集'),label:t('Letter runs','字母采集'),procedure:t('Cap + steps','开盖＋流程'),transfer:t('Transfer','试管转移'),unscrew:t('Cap','开盖')};
 const example = conflict.find(r=>r.key==='robots-02');
 root.insertAdjacentHTML('beforeend',`<details class="result-more" id="submit-conflicts">
 <summary>${t('Did the arm stop too soon or make the wrong move?','机械臂是提前提交，还是选错动作？')}</summary>
 <p class="d-note">${t('In the six-model subset, when a letter and a point disagree, we can follow the letter for Submit conflicts, for all other conflicts, or for both. The two middle rules recover 2 and 4 of the 12 lost passes. The other 6 need both changes.','在六个模型的记录中，遇到字母与坐标不一致时，我们分别在涉及提交、其余冲突或全部冲突时采用字母。前两种规则分别挽回 12 次失败中的 2 次和 4 次，剩余 6 次需要同时改动两类决策。')}</p>
 <div class="cross-body">
 <div><h3>${t('DeepSeek · Transfer · Seed 211','DeepSeek · 转移 · 种子 211')}</h3>
 <div class="cross-buttons">${modes.map((k,i)=>`<button type="button" data-rule="${k}">${labels[i]}</button>`).join('')}</div>
 <figure><img width="960" height="720" alt=""><figcaption aria-live="polite"></figcaption></figure></div>
 <div><label for="cross-group">${t('Compare passes by','按分组比较通过次数')}</label>
 <select id="cross-group">${Object.entries(groups).map(([v,name])=>`<option value="${v}">${name}</option>`).join('')}</select>
 <table><thead><tr><th></th>${labels.map(v=>`<th scope="col">${v}</th>`).join('')}</tr></thead><tbody></tbody></table>
 <p>${t('Eleven of the 12 gains come from replies collected by letter. Later replies refer to the original images even when a replay has gone elsewhere.','12 次改善中有 11 次来自按字母执行时采集的回答。即便回放路径改变，后续回答仍基于原画面。')}</p>
 <p>${t('Switching one conflicting reply to its letter can rescue 3 of 34 click failures with such a conflict. In reverse, a single switch to a click can break 12 of 13 letter passes.','在存在冲突的轨迹里，单独改用一次字母能挽回 34 次坐标失败中的 3 次。反过来，单次改用坐标就可能使 13 次字母成功中的 12 次失败。')}</p>
 <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/DISPATCH_CONFLICTS.md">${t('Protocol','实验方法')} ↗</a> · <a href="./research/mismatch-20261220.json">${t('Records','回放记录')} ↗</a></div></div></details>`);
 const section = root.querySelector('#submit-conflicts');
 const select = section.querySelector('select');
 function change(){
  const k = conflictMode, i = modes.indexOf(k);
  section.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.rule===k)));
  const img=section.querySelector('img');
  img.src='./research/transfer-02-'+k+'.png';
  img.alt=labels[i]+' · '+explanations[i];
  section.querySelector('figcaption').textContent=(example.scores[k]?t('Pass','通过'):t('Fail','失败'))+' · '+explanations[i];
  const field=conflictGroup;
  const row=(name,arr)=>`<tr><th scope="row">${name}</th>${modes.map(a=>`<td class="${a===k?'cross-current':''}">${arr.filter(r=>r.scores[a]).length}/${arr.length}</td>`).join('')}</tr>`;
  section.querySelector('tbody').innerHTML=[...new Set(conflict.map(r=>r[field]))].map(key=>row(display[key]||key,conflict.filter(r=>r[field]===key))).join('')+row(t('All','合计'),conflict);
 }
 select.value=conflictGroup;
 select.onchange=()=>{conflictGroup=select.value;change()};
 section.querySelectorAll('button').forEach(b=>b.onclick=()=>{conflictMode=b.dataset.rule;change()});
 section.open=location.hash==='#submit-conflicts';
 change();
}

const switches = (await (await fetch('./research/switches-20261220.json')).json()).traces;
const probes = await (await fetch('./research/withdrawal-20261220.json')).json();
let active='robots-09', edits=new Set([2,3,4,5,8]), caseKey='00';
function subsetPanel(t) {
 const choice=(tag)=>[tag[0]==='1'?t('Release','松开'):t('Approach','接近'),tag[1]==='1'?t('Withdraw','撤回'):t('Release','松开')];
 const tagList=['00','01','10','11'];
 const minimumCounts=Array.from({length:7},(_,i)=>switches.filter(s=>s.minimum===i+1).length);
 root.insertAdjacentHTML('beforeend',`<details class="result-more" id="turn-switches">
 <summary>${t('How many answers must change to recover a pass?','至少要改几步才能通过？')}</summary>
 <p class="d-note">${t('Among the first six models we selected the 12 histories that failed by point and passed by letter. For each, we tried every combination of letters and points where they disagree. Later replies still come from the original screens.','我们从前六个模型中选出按坐标失败、按字母成功的 12 条轨迹，逐一测试所有冲突步骤中字母和坐标的组合。后续回答仍来自原始画面。')}</p>
 <div class="cross-body">
 <div><label for="subset-history">${t('Switch individual turns to letters','逐步切换到字母执行')}</label>
 <select id="subset-history">${switches.map(s=>`<option value="${s.key}">${names[s.model]} · ${s.task==='transfer'?t('Transfer','转移'):t('Cap + steps','开盖＋流程')} · ${s.seed} · ${s.origin==='point'?t('Click','点击'):t('Letter','字母')}</option>`).join('')}</select>
 <p>${t('Select any turns below. Selected turns use letters. The others use clicks.','点击下方步数。选中的步骤用字母，其余用坐标。')}</p>
 <div class="step-toggles"></div>
 <div class="step-score" role="status"></div>
 <div class="step-actions">
 <button type="button" data-mode="reset">${t('All clicks','全用坐标')}</button>
 <button type="button" data-mode="minimum">${t('Fewest changes','最少改动')}</button>
 <button type="button" data-mode="all">${t('All letters','全用字母')}</button></div>
 <p>${t('Minimum changes across the 12 histories','12 条轨迹的最少改动步数分布')}</p>
 <table><thead><tr><th>${t('Turns','步数')}</th>${minimumCounts.map((_,i)=>'<th>'+(i+1)+'</th>').join('')}</tr></thead>
 <tbody><tr><th>${t('Histories','轨迹数')}</th>${minimumCounts.map(n=>'<td>'+n+'</td>').join('')}</tr></tbody></table>
 <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/TURN_SWITCHES.md">${t('Protocol','实验方法')} ↗</a> · <a href="./research/switches-20261220.json">${t('Switches','组合结果')} ↗</a> · <a href="./research/withdrawal-20261220.json">${t('Pose data','位姿数据')} ↗</a>
 </div>
 <div><h3>${t('GLM transfer · Turns 6 and 7','GLM 转移试管 · 第 6 和第 7 步')}</h3>
 <p>${t('Use letters on all other turns. Try switching only turn 7 to Withdraw. Without Release, both pads lift the tube out of the rack.','其他步骤固定用字母。试着只将第 7 步切换为撤回。没有松开时，两个指垫会把试管提离试管架。')}</p>
 <div class="probe-choices">${tagList.map(tag=>`<button type="button" data-probe="${tag}">${choice(tag).join(' → ')}</button>`).join('')}</div>
 <figure><img width="960" height="720" alt=""><figcaption aria-live="polite"></figcaption></figure>
 </div></div></details>`);
 const box=root.querySelector('#turn-switches');
 const picker=box.querySelector('select');
 const current=()=>switches.find(s=>s.key===active);
 function paint(){
   const row=current();
   const win=row.wins.some(list=>list.length===edits.size&&list.every(i=>edits.has(i)));
   box.querySelectorAll('[data-turn-id]').forEach(b=>b.setAttribute('aria-pressed',String(edits.has(+b.dataset.turnId))));
   box.querySelector('.step-score').textContent=(win?t('Pass','通过'):t('Fail','失败'))+t(' · Turns using letters ',' · 字母步数 ')+edits.size+t(' · Minimum to pass ',' · 通过至少需要 ')+row.minimum;
   box.querySelector('.step-score').classList.toggle('is-pass',win);
 }
 function loadHistory(){
   picker.value=active;
   box.querySelector('.step-toggles').innerHTML=current().choices.map(i=>`<button type="button" data-turn-id="${i}">T${i}</button>`).join('');
   box.querySelectorAll('[data-turn-id]').forEach(b=>b.onclick=()=>{
     const i=Number(b.dataset.turnId);
     if(edits.has(i))edits.delete(i);else edits.add(i);
     paint();
   });
   paint();
 }
 picker.onchange=()=>{active=picker.value;edits.clear();loadHistory()};
 box.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{
   const row=current();
   edits=new Set(b.dataset.mode==='reset'?[]:b.dataset.mode==='all'?row.choices:row.wins.find(w=>w.length===row.minimum));
   paint();
 });
 function probe(){
   const img=box.querySelector('img');
   const ends=Object.values(probes).filter(r=>r.choices.join('')===caseKey);
   const count=ends.filter(r=>r.events[7].predicate).length;
   const events=probes['211-'+caseKey].events;
   const dz=(events[6].height-events[5].height).toFixed(1);
   img.src='./research/glm-09-'+caseKey+'.png';
   img.alt=choice(caseKey).join(' → ')+t(' on seed 211','，种子 211');
   box.querySelector('figcaption').textContent=t(`${count}/${ends.length} scenes passed. Scene 211 shown after turn 7. Height change ${dz} mm. Pads touching the cap ${events[6].pads}.`,`${count}/${ends.length} 个场景通过。图为种子 211 的第 7 步结束时，管身高度变化 ${dz} 毫米，接触管盖的指垫数为 ${events[6].pads}。`);
   box.querySelectorAll('[data-probe]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.probe===caseKey)));
 }
 box.querySelectorAll('[data-probe]').forEach(b=>b.onclick=()=>{caseKey=b.dataset.probe;probe()});
 box.open=location.hash==='#turn-switches';
 loadHistory();probe();
}

const earlyTrials=await (await fetch('./research/early-submit-20261220.json')).json();
let earlyArm='early';
function earlyPanel(t){
 const modes=['early','wait','release'];
 const titles=[t('Immediate','立即提交'),t('Hold 0.4 s','保持 0.4 秒'),t('Release 0.4 s','松开 0.4 秒')];
 root.insertAdjacentHTML('beforeend',`<details class="result-more" id="early-submit">
 <summary>${t('Can a transfer pass while the gripper still holds the tube?','试管仍被夹住，转移任务也能通过吗？')}</summary>
 <p class="d-note">${t('We lowered the tube in 12 new scenes and changed only the action before submission. One second after scoring, we raised the tool by 100 mm with the gripper command unchanged. The test leaves the original score intact.','在 12 个新场景中将试管降至目标位置，只改变提交前的操作。评分一秒后，在夹爪指令不变的条件下让末端上升 100 毫米。这次检查保留原有成绩。')}</p>
 <div class="cross-body"><div><h3>${t('Scene 1701 · Scripted control','场景 1701 · 脚本对照')}</h3>
 <div class="step-actions">${modes.map((a,i)=>`<button type="button" data-early="${a}">${titles[i]}</button>`).join('')}</div>
 <div class="hold-frames">${[t('Submission','提交时'),t('After probe','抬升后')].map(s=>`<figure><img alt="${s}" width="960" height="720"><figcaption>${s}</figcaption></figure>`).join('')}</div>
 </div><div><h3>${t('Submission and withdrawal','提交与抬升检查')}</h3>
 <table><thead><tr><th></th>${titles.map(v=>'<th>'+v+'</th>').join('')}</tr></thead>
 <tbody>${[[t('Passed','通过'),e=>e[0].predicate],[t('Both pads touch','双侧接触'),e=>e[0].pads===2],[t('Tube rises >50 mm','试管上升超过 50 mm'),e=>e[2].height-e[1].height>50]].map(([s,test])=>`<tr><th scope="row">${s}</th>${modes.map(a=>'<td>'+Object.values(earlyTrials).filter(r=>r.arm===a&&test(r.events.slice(-3))).length+'/16</td>').join('')}</tr>`).join('')}</tbody></table>
 <p class="probe-note" role="status"></p>
 <a href="./research/early-submit-20261220.json">${t('All 36 records','全部 36 条记录')} ↗</a></div></div></details>`);
 const panel=root.querySelector('#early-submit');
 function update(){
   const [s,h,x]=earlyTrials['1701-'+earlyArm].events.slice(-3);
   const dz=(x.height-h.height).toFixed(1);
   panel.querySelectorAll('img').forEach((img,i)=>{img.src='./research/grip-'+earlyArm+'-'+(i?'probe':'submit')+'.png'});
   panel.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.early===earlyArm)));
   panel.querySelectorAll('tr').forEach(tr=>[...tr.children].forEach((cell,i)=>cell.classList.toggle('cross-current',i-1===modes.indexOf(earlyArm))));
   panel.querySelector('.probe-note').textContent=t(`Scene 1701 passed. At submission, ${s.pads} pads touched the cap. Tube height changed by ${dz} mm during withdrawal.`,`场景 1701 通过。提交时有 ${s.pads} 个指垫接触管盖。抬升过程中管身高度变化 ${dz} 毫米。`);
 }
 panel.querySelectorAll('button').forEach(b=>b.onclick=()=>{earlyArm=b.dataset.early;update()});
 panel.open=location.hash==='#early-submit';
 update();
}

function render(){
 const t=(en,zh)=>getLanguage()==='zh'?zh:en;
 const task=r=>r.source==='procedure'?t('Cap + procedure','开盖＋流程'):r.task==='transfer'?t('Transfer','转移'):t('Cap removal','开盖');
 const rule=k=>k==='point'?t('Click','点击'):k==='gap'?t('Fill gaps','填补间隔'):t('Letter','字母');
 const scene=r=>t('Scene ','场景 ')+(r.seed===211?1:2);
 const groups=[0,12,48].flatMap(i=>['point','label'].map(origin=>data.runs.filter(r=>task(r)===task(data.runs[i])&&r.origin===origin)));
 root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">AutoBio / MuJoCo</p><h2>${t('Same answers, different actions','相同回答，不同动作')}</h2></div>
 <p>${t(`We replayed 108 runs from nine systems, keeping every answer fixed. Of 31 failed click runs, ${recovered} passed by letter. Conversely, ${lost} of the 35 successful letter runs failed by click.`,`我们保留九个系统在 108 次实验中的原始回答，分别按坐标和字母回放。原本点击失败的 31 次中，改用字母后有 ${recovered} 次通过。原本按字母成功的 35 次中，改为点击后有 ${lost} 次失败。`)}</p></div>
 <div class="d-grid"><div><h3>${t('Passes in each group of 16','每组 16 次中有几次通过？')}</h3>
 <p>${t('Each reply gives a button letter and a click location. Rows describe the original run. Columns show how we replayed it. Bold counts match the original scores.','每条回答同时给出按钮字母和点击位置。行表示原实验的任务和操作方式，列表示回放方式。粗体为复现的原始成绩。')}</p>
 <table class="d-count"><thead><tr><th>${t('Source','来源')}</th>${keys.map(k=>'<th>'+rule(k)+'</th>').join('')}</tr></thead>
 <tbody>${groups.map(g=>'<tr><th scope="row">'+task(g[0])+' · '+rule(g[0].origin)+'</th>'+keys.map(k=>'<td class="'+(g[0].origin===k?'d-orig':'')+'">'+g.filter(r=>r.results[k].success).length+'/'+g.length+'</td>').join('')+'</tr>').join('')}</tbody></table>
 <p class="d-example">${t('In the second transfer scene, GPT-5.6 Terra missed Grip, tried again and moved the tube. Replaying the same answers by letter issued Grip twice. The transfer failed.','在第二个转移场景里，GPT-5.6 Terra 第一次没点中夹取按钮，重试后成功转移了试管。按字母回放时，夹取动作执行了两次，转移失败。')}</p></div>
 <div><label for="dispatch-choice">${t('Inspect a recorded run','查看一条记录')}</label>
 <select id="dispatch-choice">${groups.map(g=>'<optgroup label="'+task(g[0])+' · '+rule(g[0].origin)+'">'+g.map(r=>'<option value="'+data.runs.indexOf(r)+'">'+names[r.model]+' · '+scene(r)+' · '+task(r)+' · '+rule(r.origin)+'</option>').join('')+'</optgroup>').join('')}</select>
 <div class="d-path" aria-live="polite"></div></div></div>
<p class="d-note">${t('Replay ends at Submit or the last recorded reply. If a different action changes the screen, later replies still follow the original images. Replay scores are separate from live trials.','回放在提交或用完回答时结束。如果动作改变了画面，后续回答仍然基于原画面。回放结果与实时实验分开统计。')}
 <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/DISPATCH.md">${t('Method','方法')} ↗</a> · <a href="./research/dispatch-20261220.json">${t('72 original records','原有 72 条记录')} ↓</a> · <a href="./research/gpt-replay-20261220.json">${t('24 GPT-5.6 records','24 条 GPT-5.6 记录')} ↓</a> · <a href="./research/astra-replay-20261221.json">${t('12 Astra records','12 条 Astra 记录')} ↓</a></p>
 <p class="d-note">${t('For the first six models we also let each button cover half the gap to its neighbor. This changed actions in 18 of 72 runs and never changed the outcome.','前六个模型还测试了将按钮间隔平分给相邻按钮的方案。72 次中有 18 次动作发生变化，最终成败均未改变。')}</p>`;
 const select=root.querySelector('select');
 function show(){
  const r=data.runs[selected], keys=r.results.gap?['point','gap','label']:['point','label'];
  const paths=keys.map(k=>r.results[k]);
  const turns=r.turn_count;
  const rows=[];
  for(let i=1;i<=turns;i++){
   const cells=paths.map(p=>{
    const e=p.events.find(v=>v.turn===i);
    if(!e)return p.submitted&&p.events.at(-1).turn<i?'—':t('No action','无动作');
    return t(e.skill.replaceAll('_',' '),skills[e.skill])+(e.error?t(' (rejected)','（被拒）'):'');
   });
   rows.push('<tr class="'+(new Set(cells).size>1?'d-changed':'')+'"><th scope="row">'+i+'</th>'+cells.map(s=>'<td>'+s+'</td>').join('')+'</tr>');
  }
  const errors=r.positions?['Tube','Cap'].map((obj,i)=>'<tr><th>'+t(obj,i?'管盖':'管身')+'</th>'+keys.map(k=>'<td>'+r.positions[k].at(-1)[i?3:1].toFixed(1)+'</td>').join('')+'</tr>').join(''):'';
  root.querySelector('.d-path').innerHTML=`<table><thead><tr><th>${t('Turn','步数')}</th>${keys.map(k=>'<th>'+rule(k)+'</th>').join('')}</tr></thead><tbody>${rows.join('')}</tbody><tfoot><tr><th>${t('End','结束')}</th>${paths.map(p=>'<td>'+(!p.submitted?t('No submit','未提交'):p.success?t('Pass','通过'):t('Fail','失败'))+'</td>').join('')}</tr>${errors}</tfoot></table>
  <small>${t('Shading marks different actions or controller responses.','底色标出动作或执行结果不同的步骤。')} ${errors?t('Tube and cap values give the final horizontal distance to the target in mm.','管身和管盖数值为最终距目标的水平距离，单位为毫米。'):''}</small>`;
 }
 select.value=selected;
 select.onchange=()=>{selected=Number(select.value);show()};
 show();
 conflictPanel(t);
 subsetPanel(t);
 earlyPanel(t);
 showShift(t);
 scenePanel(t);
 latePanel(t);
 placementPanel(t);
 interiorPanel(t);
 motionPanel(root,t);
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#dispatch')root.scrollIntoView({behavior:'instant'});

if(location.hash==='#submit-conflicts')root.querySelector('#submit-conflicts').scrollIntoView({behavior:'instant'});

if(location.hash==='#turn-switches')root.querySelector('#turn-switches').scrollIntoView({behavior:'instant'});

if(location.hash==='#early-submit')root.querySelector('#early-submit').scrollIntoView({behavior:'instant'});

if(location.hash==='#late-lift')root.querySelector('#late-lift').scrollIntoView({behavior:'instant'});

if(location.hash==='#lift-slots')root.querySelector('#lift-slots').scrollIntoView({behavior:'instant'});

if(location.hash==='#interior')root.querySelector('#interior').scrollIntoView({behavior:'instant'});
