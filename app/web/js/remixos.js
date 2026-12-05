/* Musica - remixos.js
   Remixos. */
"use strict";

/* ================================================================== REMIXOS */
VISTES.remixos = async () => {
  vista().innerHTML = capEina("Remixos", `Tria cançons de la col·lecció i de cadascuna et baixo fins a <b>3 remixos diferents</b> (de Soulseek; si no n'hi ha, una descàrrega oberta de SoundCloud). Els escoltes i tries el que t'agradi: va a <b>${h(S.ini.noms.noves)} › ${h(S.ini.noms.remixos)}</b> amb «${h(S.ini.config.etiquetes.prefix_remix)}» davant de l'artista, i els altres s'esborren.`, "etiquetes",
    `<button class="btn" data-carpeta="remixos">${ico("carpeta")}Obrir Remixos</button>`) + `<div id="r-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció...</div></div>`;
  if (!S.remix) {
    const e = await feina("candidates_remix");
    if (!teResultat(e)) { $("#r-cont") && ($("#r-cont").innerHTML = ""); return; }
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
        <td class="acc">${c.te_remix ? `<span class="etiqueta ok">ja en té</span>` : ""}${botonsFitxer(c.path, { track: { artista: c.artista, titol: c.titol } })}</td></tr>`).join("")}</tbody></table>
      ${filtrades.length > 500 ? `<p class="apagat petit">Mostrant 500 de ${num(filtrades.length)}. Filtra per veure'n d'altres.</p>` : ""}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="r-n">${S.remixTriades.size}</b> triades</span>
      <label class="fila petit suau"><input type="checkbox" id="r-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label><span class="espai"></span>
      <button class="btn prim gran" id="r-busca">${ico("remix")}Buscar remixos per triar</button></div>`;
  $("#r-text").oninput = (e) => { F.text = e.target.value; clearTimeout(S._rt); S._rt = setTimeout(() => { pintaRemixos(); $("#r-text").focus(); $("#r-text").setSelectionRange(F.text.length, F.text.length); }, 250); };
  $("#r-gen").onchange = (e) => { F.genere = e.target.value; pintaRemixos(); };
  $("#r-en").onchange = (e) => { F.energia = e.target.value; pintaRemixos(); };
  $("#r-amaga").onchange = (e) => { F.amaga = e.target.checked; pintaRemixos(); };
  lligaMarca("remix", () => vis.map((c) => c.path), S.remixTriades, pintaRemixos);
  $$("input[data-p]").forEach((x) => (x.onchange = () => { x.checked ? S.remixTriades.add(x.dataset.p) : S.remixTriades.delete(x.dataset.p); $("#r-n").textContent = S.remixTriades.size; }));
  $("#r-busca").onclick = async () => {
    const cancons = S.remix.filter((c) => S.remixTriades.has(c.path));
    if (!cancons.length) return toast("Tria alguna cançó.", "avis");
    const opcions = { soundcloud: $("#r-sc").checked };      // ABANS de canviar de pantalla (si no, la casella ja no hi es)
    mostra("activitat");
    const e = await feina("remixos", { cancons, opcions, _titol: `Remixos de ${cancons.length} cançons` });
    if (teResultat(e)) { S.remix = null; S.remixTriades.clear(); avisFet(`${e.resultat.per_triar.length} cançons amb remixos per triar (a Activitat).`); }
  };
}
