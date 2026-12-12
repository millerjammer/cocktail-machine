const $=s=>document.querySelector(s), esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let PIN=sessionStorage.getItem("cm_pin")||"", S=null, pending=null, shownPos=null;
function toast(m,err=false){const t=$("#toast");t.textContent=m;t.className="toast show"+(err?" err":"");clearTimeout(t._h);t._h=setTimeout(()=>t.className="toast",2600);}
async function act(body){
  if(!PIN){pending=body;$("#pinbox").hidden=false;$("#pin").focus();return;}
  const r=await fetch("/api/sim/action",{method:"POST",headers:{"Content-Type":"application/json","X-Admin-Pin":PIN},body:JSON.stringify(body)});
  const j=await r.json().catch(()=>({}));
  if(r.status===401){PIN="";sessionStorage.removeItem("cm_pin");pending=body;$("#pinbox").hidden=false;return;}
  if(!r.ok){toast(j.detail?.[0]?.msg||j.detail||r.statusText,true);return;}
  if(j.placed!=null) toast(`${j.placed} orders placed`);
  poll();
}
$("#pinform").onsubmit=e=>{e.preventDefault();PIN=$("#pin").value.trim();sessionStorage.setItem("cm_pin",PIN);$("#pinbox").hidden=true;if(pending){const p=pending;pending=null;act(p);}};
document.querySelectorAll("[data-a]").forEach(b=>b.onclick=()=>act({action:b.dataset.a,value:b.dataset.v?+b.dataset.v:null}));
document.querySelectorAll("#speed button").forEach(b=>b.onclick=()=>act({action:"speed",value:+b.dataset.s}));
$("#auto").onchange=e=>act({action:"auto_guests",on:e.target.checked});
$("#estop").onclick=()=>act({action:"estop",on:!(S&&S.estop)});
$("#empty").onclick=()=>act({action:"empty_bottle",pump:+$("#pumpsel").value});
fetch("/api/info").then(r=>r.json()).then(i=>{$("#mname").textContent=`${i.name} · simulator`;$("#url").textContent=`Guests scan: ${i.url}`;
  if(i.urls){$("#lguest").href=i.urls.guest;$("#lkiosk").href=i.urls.kiosk;$("#ladmin").href=i.urls.admin;}});

