const file='./research/release-motion-20261220.json';
const holdFile='./research/release-settling-20261220.json';
let dataset, seed=1604, ms=0;
export function motionPanel(root,t){
 const box=document.createElement('details');
 box.id='release-motion';
 box.className='result-more';
 root.append(box);
 box.innerHTML=`<summary>${t('Does a pass tell us how the tube arrived?','通过了终点检查，试管是怎么落下的？')}</summary><div class="rm-content"></div>`;
 const content=box.lastElementChild;
 const arms=['lower','wait','skip'];
 const names=[t('Lower','下放'),t('Wait','等时等待'),t('Direct','直接松爪')];
 const colors=['#00756f','#345b9f','#ad4723'];
 const format=pass=>pass?t('Pass','通过'):t('Fail','失败');
 async function load(){
  if(content.childElementCount)return;
  content.textContent=t('Loading trajectories…','正在加载轨迹…');
  dataset??=Promise.all([file,holdFile].map(url=>fetch(url).then(r=>r.json())));
  const [rows,hold]=await dataset;
  content.innerHTML=`<p>${t('Of 17 successful transfers, two skipped Lower. Both came from Qwen3-VL-Plus. We replayed three endings from the same state in each of eight other scenes. Wait keeps the grip closed for as long as Lower would take.','17 次成功搬运中，Qwen3-VL-Plus 的两次都跳过下放。我们在另外 8 个场景中分别从同一状态重放三种结尾。等时等待保持夹爪闭合，时长与下放相同。')}</p>
   <div class="rm-pair"><div>
    <label for="rm-seed">${t('Scene','场景')}</label> <select id="rm-seed">${Array.from({length:8},(_,i)=>'<option>'+(1601+i)+'</option>').join('')}</select>
    <div class="rm-summary" role="status"></div>
   </div><div class="rm-chart"></div></div>
   <div class="rm-clock">
    <label for="rm-ms">${t('Scene 1604 · Wait · Time after submission','场景 1604 · 等时等待 · 提交后经过的时间')}</label>
    <output for="rm-ms"></output>
    <input type="range" step="2" min="0" max="1000" id="rm-ms">
    <div class="rm-stops">${[0,296,302,364,1000].map(v=>'<button type="button" data-ms="'+v+'">'+v+' ms</button>').join('')}</div>
    <p>${t('The check requires a height strictly between 829 and 831 mm and a horizontal error under 15 mm. The official result is the one at 0 ms.','高度须严格介于 829 和 831 毫米之间，水平误差须小于 15 毫米。评分保留 0 毫秒时的判定。')}</p>
   </div>
   <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/RELEASE_MOTION.md">${t('Protocol','实验方法')} ↗</a> · <a href="${file}" download>${t('Heights','高度数据')} ↓</a> · <a href="${holdFile}" download>${t('Hold samples','等待数据')} ↓</a>`;
  const pick=content.querySelector('select'), slider=content.querySelector('input');
  const chart=content.querySelector('.rm-chart'), clock=content.querySelector('.rm-clock');
  const initial=rows.find(r=>r.arm==='wait'&&r.seed===1604).events.at(-2);
  function showTime(){
   const [xy,z,pass]=ms?hold[ms/2-1]:[initial.body_xy,initial.height,initial.predicate];
   clock.querySelector('output').textContent=ms+' ms · '+z.toFixed(2)+' mm · '+t('XY error ','水平误差 ')+xy.toFixed(2)+' mm · '+format(pass);
   clock.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.ms===ms)));
  }
  function show(){
   const group=arms.map(arm=>rows.find(r=>r.seed===seed&&r.arm===arm));
   const x=s=>43+s*180, y=z=>25+(940-z)*1.1;
   const label=t('Tube height (mm)','试管高度（毫米）');
   let shapes='<text x="6" y="15">'+label+'</text>';
   for(const z of [830,880,930])shapes+=`<path stroke="#ccd9e2" d="M43 ${y(z)}h340"/><text x="5" y="${y(z)+4}">${z}</text>`;
   for(const s of [0,.6,1.2,1.8])shapes+=`<text text-anchor="middle" x="${x(s)}" y="190">${s}</text>`;
   shapes+='<text x="207" y="213" text-anchor="middle">'+t('Time after Transfer (s)','水平移动结束后（秒）')+'</text>';
   const summary=group.map((r,i)=>{
    const z=r.z_mm;
    const vmax=Math.max(...z.slice(1).map((v,j)=>(z[j]-v)/2));
    const pts=z.map((v,j)=>x(j*.002).toFixed(2)+','+y(v).toFixed(2)).join(' ');
    shapes+=`<polyline fill="none" stroke="${colors[i]}" stroke-width="2.5" points="${pts}"/>`;
    return `<div><strong style="color:${colors[i]}">${names[i]}</strong><b>${vmax.toFixed(3)}</b><span>${format(r.events.at(-2).predicate)}</span></div>`;
   }).join('');
   content.querySelector('.rm-summary').innerHTML='<div><span>'+t('Action','操作')+'</span><span>'+t('Peak m/s','峰值 m/s')+'</span><span>'+t('Submit','提交')+'</span></div>'+summary;
   chart.innerHTML=`<svg viewBox="0 0 396 222" role="img" aria-label="${label} · ${seed}">${shapes}</svg>`;
   clock.hidden=seed!==1604;
  }
  pick.value=seed;
  pick.onchange=()=>{seed=+pick.value;show()};
  slider.value=ms;
  slider.oninput=()=>{ms=+slider.value;showTime()};
  clock.querySelectorAll('button').forEach(b=>b.onclick=()=>{slider.value=b.dataset.ms;slider.oninput()});
  show();showTime();
 }
 box.ontoggle=()=>{if(box.open)load()};
 if(location.hash==='#release-motion'){box.open=true;box.scrollIntoView({behavior:'instant'})}
}
