/* ==========================================================================
   Musica - la finestra
   Parla amb Python a traves de window.pywebview.api (vegeu app/api.py).
   Tot el que triga es una "feina": es demana amb api.comenca() i se'n
   pregunta l'estat cada mig segon (vegeu feina()).

   El cami d'una canco:  1 Descarregar -> 2 Comprovar -> 3 Ordenar
   ========================================================================== */
"use strict";

const S = {
  ini: null, vista: "inici",
  feinaAct: null,         // feina exclusiva en curs (la del bloc d'Activitat)
  historial: [],
  llistes: null, seleccio: new Set(), preferides: new Set(), nomesPreferides: false,
  comparacio: null, mostraIgnorades: false, mostraTens: false, triades: new Set(),
  cerca: null, cercaTriades: {}, soulseek: null, etiquetarCom: null,
  remix: null, remixTriades: new Set(), remixFiltre: { text: "", genere: "", energia: "", amaga: true },
  qualitat: null, qualTriades: new Set(), millors: null,
  etiq: null, etiqDec: {}, dup: null, dupDec: {},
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
function modal(html, { tanca = true, ample = false } = {}) {
  const c = $("#modal-caixa");
  c.innerHTML = html;
  c.classList.toggle("ample", ample);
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
const LLEUGERES = ["llistes", "tauler", "candidates_remix", "cerca_spotify", "compara", "per_moure", "rekordbox", "connecta_spotify", "diagnostic"];

async function feina(tipus, params = {}, { silenci = false } = {}) {
  const r = await api().comenca(tipus, params);
  if (!r || r.error) { toast(h(r ? r.error : "No s'ha pogut començar"), "err"); return null; }
  const id = r.id;
  let desde = 0;
  const log = [];
  const principal = !LLEUGERES.includes(tipus);
  if (principal) comencaActivitat({ id, titol: params._titol || tipus, log });
  for (;;) {
    await dorm(450);
    const e = await api().feina(id, desde);
    if (!e) return null;
    log.push(...e.log);
    desde = e.log_n;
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
      else if (e.estat === "aturada" && !silenci) toast("Aturat.", "avis");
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
async function reprodueix(path) {
  if (S.sonant === path && !audio().paused) { audio().pause(); return; }
  if (S.sonant === path) { audio().play(); return; }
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
  a.onended = () => marcaSonant();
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
    <div class="buit-gran"><div class="vinil gira"><span></span></div>Descodificant la cançó...</div>`, { ample: true });
  const r = await api().espectre(path);
  if (!$("#modal-caixa") || $("#modal").hidden) return;
  if (r.error) { m.innerHTML = `<h2>Espectre</h2><p class="suau">${h(r.error)}</p><div class="fila dreta"><button class="btn" onclick="tancaModal()">Tancar</button></div>`; return; }
  const dolenta = r.khz != null && r.khz < r.minim;
  m.innerHTML = `<div class="fila mb"><div><h2 style="margin:0">${h(r.titol || r.nom)}</h2><div class="suau">${h(r.artista || "")}</div></div><span class="espai"></span>
      ${r.khz != null ? `<span class="etiqueta ${dolenta ? "err" : "ok"}" style="font-size:14px;padding:4px 12px">Tall a ${r.khz.toFixed(1)} kHz</span>` : ""}
      <button class="btn" data-play-ext='${q(path)}'>${ico("play")}Escoltar</button><button class="ico" onclick="tancaModal()">${ico("x")}</button></div>
    <img class="espectre-img" src="${r.src}" alt="espectrograma">
    <p class="suau petit mt">${dolenta ? `<b style="color:var(--err)">Sospitosa:</b> per sobre de ${r.khz.toFixed(1)} kHz no hi ha res. Un mp3 de 320 de debò arriba a ~20 kHz; aquesta segurament ve d'un mp3 pitjor recodificat.` : "La línia verda és on s'acaba el so; la blava discontínua, el mínim que demanes (" + r.minim + " kHz). Si hi ha so fins a dalt de tot, és bona."}</p>`;
  $("[data-play-ext]", m).onclick = () => reprodueix(path);
}

/* ------------------------------------------------------------------ peces comunes */
function cover(src, mida = 42) {
  return src ? `<img loading="lazy" src="${h(src)}" width="${mida}" height="${mida}" alt="">` : `<div class="sense">${ico("play")}</div>`;
}
function canco(t, extra = "") {
  return `<div class="canco">${cover(t.cover_petita || t.cover)}<div class="txt"><div class="t">${h(t.title)}</div><div class="a">${h((t.artists || []).join(", "))}${extra}</div></div></div>`;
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
  const b = e.target.closest("[data-play],[data-espectre],[data-mp3tag],[data-mostra],[data-url],[data-copia],[data-cfg],[data-carpeta]");
  if (!b) return;
  e.stopPropagation();
  if (b.dataset.play) reprodueix(JSON.parse(b.dataset.play));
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

/* ================================================================== INICI */
VISTES.inici = async () => {
  const hora = new Date().getHours();
  const salut = hora < 6 ? "Bona nit" : hora < 14 ? "Bon dia" : hora < 21 ? "Bona tarda" : "Bona nit";
  vista().innerHTML = `
    <div class="cap"><div><h1>${salut}</h1><p>Què toca fer avui i com està la col·lecció.</p></div>
      <div class="accions"><button class="btn" id="b-refresca">${ico("refresca")}Actualitzar</button></div></div>
    ${posadaAPunt()}
    ${S.ini.estructura_antiga ? `<div class="info-caixa mb fila"><div><b>Encara fas servir les carpetes antigues</b> (MUSICA, _NOU, _MILLORS...). Et proposo passar a <b>1 Noves · 2 Per revisar · 3 Col·lecció</b>.</div><span class="espai"></span><button class="btn prim" id="b-reorg">Veure la proposta</button></div>` : ""}
    <div id="tauler"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció...</div></div>`;
  $("#b-refresca").onclick = () => carregaTauler(true);
  lligaPosadaAPunt();
  if ($("#b-reorg")) $("#b-reorg").onclick = proposaReorganitzar;
  carregaTauler(false);
};
function nomFalta(f) { return { carpeta_musica: "la carpeta de música", sockseek: "el sockseek", soulseek: "l'usuari de Soulseek", spotify: "les credencials d'Spotify" }[f] || f; }

/* Llista per acabar de posar a punt el programa (nomes surt si falta alguna cosa) */
function passosPosada() {
  const f = new Set(S.ini.falta), c = S.ini.config;
  return [
    { id: "carpeta_musica", fet: !f.has("carpeta_musica"), text: "Tria la carpeta de música", boto: "Triar", fes: assistent },
    { id: "sockseek", fet: !f.has("sockseek"), text: "Baixa el sockseek (el programa que es connecta a Soulseek)", boto: "Baixar-lo", fes: async () => { const e = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (e && e.estat === "fet") { S.ini = await api().estat_inicial(); mostra("inici"); } } },
    { id: "soulseek", fet: !f.has("soulseek"), text: "Posa l'usuari i la contrasenya de Soulseek", boto: "Posar-los", fes: () => mostra("config", "soulseek") },
    { id: "spotify", fet: !f.has("spotify"), text: "Posa les credencials d'Spotify (hi ha els passos)", boto: "Posar-les", fes: () => mostra("config", "spotify") },
    { id: "connecta", fet: !!c.spotify.refresh_token_posat, text: "Connecta el teu compte d'Spotify", boto: "Connectar", fes: connectaSpotify, despres: "spotify" },
  ];
}
function posadaAPunt() {
  const p = passosPosada();
  if (p.every((x) => x.fet)) return "";
  const fets = p.filter((x) => x.fet).length;
  return `<div class="targeta mb posada"><div class="fila mb"><h2 style="margin:0">Posem-ho a punt</h2><span class="etiqueta lila">${fets} de ${p.length}</span><span class="espai"></span>${S.ini.importat ? "" : `<button class="btn fantasma" id="pp-antic">Importar del ! MUSICA.bat</button>`}</div>
    <div class="pista mb"><i style="width:${(100 * fets) / p.length}%"></i></div>
    ${p.map((x) => `<div class="pas-posada ${x.fet ? "fet" : ""}"><span class="check">${x.fet ? ico("check") : ""}</span><span>${x.text}</span><span class="espai"></span>${x.fet ? "" : `<button class="btn ${p.find((y) => !y.fet) === x ? "prim" : ""}" data-pas="${x.id}" ${x.despres && p.some((y) => y.id === x.despres && !y.fet) ? "disabled" : ""}>${x.boto}</button>`}</div>`).join("")}</div>`;
}
function lligaPosadaAPunt() {
  const p = passosPosada();
  $$("[data-pas]").forEach((b) => (b.onclick = () => p.find((x) => x.id === b.dataset.pas).fes()));
  if ($("#pp-antic")) $("#pp-antic").onclick = assistent;
}
async function connectaSpotify() {
  toast("T'he obert el navegador: dona-li a «Agree».");
  const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" });
  if (f && f.estat === "fet") { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.ini = await api().estat_inicial(); S.llistes = null; mostra(S.vista); }
}

async function carregaTauler(forca) {
  if (!S.ini.carpetes.base && !S.ini.carpetes.coleccio) { $("#tauler").innerHTML = ""; return; }
  if (!S.tauler || forca) {
    const e = await feina("tauler", {}, { silenci: true });
    if (!e || e.estat !== "fet") { $("#tauler") && ($("#tauler").innerHTML = `<div class="targeta suau">No he pogut llegir la col·lecció${e && e.error ? ": " + h(e.error) : ""}.</div>`); return; }
    S.tauler = e.resultat;
    actualitzaXips();
  }
  if (S.vista !== "inici") return;
  const t = S.tauler, comp = await api().ultima_comparacio();
  const f = Object.fromEntries(t.flux.map((x) => [x.clau, x]));
  const pas = (x, cls = "") => `<div class="pas ${cls}" data-carpeta="${x.clau}" title="Obrir ${h(x.path)}"><b>${num(x.n)}</b><small>${h(x.nom)}</small></div>`;
  const en = ENERGIES.map((k) => [k, (t.col.energies.find((x) => x[0] === k) || [k, 0])[1]]);
  const senseEn = (t.col.energies.find((x) => x[0] === "(buida)") || [0, 0])[1];
  if (senseEn) en.push(["(sense energia)", senseEn]);
  const falten = comp ? comp.llistes.reduce((a, l) => a + (l.falten || 0), 0) : null;
  const fa = comp ? haFet(comp.quan) : "";
  const dubt = t.col.dubtoses + t.nou.dubtoses, sense = t.col.sense_khz + t.nou.sense_khz;
  let primerPendent = true;     // nomes el primer pas pendent porta el boto destacat
  const pasFeina = (n, titol, xifra, desc, boto, vista, ok) => {
    const prim = !ok && primerPendent;
    if (!ok) primerPendent = false;
    return `<div class="targeta pas-feina ${ok ? "ok" : ""}">
      <div class="num-pas">${ok ? ico("check") : n}</div><div class="cos-pas"><div class="apagat petit">${titol}</div>
      <div class="xifra">${xifra}</div><div class="suau petit">${desc}</div></div>
      <button class="btn ${prim ? "prim" : ok ? "fantasma" : ""}" data-anar="${vista}">${boto}</button></div>`;
  };
  $("#tauler").innerHTML = `
    <div class="reixa c3 mb">
      ${pasFeina(1, "DESCARREGAR", falten == null ? "–" : num(falten), falten == null ? "Encara no has mirat què et falta de les llistes." : falten ? `cançons et falten de les llistes (mirat ${fa})` : `No et falta res de les llistes (mirat ${fa}).`, falten ? `${ico("baixa")}Veure i baixar` : `${ico("llistes")}Mirar ara`, "llistes", falten === 0)}
      ${pasFeina(2, "COMPROVAR", num(dubt), dubt ? `amb la qualitat dubtosa${sense ? ` · ${num(sense)} encara sense mirar` : ""}` : sense ? `cap de dubtosa, però n'hi ha ${num(sense)} sense mirar` : "Tot sona com ha de sonar.", `${ico("qualitat")}Comprovar`, "qualitat", !dubt && !sense)}
      ${pasFeina(3, "ORDENAR", num(t.n_llestes + t.n_pendents), t.n_llestes + t.n_pendents ? `noves a ${h(S.ini.noms.noves)}: <b>${num(t.n_llestes)}</b> llestes per moure, ${num(t.n_pendents)} per completar` : "No hi ha res pendent d'ordenar.", `${ico("moure")}Ordenar`, "moure", !(t.n_llestes + t.n_pendents))}
    </div>
    <div class="targeta mb"><div class="fila mb"><h2 style="margin:0">Les carpetes</h2><span class="espai"></span><span class="apagat petit">Clica una carpeta per obrir-la</span><button class="ico cfg" title="Configuració de les carpetes" data-cfg="carpetes">${ico("config")}</button></div>
      <div class="flux">
        <div class="grup-pas">${pas(f.noves)}${pas(f.remixos)}</div><div class="fl">${ico("fletxa")}</div>
        <div class="grup-pas">${pas(f.millors)}${pas(f.rebutjats)}</div><div class="fl">${ico("fletxa")}</div>
        <div class="grup-pas">${pas(f.coleccio, "col")}</div>
      </div></div>
    <div class="reixa c3 mb">
      <div class="targeta"><h2>Energia</h2>${barres(en, Math.max(1, ...en.map((x) => x[1])))}</div>
      <div class="targeta"><h2>Gèneres</h2>${barres(t.col.generes.slice(0, 9), Math.max(1, ...t.col.generes.map((g) => g[1])))}</div>
      <div class="targeta"><h2>Dècades</h2>${barres(t.col.decades.slice(0, 9), Math.max(1, ...t.col.decades.map((x) => x[1])))}</div>
    </div>
    <div class="targeta"><h2>Últimes baixades</h2>
      ${t.ultimes.length ? `<table class="taula"><tbody>${t.ultimes.map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td><td class="num apagat">${haFet(p.quan)}</td><td class="num">${p.br ? p.br + " kbps" : ""}</td><td>${khzBarra(p.khz, t.khz_minim)}</td><td class="acc">${botonsFitxer(p.path)}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Encara no hi ha res a ${h(S.ini.noms.noves)}. Comença per <a href="#" data-anar="llistes">Llistes</a>.</p>`}
    </div>`;
  $$("[data-anar]", $("#tauler")).forEach((b) => (b.onclick = (ev) => { ev.preventDefault(); mostra(b.dataset.anar); }));
}
function haFet(seg) {
  const d = Date.now() / 1000 - seg;
  if (d < 90) return "ara mateix";
  if (d < 3600) return `fa ${Math.round(d / 60)} min`;
  if (d < 86400) return `fa ${Math.round(d / 3600)} h`;
  if (d < 2 * 86400) return "ahir";
  if (d < 30 * 86400) return `fa ${Math.round(d / 86400)} dies`;
  return new Date(seg * 1000).toLocaleDateString("ca-ES");
}

/* ================================================================== LLISTES */
VISTES.llistes = async () => {
  vista().innerHTML = capEina("Llistes", "Marca les llistes d'Spotify que vols tenir a la col·lecció. Després et dic què et falta i tries què baixar.", "spotify",
    `<button class="btn" id="b-afegeix">${ico("link")}Afegir per enllaç</button><button class="btn" id="b-recarrega">${ico("refresca")}Tornar a llegir</button>`) +
    `<div id="portades"></div><div id="comparacio"></div>`;
  $("#b-afegeix").onclick = afegeixLlista;
  $("#b-recarrega").onclick = () => carregaLlistes(true);
  carregaLlistes(false);
};

async function carregaLlistes(forca) {
  const cfg = S.ini.config;
  if (!cfg.spotify.client_id || !cfg.spotify.client_secret_posat) {
    $("#portades").innerHTML = `<div class="targeta"><h2>Falten les credencials d'Spotify</h2><p class="suau">Les pots posar a Configuració (hi ha els passos explicats).</p><button class="btn prim" data-cfg="spotify">Anar a Configuració</button></div>`;
    return;
  }
  if (!S.llistes || forca) {
    $("#portades").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les teves llistes d'Spotify...<br><span class="apagat petit">Si és el primer cop, s'obrirà el navegador perquè donis permís.</span></div>`;
    const e = await feina("llistes");
    if (!e || e.estat !== "fet") { $("#portades").innerHTML = `<div class="targeta"><h2>No he pogut llegir les llistes</h2><p class="suau">${h(e && e.error)}</p><button class="btn" onclick="carregaLlistes(true)">Tornar-ho a provar</button></div>`; return; }
    S.llistes = e.resultat.llistes;
    S.seleccio = new Set(e.resultat.seleccionades);
    S.preferides = new Set(e.resultat.preferides || S.ini.config.llistes.preferides || []);
  }
  pintaPortades();
  if (S.comparacio) pintaComparacio();
  else if (S.seleccio.size && !S.jaComparat && S.ini.carpetes.coleccio) { S.jaComparat = true; compara(); }
}

const llistesVisibles = () => S.llistes.filter((l) => !S.nomesPreferides || S.preferides.has(l.id));
async function desaSeleccio() { await api().desa_seleccio([...S.seleccio]); }

function pintaPortades() {
  if (S.vista !== "llistes") return;
  const comp = S.comparacio ? Object.fromEntries(S.comparacio.llistes.map((l) => [l.id, l])) : {};
  const vis = llistesVisibles();
  $("#portades").innerHTML = `
    <div class="fila mb"><div class="segment"><button class="${S.nomesPreferides ? "" : "on"}" data-pref="0">Totes (${S.llistes.length})</button><button class="${S.nomesPreferides ? "on" : ""}" data-pref="1">${ico("estrella")}Preferides (${S.preferides.size})</button></div>
      <span class="espai"></span>${botonsMarca("llistes")}</div>
    ${vis.length ? "" : `<div class="targeta suau">Encara no tens cap llista preferida. Clica l'estrella d'una llista per marcar-la.</div>`}
    <div class="portades ${S.comparacio ? "compactes" : ""}">${vis.map((l) => {
      const c = comp[l.id];
      const pend = c ? c.falten.filter((t) => !t.ignorada && !t.repetida).length : 0;
      const img = l.liked ? `<div class="img cor">${ico("cor")}</div>` : l.imatge ? `<div class="img" style="background-image:url(&quot;${h(l.imatge)}&quot;)"></div>` : `<div class="img buida">${ico("llistes")}</div>`;
      return `<div class="portada ${S.seleccio.has(l.id) ? "on" : ""}" data-id="${h(l.id)}">${img}
        <button class="estrella ${S.preferides.has(l.id) ? "on" : ""}" data-estrella="${h(l.id)}" title="${S.preferides.has(l.id) ? "Treure de preferides" : "Marcar com a preferida"}">${ico(S.preferides.has(l.id) ? "estrella" : "estrella-buida")}</button>
        <span class="marc">${ico("check")}</span>
        <div class="nom" title="${h(l.nom)}">${h(l.nom)}</div>
        <div class="de">${l.liked ? "les teves preferides" : l.manual ? "afegida per enllaç" : (l.meva ? "teva" : "de " + h(l.propietari))}${l.total != null ? " · " + num(l.total) : ""}</div>
        ${c ? `<div class="completesa"><div class="pista"><i style="width:${c.total ? (100 * c.tens) / c.total : 0}%"></i></div><div class="apagat petit" style="margin-top:4px">${num(c.tens)} de ${num(c.total)} · ${pend ? `<b style="color:var(--mag)">en falten ${pend}</b>` : "<span style='color:var(--ok)'>completa</span>"}</div></div>` : ""}
      </div>`;
    }).join("")}</div>
    <div class="barra-accio ${S.comparacio ? "estatica" : ""}"><span class="suau"><b style="color:var(--text)" id="n-sel">${S.seleccio.size}</b> llistes marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="b-compara" ${S.seleccio.size ? "" : "disabled"}>${ico("cerca")}Mirar què em falta</button></div>`;
  $$("[data-pref]").forEach((b) => (b.onclick = () => { S.nomesPreferides = b.dataset.pref === "1"; pintaPortades(); }));
  lligaMarca("llistes", () => llistesVisibles().map((l) => l.id), S.seleccio, async () => { await desaSeleccio(); pintaPortades(); pintaComparacio(); });
  $$(".portada").forEach((p) => (p.onclick = async () => {
    const id = p.dataset.id;
    S.seleccio.has(id) ? S.seleccio.delete(id) : S.seleccio.add(id);
    p.classList.toggle("on");
    $("#n-sel").textContent = S.seleccio.size;
    $("#b-compara").disabled = !S.seleccio.size;
    await desaSeleccio();
    pintaComparacio();
  }));
  $$("[data-estrella]").forEach((b) => (b.onclick = async (e) => {
    e.stopPropagation();
    const id = b.dataset.estrella;
    S.preferides.has(id) ? S.preferides.delete(id) : S.preferides.add(id);
    await api().desa_preferides([...S.preferides]);
    pintaPortades();
  }));
  $("#b-compara").onclick = compara;
}

async function afegeixLlista() {
  const m = modal(`<h2>Afegir una llista per enllaç</h2><p class="suau">Per a llistes que no surten a la teva biblioteca d'Spotify (d'altres persones o públiques).</p>
    <label class="camp mt"><span>Enllaç de la llista</span><input type="text" id="m-enllac" placeholder="https://open.spotify.com/playlist/..."></label>
    <label class="camp mt"><span>Nom (opcional)</span><input type="text" id="m-nom"></label>
    <div class="fila dreta mt2"><button class="btn fantasma" onclick="tancaModal()">Cancel·lar</button><button class="btn prim" id="m-ok">Afegir</button></div>`);
  $("#m-enllac", m).focus();
  $("#m-ok", m).onclick = async () => {
    const r = await api().afegeix_llista($("#m-enllac").value, $("#m-nom").value);
    if (r.error) return toast(h(r.error), "err");
    tancaModal(); toast("Llista afegida i marcada.", "ok"); carregaLlistes(true);
  };
}

async function compara() {
  $("#comparacio").innerHTML = `<div class="targeta buit-gran mt"><div class="vinil gira"><span></span></div>Llegint les llistes i comparant amb la col·lecció...</div>`;
  const e = await feina("compara", { ids: [...S.seleccio], _titol: "Mirant què et falta" });
  if (!e || e.estat !== "fet") { $("#comparacio").innerHTML = ""; return; }
  S.comparacio = e.resultat;
  S.triades = new Set();
  S.comparacio.llistes.forEach((l) => l.falten.forEach((t) => { if (!t.ignorada && !t.repetida) S.triades.add(t.clau); }));
  pintaPortades();
  pintaComparacio();
  const c = $("#comparacio");
  if (c && S.vista === "llistes") c.scrollIntoView({ behavior: "smooth", block: "start" });
}

function pintaComparacio() {
  if (S.vista !== "llistes" || !S.comparacio || !$("#comparacio")) return;
  // nomes les llistes que encara estan marcades; una canco que es a dues llistes
  // surt nomes a la primera de les marcades (es calcula aqui perque depen de quines ho estan)
  const ll = S.comparacio.llistes.filter((l) => S.seleccio.has(l.id));
  const primera = {};
  ll.forEach((l) => l.falten.forEach((t) => { if (!(t.clau in primera)) primera[t.clau] = l.id; }));
  const ftxt = (S.filtreFalten || "").toLowerCase();
  const passa = (t) => !ftxt || (t.title + " " + (t.artists || []).join(" ")).toLowerCase().includes(ftxt);
  const unica = (l) => l.falten.filter((t) => primera[t.clau] === l.id);
  const falten = (l) => unica(l).filter((t) => (S.mostraIgnorades || !t.ignorada) && passa(t));
  const totes = ll.flatMap(unica);
  const perClau = Object.fromEntries(totes.map((t) => [t.clau, t]));
  const clausVisibles = new Set(totes.filter((t) => !t.ignorada && passa(t)).map((t) => t.clau));
  const disponibles = new Set(totes.filter((t) => !t.ignorada).map((t) => t.clau));
  [...S.triades].forEach((k) => { if (!disponibles.has(k)) S.triades.delete(k); });   // el filtre no desmarca res
  const nFalten = totes.filter((t) => !t.ignorada).length;
  const lesTens = (l) => (l.les_tens || []).filter(passa);
  const filaTens = (t) => `<tr><td style="width:34px"></td><td>${canco(t, ` · <span style="color:var(--ok)">ja la tens</span>: ${h(t.nom)}`)}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td><td class="acc">${botonsFitxer(t.path)}</td></tr>`;
  const filaFalta = (t) => `<tr class="${t.ignorada ? "ignorada" : ""}"><td style="width:34px"><input type="checkbox" data-clau="${h(t.clau)}" ${S.triades.has(t.clau) ? "checked" : ""} ${t.ignorada ? "disabled" : ""}></td>
    <td>${canco(t)}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td>
    <td class="acc"><button class="btn fantasma petit" data-ign="${h(t.clau)}" title="${t.ignorada ? "Tornar-la a proposar" : "No me la tornis a proposar"}">${ico("amaga")}${t.ignorada ? "Recuperar" : "Ignorar"}</button></td></tr>`;
  $("#comparacio").innerHTML = ll.length ? `
    <div class="fila mt2 mb"><h2 style="margin:0">Et falten ${num(nFalten)} cançons</h2>
      <input type="text" id="c-filtre" placeholder="Filtra per títol o artista" value="${h(S.filtreFalten || "")}" style="width:210px"><span class="espai"></span>
      <label class="fila petit suau"><input type="checkbox" id="c-tens" ${S.mostraTens ? "checked" : ""}>Les que ja tinc</label>
      <label class="fila petit suau"><input type="checkbox" id="c-ign" ${S.mostraIgnorades ? "checked" : ""}>Ignorades</label>
      ${botonsMarca("falten")}</div>
    ${ll.filter((l) => falten(l).length || l.avis || (S.mostraTens && lesTens(l).length)).map((l) => `
      <details class="grup" open><summary><b>${h(l.nom)}</b><span class="suau petit">${num(l.tens)} de ${num(l.total)}</span><div class="pista"><i style="width:${l.total ? (100 * l.tens) / l.total : 0}%"></i></div>${l.avis ? `<span class="etiqueta avis" title="${h(l.avis)}">${h(l.avis.slice(0, 60))}</span>` : ""}<span class="espai"></span><span class="etiqueta">${falten(l).length} per baixar</span></summary>
      <div class="dins"><table class="taula"><tbody>${falten(l).map(filaFalta).join("")}${S.mostraTens ? lesTens(l).map(filaTens).join("") : ""}</tbody></table></div></details>`).join("")}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="n-triades">${S.triades.size}</b> cançons triades</span>
      <label class="fila petit suau" title="Si Soulseek no la troba, prova les descàrregues gratuïtes de SoundCloud"><input type="checkbox" id="c-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label>
      <span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les triades</button></div>` : "";
  if (!ll.length) return;
  $$("input[data-clau]").forEach((x) => (x.onchange = () => { x.checked ? S.triades.add(x.dataset.clau) : S.triades.delete(x.dataset.clau); $("#n-triades").textContent = S.triades.size; }));
  $("#c-ign").onchange = (e) => { S.mostraIgnorades = e.target.checked; pintaComparacio(); };
  $("#c-filtre").oninput = (e) => {
    S.filtreFalten = e.target.value;
    clearTimeout(S._cf);
    S._cf = setTimeout(() => { pintaComparacio(); const x = $("#c-filtre"); x.focus(); x.setSelectionRange(x.value.length, x.value.length); }, 250);
  };
  $("#c-tens").onchange = (e) => { S.mostraTens = e.target.checked; pintaComparacio(); };
  lligaMarca("falten", () => [...clausVisibles], S.triades, pintaComparacio);
  $$("[data-ign]").forEach((b) => (b.onclick = async () => {
    const t = perClau[b.dataset.ign];
    const si = !t.ignorada;
    await api().ignora([t], si);
    S.comparacio.llistes.forEach((l) => l.falten.forEach((x) => { if (x.clau === t.clau) x.ignorada = si; }));
    if (si) S.triades.delete(t.clau);
    pintaComparacio();
  }));
  $("#c-baixa").onclick = async () => {
    const tracks = [...S.triades].map((k) => perClau[k]).filter(Boolean);
    if (!tracks.length) return toast("No has triat cap cançó.", "avis");
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: { soundcloud: $("#c-sc") ? $("#c-sc").checked : true }, _titol: `Baixant ${tracks.length} cançons` });
    if (e && e.estat === "fet") { S.comparacio = null; S.tauler = null; avisFet(`${e.resultat.fets.length} cançons noves a ${h(S.ini.noms.noves)}.`); }
  };
}
function avisFet(t) { toast("<b>Fet!</b> " + t, "ok"); }

/* ================================================================== CERCA */
VISTES.cerca = () => {
  vista().innerHTML = capEina("Cerca a mà", "Busca cançons concretes. A Spotify per triar la cançó exacta (i etiquetar-la bé), o directament a Soulseek per triar el fitxer.", "soulseek") + `
    <div class="reixa c2">
      <div class="targeta"><h2>A Spotify</h2>
        <textarea id="c-text" placeholder="Una per línia:&#10;Artista - Títol&#10;https://open.spotify.com/track/...&#10;https://open.spotify.com/album/...">${h(S.cercaText || "")}</textarea>
        <div class="fila mt"><span class="apagat petit">Accepta enllaços de cançons, àlbums i llistes.</span><span class="espai"></span><button class="btn prim" id="c-busca">${ico("cerca")}Buscar</button></div></div>
      <div class="targeta"><h2>Directament a Soulseek</h2>
        <div class="fila"><input type="text" id="s-q" style="flex:1" placeholder="artista títol" value="${h(S.soulseekQ || "")}"><button class="btn prim" id="s-busca">${ico("cerca")}Buscar</button></div>
        <label class="fila petit suau mt"><input type="checkbox" id="s-tots">Ensenya'm també els que no són mp3 ${h(S.ini.config.qualitat.kbps_minim)} kbps</label>
        <div id="s-etiq" class="mt"></div></div>
    </div>
    <div id="c-res" class="mt2"></div><div id="s-res" class="mt2"></div>`;
  $("#c-busca").onclick = cercaSpotify;
  $("#s-busca").onclick = cercaSoulseek;
  $("#s-q").onkeydown = (e) => { if (e.key === "Enter") cercaSoulseek(); };
  pintaEtiquetarCom();
  if (S.cerca) pintaCerca();
  if (S.soulseek) pintaSoulseek();
};
function pintaEtiquetarCom() {
  const t = S.etiquetarCom;
  $("#s-etiq").innerHTML = t ? `<div class="info-caixa fila">${canco(t)}<span class="espai"></span><span class="petit suau">El que baixis d'aquí s'etiquetarà com aquesta cançó</span><button class="ico" id="s-treu" title="Treure">${ico("x")}</button></div>` : `<p class="apagat petit">Consell: a la cerca d'Spotify, el botó <b>Soulseek</b> d'una cançó la busca aquí i l'etiqueta amb les dades d'Spotify.</p>`;
  if ($("#s-treu")) $("#s-treu").onclick = () => { S.etiquetarCom = null; pintaEtiquetarCom(); };
}
async function cercaSpotify() {
  S.cercaText = $("#c-text").value;
  if (!S.cercaText.trim()) return;
  $("#c-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant a Spotify...</div>`;
  const e = await feina("cerca_spotify", { text: S.cercaText });
  if (!e || e.estat !== "fet") { $("#c-res").innerHTML = ""; return; }
  S.cerca = e.resultat.linies;
  S.cercaTriades = {};
  S.cerca.forEach((l, i) => { if (l.candidats.length && !l.candidats[0].tens) S.cercaTriades[i] = 0; });
  pintaCerca();
}
function pintaCerca() {
  $("#c-res").innerHTML = `<div class="fila mb"><h2 style="margin:0">Resultats d'Spotify</h2><span class="espai"></span>${botonsMarca("cerca")}</div>${S.cerca.map((l, i) => `
    <div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-linia="${i}" ${S.cercaTriades[i] != null ? "checked" : ""}><b>${h(l.linia)}</b></label></div>
      ${l.candidats.length ? `<table class="taula"><tbody>${l.candidats.map((t, j) => `<tr><td style="width:30px"><input type="radio" name="r${i}" data-i="${i}" data-j="${j}" ${(S.cercaTriades[i] ?? 0) === j ? "checked" : ""}></td>
        <td>${canco(t, t.album ? " · " + h(t.album) : "")}</td><td class="num apagat">${h(t.year || "")}</td><td class="num apagat">${mmss(t.dur)}</td>
        <td>${t.tens ? `<span class="etiqueta ok">ja la tens</span>` : ""}</td>
        <td class="acc"><button class="btn fantasma petit" data-ss="${i}:${j}">${ico("cerca")}Soulseek</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap resultat.</p>`}</div>`).join("")}
    <div class="barra-accio estatica"><span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les marcades</button></div>`;
  const marca = { add: (i) => (S.cercaTriades[i] = S.cercaTriades[i] ?? 0), clear: () => (S.cercaTriades = {}) };
  $("[data-marca='cerca']").onclick = () => { S.cerca.forEach((l, i) => l.candidats.length && marca.add(i)); pintaCerca(); };
  $("[data-desmarca='cerca']").onclick = () => { marca.clear(); pintaCerca(); };
  $$("input[data-linia]").forEach((x) => (x.onchange = () => { const i = +x.dataset.linia; if (x.checked) marca.add(i); else delete S.cercaTriades[i]; }));
  $$("input[type=radio][data-i]").forEach((x) => (x.onchange = () => { S.cercaTriades[+x.dataset.i] = +x.dataset.j; $(`input[data-linia="${x.dataset.i}"]`).checked = true; }));
  $$("[data-ss]").forEach((b) => (b.onclick = () => {
    const [i, j] = b.dataset.ss.split(":").map(Number);
    const t = S.cerca[i].candidats[j];
    S.etiquetarCom = t;
    $("#s-q").value = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`;
    pintaEtiquetarCom(); cercaSoulseek(); vista().scrollTop = 0;
  }));
  $("#c-baixa").onclick = async () => {
    const tracks = Object.entries(S.cercaTriades).map(([i, j]) => S.cerca[i].candidats[j]).filter(Boolean);
    if (!tracks.length) return toast("No has marcat cap cançó.", "avis");
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: {}, _titol: `Baixant ${tracks.length} cançons` });
    if (e && e.estat === "fet") avisFet(`${e.resultat.fets.length} cançons noves a ${h(S.ini.noms.noves)}.`);
  };
}
async function cercaSoulseek() {
  const qq = $("#s-q").value.trim();
  if (!qq) return;
  S.soulseekQ = qq;
  $("#s-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant «${h(qq)}» a Soulseek...</div>`;
  const e = await feina("cerca_soulseek", { query: qq, tots_formats: $("#s-tots").checked, _titol: "Buscant a Soulseek" });
  if (!e || e.estat !== "fet") { $("#s-res").innerHTML = ""; return; }
  S.soulseek = e.resultat;
  pintaSoulseek();
}
function pintaSoulseek() {
  const r = S.soulseek;
  $("#s-res").innerHTML = `<div class="targeta"><div class="fila mb"><h2 style="margin:0">Soulseek: «${h(r.query)}»</h2><span class="espai"></span><span class="etiqueta">${r.resultats.length} resultats</span></div>
    ${r.resultats.length ? `<table class="taula"><thead><tr><th>Fitxer</th><th>Usuari</th><th class="num">kbps</th><th class="num">MB</th><th class="num">Durada</th><th class="num">Velocitat</th><th></th></tr></thead><tbody>
    ${r.resultats.slice(0, 120).map((x, i) => `<tr><td title="${h(x.fitxer)}">${h(x.nom)}</td><td class="suau">${h(x.usuari)} ${x.lliure ? `<span class="etiqueta ok">lliure</span>` : `<span class="etiqueta">cua</span>`}</td>
      <td class="num">${x.bitrate || "?"}</td><td class="num">${(x.mida / 1048576).toFixed(1)}</td><td class="num">${mmss(x.durada)}</td><td class="num">${x.velocitat ? x.velocitat + " MB/s" : ""}</td>
      <td class="acc"><button class="btn petit" data-baixa="${i}">${ico("baixa")}Baixar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Ningú connectat la comparteix ara mateix. Prova-ho més tard o amb menys paraules.</p>`}</div>`;
  $$("[data-baixa]").forEach((b) => (b.onclick = async () => {
    const x = r.resultats[+b.dataset.baixa];
    const e = await feina("baixa_resultat", { link: x.link, track: S.etiquetarCom, opcions: {}, _titol: "Baixant " + x.nom });
    if (e && e.estat === "fet") avisFet(`A ${h(S.ini.noms.noves)}: ${h(e.resultat.path.split(/[\\/]/).pop())}`);
  }));
}

/* ================================================================== ACTIVITAT */
VISTES.activitat = () => {
  const f = S.feinaAct;
  const darrera = S.historial.find((x) => f && x.id === f.id) || null;
  const altres = S.historial.filter((x) => !f || x.id !== f.id);
  const estatTxt = { fet: "Fet", error: "Error", aturada: "Aturat" };
  vista().innerHTML = capEina("Activitat", "El que està fent el programa ara mateix i el resultat de l'última feina.", "", `<button class="btn" onclick="mostra('reports')">${ico("reports")}Reports</button>`) +
    (f ? `<div class="targeta"><div class="fila mb"><div class="vinil petit ${darrera ? "" : "gira"}"><span></span></div><div><b>${h(f.titol)}</b><div class="suau petit" id="a-estat"></div></div><span class="espai"></span>
        ${darrera && darrera.report ? `<button class="btn fantasma" data-obre-report='${q(darrera.report)}'>${ico("reports")}Report</button>` : ""}
        ${darrera ? "" : `<button class="btn perill" onclick="api().atura('${f.id}')">Aturar</button>`}</div>
      ${darrera && darrera.estat === "error" ? `<div class="avis-caixa mb">${h(darrera.error)}</div>` : ""}
      <details class="desplegable" ${darrera ? "" : "open"}><summary>Registre${darrera ? " (el que ha anat passant)" : ""}</summary><div class="consola mt" id="consola"></div></details></div>
      <div id="a-resultat" class="mt"></div>` :
      `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Ara mateix no hi ha res en marxa.</div>`) +
    (altres.length ? `<div class="targeta mt"><h2>Feines anteriors</h2><table class="taula"><tbody>${altres.map((x, i) => `<tr><td><b>${h(x.titol)}</b></td><td><span class="etiqueta ${x.estat === "fet" ? "ok" : x.estat === "error" ? "err" : "avis"}">${estatTxt[x.estat] || x.estat}</span></td><td class="num apagat">${mmss(x.segons)}</td><td class="acc"><button class="btn fantasma petit" data-hist="${i}">Veure</button></td></tr>`).join("")}</tbody></table></div>` : "");
  if (f) pintaConsola(darrera ? darrera.logComplet : f.log, darrera);
  if (darrera) pintaResultat(darrera);
  $$("[data-hist]").forEach((b) => (b.onclick = () => { S.feinaAct = altres[+b.dataset.hist]; mostra("activitat"); }));
  $$("[data-obre-report]").forEach((b) => (b.onclick = () => api().obre(JSON.parse(b.dataset.obreReport))));
};
function pintaConsola(log, e) {
  const c = $("#consola");
  if (!c) return;
  const avall = c.scrollHeight - c.scrollTop - c.clientHeight < 40;
  c.innerHTML = log.slice(-1500).map((l) => {
    const cls = /^\s*(OK|Fet)/.test(l) ? "ok" : /^\s*(!!|xx|\[!\])/.test(l) ? "err" : /^==/.test(l) ? "titol" : /^\s*\|/.test(l) ? "ss" : "";
    return cls ? `<span class="${cls}">${h(l)}</span>` : h(l);
  }).join("\n");
  if (avall) c.scrollTop = c.scrollHeight;
  if (e && $("#a-estat")) $("#a-estat").textContent = e.estat === "corrent" ? `${e.total ? `${num(e.fet)} de ${num(e.total)} · ` : ""}${mmss(e.segons)}` : ({ fet: "Acabat", error: "Error: " + e.error, aturada: "Aturat" }[e.estat]) + " · " + mmss(e.segons);
}
function pintaResultat(e) {
  const r = e.resultat, d = $("#a-resultat");
  if (!r || !d) return;
  const minim = S.ini.config.qualitat.khz_minim;
  if (e.tipus === "baixar" || e.tipus === "remixos") {
    const fets = r.fets || [];
    const fallats = r.fallats || r.sense || [];
    d.innerHTML = `<div class="reixa c2">
      <div class="targeta"><h2>Baixades (${fets.length})</h2>${fets.length ? `<p class="apagat petit">Totes han passat el control de qualitat (bitrate i tall de freqüències). Les tallades s'han rebutjat i s'ha buscat una altra font.</p><table class="taula"><tbody>${fets.map((t) => `<tr><td>${t.title ? canco(t) : h(t.nom)}</td><td>${t.khz !== undefined ? khzBarra(t.khz, minim) : ""}</td><td class="acc">${t.path ? botonsFitxer(t.path) : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap.</p>`}</div>
      <div class="targeta"><h2>No trobades (${fallats.length})</h2>${fallats.length ? `<table class="taula"><tbody>${fallats.map((t, i) => `<tr><td>${t.title ? canco(t) : h(t.artista + " - " + t.titol)}</td><td class="acc">${t.title ? `<button class="btn fantasma petit" data-ama="${i}">${ico("cerca")}Buscar a mà</button>` : ""}</td></tr>`).join("")}</tbody></table>
        <p class="apagat petit">Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>` : `<p class="suau">Totes trobades!</p>`}</div></div>
      ${(r.gates || []).length ? `<div class="targeta mt"><h2>Descàrrega gratuïta a SoundCloud (a mà)</h2><p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p><table class="taula"><tbody>${r.gates.map((g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`).join("")}</tbody></table></div>` : ""}
      ${(r.rebutjats || []).length ? `<details class="targeta mt desplegable"><summary>Rebutjades (${r.rebutjats.length}) — són a ${h(S.ini.noms.rebutjats)}</summary><table class="taula mt"><tbody>${r.rebutjats.map((x) => `<tr><td>${h(x.nom)}<div class="suau petit">${h(x.motiu)}</div></td><td class="acc">${x.path ? botonsFitxer(x.path, { mp3tag: false }) : ""}</td></tr>`).join("")}</tbody></table></details>` : ""}
      ${fets.length ? `<div class="fila mt"><span class="espai"></span><button class="btn prim" onclick="mostra('moure')">${ico("moure")}Següent pas: completar i moure</button></div>` : ""}`;
    $$("[data-ama]", d).forEach((b) => (b.onclick = () => {
      const t = fallats[+b.dataset.ama];
      S.etiquetarCom = t; S.soulseekQ = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`; S.soulseek = null;
      mostra("cerca");
    }));
  } else if (e.tipus === "millors") { d.innerHTML = resultatMillors(r); lligaMillors(r); }
  else if (e.tipus === "diagnostic") d.innerHTML = taulaDiagnostic(r);
  else if (e.tipus === "duplicats_aplica") d.innerHTML = `<div class="targeta"><h2>${r.moguts} còpies mogudes</h2><button class="btn" data-mostra='${q(r.carpeta)}'>${ico("carpeta")}Obrir</button></div>`;
  else if (e.tipus === "moure") d.innerHTML = `<div class="targeta"><h2>${r.moguts} cançons a la col·lecció</h2>${r.rekordbox ? `<p class="suau">rekordbox.xml actualitzat: <span class="mono">${h(r.rekordbox)}</span></p>` : ""}</div>`;
}

/* ================================================================== REMIXOS */
VISTES.remixos = async () => {
  vista().innerHTML = capEina("Remixos", `Tria cançons de la col·lecció i en buscaré un remix a Soulseek (i, si no n'hi ha, una descàrrega oberta a SoundCloud). Van a <b>${h(S.ini.noms.noves)} › ${h(S.ini.noms.remixos)}</b> amb «${h(S.ini.config.etiquetes.prefix_remix)}» davant de l'artista.`, "etiquetes",
    `<button class="btn" data-carpeta="remixos">${ico("carpeta")}Obrir Remixos</button>`) + `<div id="r-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció...</div></div>`;
  if (!S.remix) {
    const e = await feina("candidates_remix");
    if (!e || e.estat !== "fet") { $("#r-cont") && ($("#r-cont").innerHTML = ""); return; }
    S.remix = e.resultat.cancons;
  }
  pintaRemixos();
};
function pintaRemixos() {
  if (S.vista !== "remixos") return;
  const F = S.remixFiltre;
  const generes = [...new Set(S.remix.map((c) => c.genere).filter(Boolean))].sort();
  const filtrades = S.remix.filter((c) => (!F.amaga || !c.te_remix) && (!F.genere || c.genere === F.genere) && (!F.energia || c.energia === F.energia) &&
    (!F.text || (c.artista + " " + c.titol).toLowerCase().includes(F.text.toLowerCase())));
  const vis = filtrades.slice(0, 500);
  $("#r-cont").innerHTML = `
    <div class="targeta mb fila">
      <input type="text" id="r-text" placeholder="Filtra per artista o títol" value="${h(F.text)}" style="flex:1;min-width:220px">
      <select id="r-gen"><option value="">Tots els gèneres</option>${generes.map((g) => `<option ${g === F.genere ? "selected" : ""}>${h(g)}</option>`).join("")}</select>
      <select id="r-en"><option value="">Tota l'energia</option>${ENERGIES.map((g) => `<option ${g === F.energia ? "selected" : ""}>${g}</option>`).join("")}</select>
      <label class="fila petit suau"><input type="checkbox" id="r-amaga" ${F.amaga ? "checked" : ""}>Amaga les que ja tenen remix</label>
      ${botonsMarca("remix")}</div>
    <div class="targeta"><table class="taula"><thead><tr><th></th><th>Cançó</th><th>Gènere</th><th>Energia</th><th class="num">Any</th><th></th></tr></thead><tbody>
      ${vis.map((c) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(c.path)}" ${S.remixTriades.has(c.path) ? "checked" : ""}></td>
        <td><div class="canco"><div class="txt"><div class="t">${h(c.titol)}</div><div class="a">${h(c.artista)}</div></div></div></td><td class="suau">${h(c.genere)}</td><td>${c.energia ? `<span class="etiqueta lila">${c.energia}</span>` : ""}</td><td class="num apagat">${h(c.any)}</td>
        <td class="acc">${c.te_remix ? `<span class="etiqueta ok">ja en té</span>` : ""}${botonsFitxer(c.path, { mp3tag: false, espectre: false })}</td></tr>`).join("")}</tbody></table>
      ${filtrades.length > 500 ? `<p class="apagat petit">Mostrant 500 de ${num(filtrades.length)}. Filtra per veure'n d'altres.</p>` : ""}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="r-n">${S.remixTriades.size}</b> triades</span>
      <label class="fila petit suau"><input type="checkbox" id="r-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label><span class="espai"></span>
      <button class="btn prim gran" id="r-busca">${ico("remix")}Buscar remixos</button></div>`;
  $("#r-text").oninput = (e) => { F.text = e.target.value; clearTimeout(S._rt); S._rt = setTimeout(() => { pintaRemixos(); $("#r-text").focus(); $("#r-text").setSelectionRange(F.text.length, F.text.length); }, 250); };
  $("#r-gen").onchange = (e) => { F.genere = e.target.value; pintaRemixos(); };
  $("#r-en").onchange = (e) => { F.energia = e.target.value; pintaRemixos(); };
  $("#r-amaga").onchange = (e) => { F.amaga = e.target.checked; pintaRemixos(); };
  lligaMarca("remix", () => vis.map((c) => c.path), S.remixTriades, pintaRemixos);
  $$("input[data-p]").forEach((x) => (x.onchange = () => { x.checked ? S.remixTriades.add(x.dataset.p) : S.remixTriades.delete(x.dataset.p); $("#r-n").textContent = S.remixTriades.size; }));
  $("#r-busca").onclick = async () => {
    const cancons = S.remix.filter((c) => S.remixTriades.has(c.path));
    if (!cancons.length) return toast("Tria alguna cançó.", "avis");
    mostra("activitat");
    const e = await feina("remixos", { cancons, opcions: { soundcloud: $("#r-sc").checked }, _titol: `Remixos de ${cancons.length} cançons` });
    if (e && e.estat === "fet") { S.remix = null; S.remixTriades.clear(); avisFet(`${e.resultat.fets.length} remixos nous.`); }
  };
}

/* ================================================================== QUALITAT */
VISTES.qualitat = () => {
  vista().innerHTML = capEina("Qualitat", "Un mp3 pot dir «320 kbps» i venir d'un 128 recodificat: llavors l'espectre queda tallat a 15-17 kHz. Les cançons que baixa el programa ja es comproven en baixar-les; això és per revisar les que ja tenies. Les ja mirades no es tornen a mirar.", "qualitat",
    `<button class="btn" data-carpeta="millors">${ico("carpeta")}Obrir Millors versions</button>`) + `
    <div class="targeta fila mb">${selectorCarpeta("q-carpeta", S.qualCarpeta || "coleccio")}
      <label class="fila petit suau"><input type="checkbox" id="q-totes">Ensenya-les totes (no només les sospitoses)</label><span class="espai"></span>
      <span class="apagat petit">Llindar: ${S.ini.config.qualitat.khz_minim} kHz</span><button class="btn prim" id="q-comprova">${ico("qualitat")}Comprovar</button></div>
    <div id="q-res"></div>`;
  $("#q-comprova").onclick = async () => {
    const c = await valorCarpeta("q-carpeta"); if (!c) return;
    S.qualCarpeta = $("#q-carpeta").value;
    const e = await feina("qualitat", { quina: c, totes: $("#q-totes").checked, _titol: "Comprovant la qualitat" });
    if (e && e.estat === "fet") { S.qualitat = e.resultat; S.qualTriades = new Set(e.resultat.cancons.filter((x) => x.dubtosa).map((x) => x.path)); if (S.vista === "qualitat") pintaQualitat(); }
  };
  if (S.qualitat) pintaQualitat();
};
function pintaQualitat() {
  const qq = S.qualitat;
  const vis = qq.cancons.slice(0, 800);
  $("#q-res").innerHTML = `
    <div class="fila mb"><h2 style="margin:0">${qq.cancons.filter((x) => x.dubtosa).length} sospitoses de ${num(qq.mirades)}</h2><span class="espai"></span>${botonsMarca("qual")}</div>
    <div class="targeta"><table class="taula"><thead><tr><th></th><th>Cançó</th><th class="num">kbps</th><th>Tall de freqüències (kHz)</th><th></th></tr></thead><tbody>
    ${vis.map((x) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(x.path)}" ${S.qualTriades.has(x.path) ? "checked" : ""}></td>
      <td><div class="canco"><div class="txt"><div class="t">${h(x.titol || x.nom)}</div><div class="a">${h(x.artista)}</div></div></div></td><td class="num">${x.br || ""}</td><td>${khzBarra(x.khz, qq.minim)}</td>
      <td class="acc">${x.dubtosa ? `<button class="btn fantasma petit" data-rebusca='${q(x.path)}' title="Buscar-ne una versió millor només d'aquesta">${ico("refresca")}Tornar-la a buscar</button>` : ""}${botonsFitxer(x.path)}</td></tr>`).join("")}
    </tbody></table>${qq.cancons.length ? "" : `<p class="suau">Cap sospitosa. Tot sona com ha de sonar.</p>`}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="q-n">${S.qualTriades.size}</b> marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="q-millors">${ico("baixa")}Buscar versions millors de les marcades</button></div>
    <div id="q-millors-res" class="mt">${S.millors ? resultatMillors(S.millors) : ""}</div>`;
  lligaMarca("qual", () => vis.map((x) => x.path), S.qualTriades, pintaQualitat);
  $$("input[data-p]", $("#q-res")).forEach((x) => (x.onchange = () => { x.checked ? S.qualTriades.add(x.dataset.p) : S.qualTriades.delete(x.dataset.p); $("#q-n").textContent = S.qualTriades.size; }));
  $$("[data-rebusca]").forEach((b) => (b.onclick = () => buscaMillors([JSON.parse(b.dataset.rebusca)])));
  $("#q-millors").onclick = () => buscaMillors([...S.qualTriades]);
  if (S.millors) lligaMillors(S.millors);
}
async function buscaMillors(paths) {
  if (!paths.length) return toast("Marca alguna cançó.", "avis");
  mostra("activitat");
  const e = await feina("millors", { paths, opcions: {}, _titol: paths.length === 1 ? "Buscant una versió millor" : `Millors versions de ${paths.length}` });
  if (e && e.estat === "fet") { S.millors = e.resultat; avisFet(`${e.resultat.fets.length} versions millors a ${h(S.ini.noms.millors)}.`); pintaResultat(e); }
}
function resultatMillors(r) {
  return `<div class="targeta"><div class="fila mb"><h2 style="margin:0">Versions millors trobades (${r.fets.length})</h2><span class="espai"></span>${r.fets.length ? `<button class="btn prim" id="m-subst">Substituir les marcades</button>` : ""}</div>
    ${r.fets.length ? `<p class="suau petit">Són a «${h(S.ini.noms.millors)}» amb el mateix nom i etiquetes. Escolta-les o mira'n l'espectre; «Substituir» posa la nova al lloc de la teva i la teva va a «${h(S.ini.noms.rebutjats)}».</p><table class="taula"><tbody>${r.fets.map((x, i) => `<tr><td style="width:34px"><input type="checkbox" data-m="${i}" checked></td><td>${h(x.nom)}</td><td class="num"><span style="color:var(--err)">${x.abans.toFixed(1)}</span> → <b style="color:var(--ok)">${x.ara.toFixed(1)} kHz</b></td><td class="acc">${botonsFitxer(x.nou)}</td></tr>`).join("")}</tbody></table>` : ""}
    ${r.sense.length ? `<details class="desplegable mt"><summary>Sense millora (${r.sense.length})</summary><table class="taula"><tbody>${r.sense.map((x) => `<tr><td>${h(x.nom)}</td><td class="suau petit">${h(x.motiu)}</td></tr>`).join("")}</tbody></table></details>` : ""}</div>`;
}
function lligaMillors(r) {
  const b = $("#m-subst"); if (!b) return;
  b.onclick = async () => {
    const parelles = $$("input[data-m]").filter((x) => x.checked).map((x) => r.fets[+x.dataset.m]);
    if (!parelles.length) return;
    const e = await feina("substitueix", { parelles, _titol: "Substituint" });
    if (e && e.estat === "fet") { toast(`${e.resultat.substituides} substituïdes.`, "ok"); S.millors = null; S.qualitat = null; }
  };
}

/* ================================================================== ETIQUETES */
VISTES.etiquetes = async () => {
  const bk = S.ini.backup;
  vista().innerHTML = capEina("Etiquetes", "Et proposo canvis (any, caràtula, títol i artista, treure brossa) i tu tries quins s'apliquen. <b>Àlbum (energia), gènere, BPM i tonalitat no es toquen mai.</b> L'energia i el gènere es posen a <b>Moure</b>.", "etiquetes",
    bk ? `<button class="btn" id="e-desfes" title="Còpia del ${h(bk.quan)}">Desfer l'últim (${bk.n} fitxers)</button>` : "") + `
    <div class="targeta fila mb">${selectorCarpeta("e-carpeta", S.etiqCarpeta || "noves")}
      <div class="pastilles" id="e-camps">${[["titol", "Títol i artista"], ["any", "Any"], ["caratula", "Caràtula"], ["brossa", "Treure brossa"]].map(([v, t]) => `<span class="pastilla ${(S.etiqCamps || ["any", "caratula", "brossa"]).includes(v) ? "on" : ""}" data-v="${v}">${t}</span>`).join("")}</div>
      <span class="espai"></span><button class="btn prim" id="e-proposa">${ico("etiqueta")}Proposar canvis</button></div>
    <div id="e-res"></div>`;
  $$("#e-camps .pastilla").forEach((p) => (p.onclick = () => p.classList.toggle("on")));
  if ($("#e-desfes")) $("#e-desfes").onclick = async () => {
    if (!(await confirma("Desfer l'últim etiquetatge", `Tornaré a posar els camps de text tal com eren el ${h(bk.quan)} (${bk.n} fitxers). Les caràtules no es poden desfer.`, "Desfer"))) return;
    const e = await feina("desfes", { _titol: "Desfent l'últim etiquetatge" });
    if (e && e.estat === "fet") toast(`${e.resultat.restaurats} fitxers restaurats.`, "ok");
  };
  $("#e-proposa").onclick = async () => {
    const camps = $$("#e-camps .pastilla.on").map((p) => p.dataset.v);
    if (!camps.length) return toast("Tria què vols repassar.", "avis");
    const c = await valorCarpeta("e-carpeta"); if (!c) return;
    S.etiqCarpeta = $("#e-carpeta").value; S.etiqCamps = camps;
    const e = await feina("etiquetar", { quina: c, camps, _titol: "Preparant canvis d'etiquetes" });
    if (e && e.estat === "fet") {
      S.etiq = e.resultat; S.etiqDec = {};
      S.etiq.propostes.forEach((p) => { S.etiqDec[p.path] = Object.fromEntries(Object.keys(p.canvis).map((k) => [k, true])); });
      if (S.vista === "etiquetes") pintaEtiquetes();
    }
  };
  if (S.etiq) pintaEtiquetes();
};
function pintaEtiquetes() {
  const P = S.etiq.propostes;
  const nCanvis = () => Object.values(S.etiqDec).reduce((a, d) => a + Object.values(d).filter(Boolean).length, 0);
  const img = (m, t) => `<figure>${m && m.src ? `<img src="${m.src}">` : `<div class="buit">cap</div>`}<figcaption>${t}${m && m.w ? ` · ${m.w}×${m.h} · ${m.kb} KB` : ""}</figcaption></figure>`;
  $("#e-res").innerHTML = `
    <div class="fila mb"><h2 style="margin:0">${P.length} fitxers amb canvis proposats</h2><span class="espai"></span>${botonsMarca("etiq")}</div>
    ${P.length ? P.map((p, i) => `<div class="targeta proposta"><div class="fila"><b>${h(p.nom)}</b><span class="espai"></span>${botonsFitxer(p.path)}</div>
      ${p.canvis.titol ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="titol" ${S.etiqDec[p.path].titol ? "checked" : ""}><span class="suau">Títol/artista</span><div class="de-a"><span class="vell">${h(p.canvis.titol.actual)}</span>→<span class="nou">${h(p.canvis.titol.proposat)}</span><span class="apagat petit">${h(p.canvis.titol.font)}</span></div></div>` : ""}
      ${p.canvis.any ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="any" ${S.etiqDec[p.path].any ? "checked" : ""}><span class="suau">Any</span><div class="de-a"><span class="vell">${h(p.canvis.any.actual || "(buit)")}</span>→<span class="nou">${h(p.canvis.any.proposat)}</span><span class="apagat petit">${h(p.canvis.any.font)}</span></div></div>` : ""}
      ${p.canvis.caratula ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="caratula" ${S.etiqDec[p.path].caratula ? "checked" : ""}><span class="suau">Caràtula</span><div class="caratules">${img(p.canvis.caratula.actual, "la teva")}<span class="suau">→</span>${img(p.canvis.caratula.proposat, "proposada")}</div></div>` : ""}
      ${p.canvis.brossa ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="brossa" ${S.etiqDec[p.path].brossa ? "checked" : ""}><span class="suau">Brossa</span><div class="de-a"><span class="mono apagat">${h(p.canvis.brossa.camps.join(", "))}</span></div></div>` : ""}
    </div>`).join("") : `<div class="targeta suau">Res a proposar: tot està com toca.</div>`}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="e-n">${nCanvis()}</b> canvis marcats</span><span class="espai"></span><button class="btn prim gran" id="e-aplica">${ico("check")}Aplicar els marcats</button></div>`;
  $$("input[data-k]", $("#e-res")).forEach((x) => (x.onchange = () => { S.etiqDec[P[+x.dataset.i].path][x.dataset.k] = x.checked; $("#e-n").textContent = nCanvis(); }));
  $("[data-marca='etiq']").onclick = () => { P.forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = true))); pintaEtiquetes(); };
  $("[data-desmarca='etiq']").onclick = () => { P.forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = false))); pintaEtiquetes(); };
  $("#e-aplica").onclick = async () => {
    const decisions = P.map((p) => ({ path: p.path, ...S.etiqDec[p.path] })).filter((d) => d.titol || d.any || d.caratula || d.brossa);
    if (!decisions.length) return toast("No hi ha cap canvi marcat.", "avis");
    const e = await feina("etiquetar_aplica", { feina_id: S.etiq.feina_id, decisions, _titol: "Aplicant etiquetes" });
    if (e && e.estat === "fet") { toast(`${e.resultat.fets.length} fitxers etiquetats.`, "ok"); S.etiq = null; S.ini = await api().estat_inicial(); mostra("etiquetes"); }
  };
}

