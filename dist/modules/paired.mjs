import {getLanguage} from './i18n.mjs';
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const $=s=>document.querySelector(s);
const sem=$('#voltage');
const rack=$('#rack-rows');
const voltageURL='./research/sem-voltage-20261220.json';
const rowsURL='./research/rack-rows-20261220.json';
let block=1,group=1,delay=150;
const levels=[10,15,20,30];
const groups=[[1801,0],[1801,4],[1901,4]];
const cases=await (await fetch(voltageURL)).json();
const links=(name,url)=>`<p class="pair-links"><a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/${name}.md">${t('Method and checks','实验方法与核验')} ↗</a><a href="${url}" download>${t('Data','数据')} ↓</a></p>`;
const option=(value,label,current)=>`<option value="${value}" ${value===current?'selected':''}>${label}</option>`;
function scans(){
 const rows=cases.runs.filter(r=>r.block===block).sort((a,b)=>a.kv-b.kv);
 const title=t('Average gray level','平均灰度');
 sem.innerHTML=`<div class="c-heading"><div><p class="c-kicker">SEM / ${t('16 scripted scans','16 次脚本扫描')}</p><h2>${t('Four voltages, the same score','四档电压，评分相同')}</h2></div>
 <p>${t('The task requests 10 kV. Every setting earns full credit. Compare the brightness of the saved WOOD images. In each block we changed only the voltage setting and varied the order across blocks.','任务要求 10 kV，四档设置都拿到满分。对比保存的木材样品图像亮度。每组只改变电压设置，四组采用不同的操作顺序。')}</p></div>
 <div class="pair-controls"><label>${t('Block','实验分组')} <select>${levels.map((_,i)=>option(i+1,i+1,block)).join('')}</select></label>
 <span>${t('Scan order','扫描顺序')} · ${[...rows].sort((a,b)=>a.position-b.position).map(r=>r.kv).join(' → ')} kV</span></div>
 <table><thead><tr><th>kV</th><th>${title} · 0–255</th><th>${t('White pixels','纯白像素')}</th><th>${t('Score','评分')}</th></tr></thead>
 <tbody>${rows.map(r=>`<tr><th scope="row">${r.kv}</th><td><div class="grayline"><b style="width:${100*r.mean/255}%"></b><span>${r.mean.toFixed(2)}</span></div></td><td>${(r.white*100/(r.size[0]*r.size[1])).toFixed(2)}%</td><td>${r.passed.length}/11</td></tr>`).join('')}</tbody></table>
 <p class="pair-note">${t('Each mean uses all 743,424 pixels of the saved PNG. White means gray level 255. The labels describe a simulator setting. Brightness varies with the renderer and scan noise.','均值取自每张 PNG 的全部 743,424 个像素。纯白指灰度值为 255。电压是模拟器上的标记，渲染方式和扫描噪声也会影响亮度。')}</p>${links('SEM_VOLTAGE',voltageURL)}`;
 sem.querySelector('select').onchange=e=>{block=Number(e.target.value);scans();sem.querySelector('select').focus({preventScroll:true})};
}
scans();
let subset;
function rows(){
 if(!subset)return;
 const [first,cell]=groups[group];
 const names=[t('Short · original','短程 · 原组'),t('Middle · original','中程 · 原组'),t('Middle · new starts','中程 · 新姿态')];
 const seeds=Array.from({length:8},(_,i)=>first+i);
 const records=subset.filter(r=>seeds.includes(r.seed)&&r.cell===cell&&r.delay===delay);
 const pass=(s,x)=>records.find(r=>r.seed===s&&r.x===x).passed;
 const forward=seeds.filter(s=>pass(s,282)).length,reverse=seeds.filter(s=>pass(s,318)).length;
 const mark=v=>`<span class="${v?'row-ok':'row-fail'}">${v?t('Pass','通过'):t('Fail','失败')}</span>`;
 const y=cell===4?200:164;
 rack.innerHTML=`<div class="c-heading"><div><p class="c-kicker">AutoBio / ${t('Paired replays','配对回放')}</p><h2>${t('Swap the two rack rows','交换两个试管架的行位')}</h2></div>
 <p>${t('Keep the arm start and travel distance fixed. Reverse the 36 mm sideways component by exchanging the source and destination rows. We selected this comparison on eight starts and repeated it on eight new ones.','固定机械臂初始姿态与位移长度，交换起始行和目标行，让 36 毫米的横向位移反向。我们从八个姿态中选出这一对照，再用八个新姿态复测。')}</p></div>
 <div class="pair-controls"><label>${t('Route','路线')} <select id="row-group">${names.map((n,i)=>option(i,n,group)).join('')}</select></label><label>${t('Before lifting','上提前')} <select id="row-mode">${option(150,t('Move 300 ms','横移 300 毫秒'),delay)}${option(0,t('Lift immediately','直接上提'),delay)}</select></label></div>
 <table><caption>y · −${y} → +${y} mm</caption><thead><tr><th>${t('Arm start','初始姿态')}</th><th>x · 282 → 318 mm</th><th>x · 318 → 282 mm</th></tr></thead><tbody>
 ${seeds.map(s=>`<tr><th scope="row">${s}</th>${[282,318].map(x=>`<td>${mark(pass(s,x))}</td>`).join('')}</tr>`).join('')}</tbody>
 <tfoot><tr><th>${t('Passes','通过')}</th><td>${forward}/8</td><td>${reverse}/8</td></tr></tfoot></table>
 <p class="pair-note">${t('Both endpoints change. This comparison cannot separate the direction of travel from the starting and finishing positions. Each outcome is scored at submission.','起点与终点一起改变，因此无法单独判断方向的影响。表中结果按提交时刻评分。')}</p>${links('RACK_ROWS',rowsURL)}`;
 for(const [id,set] of [['row-group',v=>group=v],['row-mode',v=>delay=v]]){
  $('#'+id).onchange=e=>{set(Number(e.target.value));rows();$('#'+id).focus({preventScroll:true})}
 }
}
window.addEventListener('languagechange',()=>{scans();rows()});
if(location.hash==='#voltage')sem.scrollIntoView({behavior:'instant'});
subset=(await (await fetch(rowsURL)).json()).comparison;
rows();
if(location.hash==='#rack-rows')rack.scrollIntoView({behavior:'instant'});
const correctionURL='./research/recenter-20261220.json';
const repairs=(await (await fetch(correctionURL)).json()).routes;
const windowUrl='./research/return-window-20261220.json';
const timing=await (await fetch(windowUrl)).json();
const actions=['immediate','wait','recenter'];
for(const block of timing.outcomes){
 const runs=block.matched.map(row=>({seed:row.seed,results:actions.map((mode,i)=>{
  const trace=timing.runs.find(a=>a.mode===mode&&a.seed===row.seed&&a.delay*2===block.ms);
  return {passed:row.passed[i],gap:row.gap[i],offset:row.offset[i],added_ms:i?row.added_ms:0,height:trace.events.at(-2).height};
 })}));
 repairs.push({source:[318,-200],target:[282,200],ms:block.ms,runs});
}

