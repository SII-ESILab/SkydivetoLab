const {chromium}=require('playwright'),fs=require('node:fs'),hash=require('node:crypto');
const assert=require('node:assert/strict');
const [folder,port='8767',block='1']=process.argv.slice(2);
const origin='http://127.0.0.1:'+port;
const digest=v=>hash.createHash('sha256').update(v).digest('hex');
async function run(b,code){
 const p=b.pages()[0];
 p.setDefaultTimeout(11000);
 try{
 await p.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
 await p.goto(origin+'/instruments.html?task=eds-area-maps&view=focus&operator=eds-ending&kind=development');
 await p.locator('#instrument-start').click();
 const frame=p.locator('#instrument-frame');
 const loc=id=>p.frameLocator('#instrument-frame').locator('#'+id);
 for(const id of ['area-btn','close-area','btn-label','close-area']){
   await loc(id).click();await p.waitForTimeout(450);
 }
 for(let tries=0;tries<4;tries++){
 await frame.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
 await loc('btn-maps').evaluate(el=>{el.ownerDocument.body.scrollTop=10000;el.ownerDocument.defaultView.scrollTo(0,10000);for(let p=el.parentNode;p && p.tagName!=='BODY';p=p.parentNode)p.scrollTop=10000});
 await p.waitForTimeout(300);
 if(Math.abs((await loc('btn-maps').boundingBox()).y-214.4375)<.05)break;
 }
 const box=await frame.boundingBox();
 async function boxes(){
   const result={}
   for(const id of ['btn-maps','btn-elements','btn-composite','close-area'])result[id]=await loc(id).boundingBox()
   return result
 }
 async function click(x,y){
   const bb=await frame.boundingBox();
   await p.mouse.click(Math.round(bb.x)+x,Math.round(bb.y)+y);
   await p.waitForTimeout(450)
 }
 const bounds=await boxes();
 assert(Math.abs(bounds['btn-maps'].y-214.4375)<.05);
 assert(Math.abs(bounds['btn-maps'].x-95.78125)<.05);
 assert.deepEqual([Math.round(box.x),Math.round(box.y)],[33,129]);
 const inspect=async()=>loc('btn-maps').evaluate(el=>{
    const d=el.ownerDocument;
    return {s6:d.defaultView.EDS_BENCHMARK.episode._subtask_map.S6.success,
        title:d.querySelector('#map-title').textContent.trim(),
        enabled:['btn-elements','btn-composite'].map(id=>!d.getElementById(id).disabled),
        clicks:d.defaultView.termLog.slice()};
 });
 await loc('btn-maps').evaluate(el=>{
    const d=el.ownerDocument;
    d.defaultView.termLog=[];
    for(const kind of ['pointerup','click'])d.addEventListener(kind,e=>d.defaultView.termLog.push([kind,e.target.id||e.target.tagName,e.clientX,e.clientY,e.isTrusted]),true);
 });
 await click(110,126);
 await click(110,98);
 await p.mouse.move(940,83);
 await p.waitForTimeout(400);
 const start=await inspect();
 const positions=await boxes();
 assert.deepEqual(start.enabled,[true,false]);
 assert.deepEqual(start.clicks.filter(e=>e[0]==='click').map(e=>e[1]),['buttons-div','btn-maps']);
 assert(Math.abs(positions['close-area'].x-808.1875)<.05);
 const key=folder+'/'+block+'-'+code;
 const before=digest(await p.screenshot({path:key+'-before.png'}));
 const steps=[];
 for(const [i,[x,y]] of [[815,381],[143,316]].entries()){
    const xy=code[i]==='G'?[Math.round(x*1279/1000),Math.round(y*899/1000)]:[x,y];
    await p.mouse.click(...xy);await p.waitForTimeout(450);
    steps.push(await inspect());
 }
 if(code.endsWith('1')){
    const c=positions['btn-composite'];
    await p.mouse.click(Math.round(c.x+c.width/2),Math.round(c.y+c.height/2));await p.waitForTimeout(450);
    steps.push(await inspect());
 }
 const decoded=await loc('map-div').evaluate(async el=>{
    const url=el.style.backgroundImage.match(/url\("([^"]+)"\)/)?.[1];
    if(!url)return null;
    const im=el.ownerDocument.createElement('img');im.src=url;
    await im.decode();return [im.naturalWidth,im.naturalHeight]
 });
 const end=digest(await p.screenshot({path:key+'-end.png'}));
 const pending=p.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
 await p.locator('#instrument-submit').click();
 const {record,sha256}=await (await pending).json();
 const row={block,code,box,positions,before,start,steps,decoded,end,sha256,passed:record.evaluation.passed};
 fs.writeFileSync(key+'.json',JSON.stringify(row));
 console.log(block,code,before.slice(0,8),steps.at(-1).clicks.filter(a=>a[0]==='click').map(a=>a[1]).join(','),decoded,row.passed.join('/'));
 }finally{await p.close()}
}
(async()=>{
 fs.mkdirSync(folder,{recursive:true});
 const cases=['GG0','PP1','GP0','PG1','PP0','GG1','PG0','GP1'];
 if(block==='2')cases.reverse();
 for(const code of cases){
  if(fs.existsSync(folder+'/STOP'))break;
  if(fs.existsSync(folder+'/'+block+'-'+code+'.json'))continue;
  const b=await chromium.launchPersistentContext('',{executablePath:process.env.CHROME_BIN,headless:false,viewport:null,args:['--disable-gpu','--window-position=0,0','--window-size=1280,900','--kiosk','--app=about:blank']});
  try{await run(b,code)}finally{await b.close()}
 }
})()