/* ================================================================== MOURE */
const CAMP_NOM = { titol: "títol", artista: "artista", energia: "energia", genere: "gènere", any: "any", caratula: "caràtula", qualitat: "qualitat" };
VISTES.moure = async () => {
  const n = S.ini.noms;
  vista().innerHTML = capEina("Moure", `L'últim pas: completa les etiquetes de les cançons de <b>${h(n.noves)}</b> (aquí mateix) i mou a <b>${h(n.coleccio)}</b> les que ja estan perfectes. Què ha de tenir una cançó per estar llesta es tria a la configuració.`, "moure",
    `${S.ini.programes.mp3tag ? `<button class="btn" id="mv-mp3tag">${ico("tag")}Obrir-les amb Mp3tag</button>` : ""}<button class="btn" id="mv-recarrega">${ico("refresca")}Tornar a llegir</button>`) +
    `<div id="mv-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint ${h(n.noves)}...</div></div>`;
  $("#mv-recarrega").onclick = () => carregaMoure(true);
  if ($("#mv-mp3tag")) $("#mv-mp3tag").onclick = async () => { const r = await api().mp3tag([], "noves"); if (!r.ok) toast(h(r.error), "err"); };
  carregaMoure(!S.moure);
};
async function carregaMoure(forca) {
  if (forca || !S.moure) {
    const e = await feina("per_moure", { _titol: "Mirant què es pot moure" });
    if (!e || e.estat !== "fet") { $("#mv-cont") && ($("#mv-cont").innerHTML = ""); return; }
    S.moure = e.resultat; S.moureEdits = {}; S.moureTriades = new Set(S.moure.files.filter((f) => !f.falta.length).map((f) => f.path));
    actualitzaXips();
  }
  if (S.vista === "moure") pintaMoure();
}
function pintaMoure() {
  const M = S.moure, E = S.moureEdits;
  const val = (f, c) => (E[f.path] && c in E[f.path] ? E[f.path][c] : f[c]) ?? "";
  const filtre = S.moureFiltre;
  const files = M.files.filter((f) => filtre === "totes" || (filtre === "llestes" ? !f.falta.length : f.falta.length));
  const nLlestes = M.files.filter((f) => !f.falta.length).length;
  const nEdits = Object.keys(E).length;
  const obl = new Set(M.obligatoris);
  const inp = (f, c, ample, extra = "") => `<input class="ed ${E[f.path] && c in E[f.path] ? "canviat" : ""} ${obl.has(c) && !val(f, c) ? "buit" : ""}" data-p='${q(f.path)}' data-c="${c}" value="${h(val(f, c))}" style="min-width:${ample}px" ${extra}>`;
  $("#mv-cont").innerHTML = `
    <div class="fila mb"><div class="segment">${[["totes", `Totes (${M.files.length})`], ["completar", `Per completar (${M.files.length - nLlestes})`], ["llestes", `Llestes (${nLlestes})`]].map(([v, t]) => `<button class="${filtre === v ? "on" : ""}" data-f="${v}">${t}</button>`).join("")}</div>
      <span class="espai"></span>${botonsMarca("moure")}</div>
    <div class="massiu mb"><span class="suau">A les marcades, posa:</span>
      <select id="mv-en"><option value="">energia...</option>${ENERGIES.map((x) => `<option>${x}</option>`).join("")}</select>
      <input type="text" id="mv-gen" list="generes" placeholder="gènere..." style="width:170px">
      <input type="text" id="mv-any" placeholder="any..." style="width:80px">
      <button class="btn" id="mv-aplica">Posar-ho</button><span class="espai"></span>
      <button class="btn ${nEdits ? "prim" : ""}" id="mv-desa" ${nEdits ? "" : "disabled"}>${ico("check")}Desar els canvis (${nEdits})</button></div>
    <datalist id="generes">${M.generes.map((g) => `<option value="${h(g)}">`).join("")}</datalist>
    <div class="targeta" style="padding:8px 10px"><table class="taula moure"><thead><tr><th></th><th>Títol</th><th>Artista</th><th>Energia</th><th>Gènere</th><th>Any</th><th>Qualitat</th><th>Estat</th><th></th></tr></thead><tbody>
    ${files.map((f) => `<tr data-fila='${q(f.path)}'><td style="width:30px"><input type="checkbox" data-sel='${q(f.path)}' ${S.moureTriades.has(f.path) ? "checked" : ""}></td>
      <td class="ed-c">${inp(f, "titol", 150)}</td><td class="ed-c">${inp(f, "artista", 130)}</td>
      <td class="ed-c"><select class="ed ${E[f.path] && "energia" in E[f.path] ? "canviat" : ""}" data-p='${q(f.path)}' data-c="energia"><option value="">–</option>${ENERGIES.map((x) => `<option ${val(f, "energia") === x ? "selected" : ""}>${x}</option>`).join("")}</select></td>
      <td class="ed-c">${inp(f, "genere", 120, 'list="generes"')}</td><td class="ed-c">${inp(f, "any", 56, 'maxlength="4"')}</td>
      <td>${khzBarra(f.khz, M.khz_minim)}</td>
      <td>${f.falta.length ? f.falta.map((x) => `<span class="etiqueta ${x === "qualitat" ? "err" : "avis"}">${CAMP_NOM[x] || x}</span>`).join(" ") : `<span class="etiqueta ok">llesta</span>`}${f.carpeta && f.carpeta !== "." ? ` <span class="etiqueta lila">${h(f.carpeta)}</span>` : ""}</td>
      <td class="acc">${botonsFitxer(f.path, { carpeta: false })}</td></tr>`).join("")}
    </tbody></table>${files.length ? "" : `<p class="suau" style="padding:10px">Res per aquí.</p>`}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="mv-n">${[...S.moureTriades].filter((p) => M.files.find((f) => f.path === p && !f.falta.length)).length}</b> llestes marcades per moure</span><span class="espai"></span>
      <button class="btn prim gran" id="mv-mou">${ico("moure")}Moure a ${h(S.ini.noms.coleccio)}</button></div>`;
  $$("[data-f]").forEach((b) => (b.onclick = () => { S.moureFiltre = b.dataset.f; pintaMoure(); }));
  lligaMarca("moure", () => files.map((f) => f.path), S.moureTriades, pintaMoure);
  $$("input[data-sel]").forEach((x) => (x.onchange = () => { const p = JSON.parse(x.dataset.sel); x.checked ? S.moureTriades.add(p) : S.moureTriades.delete(p); }));
  $$(".ed").forEach((x) => (x.onchange = () => {
    const p = JSON.parse(x.dataset.p), c = x.dataset.c, f = M.files.find((y) => y.path === p);
    if (c === "any" && x.value && !/^\d{4}$/.test(x.value.trim())) { toast("L'any ha de ser de 4 xifres (p. ex. 1998).", "avis"); x.value = f.any || ""; return; }
    E[p] = E[p] || {};
    if ((x.value || "") === (f[c] || "")) delete E[p][c]; else E[p][c] = x.value;
    if (!Object.keys(E[p]).length) delete E[p];
    x.classList.toggle("canviat", !!(E[p] && c in E[p]));
    const n = Object.keys(E).length;
    $("#mv-desa").disabled = !n; $("#mv-desa").classList.toggle("prim", !!n);
    $("#mv-desa").innerHTML = `${ico("check")}Desar els canvis (${n})`;
  }));
  $("#mv-aplica").onclick = () => {
    const en = $("#mv-en").value, gen = $("#mv-gen").value.trim(), any = $("#mv-any").value.trim();
    if (!en && !gen && !any) return toast("Tria què vols posar.", "avis");
    if (any && !/^\d{4}$/.test(any)) return toast("L'any ha de ser de 4 xifres (p. ex. 1998).", "avis");
    if (!S.moureTriades.size) return toast("Marca alguna cançó.", "avis");
    S.moureTriades.forEach((p) => { E[p] = E[p] || {}; if (en) E[p].energia = en; if (gen) E[p].genere = gen; if (any) E[p].any = any; });
    pintaMoure();
    toast("Posat. Recorda «Desar els canvis».");
  };
  $("#mv-desa").onclick = desaMoure;
  $("#mv-mou").onclick = async () => {
    if (Object.keys(E).length && !(await confirma("Hi ha canvis sense desar", "Els deso abans de moure?", "Desar i continuar"))) return;
    if (Object.keys(E).length) await desaMoure();
    const llestes = S.moure.files.filter((f) => !f.falta.length && S.moureTriades.has(f.path)).map((f) => f.path);
    if (!llestes.length) return toast("No hi ha cap cançó llesta marcada. Completa'n les etiquetes primer.", "avis");
    if (!(await confirma("Moure a la col·lecció", `Mouré <b>${llestes.length}</b> cançons a <b>${h(S.ini.carpetes.coleccio)}</b>${S.ini.config.rekordbox.activa ? " i actualitzaré el rekordbox.xml" : ""}.`, "Moure"))) return;
    const e = await feina("moure", { paths: llestes, _titol: `Movent ${llestes.length} cançons` });
    if (e && e.estat === "fet") { avisFet(`${e.resultat.moguts} cançons a la col·lecció.${e.resultat.rekordbox ? " rekordbox.xml actualitzat." : ""}`); S.tauler = null; carregaMoure(true); }
  };
}
async function desaMoure() {
  const canvis = Object.entries(S.moureEdits).map(([path, c]) => ({ path, ...c }));
  if (!canvis.length) return;
  const r = await api().desa_etiquetes(canvis);
  if (r.errors && r.errors.length) toast("No s'han pogut desar: " + h(r.errors.join("; ")), "err");
  const nous = Object.fromEntries(r.files.map((f) => [f.path, f]));
  S.moure.files = S.moure.files.map((f) => nous[f.path] || f);
  S.moure.generes = [...new Set([...S.moure.generes, ...r.files.map((f) => f.genere).filter(Boolean)])].sort();
  S.moureEdits = {};
  r.files.forEach((f) => { if (!f.falta.length) S.moureTriades.add(f.path); });
  toast(`${r.files.length} cançons desades.`, "ok");
  actualitzaXips();
  pintaMoure();
}