// ---------- turntable drawing
const R=205, SLOT_R=44;
const ang=p=>(90-p*60)*Math.PI/180;              // position 0 = front (bottom), CCW seen from above
const xy=(p,r=R)=>[Math.cos(ang(p))*r, Math.sin(ang(p))*r];
const ROLE={load:"LOAD · PICKUP",pour:"POUR",mix:"SPIN-MIX"};
function grad(c){return c&&c.length?c:["#888","#555"];}
function drawTT(s,pos){
  const t=s.turntable, svg=$("#tt"); let h="";
  h+=`<defs><radialGradient id="tg" cx="50%" cy="45%"><stop offset="0" stop-color="#2a2340"/><stop offset="1" stop-color="#15111f"/></radialGradient>
      <filter id="gl"><feGaussianBlur stdDeviation="4"/></filter></defs>`;
  // stations (fixed): all 6 stops, roles on S / N / B, scale pads marked
  const role={}; for(const [k,v] of Object.entries(t.stations)) role[v]=k;
  for(let p=0;p<t.n;p++){
    const [x,y]=xy(p,R), name=role[p], busy=!!(name&&s.busy[name]), sc=s.scales[p]!==undefined;
    if(name||sc) h+=`<circle class="stbox ${busy?"busy":""}" cx="${x}" cy="${y}" r="${SLOT_R+12}"/>`;
    const [lx,ly]=xy(p,R+(name==="mix"?100:80));
    h+=`<text class="stlbl" x="${lx}" y="${ly}" text-anchor="middle" dominant-baseline="middle">${t.labels[p]}${name?" · "+ROLE[name]:""}${sc?" ⚖ "+(s.scales[p]==null?"?":Math.round(s.scales[p])+"g"):""}</text>`;
  }
  h+=`<circle class="ring" r="${R+SLOT_R+4}" fill="url(#tg)"/>`;
  // rotating table
  h+=`<g transform="rotate(${-pos*60})">`;
  h+=`<circle r="${R-SLOT_R-14}" class="hub"/><text y="6" text-anchor="middle" class="gsub" style="font-size:12px">${t.homed?"":"NOT HOMED"}</text>`;
  for(let i=0;i<t.n;i++){
    const sl=s.slots[i], [x,y]=xy(i,R);
    h+=`<g transform="translate(${x},${y}) rotate(${pos*60})">`;
    h+=`<circle class="slotc" r="${SLOT_R}"/><text class="gsub" y="${SLOT_R-6}" text-anchor="middle">${i+1}</text>`;
    if(sl.glass){
      const c=grad(sl.colors), fill=Math.min(1,sl.grams/260), gh=56, gw=40, fy=gh*(1-fill);
      h+=`<defs><linearGradient id="lg${i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c[0]}"/><stop offset="1" stop-color="${c[1]||c[0]}"/></linearGradient>
          <clipPath id="cp${i}"><path d="M${-gw/2},${-gh/2} L${gw/2},${-gh/2} L${gw/2-5},${gh/2} L${-gw/2+5},${gh/2} Z"/></clipPath></defs>`;
      h+=`<g clip-path="url(#cp${i})"><rect x="${-gw/2}" y="${-gh/2+fy}" width="${gw}" height="${gh-fy}" fill="url(#lg${i})"/>`;
      h+=`</g><path class="gl" d="M${-gw/2},${-gh/2} L${gw/2},${-gh/2} L${gw/2-5},${gh/2} L${-gw/2+5},${gh/2} Z"/>`;
      if(sl.emoji) h+=`<text y="-${gh/2+6}" text-anchor="middle" font-size="18">${sl.emoji}</text>`;
    }
    if(sl.guest) h+=`<text class="glbl" y="${SLOT_R+16}" text-anchor="middle">${esc(sl.guest)}</text>`;
    h+=`</g>`;
  }
  h+=`</g>`;
  // pour nozzle drip
  const anyPump=s.pumps.some(p=>p.on), [px,py]=xy(t.stations.pour,R);
  h+=`<rect x="${px-18}" y="${py-SLOT_R-26}" width="36" height="14" rx="5" fill="#3a3352" stroke="#ffffff30"/>`;
  if(anyPump) for(let k=0;k<3;k++) h+=`<circle class="drip" cx="${px-8+k*8}" cy="${py-SLOT_R-6+((Date.now()/60+k*7)%20)}" r="2.5"/>`;
  // spin-mix arm + wheel at B
  const [bx,by]=xy(t.stations.mix,R), [ox,oy]=xy(t.stations.mix,R+SLOT_R+30), eng=s.mix.engaged;
  const wx=eng?bx+(ox-bx)*0.25:ox, wy=eng?by+(oy-by)*0.25:oy;
  h+=`<line x1="${ox+(ox-bx)*0.4}" y1="${oy+(oy-by)*0.4}" x2="${wx}" y2="${wy}" stroke="#cfd6e4" stroke-width="5" stroke-linecap="round"/>`;
  h+=`<circle cx="${wx}" cy="${wy}" r="13" fill="#2a2340" stroke="${s.mix.spinning?"#e9c46a":"#cfd6e4"}" stroke-width="4" ${s.mix.spinning?'stroke-dasharray="5 4"':""}/>`;
  svg.innerHTML=h;
}
function render(s){
  // speed / toggles
  document.querySelectorAll("#speed button").forEach(b=>b.classList.toggle("on",+b.dataset.s===s.speed));
  $("#auto").checked=s.auto_guests;
  $("#hint").textContent=s.auto_guests?"Auto guests ON: simulated guests put glasses down and pick drinks up by themselves. Turn it off to do it with the buttons.":"Auto guests OFF: press “Place glass” when the free puck at S is waiting, and “Take glass” when a drink is ready. Only 6 pucks: once all are full, new orders wait for a pickup.";
  const cls={idle:"",paused:"off",estop:"off",needs_home:"off",manual:"off"}[s.state]??"busy";
  $("#state").innerHTML=`<span class="dot ${cls}"></span>${esc(s.state)}`;
  $("#msg").textContent=s.message||"";
  $("#estop").classList.toggle("on",s.estop); $("#estop").querySelector("small").textContent=s.estop?"LATCHED · press to release, then Home":"press to latch";
  const pb=$("#pausebtn"); pb.dataset.a=s.paused?"resume":"pause"; pb.textContent=s.paused?"▶ Resume bar":"⏸ Pause bar";
  // bottles
  $("#bottles").innerHTML=s.pumps.map(p=>{const f=p.capacity_ml?p.level_ml/p.capacity_ml:0;return `<div class="bot ${p.on?"on":""} ${f<.15?"low":""}" title="${esc(p.name)}"><div class="b" style="--c:${p.color}"><i style="height:${Math.round(f*100)}%"></i></div><div class="n">${p.id}</div><div>${esc(p.name).slice(0,14)}</div><div>${p.level_ml} ml</div></div>`}).join("");
  const sel=$("#pumpsel"); if(!sel.options.length) sel.innerHTML=s.pumps.map(p=>`<option value="${p.id}">${p.id} · ${esc(p.name)}</option>`).join("");
  // spin-mix, scales, octopus
  const mx=s.mix; $("#mixinfo").innerHTML=`arm: <b>${esc(mx.arm)}</b>${mx.engaged?" (on the puck)":""}<br>wheel: <b>${mx.spinning?"spinning ↺↻":"still"}</b> · ${mx.strokes} strokes`;
  $("#scaleinfo").innerHTML=Object.entries(s.scales).map(([p,g])=>`${s.turntable.labels[p]}: <b>${g==null?"?":g.toFixed(1)+" g"}</b>`).join("<br>")||"none enabled";
  const o=s.octopus; $("#octosum").textContent=o.connected?"· connected":(o.killed?"· HALTED":"· disconnected");
  $("#octolog").textContent=(o.last||[]).join("\n");
  // queue
  fetch("/api/state").then(r=>r.json()).then(snap=>{
    const W={queued:"",waiting_glass:"wait",in_progress:"run",ready:"ready"};
    $("#queue").innerHTML=snap.queue.map(q=>`<div class="qi ${W[q.status]}"><div class="n">${q.status==="queued"?q.position:q.status==="ready"?"✓":"▶"}</div><div><b>${esc(q.guest)}</b><div class="small muted">${esc(q.drink)}</div></div><div class="r">${q.status==="queued"?"≈ "+fmt(q.eta_s):q.status==="waiting_glass"?"glass?":q.status==="ready"?"pickup":esc(q.station)+" "+Math.round(q.progress*100)+"%"}</div></div>`).join("")||'<div class="muted small">Queue empty. Order from the guest page or press “5 random orders”.</div>';
    $("#qsum").textContent=`· ${snap.queue.filter(q=>q.status==="queued").length} waiting · ${snap.served} served`;
  }).catch(()=>{});
  const tp=s.throughput, w=s.wait;
  $("#kpis").innerHTML=`<div class="kpi"><b>${tp.menu_drinks_per_hour??"–"}</b><span>drinks/h · model, this menu at 1×</span></div>
    <div class="kpi"><b>${tp.observed_drinks_per_hour??"–"}</b><span>drinks/h · observed (${tp.samples} samples, machine time)</span></div>
    <div class="kpi"><b>${fmt(w.eta_s)}</b><span>wait for a new order now${s.speed!==1?" (at "+s.speed+"×)":""}</span></div>
    <div class="kpi"><b>${w.queue_len}</b><span>waiting · ${w.in_flight}/6 pucks on the table</span></div>`;
  $("#batch").innerHTML=(w.batch_hint||[]).map(b=>`<div>🫙 ${esc(b)}</div>`).join("")+(w.busy?`<div>⏳ Busy bar - guests see the wait and the quickest drinks: ${w.quick.map(q=>esc(q.name)).join(", ")}</div>`:"");
}
function fmt(s){if(s==null)return"–";if(s<60)return Math.max(0,Math.round(s))+" s";const m=Math.round(s/60);return m<60?`${m} min`:`${Math.floor(m/60)} h ${m%60} min`;}
async function poll(){try{S=await (await fetch("/api/sim/state")).json();render(S);}catch(e){}}
function frame(){
  if(S){ const target=S.turntable.pos; if(shownPos==null||Math.abs(target-shownPos)>2) shownPos=target; else shownPos+=(target-shownPos)*0.35; drawTT(S,shownPos);}
  requestAnimationFrame(frame);
}
setInterval(poll,250); poll(); requestAnimationFrame(frame);
