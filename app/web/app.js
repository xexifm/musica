/* ==========================================================================
   Musica - la finestra
   Parla amb Python a traves de window.pywebview.api (vegeu app/api.py).
   Tot el que triga es una "feina": es demana amb api.comenca() i se'n
   pregunta l'estat cada mig segon (vegeu feina()).
   ========================================================================== */
"use strict";

const S = {
  ini: null,            // estat_inicial()
  vista: "inici",
  feinaDock: null,      // feina exclusiva en curs (la del "reproductor")
  historial: [],        // feines acabades (per a Activitat)
  llistes: null, seleccio: new Set(), comparacio: null, mostraIgnorades: false, triades: new Set(),
  cerca: null, cercaTriades: {}, soulseek: null, etiquetarCom: null,
  remix: null, remixTriades: new Set(), remixFiltre: { text: "", genere: "", energia: "", amaga: true },
  qualitat: null, qualTriades: new Set(), millors: null,
  etiq: null, etiqDec: {}, dup: null, dupDec: {},
  tauler: null, reportActiu: null, safata: [], safataTriades: new Set(),
};

const api = () => window.pywebview.api;
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ico = (n) => `<svg><use href="#i-${n}"/></svg>`;
const num = (n) => (n ?? 0).toLocaleString("ca-ES");
const mmss = (s) => (s ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}` : "");
const dorm = (ms) => new Promise((r) => setTimeout(r, ms));
const vista = () => $("#vista");

/* ------------------------------------------------------------------ avisos */
function toast(text, tipus = "") {
  const d = document.createElement("div");
  d.className = "toast " + tipus;
  d.innerHTML = text;
  $("#toasts").appendChild(d);
  setTimeout(() => d.remove(), tipus === "err" ? 9000 : 4500);
}

function modal(html, { tanca = true } = {}) {
  $("#modal-caixa").innerHTML = html;
  $("#modal").hidden = false;
  if (tanca) $("#modal").onclick = (e) => { if (e.target.id === "modal") tancaModal(); };
  return $("#modal-caixa");
}
function tancaModal() { $("#modal").hidden = true; $("#modal-caixa").innerHTML = ""; }

function pregunta(titol, text, botons) {
  return new Promise((res) => {
    const m = modal(`<h2>${titol}</h2><div class="suau">${text}</div>
      <div class="fila dreta mt2">${botons.map((b, i) => `<button class="btn ${b.cls || ""}" data-i="${i}">${b.text}</button>`).join("")}</div>`, { tanca: false });
    $$("button[data-i]", m).forEach((b) => (b.onclick = () => { tancaModal(); res(botons[+b.dataset.i].valor); }));
  });
}

/* ------------------------------------------------------------------ feines */
async function feina(tipus, params = {}, { dock = null, silenci = false } = {}) {
  const r = await api().comenca(tipus, params);
  if (!r || r.error) { toast(h(r ? r.error : "No s'ha pogut començar"), "err"); return null; }
  const id = r.id;
  let desde = 0, log = [];
  const esDock = dock ?? !["llistes", "tauler", "candidates_remix", "cerca_spotify"].includes(tipus);
  if (esDock) mostraDock({ id, titol: params._titol || tipus, log });
  for (;;) {
    await dorm(450);
    const e = await api().feina(id, desde);
    if (!e) return null;
    log.push(...e.log);
    desde = e.log_n;
    if (esDock) actualitzaDock(e, log);
    if (S.vista === "activitat" && S.feinaDock && S.feinaDock.id === id) pintaConsola(log, e);
    if (e.estat !== "corrent") {
      e.logComplet = log;
      if (esDock) acabaDock(e);
      if (e.exclusiva || esDock) S.historial.unshift(e);
      S.historial = S.historial.slice(0, 10);
      if (e.estat === "error" && !silenci) toast("<b>Error</b><br>" + h(e.error), "err");
      if (e.estat === "aturada" && !silenci) toast("Aturat.", "avis");
      return e;
    }
  }
}

function mostraDock(f) {
  S.feinaDock = f;
  document.body.classList.add("treballant", "amb-dock");
  const d = $("#dock");
  d.hidden = false;
  d.classList.remove("fet");
  $("#dock-titol").textContent = f.titol;
  $("#dock-text").textContent = "Començant...";
  $("#dock-barra").style.width = "0";
  $("#dock-atura").hidden = false;
  $("#dock-atura").onclick = () => api().atura(f.id);
  $("#dock-veure").onclick = () => mostra("activitat");
}

function actualitzaDock(e) {
  $("#dock-titol").textContent = e.titol;
  $("#dock-text").textContent = e.text || (e.log.length ? e.log[e.log.length - 1].trim() : $("#dock-text").textContent);
  const b = $("#dock-barra").parentElement;
  if (e.total) { b.classList.remove("indet"); $("#dock-barra").style.width = Math.min(100, (100 * e.fet) / e.total) + "%"; $("#dock-num").textContent = `${num(e.fet)} de ${num(e.total)}`; }
  else { b.classList.add("indet"); $("#dock-num").textContent = ""; }
  $("#dock-temps").textContent = mmss(e.segons);
}

function acabaDock(e) {
  document.body.classList.remove("treballant");
  const d = $("#dock");
  d.classList.add("fet");
  $("#dock-barra").parentElement.classList.remove("indet");
  $("#dock-barra").style.width = "100%";
  $("#dock-text").textContent = { fet: "Fet", error: "Hi ha hagut un error", aturada: "Aturat" }[e.estat] + (e.report ? " · report desat" : "");
  $("#dock-atura").hidden = true;
  setTimeout(() => {
    if (S.feinaDock && S.feinaDock.id === e.id && !document.body.classList.contains("treballant")) {
      d.hidden = true; document.body.classList.remove("amb-dock");
    }
  }, 9000);
}

/* ------------------------------------------------------------------ Nicotine+ */
async function opcionsNicotine() {
  const cfg = S.ini.config.nicotine || {};
  const opc = { tanca_nicotine: false, reobre_nicotine: !!cfg.reobre_despres };
  if (!(await api().nicotine_obert())) return opc;
  if (cfg.tanca_abans === "sempre") return { ...opc, tanca_nicotine: true };
  if (cfg.tanca_abans === "mai") { toast("El Nicotine+ és obert amb el mateix usuari: un dels dos quedarà fora.", "avis"); return opc; }
  const v = await pregunta("El Nicotine+ és obert",
    `El Nicotine+ i aquest programa es connecten a Soulseek amb el <b>mateix usuari</b>, i Soulseek només en deixa un de connectat.
     <br><br>Vols que el tanqui ara${opc.reobre_nicotine ? " i el torni a obrir quan acabi" : ""}?`,
    [{ text: "Cancel·lar", valor: null, cls: "fantasma" }, { text: "Continuar sense tancar-lo", valor: "no" }, { text: "Tanca'l i continua", valor: "si", cls: "prim" }]);
  if (v === null) return null;
  return { ...opc, tanca_nicotine: v === "si" };
}

/* ------------------------------------------------------------------ peces comunes */
function cover(src, mida = 42) {
  return src ? `<img loading="lazy" src="${h(src)}" width="${mida}" height="${mida}" alt="">` : `<div class="sense">${ico("play")}</div>`;
}
function canco(t, extra = "") {
  return `<div class="canco">${cover(t.cover_petita || t.cover)}<div class="txt"><div class="t">${h(t.title)}</div><div class="a">${h((t.artists || []).join(", "))}${extra}</div></div></div>`;
}
function botonsFitxer(p, { spek = true, mp3tag = true } = {}) {
  const q = h(JSON.stringify(p));
  return `<button class="ico" title="Escoltar" data-obre='${q}'>${ico("play")}</button>` +
    (spek ? `<button class="ico" title="Obrir amb l'Spek" data-spek='${q}'>${ico("espectre")}</button>` : "") +
    (mp3tag ? `<button class="ico" title="Obrir amb Mp3tag" data-mp3tag='${q}'>${ico("tag")}</button>` : "") +
    `<button class="ico" title="Mostrar a la carpeta" data-mostra='${q}'>${ico("carpeta")}</button>`;
}
function selectorCarpeta(id, valor = "musica", extra = []) {
  const opts = [["musica", "MUSICA (la col·lecció)"], ["nou", "_NOU (el que has baixat)"], ["remixos", "REMIXOS"], ["millors", "_MILLORS"], ...extra];
  return `<select id="${id}">${opts.map(([v, t]) => `<option value="${v}" ${v === valor ? "selected" : ""}>${t}</option>`).join("")}<option value="__altra">Una altra carpeta...</option></select>`;
}
async function valorCarpeta(id) {
  const v = $("#" + id).value;
  if (v !== "__altra") return v;
  const p = await api().tria_carpeta("");
  return p || null;
}
function khzBarra(k, minim) {
  if (k == null) return `<span class="apagat">no mesurable</span>`;
  const pct = Math.max(4, Math.min(100, ((k - 11) / (21 - 11)) * 100));
  return `<div class="khz"><div class="pista"><i style="width:${pct}%"></i></div><b style="color:${k < minim ? "var(--err)" : "var(--ok)"}">${k.toFixed(1)}</b></div>`;
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-obre],[data-spek],[data-mp3tag],[data-mostra],[data-url],[data-copia]");
  if (!b) return;
  e.stopPropagation();
  if (b.dataset.obre) api().obre(JSON.parse(b.dataset.obre));
  else if (b.dataset.mostra) api().mostra(JSON.parse(b.dataset.mostra));
  else if (b.dataset.url) api().obre_url(b.dataset.url);
  else if (b.dataset.copia !== undefined) { await navigator.clipboard.writeText(b.dataset.copia || b.textContent); toast("Copiat.", "ok"); }
  else {
    const prog = b.dataset.spek ? "spek" : "mp3tag";
    const r = await api().obre_amb(prog, [JSON.parse(b.dataset.spek || b.dataset.mp3tag)]);
    if (!r.ok) toast(h(r.error), "err");
  }
}, true);

/* ------------------------------------------------------------------ navegacio */
const VISTES = {};
function mostra(nom, ...args) {
  S.vista = nom;
  $$("#nav a").forEach((a) => a.classList.toggle("actiu", a.dataset.v === nom));
  vista().scrollTop = 0;
  (VISTES[nom] || VISTES.inici)(...args);
}
$$("#nav a").forEach((a) => (a.onclick = () => mostra(a.dataset.v)));

/* ================================================================== INICI */
VISTES.inici = async () => {
  const hora = new Date().getHours();
  const salut = hora < 6 ? "Bona nit" : hora < 14 ? "Bon dia" : hora < 21 ? "Bona tarda" : "Bona nit";
  const falta = S.ini.falta;
  vista().innerHTML = `
    <div class="cap"><div><h1>${salut}</h1><p>Què fem avui amb la música?</p></div>
      <div class="accions"><button class="btn" id="b-refresca">${ico("refresca")}Actualitzar</button></div></div>
    ${falta.length ? `<div class="avis-caixa mb fila"><div><b>Encara falta configurar:</b> ${falta.map(nomFalta).join(", ")}.</div><span class="espai"></span><button class="btn prim" id="b-assistent">Acabar de configurar</button></div>` : ""}
    <div class="reixa c4 mb">
      ${accioRapida("llistes", "Què em falta?", "Compara les teves llistes d'Spotify amb la col·lecció i baixa el que falta.", "llistes")}
      ${accioRapida("cerca", "Cerca a mà", "Una cançó, un àlbum o un enllaç. També directament a Soulseek.", "cerca")}
      ${accioRapida("remixos", "Remixos", "Tria cançons i busca'n remixos a Soulseek i SoundCloud.", "remix")}
      ${accioRapida("qualitat", "Qualitat real", "Detecta els fakes (tall de freqüències) i busca versions millors.", "qualitat")}
    </div>
    <div id="tauler"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció...</div></div>`;
  $$("[data-anar]").forEach((b) => (b.onclick = () => mostra(b.dataset.anar)));
  $("#b-refresca").onclick = () => carregaTauler(true);
  if ($("#b-assistent")) $("#b-assistent").onclick = assistent;
  carregaTauler(false);
};
function nomFalta(f) { return { carpeta_musica: "la carpeta de música", sockseek: "el sockseek", soulseek: "l'usuari de Soulseek", spotify: "les credencials d'Spotify" }[f] || f; }
function accioRapida(v, t, d, i) {
  return `<div class="targeta kpi" style="cursor:pointer" data-anar="${v}"><div class="fila" style="gap:12px"><span class="ico" style="background:rgba(155,123,255,.15);color:#d9ccff;width:38px;height:38px">${ico(i)}</span><b style="font-size:15px">${t}</b></div><p class="suau petit" style="margin:10px 0 0">${d}</p></div>`;
}

async function carregaTauler(forca) {
  if (!S.ini.carpetes.musica) { $("#tauler").innerHTML = ""; return; }
  if (!S.tauler || forca) {
    const e = await feina("tauler", {}, { dock: false, silenci: true });
    if (!e || e.estat !== "fet") { $("#tauler").innerHTML = `<div class="targeta suau">No he pogut llegir la col·lecció${e && e.error ? ": " + h(e.error) : ""}.</div>`; return; }
    S.tauler = e.resultat;
  }
  if (S.vista !== "inici") return;
  const t = S.tauler, comp = await api().ultima_comparacio();
  const llistesOk = comp ? comp.llistes.filter((l) => l.falten === 0).length : null;
  const maxG = Math.max(1, ...t.col.generes.map((g) => g[1]));
  const en = t.col.energies.filter((x) => x[0] !== "(buida)");
  const maxE = Math.max(1, ...en.map((x) => x[1]));
  const maxD = Math.max(1, ...t.col.decades.map((x) => x[1]));
  $("#tauler").innerHTML = `
    <div class="reixa c5 mb">
      ${kpi(num(t.col.total), "cançons a MUSICA", `<button class="btn fantasma petit" data-carpeta="musica">${ico("carpeta")}Obrir</button>`)}
      ${kpi(num(t.nou.total), "a _NOU", `<button class="btn fantasma petit" data-carpeta="nou">${ico("carpeta")}Obrir</button>`)}
      ${kpi(num(t.n_pendents), "per etiquetar (energia/gènere)", `<button class="btn fantasma petit" id="b-mp3tag-nou">${ico("tag")}Obrir a Mp3tag</button>`)}
      ${kpi(t.col.dubtoses + t.nou.dubtoses, "amb qualitat dubtosa", `<span class="apagat petit">${num(t.col.sense_khz + t.nou.sense_khz)} sense mirar</span>`)}
      ${kpi(comp ? `${llistesOk}/${comp.llistes.length}` : "–", "llistes completes", comp ? `<span class="apagat petit">${new Date(comp.quan * 1000).toLocaleDateString("ca-ES")}</span>` : `<button class="btn fantasma petit" data-anar="llistes">Comprovar</button>`)}
    </div>
    <div class="reixa c3 mb">
      <div class="targeta"><h2>Energia</h2><div class="equalitzador">${["+0", "+1", "+2", "+3", "+4"].map((k) => { const v = (en.find((x) => x[0] === k) || [k, 0])[1]; return `<div class="col"><small>${num(v)}</small><div class="tub" style="height:${(v / maxE) * 100}%"></div><b>${k}</b></div>`; }).join("")}</div>
        <p class="apagat petit">L'energia és el camp Àlbum (+0 a +4). ${num((t.col.energies.find((x) => x[0] === "(buida)") || [0, 0])[1])} sense energia.</p></div>
      <div class="targeta"><h2>Gèneres</h2><div class="barres-h">${t.col.generes.slice(0, 9).map(([g, v]) => `<div class="b"><span title="${h(g)}">${h(g)}</span><div class="pista"><i style="width:${(v / maxG) * 100}%"></i></div><span>${num(v)}</span></div>`).join("")}</div></div>
      <div class="targeta"><h2>Dècades</h2><div class="barres-h">${t.col.decades.slice(0, 9).map(([g, v]) => `<div class="b"><span>${h(g)}</span><div class="pista"><i style="width:${(v / maxD) * 100}%"></i></div><span>${num(v)}</span></div>`).join("")}</div></div>
    </div>
    <div class="reixa c2">
      <div class="targeta"><div class="fila mb"><h2 style="margin:0">Per etiquetar a _NOU</h2><span class="espai"></span><span class="etiqueta">${num(t.n_pendents)}</span></div>
        ${t.pendents.length ? `<table class="taula"><tbody>${t.pendents.slice(0, 12).map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td><td>${p.falta.map((f) => `<span class="etiqueta avis">${f}</span>`).join(" ")}</td><td class="acc">${botonsFitxer(p.path)}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Res pendent. Tot el que hi ha a _NOU té energia i gènere.</p>`}</div>
      <div class="targeta"><div class="fila mb"><h2 style="margin:0">Llestes per moure a MUSICA</h2><span class="espai"></span>${t.n_llestes ? `<button class="btn prim" id="b-mou">${ico("check")}Moure-les (${num(t.n_llestes)})</button>` : ""}</div>
        ${t.llestes.length ? `<table class="taula"><tbody>${t.llestes.slice(0, 12).map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td><td><span class="etiqueta lila">${h(p.energia)}</span> <span class="etiqueta">${h(p.genere)}</span></td><td class="acc">${botonsFitxer(p.path, { mp3tag: false })}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Quan posis energia i gènere a les de _NOU, sortiran aquí per moure-les amb un clic.</p>`}</div>
    </div>
    <div class="targeta mt"><h2>Últimes baixades</h2>
      ${t.ultimes.length ? `<table class="taula"><tbody>${t.ultimes.map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td><td class="num apagat">${new Date(p.quan * 1000).toLocaleDateString("ca-ES")}</td><td class="num">${p.br ? p.br + " kbps" : ""}</td><td>${khzBarra(p.khz, t.khz_minim)}</td><td class="acc">${botonsFitxer(p.path)}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Encara no hi ha res a _NOU.</p>`}
    </div>`;
  $$("[data-anar]", $("#tauler")).forEach((b) => (b.onclick = () => mostra(b.dataset.anar)));
  $$("[data-carpeta]").forEach((b) => (b.onclick = () => api().obre_carpeta(b.dataset.carpeta)));
  $("#b-mp3tag-nou").onclick = async () => { const r = await api().obre_amb("mp3tag", [], "nou"); if (!r.ok) toast(h(r.error), "err"); };
  if ($("#b-mou")) $("#b-mou").onclick = async () => {
    const v = await pregunta("Moure a MUSICA", `Mouré ${num(t.n_llestes)} cançons de _NOU (ja amb energia i gènere) a <b>${h(S.ini.carpetes.musica)}</b>.`, [{ text: "Cancel·lar", valor: false, cls: "fantasma" }, { text: "Moure", valor: true, cls: "prim" }]);
    if (!v) return;
    const e = await feina("mou_a_col", { paths: t.llestes.map((x) => x.path), _titol: "Movent a MUSICA" });
    if (e && e.estat === "fet") { toast(`${e.resultat.moguts} cançons mogudes.`, "ok"); carregaTauler(true); }
  };
}
function kpi(v, e, peu = "") { return `<div class="targeta kpi"><div class="valor">${v}</div><div class="etiq">${e}</div><div class="peu-kpi">${peu}</div></div>`; }

/* ================================================================== LLISTES */
VISTES.llistes = async () => {
  vista().innerHTML = `
    <div class="cap"><div><h1>Llistes</h1><p>Marca les llistes d'Spotify que vols tenir a la col·lecció. Després et dic què et falta i tries què baixar.</p></div>
      <div class="accions"><button class="btn" id="b-afegeix">${ico("link")}Afegir per enllaç</button><button class="btn" id="b-recarrega">${ico("refresca")}Tornar a llegir</button></div></div>
    <div id="portades"></div><div id="comparacio"></div>`;
  $("#b-afegeix").onclick = afegeixLlista;
  $("#b-recarrega").onclick = () => carregaLlistes(true);
  carregaLlistes(false);
  if (S.comparacio) pintaComparacio();
};

async function carregaLlistes(forca) {
  const cfg = S.ini.config;
  if (!cfg.spotify.client_id || !cfg.spotify.client_secret_posat) {
    $("#portades").innerHTML = `<div class="targeta"><h2>Falten les credencials d'Spotify</h2><p class="suau">Les pots posar a Configuració (hi ha els passos explicats).</p><button class="btn prim" onclick="mostra('config','spotify')">Anar a Configuració</button></div>`;
    return;
  }
  if (!S.llistes || forca) {
    $("#portades").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les teves llistes d'Spotify...<br><span class="apagat petit">Si és el primer cop, s'obrirà el navegador perquè donis permís.</span></div>`;
    const e = await feina("llistes", {}, { dock: false });
    if (!e || e.estat !== "fet") { $("#portades").innerHTML = `<div class="targeta"><h2>No he pogut llegir les llistes</h2><p class="suau">${h(e && e.error)}</p><button class="btn" onclick="carregaLlistes(true)">Tornar-ho a provar</button></div>`; return; }
    S.llistes = e.resultat.llistes;
    S.seleccio = new Set(e.resultat.seleccionades);
  }
  pintaPortades();
}

function pintaPortades() {
  if (S.vista !== "llistes") return;
  const comp = S.comparacio ? Object.fromEntries(S.comparacio.llistes.map((l) => [l.id, l])) : {};
  $("#portades").innerHTML = `
    <div class="portades">${S.llistes.map((l) => {
      const c = comp[l.id];
      const img = l.liked ? `<div class="img cor">${ico("cor")}</div>` : l.imatge ? `<div class="img" style="background-image:url(&quot;${h(l.imatge)}&quot;)"></div>` : `<div class="img buida">${ico("llistes")}</div>`;
      return `<div class="portada ${S.seleccio.has(l.id) ? "on" : ""}" data-id="${h(l.id)}">${img}<span class="marc">${ico("check")}</span>
        <div class="nom" title="${h(l.nom)}">${h(l.nom)}</div>
        <div class="de">${l.liked ? "les teves preferides" : l.manual ? "afegida per enllaç" : (l.meva ? "teva" : "de " + h(l.propietari))}${l.total != null ? " · " + num(l.total) : ""}</div>
        ${c ? `<div class="completesa"><div class="pista"><i style="width:${c.total ? (100 * c.tens) / c.total : 0}%"></i></div><div class="apagat petit mt" style="margin-top:4px">${num(c.tens)} de ${num(c.total)} · ${c.falten.filter((t) => !t.ignorada).length ? `<b style="color:var(--mag)">en falten ${c.falten.filter((t) => !t.ignorada).length}</b>` : "<span style='color:var(--ok)'>completa</span>"}</div></div>` : ""}
      </div>`;
    }).join("")}</div>
    <div class="barra-accio ${S.comparacio ? "estatica" : ""}"><span class="suau"><b style="color:var(--text)">${S.seleccio.size}</b> llistes marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="b-compara" ${S.seleccio.size ? "" : "disabled"}>${ico("cerca")}Mirar què em falta</button></div>`;
  $$(".portada").forEach((p) => (p.onclick = async () => {
    const id = p.dataset.id;
    S.seleccio.has(id) ? S.seleccio.delete(id) : S.seleccio.add(id);
    p.classList.toggle("on");
    await api().desa_seleccio([...S.seleccio]);
    $(".barra-accio b").textContent = S.seleccio.size;
    $("#b-compara").disabled = !S.seleccio.size;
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
  const e = await feina("compara", { ids: [...S.seleccio], _titol: "Mirant què et falta" }, { dock: false });
  if (!e || e.estat !== "fet") { $("#comparacio").innerHTML = ""; return; }
  S.comparacio = e.resultat;
  S.triades = new Set();
  S.comparacio.llistes.forEach((l) => l.falten.forEach((t) => { if (!t.ignorada && !t.repetida) S.triades.add(t.clau); }));
  pintaPortades();
  pintaComparacio();
}

function pintaComparacio() {
  if (S.vista !== "llistes" || !S.comparacio) return;
  const c = S.comparacio;
  const totes = c.llistes.flatMap((l) => l.falten.filter((t) => !t.repetida));
  const visibles = (l) => l.falten.filter((t) => !t.repetida && (S.mostraIgnorades || !t.ignorada));
  $("#comparacio").innerHTML = `
    <div class="fila mt2 mb"><h2 style="margin:0">Et falten ${num(c.total_falten)} cançons</h2><span class="espai"></span>
      <label class="fila petit suau"><input type="checkbox" id="c-ign" ${S.mostraIgnorades ? "checked" : ""}>Mostra les ignorades</label>
      <button class="btn fantasma" id="c-totes">Marcar totes</button><button class="btn fantasma" id="c-cap">Cap</button></div>
    ${c.llistes.filter((l) => visibles(l).length || l.avis).map((l) => `
      <details class="grup" open><summary><b>${h(l.nom)}</b><span class="suau petit">${num(l.tens)} de ${num(l.total)}</span><div class="pista"><i style="width:${l.total ? (100 * l.tens) / l.total : 0}%"></i></div>${l.avis ? `<span class="etiqueta avis" title="${h(l.avis)}">${h(l.avis.slice(0, 60))}</span>` : ""}<span class="espai"></span><span class="etiqueta">${visibles(l).length}</span></summary>
      <div class="dins"><table class="taula"><tbody>${visibles(l).map((t) => `
        <tr class="${t.ignorada ? "ignorada" : ""}"><td style="width:34px"><input type="checkbox" data-clau="${h(t.clau)}" ${S.triades.has(t.clau) ? "checked" : ""}></td>
        <td>${canco(t)}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td>
        <td class="acc"><button class="btn fantasma petit" data-ign="${h(t.clau)}" title="${t.ignorada ? "Tornar-la a proposar" : "No me la tornis a proposar"}">${ico("amaga")}${t.ignorada ? "Recuperar" : "Ignorar"}</button></td></tr>`).join("")}</tbody></table></div></details>`).join("")}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="n-triades">${S.triades.size}</b> cançons triades</span>
      <label class="fila petit suau" title="Si Soulseek no la troba, prova les descàrregues gratuïtes de SoundCloud"><input type="checkbox" id="c-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label>
      <span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les triades</button></div>`;
  const perClau = Object.fromEntries(totes.map((t) => [t.clau, t]));
  $$("input[data-clau]").forEach((x) => (x.onchange = () => { x.checked ? S.triades.add(x.dataset.clau) : S.triades.delete(x.dataset.clau); $("#n-triades").textContent = S.triades.size; }));
  $("#c-ign").onchange = (e) => { S.mostraIgnorades = e.target.checked; pintaComparacio(); };
  $("#c-totes").onclick = () => { totes.filter((t) => !t.ignorada).forEach((t) => S.triades.add(t.clau)); pintaComparacio(); };
  $("#c-cap").onclick = () => { S.triades.clear(); pintaComparacio(); };
  $$("[data-ign]").forEach((b) => (b.onclick = async () => {
    const t = perClau[b.dataset.ign];
    const si = !t.ignorada;
    await api().ignora([t], si);
    c.llistes.forEach((l) => l.falten.forEach((x) => { if (x.clau === t.clau) x.ignorada = si; }));
    if (si) S.triades.delete(t.clau);
    pintaComparacio();
  }));
  $("#c-baixa").onclick = async () => {
    const tracks = [...S.triades].map((k) => perClau[k]).filter(Boolean);
    if (!tracks.length) return toast("No has triat cap cançó.", "avis");
    const opc = await opcionsNicotine(); if (!opc) return;
    opc.soundcloud = $("#c-sc").checked;
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: opc, _titol: `Baixant ${tracks.length} cançons` });
    if (e && e.estat === "fet") { S.comparacio = null; S.tauler = null; avisFet(`${e.resultat.fets.length} cançons noves a _NOU.`); }
  };
}

function avisFet(t) { toast("<b>Fet!</b> " + t, "ok"); }

/* ================================================================== CERCA */
VISTES.cerca = () => {
  vista().innerHTML = `
    <div class="cap"><div><h1>Cerca a mà</h1><p>Busca cançons concretes. A Spotify per triar la cançó exacta (i etiquetar-la bé), o directament a Soulseek per triar el fitxer.</p></div></div>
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
  const e = await feina("cerca_spotify", { text: S.cercaText }, { dock: false });
  if (!e || e.estat !== "fet") { $("#c-res").innerHTML = ""; return; }
  S.cerca = e.resultat.linies;
  S.cercaTriades = {};
  S.cerca.forEach((l, i) => { if (l.candidats.length && !l.candidats[0].tens) S.cercaTriades[i] = 0; });
  pintaCerca();
}

