const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");
const fmt = s => esc(s).replace(/\*\*(.+?)\*\*/g,"<b>$1</b>");
const norm = q => " " + q.toLowerCase().replace(/&/g," & ").replace(/[^a-z0-9&\- ]+/g," ") + " ";
const hit = (n,k) => n.includes(" "+k+" ") || n.includes(" "+k+"s ");
const nk = k => norm(k).trim();

function findRows(n, inds){
  const types = Object.entries(D.cost_keywords).filter(([t,kws])=>kws.some(k=>hit(n,nk(k)))).map(([t])=>t);
  const cats = [...new Set(D.kbrows.map(r=>r.kategori).filter(Boolean))].filter(c=>chit(n,c,types.length>0));
  if (!cats.length && !(inds.length && types.length)) return {rows:[],total:0};
  const out = D.kbrows.filter(r=>{
    if (inds.length && r.industri && !inds.includes(r.industri)) return false;
    if (r.kategori){ if (!cats.includes(r.kategori)) return false; }
    else if (!(inds.length || cats.length)) return false;
    return !types.length || types.includes(r.jenis_kos);
  });
  const rank = r => r.kategori ? 0 : (r.industri ? 1 : 2);
  const sorted = out.map((r,i)=>[r,i]).sort((a,b)=>rank(a[0])-rank(b[0]) || a[1]-b[1]).map(x=>x[0]);
  return {rows:sorted.slice(0,D.max_rows), total:out.length};
}
function search(q, model, location){
  const n = norm(q);
  const sc = {};
  for (const [ind,kws] of Object.entries(D.aliases)){
    const c = kws.filter(k => hit(n,nk(k))).length; if (c) sc[ind]=c;
  }
  let inds = Object.keys(sc).sort((a,b)=>sc[b]-sc[a]);
  if (!inds.length){  // kategori kb-data menunjuk ke industrinya
    const cats = [...new Set(D.kbrows.map(r=>r.kategori).filter(Boolean))].filter(c=>chit(n,c));
    inds = [...new Set(D.kbrows.filter(r=>cats.includes(r.kategori) && r.industri).map(r=>r.industri))].sort();
  }
  let near = [];
  if (!inds.length) {
    const ns = Object.entries(D.near).map(([i,kws])=>[i,kws.filter(k=>hit(n,nk(k))).length]).filter(([i,c])=>c);
    const top = ns.length ? Math.max(...ns.map(x=>x[1])) : 0;
    near = ns.filter(x=>x[1]===top).map(x=>x[0]);
  }
  const ctry = Object.entries(D.countries).filter(([c,kws])=>kws.some(k=>hit(n,nk(k)))).map(([c])=>c);
  const secs = Object.entries(D.sections).filter(([no,kws])=>kws.some(k=>hit(n,nk(k)))).map(([no])=>+no).sort((a,b)=>a-b);
  const useInds = inds.length ? inds : near;
  if (!useInds.length && !ctry.length) return {records:[],rows:[],total:0,inds:[],secs,def:false,unanswered:true};
  const start = D.start_intent.some(k=>hit(n,nk(k)));
  const fr = findRows(n, useInds);
  if (inds.length === 1 && D.flow[inds[0]] && !secs.some(x=>x!==6) && (start || model)){
    return Object.assign(flowResult(n, inds[0], D.flow[inds[0]], model, location), {rows:fr.rows, total:fr.total});
  }
  const compare = inds.length >= 2 && D.compare_words.some(w=>n.includes(" "+w+" "));
  const use = compare ? (secs.length ? secs : D.compare_sections) : (secs.length ? secs : (start ? D.start_sections : D.default));
  const outInds = useInds.slice(0,2);
  const pairs = [];
  if (compare) { for (const no of use) for (const ind of outInds) pairs.push([ind,no]); }
  else { for (const ind of outInds) for (const no of use) pairs.push([ind,no]); }
  const onlyData = fr.rows.length > 0 && !secs.length && !compare && !start;  // soalan tentang kos: baris data sahaja
  const records = [];
  for (const [ind,no] of (onlyData ? [] : pairs)){ const c = (D.records[ind]||{})[no]; if (c) records.push(Object.assign({}, c, {near: !inds.length})); }
  for (const c of ctry){ if (D.regional[c]) records.push(D.regional[c]); }
  return {records,rows:fr.rows,total:fr.total,inds:outInds,secs:use,compare,def:!secs.length && useInds.length>0 && !onlyData,near:!!near.length && !inds.length,unanswered:false};
}


