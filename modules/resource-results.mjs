// Mount only after the complete twelve-cell comparison passes actual evidence review.
import {getLanguage} from './i18n.mjs';
const root=document.getElementById('resource-results-panel');
const make=(tag,text,className)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(className)e.className=className;return e;};
const models=['gpt-5.6-sol','gpt-5.6-terra'];
const methods=['codex-session-screen-json-v2','codex-session-resource-library-v1'];
const library='5f29d101f0b1768e59ef9e6bb5cc038f4e1ee4d8f3094708ec10d65cf20da9ad';
let data;
function validate(value){
 if(value.schema!=='skydivetolab.xrd-resource-comparison.v1'||value.complete!==true||value.publication_ready!==true||value.preview_only!==false||value.planned_cells!==12||value.completed_cells!==12||value.attempts?.length!==12||value.groups?.length!==4||value.pairs?.length!==6||Object.keys(value.review_sha256_by_attempt||{}).length!==12)throw Error('Incomplete reviewed comparison');
 if(!/^[a-f0-9]{64}$/.test(value.master_plan_sha256)||!/^[a-f0-9]{40}$/.test(value.evaluated_implementation_commit)||value.full_sciencecua_reproduction!==false||value.execution_guided_evolution!==false)throw Error('Missing component provenance');
 const cells=new Set();
 for(const r of value.attempts){
  if(!models.includes(r.model_requested)||!methods.includes(r.agent_method)||![1,2,3].includes(r.repeat)||r.task_id!=='xrd-scan'||r.task_revision!=='original-scope-v1'||r.budget_s!==180||r.max_requests!==40||!Number.isInteger(r.requests)||r.requests<0||r.requests>40||!/^[a-f0-9]{64}$/.test(r.review_sha256))throw Error('Unmatched trial');
  const key=[r.model_requested,r.agent_method,r.repeat].join('/');if(cells.has(key))throw Error('Duplicate trial');cells.add(key);
  if(!['submitted','unsubmitted','infrastructure_error'].includes(r.status)||(r.status==='infrastructure_error'?r.outcome!==null:typeof r.outcome!=='boolean'))throw Error('Invalid outcome');
  if(r.status!=='submitted'&&r.submitted_wall_s!==null)throw Error('Invented submitted time');
  if(r.save_configuration?.metric!=='xrd-save-configuration-v1'||![true,false,null].includes(r.save_configuration.consistent_save_state))throw Error('Wrong secondary diagnostic');
  if(r.agent_method===methods[1]&&(r.library_sha256!==library||!Number.isInteger(r.library_lookups)||r.library_lookups<0||r.library_lookups>12))throw Error('Unfrozen library');
 }
 for(const model of models)for(const method of methods){const groups=value.groups.filter(g=>g.model_requested===model&&g.agent_method===method);if(groups.length!==1||groups[0].attempts!==3)throw Error('Wrong group coverage');}
 return value;
}
function render(){
 if(!root||!data)return;
 const zh=getLanguage()==='zh',pick=(en,cn)=>zh?cn:en;
 const panel=make('section',undefined,'research-panel model-panel');panel.setAttribute('aria-labelledby','resource-results-title');
 const heading=make('div',undefined,'section-heading'),copy=make('div');
 copy.append(make('p',pick('SOURCE-DERIVED SKILL · SEPARATE COMPONENT COMPARISON','来源技能 · 独立的组件对照'),'eyebrow'));
 const title=make('h2',pick('From a source document to the controls.','把来源技能接入操作。'));title.id='resource-results-title';copy.append(title);heading.append(copy);panel.append(heading);
 panel.append(make('p',pick('The released Resource-to-Skill constructor produced one source-cited XRD skill after a declared HTML chapter-format adaptation. The library was then frozen. Both conditions retain trial history and visible tutorial hints; the query-enabled policy can read the skill. Every lookup counts toward the same 180-second, 40-request budget.','原版 Resource-to-Skill 构建器经过明确记录的 HTML 章节格式适配，生成一项有原文引用的 XRD 操作技能，随后固定技能库。两种条件均保留会话历史和可见界面提示；允许检索的策略可读取该技能。每次文档查询都计入相同的 180 秒、40 次请求预算。')));
 const scored=data.attempts.filter(r=>r.status!=='infrastructure_error').length;
 const queries=data.attempts.filter(r=>r.agent_method===methods[1]);
 const readers=queries.filter(r=>r.completed_document_reads>0).length;
 const stats=make('div',undefined,'benchmark-stats');
 for(const [value,label] of [[12,pick('actual attempts','次实际尝试')],[scored,pick('scored attempts','次有效评分')],[12-scored,pick('unknown infrastructure outcomes','次环境故障结果未知')],[`${readers}/6`,pick('query-enabled trials actually read text','检索条件中实际读取正文的轮次')]]){const card=make('div');card.append(make('b',value),make('span',label));stats.append(card);}panel.append(stats);
 const chart=make('img');chart.className='model-comparison-chart';chart.src='./media/xrd-resource-comparison.png';chart.alt=pick('All original task outcomes, separate save-time configuration proxy, paired submitted times and total policy requests including document reads','全部原始任务结果、独立列出的保存时配置指标、配对提交用时，以及包含文档读取的总请求数');panel.append(chart);
 const wrap=make('div',undefined,'benchmark-table-wrap'),table=make('table',undefined,'benchmark-table model-table'),thead=make('thead'),header=make('tr');
 for(const text of [pick('CLI label','CLI 标识'),pick('Method','方法'),pick('Complete','完整通过'),pick('95% interval','95% 区间'),pick('Save proxy','保存配置'),pick('Time, median','提交中位数'),pick('Calls, median','请求中位数'),pick('Reads (used)','读取（使用轮次）'),pick('Infra','环境故障')])header.append(make('th',text));thead.append(header);table.append(thead);const body=make('tbody');
 for(const model of models)for(const method of methods){
  const g=data.groups.find(g=>g.model_requested===model&&g.agent_method===method),row=make('tr');
  const records=data.attempts.filter(r=>r.model_requested===model&&r.agent_method===method),used=records.filter(r=>r.completed_document_reads>0).length;
  const ci=g.wilson95_conditional&&g.scored_attempts?g.wilson95_conditional.map(v=>(v*100).toFixed(1)).join('–')+'%':'—';
  const values=[model.endsWith('sol')?'Sol':'Terra',method===methods[0]?pick('Goal only','仅目标'):pick('Query enabled','允许检索'),`${g.successes}/${g.scored_attempts}`,ci,`${g.save_configuration_true}/${g.save_configuration_observed}`,g.median_submitted_wall_s===null?'—':g.median_submitted_wall_s.toFixed(1)+' s',g.median_policy_requests_all_attempts,method===methods[0]?'—':`${g.completed_document_reads} (${used}/3)`,g.infrastructure_unknown];
  for(const text of values)row.append(make('td',text));row.firstChild.title=model;body.append(row);
 }
 table.append(body);wrap.append(table);panel.append(wrap);
 panel.append(make('p',pick('Complete = all original declared interaction checks. Save proxy = observed power, doors and scan-configuration consistency at the saved event, with its own observed denominator; it is not independent diffraction validity. Reads reports completed text reads, followed by trials with any read. Query availability does not imply use. Calls use all started attempts; submitted times use submitted attempts only. Missing outcomes and times remain unknown.','完整通过指满足全部原始交互检查。保存配置仅检查保存事件时的电源、舱门和扫描参数一致性，分母为可观测记录；不能据此证明衍射图谱的科学有效性。读取列先列正文读取次数，括号内列至少读取一次的轮次。提供查询能力不等于实际使用。请求中位数包含全部已启动尝试，提交用时仅包含已提交尝试。缺失结果和用时保持未知。'),'field-note'));
 const details=make('details'),summary=make('summary',pick('Inspect all twelve prespecified attempts','查看全部十二次预定尝试'));details.append(summary);
 const allwrap=make('div',undefined,'benchmark-table-wrap'),all=make('table',undefined,'benchmark-table model-table'),allhead=make('thead'),tr=make('tr');
 for(const text of [pick('Order / model / repeat','顺序 / 模型 / 次数'),pick('Method','方法'),pick('Original outcome','原始结果'),pick('Checks','检查'),pick('Save proxy','保存配置'),pick('Calls / lookups','请求 / 查询'),pick('Submitted time','提交用时')])tr.append(make('th',text));allhead.append(tr);all.append(allhead);const allbody=make('tbody');
 for(const r of data.attempts){const tr=make('tr'),proxy=r.save_configuration.consistent_save_state;
  const outcome=r.status==='infrastructure_error'?pick('Unknown','未知'):r.outcome?pick('Pass','通过'):pick('Fail','未通过');
  const checks=r.check_fraction===null?'—':`${Math.round(r.check_fraction*9)}/9`;
  for(const text of [`${r.execution_order} / ${r.model_requested.endsWith('sol')?'Sol':'Terra'} / ${r.repeat}`,r.agent_method===methods[0]?pick('Goal only','仅目标'):pick('Query enabled','允许检索'),outcome,checks,proxy===null?'—':proxy?pick('Consistent','一致'):pick('Inconsistent','不一致'),`${r.requests} / ${r.library_lookups??0}`,r.submitted_wall_s===null?'—':r.submitted_wall_s.toFixed(2)+' s'])tr.append(make('td',text));allbody.append(tr);
 }all.append(allbody);allwrap.append(all);details.append(allwrap);panel.append(details);
 panel.append(make('p',pick('Two requested CLI model labels, three repetitions of one known deterministic scene per condition, fixed alternating order. The local query consumer and adapted construction are not a full ScienceCUA reproduction or verified online evolution. These data do not establish an independent API backbone comparison, held-out generalization or a causal ranking.','两个 CLI 模型请求标识，每种条件对同一已知确定性场景重复三次，顺序固定交替。本地检索接口和适配后的构建组件不构成完整 ScienceCUA 复现，也未验证在线演化。不能由此得出独立 API 基座模型比较、未见任务泛化或因果排名。'),'field-note'));
 const links=make('div',undefined,'demo-links');
 for(const [href,en,cn] of [['./research/xrd-resource-comparison.json','All attempts and provenance','全部尝试和来源'],['https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/evaluation/xrd-resource-comparison-20261219-v1.json','Frozen joint protocol','冻结的联合协议'],['./research/sciencecua-construction-20261219-3.json','Construction review','技能构建审阅'],['./research/resource-construction-diagnostic.png','Source-structure diagnostic','来源结构诊断图']]){const a=make('a',pick(en,cn),'text-link');a.href=href;links.append(a);}
 for(const audit of data.continuation_audits||[]){if(!/^docs\/evaluation\/xrd-resource-continuation-[0-9-]+\.json$/.test(audit.path))continue;const a=make('a',pick('Preserved-timeout continuation audit','保留超时记录的续接审阅'),'text-link');a.href='https://github.com/SII-ESILab/SkydivetoLab/blob/main/'+audit.path;links.append(a);}panel.append(links);
 root.replaceChildren(panel);
}
if(root){
 try{const response=await fetch('./research/xrd-resource-comparison.json');if(!response.ok)throw Error();data=validate(await response.json());render();}
 catch{root.replaceChildren(make('p',getLanguage()==='zh'?'完整审阅的来源技能对照尚未发布。':'The complete, reviewed source-skill comparison is not published yet.','field-note'));}
 window.addEventListener('languagechange',render);
}
