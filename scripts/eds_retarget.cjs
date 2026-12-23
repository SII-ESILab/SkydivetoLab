// EDS Point controls. Run only against the local simulator bridge.
const {chromium}=require('playwright'), fs=require('node:fs'),crypto=require('node:crypto');
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const [folder,port='8767',block='1']=process.argv.slice(2);
fs.mkdirSync(folder,{recursive:true});
const origin='http://127.0.0.1:'+port;
const points=require(require('node:path').resolve(process.argv[5]));
async function run(browser,i,dx,base){
  const {x,y,second,pause}=points[i];
  const p=await browser.newPage({viewport:{width:points[i].width,height:points[i].height}});
  const errors=[];
  p.setDefaultTimeout(12000);
  try{
    p.on('pageerror',e=>errors.push(e.message));
    await p.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
    await p.goto(origin+'/instruments.html?task=eds-point&view=focus&operator=eds-phase&kind=development');
    await p.locator('#instrument-start').click();
    const loc=id=>p.frameLocator('#instrument-frame').locator('#'+id);
    await loc('point-btn').click();
    const c=loc('micrograph-canvas');
    await c.waitFor();
    await p.waitForTimeout(700);
    {
      await c.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center',inline:'center'}));
      await p.waitForTimeout(300);
    }
    const box=await c.boundingBox();
    await c.evaluate(async el=>{
      const d=el.ownerDocument,w=d.defaultView;
      const cvs=d.createElement('canvas'),img=d.createElement('img');
      img.src='/static/simulator/eds_simulator/images/simulator/microanalysis/phases_colour.svg';
      await img.decode();cvs.width=1816;cvs.height=1270;
      const ctx=cvs.getContext('2d');ctx.drawImage(img,0,0);
      w.pointProbe=[];
      for(const type of ['mousedown','click'])d.addEventListener(type,e=>{
        const target=e.target.id||e.target.tagName;
        const rec={ts:e.timeStamp,type,target,trusted:e.isTrusted,x:e.pageX,y:e.pageY};
        if(type==='mousedown'&&target===el.id){
          const rect=el.getBoundingClientRect();
          const u=Math.floor((1816/el.scrollWidth)*Math.floor(e.clientX-rect.left));
          const v=Math.floor((1270/el.scrollHeight)*Math.floor(e.clientY-rect.top));
          rec.pixel=[u,v];
          rec.color=Array.from(ctx.getImageData(u,v,1,1).data).slice(0,3).map(t=>t.toString(16).padStart(2,'0')).join('');
        }
        w.pointProbe.push(rec);
      },true);
    });
    const screen=hash(await c.screenshot({path:base+'-start.png'}));
    const visibleBox=await c.boundingBox();
    async function readAt(x,y,which){
      await c.waitFor();
      const box=await c.boundingBox();
      await p.mouse.click(x,y);
      if(pause){
        await p.waitForTimeout(pause);
        await p.mouse.click(second.x,second.y);
      }
      await p.waitForTimeout(4000);
      const actions=[];
      for(const id of ['btn-label','close-area','btn-semiquant']){
        if(await loc(id).isVisible()&&await loc(id).isEnabled()){
          await loc(id).click({timeout:3000});actions.push(id);await p.waitForTimeout(350);
        }
      }
      const obs=await loc('minimaps-div').evaluate(async el=>{
        const d=el.ownerDocument,w=d.defaultView;
        const bg=w.getComputedStyle(el).backgroundImage;
        const path=d.getElementById('curve').getAttribute('d')||'';
        const label=d.getElementById('label').innerHTML;
        const name=bg.match(/semiquant_([a-z0-9]+)\.jpg/i)?.[1]||'';
        let size=null;
        if(name){
          const img=d.createElement('img');
          img.src=bg.slice(5,-2);
          try{await img.decode();size=[img.naturalWidth,img.naturalHeight]}catch{}
        }
        return {path,label,events:w.pointProbe,name,size};
      });

      await p.screenshot({path:base+'-'+which+'.png'});
      if(!pause){
        await loc('close-area').click({timeout:3000});
        await p.waitForTimeout(350);
      }
      return {x,y,box,actions,...obs};
    }
    const first=await readAt(x,y,'first');
    let next;
    if(!pause){
      await loc('bottom-right').click({timeout:3000});
      await p.waitForTimeout(600);
      await c.waitFor({timeout:3000});
      if(process.argv[6]==="restore"){
        await c.evaluate(el=>el.scrollIntoView({behavior:"instant",block:"center",inline:"center"}));
        await p.waitForTimeout(300);
      }
      next=await readAt(second.x,second.y,'second');
    }
    const pending=p.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
    await p.locator('#instrument-submit').click();
    const {record,sha256}=await (await pending).json();
    const row={block:Number(block),site:i+1,screen,errors,sha256,passed:record.evaluation.passed,
               ...(pause?{...first,visibleBox,second,pause}:{first,next})};
    fs.writeFileSync(base+'.json',JSON.stringify(row));
    console.log(block,i+1,x,second.x,first.name,next?.name,row.passed.join('/'),row.errors.length);
  }finally{await p.close()}
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,args:['--disable-dev-shm-usage']});
  try{
    const grid=points.map((_,i)=>[i,0]);
    if(block==='2')grid.reverse();
    for(const [i,dx] of grid){
      const base=folder+'/'+[block,i+1,dx+1].join('-');
      if(fs.existsSync(folder+'/STOP'))break;
      if(!fs.existsSync(base+'.json'))await run(browser,i,dx,base);
    }
  }finally{await browser.close()}
})()