function pintaCerca() {
  $("#c-res").innerHTML = `<h2>Resultats d'Spotify</h2>${S.cerca.map((l, i) => `
    <div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-linia="${i}" ${S.cercaTriades[i] != null ? "checked" : ""}><b>${h(l.linia)}</b></label></div>
      ${l.candidats.length ? `<table class="taula"><tbody>${l.candidats.map((t, j) => `<tr><td style="width:30px"><input type="radio" name="r${i}" data-i="${i}" data-j="${j}" ${(S.cercaTriades[i] ?? 0) === j ? "checked" : ""}></td>
        <td>${canco(t, t.album ? " · " + h(t.album) : "")}</td><td class="num apagat">${h(t.year || "")}</td><td class="num apagat">${mmss(t.dur)}</td>
        <td>${t.tens ? `<span class="etiqueta ok">ja la tens</span>` : ""}</td>
        <td class="acc"><button class="btn fantasma petit" data-ss="${i}:${j}">${ico("cerca")}Soulseek</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap resultat.</p>`}</div>`).join("")}
    <div class="barra-accio estatica"><span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les marcades</button></div>`;
  $$("input[data-linia]").forEach((x) => (x.onchange = () => { const i = +x.dataset.linia; if (x.checked) S.cercaTriades[i] = S.cercaTriades[i] ?? 0; else delete S.cercaTriades[i]; }));
  $$("input[type=radio][data-i]").forEach((x) => (x.onchange = () => { S.cercaTriades[+x.dataset.i] = +x.dataset.j; $(`input[data-linia="${x.dataset.i}"]`).checked = true; }));
  $$("[data-ss]").forEach((b) => (b.onclick = () => {
    const [i, j] = b.dataset.ss.split(":").map(Number);
    const t = S.cerca[i].candidats[j];
    S.etiquetarCom = t;
    $("#s-q").value = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`;
    pintaEtiquetarCom();
    cercaSoulseek();
    window.scrollTo(0, 0); vista().scrollTop = 0;
  }));
  $("#c-baixa").onclick = async () => {
    const tracks = Object.entries(S.cercaTriades).map(([i, j]) => S.cerca[i].candidats[j]).filter(Boolean);
    if (!tracks.length) return toast("No has marcat cap cançó.", "avis");
    const opc = await opcionsNicotine(); if (!opc) return;
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: opc, _titol: `Baixant ${tracks.length} cançons` });
    if (e && e.estat === "fet") avisFet(`${e.resultat.fets.length} cançons noves a _NOU.`);
  };
}

