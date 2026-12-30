/* Musica - base.js
   Estat, utilitats, avisos, feines, Activitat (barra lateral), reproductor, peces comunes i navegacio. */
"use strict";

/* ==========================================================================
   Musica - la finestra
   Parla amb Python a traves de window.pywebview.api (vegeu app/api.py).
   Tot el que triga es una "feina": es demana amb api.comenca() i se'n
   pregunta l'estat cada mig segon (vegeu feina()).

   El cami d'una canco:  Posa'm al dia (Inici) -> Revisar -> 2 Musica
   ========================================================================== */

const S = {
  ini: null, vista: "inici",
  feinaAct: null,         // feina exclusiva en curs (la del bloc d'Activitat)
  feines: {}, ordreFeines: [], actSel: null,   // totes les feines principals d'aquesta sessio (Activitat)
  llistes: null, seleccio: new Set(),
  comparacio: null, mostraIgnorades: false, mostraTens: false, triades: new Set(),
  cerca: null, cercaTriades: {}, soulseek: null, etiquetarCom: null,
  remix: null, remixTriades: new Set(), remixFiltre: { text: "", genere: "", energia: "", amaga: true },
  qualitat: null, qualTriades: new Set(),
  etiq: null, etiqDec: {}, etiqFets: new Set(), dup: null, dupDec: {},
  moure: null, moureEdits: {}, moureTriades: new Set(), moureFiltre: "totes", moureText: "", moureMax: 300,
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
const ENERGIES = ["+1", "+2", "+3", "+4", "+5"];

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
const LLEUGERES = ["sets_pistes", "bpm_rekordbox", "no_magrada", "noves", "noves_dup", "festa_fitxers", "etiquetar_aplica", "classifica_aplica", "generes_reanomena", "generes_al_dia", "substitueix", "tria_opcio", "llistes", "tauler", "candidates_remix", "cerca_spotify", "compara", "per_moure", "rekordbox", "connecta_spotify", "diagnostic"];

// Una feina que ha acabat, o que s'ha aturat o ha fallat pero porta el que havia fet fins aleshores
const teResultat = (e) => !!(e && e.resultat && ["fet", "aturada", "error"].includes(e.estat));

/* Engega una feina i en segueix l'estat. 'enParcial(acumulat, e)' es crida cada
   cop que arriba alguna cosa nova del resultat parcial (el que la feina porta
   trobat fins ara), perque la vista ho pugui anar ensenyant. */
async function feina(tipus, params = {}, opts = {}) {
  const r = await api().comenca(tipus, params);
  if (!r || r.error) { toast(h(r ? r.error : "No s'ha pogut començar"), "err"); return null; }
  return segueixFeina(r, tipus, params, opts);
}
/* Segueix una feina que ja existeix: les que comenca la finestra (feina()) i les que
   crea el programa sol (en pausar-ne una, la continuacio que queda a la cua). */
async function segueixFeina(r, tipus, params = {}, { silenci = false, enParcial = null, estat = null } = {}) {
  const id = r.id;
  let desde = 0, ja = {};
  const log = [], acum = {};
  const principal = !LLEUGERES.includes(tipus);
  // R: el que en sap la finestra (Activitat la ensenya; R.e es l'ultim estat que ha arribat)
  const R = { id, tipus, titol: params._titol || r.titol || tipus, params, log, parcial: acum, estat: estat || (r.en_cua ? "en_cua" : "corrent"), e: null };
  const repinta = (tot) => { if (S.vista !== "activitat") return; if (tot) VISTES.activitat(); else pintaLlistaFeines(); };
  if (principal) {
    S.feines[id] = R; S.ordreFeines.unshift(id);
    if (R.estat === "pausada") { /* una continuacio: ja s'ha avisat en pausar */ }
    else if (r.en_cua) toast(`${ico("activitat")} <b>A la cua:</b> ${h(R.titol)}<br><small>Començarà quan acabi «${h(r.davant)}».</small>`);
    else { comencaActivitat(R); S.actSel = id; }
    pintaWidget(); repinta(true);
    if (tipus === "al_dia" && S.vista === "inici") carregaTauler(false);
  }
  for (;;) {
    await dorm(450);
    const e = await api().feina(id, desde, ja);
    if (!e) return null;
    R.e = e;
    log.push(...e.log);
    desde = e.log_n;
    const veig = () => S.vista === "activitat" && S.actSel === id;
    if (principal && ["en_cua", "pausada"].includes(e.estat) && R.estat !== e.estat) {   // en pausa <-> a la cua
      R.estat = e.estat; pintaWidget(); repinta(false);
    }
    if (principal && ["en_cua", "pausada"].includes(R.estat) && e.estat === "corrent") {        // li ha arribat el torn
      R.estat = "corrent"; comencaActivitat(R);
      if (!S.actSel || !S.feines[S.actSel] || S.feines[S.actSel].estat !== "corrent") S.actSel = id;
      pintaWidget(); repinta(true);
    }
    if (e.parcial) {
      const nou = Object.entries(e.parcial).some(([k, v]) => (Array.isArray(v) ? v.length : acum[k] !== v));
      for (const [k, v] of Object.entries(e.parcial)) {
        if (Array.isArray(v)) (acum[k] = acum[k] || []).push(...v); else acum[k] = v;
      }
      ja = e.parcial_n || ja;
      if (nou) {
        if (enParcial) { try { enParcial(acum, e); } catch (err) { console.error(err); } }
        if (principal && veig()) pintaResultat({ tipus, estat: "corrent", resultat: acum, params });
      }
    }
    // la finestreta del menu ensenya UNA feina (abans saltava d'una a l'altra si n'hi havia dues)
    if (principal && e.estat === "corrent") { if (S.feinaAct === R) pintaActivitat(e); if (S.vista === "inici" && tipus === "al_dia") pintaAlDiaViu(R); if (S.vista === "activitat") pintaLlistaFeines(); }
    if (veig() && e.estat === "corrent") pintaConsola(log, e);
    if (!["corrent", "en_cua", "pausada"].includes(e.estat)) {
      e.logComplet = log;
      R.estat = e.estat;
      if (principal) {
        if (S.feinaAct === R) {
          const altra = S.ordreFeines.map((x) => S.feines[x]).find((x) => x && x !== R && x.estat === "corrent");
          if (altra) { comencaActivitat(altra); if (altra.e) pintaActivitat(altra.e); } else acabaActivitat(e);
        }
        pintaWidget();
        repinta(veig());
        if (["baixar", "al_dia", "remixos", "festa_passa"].includes(tipus) && S.nov && !S.nov.buscant) { if (S.vista === "noves") { rellegeixNoves(); pintaTriarNoves(); } else S.nov = null; }     // hi ha cançons noves
        S.tauler = null;                 // el que ha fet pot canviar els números d'Inici i de Revisar
        if (S.vista === "inici") VISTES.inici(); else if (tipus !== "festa") refrescaPendents();
      }
      const veure = principal ? () => { S.actSel = id; mostra("activitat"); } : null;
      if (e.pausada_com) { toast(`${ico("pausa")} <b>En pausa:</b> ${h(R.titol)}<br><small>El que ja s'ha fet es queda; el que falta és a la cua, en pausa.</small>`, "avis"); sincronitzaCua(); }
      else if (e.cancellada) toast("Treta de la cua: " + h(R.titol), "avis");
      else if (e.estat === "error" && !silenci) toast("<b>Error</b><br>" + h(e.error) + (veure ? "<br><small>Clica per veure el detall</small>" : ""), "err", veure);
      else if (e.estat === "aturada" && !silenci) toast(e.resultat ? "Aturat. Es conserva el que s'havia fet fins ara." : "Aturat.", "avis", e.resultat && veure);
      else if (e.estat === "fet" && principal && S.feinaAct !== R /* si no, ja ho diu la barra de baix */ && S.vista !== "activitat" && !(S.punt && S.punt.corrent) && !["al_dia", "noves_aplica", "millors"].includes(tipus)) /* aquestes ja ho diuen elles */ toast(`<b>Fet:</b> ${h(e.titol)}<br><small>Clica per veure el resultat</small>`, "ok", veure);
      return e;
    }
  }
}

/* La barra de baix: la feina en marxa (amb Pausar) i la cua (amb Cancel.lar). Nomes surt si hi
   ha alguna cosa; en acabar es queda uns segons amb el resultat. */
function comencaActivitat(R) {
  S.feinaAct = R;
  document.body.classList.add("treballant");
  $("#act").classList.remove("fet");
  $("#act-det").textContent = R.titol;
  $("#act-barra-p").hidden = false;
  $("#act-barra").style.width = "0";
}
function pintaActivitat(e) {
  const pct = e.total ? Math.min(100, (100 * e.fet) / e.total) : null;
  const altres = S.ordreFeines.filter((x) => S.feines[x] && S.feines[x] !== S.feinaAct && S.feines[x].estat === "corrent").length;
  $("#act-det").textContent = `${e.titol}${pct != null ? ` · ${Math.round(pct)}%` : ""}${altres ? ` (+${altres} en marxa)` : ""}`;
  $("#act-det").title = e.text || "";
  $("#act-barra-p").classList.toggle("indet", pct == null);
  if (pct != null) $("#act-barra").style.width = pct + "%";
}
function acabaActivitat(e) {
  document.body.classList.remove("treballant");
  $("#act").classList.add("fet");
  $("#act-barra-p").hidden = true;
  $("#act-det").textContent = ({ fet: "Fet: ", error: "Error: ", aturada: "Aturat: " }[e.estat] || "") + e.titol + (e.estat === "fet" ? "  ·  veure'n el resultat" : "");
}
function pintaWidget() {
  const R = S.feinaAct, corre = !!(R && R.estat === "corrent");
  const cua = S.ordreFeines.map((id) => S.feines[id]).filter((x) => x && ["en_cua", "pausada"].includes(x.estat));
  const pausades = cua.filter((x) => x.estat === "pausada").length;
  $("#act-atura").hidden = !corre;
  $("#act-tanca").hidden = corre || !!cua.length;
  clearTimeout(S._actFi);
  const acabada = !!R && !corre && !["en_cua", "pausada"].includes(R.estat) && !R.vista;
  const espera = !corre && !acabada && cua[0];           // no corre res, pero n'hi ha una a la cua o en pausa
  if (!corre && !acabada) $("#act-det").textContent = espera ? `${espera.estat === "pausada" ? "En pausa" : "A la cua"}: ${espera.titol}` : "";
  $("#act-reprendre").hidden = !(espera && espera.estat === "pausada");
  $("#act-reprendre").onclick = () => ACCIO_FEINA.reprendre(espera);
  $("#act").hidden = !(corre || cua.length || acabada);
  document.body.classList.toggle("amb-act", !$("#act").hidden);
  if (acabada) S._actFi = setTimeout(() => { R.vista = true; pintaWidget(); }, 12000);
  $("#act-cua").hidden = !cua.length || (!!espera && cua.length === 1);
  $("#act-cua-n").textContent = (cua.length === 1 ? `1 a la cua: ${cua[0].titol}` : `${cua.length} a la cua`) + (pausades && cua.length > 1 ? ` (${pausades} en pausa)` : cua.length === 1 && pausades ? " (en pausa)" : "");
}
/* Les accions sobre una feina (iguals a la finestreta del menu i a Activitat) */
const ACCIO_FEINA = {
  pausa: async (R) => { await api().pausa(R.id); },
  reprendre: async (R) => {
    await api().reprendre(R.id);
    const ara = S.feinaAct && S.feinaAct.estat === "corrent" && S.feinaAct.id !== R.id ? S.feinaAct : null;
    toast(ara ? `<b>${h(R.titol)}</b> passa davant: començarà quan acabi «${h(ara.titol)}».<br><small>Si la vols ara, posa en pausa la que corre.</small>` : `Comença: ${h(R.titol)}`, "ok");
    setTimeout(sincronitzaCua, 600);
  },
  elimina: async (R) => {
    if (R.estat === "corrent" && !(await confirma("Eliminar la feina", `S'atura «${h(R.titol)}» i no es continua. El que ja s'ha fet es queda.<br><small>Si la vols continuar més tard, posa-la en pausa.</small>`, "Eliminar"))) return;
    await api().elimina(R.id);
  },
};
async function sincronitzaCua() {
  // l'ordre de la cua i les feines que hi ha posat el programa (continuacions de les pausades)
  try {
    const cua = (await api().cua()) || [];
    S.ordreCua = cua.map((x) => x.id);
    let canvi = false;
    for (const x of cua) {
      const R = S.feines[x.id];
      if (!R) { segueixFeina({ id: x.id, titol: x.titol, en_cua: true }, x.tipus, { ...(x.params || {}), _titol: x.titol }, { estat: x.estat }); canvi = true; }
      else if (R.estat !== x.estat && ["en_cua", "pausada"].includes(R.estat)) { R.estat = x.estat; canvi = true; }
    }
    if (canvi) { pintaWidget(); if (S.vista === "activitat") pintaLlistaFeines(); }
  } catch (e) { /* res */ }
}
function lligaWidget() {
  $("#act-tanca").onclick = () => { if (S.feinaAct) S.feinaAct.vista = true; pintaWidget(); };
  $("#act-atura").onclick = async (ev) => {
    ev.stopPropagation(); ev.preventDefault();
    const R = S.feinaAct;
    if (R && R.estat === "corrent") ACCIO_FEINA.pausa(R);
  };
  $("#act-buida").onclick = async (ev) => {
    ev.stopPropagation(); ev.preventDefault();
    const n = $("#act-cua-n").textContent;
    if (await confirma("Cancel·lar la cua", `Trec de la cua el que encara no ha començat (${h(n)}). El que està en marxa continua.`, "Cancel·lar-les")) api().buida_cua();
  };
}

/* ------------------------------------------------------------------ reproductor */
const audio = () => $("#audio");
async function reprodueix(path, boto = null) {
  if (S.spCarrega) { S.spCarrega = null; marcaSonant(); }      // volia l'Spotify pero ara vol aquesta
  if (S.sonant === path && !audio().paused) { audio().pause(); return; }
  if (S.sonant === path) { audio().play(); return; }
  if (boto) {   // la cua son les cancons de la mateixa taula (o pantalla), en l'ordre que surten
    const ambit = boto.closest(".tg-grup, .dl") || boto.closest("table") || vista();
    S.cua = [...new Set($$("[data-play]", ambit).filter((b) => !ambit.matches("table") || !b.closest(".det")).map((b) => JSON.parse(b.dataset.play)))];
  } else if (!S.cua || !S.cua.includes(path)) S.cua = [path];
  const r = await api().audio(path);
  if (!r || !r.url) return toast("No trobo el fitxer.", "err");
  modeSpotify(false);
  S.sonant = path;
  $("#reproductor").hidden = false;
  document.body.classList.add("amb-rp");
  $("#rp-titol").textContent = r.titol || path.split(/[\\/]/).pop();
  $("#rp-artista").textContent = r.artista || "";
  $("#rp-cov").style.backgroundImage = r.caratula && r.caratula.src ? `url("${r.caratula.src}")` : "";
  $("#rp-khz").innerHTML = r.khz != null ? `<span class="etiqueta ${r.khz < S.ini.config.qualitat.khz_minim ? "err" : "ok"}">${r.khz.toFixed(1)} kHz</span>` : "";
  audio().src = r.url;
  sona("Aquest format no es pot reproduir aquí.");
  marcaSonant();
  pintaCua();
}
// play() que nomes es queixa si no pot sonar: si has canviat de canco abans que comences, no es cap error
function sona(siFalla) {
  return audio().play().catch((e) => { if (siFalla && e.name !== "AbortError") toast(siFalla, "avis"); });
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
// La canco que sona: la fila ressaltada i, al boto, unes ones que es mouen
// (passant-hi el ratoli surt la pausa).
const ONES = `<span class="ones"><i></i><i></i><i></i><i></i></span>`;
function marcaSonant() {
  $$(".sonant").forEach((t) => t.classList.remove("sonant"));
  $$("[data-play]").forEach((b) => {
    const es = S.sonant && JSON.parse(b.dataset.play) === S.sonant;
    const sona = es && !audio().paused;
    b.innerHTML = (sona ? ONES + ico("pausa") : ico("play")) + h(b.dataset.text || "");
    b.classList.toggle("sona", sona);
    b.classList.toggle("actual", !!es);
    if (es) (b.closest(".tg-op, .dl") || b.closest("tr") || b.closest(".alt-fila, .alt-cap, .proposta"))?.classList.add("sonant");
  });
  $$("[data-spotify]").forEach((b) => {
    const { es, sona, carrega } = estatSp(JSON.parse(b.dataset.spotify));
    b.innerHTML = (sona ? ONES + ico("pausa") : ico("spotify")) + h(b.dataset.text || "");
    b.classList.toggle("sona", sona);
    b.classList.toggle("actual", es);
    b.classList.toggle("carrega", carrega);
    if (es) (b.closest("tr") || b.closest(".alt-fila, .alt-cap, .proposta, .tg-op"))?.classList.add("sonant");
  });
}
// Tanca el reproductor i deixa anar el fitxer (sense load() la connexio queda oberta
// i a Windows el fitxer no es pot moure: "l'esta fent servir un altre programa").
function aturaReproductor() {
  const a = audio();
  a.pause(); a.removeAttribute("src"); try { a.load(); } catch (e) { /* res */ }
  S.sonant = null; modeSpotify(false);
  $("#reproductor").hidden = true; document.body.classList.remove("amb-rp");
  marcaSonant();
}
// Si sona algun d'aquests fitxers, para (abans de moure'ls o esborrar-los).
function deixaAnar(paths) {
  if (S.sonant && (paths || []).includes(S.sonant)) aturaReproductor();
}
/* "No m'agrada": el fitxer a la paperera i la cançó no es torna a baixar, encara que segueixi a les llistes d'Spotify */
async function noMagrada(paths, tretes = false) {        // tretes: les que ja has tret tu d'Spotify
  if (!paths.length) return toast("Marca alguna cançó.", "avis");
  const nom = (p) => p.split(/[\\/]/).pop().replace(/\.\w+$/, "");
  if (!(await confirma(paths.length === 1 ? "Eliminar la cançó" : `Eliminar ${num(paths.length)} cançons`, `${paths.length === 1 ? `<b>${h(nom(paths[0]))}</b> anirà` : `${paths.slice(0, 8).map((p) => `<b>${h(nom(p))}</b>`).join("<br>")}${paths.length > 8 ? `<br>i ${num(paths.length - 8)} més` : ""}<br><br>Aniran`} a la paperera de Windows i ${tretes ? `${paths.length === 1 ? "sortirà" : "sortiran"} també del rekordbox.xml i de les llistes «DJ». Si ${paths.length === 1 ? "" : "alguna "}encara és a una llista que baixes, no la tornaré a baixar.` : `no ${paths.length === 1 ? "la" : "les"} tornaré a baixar, encara que segueixi${paths.length === 1 ? "" : "n"} a les teves llistes d'Spotify. Si canvies d'idea: Configuració › Ignorades.`}`, "Eliminar"))) return;
  deixaAnar(paths);
  const e = await feina("no_magrada", { paths, _titol: `Eliminant ${paths.length === 1 ? nom(paths[0]) : paths.length + " cançons"}` });
  if (!teResultat(e)) return;
  const fora = new Set(e.resultat.fets), no = e.resultat.no;
  S.tauler = null; S.comparacio = null;
  if (S.moure) {
    S.moure.files = S.moure.files.filter((f) => !fora.has(f.path)); S.moure.noms = (S.moure.noms || []).filter((x) => !fora.has(x.path));
    S.moure.repetits = (S.moure.repetits || []).filter((x) => !fora.has(x.path));
    fora.forEach((p) => { S.moureTriades.delete(p); delete S.moureEdits[p]; });
  }
  if (S.nov) { S.nov.files = S.nov.files.filter((f) => !fora.has(f.path)); S.nov.files.forEach((f) => { if (f.dup) f.dup = f.dup.filter((x) => !fora.has(x.path)); }); }
  if (fora.size) toast(`${fora.size === 1 ? "Eliminada: és" : `${num(fora.size)} eliminades: són`} a la paperera${tretes ? "" : ` i no ${fora.size === 1 ? "la" : "les"} tornaré a baixar`}.`, "ok");
  if (no.length) toast(`No he pogut eliminar ${h(no[0].nom)}: ${h(no[0].motiu)}`, "err");
  miraTretes();
  if (S.vista === "moure" && S.moure) pintaMoure();
  if (S.vista === "noves" && S.nov) pintaNoves();
  if (S.qualitat) S.qualitat.cancons = S.qualitat.cancons.filter((x) => !fora.has(x.path));
  if (S.vista === "qualitat" && S.qualitat) pintaQualitat();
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
  $("#rp-tanca").onclick = () => aturaReproductor();
  $("#rp-sencera").onclick = () => sonaSencera();
  $("#rp-obre-sp").onclick = () => S.spId && api().obre_spotify(S.spId);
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
    <div class="esp-llegenda">
      <div class="esp-veredicte ${r.khz == null ? "" : dolenta ? "err" : "ok"}">${r.khz == null
        ? `<b>No s'ha pogut mesurar</b><span>Mira-ho a ull: el so hauria d'arribar a prop de dalt de tot.</span>`
        : dolenta
          ? `<b>${ico("x")}Sospitosa</b><span>El so s'acaba a <b>${r.khz.toFixed(1)} kHz</b>, per sota del mínim (${r.minim} kHz). Segurament és un mp3 pitjor «inflat» a 320.</span>`
          : `<b>${ico("check")}Bona</b><span>El so arriba fins a <b>${r.khz.toFixed(1)} kHz</b>, per sobre del mínim (${r.minim} kHz).</span>`}</div>
      <div class="esp-claus">
        <span><i class="ll tall ${dolenta ? "dolenta" : ""}"></i>Fins on arriba el so</span>
        <span><i class="ll minim"></i>Mínim que demanes (${r.minim} kHz)</span>
        <span><i class="gradient"></i>Silenci → so fort</span>
        <span class="apagat">${ico("cerca")}Passa el ratolí per sobre: freqüència i moment</span>
      </div>
    </div>`;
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
  return `<div class="canco" title="${h(t.title)} · ${h((t.artists || []).join(", "))}">${cover(t.cover_petita || t.cover)}<div class="txt"><div class="t">${h(t.title)}</div><div class="a">${h((t.artists || []).join(", "))}${extra}</div></div></div>`;
}
/* BOTONS (iguals a totes les pantalles):
   - a cada fila, nomes icones i sempre en aquest ordre:
       Escoltar · Spotify · Espectre · Tornar-la a buscar · (Remixos) · Mp3tag · Carpeta · (Paperera)
     a la dreta de la fila (a "Quina versio vols?", nomes Escoltar i la resta, amb el nom, al menu "..." : botoMes)
   - l'accio principal de la pantalla, a baix: .btn.prim.gran (barra-accio)
   - accions secundaries (capcalera i targetes): .btn ; destructives: .btn.perill
   - .btn.fantasma nomes per a Marca/Desmarca i per tancar o descartar */
// Quina canco es la d'un boto d'Spotify: el fitxer, si n'hi ha (encara que li canviis el titol mentre sona)
const clauSp = (d) => d.p || d.id || `${d.a}|${d.t}`;
const estatSp = (d) => {
  const es = !!S.spClau && clauSp(d) === S.spClau && String(S.sonant || "").startsWith("spotify:");
  return { es, sona: es && !audio().paused, carrega: !!S.spCarrega && clauSp(d) === S.spCarrega };
};
const dadesSp = (t, path = "") => ({ id: t.id || "", a: (t.artists || [t.artista || ""]).join(" "), t: t.title || t.titol || "", p: path });
function botoSpotify(t, path = "") {
  const dades = { id: t.id || "", a: (t.artists || [t.artista || ""]).join(" "), t: t.title || t.titol || "", p: path };
  const { es, sona, carrega } = estatSp(dades);
  return `<button class="ico spotify ${es ? "actual" : ""} ${sona ? "sona" : ""} ${carrega ? "carrega" : ""}" title="Comparar-la amb Spotify (un tros de 30 s)" data-spotify='${q(dades)}'>${sona ? ONES + ico("pausa") : ico("spotify")}</button>`;
}
const jugaBoto = (p) => botonsFitxer(p, { spotify: false, espectre: false, rebusca: false, mp3tag: false, carpeta: false });
/* El menu "...": les mateixes accions, amb el nom escrit. */
function botoMes(p, { track = null, spotify = true, rebusca = true, treu = false } = {}) {
  return `<button class="ico" title="Més coses: Spotify, espectre, carpeta..." aria-haspopup="menu" data-mes='${q({ p, track, spotify, rebusca, treu })}'><b class="punts3">···</b></button>`;
}
function obreMes(b) {
  const jaEra = $("#menu-mes") && $("#menu-mes").de === b;
  tancaMes();
  if (jaEra) return;
  const { p, track, spotify, rebusca, treu } = JSON.parse(b.dataset.mes), t = track || {};
  const m = document.createElement("div");
  const o = (cls, attr, val, icona, text) => `<button class="${cls}" role="menuitem" ${attr}='${q(val)}' data-text=" ${h(text)}">${ico(icona)} ${text}</button>`;
  m.id = "menu-mes"; m.de = b; m.setAttribute("role", "menu");
  m.innerHTML = (spotify ? o("spotify", "data-spotify", { id: t.id || "", a: (t.artists || [t.artista || ""]).join(" "), t: t.title || t.titol || "", p }, "spotify", "Escoltar-la a Spotify") : "") +
    (rebusca ? o("", "data-rebusca", p, "refresca", "Buscar-ne una altra") : "") + o("", "data-espectre", p, "espectre", "Veure l'espectre") + o("", "data-mostra", p, "carpeta", "Mostrar a la carpeta") +
    (S.ini.programes.mp3tag ? o("", "data-mp3tag", p, "tag", "Obrir amb Mp3tag") : "") + (treu ? o("perill", "data-nomagrada", p, "paperera", "No m'agrada") : "");
  posaMenu(m, b);
}
/* Un menu "···" amb accions qualssevol: [[icona, text, funcio], ...] */
function obreMenu(b, accions) {
  const jaEra = $("#menu-mes") && $("#menu-mes").de === b;
  tancaMes();
  if (jaEra) return;
  const m = document.createElement("div");
  m.id = "menu-mes"; m.de = b; m.setAttribute("role", "menu");
  accions.filter(Boolean).forEach(([icona, text, fn]) => { const x = document.createElement("button"); x.setAttribute("role", "menuitem"); x.innerHTML = `${ico(icona)} ${text}`; x.onclick = () => { tancaMes(); fn(); }; m.appendChild(x); });
  posaMenu(m, b);
}
function posaMenu(m, b) {
  document.body.appendChild(m);
  const r = b.getBoundingClientRect();
  m.style.left = Math.max(8, Math.min(r.right - m.offsetWidth, innerWidth - m.offsetWidth - 8)) + "px";
  m.style.top = (r.bottom + m.offsetHeight + 8 > innerHeight ? Math.max(8, r.top - m.offsetHeight - 4) : r.bottom + 4) + "px";
  m.querySelector("button").focus();
}
function tancaMes() { const m = $("#menu-mes"); if (m) m.remove(); }
document.addEventListener("click", (e) => { const b = e.target.closest("[data-mes]"); if (b) { e.stopPropagation(); obreMes(b); } else if (!e.target.closest("[data-menu-b]")) setTimeout(tancaMes, 0); }, true);
document.addEventListener("keydown", (e) => { if (e.key === "Escape") tancaMes(); });
document.addEventListener("scroll", tancaMes, true);
function botonsFitxer(p, { track = null, spotify = true, espectre = true, rebusca = true, remixa = undefined, mp3tag = true, carpeta = true, treu = false } = {}) {
  const actual = S.sonant === p, sona = actual && !audio().paused;
  return `<button class="ico ${actual ? "actual" : ""} ${sona ? "sona" : ""}" title="Escoltar" data-play='${q(p)}'>${sona ? ONES + ico("pausa") : ico("play")}</button>` +
    (spotify ? botoSpotify(track || {}, p) : "") +
    (espectre ? `<button class="ico" title="Veure l'espectre (qualitat)" data-espectre='${q(p)}'>${ico("espectre")}</button>` : "") +
    (rebusca ? `<button class="ico" title="Tornar-la a buscar: una còpia millor o, si és un remix, un altre remix" data-rebusca='${q(p)}'>${ico("refresca")}</button>` : "") +
    (remixa !== undefined ? `<button class="ico" title="${remixa ? "Buscar-ne remixos (fins a 3, per triar)" : "Ja és un remix, o li falta el títol o l'artista"}" ${remixa ? `data-remixa='${q(remixa)}'` : "disabled"}>${ico("remix")}</button>` : "") +
    (mp3tag && S.ini.programes.mp3tag ? `<button class="ico" title="Obrir amb Mp3tag (només aquesta)" data-mp3tag='${q(p)}'>${ico("tag")}</button>` : "") +
    (carpeta ? `<button class="ico" title="Mostrar a la carpeta" data-mostra='${q(p)}'>${ico("carpeta")}</button>` : "") +
    (treu ? `<button class="ico treu" title="No m'agrada: eliminar-la i no tornar-la a baixar" data-nomagrada='${q(p)}'>${ico("paperera")}</button>` : "");
}
/* El que hi ha a dalt de cada pantalla. El titol no: es a la barra de dalt, sempre a la vista (pintaLloc) */
function capEina(titol, desc, seccio, accions = "") {
  return `<div class="cap"><div><p>${desc}</p></div><div class="accions">${accions}
    ${seccio ? `<button class="ico cfg" title="Configuració de ${h(titol)}" data-cfg="${seccio}">${ico("config")}</button>` : ""}</div></div>`;
}
/* PUNTUACIO (0-10): la mateixa a totes les propostes (Gènere i energia, Dades d'Spotify).
   Les de 'minim' o més surten marcades; la resta, desmarcades. filtrePunts() és la
   barra estàndard: mínim (es desa), "només les de X o més" i què vol dir cada número. */
const colorPunts = (pt, m) => (pt == null ? "" : pt >= m ? "ok" : pt >= m - 2 ? "avis" : "");
const passaMinim = (pt, m) => pt == null || pt >= m;
function etiquetaPunts(pt, m, detall = "") {
  if (pt == null) return `<span class="etiqueta punts" title="Sense puntuació${detall ? ": " + h(detall) : ""}">—</span>`;
  return `<span class="etiqueta punts ${colorPunts(pt, m)}" title="Puntuació ${pt.toFixed(1)} de 10${detall ? " · " + h(detall) : ""}">${pt.toFixed(1)}</span>`;
}
function filtrePunts(id, m, amaga, explicacio) {          // amaga === null: sense "Amaga les de menys de X"
  return `<div class="punts-barra" id="${id}-punts">
      <label class="fila petit suau" title="Les propostes amb menys punts surten desmarcades">Puntuació mínima <input type="number" id="${id}-minim" min="0" max="10" step="0.5" value="${m}"></label>
      ${amaga === null ? "" : `<label class="fila petit suau"><input type="checkbox" id="${id}-amaga" ${amaga ? "checked" : ""}>Amaga les de menys de ${m}</label>`}
      <details class="punts-info"><summary>Què vol dir la puntuació?</summary>
        <div class="punts-escala"><span class="etiqueta punts ok">10</span> segur <span class="etiqueta punts ok">${m}</span> el teu mínim: d'aquí amunt, marcades
          <span class="etiqueta punts avis">${Math.max(0, m - 2)}</span> fins a 2 per sota: desmarcades, mira-les <span class="etiqueta punts">${Math.max(0, m - 2.5)}</span> desmarcades</div>
        <div class="petit suau">${explicacio}</div></details></div>`;
}
function lligaFiltrePunts(id, { desa, repinta, amaga }) {
  const i = $(`#${id}-minim`), a = $(`#${id}-amaga`);
  if (i) i.onchange = async () => { const v = Math.max(0, Math.min(10, parseFloat(i.value) || 0)); await desa(v); repinta(); };
  if (a) a.onchange = () => { amaga(a.checked); repinta(); };
}
function noLlegida(e) {
  return e && e.error ? `<div class="targeta avis-disc"><b>No he pogut llegir la teva música</b><div class="suau">${h(e.error)}</div></div>` : "";
}
function botonsMarca(id) {
  return `<button class="btn fantasma" data-marca="${id}">${ico("check")}Marca-les totes</button><button class="btn fantasma" data-desmarca="${id}">Desmarca-les totes</button>`;
}
function lligaMarca(id, totes, set, repinta) {
  const m = $(`[data-marca="${id}"]`), d = $(`[data-desmarca="${id}"]`);
  if (m) m.onclick = () => { totes().forEach((x) => set.add(x)); repinta(); };
  if (d) d.onclick = () => { set.clear(); repinta(); };
}
const NOMS_CARPETA = () => ({ noves: S.ini.noms.noves, remixos: S.ini.noms.remixos, coleccio: S.ini.noms.coleccio });

/* SELECTOR DE CARPETES (el mateix a Qualitat, Dades d'Spotify, Duplicats i Biblioteca):
   les carpetes del programa com a fitxes que es marquen i desmarquen (se'n poden
   triar diverses) i "Una altra carpeta..." per afegir-ne de l'ordinador (amb la x
   es treuen). Cada pantalla te la seva tria ('clau') i es recorda. */
S.carp = {};
function estatCarpetes(clau, defecte) {
  if (!S.carp[clau]) {
    let desat = null;
    try { desat = JSON.parse(localStorage.getItem("carpetes:" + clau) || "null"); } catch (e) { desat = null; }
    S.carp[clau] = desat && Array.isArray(desat.sel) ? { sel: desat.sel, altres: desat.altres || [] } : { sel: [...defecte], altres: [] };
  }
  return S.carp[clau];
}
function desaCarpetes(clau) {
  try { localStorage.setItem("carpetes:" + clau, JSON.stringify({ sel: S.carp[clau].sel, altres: S.carp[clau].altres })); } catch (e) { /* sense memoria: no passa res */ }
}
const carpetesTriades = (clau) => [...(S.carp[clau] ? S.carp[clau].sel : [])];
function triaCarpetes(clau, defecte, comptes = null) {
  const E = estatCarpetes(clau, defecte), n = NOMS_CARPETA();
  E.comptes = comptes;
  const fitxa = (v, nom, titol, altra) => {
    const on = E.sel.includes(v), c = comptes && comptes[v] != null ? `<em>${num(comptes[v])}</em>` : "";
    return `<button class="xcarp ${on ? "on" : ""}" data-v="${h(v)}" title="${h(titol)}"><span class="xc-marca">${on ? ico("check") : ""}</span>${ico("carpeta")}<span class="xc-nom">${h(nom)}</span>${c}${altra ? `<i class="xc-treu" data-treu="${h(v)}" title="Treure-la de la llista">${ico("x")}</i>` : ""}</button>`;
  };
  return `<div class="carpetes" data-tc="${h(clau)}">
    ${[["noves", n.noves], ["remixos", n.remixos], ["coleccio", n.coleccio]].map(([v, nom]) => fitxa(v, nom, S.ini.carpetes[v] || nom, false)).join("")}
    ${E.altres.map((p) => fitxa(p, p.split(/[\\/]/).filter(Boolean).pop() || p, p, true)).join("")}
    <button class="xcarp afegir" data-afegir title="Afegir una altra carpeta de l'ordinador">${ico("carpeta")}<span class="xc-nom">Una altra...</span></button></div>`;
}
function lligaTriaCarpetes(clau, enCanvi = null) {
  const c = $(`[data-tc="${clau}"]`);
  if (!c) return;
  const E = S.carp[clau];
  const repinta = () => { const nou = document.createElement("div"); nou.innerHTML = triaCarpetes(clau, E.sel, E.comptes); c.replaceWith(nou.firstElementChild); lligaTriaCarpetes(clau, enCanvi); desaCarpetes(clau); if (enCanvi) enCanvi(carpetesTriades(clau)); };
  $$(".xcarp[data-v]", c).forEach((b) => (b.onclick = (ev) => {
    const treu = ev.target.closest("[data-treu]");
    const v = b.dataset.v;
    if (treu) { E.altres = E.altres.filter((x) => x !== v); E.sel = E.sel.filter((x) => x !== v); return repinta(); }
    E.sel = E.sel.includes(v) ? E.sel.filter((x) => x !== v) : [...E.sel, v];
    repinta();
  }));
  $("[data-afegir]", c).onclick = async () => {
    const p = await api().tria_carpeta("");
    if (!p) return;
    if (!E.altres.includes(p)) E.altres.push(p);
    if (!E.sel.includes(p)) E.sel.push(p);
    repinta();
  };
}
// Els "mesurant..." de khzBarra: d'un en un, i es desa (la proxima vegada ja hi es)
async function mesuraPendents() {
  const el = $("[data-khz-mira]:not([data-mirant])");
  if (!el) return;
  el.dataset.mirant = "1";
  const path = JSON.parse(el.dataset.khzMira);
  let k = null;
  try { k = await api().khz(path); } catch (e) { /* res */ }
  const minim = S.ini.config.qualitat.khz_minim;
  const nou = (punt) => k == null ? `<span class="apagat petit" title="No s'ha pogut mesurar (sense ffmpeg, o el fitxer no hi és)">${punt === "num" || punt === "dada" ? "–" : "sense mirar"}</span>` : punt === "num" ? khzNum(k, minim) : punt === "dada" ? khzDada(k, minim) : punt ? khzPunt(k, minim) : khzBarra(k, minim);
  $$(`[data-khz-mira]`).forEach((x) => { if (x.dataset.khzMira === el.dataset.khzMira) x.outerHTML = nou(x.dataset.punt); });
}
setInterval(mesuraPendents, 700);
function posaCarpetes(clau, sel) { estatCarpetes(clau, sel); S.carp[clau].sel = [...sel]; desaCarpetes(clau); }
function khzBarra(k, minim, path = "") {
  if (k == null) return path ? `<span class="apagat petit" data-khz-mira='${q(path)}'>mesurant...</span>` : `<span class="apagat petit">sense mirar</span>`;
  const pct = Math.max(4, Math.min(100, ((k - 11) / (21 - 11)) * 100));
  return `<div class="khz"><div class="pista"><i style="width:${pct}%"></i></div><b style="color:${k < minim ? "var(--err)" : "var(--ok)"}">${k.toFixed(1)}</b></div>`;
}
// nomes el numero, de color (a la taula de cancons, que l'espai es per als noms)
function khzNum(k, minim, path = "") {
  if (k == null) return `<span class="apagat" ${path ? `data-punt="num" data-khz-mira='${q(path)}'` : ""} title="${path ? "Mesurant fins on arriba el so..." : "Sense mirar"}">${path ? "···" : "–"}</span>`;
  return `<b class="khz-n ${k < minim ? "err" : "ok"}" title="El so arriba a ${k.toFixed(1).replace(".", ",")} kHz (el teu mínim és ${String(minim).replace(".", ",")})">${k.toFixed(1)}</b>`;
}
/* La qualitat en una paraula (el numero, en passar-hi el ratoli): bona = arriba al teu minim */
function khzPunt(k, minim, path = "") {
  if (k == null) return `<span class="q-punt apagat petit" ${path ? `data-punt="1" data-khz-mira='${q(path)}'` : ""}>${path ? "mirant..." : "sense mirar"}</span>`;
  const [cls, nom] = k >= minim ? ["ok", "Bona"] : k >= minim - 2 ? ["avis", "Justa"] : ["err", "Baixa"];
  return `<span class="q-punt ${cls}" title="El so arriba a ${k.toFixed(1).replace(".", ",")} kHz (el teu mínim és ${String(minim).replace(".", ",")})">${nom}</span>`;
}
// el numero i, a sota, la paraula (a Per triar)
function khzDada(k, minim, path = "") {
  if (k == null) return `<span class="apagat" ${path ? `data-punt="dada" data-khz-mira='${q(path)}'` : ""}><b>${path ? "···" : "–"}</b><small>kHz</small></span>`;
  const [cls, nom] = k >= minim ? ["ok", "bona"] : k >= minim - 2 ? ["avis", "justa"] : ["err", "baixa"];
  return `<span class="${cls}" title="Fins on arriba el so. El teu mínim és ${String(minim).replace(".", ",")} kHz"><b>${k.toFixed(1).replace(".", ",")}</b><small>kHz · ${nom}</small></span>`;
}
function barres(dades, max) {
  return `<div class="barres-h">${dades.map(([g, v]) => `<div class="b"><span title="${h(g)}">${h(g)}</span><div class="pista"><i style="width:${(v / max) * 100}%"></i></div><span>${num(v)}</span></div>`).join("")}</div>`;
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-play],[data-spotify],[data-espectre],[data-rebusca],[data-mp3tag],[data-mostra],[data-url],[data-copia],[data-cfg],[data-carpeta],[data-nomagrada],[data-remixa]");
  if (!b) return;
  e.stopPropagation();
  if (b.dataset.play) reprodueix(JSON.parse(b.dataset.play), b);
  else if (b.dataset.spotify) obreSpotify(JSON.parse(b.dataset.spotify));
  else if (b.dataset.nomagrada) noMagrada([JSON.parse(b.dataset.nomagrada)]);
  else if (b.dataset.remixa) buscaRemixos([JSON.parse(b.dataset.remixa)]);
  else if (b.dataset.rebusca) tornaABuscar([JSON.parse(b.dataset.rebusca)]);
  else if (b.dataset.espectre) mostraEspectre(JSON.parse(b.dataset.espectre));
  else if (b.dataset.mostra) api().mostra(JSON.parse(b.dataset.mostra));
  else if (b.dataset.url) api().obre_url(b.dataset.url);
  else if (b.dataset.cfg) mostra("config", b.dataset.cfg);
  else if (b.dataset.carpeta) api().obre_carpeta(b.dataset.carpeta);
  else if (b.dataset.copia !== undefined) { await navigator.clipboard.writeText(b.dataset.copia || b.textContent); toast("Copiat.", "ok"); }
  else if (b.dataset.mp3tag) { const r = await api().mp3tag([JSON.parse(b.dataset.mp3tag)]); if (!r.ok) toast(h(r.error), "err"); }
}, true);

