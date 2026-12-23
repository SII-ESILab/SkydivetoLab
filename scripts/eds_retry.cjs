const {chromium}=require('playwright'),fs=require('node:fs'),hash=require('node:crypto');
const assert=require('node:assert/strict');
const [folder,port='8767',block='1']=process.argv.slice(2);
const origin='http://127.0.0.1:'+port;
const digest=v=>hash.createHash('sha256').update(v).digest('hex');
async function run(b,cell,arm){
 const p=b.pages()[0];
 const f=folder+'/'+block+'-'+cell+'-'+arm;
 p.setDefaultTimeout(11000);
 const err=[];
 p.on('pageerror',e=>err.push(e.message));
 await p.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
 await p.goto(origin+'/instruments.html?task=eds-point&view=focus&operator=eds-point-check&kind=development');
 await p.locator('#instrument-start').click();
 const frame=p.locator('#instrument-frame');
 const loc=id=>p.frameLocator('#instrument-frame').locator('#'+id);
 await loc('point-btn').click();
 await p.waitForTimeout(800);
 const c=loc('micrograph-canvas');
 const btn=loc('btn-semiquant');
 const toTop=async(on)=>{
  await p.evaluate(v=>window.scrollTo({top:v?0:10000,behavior:'instant'}),on);
  await p.waitForTimeout(300);
 };
 const scroll=async(value)=>{
  await btn.evaluate((el,v)=>{
   const d=el.ownerDocument;
   d.body.scrollTop=v;
   d.defaultView.scrollTo(0,0);
   for(let p=el.parentNode;p&&p.tagName!=='BODY';p=p.parentNode)p.scrollTop=0;
  },value);
  await p.waitForTimeout(350);
 };
 await c.evaluate(el=>{
  const d=el.ownerDocument,w=d.defaultView;
  w.pointTrace=[];
  for(const type of ['mousedown','pointerdown','click'])d.addEventListener(type,e=>{
    w.pointTrace.push([type,e.target.id||e.target.tagName,e.clientX,e.clientY,e.isTrusted]);
  },true);
 });
 async function info(tag){
  const out={};
  for(const id of ['micrograph-canvas','btn-label','btn-semiquant','close-area','minimaps-div'])out[id]=await loc(id).boundingBox();
  const state=await btn.evaluate(el=>{
   const d=el.ownerDocument,w=d.defaultView;
   const path=d.getElementById('curve')?.getAttribute('d')||'';
   return {enabled:!el.disabled,events:w.pointTrace.slice(),curve:path.length,scroll:[d.body.scrollTop,d.documentElement.scrollTop]};
  });
  const data=await p.screenshot({path:f+'-'+tag+'.png'});
  const path=await loc('curve').getAttribute('d');
  return {out,...state,sha:digest(data),signature:path?digest(path):null};

 }
 const q=cell===26;
 await toTop(!q);
 await scroll(0);
 const prep=await info('sample');
 const dy=q?0:-5; const click=async xy=>{await p.mouse.click(xy[0],xy[1]+dy);await p.waitForTimeout(450)};
 const original=q?[145,302]:[141,430];
 await click(q?[640,432]:[764,706]);
 await p.waitForTimeout(4050);
 if(!q)await scroll(65);
 const ready=await info('ready');
 if(q)await click(original);
 await click(q?[145,258]:[141,384]);
 const modal=await info('modal');
 if(!q)await click(original);
 await click(q?[816,407]:[816,600]);
 const open=await info('open');
 assert.deepEqual(err,[]);
 assert(!ready.enabled&&modal.enabled&&open.enabled);
 assert(ready.curve>2000&&ready.signature===open.signature);
 const xy=[original[0],original[1]+dy];
 const box=open.out['btn-semiquant'];
 const inside=(a,b)=>a[0]>=b.x&&a[0]<b.x+b.width&&a[1]>=b.y&&a[1]<b.y+b.height;
 assert(inside(xy,box));
 assert.deepEqual(open.events.filter(t=>t[0]==='click').map(t=>t[1]),q?
   ['BODY','btn-label','close-area']:['BODY','btn-label','modal-area','close-area']);
 const step=(arm==='S'||arm==='T')?(q?-88:88):0;
 await p.evaluate(y=>window.scrollBy({top:y,behavior:'instant'}),step);
 await p.waitForTimeout(400);
 const moved=await info('shift');
 const bb=moved.out['btn-semiquant'];
 assert(Math.abs(bb.y-box.y+step)<.01);
 const press=arm==='0'?null:[xy[0],xy[1]+(arm==='T'?Math.round(bb.y-box.y):0)];
 if(press)await p.mouse.click(...press);
 await p.waitForTimeout(750);
 const after=await info('end');
 const obs=await loc('minimaps-div').evaluate(async el=>{
    const d=el.ownerDocument,w=d.defaultView;
    const bg=w.getComputedStyle(el).backgroundImage;
    const name=bg.match(/semiquant_([a-z0-9]+)\.jpg/i)?.[1]||'';
    let size=null;
    if(name){
        const img=d.createElement('img');img.src=bg.slice(5,-2);
        try{await img.decode();size=[img.naturalWidth,img.naturalHeight]}catch{}
    }
    return {name,size};
 });
 const pending=p.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
 await p.locator('#instrument-submit').click();
 const {record,sha256}=await (await pending).json();
 const row={cell,arm,block,xy,step,press,prep,ready,modal,open,moved,after,obs,err,passed:record.evaluation.passed,sha256};
 fs.writeFileSync(f+'.json',JSON.stringify(row));
 console.log(block,cell,arm,xy,step,press,after.events.slice(open.events.length).map(v=>v[1]),obs,row.passed.join('/'),err);
}
(async()=>{
 fs.mkdirSync(folder,{recursive:true});
 const cases=[[26,'0'],[32,'R'],[26,'S'],[32,'T'],[26,'R'],[32,'0'],[26,'T'],[32,'S']];
 if(block==='2')cases.reverse();
 for(const [cell,arm] of cases){
  if(fs.existsSync(folder+'/STOP'))break;
  if(fs.existsSync(folder+'/'+block+'-'+cell+'-'+arm+'.json'))continue;
  const b=await chromium.launchPersistentContext('',{executablePath:process.env.CHROME_BIN,headless:false,viewport:null,args:['--disable-gpu','--window-position=0,0','--window-size=1280,900','--kiosk','--app=about:blank']});
  try{await run(b,cell,arm)}finally{await b.close()}
 }
})()
