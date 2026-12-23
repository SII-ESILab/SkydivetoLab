const {chromium}=require('playwright'), fs=require('node:fs');
const [folder,port='8767']=process.argv.slice(2);
fs.mkdirSync(folder,{recursive:true});
const origin='http://127.0.0.1:'+port;
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME_BIN,args:['--disable-dev-shm-usage']});
 try{
 for(const [width,height,block] of [[1280,900,1],[1440,960,1],[1024,768,1],[1024,768,2],[1440,960,2],[1280,900,2]]){
 const p=await b.newPage({viewport:{width,height}});
 p.setDefaultTimeout(9000);
 await p.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
 await p.goto(origin+'/instruments.html?task=eds-point&view=focus&operator=eds-phase&kind=development');
 await p.locator('#instrument-start').click();
 const loc=id=>p.frameLocator('#instrument-frame').locator('#'+id);
 await loc('point-btn').click();
 await p.waitForTimeout(700);
 const c=loc('micrograph-canvas');
 await c.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center',inline:'center'}));
 await p.waitForTimeout(300);
 const frame=await p.locator('#instrument-frame').boundingBox();
 const bb=await c.boundingBox();
 const vp=p.viewportSize();
 const lattice=await c.evaluate(el=>{
    const r=el.getBoundingClientRect(),d=el.ownerDocument;
    const hit=[];
    for(let i=0;i<=16;i++)for(let j=0;j<=16;j++){
      let x=r.left+4+(r.width-8)*i/16,y=r.top+4+(r.height-8)*j/16;
      if(d.elementFromPoint(x,y)!==el)hit.push([i,j])
    }
    return hit
 });
 if(lattice.length)console.log('unreachable probes',lattice.length);

 const info=await c.evaluate(async(el,box)=>{
   const cvs=el.ownerDocument.createElement('canvas');
   cvs.width=1816;cvs.height=1270;
   const ctx=cvs.getContext('2d');
   const img=el.ownerDocument.createElement('img');
   img.src='/static/simulator/eds_simulator/images/simulator/microanalysis/phases_colour.svg';
   await img.decode(); ctx.drawImage(img,0,0);
   const rect=el.getBoundingClientRect();
   return {box,rect:rect.toJSON(),w:el.scrollWidth,h:el.scrollHeight,bitmap:cvs.toDataURL().split(',')[1]};
 },bb);
 const file=folder+'/'+width+'-'+block;
 fs.writeFileSync(file+'.png',Buffer.from(info.bitmap,'base64'));
 delete info.bitmap;
 const view={...info,vp,lattice,frame};
 console.log(width,block,bb,frame,lattice.length);
 fs.writeFileSync(file+'.json',JSON.stringify(view));
 await p.close();
 }
 }finally{await b.close()}
})()
