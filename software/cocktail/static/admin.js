const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let PIN=sessionStorage.getItem("cm_pin")||"", data=null, editing=false;
function toast(m,err=false){const t=$("#toast");t.textContent=m;t.className="toast show"+(err?" err":"");clearTimeout(t._h);t._h=setTimeout(()=>t.className="toast",3000);}
async function api(p,method="GET",body){
  const r=await fetch(p,{method,headers:{"Content-Type":"application/json","X-Admin-Pin":PIN},body:body?JSON.stringify(body):undefined});
  const j=await r.json().catch(()=>({})); if(r.status===401){showLogin();throw new Error("PIN required");}
  if(!r.ok) throw new Error(j.detail||r.statusText); return j;
}
const act=(p,b,msg)=>api(p,"POST",b||{}).then(()=>{msg&&toast(msg);refresh();}).catch(e=>toast(e.message,true));
function showLogin(){ $("#login").hidden=false; $("#app").hidden=true; }
$("#loginform").onsubmit=async e=>{e.preventDefault();PIN=$("#pin").value;try{await api("/api/admin/login","POST");sessionStorage.setItem("cm_pin",PIN);start();}catch(err){toast("Wrong PIN",true);}};

function render(){
  const d=data, m=d.machine;
  $("#sub").textContent=`${m.name} · ${d.url}${m.simulation?" · SIMULATION":""}`;
  const cls={idle:"",paused:"off",estop:"off",needs_home:"off"}[m.state]??"busy";
  $("#status").innerHTML=`<span class="dot ${cls}"></span><span>${m.state}</span>`;
  $("#mmsg").textContent=(m.estop?"⚠️ E-STOP PRESSED. ":"")+(m.message||"")+(m.maintenance?" · "+m.maintenance:"");
  $("#served").textContent=`· ${d.stats.served} served`;
  $("#queue").innerHTML=d.queue.map(q=>`<tr><td>${q.id}</td><td>${esc(q.guest)}</td><td>${q.emoji?q.emoji+" ":""}${esc(q.drink)}</td><td>${q.status}${q.station?" · "+q.station:""}${q.status==="in_progress"?" "+Math.round(q.progress*100)+"%":""}${q.slot!=null?` <span class="muted">(slot ${q.slot+1})</span>`:""}</td>
    <td style="text-align:right">${q.status==="waiting_glass"?`<button class="sbtn" data-go="${q.id}">Go</button> `:""}${q.status!=="ready"?`<button class="sbtn" data-cancel="${q.id}">${q.status==="in_progress"?"Abort":"Cancel"}</button>`:""}</td></tr>`).join("")||`<tr><td colspan=5 class="muted">Queue empty</td></tr>`;
  renderTurntable($("#tt"), d, 300);
  const c=d.carousel; $("#ttinfo").innerHTML=`Index <b>${c.index}</b> · ${c.homed?"homed ✓":"<b style='color:var(--bad)'>NOT HOMED</b>"}${c.moving?" · moving":""}`;
  $("#interlocks").innerHTML=d.interlocks.length?`🔒 Rotation blocked: ${d.interlocks.map(esc).join(", ")}`:`<span style="color:var(--ok)">✓ Rotation allowed</span>`;
  const ic=d.ice; const pct=ic.level_g==null?0:Math.min(100,100*ic.level_g/ic.capacity_g);
  $("#icebar").style.width=pct+"%"; $("#icebar").parentElement.classList.toggle("low", ic.level_g!=null && ic.level_g<250);
  $("#iceinfo").innerHTML=`${ic.enabled?"":"DISABLED · "}Hopper: <b>${ic.level_g==null?"no load cell":ic.level_g+" g"}</b> of ~${ic.capacity_g} g · jams cleared tonight: ${ic.jams}${ic.fault?` · <b style="color:var(--bad)">FAULT: ${esc(ic.fault)}</b>`:""}`;
  const sz=d.stir; $("#stirinfo").innerHTML=`${sz.enabled?"":"DISABLED · "}Spoon ${sz.homed?(sz.up?"up ✓":"DOWN "+sz.z_mm+" mm"):"<b style='color:var(--bad)'>not homed</b>"}${sz.busy?" · stirring":""}`;
  if(d.alerts?.length) $("#mmsg").textContent+=" · Alerts: "+d.alerts.slice(-3).join(" | ");
  $("#recent").innerHTML=d.recent.map(r=>`<tr><td>${r.id}</td><td>${esc(r.guest)}</td><td>${r.emoji?r.emoji+" ":""}${esc(r.drink)}</td><td>${r.status}</td><td class="muted small">${esc(r.message)}</td></tr>`).join("");
  if(!editing){
    const opts=['<option value="">— empty —</option>',...Object.entries(d.ingredients).map(([k,v])=>`<option value="${k}">${esc(v.name)}</option>`)].join("");
    $("#pumps").innerHTML=d.pumps.map(p=>{const pct=Math.round(100*p.level_ml/p.capacity_ml);const low=p.level_ml<d.low_level_ml;
      return `<tr data-p="${p.id}"><td><b>${p.id}</b><div class="small muted">GPIO${p.gpio}</div></td>
      <td><select data-f="ingredient">${opts.replace(`value="${p.ingredient||""}"`,`value="${p.ingredient||""}" selected`)}</select></td>
      <td><div class="lvl ${low?"low":""}"><i style="width:${pct}%"></i></div><div class="small muted">${Math.round(p.level_ml)} / ${p.capacity_ml} ml</div></td>
      <td><input class="num" data-f="ml_per_sec" type="number" step="0.01" value="${p.ml_per_sec}"></td>
      <td><input type="checkbox" data-f="enabled" ${p.enabled?"checked":""} style="width:auto"></td>
      <td class="row-gap"><button class="sbtn" data-a="refill">Full bottle</button><button class="sbtn" data-a="prime">Prime 6s</button>
      <button class="sbtn" data-a="cal">Cal 20s</button><button class="sbtn" data-a="calset">Enter ml</button></td></tr>`}).join("");
  }
  const mi=d.menu; if(mi){
    $("#menutitle").textContent=`· ${mi.title} · ${mi.loadout_applied?"bottles match ✓":"bottles need swapping"}${mi.theme?" · theme: "+mi.theme:""}`;
    if(document.activeElement!==$("#menuprof")) $("#menuprof").innerHTML=mi.profiles.map(p=>`<option value="${p.id}" ${p.id===mi.profile?"selected":""}>${esc(p.name)} (${p.drinks} drinks)</option>`).join("");
    if(document.activeElement!==$("#menutheme")) $("#menutheme").value=mi.theme_mode;
    const cur=Object.fromEntries(d.pumps.map(p=>[p.id,p.ingredient]));
    $("#loadout").innerHTML=mi.loadout.map(x=>{const ok=cur[x.pump]===x.ingredient;const now=d.ingredients[cur[x.pump]]?.name||cur[x.pump]||"— empty —";
      return `<tr><td><b>${x.pump}</b></td><td>${esc(x.name)} <span class="muted small">${x.capacity_ml} ml${x.note?" · "+esc(x.note):""}</span></td><td>${ok?'<span style="color:var(--ok)">✓</span>':"⚠️ "+esc(now)}</td></tr>`}).join("")||'<tr><td colspan=3 class="muted">No loadout defined</td></tr>';
    $("#toppers").innerHTML=mi.hand_toppers?.length?"🫧 Hand-poured toppers to keep at the pickup spot: "+mi.hand_toppers.map(t=>`<b>${esc(t.name)}</b>`).join(", "):"";
    const md=$("#menudrinks");
    if(md) md.innerHTML=(mi.drinks||[]).map(d=>`<span class="tag">${d.emoji||"🍹"} ${esc(d.name)}</span>`).join(" ")||"";
  }
  const s=d.scale; $("#scale").textContent=s.enabled?`${s.grams==null?"no reading":s.grams.toFixed(1)+" g"} · factor ${(+s.scale_factor).toFixed(2)} · offset ${(+s.offset).toFixed(0)}`:"No load cell configured";
  bind();
}
function bind(){
  document.querySelectorAll("[data-cancel]").forEach(b=>b.onclick=()=>act(`/api/admin/orders/${b.dataset.cancel}/cancel`,null,"Cancelled"));
  document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>act(`/api/admin/orders/${b.dataset.go}/go`,null,"Pouring"));
  document.querySelectorAll("#pumps tr").forEach(tr=>{
    const id=tr.dataset.p;
    tr.querySelectorAll("[data-f]").forEach(inp=>{
      inp.onfocus=()=>editing=true; inp.onblur=()=>editing=false;
      inp.onchange=()=>{editing=false;const f=inp.dataset.f;let v=inp.type==="checkbox"?inp.checked:inp.value;if(f==="ml_per_sec")v=parseFloat(v);
        api(`/api/admin/pumps/${id}`,"PATCH",{[f]:v}).then(()=>{toast(`Pump ${id} updated`);refresh();}).catch(e=>toast(e.message,true));};
    });
    tr.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>{const a=b.dataset.a;
      if(a==="refill") api(`/api/admin/pumps/${id}`,"PATCH",{refill:true}).then(()=>{toast("Marked full");refresh();}).catch(e=>toast(e.message,true));
      if(a==="prime") act(`/api/admin/pumps/${id}/prime`,{seconds:6},`Priming pump ${id}`);
      if(a==="cal") act(`/api/admin/pumps/${id}/calibrate/run`,{seconds:20},`Pump ${id} running 20 s — collect the liquid`);
      if(a==="calset"){const ml=parseFloat(prompt(`How many ml did pump ${id} dispense?`));if(ml>0) act(`/api/admin/pumps/${id}/calibrate/set`,{measured_ml:ml},"Calibration saved");}
    });
  });
}
$("#pause").onclick=()=>act("/api/admin/pause",null,"Bar paused");
$("#resume").onclick=()=>act("/api/admin/resume",null,"Bar open");
$("#stop").onclick=()=>act("/api/admin/stop",null,"All pumps / ice / stir motors stopped");
$("#home").onclick=()=>act("/api/admin/home",null,"Homing…");
document.querySelectorAll("[data-jog-i]").forEach(b=>b.onclick=()=>act("/api/admin/turntable/jog",{indexes:+b.dataset.jogI},"Jogging"));
document.querySelectorAll("[data-jog-d]").forEach(b=>b.onclick=()=>act("/api/admin/turntable/jog",{degrees:+b.dataset.jogD},"Jogging"));
$("#icetest").onclick=()=>act("/api/admin/ice/test",{grams:+$("#icegrams").value},"Dispensing ice");
$("#icerev").onclick=()=>act("/api/admin/ice/reverse",{seconds:1},"Reversing auger");
$("#icetare").onclick=()=>confirm("Hopper completely empty?")&&act("/api/admin/ice/tare",null,"Hopper tared");
$("#icecal").onclick=()=>act("/api/admin/ice/calibrate",{grams:+$("#icecalg").value},"Hopper cell calibrated");
$("#iceclear").onclick=()=>act("/api/admin/ice/clear-fault",null,"Fault cleared");
$("#stirtest").onclick=()=>act("/api/admin/stir/test",{seconds:+$("#stirsec").value},"Stir test");
$("#rinse").onclick=()=>act("/api/admin/stir/rinse",null,"Rinsing spoon");
$("#clearq").onclick=()=>confirm("Cancel every waiting order?")&&act("/api/admin/queue/clear",null,"Queue cleared");
$("#clean").onclick=()=>act("/api/admin/clean",{seconds:+$("#cleansec").value},"Cleaning cycle running");
$("#tare").onclick=()=>act("/api/admin/scale/tare",null,"Tared");
$("#calscale").onclick=()=>act("/api/admin/scale/calibrate",{grams:+$("#known").value},"Scale calibrated");
$("#menuswitch").onclick=()=>act("/api/admin/menu/profile",{profile:$("#menuprof").value},"Menu switched");
$("#menutheme").onchange=()=>act("/api/admin/menu/theme",{mode:$("#menutheme").value},"Theme updated");
$("#applyload").onclick=()=>confirm("Bottles physically swapped to this menu's loadout?")&&act("/api/admin/menu/loadout",null,"Pumps mapped to loadout");
$("#readscale").onclick=()=>refresh();
async function refresh(){ try{ data=await api("/api/admin/status"); render(); }catch(e){} }
function start(){ $("#login").hidden=true; $("#app").hidden=false; refresh();
  const es=new EventSource("/api/events"); let t=null; es.onmessage=()=>{clearTimeout(t);t=setTimeout(refresh,150);}; setInterval(refresh,5000); }
if(PIN) api("/api/admin/login","POST").then(start).catch(showLogin); else showLogin();
