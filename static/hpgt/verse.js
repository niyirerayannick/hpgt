// Daily verse: photo preview and sharing. Delegated, so it also works after in-page navigation.
(() => {
const files={};
const box=()=>document.querySelector('[data-verse]');
const part=name=>box().querySelector('[data-verse-'+name+']');
function message(){return '“'+part('text').textContent.trim().replace(/^“([^”]*)”$/,'$1')+'”\n'+part('ref').textContent.trim()+'\n\n'+box().dataset.link;}
function say(text){part('status').textContent=text;}
async function show(size){
 const {day,link}=box().dataset,url=new URL(link).pathname+size+'.jpg',name='hpgt-verse-'+day+'-'+size+'.jpg';
 box().dataset.size=size;
 box().querySelectorAll('[data-verse-size]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.verseSize===size));
 part('photo').src=url;part('photo').className='is-'+size;
 Object.assign(part('download'),{href:url,download:name});
 part('send').hidden=true;
 // Made ready now: phones only open the share list directly after a tap.
 try{
  if(!files[url]){const r=await fetch(url);if(!r.ok)throw Error();files[url]=new File([await r.blob()],name,{type:'image/jpeg'});}
  if(box()&&box().dataset.size===size&&box().dataset.day===day)part('send').hidden=!(navigator.canShare&&navigator.canShare({files:[files[url]]}));
 }catch(e){if(box())say('The photo could not be prepared. Please try again.');}
}
document.addEventListener('click',async e=>{
 const button=e.target.closest('[data-verse] button');
 if(e.target.matches('.verse-dialog')){e.target.close();return;}
 if(!button)return;const data=button.dataset;
 if('verseOpen' in data){
  const text=encodeURIComponent(message());
  part('whatsapp').href='https://wa.me/?text='+text;
  part('facebook').href='https://www.facebook.com/sharer/sharer.php?u='+encodeURIComponent(box().dataset.link);
  say('');show('square');box().querySelector('dialog').showModal();
 }else if('verseClose' in data)box().querySelector('dialog').close();
 else if('verseSize' in data){say('');show(data.verseSize);}
 else if('verseCopy' in data){
  try{await navigator.clipboard.writeText(message());say('Text copied. You can paste it with your photo.');}
  catch(err){say('Copying is not available in this browser.');}
 }else if('verseSend' in data){
  const file=files[new URL(box().dataset.link).pathname+box().dataset.size+'.jpg'];
  try{await navigator.share({files:[file],text:message()});}
  catch(err){if(err.name!=='AbortError')say('This browser could not share the photo. Please download it instead.');}
 }
});
// Months open in place, so the reader stays at the list. Runs before the page navigation.
document.addEventListener('click',async e=>{
 const link=e.target.closest('[data-verse-month]');
 if(!link||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
 e.preventDefault();
 const old=link.closest('[data-verse-archive]'),within=link.parentElement.className;
 old.setAttribute('aria-busy','true');
 try{
  const r=await fetch(link.href);if(!r.ok)throw Error();
  const next=new DOMParser().parseFromString(await r.text(),'text/html').querySelector('[data-verse-archive]');
  if(!next)throw Error();
  if(!old.isConnected)return;
  old.replaceWith(next);history.replaceState(history.state,'',link.href);
  const current=next.querySelector('.'+within+' [aria-current]');if(current)current.focus({preventScroll:true});
 }catch(err){location.assign(link.href);}
},true);
})();
