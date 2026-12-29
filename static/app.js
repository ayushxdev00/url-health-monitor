const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const KEY='pulsecheck.monitors.v1';
const load=()=>{try{return JSON.parse(localStorage.getItem(KEY)||'[]')}catch{return []}};
const save=items=>localStorage.setItem(KEY,JSON.stringify(items));
const time=ts=>ts?new Date(ts*1000).toLocaleString():'Not checked yet';
let items=load();
function render(){
  $('#total').textContent=items.length;
  $('#up').textContent=items.filter(x=>x.status==='up').length;
  $('#down').textContent=items.filter(x=>x.status==='down').length;
  $('#list').innerHTML=items.length?items.map(x=>`<div class="item"><i class="dot ${x.status}"></i><div class="endpoint"><strong>${esc(x.url)}</strong><small>${x.last_checked?`Last checked ${esc(time(x.last_checked))} · ${x.latency_ms??'—'} ms · ${x.status_code??'No response'}`:'Waiting for first check'}${x.error?' · '+esc(x.error):''}</small></div><span class="state ${x.status}">${x.status.toUpperCase()}</span><div class="actions"><button data-check="${x.id}">Check ↻</button><button class="remove" data-delete="${x.id}">×</button></div></div>`).join(''):'<div class="empty">No endpoints yet. Add a URL to run your first check.</div>';
}
async function check(id){
  const item=items.find(x=>x.id===id);if(!item)return;
  $('#notice').textContent='Checking endpoint…';
  try{
    const response=await fetch('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:item.url})});
    const result=await response.json();if(!response.ok)throw Error(result.error||'Check failed');
    Object.assign(item,result,{last_checked:Date.now()/1000});save(items);render();$('#notice').textContent='';
  }catch(e){item.status='down';item.error=e.message;item.last_checked=Date.now()/1000;save(items);render();$('#notice').textContent=e.message}
}
$('#add').addEventListener('submit',async e=>{
  e.preventDefault();const b=e.submitter;b.disabled=true;$('#notice').textContent='';
  try{
    const parsed=new URL($('#url').value.trim());
    if(!['http:','https:'].includes(parsed.protocol))throw Error('Only HTTP and HTTPS URLs are supported');
    if(items.some(x=>x.url===parsed.href))throw Error('That URL is already being monitored');
    const item={id:crypto.randomUUID(),url:parsed.href,status:'pending',last_checked:null,latency_ms:null,status_code:null,error:null};
    items.unshift(item);save(items);$('#url').value='';render();await check(item.id);
  }catch(err){$('#notice').textContent=err.message}
  finally{b.disabled=false}
});
$('#list').addEventListener('click',async e=>{
  const c=e.target.closest('[data-check]'),d=e.target.closest('[data-delete]');
  if(c){c.disabled=true;await check(c.dataset.check);c.disabled=false}
  if(d){items=items.filter(x=>x.id!==d.dataset.delete);save(items);render()}
});
render();
