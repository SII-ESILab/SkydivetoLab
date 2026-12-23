import {getLanguage} from './i18n.mjs';
let data,metric='completion';
const zh=()=>getLanguage()==='zh',pick=(en,cn)=>zh()?cn:en;
const make=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
function localize(){for(const e of document.querySelectorAll('[data-en][data-zh]'))e.textContent=zh()?e.dataset.zh:e.dataset.en;render();}
function render(){
 if(!data)return;
 const root=document.getElementById('curated-system-table');
 if(root){
  root.setAttribute('data-no-translate','');const scroll=make('div',undefined,'c-table-scroll'),table=make('table',undefined,'c-table'),thead=make('thead'),tr=make('tr');
  for(const name of [pick('Agent system','代理系统'),pick('EDS point','EDS 点分析'),pick('EDS area','EDS 区域'),pick('SEM scan','SEM 采集'),pick('XRD scan','XRD 采集'),pick('Unknown','未知')])tr.append(make('th',name));thead.append(tr);table.append(thead);const body=make('tbody');
  for(const r of data.primary){const row=make('tr'),label=make('td');label.append(make('span',r.system==='skydive'?'Skydive':r.system.endsWith('sol')?'CLI / Sol':'CLI / Terra','system-label'),make('small',r.system==='skydive'?'Freefall 0.4.2':pick('Requested CLI identifier','CLI 模型请求标识')));row.append(label);
   for(const g of r.tasks){const cell=make('td');if(metric==='completion'){cell.append(make('b',`${Math.round(g.successes/g.scored_attempts*100)}%`),make('small',`${g.successes}/${g.scored_attempts} ${pick('scored','有效评分')}`));cell.title=pick('Wilson 95%: ','Wilson 95% 区间：')+g.wilson95.map(x=>(x*100).toFixed(1)).join('–')+'%';}
    else cell.append(make('b',`${g.median_submitted_wall_s.toFixed(1)} s`),make('small',`n=${g.submitted_time_n} ${pick('submitted','提交')}`));row.append(cell);}
   row.append(make('td',String(r.infrastructure_unknown)));body.append(row);
  }table.append(body);scroll.append(table);root.replaceChildren(scroll);
 }
 const methods=document.getElementById('curated-method-table');
 if(methods){methods.setAttribute('data-no-translate','');const scroll=make('div',undefined,'c-table-scroll'),table=make('table',undefined,'c-table method'),thead=make('thead'),tr=make('tr');
 for(const h of [pick('CLI label','CLI 标识'),pick('Method','方法'),pick('Pass / scored','通过 / 有效评分'),'U',pick('Time (s)','用时（秒）'),pick('Requests','请求数'),pick('Text reads','正文读取')])tr.append(make('th',h));thead.append(tr);table.append(thead);const body=make('tbody');
 const titles=[['Calibration · operational note','标定 · 操作笔记'],['Fixed serial route · separate planner','固定稀释路线 · 独立规划器'],['Variable serial route · separate planner','变化稀释路线 · 独立规划器'],['XRD · source-skill query component','XRD · 来源技能查询组件']];
 for(const [i,s] of data.studies.entries()){
  const group=make('tr',undefined,'study-group'),cell=make('td',pick(...titles[i])+' · '+s.budget);cell.colSpan=7;group.append(cell);body.append(group);
  for(const g of s.rows){const row=make('tr'),method=g.condition==='direct'?pick('Direct','直接执行'):i===0?pick('Operational note','操作笔记'):i===3?pick('Query enabled','允许查询'):pick('Plan + act','规划并执行');
   for(const v of [g.model.endsWith('sol')?'Sol':'Terra',method,`${g.successes}/${g.scored}`,g.unknown,g.time_s.toFixed(1),g.calls,g.reads===null?'—':g.reads])row.append(make('td',String(v)));body.append(row);}
 }table.append(body);scroll.append(table);methods.replaceChildren(scroll);}
}
for(const b of document.querySelectorAll('[data-metric]'))b.addEventListener('click',()=>{metric=b.dataset.metric;document.querySelectorAll('[data-metric]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.metric===metric)));render();});
window.addEventListener('languagechange',localize);localize();
try{const response=await fetch('./research/curated-results.json');if(!response.ok)throw Error('Unavailable');data=await response.json();if(data.schema!=='skydivetolab.curated-results.v1'||data.new_agent_trials!==0||data.primary?.length!==3||data.studies?.length!==4)throw Error('Unexpected snapshot');for(const row of data.primary)if(row.tasks?.length!==4)throw Error('Incomplete primary comparison');render();}
catch{const e=document.getElementById('curated-system-table');if(e)e.textContent=pick('Comparison unavailable. See the full evidence archive.','对照数据暂不可用，请查看完整证据页。');}
const observer=new IntersectionObserver(es=>{for(const e of es)if(!e.isIntersecting)e.target.pause();},{threshold:.05});document.querySelectorAll('video').forEach(v=>observer.observe(v));
