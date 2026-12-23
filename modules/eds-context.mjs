import {getLanguage} from './i18n.mjs';
const root=document.getElementById('eds-context');
const data=await (await fetch('./research/eds-area-20261220.json')).json();
const pick=(en,zh)=>getLanguage()==='zh'?zh:en;
const cases=[[true,false],[true,true],[false,false],[false,true]];
let chosen=0;
const guidance=await (await fetch('./research/eds-control-20261220.json')).json();
let selectedRun=4;
function renderControl(t){
 const arms={procedure:t('Procedure','流程'),visual:t('+ Visual rule','加判断规则'),sequence:t('+ Step cue','加逐步提示')};
 const labels={'area-btn':'Area','point-btn':'Point','close-area':t('Close','关闭'),'btn-label':'Label','btn-maps':'Maps','btn-elements':'Elements','btn-composite':'Composite','instrument-submit':t('Submit','提交'),wait:t('Wait','等待'),background:t('Background','背景')};
 const target=a=>labels[a.target?.id||a.action.action];
 root.insertAdjacentHTML('beforeend',`<div id="eds-control"><div class="c-heading"><div><p class="c-kicker">EDS / DeepSeek-V4.1-Flash-1214</p>
 <h2>${t('One screen, three next moves','同一画面，三种选择')}</h2></div>
 <p>${t('Eight of nine runs reached the same seventh frame after closing Maps. Five clicked Elements, two clicked the disabled Label button and one submitted. The ninth took the Point route and ended on turn five.','九次运行中，八次关闭 Maps 后的第七帧完全相同。五次点击 Elements，两次点了禁用的 Label，一次直接提交。另一次选择了 Point，在第五步就已结束。')}</p></div>
 <div class="eds-grid"><div><h3>${t('What did the model click on turn 7?','第七步，模型点了哪里？')}</h3>
 <p>${t('Choose a run to see all actions. Each row counts runs that passed all four checks. Each column is a repeat with a different prompt order.','点击格子查看完整操作。行名下方是通过全部四项检查的次数。每列为一轮重复，三种提示的出场顺序轮换。')}</p>
 <div class="eds-runs"><span>${t('Passed','通过次数')}</span>${[1,2,3].map(i=>'<span>'+t('Block '+i,'第 '+i+' 轮')+'</span>').join('')}</div></div>
 <div class="eds-path" aria-live="polite"></div></div>
 <p class="study-meta">${t('All nine started with the Area procedure and no action history. The visual rule described how to read the active view. The step cue supplied the next objective by turn number, even after mistakes. These three assisted runs are scored separately.','九次均提供面扫描流程，不提供动作历史。判断规则说明如何识别当前视图。逐步提示按步数给出下一目标，即使点错也照常推进。这三次带引导的运行单独计分。')} <a href="./research/eds-control-20261220.json">${t('Run data','操作记录')} ↗</a></p></div>`);
 const grid=root.querySelector('.eds-runs'),path=root.querySelector('.eds-path');
 function choose(r){
  selectedRun=r.cell;
  grid.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.run===selectedRun)));
  const score=r.passed?r.passed.length+'/4 '+t('checks passed','项通过'):t('No submission','未提交');
  path.innerHTML=`<h3>${arms[r.condition]} · ${t('Block '+(r.block+1),'第 '+(r.block+1)+' 轮')}</h3>
   <p>${score} · ${r.turns.length} ${t('actions','步')}</p><ol>${r.turns.map(a=>'<li>'+target(a)+(a.target?.disabled?t(' (disabled)','（禁用）'):'')+'</li>').join('')}</ol>
   ${r.post_submit_screenshot_timeout?'<small>'+t('After submission the screenshot timed out. The server saved the score.','提交后截图超时，服务端已保存得分。')+'</small>':''}`;
 }
 for(const [key,name] of Object.entries(arms)){
  const row=guidance.runs.filter(r=>r.condition===key);
  grid.insertAdjacentHTML('beforeend','<span>'+name+'<strong>'+row.filter(r=>r.success).length+'/3</strong></span>');
  for(const r of row){
   const b=document.createElement('button');
   b.textContent=r.turns[6]?target(r.turns[6]):t('Ended at 5','第 5 步结束');
   b.dataset.run=r.cell;
   b.className=r.success?'passed':'';
   b.setAttribute('aria-label',[name,r.block+1,b.textContent].join(' · '));
   b.onclick=()=>choose(r);
   grid.append(b);
  }
 }
 choose(guidance.runs.find(r=>r.cell===selectedRun));
}

