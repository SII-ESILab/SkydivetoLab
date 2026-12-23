import {getLanguage} from './i18n.mjs';
const root='./research/screen-20261220/';
const pick=(en,cn)=>getLanguage()==='zh'?cn:en;
const node=(tag,text,css)=>{
  const el=document.createElement(tag);
  if(text!=null)el.textContent=text;
  if(css)el.className=css;
  return el;
};
const mount=(id)=>document.getElementById(id);
async function get(file){
  const response=await fetch(root+file+'.json');
  if(!response.ok)throw Error('Missing study '+file);
  return response.json();
}
const summary=await get('study-summary');
const systems=await (await fetch('./research/task-comparison.json?rev=62')).json();
const overview=mount('comparison');
let taskSet=0,rows;
function compare(){
  const tabs=[pick('All tasks','全部任务'),pick('Robot','机械臂'),pick('Scientific software','科学软件')];
  const labels=[pick('Transfer','试管转移'),pick('Cap removal','开盖'),pick('Pipetting','移液'),pick('Lid closure','合盖'),
    pick('Point','单点能谱'),pick('Mapping','元素分布图'),pick('Microscope','显微镜扫描'),pick('Diffraction','衍射扫描')];
  mount('comparison-title').textContent=pick('Ten agents, eight laboratory tasks','十个智能体，八项实验室任务');
  mount('comparison-intro').textContent=pick('Each cell shows successes over trials. The 200 trials cover two scenes per robot task and three runs per scientific software task for each agent.',
    '每格为成功次数与实验次数之比。每个智能体在每项机械臂任务中测试两个场景，每项科学软件任务重复三次，共 200 次实验。');
  mount('comparison-note').textContent=pick('Nine models used the same screenshot controller through their APIs. Skydive operated the mouse through Freefall. All ten agents used the same shuffled robot panel.',
    '九个模型通过 API 使用相同的截图控制器，Skydive 通过 Freefall 操作鼠标。十个智能体均使用相同的随机排列机械臂面板。');
  mount('task-filter').setAttribute('aria-label',pick('Tasks to display','显示任务'));
  for(const button of overview.querySelectorAll('[data-set]')){
    const id=Number(button.dataset.set);
    button.textContent=tabs[id];
    button.setAttribute('aria-pressed',String(taskSet===id));
    button.onclick=()=>{taskSet=id;compare()};
  }
  const table=node('table'), header=table.createTHead(), top=header.insertRow(), sub=header.insertRow();
  table.setAttribute('aria-labelledby','comparison-title');
  table.setAttribute('aria-describedby','comparison-intro comparison-note');
  const system=node('th',pick('System','系统'));system.rowSpan=2;system.scope='col';top.append(system);
  const visible=i=>taskSet===0 || (i<4?1:2)===taskSet;
  for(const [id,count] of [[1,4],[2,4]]){
    if(taskSet && taskSet!==id)continue;
    const group=node('th',tabs[id],id===1?'comparison-arm-heading':'comparison-lab-heading');
    group.scope='colgroup';group.colSpan=count;top.append(group);
  }
  labels.forEach((name,i)=>{
    if(!visible(i))return;
    const th=node('th',name,i<4?'comparison-arm-heading':'comparison-lab-heading');th.scope='col';sub.append(th);
  });
  const body=table.createTBody();
  for(const [name,...scores] of rows){
    const row=body.insertRow(), title=node('th',name);title.scope='row';row.append(title);
    scores.forEach((score,i)=>{
      if(!visible(i))return;
      const td=row.insertCell(), [n,total]=score.split('/');
      td.textContent=score;
      td.className=n===total?'passed':+n>0?'partial':'';
    });
  }
  const scroll=mount('comparison-grid');
  scroll.replaceChildren(table);
  scroll.scrollLeft=0;
  scroll.tabIndex=0;
  scroll.setAttribute('role','region');
  scroll.setAttribute('aria-labelledby','comparison-title');
}
if(overview){
  const csv=await (await fetch('./research/table1.csv')).text();
  rows=csv.trim().split(/\r?\n/).slice(1).map(line=>line.split(','));
  compare();
  window.addEventListener('languagechange',compare);
}
let metric='passes';
function table(target,groups,labels,items,robots){
  const wrap=node('div',null,'c-table-scroll'), t=node('table',null,'c-table screen-table');
  const header=t.createTHead(), h=header.insertRow(), sub=header.insertRow();
  const title=node('th',pick('Model','模型'));title.rowSpan=2;h.append(title);
  for(const [name,n] of groups){
    const c=node('th',name);c.colSpan=n;c.scope='colgroup';h.append(c);
  }
  for(const label of labels)sub.append(node('th',label));
  const body=t.createTBody();
  for(const [name,...values] of items){
    const row=body.insertRow(), heading=node('th',name);
    heading.scope='row';row.append(heading);
    values.forEach((v,i)=>{
      const cell=row.insertCell();cell.textContent=v;
      if(robots&&v.includes('/')&&metric==='passes')cell.className='tone'+v.split('/')[0];
      if(!robots&&i<8)cell.className=v.includes('/')?'checks':'no-score';
    });
  }
  wrap.append(t);target.replaceChildren(wrap);
}
function render(){
  const s=summary.models, isScore=metric==='passes';
  const prompts=[pick('Point','坐标'),pick('Letter','字母')];
  if(mount('robot-matrix')){
    const counts=s.map(({name,robot:r,guided:g,})=>isScore?
      [name,...r.tube,...r.cap,...g.cap]:[name,r.valid+'/'+r.replies,r.agreement+'%',r.calls,g.valid+'/'+g.replies,g.agreement+'%',g.calls]);
    const diag=[pick('Valid','有效回复'),pick('Agree','一致率'),pick('Calls','请求数')];
    for(const {name,robot:r,guided:g} of systems.filter(s=>s.client==='codex')){
      counts.push(isScore?[name,...r.tube,...r.cap,...g.cap]:
        [name,r.valid+'/'+r.replies,r.agreement+'%',r.calls,g.valid+'/'+g.replies,g.agreement+'%',g.calls]);
    }
    table(mount('robot-matrix'),isScore?[[pick('Tube transfer','试管转移'),2],[pick('Cap removal','双臂开盖'),2],[pick('Cap + steps','开盖加步骤'),2]]:
      [[pick('Original tasks','原始任务'),3],[pick('With steps','提供步骤'),3]],
      isScore?[...prompts,...prompts,...prompts]:[...diag,...diag],counts,true);
    mount('robot-note').textContent=isScore?
      pick('Two starting scenes per cell. Each reply names a button and gives a point. Only one controls the robot. Astra hit the named button on all 100 replies. Its failed cap run included a controller error after the grippers reopened.',
      '每格涵盖两个初始场景。模型同时给出按钮字母和坐标，只按其中一项执行。Astra 的 100 次坐标均命中所报按钮。唯一失败的开盖过程中，夹爪重新张开后控制器报错。'):
      pick('Valid replies / total replies. Agreement is the share of valid points hitting the named button. Calls is the median number of requests per run.',
      '有效回复数 / 总回复数。一致率指有效坐标命中所报字母按钮的比例。请求数为每次运行的中位数。');
  }
  if(mount('instrument-matrix')){
    const states={N:pick('Unsubmitted','未提交'),U:pick('Interrupted','中断'),P:pick('Not started','未启动')};
    const pairs=[pick('Standard','原说明'),pick('+ Notes','加笔记')];
    table(mount('instrument-matrix'),[[pick('Point spectrum','单点能谱'),2],[pick('Element map','元素分布图'),2],[pick('Microscope','显微镜扫描'),2],[pick('Diffraction','衍射扫描'),2],[pick('Replies','回复'),2]],
      [...pairs,...pairs,...pairs,...pairs,pick('Total','总数'),pick('Invalid','无效')],
      [...s,...systems.filter(row=>row.instrument)].map(({name,instrument:r})=>[name,...r.checks.map(v=>states[v]??v),r.replies,r.invalid]),false);
  }
}
for(const button of document.querySelectorAll('[data-robot-metric]')){
  button.onclick=()=>{
    metric=button.dataset.robotMetric;
    for(const b of document.querySelectorAll('[data-robot-metric]'))b.setAttribute('aria-pressed',String(b===button));
    render();
  };
}
render();
window.addEventListener('languagechange',render);