/* ------------------------------------------------------------------ Spotify dins la finestra
   El boto d'Spotify fa sonar el TROS DE 30 S de la canco al reproductor de baix (el
   mateix de sempre: comenca sol, play/pausa, barra, volum), per comparar-la amb el
   fitxer. El programa el llegeix de la pagina publica del reproductor d'Spotify
   (api.spotify_tros). Al reproductor hi ha "Sencera al meu Spotify" (Premium) i "Obrir".
   Abans era una targeta amb l'iframe d'Spotify: no sonava sola i sovint no sonava. */
async function obreSpotify(t) {
  const clau = clauSp(t);
  if (S.spCarrega === clau) return;                    // ja hi va: un segon clic no ha de fer res
  if (S.spClau === clau && String(S.sonant || "").startsWith("spotify:")) { S.spCarrega = null; const a = audio(); a.paused ? sona("") : a.pause(); return; }
  S.spCarrega = clau;                                  // rodeta al boto; mentrestant, el que sonava segueix
  marcaSonant();
  let r = null;
  try { r = await api().spotify_tros(t.id || "", t.a || "", t.t || "", t.p || ""); } catch (e) { /* surt com a error, a sota */ }
  if (S.spCarrega !== clau) return;                    // mentrestant n'han demanat una altra
  S.spCarrega = null;
  if (!r || !r.id) {
    marcaSonant();
    const a = (r && r.artista) || t.a || "", ti = (r && r.titol) || t.t || "";
    return toast(`${h((r && r.error) || "Spotify no respon.")}${a || ti ? "<br><small>Clica aquí per buscar-la tu a Spotify</small>" : ""}`, "avis", a || ti ? () => api().obre_spotify("", a, ti) : null);
  }
  const titol = r.titol || t.t || "", artista = (r.artistes || []).join(", ") || t.a || "";
  if (!r.url) {
    marcaSonant();
    return toast(`${ico("spotify")} ${h(r.error || "Spotify no dona el tros de 30 s d'aquesta.")}<br><small>Clica aquí per obrir-la a l'app d'Spotify</small>`, "avis", () => api().obre_spotify(r.id));
  }
  S.spId = r.id; S.spClau = clau;
  S.cua = [];
  S.sonant = "spotify:" + r.id;
  modeSpotify(true);
  $("#reproductor").hidden = false;
  document.body.classList.add("amb-rp");
  $("#rp-titol").textContent = titol;
  $("#rp-artista").textContent = artista;
  $("#rp-cov").style.backgroundImage = r.caratula ? `url("${r.caratula}")` : "";
  $("#rp-khz").innerHTML = "";
  audio().src = r.url;
  $("#rp-sp-text").textContent = r.dubte ? "Potser no és la teva: " + r.dubte : "Tros de 30 s d'Spotify";
  $("#rp-sp").classList.toggle("dubte", !!r.dubte);
  sona("Spotify no m'ha deixat fer sonar el tros. Torna-ho a provar.");
  marcaSonant();
  pintaCua();
}
function modeSpotify(si) {
  if (!si) S.spClau = S.spCarrega = null;
  $("#reproductor").classList.toggle("spotify", si);
  $("#rp-sp").hidden = !si;
  $("#rp-sp-acc").hidden = !si;
  $("#rp-espectre").hidden = si;
}
async function sonaSencera() {
  if (!S.spId) return;
  const r = await api().spotify_sona(S.spId);
  if (r.ok) { if (!audio().paused) audio().pause(); return toast(`${ico("spotify")} Sonant al teu Spotify.`, "ok"); }
  const m = r.motiu || "";
  if (m === "permis") {
    if (await confirma("Cal un permís nou d'Spotify", "Per fer sonar cançons al teu Spotify, el programa necessita un permís que abans no demanava. S'obrirà el navegador un moment perquè l'acceptis.", "Donar el permís")) {
      const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" });
      if (teResultat(f)) sonaSencera();
    }
  } else if (m === "premium") toast("Per fer-la sonar des del programa cal Spotify Premium. Pots escoltar-ne el tros o obrir-la a Spotify.", "avis");
  else if (m === "cap") toast("No tenies l'Spotify obert enlloc: l'he obert amb la cançó. Dona-li al play allà, o torna a provar-ho ara.", "avis");
  else toast("No he pogut fer-la sonar: " + h(m), "err");
}

