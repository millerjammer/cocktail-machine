// v25 admin: calibration for turntable, spin-mix, load cells, pumps, servos, Octopus console. Phone + iPad friendly.
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let PIN=sessionStorage.getItem("cm_pin")||"", data=null, editing=false, formsFor=null, slideBusy=false;
function toast(m,err=false){const t=$("#toast");t.textContent=m;t.className="toast show"+(err?" err":"");clearTimeout(t._h);t._h=setTimeout(()=>t.className="toast",3500);}
async function api(p,method="GET",body){
  const r=await fetch(p,{method,headers:{"Content-Type":"application/json","X-Admin-Pin":PIN},body:body?JSON.stringify(body):undefined});
  const j=await r.json().catch(()=>({})); if(r.status===401){showLogin();throw new Error("PIN required");}
  if(!r.ok) throw new Error(typeof j.detail==="string"?j.detail:(j.detail?.[0]?.msg||r.statusText)); return j;
}
// Admin moves (jog / go to / home / test lap / set station 1): one at a time. While one is running (or its request is
// still in flight) the buttons are disabled and a click only shows "busy"; the server also answers 409 "busy".
let moveReq=false;
const MOVE_SEL="[data-jog-i],[data-jog-d],[data-goto],#jogdegb,#jogstepsb,#home,#ttest,#sethome,#saveoff";
const moveBusy=()=>moveReq||!!(data&&(data.machine.maintenance||data.carousel.moving));
function syncMoveButtons(){ const b=moveBusy(); $$(MOVE_SEL).forEach(e=>e.disabled=b); }
const moveAct=(p,b,msg)=>{
  if(moveBusy()){ toast("busy",true); return Promise.resolve(); }
  moveReq=true; syncMoveButtons();
  return api(p,"POST",b||{}).then(r=>{msg&&toast(msg);return r;})
    .catch(e=>{toast(e.message,true);})
    .finally(()=>refresh().finally(()=>{moveReq=false;syncMoveButtons();}));
};
const act=(p,b,msg)=>api(p,"POST",b||{}).then(r=>{msg&&toast(msg);refresh();return r;}).catch(e=>{toast(e.message,true);});
function showLogin(){ $("#login").hidden=false; $("#app").hidden=true; }
$("#loginform").onsubmit=async e=>{e.preventDefault();PIN=$("#pin").value;try{await api("/api/admin/login","POST");sessionStorage.setItem("cm_pin",PIN);start();}catch(err){toast("Wrong PIN",true);}};
const f1=(x,d=1)=>x==null?"–":(+x).toFixed(d);
const setv=(sel,v)=>{const e=$(sel); if(e && document.activeElement!==e) e.value=v;};

