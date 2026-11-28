/* Musica - base.js
   Estat, utilitats, avisos, feines, Activitat (barra lateral), reproductor, peces comunes i navegacio. */
"use strict";

/* ==========================================================================
   Musica - la finestra
   Parla amb Python a traves de window.pywebview.api (vegeu app/api.py).
   Tot el que triga es una "feina": es demana amb api.comenca() i se'n
   pregunta l'estat cada mig segon (vegeu feina()).

   El cami d'una canco:  1 Descarregar -> 2 Comprovar -> 3 Ordenar
   ========================================================================== */

const S = {
  ini: null, vista: "inici",
  feinaAct: null,         // feina exclusiva en curs (la del bloc d'Activitat)
  historial: [],
  llistes: null, seleccio: new Set(), preferides: new Set(), nomesPreferides: false,
  comparacio: null, mostraIgnorades: false, mostraTens: false, triades: new Set(),
  cerca: null, cercaTriades: {}, soulseek: null, etiquetarCom: null,
  remix: null, remixTriades: new Set(), remixFiltre: { text: "", genere: "", energia: "", amaga: true },
  qualitat: null, qualTriades: new Set(), millors: null,
  etiq: null, etiqDec: {}, etiqFets: new Set(), dup: null, dupDec: {},
  moure: null, moureEdits: {}, moureTriades: new Set(), moureFiltre: "totes",
  tauler: null, sonant: null,
};

const api = () => window.pywebview.api;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ico = (n) => `<svg><use href="#i-${n}"/></svg>`;
const num = (n) => (n ?? 0).toLocaleString("ca-ES");
const mmss = (s) => (s && isFinite(s) ? `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}` : "0:00");
const dorm = (ms) => new Promise((r) => setTimeout(r, ms));
const vista = () => $("#vista");
const q = (v) => h(JSON.stringify(v));
const ENERGIES = ["+0", "+1", "+2", "+3", "+4"];

/* ------------------------------------------------------------------ avisos */
function toast(text, tipus = "", enClicar = null) {
  const d = document.createElement("div");
  d.className = "toast " + tipus + (enClicar ? " clicable" : "");
  d.innerHTML = text;
  d.onclick = () => { if (enClicar) enClicar(); d.remove(); };
  $("#toasts").appendChild(d);
  setTimeout(() => d.remove(), tipus === "err" || enClicar ? 9000 : 4500);
}
function modal(html, { tanca = true, ample = false, classe = "" } = {}) {
  const c = $("#modal-caixa");
  c.innerHTML = html;
  c.className = "modal-caixa" + (ample ? " ample" : "") + (classe ? " " + classe : "");
  $("#modal").hidden = false;
  $("#modal").onclick = tanca ? (e) => { if (e.target.id === "modal") tancaModal(); } : null;
  return c;
}
function tancaModal() { $("#modal").hidden = true; $("#modal-caixa").innerHTML = ""; }
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !$("#modal").hidden && $("#modal").onclick) tancaModal();
});
function pregunta(titol, text, botons) {
  return new Promise((res) => {
    const m = modal(`<h2>${titol}</h2><div class="suau">${text}</div>
      <div class="fila dreta mt2">${botons.map((b, i) => `<button class="btn ${b.cls || ""}" data-i="${i}">${b.text}</button>`).join("")}</div>`, { tanca: false });
    $$("button[data-i]", m).forEach((b) => (b.onclick = () => { tancaModal(); res(botons[+b.dataset.i].valor); }));
  });
}
const confirma = (titol, text, ok = "D'acord") => pregunta(titol, text, [{ text: "Cancel·lar", valor: false, cls: "fantasma" }, { text: ok, valor: true, cls: "prim" }]);

/* ------------------------------------------------------------------ feines */
const LLEUGERES = ["etiquetar_aplica", "llistes", "tauler", "candidates_remix", "cerca_spotify", "compara", "per_moure", "rekordbox", "connecta_spotify", "diagnostic"];

// Una feina que ha acabat, o que s'ha aturat o ha fallat pero porta el que havia fet fins aleshores
const teResultat = (e) => !!(e && e.resultat && ["fet", "aturada", "error"].includes(e.estat));

/* Engega una feina i en segueix l'estat. 'enParcial(acumulat, e)' es crida cada
   cop que arriba alguna cosa nova del resultat parcial (el que la feina porta
   trobat fins ara), perque la vista ho pugui anar ensenyant. */
