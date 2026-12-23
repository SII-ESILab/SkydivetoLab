import {getLanguage} from './i18n.mjs';
const root=document.querySelector('#feedback');
const data=await (await fetch('./research/feedback-20261220.json')).json();
const models={'deepseek-v4.1-flash-1214':'DeepSeek','glm-5.4':'GLM-5.4','qwen4-max':'Qwen4-Max'};
const skills={approach_tube:'接近试管',grip_tube:'夹住试管',lift_tube:'提起试管',lower_tube:'放低试管',open_gripper:'张开夹爪',release_tube:'松开试管',submit:'提交',transfer_tube:'移动试管',withdraw:'撤回'};
const arms=['retry','hit'];
let unwrap=false, chosen=2, step=10;
function render(){
  const t=(a,b)=>getLanguage()==='zh'?b:a;
  const mode=arm=>arm==='retry'?t('Miss only','只报未命中'):t('Miss + location','补充落点');
  const score=(r,arm)=>r.filter(e=>e.arm===arm&&e.target===e.hit&&(unwrap||!e.fenced)).length;
  const yes=v=>v?t('Yes','是'):t('No','否');
  root.innerHTML=`<div class="c-heading"><div><p class="c-kicker">${t('Feedback / Fixed screens and live retries','反馈实验 / 固定画面与闭环重试')}</p><h2>${t('Where did the click land?','刚才点到了哪里？')}</h2></div>
    <p>${t('Both prompts say the point missed and show its coordinates. One adds the button it hit or indicates a gap. On fixed screens we give the target. In live runs the agent chooses it.','两组提示都告知上一次未命中并给出坐标。第二组还会说明点中了哪个按钮，或点到了空隙。固定画面指定目标，闭环实验由模型自行选择。')}</p></div>
    <div class="d-grid fb-grid"><div><h3>${t('Same 12 screens, three models','12 张相同画面，三个模型')}</h3>
    <p>${t('On earlier DeepSeek misses, location feedback raised hits from 4/16 to 14/16 for cap removal and from 8/19 to 14/19 for transfer. We tested three models on 12 of those screens.','在 DeepSeek 原先点偏的记录上，补充落点后，开盖命中从 4/16 变为 14/16，转移从 8/19 变为 14/19。我们再从中抽取 12 张，分别测试三个模型。')}</p>
    <div class="fb-tabs">${[t('Strict JSON','严格 JSON'),t('Allow code blocks','接受代码框')].map((a,i)=>`<button type="button" aria-pressed="${Boolean(i)===unwrap}">${a}</button>`).join('')}</div>
    <table class="fb-scores"><thead><tr><th>${t('Model','模型')}</th>${arms.map(k=>'<th>'+mode(k)+'</th>').join('')}</tr></thead>
    <tbody>${Object.entries(models).map(([id,name])=>`<tr><th scope="row">${name}</th>${arms.map(k=>'<td>'+score(data.cross.records.filter(r=>r.model===id),k)+'/12</td>').join('')}</tr>`).join('')}</tbody></table>
    <p class="d-example">${t('All 24 Qwen points hit. Five answers used a Markdown code block, which the strict parser rejects. Switch formats to rescore the same answers.','Qwen 的 24 个坐标全部命中，其中 5 条用了 Markdown 代码框，严格模式会拒绝。切换解析规则可对同一批回复重新计分。')}</p>
    <small>${t('These images were selected for earlier DeepSeek misses. The counts describe this subset.','这些画面选自 DeepSeek 之前未命中的记录，结果仅代表该子集。')}</small></div>
    <div><h3>${t('Four live runs on scene 214','场景 214 的四次闭环实验')}</h3>
    <p>${t('DeepSeek gets 14 calls. A mismatch blocks the action and permits one retry. Three runs meet the position check. Only one also submits. Select a row and a call to inspect the point.','DeepSeek 每次最多调用 14 次。字母与坐标不符时不执行，可重试一次。三次放置到位，只有一次成功提交。点选实验行和调用序号可查看落点。')}</p>
    <table class="fb-runs"><thead><tr><th>${t('Menu and prompt','布局与提示')}</th><th>${t('Fixed','纠正')}</th><th>${t('Placed','到位')}</th><th>${t('Submitted','提交')}</th></tr></thead>
    <tbody>${data.live.map((r,i)=>{
      const retries=r.events.filter(e=>e.retry_of);
      return `<tr><th><button type="button" aria-pressed="${i===chosen}">${r.menu} · ${mode(r.arm)}</button></th><td>${retries.filter(e=>e.action).length}/${retries.length}</td><td>${yes(r.events.at(-1).predicate)}</td><td>${yes(r.submitted)}</td></tr>`;
    }).join('')}</tbody></table>
    <div class="fb-steps"></div><div class="fb-point" aria-live="polite"></div><small>${t('Fixed counts successful corrections per retry. Both live conditions accept fenced JSON.','纠正列为重试命中数与重试总数。两组闭环实验均接受 JSON 代码框。')}</small></div></div>
    <p class="d-note">${t('158 fixed-screen requests and 54 live requests. Two menu pairs share one scene. Each retry reuses its original image.','固定画面调用 158 次，闭环调用 54 次。两种布局共用同一场景，每次重试复用原画面。')} <a href="./research/feedback-20261220.json">${t('Download records','下载记录')} ↗</a></p>`;
  root.querySelectorAll('.fb-tabs button').forEach((b,i)=>b.onclick=()=>{
    unwrap=Boolean(i);render();root.querySelectorAll('.fb-tabs button')[i].focus({preventScroll:true});
  });
  const rows=root.querySelectorAll('.fb-runs button');
  function inspect(){
    const r=data.live[chosen], turns=r.events;
    rows.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===chosen)));
    const list=root.querySelector('.fb-steps');
    list.innerHTML=turns.map(e=>`<button type="button" class="${e.action?'fb-ok':''}" aria-label="${t('Call','调用')} ${e.turn}" aria-pressed="${e.turn===step+1}">${e.turn}</button>`).join('');
    function draw(){
      const e=turns[step], v=e.parsed;
      list.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===step)));
      const x=Math.round(v.xy[0]*1023/1000), y=Math.round(v.xy[1]*639/1000);
      const action=e.action?t(e.action.replaceAll('_',' '),skills[e.action]):t('No action','未执行');
      const gap=t('gap','空隙');
      const layout=Array.from({length:9},(_,i)=>{
        const key=String.fromCharCode(65+i),left=40+66*i;
        return `<rect x="711" y="${left}" width="297" height="58" fill="${key===v.label?'#b7ede0':'#e4ecf3'}"/><text x="722" y="${left+44}" fill="#0e3855" font-size="45" font-weight="600">${key}</text>`;
      }).join('');
      root.querySelector('.fb-point').innerHTML=`<svg viewBox="680 26 350 616" role="img" aria-label="${t('Target','目标')} ${v.label} · ${t('Point','落点')} ${v.hit||gap}">${layout}<circle cx="${x}" cy="${y}" r="23" fill="#b94927" stroke="white" stroke-width="6"/></svg>
       <div><strong>${t('Call','调用')} ${e.turn}/${turns.length} · ${e.retry_of?t('Retry','重试'):t('Decision','决策')}</strong>
       <div>${t('Target','目标')} ${v.label} · ${t('Point','落点')} ${v.hit||gap}</div>
       <div>(${x}, ${y}) px · ${action}</div>
       ${e.retry_of?'<div>'+t('Prior point','前次落点')+' · '+(turns[step-1].parsed.hit||gap)+'</div>':''}</div>`;
    }
    list.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{step=i;draw()});
    draw();
  }
  rows.forEach((b,i)=>b.onclick=()=>{chosen=i;step=10;inspect()});
  inspect();
}
render();
window.addEventListener('languagechange',render);
if(location.hash==='#feedback')root.scrollIntoView({behavior:'instant'});
