import {getLanguage} from './i18n.mjs';

const study=await (await fetch('./research/triplets-20261220.json')).json();
const root=document.querySelector('#triplets');
const bySeed=new Map();
for(const {seed,arm,events} of study.runs){
  if(!bySeed.has(seed))bySeed.set(seed,{seed,initial:events[0].body_xy});
  bySeed.get(seed)[arm]=events;
}
const plotted=[...bySeed.values()].filter(s=>!study.flagged_seeds.includes(s.seed))
  .sort((a,b)=>a.initial-b.initial||a.seed-b.seed);
let selected=1203;
const mm=x=>x.toFixed(2);

const measurements=await (await fetch('./research/pads-20261220.json')).json();
const {controllers,slots}=measurements;
let position=0;
const anomaly=r=>r.reversed||r.maxsep>1000;
const both=r=>r.events[3].pads===2;
const fresh=Array.from({length:8},(_,i)=>1301+i);
const cell=(seed,i)=>slots.find(r=>r.seed===seed&&r.cell===i);
const pairs=fresh.map(s=>[cell(s,0),cell(s,1)]);
const eligible=pairs.filter(pair=>!pair.some(anomaly));
const effect=list=>list.filter(([a,b])=>!both(a)&&both(b)).length+'/'+list.length;

function rack(t){
  const group=i=>slots.filter(r=>r.cell===i);
  const header=t('Both pads on cap at the end of Transfer','横移结束时两侧都接触管盖');
  const button=i=>{
    const g=group(i),v=g.filter(anomaly).length;
    const title=t('Source','起点')+' '+g[0].source[1]+' · '+t('Target','终点')+' '+g[0].target[1];
    return `<button type="button" data-cell="${i}" title="${title}" aria-label="${title} · ${g.filter(both).length}/8"><b>${g.filter(both).length}/8</b><span>${v} ${t('flagged','次异常')}</span></button>`;
  };
  return `<div class="d-grid tr-rack" id="rack-slots">
    <div><h3>${t('Move both slots by 36 mm','起点和终点同时平移 36 毫米')}</h3>
    <p>${t('We crossed two source slots with two targets on eight new arm starts. Every script skipped Lift. The upper right and lower left cells have identical travel vectors for a given arm start.','固定每次的机械臂初始姿态，交叉测试两个起点和两个终点，全部省略提起动作。共 8 种初始姿态。下表右上角与左下角的移动方向和距离完全相同。')}</p>
    <div class="tr-cells"><span>y (mm)</span><strong>${t('Target','终点')} +200</strong><strong>${t('Target','终点')} +236</strong>
     <strong>${t('Start','起点')} −128</strong>${button(2)}${button(0)}
     <strong>${t('Start','起点')} −164</strong>${button(1)}${button(3)}</div>
    <small>${header} · ${t('Select a cell to inspect all eight trials.','点选格子查看 8 次试验的记录。')}</small>
    <p>${t('Moving both slots changed missing contact to two-pad contact in '+effect(pairs)+' matched pairs. Excluding pairs with a clock reset or a cap–body gap above 1 m leaves '+effect(eligible)+'.','同时移动两个槽位后，'+effect(pairs)+' 组从两侧均不接触变为两侧都接触。剔除仿真时钟回退或管盖与管身间距超过 1 米的配对后，结果为 '+effect(eligible)+'。')}</p>
    </div><div class="tr-observed" aria-live="polite"></div></div>
    <p class="d-note"><a href="./research/pads-20261220.json">${t('Contact data','接触记录')} ↓</a> · <a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/PAD_CONTACTS.md">${t('Study design','实验设计')} ↗</a></p>`;
}
function pick(i,t){
  position=i;
  root.querySelectorAll('.tr-cells button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.cell===i)));
  const g=fresh.map(s=>cell(s,i));
  const place=g[0].source[1]+' → +'+g[0].target[1]+' mm';
  root.querySelector('.tr-observed').innerHTML=`<h3>${t('At transfer end','横移结束')} · ${place}</h3>
   <table><thead><tr><th>${t('Seed','种子')}</th><th>${t('Pads','接触数')}</th><th>${t('Cap (mm)','管盖 (mm)')}</th><th>${t('Body (mm)','管身 (mm)')}</th></tr></thead><tbody>
   ${g.map(r=>{const e=r.events[3];return `<tr class="${anomaly(r)?'tr-alert':''}"><th>${r.seed}${anomaly(r)?' *':''}</th><td>${e.pads}</td><td>${anomaly(r)?"—":mm(e.cap_xy)}</td><td>${anomaly(r)?"—":mm(e.body_xy)}</td></tr>`}).join('')}
   </tbody></table><small>${t('Horizontal distance to target. Distances are hidden for flagged runs (*). None of the 32 trials passed the tube position test.','表中为距目标的水平距离。星号标出的异常试验不显示距离。32 次试验均未通过管身位置检查。')}</small>`;
}

function contactView(seed,t,arm){
  const row=controllers.find(r=>r.seed===seed&&r.arm===arm);
  if(!row)return '';
  const {times,ends,trace,changes}=row;
  const first=times.lift_tube??times.grip_tube;
  const x=ms=>45+386*(ms-first)/(times.release_tube-first);
  const max=Math.ceil(Math.max(...controllers.filter(v=>v.seed===seed).flatMap(v=>v.trace.flatMap(p=>p.slice(1))))/100)*100;
  const y=val=>157-135*val/max;
  const colors=['#315a9e','#008273','#b34d23'];
  const labels=[t('Pinch site','夹爪中心'),t('Cap','管盖'),t('Body','管身')];
  const none=ends.transfer_tube[0]===0;
  const desc=none?t('Neither pad touched the cap over the last ','横移结束前的最后 ')+((times.transfer_tube-changes.at(-1)[0])/1000).toFixed(3)+t(' s of Transfer.',' 秒，两侧夹垫都没有接触管盖。'):t('Both pads touched the cap when Transfer ended.','横移结束时，两侧夹垫都接触管盖。');
  const tick=(op,label,anchor)=>`<line x1="${x(times[op])}" x2="${x(times[op])}" y1="20" y2="157" stroke="#9db4c6" stroke-dasharray="2 3"/><text x="${x(times[op])}" y="178" text-anchor="${anchor}">${label}</text>`;
  return `<h3>${arm==='lift'?t('With Lift','保留提起'):t('Without Lift','省略提起')} · ${seed}</h3>
    <div class="tr-keys">${labels.map((w,k)=>`<strong style="color:${colors[k]}">${w}</strong>`).join('')}<span>mm</span></div>
    <svg role="img" aria-label="${t('Distance to target','距目标的距离')}" viewBox="0 0 450 192">
    ${none?`<rect x="${x(changes.at(-1)[0])}" y="20" width="${x(times.transfer_tube)-x(changes.at(-1)[0])}" height="137" fill="#faece4"/>`:''}
    ${[0,max/2,max].map(v=>`<path d="M45,${y(v)}H431" stroke="#d4dfe6"/><text x="35" y="${y(v)+4}" text-anchor="end">${v}</text>`).join('')}
    ${arm==='lift'?tick('lift_tube',t('Lift','提起'),'start'):tick('grip_tube',t('Grip','夹紧'),'start')}${tick('transfer_tube',t('Transfer','横移'),'middle')}${tick('release_tube',t('Open','松爪'),'end')}
    ${[2,1,0].map(k=>`<polyline points="${trace.map(r=>x(r[0])+','+y(r[k+1])).join(' ')}" fill="none" stroke="${colors[k]}" stroke-width="2.8" stroke-dasharray="${k===0?'5 4':'none'}"/>`).join('')}</svg>
    <p>${desc} ${t('Cap error after lowering and opening','下放和松爪后的管盖误差')} · ${mm(ends.lower_tube[2])} → ${mm(ends.release_tube[2])} mm.</p>`;
}


function render(){
  const t=(en,zh)=>getLanguage()==='zh'?zh:en;
  const label=t('Scene','场景');
  const body=t('Body','管身'),cap=t('Cap','管盖');
  const series=plotted.map(s=>{
    const {body_xy:b,cap_xy:c}=s.replace.at(-1);
    const info=label+' '+s.seed+' · '+body+' '+mm(b)+' mm · '+cap+' '+mm(c)+' mm';
    return `<button type="button" class="tr-stick" data-seed="${s.seed}" aria-label="${info}" title="${info}" style="--shift:${b-c<20?3:0}px;--b:${b/6}%;--c:${c/6}%"><span></span></button>`;
  }).join('');
  const names={lift:t('Keep Lift','保留提起'),replace:t('Replace with Transfer','换成横移'),omit:t('Skip Lift','省略提起')};
  const story=t('What moves when the arm skips Lift?','省去提起动作，机械臂移走了什么？');
  root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('Controller study / 24 scenes','控制器实验 / 24 个场景')}</p><h2>${story}</h2></div>
    <p>${t('The original script passed all 24 scenes. Replacing Lift with a second Transfer or skipping Lift failed every time. In 17 of 23 comparable scenes both edits put the cap within 15 mm while the body stayed over 330 mm away.','保留提起动作时，24 个场景全部通过。把提起换成横移，或直接省略提起，两组都没有通过。在可比较的 23 个场景中，两种改法都在相同的 17 个场景里让管盖进入目标 15 毫米范围，而管身仍在 330 毫米以外。')}</p></div>
    <div class="d-grid tr-layout"><div>
      <h3>${t('Final horizontal error after replacing Lift','把提起换成横移后的水平误差')}</h3>
      <div class="tr-key"><span>${t('Distance to target (mm)','距目标的距离（毫米）')}</span><b>● ${body}</b><b>◆ ${cap}</b></div>
      <div class="tr-plot">${[0,200,400,600].map(v=>`<span style="bottom:${v/6}%">${v}</span>`).join('')}${series}</div>
      <div class="tr-axis"><span>${t('Shorter','近')}</span><strong>${t('Initial distance to target','初始距离')}</strong><span>${t('Longer','远')}</span></div>
      <small>${t('Select a line to compare all three scripts for that scene. Scenes 1209 and 1219 start at the same distance but their caps finish 135.0 and 1.3 mm away.','点选竖线，比较同一场景的三种脚本。场景 1209 和 1219 的起始距离相同，最终管盖距目标分别为 135.0 和 1.3 毫米。')}</small>
    </div><div><label for="triplet-seed">${t('Compare the same scene','同一场景下的三种脚本')}</label>
      <select id="triplet-seed">${[...bySeed.values()].map(s=>`<option value="${s.seed}">${label} ${s.seed} · ${t('Start','初始距离')} ${s.initial.toFixed(1)} mm${study.flagged_seeds.includes(s.seed)?t(' · reset',' · 时钟回退'):''}</option>`).join('')}</select>
      <div class="tr-info" aria-live="polite"></div>
    </div></div>
    <div class="d-grid tr-comparison"><div class="tr-series tr-with"></div><div class="tr-series tr-without"></div></div>
    <p class="d-note">${t('These are scripted simulations. A numerical reset in scene 1210 invalidated the two edited paths for distance comparisons. All 72 original outcomes remain in the records.','本实验使用固定脚本。场景 1210 的两条修改路径出现数值异常和时钟回退，因此整组不参与距离比较。记录保留了全部 72 次原始结果。')} <a href="./research/triplets-20261220.json">${t('Download records','下载数据')} ↗</a></p>${rack(t)}`;
  root.querySelectorAll('.tr-cells button').forEach(b=>b.onclick=()=>pick(+b.dataset.cell,t));
  pick(position,t);
  const chooser=root.querySelector('#triplet-seed');
  const buttons=root.querySelectorAll('.tr-stick');
  function show(seed){
    selected=seed;
    root.querySelector('.tr-with').innerHTML=contactView(seed,t,'lift');
    root.querySelector('.tr-without').innerHTML=contactView(seed,t,'omit');
    chooser.value=String(seed);
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.seed)===seed)));
    const s=bySeed.get(seed);
    const reset=study.flagged_seeds.includes(seed);
    const rows=Object.entries(names).map(([arm,name])=>{
      const end=s[arm].at(-1);
      const invalid=reset&&arm!=='lift';
      const pass=end.submitted&&end.predicate;
      return `<tr><th scope="row">${name}</th><td>${invalid?'—':mm(end.body_xy)}</td><td>${invalid?'—':mm(end.cap_xy)}</td><td>${pass?t('Pass','通过'):t('Fail','失败')}</td></tr>`;
    }).join('');
    const rejection=s.replace[4].error;
    const near=s.replace.at(-1).cap_xy<15;
    const note=reset?t('Both edits triggered a simulation clock reset. Their final distances are omitted.','两种改法都触发了仿真时钟回退，不展示这两次的最终距离。'):
      (near?t('Only the cap finished within 15 mm in both edited scripts. ','两种改法都只有管盖进入 15 毫米范围。'):t('The cap and body both finished outside the 15 mm zone in both edited scripts. ','两种改法的管盖和管身最终都在 15 毫米范围外。'))+
      (rejection?t('The controller rejected the second Transfer. Skipping Lift caused no controller error.','控制器拒绝了第二次横移。直接省略提起时，控制器没有报错。'):t('The controller accepted every operation.','控制器接受了每一步操作。'));
    root.querySelector('.tr-info').innerHTML=`<table><thead><tr><th>${t('Script','脚本')}</th><th>${body} (mm)</th><th>${cap} (mm)</th><th>${t('Result','结果')}</th></tr></thead><tbody>${rows}</tbody></table>
       <p class="d-example">${note}</p><small>${t('The simulator checks the tube body’s horizontal error and height. It does not score the cap.','模拟器检查管身的水平误差与高度，管盖位置不参与判分。')}</small>`;
  }
  chooser.onchange=()=>show(Number(chooser.value));
  buttons.forEach(b=>b.onclick=()=>show(Number(b.dataset.seed)));
  show(selected);
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#rack-slots')root.querySelector('#rack-slots').scrollIntoView({behavior:'instant'});
if(location.hash==='#triplets')root.scrollIntoView({behavior:'instant'});