function render(){
  const d=data, m=d.machine, c=d.carousel;
  $("#sub").textContent=`${m.name}${m.simulation?" · SIMULATION":""}`;
  const cls={idle:"",paused:"off",estop:"off",needs_home:"off",manual:"off"}[m.state]??"busy";
  $("#status").innerHTML=`<span class="dot ${cls}"></span><span>${m.manual&&m.state!=="maintenance"?"Manual":m.state}</span>`;
  for(const [bar,btn,txt] of [["#manualbar","#manual","#manualtxt"],["#manualbar2","#manual2","#manualtxt2"]]){
    $(bar).classList.toggle("on",!!m.manual);
    $(btn).textContent=m.manual?"✋ MANUAL - press to EXIT":"✋ Manual mode: OFF";
    if(bar==="#manualbar2") $(txt).textContent=m.manual?"Bar stopped: no cup checks, no orders. Exit re-homes first if the table is off a stop.":"Any jog / Home / Go to switches Manual on.";
    else if(m.manual) $(txt).textContent="MANUAL: the bar is stopped - no cup checks, no scale reads, no orders. Guests can still queue. Exit manual re-homes first if the table isn't on a known stop.";
  }
  $("#resume").textContent=m.manual?"Exit manual":"Resume bar";
  $("#mmsg").textContent=(m.estop?"⚠️ E-STOP ACTIVE. ":"")+(m.message||"")+(m.maintenance?" · "+m.maintenance:"");
  $("#estopclear").hidden=!m.estop;
  const u=d.urls||{}; $("#urls").innerHTML=`<span>Guest (QR)</span><b>${esc(u.guest)}</b><span>Kiosk (iPad)</span><b>${esc(u.kiosk)}</b><span>Admin</span><b>${esc(u.admin)}</b>`;
  $("#kiosklink").href=u.kiosk||"#";
  $("#alerts").innerHTML=(d.alerts||[]).slice(-4).map(a=>`⚠️ ${esc(a)}`).join("<br>");
  // turntable
  renderTurntable($("#tt"), d, Math.min(320, innerWidth-60));
  $("#pucks").innerHTML=c.slots.map(s=>`<span class="${s.order_id?(s.status==="ready"?"full ready":"full"):""}">${s.slot+1} @${s.label}: ${s.order_id?esc((s.emoji||"")+" "+s.guest):"free"}</span>`).join("")+
    `<span>${c.pucks-c.pucks_used} of ${c.pucks} pucks free</span>`;
  const t=d.turntable;
  syncMoveButtons();
  $("#ttinfo").innerHTML=`<span>Homed</span><b>${c.homed?(c.position_assumed?"<span class='muted'>assumed (not homed)</span>":"✓ yes"):"<span class='bad'>NO - press Home</span>"}</b>
    <span>At stop</span><b>${t.on_stop?`index ${c.index} · puck 1 at ${c.labels[c.index]}`:"between stops"}${c.moving?" · moving":""}</b>
    <span>X (table °)</span><b>${f1(t.x,3)}</b><span>Steps/°</span><b>${f1(t.steps_per_deg,4)} <span class="muted">(default ${f1(t.default_steps_per_deg,4)})</span></b>`;
  $("#interlocks").innerHTML=d.interlocks.length?`🔒 Rotation blocked: ${d.interlocks.map(esc).join(", ")}`:`<span class="good">✓ Rotation allowed</span>`;
  if(!$("#gotos").children.length) $("#gotos").innerHTML=c.labels.map((l,i)=>`<button class="sbtn" data-goto="${i}">${l}${c.stations.load===i?" (load)":c.stations.pour===i?" (pour)":c.stations.mix===i?" (mix)":""}</button>`).join("");
  // spin
  const sp=d.spin, mx=d.mix;
  $("#spininfo").innerHTML=`<span>Arm</span><b>${mx.arm==="parked"?"parked ✓":`<span class="bad">${esc(mx.arm)}</span>`}</b><span>Wheel</span><b>${mx.spinning?"spinning":"still"} · ${f1(sp.wheel_rpm,0)} rpm (≈${sp.puck_rpm} rpm at the puck)</b>
    <span>Servo</span><b>${esc(sp.controller)} ch ${sp.channel} · park ${sp.park_deg}° · engage ${sp.engage_deg}°</b>`;
  $("#spinen").checked=!!mx.enabled;
  const arm=d.servos?.servos?.[sp.servo]; if(arm && !slideBusy){ $("#servoslider").value=arm.angle??sp.park_deg; $("#servodeg").textContent=f1(arm.angle??sp.park_deg,1); }
  $("#servos").textContent=Object.entries(d.servos?.servos||{}).map(([k,v])=>`${k}: ${v.controller} ch${v.channel} ${v.us?Math.round(v.us)+" µs":"off"}`).join(" · ")+" · controllers: "+Object.entries(d.servos?.controllers||{}).map(([k,v])=>`${k} ${v}`).join(", ");
  if(!formsFor) fillForms(d);
  renderScales(d.scales);
  // pumps
  const speedRow=(p,sp,lvl)=>{ if(!sp||!sp.pwm) return "";
    const n=(k,min,max,step)=>`<input class="num" data-s="${k}" type="number" min="${min}" max="${max}" step="${step}" value="${sp[k]??""}" style="width:76px;padding:4px 6px">`;
    return `<tr class="speedrow" data-sp="${p.id}"><td colspan="6" class="small" style="padding-left:18px">
      <span class="pill">PWM ${esc(sp.out||"")}</span> fast duty ${n("fast_duty",1,255,1)} · slow duty ${n("slow_duty",1,255,1)} · min start duty ${n("min_start_duty",1,255,1)}
      · slow ml/s ${n("slow_ml_per_sec",0.01,50,0.01)} · finish slow for last ${n("slow_finish_ml",0,50,0.1)} ml
      <span class="row-gap" style="display:inline-flex;margin-left:8px">
        <button class="sbtn" data-b="runfast">Run fast</button><button class="sbtn" data-b="runslow">Run slow</button>
        <button class="sbtn" data-b="calslow">Cal slow by cup</button><button class="sbtn" data-b="calsetslow">Enter ml (slow)</button><button class="sbtn" data-b="weighslow">Cal slow by scale</button>
        duty test <input class="num" data-duty type="number" min="0" max="255" value="${sp.slow_duty}" style="width:70px;padding:4px 6px"><button class="sbtn" data-b="runduty">Run at duty</button>
      </span><span class="muted"> · now ${lvl?`duty ${lvl}`:"off"}</span></td></tr>`; };
  if(!editing){
    const opts=['<option value="">— empty —</option>',...Object.entries(d.ingredients).map(([k,v])=>`<option value="${k}">${esc(v.name)}</option>`)].join("");
    $("#pumps").innerHTML=d.pumps.map(p=>{const pct=Math.round(100*p.level_ml/p.capacity_ml);const low=p.level_ml<d.low_level_ml;
      const cal=d.pump_calibration?.[p.id];
      return `<tr data-p="${p.id}"><td><b>${p.id}</b><div class="small muted">${esc(d.pump_outputs?.[p.id]||"")}</div></td>
      <td><select data-f="ingredient">${opts.replace(`value="${p.ingredient||""}"`,`value="${p.ingredient||""}" selected`)}</select></td>
      <td><div class="lvl ${low?"low":""}"><i style="width:${pct}%"></i></div><div class="small muted">${Math.round(p.level_ml)} / <input class="num" data-f="capacity_ml" type="number" step="50" value="${p.capacity_ml}" style="width:80px;padding:4px 6px"> ml</div></td>
      <td><input class="num" data-f="ml_per_sec" type="number" step="0.01" value="${p.ml_per_sec}">${cal?`<div class="small muted">${esc(cal.note||"")}</div>`:""}</td>
      <td><input type="checkbox" data-f="enabled" ${p.enabled?"checked":""} style="width:auto"></td>
      <td class="row-gap"><button class="sbtn" data-a="refill">Full</button><button class="sbtn" data-a="prime">Prime</button><button class="sbtn" data-a="run">Run</button>
      <button class="sbtn" data-a="cal">Cal by cup</button><button class="sbtn" data-a="calset">Enter ml</button><button class="sbtn" data-a="weigh">Cal by scale</button></td></tr>`
      + speedRow(p, (d.pump_speeds||{})[p.id], (d.pump_levels||{})[p.id]);}).join("");
  }
  // octopus
  const o=d.octopus_status||{};
  $("#octosum").textContent=o.connected?`· connected · ${o.firmware||""}`:(o.killed?"· HALTED (M112) - reset board, then Reconnect":"· not connected");
  $("#octoinfo").innerHTML=`<span>Link</span><b class="${o.connected?"good":"bad"}">${o.connected?"OK":"down"}</b>${o.error?`<span>Error</span><b class="bad">${esc(o.error)}</b>`:""}`+
    (o.position?`<span>Position</span><b>${Object.entries(o.position).map(([k,v])=>`${k} ${v}`).join(" · ")}</b>`:"")+(o.endstops?`<span>Endstops</span><b>${Object.entries(o.endstops).map(([k,v])=>`${k}: ${v}`).join(" · ")}</b>`:"");
  const con=$("#console"), atEnd=con.scrollTop+con.clientHeight>=con.scrollHeight-8;
  con.textContent=(o.log||[]).join("\n"); if(atEnd) con.scrollTop=con.scrollHeight;
  // menu / queue
  const mi=d.menu; if(mi){
    $("#menutitle").textContent=`· ${mi.title} · ${mi.loadout_applied?"bottles match ✓":"bottles need swapping"}`;
    if(document.activeElement!==$("#menuprof")) $("#menuprof").innerHTML=mi.profiles.map(p=>`<option value="${p.id}" ${p.id===mi.profile?"selected":""}>${esc(p.name)} (${p.drinks} drinks)</option>`).join("");
    if(document.activeElement!==$("#menutheme")) $("#menutheme").value=mi.theme_mode;
    const cur=Object.fromEntries(d.pumps.map(p=>[p.id,p.ingredient]));
    $("#loadout").innerHTML=mi.loadout.map(x=>{const ok=cur[x.pump]===x.ingredient;const now=d.ingredients[cur[x.pump]]?.name||cur[x.pump]||"— empty —";
      return `<tr><td><b>${x.pump}</b></td><td>${esc(x.name)} <span class="muted small">${x.capacity_ml} ml${x.note?" · "+esc(x.note):""}</span></td><td>${ok?'<span class="good">✓</span>':"⚠️ "+esc(now)}</td></tr>`}).join("")||'<tr><td colspan=3 class="muted">No loadout defined</td></tr>';
    $("#toppers").innerHTML=mi.hand_toppers?.length?"🫧 Hand-poured toppers at the pickup spot: "+mi.hand_toppers.map(t=>`<b>${esc(t.name)}</b>`).join(", "):"";
    $("#menudrinks").innerHTML=(mi.drinks||[]).map(x=>`<span class="tag">${x.emoji||"🍹"} ${esc(x.name)}</span>`).join(" ");
  }
  renderRecipes(d.recipes);
  $("#served").textContent=`· ${d.stats.served} served · ${c.pucks_used}/6 pucks in use`;
  $("#queue").innerHTML=d.queue.map(q=>`<tr><td>${q.id}</td><td>${esc(q.guest)}</td><td>${q.emoji?q.emoji+" ":""}${esc(q.drink)}${q.ice?" 🧊 ice":""}${q.expected_ml?` <span class="muted small">${Math.round(q.expected_ml)} ml</span>`:""}</td><td>${q.status}${q.station?" · "+q.station:""}${q.status==="in_progress"?" "+Math.round(q.progress*100)+"%":""}${q.slot!=null?` <span class="muted">(puck ${q.slot+1})</span>`:""}</td>
    <td style="text-align:right">${q.status==="waiting_glass"?`<button class="sbtn" data-go="${q.id}">Go</button> `:""}${q.status!=="ready"?`<button class="sbtn" data-cancel="${q.id}">${q.status==="in_progress"?"Abort":"Cancel"}</button>`:""}</td></tr>`).join("")||`<tr><td colspan=5 class="muted">Queue empty</td></tr>`;
  $("#recent").innerHTML=d.recent.map(r=>`<tr><td>${r.id}</td><td>${esc(r.guest)}</td><td>${r.emoji?r.emoji+" ":""}${esc(r.drink)}</td><td>${r.status}</td><td class="muted small">${esc(r.message)}</td></tr>`).join("");
  bind(); syncMoveButtons();
}
function fillForms(d){
  const t=d.turntable, sp=d.spin;
  setv("#t_spd",t.steps_per_deg); setv("#t_speed",t.speed_deg_s); setv("#t_acc",t.accel_deg_s2); setv("#t_bl",t.backlash_overshoot_deg); setv("#t_hoff",t.home_offset_deg);
  $("#t_offs").innerHTML=t.offsets_deg.map((v,i)=>`<label class="field">Offset ${t.labels[i]} °<input data-off="${i}" type="number" step="0.05" value="${v}"></label>`).join("");
  if(d.cup){ setv("#c_puck",d.cup.puck_g); setv("#c_min",d.cup.cup_min_g); setv("#c_settle",d.cup.settle_s); setv("#c_timeout",d.cup.timeout_s); setv("#c_consec",d.cup.consecutive); setv("#c_stable",d.cup.stable_g); }
  if(d.debug!==undefined) $("#dbgon").checked=!!d.debug;
  setv("#s_park",sp.park_deg); setv("#s_eng",sp.engage_deg); setv("#s_rpm",sp.wheel_rpm); setv("#s_rev",sp.reverse_s); setv("#s_acc",sp.accel_deg_s2);
  formsFor=true;
}
function renderScales(list){
  if(!list) return;
  const on=list.filter(s=>s.enabled);
  $("#scalesum").textContent=`· ${on.length} of ${list.length} enabled (${on.map(s=>s.label).join(", ")||"none"})`;
  if(document.activeElement && document.activeElement.closest && document.activeElement.closest("#scales")) {   // don't clobber typing: just update readings
    list.forEach(s=>{const e=document.querySelector(`[data-g="${s.pos}"]`); if(e) e.textContent=s.grams==null?"–":f1(s.grams)+" g";}); return; }
  $("#scales").innerHTML=list.map(s=>`<tr><td><b>${s.label}</b> <span class="muted small">${esc(s.role||"")}</span></td>
    <td><input type="checkbox" data-sen="${s.pos}" ${s.enabled?"checked":""} ${s.configured?"":"disabled"} style="width:auto"></td>
    <td><b data-g="${s.pos}">${s.enabled?(s.grams==null?(s.live===false?"not reading (manual / moving)":"no reading"):f1(s.grams)+" g"):"off"}</b>${s.enabled&&s.grams!=null?'<div class="small '+(s.cup?"good":"muted")+'">'+(s.cup?"cup detected":"no cup (empty puck ≈ "+f1(s.puck_g,0)+" g)")+"</div>":""}${s.enabled?`<div class="small muted">raw ${f1(s.raw,0)} · factor ${f1(s.scale_factor,3)}</div>`:""}</td>
    <td class="row-gap">${s.enabled?`<button class="sbtn" data-tare="${s.pos}">Tare</button><button class="sbtn" data-puck="${s.pos}" title="Put an EMPTY puck (no cup) on this scale first">Use as empty puck</button><input class="num" data-known="${s.pos}" type="number" value="200" style="width:80px"> g <button class="sbtn" data-cal="${s.pos}">Cal</button>`:""}</td>
    <td class="small muted">DT ${s.pins?.dout??"–"} · SCK ${s.pins?.sck??"–"}</td></tr>`).join("");
  $$("[data-sen]").forEach(b=>b.onchange=()=>act(`/api/admin/scales/${b.dataset.sen}/enable`,{enabled:b.checked},b.checked?"Scale enabled":"Scale disabled"));
  $$("[data-puck]").forEach(b=>b.onclick=()=>act("/api/admin/cup",{learn_pos:+b.dataset.puck},"Empty-puck weight saved").then(()=>formsFor=null));
  $$("[data-tare]").forEach(b=>b.onclick=()=>act(`/api/admin/scales/${b.dataset.tare}/tare`,null,"Tared"));
  $$("[data-cal]").forEach(b=>b.onclick=()=>{const g=+document.querySelector(`[data-known="${b.dataset.cal}"]`).value; act(`/api/admin/scales/${b.dataset.cal}/calibrate`,{grams:g},"Scale calibrated");});
}
function bind(){
  $$("[data-cancel]").forEach(b=>b.onclick=()=>act(`/api/admin/orders/${b.dataset.cancel}/cancel`,null,"Cancelled"));
  $$("[data-go]").forEach(b=>b.onclick=()=>act(`/api/admin/orders/${b.dataset.go}/go`,null,"Pouring"));
  $$("[data-goto]").forEach(b=>b.onclick=()=>moveAct("/api/admin/turntable/goto",{index:+b.dataset.goto},"Moving"));
  $$("#pumps tr").forEach(tr=>{
    const id=tr.dataset.p;
    tr.querySelectorAll("[data-f]").forEach(inp=>{
      inp.onfocus=()=>editing=true; inp.onblur=()=>editing=false;
      inp.onchange=()=>{editing=false;const f=inp.dataset.f;let v=inp.type==="checkbox"?inp.checked:inp.value;if(f==="ml_per_sec"||f==="capacity_ml")v=parseFloat(v);
        api(`/api/admin/pumps/${id}`,"PATCH",{[f]:v}).then(()=>{toast(`Pump ${id} updated`);refresh();}).catch(e=>toast(e.message,true));};
    });
    tr.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>{const a=b.dataset.a, cs=+$("#calsec").value;
      if(a==="refill") api(`/api/admin/pumps/${id}`,"PATCH",{refill:true}).then(()=>{toast("Marked full");refresh();}).catch(e=>toast(e.message,true));
      if(a==="prime") act(`/api/admin/pumps/${id}/prime`,{seconds:6},`Priming pump ${id}`);
      if(a==="run") act(`/api/admin/pumps/${id}/run`,{seconds:+$("#runsec").value},`Pump ${id} running`);
      if(a==="cal") act(`/api/admin/pumps/${id}/calibrate/run`,{seconds:cs},`Pump ${id} running ${cs} s — collect it in a measuring cup`);
      if(a==="calset"){const ml=parseFloat(prompt(`How many ml did pump ${id} dispense?`));if(ml>0) act(`/api/admin/pumps/${id}/calibrate/set`,{measured_ml:ml},"ml/s saved");}
      if(a==="weigh") act(`/api/admin/pumps/${id}/calibrate/weigh`,{seconds:cs},`Pump ${id}: weighing ${cs} s at the pour scale`);
    });
  });
  $$("#pumps tr.speedrow").forEach(tr=>{
    const id=tr.dataset.sp;
    tr.querySelectorAll("[data-s]").forEach(inp=>{
      inp.onfocus=()=>editing=true; inp.onblur=()=>editing=false;
      inp.onchange=()=>{editing=false; api(`/api/admin/pumps/${id}/speed`,"POST",{[inp.dataset.s]:parseFloat(inp.value)})
        .then(()=>{toast(`Pump ${id} speed settings saved`);refresh();}).catch(e=>toast(e.message,true));};
    });
    tr.querySelectorAll("[data-b]").forEach(b=>b.onclick=()=>{const a=b.dataset.b, cs=+$("#calsec").value, rs=+$("#runsec").value;
      if(a==="runfast") act(`/api/admin/pumps/${id}/run`,{seconds:rs,speed:"fast"},`Pump ${id} running fast`);
      if(a==="runslow") act(`/api/admin/pumps/${id}/run`,{seconds:rs,speed:"slow"},`Pump ${id} running slow`);
      if(a==="runduty"){const dy=Math.round(+tr.querySelector("[data-duty]").value); act(`/api/admin/pumps/${id}/run`,{seconds:rs,duty:dy},`Pump ${id} running at duty ${dy}`);}
      if(a==="calslow") act(`/api/admin/pumps/${id}/calibrate/run`,{seconds:cs,speed:"slow"},`Pump ${id} running SLOW ${cs} s — collect it in a measuring cup`);
      if(a==="calsetslow"){const ml=parseFloat(prompt(`How many ml did pump ${id} dispense at SLOW speed?`));if(ml>0) act(`/api/admin/pumps/${id}/calibrate/set`,{measured_ml:ml,speed:"slow"},"slow ml/s saved");}
      if(a==="weighslow") act(`/api/admin/pumps/${id}/calibrate/weigh`,{seconds:cs,speed:"slow"},`Pump ${id}: weighing ${cs} s (slow) at the pour scale`);
    });
  });
}
$("#estop").onclick=()=>act("/api/admin/estop",{on:true},"E-STOP: everything off");
$("#estopclear").onclick=()=>act("/api/admin/estop",{on:false},"E-stop released - press Home");
$("#pause").onclick=()=>act("/api/admin/pause",null,"Bar paused");
$("#resume").onclick=()=>act("/api/admin/resume",null,"Bar open");
$("#stop").onclick=()=>act("/api/admin/stop",null,"Stopped");
$("#home").onclick=()=>moveAct("/api/admin/home",null,"Homing…");
const toggleManual=()=>act("/api/admin/manual",{on:!(data&&data.machine.manual)},data&&data.machine.manual?"Leaving manual mode…":"Manual mode: bar stopped");
$("#manual").onclick=toggleManual; $("#manual2").onclick=toggleManual;
$$("[data-jog-i]").forEach(b=>b.onclick=()=>moveAct("/api/admin/turntable/jog",{indexes:+b.dataset.jogI},"Jogging"));
$$("[data-jog-d]").forEach(b=>b.onclick=()=>moveAct("/api/admin/turntable/jog",{degrees:+b.dataset.jogD}));
$("#jogdegb").onclick=()=>moveAct("/api/admin/turntable/jog",{degrees:+$("#jogdeg").value},"Jogged");
$("#jogstepsb").onclick=()=>moveAct("/api/admin/turntable/jog",{steps:Math.round(+$("#jogsteps").value)},"Jogged");
$("#saveoff").onclick=()=>moveAct("/api/admin/turntable/save-offset",null,"Offset saved for this stop").then(()=>formsFor=null);
$("#ttest").onclick=()=>moveAct("/api/admin/turntable/test",null,"Test lap");
$("#ttsave").onclick=()=>{const offs=$$("[data-off]").map(e=>+e.value);
  act("/api/admin/turntable/settings",{steps_per_deg:+$("#t_spd").value,speed_deg_s:+$("#t_speed").value,accel_deg_s2:+$("#t_acc").value,backlash_overshoot_deg:+$("#t_bl").value,home_offset_deg:+$("#t_hoff").value,offsets_deg:offs},"Saved - re-home if steps/° or home offset changed").then(()=>formsFor=null);};