/* ================================================================== DUPLICATS */
VISTES.duplicats = () => {
  vista().innerHTML = capEina("Duplicats", `Agrupo les còpies de la mateixa cançó (un remix <i>no</i> és un duplicat de l'original) i et proposo quedar-te la de més qualitat: tall d'espectre, després bitrate, després mida. Les altres van a <b>${h(S.ini.noms.rebutjats)}</b>, no s'esborra res.`, "qualitat") + `
    <div class="targeta fila mb">${selectorCarpeta("d-carpeta", S.dupCarpeta || "coleccio")}<span class="espai"></span><button class="btn prim" id="d-busca">${ico("duplicats")}Buscar duplicats</button></div>
    <div id="d-res"></div>`;
  $("#d-busca").onclick = async () => {
    const c = await valorCarpeta("d-carpeta"); if (!c) return;
    S.dupCarpeta = $("#d-carpeta").value;
    const e = await feina("duplicats", { quina: c, _titol: "Buscant duplicats" });
    if (e && e.estat === "fet") {
      S.dup = e.resultat; S.dupQuina = c; S.dupDec = {};
      S.dup.grups.forEach((g, i) => (S.dupDec[i] = { on: true, conserva: g.fitxers[0].path }));
      if (S.vista === "duplicats") pintaDuplicats();
    }
  };
  if (S.dup) pintaDuplicats();
};
function pintaDuplicats() {
  const G = S.dup.grups;
  $("#d-res").innerHTML = `<div class="fila mb"><h2 style="margin:0">${G.length} grups amb duplicats</h2><span class="espai"></span>${G.length ? botonsMarca("dup") : ""}</div>
    ${G.map((g, i) => `<div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-g="${i}" ${S.dupDec[i].on ? "checked" : ""}><b>Netejar aquest grup</b></label></div>
      <table class="taula"><tbody>${g.fitxers.map((f) => `<tr><td style="width:30px"><input type="radio" name="g${i}" data-gi="${i}" value="${h(f.path)}" ${S.dupDec[i].conserva === f.path ? "checked" : ""}></td>
        <td>${h(f.nom)}<div class="apagat petit">${h(f.carpeta)}</div></td><td class="num">${f.br} kbps</td><td class="num">${f.mb} MB</td><td>${khzBarra(f.khz, S.ini.config.qualitat.khz_minim)}</td>
        <td>${S.dupDec[i].conserva === f.path ? `<span class="etiqueta ok">es queda</span>` : `<span class="etiqueta err">a Rebutjades</span>`}</td><td class="acc">${botonsFitxer(f.path)}</td></tr>`).join("")}</tbody></table></div>`).join("")}
    ${G.length ? `<div class="barra-accio"><span class="espai"></span><button class="btn prim gran" id="d-aplica">Netejar els grups marcats</button></div>` : `<div class="targeta suau">Cap duplicat. Ben endreçat!</div>`}`;
  if (G.length) {
    $("[data-marca='dup']").onclick = () => { G.forEach((g, i) => (S.dupDec[i].on = true)); pintaDuplicats(); };
    $("[data-desmarca='dup']").onclick = () => { G.forEach((g, i) => (S.dupDec[i].on = false)); pintaDuplicats(); };
  }
  $$("input[data-g]").forEach((x) => (x.onchange = () => (S.dupDec[+x.dataset.g].on = x.checked)));
  $$("input[data-gi]").forEach((x) => (x.onchange = () => { S.dupDec[+x.dataset.gi].conserva = x.value; pintaDuplicats(); }));
  if ($("#d-aplica")) $("#d-aplica").onclick = async () => {
    const decisions = G.map((g, i) => ({ conserva: S.dupDec[i].conserva, treu: g.fitxers.map((f) => f.path).filter((p) => p !== S.dupDec[i].conserva), on: S.dupDec[i].on })).filter((d) => d.on);
    if (!decisions.length) return;
    const e = await feina("duplicats_aplica", { quina: S.dupQuina, decisions, _titol: "Netejant duplicats" });
    if (e && e.estat === "fet") { toast(`${e.resultat.moguts} còpies apartades.`, "ok"); S.dup = null; mostra("duplicats"); }
  };
}