if(mount('study-replay')){
  const [base,sop]=await Promise.all(['api-robots','api-procedure'].map(get));
  const choices=[
    ['robots',3,8,'DeepSeek · transfer · point','DeepSeek · 转移 · 坐标'],
    ['robots',2,8,'DeepSeek · transfer · letter','DeepSeek · 转移 · 字母'],
    ['robots',34,8,'Kimi · transfer · point','Kimi · 转移 · 坐标'],
    ['procedure',2,1,'DeepSeek · cap + steps · point','DeepSeek · 开盖加步骤 · 坐标'],
    ['procedure',3,1,'DeepSeek · cap + steps · letter','DeepSeek · 开盖加步骤 · 字母']
  ];
  let current=0, step=8;
  const fmt=x=>String(x).padStart(2,'0'),select=mount('trace-picker'),slider=mount('trace-step');
  const labels={
    approach_tube:'接近试管',lift_tube:'抬起试管',open_gripper:'张开夹爪',grip_tube:'夹持试管',transfer_tube:'转移试管',lower_tube:'放下试管',
    release_tube:'松开试管',withdraw:'撤回',submit:'提交',open_grippers:'张开夹爪',approach_cap:'接近管盖',grip_cap:'夹持管盖',
    lift_to_workspace:'提升到工作区',support_tube:'支撑试管',unscrew_cap:'旋开管盖'
  };
  function draw(){
    const [key,n]=choices[current], run=(key==='robots'?base:sop).attempts[n],t=run.turns[step-1];
    const [left,top,right,bottom]=run.layout[t.label][1];
    mount('trace-image').src=root+'frames/'+key+'-'+fmt(n)+'/'+fmt(step-1)+'.png';
    const x=Math.round(t.x*1023/1000), y=Math.round(t.y*639/1000);
    const coords=(u,v)=>({left:(100*u/1024)+'%',top:(100*v/640)+'%'});
    Object.assign(mount('trace-box').style,coords(left,top),{width:(100*(right-left+1)/1024)+'%',height:(100*(bottom-top+1)/640)+'%'});
    Object.assign(mount('trace-dot').style,coords(x,y));
    mount('trace-target').textContent=t.label+'  ·  '+pick(run.layout[t.label][0].replaceAll('_',' '),labels[run.layout[t.label][0]]);
    mount('trace-point').textContent=(t.hit||pick('Miss','未命中'))+'  ·  ('+x+', '+y+')';
    mount('trace-action').textContent=t.skill?pick(t.skill.replaceAll('_',' '),labels[t.skill]):pick('No action','无动作');
    mount('trace-result').textContent=pick('Run outcome · Seed ','本回合结果 · 种子 ')+run.seed+'  ·  '+(run.success?pick('Passed','通过'):run.status==='unsubmitted'?pick('No submission','未提交'):pick('Failed','失败'));
    mount('trace-count').textContent=step+' / '+run.turns.length;
    slider.max=run.turns.length;slider.value=step;
    mount('trace-prev').disabled=step===1;mount('trace-next').disabled=step===run.turns.length;
  }
  function localize(){
    select.replaceChildren(...choices.map(c=>node('option',pick(c[3],c[4]))));select.selectedIndex=current;
    draw();
  }
  select.onchange=()=>{current=select.selectedIndex;step=choices[current][2];draw();};
  slider.oninput=()=>{step=Number(slider.value);draw();};
  mount('trace-prev').onclick=()=>{step--;draw();};
  mount('trace-next').onclick=()=>{step++;draw();};
  window.addEventListener('languagechange',localize);localize();
  if(['#study-replay','#screen-instruments','#methods','#systems','#ledgers'].includes(location.hash))document.querySelector(location.hash)?.scrollIntoView({behavior:'instant'});
}
