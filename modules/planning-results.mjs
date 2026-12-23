// Staged: mount only after both exact cohorts pass the evidence publication gate.
import {getLanguage} from './i18n.mjs';
const root=document.getElementById('planning-panel');
const make=(tag,text,className)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(className)el.className=className;return el;};
const models=['gpt-5.6-sol','gpt-5.6-terra'],conditions=['direct','plan-act'],seeds=[601,602,603];
let data;
function validate(candidate){
 if(candidate.schema!=='skydivetolab.serial-planning-comparison.v1'||candidate.study!=='serial-planning-cli-20261219-v1'||!candidate.complete||!candidate.publication_reviewed||candidate.planned_cells!==12||candidate.completed_cells!==12||candidate.attempts.length!==12||candidate.groups.length!==4||candidate.sources.length!==2||candidate.paired_outcomes.length!==6||candidate.budget_s!==480||candidate.max_requests!==100)throw Error('Incomplete comparison');
 const hex=(s,n)=>typeof s==='string'&&new RegExp(`^[a-f0-9]{${n}}$`).test(s);
 if(!hex(candidate.master_plan_sha256,64)||candidate.sources.some(s=>!hex(s.sha256,64)||!hex(s.plan_sha256,64)||!hex(s.review_sha256,64)||!hex(s.evaluated_implementation_commit,40)))throw Error('Missing provenance');
 const cells=new Set(candidate.attempts.map(r=>[r.model_requested,r.condition,r.scene_seed].join('/')));
 if(cells.size!==12||models.some(m=>conditions.some(c=>seeds.some(s=>!cells.has([m,c,s].join('/'))))))throw Error('Wrong cells');
 for(const m of models)for(const c of conditions){const groups=candidate.groups.filter(g=>g.model_requested===m&&g.condition===c);if(groups.length!==1||groups[0].actual_attempts!==3)throw Error('Wrong groups');}
 const pairs=new Set(candidate.paired_outcomes.map(p=>p.model_requested+'/'+p.scene_seed));
 if(pairs.size!==6||models.some(m=>seeds.some(s=>!pairs.has(m+'/'+s))))throw Error('Wrong pairs');
 for(const r of candidate.attempts){
  if(!Number.isInteger(r.requests)||r.requests<0||r.requests>100||!['submitted','unsubmitted','infrastructure_error'].includes(r.status)||r.status==='infrastructure_error'&&r.outcome!==null||r.status!=='infrastructure_error'&&typeof r.outcome!=='boolean')throw Error('Invalid outcome');
  if(r.status!=='submitted'&&r.submitted_wall_s!==null)throw Error('Invented submission time');
  if(!Number.isInteger(r.planner_requests)||!Number.isInteger(r.worker_requests)||!Number.isInteger(r.unassigned_reserved_requests)||r.requests!==r.planner_requests+r.worker_requests+r.unassigned_reserved_requests)throw Error('Wrong call allocation');
 }
 return candidate;
}
function render(){
 if(!root||!data)return;
 const zh=getLanguage()==='zh',pick=(en,cn)=>zh?cn:en;
 const panel=make('section',undefined,'research-panel model-panel');panel.setAttribute('aria-labelledby','planning-title');
 const heading=make('div',undefined,'section-heading'),text=make('div');
 text.append(make('p',pick('SERIAL DILUTION · SHARED-BUDGET METHOD COMPARISON','串行稀释 · 相同总预算的方法对照'),'eyebrow'));
 const title=make('h2',pick('Plan, act, and count every call.','规划、执行，计入每一次调用。'));title.id='planning-title';text.append(title);heading.append(text);panel.append(heading);
 panel.append(make('p',pick('A separate same-model planner reads screenshots and updates a short operational plan before acting and every eight UI actions. The worker retains its conversation in both conditions. Planning and action requests share the same 480-second, 100-request budget.','独立的同模型规划会话读取截图，在执行前及每八次界面动作后更新简短操作计划。两种条件的执行器均保留会话历史。规划与执行请求共同使用 480 秒、100 次请求的总预算。')));
 const scored=data.attempts.filter(r=>r.status!=='infrastructure_error').length,observedPairs=data.paired_outcomes.filter(p=>p.category!=='unobserved_or_infrastructure').length;
 const stats=make('div',undefined,'benchmark-stats');
 for(const [value,label] of [[data.completed_cells,pick('actual attempts','次实际尝试')],[scored,pick('scored attempts','次有效评分尝试')],[data.completed_cells-scored,pick('unknown infrastructure outcomes','次基础设施结果未知')],[observedPairs,pick('pairs with both task outcomes observed','组任务结果均可观测的配对')]]){const box=make('div');box.append(make('b',value),make('span',label));stats.append(box);}panel.append(stats);
 const chart=make('img');chart.className='model-comparison-chart';chart.src='./media/serial-planning-results.png';chart.alt=pick('All twelve planned outcomes and per-attempt worker/planner request allocation, including infrastructure unknowns','全部十二次预定尝试的结果和逐次执行、规划请求分配，包含基础设施未知结果');panel.append(chart);
 const wrap=make('div',undefined,'benchmark-table-wrap'),table=make('table',undefined,'benchmark-table model-table'),head=make('thead'),h=make('tr');
 for(const label of [pick('Requested CLI model','CLI 模型请求标识'),pick('Method','方法'),pick('Passed / scored','通过 / 有效评分'),pick('95% interval','95% 区间'),pick('Submitted time, median','提交用时中位数'),pick('All calls, median','总请求中位数'),pick('Planner calls, median','规划请求中位数'),pick('Infra','环境故障')])h.append(make('th',label));head.append(h);table.append(head);const body=make('tbody');
 for(const model of models)for(const condition of conditions){
  const g=data.groups.find(g=>g.model_requested===model&&g.condition===condition),tr=make('tr');
  const values=[model,condition==='direct'?pick('Direct worker','直接执行器'):pick('Planner + worker','规划器 + 执行器'),`${g.successes} / ${g.scored}`,g.wilson95?g.wilson95.map(x=>(100*x).toFixed(1)+'%').join(' – '):'—',g.median_submitted_wall_s===null?'—':`${g.median_submitted_wall_s.toFixed(2)} s (n=${g.submitted_time_n})`,g.median_policy_calls??'—',g.median_planner_requests??'—',g.infrastructure];
  for(const v of values)tr.append(make('td',v));body.append(tr);
 }table.append(body);wrap.append(table);panel.append(wrap);
 panel.append(make('p',pick('Known task and fixed transfer route; seeds 601–603 vary optical noise only. Order is deterministic, not randomized. Intervals exclude unknown infrastructure outcomes. Time medians use submitted attempts; call medians use scored attempts. Earlier serial results used a different 360-second/80-request budget and are separate. This is a project-defined planning baseline, not ScienceCUA, held-out generalization or a model ranking.','已知任务和固定转移路线，种子 601–603 仅改变光学噪声。执行顺序固定，未随机化。区间排除基础设施未知结果。用时中位数仅使用已提交尝试；请求中位数使用有效评分尝试。此前的串行实验采用不同的 360 秒/80 次请求预算，单独保留。本方法是项目自定义规划基线，不是 ScienceCUA 复现、未见任务泛化或模型排名。'),'field-note'));
 const details=make('details');details.append(make('summary',pick('Inspect every attempt and missing outcome','检查每次尝试与缺失结果')));
 const box=make('div',undefined,'benchmark-table-wrap'),all=make('table',undefined,'benchmark-table model-table'),allhead=make('thead'),row=make('tr');
 for(const label of [pick('Model / seed','模型 / 种子'),pick('Method','方法'),pick('Outcome','结果'),pick('All requests','总请求'),pick('Planner / worker','规划 / 执行'),pick('Submitted time','提交用时'),pick('Route / fresh wells','路线 / 新鲜读数孔')])row.append(make('th',label));allhead.append(row);all.append(allhead);const allbody=make('tbody');
 for(const model of models)for(const seed of seeds)for(const condition of conditions){
  const r=data.attempts.find(r=>r.model_requested===model&&r.scene_seed===seed&&r.condition===condition),tr=make('tr');
  const outcome=r.status==='infrastructure_error'?pick('Unknown · infrastructure','未知 · 环境故障'):r.outcome?pick('Pass','通过'):r.status==='unsubmitted'?pick('Fail · no submission','失败 · 未提交'):pick('Fail · submitted','失败 · 已提交');
  const p=r.serial_procedure,procedure=p?`${p.route_passed?pick('Pass','通过'):pick('Fail','失败')} / ${p.fresh_measurement_wells}/3`:'—';
  for(const value of [model+' / '+seed,condition==='direct'?pick('Direct','直接执行'):pick('Plan + act','规划执行'),outcome,r.requests,`${r.planner_requests} / ${r.worker_requests}`+(r.unassigned_reserved_requests?` (+${r.unassigned_reserved_requests} ?)` :''),r.submitted_wall_s===null?'—':r.submitted_wall_s.toFixed(2)+' s',procedure])tr.append(make('td',value));allbody.append(tr);
 }all.append(allbody);box.append(all);details.append(box,make('p',pick('Unknown outcomes and missing submission times are not zeros or failures. All reserved requests remain counted; an unassigned request can occur at the wall-budget boundary. Whole trials are not retried. Raw plans and recordings remain private.','未知结果和缺失的提交用时不会补为零或任务失败。已占用的请求均计入总数；到达时间上限时可能出现尚未分配角色的请求。不重跑完整试验。原始计划和录像保留在私有证据中。'),'field-note'));panel.append(details);
 const links=make('div',undefined,'demo-links');
 for(const [href,en,cn] of [['./research/serial-planning-comparison.json','Download all attempts and provenance','下载全部尝试与来源'],['https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/evaluation/SERIAL_PLANNING_COMPARISON.md','Read the frozen method protocol','阅读冻结的方法协议']]){const a=make('a',pick(en,cn),'text-link');a.href=href;links.append(a);}
 for(const audit of data.continuation_audits||[]){if(!/^docs\/evaluation\/serial-planning-continuation-[0-9-]+\.json$/.test(audit.path))continue;const a=make('a',pick('Infrastructure continuation audit','基础设施中断后的恢复审查'),'text-link');a.href='https://github.com/SII-ESILab/SkydivetoLab/blob/main/'+audit.path;links.append(a);}panel.append(links);
 const demoRoot=document.getElementById('planning-demo');
 if(demoRoot){
  const selected=data.attempts.filter(r=>r.condition==='plan-act'&&r.status==='submitted').sort((a,b)=>a.attempt_id.localeCompare(b.attempt_id))[0];
  const name=selected.record_url.split('/').at(-1),url='./replay.html?record='+encodeURIComponent(name),a=make('a');a.href=url;
  const image=make('img');image.src='./media/planning-serial-replay-poster.svg';image.alt=pick('Schematic public-record replay of the first submitted planning example','首个已提交规划案例的公开记录示意回放');image.style.cssText='display:block;width:100%;aspect-ratio:3/2;object-fit:contain;background:#f6faff';a.append(image);
  const box=make('div');box.append(make('span',pick('Independent browser simulation · Requested Terra','独立浏览器仿真 · 请求 Terra'),'project-category'),make('h3',pick('Plan and execute a serial dilution','规划并执行串行稀释')),make('p',pick('Interactive state replay · Policy waiting omitted','交互式实验状态回放 · 省略策略等待'),'preview-meta'),make('p',pick('First submitted planning example (Terra/601). Earlier Sol/601 timed out and remains unknown. Availability-selected public-JSON replay; operational plans stay private.','首个已提交的规划案例（Terra/601）。更早的 Sol/601 超时，结果仍为未知。此为按可用性选取的公开 JSON 回放，操作计划保持私有。')));
  const links=make('div',undefined,'demo-links');
  for(const [href,en,cn] of [[url,'Replay planning-run actions','回放规划轮次的实验操作'],['./media/planning-serial-replay.json','Selection and provenance','选例规则与来源'],[selected.record_url,'Run record','运行记录']]){const link=make('a',pick(en,cn),'text-link');link.href=href;links.append(link);}box.append(links);demoRoot.replaceChildren(a,box);
 }
 root.replaceChildren(panel);
}
if(root){
 try{const response=await fetch('./research/serial-planning-comparison.json');if(!response.ok)throw Error();data=validate(await response.json());render();}
 catch{data=null;root.replaceChildren(make('p',getLanguage()==='zh'?'完整审阅的规划方法对照结果尚未发布。':'The complete, reviewed planning comparison is not published yet.','field-note'));}
 window.addEventListener('languagechange',render);
}
