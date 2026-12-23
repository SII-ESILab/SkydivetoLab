import {getLanguage} from './i18n.mjs';
const root=document.getElementById('unit-view');
const data=await (await fetch('./research/coordinates-20261220/screens.json')).json();
const models=['glm-5.4','qwen4-max','deepseek-v4.1-flash-1214'];
const names=['GLM-5.4','Qwen4-Max','DeepSeek-V4.1-Flash'];
const skills=['lift_tube','release_tube','support_tube','unscrew_cap'];
const pick=(en,zh)=>getLanguage()==='zh'?zh:en;
function add(parent,tag,css,text){
  const el=document.createElement(tag);
  el.className=css;
  if(text!=null)el.textContent=text;
  parent.append(el);
  return el;
}
const board=r=>data.layouts[r.task+r.menu];
function point(r){
  if(!r.answer)return null;
  const {x,y}=r.answer;
  return r.units==='pixels'?[x,y]:[evenRound(x*1023),evenRound(y*639)];
}
function hit(r){
  const p=point(r);
  if(!p)return null;
  return Object.keys(board(r)).find(k=>{
    const [x,y,w,h]=board(r)[k][1];
    return p[0]>=x&&p[0]<=w&&p[1]>=y&&p[1]<=h;
  });
}
const pairs=models.map(m=>skills.flatMap(skill=>[211,212].flatMap(scene=>[211,212].map(menu=>
  ['normalized','pixels'].map(u=>data.rows.find(r=>r.model===m&&r.skill===skill&&r.scene===scene&&r.menu===menu&&r.units===u))
))));
let selected=0;
function render(){
  root.replaceChildren();
  const wrap=add(root,'div','unit-layout');
  const left=add(wrap,'div','unit-left');
  add(left,'p','unit-intro',pick('16 matched screens per model · Select a column pair','每个模型 16 个相同画面对照 · 选择一列查看'));
  const right=add(wrap,'div','unit-right');
  right.setAttribute('aria-live','polite');
  const tiles=[];
  function show(idx){
    selected=idx;
    tiles.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===idx)));
    right.replaceChildren();
    const row=Math.floor(idx/16);
    const group=pairs[row][idx%16],a=group[0];
    add(right,'b','unit-title',names[row]+' · '+a.target+'  '+board(a)[a.target][0].replaceAll('_',' '));
    add(right,'div','unit-id',pick('Scene ','场景 ')+a.scene+pick('   /   Menu ','   /   菜单 ')+a.menu);
    const panel=add(right,'div','unit-panel');
    for(const [key,[skill,box]] of Object.entries(board(a))){
      const el=add(panel,'div',key===a.target?'unit-row goal':'unit-row');
      add(el,'b','',key);add(el,'span','',skill.replaceAll('_',' '));
      el.style.top=box[1]/6.4+'%';el.style.height=(box[3]-box[1]+1)/6.4+'%';
    }
    group.forEach((r,j)=>{
      const p=point(r);
      const color=j?'real':'grid';
      if(p){
        const dot=add(panel,'i','unit-dot '+color);
        dot.style.top=p[1]/6.4+'%';
        dot.style.left=(p[0]-704)/3.2+'%';
      }
      const label=add(right,'div','unit-result');
      add(label,'i','unit-dot '+color);
      add(label,'span','',j?pick('Pixels','像素'):'0–1000');
      add(label,'span','',p?'('+p.join(', ')+') → '+(hit(r)||pick('gap','空隙')):pick('Malformed JSON','格式错误'));
    });
  }
  const titles=pick(['Lift','Release','Support','Unscrew'],['举升','松开','支撑','旋盖']);
  pairs.forEach((cases,i)=>{
    const head=add(left,'div','unit-heading');
    add(head,'strong','',names[i]);
    add(head,'span','',pick('Grid ','千分制 ')+cases.filter(g=>hit(g[0])===g[0].target).length+'/16   ·   '+pick('Pixels ','像素 ')+cases.filter(g=>hit(g[1])===g[1].target).length+'/16');
    const line=add(left,'div','unit-line');
    const labels=add(line,'div','unit-keys');
    add(labels,'span','','0–1000');add(labels,'span','',pick('Pixels','像素'));
    for(let k=0;k<4;k++){
      const set=add(line,'div','unit-group');
      add(set,'div','unit-task',titles[k]);
      cases.slice(4*k,4*k+4).forEach(group=>{
        const idx=tiles.length;
        const tile=add(set,'button','unit-pair');
        const r=group[0];
        const desc=names[i]+' '+titles[k]+' '+r.scene+' / '+r.menu;
        const state=group.map(r=>{
          const ok=hit(r)===r.target;
          add(tile,'span',ok?'yes':'no',ok?'✓':'×');
          return ok?pick('hit','命中'):pick('miss','未命中');
        });
        tile.title=desc+' · '+state.join(' / ');
        tile.setAttribute('aria-label',tile.title);
        tile.onclick=()=>show(idx);
        tiles.push(tile);
      });
    }
  });
  add(left,'p','study-meta',pick('A check means the point hit the requested button. A cross includes misses and one malformed reply. Each operation crosses two scenes with two menu orders. Both markers show decoded image pixels.','对勾表示落点命中目标，叉号包括偏离目标和一次格式错误。每个操作交叉使用两个场景和两种菜单顺序。两个标记均为换算后的图像像素。'));
  show(selected);
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#coordinates')document.querySelector('#coordinates').scrollIntoView({behavior:'instant'});

