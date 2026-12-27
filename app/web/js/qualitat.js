/* Musica - qualitat.js
   Qualitat i millors versions. */
"use strict";

/* ================================================================== QUALITAT */
VISTES.qualitat = () => {
  vista().innerHTML = capEina("Qualitat", "Troba els mp3 que diuen «320» però vénen d'un de pitjor (l'espectre talla abans d'hora).", "qualitat") + `
    <div class="targeta mb barra-carpetes llanca"><span class="suau">Carpetes:</span>${triaCarpetes("qualitat", ["coleccio"])}
      <label class="fila petit suau"><input type="checkbox" id="q-totes">Ensenya-les totes (no només les sospitoses)</label>
      <button class="btn prim" id="q-comprova">${ico("qualitat")}Comprovar</button></div>
    <div id="q-tg" class="targeta mb" hidden></div>
    <div id="q-res"></div>`;
  pintaTriarQualitat();
  lligaTriaCarpetes("qualitat");
  $("#q-comprova").onclick = async () => {
    const c = carpetesTriades("qualitat");
    if (!c.length) return toast("Tria alguna carpeta.", "avis");
    miraQualitat(c, $("#q-totes").checked);
  };
  if (S.qualitat) pintaQualitat();
};
async function miraQualitat(c, totes = false) {
    S.qualitat = null; S.qualTriades = new Set(); S._qn = -1;
    // les sospitoses van sortint a mesura que es miren (les noves dubtoses, ja marcades)
    const posa = (r, enMarxa) => {
      const vistes = new Set((S.qualitat ? S.qualitat.cancons : []).map((x) => x.path));
      r.cancons.filter((x) => x.dubtosa && !vistes.has(x.path)).forEach((x) => S.qualTriades.add(x.path));
      S.qualitat = { ...r, cancons: [...r.cancons].sort(((a, b) => (a.khz == null) - (b.khz == null) || (a.khz || 0) - (b.khz || 0))), enMarxa };
    };
    const e = await feina("qualitat", { quina: c, totes, _titol: "Comprovant la qualitat" }, {
      enParcial: (acum) => {
        posa(acum, true);
        if (S.vista !== "qualitat") return;
        if (acum.cancons.length !== S._qn || !$("#q-res").innerHTML) { S._qn = acum.cancons.length; pintaQualitat(); }
        else if ($("#q-cap")) $("#q-cap").innerHTML = capQualitat();
      },
    });
    if (teResultat(e)) { posa(e.resultat, false); if (S.vista === "qualitat") pintaQualitat(); }
    return e;
}
function capQualitat() {
  const qq = S.qualitat, n = qq.cancons.filter((x) => x.dubtosa).length;
  return qq.enMarxa ? `<div class="vinil petit gira"><span></span></div><h2 style="margin:0">Comprovant... ${n} sospitoses de ${num(qq.mirades)} mirades</h2><span class="suau petit">Ja les pots escoltar, mirar i tornar a buscar.</span>`
    : `<h2 style="margin:0">${n} sospitoses de ${num(qq.mirades)}</h2>`;
}
const llegendaQualitat = (minim) => `<div class="llegenda"><span><i style="background:var(--ok)"></i>bona (≥ ${minim} kHz)</span><span><i style="background:var(--err)"></i>sospitosa: talla abans</span><span><i style="background:linear-gradient(90deg,#fb7185,#fbbf24,#4ade80)"></i>la barra: fins on arriba el so</span></div>`;
function pintaQualitat() {
  const qq = S.qualitat;
  const vis = qq.cancons.slice(0, 800);
  $("#q-res").innerHTML = `
    <div class="fila mb"><div class="fila" id="q-cap">${capQualitat()}</div><span class="espai"></span>
      <button class="btn fantasma" id="q-marca-sosp" title="Marca totes les que no arriben al mínim de la configuració">${ico("check")}Marca les de menys de ${qq.minim} kHz</button>${botonsMarca("qual")}</div>
    <div class="targeta"><div class="mb">${llegendaQualitat(qq.minim)}</div><table class="taula"><thead><tr><th></th><th>Cançó</th><th class="num">kbps</th><th>Fins on arriba el so (kHz)</th><th></th></tr></thead><tbody>
    ${vis.map((x) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(x.path)}" ${S.qualTriades.has(x.path) ? "checked" : ""}></td>
      <td><div class="canco"><div class="txt"><div class="t">${h(x.titol || x.nom)}</div><div class="a">${h(x.artista)}</div></div></div></td><td class="num">${x.br || ""}</td><td>${khzBarra(x.khz, qq.minim)}</td>
      <td class="acc">${botonsFitxer(x.path, { track: { artista: x.artista, titol: x.titol } })}</td></tr>`).join("")}
    </tbody></table>${qq.cancons.length ? "" : `<p class="suau">Cap sospitosa. Tot sona com ha de sonar.</p>`}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="q-n">${S.qualTriades.size}</b> marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="q-millors">${ico("refresca")}Tornar a buscar les marcades</button></div>`;
  lligaMarca("qual", () => vis.map((x) => x.path), S.qualTriades, pintaQualitat);
  $$("input[data-p]", $("#q-res")).forEach((x) => (x.onchange = () => { x.checked ? S.qualTriades.add(x.dataset.p) : S.qualTriades.delete(x.dataset.p); $("#q-n").textContent = S.qualTriades.size; }));
  $("#q-millors").onclick = () => tornaABuscar([...S.qualTriades]);
  $("#q-marca-sosp").onclick = () => { qq.cancons.filter((x) => x.khz != null && x.khz < qq.minim).forEach((x) => S.qualTriades.add(x.path)); pintaQualitat(); };
}
/* Les de "tornar a buscar" que esperen que en triis una (les mateixes que surten a Activitat i a Inici). */
async function pintaTriarQualitat() {
  const c = $("#q-tg");
  if (!c) return;
  const G = ((await api().per_triar()) || []).filter((g) => g.tipus === "millor" || (g.objectiu || {}).canvia);
  if (!$("#q-tg")) return;
  c.hidden = !G.filter((g) => !S.tgFets.has(g.grup)).length;
  if (!c.hidden) pintaPerTriar(c, G, { enTriar: () => { pintaTriarQualitat(); if (S.qualitat) pintaQualitat(); } });
}
