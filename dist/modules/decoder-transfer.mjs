import {getLanguage} from './i18n.mjs';
const root=document.getElementById('decoder-transfer');
const source='./research/decoder-transfer-20261220.json';
const {screens,traces}=await (await fetch(source)).json();
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
let mode='affine',skill='support_tube';
function render(){
  const rules={
    affine:[t('Fit vertical position','拟合纵坐标'),t('Fit reported y to the centers of the rows the model named on the other seed. Keep grid x.','根据另一种子下模型自己报出的字母，用一条直线把纵坐标映射到按钮中心。横坐标仍按网格缩放。')],
    pixels:[t('Read as pixels','直接当像素'),t('Use both numbers as pixels without changing the prompt. Two replays stop at unreachable poses.','保留原提示，把两个数字直接当像素。两次回放因机械臂无法到达目标而中断。')],
    selected:[t('Choose by model','按模型选择'),t('Choose the units that reproduce more of the model’s letters on the other seed. Only GLM switches to pixels.','在另一种子上，选取与模型自己报出的字母更吻合的单位。只有 GLM 切换为像素。')]
  };
  const skills={support_tube:t('Support · 1 → 7','支撑试管 · 1 → 7'),unscrew_cap:t('Unscrew · 2 → 8','旋开管盖 · 2 → 8'),
    lift_tube:t('Lift · 8 → 3','抬起试管 · 8 → 3'),release_tube:t('Release · 2 → 9','松开试管 · 2 → 9')};
  const hit=r=>mode==='selected'?r.selected:r.hits[mode==='pixels'?2:1];
  const grid=r=>r.hits[0];
  const score=(rows,f)=>rows.filter(f).length;
  function row(label,rows){
    const g=score(rows,grid),n=score(rows,hit);
    const gain=score(rows,r=>hit(r)&&!grid(r)),lost=score(rows,r=>grid(r)&&!hit(r));
    return `<tr><th scope="row">${label}</th><td>${g}/${rows.length}</td><td><b>${n}/${rows.length}</b></td><td><span>+${gain}</span> / −${lost}</td></tr>`;
  }
  const table=rows=>`<table><thead><tr><th>${t('Targets','目标')}</th><th>${t('Grid','网格')}</th><th>${t('Revised','调整后')}</th><th>${t('Gain / loss','得 / 失')}</th></tr></thead><tbody>${rows}</tbody></table>`;
  const examples=[['GLM-5.4','glm'],['Qwen4-Max','qwen'],['DeepSeek','deep']].map(([name,key])=>
    row(name,screens.filter(r=>r.group==='named'&&r.model.startsWith(key)))).join('');
  const moved=[0,1].map(i=>row(i?t('Moved','换行后'):t('Base','原始行'),screens.filter(r=>r.group==='move'&&r.skill===skill&&r.swap===i))).join('');
  function replay(kind,label){
    const rows=traces.filter(r=>!kind||r.origin===kind);
    const n=score(rows,r=>r.scores[mode]!==null);
    return `<div><small>${label}</small><strong>${score(rows,r=>r.scores.point)}/${rows.length} → ${score(rows,r=>r.scores[mode])}/${n}</strong></div>`;
  }
  root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('Robot pointing · 40 images','机械臂点选 · 40 张画面')}</p><h2>${t('One answer, different clicks','同一条回复，点到了哪里？')}</h2></div>
  <p>${t('GLM names Lift and reports (861, 528). Scaling from 0–1000 clicks Transfer. Reading pixels clicks Lift. Try the same correction on other models.','GLM 选择抬起试管，报出 (861, 528)。按千分制缩放会点到转移，按像素读取才点中抬起。试试其他模型会怎样。')}</p></div>
  <div class="dt-controls">${Object.entries(rules).map(([k,[name]])=>`<button type="button" data-rule="${k}" aria-pressed="${mode===k}">${name}</button>`).join('')}</div>
  <div aria-live="polite"><p>${rules[mode][1]}</p>
  <div class="dt-split"><div><h3>${t('16 instructed targets per model','每个模型各 16 次指定目标点选')}</h3>${table(examples)}</div>
  <div><h3><label for="dt-skill">${t('DeepSeek · Row swap','DeepSeek · 按钮换行')}</label>
  <select id="dt-skill">${Object.entries(skills).map(([k,name])=>`<option value="${k}" ${skill===k?'selected':''}>${name}</option>`).join('')}</select></h3>${table(moved)}</div></div>
  <h3>${t('Fixed replies · Task passes / completed replays','固定回复 · 任务通过数 / 完成回放数')}</h3>
  <div class="dt-scores">${replay('',t('All traces','全部轨迹'))}${replay('point',t('Originally clicked by point','原先按坐标操作'))}${replay('label',t('Originally clicked by letter','原先按字母操作'))}</div>
  <p>${t('Arrows compare grid with the selected rule. Later replies still reflect the original screen history. Live task scores stay unchanged.','箭头从网格结果指向所选规则的结果。后续回复仍基于原来的画面，实际运行成绩保持不变。')}
  <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/DECODER_TRANSFER.md">${t('Methods','方法')}</a> · <a href="${source}">JSON</a></p></div>`;
  root.querySelectorAll('button').forEach(b=>b.onclick=()=>{
    mode=b.dataset.rule;render();root.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  });
  root.querySelector('select').onchange=e=>{
    skill=e.target.value;render();root.querySelector('select').focus({preventScroll:true});
  };
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#decoder-transfer')root.scrollIntoView({behavior:'instant'});
