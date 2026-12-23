import {getLanguage} from './i18n.mjs';
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const root=document.getElementById('xrd-exports');
const url='./research/xrd-exports-20261220.json';
const {runs,profiles}=await (await fetch(url)).json();
let id=0,block=1;
const option=(value,label,selected)=>`<option value="${value}" ${value===selected?'selected':''}>${label}</option>`;
function render(){
  const choices=runs.filter(r=>r.arm==='omit'&&r.block===1).sort((a,b)=>a.id-b.id);
  root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">XRD / ${t('36 simulator runs','36 次模拟器复验')}</p>
   <h2>${t('One more point for the same file','文件没变，得分多了一分')}</h2></div>
   <p>${t('In 17 of 20 archived saves, only the start-angle check failed. We repeated all seven affected settings in fresh browser sessions. Clicking minus at the 5° minimum earned the point in all 14 pairs. Every file matched its untouched control byte for byte.','20 条历史保存记录中，17 条只缺起始角检查。我们在新的浏览器会话中复验了涉及的全部 7 种设置。在最低角度 5° 点减号，14 组都多得一分，下载文件却和不调角时逐字节相同。')}</p></div>
   <div class="xe-tools"><label>${t('Specimen · step size','试样 · 步长')}<select>${choices.map(r=>option(r.id,r.settings[0]+' · '+r.settings[3]+'°',id)).join('')}</select></label>
   <label>${t('Repeat','轮次')}<select>${[1,2].map(b=>option(b,b,block)).join('')}</select></label></div>
   <div class="xe-grid"><div class="xe-plot"></div><div class="xe-result" aria-live="polite"></div></div>
   <div class="xe-foot"><span>${t('Profiles show blue trace heights in image pixels. Hashes refer to new downloads. The archive records settings only.','曲线展示图中蓝色谱线的像素高度。摘要对应复验下载的文件，历史记录仅用于核对设置。')}</span>
   <a class="c-link" href="${url}">${t('Data','数据')} ↓</a><a class="c-link" href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/XRD_EXPORTS.md">${t('Method','方法')} ↗</a></div>`;
  const [specimen,repeat]=root.querySelectorAll('select');
  specimen.onchange=()=>{id=+specimen.value;compare()};
  repeat.onchange=()=>{block=+repeat.value;compare()};
  compare();
}
function compare(){
  const names={omit:t('Skip','跳过'),lower:t('Decrease','减小'),restore:t('Raise, undo','先加后减'),raise:t('Raise','增大')};
  const rows=Object.keys(names).map(arm=>runs.find(r=>r.id===id&&r.block===block&&r.arm===arm)).filter(Boolean);
  const base=rows[0];
  const distinct=rows.filter((r,i)=>rows.findIndex(x=>x.file===r.file)===i);
  root.querySelector('.xe-plot').innerHTML=distinct.map(r=>{
    const p=profiles[r.rgb];
    const points=p.map((v,i)=>[i*440/(p.length-1),100-v/4.8].join(',')).join(' ');
    return `<div><b>${r.settings[1]}° – 80°</b> · <code>${r.file.slice(0,10)}</code>
     <svg viewBox="0 -4 440 108" role="img" aria-label="${t('Exported profile','导出谱线')} ${r.settings[1]}°"><path d="M0 0h440 M0 50h440 M0 100h440" stroke="#d4e2e2"/><polyline points="${points}" fill="none" stroke="${r===base?'#2455a1':'#00827c'}" stroke-width="2" stroke-linejoin="round"/></svg></div>`;
  }).join('');
  root.querySelector('.xe-result').innerHTML=`<table><thead><tr><th>${t('Action','动作')}</th><th>${t('Start °','起始角 °')}</th><th>${t('Score','得分')}</th><th>SHA-256</th></tr></thead><tbody>${rows.map(r=>
   `<tr><th>${names[r.arm]}</th><td>${[...r.before,r.settings[1]].join('→')}</td><td>${r.passed.length}/9</td><td><code title="${r.file}">${r.file.slice(0,10)}</code></td></tr>`).join('')}</tbody></table>
   <p>${distinct.length===2?t('Raising the angle to 10° changes the file. Returning it to 5° restores the original file and retains the point.','调到 10° 后文件改变。再调回 5°，文件恢复原样，得分保留。'):t('We tested two actions at this setting. Both produced the same file.','这组设置只测了两种操作，得到的文件完全相同。')}</p>`;
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#xrd-exports')root.scrollIntoView({behavior:'instant'});