/* ================================================================== REPORTS */
VISTES.reports = async () => {
  const rs = await api().reports();
  vista().innerHTML = capEina("Reports", "Cada feina deixa un report: el resum, què no s'ha trobat i per què, i el registre sencer.", "") +
    (rs.length ? `<div class="reports"><div class="targeta llista">${rs.map((r, i) => `<a data-i="${i}">${h(r.nom)}</a>`).join("")}</div><div class="targeta visor"><div class="fila mb"><span class="espai"></span><button class="btn fantasma" id="rp-obre">Obrir al Bloc de notes</button></div><div class="pre" id="rp-text"></div></div></div>` : `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Encara no hi ha cap report.</div>`);
  const obre = async (i) => {
    $$(".reports .llista a").forEach((a) => a.classList.toggle("actiu", +a.dataset.i === i));
    $("#rp-text").textContent = await api().llegeix_report(rs[i].path);
    $("#rp-obre").onclick = () => api().obre(rs[i].path);
  };
  $$(".reports .llista a").forEach((a) => (a.onclick = () => obre(+a.dataset.i)));
  if (rs.length) obre(0);
};

/* ================================================================== CONFIGURACIO */
VISTES.config = async (anar) => {
  S.ini = await api().estat_inicial();
  const c = S.ini.config, k = S.ini.carpetes, n = S.ini.noms, prog = c.programada, rb = c.rekordbox, mv = c.moure;
  const v = (sec, cl) => h(c[sec][cl] ?? "");
  const ruta = (sec, cl, placeholder, fitxer = false) => `<div class="ruta"><input type="text" data-k="${sec}.${cl}" value="${v(sec, cl)}" placeholder="${h(placeholder || "")}"><button class="btn" data-tria="${sec}.${cl}" data-fitxer="${fitxer ? 1 : ""}">Tria...</button></div>`;
  const interr = (key, on) => `<label class="interruptor"><input type="checkbox" data-k="${key}" ${on ? "checked" : ""}><i></i></label>`;
  const ign = await api().ignorades();
  const arbre = k.base ? `${h(k.base)}\\\n├─ ${h(n.noves)}\\          ← el que es baixa\n│   └─ ${h(n.remixos)}\\\n├─ ${h(n.revisar)}\\\n│   ├─ ${h(n.millors)}\\\n│   └─ ${h(n.rebutjats)}\\\n├─ ${h(n.coleccio)}\\       ← la bona, per punxar\n└─ rekordbox.xml` : "";
  vista().innerHTML = `
    <div class="cap"><div><h1>Configuració</h1><p>Tot el que depèn d'aquest ordinador. Es desa a <span class="mono">${h(S.ini.dades)}</span>, fora del programa: les actualitzacions no ho toquen.</p></div>
      <div class="accions"><span class="desat" id="cf-estat">${ico("check")}Els canvis es desen sols</span></div></div>
    <div class="index-cfg"><a class="pastilla" data-sec="carpetes">Carpetes</a><a class="pastilla" data-sec="soulseek">Soulseek</a><a class="pastilla" data-sec="spotify">Spotify</a><a class="pastilla" data-sec="qualitat">Qualitat</a><a class="pastilla" data-sec="etiquetes">Etiquetes</a><a class="pastilla" data-sec="moure">Moure</a><a class="pastilla" data-sec="rekordbox">rekordbox</a><a class="pastilla" data-sec="programada">Baixada programada</a><a class="pastilla" data-sec="ignorades">Ignorades</a><a class="pastilla" data-sec="programa">Programa</a></div>

    <div class="targeta" id="sec-carpetes"><h2>Carpetes</h2>
      <div class="formulari"><span class="etiq">Carpeta de música</span>${ruta("carpetes", "base", "Tria la teva carpeta MUSICA")}
        <span class="ajuda">Només cal aquesta. A dins, el programa fa servir aquesta estructura:</span></div>
      ${arbre ? `<div class="reixa c2 mt"><div class="targeta" style="background:rgba(0,0,0,.2)"><div class="arbre">${arbre}</div></div>
        <div>${S.ini.estructura_antiga ? `<div class="avis-caixa"><b>Ara mateix fas servir les carpetes antigues</b> (MUSICA, _NOU, _MILLORS...).<div class="fila mt"><button class="btn prim" id="cf-reorg">Veure la proposta per passar a la nova</button></div></div>` : `<div class="info-caixa">Totes les carpetes estan al seu lloc.<div class="fila mt"><button class="btn" id="cf-crea">Crear les que falten</button><button class="btn fantasma" data-carpeta="base">${ico("carpeta")}Obrir</button></div></div>`}</div></div>` : ""}
      <details class="desplegable mt"><summary>Canviar una carpeta concreta (normalment no cal)</summary><div class="formulari mt">
        <span class="etiq">${h(n.noves)}</span>${ruta("carpetes", "noves", k.noves)}
        <span class="etiq">${h(n.remixos)}</span>${ruta("carpetes", "remixos", k.remixos)}
        <span class="etiq">${h(n.millors)}</span>${ruta("carpetes", "millors", k.millors)}
        <span class="etiq">${h(n.rebutjats)}</span>${ruta("carpetes", "rebutjats", k.rebutjats)}
        <span class="etiq">${h(n.coleccio)}</span>${ruta("carpetes", "coleccio", k.coleccio)}
        <span class="ajuda">Buides = les de l'estructura (en gris).</span></div></details></div>

    <div class="targeta" id="sec-soulseek"><h2>Soulseek</h2><div class="formulari">
      <span class="etiq">Usuari</span><input type="text" data-k="soulseek.usuari" value="${v("soulseek", "usuari")}">
      <span class="etiq">Contrasenya</span><input type="password" data-k="soulseek.contrasenya" placeholder="${c.soulseek.contrasenya_posat ? "•••••••• (desada i xifrada)" : ""}">
      <span class="etiq">sockseek.exe</span>${ruta("soulseek", "sockseek", S.ini.sockseek, true)}
      <span class="ajuda">${S.ini.sockseek_hi_es ? `<span style="color:var(--ok)">Trobat.</span>` : `<span style="color:var(--avis)">No hi és.</span>`} <a href="#" id="cf-baixa-ss">Baixar l'última versió de GitHub</a></span>
      <span class="etiq">Cerca ràpida</span>${interr("soulseek.cerca_rapida", c.soulseek.cerca_rapida)}
      <span class="ajuda">Soulseek només deixa una connexió per usuari: si tens obert un altre programa de Soulseek amb el mateix usuari, un dels dos quedarà fora.</span></div></div>

    <div class="targeta" id="sec-spotify"><h2>Spotify</h2><div class="formulari">
      <span class="etiq">Client ID</span><input type="text" data-k="spotify.client_id" value="${v("spotify", "client_id")}">
      <span class="etiq">Client secret</span><input type="password" data-k="spotify.client_secret" placeholder="${c.spotify.client_secret_posat ? "•••••••• (desat i xifrat)" : ""}">
      <span class="etiq">Redirect URI</span><span class="mono"><span class="copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span></span>
      <span class="etiq">Connexió</span><div class="fila">${c.spotify.refresh_token_posat ? `<span class="etiqueta ok">connectat</span>` : `<span class="etiqueta avis">no connectat</span>`}<button class="btn" id="sp-connecta">Connectar${c.spotify.refresh_token_posat ? " de nou" : ""}</button>${c.spotify.refresh_token_posat ? `<button class="btn fantasma" id="sp-desconnecta">Desconnectar</button>` : ""}</div></div>
      <details class="desplegable mt"><summary>Com aconseguir el Client ID i el secret (un sol cop)</summary><ol class="passos mt">
        <li><div>Ves a <a href="#" data-url="https://developer.spotify.com/dashboard">developer.spotify.com/dashboard</a> i entra amb el teu compte.</div></li>
        <li><div><b>Create app</b>. Nom: el que vulguis. Redirect URI: <span class="mono copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span> (clica per copiar-la), <b>Add</b>. Marca <b>Web API</b> i desa.</div></li>
        <li><div>A <b>Settings</b> hi ha el Client ID; el secret, a <b>View client secret</b>. Enganxa'ls aquí, desa i clica <b>Connectar</b>.</div></li>
        <li><div>Spotify demana que el propietari de l'app tingui Premium, i les llistes que no són teves només es poden llegir per la pàgina pública (fins a 100 cançons).</div></li></ol></details></div>

    <div class="targeta" id="sec-qualitat"><h2>Qualitat</h2><div class="formulari">
      <span class="etiq">Bitrate mínim (kbps)</span><input type="number" data-k="qualitat.kbps_minim" value="${v("qualitat", "kbps_minim")}" style="width:110px">
      <span class="etiq">Tall mínim (kHz)</span><input type="number" step="0.5" data-k="qualitat.khz_minim" value="${v("qualitat", "khz_minim")}" style="width:110px">
      <span class="ajuda">Per sota, la cançó es considera un «fake» (un mp3 pitjor recodificat). 19 kHz és un bon punt. Es comprova en baixar cada cançó.</span>
      <span class="etiq">Marge per a millors versions (kHz)</span><input type="number" step="0.5" data-k="qualitat.khz_marge_millora" value="${v("qualitat", "khz_marge_millora")}" style="width:110px">
      <span class="etiq">Fonts alternatives</span><input type="number" data-k="qualitat.reintents_maxims" value="${v("qualitat", "reintents_maxims")}" style="width:110px">
      <span class="ajuda">Quantes fonts més prova quan una cançó surt tallada.</span>
      <span class="etiq">També SoundCloud</span>${interr("fonts.soundcloud", c.fonts.soundcloud)}
      <span class="ajuda">Si Soulseek no la troba, prova les descàrregues que l'artista ha deixat obertes a SoundCloud (mai l'streaming).</span></div></div>

    <div class="targeta" id="sec-etiquetes"><h2>Etiquetes</h2><div class="formulari">
      <span class="etiq">Prefix dels remixos</span><input type="text" data-k="etiquetes.prefix_remix" value="${v("etiquetes", "prefix_remix")}" style="width:160px">
      <span class="etiq">Exigència per títol/artista</span><input type="number" step="0.5" data-k="etiquetes.llindar_titol" value="${v("etiquetes", "llindar_titol")}" style="width:110px">
      <span class="etiq">Exigència per any/caràtula</span><input type="number" step="0.5" data-k="etiquetes.llindar_dades" value="${v("etiquetes", "llindar_dades")}" style="width:110px">
      <span class="ajuda">Normalment no cal tocar-ho. Més alt = més exigent abans de proposar un canvi.</span>
      <span class="etiq">Mp3tag (opcional)</span>${ruta("programes", "mp3tag", S.ini.programes.mp3tag || "no instal·lat (no cal)", true)}
      <span class="ajuda">No cal: les etiquetes es poden editar a Moure. Si el tens, sortirà un botó per obrir-hi les cançons.</span></div></div>

    <div class="targeta" id="sec-moure"><h2>Moure a la col·lecció</h2><div class="formulari">
      <span class="etiq">Una cançó està llesta si té</span><div class="pastilles" id="mv-obl">${["titol", "artista", "energia", "genere", "any", "caratula"].map((x) => `<span class="pastilla ${mv.obligatoris.includes(x) ? "on" : ""}" data-v="${x}">${CAMP_NOM[x]}</span>`).join("")}</div>
      <span class="ajuda">L'energia és el camp Àlbum (+0 a +4). La dècada surt de l'any.</span>
      <span class="etiq">I la qualitat és bona</span>${interr("moure.qualitat_ok", mv.qualitat_ok)}
      <span class="ajuda">No deixa moure les que tenen el tall de freqüències per sota del mínim.</span>
      <span class="etiq">Incloure els remixos</span>${interr("moure.inclou_remixos", mv.inclou_remixos)}</div></div>

    <div class="targeta" id="sec-rekordbox"><h2>rekordbox</h2><div class="formulari">
      <span class="etiq">Actualitzar el rekordbox.xml</span>${interr("rekordbox.activa", rb.activa)}
      <span class="ajuda">Cada cop que mous cançons a la col·lecció. Hi ha tota la col·lecció i llistes fetes.</span>
      <span class="etiq">Fitxer</span><input type="text" data-k="rekordbox.xml" value="${v("rekordbox", "xml")}" placeholder="${h(S.ini.rekordbox.xml)}">
      <span class="ajuda">Buit = a la carpeta de música. Normalment no cal canviar-lo.</span>
      <span class="etiq">Llistes</span><div class="fila">${[["per_genere", "Per gènere"], ["per_energia", "Per energia"], ["per_llista", "Per llista d'Spotify"]].map(([x, t]) => `<label class="fila petit">${interr("rekordbox." + x, rb[x])}${t}</label>`).join("")}</div>
      <span></span><div class="fila"><button class="btn" id="rb-ara">Escriure'l ara</button><span class="suau petit">${S.ini.rekordbox.ultim ? `Últim: ${new Date(S.ini.rekordbox.ultim.quan * 1000).toLocaleString("ca-ES")} · ${num(S.ini.rekordbox.ultim.n)} cançons` : "Encara no s'ha escrit mai."}</span></div></div>
      <details class="desplegable mt"><summary>Com connectar-lo al rekordbox (un sol cop)</summary><ol class="passos mt">
        <li><div>rekordbox › <b>Preferències › Visualització › Disposició</b>: marca <b>rekordbox xml</b> (perquè surti a l'arbre de l'esquerra).</div></li>
        <li><div><b>Preferències › Avançat › Base de dades › rekordbox xml › Biblioteca importada</b>: tria el fitxer <span class="mono">${h(S.ini.rekordbox.xml)}</span>.</div></li>
        <li><div><b>Preferències › Anàlisi</b>: activa l'<b>anàlisi automàtica</b> en importar (BPM, tonalitat, forma d'ona...).</div></li>
        <li><div>A l'arbre, <b>rekordbox xml › Musica</b>: clic dret a una llista (o a tota la carpeta) › <b>Importar</b>. Les noves s'analitzen soles; les que ja tenies no es perden.</div></li>
        <li><div>Després de cada «Moure», al rekordbox: clic dret a <b>rekordbox xml</b> › <b>Actualitzar</b> i torna a importar.</div></li></ol>
        <p class="apagat petit">Els noms dels menús poden variar una mica segons la versió del rekordbox. L'anàlisi la fa sempre el rekordbox: el programa li deixa les cançons preparades i ordenades en llistes.</p></details></div>

    <div class="targeta" id="sec-programada"><h2>Baixada programada</h2><div class="formulari">
      <span class="etiq">Activa</span><label class="interruptor"><input type="checkbox" id="pg-activa" ${prog.activa ? "checked" : ""}><i></i></label>
      <span class="etiq">Hora</span><input type="time" id="pg-hora" value="${h(prog.hora)}" style="width:120px">
      <span class="etiq">Dies</span><div class="pastilles" id="pg-dies">${["DL", "DT", "DC", "DJ", "DV", "DS", "DG"].map((d) => `<span class="pastilla ${prog.dies.includes(d) ? "on" : ""}" data-d="${d}">${d}</span>`).join("")}</div>
      <span class="etiq">També SoundCloud</span><label class="interruptor"><input type="checkbox" id="pg-sc" ${prog.inclou_soundcloud ? "checked" : ""}><i></i></label>
      <span class="ajuda">Baixa sola el que falta de les llistes marcades (menys les ignorades) i t'avisa amb una notificació. L'ordinador ha d'estar encès (si no, ho fa en engegar-lo).</span>
      <span></span><div class="fila"><button class="btn prim" id="pg-desa">Desar la programació</button><span class="suau petit" id="pg-estat"></span></div></div></div>

    <div class="targeta" id="sec-ignorades"><div class="fila mb"><h2 style="margin:0">Cançons ignorades (${ign.length})</h2><span class="espai"></span></div>${ign.length ? `<table class="taula"><tbody>${ign.slice(0, 200).map((x) => `<tr><td><b>${h(x.titol)}</b> <span class="suau">${h((x.artistes || []).join(", "))}</span></td><td class="apagat petit">${h(x.quan)}</td><td class="acc"><button class="btn fantasma petit" data-desig="${h(x.clau)}">Recuperar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap. A «Llistes», el botó Ignorar fa que una cançó no te la torni a proposar.</p>`}</div>

    <div class="targeta" id="sec-programa"><h2>Programa</h2>
      <p class="suau">Versió <b style="color:var(--text)">${h(S.ini.versio.commit || "?")}</b> · ${h(S.ini.versio.data || "")} · branca ${h(S.ini.versio.branca || "?")}<br><span class="apagat petit">${h(S.ini.versio.missatge || "")}</span></p>
      <div class="fila"><button class="btn" id="pr-comprova">${ico("refresca")}Buscar actualitzacions</button><button class="btn" id="pr-acces">Crear l'accés directe (barra de tasques)</button><button class="btn" id="pr-diag">Diagnòstic</button><button class="btn" id="cf-importa">Importar del sistema antic</button><button class="btn fantasma" data-mostra='${q(S.ini.dades)}'>${ico("carpeta")}Carpeta de dades</button></div>
      <div id="pr-res" class="mt"></div></div>`;

  $$("[data-tria]").forEach((b) => (b.onclick = async () => {
    const inp = $(`input[data-k="${b.dataset.tria}"]`);
    const r = b.dataset.fitxer ? await api().tria_fitxer(inp.value || inp.placeholder) : await api().tria_carpeta(inp.value || inp.placeholder);
    if (r) { inp.value = r; inp.dispatchEvent(new Event("change")); }
  }));
  // desat automatic: cada canvi es desa sol (els secrets, en sortir del camp)
  const desaAra = async (x) => {
    clearTimeout(S._cfg);
    S._cfg = setTimeout(async () => {
      await desaConfig(true);
      const e = $("#cf-estat");
      if (e) { e.classList.add("fet"); e.innerHTML = `${ico("check")}Desat`; setTimeout(() => { e.classList.remove("fet"); e.innerHTML = `${ico("check")}Els canvis es desen sols`; }, 1800); }
      if (x && x.type === "password" && x.value) { x.value = ""; x.placeholder = "•••••••• (desada i xifrada)"; }
      if (x && x.dataset.k === "carpetes.base") mostra("config", "carpetes");
    }, x && x.type === "text" ? 500 : 150);
  };
  $$("[data-k]").forEach((x) => x.addEventListener("change", () => desaAra(x)));
  $$("#mv-obl .pastilla").forEach((x) => x.addEventListener("click", () => desaAra(null)));
  $$("[data-sec]").forEach((x) => (x.onclick = () => { const t = $("#sec-" + x.dataset.sec); if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); }));
  $("#cf-importa").onclick = assistent;
  if ($("#cf-reorg")) $("#cf-reorg").onclick = proposaReorganitzar;
  if ($("#cf-crea")) $("#cf-crea").onclick = async () => { await api().crea_estructura(); toast("Carpetes creades.", "ok"); };
  $$("#mv-obl .pastilla, #pg-dies .pastilla").forEach((x) => (x.onclick = () => x.classList.toggle("on")));
  $("#cf-baixa-ss").onclick = async (e) => { e.preventDefault(); const f = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (f && f.estat === "fet") { toast(`sockseek ${h(f.resultat.versio)} a punt.`, "ok"); mostra("config", "soulseek"); } };
  $("#sp-connecta").onclick = async () => {
    await desaConfig(true);
    toast("T'he obert el navegador: dona-li a «Agree».", "");
    const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" });
    if (f && f.estat === "fet") { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.llistes = null; mostra("config", "spotify"); }
  };
  if ($("#sp-desconnecta")) $("#sp-desconnecta").onclick = async () => { await api().spotify_desconnecta(); mostra("config", "spotify"); };
  $("#rb-ara").onclick = async () => { await desaConfig(true); const e = await feina("rekordbox", { _titol: "Escrivint el rekordbox.xml" }); if (e && e.estat === "fet") toast("rekordbox.xml escrit.", "ok"); };
  api().estat_programada().then((e) => { if ($("#pg-estat")) $("#pg-estat").textContent = e ? `Programada. Propera: ${e.propera || "?"}` : (S.ini.windows ? "No programada." : ""); });
  $("#pg-desa").onclick = async () => {
    const r = await api().programada({ activa: $("#pg-activa").checked, hora: $("#pg-hora").value, dies: $$("#pg-dies .pastilla.on").map((x) => x.dataset.d), inclou_soundcloud: $("#pg-sc").checked });
    if (!r.ok) toast("No s'ha pogut programar: " + h(r.error), "err");
    else toast(r.config.activa ? "Baixada programada desada." : "Baixada programada desactivada.", "ok");
    $("#pg-estat").textContent = r.estat ? `Programada. Propera: ${r.estat.propera || "?"}` : "No programada.";
  };
  $$("[data-desig]").forEach((b) => (b.onclick = async () => { await api().designora([b.dataset.desig]); b.closest("tr").remove(); }));
  $("#pr-comprova").onclick = async () => {
    $("#pr-res").innerHTML = `<span class="suau">Mirant GitHub...</span>`;
    const r = await api().comprova_actualitzacio();
    $("#pr-res").innerHTML = r.pendents == null ? `<span class="suau">No ho he pogut comprovar (sense connexió o sense git).</span>` :
      r.pendents === 0 ? `<span class="etiqueta ok">Tens l'última versió</span>` :
        `<div class="info-caixa fila"><b>Hi ha ${r.pendents} canvis nous.</b><span class="espai"></span><button class="btn prim" id="pr-actualitza">Actualitzar ara</button></div>`;
    if ($("#pr-actualitza")) $("#pr-actualitza").onclick = actualitza;
  };
  $("#pr-acces").onclick = async () => {
    const r = await api().acces_directe();
    if (r.ok) modal(`<h2>Accés directe creat</h2><p class="suau">N'hi ha un a l'escriptori i un al menú Inici, amb la icona del vinil.</p><ol class="passos mt"><li><div>Clic dret damunt de l'accés directe de l'escriptori.</div></li><li><div>«Ancora a la barra de tasques» (al Windows 11, primer «Mostra més opcions»).</div></li><li><div>Si a la barra hi tens un Musica d'abans (en blanc o el Python), treu-lo primer: clic dret › Desancora.</div></li></ol><p class="apagat petit">També pots ancorar directament la finestra oberta: clic dret a la icona de la barra › Ancora. Si després mous la carpeta del programa, obre'l un cop amb Musica.bat de la carpeta nova i el botó ancorat tornarà a funcionar.</p><div class="fila dreta mt2"><button class="btn prim" onclick="tancaModal()">Entesos</button></div>`);
    else toast("No s'ha pogut crear: " + h(r.error), "err");
  };
  $("#pr-diag").onclick = async () => {
    $("#pr-res").innerHTML = `<span class="suau">Provant-ho tot...</span>`;
    const e = await feina("diagnostic", { _titol: "Diagnòstic" });
    if (e && e.estat === "fet") $("#pr-res").innerHTML = taulaDiagnostic(e.resultat);
  };
  if (anar) {
    const s = $("#sec-" + anar);
    if (s) { s.scrollIntoView({ behavior: "smooth", block: "start" }); s.classList.add("ressalta"); setTimeout(() => s.classList.remove("ressalta"), 1700); }
  }
};
function taulaDiagnostic(r) {
  return `<table class="taula"><tbody>${r.proves.map((p) => `<tr><td>${p.ok ? `<span class="etiqueta ok">OK</span>` : `<span class="etiqueta err">Falla</span>`}</td><td><b>${h(p.nom)}</b></td><td class="suau petit">${h(p.detall)}</td></tr>`).join("")}</tbody></table>`;
}
async function desaConfig(silenci) {
  const canvis = {};
  $$("[data-k]").forEach((x) => {
    const [sec, cl] = x.dataset.k.split(".");
    canvis[sec] = canvis[sec] || {};
    let v = x.type === "checkbox" ? x.checked : x.value;
    if (x.type === "number") { v = x.step && x.step !== "1" ? parseFloat(v) : parseInt(v, 10); if (isNaN(v)) return; }
    if (x.type === "password" && !v) return;
    canvis[sec][cl] = v;
  });
  if ($("#mv-obl")) { canvis.moure = canvis.moure || {}; canvis.moure.obligatoris = $$("#mv-obl .pastilla.on").map((x) => x.dataset.v); }
  const r = await api().desa_config(canvis);
  S.ini = { ...S.ini, ...r };
  S.moure = null; S.tauler = null;
  actualitzaXips();
  if (!silenci) { toast("Configuració desada.", "ok"); mostra("config"); }
}
async function actualitza() {
  if (!(await confirma("Actualitzar el programa", "Tancaré la finestra, baixaré l'última versió de GitHub i el tornaré a obrir. La teva configuració no es toca.", "Actualitzar"))) return;
  const r = await api().actualitza();
  if (!r.ok) toast(h(r.error), "err");
}

