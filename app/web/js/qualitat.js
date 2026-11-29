/* Musica - qualitat.js
   Qualitat i millors versions: la taula de sospitoses i, al costat, les alternatives. */
"use strict";

/* ================================================================== QUALITAT */
VISTES.qualitat = () => {
  vista().innerHTML = capEina("Qualitat", "Troba els mp3 que diuen «320» però vénen d'un de pitjor: l'espectre talla abans d'hora.", "qualitat") + `
    <div class="barra-eines"><span class="etiq-cap">Carpetes</span>${triaCarpetes("qualitat", ["coleccio"])}<span class="espai"></span>
      <label class="opc"><span class="interruptor"><input type="checkbox" id="q-totes"><i></i></span>Ensenya-les totes, no només les sospitoses</label>
      <button class="btn prim" id="q-comprova">${ico("qualitat")}Comprovar</button></div>
    <div id="q-cap"></div>
    <div class="q-g"><div id="q-res"></div>
      <aside id="q-alts-caixa" class="targeta" ${S.alts && S.alts.cancons.length ? "" : "hidden"}><div class="fila mb"><h2 class="sec">Alternatives</h2><span class="espai"></span><button class="ico" title="Veure-les en gran" onclick="obreAlternatives()">${ico("fletxa")}</button></div><div id="q-alts"></div></aside></div>
    <div class="barra-accio" id="q-peu" hidden></div>`;
  repintaAlternatives();
  lligaTriaCarpetes("qualitat");
  $("#q-comprova").onclick = async () => {
    const c = carpetesTriades("qualitat");
    if (!c.length) return toast("Tria alguna carpeta.", "avis");
    S.qualitat = null; S.qualTriades = new Set(); S._qn = -1;
    // les sospitoses van sortint a mesura que es miren (les noves dubtoses, ja marcades)
    const posa = (r, enMarxa, e) => {
      const vistes = new Set((S.qualitat ? S.qualitat.cancons : []).map((x) => x.path));
      r.cancons.filter((x) => x.dubtosa && !vistes.has(x.path)).forEach((x) => S.qualTriades.add(x.path));
      S.qualitat = { ...r, cancons: [...r.cancons].sort(((a, b) => (a.khz == null) - (b.khz == null) || (a.khz || 0) - (b.khz || 0))), enMarxa, prog: e ? { fet: e.fet, total: e.total, segons: e.segons } : null };
    };
    const e = await feina("qualitat", { quina: c, totes: $("#q-totes").checked, _titol: "Comprovant la qualitat" }, {
      enParcial: (acum, ee) => {
        posa(acum, true, ee);
        if (S.vista !== "qualitat") return;
        if (acum.cancons.length !== S._qn || !$("#q-res").innerHTML) { S._qn = acum.cancons.length; pintaQualitat(); }
        else pintaCapQualitat();
      },
    });
    if (teResultat(e)) { posa(e.resultat, false, null); if (S.vista === "qualitat") pintaQualitat(); }
  };
  if (S.qualitat) pintaQualitat();
};

