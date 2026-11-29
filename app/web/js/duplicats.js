/* Musica - duplicats.js
   Duplicats. */
"use strict";

/* ================================================================== DUPLICATS */
VISTES.duplicats = () => {
  vista().innerHTML = capEina("Duplicats", `Agrupo les còpies de la mateixa cançó (un remix <i>no</i> és un duplicat de l'original) i et proposo quedar-te la de més qualitat: tall d'espectre, després bitrate, després mida. Les altres van a la <b>paperera de Windows</b> (es poden recuperar).`, "qualitat") + `
    <div class="targeta fila mb"><span class="suau">Busca a:</span><div class="pastilles" id="d-carpetes"></div>
      <button class="btn petit" id="d-altra">${ico("carpeta")}Una altra carpeta...</button><span class="espai"></span><button class="btn prim" id="d-busca">${ico("duplicats")}Buscar duplicats</button></div>
    <div id="d-res"></div>`;
  // se'n poden triar diverses: p. ex. 2 Musica + 1 Noves, per trobar una canco nova que ja tenies
  S.dupQuines = S.dupQuines || ["coleccio", "noves"];
  S.dupAltres = S.dupAltres || [];
  const pintaCarpetes = () => {
    const n = NOMS_CARPETA();
    const totes = [["coleccio", n.coleccio], ["noves", n.noves], ["remixos", n.remixos], ...S.dupAltres.map((p) => [p, p.split(/[\\/]/).pop()])];
    $("#d-carpetes").innerHTML = totes.map(([v, t]) => `<span class="pastilla ${S.dupQuines.includes(v) ? "on" : ""}" data-v="${h(v)}" title="${h(v)}">${h(t)}</span>`).join("");
    $$("#d-carpetes .pastilla").forEach((x) => (x.onclick = () => {
      const v = x.dataset.v;
      S.dupQuines = S.dupQuines.includes(v) ? S.dupQuines.filter((y) => y !== v) : [...S.dupQuines, v];
      pintaCarpetes();
    }));
  };
  pintaCarpetes();
  $("#d-altra").onclick = async () => {
    const p = await api().tria_carpeta("");
    if (!p) return;
    if (!S.dupAltres.includes(p)) S.dupAltres.push(p);
    if (!S.dupQuines.includes(p)) S.dupQuines.push(p);
    pintaCarpetes();
  };
  $("#d-busca").onclick = async () => {
    const c = [...S.dupQuines];
    if (!c.length) return toast("Tria alguna carpeta.", "avis");
    S.dup = null; S.dupQuina = c; S.dupDec = {};
    const posa = (r, enMarxa) => {
      r.grups.forEach((g, i) => { if (!S.dupDec[i]) S.dupDec[i] = { on: true, conserva: g.fitxers[0].path }; });
      const abans = S.dup ? S.dup.grups.length : -1;
      S.dup = { ...r, enMarxa };
      if (S.vista === "duplicats" && (abans !== r.grups.length || !enMarxa)) pintaDuplicats();
    };
    // els grups van sortint a mesura que es troben
    const e = await feina("duplicats", { quina: c, _titol: "Buscant duplicats" }, { enParcial: (acum) => posa(acum, true) });
    if (teResultat(e)) posa(e.resultat, false);
  };
  if (S.dup) pintaDuplicats();
};
function pintaDuplicats() {
  const G = S.dup.grups;
  $("#d-res").innerHTML = `<div class="fila mb">${S.dup.enMarxa ? `<div class="vinil petit gira"><span></span></div>` : ""}<h2 style="margin:0">${S.dup.enMarxa ? "Buscant... " : ""}${G.length} grups amb duplicats</h2><span class="espai"></span>${G.length ? botonsMarca("dup") : ""}</div>
    ${G.map((g, i) => `<div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-g="${i}" ${S.dupDec[i].on ? "checked" : ""}><b>Netejar aquest grup</b></label></div>
      <table class="taula"><tbody>${g.fitxers.map((f) => `<tr><td style="width:30px"><input type="radio" name="g${i}" data-gi="${i}" value="${h(f.path)}" ${S.dupDec[i].conserva === f.path ? "checked" : ""}></td>
        <td>${h(f.nom)}<div class="petit"><span class="etiqueta ${f.carpeta.startsWith(S.ini.noms.coleccio) ? "ok" : ""}">${h(f.carpeta)}</span></div></td><td class="num">${f.br} kbps</td><td class="num">${f.mb} MB</td><td>${khzBarra(f.khz, S.ini.config.qualitat.khz_minim)}</td>
        <td>${S.dupDec[i].conserva === f.path ? `<span class="etiqueta ok">es queda</span>` : `<span class="etiqueta err">a la paperera</span>`}</td><td class="acc">${botonsFitxer(f.path)}</td></tr>`).join("")}</tbody></table></div>`).join("")}
    ${G.length ? `<div class="barra-accio"><span class="espai"></span><button class="btn prim gran" id="d-aplica">Netejar els grups marcats</button></div>` : `<div class="targeta suau">Cap duplicat. Ben endreçat!</div>`}`;
  if (G.length) {
    $("[data-marca='dup']").onclick = () => { G.forEach((g, i) => (S.dupDec[i].on = true)); pintaDuplicats(); };
    $("[data-desmarca='dup']").onclick = () => { G.forEach((g, i) => (S.dupDec[i].on = false)); pintaDuplicats(); };
  }
  $$("input[data-g]").forEach((x) => (x.onchange = () => (S.dupDec[+x.dataset.g].on = x.checked)));
  $$("input[data-gi]").forEach((x) => (x.onchange = () => { S.dupDec[+x.dataset.gi].conserva = x.value; pintaDuplicats(); }));
  if ($("#d-aplica")) $("#d-aplica").onclick = async () => {
    const decisions = G.map((g, i) => ({ conserva: S.dupDec[i].conserva, treu: g.fitxers.map((f) => f.path).filter((p) => p !== S.dupDec[i].conserva), on: S.dupDec[i].on })).filter((d) => d.on);
    if (!decisions.length) return;
    const e = await feina("duplicats_aplica", { quina: S.dupQuina, decisions, _titol: "Netejant duplicats" });
    if (teResultat(e)) { toast(`${e.resultat.moguts} còpies a la paperera de Windows.`, "ok"); S.dup = null; mostra("duplicats"); }
  };
}
