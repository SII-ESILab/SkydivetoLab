import {getLanguage} from './i18n.mjs';
const root=document.getElementById('lift-height');
const source='./research/lift-height-20261220.json';
const {runs}=await (await fetch(source)).json();
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const modes=['0','wait','25','50','75','100'];
const flagged=r=>r.events.at(-1).peak_mm>1000||r.events.at(-1).resets>0;
const affected=new Set(runs.filter(flagged).map(r=>r.seed));
let selected='50',clean=false;
function render(){
  const batch=clean?runs.filter(r=>!affected.has(r.seed)):runs;
  const name=m=>m==='wait'?t('Wait','等待'):m==='0'?t('Skip','跳过'):m+' mm';
  const example=runs.find(r=>r.seed===1402&&r.mode===selected);
  const transfer=example.events[4],duration=(example.events[3].steps-example.events[2].steps)*example.step_s;
  const rows=modes.map(m=>{
    const arr=batch.filter(r=>r.mode===m);
    const count=f=>arr.filter(f).length;
    const bar=n=>`<td><div style="--fraction:${100*n/arr.length}%">${n}/${arr.length}</div></td>`;
    return `<tr><th scope="row"><button data-lift="${m}" aria-pressed="${selected===m}">${name(m)}</button></th>
      ${bar(count(r=>r.events[4].cap_xy<15))}${bar(count(r=>r.events[4].body_xy<15))}${bar(count(r=>r.events.at(-1).predicate))}
      <td>${count(flagged)}</td></tr>`;
  }).join('');
  root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('Rack transfer · 72 simulations','试管转移 · 72 次仿真')}</p>
    <h2>${t('Does waiting replace a lift?','原地等待能替代抬升吗？')}</h2></div>
    <p>${t('Each pause lasts exactly as long as the 100 mm lift in the same scene. Every pause fails. At 50 mm the cap reaches the rack without the tube. At 75 mm both arrive.','每次等待都与同场景抬升 100 毫米用时相同，结果全部失败。抬升 50 毫米时只有管盖到位，抬升 75 毫米时管身也到位。')}</p></div>
  <div class="lh-grid"><div>
    <div class="lh-head"><strong>${t('Select a row','选择一行查看画面')}</strong>
      <label><input type="checkbox" id="lh-clean" ${clean?'checked':''}> ${t('Unflagged scenes only','仅看无异常场景')}</label></div>
    <table><thead><tr>${[t('Lift','抬升'),t('Cap','管盖'),t('Body','管身'),t('Pass','通过'),t('Flags','异常')].map(v=>'<th>'+v+'</th>').join('')}</tr></thead>
      <tbody>${rows}</tbody></table></div>
    <figure aria-live="polite"><div class="lh-image" role="img" aria-label="${t('Simulator view at the end of Transfer','平移结束时的仿真画面')}" style="background-position:0 ${modes.indexOf(selected)*20}%">
      <span>${t('Scene','场景')} 1402 · ${name(selected)}</span></div>
      <figcaption>${[[t('Step time','干预用时'),duration.toFixed(3)+' s'],[t('Cap error','管盖误差'),transfer.cap_xy.toFixed(1)+' mm'],[t('Body error','管身误差'),transfer.body_xy.toFixed(1)+' mm']].map(([key,value])=>`<div>${key}<strong>${value}</strong></div>`).join('')}</figcaption>
    </figure></div>
    <p class="lh-note">${t('Cap and Body count horizontal errors below 15 mm after Transfer. Pass also requires the correct body height at submission. Six runs in four scenes crossed 1 m of separation, including three clock resets. The filter removes all six runs from each affected scene.','管盖和管身列统计平移结束时水平误差小于 15 毫米的次数。提交时还要满足管身高度要求才能通过。4 个场景中有 6 次出现管盖与管身间距超过 1 米，其中 3 次仿真时钟重置。勾选后整组排除这 4 个场景。')}
    <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/LIFT_HEIGHT.md">${t('Protocol','实验方法')}</a> · <a href="${source}">JSON</a></p>`;
  root.querySelectorAll('button').forEach(b=>b.onclick=()=>{
    selected=b.dataset.lift;render();root.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  });
  root.querySelector('#lh-clean').onchange=e=>{
    clean=e.target.checked;render();root.querySelector('#lh-clean').focus({preventScroll:true});
  };
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#lift-height')root.scrollIntoView({behavior:'instant'});