async function cercaSoulseek() {
  const q = $("#s-q").value.trim();
  if (!q) return;
  S.soulseekQ = q;
  const opc = await opcionsNicotine(); if (!opc) return;
  $("#s-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant «${h(q)}» a Soulseek...</div>`;
  const e = await feina("cerca_soulseek", { query: q, tots_formats: $("#s-tots").checked, _titol: "Buscant a Soulseek" });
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
      <td class="acc"><button class="btn petit" data-baixa="${i}">${ico("baixa")}Baixar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Ningú connectat la comparteix ara mateix${$("#s-tots") && !$("#s-tots").checked ? " en mp3 " + S.ini.config.qualitat.kbps_minim : ""}. Prova-ho més tard o amb menys paraules.</p>`}</div>`;
  $$("[data-baixa]").forEach((b) => (b.onclick = async () => {
    const x = r.resultats[+b.dataset.baixa];
    const opc = await opcionsNicotine(); if (!opc) return;
    const e = await feina("baixa_resultat", { link: x.link, track: S.etiquetarCom, opcions: opc, _titol: "Baixant " + x.nom });
    if (e && e.estat === "fet") avisFet(`A _NOU: ${h(e.resultat.path.split(/[\\/]/).pop())}`);
  }));
}

/* ================================================================== ACTIVITAT */
VISTES.activitat = () => {
  const f = S.feinaDock;
  const darrera = S.historial.find((x) => f && x.id === f.id) || null;
  vista().innerHTML = `
    <div class="cap"><div><h1>Activitat</h1><p>El que està fent el programa ara mateix i el resultat de l'última feina.</p></div>
      <div class="accions">${f && !darrera ? `<button class="btn perill" onclick="api().atura('${f.id}')">Aturar</button>` : ""}<button class="btn" onclick="mostra('reports')">${ico("reports")}Reports</button></div></div>
    ${f ? `<div class="targeta"><div class="fila mb"><div class="vinil petit ${darrera ? "" : "gira"}"><span></span></div><div><b id="a-titol">${h(f.titol)}</b><div class="suau petit" id="a-estat"></div></div></div>
      <div class="consola" id="consola"></div></div><div id="a-resultat" class="mt"></div>` :
      `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Ara mateix no hi ha res en marxa.</div>`}`;
  if (f) pintaConsola(darrera ? darrera.logComplet : f.log, darrera);
  if (darrera) pintaResultat(darrera);
};

function pintaConsola(log, e) {
  const c = $("#consola");
  if (!c) return;
  const avall = c.scrollHeight - c.scrollTop - c.clientHeight < 40;
  c.innerHTML = log.slice(-1500).map((l) => {
    const cls = /^\s*(OK|==>|Fet)/.test(l) ? "ok" : /^\s*(!!|xx|\[!\])/.test(l) ? "err" : /^==/.test(l) ? "titol" : /^\s*\|/.test(l) ? "ss" : "";
    return cls ? `<span class="${cls}">${h(l)}</span>` : h(l);
  }).join("\n");
  if (avall) c.scrollTop = c.scrollHeight;
  if (e && $("#a-estat")) $("#a-estat").textContent = e.estat === "corrent" ? `${e.total ? `${num(e.fet)} de ${num(e.total)} · ` : ""}${mmss(e.segons)}` : ({ fet: "Acabat", error: "Error: " + e.error, aturada: "Aturat" }[e.estat]) + " · " + mmss(e.segons);
}

function pintaResultat(e) {
  const r = e.resultat, d = $("#a-resultat");
  if (!r || !d) return;
  if (e.tipus === "baixar" || e.tipus === "remixos") {
    const fets = r.fets || [];
    const fallats = r.fallats || r.sense || [];
    d.innerHTML = `<div class="reixa c2">
      <div class="targeta"><h2>Baixades (${fets.length})</h2>${fets.length ? `<table class="taula"><tbody>${fets.map((t) => `<tr><td>${t.title ? canco(t) : h(t.nom)}</td><td class="acc">${t.path ? botonsFitxer(t.path) : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap.</p>`}</div>
      <div class="targeta"><h2>No trobades (${fallats.length})</h2>${fallats.length ? `<table class="taula"><tbody>${fallats.map((t, i) => `<tr><td>${t.title ? canco(t) : h(t.artista + " - " + t.titol)}</td><td class="acc">${t.title ? `<button class="btn fantasma petit" data-ama="${i}">${ico("cerca")}Buscar a mà</button>` : ""}</td></tr>`).join("")}</tbody></table>
        <p class="apagat petit">Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>` : `<p class="suau">Totes trobades!</p>`}</div></div>
      ${(r.gates || []).length ? `<div class="targeta mt"><h2>Descàrrega gratuïta a SoundCloud (a mà)</h2><p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p><table class="taula"><tbody>${r.gates.map((g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`).join("")}</tbody></table></div>` : ""}
      ${(r.rebutjats || []).length ? `<details class="targeta mt desplegable"><summary>Rebutjades (${r.rebutjats.length}) — són a _rebutjats</summary><table class="taula mt"><tbody>${r.rebutjats.map((x) => `<tr><td>${h(x.nom)}<div class="suau petit">${h(x.motiu)}</div></td><td class="acc">${x.path ? botonsFitxer(x.path, { mp3tag: false }) : ""}</td></tr>`).join("")}</tbody></table></details>` : ""}`;
    $$("[data-ama]", d).forEach((b) => (b.onclick = () => {
      const t = fallats[+b.dataset.ama];
      S.etiquetarCom = t; S.soulseekQ = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`; S.soulseek = null;
      mostra("cerca");
    }));
  } else if (e.tipus === "millors") {
    d.innerHTML = resultatMillors(r);
    lligaMillors(r);
  } else if (e.tipus === "diagnostic") {
    d.innerHTML = taulaDiagnostic(r);
  } else if (e.tipus === "duplicats_aplica") {
    d.innerHTML = `<div class="targeta"><h2>${r.moguts} còpies mogudes</h2><button class="btn" data-obre='${h(JSON.stringify(r.carpeta))}'>${ico("carpeta")}Obrir _rebutjats</button></div>`;
  } else if (e.tipus === "etiquetar_aplica") {
    d.innerHTML = `<div class="targeta"><h2>${r.fets.length} fitxers etiquetats</h2><p class="suau">Si alguna cosa no t'agrada, a Etiquetes hi ha «Desfer l'últim etiquetatge».</p></div>`;
  }
}

/* ================================================================== REMIXOS */
VISTES.remixos = async () => {
  vista().innerHTML = `
    <div class="cap"><div><h1>Remixos</h1><p>Tria cançons de la col·lecció i en buscaré un remix a Soulseek (i, si no n'hi ha, una descàrrega oberta a SoundCloud). Van a <b>REMIXOS</b> amb «${h(S.ini.config.etiquetes.prefix_remix)}» davant de l'artista.</p></div>
      <div class="accions"><button class="btn" onclick="api().obre_carpeta('remixos')">${ico("carpeta")}Obrir REMIXOS</button></div></div>
    <div id="r-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció...</div></div>`;
  if (!S.remix) {
    const e = await feina("candidates_remix", {}, { dock: false });
    if (!e || e.estat !== "fet") { $("#r-cont").innerHTML = ""; return; }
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
  $("#r-cont").innerHTML = `
    <div class="targeta mb fila">
      <input type="text" id="r-text" placeholder="Filtra per artista o títol" value="${h(F.text)}" style="flex:1;min-width:220px">
      <select id="r-gen"><option value="">Tots els gèneres</option>${generes.map((g) => `<option ${g === F.genere ? "selected" : ""}>${h(g)}</option>`).join("")}</select>
      <select id="r-en"><option value="">Tota l'energia</option>${["+0", "+1", "+2", "+3", "+4"].map((g) => `<option ${g === F.energia ? "selected" : ""}>${g}</option>`).join("")}</select>
      <label class="fila petit suau"><input type="checkbox" id="r-amaga" ${F.amaga ? "checked" : ""}>Amaga les que ja tenen remix</label>
      <button class="btn fantasma" id="r-totes">Marcar les ${num(Math.min(filtrades.length, 500))} visibles</button><button class="btn fantasma" id="r-cap">Cap</button></div>
    <div class="targeta"><table class="taula"><thead><tr><th></th><th>Cançó</th><th>Gènere</th><th>Energia</th><th class="num">Any</th><th></th></tr></thead><tbody>
      ${filtrades.slice(0, 500).map((c) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(c.path)}" ${S.remixTriades.has(c.path) ? "checked" : ""}></td>
        <td><div class="canco"><div class="txt"><div class="t">${h(c.titol)}</div><div class="a">${h(c.artista)}</div></div></div></td><td class="suau">${h(c.genere)}</td><td>${c.energia ? `<span class="etiqueta lila">${c.energia}</span>` : ""}</td><td class="num apagat">${h(c.any)}</td>
        <td class="acc">${c.te_remix ? `<span class="etiqueta ok">ja en té</span>` : ""}${botonsFitxer(c.path, { mp3tag: false, spek: false })}</td></tr>`).join("")}</tbody></table>
      ${filtrades.length > 500 ? `<p class="apagat petit">Mostrant 500 de ${num(filtrades.length)}. Filtra per veure'n d'altres.</p>` : ""}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="r-n">${S.remixTriades.size}</b> triades</span>
      <label class="fila petit suau"><input type="checkbox" id="r-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label><span class="espai"></span>
      <button class="btn prim gran" id="r-busca">${ico("remix")}Buscar remixos</button></div>`;
  const repinta = () => pintaRemixos();
  $("#r-text").oninput = (e) => { F.text = e.target.value; clearTimeout(S._rt); S._rt = setTimeout(() => { repinta(); $("#r-text").focus(); $("#r-text").setSelectionRange(F.text.length, F.text.length); }, 250); };
  $("#r-gen").onchange = (e) => { F.genere = e.target.value; repinta(); };
  $("#r-en").onchange = (e) => { F.energia = e.target.value; repinta(); };
  $("#r-amaga").onchange = (e) => { F.amaga = e.target.checked; repinta(); };
  $("#r-totes").onclick = () => { filtrades.slice(0, 500).forEach((c) => S.remixTriades.add(c.path)); repinta(); };
  $("#r-cap").onclick = () => { S.remixTriades.clear(); repinta(); };
  $$("input[data-p]").forEach((x) => (x.onchange = () => { x.checked ? S.remixTriades.add(x.dataset.p) : S.remixTriades.delete(x.dataset.p); $("#r-n").textContent = S.remixTriades.size; }));
  $("#r-busca").onclick = async () => {
    const cancons = S.remix.filter((c) => S.remixTriades.has(c.path));
    if (!cancons.length) return toast("Tria alguna cançó.", "avis");
    const opc = await opcionsNicotine(); if (!opc) return;
    opc.soundcloud = $("#r-sc").checked;
    mostra("activitat");
    const e = await feina("remixos", { cancons, opcions: opc, _titol: `Remixos de ${cancons.length} cançons` });
    if (e && e.estat === "fet") { S.remix = null; S.remixTriades.clear(); avisFet(`${e.resultat.fets.length} remixos nous.`); }
  };
}

/* ================================================================== QUALITAT */
VISTES.qualitat = () => {
  vista().innerHTML = `
    <div class="cap"><div><h1>Qualitat real</h1><p>Un mp3 pot dir «320 kbps» i venir d'un 128 recodificat: llavors l'espectre queda tallat a 15-17 kHz. Ho miro cançó a cançó (descodificant un minut del centre) i et dic quines són sospitoses. Les ja mirades no es tornen a mirar.</p></div>
      <div class="accions"><button class="btn" onclick="api().obre_carpeta('millors')">${ico("carpeta")}Obrir _MILLORS</button></div></div>
    <div class="targeta fila mb">${selectorCarpeta("q-carpeta", S.qualCarpeta || "nou")}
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
  const q = S.qualitat;
  $("#q-res").innerHTML = `
    <div class="fila mb"><h2 style="margin:0">${q.cancons.filter((x) => x.dubtosa).length} sospitoses de ${num(q.mirades)}</h2><span class="espai"></span>
      <button class="btn fantasma" id="q-spek">${ico("espectre")}Obrir les marcades a l'Spek</button></div>
    <div class="targeta"><table class="taula"><thead><tr><th></th><th>Cançó</th><th class="num">kbps</th><th>Tall de freqüències (kHz)</th><th></th></tr></thead><tbody>
    ${q.cancons.slice(0, 800).map((x) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(x.path)}" ${S.qualTriades.has(x.path) ? "checked" : ""}></td>
      <td><div class="canco"><div class="txt"><div class="t">${h(x.titol || x.nom)}</div><div class="a">${h(x.artista)}</div></div></div></td><td class="num">${x.br || ""}</td><td>${khzBarra(x.khz, q.minim)}</td><td class="acc">${botonsFitxer(x.path)}</td></tr>`).join("")}
    </tbody></table>${q.cancons.length ? "" : `<p class="suau">Cap sospitosa. Tot sona com ha de sonar.</p>`}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="q-n">${S.qualTriades.size}</b> marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="q-millors">${ico("baixa")}Buscar versions millors</button></div>
    <div id="q-millors-res" class="mt">${S.millors ? resultatMillors(S.millors) : ""}</div>`;
  $$("input[data-p]", $("#q-res")).forEach((x) => (x.onchange = () => { x.checked ? S.qualTriades.add(x.dataset.p) : S.qualTriades.delete(x.dataset.p); $("#q-n").textContent = S.qualTriades.size; }));
  $("#q-spek").onclick = async () => { const r = await api().obre_amb("spek", [...S.qualTriades].slice(0, 4)); if (!r.ok) toast(h(r.error), "err"); else if (S.qualTriades.size > 4) toast("Només n'obro 4 de cop.", "avis"); };
  $("#q-millors").onclick = () => buscaMillors([...S.qualTriades]);
  if (S.millors) lligaMillors(S.millors);
}

async function buscaMillors(paths) {
  if (!paths.length) return toast("Marca alguna cançó.", "avis");
  const opc = await opcionsNicotine(); if (!opc) return;
  mostra("activitat");
  const e = await feina("millors", { paths, opcions: opc, _titol: `Millors versions de ${paths.length}` });
  if (e && e.estat === "fet") { S.millors = e.resultat; avisFet(`${e.resultat.fets.length} versions millors a _MILLORS.`); pintaResultat(e); }
}

function resultatMillors(r) {
  return `<div class="targeta"><div class="fila mb"><h2 style="margin:0">Versions millors trobades (${r.fets.length})</h2><span class="espai"></span>${r.fets.length ? `<button class="btn prim" id="m-subst">Substituir les marcades</button>` : ""}</div>
    ${r.fets.length ? `<p class="suau petit">Són a _MILLORS amb el mateix nom i etiquetes. «Substituir» posa la nova al lloc de la teva i la teva va a _rebutjats.</p><table class="taula"><tbody>${r.fets.map((x, i) => `<tr><td style="width:34px"><input type="checkbox" data-m="${i}" checked></td><td>${h(x.nom)}</td><td class="num"><span style="color:var(--err)">${x.abans.toFixed(1)}</span> → <b style="color:var(--ok)">${x.ara.toFixed(1)} kHz</b></td><td class="acc">${botonsFitxer(x.nou)}</td></tr>`).join("")}</tbody></table>` : ""}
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
  vista().innerHTML = `
    <div class="cap"><div><h1>Etiquetes</h1><p>Et proposo canvis i tu tries quins s'apliquen. <b>Àlbum (energia), gènere, BPM i tonalitat no es toquen mai.</b> El títol i l'artista només es proposen a _NOU.</p></div>
      <div class="accions">${bk ? `<button class="btn" id="e-desfes" title="Còpia del ${h(bk.quan)}">Desfer l'últim (${bk.n} fitxers)</button>` : ""}</div></div>
    <div class="targeta fila mb">${selectorCarpeta("e-carpeta", S.etiqCarpeta || "nou")}
      <div class="pastilles" id="e-camps">${[["titol", "Títol i artista"], ["any", "Any"], ["caratula", "Caràtula"], ["brossa", "Treure brossa"]].map(([v, t]) => `<span class="pastilla ${(S.etiqCamps || ["any", "caratula", "brossa"]).includes(v) ? "on" : ""}" data-v="${v}">${t}</span>`).join("")}</div>
      <span class="espai"></span><button class="btn prim" id="e-proposa">${ico("etiqueta")}Proposar canvis</button></div>
    <div id="e-res"></div>`;
  $$("#e-camps .pastilla").forEach((p) => (p.onclick = () => p.classList.toggle("on")));
  if ($("#e-desfes")) $("#e-desfes").onclick = async () => {
    if (!(await pregunta("Desfer l'últim etiquetatge", `Tornaré a posar els camps de text tal com eren el ${h(bk.quan)} (${bk.n} fitxers). Les caràtules no es poden desfer.`, [{ text: "Cancel·lar", valor: false, cls: "fantasma" }, { text: "Desfer", valor: true, cls: "prim" }]))) return;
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
    <div class="fila mb"><h2 style="margin:0">${P.length} fitxers amb canvis proposats</h2><span class="espai"></span><button class="btn fantasma" id="e-tot">Marcar-ho tot</button><button class="btn fantasma" id="e-res0">Desmarcar-ho tot</button></div>
    ${P.length ? P.map((p, i) => `<div class="targeta proposta"><div class="fila"><b>${h(p.nom)}</b><span class="espai"></span>${botonsFitxer(p.path)}</div>
      ${p.canvis.titol ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="titol" ${S.etiqDec[p.path].titol ? "checked" : ""}><span class="suau">Títol/artista</span><div class="de-a"><span class="vell">${h(p.canvis.titol.actual)}</span>→<span class="nou">${h(p.canvis.titol.proposat)}</span><span class="apagat petit">${h(p.canvis.titol.font)}</span></div></div>` : ""}
      ${p.canvis.any ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="any" ${S.etiqDec[p.path].any ? "checked" : ""}><span class="suau">Any</span><div class="de-a"><span class="vell">${h(p.canvis.any.actual || "(buit)")}</span>→<span class="nou">${h(p.canvis.any.proposat)}</span><span class="apagat petit">${h(p.canvis.any.font)}</span></div></div>` : ""}
      ${p.canvis.caratula ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="caratula" ${S.etiqDec[p.path].caratula ? "checked" : ""}><span class="suau">Caràtula</span><div class="caratules">${img(p.canvis.caratula.actual, "la teva")}<span class="suau">→</span>${img(p.canvis.caratula.proposat, "proposada")}</div></div>` : ""}
      ${p.canvis.brossa ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="brossa" ${S.etiqDec[p.path].brossa ? "checked" : ""}><span class="suau">Brossa</span><div class="de-a"><span class="mono apagat">${h(p.canvis.brossa.camps.join(", "))}</span></div></div>` : ""}
    </div>`).join("") : `<div class="targeta suau">Res a proposar: tot està com toca.</div>`}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="e-n">${nCanvis()}</b> canvis marcats</span><span class="espai"></span><button class="btn prim gran" id="e-aplica">${ico("check")}Aplicar els marcats</button></div>`;
  $$("input[data-k]", $("#e-res")).forEach((x) => (x.onchange = () => { S.etiqDec[P[+x.dataset.i].path][x.dataset.k] = x.checked; $("#e-n").textContent = nCanvis(); }));
  $("#e-tot").onclick = () => { P.forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = true))); pintaEtiquetes(); };
  $("#e-res0").onclick = () => { P.forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = false))); pintaEtiquetes(); };
  $("#e-aplica").onclick = async () => {
    const decisions = P.map((p) => ({ path: p.path, ...S.etiqDec[p.path] })).filter((d) => d.titol || d.any || d.caratula || d.brossa);
    if (!decisions.length) return toast("No hi ha cap canvi marcat.", "avis");
    const e = await feina("etiquetar_aplica", { feina_id: S.etiq.feina_id, decisions, _titol: "Aplicant etiquetes" });
    if (e && e.estat === "fet") { toast(`${e.resultat.fets.length} fitxers etiquetats.`, "ok"); S.etiq = null; S.ini = await api().estat_inicial(); mostra("etiquetes"); }
  };
}

