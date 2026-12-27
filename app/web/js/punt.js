/* Musica - punt.js
   POSADA A PUNT (regla 68): un sol boto que mira tota la col.leccio (2 Musica) i diu que cal arreglar.
   No fa res de nou: engega, l'una darrere l'altra, les mateixes feines de Qualitat, Duplicats, Noms,
   Genere i energia i Dades d'Spotify, i cada linia obre la seva pantalla amb el que ha trobat (es pot
   comencar a arreglar una cosa mentre es miren les altres). Res no es toca fins que ho acceptes. */
"use strict";

S.punt = null;           // {passos: {id: {estat, n}}, corrent, para, quan}
const deCol = () => S.moure.files.filter((f) => f.lloc === "coleccio");
const senseDades = () => deCol().filter((f) => /\.mp3$/i.test(f.path) && (!f.caratula || !/^\d{4}/.test(f.any || "")));
const senseClassificar = () => { const en = deCol().filter((f) => !f.energia).length, ge = deCol().filter((f) => !f.genere || f.falta.includes("genere_llista")).length; return { en, ge }; };
/* Cada pas: que en diu, com es mira (torna la feina, o true si no calia), quantes n'hi ha (null = encara
   no se sap) i on s'arregla. L'ordre: primer el que es rapid. */
const PASSOS_PUNT = [
  { id: "noms", nom: "Noms", icona: "tag", que: (n) => `${num(n)} ${n === 1 ? "nom té" : "noms tenen"} coses de més («Remastered», BPM...)`, be: "Tots els noms estan bé",
    mira: () => llegeixMoure(!Object.keys(S.moureEdits).length || !S.moure), n: nomsPerFer, obre: () => mostra("noms") },
  { id: "qualitat", nom: "Qualitat", icona: "qualitat", que: (n) => `${num(n)} ${n === 1 ? "sona" : "sonen"} pitjor del que diuen`, be: "Totes sonen bé",
    mira: () => miraQualitat(["coleccio"]), n: () => S.qualitat && S.qualitat.cancons.filter((x) => x.dubtosa).length, obre: () => mostra("qualitat") },
  { id: "duplicats", nom: "Duplicats", icona: "duplicats", que: (n) => `${num(n)} ${n === 1 ? "cançó pot estar repetida" : "cançons poden estar repetides"}`, be: "Cap cançó repetida",
    mira: () => miraDuplicats(["coleccio"]), n: () => S.dup && S.dup.grups.filter((g, i) => !(S.dupDec[i] || {}).fora).length, obre: () => mostra("duplicats") },
  { id: "generes", nom: "Gènere i energia", icona: "estrella", que: (n) => `${num(n)} ${n === 1 ? "cançó amb proposta" : "cançons amb proposta"}, per a les que no en tenen`, be: "No tinc cap proposta nova",
    mira: async () => {
      const x = senseClassificar(), camps = [teLlista() && x.ge && "genere", x.en && "energia"].filter(Boolean);
      if (!camps.length) { S.gen = { propostes: [], dec: {}, fetes: new Set() }; return true; }
      return proposaGeneres({ carpetes: ["coleccio"], camps });
    },
    n: () => S.gen && S.gen.propostes.filter((p) => !S.gen.fetes.has(p.path) && (p.genere || p.energia)).length, obre: () => mostra("generes") },
  { id: "dades", nom: "Dades d'Spotify", icona: "spotify", que: (n) => `He trobat l'any o la caràtula de ${num(n)} que no en tenien`, be: "No hi ha res per completar",
    mira: async () => {
      const paths = senseDades().map((f) => f.path);
      if (!paths.length) { S.etiq = { propostes: [], feina_id: null }; S.etiqDec = {}; S.etiqFets = new Set(); return true; }
      return miraDades(["coleccio"], ["any", "caratula"], paths);
    },
    n: () => S.etiq && etiqPendents().length, obre: () => mostra("etiquetes") },
];
VISTES.punt = (comenca = false) => {
  vista().innerHTML = capEina("Posada a punt", `Miro totes les cançons de <b>${h(S.ini.noms.coleccio)}</b> i et dic què es pot arreglar. No canvio res fins que tu ho decideixes. El primer cop pot trigar una bona estona, perquè les escolto; després ja me'n recordo.`) + `<div id="pt-cont"></div>`;
  if (!S.punt && comenca) return posaAPunt();
  pintaPunt();
  // han canviat els fitxers (noms, repetides...): els noms que queden es tornen a comptar
  if (!S.moure && !S.punt?.corrent && (S.punt?.passos.noms || {}).estat === "fet") llegeixMoure(true).then(() => S.vista === "punt" && pintaPunt());
};
// 'seguir': nomes el que no s'havia acabat de mirar
async function posaAPunt(seguir = false) {
  if (S.punt && S.punt.corrent) return;
  const P = (S.punt = { passos: seguir && S.punt ? S.punt.passos : {}, corrent: null, para: false, quan: Date.now() });
  if (!seguir) { S.qualitat = null; S.dup = null; S.gen = null; S.etiq = null; }
  for (const pas of PASSOS_PUNT) {
    if ((P.passos[pas.id] || {}).estat === "fet") continue;
    P.corrent = pas.id; P.passos[pas.id] = { estat: "corrent" };
    if (S.vista === "punt") pintaPunt();
    let e = null;
    try { e = await pas.mira(); } catch (err) { console.error(err); }
    P.passos[pas.id] = { estat: e === true || (e && e.estat === "fet") ? "fet" : e && e.estat === "aturada" ? "mig" : "error" };
    if (pas.id === "noms" && P.passos.noms.estat !== "fet") { P.errorCarpetes = S.moureError; break; }     // sense carpetes no hi ha res per mirar
    if (P.para || (e && e.estat === "aturada")) break;
  }
  P.corrent = null;
  if (S.vista === "punt") pintaPunt();
  else if (Object.values(P.passos).every((x) => x.estat === "fet")) toast("<b>Posada a punt:</b> ja ho he mirat tot.<br><small>Clica per veure què cal arreglar</small>", "ok", () => mostra("punt"));
}
// amb resultat, la pantalla nomes ensenya el que s'ha trobat (el selector de carpetes hi confondria: s'ha mirat 2 Musica)
function obrePas(id, ambResultat) {
  PASSOS_PUNT.find((x) => x.id === id).obre();
  if (!ambResultat || !$(".llanca", vista())) return;
  vista().classList.add("nomes-resultat");
  $(".cap", vista()).insertAdjacentHTML("beforeend", `<button class="btn petit fantasma" id="pt-altres">Altres carpetes i opcions</button>`);
  $("#pt-altres").onclick = () => { vista().classList.remove("nomes-resultat"); $("#pt-altres").remove(); };
}
const feinaPunt = () => S.ordreFeines.map((id) => S.feines[id]).find((R) => R && ["qualitat", "duplicats", "classifica", "etiquetar"].includes(R.tipus) && ["corrent", "en_cua"].includes(R.estat));
// el que ha trobat, tambe al costat de cada eina del menu
function xipsPunt() {
  $$("[data-xip]").forEach((b) => {
    const x = PASSOS_PUNT.find((y) => y.id === b.dataset.xip), n = S.punt ? x.n() : 0;
    b.hidden = !(n > 0); b.textContent = n > 0 ? num(n) : "";
  });
}
function pintaPunt() {
  xipsPunt();
  const c = $("#pt-cont");
  if (!c) return;
  const P = S.punt;
  if (!P) {
    c.innerHTML = `<div class="targeta ara"><div class="ara-txt"><h2>Miro la teva col·lecció?</h2><p>${PASSOS_PUNT.map((x) => x.nom).join(", ")}. Pots fer altres coses mentrestant i aturar-ho quan vulguis.</p></div><div class="ara-b"><button class="btn prim gran" id="pt-va">${ico("estrella")}Comença</button></div></div>`;
    $("#pt-va").onclick = () => posaAPunt();
    return;
  }
  const falten = PASSOS_PUNT.filter((x) => (P.passos[x.id] || {}).estat !== "fet");
  c.innerHTML = `${P.errorCarpetes ? noLlegida(P.errorCarpetes) : ""}
    <div class="fila mb"><span class="suau" id="pt-estat">${P.corrent ? "Mirant la col·lecció... Pots anar arreglant el que ja ha sortit." : falten.length ? "S'ha quedat a mitges." : "Ja ho he mirat tot."}</span><span class="espai"></span>
      ${P.corrent ? `<button class="btn" id="pt-para">${ico("x")}Atura-ho</button>` : `${falten.length ? `<button class="btn prim" id="pt-segueix">${ico("play")}Mirar el que falta</button>` : ""}<button class="btn" id="pt-torna">${ico("refresca")}Tornar a mirar-ho tot</button>`}</div>
    <div class="targeta punt-l">${PASSOS_PUNT.map((x) => {
      const e = (P.passos[x.id] || {}).estat || "", n = x.n(), hi_ha = n > 0;
      const text = hi_ha ? h(x.que(n)) : e === "corrent" ? "Mirant..." : e === "fet" ? (n == null ? "Tornant a comptar..." : x.be) : e === "error" ? "No ho he pogut mirar (el motiu és a Activitat)" : e === "mig" ? "A mitges" : "Esperant torn";
      const extra = x.id === "generes" && !teLlista() ? ` <button class="btn petit" data-pt-llista>Fer primer la teva llista de gèneres</button>` : "";
      return `<div class="pt-fila ${hi_ha ? "cal" : e === "fet" ? "be" : ""}"><span class="pt-ico">${e === "corrent" ? `<span class="vinil petit gira"><span></span></span>` : ico(e === "fet" && !hi_ha ? "check" : x.icona)}</span>
        <div class="pt-txt"><b>${x.nom}</b><small>${text}${extra}</small><small class="apagat" ${e === "corrent" ? `id="pt-viu"` : ""}></small></div>
        ${hi_ha ? `<button class="btn" data-pt="${x.id}" data-res="1">Veure-ho</button>` : `<button class="btn fantasma" data-pt="${x.id}" title="Per triar altres carpetes o altres opcions">Obrir</button>`}</div>`;
    }).join("")}</div>`;
  $$("[data-pt-llista]", c).forEach((b) => (b.onclick = () => mostra("llistes", "dj")));
  $$("[data-pt]", c).forEach((b) => (b.onclick = () => obrePas(b.dataset.pt, b.dataset.res)));
  if ($("#pt-para")) $("#pt-para").onclick = () => { P.para = true; const R = feinaPunt(); if (R) api().elimina(R.id); $("#pt-para").disabled = true; };
  if ($("#pt-segueix")) $("#pt-segueix").onclick = () => posaAPunt(true);
  if ($("#pt-torna")) $("#pt-torna").onclick = () => posaAPunt();
}
// per on va i quantes n'ha trobat fins ara (sense tornar a pintar els botons si no cal)
setInterval(() => {
  if (S.vista !== "punt" || !S.punt || !S.punt.corrent) return;
  const total = PASSOS_PUNT.map((x) => x.n()).join();
  if (total !== S._ptN) { S._ptN = total; pintaPunt(); }
  const R = feinaPunt(), e = R && R.e;
  if ($("#pt-viu")) $("#pt-viu").textContent = !R ? "" : R.estat === "en_cua" ? "A la cua: començarà quan acabi el que hi ha en marxa" : e && e.total ? `${num(e.fet)} de ${num(e.total)}` : "";
}, 800);
