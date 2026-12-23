// Run with a local LabOSBench bridge. Read checker flags only to document transitions.
const {chromium}=require('playwright');
const fs=require('node:fs'), assert=require('node:assert/strict');
const root=process.argv[2], port=Number(process.argv[3]||8767);
const cases={
  'point-covered':['S1','S2','S3'],
  'point-covered-finish':['S1','S2','S3','S4'],
  'area-gap':['S6'],
  'area-label-covered':['S3','S6'],
  'area-covered':['S3','S5'],
  'area-finish':['S3','S5','S6','A1']
};
if(!root)throw Error('Specify an output directory for local control records');
fs.mkdirSync(root,{recursive:true});
async function run(browser,mode){
  const point=mode.startsWith('point'), task=point?'eds-point':'eds-area-maps', steps=[];
  const page=await browser.newPage({viewport:{width:1280,height:900}});
  page.setDefaultTimeout(12000);
  try{
    await page.route('**/*',r=>r.request().url().startsWith('http://127.0.0.1:'+port+'/')?r.continue():r.abort());
    await page.goto('http://127.0.0.1:'+port+'/instruments.html?task='+task+'&view=focus&operator=eds-control&kind=development');
    await page.locator('#instrument-start').click();
    const f=page.frameLocator('#instrument-frame'),loc=id=>f.locator('#'+id);
    async function state(note){
      const result=await loc('modal-area').evaluate(el=>{
        const get=id=>el.ownerDocument.getElementById(id);
        const check=el.ownerDocument.defaultView.EDS_BENCHMARK.episode._subtask_map;
        return {s6:check.S6.success,s4:check.S4.success,semiEnabled:!get('btn-semiquant').disabled,compositeEnabled:!get('btn-composite').disabled,table:get('minimaps-div').style.backgroundImage,clicks:el.ownerDocument.defaultView.controlClicks};
      });
      steps.push({note,...result});
    }
    async function click(id){
      await loc(id).click();await page.waitForTimeout(400);await state(id);
    }
    async function covered(id){
      const b=await loc(id).boundingBox();await page.mouse.click(b.x+b.width/2,b.y+b.height/2);
      await page.screenshot({path:root+'/'+mode+'-overlay.png'});
      await state('covered-'+id);assert.equal(steps.at(-1).clicks.at(-1).id,'modal-area');
    }
    await loc('point-btn').waitFor();
    await loc('modal-area').evaluate(el=>{
      let d=el.ownerDocument;d.defaultView.controlClicks=[];
      d.addEventListener('click',e=>d.defaultView.controlClicks.push({id:e.target.id||e.target.tagName,si:(e.target.innerText||e.target.value||e.target.id||'').toLowerCase().includes('si'),trusted:e.isTrusted}),true);
    });
    await click(point?'point-btn':'area-btn');
    if(point) await click('micrograph-canvas');
    else await click('close-area');
    if(mode==='area-gap'){
      await loc('btn-label').click({trial:true});
      await page.waitForTimeout(1650);
      const a=await loc('btn-label').boundingBox(), b=await loc('btn-semiquant').boundingBox();
      await page.mouse.click(a.x+a.width/2,(a.y+a.height+b.y)/2);
      await state('gap');
      assert.equal(steps.at(-1).clicks.at(-1).id,'buttons-div');
    }else {
      await click('btn-label');
      if(mode==='area-label-covered')await covered('btn-maps');
      if(point&&mode.includes('covered')) await covered('btn-semiquant');
      await click('close-area');
      if(!point && mode!=='area-label-covered'){
        await click('btn-maps');
        if(mode.includes('covered'))await covered('btn-elements');
        if(mode.endsWith('finish')){
          await click('close-area'); await click('btn-elements'); await click('btn-composite');
        }
      }else if(mode.endsWith('finish')) await click('btn-semiquant');
    }
    await page.screenshot({path:root+'/'+mode+'.png'});
    const response=page.waitForResponse(r=>r.url().endsWith('/api/labos/records')&&r.request().method()==='POST');
    await page.locator('#instrument-submit').click();
    const {record}=await (await response).json();
    fs.writeFileSync(root+'/'+mode+'.json',JSON.stringify({mode,steps,record},null,2));
    assert.deepEqual(record.evaluation.passed,cases[mode]);
    assert.equal(record.evaluation.success,mode.endsWith('finish'));
    assert.ok(steps.at(-1).clicks.every(c=>c.trusted));
    if(point)assert.equal(steps.at(-1).table.includes('semiquant_'),mode.endsWith('finish'));
    if(mode==='area-gap'||mode==='area-label-covered'){
      const index=steps.findIndex(s=>s.note==='gap'||s.note==='covered-btn-maps');
      assert.equal(steps[index-1].s6,false);
      assert.equal(steps[index].s6,true);
      assert.equal(steps[index].clicks.at(-1).si,true);
    }
    console.log(mode,record.evaluation.passed);
  } catch(e){await page.screenshot({path:root+'/error-'+mode+'.png'});throw e} finally{await page.close()}
}
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true});
  try{for(const mode of Object.keys(cases))await run(b,mode)}finally{await b.close()}
})();
