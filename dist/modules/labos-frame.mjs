// Added by the local adapter. Never calls the upstream success-marking APIs.
import {edsCompositeCheck} from './instrument-audit.mjs';
const run = new URLSearchParams(location.search).get('skydive_run');
const events = [];
const documentId=crypto.randomUUID();
const started = performance.now();
let sealed = false;
const send = payload => parent.postMessage({source:'skydive-lab-frame',run,document_id:documentId,...payload}, location.origin);
// The upstream pages link to their own localhost landing page. Return to this
// deployment's workbench instead, including on project-path static hosting.
for(const link of document.querySelectorAll('a[href="http://localhost"],a[href="http://localhost/"]')){
  link.href=new URL('../instruments.html',import.meta.url).href;
  link.target='_top';
}
for (const type of ['click','change','pointerup','keydown']) {
  document.addEventListener(type, event => {
    if (sealed || !event.isTrusted || events.length >= 10000) return;
    const target = event.target;
    if (type === 'keydown' && (target?.type === 'password' || target?.type === 'email')) return;
    events.push({type,at_s:Math.round((performance.now()-started)/10)/100,
      target:target?.id || target?.tagName || 'unknown',
      x:Number.isFinite(event.clientX)?Math.round(event.clientX):null,
      y:Number.isFinite(event.clientY)?Math.round(event.clientY):null,
      key:type==='keydown' && event.key.length>1?event.key:undefined});
    send({type:'activity',count:events.length,event:events.at(-1),event_index:events.length-1});
  }, true);
}
const names = ['SEM_BENCHMARK','XRD_BENCHMARK','SPM_BENCHMARK','EDS_BENCHMARK'];
let notified = false;
const timer = setInterval(() => {
  const grader = names.find(name => window[name]?.finalize);
  if (grader && !notified) {notified=true;send({type:'ready',grader});clearInterval(timer);}
}, 250);
window.addEventListener('message', event => {
  if (event.source!==parent || event.origin!==location.origin || event.data?.run!==run || event.data?.type!=='submit') return;
  if (sealed) return;
  try {
    const grader = window[event.data.grader];
    if (!grader?.finalize) throw new Error('Original instrument checker has not loaded.');
    const upstream = JSON.parse(JSON.stringify(grader.finalize()));
    const adapterChecks=event.data.adapter_version==='eds-area-v1'?[edsCompositeCheck({
      title:document.getElementById('map-title')?.textContent,
      background:document.getElementById('map-div')?.style.backgroundImage,events})]:[];
    sealed = true;
    send({type:'result',upstream,adapter_checks:adapterChecks,events,elapsed_s:(performance.now()-started)/1000});
    const cover = document.createElement('div');
    cover.style.cssText='position:fixed;inset:0;z-index:2147483647;background:#14223855;display:grid;place-items:center;pointer-events:auto';
    const label=document.createElement('strong');label.textContent='Run submitted · Start a new run to continue';
    label.style.cssText='background:#fff;color:#142238;padding:22px;border-radius:8px;font:18px Arial';
    cover.append(label);document.body.append(cover);
  } catch (error) {send({type:'error',error:error.message});}
});
