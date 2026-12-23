import {getLanguage} from './i18n.mjs';
const root=document.getElementById('rack-clearance');
const source='./research/rack-clearance-20261220.json';
const data=await (await fetch(source)).json();
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const last=r=>r.events.at(-1);
const flagged=r=>last(r).peak_mm>1000||last(r).resets>0;
const ms=r=>Math.round(r.contacts.source[0]*r.step_s*1000);
const result=r=>last(r).predicate?t('Pass','通过'):t('Fail','失败');
const key=r=>r.seed+'-'+r.mode;
let group='fine',choice='1507-58',clean=false;

function render(){
  const fine=group==='fine';
  const {runs}=data[group];
  const affected=new Set(runs.filter(flagged).map(r=>r.seed));
  const rows=runs.filter(r=>!clean||!affected.has(r.seed));
  const seeds=[...new Set(rows.map(r=>r.seed))].sort();
  const lifts=[...new Set(rows.map(r=>r.mode))].sort((a,b)=>a-b);
  const frames=[57,58,59].map(m=>data.fine.runs.find(r=>key(r)==='1507-'+m));
  if(!rows.some(r=>key(r)===choice))choice=key(rows[0]);
  const cell=r=>`<td><button type="button" data-rc="${key(r)}" class="${last(r).predicate?'pass':'fail'}" aria-label="${r.seed}, ${r.mode} mm, ${ms(r)} ms, ${result(r)}" aria-pressed="${choice===key(r)}">${ms(r)}${last(r).predicate?'<sup>✓</sup>':''}</button></td>`;
  root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('Tube placement · 128 simulator runs','试管放置 · 128 次仿真')}</p>
    <h2>${t('When a higher lift fails','多抬高一毫米，反而失败了')}</h2></div>
    <p>${t('Each scene allows the same time from grasp to horizontal travel. After shorter lifts the arm waits. In scene 1507, lifting an extra millimeter avoided both racks during travel, yet the tube ended too high.','同一场景从抓取到平移的时间固定，少抬升的时间用等待补齐。场景 1507 中，多抬高 1 毫米后平移全程避开了两个支架，最终试管却停得太高。')}</p></div>
    <div class="rc-grid"><div>
    <h3>${t('Scene 1507 after withdrawal','场景 1507 · 机械臂撤离后')}</h3>
    <figure><img src="./research/rack-1507.png" width="1470" height="392" alt="${t('Three simulator views. At 58 mm the tube stands higher than at 57 or 59 mm.','同一场景的三次仿真。中间试管高于左右两次。')}">
    <figcaption>${frames.map(r=>`<div class="${last(r).predicate?'pass':'fail'}"><b>${r.mode} mm · ${result(r)}</b><br>${t('Final z','终高')} ${last(r).height.toFixed(1)} mm</div>`).join('')}</figcaption></figure>
    <p>${t('The test requires a final height strictly between 829 and 831 mm and a horizontal error below 15 mm. At 58 mm the horizontal error was just 5.8 mm.','终高须大于 829 且小于 831 毫米，水平误差须小于 15 毫米。抬高 58 毫米时，水平误差只有 5.8 毫米。')}</p>
    <p>${t('Four runs passed after touching the source rack during travel. Try scene 1503 at 56 mm for the longest of those contacts. Two scenes showed a gap over 1 m between cap and body. Excluding both leaves all five exceptions.','4 次平移时碰到起始支架仍通过，其中接触最久的是场景 1503 的 56 毫米。两个场景出现管盖与管身相距超过 1 米的异常。排除这两个场景后，5 个反例都保留。')}</p>
    <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/RACK_CLEARANCE.md">${t('Protocol','实验方法')} ↗</a> · <a href="${source}" download>${t('Run data','逐次数据')} ↓</a>
    </div><div>
    <div class="rc-controls"><select id="rc-series" aria-label="${t('Lift series','抬升序列')}"><option value="fine">${t('1 mm steps + 75 mm','步长 1 mm + 75 mm')}</option><option value="coarse" ${fine?'':'selected'}>${t('5 mm steps','步长 5 mm')}</option></select>
    ${fine?`<label><input type="checkbox" id="rc-clean" ${clean?'checked':''}> ${t('Exclude 1501 and 1502','排除 1501 和 1502')}</label>`:''}</div>
    <table><caption>${t('Source rack contact during travel (ms) · ✓ passed','平移时接触起始支架的时长（毫秒） · ✓ 通过')}</caption>
    <thead><tr><th>${t('Lift','抬升')}</th>${lifts.map(m=>`<th>${m}</th>`).join('')}</tr></thead>
    <tbody>${seeds.map(seed=>`<tr><th scope="row">${seed}</th>${lifts.map(m=>cell(rows.find(r=>r.seed===seed&&r.mode===m))).join('')}</tr>`).join('')}</tbody>
    <tfoot><tr><th>${t('Pass','通过')}</th>${lifts.map(m=>`<td>${rows.filter(r=>r.mode===m&&last(r).predicate).length}/${seeds.length}</td>`).join('')}</tr></tfoot></table>
    <output aria-live="polite"></output></div></div>`;
  function select(id){
    choice=id;
    const r=rows.find(r=>key(r)===choice);
    root.querySelectorAll('[data-rc]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.rc===id)));
    root.querySelector('output').innerHTML=`<b>${r.seed} · ${r.mode} mm · ${result(r)}</b> · ${t('Contact','接触')} ${ms(r)} ms<br>${t('Final z','终高')} ${last(r).height.toFixed(1)} mm · ${t('XY error','水平误差')} ${last(r).body_xy.toFixed(1)} mm ${flagged(r)?t('· Gap > 1 m','· 间距超过 1 米'):''}`;
  }
  select(choice);
  root.querySelectorAll('[data-rc]').forEach(b=>b.onclick=()=>select(b.dataset.rc));
  root.querySelector('#rc-series').onchange=e=>{
    group=e.target.value;choice=group==='fine'?'1507-58':'1401-55';render();
    root.querySelector('#rc-series').focus({preventScroll:true});
  };
  if(fine)root.querySelector('#rc-clean').onchange=e=>{
    clean=e.target.checked;render();root.querySelector('#rc-clean').focus({preventScroll:true});
  };
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#rack-clearance')root.scrollIntoView({behavior:'instant'});
