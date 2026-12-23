// Reproduce the chamber timing, retry and submission runs on local LabOSBench.
const {chromium}=require('playwright');
const fs=require('node:fs'),path=require('node:path');
const [out,port='8767',study='trials',filter='']=process.argv.slice(2);
const armsByStudy={trials:['early','wait','single'],repeat:['early','late'],full:['wait','early','retry','voltage']};
if(!armsByStudy[study])throw Error('Choose trials, repeat or full');
const origin='http://127.0.0.1:'+port;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function trial(browser,arm,block){
  const id=block+'-'+arm;
  const folder=path.join(out,id);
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
    await pause(arm==='late'?6400:1900);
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
    const normal=['wait','voltage'].includes(arm);
    if(normal){
      await frame.locator('#btn-chamber').filter({hasText:/^CLOSE$/}).waitFor({timeout:10000});
    }
    const delay=normal?350:350-(performance.now()-start);
    if(delay>0)await pause(delay);
    const before=await state('before');
    if(arm!=='single'&&before.enabled)await chamber.click();
    await state('after');
    await snap('after');
    if(study!=='trials'){
      await pause(Math.max(0,8000-(performance.now()-start)));
      const retry=await state('retry');
      if(study==='repeat')await snap('retry');
      if((arm==='retry'||study==='repeat') && retry.enabled && retry.text==='CLOSE')await chamber.click();
      await state('result');
      if(study==='repeat')await snap('result');
    }
    await pause(Math.max(0,(study==='trials'?12000:14000)-(performance.now()-start)));
    const end=await state('end');
    await snap('end');
    if(study==='full'){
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
      await slider('acc-volt',arm==='voltage'?0.50:0.25);
      await slider('slider-contrast',0.65);
      await slider('slider-focus-c',0.65);
      await click('btn-scan1');
      await pause(2300);
      await snap('scan');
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
    for(const block of (study==='repeat'?[1,2,3]:[1,2])){
      const arms=armsByStudy[study].slice();
      for(const arm of block!==2?arms:arms.reverse()){
        if(fs.existsSync(path.join(out,'STOP')))return;
        if(!filter||filter.split(',').includes(block+'-'+arm))await trial(browser,arm,block);
      }
    }
  } finally{await browser.close()}
})();