/* ================================================================== DUPLICATS */
VISTES.duplicats = () => {
  vista().innerHTML = `
    <div class="cap"><div><h1>Duplicats</h1><p>Agrupo les còpies de la mateixa cançó (un remix <i>no</i> és un duplicat de l'original) i et proposo quedar-te la de més qualitat: tall d'espectre, després bitrate, després mida. Les altres van a <b>_rebutjats</b>, no s'esborra res.</p></div></div>
    <div class="targeta fila mb">${selectorCarpeta("d-carpeta", S.dupCarpeta || "musica")}<span class="espai"></span><button class="btn prim" id="d-busca">${ico("duplicats")}Buscar duplicats</button></div>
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
  $("#d-res").innerHTML = `<h2>${G.length} grups amb duplicats</h2>
    ${G.map((g, i) => `<div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-g="${i}" ${S.dupDec[i].on ? "checked" : ""}><b>Netejar aquest grup</b></label></div>
      <table class="taula"><tbody>${g.fitxers.map((f) => `<tr><td style="width:30px"><input type="radio" name="g${i}" data-gi="${i}" value="${h(f.path)}" ${S.dupDec[i].conserva === f.path ? "checked" : ""}></td>
        <td>${h(f.nom)}<div class="apagat petit">${h(f.carpeta)}</div></td><td class="num">${f.br} kbps</td><td class="num">${f.mb} MB</td><td>${khzBarra(f.khz, S.ini.config.qualitat.khz_minim)}</td>
        <td>${S.dupDec[i].conserva === f.path ? `<span class="etiqueta ok">es queda</span>` : `<span class="etiqueta err">a _rebutjats</span>`}</td><td class="acc">${botonsFitxer(f.path)}</td></tr>`).join("")}</tbody></table></div>`).join("")}
    ${G.length ? `<div class="barra-accio"><span class="espai"></span><button class="btn prim gran" id="d-aplica">Netejar els grups marcats</button></div>` : `<div class="targeta suau">Cap duplicat. Ben endreçat!</div>`}`;
  $$("input[data-g]").forEach((x) => (x.onchange = () => (S.dupDec[+x.dataset.g].on = x.checked)));
  $$("input[data-gi]").forEach((x) => (x.onchange = () => { S.dupDec[+x.dataset.gi].conserva = x.value; pintaDuplicats(); }));
  if ($("#d-aplica")) $("#d-aplica").onclick = async () => {
    const decisions = G.map((g, i) => ({ conserva: S.dupDec[i].conserva, treu: g.fitxers.map((f) => f.path).filter((p) => p !== S.dupDec[i].conserva), on: S.dupDec[i].on })).filter((d) => d.on);
    if (!decisions.length) return;
    const e = await feina("duplicats_aplica", { quina: S.dupQuina, decisions, _titol: "Netejant duplicats" });
    if (e && e.estat === "fet") { toast(`${e.resultat.moguts} còpies a _rebutjats.`, "ok"); S.dup = null; mostra("duplicats"); }
  };
}

/* ================================================================== SAFATA */
VISTES.safata = async () => {
  S.safata = await api().safata();
  const eines = S.ini.eines_mp3tag;
  vista().innerHTML = `
    <div class="cap"><div><h1>Safata Mp3tag</h1><p>Les cançons que m'envies des de Mp3tag (amb les «Eines») arriben aquí. Les pots comprovar, buscar-ne una versió millor o un remix.</p></div>
      <div class="accions"><button class="btn" id="sf-buida">Buidar la safata</button></div></div>
    ${S.safata.length ? `<div class="targeta"><table class="taula"><tbody>${S.safata.map((x) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(x.path)}" ${S.safataTriades.has(x.path) ? "checked" : ""}></td><td>${h(x.nom)}<div class="apagat petit">${h(x.path)}</div></td><td>${x.eina ? `<span class="etiqueta lila">${h(x.eina)}</span>` : ""}</td><td class="acc">${botonsFitxer(x.path)}</td></tr>`).join("")}</tbody></table></div>
      <div class="barra-accio"><button class="btn fantasma" id="sf-totes">Marcar-les totes</button><span class="espai"></span>
        <button class="btn" id="sf-q">${ico("qualitat")}Comprovar qualitat</button><button class="btn" id="sf-m">${ico("baixa")}Buscar millor versió</button><button class="btn" id="sf-r">${ico("remix")}Buscar remix</button><button class="btn" id="sf-t">Treure</button></div>
      <div id="sf-res" class="mt"></div>` :
      `<div class="targeta buit-gran"><div class="vinil"><span></span></div>La safata és buida.</div>`}
    <details class="targeta mt desplegable" ${S.safata.length ? "" : "open"}><summary>Com connectar Mp3tag amb aquest programa</summary>
      <ol class="passos mt"><li><div>A Mp3tag: <b>Eines › Opcions › Eines</b> (Tools), botó <b>Nou</b>.</div></li>
      <li><div>Crea aquestes eines (clica un camp per copiar-lo). Marca <b>«Per a tots els fitxers seleccionats»</b>.</div></li></ol>
      <table class="taula mt"><thead><tr><th>Nom</th><th>Ruta</th><th>Paràmetre</th></tr></thead><tbody>${eines.map((e) => `<tr><td><span class="copia" data-copia="${h(e.nom)}">${h(e.nom)}</span></td><td class="mono"><span class="copia" data-copia="${h(e.ruta)}">${h(e.ruta)}</span></td><td class="mono"><span class="copia" data-copia="${h(e.parametre)}">${h(e.parametre)}</span></td></tr>`).join("")}</tbody></table>
      <p class="apagat petit mt">Després, clic dret a les cançons de Mp3tag › Eines › «Musica: ...». Si el programa és tancat, s'obre sol.</p></details>`;
  const triades = () => [...S.safataTriades].filter((p) => S.safata.some((x) => x.path === p));
  $$("input[data-p]").forEach((x) => (x.onchange = () => (x.checked ? S.safataTriades.add(x.dataset.p) : S.safataTriades.delete(x.dataset.p))));
  $("#sf-buida").onclick = async () => { await api().treu_de_safata(null); S.safataTriades.clear(); actualitzaXips(); mostra("safata"); };
  if (!S.safata.length) return;
  $("#sf-totes").onclick = () => { S.safata.forEach((x) => S.safataTriades.add(x.path)); mostra("safata"); };
  $("#sf-t").onclick = async () => { await api().treu_de_safata(triades()); S.safataTriades.clear(); actualitzaXips(); mostra("safata"); };
  $("#sf-q").onclick = async () => {
    const paths = triades(); if (!paths.length) return toast("Marca alguna cançó.", "avis");
    const e = await feina("qualitat_fitxers", { paths, _titol: "Comprovant la qualitat" });
    if (e && e.estat === "fet") { $("#sf-res").innerHTML = `<div class="targeta"><table class="taula"><tbody>${e.resultat.cancons.map((x) => `<tr><td>${h(x.nom)}</td><td>${khzBarra(x.khz, e.resultat.minim)}</td><td class="acc">${botonsFitxer(x.path)}</td></tr>`).join("")}</tbody></table></div>`; }
  };
  $("#sf-m").onclick = () => buscaMillors(triades());
  $("#sf-r").onclick = async () => {
    const cancons = await api().per_a_remix(triades());
    if (!cancons.length) return toast("Les marcades no tenen artista i títol.", "avis");
    const opc = await opcionsNicotine(); if (!opc) return;
    mostra("activitat");
    const e = await feina("remixos", { cancons, opcions: opc, _titol: `Remixos de ${cancons.length} cançons` });
    if (e && e.estat === "fet") avisFet(`${e.resultat.fets.length} remixos nous.`);
  };
};