async function feina(tipus, params = {}, { silenci = false, enParcial = null } = {}) {
  const r = await api().comenca(tipus, params);
  if (!r || r.error) { toast(h(r ? r.error : "No s'ha pogut començar"), "err"); return null; }
  const id = r.id;
  let desde = 0, ja = {};
  const log = [], acum = {};
  const principal = !LLEUGERES.includes(tipus);
  if (principal) comencaActivitat({ id, tipus, titol: params._titol || tipus, log, parcial: acum });
  for (;;) {
    await dorm(450);
    const e = await api().feina(id, desde, ja);
    if (!e) return null;
    log.push(...e.log);
    desde = e.log_n;
    if (e.parcial) {
      const nou = Object.entries(e.parcial).some(([k, v]) => (Array.isArray(v) ? v.length : acum[k] !== v));
      for (const [k, v] of Object.entries(e.parcial)) {
        if (Array.isArray(v)) (acum[k] = acum[k] || []).push(...v); else acum[k] = v;
      }
      ja = e.parcial_n || ja;
      if (nou) {
        if (enParcial) { try { enParcial(acum, e); } catch (err) { console.error(err); } }
        if (principal && S.vista === "activitat" && S.feinaAct && S.feinaAct.id === id) pintaResultat({ tipus, estat: "corrent", resultat: acum });
      }
    }
    if (principal) pintaActivitat(e);
    if (S.vista === "activitat" && S.feinaAct && S.feinaAct.id === id) pintaConsola(log, e);
    if (e.estat !== "corrent") {
      e.logComplet = log;
      if (principal) {
        acabaActivitat(e); S.historial.unshift(e); S.historial = S.historial.slice(0, 10);
        if (S.vista === "activitat" && S.feinaAct && S.feinaAct.id === id) VISTES.activitat();
      }
      const veure = principal ? () => { S.feinaAct = e; mostra("activitat"); } : null;
      if (e.estat === "error" && !silenci) toast("<b>Error</b><br>" + h(e.error) + (veure ? "<br><small>Clica per veure el detall</small>" : ""), "err", veure);
      else if (e.estat === "aturada" && !silenci) toast(e.resultat ? "Aturat. Es conserva el que s'havia fet fins ara." : "Aturat.", "avis", e.resultat && veure);
      else if (e.estat === "fet" && principal && S.vista !== "activitat") toast(`<b>Fet:</b> ${h(e.titol)}<br><small>Clica per veure el resultat</small>`, "ok", veure);
      return e;
    }
  }
}

function comencaActivitat(f) {
  S.feinaAct = f;
  document.body.classList.add("treballant");
  $("#act").classList.remove("fet");
  $("#act-det").textContent = f.titol;
  $("#act-barra-p").hidden = false;
  $("#act-barra").style.width = "0";
  $("#act-atura").hidden = false;
  $("#act-atura").onclick = (e) => { e.stopPropagation(); api().atura(f.id); };
}
function pintaActivitat(e) {
  const pct = e.total ? Math.min(100, (100 * e.fet) / e.total) : null;
  $("#act-det").textContent = `${e.titol}${pct != null ? ` · ${Math.round(pct)}%` : ""}`;
  $("#act-det").title = e.text || "";
  $("#act-barra-p").classList.toggle("indet", pct == null);
  if (pct != null) $("#act-barra").style.width = pct + "%";
}
function acabaActivitat(e) {
  document.body.classList.remove("treballant");
  $("#act").classList.add("fet");
  $("#act-atura").hidden = true;
  $("#act-barra-p").hidden = true;
  $("#act-det").textContent = ({ fet: "Fet: ", error: "Error: ", aturada: "Aturat: " }[e.estat] || "") + e.titol;
}