// The simulator rounds ties to the nearest even pixel.
function evenRound(n){
  return n%2000===500 ? Math.floor(n/1000) : Math.round(n/1000);
}
const repeated=await (await fetch('./research/coordinates-20261220/repeats.json')).json();
const units=['normalized','pixels'];
const tones=['repeat-grid','repeat-pixel'];
let scale=0;
function renderRepeats(){
  const view=document.getElementById('repeat-view');
  view.replaceChildren();
  const wrap=add(view,'div','repeat-wrap');
  const summary=add(wrap,'div','');
  const barHead=add(summary,'div','repeat-top');
  add(barHead,'b','',pick('Click disagreement','点击结果不一致率'));
  const legend=add(barHead,'div','repeat-scale');
  const names=['0–1000',pick('Pixels','像素')];
  names.forEach((n,i)=>add(legend,'span',tones[i],n));
  const axes=pick(['Same screen','New scene','New menu'],['同图重复','只换场景','只换菜单']);
  ['same','scene','menu'].forEach((axis,i)=>{
    for(const [j,unit] of units.entries()){
      const result=repeated.summary[unit].contrasts[axis];
      const pct=100*result.disagreements/result.pairs;
      const line=add(summary,'div','repeat-bar '+tones[j]+(j?'':' repeat-label'));
      add(line,j?'span':'b','',j?'':axes[i]);
      const track=add(line,'div','repeat-track');
      add(track,'i','').style.width=pct+'%';
      add(line,'strong','',pct.toFixed(2)+'%');
      add(line,'small','',result.disagreements+'/'+result.pairs);
      line.setAttribute('role','img');
      line.setAttribute('aria-label',axes[i]+' · '+names[j]+' · '+pct.toFixed(2)+'%');
    }
  });
  add(summary,'p','study-meta',pick(
    'Four clicks give six pairs on each screen. Changing one factor gives 16 pairs for each of eight screen pairs. Comparisons reuse replies.',
    '同一画面四次点击可组成六对。单独换场景或菜单各有八组对照画面，每组可组成 16 对。多组比较会用到同一条回答。'));
  const detail=add(wrap,'div','');
  const top=add(detail,'div','repeat-top');
  add(top,'b','',pick('Hits by operation','按动作查看命中'));
  const controls=add(top,'div','repeat-tabs');
  const table=add(detail,'div','');
  table.setAttribute('aria-live','polite');
  const labels=pick(['Lift tube','Release tube','Support tube','Unscrew cap'],['举升试管','松开试管','支撑试管','旋开管盖']);
  function draw(){
    table.replaceChildren();
    table.className=tones[scale];
    [...controls.children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===scale)));
    const head=add(table,'div','repeat-row head');
    add(head,'b','',pick('Scene/menu','场景 / 菜单'));
    const cols=[[211,211],[211,212],[212,211],[212,212]];
    cols.forEach(([s,m])=>add(head,'span','',s+'/'+m));
    add(head,'strong','',repeated.summary[units[scale]].hits+'/64');
    skills.forEach((skill,i)=>{
      const row=add(table,'div','repeat-row');
      add(row,'b','',labels[i]);
      let count=0;
      cols.forEach(([s,m])=>{
        const attempts=repeated.rows.filter(t=>{
          const r=data.rows[t.source];
          return r.scene===s&&r.menu===m&&r.units===units[scale]&&r.skill===skill;
        });
        const dots=add(row,'div','repeat-dots');
        const letters=attempts.map(t=>{
          const r=data.rows[t.source];
          const result=hit({...r,answer:t.answer});
          const ok=result===r.target;
          count+=Number(ok);
          add(dots,'i',ok?'on':'');
          return result||'–';
        });
        dots.title=labels[i]+' · '+s+'/'+m+' · '+pick('Target ','目标 ')+data.rows[attempts[0].source].target+' · '+letters.join(' ');
        dots.setAttribute('role','img');
        dots.setAttribute('aria-label',dots.title);
      });
      add(row,'strong','',count+'/16');
    });
  }
  names.forEach((name,i)=>{
    const b=add(controls,'button',tones[i],name);
    b.onclick=()=>{scale=i;draw();};
  });
  draw();
  add(detail,'p','study-meta',pick(
    'Each dot is a fresh reply in run order. Filled dots hit the requested button. Switch units to compare the same 16 images.',
    '圆点按复测轮次排列，实心表示命中。切换坐标单位，对比相同的 16 张图。'));
}
renderRepeats();
window.addEventListener('languagechange',renderRepeats);
if(location.hash==='#repeats')document.querySelector('#repeats').scrollIntoView({behavior:'instant'});
const poolRoot=document.querySelector('#point-pool');
let poolScope='all';
function poolView(){
 const choices={all:pick('All screens','全部画面'),menu211:pick('Menu 211','菜单 211'),menu212:pick('Menu 212','菜单 212'),scene211:pick('Camera 211','场景 211'),scene212:pick('Camera 212','场景 212')};
 const n=poolScope==='all'?16:8;
 const tally=Array.from({length:5},()=>[0,0,0]);
 for(let i=0;i<16;i++){
  const sample=pairs[0][i][0];
  if(!['all','scene'+sample.scene,'menu'+sample.menu].includes(poolScope))continue;
  const [l,t,r,b]=board(sample)[sample.target][1];
  for(let j=0;j<3;j++){
   const points=pairs.map((p,m)=>{
    const reply=p[i][j===2?1:0];
    // Prior baseline agreement selects raw units only for GLM on both menus.
    return point((j===1&&m===0)?{...reply,units:'pixels'}:reply);
   });
   if(points.every(Boolean)){
    const axes=[0,1].map(k=>points.map(p=>p[k]).sort((a,b)=>a-b));
    points.push(axes.map(([a,b,c])=>Math.round((a+b+c)/3)),axes.map(v=>v[1]));
   }
   points.forEach((p,m)=>{if(p&&l<=p[0]&&p[0]<=r&&t<=p[1]&&p[1]<=b)tally[m][j]++;});
  }
 }
 const labels=['GLM-5.4','Qwen4-Max','DeepSeek',pick('Mean','均值'),pick('Median','中位数')];
 poolRoot.innerHTML=`<div class="pair-controls"><h3>${pick('Can three models agree on one click?','三个模型一起预测，点击会更准吗？')}</h3>
 <label>${pick('Compare','范围')} <select id="pool-scope">${Object.entries(choices).map(([id,label])=>`<option value="${id}" ${poolScope===id?'selected':''}>${label}</option>`).join('')}</select></label></div>
 <table><thead><tr><th>${pick('Point','落点')}</th><th>${pick('Grid','千分制')}</th><th>${pick('Selected','按模型选择')}</th><th>${pick('Pixels','像素提问')}</th></tr></thead>
 <tbody>${tally.map((row,i)=>`<tr><th scope="row">${labels[i]}</th>${row.map(v=>`<td><span style="--v:${100*v/n}%">${v}/${n}</span></td>`).join('')}</tr>`).join('')}</tbody></table>
 <p class="pair-note">${pick('Grid and Selected use the same answers. On earlier runs with the other menu, only GLM matched its own letters more often with raw pixels. Applying that rule raises the three-model mean from 5 to 15 hits across all 16 screens, tying Qwen alone. Pixels uses a separate prompt. One malformed reply counts as a miss for both summaries.','前两列复用同一批回答。根据另一套菜单的历史记录，只有 GLM 直接按像素解释时更符合自己选的字母。按模型选择单位后，三个模型的均值在全部 16 张画面中从命中 5 次提高到 15 次，追平单独使用千问。最后一列另用像素提问。一次回答格式错误，均值和中位数都计为未命中。')}</p>
 <a class="c-link" href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/POINT_POOL.md">${pick('How the points were combined','落点计算方法')} ↗</a>`;
 const select=poolRoot.querySelector('select');
 select.onchange=()=>{poolScope=select.value;poolView();poolRoot.querySelector('select').focus({preventScroll:true})};
}
poolView();
window.addEventListener('languagechange',poolView);
if(location.hash==='#point-pool')poolRoot.scrollIntoView({behavior:'instant'});

