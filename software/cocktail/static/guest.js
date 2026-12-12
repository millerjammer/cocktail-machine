// Guest mobile UI: menu, ordering, live queue (Server-Sent Events).
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const GLASS = {Rocks:"🥃", Coupe:"🍸", Highball:"🥤", Flute:"🥂", Wine:"🍷", Copper:"🫖"};
let menu = [], snap = null, pendingDrink = null;
const qsName = new URLSearchParams(location.search).get("name");
if(qsName) localStorage.setItem("cm_name", qsName.slice(0,24));
let me = localStorage.getItem("cm_name") || "";
let orders = JSON.parse(localStorage.getItem("cm_orders") || "[]"); // [{id, token, drink}]

function toast(msg, err=false){const t=$("#toast");t.textContent=msg;t.className="toast show"+(err?" err":"");clearTimeout(t._h);t._h=setTimeout(()=>t.className="toast",3200);}
async function api(path, opts={}){
  const r = await fetch(path,{headers:{"Content-Type":"application/json"},...opts});
  const j = await r.json().catch(()=>({}));
  if(!r.ok) throw new Error(j.detail || r.statusText);
  return j;
}
function saveOrders(){localStorage.setItem("cm_orders",JSON.stringify(orders.slice(-10)));}
function glassIcon(g){for(const k in GLASS) if((g||"").startsWith(k)) return GLASS[k]; return "🍹";}
const FALLBACK_EMOJI = "🍹";
const icon = d => d.emoji || glassIcon(d.glass) || FALLBACK_EMOJI;
const qIcon = q => q.emoji || (menu.find(x=>x.id===q.drink_id)||{}).emoji || FALLBACK_EMOJI;
const topTxt = d => (d.top||[]).map(t=>`${t.ml} ml ${t.name}`).join(" + ");
function grad(d){const c=d.colors||["#ff6b8b","#e9c46a"];return `linear-gradient(160deg,${c[0]},${c[1]})`;}
const STAGE = {load:["🥂","Glass"], pour:["🍹","Pour"], mix:["🌀","Mix"], ready:["✅","Pickup"]};
const WHERE = {loaded:"Glass loaded — the turntable will carry it round", transit:"Moving to the next station",
  pour:"Pouring", mix:"Spin-mixing", to_pickup:"Finished — on its way to the front", pickup:"Ready at the front"};
function stageChips(q){
  const done = new Set(q.stages_done||[]); const st = [...(q.stages||["load","pour"]), "ready"];
  return `<div class="stages">${st.map(k=>{const [ic,lab]=STAGE[k]||["•",k];
    const cls = k==="ready" ? (q.status==="ready"?"cur":"") : done.has(k) ? "ok" : (q.station===k ? "cur" : "");
    return `<span class="stg ${cls}"><i>${ic}</i>${lab}</span>`;}).join('<span class="sep"></span>')}</div>`;
}
function fmtEta(s){if(!s) return "next up"; const m=Math.round(s/60); return m<1?"< 1 min":`~${m} min`;}
const CLIENT = localStorage.getItem("cm_client") || (()=>{const c=Math.random().toString(36).slice(2)+Date.now().toString(36); localStorage.setItem("cm_client",c); return c;})();
function renderWait(){
  const w=snap&&snap.wait, el=$("#waitbar"); if(!w||!el) return;
  const mineActive=orders.length;
  const line = w.queue_len||w.in_flight ? `⏱ Wait for a new order: <b>${fmtEta(w.eta_s)}</b> · ${w.queue_len} in line${w.in_flight?` · ${w.in_flight} being made`:""}` : "⏱ No wait right now. Order away!";
  const busy = w.busy && w.quick.length ? `<div class="small">Busy bar: quickest right now are ${w.quick.map(q=>`<b>${esc(q.name)}</b>`).join(", ")} ⚡</div>` : "";
  const lim = w.max_active_per_guest ? `<div class="small muted">Limit ${w.max_active_per_guest} drink${w.max_active_per_guest>1?"s":""} in the queue per guest${mineActive?` · you have ${mineActive}`:""}.</div>` : "";
  el.innerHTML=line+busy+lim; el.hidden=false; el.classList.toggle("busy",!!w.busy);
}