function matchState(n, states){
  for (const [alias, real] of Object.entries(D.state_aliases)) if (hit(n, alias)) { const s = states.find(x=>x.name===real); if (s) return s.name; }
  const s = states.find(x=>hit(n, x.name.toLowerCase())); return s ? s.name : null;
}
function matchModel(n, models){
  const sc = models.map(m => m.words.filter(w=>hit(n,w)).length), top = Math.max(0,...sc);
  if (!top || sc.filter(x=>x===top).length !== 1) return -1;
  return sc.indexOf(top);
}
function flowResult(n, ind, fd, model, location){
  const names = fd.models.map(m=>m.name);
  let mi = names.indexOf(model); if (mi < 0) mi = matchModel(n, fd.models);
  const base = {mode:"flow",inds:[ind],models:names,states:fd.states.map(s=>s.name),model:null,location:null,ask:null,records:[],unanswered:false};
  if (mi < 0){ base.ask = "model"; return base; }
  base.model = names[mi];
  const loc = location || matchState(n, fd.states); base.location = loc;
  const C = D.records[ind], recs = [];
  const c13 = Object.assign({}, C[13], {text: fd.models[mi].line, title: C[13].title + " (model dipilih: " + names[mi] + ")"});
  recs.push(c13);
  [12,5].forEach(no => { if (C[no]) recs.push(C[no]); });
  if (loc && loc !== "langkau"){
    if (C[8]) recs.push(C[8]);
    if (C[6]){ const st = fd.states.find(x=>x.name===loc);
      recs.push(st ? Object.assign({}, C[6], {text: st.line, title: C[6].title + " (" + loc + ")"}) : C[6]); }
  }
  base.records = recs;
  if (!loc) base.ask = "location";
  return base;
}
function recEl(c){
  const el = document.createElement("article"); el.className = "rec";
  const key = c.status === "tiada data" ? "tiada" : c.status;
  el.innerHTML =
    '<div class="ind">'+esc(c.industry_name)+(c.regional ? ' / negara' : ' / bahagian '+c.section_no)+(c.near ? ' / padanan terdekat' : '')+'</div>'+
    '<h2>'+esc(c.title)+'</h2>'+
    '<div class="body clamp">'+c.text.split("\n").filter(Boolean).map(l=>"<p>"+fmt(l.replace(/^- /,""))+"</p>").join("")+'</div>'+
    '<button type="button" class="more">Papar semua</button>'+
    '<div class="imp"><b>Maksudnya untuk bisnes awak</b>'+fmt(c.sme_implication)+'</div>'+
    '<div class="meta"><span class="pill p-'+key+'">'+esc(c.status)+'</span>'+
    (c.regulatory ? '<span class="reg">Peraturan: semak dengan pihak berkuasa</span>' : '')+
    '<span>Sumber: '+esc(c.source)+'</span><span>Data setakat: '+esc(c.data_year_month)+'</span></div>';
  const b = el.querySelector(".more"), body = el.querySelector(".body");
  b.addEventListener("click", () => { const open = body.classList.toggle("clamp"); b.textContent = open ? "Papar semua" : "Ringkaskan"; });
  return el;
}
function rowValue(r){
  if (r.status === "Tiada data" || !r.nilai_min) return "tiada data";
  return (r.nilai_min === r.nilai_max ? r.nilai_min : r.nilai_min + " hingga " + r.nilai_max) + " " + r.unit;
}
function chit(n,c,withCost){ const names=(D.category_aliases[c]||[]).concat(withCost ? (D.category_aliases_cost[c]||[]) : []); return hit(n,nk(c)) || names.some(a=>hit(n,nk(a))); }
function rowsEl(rows, total){
  const el = document.createElement("section"); el.className = "rec";
  el.innerHTML = '<div class="ind">Data kos (kb-data)</div>' +
    rows.map(r => { const key = r.status === "Tiada data" ? "tiada" : r.status;
      return '<div class="row"><div><b>'+esc(r.item)+'</b>: '+esc(rowValue(r))+'</div>'+
        '<div class="meta"><span class="pill p-'+key+'">'+esc(r.status)+'</span><span>Data: '+esc(r.tempoh_data||"tiada data")+'</span><span>'+esc(r.jenis_sumber||"tiada data")+', '+esc(r.tarikh_sumber||"tiada data")+'</span>'+
        (/^https:\/\//.test(r.sumber_url||"") ? '<a href="'+esc(r.sumber_url)+'" target="_blank" rel="noopener noreferrer">sumber</a>' : '')+'</div>'+(r.nota ? '<div class="nota">Nota: '+esc(r.nota)+'</div>' : '')+'</div>'; }).join("") +
    (total > rows.length ? '<p class="hint">'+(total-rows.length)+' baris lagi tidak dipaparkan. Nyatakan jenis kos untuk menapis.</p>' : '');
  return el;
}
function askBox(text, options, onPick, skip){
  const a = document.createElement("div"); a.className = "ask";
  a.innerHTML = '<b>'+esc(text)+'</b>';
  const row = document.createElement("div"); row.className = "chips";
  options.forEach(o => { const b = document.createElement("button"); b.type="button"; b.className="chip"; b.textContent=o; b.addEventListener("click",()=>onPick(o)); row.appendChild(b); });
  if (skip){ const b = document.createElement("button"); b.type="button"; b.className="chip skip"; b.textContent="Langkau"; b.addEventListener("click",()=>onPick("langkau")); row.appendChild(b); }
  a.appendChild(row); return a;
}
function renderFlow(r, q, model, location){
  const out = $("out"), st = $("status");
  if (r.ask === "model"){
    st.textContent = "Industri: " + D.names[r.inds[0]] + ". Satu soalan dahulu supaya rekod yang dipapar tepat.";
    out.appendChild(askBox("Cara jual yang mana? (angka modal berbeza mengikut model)", r.models, m => render(q, m, null)));
    return;
  }
  st.textContent = "Industri: " + D.names[r.inds[0]] + ", model: " + r.model + (r.location ? (r.location === "langkau" ? (window.__lokasiPilih && !window.__lokasiPilih.kb ? ", lokasi dipilih: " + window.__lokasiPilih.negeri + (window.__lokasiPilih.daerah ? " (" + window.__lokasiPilih.daerah + ")" : "") + " (KB belum ada baris negeri ini, jawapan umum Malaysia)" : ", lokasi: dilangkau (jawapan umum Malaysia)") : ", lokasi: " + r.location) : "") + ". " + r.records.length + " rekod.";
  r.records.forEach(c => out.appendChild(recEl(c)));
  if (r.rows && r.rows.length) out.appendChild(rowsEl(r.rows, r.total));
  if (r.ask === "location") out.appendChild(window.__lokasiGps && D.lokasi ? lokasiBox(r, q) : askBox("Lokasi? (boleh langkau; jika langkau, jawapan umum Malaysia)", r.states, l => render(q, r.model, l), true));
}
// Nama negeri KB bagi pilihan senarai (cermin flow.negeri_kb): KL dan Penang dipetakan; negeri tanpa baris KB jadi "langkau" (jawapan umum Malaysia).
function negeriKb(nama, states){
  let k = String(nama || "").toLowerCase(); if (k.indexOf("w.p. ") === 0) k = k.slice(5);
  const calon = D.state_aliases[k] || nama;
  const s = states.find(x => x.name === calon); return s ? s.name : null;
}
function lokasiBox(r, q){
  const a = document.createElement("div"); a.className = "ask";
  a.innerHTML = '<b>Lokasi? Pilih negeri dan daerah, atau guna GPS (boleh langkau; jika langkau, jawapan umum Malaysia)</b>';
  const mk = (id, ph) => { const x = document.createElement("select"); x.id = id; x.className = "chip"; const o = document.createElement("option"); o.value = ""; o.textContent = ph; x.appendChild(o); return x; };
  const sn = mk("lokNegeri", "Pilih negeri"), sd = mk("lokDaerah", "Daerah (pilihan)"), msg = document.createElement("p"); msg.className = "hint";
  D.lokasi.forEach(x => { const o = document.createElement("option"); o.value = x.negeri; o.textContent = x.negeri; sn.appendChild(o); });
  sn.addEventListener("change", () => {
    sd.textContent = ""; const o = document.createElement("option"); o.value = ""; o.textContent = "Daerah (pilihan)"; sd.appendChild(o);
    const x = D.lokasi.find(y => y.negeri === sn.value);
    (x ? x.daerah : []).forEach(d => { const e = document.createElement("option"); e.value = d; e.textContent = d; sd.appendChild(e); });
  });
  const pakai = (negeri, daerah) => {
    const kb = negeriKb(negeri, r.states.map(n => ({name: n})));
    window.__lokasiPilih = {negeri, daerah: daerah || null, kb: !!kb};
    render(q, r.model, kb || "langkau");
  };
  const row = document.createElement("div"); row.className = "chips";
  const btn = (t, cls, fn) => { const b = document.createElement("button"); b.type = "button"; b.className = "chip " + (cls || ""); b.textContent = t; b.addEventListener("click", fn); row.appendChild(b); return b; };
  btn("Guna pilihan ini", "", () => { if (!sn.value) { msg.textContent = "Pilih negeri dahulu."; return; } pakai(sn.value, sd.value); });
  btn("Langkau", "skip", () => { window.__lokasiPilih = null; render(q, r.model, "langkau"); });
  const setuju = document.createElement("input"); setuju.type = "checkbox"; setuju.id = "lokSetuju";
  const lab = document.createElement("label"); lab.className = "hint"; lab.htmlFor = "lokSetuju";
  lab.textContent = " Saya setuju lokasi peranti dibaca sekali untuk mencadangkan daerah. Koordinat tidak disimpan; saya akan sahkan padanan.";
  const wrap = document.createElement("div"); wrap.appendChild(setuju); wrap.appendChild(lab);
  const gps = btn("Guna lokasi saya (GPS)", "", () => {
    if (!setuju.checked) { msg.textContent = "Tandakan persetujuan dahulu."; return; }
    if (!navigator.geolocation || !/^https?:$/.test(location.protocol)) { msg.textContent = "GPS tidak tersedia di sini. Pilih daripada senarai."; return; }
    msg.textContent = "Mencari lokasi...";
    navigator.geolocation.getCurrentPosition(p => {
      fetch("/api/lokasi/gps" + location.search, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({lat: p.coords.latitude, lon: p.coords.longitude, setuju: true})})
        .then(x => x.json()).then(j => {
          if (!j.ok){ msg.textContent = j.message || "Tidak dapat memadankan lokasi. Pilih daripada senarai."; return; }
          msg.textContent = j.message;
          const c = document.createElement("div"); c.className = "chips";
          const b1 = document.createElement("button"); b1.type = "button"; b1.className = "chip"; b1.textContent = "Betul"; b1.addEventListener("click", () => pakai(j.negeri, j.daerah));
          const b2 = document.createElement("button"); b2.type = "button"; b2.className = "chip skip"; b2.textContent = "Pilih lain"; b2.addEventListener("click", () => { c.remove(); });
          c.appendChild(b1); c.appendChild(b2); a.appendChild(c);
        }).catch(() => { msg.textContent = "Tidak dapat menghubungi pelayan. Pilih daripada senarai."; });
    }, () => { msg.textContent = "Lokasi tidak dibenarkan atau tidak tersedia. Pilih daripada senarai."; }, {timeout: 10000, maximumAge: 0});
  });
  a.appendChild(sn); a.appendChild(sd); a.appendChild(row); a.appendChild(wrap); a.appendChild(msg); return a;
}
const log = [];

// ========== KIRAAN (hantar ke pelayan jika ada; senyap jika halaman dibuka sebagai fail) ==========
const STOP = new Set(["yang","untuk","dengan","dari","dalam","saya","nak","boleh","macam","mana","apa","berapa","adalah","atau","kita","awak","anda","kepada","pada","juga","ini","itu","ada","tak","tidak","akan"]);
function clientId(){
  try { let c = localStorage.getItem("mt_cid"); if (!c){ c = Math.random().toString(36).slice(2) + Date.now().toString(36); localStorage.setItem("mt_cid", c); } return c; }
  catch(e){ window.__cid = window.__cid || Math.random().toString(36).slice(2); return window.__cid; }
}
function topicOf(q, answered){
  const words = norm(q).trim().split(/\s+/).filter(Boolean);
  if (answered){
    const known = new Set(Object.values(D.sections).flat().map(k => nk(k)));
    return words.filter(w => known.has(w)).slice(0,3).join(" ");
  }
  return words.filter(w => w.length >= 4 && !STOP.has(w) && !/\d/.test(w)).slice(0,3).join(" ");
}
function track(r, q){
  if (window.__noTrack || !/^https?:$/.test(location.protocol)) return;
  const ev = {kind:"query", source: window.ENGINE_SOURCE || "public", client_id: clientId(), mode: r.mode || (r.compare ? "compare" : "records"),
              unanswered: !!r.unanswered, industries: r.inds || [], topic: topicOf(q, !r.unanswered)};
  try { fetch("/api/event", {method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify(ev), keepalive:true}).catch(()=>{}); } catch(e){}
}
function render(q, model, location){
  const r = search(q, model, location), out = $("out"), st = $("status");
  if (model === undefined && location === undefined) track(r, q);
  out.textContent = "";
  if (r.unanswered){
    st.textContent = "";
    const d = document.createElement("div"); d.className="empty";
    d.textContent = D.unanswered_msg + D.kumpulan.filter(k => k[2].length).map(k => k[1]).join(", ") + ".";
    out.appendChild(d);
    if (!log.includes(q)) log.push(q);
    $("log").hidden = false; $("loglist").textContent = "";
    log.forEach(x => { const li=document.createElement("li"); li.textContent=x; $("loglist").appendChild(li); });
    return;
  }
  if (r.mode === "flow"){ renderFlow(r, q, model, location); return; }
  st.textContent = (r.near ? "Padanan terdekat, bukan padanan tepat. Sila sahkan sama ada ia sesuai. " : "") + (r.compare ? "Bahagian sama untuk " + D.names[r.inds[0]] + " dan " + D.names[r.inds[1]] + ", disusun bahagian demi bahagian. Perbandingan ayat ialah kerja model kelak. " : "") + (r.def ? "Tiada bahagian dinyatakan, papar " + (r.secs.includes(12) ? "modal, lesen, peluang masuk dan risiko. " : "saiz pasaran, modal permulaan dan risiko. ") : "") + r.records.length + " rekod dijumpai" + (r.rows.length ? ", " + r.total + " baris data kos." : ".");
  r.records.forEach(c => out.appendChild(recEl(c)));
  if (r.rows.length) out.appendChild(rowsEl(r.rows, r.total));
}

function initEngine(opts){
  opts = opts || {};
  if ($("asof")) $("asof").textContent = "Status dikira pada " + D.as_of + "; tarikh data setiap angka ada pada jawapan jika diketahui. 'Anggaran' bermaksud belum bersumber penuh.";
  const ex = ["berapa modal buka kedai makan","risiko perniagaan tudung","lesen untuk kafe","harga pasaran minyak wangi","bandingkan kedai makan dengan tuisyen dari segi modal","nak buka kedai mee goreng","macam mana nak buat aplikasi telefon"];
  ex.forEach(t => { const b=document.createElement("button"); b.type="button"; b.className="chip"; b.textContent=t;
    b.addEventListener("click",()=>{ $("q").value=t; render(t); }); $("chips").appendChild(b); });
  $("f").addEventListener("submit", e => { e.preventDefault(); const q=$("q").value.trim(); if(q) render(q); });
  if (!opts.noAutoRender){ $("q").value = ex[0]; window.__noTrack = true; render(ex[0]); window.__noTrack = false; }  // paparan awal bukan soalan pengguna
}