/* ------------------------------------------------------------------ tornar-la a buscar
   Ronda 12: l'estandard d'OPCIONS PER TRIAR (com les baixades). Cerques de mes concreta
   a mes simple i fins a 3 versions no pitjors que la teva; en tries una a Revisar i va
   al lloc de la teva amb les teves etiquetes. */
async function tornaABuscar(paths) {
  paths = [...new Set(paths.filter(Boolean))];
  if (!paths.length) return toast("Marca alguna cançó.", "avis");
  let vistes = 0;
  const e = await feina("millors", { paths, opcions: {}, _titol: paths.length === 1 ? "Tornant-la a buscar" : `Tornant a buscar ${paths.length} cançons` }, {
    enParcial: (acum) => {
      const n = (acum.per_triar || []).length;
      if (n !== vistes) { vistes = n; if (S.vista === "qualitat") pintaTriarQualitat(); if (S.vista === "noves") pintaTriarNoves(); }
    },
  });
  if (!teResultat(e)) return;
  if (S.vista === "qualitat") pintaTriarQualitat();
  if (S.vista === "noves") pintaTriarNoves();
  const n = (e.resultat.per_triar || []).length;
  toast(n ? `${n === 1 ? "1 cançó" : `${n} cançons`} amb opcions per triar. <small>Clica per veure-les</small>` : "No n'he trobat cap de millor ara mateix. Prova-ho al vespre: hi ha més gent connectada.",
    n ? "ok" : "avis", n ? () => mostra("noves") : null);
}

