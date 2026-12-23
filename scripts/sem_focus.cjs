// Compare final coarse focus with and without the other setting first.
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const [out,port='8767']=process.argv.slice(2);
const compare=process.argv[4]==='reference';
const orders=compare?[[2],[1],[1],[2]]:[[1,2,4,3],[2,3,1,4],[3,4,2,1],[4,1,3,2]];
const origin='http://127.0.0.1:'+port;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function trial(browser,arm,block){
  const id=block+'-'+arm;
  const folder=path.join(out,id);
  if(fs.existsSync(path.join(folder,'record.json')))return;
  if(fs.existsSync(folder))fs.renameSync(folder,folder+'-partial-'+Date.now());
  fs.mkdirSync(folder);
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  page.setDefaultTimeout(18000);
  const result={arm,block,states:[]};
  try{
    await page.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
    await page.goto(origin+'/instruments.html?task=sem-scan&view=focus&operator=sem-control&kind=development');
    await page.locator('#instrument-start').click();
    const frame=page.frameLocator('#instrument-frame');
    const vent=frame.locator('#btn-vent'),chamber=frame.locator('#btn-chamber');
    await vent.click();
    await pause(1900);
    const state=async label=>{
      const row=await chamber.evaluate(btn=>{
        const w=btn.ownerDocument.defaultView;
        const e=w.SEM_BENCHMARK.episode;
        return {clock:Math.round(w.performance.now()),text:btn.innerText.trim(),enabled:!btn.disabled,
          open:w.chamberOpen,placed:w.samplePlaced,events:e.steps.map(v=>[v.subtask_id,v.target.text,Math.round(1000*v.timestamp_offset_sec)]),
          credit:['S1','S2','S3'].filter(k=>e._subtask_map[k].success)};
      });
      result.states.push({label,...row});
      return row;
    };
    const snap=async label=>page.screenshot({path:path.join(folder,label+'.png')});
    await state('ready');
    await chamber.click();
    const start=performance.now(),first=await state('opened');
    await chamber.filter({hasText:/^CLOSE$/}).waitFor({timeout:10000});
    await pause(350);
    const before=await state('before');
    if(before.enabled)await chamber.click();
    await state('after');
    await snap('after');
    await pause(Math.max(0,8000-(performance.now()-start)));
    await state('retry');
    await state('result');
    await pause(Math.max(0,14000-(performance.now()-start)));
    const end=await state('end');
    await snap('end');
    {
      const loc=id=>frame.locator('#'+id);
      const click=async id=>{await loc(id).click();await pause(500)};
      const slider=async(id,fraction)=>{
         const s=loc(id);
         await s.scrollIntoViewIfNeeded();
         const box=await s.boundingBox();
         await page.mouse.click(box.x+box.width*fraction,box.y+box.height/2);
         await pause(520);
      };
      await click('btn-evacuate');
      await pause(1900);
      await click('sem-sample-trigger');
      await frame.locator('.sem-sample-option[data-value="sample1"]').click();
      await pause(2200);
      await click('ht-btn');
      await slider('acc-volt',0.25);
      await slider('slider-contrast',0.65);
      const plans=[[null,.65],[null,.10],[.10,.65],[.65,.10]];
      result.plan=plans[arm-1];
      result.focus=[];
      for(const fraction of result.plan){
        if(fraction===null)await pause(520);
        else await slider('slider-focus-c',fraction);
        result.focus.push(await loc('slider-focus-c').evaluate(el=>{
          const w=el.ownerDocument.defaultView;
          const filter=w.document.getElementById('focus-blur');
          return {value:w.$(el).slider('value'),blur:[filter.stdDeviationX.baseVal,filter.stdDeviationY.baseVal]};
        }));
      }
      const read=()=>loc('acc-volt').evaluate(el=>{
        const w=el.ownerDocument.defaultView;
        const idx=w.$(el).slider('value');
        const labels=[...el.nextElementSibling.querySelectorAll('p')].map(v=>v.innerText.trim());
        return {idx,labels,coarse:w.$('#slider-focus-c').slider('value'),contrast:w.$('#slider-contrast').slider('value'),open:w.chamberOpen,placed:w.samplePlaced,on:w.htOn};
      });
      result.browser=browser.version();
      result.scan=await read();
      await click('btn-scan1');
      await pause(2300);
      await snap('scan');
      result.save=await read();
      if(compare)result.filters=await loc('micrograph').evaluate(canvas=>{
        const doc=canvas.ownerDocument, w=doc.defaultView;
        const params=w.getSemDisplayFilterParams();
        const official=w.SEM_IMAGE_QUALITY_API.evaluateCurrentFrame();
        const W=official.compare_width,H=official.compare_height;
        const layer=(x,y)=>{
          const c=doc.createElement('canvas');
          c.width=x;c.height=y;
          return c.getContext('2d');
        };
        const rawRef=layer(canvas.width,canvas.height);
        rawRef.putImageData(w.buildReferenceImageData(canvas.width,canvas.height),0,0);
        const render=(source,blur)=>{
          const filtered=layer(canvas.width,canvas.height);
          filtered.filter='blur('+blur+'px) contrast('+params.contrast+') brightness('+params.brightness+')';
          filtered.drawImage(source,0,0);
          const display=layer(W,H);
          display.drawImage(filtered.canvas,0,0,canvas.width,canvas.height,0,0,W,H);
          return display.getImageData(0,0,W,H);
        };
        const radii=[Math.fround(2.57),Math.fround(5.71),0];
        const refs=radii.map(b=>render(rawRef.canvas,b));
        const cells=radii.slice(0,2).map(b=>{
          const image=render(canvas,b);
          return refs.map(reference=>w.semComputeQualityMetrics(image,reference,W,H));
        });
        return {official,params,radii,cells};
      });

      const [download]=await Promise.all([page.waitForEvent('download',{timeout:10000}),click('btn-save')]);
      await download.saveAs(path.join(folder,'image.bin'));
      const pending=page.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
      await page.locator('#instrument-submit').click();
      const {record}=await (await pending).json();
      fs.writeFileSync(path.join(folder,'submission.json'),JSON.stringify(record,null,2));
      console.log(id,record.evaluation.passed,record.upstream.steps.at(-1).state_snapshot);
    }
    for(const v of result.states){v.ms=v.clock-first.clock;delete v.clock}
    fs.writeFileSync(path.join(folder,'record.json'),JSON.stringify(result,null,2)+'\n');
    console.log(id,end.open,end.placed,end.text,end.enabled,end.credit,end.events);
  } catch(e){
    console.error(id,e.message.slice(0,600));
    await page.screenshot({path:path.join(folder,'failure.png')});
    throw e;
  } finally{await page.close()}
}
(async()=>{
  fs.mkdirSync(out,{recursive:true});
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BIN});
  try{
    for(const [i,order] of orders.entries()){
      for(const arm of order){
        if(fs.existsSync(path.join(out,'STOP')))return;
        await trial(browser,arm,i+1);
      }
    }
  } finally{await browser.close()}
})();