/* ------------------------------------------------------------------ reorganitzar carpetes */
async function proposaReorganitzar() {
  const p = await api().pla_carpetes();
  if (!p.moviments.length) { toast("Ja està tot al seu lloc.", "ok"); return; }
  const m = modal(`<h2>Ordenar les carpetes</h2>
    <p class="suau">Les carpetes seguiran el camí de cada cançó: <b>1 Noves</b> (el que es baixa) → <b>2 Per revisar</b> (millors versions i rebutjades) → <b>3 Col·lecció</b> (la bona, per punxar). No s'esborra res: només es mou i es canvia de nom. La memòria del programa (etiquetes llegides, kHz) segueix els fitxers.</p>
    <div class="targeta mt" style="background:rgba(0,0,0,.2)"><div class="arbre">${h(p.base)}\\\n${p.estructura.map((x) => "   " + h(x) + "\\").join("\n")}</div></div>
    <table class="taula mt"><tbody>${p.moviments.map((x, i) => `<tr><td style="width:30px"><input type="checkbox" data-mov="${i}" checked></td><td><b>${h(x.que)}</b>${x.n ? ` <span class="apagat petit">(${num(x.n)} cançons)</span>` : ""}<div class="mono apagat">${h(x.de)}</div><div class="mono">→ ${h(x.a)}</div>${x.fusio ? `<div class="petit" style="color:var(--avis)">La carpeta de destí ja existeix: s'hi afegirà el contingut.</div>` : ""}</td></tr>`).join("")}</tbody></table>
    ${p.programa_dins ? `<div class="avis-caixa mt petit"><b>El programa és dins de la carpeta de música</b> (${h(p.programa)}). Mentre està obert no el puc moure. Quan acabis, tanca'l i mou la carpeta del programa a <b>Documents\\Programes\\Musica</b>; després torna a crear l'accés directe (Configuració › Programa).</div>` : ""}
    <div class="avis-caixa mt petit">Tanca el rekordbox, el Mp3tag i qualsevol programa que tingui obertes cançons d'aquestes carpetes abans de continuar.</div>
    <div class="fila dreta mt2"><button class="btn fantasma" onclick="tancaModal()">Ara no</button><button class="btn prim" id="rg-ok">Ordenar les marcades</button></div>`, { ample: true });
  $("#rg-ok", m).onclick = async () => {
    const ids = $$("input[data-mov]", m).filter((x) => x.checked).map((x) => p.moviments[+x.dataset.mov].id);
    tancaModal();
    if (!ids.length) return;
    const e = await feina("reorganitza", { ids, _titol: "Ordenant les carpetes" });
    if (e && e.estat === "fet") { toast(`${e.resultat.fets} carpetes ordenades.`, "ok"); S.ini = await api().estat_inicial(); S.tauler = null; mostra("inici"); }
  };
}

