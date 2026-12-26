// Progressive enhancement: retain the original SEI page initialization and history.
// Standard navigation remains available when JavaScript is disabled.
(() => {
// Delegated, so it also covers galleries loaded through in-page navigation.
if(window.Fancybox)Fancybox.bind('[data-fancybox="gallery"]',{});
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let pending=null,shown=location.pathname+location.search;
function eligible(a){
 if(!a||a.target||a.hasAttribute('download')||a.closest('.has-dropdown')&&a.getAttribute('href')==='#')return false;
 const href=a.getAttribute('href');if(!href||href.startsWith('#')||href.startsWith('mailto:')||href.startsWith('tel:'))return false;
 const u=new URL(a.href,location.href);return u.origin===location.origin&&!u.pathname.startsWith('/admin/')&&!u.pathname.startsWith('/static/')&&!u.pathname.startsWith('/media/');
}
function countUp(){
 if(reduced||!window.IntersectionObserver)return;
 const seen=new IntersectionObserver(items=>items.forEach(({isIntersecting,target:e})=>{
  if(!isIntersecting)return;seen.unobserve(e);
  const end=Number(e.textContent),from=Number(e.dataset.countFrom),began=performance.now();
  if(!Number.isFinite(end))return;
  (function step(now){const t=Math.min(1,Math.max(0,(now-began)/1400));e.textContent=Math.round(from+(end-from)*(1-(1-t)**3));if(t<1)requestAnimationFrame(step);})(began);
 }),{threshold:.6});
 document.querySelectorAll('[data-count-from]').forEach(e=>seen.observe(e));
}
function initMain(){
 countUp();
 document.querySelectorAll('#main-content [data-background]').forEach(e=>e.style.backgroundImage='url('+e.dataset.background+')');
 const configs=[
 ['.hero-slider-active-2 .swiper',{loop:true,speed:1000,autoplay:reduced?false:{delay:5500},pagination:{el:'.hero-slider-pagination-2',clickable:true}}],
 ['.camping-slider-active-2 .swiper',{slidesPerView:1,spaceBetween:30,breakpoints:{768:{slidesPerView:2},1200:{slidesPerView:3}},pagination:{el:'.camping-pagination-2',clickable:true}}],
 ['.completed-project-slider-active-2 .swiper',{slidesPerView:1,spaceBetween:30,breakpoints:{768:{slidesPerView:2}},pagination:{el:'.completed-project-pagination-2',clickable:true}}],
 ['.blog-slider-active .swiper',{slidesPerView:1,spaceBetween:30,breakpoints:{768:{slidesPerView:2},1200:{slidesPerView:3}},pagination:{el:'.blog-pagination',clickable:true}}]
 ];
 if(window.Swiper) for(const [sel,cfg] of configs){let e=document.querySelector(sel);if(e&&!e.swiper&&e.querySelectorAll('.swiper-slide').length)new Swiper(e,cfg);}
 if(window.AOS) AOS.refreshHard();
 if(window.PureCounter)new PureCounter();
}
async function navigate(url,push=true){
 if(pending)pending.abort();const controller=new AbortController();pending=controller;
 try{
  const response=await fetch(url,{signal:controller.signal,headers:{'X-Requested-With':'HPGT-Navigation'}});
  if(!response.ok)throw Error('Navigation failed');
  const page=new DOMParser().parseFromString(await response.text(),'text/html');
  const next=page.querySelector('#main-content');const current=document.querySelector('#main-content');if(!next||!current)throw Error('Missing page');
  current.querySelectorAll('.swiper').forEach(e=>{if(e.swiper)e.swiper.destroy(true,true)});
  document.dispatchEvent(new Event('hpgt:leave'));
  current.replaceWith(next);
  document.title=page.title;shown=new URL(response.url).pathname+new URL(response.url).search;
  if(push)history.pushState({hpgt:true},'',response.url);
  document.body.classList.remove('overflow-hidden');
  document.querySelectorAll('.off-canvas-menubar,.off-canvas-menubar-body').forEach(e=>e.classList.remove('active'));
  scrollTo(0,0);initMain();
  document.dispatchEvent(new Event('hpgt:page'));
  if(!reduced&&next.animate)next.animate([{opacity:0.55},{opacity:1}],{duration:220,easing:'ease-out'});
 }catch(e){if(e.name!=='AbortError')location.assign(url);}
 finally{if(pending===controller)pending=null;}
}
const header=document.querySelector('.header-section-2');
function updateSticky(){
 const stuck=header.classList.contains('is-stuck');
 if(!stuck&&scrollY>180){
  // Keep the space the header occupied, so the page does not jump.
  header.style.height=header.offsetHeight+'px';header.classList.add('is-stuck');
  if(searchForm)toggleSearch(false);
 }else if(stuck&&scrollY<=100){header.classList.remove('is-stuck');header.style.height='';}
}
const searchBtn=document.querySelector('.header-search-btn'),searchForm=document.querySelector('.header-search');
function toggleSearch(open){searchForm.classList.toggle('active',open);searchBtn.setAttribute('aria-expanded',open);if(open)searchForm.elements.q.focus();}
if(searchBtn&&searchForm){
 searchBtn.addEventListener('click',e=>{e.preventDefault();toggleSearch(!searchForm.classList.contains('active'));});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&searchForm.classList.contains('active')){toggleSearch(false);searchBtn.focus();}});
 document.addEventListener('click',e=>{if(!e.target.closest('.header-top'))toggleSearch(false);});
}
// Close a submenu once one of its links is chosen, and keep it closed until the pointer
// moves off the item: the header can shift under a still pointer when the page scrolls to the top.
document.querySelectorAll('.main-menu-3 .has-dropdown').forEach(item=>{
 const reopen=()=>item.classList.remove('menu-closed');
 item.querySelector('.sub-menu').addEventListener('click',e=>{const a=e.target.closest('a');if(a){item.classList.add('menu-closed');a.blur();}});
 ['pointerdown','focusin'].forEach(type=>item.addEventListener(type,reopen));
 document.addEventListener('pointermove',e=>{if(!item.contains(e.target))reopen();},{passive:true});
});
if(header){addEventListener('scroll',updateSticky,{passive:true});updateSticky();}
document.addEventListener('click',e=>{if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;const a=e.target.closest('a');if(eligible(a)){e.preventDefault();navigate(a.href);}});
// A jump within the page (#...) also fires popstate, but needs no loading.
addEventListener('popstate',()=>{if(location.pathname+location.search!==shown)navigate(location.href,false);});
})();