const correction=$('#recenter');
let route=4,field='passed';
function showRecovery(){
 const mark=v=>`<span class="${v?"row-ok":"row-fail"}">${v?t("Pass","通过"):t("Fail","失败")}</span>`;
 const trial=repairs[route];
 const times=repairs.filter(r=>r.ms).map(r=>r.runs.filter(v=>v.results[2].passed).length);
 const timingNote=trial.ms?t('On eight new starts, Return passes '+times.join(', ')+' times at 300, 350, 400 and 450 ms respectively.','在八个新初始姿态下，提前横移 300、350、400、450 毫秒后回位，通过次数依次为 '+times.join('、')+'。'):'';
 const metrics={passed:t('At submission','提交结果'),gap:t('Cap–body gap · mm','管盖与管身间距 · 毫米'),offset:t('Gripper offset · mm','夹爪偏移 · 毫米'),height:t('Final height · mm','提交时高度 · 毫米')};
 const number=x=>x.toFixed(2);
 const cells=trial.runs.map(x=>x.results);
 const durations=cells.map(rs=>rs[1].added_ms);
 const lo=Math.min(...durations),hi=Math.max(...durations);
 const duration=lo===hi?lo:lo+'–'+hi;
 const totals=[0,1,2].map(i=>{
   const values=cells.map(rs=>rs[i][field]).sort((a,b)=>a-b);
   return field==='passed'?values.filter(Boolean).length+'/8':number((values[3]+values[4])/2);
 });
 const coords=r=>r.source.map((v,k)=>r.target[k]===v?v:v+' → '+r.target[k]);
 correction.innerHTML=`<div class="c-heading"><div><p class="c-kicker">AutoBio / ${t('Matched corrections','配对纠偏')}</p><h2>${t('Can the gripper recover?','夹爪能否纠正提前横移？')}</h2></div>
 <p>${t('All three scripts start moving sideways too early. They then lift immediately, hold the last command, or return to the horizontal position recorded at grasp. Hold and Return take the same time before lift.','三个脚本都过早开始横移。此后分别立即上提、保持上一条控制指令，或回到抓取时的水平位置。后两组在上提前耗时相同。')}</p></div>
 <div class="pair-controls"><label>${t('Test','实验')} <select id="recover-route">${repairs.map((r,i)=>option(i,r.ms?t('Timing','中断时间')+' · '+r.ms+' ms':t('Route','路线')+' '+(i+1)+' · Δx '+(r.target[0]-r.source[0])+' · y '+r.source[1],route)).join('')}</select></label>
 <label>${t('Measure','指标')} <select id="recover-field">${Object.entries(metrics).map(([k,v])=>option(k,v,field)).join('')}</select></label></div>
 <p class="window-count">${timingNote}</p>
 <table><caption>${trial.ms||300} ms · x ${coords(trial)[0]} mm · y ${coords(trial)[1]} mm · ${t('Hold or return','保持或回位')} ${duration} ms</caption>
 <thead><tr>${[t('Arm start','初始姿态'),t('Lift now','立即上提'),t('Hold','保持'),t('Return','回位')].map(v=>`<th>${v}</th>`).join('')}</tr></thead>
 <tbody>${trial.runs.map(r=>`<tr><th scope="row">${r.seed}</th>${r.results.map(a=>`<td>${field==='passed'?mark(a.passed):number(a[field])}</td>`).join('')}</tr>`).join('')}</tbody>
 <tfoot><tr><th>${field==='passed'?t('Passes','通过'):t('Median','中位数')}</th>${totals.map(n=>`<td>${n}</td>`).join('')}</tr></tfoot></table>
 <p class="pair-note">${t('We measure the gap and horizontal offset from the grasp position just before lift. Routes 1–4 vary the endpoints at 300 ms. Timing trials repeat route 2 with the same eight new starts across all four delays.','上提前测量管盖与管身间距，以及夹爪相对抓取位置的水平偏移。路线 1–4 在 300 毫秒时改变起终点。时间实验使用路线 2，在四种时长下复用同一组新的初始姿态。')}</p>${trial.ms?links('RETURN_WINDOW',windowUrl):links('RECENTER',correctionURL)}`;
 for(const [id,set] of [['recover-route',v=>route=Number(v)],['recover-field',v=>field=v]]){
  $('#'+id).onchange=e=>{set(e.target.value);showRecovery();$('#'+id).focus({preventScroll:true})};
 }
}
window.addEventListener('languagechange',showRecovery);
showRecovery();
if(location.hash==='#recenter')correction.scrollIntoView({behavior:'instant'});
const focusUrl='./research/sem-focus-20261220.json';
const filtersUrl='./research/sem-reference-20261220.json';
const [focusSet,filters]=await Promise.all([focusUrl,filtersUrl].map(url=>fetch(url).then(resp=>resp.json())));
const focusRoot=$('#sem-focus');
let reference=3;
function compareFilters(){
 const choices=[t('Fixed at 2.57 px','固定 2.57 像素'),t('Fixed at 5.71 px','固定 5.71 像素'),t('No added blur','不加模糊'),t('Match each image','与各自图像一致')];
 const mean=values=>values.reduce((s,x)=>s+x,0)/values.length;
 const scores=[0,1].map(i=>mean(filters.map(f=>f.cells[i][reference===3?i:reference].score)));
 const gap=scores[0]-scores[1];
 const note=gap===0?t('Both settings tie.','两档得分相同。'):t((gap>0?'10%':'65%')+' leads by '+Math.abs(gap).toFixed(1)+' points.',(gap>0?'10%':'65%')+' 档高出 '+Math.abs(gap).toFixed(1)+' 分。');
 focusRoot.innerHTML=`<div class="c-heading"><div><p class="c-kicker">SEM / ${t('Focus controls','调焦对照')}</p><h2>${t('What counts as a sharp image?','怎样判断图像是否清晰？')}</h2></div>
 <p>${t('All 16 scans at 10 kV earned 11/11. The 10% slider position gave twice the local contrast of 65%. The simulator gave both the same quality score.','在 10 kV 下，16 次扫描均为 11/11。粗调滑块位于 10% 时，局部对比度约为 65% 档的两倍，模拟器却给出了相同的图像质量分。')}</p></div>
 <table><thead><tr><th>${t('Coarse slider','粗调滑块')}</th><th>${t('Neighbor difference','相邻灰度差')}</th><th>${t('Quality at save','保存时质量分')}</th></tr></thead><tbody>
 ${[27,175].map((n,i)=>{const a=focusSet.runs.filter(r=>r.coarse===n);const c=mean(a.map(r=>r.contrast));
 return `<tr><th scope="row">${i?'65%':'10%'}</th><td><div class="grayline"><b style="width:${80*c}%"></b><span>${c.toFixed(3)}</span></div></td><td>${mean(a.map(r=>r.save.score)).toFixed(1)}</td></tr>`}).join('')}</tbody></table>
 <p class="pair-note">${t('Eight scans per setting. Mean absolute differences between neighboring pixels also respond to noise.','每档八次。相邻像素灰度差的绝对值均值也会受噪声影响。')}</p>
 <h3>${t('Change only the reference filter','只改变参考图的滤镜')}</h3>
 <p>${t('We rescored four new frames with both image filters. Choose the blur applied to the reference. The simulator normally applies the same blur to both images.','我们在四张新画面上分别应用两档图像滤镜并重新评分。可以切换参考图的模糊程度。模拟器默认对图像和参考图使用相同的模糊参数。')}</p>
 <div class="pair-controls"><label>${t('Reference','参考图')} <select id="focus-ref">${choices.map((v,i)=>option(i,v,reference)).join('')}</select></label><strong aria-live="polite">${note}</strong></div>
 <table class="focus-contrast"><thead><tr><th>${t('Image blur','图像模糊')}</th><th>${t('Quality score out of 100','图像质量分（满分 100）')}</th></tr></thead><tbody>
 ${scores.map((v,i)=>`<tr><th scope="row">${i?'5.71':'2.57'} px</th><td><div class="grayline"><b style="width:${v*.80}%"></b><span>${v.toFixed(1)}</span></div></td></tr>`).join('')}</tbody></table>
 <p class="pair-note">${t('The ranking can reverse with the reference. These scores describe the simulation.','切换参考图会改变两档的排名。分数仅反映模拟器的比较方式。')}</p>
 <div class="pair-links"><a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/SEM_FOCUS.md">${t('Method and checks','实验方法与核验')} ↗</a><a href="${focusUrl}" download>${t('16 scans','16 次扫描')} ↓</a><a href="${filtersUrl}" download>${t('Four frames','四张画面')} ↓</a></div>`;
 $('#focus-ref').onchange=e=>{reference=Number(e.target.value);compareFilters();$('#focus-ref').focus({preventScroll:true})};
}
compareFilters();
window.addEventListener('languagechange',compareFilters);
if(location.hash==='#sem-focus')focusRoot.scrollIntoView({behavior:'instant'});
const retryURL='./research/eds-neighbors-20261220.json',gripURL='./research/regrip-20261220.json';
const [neighbors,grips]=await Promise.all([retryURL,gripURL].map(url=>fetch(url).then(res=>res.json())));
let retryWidth=1280,cohort=2201;
function showRetries(){
 const c=neighbors.census.find(r=>r.width===retryWidth);
 const labels=[t('Left','向左'),t('Right','向右'),t('Left first','先左后右'),t('Right first','先右后左'),t('Require agreement','两侧须一致')];
 const names=['left','right','leftFirst','rightFirst','agree'];
 const h=c.results.rightFirst;
 $('#eds-neighbors').innerHTML=`<div class="c-heading"><div><p class="c-kicker">EDS / ${t('Point analysis','点分析')}</p><h2>${t('When a retry returns the wrong table','重试得到的成分表可靠吗？')}</h2></div>
 <p>${t('Start with every valid pixel that loses its table on the 0–1000 grid. Move one grid unit left or right. Try the second side only if the first is blank, or require both sides to return the same table.','选取原本有表格、转到 0–1000 网格后表格消失的所有像素。向左或向右移动一个网格单位。可以只在一侧空白时再试另一侧，也可以要求两侧返回同一张表。')}</p></div>
 <div class="pair-controls"><label>${t('Viewport','窗口尺寸')} <select id="retry-width">${[...neighbors.census].sort((a,b)=>a.width-b.width).map(v=>option(v.width,v.width+' × '+v.height,retryWidth)).join('')}</select></label><strong aria-live="polite">${t(h.wrong+' of '+c.loss+' give a different table when trying right first.','先向右试，'+c.loss+' 个像素中有 '+h.wrong+' 个得到另一张表。')}</strong></div>
 <table><thead><tr>${[t('Rule','规则'),t('Original','原表'),t('Different','错表'),t('No result','无结果')].map(n=>`<th>${n}</th>`).join('')}</tr></thead><tbody>${names.map((key,i)=>{
 const v=c.results[key];
 return `<tr><th scope="row">${labels[i]}</th><td class="row-ok">${v.correct}</td><td class="row-fail">${v.wrong}</td><td>${v.blank}</td></tr>`}).join('')}</tbody></table>
 <p class="pair-note">${t('Each pixel counts once. At 1280 × 900, the original click at (901, 471) gave 20.38 wt% silicon. Both retries gave 24.56 wt%. One pixel higher, both were correct. All 16 scripted simulator submissions passed.','每个像素计一次。在 1280 × 900 窗口中，原点 (901, 471) 的硅质量分数为 20.38%，两侧重试均得到 24.56%。上移一个像素后，两侧重试均正确。模拟器的 16 次脚本提交全部通过。')}</p>${links('EDS_NEIGHBORS',retryURL)}`;
 $('#retry-width').onchange=e=>{retryWidth=+e.target.value;showRetries();$('#retry-width').focus({preventScroll:true})};
}
function showGrips(){
 const trials=grips.matched.filter(r=>r.seed>=cohort&&r.seed<cohort+8);
 $('#regrip').innerHTML=`<div class="c-heading"><div><p class="c-kicker">AutoBio / ${t('After the return','回位后')}</p><h2>${t('Does opening the gripper help?','松开再夹紧能挽救转移吗？')}</h2></div>
 <p>${t('We interrupt a premature transfer and move back to the grasp position. Lift directly, wait 800 ms, or open for 400 ms and close for 400 ms before lifting. Each row compares the same eight starts.','提前横移一段时间后，夹爪回到抓取位置。此时立即上提、等待 800 毫秒再上提，或松开和夹紧各 400 毫秒再上提。每行比较同样的八个初始姿态。')}</p></div>
 <div class="pair-controls"><label>${t('Starts','姿态组')} <select id="grip-cohort">${option(2101,t('Initial','初测')+' · 2101–08',cohort)}${option(2201,t('Replication','复测')+' · 2201–08',cohort)}</select></label></div>
 <table><thead><tr>${[t('Motion','横移时长'),t('Direct','立即上提'),t('Wait','等待'),t('Regrasp','重抓')].map(v=>`<th>${v}</th>`).join('')}</tr></thead><tbody>${[400,450].map(ms=>{
 const rows=trials.filter(r=>r.ms===ms);
 return `<tr><th scope="row">${ms} ms</th>${[0,1,2].map(i=>`<td>${rows.filter(r=>r.passed[i]).length}/8</td>`).join('')}</tr>`}).join('')}</tbody></table>
 <p class="pair-note" aria-live="polite">${t('Regrasp vs wait','重抓相比等待')}${[400,450].map(ms=>{
 const changed=trials.filter(r=>r.ms===ms&&r.passed[1]!==r.passed[2]);
 return ' · '+ms+' ms '+(changed.map(r=>r.seed+(r.passed[2]?t(' gained',' 转为成功'):t(' lost',' 转为失败'))).join(', ')||t('no change','无变化'));
 }).join('')}</p>${links('REGRIP',gripURL)}`;
 $('#grip-cohort').onchange=e=>{cohort=+e.target.value;showGrips();$('#grip-cohort').focus({preventScroll:true})};
}
for(const render of [showRetries,showGrips]){render();window.addEventListener('languagechange',render)}
if(['#regrip','#eds-neighbors'].includes(location.hash))$(location.hash).scrollIntoView({behavior:'instant'});
const offsetUrl='./research/return-offset-20261220.json',historyUrl='./research/eds-retarget-20261220.json';
const [offsetStudy,pointStudy]=await Promise.all([offsetUrl,historyUrl].map(url=>fetch(url).then(r=>r.json())));
let offsetGroup=0,pointMode='restore',pointView=1280;
function positionPanel(){
 const group=offsetStudy.groups[offsetGroup];
 const totals=[0,1,2].map(i=>group.matched.filter(m=>m.passed[i]).length);
 $('#offset-detail').innerHTML=`<p>${t('After moving sideways, aim 3 mm short of the grasp, at the grasp, or 3 mm past it. Motion time is fixed within each row. Cells show actual signed displacement at lift in mm. Positive means short.','提前横移后，夹爪回到距抓取点还差 3 毫米、正好到达或超出 3 毫米的位置。每行的纠偏时间相同。格内是上提前的实际偏移（毫米），正号表示未到位。')}</p>
 <div class="pair-controls"><label>${t('Starts','姿态组')} <select id="offset-group">${offsetStudy.groups.map((g,i)=>option(i,g.start+'–'+(g.start+7)+' · '+g.ms+' ms',offsetGroup)).join('')}</select></label></div>
 <table><thead><tr>${[t('Start','姿态'),t('Short','差 3 mm'),t('Center','原位'),t('Past','过 3 mm')].map(v=>`<th>${v}</th>`).join('')}</tr></thead>
 <tbody>${group.matched.map(r=>`<tr><th scope="row">${r.seed}</th>${[2,1,0].map(i=>`<td class="${r.passed[i]?'row-ok':'row-fail'}">${r.passed[i]?'✓':'×'} ${r.residual[i]>0?'+':''}${r.residual[i].toFixed(2)}</td>`).join('')}</tr>`).join('')}</tbody>
 <tfoot><tr><th>${t('Passes','通过')}</th>${[2,1,0].map(i=>`<td>${totals[i]}/8</td>`).join('')}</tr></tfoot></table>${links('RETURN_OFFSET',offsetUrl)}`;
 $('#offset-group').onchange=e=>{offsetGroup=+e.target.value;positionPanel();$('#offset-group').focus({preventScroll:true})};
}
function historyPanel(){
 const idx={1280:0,1024:1,1440:2}[pointView];
 const group=pointStudy[pointMode].filter(r=>r.block===1&&Math.floor((r.site-1)/4)===idx).sort((a,b)=>a.site-b.site);
 const shift=group[0].shift;
 const note=shift.some(Boolean)?t('The image moved by','图像移动了')+' ('+shift.join(', ')+') px.':t('The image returned to its original position.','图像回到原位。');
 const a=group[0].results[0].name,b=group[1].results[0].name;
 $('#history-detail').innerHTML=`<p>${t('We selected a second point after reopening the micrograph. Switch between keeping the original screen coordinates and first scrolling the image back into place. Numbers identify composition tables.','重新打开显微图，选取第二个位置。可切换直接沿用原屏幕坐标和先滚回原位两种方式。数字代表成分表编号。')}</p>
 <div class="pair-controls"><label>${t('Width','窗口宽度')} <select id="history-view">${[1024,1280,1440].map(w=>option(w,w+' px',pointView)).join('')}</select></label>
 <label>${t('Before click','点击前')} <select id="history-mode">${option('replicate',t('No scroll','不滚动'),pointMode)}${option('restore',t('Recenter image','滚回原位'),pointMode)}</select></label></div>
 <p class="pair-note" aria-live="polite">${note}</p>
 <table><thead><tr>${[t('Previous','上次读数'),t('Fresh session','单独测量'),t('Same session','连续测量')].map(v=>`<th>${v}</th>`).join('')}</tr></thead><tbody>
 ${group.map((r,i)=>{const name=r.results[1].name;const ref=[null,null,b,a][i];return `<tr><td>${r.results[0].name}</td><td>${ref||t('No table','无表格')}</td><td class="${name===ref?'row-ok':'row-fail'}">${name} ${name===ref?'✓':'≠'}</td></tr>`}).join('')}</tbody></table>
 <p class="pair-note">${t('The first two rows request the same unmapped pixel. After recentering, each shows the preceding table. Both orders gave the same pattern. Every submission passed.','前两行的第二次点击指向同一无映射像素。滚回原位后，两行各自沿用上一次的表格。逆序复测结果一致，所有提交均通过。')}</p>${links('EDS_RETARGET',historyUrl)}`;
 $('#history-view').onchange=e=>{pointView=+e.target.value;historyPanel();$('#history-view').focus({preventScroll:true})};
 $('#history-mode').onchange=e=>{pointMode=e.target.value;historyPanel();$('#history-mode').focus({preventScroll:true})};
}
function drawControls(){
 $('#return-offset summary').textContent=t('How much can a 3 mm correction change?','回位差 3 毫米会影响多少次转移？');
 $('#eds-history summary').textContent=t('Why does the same pixel give two readings?','同一像素为何会给出两种读数？');
 positionPanel();historyPanel();
}
drawControls();
window.addEventListener('languagechange',drawControls);
if(['#return-offset','#eds-history'].includes(location.hash)){
 const active=$(location.hash);active.open=true;active.scrollIntoView({behavior:'instant'});
}