/* ------------------------------------------------------------------ assistent */
async function assistent() {
  const antic = await api().busca_antic();
  const m = modal(`<div class="fila" style="gap:16px"><div class="vinil gira" style="width:56px;height:56px"><span></span></div><div><h2 style="margin:0">Benvingut a Musica</h2><p class="suau" style="margin:4px 0 0">Posem-ho a punt en un minut.</p></div></div>
    <div class="targeta mt2"><h3>Ja feies servir el «! MUSICA.bat»?</h3><p class="suau petit">Importo la configuració (carpetes, usuari de Soulseek, credencials i permís d'Spotify, llistes) i el sockseek. Les contrasenyes es desen xifrades.</p>
      <div class="ruta mt"><input type="text" id="as-ruta" value="${h(antic)}" placeholder="La carpeta on hi ha el ! MUSICA.bat i _sistema"><button class="btn" id="as-tria">Tria...</button></div>
      <div class="fila dreta mt"><button class="btn prim" id="as-importa">Importar</button></div><div id="as-res"></div></div>
    <div class="targeta mt"><h3>És el primer cop</h3><p class="suau petit">Tria la carpeta on vols la música (es crearan <b>1 Noves</b>, <b>2 Per revisar</b> i <b>3 Col·lecció</b>) i baixo el sockseek.</p>
      <div class="ruta mt"><input type="text" id="as-base" placeholder="Per exemple: Documents\\Música"><button class="btn" id="as-tria2">Tria...</button></div>
      <div class="fila dreta mt"><button class="btn" id="as-nou">Començar de zero</button></div></div>
    <div class="fila dreta mt"><button class="btn fantasma" onclick="tancaModal()">Més tard</button></div>`, { tanca: false });
  $("#as-tria", m).onclick = async () => { const r = await api().tria_carpeta($("#as-ruta").value); if (r) $("#as-ruta").value = r; };
  $("#as-tria2", m).onclick = async () => { const r = await api().tria_carpeta($("#as-base").value); if (r) $("#as-base").value = r; };
  $("#as-nou", m).onclick = async () => {
    const base = $("#as-base").value.trim();
    if (!base) return toast("Tria una carpeta.", "avis");
    await api().desa_config({ carpetes: { base } });
    await api().crea_estructura();
    tancaModal();
    S.ini = await api().estat_inicial(); actualitzaXips();
    if (!S.ini.sockseek_hi_es) await feina("baixa_sockseek", { _titol: "Baixant sockseek" });
    S.ini = await api().estat_inicial(); actualitzaXips();
    mostra("config", "soulseek");
    toast("Carpetes creades. Ara posa l'usuari de Soulseek i les credencials d'Spotify.", "ok");
  };
  $("#as-importa", m).onclick = async () => {
    const r = await api().importa_antic($("#as-ruta").value);
    if (!r.ok) { $("#as-res").innerHTML = `<p style="color:var(--err)">${h(r.error)}</p>`; return; }
    S.ini = await api().estat_inicial(); actualitzaXips();
    $("#as-res").innerHTML = `<div class="info-caixa mt"><b>Importat:</b><ul>${r.resum.map((x) => `<li>${h(x)}</li>`).join("")}</ul>
      ${S.ini.falta.length ? `<p>Encara falta: ${S.ini.falta.map(nomFalta).join(", ")}.</p>` : ""}
      <div class="fila dreta"><button class="btn prim" id="as-fi">Següent: ordenar les carpetes</button></div></div>`;
    $("#as-fi").onclick = async () => {
      tancaModal(); S.tauler = null;
      if (!S.ini.sockseek_hi_es) await feina("baixa_sockseek", { _titol: "Baixant sockseek" });
      S.ini = await api().estat_inicial(); actualitzaXips();
      mostra("inici");
      proposaReorganitzar();
    };
  };
}

