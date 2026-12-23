import {t} from './i18n.mjs';
const dialog=document.getElementById('workbench-dialog'),frame=document.getElementById('workbench-frame');
let returnFocus;
function hasUnsavedInstrumentRun(){try{const d=frame.contentDocument;return !!(d?.body.classList.contains('instrument-running')&&d.getElementById('instrument-export')?.disabled);}catch{return false;}}
function closeWorkbench(){if(hasUnsavedInstrumentRun()&&!confirm(t('Close this unfinished run? Submit and export it first to keep a record.')))return;if(dialog.open)dialog.close();frame.removeAttribute('src');document.body.classList.remove('workbench-open');returnFocus?.focus();}
document.addEventListener('click',event=>{
 const link=event.target.closest('a[data-workbench]');if(!link||event.ctrlKey||event.metaKey||event.shiftKey)return;
 event.preventDefault();returnFocus=link;const url=new URL(link.href);url.searchParams.set('embed','1');
 document.getElementById('workbench-dialog-title').textContent=t(link.dataset.title||'Task workbench');
 document.getElementById('workbench-full').href=link.href;frame.src=url.href;frame.title=t(link.dataset.title||'Task workbench');
 dialog.showModal();document.body.classList.add('workbench-open');
});
document.getElementById('workbench-close').onclick=closeWorkbench;
dialog.addEventListener('cancel',event=>{event.preventDefault();closeWorkbench();});
dialog.addEventListener('click',event=>{if(event.target===dialog)closeWorkbench();});
const families={xrd:['X-ray diffraction','Prepare the instrument and acquire a diffraction pattern.'],eds:['Energy-dispersive spectroscopy','Read point spectra and explore elemental maps.'],sem:['Scanning electron microscopy','Prepare the chamber and acquire an electron micrograph.'],spm:['Scanning probe microscopy','Set up and scan with an atomic force microscope.']};
try{
 const catalog=await(await fetch('./instruments.json')).json();const grid=document.getElementById('landing-instruments');
 for(const [id,[title,description]] of Object.entries(families)){
  const box=document.createElement('article');box.className='instrument-family';
  const code=document.createElement('span');code.className='family-code';code.textContent=id.toUpperCase();
  const heading=document.createElement('h3');heading.textContent=title;const intro=document.createElement('p');intro.textContent=description;
  const links=document.createElement('div');links.className='family-workflows';
  for(const task of catalog.tasks.filter(x=>x.instrument===id)){
   const a=document.createElement('a');a.href=`./instruments.html?task=${task.id}`;a.dataset.workbench='';a.dataset.title=task.name;
   const name=document.createElement('strong');name.textContent=task.name;const count=document.createElement('small');count.textContent=`${task.required.length} checks · Ready to run`;a.append(name,count);links.append(a);
  }
  box.append(code,heading,intro,links);grid.append(box);
 }
}catch(error){document.getElementById('landing-instruments').textContent='Instrument directory unavailable. Reload to try again.';}
// Stop off-screen previews without forcing playback or fighting a user's pause.
const observer=new IntersectionObserver(entries=>{for(const e of entries)if(!e.isIntersecting)e.target.pause();},{threshold:.05});
document.querySelectorAll('video').forEach(video=>observer.observe(video));