/* La franja d'estat: progres, quantes sospitoses, i com es la col.leccio (grups de kHz del tauler) */
function pintaCapQualitat() {
  const qq = S.qualitat, c = $("#q-cap");
  if (!qq || !c) return;
  const n = qq.cancons.filter((x) => x.dubtosa).length, p = qq.prog;
  const pct = p && p.total ? Math.min(100, (100 * p.fet) / p.total) : null;
  const t = S.tauler, de = t ? (carpetesTriades("qualitat").includes("coleccio") ? t.col : t.nou) : null;
  const khz = de && de.khz ? de.khz : [];
  const max = Math.max(1, ...khz.map((x) => x[1]));
  const classe = (g) => (g.startsWith("(") ? "g" : /^(<|1[0-8])/.test(g) ? "d" : "");
  c.innerHTML = `<div class="targeta compacta q-estat"><div>
      <div class="fila">${qq.enMarxa ? estatXip("corrent") : estatXip("fet", "Comprovat")}<b>${num(n)} sospitoses</b><span class="suau">de ${num(qq.mirades)} mirades</span><span class="espai"></span>
        ${p && p.segons ? `<span class="suau petit num">${mmss(p.segons)}</span>` : ""}</div>
      ${qq.enMarxa ? `<div class="barra gran ${pct == null ? "indet" : ""}"><i style="width:${pct || 0}%"></i></div><div class="suau petit">${p && p.total ? `${num(p.fet)} de ${num(p.total)} · ` : ""}Ja les pots escoltar, mirar i tornar a buscar.</div>`
        : `<div class="suau petit" style="margin-top:6px">${n ? "Les sospitoses ja estan marcades: escolta-les i torna-les a buscar." : "Cap sospitosa. Tot sona com ha de sonar."}</div>`}</div>
    ${khz.length ? `<div title="Fins on arriba el so a ${h(S.ini.noms[de === t.col ? "coleccio" : "noves"])}"><div class="histo">${khz.map(([g, v]) => `<i class="${classe(g)}" style="height:${Math.max(3, (100 * v) / max)}%" title="${h(g)}: ${num(v)}"></i>`).join("")}</div>
      <div class="histo-x">${khz.map(([g]) => `<span>${h(g.replace(" kHz", "").replace("(sense mirar)", "sense"))}</span>`).join("")}</div></div>` : "<div></div>"}</div>`;
}
const llegendaQualitat = (minim) => `<div class="llegenda"><span><i style="background:var(--ok)"></i>arriba a ${minim} kHz</span><span><i style="background:var(--err)"></i>talla abans: sospitosa</span></div>`;
function pintaQualitat() {
  const qq = S.qualitat;
  repintaAlternatives();
  pintaCapQualitat();
  const vis = qq.cancons.slice(0, 800);
  $("#q-res").innerHTML = `<div class="targeta taula-c"><div class="targeta-cap"><h2 class="sec">${qq.cancons.some((x) => !x.dubtosa) ? "Mirades" : "Sospitoses"} <span class="n">${num(qq.cancons.length)}</span></h2><span class="espai"></span>${llegendaQualitat(qq.minim)}</div>
    ${qq.cancons.length ? `<table class="taula"><thead><tr><th class="ck"><input type="checkbox" id="q-totes-m" title="Marca-les / desmarca-les totes" ${vis.length && vis.every((x) => S.qualTriades.has(x.path)) ? "checked" : ""}></th><th>Cançó</th><th class="num">kbps</th><th>Fins on arriba</th><th></th></tr></thead><tbody>
    ${vis.map((x) => `<tr class="${S.qualTriades.has(x.path) ? "triada" : ""}"><td class="ck"><input type="checkbox" data-p="${h(x.path)}" ${S.qualTriades.has(x.path) ? "checked" : ""}></td>
      <td><div class="canco"><div class="txt"><div class="t">${h(x.titol || x.nom)}</div><div class="a">${h(x.artista)}</div></div></div></td><td class="num apagat">${x.br || ""}</td><td style="width:150px">${khzBarra(x.khz, qq.minim)}</td>
      <td class="acc">${botonsFitxer(x.path, { track: { artista: x.artista, titol: x.titol } })}</td></tr>`).join("")}
    </tbody></table>` : `<div class="buit">${qq.enMarxa ? `<div class="vinil gira"><span></span></div>Encara cap de sospitosa…` : `${ico("check")}Cap sospitosa. Tot sona com ha de sonar.`}</div>`}</div>`;
  const peu = $("#q-peu");
  peu.hidden = false;
  peu.innerHTML = `<span class="compte"><b id="q-n">${num(S.qualTriades.size)}</b> marcades</span>${botonsMarca("qual")}<span class="espai"></span>
    <span class="suau petit">Les busca a Soulseek d'una en una (si hi ha una altra baixada, va a la cua)</span>
    <button class="btn prim gran" id="q-millors">${ico("refresca")}Tornar a buscar les marcades</button>`;
  lligaMarca("qual", () => vis.map((x) => x.path), S.qualTriades, pintaQualitat);
  if ($("#q-totes-m")) $("#q-totes-m").onchange = (e) => { vis.forEach((x) => (e.target.checked ? S.qualTriades.add(x.path) : S.qualTriades.delete(x.path))); pintaQualitat(); };
  $$("input[data-p]", $("#q-res")).forEach((x) => (x.onchange = () => { x.checked ? S.qualTriades.add(x.dataset.p) : S.qualTriades.delete(x.dataset.p); x.closest("tr").classList.toggle("triada", x.checked); $("#q-n").textContent = num(S.qualTriades.size); }));
  $("#q-millors").onclick = () => tornaABuscar([...S.qualTriades]);
}