/* ================================================================== REPORTS */
VISTES.reports = async () => {
  const rs = await api().reports();
  vista().innerHTML = `<div class="cap"><div><h1>Reports</h1><p>Cada feina deixa un report: el resum, què no s'ha trobat i per què, i el registre sencer.</p></div></div>
    ${rs.length ? `<div class="reports"><div class="targeta llista">${rs.map((r, i) => `<a data-i="${i}">${h(r.nom)}</a>`).join("")}</div><div class="targeta visor"><div class="fila mb"><span class="espai"></span><button class="btn fantasma" id="rp-obre">Obrir al Bloc de notes</button></div><div class="pre" id="rp-text"></div></div></div>` : `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Encara no hi ha cap report.</div>`}`;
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
  const c = S.ini.config, k = S.ini.carpetes, p = S.ini.programes, prog = c.programada;
  const v = (sec, cl) => h(c[sec][cl] ?? "");
  const ruta = (id, sec, cl, placeholder, fitxer = false) => `<div class="ruta"><input type="text" data-k="${sec}.${cl}" value="${v(sec, cl)}" placeholder="${h(placeholder || "")}"><button class="btn" data-tria="${sec}.${cl}" data-fitxer="${fitxer ? 1 : ""}">Tria...</button></div>`;
  const ign = await api().ignorades();
  vista().innerHTML = `
    <div class="cap"><div><h1>Configuració</h1><p>Tot el que depèn d'aquest ordinador. Es desa a <span class="mono">${h(S.ini.dades)}</span>, fora del programa: les actualitzacions no ho toquen.</p></div>
      <div class="accions"><button class="btn" id="cf-importa">Importar del sistema antic</button><button class="btn prim" id="cf-desa">${ico("check")}Desar</button></div></div>

    <div class="targeta" id="sec-carpetes"><h2>Carpetes</h2><div class="formulari">
      <span class="etiq">MUSICA (la col·lecció)</span>${ruta("", "carpetes", "musica", "Tria la carpeta on tens la música")}
      <span class="etiq">_NOU (les noves)</span>${ruta("", "carpetes", "nou", k.nou || "")}
      <span class="etiq">REMIXOS</span>${ruta("", "carpetes", "remixos", k.remixos || "")}
      <span class="etiq">_rebutjats</span>${ruta("", "carpetes", "rebutjats", k.rebutjats || "")}
      <span class="etiq">_MILLORS</span>${ruta("", "carpetes", "millors", k.millors || "")}
      <span class="ajuda">Deixa-les buides per fer servir les de sempre (les que surten en gris), al costat de MUSICA.</span></div></div>

    <div class="targeta" id="sec-soulseek"><h2>Soulseek</h2><div class="formulari">
      <span class="etiq">Usuari</span><input type="text" data-k="soulseek.usuari" value="${v("soulseek", "usuari")}">
      <span class="etiq">Contrasenya</span><div class="ruta"><input type="password" data-k="soulseek.contrasenya" placeholder="${c.soulseek.contrasenya_posat ? "•••••••• (desada i xifrada)" : ""}"></div>
      <span class="etiq">sockseek.exe</span>${ruta("", "soulseek", "sockseek", S.ini.sockseek, true)}
      <span class="ajuda">${S.ini.sockseek_hi_es ? `<span style="color:var(--ok)">Trobat.</span>` : `<span style="color:var(--avis)">No hi és.</span>`} <a href="#" id="cf-baixa-ss">Baixar l'última versió de GitHub</a></span>
      <span class="etiq">Cerca ràpida</span><label class="interruptor"><input type="checkbox" data-k="soulseek.cerca_rapida" ${c.soulseek.cerca_rapida ? "checked" : ""}><i></i></label>
      <span class="etiq">Si el Nicotine+ és obert</span><select data-k="nicotine.tanca_abans">${[["preguntar", "Pregunta-m'ho"], ["sempre", "Tanca'l sense preguntar"], ["mai", "No el tanquis"]].map(([a, b]) => `<option value="${a}" ${c.nicotine.tanca_abans === a ? "selected" : ""}>${b}</option>`).join("")}</select>
      <span class="etiq">Reobrir el Nicotine+ en acabar</span><label class="interruptor"><input type="checkbox" data-k="nicotine.reobre_despres" ${c.nicotine.reobre_despres ? "checked" : ""}><i></i></label>
      <span class="ajuda">Soulseek és la xarxa; el Nicotine+ i el sockseek són dos programes per connectar-s'hi. Amb el mateix usuari no poden estar connectats alhora.</span></div></div>

    <div class="targeta" id="sec-spotify"><h2>Spotify</h2><div class="formulari">
      <span class="etiq">Client ID</span><input type="text" data-k="spotify.client_id" value="${v("spotify", "client_id")}">
      <span class="etiq">Client secret</span><input type="password" data-k="spotify.client_secret" placeholder="${c.spotify.client_secret_posat ? "•••••••• (desat i xifrat)" : ""}">
      <span class="etiq">Redirect URI</span><span class="mono"><span class="copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span></span>
      <span class="etiq">Connexió</span><div class="fila"><span id="sp-estat">${c.spotify.refresh_token_posat ? `<span class="etiqueta ok">connectat</span>` : `<span class="etiqueta avis">no connectat</span>`}</span><button class="btn" id="sp-connecta">Connectar${c.spotify.refresh_token_posat ? " de nou" : ""}</button>${c.spotify.refresh_token_posat ? `<button class="btn fantasma" id="sp-desconnecta">Desconnectar</button>` : ""}</div>
    </div>
      <details class="desplegable mt"><summary>Com aconseguir el Client ID i el secret (un sol cop)</summary><ol class="passos mt">
        <li><div>Ves a <a href="#" data-url="https://developer.spotify.com/dashboard">developer.spotify.com/dashboard</a> i entra amb el teu compte.</div></li>
        <li><div><b>Create app</b>. Nom: el que vulguis. Redirect URI: <span class="mono copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span> (clica per copiar-la), <b>Add</b>. Marca <b>Web API</b> i desa.</div></li>
        <li><div>A <b>Settings</b> hi ha el Client ID; el secret, a <b>View client secret</b>. Enganxa'ls aquí, desa i clica <b>Connectar</b>.</div></li>
        <li><div>Spotify demana que el propietari de l'app tingui Premium, i les llistes que no són teves només es poden llegir per la pàgina pública (fins a 100 cançons).</div></li></ol></details></div>

    <div class="targeta"><h2>Qualitat</h2><div class="formulari">
      <span class="etiq">Bitrate mínim (kbps)</span><input type="number" data-k="qualitat.kbps_minim" value="${v("qualitat", "kbps_minim")}" style="width:110px">
      <span class="etiq">Tall mínim (kHz)</span><input type="number" step="0.5" data-k="qualitat.khz_minim" value="${v("qualitat", "khz_minim")}" style="width:110px">
      <span class="ajuda">Per sota, la cançó es considera un «fake» (un mp3 pitjor recodificat). 19 kHz és un bon punt.</span>
      <span class="etiq">Marge per a _MILLORS (kHz)</span><input type="number" step="0.5" data-k="qualitat.khz_marge_millora" value="${v("qualitat", "khz_marge_millora")}" style="width:110px">
      <span class="etiq">Fonts alternatives</span><input type="number" data-k="qualitat.reintents_maxims" value="${v("qualitat", "reintents_maxims")}" style="width:110px">
      <span class="ajuda">Quantes fonts més prova quan una cançó surt tallada.</span>
      <span class="etiq">També SoundCloud</span><label class="interruptor"><input type="checkbox" data-k="fonts.soundcloud" ${c.fonts.soundcloud ? "checked" : ""}><i></i></label>
      <span class="ajuda">Si Soulseek no la troba, prova les descàrregues que l'artista ha deixat obertes a SoundCloud (mai l'streaming).</span></div></div>

    <div class="targeta"><h2>Etiquetes</h2><div class="formulari">
      <span class="etiq">Prefix dels remixos</span><input type="text" data-k="etiquetes.prefix_remix" value="${v("etiquetes", "prefix_remix")}" style="width:160px">
      <span class="etiq">Exigència per títol/artista</span><input type="number" step="0.5" data-k="etiquetes.llindar_titol" value="${v("etiquetes", "llindar_titol")}" style="width:110px">
      <span class="etiq">Exigència per any/caràtula</span><input type="number" step="0.5" data-k="etiquetes.llindar_dades" value="${v("etiquetes", "llindar_dades")}" style="width:110px">
      <span class="ajuda">Normalment no cal tocar-ho. Més alt = més exigent abans de proposar un canvi.</span></div></div>

    <div class="targeta" id="sec-programes"><h2>Programes</h2><div class="formulari">
      <span class="etiq">Mp3tag</span>${ruta("", "programes", "mp3tag", p.mp3tag || "no el trobo", true)}
      <span class="etiq">Spek</span>${ruta("", "programes", "spek", p.spek || "no el trobo", true)}
      <span class="etiq">Nicotine+</span>${ruta("", "programes", "nicotine", p.nicotine || "no el trobo", true)}
      <span class="ajuda">Deixa-ho buit si el programa ja el troba sol (surt en gris). Per connectar Mp3tag amb aquest programa, mira la <a href="#" onclick="mostra('safata');return false">Safata</a>.</span></div></div>

    <div class="targeta" id="sec-programada"><h2>Baixada programada</h2><div class="formulari">
      <span class="etiq">Activa</span><label class="interruptor"><input type="checkbox" id="pg-activa" ${prog.activa ? "checked" : ""}><i></i></label>
      <span class="etiq">Hora</span><input type="time" id="pg-hora" value="${h(prog.hora)}" style="width:120px">
      <span class="etiq">Dies</span><div class="pastilles" id="pg-dies">${["DL", "DT", "DC", "DJ", "DV", "DS", "DG"].map((d) => `<span class="pastilla ${prog.dies.includes(d) ? "on" : ""}" data-d="${d}">${d}</span>`).join("")}</div>
      <span class="etiq">Tancar el Nicotine+</span><label class="interruptor"><input type="checkbox" id="pg-tanca" ${prog.tanca_nicotine ? "checked" : ""}><i></i></label>
      <span class="etiq">I reobrir-lo després</span><label class="interruptor"><input type="checkbox" id="pg-reobre" ${prog.reobre_nicotine ? "checked" : ""}><i></i></label>
      <span class="etiq">També SoundCloud</span><label class="interruptor"><input type="checkbox" id="pg-sc" ${prog.inclou_soundcloud ? "checked" : ""}><i></i></label>
      <span class="ajuda">Baixa sola el que falta de les llistes marcades (menys les ignorades) i t'avisa amb una notificació. De matinada hi ha menys gent a Soulseek que al vespre, però l'ordinador no el fas servir. Ha d'estar encès (si no, ho fa en engegar-lo).</span>
      <span></span><div class="fila"><button class="btn prim" id="pg-desa">Desar la programació</button><span class="suau petit" id="pg-estat"></span></div></div></div>

    <div class="targeta"><h2>Cançons ignorades (${ign.length})</h2>${ign.length ? `<table class="taula"><tbody>${ign.slice(0, 200).map((x) => `<tr><td><b>${h(x.titol)}</b> <span class="suau">${h((x.artistes || []).join(", "))}</span></td><td class="apagat petit">${h(x.quan)}</td><td class="acc"><button class="btn fantasma petit" data-desig="${h(x.clau)}">Recuperar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap. A «Llistes», el botó Ignorar fa que una cançó no te la torni a proposar.</p>`}</div>

    <div class="targeta"><h2>Programa</h2>
      <p class="suau">Versió <b style="color:var(--text)">${h(S.ini.versio.commit || "?")}</b> · ${h(S.ini.versio.data || "")} · branca ${h(S.ini.versio.branca || "?")}<br><span class="apagat petit">${h(S.ini.versio.missatge || "")}</span></p>
      <div class="fila"><button class="btn" id="pr-comprova">${ico("refresca")}Buscar actualitzacions</button><button class="btn" id="pr-acces">Crear l'accés directe (barra de tasques)</button><button class="btn" id="pr-diag">Diagnòstic</button><button class="btn fantasma" data-obre='${h(JSON.stringify(S.ini.dades))}'>${ico("carpeta")}Carpeta de dades</button></div>
      <div id="pr-res" class="mt"></div></div>`;

  // triar carpetes / fitxers
  $$("[data-tria]").forEach((b) => (b.onclick = async () => {
    const inp = $(`input[data-k="${b.dataset.tria}"]`);
    const r = b.dataset.fitxer ? await api().tria_fitxer(inp.value || inp.placeholder) : await api().tria_carpeta(inp.value);
    if (r) inp.value = r;
  }));
  $("#cf-desa").onclick = desaConfig;
  $("#cf-importa").onclick = assistentImporta;
  $("#cf-baixa-ss").onclick = async (e) => {
    e.preventDefault();
    const f = await feina("baixa_sockseek", { _titol: "Baixant sockseek" });
    if (f && f.estat === "fet") { toast(`sockseek ${h(f.resultat.versio)} a punt.`, "ok"); mostra("config"); }
  };
  $("#sp-connecta").onclick = async () => {
    await desaConfig(true);
    toast("T'he obert el navegador: dona-li a «Agree».", "");
    const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" }, { dock: false });
    if (f && f.estat === "fet") { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.llistes = null; mostra("config"); }
  };
  if ($("#sp-desconnecta")) $("#sp-desconnecta").onclick = async () => { await api().spotify_desconnecta(); mostra("config"); };
  $$("#pg-dies .pastilla").forEach((x) => (x.onclick = () => x.classList.toggle("on")));
  api().estat_programada().then((e) => { if ($("#pg-estat")) $("#pg-estat").textContent = e ? `Programada. Propera: ${e.propera || "?"}` : (S.ini.windows ? "No programada." : ""); });
  $("#pg-desa").onclick = async () => {
    const r = await api().programada({ activa: $("#pg-activa").checked, hora: $("#pg-hora").value, dies: $$("#pg-dies .pastilla.on").map((x) => x.dataset.d),
      tanca_nicotine: $("#pg-tanca").checked, reobre_nicotine: $("#pg-reobre").checked, inclou_soundcloud: $("#pg-sc").checked });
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
    if (r.ok) modal(`<h2>Accés directe creat</h2><p class="suau">N'hi ha un a l'escriptori i un al menú Inici, amb la icona del vinil.</p><ol class="passos mt"><li><div>Clic dret damunt de l'accés directe de l'escriptori.</div></li><li><div>«Ancora a la barra de tasques» (al Windows 11, primer «Mostra més opcions»).</div></li><li><div>Si ja el tenies ancorat d'abans, treu-lo i torna'l a ancorar.</div></li></ol><div class="fila dreta mt2"><button class="btn prim" onclick="tancaModal()">Entesos</button></div>`);
    else toast("No s'ha pogut crear: " + h(r.error), "err");
  };
  $("#pr-diag").onclick = async () => {
    $("#pr-res").innerHTML = `<span class="suau">Provant-ho tot...</span>`;
    const e = await feina("diagnostic", { _titol: "Diagnòstic" }, { dock: false });
    if (e && e.estat === "fet") $("#pr-res").innerHTML = taulaDiagnostic(e.resultat);
  };
  if (anar) { const s = $("#sec-" + anar); if (s) s.scrollIntoView({ behavior: "smooth" }); }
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
    if (x.type === "number") v = x.step && x.step !== "1" && x.step !== "" ? parseFloat(v) : parseInt(v, 10);
    if (x.type === "password" && !v) return;
    canvis[sec][cl] = v;
  });
  const r = await api().desa_config(canvis);
  S.ini = { ...S.ini, ...r };
  actualitzaXips();
  if (!silenci) { toast("Configuració desada.", "ok"); S.tauler = null; mostra("config"); }
}

async function actualitza() {
  if (!(await pregunta("Actualitzar el programa", "Tancaré la finestra, baixaré l'última versió de GitHub i el tornaré a obrir. La teva configuració no es toca.", [{ text: "Cancel·lar", valor: false, cls: "fantasma" }, { text: "Actualitzar", valor: true, cls: "prim" }]))) return;
  const r = await api().actualitza();
  if (!r.ok) toast(h(r.error), "err");
}

/* ------------------------------------------------------------------ assistent */
async function assistent() {
  const antic = S.ini.importat ? "" : await api().busca_antic();
  const m = modal(`<div class="fila" style="gap:16px"><div class="vinil gira" style="width:56px;height:56px"><span></span></div><div><h2 style="margin:0">Benvingut a Musica</h2><p class="suau" style="margin:4px 0 0">Posem-ho a punt en un minut.</p></div></div>
    <div class="targeta mt2"><h3>Ja feies servir el «! MUSICA.bat»?</h3><p class="suau petit">Importo la configuració (carpetes, usuari de Soulseek, credencials i permís d'Spotify, llistes) i el sockseek. Les contrasenyes es desen xifrades.</p>
      <div class="ruta mt"><input type="text" id="as-ruta" value="${h(antic)}" placeholder="La carpeta on hi ha el ! MUSICA.bat i _sistema"><button class="btn" id="as-tria">Tria...</button></div>
      <div class="fila dreta mt"><button class="btn prim" id="as-importa">Importar</button></div><div id="as-res"></div></div>
    <div class="targeta mt"><h3>És el primer cop</h3><p class="suau petit">Configura les carpetes, Soulseek i Spotify a mà.</p><div class="fila dreta"><button class="btn" id="as-ama">Anar a Configuració</button></div></div>
    <div class="fila dreta mt"><button class="btn fantasma" onclick="tancaModal()">Més tard</button></div>`);
  $("#as-tria", m).onclick = async () => { const r = await api().tria_carpeta($("#as-ruta").value); if (r) $("#as-ruta").value = r; };
  $("#as-ama", m).onclick = () => { tancaModal(); mostra("config"); };
  $("#as-importa", m).onclick = async () => {
    const r = await api().importa_antic($("#as-ruta").value);
    if (!r.ok) { $("#as-res").innerHTML = `<p style="color:var(--err)">${h(r.error)}</p>`; return; }
    S.ini = await api().estat_inicial(); actualitzaXips();
    $("#as-res").innerHTML = `<div class="info-caixa mt"><b>Importat:</b><ul>${r.resum.map((x) => `<li>${h(x)}</li>`).join("")}</ul>
      ${S.ini.falta.length ? `<p>Encara falta: ${S.ini.falta.map(nomFalta).join(", ")}.</p>` : "<p>Tot a punt!</p>"}
      <div class="fila dreta">${S.ini.falta.includes("sockseek") ? `<button class="btn" id="as-ss">Baixar sockseek</button>` : ""}<button class="btn prim" id="as-fi">Som-hi</button></div></div>`;
    $("#as-fi").onclick = () => { tancaModal(); S.tauler = null; mostra("inici"); };
    if ($("#as-ss")) $("#as-ss").onclick = async () => { tancaModal(); const f = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (f && f.estat === "fet") { S.ini = await api().estat_inicial(); actualitzaXips(); toast("sockseek a punt.", "ok"); } };
  };
}
function assistentImporta() { assistent(); }

/* ------------------------------------------------------------------ xips i novetats */
function actualitzaXips() {
  $("#xip-config").hidden = !(S.ini.falta && S.ini.falta.length);
  const n = S.safata.length;
  $("#xip-safata").hidden = !n; $("#xip-safata").textContent = n;
}

async function bucleNovetats() {
  for (;;) {
    await dorm(1500);
    try {
      const n = await api().novetats();
      if (n.safata !== S.safata.length) { S.safata = await api().safata(); actualitzaXips(); if (S.vista === "safata") mostra("safata"); }
      for (const m of n.missatges) {
        if (m.tipus === "safata") { toast(`${m.n} cançons a la Safata (des de Mp3tag).`); preseleccionaSafata(m.eina); }
        if (m.tipus === "auto") { toast("Ha arribat l'hora de la baixada programada.", ""); autoDesDeFinestra(); }
      }
    } catch (e) { /* la finestra s'està tancant */ }
  }
}
async function preseleccionaSafata(eina) {
  S.safata = await api().safata();
  S.safata.forEach((x) => S.safataTriades.add(x.path));
  actualitzaXips();
  mostra("safata");
  if (eina === "qualitat") $("#sf-q") && $("#sf-q").click();
}
async function autoDesDeFinestra() {
  const cfg = S.ini.config;
  if (!cfg.llistes.seleccionades.length) return;
  const e = await feina("compara", { ids: cfg.llistes.seleccionades, _titol: "Baixada programada: mirant què falta" });
  if (!e || e.estat !== "fet") return;
  const tracks = e.resultat.llistes.flatMap((l) => l.falten.filter((t) => !t.ignorada && !t.repetida));
  if (!tracks.length) return toast("Baixada programada: no falta res.", "ok");
  const opc = { tanca_nicotine: cfg.programada.tanca_nicotine, reobre_nicotine: cfg.programada.reobre_nicotine, soundcloud: cfg.programada.inclou_soundcloud };
  await feina("baixar", { tracks, opcions: opc, _titol: `Baixada programada: ${tracks.length} cançons` });
}

/* ------------------------------------------------------------------ inici */
async function arrenca() {
  S.ini = await api().estat_inicial();
  const v = S.ini.versio;
  $("#versio").innerHTML = v.commit ? `Versió ${h(v.commit)}<br>${h(v.data)}` : "";
  S.safata = await api().safata();
  actualitzaXips();
  mostra("inici");
  if (S.ini.falta.includes("carpeta_musica") && !S.ini.importat) assistent();
  if (S.ini.feina && S.ini.feina.estat === "corrent") toast("Hi ha una feina en marxa: " + h(S.ini.feina.titol));
  bucleNovetats();
}

if (window.pywebview && window.pywebview.api) arrenca();
else window.addEventListener("pywebviewready", arrenca);
