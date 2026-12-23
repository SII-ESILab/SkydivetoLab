// Isolated, single-trial browser-experiment receiver. No model access or keys.
import http from 'node:http';
import path from 'node:path';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {LabSession,replay} from '../dist/modules/engine-registry.mjs';
const root=path.resolve(fileURLToPath(new URL('../dist/',import.meta.url)));
const config=JSON.parse(await readFile(process.argv[2],'utf8'));
if(!/^[a-zA-Z0-9_-]{8,100}$/.test(config.run_id)||!Number.isInteger(config.port)||config.port<1024||config.port>65535)throw Error('Invalid trial configuration');
const expected=new LabSession(config.task,config.seed).export(); // Validate before opening a port.
const output=path.resolve(config.output_dir);await mkdir(output,{recursive:true});
const mime={'.mjs':'text/javascript','.js':'text/javascript','.html':'text/html','.css':'text/css','.svg':'image/svg+xml','.json':'application/json','.jpg':'image/jpeg','.png':'image/png'};
let submitted=false,progressSteps=-1,writeQueue=Promise.resolve();
http.createServer(async(req,res)=>{
 const respond=(code,data)=>{res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 const url=new URL(req.url,'http://localhost');
 if(req.method==='POST'&&url.pathname==='/api/browser-eval/'+config.run_id){
  if(req.headers.origin!==`http://127.0.0.1:${config.port}`){respond(403,{error:'origin'});return;}
  let size=0,parts=[];
  try{
   for await(const chunk of req){size+=chunk.length;if(size>524288)throw Error('size');parts.push(chunk);}
   const run=JSON.parse(Buffer.concat(parts).toString());
   if(run.schema!==expected.schema||run.version!==expected.version||run.task!==config.task||run.seed!==config.seed)throw Error('identity');
   const verified=replay(run);
   // Ignore client-provided identity/assistance/type. Trial metadata is server-owned.
   run.metadata={...config.metadata,elapsed_wall_s:run.metadata?.elapsed_wall_s??null};
   const write=writeQueue.then(async()=>{
    if(submitted)throw Error('already submitted');
    if(verified.steps>=progressSteps){progressSteps=verified.steps;await writeFile(path.join(output,'progress.json'),JSON.stringify(run,null,2)+'\n');}
    if(verified.sealed){
     const record={...run,run_id:config.run_id,trial_revision:config.task==='serial-flex'?'browser-serial-flex-v1':config.task==='calibration'?'browser-calibration-v1':config.task==='serial'?'browser-serial-v2':'browser-experiments-v1',verification:{...verified,receiver:'independent-engine-replay-v1'}};
     await writeFile(path.join(output,'record.json'),JSON.stringify(record,null,2)+'\n');
     submitted=true;
    }
   });
   writeQueue=write.catch(()=>{});
   await write;
   respond(200,{received:true,sealed:verified.sealed});
  }catch{respond(400,{error:'invalid run or replay mismatch'});}
  return;
 }
 if(req.method!=='GET'||url.pathname.startsWith('/api/')){respond(404,{error:'not found'});return;}
 let file;
 try{file=path.resolve(root,'.'+decodeURIComponent(url.pathname==='/'?'/sandbox.html':url.pathname));}
 catch{respond(400,{error:'path'});return;}
 if(!file.startsWith(root+path.sep)){respond(403,{error:'path'});return;}
 try{const data=await readFile(file);res.writeHead(200,{'Content-Type':mime[path.extname(file)]||'application/octet-stream','Cache-Control':'no-store'});res.end(data);}
 catch{respond(404,{error:'not found'});}
}).listen(config.port,'127.0.0.1',()=>console.log('Browser evaluation ready on loopback port '+config.port));