const rowURL='./research/row-test-20261220.json', identityURL='./research/eds-identity-20261220.json';
const [rowData,identityData]=await Promise.all([rowURL,identityURL].map(url=>fetch(url).then(r=>r.json())));
let rowScene=241,rowTask='transfer',rowRule='grid',identityBlock=1,identityWidth=1280;
function bindChoice(id,update,draw){
  $('#'+id).onchange=e=>{update(e.target.value);draw();$('#'+id).focus({preventScroll:true})};
}
function rowPlot(){
  $('#row-test summary').textContent=t('All 24 replies chose B. Where did the points land?','24 次都选了 B，点击位置也对吗？');
  const byModel=[['GLM','glm-'],['Qwen4','qwen'],['DeepSeek','deepseek']];
  const project=r=>rowRule==='selected'&&r.model.startsWith('glm-')?r.answer.y:Math.round(r.answer.y*639/1000);
  function hit(r){
    const y=project(r),top=40+(r.row-1)*66;
    const x=rowRule==='selected'&&r.model.startsWith('glm-')?r.answer.x:Math.round(r.answer.x*1023/1000);
    return x>=711&&x<=1007&&y>=top&&y<=top+57;
  }
  const n=rowData.rows.filter(hit).length;
  $('#row-test-detail').innerHTML=`<p>${t('Each model points to the same operation twice. We swap buttons B and H between rows 2 and 8 while holding the camera still. Both target bands are shaded. Each point is a separate request.','每个模型在同一画面上两次定位同一操作。我们交换第 2 行和第 8 行的 B、H 按钮。底色标出两个目标区域，每个点来自一次独立请求。')}</p>
   <div class="pair-controls"><label>${t('Operation','操作')} <select id="row-task">${option('transfer',t('Release','放下试管'),rowTask)}${option('unscrew',t('Unscrew','旋开管盖'),rowTask)}</select></label>
   <label>${t('Scene','场景')} <select id="row-scene">${[241,242].map(s=>option(s,s,rowScene)).join('')}</select></label>
   <label>${t('Units','坐标单位')} <select id="row-rule">${option('grid',t('Grid for all','统一网格'),rowRule)}${option('selected',t('Pixels for GLM','GLM 用像素'),rowRule)}</select></label></div>
   <table><thead><tr><th>${t('Model','模型')}</th><th><div class="yaxis"><span>0</span><span>${t('Screen y','屏幕纵坐标')}</span><span>639</span></div></th><th>${t('Hits','命中')}</th></tr></thead><tbody>
   ${byModel.map(([label,prefix])=>{
     const group=rowData.rows.filter(r=>r.scene===rowScene&&r.model.startsWith(prefix)&&r.task===rowTask).sort((a,b)=>a.row-b.row);
     const desc=group.map(r=>t('Row ','第 ')+r.row+t(', y = ',' 行，y = ')+project(r)+(hit(r)?' ✓':' ×')).join(' · ');
     return `<tr><th scope="row">${label}</th><td><span class="track" role="img" aria-label="${desc}" title="${desc}">${group.map(r=>`<i class="r${r.row} ${hit(r)?'':'missed'}" style="left:${project(r)*100/639}%"></i>`).join('')}</span></td><td>${group.filter(hit).length}/2</td></tr>`;
   }).join('')}</tbody></table>
   <p class="pair-note" aria-live="polite"><b>${n}/24 ${t('hits across both tasks and scenes.','次命中，汇总两种操作和两个场景。')}</b> ${t('Circles hit. Diamonds miss. Each model targets row 2 on the upper track and row 8 below. Only GLM changes units under a rule learned on an earlier menu.','圆点表示命中，菱形表示未命中。每个模型的上点对应第 2 行，下点对应第 8 行。用旧菜单选择坐标单位时，只有 GLM 改用像素。')}</p>${links('ROW_TEST',rowURL)}
  <p id="row-choice" class="pair-note">${t('On earlier scenes 211 and 212, choosing a row for each operation using the other scene gave 41/48 hits versus 37/48 at the original positions. Release gained five, Lift lost one. One shared decision gave 35/48. The comparison reuses 96 archived replies.','在早期场景 211 和 212 中，用另一场景为各操作选位置，命中从 37/48 变为 41/48。释放多命中 5 次，抬升少命中 1 次。各操作共用同一选择时命中 35/48。这里复用了 96 条回复。')}</p>
  ${links('BUTTON_CHOICE','./research/button-swap-20261220.json')}`;
  bindChoice('row-task',v=>rowTask=v,rowPlot);
  bindChoice('row-scene',v=>rowScene=+v,rowPlot);
  bindChoice('row-rule',v=>rowRule=v,rowPlot);
}
function identityTable(){
  $('#eds-identity summary').textContent=t('Can the screen tell a repeat from a stale reading?','同一张谱图，能区分重复测量与旧读数吗？');
  const idx=[1280,1024,1440].indexOf(identityWidth);
  const group=identityData.filter(r=>r.block===identityBlock&&Math.floor((r.site-1)/4)===idx).sort((a,b)=>a.site-b.site);
  const names=[t('Same point','同一点'),t('Neighbor','相邻点'),t('Unmapped','无映射'),t('Other phase','不同物相')];
  $('#eds-identity-detail').innerHTML=`<p>${t('Start at a point that yields table 6. Reopen the image, restore its position and choose a second point. Compare its entire screen with the exact repeat. All 24 submissions scored 4/4.','第一次选点得到 6 号表。重新打开显微图并恢复原位置，再选第二点。以重复点击原点的整屏画面为基准，比较不同像素的个数。24 次提交全部获得 4/4 分。')}</p>
   <div class="pair-controls"><label>${t('Width','宽度')} <select id="id-width">${[1024,1280,1440].map(w=>option(w,w+' px',identityWidth)).join('')}</select></label>
   <label>${t('Order','顺序')} <select id="id-block">${option(1,t('Forward','正序'),identityBlock)}${option(2,t('Reverse','逆序'),identityBlock)}</select></label></div>
   <table><thead><tr>${[t('Second point','第二点'),t('On its own','单独选点'),t('After table 6','连续选点'),t('Pixels changed','差异像素')].map(h=>`<th>${h}</th>`).join('')}</tr></thead>
   <tbody>${group.map((r,i)=>`<tr><th scope="row">${names[i]}</th><td>${i===2?t('None','无表格'):r.results[1].name}</td><td class="${i===2?'row-fail':'row-ok'}">${r.results[1].name}</td><td>${r.pixels_changed}</td></tr>`).join('')}</tbody></table>
   <p class="pair-note">${t('In five of six comparisons the valid neighbor and the unmapped point produced identical screens. Their spectra, labels and tables matched in all six. A separate first click at the unmapped point produced no table.','六组中有五组的相邻点和无映射点整屏完全相同。六组的谱线、元素标注和表格均一致。单独点击无映射点时没有表格。')}</p>${links('EDS_IDENTITY',identityURL)}`;
  bindChoice('id-width',v=>identityWidth=+v,identityTable);
  bindChoice('id-block',v=>identityBlock=+v,identityTable);
}
function paintTests(){rowPlot();identityTable()}
paintTests();
window.addEventListener('languagechange',paintTests);
if(['#row-test','#eds-identity'].includes(location.hash)){
  const active=$(location.hash);active.open=true;active.scrollIntoView({behavior:'instant'});
}

