/* Musica - qualitat.js
   Qualitat i millors versions. */
"use strict";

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
    S.qualitat = null; S.qualTriades = new Set(); S._qn = -1;
    // les sospitoses van sortint a mesura que es miren (les noves dubtoses, ja marcades)
    const posa = (r, enMarxa) => {
      const vistes = new Set((S.qualitat ? S.qualitat.cancons : []).map((x) => x.path));
      r.cancons.filter((x) => x.dubtosa && !vistes.has(x.path)).forEach((x) => S.qualTriades.add(x.path));
      S.qualitat = { ...r, cancons: [...r.cancons].sort(((a, b) => (a.khz == null) - (b.khz == null) || (a.khz || 0) - (b.khz || 0))), enMarxa };
    };
    const e = await feina("qualitat", { quina: c, totes: $("#q-totes").checked, _titol: "Comprovant la qualitat" }, {
      enParcial: (acum) => {
        posa(acum, true);
        if (S.vista !== "qualitat") return;
        if (acum.cancons.length !== S._qn || !$("#q-res").innerHTML) { S._qn = acum.cancons.length; pintaQualitat(); }
        else if ($("#q-cap")) $("#q-cap").innerHTML = capQualitat();
      },
    });
    if (teResultat(e)) { posa(e.resultat, false); if (S.vista === "qualitat") pintaQualitat(); }
  };
  if (S.qualitat) pintaQualitat();
};
function capQualitat() {
  const qq = S.qualitat, n = qq.cancons.filter((x) => x.dubtosa).length;
  return qq.enMarxa ? `<div class="vinil petit gira"><span></span></div><h2 style="margin:0">Comprovant... ${n} sospitoses de ${num(qq.mirades)} mirades</h2><span class="suau petit">Ja les pots escoltar, mirar i tornar a buscar.</span>`
    : `<h2 style="margin:0">${n} sospitoses de ${num(qq.mirades)}</h2>`;
}
function pintaQualitat() {
  const qq = S.qualitat;
  const vis = qq.cancons.slice(0, 800);
  $("#q-res").innerHTML = `
    <div class="fila mb"><div class="fila" id="q-cap">${capQualitat()}</div><span class="espai"></span>${botonsMarca("qual")}</div>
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
  if (teResultat(e)) { S.millors = e.resultat; avisFet(`${e.resultat.fets.length} versions millors a ${h(S.ini.noms.millors)}.`); pintaResultat(e); }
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
    if (teResultat(e)) { toast(`${e.resultat.substituides} substituïdes.`, "ok"); S.millors = null; S.qualitat = null; }
  };
}
