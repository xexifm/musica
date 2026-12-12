/* Musica - etiquetes.js
   Etiquetes (proposar i aplicar). */
"use strict";

/* ================================================================== ETIQUETES */
VISTES.etiquetes = async () => {
  const bk = S.ini.backup;
  vista().innerHTML = capEina("Dades d'Spotify", "Busco cada cançó a Spotify (i, si no hi és, a iTunes i MusicBrainz) i et proposo l'<b>any</b>, la <b>caràtula</b> i el <b>títol i artista</b> bons, i treure la brossa de les etiquetes. Tu tries què s'aplica. L'energia i el gènere van a <b>Gènere i energia</b> (o a mà a <b>Biblioteca</b>): aquí no es toquen mai (ni el BPM ni la tonalitat).", "etiquetes",
    bk ? `<button class="btn" id="e-desfes" title="Còpia del ${h(bk.quan)}">Desfer l'últim (${bk.n} fitxers)</button>` : "") + `
    <div class="targeta mb"><div class="barra-carpetes mb"><span class="suau">Carpetes:</span>${triaCarpetes("etiquetes", ["noves"])}</div>
      <div class="fila"><span class="suau">Què miro:</span><div class="pastilles" id="e-camps">${[["titol", "Títol i artista"], ["any", "Any"], ["caratula", "Caràtula"], ["brossa", "Treure brossa"]].map(([v, t]) => `<span class="pastilla ${(S.etiqCamps || ["any", "caratula", "brossa"]).includes(v) ? "on" : ""}" data-v="${v}">${t}</span>`).join("")}</div>
      <span class="espai"></span><button class="btn prim" id="e-proposa">${ico("etiqueta")}Proposar canvis</button></div></div>
    <div id="e-res"></div>`;
  lligaTriaCarpetes("etiquetes");
  $$("#e-camps .pastilla").forEach((p) => (p.onclick = () => p.classList.toggle("on")));
  if ($("#e-desfes")) $("#e-desfes").onclick = async () => {
    if (!(await confirma("Desfer l'últim etiquetatge", `Tornaré a posar els camps de text tal com eren el ${h(bk.quan)} (${bk.n} fitxers). Les caràtules no es poden desfer.`, "Desfer"))) return;
    const e = await feina("desfes", { _titol: "Desfent l'últim etiquetatge" });
    if (teResultat(e)) toast(`${e.resultat.restaurats} fitxers restaurats.`, "ok");
  };
  if (S.etiq && S.etiq.buscant) { $("#e-proposa").disabled = true; $("#e-proposa").lastChild.textContent = "Buscant..."; }
  $("#e-proposa").onclick = async () => {
    const camps = $$("#e-camps .pastilla.on").map((p) => p.dataset.v);
    if (!camps.length) return toast("Tria què vols repassar.", "avis");
    const c = carpetesTriades("etiquetes");
    if (!c.length) return toast("Tria alguna carpeta.", "avis");
    S.etiqCamps = camps;
    S.etiq = { propostes: [], feina_id: null, buscant: true }; S.etiqDec = {}; S.etiqFets = new Set();
    $("#e-proposa").disabled = true;
    pintaEtiquetes();
    // les propostes van sortint a mesura que es troben, i les pots aplicar sense esperar
    const e = await feina("etiquetar", { quina: c, camps, _titol: "Buscant dades a Spotify" }, {
      enParcial: (acum) => {
        if (!S.etiq || !S.etiq.buscant) return;
        S.etiq.feina_id = acum.feina_id;
        const nous = (acum.propostes || []).slice(S.etiq.propostes.length);
        nous.forEach((p) => { S.etiqDec[p.path] = Object.fromEntries(Object.keys(p.canvis).map((k) => [k, true])); });
        S.etiq.propostes.push(...nous);
        if (S.vista === "etiquetes") afegeixPropostes(nous);
      },
    });
    if (!S.etiq) return;
    S.etiq.buscant = false;
    if ($("#e-proposa")) $("#e-proposa").disabled = false;
    if (teResultat(e)) {
      S.etiq.feina_id = e.resultat.feina_id;
      const nous = e.resultat.propostes.slice(S.etiq.propostes.length);
      nous.forEach((p) => { S.etiqDec[p.path] = Object.fromEntries(Object.keys(p.canvis).map((k) => [k, true])); });
      S.etiq.propostes.push(...nous);
    }
    if (S.vista === "etiquetes") pintaEtiquetes();
  };
  if (S.etiq) pintaEtiquetes();
};

