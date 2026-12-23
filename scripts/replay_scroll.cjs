const {chromium}=require('playwright'),fs=require('node:fs'),{execFileSync}=require('node:child_process');
const [folder,port,block]=process.argv.slice(2);
const origin='http://127.0.0.1:'+port;
const plan=JSON.parse(fs.readFileSync(process.argv[5]));
async function run(b,cell,arm){
 const errors=[],history=[],blocked=[],targets=[];
 const p=b.pages()[0],f=folder+'/'+block+'-'+cell+'-'+arm,trial=plan.find(r=>r.cell===cell);
 p.setDefaultTimeout(12000);
 p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():(blocked.push(new URL(r.request().url()).hostname),r.abort()));
 await p.goto(origin+'/instruments.html?task='+trial.task+'&view=focus&operator=viewport-prefix&kind=development');
 await p.locator('#instrument-start').click();
 const frame=p.locator('#instrument-frame'),child=p.frameLocator('#instrument-frame');
 await p.locator('#instrument-submit:enabled').waitFor();
 await p.waitForTimeout(1400);
 const meta=await frame.boundingBox();console.log('frame',cell,meta);
 await child.locator('body').evaluate(el=>{
  let w=el.ownerDocument.defaultView;
  w.historyPress=[];
  el.ownerDocument.addEventListener('click',e=>w.historyPress.push([e.target.tagName,e.target.id,e.clientX,e.clientY,e.isTrusted]),true);
 });
 const xd=(...args)=>execFileSync(process.env.XDOTOOL,args.map(String),{env:{...process.env,LD_LIBRARY_PATH:process.env.XDLIB}});
 async function shot(tag){
  const inner=await child.locator('body').evaluate(el=>{
    const w=el.ownerDocument.defaultView,d=el.ownerDocument;
    const panel=d.querySelector('.screen-1'),rect=panel?.getBoundingClientRect();
    const sample=[];
    for(let x=100;x<1100;x+=150)for(let y=50;y<545;y+=100){
     const e=d.elementFromPoint(x,y); sample.push([x,y,e?.tagName,e?.id,Boolean(e?.closest('.screen-1'))]);
    }
    return {panel:rect&&[rect.y,rect.bottom],sample,range:d.documentElement.scrollHeight-w.innerHeight,y:w.scrollY,top:el.scrollTop,hh:el.scrollHeight,window:w.innerHeight,html:d.documentElement.scrollTop,press:w.historyPress,
     hit:d.elementFromPoint(310,50)?.id,children:[...el.children].filter(c=>c.offsetHeight>0).map(c=>[c.tagName,c.id,c.getBoundingClientRect().y,c.offsetHeight]).slice(0,8)};
  });
  const outer=await frame.boundingBox();
  const out={outer,inner};history.push(tag);
  console.log(cell,tag,outer.y,inner.top,inner.y,inner.hh,inner.press.at(-1),inner.hit);
  fs.writeFileSync(f+'-'+tag+'.json',JSON.stringify(out));
  await p.screenshot({path:f+'-'+tag+'.png'});
 }
 for (const {turn,act,params:a} of trial.ops){
  if(!await frame.isVisible() || blocked.includes('localhost')){
   await p.screenshot({path:f+'-exit.png'});
   const row={cell,block,arm,errors,history,targets,blocked,exit:turn};
   fs.writeFileSync(f+'.json',JSON.stringify(row));
   console.log('exit',cell,arm,targets,blocked);
   return;
  }
  await shot(turn);
  if(turn===trial.ops.at(-1).turn)break;
  if(act==='wait')await p.waitForTimeout(1000*a.seconds);
  else{
    xd('mousemove',a.x,a.y);
    if(act==='scroll' && arm==='N')await p.waitForTimeout(80*a.steps);
    else if(act==='scroll')xd('click','--repeat',a.steps,'--delay',80,5);
    else {
     const rect=await frame.boundingBox();
     const id=await child.locator('body').evaluate((el,[x,y])=>el.ownerDocument.elementFromPoint(x,y)?.id,[a.x-rect.x,a.y-rect.y]);
     targets.push([turn,id]);xd('click',1);
    }
  }
  await p.waitForTimeout(600);
 }
 if(arm==="W"){
  xd("mousemove",600,600);await p.waitForTimeout(1880);await shot("hold");
 }
 if(arm==="U"){
  xd('mousemove',600,600);xd('click','--repeat',16,'--delay',80,4);await p.waitForTimeout(600);await shot('reverse');
 }

 const pending=p.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
 await p.locator('#instrument-submit').click();
 const {record,sha256}=await (await pending).json();
 const row={cell,block,arm,errors,history,targets,blocked,passed:record.evaluation.passed,sha256};
 fs.writeFileSync(f+'.json',JSON.stringify(row));
 console.log('end',cell,block,arm,row.passed,errors);
}
(async()=>{
 const cases=[[9,'B'],[32,'N'],[8,'B'],[32,'U'],[9,'N'],[10,'B'],[12,'B'],[9,'U'],[32,'B'],[32,'W'],[9,'W']];
 if(block==='2')cases.reverse();
 for(const [id,arm] of cases){
 if(fs.existsSync(folder+'/STOP'))break;
 if(fs.existsSync(folder+'/'+block+'-'+id+'-'+arm+'.json'))continue;
 const b=await chromium.launchPersistentContext('',{executablePath:process.env.CHROME_BIN,headless:false,viewport:null,args:['--disable-gpu','--window-position=0,0','--window-size=1280,900','--kiosk','--app=about:blank']});
 try{await run(b,id,arm)}finally{await b.close()}
 }
})()