function renderMenu(){
  $("#menu").innerHTML = menu.map(d=>`
    <button class="card ${d.available?"":"na"}" data-id="${d.id}">
      <div class="orb" style="--g:${grad(d)}"><div class="glass">${icon(d)}</div></div>
      <h3>${esc(d.name)}</h3><p>${esc(d.description)}</p>
      <div class="meta">${d.available?`<span class="tag">${d.abv?d.abv+"% ABV":"0%"}</span><span class="tag">${d.method==="mix"?"🌀 spin-mixed":"built"}</span>${d.ice==="always"?`<span class="tag">🧊 ice in first</span>`:d.ice==="optional"?`<span class="tag">🧊 ice optional</span>`:""}`:`<span class="tag">${esc(d.reason)}</span>`}
      ${(d.top||[]).length?'<span class="tag fizz">🫧 topped</span>':""}${snap&&snap.wait&&snap.wait.busy&&snap.wait.quick.some(q=>q.id===d.id)?'<span class="tag quick">⚡ quick</span>':""}${(d.tags||[]).includes("mocktail")?'<span class="tag zero">zero-proof</span>':""}</div>
    </button>`).join("") || `<div class="empty">Menu loading…</div>`;
  document.querySelectorAll("#menu .card").forEach(el=>el.onclick=()=>openDrink(el.dataset.id));
}