const onlineURL='./research/prospective-20261220.json';
const visibleURL='./research/visible-feedback-20261220.json',refURL='./research/eds-reference-20261220.json';
const [visibleStudy,refStudy,{stats:online}]=await Promise.all([visibleURL,refURL,onlineURL].map(url=>fetch(url).then(r=>r.json())));
let liftRule='screen_change',refWidth=1280,refOrder=1;
function liftStudy(){
  $('#gap-feedback summary').textContent=t('Can a camera tell the robot when to correct its grip?','机械臂能从画面判断何时需要补动作吗？');
  const rules=[
    ['never',t('Lift immediately','直接抬升')],['always',t('Always intervene','每次干预')],
    ['screen_change',t('Robot screen','机械臂画面')],['slot_change',t('Extra slot camera','额外孔位相机')],
    ['state',t('4 mm simulator gap','仿真间距达 4 毫米')],['failure_known',t('Know failures in advance','预知失败（上限）')]
  ];
  const picked=visibleStudy.decisions.filter(r=>r.flags[liftRule]);
  const n=fn=>picked.filter(({passed:[a,b,c]})=>fn(a,b,c)).length;
  const gained=n((a,b)=>!a&&b), lost=n((a,b)=>a&&!b),caught=n(a=>!a);
  const extra=(picked.reduce((s,r)=>s+r.delay,0)/1000).toFixed(3);
  const move=30+gained-lost,wait=30+caught-n((a,b,c)=>!c);
  $('#gap-panel').innerHTML=`<p>${t('The hand moves sideways too early, then returns to its grasp. At each of 24 starts and two delays we tested lifting immediately, moving 3 mm farther and waiting for the same time. The chosen rule intervenes only on flagged trials.','手臂提前横移再回到抓取点。24 个起点各测两种延迟，每组都试过直接抬升、再移动 3 毫米和等时等待。选择一条规则，只在触发时干预。')}</p>
  <div class="pair-controls"><label>${t('Rule','规则')} <select id="lift-rule">${rules.map(([v,label])=>option(v,label,liftRule)).join('')}</select></label></div>
  <table><thead><tr>${[t('Action','动作'),t('Pass','成功'),t('Gained','救回'),t('Lost','损失'),t('Extra time','总增时')].map(h=>`<th>${h}</th>`).join('')}</tr></thead>
  <tbody>${[[t('Immediate','直接抬升'),30,0,0,'0'],[t('Move','补动作'),move,gained,lost,extra],[t('Wait','等待'),wait,n((a,b,c)=>!a&&c),n((a,b,c)=>a&&!c),extra]].map(([label,s,g,l,d])=>`<tr><th scope="row">${label}</th><td class="${s>30?'row-ok':s<30?'row-fail':''}">${s}/48</td><td>${g}</td><td>${l}</td><td>${d} s</td></tr>`).join('')}</tbody></table>
  <p class="pair-note"><b>${picked.length}/48 ${t('flagged','触发干预')} · ${caught}/18 ${t('failures detected','检出失败')}</b>. ${t('Both cameras compare RGB changes against 32 earlier trials. These rules reuse recorded outcomes. Only the robot screen is available to agents. Thirteen cases failed under all three actions.','两种相机都将画面变化与早期 32 次试验比较。这里按规则重新统计已有结果。代理只能看到机械臂画面。13 组在三种动作下都失败了。')}</p><p class="pair-note" id="online-check"><b>${t('New starts · online decision','新起点 · 抬升前决策')}</b><br>
  ${t('The camera picked the next action before lifting. On 16 new starts at two delays it triggered','相机在抬升前决定是否补动作。16 个新起点各测两种延迟，触发')} ${online.triggers} ${t('moves.','次。')}
  ${t('Screen','看图决策')} ${online.online}/32 · ${t('Lift','直接抬升')} ${online.direct}/32 · ${t('Always move','每次都补动作')} ${online.move}/32.
  <a href="${onlineURL}" download>${t('96 runs','96 次运行记录')} ↓</a></p>${links('GAP_FEEDBACK',visibleURL)}`;
  bindChoice('lift-rule',v=>liftRule=v,liftStudy);
}
function referencesStudy(){
  $('#eds-reference summary').textContent=t('When is a repeated EDS reading stale?','重复出现的 EDS 读数，何时是旧结果？');
  const group=refStudy.filter(r=>r.width===refWidth&&r.block===refOrder).sort((a,b)=>a.site-b.site);
  const labels=[t('Repeat A','重复 A'),t('Neighbor','相邻点'),t('Unmapped','无映射'),t('Other phase','不同物相')];
  $('#ref-panel').innerHTML=`<p>${t('Start two sessions with different reference readings A and B. Then select the same target in both. Count the pixels that changed in the element and weight columns. Stale output keeps each distinct reference intact.','在两个会话中分别取得不同的参考读数 A 和 B，随后点击相同目标。下表统计元素和质量分数两列的变化像素数。若两个会话各自保留了不同的原值，就能识别出旧读数。')}</p>
  <div class="pair-controls"><label>${t('Width','宽度')} <select id="ref-width">${[1024,1280,1440].map(w=>option(w,w+' px',refWidth)).join('')}</select></label>
  <label>${t('Order','顺序')} <select id="ref-block">${option(1,t('Forward','正序'),refOrder)}${option(2,t('Reverse','逆序'),refOrder)}</select></label></div>
  <table><thead><tr>${[t('Target','目标'),'Δ A','Δ B',t('Final gap','末次差异'),t('Reading','读数')].map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${group.map(({pixels:[a,b,ab,xy]},i)=>{
    const stale=ab>0&&a===0&&b===0&&xy>0;
    return `<tr><th scope="row">${labels[i]}</th><td>${a}</td><td>${b}</td><td>${xy}</td><td class="${stale?'row-fail':'row-ok'}">${stale?t('Stale','旧值'):xy===0?t('Valid','有效'):t('Unclear','未确定')}</td></tr>`
  }).join('')}</tbody></table>
  <p class="pair-note">${t('Across 24 pairs this check caught 6/6 stale readings with 0/18 false alarms. Rejecting every unchanged A reading would discard 12 valid results. All 48 submissions earned full credit.','24 对中检出 6/6 个旧读数，误报 0/18。若只看 A 是否改变，会误删 12 个有效结果。48 次提交均获满分。')}</p>${links('EDS_REFERENCE',refURL)}
  <p id="eds-specificity" class="pair-note"><b>${t('Fresh but wrong','更新了读数，也可能测错材料')}</b><br>${t('In 16 additional pairs, four stale readings were detected. Of the 12 fresh pairs, eight matched the intended material and four returned the neighboring phase. All 32 submissions passed. These two examples were chosen at material boundaries.','在另外 16 对复测中，4 对旧读数均被检出。12 对新读数中，8 对来自目标材料，4 对来自相邻物相。32 次提交全部得满分。两个样例均选自材料边界。')}</p>
  ${links('EDS_SPECIFICITY','./research/eds-specificity-20261220.json')}`;
  bindChoice('ref-width',v=>refWidth=+v,referencesStudy);
  bindChoice('ref-block',v=>refOrder=+v,referencesStudy);
}
function paintChecks(){liftStudy();referencesStudy()}
paintChecks();
window.addEventListener('languagechange',paintChecks);
if(['#gap-feedback','#eds-reference'].includes(location.hash)){
  const active=$(location.hash);active.open=true;active.scrollIntoView({behavior:'instant'});
}