/* ------------------------------------------------------------------ reproductor */
const audio = () => $("#audio");
async function reprodueix(path, boto = null) {
  if (S.sonant === path && !audio().paused) { audio().pause(); return; }
  if (S.sonant === path) { audio().play(); return; }
  if (boto) {   // la cua son les cancons de la mateixa taula (o pantalla), en l'ordre que surten
    const ambit = boto.closest("table") || vista();
    S.cua = [...new Set($$("[data-play]", ambit).map((b) => JSON.parse(b.dataset.play)))];
  } else if (!S.cua || !S.cua.includes(path)) S.cua = [path];
  const r = await api().audio(path);
  if (!r || !r.url) return toast("No trobo el fitxer.", "err");
  S.sonant = path;
  $("#reproductor").hidden = false;
  document.body.classList.add("amb-rp");
  $("#rp-titol").textContent = r.titol || path.split(/[\\/]/).pop();
  $("#rp-artista").textContent = r.artista || "";
  $("#rp-cov").style.backgroundImage = r.caratula && r.caratula.src ? `url("${r.caratula.src}")` : "";
  $("#rp-khz").innerHTML = r.khz != null ? `<span class="etiqueta ${r.khz < S.ini.config.qualitat.khz_minim ? "err" : "ok"}">${r.khz.toFixed(1)} kHz</span>` : "";
  audio().src = r.url;
  audio().play().catch(() => toast("Aquest format no es pot reproduir aquí.", "avis"));
  marcaSonant();
  pintaCua();
}
function saltaCua(d) {
  const i = (S.cua || []).indexOf(S.sonant);
  const seg = S.cua && S.cua[i + d];
  if (seg) reprodueix(seg);
  else if (d < 0) audio().currentTime = 0;
}
function pintaCua() {
  const i = (S.cua || []).indexOf(S.sonant), n = (S.cua || []).length;
  $("#rp-ant").disabled = i <= 0 && audio().currentTime < 3;
  $("#rp-seg").disabled = i < 0 || i >= n - 1;
}
function marcaSonant() {
  $$("tr.sonant").forEach((t) => t.classList.remove("sonant"));
  $$("[data-play]").forEach((b) => {
    const es = S.sonant && JSON.parse(b.dataset.play) === S.sonant;
    b.innerHTML = ico(es && !audio().paused ? "pausa" : "play");
    if (es) b.closest("tr")?.classList.add("sonant");
  });
}
function lligaReproductor() {
  const a = audio(), pos = $("#rp-pos"), vol = $("#rp-vol");
  const pinta = (el) => el.style.setProperty("--p", (100 * el.value) / el.max + "%");
  a.volume = 0.85; pinta(vol);
  a.ontimeupdate = () => { if (!S.arrossega && a.duration) { pos.value = (1000 * a.currentTime) / a.duration; pinta(pos); } $("#rp-ara").textContent = mmss(a.currentTime); };
  a.onloadedmetadata = () => ($("#rp-dur").textContent = mmss(a.duration));
  a.onplay = a.onpause = () => { $("#rp-play").innerHTML = ico(a.paused ? "play" : "pausa"); marcaSonant(); };
  a.onended = () => { marcaSonant(); saltaCua(1); };
  $("#rp-ant").onclick = () => (audio().currentTime > 3 ? (audio().currentTime = 0) : saltaCua(-1));
  $("#rp-seg").onclick = () => saltaCua(1);
  pos.oninput = () => { S.arrossega = true; pinta(pos); };
  pos.onchange = () => { if (a.duration) a.currentTime = (pos.value / 1000) * a.duration; S.arrossega = false; };
  vol.oninput = () => { a.volume = vol.value / 100; pinta(vol); };
  $("#rp-play").onclick = () => (a.paused ? a.play() : a.pause());
  $("#rp-espectre").onclick = () => S.sonant && mostraEspectre(S.sonant);
  $("#rp-tanca").onclick = () => { a.pause(); a.removeAttribute("src"); S.sonant = null; $("#reproductor").hidden = true; document.body.classList.remove("amb-rp"); marcaSonant(); };
  document.addEventListener("keydown", (e) => {
    if (e.code === "Space" && S.sonant && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) { e.preventDefault(); a.paused ? a.play() : a.pause(); }
  });
}

