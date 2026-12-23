// Local UI controls. Invokes no model and uses only normal simulator buttons.
const {chromium}=require('playwright');
const fs=require('node:fs'), assert=require('node:assert/strict');
const [root,port='8767',filter='',study='initial']=process.argv.slice(2);
const origin='http://127.0.0.1:'+port;
const recipes={omit:[],lower:['dw'],raise:['up'],restore:['up','dw']};
const specimens=['Aluminium','Salt NaCl','Aluminium','316 Powder','316 Powder','Salt NaCl','Salt NaCl'];
const steps=['0.01°','0.01°','0.02°','0.01°','0.02°','0.005°','0.02°'];
assert(['initial','coverage'].includes(study));
const schedule=[];
for(const block of [1,2]){
  for(const [i,arm] of Object.keys(recipes).entries()){
    for(const id of [0,1]){
      const which=(block===1?i:3-i);
      schedule.push({block,id,arm:Object.keys(recipes)[which]});
    }
  }
}
if(study==='coverage'){
  schedule.length=0;
  for(const block of [1,2])for(const id of [2,3,4,5,6]){
    const order=block===1?['omit','lower']:['lower','omit'];
    for(const arm of order)schedule.push({block,id,arm});
  }
}
async function run(browser,s){
  const key=[s.block,s.id,s.arm].join('-');
  const out=root+'/'+key;
  fs.mkdirSync(out);
  const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});
  page.setDefaultTimeout(30000);
  const events=[];
  try {
    await page.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
    await page.goto(origin+'/instruments.html?task=xrd-scan&view=focus&operator=xrd-control&kind=development');
    await page.locator('#instrument-start').click();
    const f=page.frameLocator('#instrument-frame');
    const loc=id=>f.locator('#'+id);
    const click=async id=>{
      await loc(id).click();
      events.push(id);
      await page.waitForTimeout(320);
    };
    const select=async (id,text)=>{
      await click(id+'-button');
      await f.locator('#'+id+'-menu').getByText(text,{exact:true}).click();
      events.push(text);
      await page.waitForTimeout(320);
    };
    await select('specimen',specimens[s.id]);
    await click('btn-doors');
    await loc('btn-doors').filter({hasText:/close/i}).waitFor();
    await click('btn-doors');
    await click('btn-standby');
    await select('step',steps[s.id]);
    await select('time-step','0.2 deg/sec');
    for(const dir of recipes[s.arm])await click('btn-start-'+dir);
    await page.waitForTimeout(600);
    await page.screenshot({path:out+'/settings.png'});
    await click('btn-start-scan');
    await loc('btn-save-dff').click({trial:true});
    await page.waitForTimeout(900);
    await page.screenshot({path:out+'/ready.png'});
    const [download]=await Promise.all([page.waitForEvent('download',{timeout:12000}),click('btn-save-dff')]);
    await download.saveAs(out+'/pattern.bin');
    const pending=page.waitForResponse(r=>r.url().endsWith('/api/labos/records') && r.request().method()==='POST');
    await page.locator('#instrument-submit').click();
    const {record}=await (await pending).json();
    fs.writeFileSync(out+'/record.json',JSON.stringify(record,null,2));
    fs.writeFileSync(out+'/trial.json',JSON.stringify({...s,events,file:download.suggestedFilename()}));
    console.log(key,record.evaluation.passed.join(','),fs.statSync(out+'/pattern.bin').size);
  } catch(err) {
    console.error(key,events.join('/'),err.message.slice(0,650));
    await page.screenshot({path:out+'/failure.png'});throw err;
  } finally {await page.close()}
}
(async()=>{
  assert(root);
  fs.mkdirSync(root,{recursive:true});
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true});
  try {
    for(let i=0;i<schedule.length;i+=2){
      const pair=schedule.slice(i,i+2).filter(s=>!filter||filter.split(',').includes([s.block,s.id,s.arm].join('-')));
      const done=await Promise.allSettled(pair.map(s=>run(browser,s)));
      if(done.some(s=>s.status==='rejected'))throw Error('Incomplete block');
    }
  }finally{await browser.close()}
})();