/* ------------------------------------------------------------------ xips i novetats */
function actualitzaXips() {
  $("#xip-config").hidden = !(S.ini.falta && S.ini.falta.length);
  const n = S.moure ? S.moure.files.filter((f) => !f.falta.length).length : S.tauler ? S.tauler.n_llestes : 0;
  $("#xip-moure").hidden = !n; $("#xip-moure").textContent = n;
}
async function bucleNovetats() {
  for (;;) {
    await dorm(1500);
    try {
      const n = await api().novetats();
      for (const m of n.missatges) if (m.tipus === "auto") { toast("Ha arribat l'hora de la baixada programada."); autoDesDeFinestra(); }
    } catch (e) { /* la finestra s'està tancant */ }
  }
}
async function autoDesDeFinestra() {
  const cfg = S.ini.config;
  if (!cfg.llistes.seleccionades.length) return;
  const e = await feina("compara", { ids: cfg.llistes.seleccionades, _titol: "Baixada programada: mirant què falta" });
  if (!e || e.estat !== "fet") return;
  const tracks = e.resultat.llistes.flatMap((l) => l.falten.filter((t) => !t.ignorada && !t.repetida));
  if (!tracks.length) return toast("Baixada programada: no falta res.", "ok");
  await feina("baixar", { tracks, opcions: { soundcloud: cfg.programada.inclou_soundcloud }, _titol: `Baixada programada: ${tracks.length} cançons` });
}

/* ------------------------------------------------------------------ inici */
async function arrenca() {
  S.ini = await api().estat_inicial();
  const v = S.ini.versio;
  $("#versio").innerHTML = v.commit ? `Versió ${h(v.commit)} · ${h(v.data)}` : "";
  lligaReproductor();
  actualitzaXips();
  mostra("inici");
  if (S.ini.falta.includes("carpeta_musica") && !S.ini.importat) assistent();
  if (S.ini.feina && S.ini.feina.estat === "corrent") toast("Hi ha una feina en marxa: " + h(S.ini.feina.titol));
  bucleNovetats();
}

if (window.pywebview && window.pywebview.api) arrenca();
else window.addEventListener("pywebviewready", arrenca);
