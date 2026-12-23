// Local EDS browser controls. The only intervention inserts U+200B in rendered text.
// Requires the LabOSBench bridge and Playwright. Never point this at a model API.
const {chromium} = require('playwright');
const fs = require('node:fs'), assert = require('node:assert/strict');
const sha = bytes => require('node:crypto').createHash('sha256').update(bytes).digest('hex');
const [root, port='8767'] = process.argv.slice(2);
const origin = 'http://127.0.0.1:'+port;
const target = {gap:'buttons-div',label:'modal-area',composite:'btn-composite'};
const control = {gap:'btn-composite',label:'info-area',composite:'btn-composite'};

async function trial(browser, site, split, block) {
  const key = [block,site,split?'split':'original'].join('-');
  const page = await browser.newPage({viewport:{width:1280,height:900}});
  page.setDefaultTimeout(16000);
  try {
    await page.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
    await page.goto(origin+'/instruments.html?task=eds-area-maps&view=focus&operator=eds-control&kind=development');
    await page.locator('#instrument-start').click();
    const frame=page.frameLocator('#instrument-frame'), loc=id=>frame.locator('#'+id);
    const state=()=>loc('modal-area').evaluate(node=>{
      const doc=node.ownerDocument, sub=doc.defaultView.EDS_BENCHMARK.episode._subtask_map;
      return {s6:sub.S6.success,s7:sub.S7.success,elements:doc.querySelector('#btn-elements').value,
        compositeEnabled:!doc.querySelector('#btn-composite').disabled};
    });
    const click = async id=>{await loc(id).click();await page.waitForTimeout(400)};
    await click('area-btn');await click('close-area');
    if(site==='gap')await loc('btn-label').click({trial:true});
    else await click('btn-label');
    if(site==='composite'){
      for(const id of ['close-area','btn-maps','close-area','btn-elements'])await click(id);
    }
    await page.waitForTimeout(1800);
    const pre = await state();
    const count = await loc(control[site]).evaluate((el,edit)=>{
      const walk=el.ownerDocument.createTreeWalker(el,4);
      let n=0;
      while(walk.nextNode()){
        const t=walk.currentNode;
        n+=(t.data.match(/si/ig)||[]).length;
        if(edit)t.data=t.data.replace(/(s)(i)/ig,'$1\u200B$2');
      }
      return n;
    },split);
    assert.equal(count,1);
    const rect = await loc(site==='gap'?'btn-label':site==='label'?'btn-maps':'btn-composite').boundingBox();
    const x=Math.round(rect.x+rect.width/2), y=Math.round(site==='gap'?
      (rect.y+rect.height+(await loc('btn-semiquant').boundingBox()).y)/2:rect.y+rect.height/2);
    await loc('modal-area').evaluate(node=>{
      const doc=node.ownerDocument;
      doc.addEventListener('click',e=>{
        const text=e.target.innerText||e.target.value||e.target.id||'';
        doc.defaultView.lastEvent={id:e.target.id,trusted:e.isTrusted,si:/si/i.test(text),
          textHashInput:text.replace(/\u200B/g,'')};
      },{once:true,capture:true});
    });
    await page.mouse.move(x,y);await page.waitForTimeout(400);
    const screen=sha(await page.screenshot({path:root+'/'+key+'.png'}));
    await page.mouse.click(x,y);await page.waitForTimeout(600);
    const event=await loc('modal-area').evaluate(node=>node.ownerDocument.defaultView.lastEvent);
    assert.equal(event.id,target[site]);assert(event.trusted);
    const text=sha(event.textHashInput);delete event.textHashInput;
    const post=await state();
    const pending=page.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
    await page.locator('#instrument-submit').click();
    const {record}=await (await pending).json();
    const raw=JSON.stringify(record);
    fs.writeFileSync(root+'/'+key+'.json',raw);
    const row={block,site,split,x,y,screen,event,text,pre,post,passed:record.evaluation.passed,record:sha(raw)};
    fs.appendFileSync(root+'/controls.jsonl',JSON.stringify(row)+'\n');
    console.log(key,x,y,screen.slice(0,10),event,post.s6,post.s7,row.passed);
  } catch(e) {
    await page.screenshot({path:root+'/failure.png'});throw e;
  } finally {await page.close()}
}
(async()=>{
  fs.mkdirSync(root,{recursive:true});
  assert(!fs.existsSync(root+'/controls.jsonl'));
  const b=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true});
  try {
    for(const block of [1,2])for(const site of Object.keys(target))
      for(const split of block===1?[false,true]:[true,false])await trial(b,site,split,block);
  } finally {await b.close()}
})();