$("#ttdef").onclick=()=>{$("#t_spd").value=data.turntable.default_steps_per_deg;};
const servoTo=deg=>api("/api/admin/spin/servo","POST",{deg}).catch(e=>toast(e.message,true));
$("#servoslider").oninput=e=>{slideBusy=true;$("#servodeg").textContent=e.target.value;clearTimeout(servoTo._t);servoTo._t=setTimeout(()=>servoTo(+e.target.value),60);};
$("#servoslider").onchange=()=>setTimeout(()=>slideBusy=false,800);
$("#setpark").onclick=()=>act("/api/admin/spin/settings",{park_deg:+$("#servoslider").value},"Park angle saved").then(()=>formsFor=null);
$("#setengage").onclick=()=>act("/api/admin/spin/settings",{engage_deg:+$("#servoslider").value},"Engage angle saved").then(()=>formsFor=null);
$("#dopark").onclick=()=>act("/api/admin/spin/park",null,"Arm parked");
$("#doengage").onclick=()=>servoTo(data.spin.engage_deg).then(()=>{toast("Arm engaged - table locked");refresh();});
$("#spinsave").onclick=()=>act("/api/admin/spin/settings",{park_deg:+$("#s_park").value,engage_deg:+$("#s_eng").value,wheel_rpm:+$("#s_rpm").value,reverse_s:+$("#s_rev").value,accel_deg_s2:+$("#s_acc").value},"Spin settings saved").then(()=>formsFor=null);
$("#spinen").onchange=e=>act("/api/admin/spin/enable",{enabled:e.target.checked},e.target.checked?"Spin-mix enabled":"Spin-mix disabled - recipes will skip mixing");
$("#cupsave").onclick=()=>act("/api/admin/cup",{puck_g:+$("#c_puck").value,cup_min_g:+$("#c_min").value,settle_s:+$("#c_settle").value,timeout_s:+$("#c_timeout").value,consecutive:+$("#c_consec").value,stable_g:+$("#c_stable").value},"Cup detection saved").then(()=>formsFor=null);
$("#dbgon").onchange=e=>act("/api/admin/debug",{enabled:e.target.checked},e.target.checked?"Debug logging on":"Debug logging off");
$("#sethome").onclick=()=>confirm("Is station 1 (S) exactly where it should be right now?")&&moveAct("/api/admin/turntable/set-home-here",null,"Home offset saved from the current position").then(()=>formsFor=null);
$("#spintest").onclick=()=>act("/api/admin/spin/test",{seconds:+$("#spinsec").value,engage:$("#spineng").checked},"Mix test running");
const svSend=us=>act("/api/admin/servo",{controller:$("#sv_ctl").value,channel:+$("#sv_ch").value,us});
$("#sv_go").onclick=()=>svSend(+$("#sv_us").value);
$("#sv_off").onclick=()=>svSend(null);
$("#sv_slide").oninput=e=>{$("#sv_us").value=e.target.value;clearTimeout(svSend._t);svSend._t=setTimeout(()=>api("/api/admin/servo","POST",{controller:$("#sv_ctl").value,channel:+$("#sv_ch").value,us:+e.target.value}).catch(er=>toast(er.message,true)),80);};
$("#octoq").onclick=()=>api("/api/admin/octopus").then(o=>{data.octopus_status=o;render();}).catch(e=>toast(e.message,true));
$("#octorc").onclick=()=>act("/api/admin/octopus/reconnect",null,"Reconnected");
// Octopus link picker (sim PC: simulated Marlin, or a real Octopus on a COM port = hybrid)
async function loadOctoPorts(){
  try{const r=await api("/api/admin/octopus/ports");
    $("#octoports").hidden=!r.can_switch; if(!r.can_switch) return;
    const cur=r.current||"simulated", sel=$("#octoport"), keep=sel.value;
    const opts=[{device:"simulated",description:"simulated Octopus (no hardware)"}].concat(r.ports);
    if(!opts.some(p=>p.device===cur)) opts.push({device:cur,description:"configured"});
    sel.innerHTML=opts.map(p=>`<option value="${esc(p.device)}">${esc(p.device)}${p.description&&p.device!=="simulated"?" — "+esc(p.description):""}</option>`).join("");
    sel.value=(keep && opts.some(p=>p.device===keep))?keep:cur;
    $("#octolink").textContent=`now: ${cur==="simulated"?"simulated":"REAL Octopus on "+cur+(r.hybrid?" (hybrid: pumps on MCP23017, scales, servo simulated)":"")}${r.connected?"":" · not connected"}`;
  }catch(e){}
}
$("#octoports_refresh").onclick=loadOctoPorts;
$("#octoconnect").onclick=()=>{const p=$("#octoport").value;
  api("/api/admin/octopus/port","POST",{port:p}).then(()=>{toast(p==="simulated"?"Using the simulated Octopus":`Connected to the Octopus on ${p}`);loadOctoPorts();refresh();}).catch(e=>{toast(e.message,true);loadOctoPorts();});};
