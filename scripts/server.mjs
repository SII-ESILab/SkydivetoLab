import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const root = path.resolve(fileURLToPath(new URL('../dist/', import.meta.url)));
const types = { '.html': 'text/html; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.woff': 'font/woff', '.woff2': 'font/woff2', '.webm': 'video/webm', '.mp4': 'video/mp4' };
http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  const port=url.pathname.startsWith('/api/unscrew/')?8793:url.pathname.startsWith('/api/transfer/')?8792:url.pathname.startsWith('/api/pipette/')?8770:url.pathname.startsWith('/api/ports/')?8769:url.pathname.startsWith('/api/labos/')||url.pathname.startsWith('/static/')?8767:/^\/api\/(state|export|frame\.png|action|reset)$/.test(url.pathname)?8766:null;
  if(port){
    if(!['GET','HEAD','POST'].includes(req.method)){res.writeHead(405).end();return;}
    if(req.method==='POST'&&req.headers.origin&&req.headers.origin!==`http://${req.headers.host}`){res.writeHead(403).end('Same-origin requests only');return;}
    const proxy=http.request({hostname:'127.0.0.1',port,path:req.url,method:req.method,headers:{'Content-Type':req.headers['content-type']||'application/json',...(req.headers['content-length']?{'Content-Length':req.headers['content-length']}:{}),'Origin':`http://127.0.0.1:${port}`}},upstream=>{res.writeHead(upstream.statusCode,upstream.headers);upstream.pipe(res);});
    proxy.on('error',()=>{if(!res.headersSent)res.writeHead(503,{'Content-Type':'application/json'});res.end(JSON.stringify({error:'Start the local environment bridge to use this task.'}));});req.pipe(proxy);return;
  }

  let name;
  try { name = decodeURIComponent(url.pathname); } catch { res.writeHead(400).end(); return; }
  const file = path.resolve(root, '.' + (name === '/' ? '/index.html' : name));
  if (!file.startsWith(root + path.sep)) { res.writeHead(403).end(); return; }
  try {
    const data = await readFile(file);
    res.writeHead(200, { 'Content-Type': types[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' }); res.end(data);
  } catch { res.writeHead(404).end('Not found'); }
}).listen(Number(process.env.PORT || 8765), '127.0.0.1', () => console.log(`SkydivetoLab: http://127.0.0.1:${process.env.PORT || 8765}`));
