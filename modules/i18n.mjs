import {zh} from './zh.mjs';
let lang='en';
try{lang=localStorage.getItem('skydive-lab.language')==='zh'?'zh':'en';}catch{}
const canonical=new WeakMap(), attributes=new WeakMap();
export const getLanguage=()=>lang;
export function t(text){
  if(lang==='en')return text;
  if(zh[text])return zh[text];
  const patterns=[
    [/^(\d+)\/(\d+) checks · (.*?) · (\d+) lab actions · (.*?) simulated$/,(a,b,c,d,e)=>`${a}/${b} 项检查 · ${c.replace(' s',' 秒')} · ${d} 次实验操作 · 仿真 ${e.replace(' s',' 秒')}`],
    [/^([\d.]+) s simulated$/,n=>`仿真 ${n} 秒`],
    [/^(\d+) \/ (\d+) actions$/,(n,b)=>`${n} / ${b} 次操作`],
    [/^(\d+) projects?$/,n=>`${n} 个项目`],
    [/^(\d+) recorded actions$/,n=>`${n} 次操作记录`],
    [/^(\d+) actions left$/,n=>`剩余 ${n} 次操作`],
    [/^(\d+) upstream checks$/,n=>`${n} 项原环境检查`],
    [/^(\d+)\/(\d+) checks · (.*?) · (\d+) robot commands · (.*?) simulated$/,(a,b,c,d,e)=>`${a}/${b} 项检查 · ${c.replace(' s',' 秒')} · ${d} 条机器人指令 · 仿真 ${e.replace(' s',' 秒')}`],
    [/^(\d+)\/(\d+) checks · (.*?) · (\d+) clicks · (\d+) keydowns$/,(a,b,c,d,e)=>`${a}/${b} 项检查 · ${c.replace(' s',' 秒')} · ${d} 次点击 · ${e} 次按键`],
    [/^(\d+) checks · Ready to run$/,n=>`${n} 项检查 · 可直接运行`],
    [/^(\d+) checks · Local setup$/,n=>`${n} 项检查 · 需本机启动`],
    [/^(\d+) s elapsed$/,n=>`已用时 ${n} 秒`],
    [/^(\d+) \/ (\d+) required upstream checks · ([\d.]+) s · (\d+) recorded input events$/,(a,b,c,d)=>`${a} / ${b} 项原始任务检查 · ${c} 秒 · ${d} 条输入事件`],
    [/^([\d.]+) s · submitted$/,n=>`${n} 秒 · 已提交`],
    [/^S(\w+) Passed$/,n=>`S${n} 已通过`],
    [/^S(\w+) Incomplete$/,n=>`S${n} 未完成`],
    [/^([\d.]+) s$/,n=>`${n} 秒`],
    [/^Browser instruments ready · (\d+) instrument families available$/,n=>`浏览器仪器已就绪 · ${n} 类仪器可用`],
    [/^Local adapter connected · (\d+) instrument families available$/,n=>`已连接本机环境 · ${n} 类仪器可用`]
  ];
  for(const [pattern,render] of patterns){const match=text.match(pattern);if(match)return render(...match.slice(1));}
  return text;
}
function translateNode(node){
  if(!node.nodeValue?.trim()||node.parentElement?.closest('script,style,pre,code,textarea,[data-no-translate]'))return;
  const current=node.nodeValue;let entry=canonical.get(node);
  if(!entry||(current!==entry.output&&current!==entry.source))entry={source:current};
  const source=entry.source,trimmed=source.trim(),result=t(trimmed);
  entry.output=source.replace(trimmed,result);canonical.set(node,entry);
  if(current!==entry.output)node.nodeValue=entry.output;
}
export function translatePage(root=document.body){
  if(root.nodeType===Node.TEXT_NODE){translateNode(root);return;}
  for(const element of [root,...root.querySelectorAll('[aria-label],[alt],[placeholder]')]){
    if(!(element instanceof Element)||element.closest('[data-no-translate]'))continue;
    const saved=attributes.get(element)||{};
    for(const name of ['aria-label','alt','placeholder']){const value=element.getAttribute(name);if(!value)continue;if(!saved[name]||(value!==saved[name].output&&value!==saved[name].source))saved[name]={source:value};saved[name].output=t(saved[name].source);if(value!==saved[name].output)element.setAttribute(name,saved[name].output);}
    attributes.set(element,saved);
  }
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  while(walker.nextNode())translateNode(walker.currentNode);
}
export function setLanguage(next){
  lang=next==='zh'?'zh':'en';try{localStorage.setItem('skydive-lab.language',lang);}catch{}
  document.documentElement.lang=lang==='zh'?'zh-CN':'en';translatePage();
  window.dispatchEvent(new CustomEvent('languagechange',{detail:{language:lang}}));
}
document.documentElement.lang=lang==='zh'?'zh-CN':'en';
const observer=new MutationObserver(changes=>{
  for(const change of changes){
    if(change.type==='characterData')translateNode(change.target);
    else for(const node of change.addedNodes)if(node.nodeType===Node.TEXT_NODE||node.nodeType===Node.ELEMENT_NODE)translatePage(node);
  }
});
observer.observe(document.body,{subtree:true,childList:true,characterData:true});
translatePage();