/* ------------------------------------------------------------------ noms tallats */
// Qualsevol text que no hi cap sencer ("..." o una casella massa curta) l'ensenya en passar-hi el ratoli
const esTallat = (x) => x.scrollWidth > x.clientWidth + 1 &&
  (x.matches("input:not([type]), input[type=text], input[type=search]") || getComputedStyle(x).textOverflow === "ellipsis");
document.addEventListener("mouseover", (ev) => {
  for (let x = ev.target, i = 0; x && x.matches && i < 4; x = x.parentElement, i++) {
    const tallat = esTallat(x);
    if (!tallat && x.dataset.sencer == null) continue;
    const dalt = x.parentElement && x.parentElement.closest("[title]");          // ja ho diu el de fora ("titol · artista")
    if (dalt && x.value == null && dalt.title.includes(x.innerText.trim())) return;
    if (x.dataset.sencer == null) x.dataset.sencer = x.getAttribute("title") || "";     // el que ja explicava, a sota
    const text = (x.value != null ? x.value : x.innerText).trim(), abans = x.dataset.sencer;
    x.title = !tallat || abans.includes(text) ? abans : text + (abans ? "\n" + abans : "");
    return;
  }
});

/* ------------------------------------------------------------------ navegacio */
const VISTES = {};
/* ON SOM (regla 71). Totes les pantalles son al menu, i cap mes: [nom, a dins de quina]. El mateix nom al
   menu, a la barra de dalt i a la Posada a punt. Una pantalla nova: aqui i a index.html. */
