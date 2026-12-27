/* Musica - moure.js
   Biblioteca: totes les cancons (1 Noves, Remixos i 2 Musica), editor d'etiquetes,
   comparar amb Spotify i moure a la col.leccio les de 1 Noves que ja estan llestes.
   (La vista es diu "moure" per dins: es la que abans era Moure.) */
"use strict";

/* ================================================================== MOURE */
const CAMP_NOM = { titol: "títol", artista: "artista", energia: "energia", genere: "gènere", genere_llista: "gènere que no és de la teva llista", any: "any", caratula: "caràtula", qualitat: "qualitat" };
VISTES.moure = async () => {
  const n = S.ini.noms;
  vista().innerHTML = capEina("Biblioteca", `Totes les teves cançons. Escolta-les (també a Spotify, per veure que és la mateixa), corregeix-ne les etiquetes aquí mateix i mou a <b>${h(n.coleccio)}</b> les de <b>${h(n.noves)}</b> que ja estan llestes.`, "moure",
    `<span id="mv-noms-c"></span>${S.ini.programes.mp3tag ? `<button class="btn" id="mv-mp3tag">${ico("tag")}${h(n.noves)} a Mp3tag</button>` : ""}<button class="btn" id="mv-recarrega">${ico("refresca")}Tornar a llegir</button>`) +
    `<div id="mv-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les carpetes...</div></div>`;
  $("#mv-recarrega").onclick = () => carregaMoure(true);
  if ($("#mv-mp3tag")) $("#mv-mp3tag").onclick = async () => { const r = await api().mp3tag([], "noves"); if (!r.ok) toast(h(r.error), "err"); };
  carregaMoure(!S.moure);
};
const esNova = (f) => f.lloc !== "coleccio";
// a quina fitxa del selector de carpetes correspon cada canco
const fitxaDe = (f) => (f.lloc === "altra" ? f.arrel : f.lloc);
async function carregaMoure(forca) {
  if (forca || !S.moure) {
    estatCarpetes("bib", ["noves", "remixos"]);
    const e = await feina("per_moure", { altres: S.carp.bib.altres, _titol: "Llegint les carpetes" });
    if (!teResultat(e)) { $("#mv-cont") && ($("#mv-cont").innerHTML = noLlegida(e)); return; }
    S.moure = e.resultat; S.moure.altres = [...S.carp.bib.altres]; S.moureEdits = {}; S.moureTriades = new Set(S.moure.files.filter((f) => esNova(f) && !f.falta.length).map((f) => f.path));
    actualitzaXips();
  }
  if (S.vista === "moure") pintaMoure();
}
/* Els noms: "Artista - Títol" i "Artista - Títol (REMIX de qui)", igual al fitxer i a l'etiqueta (noms.py) */
function botoNoms() {
  const tots = S.moure.noms || [], c = $("#mv-noms-c");
  if (!c) return;
  // les de 2 Música que ja tenen bé l'etiqueta (només en queda el nom del fitxer, que és opcional) no compten
  const col = new Set(S.moure.files.filter((f) => f.lloc === "coleccio").map((f) => f.path)), n = tots.filter((x) => !col.has(x.path) || x.titol || x.artista || x.llarga).length;
  c.innerHTML = tots.length ? `<button class="btn" id="mv-arregla" title="Treure dels noms «Remastered», «Radio Edit», els BPM...">${ico("tag")}Arreglar els noms${n ? ` (${num(n)})` : ""}</button>` : "";
  if (tots.length) $("#mv-arregla").onclick = () => { S.noms = { triats: new Set(S.moure.noms.map((x) => x.path)), fitxers: false, max: 200 }; pintaNoms(); };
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
  $("#mv-cont").innerHTML = `
    <div class="fila mb"><button class="btn" id="nm-torna">‹ Biblioteca</button><span class="suau">Les cançons queden com a <b>Artista - Títol</b> i els remixos com a <b>Artista - Títol (REMIX de qui)</b>, perquè surtin al costat de l'original al PC i al rekordbox. A les versions llargues els poso <b>Extended</b> al Comentari: al rekordbox, columna <i>Comments</i>.</span></div>
    <div class="fila mb">${botonsMarca("noms")}</div>
    ${noves.length ? `<div class="targeta mb"><h3>${h(n.noves)} <span class="apagat petit">${num(noves.length)}</span></h3>${taula(noves)}</div>` : ""}
    ${col.length ? `<div class="targeta mb"><h3>${h(n.coleccio)} <span class="apagat petit">${num(col.length)}</span></h3>
      <label class="fila"><input type="checkbox" id="nm-fitxers" ${N.fitxers ? "checked" : ""}> Canviar també el nom dels fitxers</label>
      <div class="${N.fitxers ? "avis-caixa" : "info-caixa"} mt mb petit">${N.fitxers
        ? `<b>Compte:</b> el rekordbox busca cada cançó pel nom del fitxer. De les que reanomenis et dirà que no les troba i les hauràs de tornar a localitzar allà (<i>Relocate</i>) per no perdre'n els <i>hot cues</i>. Tanca'l abans.`
        : `Només es canvia l'etiqueta, que és el que ensenya el rekordbox: no perds res. Després, allà, selecciona-les i fes <i>Reload Tag</i>.`}</div>${taula(col)}</div>` : ""}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)">${num(quants())}</b> marcades. Es pot desfer des de Dades d'Spotify.</span><span class="espai"></span>
      <button class="btn prim gran" id="nm-aplica" ${quants() ? "" : "disabled"}>${ico("check")}Arreglar els noms</button></div>`;
  $("#nm-torna").onclick = pintaMoure;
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
    carregaMoure(true);
  };
}
function pintaMoure() {
  botoNoms();
  const M = S.moure, E = S.moureEdits;
  const val = (f, c) => (E[f.path] && c in E[f.path] ? E[f.path][c] : f[c]) ?? "";
  const filtre = S.moureFiltre, txt = S.moureText.toLowerCase();
  const sel = new Set(carpetesTriades("bib"));
  const noves = M.files.filter((f) => esNova(f) && sel.has(fitxaDe(f)));
  const delLloc = M.files.filter((f) => sel.has(fitxaDe(f)));
  const ambNoves = noves.length > 0, diverses = new Set(delLloc.map(fitxaDe)).size > 1;
  const comptes = {};
  M.files.forEach((f) => { comptes[fitxaDe(f)] = (comptes[fitxaDe(f)] || 0) + 1; });
  const totes = delLloc.filter((f) => (!esNova(f) || filtre === "totes" || (filtre === "llestes" ? !f.falta.length : f.falta.length)) &&
    (!txt || `${f.artista} ${f.titol} ${f.nom} ${f.genere} ${f.llarga ? "extended" : ""}`.toLowerCase().includes(txt)));
  // ordenar clicant la capcalera (un altre clic, al reves)
  const O = S.moureOrdre;
  if (O) {
    const clau = { titol: (f) => val(f, "titol").toLowerCase(), artista: (f) => val(f, "artista").toLowerCase(), energia: (f) => val(f, "energia") || "~",
      genere: (f) => (val(f, "genere") || "~").toLowerCase(), any: (f) => val(f, "any") || "9999", khz: (f) => (f.khz == null ? 99 : f.khz), estat: (f) => f.falta.length }[O.col];
    totes.sort((a, b) => { const x = clau(a), y = clau(b); return (x < y ? -1 : x > y ? 1 : 0) * O.dir; });
  }
  const files = totes.slice(0, S.moureMax);
  const nLlestes = noves.filter((f) => !f.falta.length).length;
  const nEdits = Object.keys(E).length;
  const obl = new Set(M.obligatoris);
  const inp = (f, c, ample, extra = "") => `<input class="ed ${E[f.path] && c in E[f.path] ? "canviat" : ""} ${obl.has(c) && !val(f, c) ? "buit" : ""}" data-p='${q(f.path)}' data-c="${c}" value="${h(val(f, c))}" style="min-width:${ample}px" ${extra}>`;
  const rep = M.repetits || [];
  $("#mv-cont").innerHTML = `
    ${rep.length ? `<div class="avis-caixa mb fila"><div><b>${num(rep.length)} cançons tenen «(2)» al nom</b> (un error de la versió d'abans en moure-les). Ho arreglo: els torno el nom de sempre i, si n'hi ha dues de iguals, em quedo la de més qualitat i l'altra va a la paperera de Windows.</div><span class="espai"></span><button class="btn prim" id="mv-noms">Treure els «(2)»</button></div>` : ""}
    <div class="targeta mb barra-carpetes"><span class="suau">Carpetes:</span>${triaCarpetes("bib", ["noves", "remixos"], comptes)}</div>
    <div class="fila mb">
      ${ambNoves ? `<div class="segment">${[["totes", "Totes"], ["completar", `Per completar (${noves.length - nLlestes})`], ["llestes", `Llestes (${nLlestes})`]].map(([v, t]) => `<button class="${filtre === v ? "on" : ""}" data-f="${v}">${t}</button>`).join("")}</div>` : ""}
      <input type="text" id="mv-text" placeholder="Busca per artista, títol o gènere" value="${h(S.moureText)}" style="flex:1;min-width:130px">
      ${botonsMarca("moure")}</div>
    <div class="massiu mb"><span class="suau">A les marcades, posa:</span>
      <select id="mv-en"><option value="">energia...</option>${ENERGIES.map((x) => `<option>${x}</option>`).join("")}</select>
      <input type="text" id="mv-gen" list="generes" placeholder="gènere..." style="width:170px">
      <input type="text" id="mv-any" placeholder="any..." style="width:80px">
      <button class="btn" id="mv-aplica">Posar-ho</button><span class="espai"></span>
      <button class="btn ${nEdits ? "prim" : ""}" id="mv-desa" ${nEdits ? "" : "disabled"}>${ico("check")}Desar els canvis (${nEdits})</button></div>
    <datalist id="generes">${M.generes.map((g) => `<option value="${h(g)}">`).join("")}</datalist>
    <div class="targeta" style="padding:8px 10px"><table class="taula moure"><thead><tr><th></th>${[["titol", "Títol"], ["artista", "Artista"], ["energia", "Energia"], ["genere", "Gènere"], ["any", "Any"], ["khz", "Qualitat"], ["estat", "Estat"]].map(([c, t]) => `<th class="ordena ${O && O.col === c ? "on" : ""}" data-ordre="${c}" title="Ordenar">${t}${O && O.col === c ? (O.dir > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}<th></th></tr></thead><tbody>
    ${files.map((f) => `<tr data-fila='${q(f.path)}'><td style="width:30px"><input type="checkbox" data-sel='${q(f.path)}' ${S.moureTriades.has(f.path) ? "checked" : ""}></td>
      <td class="ed-c">${inp(f, "titol", 130)}</td><td class="ed-c">${inp(f, "artista", 110)}</td>
      <td class="ed-c"><select class="ed ${E[f.path] && "energia" in E[f.path] ? "canviat" : ""}" data-p='${q(f.path)}' data-c="energia"><option value="">–</option>${ENERGIES.map((x) => `<option ${val(f, "energia") === x ? "selected" : ""}>${x}</option>`).join("")}</select></td>
      <td class="ed-c">${inp(f, "genere", 120, 'list="generes"')}</td><td class="ed-c">${inp(f, "any", 56, 'maxlength="4"')}</td>
      <td>${khzBarra(f.khz, M.khz_minim, f.path)}</td>
      <td>${diverses ? `<span class="etiqueta ${esNova(f) ? "" : "ok"}">${h(f.lloc === "altra" ? f.arrel.split(/[\\/]/).filter(Boolean).pop() : S.ini.noms[f.lloc] || f.lloc)}</span> ` : ""}${f.falta.length ? f.falta.map((x) => `<span class="etiqueta ${x === "qualitat" ? "err" : "avis"}">${CAMP_NOM[x] || x}</span>`).join(" ") : esNova(f) ? `<span class="etiqueta ok">llesta</span>` : ""}${f.carpeta && f.carpeta !== "." && !(diverses && f.lloc === "remixos" && f.carpeta === S.ini.noms.remixos) ? ` <span class="etiqueta lila">${h(f.carpeta)}</span>` : ""}${f.llarga ? ` <span class="etiqueta" title="Versió llarga, amb entrada i sortida per barrejar">extended</span>` : ""}</td>
      <td class="acc">${botonsFitxer(f.path, { track: { artista: val(f, "artista"), titol: val(f, "titol") }, carpeta: false, treu: true })}</td></tr>`).join("")}
    </tbody></table>${files.length ? "" : `<p class="suau" style="padding:10px">Res per aquí.</p>`}
    ${totes.length > files.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(files.length)} de ${num(totes.length)}.</span><button class="btn petit" id="mv-mes">Mostra'n més</button><span class="apagat petit">o filtra per trobar-les.</span></div>` : ""}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="mv-n">${nMoure()}</b> llestes de ${h(S.ini.noms.noves)} marcades per moure</span><span class="espai"></span>
      <button class="btn" id="mv-nomagrada" title="Elimina les marcades (a la paperera de Windows) i no les torna a baixar">${ico("paperera")}No m'agraden</button>
      <button class="btn" id="mv-rebusca" title="Busca còpies millors de les marcades (dels remixos, un altre remix) i te'n dona fins a 3 per triar">${ico("refresca")}Tornar a buscar les marcades</button>
      <button class="btn prim gran" id="mv-mou">${ico("moure")}Moure a ${h(S.ini.noms.coleccio)}</button></div>`;
  $$("[data-f]").forEach((b) => (b.onclick = () => { S.moureFiltre = b.dataset.f; pintaMoure(); }));
  $$("[data-ordre]").forEach((th) => (th.onclick = () => {
    const c = th.dataset.ordre, O = S.moureOrdre;
    S.moureOrdre = O && O.col === c ? (O.dir > 0 ? { col: c, dir: -1 } : null) : { col: c, dir: 1 };
    pintaMoure();
  }));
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
  if ($("#mv-mes")) $("#mv-mes").onclick = () => { S.moureMax += 500; pintaMoure(); };
  $("#mv-text").oninput = (e) => {
    S.moureText = e.target.value; clearTimeout(S._mt);
    S._mt = setTimeout(() => { S.moureMax = 300; pintaMoure(); const x = $("#mv-text"); x.focus(); x.setSelectionRange(S.moureText.length, S.moureText.length); }, 250);
  };
  lligaMarca("moure", () => files.map((f) => f.path), S.moureTriades, pintaMoure);
  $$("input[data-sel]").forEach((x) => (x.onchange = () => { const p = JSON.parse(x.dataset.sel); x.checked ? S.moureTriades.add(p) : S.moureTriades.delete(p); $("#mv-n").textContent = nMoure(); }));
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
  $("#mv-nomagrada").onclick = () => { const v = new Set(totes.map((f) => f.path)); noMagrada([...S.moureTriades].filter((p) => v.has(p))); };   // només de les que es veuen
  $("#mv-rebusca").onclick = () => tornaABuscar([...S.moureTriades]);
  $("#mv-mou").onclick = async () => {
    if (Object.keys(E).length && !(await confirma("Hi ha canvis sense desar", "Els deso abans de moure?", "Desar i continuar"))) return;
    if (Object.keys(E).length) await desaMoure();
    const llestes = S.moure.files.filter((f) => esNova(f) && !f.falta.length && S.moureTriades.has(f.path)).map((f) => f.path);
    if (!llestes.length) return toast("No hi ha cap cançó llesta marcada. Completa'n les etiquetes primer.", "avis");
    if (!(await confirma("Moure a la col·lecció", `Mouré <b>${llestes.length}</b> cançons a <b>${h(S.ini.carpetes.coleccio)}</b>${S.ini.config.rekordbox.activa ? " i actualitzaré el rekordbox.xml" : ""}.`, "Moure"))) return;
    deixaAnar(llestes);        // si n'hi ha una sonant, que no la tingui agafada en moure-la
    const e = await feina("moure", { paths: llestes, _titol: `Movent ${llestes.length} cançons` });
    if (teResultat(e)) { avisFet(`${e.resultat.moguts} cançons a la col·lecció.${e.resultat.rekordbox ? " rekordbox.xml actualitzat." : ""}`); S.tauler = null; carregaMoure(true); }
  };
}
function nMoure() { return S.moure.files.filter((f) => esNova(f) && !f.falta.length && S.moureTriades.has(f.path)).length; }
async function desaMoure() {
  const canvis = Object.entries(S.moureEdits).map(([path, c]) => ({ path, ...c }));
  if (!canvis.length) return;
  const r = await api().desa_etiquetes(canvis);
  if (r.errors && r.errors.length) toast("No s'han pogut desar: " + h(r.errors.join("; ")), "err");
  const nous = Object.fromEntries(r.files.map((f) => [f.path, f]));
  S.moure.files = S.moure.files.map((f) => nous[f.path] || f);
  S.moure.generes = [...new Set([...S.moure.generes, ...r.files.map((f) => f.genere).filter(Boolean)])].sort();
  S.moureEdits = {}; S.genEstat = null;
  // el gènere d'una de 2 Música decideix a quina llista DJ va: el rekordbox.xml i Spotify, al dia
  const ambGenere = canvis.filter((c) => "genere" in c && nous[c.path] && !esNova(nous[c.path])).map((c) => c.path);
  if (ambGenere.length) feina("generes_al_dia", { paths: ambGenere, _titol: "Posant al dia el rekordbox i les llistes DJ" });
  r.files.forEach((f) => { if (esNova(f) && !f.falta.length) S.moureTriades.add(f.path); });
  toast(`${r.files.length} cançons desades.`, "ok");
  actualitzaXips();
  pintaMoure();
}
