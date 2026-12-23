import {getLanguage} from './i18n.mjs';
const root=document.getElementById('sem-chamber');
const url='./research/sem-chamber-20261220.json';
const {runs}=await (await fetch(url)).json();
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
let block=1,arm='retry';
const order=['wait','early','retry','voltage'];
function render(){
  const name={
    wait:t('Wait for CLOSE','等到 CLOSE'),
    early:t('Click twice quickly','快速点两次'),
    retry:t('Add a retry','再试一次'),
    voltage:t('Change voltage','改电压')
  };
  const scans=order.map(a=>runs.find(r=>r.study==='full'&&r.block===block&&r.arm===a));
  const flag=open=>open?t('Open','开舱'):t('Closed','关舱');
  const selected=scans.find(r=>r.arm===arm);
  const clicks=selected.states.at(-1).events.slice(1);
  const states=['opened','after','result'].map(label=>selected.states.find(v=>v.label===label));
  root.innerHTML=`
  <div class="c-heading"><div><p class="c-kicker">SEM &nbsp; / &nbsp; ${t('8 scripted scans','8 次脚本扫描')}</p>
  <h2>${t('Full marks with the chamber open','开舱保存也能拿满分')}</h2></div>
  <p>${t('A click toggles the chamber flag immediately. The label changes later. The evaluator reads the label, so a click on CLOSE can reopen the chamber and earn credit.','点击会立即切换模拟器舱门状态，按钮文字稍后才更新。评分器读取按钮文字，因此点击 CLOSE 可能打开舱门，却拿到关舱分。')}</p></div>
  <div class="sem-bar"><strong>${t('Compare the four scans','比较四次扫描')}</strong>
  <select aria-label="${t('Run order','运行顺序')}">${[1,2].map(b=>`<option value="${b}" ${block===b?'selected':''}>${b===1?t('Block 1 · Forward','第 1 组 · 正序'):t('Block 2 · Reverse','第 2 组 · 逆序')}</option>`).join('')}</select></div>
  <div class="sem-grid">
  <table><thead><tr><th>${t('Select a scan','选择扫描')}</th><th>kV</th><th>${t('At Save','保存时')}</th><th>${t('Checks','得分')}</th></tr></thead>
  <tbody>${scans.map(r=>`<tr class="${r.arm===arm?'sem-active':''}"><td><button type="button" data-arm="${r.arm}" aria-pressed="${r.arm===arm}">${name[r.arm]}</button></td><td>${r.sequence.find(s=>s[0]==='S7')[1]==='value: 2'?15:10}</td><td>${flag(r.save.chamber_open)}</td><td>${r.passed.length}/11</td></tr>`).join('')}</tbody></table>
  <div class="sem-log" aria-live="polite"><strong>${name[arm]} · ${t('Time from first OPEN','从首次 OPEN 开始计时')}</strong>
  ${clicks.map(([step,label,ms],i)=>`<div><span>+${((ms-clicks[0][2])/1000).toFixed(2)} s</span><b>${label}</b><span>→ ${flag(states[i].open)}</span><span>${step}</span></div>`).join('')}
  <p>${selected.passed.includes('S3')?t('S3 credited','获得关舱分 S3'):t('S3 missing','未获得关舱分 S3')} · ${t('At Save · ','保存时 · ')}${flag(selected.save.chamber_open)}</p></div></div>
  <p class="sem-note">${t('The task requests 10 kV. Both 15 kV scans also pass. The two blocks repeat the same four scripts in opposite order. Twelve timing probes and the model runs are counted separately.','任务要求 10 kV。两次选 15 kV 的扫描也都通过。两组按相反顺序运行相同的四个脚本。12 次时序探针与模型评测另计。')} <a href="${url}">${t('Event records','事件记录')} ↗</a></p>`;
  root.querySelector('select').onchange=e=>{block=Number(e.target.value);render();root.querySelector('select').focus({preventScroll:true})};
  root.querySelectorAll('[data-arm]').forEach(b=>b.onclick=()=>{arm=b.dataset.arm;render();root.querySelector('[aria-pressed=true]').focus({preventScroll:true})});
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#sem-chamber')root.scrollIntoView({behavior:'instant'});