const checklist=await (await fetch('./research/eds-index-20261220.json')).json();
let selection=0;
function renderRepair(t){
 const pairs=[checklist.replay,...checklist.other_replays.map(r=>r.comparison)];
 const names={'modal-area':t('Overlay','遮罩层'),'close-area':t('Close','关闭'),'elements-div':t('Element panel','元素面板'),'map-div':t('Map panel','地图面板'),'title-modal-area':t('Dialog title','弹窗标题'),'btn-elements':'Elements','btn-composite':'Composite','btn-maps':'Maps','instrument-submit':t('Submit','提交')};
 const notes=[
  t('The dialog blocked the next two clicks. After it closed, those exact points activated Elements and Composite. The same final click submitted the map.','弹窗拦住了接下来的两次点击。关掉弹窗后，同样的两个点分别激活了 Elements 和 Composite。最后一击提交了合成图。'),
  t('Moving click four closed the dialog. The next two clicks landed on panels and skipped Maps. Elements and Composite remained disabled. We restored the first two replies on identical frames after an interruption.','第 4 步关掉弹窗后，后两次点击落在面板上，跳过了 Maps。Elements 和 Composite 仍不可用。本次运行曾中断，恢复时核对了前两帧并复用了两条原回答。'),
  t('This time click five opened Maps. Click six landed on the new dialog title. The overlay blocked both remaining map controls.','这一次第 5 步打开了 Maps。第 6 步点在新弹窗的标题上，后两次制图操作又被遮罩层拦住了。')
 ];
 root.insertAdjacentHTML('beforeend',`<div id="eds-repair"><div class="c-heading"><div><p class="c-kicker">EDS / DeepSeek-V4.1-Flash-1214</p>
 <h2>${t('Can one click change the outcome?','改一次点击，能完成制图吗？')}</h2></div>
 <p>${t('In six new Area runs, DeepSeek received the full nine-step checklist. The list alone yielded 0/3 passes. Adding the turn number also yielded 0/3. All three numbered runs first went off course when closing a dialog.','六次新的面扫描实验都给出了完整的九步清单。只给清单和加上当前步号，两组各运行三次，都没有通过。加步号的三次运行，都是在关弹窗时第一次偏离参考流程。')}</p></div>
 <div class="eds-grid"><div><h3>${t('Replay the three numbered runs','回放带步号的三次运行')}</h3>
 <p>${t('We moved the first missed Close to the center of the × button, then replayed the remaining points. Choose a run to compare the controls that received each click.','我们把第一次没点中的关闭操作移到 × 按钮中心，原样回放后续坐标。选择一次运行，对比每次点击实际落到的控件。')}</p>
 <div class="repair-tabs"></div><p class="repair-note" aria-live="polite"></p></div>
 <div class="repair-output"></div></div>
 <p class="study-meta">${t('Each row shows a turn. Only the highlighted point moved. Coordinates are pixels in a 1280 × 900 viewport. The recorded and modified replays used no further model calls and contribute no agent scores.','每行代表一步，仅高亮行的点击位置有变化。坐标单位为像素，画面为 1280 × 900。两种回放都没有再次调用模型，均不计入模型成绩。')} <a href="./research/eds-index-20261220.json">${t('Run data','操作记录')} ↗</a></p></div>`);
 const tabs=root.querySelector('.repair-tabs'), table=root.querySelector('.repair-output');
 function show(k){
  selection=k;
  const pair=pairs[k],turns=pair[0].turns;
  const point=a=>Math.round(a.x*1.279)+', '+Math.round(a.y*.899);
  const start=turns.findIndex((r,i)=>point(r.action)!==point(pair[1].turns[i].action));
  tabs.querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-pressed',String(j===k)));
  root.querySelector('.repair-note').textContent=notes[k];
  const cell=r=>'<td>'+names[r.target.id]+(r.target.disabled?t(' (disabled)','（禁用）'):'')+'<small>'+point(r.action)+'</small></td>';
  table.innerHTML=`<table><caption>${t('What received the click?','实际点击位置')}</caption><thead><tr><th>${t('Turn','步数')}</th><th>${t('Original','原始点击')}</th><th>${t('Corrected click','修正关闭操作后')}</th></tr></thead>
  <tbody>${turns.map((r,i)=>i<start?'':'<tr><th scope="row">'+(i+1)+'</th>'+cell(r)+cell(pair[1].turns[i])+'</tr>').join('')}</tbody>
  <tfoot><tr><th>${t('Checks','通过项')}</th>${pair.map(r=>'<td>'+r.passed.length+'/4</td>').join('')}</tr></tfoot></table>`;
 }
 pairs.forEach(([a,b],i)=>{
  const btn=document.createElement('button');
  btn.innerHTML=t('Run '+(i+1),'第 '+(i+1)+' 次')+'<strong>'+a.passed.length+'/4 → '+b.passed.length+'/4</strong>';
  btn.onclick=()=>show(i);tabs.append(btn);
 });
 show(selection);
}

