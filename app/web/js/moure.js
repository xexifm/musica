/* Musica - moure.js
   Biblioteca: totes les cancons (1 Noves, Remixos i 2 Musica), editor d'etiquetes,
   comparar amb Spotify i moure a la col.leccio les de 1 Noves que ja estan llestes.
   (La vista es diu "moure" per dins: es la que abans era Moure.)
   L'energia i el genere els posa SEMPRE l'usuari: aqui nomes es desa el que clica o escriu. */
"use strict";

/* ================================================================== MOURE */
const CAMP_NOM = { titol: "títol", artista: "artista", energia: "energia", genere: "gènere", any: "any", caratula: "caràtula", qualitat: "qualitat" };
VISTES.moure = async () => {
  const n = S.ini.noms;
  vista().innerHTML = capEina("Biblioteca", `Escolta-les, completa'n les etiquetes aquí mateix i mou a <b>${h(n.coleccio)}</b> les de <b>${h(n.noves)}</b> que ja estan llestes.`, "moure",
    `${S.ini.programes.mp3tag ? `<button class="btn" id="mv-mp3tag">${ico("tag")}${h(n.noves)} a Mp3tag</button>` : ""}<button class="btn" id="mv-recarrega">${ico("refresca")}Tornar a llegir</button>`) +
    `<div id="mv-cont"><div class="buit-gran"><div class="vinil gira"><span></span></div>Llegint les carpetes…</div></div>`;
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
    if (!teResultat(e)) { $("#mv-cont") && ($("#mv-cont").innerHTML = ""); return; }
    S.moure = e.resultat; S.moure.altres = [...S.carp.bib.altres]; S.moureEdits = {}; S.moureTriades = new Set(S.moure.files.filter((f) => esNova(f) && !f.falta.length).map((f) => f.path));
    actualitzaXips();
  }
  if (S.vista === "moure") pintaMoure();
}
/* Els 5 graons d'energia d'una fila (o del peu, per a les marcades) */
function botonsEnergia(actual, attrs = "", buida = false, canviat = false) {
  return `<span class="energia ${buida ? "buida" : ""} ${canviat ? "canviat" : ""}" role="group" aria-label="Energia" ${attrs}>${ENERGIES.map((x, i) =>
    `<button type="button" class="${x === actual ? "on e" + i : ""}" data-en="${x}" title="Energia ${x}">${x}</button>`).join("")}</span>`;
}
function pintaMoure() {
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
    (!txt || `${f.artista} ${f.titol} ${f.nom} ${f.genere}`.toLowerCase().includes(txt)));
  const files = totes.slice(0, S.moureMax);
  const nLlestes = noves.filter((f) => !f.falta.length).length;
  const nEdits = Object.keys(E).length;
  const obl = new Set(M.obligatoris);
  const inp = (f, c, extra = "") => `<input class="ed ${E[f.path] && c in E[f.path] ? "canviat" : ""} ${obl.has(c) && !val(f, c) ? "buit" : ""}" data-p='${q(f.path)}' data-c="${c}" value="${h(val(f, c))}" ${obl.has(c) && !val(f, c) ? 'placeholder="falta"' : ""} ${extra}>`;
  const rep = M.repetits || [];
  const totesMarcades = files.length && files.every((f) => S.moureTriades.has(f.path));
  const nomLloc = (f) => (f.lloc === "altra" ? f.arrel.split(/[\\/]/).filter(Boolean).pop() : S.ini.noms[f.lloc] || f.lloc);
  const estat = (f) => {
    const q2 = f.falta.includes("qualitat"), resta = f.falta.filter((x) => x !== "qualitat");
    const xip = q2 ? `<span class="etiqueta err" title="${h(f.falta.map((x) => CAMP_NOM[x] || x).join(", "))}">qualitat</span>`
      : resta.length ? `<span class="etiqueta avis" title="Falta: ${h(resta.map((x) => CAMP_NOM[x] || x).join(", "))}">falta ${h(resta.map((x) => CAMP_NOM[x] || x).join(" · "))}</span>`
      : esNova(f) ? `<span class="etiqueta ok">llesta</span>` : "";
    // l'estat a dalt; a sota, on es (si n'hi ha mes d'una carpeta triada) i la subcarpeta
    const on = [...new Set([diverses ? nomLloc(f) : "", f.carpeta && f.carpeta !== "." ? f.carpeta : ""].filter(Boolean))].join(" · ");
    return `${xip}${on ? `<div class="apagat petit" title="${h(on)}">${h(on)}</div>` : ""}`;
  };
  $("#mv-cont").innerHTML = `
    ${rep.length ? `<div class="avis-b avis mb">${ico("alerta")}<span class="txt"><b>${num(rep.length)} cançons tenen «(2)» al nom</b> (error de la versió d'abans en moure-les). Els torno el nom de sempre; si n'hi ha dues d'iguals, em quedo la de més qualitat i l'altra va a la paperera de Windows.</span><button class="btn petit" id="mv-noms">Arreglar els noms</button></div>` : ""}
    <div class="barra-eines"><span class="etiq-cap">Carpetes</span>${triaCarpetes("bib", ["noves", "remixos"], comptes)}<span class="espai"></span>
      ${ambNoves ? `<div class="segment">${[["totes", "Totes", delLloc.length], ["completar", "Per completar", noves.length - nLlestes], ["llestes", "Llestes", nLlestes]].map(([v, t, c]) => `<button class="${filtre === v ? "on" : ""}" data-f="${v}">${t} <em>${num(c)}</em></button>`).join("")}</div>` : ""}
      <label class="cerca-c" style="width:220px">${ico("cerca")}<input type="text" id="mv-text" placeholder="Artista, títol o gènere" value="${h(S.moureText)}"></label></div>
    <datalist id="generes">${M.generes.map((g) => `<option value="${h(g)}">`).join("")}</datalist>
    <div class="targeta taula-c"><table class="taula moure"><colgroup><col class="c-ck"><col><col class="c-en"><col class="c-gen"><col class="c-any"><col class="c-khz"><col class="c-est"><col class="c-acc"></colgroup>
      <thead><tr><th><input type="checkbox" id="mv-totes" title="Marca-les / desmarca-les totes (les que es veuen)" ${totesMarcades ? "checked" : ""}></th><th>Títol · artista</th><th>Energia</th><th>Gènere</th><th>Any</th><th>Qualitat</th><th>Estat</th><th></th></tr></thead><tbody>
    ${files.map((f) => `<tr data-fila='${q(f.path)}' class="${S.moureTriades.has(f.path) ? "triada" : ""}"><td><input type="checkbox" data-sel='${q(f.path)}' ${S.moureTriades.has(f.path) ? "checked" : ""}></td>
      <td class="ed-c"><div class="ed2">${inp(f, "titol", 'aria-label="Títol"')}${inp(f, "artista", 'aria-label="Artista"')}</div></td>
      <td>${botonsEnergia(val(f, "energia"), `data-p='${q(f.path)}'`, obl.has("energia") && !val(f, "energia"), !!(E[f.path] && "energia" in E[f.path]))}</td>
      <td class="ed-c">${inp(f, "genere", 'list="generes"')}</td><td class="ed-c">${inp(f, "any", 'maxlength="4"')}</td>
      <td>${khzBarra(f.khz, M.khz_minim)}</td>
      <td class="est">${estat(f)}</td>
      <td class="acc">${botonsFitxer(f.path, { track: { artista: val(f, "artista"), titol: val(f, "titol") }, carpeta: false })}</td></tr>`).join("")}
    </tbody></table>${files.length ? "" : `<p class="suau" style="padding:4px 14px 12px">Res per aquí.</p>`}
    ${totes.length > files.length ? `<div class="fila" style="padding:10px 14px"><span class="apagat petit">Mostrant ${num(files.length)} de ${num(totes.length)}.</span><button class="btn petit" id="mv-mes">Mostra'n més</button><span class="apagat petit">o filtra per trobar-les.</span></div>` : ""}</div>
    <div class="barra-accio">
      <span class="compte"><b id="mv-nsel">${num(S.moureTriades.size)}</b> marcades</span><span class="sep-v"></span>
      <span class="suau petit estret-no">Posa a les marcades:</span>${botonsEnergia(S.mvEn || "", 'id="mv-en"')}
      <input type="text" id="mv-gen" list="generes" placeholder="gènere…" style="width:130px"><input type="text" id="mv-any" placeholder="any" maxlength="4" style="width:64px">
      <button class="btn" id="mv-aplica">Posar-ho</button><span class="espai"></span>
      <button class="btn" id="mv-desa" title="Desar els canvis a les etiquetes dels fitxers" ${nEdits ? "" : "disabled"}>${ico("desa")}Desar (${nEdits})</button>
      <button class="btn prim gran" id="mv-mou">${ico("moure")}<span>Moure <span id="mv-n">${nMoure()}</span> a ${h(S.ini.noms.coleccio)}</span></button></div>`;
  $$("[data-f]").forEach((b) => (b.onclick = () => { S.moureFiltre = b.dataset.f; pintaMoure(); }));
  if ($("#mv-noms")) $("#mv-noms").onclick = async () => {
    const iguals = rep.filter((x) => x.existeix).length;
    if (!(await confirma("Arreglar els noms", `${num(rep.length - iguals)} es reanomenaran (sense el «(2)»).${iguals ? ` ${num(iguals)} tenen al costat la mateixa cançó amb el nom bo: em quedo la de més qualitat i l'altra va a la paperera de Windows.` : ""} Tanca el rekordbox abans.`, "Arreglar-los"))) return;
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
  const compte = () => { $("#mv-nsel").textContent = num(S.moureTriades.size); $("#mv-n").textContent = nMoure(); };
  $("#mv-totes").onchange = (e) => { files.forEach((f) => (e.target.checked ? S.moureTriades.add(f.path) : S.moureTriades.delete(f.path))); pintaMoure(); };
  $$("input[data-sel]").forEach((x) => (x.onchange = () => { const p = JSON.parse(x.dataset.sel); x.checked ? S.moureTriades.add(p) : S.moureTriades.delete(p); x.closest("tr").classList.toggle("triada", x.checked); compte(); }));
  const pintaDesa = () => { const n = Object.keys(E).length; $("#mv-desa").disabled = !n; $("#mv-desa").innerHTML = `${ico("desa")}Desar (${n})`; };
  // un canvi d'etiqueta (camp de text o energia): es guarda a S.moureEdits fins a "Desar els canvis"
  const canvia = (p, c, v) => {
    const f = M.files.find((y) => y.path === p);
    E[p] = E[p] || {};
    if ((v || "") === (f[c] || "")) delete E[p][c]; else E[p][c] = v;
    if (!Object.keys(E[p]).length) delete E[p];
    pintaDesa();
    return !!(E[p] && c in E[p]);
  };
  $$(".ed").forEach((x) => (x.onchange = () => {
    const p = JSON.parse(x.dataset.p), c = x.dataset.c, f = M.files.find((y) => y.path === p);
    if (c === "any" && x.value && !/^\d{4}$/.test(x.value.trim())) { toast("L'any ha de ser de 4 xifres (p. ex. 1998).", "avis"); x.value = f.any || ""; return; }
    x.classList.toggle("canviat", canvia(p, c, x.value));
  }));
  // energia d'un clic; clicar la que ja hi ha la treu
  $$("#mv-cont tbody .energia").forEach((g) => $$("button", g).forEach((b) => (b.onclick = () => {
    const p = JSON.parse(g.dataset.p), actual = val(M.files.find((y) => y.path === p), "energia");
    const v = actual === b.dataset.en ? "" : b.dataset.en;
    g.classList.toggle("canviat", canvia(p, "energia", v));
    g.classList.toggle("buida", obl.has("energia") && !v);
    $$("button", g).forEach((x, i) => (x.className = x.dataset.en === v ? "on e" + i : ""));
  })));
  $$("#mv-en button").forEach((b, i) => (b.onclick = () => {
    S.mvEn = S.mvEn === b.dataset.en ? "" : b.dataset.en;
    $$("#mv-en button").forEach((x, j) => (x.className = x.dataset.en === S.mvEn ? "on e" + j : ""));
  }));
  $("#mv-aplica").onclick = () => {
    const en = S.mvEn || "", gen = $("#mv-gen").value.trim(), any = $("#mv-any").value.trim();
    if (!en && !gen && !any) return toast("Tria què vols posar.", "avis");
    if (any && !/^\d{4}$/.test(any)) return toast("L'any ha de ser de 4 xifres (p. ex. 1998).", "avis");
    if (!S.moureTriades.size) return toast("Marca alguna cançó.", "avis");
    S.moureTriades.forEach((p) => { E[p] = E[p] || {}; if (en) E[p].energia = en; if (gen) E[p].genere = gen; if (any) E[p].any = any; });
    S.mvEn = "";
    pintaMoure();
    toast("Posat. Recorda «Desar els canvis».");
  };
  $("#mv-desa").onclick = desaMoure;
  $("#mv-mou").onclick = async () => {
    if (Object.keys(E).length && !(await confirma("Hi ha canvis sense desar", "Els deso abans de moure?", "Desar i continuar"))) return;
    if (Object.keys(E).length) await desaMoure();
    const llestes = S.moure.files.filter((f) => esNova(f) && !f.falta.length && S.moureTriades.has(f.path)).map((f) => f.path);
    if (!llestes.length) return toast("No hi ha cap cançó llesta marcada. Completa'n les etiquetes primer.", "avis");
    if (!(await confirma("Moure a la col·lecció", `Mouré <b>${llestes.length}</b> cançons a <b>${h(S.ini.carpetes.coleccio)}</b>${S.ini.config.rekordbox.activa ? " i actualitzaré el rekordbox.xml" : ""}.`, "Moure"))) return;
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
  S.moureEdits = {};
  r.files.forEach((f) => { if (esNova(f) && !f.falta.length) S.moureTriades.add(f.path); });
  toast(`${r.files.length} cançons desades.`, "ok");
  actualitzaXips();
  pintaMoure();
}