loadOctoPorts();
$$("[data-g]").forEach(b=>{ if(b.tagName==="BUTTON") b.onclick=()=>act("/api/admin/octopus/send",{line:b.dataset.g}); });
$("#gform").onsubmit=e=>{e.preventDefault();const l=$("#gline").value.trim();if(!l)return;act("/api/admin/octopus/send",{line:l}).then(r=>{if(r?.reply)toast(r.reply.join(" | ")||"ok");});$("#gline").value="";};
$("#clearq").onclick=()=>confirm("Cancel every waiting order?")&&act("/api/admin/queue/clear",null,"Queue cleared");
$("#clean").onclick=()=>act("/api/admin/clean",{seconds:+$("#cleansec").value},"Cleaning cycle running");
$("#menuswitch").onclick=()=>act("/api/admin/menu/profile",{profile:$("#menuprof").value},"Menu switched");
$("#menutheme").onchange=()=>act("/api/admin/menu/theme",{mode:$("#menutheme").value},"Theme updated");
$("#applyload").onclick=()=>confirm("Bottles physically swapped to this menu's loadout?")&&act("/api/admin/menu/loadout",null,"Pumps mapped to loadout");

// ---------------------------------------------------------------- recipe editor
let recEditing=null;   // null = closed, "" = new drink, id = editing
function renderRecipes(r){
  if(!r) return;
  if(document.activeElement!==$("#ice_def")) $("#ice_def").value=r.ice_reduction_default;
  $("#recsum").textContent=`· ${r.drinks.length} drinks, ${r.drinks.filter(x=>x.hidden).length} hidden`;
  $("#recipes").innerHTML=r.drinks.map(x=>`<tr class="${x.hidden?"muted":""}"><td><b>${esc(x.emoji)} ${esc(x.name)}</b><div class="small muted">${x.source==="custom"?"your drink":x.source==="edited"?"built-in, edited":"built-in"}${x.available?"":" · ⚠️ "+esc(x.reason)}</div></td>
    <td class="small">${Object.entries(x.ingredients).map(([k,v])=>esc((r.ingredients.find(i=>i.id===k)||{name:k}).name)+" "+v+" ml").join(", ")}</td>
    <td class="small">${x.spin?"spin "+x.mix_s+" s":"no spin"} · ${x.ice==="always"?"ice always "+x.ice_g+" g":x.ice==="optional"?"ice optional ("+(x.ice_default?"default ice":"default no ice")+", -"+(x.ice_reduction_pct??r.ice_reduction_default)+"% liquid)":"no ice"}</td>
    <td>${x.hidden?"hidden":"shown"}</td>
    <td class="row-gap"><button class="sbtn" data-redit="${x.id}">Edit</button><button class="sbtn" data-rhide="${x.id}" data-to="${x.hidden?0:1}">${x.hidden?"Show":"Hide"}</button><button class="sbtn" data-rdel="${x.id}">Delete</button></td></tr>`).join("");
  $("#recremoved").innerHTML=r.removed.length?"Removed built-in drinks: "+r.removed.map(x=>`${esc(x.name)} <button class="sbtn" data-rrestore="${x.id}">Restore</button>`).join(" ")+` <button class="sbtn" data-rrestore="">Restore all built-ins</button>`:"";
  $("#ingtags").innerHTML=r.ingredients.map(i=>`<span class="tag">${esc(i.name)}${i.pumps.length?" · pump "+i.pumps.join(","):""}${i.custom&&!i.used_by&&!i.pumps.length?` <a href="#" data-idel="${i.id}">remove</a>`:""}</span>`).join(" ");
  $$("[data-redit]").forEach(b=>b.onclick=()=>openRecForm(b.dataset.redit));
  $$("[data-rhide]").forEach(b=>b.onclick=()=>act("/api/admin/recipes/"+b.dataset.rhide+"/hidden",{hidden:b.dataset.to==="1"},b.dataset.to==="1"?"Hidden from the menu":"Shown on the menu"));
  $$("[data-rdel]").forEach(b=>b.onclick=()=>{const d=r.drinks.find(x=>x.id===b.dataset.rdel); if(confirm("Delete "+d.name+"?"+(d.source==="custom"?"":" (a built-in drink stays deleted; you can restore it below)"))) recCall("DELETE","/api/admin/recipes/"+d.id,null,"Drink deleted");});
  $$("[data-rrestore]").forEach(b=>b.onclick=()=>act("/api/admin/recipes-restore",{id:b.dataset.rrestore||null},"Restored"));
  $$("[data-idel]").forEach(a=>a.onclick=e=>{e.preventDefault();recCall("DELETE","/api/admin/ingredients/"+a.dataset.idel,null,"Ingredient removed");});
}
function recCall(method,path,body,msg){ return api(path,method,body).then(r=>{msg&&toast(msg);refresh();return r;}).catch(e=>{toast(e.message,true);}); }
function recRow(ing="",ml=""){
  const opts=(data?.recipes?.ingredients||[]).map(i=>`<option value="${i.id}" ${i.id===ing?"selected":""}>${esc(i.name)}${i.pumps.length?"":" (no pump)"}</option>`).join("");
  const row=document.createElement("div"); row.className="row-gap r_row"; row.style.margin="4px 0";
  row.innerHTML=`<select class="r_ing" style="width:auto;min-width:160px">${opts}</select><input class="num r_ml" type="number" min="0" max="500" step="1" value="${ml}" placeholder="ml"> ml <button class="sbtn r_rm" type="button">✕</button>`;
  row.querySelector(".r_rm").onclick=()=>row.remove();
  $("#r_ings").appendChild(row);
}
function openRecForm(id){
  const r=data?.recipes; if(!r) return;
  const d=id?r.drinks.find(x=>x.id===id):null; recEditing=id||"";
  $("#recformtitle").textContent=d?"Edit "+d.name:"New drink";
  $("#r_name").value=d?d.name:""; $("#r_emoji").value=d?d.emoji:""; $("#r_desc").value=d?d.description:"";
  $("#r_glass").value=d?d.glass:""; $("#r_finish").value=d?(d.finish||d.garnish):"";
  $("#r_ice").value=d?d.ice_g:100; $("#r_icemode").value=d?d.ice:"always"; $("#r_icedef").value=d&&d.ice_default?"1":"0"; $("#r_icered").value=d&&d.ice_reduction_pct!=null?d.ice_reduction_pct:""; syncIceFields(); $("#r_mixs").value=d&&d.spin?d.mix_s:10; $("#r_spin").checked=!!(d&&d.spin);
  $("#r_ings").innerHTML=""; const ents=d?Object.entries(d.ingredients):[]; (ents.length?ents:[["",""]]).forEach(([k,v])=>recRow(k,v));
  $("#recform").hidden=false; $("#recform").scrollIntoView({behavior:"smooth",block:"nearest"});
}
function syncIceFields(){ const m=$("#r_icemode").value; $("#r_icegrp").style.display=m==="none"?"none":""; $("#r_optgrp").style.display=m!=="optional"?"none":""; }
$("#r_icemode").onchange=syncIceFields;
$("#ice_defsave").onclick=()=>act("/api/admin/recipes-ice",{reduction_pct:+$("#ice_def").value},"Default ice reduction saved");
$("#recnew").onclick=()=>openRecForm("");
$("#r_addrow").onclick=()=>recRow();
$("#r_cancel").onclick=()=>{recEditing=null;$("#recform").hidden=true;};
$("#r_save").onclick=()=>{
  const ings={}; $$("#r_ings .r_row").forEach(row=>{const k=row.querySelector(".r_ing").value, v=+row.querySelector(".r_ml").value; if(k&&v>0) ings[k]=(ings[k]||0)+v;});
  const d=recEditing?data.recipes.drinks.find(x=>x.id===recEditing):null;
  const note=$("#r_finish").value, onGarnish=!!(d&&d.garnish&&!d.finish);
  const body={name:$("#r_name").value,emoji:$("#r_emoji").value,description:$("#r_desc").value,glass:$("#r_glass").value,
    finish:onGarnish?"":note,garnish:onGarnish?note:(d?d.garnish:""),ingredients:ings,spin:$("#r_spin").checked,
    mix_s:+$("#r_mixs").value||null,ice_g:+$("#r_ice").value||0,ice:$("#r_icemode").value,ice_default:$("#r_icedef").value==="1",
    ice_reduction_pct:$("#r_icered").value===""?null:+$("#r_icered").value};
  recCall(recEditing?"PUT":"POST",recEditing?"/api/admin/recipes/"+recEditing:"/api/admin/recipes",body,"Drink saved").then(r=>{ if(r){recEditing=null;$("#recform").hidden=true;} });
};
$("#i_add").onclick=()=>recCall("POST","/api/admin/ingredients",{name:$("#i_name").value,abv:+$("#i_abv").value||0},"Ingredient added").then(r=>{ if(r){$("#i_name").value="";$("#i_abv").value=0;} });
async function refresh(){ try{ data=await api("/api/admin/status"); render(); }catch(e){} }
let scalesBusy=false;
async function scalesTick(){ if(document.hidden||!data||scalesBusy||moveBusy()||data.machine.manual) return; scalesBusy=true; try{ renderScales(await api("/api/admin/scales")); }catch(e){} finally{ scalesBusy=false; } }
let started=false;
function start(){ $("#login").hidden=true; $("#app").hidden=false; refresh(); loadOctoPorts();
  if(started) return; started=true;
  const es=new EventSource("/api/events"); let t=null; es.onmessage=()=>{clearTimeout(t);t=setTimeout(refresh,250);};
  setInterval(refresh,5000); setInterval(scalesTick,1000); }
if(PIN) api("/api/admin/login","POST").then(start).catch(showLogin); else showLogin();