const LLOCS = {
  inici: ["Inici"], noves: ["Revisar"], moure: ["Biblioteca"],
  punt: ["Posada a punt", "moure"], noms: ["Noms", "moure"], qualitat: ["Qualitat", "moure"], duplicats: ["Duplicats", "moure"],
  generes: ["Gènere i energia", "moure"], etiquetes: ["Dades d'Spotify", "moure"], remixos: ["Remixos", "moure"],
  punxar: ["Punxar"], sets: ["Sets", "punxar"], triar: ["Triar cançons", "punxar"], mescles: ["Mescles", "punxar"], controls: ["Controls", "punxar"], practicar: ["Practicar", "punxar"],
  llistes: ["Llistes"], dj: ["DJ + gènere", "llistes"], cerca: ["Cerca"], festa: ["Festa"], activitat: ["Activitat"], config: ["Configuració"],
};
S.lloc = null;           // {v: vista, a: que en concret (la pestanya, la seccio, el text buscat), nom: si no es el de LLOCS}
S.enrere = [];           // d'on venim (amb l'alcada on erem), per al boto Enrere
const clauLloc = (l) => (l.v === "llistes" && l.a === "dj" ? "dj" : l.v);
const nomPantalla = (l) => l.nom || LLOCS[clauLloc(l)][0];
function anotaLloc(v, a = "", nom = "", torna = false) {
  if (S.lloc && !torna && (S.lloc.v !== v || S.lloc.a !== a)) { S.enrere.push({ ...S.lloc, y: vista().scrollTop }); S.enrere = S.enrere.slice(-40); }
  S.lloc = { v, a, nom };
  pintaLloc();
}
function pintaLloc() {
  const l = S.lloc, clau = clauLloc(l), pare = l.nom ? l.v : LLOCS[clau][1], de = S.enrere[S.enrere.length - 1];
  $("#lloc").innerHTML = `${pare ? `<button data-pare="${pare}" title="Anar a ${h(LLOCS[pare][0])}">${h(LLOCS[pare][0])}</button><i>›</i>` : ""}<h1>${h(nomPantalla(l))}</h1>`;
  if (pare) $("[data-pare]", $("#lloc")).onclick = () => mostra(pare);
  $("#b-enrere").disabled = !de;
  $("#b-enrere").title = de ? `Tornar a ${nomPantalla(de)} (Alt + ←)` : "";
  $$("#nav a").forEach((a) => {
    const seu = clauLloc({ v: a.dataset.v, a: a.dataset.a }), es = seu === clau;
    a.classList.toggle("actiu", es); a.classList.toggle("pare", !es && seu === pare);
    if (es) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    if (es) a.scrollIntoView({ block: "nearest" });
  });
}
function tornaEnrere() {
  const l = S.enrere.pop();
  if (!l) return;
  obreLloc(l);
  // la pantalla es pinta a trossos: es torna a l'alcada on erem quan ja hi cap
  const aqui = S.lloc;
  let n = 0;
  const baixa = () => { if (S.lloc !== aqui || vista().scrollTop) return; if (vista().scrollHeight - vista().clientHeight >= l.y) vista().scrollTop = l.y; else if (n++ < 40) setTimeout(baixa, 50); };
  if (l.y) baixa();
}
const obreLloc = (l) => obrePantalla(l.v, [l.v === "cerca" ? { text: l.a } : l.a], true);
const mostra = (nom, ...args) => obrePantalla(VISTES[nom] ? nom : "inici", args, false);
function obrePantalla(nom, args, torna) {
  const x = args[0];
  if (nom === "punxar") nom = "sets";                 // «Punxar» obre la primera de les seves
  pxAturaMotor();                                     // el simulador de les mescles calla en canviar de pantalla
  anotaLloc(nom, nom === "cerca" ? (x && x.text != null ? x.text : S.cercaMevaDe || "") : ["llistes", "config", "triar", "mescles"].includes(nom) ? x || "" : "", "", torna);
  S.vista = nom; S.taula = null; if (nom !== "cerca" && $("#cd-text") !== document.activeElement) { $("#cd-text").value = ""; $("#cd-treu").hidden = true; } vista().classList.remove("nomes-resultat");
  vista().scrollTop = 0;
  if (nom === "punt" && torna) args = [];            // tornar-hi no ha de tornar a comencar res
  VISTES[nom](...args);
}
$$("#nav a").forEach((a) => (a.onclick = (ev) => { ev.preventDefault(); mostra(a.dataset.v, ...(a.dataset.a ? [a.dataset.a] : [])); }));
$("#b-enrere").onclick = tornaEnrere;
document.addEventListener("keydown", (ev) => { if (ev.altKey && ev.key === "ArrowLeft" && $("#modal").hidden) { ev.preventDefault(); tornaEnrere(); } });
document.addEventListener("mouseup", (ev) => { if (ev.button === 3 && $("#modal").hidden) { ev.preventDefault(); tornaEnrere(); } });     // el boto "enrere" del ratoli
$(".act-obre").onclick = () => { if (S.feinaAct) S.actSel = S.feinaAct.id; mostra("activitat"); };
