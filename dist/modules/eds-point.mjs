import {getLanguage} from './i18n.mjs';
const point=document.querySelector('#eds-point'), descent=document.querySelector('#descent-wait');
const t=(en,zh)=>getLanguage()==='zh'?zh:en;
const source=name=>'./research/'+name+'-20261220.json';
const load=async name=>(await fetch(source(name))).json();
const [probes,paths]=await Promise.all([load('eds-point'),load('descent-wait')]);
const links=(slug,doc)=>`<a href="https://github.com/SII-ESILab/SkydivetoLab/blob/main/docs/${doc}.md">${t('Protocol','实验方法')} ↗</a> · <a href="${source(slug)}" download>${t('Run data','逐次数据')} ↓</a>`;
const endings=await load('eds-ending');
const retries=await load('eds-retry');
let retryCell=26,retryArm='R';
function retryPanel(){
 const ids=['0','R','S','T'];
 const options=[t('No retry','不重试'),t('Retry in place','原位重试'),t('Scroll · keep point','滚动后沿用原坐标'),t('Scroll · move point','滚动后同步移动点击位置')];
 point.insertAdjacentHTML('beforeend',`<details id="eds-retry" class="result-more">
  <summary>${t('EDS Point · When does a second press open the table?','EDS 点分析 · 什么时候重试能打开成分表？')}</summary>
  <div class="bias-panel"><div>
   <label for="er-model">${t('Original screen','原始画面')}</label>
   <select id="er-model"><option value="26">Qwen4-Max</option><option value="32">GLM-5.4</option></select>
   <label for="er-mode">${t('After closing the dialog','关闭弹窗后')}</label>
   <select id="er-mode">${ids.map((a,i)=>'<option value="'+a+'">'+options[i]+'</option>').join('')}</select>
   <p id="er-event"></p>${links('eds-retry','EDS_RETRY')}
  </div><div>
   <div id="er-result" role="status"></div>
   <div id="er-plot"></div>
   <small>${t('Button and pointer positions use screen pixels. Both original runs scored 3/4. Only the scripted replays include a retry.','图中按钮和点击位置以屏幕像素为单位。原始两次成绩均为 3/4，重试只出现在脚本回放中。')}</small>
  </div></div></details>`);
 const get=id=>point.querySelector('#er-'+id);
 const box=point.querySelector('#eds-retry');
 function redraw(){
  const chosen=retries.filter(r=>r.cell===retryCell&&r.arm===retryArm);
  const r=chosen[0], hits=chosen.filter(d=>d.obs.size&&d.passed.length===4).length;
  const original=retryCell===26?t('The first press landed on the disabled button.','第一次按下时按钮尚未启用。'):t('The dialog intercepted the first press. The replay frame starts five pixels higher.','第一次按下被弹窗遮罩拦截。回放时仪器画面上移了 5 像素。');
  const outcome=!r.press?t('Submit immediately.','直接提交。'):r.obs.size?t('The table image loaded.','成分表已加载。'):retryCell===26?t('The press landed in a gap.','点击落在按钮之间。'):t('The press landed on disabled Elements.','点击落在尚未启用的 Elements 上。');
  get('event').textContent=original+' '+outcome;
  get('result').innerHTML=t('Table opened','打开成分表')+' <b>'+hits+'/'+chosen.length+'</b> · '+t('Score','得分')+' <b>'+r.passed.length+'/4</b>';
  const y0=Math.min(...r.rects.map(q=>q.y))-(r.step?47:91);
  const y=v=>v-y0;
  const panel=(i,xy,legend)=>{
   const b=r.rects[i],x=26+i*178,c=i&&hits?'#00756f':'#ae431b';
   const circle=xy?`<circle cx="${x+xy[0]-b.x}" cy="${y(xy[1])}" r="4.4" fill="${c}" stroke="white" stroke-width="1.5"/>`:'';
   return `<text x="${x+48}" y="19">${legend}</text>
   <rect x="${x-8}" y="29" width="112" height="150" fill="#eff4f7" rx="5"/>
   <rect x="${x}" y="${y(b.y)}" width="${b.width}" height="${b.height}" fill="#c6e5e4" stroke="#237977" rx="5"/>
   <text x="${x+48}" y="${y(b.y)+(y(b.y)>84?-9:43)}" font-size="11">SEMI-QUANT</text>
   ${circle}<text x="${x+48}" y="200" fill="${c}">${xy?'('+xy.join(', ')+')':t('No press','未点击')}</text>`;
  };
  const shift=r.step===0?'0 px':(r.step>0?'↑':'↓')+'88 px';
  get('plot').innerHTML=`<svg role="img" aria-label="${t('Button displacement','按钮位移')} ${shift}" viewBox="0 0 326 211" style="display:block;width:100%;max-width:410px;margin:auto;text-anchor:middle;fill:#193e59;font-size:13px">
    ${panel(0,r.xy,t('First press','首次按下'))}${panel(1,r.press,t('After close','关闭后'))}
    <text x="163" y="100">${shift}</text><path d="M144 112h36m-6 -5l6 5 -6 5" stroke="#40647d" fill="none"/></svg>`;
 }
 get('model').value=retryCell;get('mode').value=retryArm;
 get('model').onchange=e=>{retryCell=+e.target.value;redraw()};
 get('mode').onchange=e=>{retryArm=e.target.value;redraw()};
 redraw();
 if(location.hash==='#eds-retry'){box.open=true;box.scrollIntoView({behavior:'instant'})}
}

