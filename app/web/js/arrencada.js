/* Musica - arrencada.js
   Xips del menu, missatges d'altres instancies i arrencada. S'ha de carregar l'ULTIM. */
"use strict";

/* ------------------------------------------------------------------ xips i novetats */
function actualitzaXips() {
  $("#xip-config").hidden = !(S.ini.falta && S.ini.falta.length);
  const n = perRevisar();
  $("#xip-noves").hidden = !n; $("#xip-noves").textContent = num(n);
  const tr = (S.tretes || []).length;
  $("#xip-llistes").hidden = !tr; $("#xip-llistes").textContent = num(tr);
  xipsPunt();
}
/* Les que has tret de les llistes d'Spotify i encara tens (regla 74): Inici i el menú ho diuen, i es decideix a Llistes */
async function miraTretes() {
  S.tretes = await api().tretes();
  actualitzaXips();
  if (S.vista === "llistes") pintaTretes();
  return S.tretes.length;
}
// tot el que espera que decideixis: les noves i les que tens per triar (Inici, el menu i Revisar diuen el mateix)
function perRevisar() {
  if (S.nov && (!S.nov.buscant || S.nov.files.length)) S.nNoves = S.nov.files.length;
  else if (S.tauler) S.nNoves = (S.tauler.n_pendents || 0) + (S.tauler.n_llestes || 0);
  return (S.nNoves || 0) + (S.nTriar || 0);
}
async function refrescaPendents() {
  S.nTriar = await api().n_per_triar();
  actualitzaXips();
  if (S.tauler || S.refrescant || !(S.ini.carpetes.base || S.ini.carpetes.coleccio)) return;
  S.refrescant = true;
  const e = await feina("tauler", {}, { silenci: true });
  S.refrescant = false;
  if (teResultat(e)) posaTauler(e.resultat);
}
function posaTauler(t) { S.tauler = t; if (t.rekordbox) S.ini.rekordbox = t.rekordbox; actualitzaXips(); }
/* Les cançons que Spotify no va deixar buscar (massa consultes): quan torna a deixar, es continua sol */
async function continuaDJ() {
  if ((S.dj && S.dj.buscant) || !(await api().dj_toca())) return;
  const e = await feina("dj_continua", {}, { silenci: true });
  if (!teResultat(e) || !(e.resultat.trobades || e.resultat.dubtes)) return;
  const r = e.resultat, obre = () => mostra("llistes", "dj");
  toast(`He trobat a Spotify ${num(r.trobades)} de les cançons que faltaven${r.al_dia ? " i ja són a les teves llistes DJ" : ""}.${r.dubtes ? ` ${num(r.dubtes)} per confirmar.` : ""}`, "ok", obre);
  if (S.dj && !S.dj.buscant) { S.dj = null; if (S.lloc.v === "llistes" && S.lloc.a === "dj") obre(); }
}
async function bucleNovetats() {
  for (let n = 1; ; n++) {
    await dorm(1500);
    if (n % 40 === 10) continuaDJ().catch(() => 0);
    try {
      const n = await api().novetats();
      for (const m of n.missatges) if (m.tipus === "auto") { toast("Ha arribat l'hora de la baixada programada."); autoDesDeFinestra(); }
      sincronitzaCua();
      const f = await api().feina_actual();
      const festa = !!(f && f.tipus === "festa" && f.estat === "corrent");
      $("#xip-festa").hidden = !festa;
    } catch (e) { /* la finestra s'està tancant */ }
  }
}
// la mateixa feina que el botó «Posa'm al dia» d'Inici: mirar les llistes i baixar el que falta
async function autoDesDeFinestra() {
  S.ini.config = (await api().estat_inicial()).config;
  if (!S.ini.config.llistes.seleccionades.length) return;
  acabaAlDia(await feina("al_dia", { soundcloud: S.ini.config.programada.inclou_soundcloud, _titol: "Baixada programada" }));
}
async function posaAlDia() {           // es veu a la mateixa targeta d'Inici; en acabar, a Revisar
  const b = $("#b-aldia");
  if (b) b.disabled = true;
  const e = await feina("al_dia", { _titol: "Posant-me al dia" });
  if (!e && b) b.disabled = false;
  if (acabaAlDia(e) && (S.vista === "inici" || (S.vista === "activitat" && S.actSel === e.id))) mostra("noves");
}
// torna true si hi ha res per revisar
function acabaAlDia(e) {
  if (!teResultat(e)) return false;
  const r = e.resultat, n = (r.fets || []).length, t = (r.per_triar || []).length;
  S.tauler = null; S.comparacio = null; S.nov = null; S.moure = null;
  miraTretes().then((k) => { if (k && S.vista !== "inici") toast(`Has tret ${k === 1 ? "1 cançó" : `${num(k)} cançons`} de les teves llistes d'Spotify. ${k === 1 ? "L'elimino" : "Les elimino"} també del PC?`, "avis", () => mostra("llistes")); });
  (r.no_llegides || []).forEach((l) => toast(`No he pogut llegir la llista <b>${h(l.nom)}</b>: ${h(l.error)}`, "avis"));
  if (e.estat !== "fet") return false;
  if (!n && !t) { toast((r.fallats || []).length ? `Cap de les ${num(r.fallats.length)} que falten no s'ha trobat ara. Torna-ho a provar al vespre.` : (r.no_llegides || []).length ? "De les llistes que he pogut llegir, no falta res." : "Ja ho tens tot: no falta res de les teves llistes.", "ok"); return false; }
  toast(`<b>Fet!</b> ${num(n)} cançons noves${t ? ` i ${num(t)} per triar` : ""}. Ara revisa-les i passa-les a ${h(S.ini.noms.coleccio)}.`, "ok", () => mostra("noves"));
  return true;
}

