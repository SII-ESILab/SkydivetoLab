// Mount only reviewed, complete comparison data. This module is not a trial input.
import {getLanguage} from './i18n.mjs';
const root=document.getElementById('calibration-panel');
const make=(tag,text,className)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(className)e.className=className;return e;};
const models=['gpt-5.6-sol','gpt-5.6-terra'],conditions=['direct','memory'];
let data,paired;
function render(){
 if(!root||!data)return;
 const zh=getLanguage()==='zh',pick=(en,cn)=>zh?cn:en;
 const panel=make('section',undefined,'research-panel model-panel');panel.setAttribute('aria-labelledby','calibration-title');
 const heading=make('div',undefined,'section-heading'),headingText=make('div');
 headingText.append(make('p',pick('CALIBRATION · MATCHED METHOD COMPARISON','校准实验 · 匹配方法对照'),'eyebrow'));
 const title=make('h2',pick('Measure the curve. Compare the methods.','测量校准曲线，对照两种方法。'));title.id='calibration-title';headingText.append(title);heading.append(headingText);panel.append(heading);
 panel.append(make('p',pick('Five standards, an unknown slope and intercept, and a diluted sample. Both methods retain a persistent conversation and use the same built-in OLS fit and inverse prediction. The note condition adds a self-authored operational note of at most 1,200 characters per turn.','五种标准样品、未知斜率和截距，以及待稀释的样品。两种方法均保留会话历史，并使用相同的界面 OLS 拟合及逆预测工具。备忘条件额外要求每轮生成不超过 1,200 字符的操作备忘。')));
 const scored=data.groups.reduce((n,g)=>n+g.scored,0),numeric=data.attempts.filter(r=>r.quantitative_result);
 const stats=make('div',undefined,'benchmark-stats');
 for(const [value,label] of [[data.completed_cells,pick('actual calibration attempts','次校准实际尝试')],[scored,pick('scored attempts','次有效评分尝试')],
  [data.completed_cells-scored,pick('unknown infrastructure outcomes','次基础设施结果未知')],[numeric.length,pick('submitted concentration estimates','个已提交浓度估计')]]){
  const box=make('div');box.append(make('b',value),make('span',label));stats.append(box);
 }
 panel.append(stats);
 const chart=make('img');chart.className='model-comparison-chart';chart.src='./media/calibration-method-results.png';
 chart.alt=pick('Every calibration trial outcome and signed original-concentration error, grouped by requested model and direct/note condition','按模型请求标识和普通/备忘条件展示每次校准尝试的结果与原始浓度误差');panel.append(chart);
 const wrap=make('div',undefined,'benchmark-table-wrap'),table=make('table',undefined,'benchmark-table model-table'),head=make('thead'),tr=make('tr');
 for(const label of [pick('Requested CLI model','CLI 模型请求标识'),pick('Method','方法'),pick('Passed / scored','通过 / 有效评分'),pick('95% interval','95% 区间'),pick('Submitted time, median','提交用时中位数'),pick('Policy calls, median','策略调用中位数'),pick('Infra','环境故障')])tr.append(make('th',label));
 head.append(tr);table.append(head);const body=make('tbody');
 for(const model of models)for(const condition of conditions){
  const g=data.groups.find(g=>g.model_requested===model&&g.condition===condition),row=make('tr');
  const values=[model,condition==='direct'?pick('Direct · persistent conversation','普通方法 · 保留会话'):pick('Operational note ≤1,200 chars','操作备忘 ≤1,200 字符'),
   `${g.successes} / ${g.scored}`,g.wilson95?g.wilson95.map(x=>(100*x).toFixed(1)+'%').join(' – '):'—',
   g.median_submitted_wall_s===null?'—':`${g.median_submitted_wall_s.toFixed(2)} s (n=${g.submitted_time_n})`,g.median_policy_calls??'—',g.infrastructure];
  for(const value of values)row.append(make('td',value));body.append(row);
 }
 table.append(body);wrap.append(table);panel.append(wrap);
 const pairs=data.paired_outcomes.map(p=>{
  const name=p.model_requested===models[0]?'Sol':'Terra';
  return pick(`${name}: ${p.both_passed} both pass, ${p.both_failed} both fail, ${p.note_only_passed} note-only pass, ${p.direct_only_passed} direct-only pass, ${p.not_observed_or_infrastructure} unknown/unobserved pairs`,
   `${name}：${p.both_passed} 对均通过，${p.both_failed} 对均失败，${p.note_only_passed} 对仅备忘通过，${p.direct_only_passed} 对仅普通方法通过，${p.not_observed_or_infrastructure} 对结果未知或未观测`);
 }).join(' · ');
 panel.append(make('p',pairs,'field-note'));
 panel.append(make('p',pick('One attempt per requested model, method and seed (501–503); 480 seconds, 100 policy requests, 40 seconds per request. Seeds vary response coefficients, concentration and noise within a known task. Order is deterministic and alternates; the unused initial order plan was corrected before any model call. No whole-trial retries. The method treatment includes prompting and output-schema changes, not just memory storage.','每个模型请求标识、方法与种子（501–503）仅尝试一轮；每轮 480 秒、100 次策略请求，每次最多 40 秒。种子改变已知任务中的响应系数、样品浓度和噪声。执行顺序确定并交替；未执行的初版顺序计划已在任何模型调用前修正。不重跑整轮实验。方法差异包括提示词和输出结构，不仅是记忆存储。'),'field-note'));
 panel.append(make('p',pick('Infrastructure outcomes remain unknown and are excluded from scored confidence intervals; missing times remain blank. Three pairs per requested model do not establish a model or method ranking. Requested CLI identifiers do not independently verify underlying model identity. Built-in fitting is interface assistance; this idealized linear simulation does not certify a physical assay. This comparison is not ScienceCUA, resource-to-skill construction or skill evolution.','基础设施故障保持未知，不进入有效评分的置信区间；缺失时间留空。每个模型请求标识仅三组配对，不能据此排名模型或方法。CLI 请求标识并未独立验证底层模型身份。界面拟合属于辅助工具，简化线性仿真不能认证物理实验。本对照不是 ScienceCUA、资源到技能构建或技能演化。'),'field-note'));
 const links=make('div',undefined,'demo-links');
 for(const [href,en,cn,download] of [
  ['./calibration.html?seed=501&fresh=1','Try calibration','体验校准任务',false],
  ['./research/calibration-memory-comparison.json','Download every comparison attempt','下载全部对照尝试',true],
  ['./research/browser-calibration-v1-controls.json','Eight scripted development controls','八组脚本判分开发对照',true],
  ['https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/evaluation/CALIBRATION_MEMORY_COMPARISON.md','Frozen method protocol','冻结的方法协议',false]]){
  const link=make('a',pick(en,cn),'text-link');link.href=href;if(download)link.download='';links.append(link);
 }
 panel.append(links);
 if(paired){
  const details=make('details'),summary=make('summary',pick('Inspect per-seed time and request differences · post-hoc','查看逐种子的用时与请求差值 · 事后描述分析'));
  details.append(summary,make('p',pick('The note condition is slower in four pairs and faster in two; all twelve attempts pass. Differences below are note minus direct. Deterministic order and three pairs per requested model do not identify a causal effect.','备忘条件在四组配对中更慢、两组中更快；十二次尝试均通过。下列差值为备忘减普通方法。确定的执行顺序和每个模型仅三组配对，不能识别因果效果。'),'field-note'));
  const image=make('img');image.src='./media/calibration-paired-differences.png';image.className='model-comparison-chart';image.alt=pick('All six note-minus-direct differences in submitted time and policy requests','全部六组配对中，备忘减普通方法的提交用时与策略请求差值');details.append(image);
  const box=make('div',undefined,'benchmark-table-wrap'),table=make('table',undefined,'benchmark-table model-table'),head=make('thead'),row=make('tr');
  for(const label of [pick('Requested model / seed','模型请求标识 / 种子'),pick('Direct time','普通方法用时'),pick('Note time','备忘用时'),pick('Time difference','用时差值'),pick('Request difference','请求差值')])row.append(make('th',label));
  head.append(row);table.append(head);const body=make('tbody'),signed=(x,d=0)=>x===null?'—':`${x>=0?'+':''}${x.toFixed(d)}`;
  for(const p of paired.pairs){const row=make('tr');for(const value of [p.model_requested+' / '+p.scene_seed,p.direct_submitted_wall_s===null?'—':p.direct_submitted_wall_s.toFixed(2)+' s',p.note_submitted_wall_s===null?'—':p.note_submitted_wall_s.toFixed(2)+' s',signed(p.note_minus_direct_wall_s,2)+' s',signed(p.note_minus_direct_policy_requests)])row.append(make('td',value));body.append(row);}
  table.append(body);box.append(table);details.append(box);
  const link=make('a',pick('Download every paired difference and provenance','下载全部配对差值与来源'),'text-link');link.href='./research/calibration-paired-description.json';link.download='';details.append(link);panel.append(details);
 }
 root.replaceChildren(panel);
}
if(root){
 try{
  const response=await fetch('./research/calibration-memory-comparison.json');if(!response.ok)throw Error();data=await response.json();
  if(data.schema!=='skydivetolab.calibration-method-comparison.v1'||data.study!=='calibration-memory-cli-20261219-v2'||!data.complete||!data.publication_reviewed||data.completed_cells!==12||data.planned_cells!==12||data.attempts.length!==12||data.groups.length!==4||data.sources.length!==2||data.sources.some(s=>!/^[a-f0-9]{64}$/.test(s.review_sha256||'')))throw Error();
  for(const model of models)for(const condition of conditions){
   const groups=data.groups.filter(g=>g.model_requested===model&&g.condition===condition);
   if(groups.length!==1||groups[0].actual_attempts!==3)throw Error();
  }
  try{
   const response=await fetch('./research/calibration-paired-description.json');if(!response.ok)throw Error();const candidate=await response.json();
   if(candidate.schema!=='skydivetolab.calibration-paired-description.v1'||candidate.study!==data.study||candidate.master_plan_sha256!==data.master_plan_sha256||candidate.pairs.length!==6)throw Error();
   const keys=new Set(candidate.pairs.map(p=>p.model_requested+'/'+p.scene_seed));
   if(keys.size!==6||models.some(m=>[501,502,503].some(s=>!keys.has(m+'/'+s))))throw Error();paired=candidate;
  }catch{paired=null;}
  render();
 }catch{data=null;root.replaceChildren(make('p',getLanguage()==='zh'?'完整审阅的校准方法对照结果尚未发布。':'The complete, reviewed calibration comparison is not published yet.','field-note'));}
 window.addEventListener('languagechange',render);
}
