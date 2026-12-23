import {t,getLanguage,setLanguage,translatePage} from './i18n.mjs';
const page=document.body.dataset.page||'home',home=page==='home';
const nav=[['home','Home'],['demos','Demos'],['tasks','Tasks'],['instruments','Instruments'],['results','Results'],['about','About']];
const target=id=>home?`#${id}`:`./index.html#${id}`;
const header=document.querySelector('[data-site-header]');
header.innerHTML=`<header class="site-header unified-header"><a class="wordmark" href="${target('home')}"><img src="./mark.svg" alt="" width="30" height="30"><span data-no-translate>SkydivetoLab</span></a><button class="nav-menu quiet" type="button" aria-label="Menu" aria-expanded="false" aria-controls="site-navigation"><svg viewBox="0 0 20 20" width="18" height="18" fill="none" aria-hidden="true"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg><span class="nav-menu-label">Menu</span></button><nav id="site-navigation" aria-label="Main navigation">${nav.map(([id,label])=>`<a href="${target(id)}" data-nav-section="${id}">${label}</a>`).join('')}</nav><div class="header-actions"><button id="site-language" class="quiet language-switch" type="button" data-no-translate></button><a class="github-button" href="https://github.com/SII-ESILab/SkydivetoLab" target="_blank" rel="noopener noreferrer" aria-label="GitHub repository"><img src="./media/github-mark.svg" width="18" height="18" alt=""><span>GitHub</span></a></div></header>`;
const menu=header.querySelector('.nav-menu');
function closeMenu(){menu.setAttribute('aria-expanded','false');header.querySelector('nav').classList.remove('is-open');}
menu.onclick=()=>{const open=menu.getAttribute('aria-expanded')!=='true';menu.setAttribute('aria-expanded',String(open));header.querySelector('nav').classList.toggle('is-open',open);};
header.querySelectorAll('nav a').forEach(a=>a.addEventListener('click',closeMenu));
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu();});
const button=document.getElementById('site-language');button.onclick=()=>setLanguage(getLanguage()==='en'?'zh':'en');
const names={robots:'Robot workbench',native:'Robot workbench',instruments:'Scientific instruments',sandbox:'Browser experiments'};
const crumb=document.querySelector('[data-breadcrumb]');if(crumb)crumb.innerHTML=`<a href="${target('tasks')}">All tasks</a><span>/</span><span>${names[page]||''}</span>`;
const footer=document.querySelector('[data-site-footer]');if(footer)footer.innerHTML=`<footer class="unified-footer"><a class="wordmark" href="${target('home')}"><span data-no-translate>SkydivetoLab</span></a><p>Skydive into the lab.</p><a href="${target('about')}">Benchmarks and sources</a><a href="https://github.com/SII-ESILab/SkydivetoLab">GitHub</a></footer>`;
const title=document.title;function update(){button.textContent=getLanguage()==='en'?'中文':'English';button.setAttribute('aria-label',getLanguage()==='en'?'切换为中文':'Switch to English');document.title=t(title);translatePage();}
window.addEventListener('languagechange',update);update();
if(new URL(location.href).searchParams.get('embed')==='1')document.body.classList.add('embedded-workbench');
if(home){
 let active;const sections=nav.map(([id])=>document.getElementById(id)).filter(Boolean);
 function sync(){let id='home';for(const section of sections)if(section.getBoundingClientRect().top<180)id=section.id;if(active===id)return;active=id;header.querySelectorAll('[data-nav-section]').forEach(a=>{if(a.dataset.navSection===id)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current');});}
 window.addEventListener('scroll',sync,{passive:true});sync();
}