async function mostraEspectre(path) {
  const m = modal(`<div class="fila mb"><h2 style="margin:0">Espectre</h2><span class="espai"></span><button class="ico" onclick="tancaModal()">${ico("x")}</button></div>
    <div class="buit-gran"><div class="vinil gira"><span></span></div>Analitzant la cançó sencera...</div>`, { ample: true, classe: "espectre" });
  const r = await api().espectre(path);
  if (!$("#modal-caixa") || $("#modal").hidden) return;
  if (r.error) { m.innerHTML = `<h2>Espectre</h2><p class="suau">${h(r.error)}</p><div class="fila dreta"><button class="btn" onclick="tancaModal()">Tancar</button></div>`; return; }
  const ny = r.nyquist || 22.05, dur = r.durada || 0;
  const y = (khz) => (1 - khz / ny) * 100;                     // % des de dalt
  const dolenta = r.khz != null && r.khz < r.minim;
  const kticks = [2, 5, 8, 11, 14, 16, 18, 20, 22];
  const tticks = [0, 1, 2, 3, 4, 5].map((i) => (dur * i) / 5);
  m.innerHTML = `<div class="fila mb"><div><h2 style="margin:0">${h(r.titol || r.nom)}</h2><div class="suau">${h(r.artista || "")}${r.br ? ` · ${r.br} kbps` : ""} · ${mmss(dur)}</div></div><span class="espai"></span>
      ${r.khz != null ? `<span class="etiqueta ${dolenta ? "err" : "ok"}" style="font-size:14px;padding:4px 12px">Tall a ${r.khz.toFixed(1)} kHz</span>` : ""}
      <button class="btn" data-play-ext='${q(path)}'>${ico("play")}Escoltar</button><button class="ico" onclick="tancaModal()">${ico("x")}</button></div>
    <div class="esp-marc">
      <div class="esp-y">${kticks.map((k) => `<span style="top:${y(k)}%">${k} kHz</span>`).join("")}</div>
      <div class="esp-zona" id="esp-zona">
        <img class="espectre-img" src="${r.src}" alt="espectrograma" draggable="false">
        ${kticks.map((k) => `<i class="esp-guia" style="top:${y(k)}%"></i>`).join("")}
        <div class="esp-linia minim" style="top:${y(r.minim)}%"><span>mínim ${r.minim} kHz</span></div>
        ${r.khz != null ? `<div class="esp-linia tall ${dolenta ? "dolenta" : ""}" style="top:${y(r.khz)}%"><span>tall ${r.khz.toFixed(1)} kHz</span></div>` : ""}
        <div class="esp-creu" id="esp-creu" hidden><i class="h"></i><i class="v"></i><b id="esp-info"></b></div>
      </div>
      <div></div>
      <div class="esp-x">${tticks.map((t, i) => `<span style="left:${i * 20}%">${mmss(t)}</span>`).join("")}</div>
    </div>
    <p class="suau petit mt">${dolenta ? `<b style="color:var(--err)">Sospitosa:</b> per sobre de ${r.khz.toFixed(1)} kHz no hi ha res. Un mp3 de 320 de debò arriba a ~20 kHz; aquesta segurament ve d'un mp3 pitjor recodificat.` : "La línia verda és on s'acaba el so; la blava discontínua, el mínim que demanes. Si el so arriba fins a dalt de tot, és bona."} Passa el ratolí per sobre per llegir la freqüència i el moment.</p>`;
  $("[data-play-ext]", m).onclick = () => reprodueix(path);
  const zona = $("#esp-zona", m), creu = $("#esp-creu", m), info = $("#esp-info", m);
  zona.onmousemove = (ev) => {
    const rc = zona.getBoundingClientRect();
    const fx = Math.min(1, Math.max(0, (ev.clientX - rc.left) / rc.width)), fy = Math.min(1, Math.max(0, (ev.clientY - rc.top) / rc.height));
    creu.hidden = false;
    creu.style.setProperty("--x", fx * 100 + "%");
    creu.style.setProperty("--y", fy * 100 + "%");
    info.textContent = `${((1 - fy) * ny).toFixed(1)} kHz · ${mmss(fx * dur)}`;
    info.classList.toggle("esquerra", fx > 0.8);
  };
  zona.onmouseleave = () => (creu.hidden = true);
}

