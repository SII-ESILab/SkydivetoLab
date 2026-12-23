import {getLanguage} from './i18n.mjs';
const root=document.querySelector('#restart-audit');
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const [audit,source,scroll]=await Promise.all(['restart-20261220','screen-20261220/api-paired','scroll-20261220'].map(async f=>(await fetch('./research/'+f+'.json')).json()));
const names=['Qwen3-VL-Plus','DeepSeek','Gemini','Qwen4-Max','GLM','Kimi'];
const rows=audit.records.map(({cell,seconds})=>{
  const r=source.attempts.find(a=>a.cell===cell);
  const s=audit.traces.find(a=>a.cell===cell).actions;
  const first=r.turns[s.indexOf('S')].elapsed_s;
  const last=s.includes('A')?r.turns[s.lastIndexOf('A')].elapsed_s:first;
  return {cell,name:names[Math.floor(cell/8)],task:r.task,seconds,lost:last-first,total:r.turns.at(-1).elapsed_s-first,restarts:s.split('A').length-1};
});
let all=false,condition='W';
function recovery(){
  const outcomes=[32,9].map(cell=>{
    const runs=scroll.controls.filter(r=>r.cell===cell&&r.arm===condition);
    const restored=runs.filter(r=>r.steps.at(-1).difference>=4520).length;
    return `<div><b>${cell===32?t('Point · GLM #32','点分析 · GLM #32'):t('Area · DeepSeek #9','面分析 · DeepSeek #9')}</b><span class="${restored?'sr-visible':'sr-gray'}">${restored?t('View returned','画面恢复'):t('Gray screen','仍为灰屏')} · ${restored}/2</span></div>`;
  });
  root.querySelector('.sr-display').innerHTML=outcomes.join('');
}

function paint(){
  const task={'eds-area-maps':t('EDS Area','EDS 面分析'),'sem-scan':'SEM','eds-point':t('EDS Point','EDS 点分析'),'xrd-scan':'XRD'};
  const shown=rows.filter(r=>all||r.restarts).sort((a,b)=>b.lost-a.lost);
  root.innerHTML=`
    <header><h3>${t('What does the instrument clock miss?','仪器计时漏掉了多久？')}</h3>
      <button type="button" aria-pressed="${all}">${t('Show all 9 submissions','显示全部 9 次提交')}</button></header>
    <p>${t('Five submissions followed a restart. The instrument timer began again. The agent still had to finish within the original 40 calls and 180 seconds.','5 次提交前曾重启实验。仪器重新计时，代理仍受原有的 40 次调用和 180 秒总预算限制。')}</p>
    <div class="ra-key"><span>${t('Before last restart','末次重启前')}</span><span>${t('Final attempt','最后一次实验')}</span></div>
    <div class="ra-list" aria-live="polite">${shown.map(r=>`
      <div class="ra-row">
        <b>${r.name} · ${task[r.task]} <small>#${r.cell}</small></b>
        <div class="ra-bar" aria-hidden="true"><i style="width:${r.lost/1.2}%"></i><i style="width:${(r.total-r.lost)/1.2}%"></i></div>
        <span>${r.lost.toFixed(1)} + ${(r.total-r.lost).toFixed(1)} ≈ <b>${r.total.toFixed(1)} s</b></span>
      </div>`).join('')}</div>
    <p class="ra-method">${t('Bars span the replies for the first Start and Submit. The final segment agrees with the instrument log within 0.033 s in all nine runs. Each row uses a 120 s scale.','条形从首次启动对应的回复计至提交对应的回复。9 次提交的最后一段与仪器记录相差均不超过 0.033 秒。每行满刻度 120 秒。')}</p>
    <details><summary>${t('Why did the clock restart?','为什么会重新计时？')}</summary>
      <p>${t('Pressing Start again opened a browser prompt in 31 of 44 runs. It appeared on 333 of 1,405 screens. In 26 runs the agent clicked inside OK at least once. We can observe the clicks, but cannot reconstruct how much progress each one erased.','44 次运行中有 31 次重复点击启动后出现浏览器确认框，覆盖 1,405 帧中的 333 帧。26 次运行至少有一次点击落在确认键内。截图能定位点击，无法逐次还原丢失的进度。')}</p>
      <p>${t('In two reconstructed EDS Point states, confirming the restart cleared all three completed checks in 4/4 scripted trials. Cancel, disabling Start and no second click retained them in 12/12. Model scores are unchanged.','我们复现了两种 EDS 点分析状态。脚本确认重启的 4 次都清空了已完成的 3 项检查。取消、禁用重复启动和不重复点击的 12 次均保留进度。原模型分数不变。')}</p>
      <a href="./research/restart-20261220.json">${t('Trace measurements','逐帧数据')} ↗</a> · <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/SCREEN_RESTART.md">${t('Methods and controls','方法与对照')} ↗</a>
    </details>
    <div id="scroll-recovery">
     <label for="sr-action">${t('Can the instrument return without a restart?','不重启能恢复仪器画面吗？')}</label>
     <p>${t('A gray background filled the center of 50 of 695 EDS frames. We recreated two cases and changed the last action before restarting. Each condition ran twice per case.','695 张 EDS 输入画面中有 50 张中央区域呈灰色。我们复现了两种状态，改变重启前的操作，每种条件各重复两次。')}</p>
     <select id="sr-action">${[['B',t('Before restart','重启前')],['W',t('Wait 1.88 seconds','等待 1.88 秒')],['U',t('Scroll up 16 ticks','向上滚动 16 格')]].map(([k,v])=>`<option value="${k}" ${condition===k?'selected':''}>${v}</option>`).join('')}</select>
     <div class="sr-display" aria-live="polite"></div>
     <p class="ra-method">${t('Counts show how often the view returned. The Point panel had scrolled out of sight. In Area, the spectrum appeared even after waiting. Neither action earned another check.','数字表示恢复次数。点分析面板被滚出了视野，面分析等待后也能显示谱图。两种操作均未增加通过的检查项。')} <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/SCREEN_SCROLL.md">${t('Replay protocol','重放方法')} ↗</a></p>
    </div>`;
  recovery();
  root.querySelector('#sr-action').onchange=e=>{condition=e.target.value;recovery()};
  const button=root.querySelector('button');
  button.onclick=()=>{all=!all;paint();root.querySelector('button').focus({preventScroll:true})};
}
paint();
window.addEventListener('languagechange',paint);
if(['#restart-audit','#scroll-recovery'].includes(location.hash))document.querySelector(location.hash).scrollIntoView({behavior:'instant'});