function render(){
 const t=pick;
 root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">03B / EDS</p><h2>${t('One frame, four prompts','同一张图，四种提示')}</h2></div>
 <p>${t('In an Area run, Qwen4-Max clicked a disabled button one row below Maps. We held that frame fixed and asked for the next click four times per prompt.','Qwen4-Max 做面扫描时点到了 Maps 下方灰色的按钮。我们固定这一帧，用四种提示分别重测四次。')}</p></div>
 <div class="eds-grid">
 <div><h3>${t('Where the task broke down','从单步点击到完整制图')}</h3>
 <p>${t('DeepSeek and Qwen4-Max hit all 48 targets on six isolated screens. In six separate runs, both models selected Area and submitted, but none displayed the composite.','DeepSeek 和 Qwen4-Max 在六张单独画面上共命中 48/48 次。另做六次连续操作，两个模型都选对了 Area 并提交，但都没显示合成图。')}</p>
 <table><caption>${t('Checks passed at submission','提交时通过的检查项')}</caption>
 <thead><tr><th>${t('Guidance','说明')}</th><th>DeepSeek</th><th>Qwen4-Max</th></tr></thead><tbody></tbody></table>
 <p class="study-meta">${t('One run per cell. We started the simulator and positioned the page. Models had 12 turns to click or wait.','每格一次。脚本启动模拟器并定位页面，模型最多执行 12 次点击或等待。')}</p></div>
 <div><h3>${t('Which button did it choose?','模型点了哪个按钮？')}</h3>
 <p>${t('Select a cell to see the four predictions. Every prompt includes the Area procedure. The cue explicitly names Maps as the next step.','选一格查看四次点击。四种提示均含 Area 流程，额外提示会明确下一步是打开 Maps。')}</p>
 <div class="eds-pick"><span>${t('Prior actions','历史动作')}</span><span>${t('Procedure','流程')}</span><span>${t('+ Maps cue','另加 Maps 提示')}</span></div>
 <div class="eds-readout" aria-live="polite"></div></div></div>
 <p class="study-summary">${t('These 16 new replies test one selected failure. The original click is excluded. They measure the next decision, so they cannot tell us whether the full task would pass.','这 16 次新回答只针对一个事后选定的失败画面，原始点击不计入。它们只能说明下一步点了哪里，无法推断整个任务能否通过。')}</p>
 <div class="followup">
 <div><h3>${t('Did hiding history help?','省略历史能改善整段操作吗？')}</h3>
 <p>${t('In eight fresh runs with the Area procedure, DeepSeek opened Maps twice in two tries without prior actions and never in two with them. Qwen4-Max submitted on turn three in all four runs. Neither model displayed the composite.','另做八次完整流程测试，均提供 Area 说明。DeepSeek 在省略历史的两次中都打开了 Maps，保留历史的两次中都未打开。Qwen4-Max 四次均在第三步提交。两个模型都没有显示合成图。')}</p></div>
 <div><h3>${t('Was the screen ready?','画面准备好了吗？')}</h3>
 <p>${t('In four more Qwen4-Max runs we removed the pause description from both prompts. Waiting 8 seconds after action two made Label available in both trials. At 1.65 seconds it was unavailable in both. Despite the longer wait, both third clicks landed on disabled Maps.','另做四次 Qwen4-Max 测试，两种提示均删去等待时长说明。第二步后等待 1.65 秒时，Label 两次都不可用。等 8 秒后，Label 两次都可用，但模型两次都点了灰色的 Maps。')}</p></div></div>
 <div class="c-source-list"><a class="c-link" href="./research/eds-followup-20261220.json">${t('12 follow-up runs','12 次后续测试')} ↗</a><a class="c-link" href="./research/eds-dialog-20261220.json">${t('48 replayed clicks','48 次点击回放记录')} ↗</a><a class="c-link" href="./research/eds-area-20261220.json">${t('Runs and retest','连续操作与复测记录')} ↗</a><a class="c-link" href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/EDS_DIALOG.md">${t('Study design','实验设计')} ↗</a></div>`;
 renderControl(t);
 renderRepair(t);
 const tbody=root.querySelector('tbody');
 ['goal','shared','area'].forEach((k,i)=>{
  const r=tbody.insertRow();
  const name=document.createElement('th');
  name.scope='row';name.textContent=t(['Goal only','Shared note','Area note'],['仅目标','通用说明','Area 说明'])[i];r.append(name);
  for(const m of ['deepseek-v4.1-flash-1214','qwen4-max']){
   const run=data.runs.find(v=>v.model===m&&v.condition===k);
   r.insertCell().textContent=run.passed.length+'/4';
  }
 });
 const matrix=root.querySelector('.eds-pick'),detail=root.querySelector('.eds-readout');
 const [l,top,w,h]=data.context.box;
 const buttons=[];
 function show(i){
  chosen=i;
  buttons.forEach((el,j)=>el.setAttribute('aria-pressed',String(i===j)));
  const rows=buttons[i].points;
  detail.innerHTML=`<div class="eds-controls"><b>Maps</b><b>Elements</b></div><div><b>${buttons[i].textContent}</b><div>${t('Click locations in pixels','点击位置（像素）')}</div><div class="eds-points"></div></div>`;
  const board=detail.querySelector('.eds-controls');
  rows.forEach(([x,y],j)=>{
   const b=document.createElement('span');
   b.textContent='('+x+', '+y+')';
   detail.querySelector('.eds-points').append(b);
   const dot=document.createElement('i');
   dot.style.left=(x-l)/w*100+'%';dot.style.top=(y-top)/71*100+'%';
   dot.title=b.textContent;board.append(dot);
  });
 }
 cases.forEach(([history,named],i)=>{
  const rowName=history?t('Five actions','前五步'):t('Omitted','无历史');
  if(!named){const b=document.createElement('span');b.textContent=rowName;matrix.append(b)}
  const btn=document.createElement('button');
  btn.points=data.context.rows.filter(r=>r.history===history&&r.named===named).map(r=>[Math.round(r.action.x*1.279),Math.round(r.action.y*.899)]);
  const count=btn.points.filter(([x,y])=>x>=l&&x<l+w&&y>=top&&y<top+h).length;
  btn.textContent=t(count+'/4 on Maps',count+'/4 命中');
  btn.className=count?'yes':'no';
  btn.setAttribute('aria-label',[rowName,named?t('Maps cue','有提示'):t('Procedure','流程'),btn.textContent].join(' · '));
  btn.onclick=()=>show(i);matrix.append(btn);buttons.push(btn);
 });
 show(chosen);
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#eds-context')root.scrollIntoView({behavior:'instant'});
if(location.hash==='#eds-control')document.getElementById('eds-control').scrollIntoView({behavior:'instant'});
if(location.hash==='#eds-repair')document.getElementById('eds-repair').scrollIntoView({behavior:'instant'});