const landingURL='./research/before-descent-20261220.json';
let landingSlot=0,landingTime='passed';
const landingData=await fetch(landingURL).then(r=>r.json());
function landingPanel(){
  $('#descent-check summary').textContent=t('Does aligning the tube before lowering help?','下降前对准孔位，能多放好几支试管？');
  const rows=landingData.cases[landingSlot];
  const score=(items,i)=>items.filter(r=>r[landingTime][i]).length;
  const gain=rows.filter(r=>r[landingTime][1]&&!r[landingTime][0]).length;
  const loss=rows.filter(r=>!r[landingTime][1]&&r[landingTime][0]).length;
  const changes=rows.filter(r=>r.passed.some((v,j)=>v!==r.held[j])).length;
  $('#descent-panel').innerHTML=`<p>${t('The destination moves 36 mm to the right. Both routes use the same 16 arm starts at two delays. Above the rack we use simulator coordinates to correct horizontal offsets over 6 mm, up to a 30 mm move. A matched pause lasts as long as the correction.','左右目标孔相隔 36 毫米。两条路线共用 16 个起点，各测两种延迟。到达管架上方时，用仿真器坐标纠正超过 6 毫米的水平偏差，最多移动 30 毫米。等待组停留同样长的时间。')}</p>
  <div class="pair-controls"><label>${t('Slot','孔位')} <select id="landing-slot">${option(0,t('Left','左孔'),landingSlot)}${option(1,t('Right','右孔'),landingSlot)}</select></label><label>${t('Check','检查时间')} <select id="landing-time">${option('passed',t('Submission','提交时'),landingTime)}${option('held',t('One second later','一秒后'),landingTime)}</select></label></div>
  <table><thead><tr>${[t('Delay','延迟'),t('Flags','触发'),t('Down','直降'),t('Wait','等待'),t('Align','对准')].map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${[400,450,0].map(ms=>{
    const items=ms?rows.filter(r=>r.ms===ms):rows;
    return `<tr><th scope="row">${ms?ms+' ms':t('Total','合计')}</th><td>${items.filter(r=>r.flag).length}</td>${[0,2,1].map(j=>`<td class="${j===1?'row-ok':''}">${score(items,j)}/${items.length}</td>`).join('')}</tr>`
  }).join('')}</tbody></table>
  <p class="pair-note"><b>${t('Gained','救回')} ${gain} · ${t('Lost','损失')} ${loss}</b> ${t('versus direct descent. Cases with an outcome change after one second','，相对直接下降。一秒后有结果变化的条件数为')} ${changes}/32${t('. The original screen agents could not see the simulator coordinates.','。原始屏幕代理无法看到仿真器坐标。')}</p>${links('BEFORE_DESCENT',landingURL)}`;
  bindChoice('landing-slot',v=>landingSlot=+v,landingPanel);
  bindChoice('landing-time',v=>landingTime=v,landingPanel);
}
landingPanel();
window.addEventListener('languagechange',landingPanel);
if(location.hash==='#descent-check'){
  const el=$(location.hash);el.open=true;el.scrollIntoView({behavior:'instant'});
}
