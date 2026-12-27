/* Musica - moure.js
   Biblioteca: totes les cancons (2 Musica, i 1 Noves si vols) a la taula de taula.js, amb tots els
   botons a la dreta de cada fila; editar les etiquetes, i passar a la col.leccio les de 1 Noves que ja estan llestes.
   I arreglar els noms. (La vista es diu "moure" per dins: es la que abans era Moure.) */
"use strict";

/* ================================================================== BIBLIOTECA */
const CAMP_NOM = { titol: "títol", artista: "artista", energia: "energia", genere: "gènere", genere_llista: "gènere que no és de la teva llista", any: "any", caratula: "caràtula", qualitat: "qualitat" };
const pla = (s) => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();      // "beyonce" troba "Beyoncé"
const LLEGINT = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les carpetes...</div>`;
VISTES.moure = async () => {
  const n = S.ini.noms;
  vista().innerHTML = `<div class="cap"><div><h1>Biblioteca</h1><p>Corregeix el que vulguis a la mateixa fila. A la dreta tens tot el que pots fer amb cada cançó.</p></div>
      <div class="accions"><button class="btn prim" id="mv-punt" title="Miro tota la col·lecció i et dic què cal arreglar: qualitat, duplicats, noms, gèneres i dades que falten">${ico("estrella")}Posada a punt</button><button class="ico" id="mv-menu" data-menu-b title="Més coses" aria-haspopup="menu"><b class="punts3">···</b></button></div></div>
    <div id="mv-cont">${LLEGINT}</div>`;
  $("#mv-punt").onclick = () => mostra("punt", true);
  $("#mv-menu").onclick = (ev) => obreMenu(ev.currentTarget, [
    ["refresca", "Tornar a llegir les carpetes", () => { S.moure = null; $("#mv-cont").innerHTML = LLEGINT; carregaMoure(true); }],
    ["remix", "Buscar remixos de moltes cançons", () => mostra("remixos")],
    ["etiqueta", "Arreglar els noms", () => mostra("noms")],
    S.ini.programes.mp3tag && ["tag", `Obrir ${h(n.noves)} amb Mp3tag`, async () => { const r = await api().mp3tag([], "noves"); if (!r.ok) toast(h(r.error), "err"); }],
    ["config", "Configuració de Biblioteca", () => mostra("config", "moure")],
  ]);
  carregaMoure(!S.moure);
};
const esNova = (f) => f.lloc !== "coleccio";
// a quina fitxa del selector de carpetes correspon cada canco
const fitxaDe = (f) => (f.lloc === "altra" ? f.arrel : f.lloc);
// llegeix les carpetes (tambe ho fan servir els noms i la Posada a punt); torna true si ho te
async function llegeixMoure(forca) {
  if (!forca && S.moure) return true;
  estatCarpetes("bib", ["coleccio"]);
  const e = await feina("per_moure", { altres: S.carp.bib.altres, _titol: "Llegint les carpetes" });
  if (!teResultat(e)) { S.moureError = e; return false; }
  S.moure = e.resultat; S.moure.altres = [...S.carp.bib.altres]; S.moureEdits = {}; S.moureTriades = new Set(S.moure.files.filter((f) => esNova(f) && !f.falta.length).map((f) => f.path));
  actualitzaXips();
  return true;
}
async function carregaMoure(forca) {
  const be = await llegeixMoure(forca);
  if (S.vista !== "moure") return;
  if (be) pintaMoure(); else if ($("#mv-cont")) $("#mv-cont").innerHTML = noLlegida(S.moureError);
}

/* Els noms: "Artista - Títol" i "Artista - Títol (REMIX de qui)", igual al fitxer i a l'etiqueta (noms.py) */
VISTES.noms = async () => {
  vista().innerHTML = capEina("Els noms", `Les cançons queden com a <b>Artista - Títol</b> i els remixos com a <b>Artista - Títol (REMIX de qui)</b>, perquè surtin al costat de l'original al PC i al rekordbox. A les versions llargues els poso <b>Extended</b> al Comentari: al rekordbox, columna <i>Comments</i>.`) + `<div id="nm-cont">${LLEGINT}</div>`;
  const be = await llegeixMoure(false);
  if (S.vista !== "noms") return;
  if (!be) { $("#nm-cont").innerHTML = noLlegida(S.moureError); return; }
  S.noms = { triats: new Set(S.moure.noms.map((x) => x.path)), fitxers: false, max: 200 };
  pintaNoms();
};
// les de 2 Música que ja tenen bé l'etiqueta (només en queda el nom del fitxer, que és opcional) no compten
function nomsPerFer() {
  if (!S.moure) return null;
  const col = new Set(S.moure.files.filter((f) => f.lloc === "coleccio").map((f) => f.path));
  return (S.moure.noms || []).filter((x) => !col.has(x.path) || x.titol || x.artista || x.llarga).length;
}
function pintaNoms() {
  const N = S.noms, tots = S.moure.noms, n = S.ini.noms;
  const deCol = new Set(S.moure.files.filter((f) => f.lloc === "coleccio").map((f) => f.path));
  const noves = tots.filter((x) => !deCol.has(x.path)), col = tots.filter((x) => deCol.has(x.path));
  const triats = (l) => l.filter((x) => N.triats.has(x.path));
  // a 2 Música, si no es canvia el fitxer, les que ja tenen bé l'etiqueta no tenen res a fer
  const hiFa = (x) => !deCol.has(x.path) || N.fitxers || x.titol || x.artista || x.llarga;
  const fila = (x) => {
    const fitxer = !x.nom_igual && (!deCol.has(x.path) || N.fitxers), ara = [x.abans_artista, x.abans_titol].filter(Boolean).join(" - ");
    return `<tr class="${hiFa(x) ? "" : "apagat"}"><td style="width:30px"><input type="checkbox" data-nom='${q(x.path)}' ${N.triats.has(x.path) ? "checked" : ""}></td>
      <td><div class="apagat petit">${h(fitxer || !ara ? x.nom : ara)}</div><b>${h(fitxer ? x.nou : x.nou.replace(/\.\w+$/, ""))}</b></td>
      <td>${fitxer ? `<span class="etiqueta">fitxer</span> ` : ""}${x.titol || x.artista ? `<span class="etiqueta lila">etiqueta</span> ` : ""}${x.llarga ? `<span class="etiqueta ok" title="Li poso «Extended» al Comentari">extended</span>` : ""}</td>
      <td class="acc">${botonsFitxer(x.path, { track: { artista: x.abans_artista, titol: x.abans_titol }, carpeta: false })}</td></tr>`;
  };
  const taula = (l) => `<table class="taula"><tbody>${l.slice(0, N.max).map(fila).join("")}</tbody></table>${l.length > N.max ? `<button class="btn petit mt" data-mes>Mostra'n més (${num(l.length - N.max)})</button>` : ""}`;
  const quants = () => triats(tots).filter(hiFa).length;
  if (!tots.length) { $("#nm-cont").innerHTML = `<div class="targeta buit-gran">${ico("check")}<div><b>Tots els noms estan bé.</b></div></div>`; return; }
  $("#nm-cont").innerHTML = `
    <div class="fila mb">${botonsMarca("noms")}</div>
    ${noves.length ? `<div class="targeta mb"><h3>${h(n.noves)} <span class="apagat petit">${num(noves.length)}</span></h3>${taula(noves)}</div>` : ""}
    ${col.length ? `<div class="targeta mb"><h3>${h(n.coleccio)} <span class="apagat petit">${num(col.length)}</span></h3>
      <label class="fila"><input type="checkbox" id="nm-fitxers" ${N.fitxers ? "checked" : ""}> Canviar també el nom dels fitxers</label>
      <div class="${N.fitxers ? "avis-caixa" : "info-caixa"} mt mb petit">${N.fitxers
        ? `<b>Compte:</b> el rekordbox busca cada cançó pel nom del fitxer. De les que reanomenis et dirà que no les troba i les hauràs de tornar a localitzar allà (<i>Relocate</i>) per no perdre'n els <i>hot cues</i>. Tanca'l abans.`
        : `Només es canvia l'etiqueta, que és el que ensenya el rekordbox: no perds res. Després, allà, selecciona-les i fes <i>Reload Tag</i>.`}</div>${taula(col)}</div>` : ""}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)">${num(quants())}</b> marcades. Es pot desfer des de Dades d'Spotify.</span><span class="espai"></span>
      <button class="btn prim gran" id="nm-aplica" ${quants() ? "" : "disabled"}>${ico("check")}Arreglar els noms</button></div>`;
  $$("[data-mes]").forEach((b) => (b.onclick = () => { N.max += 500; pintaNoms(); }));
  if ($("#nm-fitxers")) $("#nm-fitxers").onchange = (e) => { N.fitxers = e.target.checked; pintaNoms(); };
  $$("input[data-nom]").forEach((x) => (x.onchange = () => { const p = JSON.parse(x.dataset.nom); x.checked ? N.triats.add(p) : N.triats.delete(p); pintaNoms(); }));
  lligaMarca("noms", () => tots.map((x) => x.path), N.triats, pintaNoms);
  $("#nm-aplica").onclick = async () => {
    const canvis = triats(tots).filter(hiFa).map((x) => ({ path: x.path, fitxer: !deCol.has(x.path) || N.fitxers }));
    if (N.fitxers && triats(col).length && !(await confirma("Canviar el nom dels fitxers", `De les de <b>${h(n.coleccio)}</b> que reanomeni, el rekordbox et dirà que no les troba i les hauràs de tornar a localitzar allà. Ho faig igualment?`, "Canviar-los"))) return;
    deixaAnar(canvis.map((x) => x.path));
    const e = await feina("noms_aplica", { canvis, _titol: `Arreglant ${canvis.length} noms` });
    if (!teResultat(e)) return;
    const r = e.resultat;
    avisFet(`${num(r.fets.length)} noms arreglats.${r.no.length ? ` ${num(r.no.length)} no s'han pogut: són al report.` : ""}`);
    const b = await api().estat_inicial(); S.ini.backup = b.backup;
    S.tauler = null;
    S.moure = null;
    if (S.vista === "noms") VISTES.noms();
  };
}
/* ------------------------------------------------------------------ la taula */
const valMoure = (f, c) => (S.moureEdits[f.path] && c in S.moureEdits[f.path] ? S.moureEdits[f.path][c] : f[c]) ?? "";
function posaMoure(p, c, v) {
  const E = S.moureEdits, f = S.moure.files.find((y) => y.path === p);
  E[p] = E[p] || {};
  if (v === (f[c] || "")) delete E[p][c]; else E[p][c] = v;
  if (!Object.keys(E[p]).length) delete E[p];
}
function estatMoure(f, diverses) {
  const e = [];
  if (diverses) e.push(`<span class="etiqueta ${esNova(f) ? "" : "ok"}">${h(nomLloc(f))}</span>`);
  if (f.falta.length) e.push(etiquetaFalta(f.falta));
  else if (esNova(f)) e.push(`<span class="etiqueta ok">llesta</span>`);
  if (f.carpeta && f.carpeta !== "." && !(diverses && f.lloc === "remixos" && f.carpeta === S.ini.noms.remixos)) e.push(`<span class="etiqueta lila">${h(f.carpeta)}</span>`);
  if (f.llarga) e.push(`<span class="etiqueta" title="Versió llarga, amb entrada i sortida per barrejar">extended</span>`);
  return e.join(" ");
}
function pintaMoure() {
  if (!$("#mv-cont") || !S.moure || escrivint(pintaMoure)) return;
  const M = S.moure, E = S.moureEdits, sel = new Set(carpetesTriades("bib")), obl = new Set(M.obligatoris);
  const delLloc = M.files.filter((f) => sel.has(fitxaDe(f))), noves = delLloc.filter(esNova);
  const filtre = noves.length ? S.moureFiltre : "totes", txt = pla(S.moureText), diverses = new Set(delLloc.map(fitxaDe)).size > 1;
  const comptes = {};
  M.files.forEach((f) => { comptes[fitxaDe(f)] = (comptes[fitxaDe(f)] || 0) + 1; });
  const T = {
    clau: "moure", cont: "#mv-cont", ordre: "moureOrdre", minim: M.khz_minim, generes: M.generes,
    val: valMoure, est: (f, c) => (E[f.path] && c in E[f.path] ? "canviat" : obl.has(c) && !valMoure(f, c) ? "cal" : ""),
    marcada: (f) => S.moureTriades.has(f.path), marca: (p, si) => (si ? S.moureTriades.add(p) : S.moureTriades.delete(p)), posa: posaMoure,
    estat: (f) => estatMoure(f, diverses), pinta: pintaMoure, canvi: peuMoure, mes: () => { S.moureMax += 500; pintaMoure(); }, avisPosat: "Recorda «Desar els canvis».",
  };
  T.totes = ordenaFiles(T, delLloc.filter((f) => (!esNova(f) || filtre === "totes" || (filtre === "llestes" ? !f.falta.length : f.falta.length)) &&
    (!txt || pla(`${f.artista} ${f.titol} ${f.nom} ${f.genere} ${f.llarga ? "extended" : ""}`).includes(txt))));
  T.files = T.totes.slice(0, S.moureMax);
  const nLlestes = noves.filter((f) => !f.falta.length).length, rep = M.repetits || [];
  pintaTaula(T, `
    ${rep.length ? `<div class="avis-caixa mb fila"><div><b>${rep.length === 1 ? "1 cançó té" : `${num(rep.length)} cançons tenen`} «(2)» al nom</b> (un error de la versió d'abans en moure-les). Ho arreglo: els torno el nom de sempre i, si n'hi ha dues de iguals, em quedo la de més qualitat i l'altra va a la paperera de Windows.</div><span class="espai"></span><button class="btn prim" id="mv-noms">Treure els «(2)»</button></div>` : ""}
    <div class="fila mb"><div class="barra-carpetes">${triaCarpetes("bib", ["coleccio"], comptes)}</div></div>
    <div class="fila mb">${noves.length ? `<div class="segment">${[["totes", "Totes"], ["completar", `Per completar (${num(noves.length - nLlestes)})`], ["llestes", `Llestes (${num(nLlestes)})`]].map(([v, t]) => `<button class="${filtre === v ? "on" : ""}" data-f="${v}">${t}</button>`).join("")}</div>` : ""}
      <input type="text" id="mv-text" placeholder="Busca per artista, títol o gènere" value="${h(S.moureText)}" style="flex:1;min-width:130px"><span class="apagat petit">${num(T.totes.length)} ${T.totes.length === 1 ? "cançó" : "cançons"}</span></div>
    ${htmlMarcades()}${htmlTaula(T)}
    <div class="barra-accio" id="mv-barra"><span class="suau" id="mv-peu"></span><span class="espai"></span>
      <button class="btn" id="mv-desfes">No els desis</button><button class="btn prim gran" id="mv-desa"></button><button class="btn prim gran" id="mv-mou"></button></div>`);
  $$("[data-f]").forEach((b) => (b.onclick = () => { S.moureFiltre = b.dataset.f; pintaMoure(); }));
  if ($("#mv-noms")) $("#mv-noms").onclick = async () => {
    const iguals = rep.filter((x) => x.existeix).length;
    if (!(await confirma("Treure els «(2)»", `${num(rep.length - iguals)} es reanomenaran (sense el «(2)»).${iguals ? ` ${num(iguals)} tenen al costat la mateixa cançó amb el nom bo: em quedo la de més qualitat i l'altra va a la paperera de Windows.` : ""} Tanca el rekordbox abans.`, "Treure'ls"))) return;
    const e = await feina("neteja_noms", { paths: rep.map((x) => x.path), _titol: "Traient els (2) dels noms" });
    if (teResultat(e)) { toast(`${num(e.resultat.fets.length)} noms arreglats${e.resultat.paperera.length ? `, ${num(e.resultat.paperera.length)} repetides a la paperera` : ""}.`, "ok"); carregaMoure(true); }
  };
  // canviar de carpetes: si n'hi ha alguna d'externa que encara no s'ha llegit, es torna a llegir
  lligaTriaCarpetes("bib", () => {
    S.moureMax = 300;
    const llegides = new Set(S.moure.files.filter((f) => f.lloc === "altra").map((f) => f.arrel).concat(S.moure.altres || []));
    if (S.carp.bib.altres.some((a) => !llegides.has(a))) carregaMoure(true); else pintaMoure();
  });
  $("#mv-text").oninput = (e) => { S.moureText = e.target.value; clearTimeout(S._mt); S._mt = setTimeout(() => { S.moureMax = 300; pintaMoure(); }, 250); };
  $("#mv-desa").onclick = desaMoure;
  $("#mv-desfes").onclick = () => { S.moureEdits = {}; pintaMoure(); };
  $("#mv-mou").onclick = async () => {
    const llestes = perMoure().map((f) => f.path);
    if (!(await confirma("Passar a la col·lecció", `Passaré <b>${num(llestes.length)}</b> cançons a <b>${h(S.ini.carpetes.coleccio)}</b>${S.ini.config.rekordbox.activa ? " i actualitzaré el rekordbox.xml" : ""}.`, "Passar-les"))) return;
    deixaAnar(llestes);        // si n'hi ha una sonant, que no la tingui agafada en moure-la
    const e = await feina("moure", { paths: llestes, _titol: `Movent ${llestes.length} cançons` });
    if (teResultat(e)) { toast(`${e.resultat.moguts} cançons a la col·lecció.${e.resultat.rekordbox ? " rekordbox.xml actualitzat." : ""}`, "ok"); S.tauler = null; S.nov = null; carregaMoure(true); }
  };
}
const perMoure = () => marcadesDe(S.taula).filter((f) => esNova(f) && !f.falta.length);
/* La barra de baix nomes surt si hi ha alguna cosa per fer: primer, desar; despres, passar-les */
function peuMoure() {
  const nE = Object.keys(S.moureEdits).length, nM = nE ? 0 : perMoure().length;
  $("#mv-barra").hidden = !nE && !nM;
  $("#mv-desa").hidden = $("#mv-desfes").hidden = !nE; $("#mv-mou").hidden = !nM;
  $("#mv-peu").textContent = nE ? `Has canviat ${nE === 1 ? "1 cançó" : `${num(nE)} cançons`}` : "";
  $("#mv-desa").innerHTML = `${ico("check")}Desar els canvis (${num(nE)})`;
  $("#mv-mou").innerHTML = `${ico("moure")}Passar ${num(nM)} a la col·lecció`;
}
async function desaMoure() {
  const canvis = Object.entries(S.moureEdits).map(([path, c]) => ({ path, ...c }));
  if (!canvis.length) return;
  const r = await api().desa_etiquetes(canvis);
  if (canvis.some((c) => esNova(S.moure.files.find((f) => f.path === c.path) || {}))) S.nov = null;       // Revisar les ha de tornar a llegir
  if (r.errors && r.errors.length) toast("No s'han pogut desar: " + h(r.errors.join("; ")), "err");
  const nous = Object.fromEntries(r.files.map((f) => [f.path, f]));
  S.moure.files = S.moure.files.map((f) => nous[f.path] || f);
  S.moure.generes = [...new Set([...S.moure.generes, ...r.files.map((f) => f.genere).filter(Boolean)])].sort();
  S.moureEdits = Object.fromEntries(Object.entries(S.moureEdits).filter(([p]) => !nous[p]));        // les que han fallat no es perden
  S.genEstat = null; S.tauler = null;
  // el gènere d'una de 2 Música decideix a quina llista DJ va: el rekordbox.xml i Spotify, al dia
  const ambGenere = canvis.filter((c) => "genere" in c && nous[c.path] && !esNova(nous[c.path])).map((c) => c.path);
  if (ambGenere.length) feina("generes_al_dia", { paths: ambGenere, _titol: "Posant al dia el rekordbox i les llistes DJ" });
  r.files.forEach((f) => { if (esNova(f) && !f.falta.length) S.moureTriades.add(f.path); });
  toast(`${r.files.length} cançons desades.`, "ok");
  actualitzaXips();
  if (S.vista === "moure") pintaMoure();
}
