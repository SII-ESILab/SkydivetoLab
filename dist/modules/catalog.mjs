const grid = document.getElementById('project-grid');
let projects = [];
const el = (tag, text, cls) => {const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n;};
function link(label, href) {const a=el('a',label,'text-link');a.href=href;return a;}
function render(filter='all') {
  const shown=projects.filter(p=>filter==='all'||p.status===filter||(filter==='native'&&p.status==='ported'));
  grid.replaceChildren(...shown.map(p=>{
    const card=el('article','','project-card');
    card.append(el('span',p.category,'project-category'),el('h3',p.name),el('span',p.status_label,`project-status ${p.status}`),el('p',p.description));
    const tasks=el('p',p.tasks,'project-tasks');const scope=el('p',p.scope,'project-scope');
    const links=el('div','','project-links');if(p.demo)links.append(link('Open environment',p.demo));
    if(p.source)links.append(link('Source code',p.source));
    if(p.website!==p.source)links.append(link('Project website',p.website));
    card.append(tasks,scope,links);return card;
  }));
  document.getElementById('catalog-count').textContent=`${shown.length} ${shown.length===1?'project':'projects'}`;
  document.querySelectorAll('[data-filter]').forEach(b=>{b.classList.toggle('active',b.dataset.filter===filter);b.setAttribute('aria-pressed',String(b.dataset.filter===filter));});
}
try {
  const r=await fetch('./catalog.json');if(!r.ok)throw new Error('Catalog unavailable');
  projects=(await r.json()).projects;render();
  document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>render(b.dataset.filter));
} catch {grid.textContent='The project directory could not load. Reload the page to try again.';}
