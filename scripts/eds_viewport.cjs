const {chromium}=require('playwright'), fs=require('node:fs');
const [output,port='8767']=process.argv.slice(2);
const origin='http://127.0.0.1:'+port;
const rows={};
const assert=require('node:assert/strict');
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
   const phase=['fe010f','00ddfe','17fe2b','fdfe00','0109fe','fe8301','fe01b8'];
   const cvs=el.ownerDocument.createElement('canvas');
   cvs.width=1816;cvs.height=1270;
   const ctx=cvs.getContext('2d');
   const img=el.ownerDocument.createElement('img');
   img.src='/static/simulator/eds_simulator/images/simulator/microanalysis/phases_colour.svg';
   await img.decode(); ctx.drawImage(img,0,0);
   const raster=ctx.getImageData(0,0,cvs.width,cvs.height).data;
   const rect=el.getBoundingClientRect();
   function at(x,y){
      const u=Math.floor((1816/el.scrollWidth)*Math.floor(x-Math.round(box.x-rect.left)-rect.left));
      const v=Math.floor((1270/el.scrollHeight)*Math.floor(y-Math.round(box.y-rect.top)-rect.top));
      const off=4*(1816*v+u);
      return Array.from(raster.slice(off,off+3)).map(t=>t.toString(16).padStart(2,'0')).join('');
   }


   const lowX=Math.ceil(box.x+4),lowY=Math.ceil(box.y+4);
   const highX=Math.floor(box.x+box.width-4),highY=Math.floor(box.y+box.height-4);
   const idx=new Map(phase.map((c,i)=>[c,i+1]));
   const grid=[];
   const summary={total:0,missing:0,valid:0,one_missing:0,one_change:0,either:0,steps_lost:0,steps_change:0};
   for(let y=lowY;y<=highY;y++){
     const row=[];
     for(let x=lowX;x<=highX;x++){
       const value=idx.get(at(x,y))||0;
       row.push(value);
       summary.total++;
       if(!value)summary.missing++;
     }
     grid.push(row);
   }
   for(let y=1;y<grid.length-1;y++)for(let x=1;x<grid[y].length-1;x++){
     const v=grid[y][x];
     if(!v)continue;
     summary.valid++;
     const neighbors=[grid[y][x-1],grid[y][x+1],grid[y-1][x],grid[y+1][x]];
     const lost=neighbors.filter(n=>!n).length;
     const change=neighbors.filter(n=>n&&n!==v).length;
     if(lost)summary.one_missing++;
     if(change)summary.one_change++;
     if(change||lost)summary.either++;
     summary.steps_lost+=lost;
     summary.steps_change+=change;
   }
   return {summary,rect:rect.toJSON(),w:el.scrollWidth,h:el.scrollHeight};
 },bb);
 assert.equal(lattice.length,0);
 const row={...info,vp,frame,box:bb};
 if(block===1)rows[width]=row;
 else assert.deepEqual(row,rows[width]);
 await p.close();
 }
 fs.writeFileSync(output,JSON.stringify(rows,null,2));
 }finally{await b.close()}
})()
