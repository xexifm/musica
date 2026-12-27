/* Musica - duplicats.js
   Duplicats. */
"use strict";

/* ================================================================== DUPLICATS */
VISTES.duplicats = () => {
  vista().innerHTML = capEina("Duplicats", `Escolto les cançons i en comparo els noms per trobar les repetides, encara que es diguin diferent (un remix <i>no</i> és un duplicat de l'original). Et proposo quedar-te la de més qualitat: tall d'espectre, després bitrate, després mida. El primer cop triga uns minuts; després ja les recordo. Les altres van a la <b>paperera de Windows</b> (es poden recuperar).`, "qualitat") + `
    <div class="targeta mb barra-carpetes llanca"><span class="suau">Carpetes:</span>${triaCarpetes("duplicats", ["noves", "coleccio"])}
      <button class="btn prim" id="d-busca">${ico("duplicats")}Buscar duplicats</button></div>
    <div id="d-res"></div>`;
  // se'n poden triar diverses: p. ex. 2 Musica + 1 Noves, per trobar una canco nova que ja tenies
  lligaTriaCarpetes("duplicats");
  $("#d-busca").onclick = async () => {
    const c = carpetesTriades("duplicats");
    if (!c.length) return toast("Tria alguna carpeta.", "avis");
    miraDuplicats(c);
  };
  if (S.dup) pintaDuplicats();
};
async function miraDuplicats(c) {
    S.dup = null; S.dupQuina = c; S.dupDec = {};
    const posa = (r, enMarxa) => {
      r.grups.forEach((g, i) => { if (!S.dupDec[i]) S.dupDec[i] = { on: g.segur !== false, conserva: g.fitxers[0].path }; });
      const abans = S.dup ? S.dup.grups.length : -1;
      S.dup = { ...r, enMarxa };
      if (S.vista === "duplicats" && (abans !== r.grups.length || !enMarxa)) pintaDuplicats();
    };
    // els grups van sortint a mesura que es troben
    const e = await feina("duplicats", { quina: c, _titol: "Buscant duplicats" }, { enParcial: (acum) => posa(acum, true) });
    if (teResultat(e)) posa(e.resultat, false);
    return e;
}
function pintaDuplicats() {
  const G = S.dup.grups;
  const grup = (g, i) => `<div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-g="${i}" ${S.dupDec[i].on ? "checked" : ""}><b>Netejar aquest grup</b></label>
      <span class="petit suau" style="flex:1">${h(g.motiu || "")}</span><button class="btn fantasma" data-nodup="${i}" title="No són la mateixa cançó: no me les tornis a ensenyar">No és un duplicat</button></div>
      <table class="taula"><tbody>${g.fitxers.map((f) => `<tr><td style="width:30px"><input type="radio" name="g${i}" data-gi="${i}" value="${h(f.path)}" ${S.dupDec[i].conserva === f.path ? "checked" : ""}></td>
        <td>${h(f.nom)}<div class="petit"><span class="etiqueta ${f.carpeta.startsWith(S.ini.noms.coleccio) ? "ok" : ""}">${h(f.carpeta)}</span></div></td><td class="num">${f.dur ? mmss(f.dur) : ""}</td><td class="num">${f.br} kbps</td><td class="num">${f.mb} MB</td><td>${khzBarra(f.khz, S.ini.config.qualitat.khz_minim)}</td>
        <td>${!S.dupDec[i].on ? "" : S.dupDec[i].conserva === f.path ? `<span class="etiqueta ok">es queda</span>` : `<span class="etiqueta err">a la paperera</span>`}</td><td class="acc">${botonsFitxer(f.path)}</td></tr>`).join("")}</tbody></table></div>`;
  const vius = G.map((g, i) => [g, i]).filter(([, i]) => !S.dupDec[i].fora);
  const segurs = vius.filter(([g]) => g.segur !== false), dubtosos = vius.filter(([g]) => g.segur === false);
  $("#d-res").innerHTML = `<div class="fila mb">${S.dup.enMarxa ? `<div class="vinil petit gira"><span></span></div>` : ""}<h2 style="margin:0">${S.dup.enMarxa ? "Buscant... " : ""}${segurs.length} ${segurs.length === 1 ? "duplicat segur" : "duplicats segurs"}${dubtosos.length ? ` i ${dubtosos.length} per mirar` : ""}</h2><span class="espai"></span>${vius.length ? `<button class="btn fantasma" data-marca="dup">${ico("check")}Marca els segurs</button><button class="btn fantasma" data-desmarca="dup">Desmarca-ho tot</button>` : ""}</div>
    ${segurs.map(([g, i]) => grup(g, i)).join("")}
    ${dubtosos.length ? `<h2 style="margin-top:28px">Per mirar</h2><p class="suau mb">Aquestes no són segures i surten desmarcades. Escolta-les i marca només les que siguin repetides.</p>${dubtosos.map(([g, i]) => grup(g, i)).join("")}` : ""}
    ${vius.length ? `<div class="barra-accio"><span class="espai"></span><button class="btn prim gran" id="d-aplica">Netejar els grups marcats</button></div>` : S.dup.enMarxa ? "" : `<div class="targeta suau">Cap duplicat. Ben endreçat!</div>`}`;
  if (vius.length) {
    $("[data-marca='dup']").onclick = () => { segurs.forEach(([, i]) => (S.dupDec[i].on = true)); pintaDuplicats(); };
    $("[data-desmarca='dup']").onclick = () => { G.forEach((g, i) => (S.dupDec[i].on = false)); pintaDuplicats(); };
  }
  $$("input[data-g]").forEach((x) => (x.onchange = () => { S.dupDec[+x.dataset.g].on = x.checked; pintaDuplicats(); }));
  $$("[data-nodup]").forEach((x) => (x.onclick = async () => {
    const i = +x.dataset.nodup;
    await api().duplicats_descarta(G[i].fitxers.map((f) => f.path));
    S.dupDec[i].on = false; S.dupDec[i].fora = true; pintaDuplicats();
  }));
  $$("input[data-gi]").forEach((x) => (x.onchange = () => { S.dupDec[+x.dataset.gi].conserva = x.value; pintaDuplicats(); }));
  if ($("#d-aplica")) $("#d-aplica").onclick = async () => {
    const decisions = G.map((g, i) => ({ conserva: S.dupDec[i].conserva, treu: g.fitxers.map((f) => f.path).filter((p) => p !== S.dupDec[i].conserva), on: S.dupDec[i].on && !S.dupDec[i].fora })).filter((d) => d.on);
    if (!decisions.length) return toast("Marca algun grup.", "avis");
    deixaAnar(decisions.flatMap((d) => [d.conserva, ...d.treu]));
    const e = await feina("duplicats_aplica", { quina: S.dupQuina, decisions, _titol: "Netejant duplicats" });
    if (teResultat(e)) { toast(`${e.resultat.moguts} còpies a la paperera de Windows.`, "ok"); S.moure = null; S.tauler = null; treuDeDuplicats(e.resultat.trets || []); }
  };
}
// el que ja no hi es surt dels grups; els que nomes tenen una canco ja estan arreglats (els altres es queden per mirar)
function treuDeDuplicats(trets) {
  const fora = new Set(trets);
  if (S.qualitat) S.qualitat.cancons = S.qualitat.cancons.filter((x) => !fora.has(x.path));
  if (!S.dup) return;
  S.dup.grups.forEach((g, i) => {
    g.fitxers = g.fitxers.filter((f) => !fora.has(f.path));
    const d = S.dupDec[i];
    if (g.fitxers.length < 2) { d.fora = true; d.on = false; } else if (fora.has(d.conserva)) d.conserva = g.fitxers[0].path;
  });
  if (S.vista !== "duplicats") return;
  if (S.venia === "punt" && !S.dup.grups.some((g, i) => !S.dupDec[i].fora)) mostra("punt"); else pintaDuplicats();
}
