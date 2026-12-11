// v25 turntable diagram shared by kiosk + admin + guest. Top view, front (station S, load/pickup) at the bottom.
// 6 pucks ride the table; stations are fixed: S 270° (load/pickup), D 330°, A 30°, N 90° (pour), B 150° (spin-mix), C 210°.
function renderTurntable(el, snap, size=300){
  const c = snap.carousel; if(!c) return;
  const n = c.slots.length, R = size*0.29, cx = size/2, cy = size/2;
  const labels = c.labels || ["S","D","A","N","B","C"];
  const role = {}; for(const [k,v] of Object.entries(c.stations||{})) role[v]=k;
  const WHAT = {load:"load / pickup", pour:"pour", mix:"spin-mix"};
  const scales = new Set(c.scales||[]);
  const ang = p => (270 + 360/n*p) * Math.PI/180;            // CCW from the front, math convention
  const X = (a,r)=>cx+Math.cos(a)*r, Y=(a,r)=>cy-Math.sin(a)*r;
  let h = `<div class="disc"></div>`;
  for(let p=0;p<n;p++){ const a=ang(p), r=role[p];
    const busy = r && c.busy?.[r] ? " ●" : "";
    h += `<div class="lbl${r?" st":""}" style="left:${X(a,R+0.22*size)}px;top:${Y(a,R+0.165*size)}px"><b>${labels[p]}</b>${r?` · ${WHAT[r]}`:""}${scales.has(p)?" ⚖️":""}${busy}</div>`; }
  for(const s of c.slots){ const a=ang(s.position);
    const cls = s.order_id ? (s.status==="ready"?"slot full ready":"slot full") : "slot";
    const sz = Math.max(44, size*0.19);
    h += `<div class="${cls}" style="left:${X(a,R)}px;top:${Y(a,R)}px;width:${sz}px;height:${sz}px;margin:-${sz/2}px">`+
         (s.order_id?`<span>${s.emoji?`<i>${s.emoji}</i><br>`:""}<b>${esc(s.guest)}</b><br>${esc(s.drink)}</span>`:`<span class="muted">puck ${s.slot+1}<br>free</span>`)+`</div>`; }
  el.style.width=el.style.height=size+"px"; el.innerHTML = h;
}