let pair='PG';
function terminal(){
 const unit=u=>u==='P'?t('Pixels','像素'):t('Grid','网格');
 point.insertAdjacentHTML('beforeend',`<details class="result-more" id="area-ending"><summary>${t('EDS Area · Why did GLM finish without a composite?','EDS 区域分析 · GLM 为什么没能生成合成图？')}</summary>
 <div class="bias-panel"><div><label for="ea-pair">${t('Decode turns 37 and 38','第 37、38 步的坐标解读')}</label>
 <select id="ea-pair">${['GG','GP','PP','PG'].map(k=>'<option value="'+k+'">'+unit(k[0])+' → '+unit(k[1])+'</option>').join('')}</select>
 ${links('eds-ending','EDS_ENDING')}</div>
 <div><div id="ea-score" role="status"></div><p>${t('In the original run, both grid clicks hit the dialog overlay. We replayed the last two points on matched screens, then tested one extra Composite click. Only Pixels → Grid closed the dialog and selected Elements. Both blocks agreed.','原记录按网格解读，两次都点到弹窗遮罩。我们在相同画面上重放最后两个坐标，再测试多点一次合成图。只有先按像素再按网格解读，才能依次关闭弹窗并选中元素。两轮结果相同。')}</p></div></div></details>`);
 const selector=point.querySelector('#ea-pair');
 selector.value=pair;
 function update(){
  const score=extra=>endings.find(r=>r.code===pair+extra).passed.length;
  point.querySelector('#ea-score').innerHTML=t('Submit','直接提交')+' <b>'+score(0)+'/4</b> · '+t('Add Composite','追加合成图点击')+' <b>'+score(1)+'/4</b>';
 }
 selector.onchange=()=>{pair=selector.value;update()};
 update();
}
const {views}=await load('eds-viewport');
let width='1280';
function coverage(){
 point.insertAdjacentHTML('beforeend',`<div class="bias-panel" id="phase-coverage">
 <div><label for="phase-size">${t('How much of the image lacks a table?','哪些位置无法加载成分表？')}</label>
 <select id="phase-size">${Object.values(views).map(v=>`<option value="${v.vp.width}">${v.vp.width} × ${v.vp.height}</option>`).join('')}</select>
 ${links('eds-viewport','EDS_POINT')}</div>
 <div><div id="phase-numbers" role="status"></div>
 <p>${t('We count integer positions four pixels inside the image. For mapped positions with four neighbors inside this area, we check whether one step can change or remove the table. These are image properties, independent of where agents click.','统计距图像边缘至少 4 像素的整数位置。对有映射且上下左右均在范围内的点，检查移动 1 像素能否更换或丢失成分表。比例描述图像分布，不能推断模型出错率。')}</p></div></div>`);
 const select=point.querySelector('#phase-size');
 select.value=width;
 function display(){
   const s=views[width].summary;
   const count=(a,b)=>`<b>${(100*a/b).toFixed(2)}%</b> (${a.toLocaleString('en-US')}/${b.toLocaleString('en-US')})`;
   point.querySelector('#phase-numbers').innerHTML=`${t('Unmapped','无映射')} ${count(s.missing,s.total)}<br>${t('Sensitive to one pixel','受单像素偏移影响')} ${count(s.either,s.valid)}`;
 }
 select.onchange=()=>{width=select.value;display()};
 display();
}
let site=1,path='1507-58';
const precision=await load('eds-grid');
let gridWidth=1280, gridKind='change', gridOpen=location.hash==='#eds-grid';
function gridPanel(){
 point.insertAdjacentHTML('beforeend',`<details id="eds-grid" class="result-more" ${gridOpen?'open':''}>
 <summary>${t('EDS Point · Can rounding by one pixel change a reading?','EDS 点分析 · 坐标取整偏移一个像素，读数会变吗？')}</summary>
 <div class="gd-body">
 <div class="gd-fields"><label>${t('Viewport','窗口尺寸')}<select id="gd-width">${[1280,1024,1440].map(w=>`<option value="${w}">${w} × ${views[w].vp.height}</option>`).join('')}</select></label>
 <label>${t('Example','样例')}<select id="gd-kind"><option value="change">${t('Different table','换表')}</option><option value="loss">${t('Missing table','缺表')}</option><option value="same">${t('Same table','同表')}</option></select></label></div>
 <div id="gd-result" role="status"></div>
 <p>${t('All 818 recorded instrument clicks used integers. These tests start from exact targets. The rates describe image positions, not agent errors. Robot buttons kept every pixel under the same rounding rule.','仪器记录中的 818 次点击都用了整数坐标。这里从精确目标出发，比例描述图像位置，不能据此推算模型出错率。同样取整后，机械臂按钮内外的像素归属均未改变。')}</p>
 ${links('eds-grid','EDS_GRID')}</div></details>`);
 const panel=point.querySelector('#eds-grid'),size=panel.querySelector('#gd-width'),kind=panel.querySelector('#gd-kind');
 panel.ontoggle=()=>{gridOpen=panel.open};
 size.value=gridWidth;kind.value=gridKind;
 function show(){
  gridWidth=Number(size.value);gridKind=kind.value;
  const row=scale=>precision.counts.find(r=>r.width===gridWidth&&r.scale===scale);
  const r=row(1000), n=r.change+r.loss, fmt=v=>v.toLocaleString('en-US');
  const i=precision.points.findIndex(p=>p.width===gridWidth&&p.kind===gridKind);
  const pair=precision.points.slice(i,i+2);
  const code=[pair[0].x/(gridWidth-1),pair[0].y/(r.height-1)].map(v=>Math.round(v*1000)).join(', ');
  const freq=v=>(100*v).toFixed(2)+'%';
  panel.querySelector('#gd-result').innerHTML=`
   <p>${gridWidth===1280?t('Original viewport','原评测尺寸'):t('Additional display test','补充显示测试')} · ${t('Coordinates from 0 to 1000','坐标范围 0 至 1000')} · ${t('Integer reply','整数编码')} (${code})</p>
   <div class="gd-pair">${pair.map((p,j)=>{
    const e=precision.controls.find(c=>c.site===i+j+1&&c.block===1);
    return `<div><b>${j?t('Decoded pixel','还原像素'):t('Target pixel','目标像素')}</b><strong>(${p.x}, ${p.y})</strong>
    <span>${e.size?t('Table ','成分表 ')+e.name:t('No table','缺表')} · ${e.passed.length}/4</span>${gridWidth===1280 && e.size?`<br>${({13:'Si 20.38%',6:'Si 24.37%',7:'Ti 31.23%'})[e.name]} · ${t('by weight','质量分数')}`:''}</div>`
   }).join('')}</div>
   <p>${t('Reversing the order produced the same two outcomes.','反向顺序复测，结果相同。')}</p>
   <p><b>${freq(n/r.mappedInside)}</b> · ${t(`Of ${fmt(r.mappedInside)} targets with a table, ${fmt(r.change)} switch to another and ${fmt(r.loss)} lose it.`,`在原本有表的 ${fmt(r.mappedInside)} 个目标中，${fmt(r.change)} 个换表，${fmt(r.loss)} 个丢表。`)}</p>
   <div class="gd-bars">${[500,1000,2000,10000].map(s=>{
    const v=row(s),rate=(v.change+v.loss)/v.mappedInside;
    return `<div><span>${s===10000?t('1 decimal','一位小数'):'0 – '+s}</span><i><em style="width:${rate*100/0.014}%"></em></i><b>${freq(rate)}</b></div>`
   }).join('')}</div>
   <small>${t('Changed or missing tables among mapped targets staying inside the crop. Last row keeps one decimal on the 0–1000 scale.','分母为还原后仍在裁剪区内、原本有表的目标数。末行使用 0 至 1000 坐标并保留一位小数。')}</small>`;
 }
 size.onchange=kind.onchange=show; show();
}