/* ------------------------------------------------------------------ peces comunes */
function cover(src, mida = 42) {
  return src ? `<img loading="lazy" src="${h(src)}" width="${mida}" height="${mida}" alt="">` : `<div class="sense">${ico("play")}</div>`;
}
function canco(t, extra = "") {
  return `<div class="canco">${cover(t.cover_petita || t.cover)}<div class="txt"><div class="t">${h(t.title)}</div><div class="a">${h((t.artists || []).join(", "))}${extra}</div></div></div>`;
}
function botoSpotify(t) {
  const dades = { id: t.id || "", a: (t.artists || [t.artista || ""]).join(" "), t: t.title || t.titol || "" };
  return `<button class="ico spotify" title="Escoltar a Spotify" data-spotify='${q(dades)}'>${ico("spotify")}</button>`;
}
function botonsFitxer(p, { espectre = true, mp3tag = true, carpeta = true } = {}) {
  return `<button class="ico" title="Escoltar" data-play='${q(p)}'>${ico(S.sonant === p && !audio().paused ? "pausa" : "play")}</button>` +
    (espectre ? `<button class="ico" title="Veure l'espectre (qualitat)" data-espectre='${q(p)}'>${ico("espectre")}</button>` : "") +
    (mp3tag && S.ini.programes.mp3tag ? `<button class="ico" title="Obrir amb Mp3tag" data-mp3tag='${q(p)}'>${ico("tag")}</button>` : "") +
    (carpeta ? `<button class="ico" title="Mostrar a la carpeta" data-mostra='${q(p)}'>${ico("carpeta")}</button>` : "");
}
function capEina(titol, desc, seccio, accions = "") {
  return `<div class="cap"><div><h1>${titol}</h1><p>${desc}</p></div><div class="accions">${accions}
    ${seccio ? `<button class="ico cfg" title="Configuració de ${h(titol)}" data-cfg="${seccio}">${ico("config")}</button>` : ""}</div></div>`;
}
function botonsMarca(id) {
  return `<button class="btn fantasma" data-marca="${id}">${ico("check")}Marca-les totes</button><button class="btn fantasma" data-desmarca="${id}">Desmarca-les totes</button>`;
}
function lligaMarca(id, totes, set, repinta) {
  const m = $(`[data-marca="${id}"]`), d = $(`[data-desmarca="${id}"]`);
  if (m) m.onclick = () => { totes().forEach((x) => set.add(x)); repinta(); };
  if (d) d.onclick = () => { set.clear(); repinta(); };
}
const NOMS_CARPETA = () => ({ coleccio: S.ini.noms.coleccio, noves: S.ini.noms.noves, remixos: S.ini.noms.remixos, millors: S.ini.noms.millors, rebutjats: S.ini.noms.rebutjats });
function selectorCarpeta(id, valor = "coleccio") {
  const n = NOMS_CARPETA();
  const opts = [["coleccio", n.coleccio], ["noves", n.noves], ["remixos", n.remixos], ["millors", n.millors]];
  return `<select id="${id}">${opts.map(([v, t]) => `<option value="${v}" ${v === valor ? "selected" : ""}>${h(t)}</option>`).join("")}<option value="__altra">Una altra carpeta...</option></select>`;
}
async function valorCarpeta(id) {
  const v = $("#" + id).value;
  if (v !== "__altra") return v;
  return (await api().tria_carpeta("")) || null;
}
function khzBarra(k, minim) {
  if (k == null) return `<span class="apagat petit">sense mirar</span>`;
  const pct = Math.max(4, Math.min(100, ((k - 11) / (21 - 11)) * 100));
  return `<div class="khz"><div class="pista"><i style="width:${pct}%"></i></div><b style="color:${k < minim ? "var(--err)" : "var(--ok)"}">${k.toFixed(1)}</b></div>`;
}
function barres(dades, max) {
  return `<div class="barres-h">${dades.map(([g, v]) => `<div class="b"><span title="${h(g)}">${h(g)}</span><div class="pista"><i style="width:${(v / max) * 100}%"></i></div><span>${num(v)}</span></div>`).join("")}</div>`;
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-play],[data-spotify],[data-espectre],[data-mp3tag],[data-mostra],[data-url],[data-copia],[data-cfg],[data-carpeta]");
  if (!b) return;
  e.stopPropagation();
  if (b.dataset.play) reprodueix(JSON.parse(b.dataset.play), b);
  else if (b.dataset.spotify) { const t = JSON.parse(b.dataset.spotify); api().obre_spotify(t.id || "", t.a || "", t.t || ""); }
  else if (b.dataset.espectre) mostraEspectre(JSON.parse(b.dataset.espectre));
  else if (b.dataset.mostra) api().mostra(JSON.parse(b.dataset.mostra));
  else if (b.dataset.url) api().obre_url(b.dataset.url);
  else if (b.dataset.cfg) mostra("config", b.dataset.cfg);
  else if (b.dataset.carpeta) api().obre_carpeta(b.dataset.carpeta);
  else if (b.dataset.copia !== undefined) { await navigator.clipboard.writeText(b.dataset.copia || b.textContent); toast("Copiat.", "ok"); }
  else if (b.dataset.mp3tag) { const r = await api().mp3tag([JSON.parse(b.dataset.mp3tag)]); if (!r.ok) toast(h(r.error), "err"); }
}, true);

/* ------------------------------------------------------------------ navegacio */
const VISTES = {};
function mostra(nom, ...args) {
  S.vista = nom;
  $$("#nav a, #act").forEach((a) => a.classList.toggle("actiu", a.dataset.v === nom));
  vista().scrollTop = 0;
  (VISTES[nom] || VISTES.inici)(...args);
}
$$("#nav a, #act").forEach((a) => (a.onclick = () => mostra(a.dataset.v)));