let iceChoice = null;      // optional-ice drinks: true = cup comes with ice
function openDrink(id){
  const d = menu.find(x=>x.id===id); if(!d) return;
  iceChoice = d.ice==="optional" ? !!d.ice_default : null;
  const max = Math.max(...d.ingredients.map(i=>i.ml));
  $("#sheet").innerHTML = `<div class="grab"></div>
    <div class="orb" style="--g:${grad(d)}"><div class="glass">${icon(d)}</div></div>
    <h2 style="margin-top:6px">${esc(d.name)}</h2><p class="muted">${esc(d.description)}</p>
    <div id="icebox"></div>
    <ul class="ings" id="ingbox"></ul>
    <p class="small muted" id="totalml"></p>
    ${(d.top||[]).length?`<p class="note fizz">🫧 Topped by hand at pickup: <b>${esc(topTxt(d))}</b> (bubbles never go through the pumps)</p>`:""}
    ${d.garnish?`<p class="note">🌿 Garnish at pickup: ${esc(d.garnish)}</p>`:""}
    <p class="small muted">🥂 ${esc(d.glass||"")}${d.base?" · "+esc(d.base)+" base":""}${d.finish?" · "+esc(d.finish):""}${d.pour_seconds?` · pours in ~${d.pour_seconds}s`:""}</p>
    <p class="small muted">${(d.stages||[]).map(k=>(STAGE[k]||["",k]).join(" ")).join(" → ")} → ✅ pickup${d.method==="mix"?` · spin-mixed ${d.mix_s||10}s`:""}${d.ice==="always"?` · 🧊 put ~${d.ice_g} g ice in the cup first - we'll ask you to place your cup with ice at the load station`:""}</p>
    <button class="btn block" id="orderbtn" ${d.available?"":"disabled"}>${d.available?`Queue my ${esc(d.name)}`:esc(d.reason)}</button>`;
  $("#orderbtn").onclick = ()=>order(d);
  paintIce(d, grad(d), max);
  openSheet("sheet");
}
// optional ice: Ice / No ice toggle; with ice every amount shrinks (the ice takes up room) and the new ml are shown
function paintIce(d, g, max){
  const withIce = d.ice==="optional" && iceChoice;
  const ings = withIce ? d.ice_ingredients : d.ingredients;
  $("#ingbox").innerHTML = ings.map(i=>`<li><span class="bar" style="--c:${g};width:${Math.max(8,70*i.ml/max)}px;background:var(--c)"></span>${esc(i.name)}<span class="ml">${i.ml} ml</span></li>`).join("");
  $("#totalml").innerHTML = `Total <b>${withIce?d.ice_total_ml:d.total_ml} ml</b>${withIce?` · ${d.ice_reduction_pct}% less liquid to make room for ice`:""}`;
  if(d.ice==="optional"){
    const on = "background:var(--gold,#e9c46a);color:#111";
    $("#icebox").innerHTML = `<div class="row-gap" style="margin:8px 0"><button class="sbtn" id="iceyes" style="${iceChoice?on:""}">🧊 Ice</button><button class="sbtn" id="iceno" style="${iceChoice?"":on}">No ice</button></div>
      <p class="small muted">${iceChoice?`With ice: bring your cup with about ${d.ice_g} g of ice in it and put it at the load station.`:"No ice: an empty cup at the load station."}</p>`;
    $("#iceyes").onclick=()=>{iceChoice=true;paintIce(d,g,max);}; $("#iceno").onclick=()=>{iceChoice=false;paintIce(d,g,max);};
  } else if(d.ice==="always"){
    $("#icebox").innerHTML = `<p class="note">🧊 Served with ice - bring your cup with ice in it (about ${d.ice_g} g).</p>`;
  } else $("#icebox").innerHTML = "";
}
function openSheet(id){ $("#"+id).classList.add("open"); $(id==="sheet"?"#sheetbg":"#namebg").classList.add("open"); }
function closeSheets(){ document.querySelectorAll(".sheet,.sheet-bg").forEach(e=>e.classList.remove("open")); }
$("#sheetbg").onclick = closeSheets;

async function order(d){
  if(!me){ pendingDrink=d; closeSheets(); askName(); return; }
  const b=$("#orderbtn"); if(b){b.disabled=true;b.textContent="Sending…";}
  try{
    const o = await api("/api/orders",{method:"POST",body:JSON.stringify({name:me,drink_id:d.id,client:CLIENT,ice:d.ice==="optional"?iceChoice:null})});
    orders.push({id:o.id,token:o.token,drink:o.drink}); saveOrders();
    closeSheets(); toast(`🎉 ${o.drink}${o.ice?" (with ice)":""} is in the queue${o.position?` · #${o.position}, ${fmtEta(o.eta_s)}`:""}!${o.ice?" Get your cup with ice ready.":""}`); navigator.vibrate?.(30);
    renderTracker();
  }catch(e){ toast(e.message,true); if(b){b.disabled=false;b.textContent=`Queue my ${d.name}`;} }
}

function askName(){ $("#nameinput").value=me; openSheet("namesheet"); setTimeout(()=>$("#nameinput").focus(),300); }
$("#nameform").onsubmit = e=>{ e.preventDefault(); me=$("#nameinput").value.trim(); if(!me) return;
  localStorage.setItem("cm_name",me); closeSheets(); hello(); if(pendingDrink){const d=pendingDrink;pendingDrink=null;order(d);} };
function hello(){ $("#hello").innerHTML = me?`Hi ${esc(me)} · <a href="#" id="chg" style="color:var(--gold)">change</a>`:"Pick a drink, we'll pour it";
  const c=$("#chg"); if(c) c.onclick=e=>{e.preventDefault();askName();}; }

function myOrderView(o){
  const q = snap?.queue.find(x=>x.id===o.id);
  const r = snap?.recent.find(x=>x.id===o.id);
  if(q){
    if(q.status==="waiting_glass") return `<div class="track turn"><div class="row"><div class="big">🫵</div><div style="flex:1"><b>It's your turn, ${esc(me)}!</b><div class="small muted">${esc(q.message||(q.ice?"Place your cup with ice at the load station":"Place your cup at the load station"))}</div></div></div>
      <div style="height:10px"></div><button class="btn block ok" data-go="${o.id}">My glass is in place — Go!</button></div>`;
    if(q.status==="in_progress") return `<div class="track turn"><div class="row"><div class="big">${(STAGE[q.station]||["🔄"])[0]}</div><div style="flex:1"><b>${qIcon(q)} ${esc(q.drink)}: ${esc(WHERE[q.station]||"In progress")}</b><div class="small muted">${esc(q.message||"Hands off the turntable while it works.")}</div></div><b>${Math.round(q.progress*100)}%</b></div>${stageChips(q)}<div class="progress"><i style="width:${q.progress*100}%"></i></div></div>`;
    if(q.status==="ready"){ const d=menu.find(x=>x.id===q.drink_id)||{}; const fin=[(d.top||[]).length?`🫧 top with ${topTxt(d)}`:"", d.garnish?`🌿 ${d.garnish}`:""].filter(Boolean);
      return `<div class="track done pulse"><div class="row"><div class="big">${qIcon(q)}</div><div style="flex:1"><b>Your ${esc(q.drink)} is ready!</b><div class="small muted">${esc(q.message||"Take it from the front of the turntable.")}</div></div></div>${stageChips(q)}${fin.length?`<div class="finish">${fin.map(f=>`<div>${esc(f)}</div>`).join("")}<div class="small muted">at the garnish station next to the machine</div></div>`:""}</div>`; }
    const hereBtn = q.here ? `<div class="small good" style="margin-top:6px">✋ You're marked as here — you'll go ahead of anyone who hasn't arrived</div>`
      : `<div style="height:8px"></div><button class="btn block" data-go="${o.id}">✋ I'm here — serve me next</button><div class="small muted" style="margin-top:4px">Machine waiting on someone who hasn't come? Tap this and it serves whoever is here first.</div>`;
    return `<div class="track"><div class="row"><div class="big">#${q.position}</div><div style="flex:1"><b>${qIcon(q)} ${esc(q.drink)}${q.ice?" 🧊":""}</b><div class="small muted">In line · ${fmtEta(q.eta_s)}${q.expected_ml?" · "+Math.round(q.expected_ml)+" ml":""}${q.ice?" · bring your cup with ice":""}</div></div><button class="sbtn" data-cancel="${o.id}">Cancel</button></div>${hereBtn}</div>`;
  }
  if(r && Date.now()/1000 - (r.finished||0) < 180){
    if(r.status==="done") return `<div class="track done"><div class="row"><div class="big">${r.emoji||"✅"}</div><div style="flex:1"><b>${esc(r.drink)} is ready!</b><div class="small muted">${esc(r.message||"Enjoy!")}</div></div><button class="sbtn" data-dismiss="${o.id}">OK</button></div></div>`;
    return `<div class="track"><div class="row"><div class="big">⚠️</div><div style="flex:1"><b>${esc(r.drink)}: ${esc(r.status)}</b><div class="small muted">${esc(r.message||"")}</div></div><button class="sbtn" data-dismiss="${o.id}">OK</button></div></div>`;
  }
  return "";
}
let lastTurn = null;
function renderTracker(){
  if(!snap) return;
  const live = new Set([...snap.queue.map(q=>q.id), ...snap.recent.map(r=>r.id)]);
  const maxId = Math.max(0, ...live); orders = orders.filter(o=>live.has(o.id) || o.id > maxId); saveOrders();
  $("#tracker").innerHTML = orders.map(myOrderView).join("");
  const turn = orders.find(o=>snap.queue.find(q=>q.id===o.id&&q.status==="waiting_glass"));
  if(turn && lastTurn!==turn.id){ lastTurn=turn.id; navigator.vibrate?.([200,100,200]); }
  document.querySelectorAll("[data-go]").forEach(b=>b.onclick=async()=>{const o=orders.find(x=>x.id==b.dataset.go);
    try{await api(`/api/orders/${o.id}/go`,{method:"POST",body:JSON.stringify({token:o.token})}); b.disabled=true;b.textContent="Got it…";}catch(e){toast(e.message,true);} });
  document.querySelectorAll("[data-cancel]").forEach(b=>b.onclick=async()=>{const o=orders.find(x=>x.id==b.dataset.cancel);
    if(!confirm("Cancel this drink?")) return;
    try{await api(`/api/orders/${o.id}/cancel`,{method:"POST",body:JSON.stringify({token:o.token})}); orders=orders.filter(x=>x.id!==o.id); saveOrders(); toast("Cancelled");}catch(e){toast(e.message,true);} });
  document.querySelectorAll("[data-dismiss]").forEach(b=>b.onclick=()=>{orders=orders.filter(x=>x.id!=b.dataset.dismiss);saveOrders();renderTracker();});
}
function renderQueue(){
  const mine = new Set(orders.map(o=>o.id));
  $("#qcount").textContent = snap.queue.length?`(${snap.queue.length})`:"";
  $("#queue").innerHTML = snap.queue.map(q=>`<div class="qitem ${q.position===0&&q.status!=="queued"?"now":""} ${mine.has(q.id)?"mine":""}">
      <div class="n">${q.status==="queued"?q.position:q.status==="ready"?"✓":"▶"}</div><div><b>${esc(q.guest)}</b><div class="small muted">${qIcon(q)} ${esc(q.drink)}${q.ice?" 🧊 ice":""}</div></div>
      <div class="s">${q.status==="in_progress"?esc((STAGE[q.station]||["",WHERE[q.station]||"working"])[1])+" · "+Math.round(q.progress*100)+"%":q.status==="ready"?"ready for pickup":q.status==="waiting_glass"?"waiting for glass":(q.here?"✋ here · ":"")+fmtEta(q.eta_s)}</div></div>`).join("")
    || `<div class="empty">No one in line — order now and it pours right away! 🍸</div>`;
}
let curProfile=null;
function applyTheme(t){ const x=t==="christmas"; document.body.classList.toggle("theme-xmas", x);
  const l=document.querySelector(".brand .logo"); if(l) l.textContent = x?"🎄":"🍸";
  if(snap && snap.machine && curProfile!==null && snap.machine.menu_profile!==curProfile) loadMenu();
  if(snap && snap.machine) curProfile=snap.machine.menu_profile; }