function spectrum(){
  const triple=probes.filter(r=>r.site===site&&r.block===1).sort((a,b)=>a.dx-b.dx);
  const names=[t('Left','左邻'),t('Center','中心'),t('Right','右邻')];
  point.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('EDS Point · 36 scripted submissions','EDS 点分析 · 36 次脚本提交')}</p><h2>${t('Full credit without a table','没有成分表也能拿满分')}</h2></div>
    <p>${t('At six selected phase boundaries we moved the pointer by one pixel. All 36 submissions earned 4/4. The table loaded for all 24 neighboring clicks and none of the 12 center clicks.','在预选的 6 个物相边界上，我们将选点左右移动 1 像素。36 次提交均获得 4/4 分。24 次相邻选点全部加载了成分表，12 次中心选点均未加载。')}</p></div>
    <div class="ep-grid"><div>
    <h3>${t('Select a boundary','选择边界位置')}</h3>
    <div class="ep-sites">${[1,2,3,4,5,6].map(i=>`<button type="button" data-site="${i}" aria-pressed="${site===i}">${i}</button>`).join('')}</div>
    <p>${t('The simulator looks up a spectrum using the phase map color. At the selected center, the color has no entry. The program still registers a click on Semi-Quant.','模拟器用物相图的颜色查找对应的谱线。所选中心的颜色没有匹配项，评分器仍会记录点击半定量分析按钮的操作。')}</p>
    <p>${t('Repeating in reverse order gave identical results. We selected these boundaries to test the lookup. Their failure rate does not estimate how often agents miss a table.','反向重复一轮后结果一致。边界是为检验颜色查找机制而选取的，这里的失败比例不能用来估计模型漏掉成分表的概率。')}</p>
    ${links('eds-point','EDS_POINT')}</div>
    <div class="ep-matrix" aria-live="polite">
    <table><caption>${t('Boundary','边界')} ${site} · y = ${triple[1].press[1]} px</caption>
    <thead><tr><th>${t('Position','位置')}</th>${names.map(n=>`<th>${n}</th>`).join('')}</tr></thead><tbody>
    ${[[t('Click x (px)','横坐标 (px)'),r=>r.press[0]],
        [t('Phase RGB','物相 RGB'),r=>`<span class="ep-ink" style="background:#${r.color}"></span><code>${r.color}</code>`],
        [t('Curve','谱线'),r=>r.curve?t('Present','有'):t('Missing','缺失')],
        [t('Table','成分表'),r=>r.size?'#'+r.name:t('Missing','缺失')],
        [t('Score','得分'),r=>r.passed.length+'/4']].map(([name,fn],i)=>`<tr><th scope="row">${name}</th>${triple.map(r=>`<td class="${i===2||i===3?r.size?'ep-pass':'ep-fail':''}">${fn(r)}</td>`).join('')}</tr>`).join('')}
    </tbody></table>
    <p class="ep-note">${site===1?t('The two tables report 24.37% and 20.38% silicon by weight. The center gives no reading.','左右两张表的硅质量分数分别为 24.37% 和 20.38%。中心没有测量结果。'):t('Numbers identify table images. All three presses landed on the same micrograph.','编号对应成分表图片。三次按下鼠标时都命中了同一张显微图。')}</p>
    </div></div>`;
  coverage();
  gridPanel();
  retryPanel();
  terminal();
  point.querySelectorAll('button').forEach(b=>b.onclick=()=>{
    site=Number(b.dataset.site);spectrum();point.querySelector('[aria-pressed=true]').focus({preventScroll:true});
  });
}
function timing(){
  const set=paths.filter(r=>r.seed+'-'+r.mode===path).sort((a,b)=>(a.pre+a.post)-(b.pre+b.post)||a.post-b.post);
  const all=[...new Set(paths.map(r=>r.seed+'-'+r.mode))].sort();
  descent.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('Tube placement · 50 timing tests','试管放置 · 50 次时序对照')}</p><h2>${t('When should the arm pause?','机械臂何时停顿？')}</h2></div><p>${t('We added the same delay before or after horizontal travel. Only one of ten paths changed outcome. In scene 1507 at 58 mm, pausing after travel for 200 ms worked. Waiting 500 ms failed.','我们在平移前或平移后加入等长的停顿。10 条路径中只有 1 条改变了结果。场景 1507 抬高 58 毫米时，平移后等 200 毫秒能通过，等 500 毫秒却失败了。')}</p></div>
    <div class="ep-grid"><div>
    <label for="dw-path">${t('Scene and lift','场景与抬升高度')}</label>
    <select id="dw-path">${all.map(k=>`<option value="${k}" ${k===path?'selected':''}>${k.replace('-',' · ')} mm</option>`).join('')}</select>
    <p>${t('XY measures horizontal error just before lowering. Contact gives the first time the tube body touched the destination rack during descent. The last column shows the final height and the native result.','XY 为下降前的水平误差。接触时间从下降开始算起，记录管身首次碰到目标支架的时刻。末列为最终高度和模拟器判定结果。')}</p>
    ${links('descent-wait','DESCENT_WAIT')}</div>
    <div aria-live="polite"><table><caption>${path.replace('-',' · ')} mm</caption>
    <thead><tr><th>${t('Hold (ms)','停顿 (ms)')}</th><th>XY (mm)</th><th>${t('Contact (ms)','接触 (ms)')}</th><th>${t('Final z (mm)','终高 (mm)')}</th></tr></thead><tbody>
    ${set.map(r=>{
      const final=r.events.at(-1),dt=r.step_s*1000;
      const when=r.pre?t('Before','平移前'):t('After','平移后');
      return `<tr><th scope="row">${r.pre+r.post?when+' '+Math.round((r.pre+r.post)*dt):t('None','无')}</th><td>${r.descent.body_xy.toFixed(3)}</td><td>${r.first_hit?Math.round(r.first_hit.step*dt):'—'}</td><td class="${final.predicate?'ep-pass':'ep-fail'}">${final.height.toFixed(2)} ${final.predicate?'✓':'×'}</td></tr>`;
    }).join('')}</tbody></table></div></div>`;
  descent.querySelector('select').onchange=e=>{path=e.target.value;timing();descent.querySelector('select').focus({preventScroll:true})};
}
function paint(){spectrum();timing()}
paint();
window.addEventListener('languagechange',paint);
if(['#descent-wait','#eds-point','#eds-grid'].includes(location.hash))document.querySelector(location.hash).scrollIntoView({behavior:'instant'});
