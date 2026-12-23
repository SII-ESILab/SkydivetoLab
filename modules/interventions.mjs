import {getLanguage} from './i18n.mjs';
const root=document.getElementById('button-swap');
const data=await (await fetch('./research/button-swap-20261220.json')).json();
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const codes=['release_tube','lift_tube','support_tube','unscrew_cap'];
const labels={
  transfer:['Approach tube','Release tube','Withdraw','Submit','Transfer tube','Grip tube','Open gripper','Lift tube','Lower tube'],
  unscrew:['Support tube','Unscrew cap','Lift to workspace','Grip cap','Open grippers','Approach cap','Submit','Grip tube']
};
const pick=[0,0,0];
function panel(s){
 const pts=data.rows.filter(r=>r.screen===s.id).map(({answer:a})=>[Math.round(a.x*1023/1000),Math.round(a.y*639/1000)]);
 const row=s.order.indexOf(s.target),top=40+66*row;
 const hit=([x,y])=>x>=711&&x<=1007&&y>=top&&y<=top+57;
 const count=pts.filter(hit).length;
 const name=s.swap?t('Swapped','交换后'):t('Base row','原始行');
 const title=name+' · '+count+'/3';
 const fig=document.createElement('figure');
 const svg=['<svg role="img" viewBox="686 0 348 640">'];
 svg.push('<title>'+title+'</title>');
 [...s.order].forEach((key,i)=>{
   const y=40+i*66;
   svg.push('<rect x="711" y="'+y+'" width="297" height="58" fill="'+(i===row?'#a0f2d7':'#e7eff3')+'"/>',
    '<rect x="711" y="'+y+'" width="47" height="58" fill="#147782"/>',
    '<text x="734" y="'+(y+36)+'" fill="white" font-size="20" text-anchor="middle">'+key+'</text>',
    '<text x="769" y="'+(y+36)+'" fill="#0a2030" font-size="21" font-weight="500">'+labels[s.task][key.charCodeAt(0)-65]+'</text>');
 });
 for(const pt of pts)svg.push('<circle cx="'+pt[0]+'" cy="'+pt[1]+'" r="8" fill="'+(hit(pt)?'#007665':'#bf441d')+'" stroke="white" stroke-width="2"><title>'+pt.join(', ')+'</title></circle>');
 const mean=[0,1].map(i=>Math.round(pts.reduce((z,p)=>z+p[i],0)/pts.length));
 const msg=t('Mean','均值')+' ('+mean.join(', ')+') · '+(hit(mean)?t('hit','命中'):t('miss','未命中'));
 svg.push('<path class="mean-point" data-hit="'+Number(hit(mean))+'" d="M0 -12 L12 0 L0 12 L-12 0 Z" transform="translate('+mean.join(' ')+')" fill="none" stroke="#124cce" stroke-width="4"><title>'+msg+'</title></path>');
 fig.innerHTML='<figcaption>'+title+'</figcaption>'+svg.join('')+'</svg><small>y = '+pts.map(p=>p[1]).join(', ')+' px</small><small class="mean-note">'+msg+'</small>';
 return fig;
}
function render(){
 root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">DeepSeek-V4.1-Flash / 96</p><h2>${t('When the target changes rows','当目标按钮换了行')}</h2></div><p>${t('The model named the right letter 96 times and hit the button 71 times. We kept each letter with its label while moving the button.','96 次回答中，模型全部选对了字母，落点命中 71 次。移动按钮时，字母和操作名称一起移动。')}</p></div>
 <div class="swap-view"><div><h3>${t('Which change affected the click?','哪种变化影响了点击？')}</h3>
 <p>${t('A pair disagrees when one point hits and the other misses. Changing the camera gave the same rate as repeating a screen. Swapping the target with one other button gave the largest difference.','一对回答中一次点中、一次没点中，记作一次不一致。换相机场景和重复同一画面的不一致率相同。目标按钮和另一按钮交换位置时，不一致率最高。')}</p>
 <div class="swap-bars"></div><p>${t('Each screen has three trials. Pairs share responses. Rotating the other rows leaves both swap positions fixed.','每张画面测三次，配对会复用回答。轮换其余按钮时，参与交换的两个位置保持不动。')}</p>
 <h3>${t('Inspect the three clicks','查看三次落点')}</h3><div class="swap-controls"></div>
 <p>${t('Mint marks the target. Green dots hit and orange dots miss. The blue diamond is the mean of three clicks. It hits on 29/32 screens. In scene 212 with the base menu and other rows fixed, all three Release clicks miss but their mean hits.','浅绿为目标行，绿点命中，橙点未命中。蓝色菱形是三个落点的均值，在 32 张画面中命中 29 张。切换到场景 212，保持其他行不变，原始行的三次释放均未命中，但均值命中。')}</p></div>
 <div class="swap-panels" aria-live="polite"></div></div>
 <div class="c-source-list"><a class="c-link" href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/POINT_MEAN.md">${t('Averaging clicks','落点均值')} ↗</a><a class="c-link" href="./research/button-swap-20261220.json">${t('All 96 points','96 个落点')} ↗</a><a class="c-link" href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/INTERVENTIONS.md">${t('Methods and data','方法与数据')} ↗</a></div>`;
 const bars=root.querySelector('.swap-bars');
 [[t('Repeat','重复'),30,96],[t('Scene','场景'),45,144],[t('Other rows','其他行'),47,144],[t('Target swap','目标换行'),71,144]].forEach(([name,n,d],i)=>{
   bars.insertAdjacentHTML('beforeend','<span>'+name+'</span><i><b class="'+(i===3?'high':'')+'" style="width:'+100*n/d+'%"></b></i><span>'+n+'/'+d+' · '+(100*n/d).toFixed(2)+'%</span>');
 });
 function show(){
  const rows=data.screens.filter(s=>s.skill===codes[pick[0]]&&s.scene===211+pick[1]&&s.rotate===pick[2]).sort((a,b)=>a.swap-b.swap);
  root.querySelector('.swap-panels').replaceChildren(...rows.map(panel));
 }
 const menus=[t(['Release tube','Lift tube','Support tube','Unscrew cap'],['释放试管','提起试管','支撑试管','旋开管盖']),[t('Scene 211','场景 211'),t('Scene 212','场景 212')],[t('Other rows fixed','其他行不变'),t('Other rows rotated','轮换其他行')]];
 menus.forEach((options,i)=>{
  const sel=document.createElement('select');
  sel.setAttribute('aria-label',t(['Operation','Scene','Other buttons'],['操作','场景','其他按钮'])[i]);
  options.forEach(label=>sel.add(new Option(label)));
  sel.selectedIndex=pick[i];sel.onchange=()=>{pick[i]=sel.selectedIndex;show()};
  root.querySelector('.swap-controls').append(sel);
 });
 show();
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#button-swap')root.scrollIntoView({behavior:'instant'});
