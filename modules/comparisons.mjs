import {getLanguage} from './i18n.mjs';
const t=(a,b)=>getLanguage()==='zh'?b:a;
const menu=document.getElementById('menu-selection');
const eds=document.getElementById('eds-credit');
const [folds,checks]=await Promise.all(['menu-selection','eds-credit'].map(async name=>
  (await fetch('./research/'+name+'-20261220.json')).json()));
const links=(name,file)=>`<p class="cp-links"><a class="c-link" href="./research/${name}-20261220.json">${t('Data','数据')} ↓</a><a class="c-link" href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/${file}.md">${t('Method','方法')} ↗</a></p>`;
const tabs=(items,selected)=>`<div class="cp-tabs">${items.map((text,i)=>`<button type="button" aria-pressed="${selected===i}">${text}</button>`).join('')}</div>`;
let tie=0,site=0;
function showMenu(){
  const which=r=>r.fit[0]===r.fit[1]?tie:Number(r.fit[1]>r.fit[0]);
  const rows=[['normalized',32,t('Grid','网格')],['pixels',32,t('Pixels','像素')],['both',48,t('Moved rows¹','换行实验¹')]];
  const score=(key,idx)=>folds.reduce((n,r)=>n+(key==='both'?r.tests.keep[idx(r)]+r.tests.rotate[idx(r)]:r.tests[key][idx(r)]),0);
  menu.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('DeepSeek / Scene and menu seeds','DeepSeek / 场景与菜单种子')}</p>
    <h2>${t('Does a menu choice transfer?','换个场景，菜单还好用吗？')}</h2></div>
    <p>${t('For each task, pick the menu with more grid hits on one scene. Test it on the other scene. Reverse the scenes and count both directions. These are fixed screens with a named target.','每项任务先用一个场景的网格坐标命中数选菜单，再到另一场景测试。两场景互换后合计。这里使用固定画面，提示会指明目标操作。')}</p></div>
    <div class="d-grid cp-grid"><div><h3>${t('One tie in four choices','四次选择中有一次平局')}</h3>
    ${tabs([t('Tie → 211','平局选 211'),t('Tie → 212','平局选 212')],tie)}
    <table class="cp-fit"><thead><tr><th>${t('Task','任务')}</th><th>${t('Pick → test','选择 → 测试')}</th><th>211</th><th>212</th></tr></thead><tbody>
    ${folds.map(r=>`<tr><th>${r.task==='transfer'?t('Transfer','转移'):t('Unscrew','开盖')}</th><td>${r.train} → ${r.test}</td>${r.fit.map((x,i)=>`<td class="${i===which(r)?'cp-match':''}">${x}/8</td>`).join('')}</tr>`).join('')}</tbody></table>
    <p>${t('Shading marks the menu selected on the first scene. Each task has two targets and four attempts per target.','底色标记在第一个场景选中的菜单。每项任务有两个目标，每个目标各点四次。')}</p>
    </div><div><h3>${t('Hits on the other scene','在另一场景的命中数')}</h3>
    <table class="cp-score" aria-live="polite"><thead><tr><th>${t('Test','测试')}</th><th>${t('Chosen','所选')}</th><th>${t('Other','另一套')}</th><th>${t('Fixed','固定')} 211</th><th>${t('Fixed','固定')} 212</th></tr></thead><tbody>
    ${rows.map(([key,n,label])=>`<tr><th>${label}</th>${[which,r=>1-which(r),()=>0,()=>1].map((f,i)=>`<td class="${i===0?'cp-match':''}">${score(key,f)}/${n}</td>`).join('')}</tr>`).join('')}</tbody></table>
    <p>${t('¹ On the separate swap screens we select only the matching target row. The letter travels with the button. The remaining rows have two orders.','¹ 换行实验只沿用选中菜单的目标行位置，按钮和字母一起移动。其余按钮有两种排列。')}</p>
    <small>${t('An exploratory reuse of 224 earlier requests. Each fold tests a different camera view.','探索性复用此前 224 次请求。两轮测试分别使用不同的相机画面。')}</small>
    ${links('menu-selection','MENU_SELECTION')}</div></div>`;
  menu.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{tie=i;showMenu();menu.querySelectorAll('button')[i].focus({preventScroll:true})});
}
function showCredit(){
  const labels=[t('Button gap','按钮空隙'),t('Dialog','弹窗'),t('Composite','合成图')];
  const pair=checks.controls.filter(a=>a.site===['gap','label','composite'][site]&&a.block===1);
  const field=site===2?'s7':'s6';
  const caption=[t('The gap receives text from the panel, including the disabled Composite button. Elements stays off.','空隙归属的面板包含灰色的 Composite 按钮文字。元素筛选没有开启。'),t('The dialog catches the click aimed at Maps. Its instructions contain “desired”. Elements stays off.','弹窗拦住了指向 Maps 的点击。弹窗说明中含有 desired，元素筛选没有开启。'),t('The checker tests “si” before checking the Composite button. Both runs display the map and pass all four local requirements.','检查器先找 si，再检查 Composite 按钮。两次都显示了合成图，并且都满足本地任务的四项要求。')][site];
  const bits=site===1?['de','si','red']:['COMPO','SI','TE'];
  eds.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('EDS / Scoring','EDS / 评分')}</p><h2>${t('Same pixels, different credit','相同画面，得分为何不同？')}</h2></div>
    <p>${t('We inserted a zero-width space between S and I in one text node. All six pairs kept identical screenshots, click coordinates and targets. Each case ran twice in opposite order.','只在一处文字的 S 和 I 之间插入一个零宽空格。六组对照中，每组的截图、点击坐标和实际命中对象都相同。每种情况以相反顺序复验一次。')}</p></div>
    <div class="d-grid cp-grid"><div><h3>${t('Which check changes?','哪项得分变了？')}</h3>
    ${tabs(labels,site)}
    <table class="cp-pair" aria-live="polite"><thead><tr><th>${t('Text','文字')}</th><th>${t('Match','匹配')} “si”</th><th>${field.toUpperCase()}</th><th>${t('Task','任务')}</th></tr></thead><tbody>
    ${pair.map(r=>`<tr><th>${bits[0]}<strong>${bits[1].split('').join(r.split?'│':'')}</strong>${bits[2]}</th><td>${r.event.si?t('Yes','是'):t('No','否')}</td><td class="${r.post[field]?'cp-match':'cp-miss'}">${r.post[field]?t('Pass','通过'):t('Fail','未过')}</td><td>${r.passed.length}/4</td></tr>`).join('')}</tbody></table>
    <p>${caption}</p><small>${t('The vertical mark shows an invisible space. The click landed at','竖线表示不可见的空格。点击位置为')} (${pair[0].x}, ${pair[0].y}) · 1280&nbsp;×&nbsp;900</small></div>
    <div><h3>${t('33 submitted Area runs','33 次已提交的区域分析')}</h3>
    <table><thead><tr><th>${t('Evidence','证据')}</th><th>${t('Check','检查项')}</th><th>${t('Observed','观察记录')}</th></tr></thead><tbody>
    <tr><th>${t('Elements clicked','点击元素筛选')}</th><td>S6 · 13</td><td>5</td></tr>
    <tr><th>${t('Composite displayed','显示合成图')}</th><td>S7 · ${checks.samples.filter(r=>r.s7).length}</td><td>${checks.samples.filter(r=>r.title&&r.image).length}</td></tr></tbody></table>
    <p>${t('The task uses a local output check instead of S7. Requiring an Elements click for S6 would lower the check count from 49 to 41 out of 132. All four complete runs would still pass.','本地任务用合成图输出检查替代了 S7。若 S6 必须有元素筛选按钮的点击记录，132 项中通过数会从 49 降至 41，四次完整通过均不受影响。')}</p>
    <small>${t('Three main submissions and 30 from follow-ups. Grades are unchanged.','包括主实验的 3 次提交和后续实验的 30 次提交。原始成绩不变。')}</small>
    ${links('eds-credit','EDS_CREDIT')}</div></div>`;
  eds.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{site=i;showCredit();eds.querySelectorAll('button')[i].focus({preventScroll:true})});
}
showMenu();showCredit();
window.addEventListener('languagechange',()=>{showMenu();showCredit()});
for(const node of [menu,eds])if(location.hash==='#'+node.id)node.scrollIntoView({behavior:'instant'});