function renderStatus(){
  const m=snap.machine, el=$("#status"), b=$("#banner"); applyTheme(m.theme);
  const map={idle:["Open",""],running:["Serving","busy"],moving:["Serving","busy"],pickup:["Serving","busy"],homing:["Starting up","busy"],starting:["Starting up","busy"],needs_home:["Paused","off"],manual:["Paused","off"],paused:["Paused","off"],estop:["Stopped","off"],maintenance:["Maintenance","busy"]};
  const [txt,cls]=map[m.state]||["Open",""];
  el.innerHTML=`<span class="dot ${cls}"></span><span>${txt}</span>`;
  $("#mname").textContent = m.name; document.title = m.name;
  const msg = m.state==="paused"?"The bar is paused — you can still queue; we'll pour when we reopen.":m.state==="estop"?"Machine stopped by host. Your place in line is saved.":m.state==="needs_home"?"The host is getting the machine ready — your place in line is saved.":m.state==="manual"?"The host is adjusting the machine — your place in line is saved.":"";
  b.textContent=msg+(m.simulation?" (Simulation mode)":""); b.style.display=(msg||m.simulation)?"block":"none";
}
let lastMenu=0, lastSig="";
let menuTimer=null;
function onSnap(s){ snap=s; renderStatus(); renderQueue(); renderTracker(); renderWait();
  // availability depends on queue + bottles. Debounced + jittered so 50 phones don't all refetch the menu
  // on every queue change (that was the biggest load in the 50-guest test).
  const sig=s.queue.map(q=>q.id).join(",")+s.machine.state;
  if((sig!==lastSig || Date.now()-lastMenu>15000) && !menuTimer){
    lastSig=sig;
    const wait=Math.max(0, 4000-(Date.now()-lastMenu)) + Math.random()*1500;
    menuTimer=setTimeout(()=>{menuTimer=null; lastMenu=Date.now(); loadMenu();}, lastMenu?wait:0);
  } }
async function loadMenu(){ try{ menu=(await api("/api/menu")).drinks; renderMenu(); }catch(e){} }

function connect(){
  const es = new EventSource("/api/events");
  es.onmessage = e=>{ try{ onSnap(JSON.parse(e.data)); }catch(_){} };
  es.onerror = ()=>{ /* browser auto-reconnects (retry: 2000) */ };
}
document.querySelectorAll(".tabs button").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".tabs button").forEach(x=>x.classList.toggle("on",x===b));
  $("#tab-menu").hidden = b.dataset.tab!=="menu"; $("#tab-queue").hidden = b.dataset.tab!=="queue"; });
hello(); loadMenu(); connect();
if(!me) setTimeout(askName,500);
