// Turntable diagram shared by kiosk + admin. Top view, front (station A) at the bottom, CCW indexing.
function renderTurntable(el, snap, size=300){
  const c = snap.carousel; if(!c) return;
  const n = c.slots.length, R = size*0.36, cx = size/2, cy = size/2;
  const names = {}; for(const [k,v] of Object.entries(c.stations)) names[v]=k;
  const LBL = {load:"A · load / pickup", ice:"B · ice", pour:"C · pour", stir:"D · stir"};
  const ang = p => (90 - 360/n*p) * Math.PI/180;
  let h = `<div class="disc"></div>`;
  for(let p=0;p<n;p++){ if(!names[p]) continue; const a=ang(p);
    const busy = c.busy?.[names[p]] ? " ●" : "";
    h += `<div class="lbl" style="left:${cx+Math.cos(a)*(R+52)}px;top:${cy+Math.sin(a)*(R+44)}px">${LBL[names[p]]}${busy}</div>`; }
  for(const s of c.slots){ const a=ang(s.position);
    const cls = s.order_id ? (s.status==="ready"?"slot full ready":"slot full") : "slot";
    h += `<div class="${cls}" style="left:${cx+Math.cos(a)*R}px;top:${cy+Math.sin(a)*R}px">${s.order_id?`<span><b>${esc(s.guest)}</b><br>${esc(s.drink)}</span>`:`<span class="muted">${s.slot+1}</span>`}</div>`; }
  el.style.width=el.style.height=size+"px"; el.innerHTML = h;
}