/* ------------------------------------------------------------------ inici */
async function arrenca() {
  S.ini = await api().estat_inicial();
  const v = S.ini.versio;
  $("#versio").innerHTML = v.commit ? `Versió ${h(v.commit)} · ${h(v.data)}` : "";
  lligaReproductor();
  lligaWidget();
  lligaBuscador();
  actualitzaXips();
  mostra("inici");
  if (S.ini.falta.includes("carpeta_musica") && !S.ini.importat) assistent();
  // una feina que ja corria (la baixada programada, o la finestra que s'ha tornat a carregar): es
  // veu a Activitat i al menú com si l'haguessis començat aquí
  const ja = S.ini.feina;
  if (ja && ja.estat === "corrent" && !S.feines[ja.id]) {
    toast(`Hi ha una feina en marxa: <b>${h(ja.titol)}</b>`, "", () => { S.actSel = ja.id; mostra("activitat"); });
    segueixFeina({ id: ja.id, titol: ja.titol }, ja.tipus, { _titol: ja.titol }).then((e) => { if (ja.tipus === "al_dia") acabaAlDia(e); });
  }
  bucleNovetats();
  miraTretes();
  if (S.ini.config.energia_per_migrar) migraEnergia();
  if ((S.ini.config.actualitzacions || {}).en_obrir !== false) setTimeout(miraActualitzacions, 4000);
}

/* Ronda 12: l'energia passa de +0..+4 a +1..+5. Una sola vegada, en segon pla. */
async function migraEnergia() {
  toast("Passo l'energia de les teves cançons de +0..+4 a +1..+5 (una sola vegada). Ho pots seguir a Activitat.");
  const e = await feina("migra_energia", { _titol: "Passant l'energia de +0..+4 a +1..+5" });
  if (teResultat(e)) {
    S.ini.config.energia_per_migrar = false;
    const r = e.resultat || {};
    if (r.canviades) toast(`Energia passada a +1..+5 a ${num(r.canviades)} cançons. Al rekordbox: selecciona-les i fes «Reload Tag».`, "ok");
  }
}

/* En obrir: si hi ha una versio nova a GitHub, pregunta si s'instal.la (es tria a Configuracio > Programa). */
async function miraActualitzacions() {
  const r = await api().comprova_actualitzacio();
  if (!r || !r.pendents) return;
  const canvis = await api().novetats_versio();
  const n = r.pendents;
  const m = modal(`<h2>Hi ha una versió nova</h2><p class="suau">${n === 1 ? "Hi ha 1 canvi nou" : `Hi ha ${n} canvis nous`} a GitHub:</p>
    ${canvis.length ? `<ul class="canvis-nous">${canvis.map((x) => `<li>${h(x)}</li>`).join("")}</ul>` : ""}
    <p class="apagat petit">Tancaré la finestra, baixaré la versió nova i el tornaré a obrir. La teva configuració no es toca.${S.feinaAct && S.feinaAct.estat === "corrent" ? " <b>Ara hi ha una feina en marxa:</b> et preguntaré si l'aturo (el que ja s'ha fet es queda)." : ""}</p>
    <div class="fila dreta mt2"><button class="btn fantasma" id="ac-no">Més tard</button><button class="btn prim" id="ac-si">${ico("refresca")}Actualitzar ara</button></div>`, { tanca: true });
  $("#ac-no", m).onclick = tancaModal;
  $("#ac-si", m).onclick = async () => { tancaModal(); await actualitza(true); };
}

if (window.pywebview && window.pywebview.api) arrenca();
else window.addEventListener("pywebviewready", arrenca);
