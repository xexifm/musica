/* Musica - moure.js
   Moure (editor d'etiquetes i pas a la col.leccio). */
"use strict";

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