function targetaProposta(p, i) {
  const img = (m, t) => `<figure>${m && m.src ? `<img src="${m.src}">` : `<div class="buit">cap</div>`}<figcaption>${t}${m && m.w ? ` · ${m.w}×${m.h} · ${m.kb} KB` : ""}</figcaption></figure>`;
  const d = S.etiqDec[p.path] || {};
  return `<div class="targeta proposta" data-prop="${i}"><div class="fila"><b>${h(p.nom)}</b><span class="espai"></span>${botonsFitxer(p.path, { track: { artista: p.artista, titol: p.titol } })}<button class="ico" title="Descartar-ho: no m'ho tornis a proposar" data-descarta="${i}">${ico("x")}</button></div>
      ${p.canvis.titol ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="titol" ${d.titol ? "checked" : ""}><span class="suau">Títol/artista</span><div class="de-a"><span class="vell">${h(p.canvis.titol.actual)}</span>→<span class="nou">${h(p.canvis.titol.proposat)}</span><span class="apagat petit">${h(p.canvis.titol.font)}</span></div></div>` : ""}
      ${p.canvis.any ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="any" ${d.any ? "checked" : ""}><span class="suau">Any</span><div class="de-a"><span class="vell">${h(p.canvis.any.actual || "(buit)")}</span>→<span class="nou">${h(p.canvis.any.proposat)}</span><span class="apagat petit">${h(p.canvis.any.font)}</span></div></div>` : ""}
      ${p.canvis.caratula ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="caratula" ${d.caratula ? "checked" : ""}><span class="suau">Caràtula</span><div class="caratules">${img(p.canvis.caratula.actual, "la teva")}<span class="suau">→</span>${img(p.canvis.caratula.proposat, "proposada")}</div></div>` : ""}
      ${p.canvis.brossa ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="brossa" ${d.brossa ? "checked" : ""}><span class="suau">Brossa</span><div class="de-a"><span class="mono apagat">${h(p.canvis.brossa.camps.join(", "))}</span></div></div>` : ""}
    </div>`;
}
const etiqPendents = () => S.etiq.propostes.filter((p) => !S.etiqFets.has(p.path));
const etiqNCanvis = () => etiqPendents().reduce((a, p) => a + Object.values(S.etiqDec[p.path] || {}).filter(Boolean).length, 0);
function etiqCapcalera() {
  const n = etiqPendents().length;
  return S.etiq.buscant
    ? `<div class="vinil petit gira"><span></span></div><h2 style="margin:0">Buscant... ${n} amb canvis fins ara</h2><span class="suau petit">Ja les pots revisar i aplicar: no cal esperar que acabi.</span>`
    : `<h2 style="margin:0">${n} fitxers amb canvis proposats</h2>`;
}
// els canvis que descartes no es tornen a proposar (es recorda la canco, el camp i el valor)
const clausDescart = (p, camps) => camps.map((k) => p.canvis[k] && p.canvis[k].descart).filter(Boolean);
function lligaTargetes(arrel) {
  $$("input[data-k]", arrel).forEach((x) => (x.onchange = () => {
    S.etiqDec[S.etiq.propostes[+x.dataset.i].path][x.dataset.k] = x.checked;
    $("#e-n").textContent = etiqNCanvis();
  }));
  $$("[data-descarta]", arrel).forEach((b) => (b.onclick = async () => {
    const p = S.etiq.propostes[+b.dataset.descarta];
    await api().descarta_etiquetes(clausDescart(p, Object.keys(p.canvis)));
    S.etiqFets.add(p.path);
    b.closest(".proposta").remove();
    $("#e-cap").innerHTML = etiqCapcalera();
    $("#e-n").textContent = etiqNCanvis();
    toast("Descartat: no t'ho tornaré a proposar.", "ok");
  }));
}
function afegeixPropostes(nous) {
  const llista = $("#e-llista");
  if (!llista) return pintaEtiquetes();
  const ini = S.etiq.propostes.length - nous.length;
  const tmp = document.createElement("div");
  tmp.innerHTML = nous.map((p, j) => targetaProposta(p, ini + j)).join("");
  lligaTargetes(tmp);
  $("#e-buit") && $("#e-buit").remove();
  llista.append(...tmp.children);
  $("#e-cap").innerHTML = etiqCapcalera();
  $("#e-n").textContent = etiqNCanvis();
}
function pintaEtiquetes() {
  const P = S.etiq.propostes;
  const pend = P.map((p, i) => [p, i]).filter(([p]) => !S.etiqFets.has(p.path));
  $("#e-res").innerHTML = `
    <div class="fila mb" id="e-cap-fila"><div class="fila" id="e-cap">${etiqCapcalera()}</div><span class="espai"></span>${botonsMarca("etiq")}</div>
    <div id="e-llista">${pend.map(([p, i]) => targetaProposta(p, i)).join("")}</div>
    ${pend.length ? "" : `<div class="targeta suau" id="e-buit">${S.etiq.buscant ? "Encara no n'he trobat cap amb canvis. Van sortint aquí a mesura que les trobo." : "Res a proposar: tot està com toca."}</div>`}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="e-n">${etiqNCanvis()}</b> canvis marcats</span><span class="espai"></span><button class="btn prim gran" id="e-aplica">${ico("check")}Aplicar els marcats</button></div>`;
  lligaTargetes($("#e-res"));
  const totes = (v) => () => { etiqPendents().forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = v))); pintaEtiquetes(); };
  $("[data-marca='etiq']").onclick = totes(true);
  $("[data-desmarca='etiq']").onclick = totes(false);
  $("#e-aplica").onclick = async () => {
    const decisions = etiqPendents().map((p) => ({ path: p.path, ...S.etiqDec[p.path] })).filter((d) => d.titol || d.any || d.caratula || d.brossa);
    if (!decisions.length) return toast("No hi ha cap canvi marcat.", "avis");
    if (!S.etiq.feina_id) return toast("Encara no hi ha cap proposta.", "avis");
    const e = await feina("etiquetar_aplica", { feina_id: S.etiq.feina_id, decisions, _titol: "Aplicant etiquetes" });
    if (teResultat(e)) {
      // el que has desmarcat d'aquestes, no es torna a proposar
      const treure = decisions.flatMap((d) => { const p = etiqPendents().find((x) => x.path === d.path); return p ? clausDescart(p, Object.keys(p.canvis).filter((k) => !d[k])) : []; });
      if (treure.length) api().descarta_etiquetes(treure);
      decisions.forEach((d) => S.etiqFets.add(d.path));      // les aplicades surten de la llista
      toast(`${e.resultat.fets.length} fitxers etiquetats.${S.etiq.buscant ? " Continuo buscant les altres." : ""}`, "ok");
      S.ini = await api().estat_inicial();
      if (S.vista === "etiquetes") pintaEtiquetes();
    }
  };
}
