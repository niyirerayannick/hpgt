// Organizational chart: connector lines and the unit popup.
// The popup is a Bootstrap modal, which handles Escape, focus and scroll locking.
(() => {
const NS='http://www.w3.org/2000/svg',phone=matchMedia('(max-width: 767px)');
let watcher=null,seen=null,opener=null,closing=false,next=null;
const shape=(tag,attrs,parent)=>{const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);parent.append(e);return e;};
// offset* ignores the entrance animation, unlike getBoundingClientRect.
const box=e=>{const x=e.offsetLeft,y=e.offsetTop,w=e.offsetWidth,h=e.offsetHeight;return {x,y,w,h,right:x+w,bottom:y+h,cx:x+w/2};};

function draw(chart){
 const svg=chart.querySelector('.org-lines');svg.replaceChildren();chart.querySelectorAll('.org-label').forEach(e=>e.remove());
 const small=phone.matches,head=small?0:48,bend=small?26:40;
 svg.setAttribute('viewBox',`0 0 ${chart.clientWidth} ${chart.clientHeight}`);
 const middle=chart.clientWidth/2,cards=new Map([...chart.querySelectorAll('.org-card')].map(e=>[e.dataset.unit,box(e)]));
 const links=[...chart.querySelectorAll('.org-relationships li')].map(e=>({...e.dataset,dashed:'dashed' in e.dataset,a:cards.get(e.dataset.from),b:cards.get(e.dataset.to)})).filter(l=>l.a&&l.b);
 // Lines that meet the same side of a box share it out evenly.
 const sides=new Map(),meet=(link,at,other)=>{const key=[at.x,at.y,other.cx>at.cx];const k=key.join();if(!sides.has(k))sides.set(k,[]);sides.get(k).push({link,at,other});};
 for(const l of links){
  const {a,b}=l;
  if(Math.abs(a.cx-b.cx)<30)l.way='down';
  else if(Math.min(a.bottom,b.bottom)-Math.max(a.y,b.y)>30)l.way='across';
  else l.way=Math.abs(a.cx-middle)<30?'drop':'side';
  if(l.way==='drop')meet(l,a,b);else if(l.way!=='down')meet(l,b,a);
 }
 for(const list of sides.values()){
  list.sort((m,n)=>m.other.y-n.other.y);
  list.forEach((m,i)=>{m.link.port=m.at.y+head+(m.at.h-head)*(i+.5)/list.length;});
 }
 links.forEach((l,i)=>{
  const {a,b}=l,rightward=b.cx>a.cx;let points,label;
  if(l.way==='down'){
   const down=b.y>a.y,from=down?a.bottom:a.y,to=down?b.y:b.bottom;
   points=[[a.cx,from],[b.cx,to]];label=[a.cx+(small?7:10),(from+to)/2,'is-beside',a.w/2+(small?0:10)];
  }else if(l.way==='across'){
   const y=Math.min(Math.max(l.port,a.y+20),a.bottom-20),from=rightward?a.right:a.x,to=rightward?b.x:b.right;
   points=[[from,y],[to,y]];label=[(from+to)/2,y-4,'',Math.abs(to-from)-(small?2:8)];
  }else if(l.way==='side'){
   const from=b.y>a.y?a.bottom:a.y,to=rightward?b.x:b.right;
   points=[[a.cx,from],[a.cx,l.port],[to,l.port]];label=small&&b.y<a.y?[(a.cx+to)/2,l.port+4,'is-under',Math.abs(to-a.cx)-6]:[(a.cx+to)/2,l.port-4,'',Math.abs(to-a.cx)-(small?4:12)];
  }else{
   const from=rightward?a.right:a.x,turn=(from+(rightward?b.x:b.right))/2,down=b.y>a.y,end=down?b.y:b.bottom,gap=end+(down?-bend:bend);
   points=[[from,l.port],[turn,l.port],[turn,gap],[b.cx,gap],[b.cx,end]];label=[(turn+b.cx)/2,gap-4,'',Math.abs(b.cx-turn)];
  }
  const group=shape('g',{class:'org-line'+(l.dashed?' is-dashed':''),'data-from':l.from,'data-to':l.to,style:`--turn:${i}`},svg);
  shape('path',{d:'M'+points.map(p=>p.join(' ')).join('L'),...(l.dashed?{}:{pathLength:1})},group);
  // A light that travels along the line on phones and tablets.
  shape('path',{class:'org-pulse',d:'M'+points.map(p=>p.join(' ')).join('L'),pathLength:100},group);
  if(l.type!=='part_of'){
   const [x,y]=points.at(-1),[px,py]=points.at(-2),turn=Math.atan2(y-py,x-px)*180/Math.PI;
   shape('polygon',{points:'0,0 -10,-5 -10,5',transform:`translate(${x} ${y}) rotate(${turn}) scale(${small?.7:1})`},group);
  }
  const text=document.createElement('span');text.className='org-label '+label[2];text.textContent=l.label.replace(/Art\. /g,'Art.\u00a0');text.setAttribute('aria-hidden','true');
  text.dataset.from=l.from;text.dataset.to=l.to;
  Object.assign(text.style,{left:label[0]+'px',top:label[1]+'px'});text.style.setProperty('--turn',i);if(label[3])text.style.maxWidth=label[3]+'px';
  chart.append(text);
 });
}
function focusOn(chart,unit){
 chart.classList.toggle('has-focus',!!unit);
 chart.querySelectorAll('.org-line,.org-label').forEach(e=>e.classList.toggle('is-on',e.dataset.from===unit||e.dataset.to===unit));
}
function start(){
 watcher?.disconnect();seen?.disconnect();
 const chart=document.getElementById('org-chart');if(!chart)return;
 watcher=new ResizeObserver(()=>draw(chart));watcher.observe(chart);
 document.fonts?.ready.then(()=>draw(chart));
 chart.classList.add('is-ready');
 seen=new IntersectionObserver(items=>items.forEach(i=>{if(i.isIntersecting){i.target.classList.add('is-in');seen.unobserve(i.target);if(i.target===chart)setTimeout(()=>chart.classList.add('is-drawn'),4000);}}),{threshold:.08});
 [chart,...chart.querySelectorAll('.org-card')].forEach(e=>seen.observe(e));
 for(const [on,off] of [['pointerover','pointerout'],['focusin','focusout']]){
  chart.addEventListener(on,e=>{const card=e.target.closest('.org-card');if(card)focusOn(chart,card.dataset.unit);});
  chart.addEventListener(off,()=>focusOn(chart,null));
 }
}
function show(slug,button){
 // Bootstrap ignores a request to open while the popup is still closing.
 if(closing){next=[slug,button];return;}
 const source=document.getElementById('org-'+slug),modal=document.getElementById('org-modal');if(!source||!modal)return;
 const body=modal.querySelector('.modal-body');body.replaceChildren(source.content.cloneNode(true));body.scrollTop=0;
 if(modal.classList.contains('show')){body.querySelector('h2').focus();return;}
 opener=button;bootstrap.Modal.getOrCreateInstance(modal).show();
}
document.addEventListener('click',e=>{
 const button=e.target.closest('[data-org]');if(button)show(button.dataset.org,button);
});
document.addEventListener('hide.bs.modal',e=>{if(e.target.id==='org-modal')closing=true;});
document.addEventListener('hidden.bs.modal',e=>{
 if(e.target.id!=='org-modal')return;
 closing=false;if(opener?.isConnected)opener.focus();opener=null;
 if(next){const wanted=next;next=null;show(...wanted);}
});
// Leaving through the browser's Back button while the popup is open.
document.addEventListener('hpgt:leave',()=>{
 closing=false;next=null;
 const modal=document.getElementById('org-modal'),instance=modal&&bootstrap.Modal.getInstance(modal);if(!instance)return;
 instance.dispose();document.querySelectorAll('.modal-backdrop').forEach(e=>e.remove());
 document.body.classList.remove('modal-open');for(const name of ['overflow','padding-right'])document.body.style.removeProperty(name);
});
document.addEventListener('hpgt:page',start);
start();
})();
