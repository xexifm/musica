/* Musica - generes.js
   Gènere i energia (ronda 12): la teva llista de gèneres i les propostes per cançó.
   El programa proposa; tu escoltes (botonsFitxer a cada fila) i decideixes. */
"use strict";

S.gen = null;          // {propostes, buscant, dec: {path: {genere: {on, v, tocat}, energia: {...}}}, fetes: Set}
S.genEdit = null;      // la llista de gèneres que s'està editant [{nom, families, n?, pct?, exemples?}]
S.genFam = null;       // les famílies d'estil (api.families_generes)
S.genLim = 300;

VISTES.generes = async () => {
  const cl = S.ini.config.classificacio || {};
  vista().innerHTML = capEina("Gènere i energia", "Et proposo el <b>gènere</b> (d'una llista teva, de gèneres ben diferents) i l'<b>energia</b> (+2 a +5) de cada cançó. Escolta-la i decideix: no es toca res fins que no ho apliques.", "generes", teLlista() ? `<button class="btn" id="g-la-llista">${ico("llistes")}La meva llista de gèneres</button>` : "") + `
    ${teLlista() ? "" : `<div class="targeta mb" id="g-llista"></div>`}
    <div class="targeta mb llanca"><div class="barra-carpetes mb"><span class="suau">Carpetes:</span>${triaCarpetes("generes", ["noves", "coleccio"])}</div>
      <div class="fila g-opcions"><span class="suau">Què proposo:</span><div class="pastilles" id="g-camps">${[["genere", "Gènere"], ["energia", "Energia"]].map(([v, t]) => `<span class="pastilla ${(S.genCamps || ["genere", "energia"]).includes(v) ? "on" : ""}" data-v="${v}">${t}</span>`).join("")}</div>
        <label class="fila petit suau" title="Per defecte no: les que ja has classificat tu no es toquen, i d'elles n'aprenc"><input type="checkbox" id="g-totes-gen" ${S.genTotesGen ? "checked" : ""}>També les que ja he classificat jo</label>
        <label class="fila petit suau" title="Per defecte només a les que no en tenen (les que ja tenen energia les has posat tu)"><input type="checkbox" id="g-totes" ${S.genTotes ? "checked" : ""}>També les que ja tenen energia</label>
        <span class="espai"></span><button class="btn prim" id="g-proposa">${ico("estrella")}Proposar</button></div></div>
    <div id="g-res"></div>`;
  if ($("#g-la-llista")) $("#g-la-llista").onclick = () => mostra("llistes", "dj");
  lligaTriaCarpetes("generes");
  $$("#g-camps .pastilla").forEach((p) => (p.onclick = () => p.classList.toggle("on")));
  if (S.gen && S.gen.buscant) $("#g-proposa").disabled = true;
  $("#g-proposa").onclick = () => proposaGeneres();
  if (!S.genFam) S.genFam = await api().families_generes();
  pintaLlistaGeneres();
  if (S.gen) pintaPropostesGen();
};

const minimGen = () => parseFloat((S.ini.config.classificacio || {}).minim ?? 7.5);
const generesDesats = () => ((S.ini.config.classificacio || {}).generes || []).map(ambSubs);
// gènere (les llistes) > 1-3 subgèneres (el que va a l'etiqueta Gènere). Les llistes d'abans: un subgènere = el gènere
const ambSubs = (g) => ({ ...g, subgeneres: (g.subgeneres && g.subgeneres.length ? g.subgeneres : [{ nom: g.nom, families: g.families || [] }]).map((x) => ({ ...x, families: [...(x.families || [])] })) });
const famsDe = (g) => g.subgeneres.flatMap((x) => x.families);
// el que la llista intel·ligent del rekordbox ("Gènere conté House") no recolliria bé
function avisSub(g, x, tots) {
  const n = x.nom.toLowerCase(), gn = g.nom.trim().toLowerCase();
  if (gn && !n.includes(gn)) return `No porta «${h(g.nom)}»: la llista intel·ligent «Gènere conté ${h(g.nom)}» no la recollirà.`;
  const altre = tots.find((o) => o !== g && o.nom.trim() && n.includes(o.nom.trim().toLowerCase()) && !gn.includes(o.nom.trim().toLowerCase()));
  return altre ? `Conté «${h(altre.nom)}»: també sortiria a la llista intel·ligent de ${h(altre.nom)}.` : "";
}
const nomFamilia = (k) => ((S.genFam || []).find((f) => f.clau === k) || { nom: k }).nom;

/* ------------------------------------------------------------------ la teva llista */
function pintaLlistaGeneres() {
  const c = $("#g-llista");
  if (!c) return;
  if (S.genEdit) return pintaEditorGeneres(c);
  const G = generesDesats();
  if (S.genProp && S.genProp.buscant) {
    c.innerHTML = `<div class="fila"><div class="vinil petit gira"><span></span></div><div><b>Mirant de quin estil és la teva música...</b><div class="suau petit">Busco cada artista a ${fontsGeneres()}. La primera vegada triga una estona (després ho recorda). Ho pots seguir a Activitat.</div></div></div>`;
    return;
  }
  if (!G.length) {
    c.innerHTML = `<div class="fila"><div><h2 style="margin:0">Primer: la teva llista de gèneres</h2>
        <p class="suau petit" style="margin:4px 0 0">Escolto com sona cada cançó, miro què en diu internet (${fontsGeneres()}) i et proposo <b>uns 10 gèneres</b> tan diferents entre ells com es pugui, cada un amb <b>1 a 3 subgèneres</b> (House: Tech House, Deep House...). El gènere és la llista; el subgènere, el que va a l'etiqueta. Tu els reanomenes, ajuntes o treus. Els gèneres que tens ara no els faig servir.</p></div>
      <span class="espai"></span><button class="btn prim" id="g-prop-llista">${ico("estrella")}Proposa'm una llista</button></div>`;
  } else {
    c.innerHTML = `<div class="fila"><h2 style="margin:0">Els teus gèneres <span class="sec-n">${G.length}</span></h2><span class="espai"></span>
        <button class="btn" id="g-edita">Editar</button><button class="btn" id="g-prop-llista">${ico("refresca")}Tornar a proposar</button></div>
      <p class="suau petit" style="margin:4px 0 8px">Cada <b>gènere</b> és una llista (al rekordbox i, amb «${h(prefixDJ())}», a Spotify). A l'etiqueta Gènere de cada cançó hi va el <b>subgènere</b>, o el gènere sol si no és de cap.</p>
      <div id="g-estat" class="mb">${htmlEstatGeneres()}</div>
      <div class="ge-resum">${G.map((g) => `<div><b>${h(g.nom)}</b><span class="suau">${g.subgeneres.map((x) => h(x.nom)).join(" · ")}</span></div>`).join("")}</div>`;
    // _abans: com es deia, per canviar-ho també a les cançons que ja el porten
    $("#g-edita").onclick = () => { S.genEdit = G.map(ambSubs).map((g) => ({ ...g, _abans: g.nom, subgeneres: g.subgeneres.map((x) => ({ ...x, _abans: x.nom })) })); pintaLlistaGeneres(); };
    lligaEstatGeneres();
    if (!S.genEstat) llegeixEstatGeneres();
  }
  $("#g-prop-llista").onclick = proposaLlista;
}
/* quantes en tens de classificades (1 Noves i 2 Música) i el botó per fer les que falten */
async function llegeixEstatGeneres() {
  S.genEstat = await api().estat_generes();
  const c = $("#g-estat");
  if (c) { c.innerHTML = htmlEstatGeneres(); lligaEstatGeneres(); }
}
function htmlEstatGeneres() {
  const E = S.genEstat;
  if (!E) return `<span class="suau petit">Mirant quantes cançons tens classificades...</span>`;
  if (!E.total) return "";
  const falten = E.total - E.genere, enEn = E.total - E.energia, buscant = S.gen && S.gen.buscant;
  return `<div class="fila"><div class="ge-barra" style="flex:1" title="${num(E.genere)} de ${num(E.total)} cançons amb un gènere de la teva llista"><i style="width:${Math.max(1, (100 * E.genere) / E.total)}%"></i><span>${num(E.genere)} de ${num(E.total)} classificades</span></div>
    ${falten || enEn ? `<button class="btn prim" id="g-falten" ${buscant ? "disabled" : ""}>${ico("estrella")}Classificar les que falten</button>` : `<span class="etiqueta ok">tot classificat</span>`}</div>
    ${falten || enEn ? `<div class="suau petit mt">Sense gènere de la llista: <b>${num(falten)}</b> · sense energia: <b>${num(enEn)}</b>. Te'ls proposo i tu decideixes.</div>` : ""}`;
}
function lligaEstatGeneres() {
  if ($("#g-falten")) $("#g-falten").onclick = classificaTot;
}
// les propostes surten a la seva pantalla (Biblioteca > Posada a punt > Gènere i energia)
function classificaTot() {
  mostra("generes");
  return proposaGeneres({ carpetes: ["noves", "coleccio"], camps: ["genere", "energia"] });
}
// les fonts d'internet que es fan servir (Last.fm i Discogs nomes si hi ha clau/token)
function fontsGeneres() {
  const c = S.ini.config.classificacio || {};
  return ["Deezer", c.discogs_token_posat && "Discogs", c.lastfm_key_posat && "Last.fm", "Spotify", "MusicBrainz"].filter(Boolean).join(", ");
}
async function proposaLlista() {
  S.genProp = { buscant: true };
  pintaLlistaGeneres();
  const e = await feina("generes_proposa", { quina: ["noves", "coleccio"], _titol: "Proposant la teva llista de gèneres" });
  S.genProp = null;
  if (teResultat(e) && e.resultat.grups.length) {
    S.genEdit = e.resultat.grups.map(ambSubs);
    S.genSense = e.resultat.sense;
    S.genNoMirats = e.resultat.no_mirats || 0;
  } else if (teResultat(e)) toast("No he trobat etiquetes d'estil a internet per a cap artista. Comprova la connexió (o posa un token de Discogs a Configuració, és gratis).", "avis");
  pintaLlistaGeneres();
}
function pintaEditorGeneres(c) {
  const E = S.genEdit;
  const usades = new Set(E.flatMap(famsDe));
  const lliures = (S.genFam || []).filter((f) => !usades.has(f.clau));
  const total = E.reduce((s, g) => s + (g.n || 0), 0);
  const maxN = Math.max(...E.map((x) => x.n || 0), 1);
  const famTria = (i, j) => lliures.length ? `<select class="ge-afeg" data-gi="${i}" data-si="${j}"><option value="">+ família...</option>${lliures.map((f) => `<option value="${f.clau}">${h(f.nom)}</option>`).join("")}</select>` : "";
  c.innerHTML = `<div class="fila mb"><h2 style="margin:0">La teva llista de gèneres <span class="sec-n">${E.length}</span></h2><span class="espai"></span>
      <button class="btn fantasma" id="ge-cancel">Cancel·lar</button><button class="btn prim" id="ge-desa">${ico("check")}Desar aquesta llista</button></div>
    <p class="suau petit">Cada <b>gènere</b> (uns 10, ben diferents) és una llista; a dins, <b>1 a 3 subgèneres</b>: és el que va a l'etiqueta Gènere. Posa el nom del gènere dins del subgènere (Tech <b>House</b>, Reggaeton <b>Llatí</b>) perquè la llista intel·ligent del rekordbox «Gènere conté House» les reculli totes. Les <b>famílies d'estil</b> són els sons que sé distingir: les pots moure d'un gènere a un altre.${total ? " La barra és quantes cançons teves hi entren." : ""}${S.genSense ? ` <span class="apagat">${num(S.genSense)} cançons no les he pogut escoltar ni trobar a internet.</span>` : ""}</p>
    ${S.genNoMirats ? `<div class="avis-caixa petit mb"><b>${num(S.genNoMirats)} artistes no s'han pogut mirar</b>: les fonts d'internet no responien (passa a vegades). Aquesta proposta és incompleta. Torna a clicar «Tornar a proposar» d'aquí una estona: els que ja s'han mirat no es tornen a buscar, i anirà molt més de pressa.</div>` : ""}
    <div class="ge-llista">${E.map((g, i) => `<div class="ge-fila">
        <div class="ge-cap"><input type="text" class="ge-nom" data-gi="${i}" value="${h(g.nom)}">
          ${total ? `<div class="ge-barra" title="${num(g.n)} cançons"><i style="width:${Math.max(2, (100 * (g.n || 0)) / maxN)}%"></i><span>${num(g.n || 0)}${g.pct != null ? ` · ${g.pct}%` : ""}</span></div>` : ""}
          <span class="espai"></span>
          <select class="ge-ajunta" data-gi="${i}" title="Ajuntar aquest gènere amb un altre"><option value="">Ajuntar amb...</option>${E.map((x, j) => (j === i ? "" : `<option value="${j}">${h(x.nom)}</option>`)).join("")}</select>
          <button class="ico" title="Treure aquest gènere" data-treu-gen="${i}">${ico("x")}</button></div>
        <div class="ge-subs">${g.subgeneres.map((x, j) => { const av = avisSub(g, x, E); return `<div class="ge-sub">
            <div class="ge-snom"><input type="text" data-gi="${i}" data-si="${j}" value="${h(x.nom)}" class="${av ? "avis" : ""}">${av ? `<div class="ge-avis petit">${av}</div>` : ""}</div>
            <div class="ge-fam">${x.families.map((k) => `<span class="etiqueta">${h(nomFamilia(k))}<button class="ico mini" title="Treure-la d'aquest subgènere" data-treu-fam="${i}:${j}:${k}">${ico("x")}</button></span>`).join("")}${famTria(i, j)}</div>
            ${g.subgeneres.length > 1 ? `<button class="ico" title="Treure aquest subgènere (les seves famílies passen al primer)" data-treu-sub="${i}:${j}">${ico("x")}</button>` : "<span></span>"}</div>`; }).join("")}
          ${g.subgeneres.length < 3 ? `<button class="btn petit fantasma ge-nousub" data-nou-sub="${i}">+ Subgènere</button>` : ""}</div>
        ${g.exemples && g.exemples.length ? `<div class="apagat petit">p. ex. ${h(g.exemples.slice(0, 5).join(", "))}</div>` : ""}</div>`).join("")}</div>
    ${lliures.length ? `<p class="avis-caixa petit mt">No són a cap gènere: ${lliures.map((f) => `<b>${h(f.nom)}</b>`).join(", ")}. Si t'arriba una cançó d'aquest estil, te la proposaré al gènere més semblant però amb pocs punts. Les pots posar on vulguis amb «+ família...».</p>` : ""}
    <div class="fila mt"><button class="btn" id="ge-nou">+ Afegir un gènere</button>${E.length < 8 || E.length > 10 ? `<span class="suau petit">Ara en tens ${E.length}: el millor són entre 8 i 10.</span>` : ""}</div>`;
  $$(".ge-nom", c).forEach((x) => {
    x.oninput = () => { E[+x.dataset.gi].nom = x.value; };
    x.onfocus = () => { x.dataset.vell = x.value; };
    // en canviar el nom del gènere, els subgèneres que el portaven el segueixen portant
    x.onchange = () => {
      const g = E[+x.dataset.gi], vell = (x.dataset.vell || "").trim(), nou = x.value.trim();
      if (vell && nou && vell !== nou) g.subgeneres.forEach((s) => { s.nom = s.nom.split(vell).join(nou); });
      pintaLlistaGeneres();
    };
  });
  $$(".ge-snom input", c).forEach((x) => {
    x.oninput = () => { E[+x.dataset.gi].subgeneres[+x.dataset.si].nom = x.value; };
    x.onchange = () => pintaLlistaGeneres();
  });
  $$("[data-treu-fam]", c).forEach((b) => (b.onclick = () => { const [i, j, k] = b.dataset.treuFam.split(":"); const x = E[+i].subgeneres[+j]; x.families = x.families.filter((f) => f !== k); pintaLlistaGeneres(); }));
  $$(".ge-afeg", c).forEach((s) => (s.onchange = () => { if (s.value) E[+s.dataset.gi].subgeneres[+s.dataset.si].families.push(s.value); pintaLlistaGeneres(); }));
  $$("[data-treu-sub]", c).forEach((b) => (b.onclick = () => {
    const [i, j] = b.dataset.treuSub.split(":").map(Number), subs = E[i].subgeneres;
    const [fora] = subs.splice(j, 1); subs[0].families.push(...fora.families);
    E[i]._tenia = [...(E[i]._tenia || []), fora._abans].filter(Boolean); pintaLlistaGeneres();
  }));
  $$("[data-nou-sub]", c).forEach((b) => (b.onclick = () => { const g = E[+b.dataset.nouSub]; g.subgeneres.push({ nom: `Nou ${g.nom}`, families: [] }); pintaLlistaGeneres(); }));
  $$(".ge-ajunta", c).forEach((s) => (s.onchange = () => {
    if (s.value === "") return;
    const a = E[+s.dataset.gi], b = E[+s.value];
    b.subgeneres.push(...a.subgeneres); b.n = (b.n || 0) + (a.n || 0); b.pct = b.pct != null && a.pct != null ? Math.round((b.pct + a.pct) * 10) / 10 : b.pct;
    b.exemples = [...(b.exemples || []), ...(a.exemples || [])];
    b._tenia = [...(b._tenia || []), ...(a._tenia || []), a._abans].filter(Boolean);   // les que portaven aquest nom passen a l'altre
    E.splice(+s.dataset.gi, 1); pintaLlistaGeneres();
    if (b.subgeneres.length > 3) toast(`${h(b.nom)} té ara ${b.subgeneres.length} subgèneres: el millor són 3 com a molt (ajunta'n o treu-ne).`, "avis");
  }));
  $$("[data-treu-gen]", c).forEach((b) => (b.onclick = () => { E.splice(+b.dataset.treuGen, 1); pintaLlistaGeneres(); }));
  $("#ge-nou").onclick = () => { E.push({ nom: "Gènere nou", subgeneres: [{ nom: "Gènere nou", families: [] }] }); pintaLlistaGeneres(); };
  $("#ge-cancel").onclick = () => { S.genEdit = null; pintaLlistaGeneres(); };
  $("#ge-desa").onclick = async () => {
    if (E.some((g) => !g.nom.trim() || g.subgeneres.some((x) => !x.nom.trim()))) return toast("Posa nom a tots els gèneres i subgèneres.", "avis");
    const noms = E.flatMap((g) => [g.nom.trim().toLowerCase(), ...g.subgeneres.map((x) => x.nom.trim().toLowerCase()).filter((n) => n !== g.nom.trim().toLowerCase())]);
    const rep = noms.find((n, k) => noms.indexOf(n) !== k);
    if (rep) return toast(`El nom «${h(rep)}» surt dues vegades: cada gènere i subgènere ha de ser diferent.`, "avis");
    const avisos = E.flatMap((g) => g.subgeneres.filter((x) => avisSub(g, x, E)));
    if (avisos.length && !(await confirma("Noms que la llista intel·ligent no recolliria", `${avisos.map((x) => `<b>${h(x.nom)}</b>`).join(", ")}: ${avisos.length > 1 ? "no porten" : "no porta"} el nom del seu gènere (o porten el d'un altre). Les llistes del programa (rekordbox.xml i Spotify) sí que les tindran bé, però una llista intel·ligent «Gènere conté ...» del rekordbox no. Ho deso igualment?`, "Desar igualment"))) return;
    const desat = await api().desa_generes(E.map((g) => ({ nom: g.nom.trim(), subgeneres: g.subgeneres.map((x) => ({ nom: x.nom.trim(), families: x.families })) })));
    S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), generes: desat };
    const canvis = nomsCanviats(E, desat);
    S.genEdit = null; S.genEstat = null; S.nov = null; S.dj = null;
    toast(`Llista desada: ${desat.length} gèneres.`, "ok");
    pintaLlistaGeneres(); pintaDJ();
    await reanomenaGeneres(canvis);
    await ofereixClassificar();
  };
}
/* {nom d'abans: nom d'ara} dels que han canviat de nom, s'han ajuntat o s'han tret d'un gènere: les
   cançons que el portaven a l'etiqueta deixarien de ser de cap llista */
function nomsCanviats(E, desat) {
  const ara = new Set(desat.flatMap((g) => [g.nom, ...g.subgeneres.map((x) => x.nom)]).map((n) => n.toLowerCase()));
  const out = {};
  const posa = (vell, nou) => { if (vell && nou.trim() && vell.toLowerCase() !== nou.trim().toLowerCase() && !ara.has(vell.toLowerCase())) out[vell] = nou.trim(); };
  for (const g of E) {
    posa(g._abans, g.nom);
    g.subgeneres.forEach((x) => posa(x._abans, x.nom));
    (g._tenia || []).forEach((v) => posa(v, g.nom));
  }
  return out;
}
async function reanomenaGeneres(canvis) {
  const noms = Object.keys(canvis);
  if (!noms.length) return;
  const n = await api().quantes_amb_genere(noms);
  // (encara que cap cançó el porti, la llista DJ d'Spotify també ha de canviar de nom)
  if (n && !(await confirma("Canviar el nom també a les cançons", `<b>${num(n)}</b> cançons porten a l'etiqueta un nom que has canviat: ${noms.map((v) => `${h(v)} → <b>${h(canvis[v])}</b>`).join(", ")}. Els el canvio? Si no, deixaran de ser a cap llista.`, "Canviar-lo"))) return;
  S.moure = null; S.tauler = null;
  const e = await feina("generes_reanomena", { canvis, _titol: `Canviant el nom del gènere a ${n} cançons` });
  if (teResultat(e)) { S.genEstat = null; if (n) toast(`Fet: ${e.resultat.fetes.length} cançons amb el nom nou.`, "ok"); pintaLlistaGeneres(); }
}
// un cop tens la llista, el pas següent és un de sol: classificar tota la música
async function ofereixClassificar() {
  await llegeixEstatGeneres();
  const E = S.genEstat, falten = E ? E.total - E.genere : 0;
  if (!falten || (S.gen && S.gen.buscant)) return;
  if (await confirma("Classificar la teva música", `Tens <b>${num(falten)}</b> cançons sense un gènere d'aquesta llista. Et proposo el gènere (i l'energia a les que no en tenen)? Les propostes van sortint de seguida i no es toca res fins que no ho apliques.`, "Proposar"))
    classificaTot();
}

/* ------------------------------------------------------------------ propostes per canco */
async function proposaGeneres(tot = null) {
  const camps = tot ? tot.camps : $$("#g-camps .pastilla.on").map((p) => p.dataset.v);
  if (!camps.length) return toast("Tria què vols que et proposi.", "avis");
  if (camps.includes("genere") && !generesDesats().length && !camps.includes("energia")) return toast("Primer desa la teva llista de gèneres (a dalt).", "avis");
  const c = tot ? tot.carpetes : carpetesTriades("generes");
  if (!c.length) return toast("Tria alguna carpeta.", "avis");
  S.genCamps = camps; S.genTotes = !tot && $("#g-totes").checked; S.genTotesGen = !tot && $("#g-totes-gen").checked;
  S.gen = { propostes: [], buscant: true, dec: {}, fetes: new Set() };
  if ($("#g-proposa")) $("#g-proposa").disabled = true;
  if ($("#g-falten")) $("#g-falten").disabled = true;
  pintaPropostesGen();
  const afegeix = (llista) => {
    const nous = llista.slice(S.gen.propostes.length);
    marcaPerDefecte(nous);
    S.gen.propostes.push(...nous);
    if (S.vista === "generes" && nous.length) pintaPropostesGen();
  };
  const e = await feina("classifica", { quina: c, camps, totes_energia: S.genTotes, totes_genere: S.genTotesGen, _titol: "Proposant gènere i energia" }, {
    enParcial: (acum) => { if (S.gen && S.gen.buscant) { S.gen.apresos = acum.apresos; afegeix(acum.propostes || []); } },
  });
  if (!S.gen) return;
  S.gen.buscant = false;
  if (teResultat(e)) { S.gen.apresos = e.resultat.apresos; S.gen.encert_energia = e.resultat.encert_energia; afegeix(e.resultat.propostes); }
  if ($("#g-proposa")) $("#g-proposa").disabled = false;
  if ($("#g-falten")) $("#g-falten").disabled = false;
  if (S.vista === "generes") pintaPropostesGen();
  return e;
}
// per sobre del minim, marcada; per sota, desmarcada (si no l'has tocat tu)
function marcaPerDefecte(props) {
  const m = minimGen();
  for (const p of props) {
    const d = (S.gen.dec[p.path] = S.gen.dec[p.path] || {});
    for (const k of ["genere", "energia"]) {
      if (!p[k]) continue;
      d[k] = d[k] || { v: p[k].proposat };
      if (!d[k].tocat) d[k].on = passaMinim(p[k].punts, m);
    }
  }
}
const EXPLICA_GEN = `És com de segur n'estic. Per al <b>gènere</b> miro com sona la cançó i què en diu internet (junts, tres quartes parts), les 12 cançons teves que sonen més semblant (una quarta part) i, si en tens, el gènere que has posat a altres cançons del mateix artista (fins a la meitat). El que no encaixa amb cap gènere de la teva llista resta punts. Si un artista canta en <b>català</b> ho miro pels títols dels seus discos. Provat amb gairebé 3.800 cançons d'artistes coneguts: de les que passen de 7,5 n'encerto 9 de cada 10. Per a l'<b>energia</b>, les cançons teves que sonen més semblant (les d'un grau més o menys compten la meitat). El <b>+1</b> no el proposo mai ni n'aprenc: és per a les de tancar el set i el poses tu. <b>10</b> = totes les pistes diuen el mateix · <b>7,5</b> = gairebé segur · <b>5</b> = la meitat: hi ha una altra opció gairebé igual de probable · <b>menys de 5</b> = molt dubtós. El <b>subgènere</b> té la seva pròpia puntuació, dins del gènere (la petita, després de ›): si és baixa et proposo el gènere sol.`;
// el desplegable del gènere: cada gènere amb els seus subgèneres (el que es posa a l'etiqueta)
function opcionsGenere(actual) {
  const arbre = generesDesats().map((g) => ({ nom: g.nom, subs: [...new Set([g.nom, ...g.subgeneres.map((x) => x.nom)])] }));
  const hi_es = arbre.some((g) => g.subs.includes(actual));
  return (hi_es ? "" : `<option value="${h(actual || "")}" selected>${h(actual || "Gènere?")}</option>`) +
    arbre.map((g) => `<optgroup label="${h(g.nom)}">${g.subs.map((o) => `<option value="${h(o)}" ${o === actual ? "selected" : ""}>${h(o === g.nom ? `${o} (sol)` : o)}</option>`).join("")}</optgroup>`).join("");
}
function cellaGen(p, k, opcions) {
  const x = p[k];
  if (!x) return `<td class="apagat petit">${h(k === "genere" ? p.genere_actual || "" : p.energia_actual || "")}</td>`;
  const d = S.gen.dec[p.path][k], m = minimGen();
  const actual = k === "genere" ? p.genere_actual : p.energia_actual;
  const det = k === "genere" ? [x.de_model != null && `com sona ${x.de_model}`, x.de_internet != null && `internet ${x.de_internet}`, x.de_so != null && `les teves semblants ${x.de_so}`, x.de_artista != null && `altres seves ${x.de_artista}`].filter(Boolean).join(" · ") : `mitjana dels veïns ${x.mitjana}`;
  return `<td><div class="g-cel ${d.on ? "" : "off"}"><input type="checkbox" data-gk="${k}" data-p='${q(p.path)}' ${d.on ? "checked" : ""}>
      <span class="vell" title="Ara">${h(actual || "—")}</span>→
      <select data-gv="${k}" data-p='${q(p.path)}'>${k === "genere" ? opcionsGenere(d.v) : [...new Set([d.v, ...opcions])].map((o) => `<option ${o === d.v ? "selected" : ""}>${h(o)}</option>`).join("")}</select>
      ${etiquetaPunts(x.punts, m, k === "genere" ? `gènere ${x.genere || ""}: ${det}` : det)}${k === "genere" && x.punts_sub != null ? `<span class="apagat petit">›</span>${etiquetaPunts(x.punts_sub, m, `subgènere dins de ${x.genere}`)}` : ""}</div></td>`;
}
function pintaPropostesGen() {
  const c = $("#g-res");
  if (!c || !S.gen) return;
  const G = S.gen, m = minimGen();
  const props = G.propostes.filter((p) => !G.fetes.has(p.path) && (p.genere || p.energia));
  const visibles = (S.genAmaga ? props.filter((p) => ["genere", "energia"].some((k) => p[k] && passaMinim(p[k].punts, m))) : props).slice(0, S.genLim);
  const noms = generesDesats().map((g) => g.nom);
  const nMarcats = props.reduce((s, p) => s + ["genere", "energia"].filter((k) => p[k] && G.dec[p.path][k].on).length, 0);
  const ap = G.apresos;
  c.innerHTML = `<div class="fila mb"><h2 style="margin:0">${G.buscant ? `<span class="vinil petit gira" style="display:inline-block;vertical-align:middle"><span></span></span> ` : ""}${num(props.length)} propostes</h2>
      ${ap ? `<span class="suau petit">Aprenc de ${num(ap.energia)} cançons teves amb energia (de +2 a +5) i ${num(ap.genere)} amb un dels teus gèneres.${G.encert_energia ? ` <span title="Amago l'energia de ${num(G.encert_energia.n)} cançons teves i miro si la torno a endevinar (comparant ${h(G.encert_energia.com)}).">Energia: n'encerto el <b>${G.encert_energia.exacte}%</b> exactes i el <b>${G.encert_energia.un}%</b> amb un grau de marge.</span>` : ""}</span>` : ""}
</div>
    <div class="targeta"><div class="mb">${filtrePunts("gen", m, S.genAmaga, EXPLICA_GEN)}</div>
    ${props.length ? `<table class="taula g-taula"><thead><tr><th>Cançó</th><th>Gènere</th><th>Energia</th><th></th></tr></thead><tbody>
      ${visibles.map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td>
        ${cellaGen(p, "genere", noms)}${cellaGen(p, "energia", ENERGIES)}
        <td class="acc">${botonsFitxer(p.path, { track: { artista: p.artista, titol: p.titol }, rebusca: false })}<button class="ico" title="Descartar: no m'ho tornis a proposar" data-g-desc='${q(p.path)}'>${ico("x")}</button></td></tr>`).join("")}
    </tbody></table>${props.length > visibles.length && !S.genAmaga ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(visibles.length)} de ${num(props.length)}.</span><button class="btn petit" id="g-mes">Mostra'n més</button></div>` : ""}`
    : `<p class="suau">${G.buscant ? "Escoltant i buscant... les propostes van sortint aquí." : "Cap proposta: tot està com jo ho posaria (o ja ho havies descartat)."}</p>`}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)">${nMarcats}</b> canvis marcats</span><span class="espai"></span>
      ${botonsMarca("gen")}<button class="btn prim gran" id="g-aplica" ${nMarcats ? "" : "disabled"}>${ico("check")}Aplicar els marcats</button></div>`;
  lligaFiltrePunts("gen", {
    desa: async (v) => { await api().desa_config({ classificacio: { minim: v } }); S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), minim: v }; marcaPerDefecte(G.propostes); },
    amaga: (v) => { S.genAmaga = v; }, repinta: pintaPropostesGen });
  if ($("#g-mes")) $("#g-mes").onclick = () => { S.genLim += 300; pintaPropostesGen(); };
  $$("[data-gk]", c).forEach((x) => (x.onchange = () => { const d = G.dec[JSON.parse(x.dataset.p)][x.dataset.gk]; d.on = x.checked; d.tocat = true; pintaPropostesGen(); }));
  $$("[data-gv]", c).forEach((x) => (x.onchange = () => { const d = G.dec[JSON.parse(x.dataset.p)][x.dataset.gv]; d.v = x.value; d.on = true; d.tocat = true; pintaPropostesGen(); }));
  $$("[data-g-desc]", c).forEach((b) => (b.onclick = async () => {
    const p = G.propostes.find((x) => x.path === JSON.parse(b.dataset.gDesc));
    await api().descarta_classifica(["genere", "energia"].filter((k) => p[k]).map((k) => p[k].descart));
    G.fetes.add(p.path); pintaPropostesGen();
  }));
  const tots = (on) => { props.forEach((p) => ["genere", "energia"].forEach((k) => { if (p[k]) Object.assign(G.dec[p.path][k], { on, tocat: true }); })); pintaPropostesGen(); };
  if ($('[data-marca="gen"]')) $('[data-marca="gen"]').onclick = () => tots(true);
  if ($('[data-desmarca="gen"]')) $('[data-desmarca="gen"]').onclick = () => tots(false);
  $("#g-aplica").onclick = aplicaGeneres;
}
async function aplicaGeneres() {
  const G = S.gen, canvis = [], descarts = [], fets = [];
  for (const p of G.propostes) {
    if (G.fetes.has(p.path)) continue;
    const d = G.dec[p.path] || {}, c = { path: p.path };
    for (const k of ["genere", "energia"]) {
      if (!p[k]) continue;
      if (d[k].on) c[k] = d[k].v;
      else if (d[k].tocat) descarts.push(p[k].descart);       // l'has desmarcat tu: no te la torno a proposar
    }
    if (c.genere || c.energia) { canvis.push(c); fets.push(p.path); }
  }
  if (!canvis.length) return toast("No hi ha res marcat.", "avis");
  deixaAnar(fets);
  const e = await feina("classifica_aplica", { canvis, descarts, _titol: `Escrivint gènere i energia (${canvis.length})` });
  if (!teResultat(e)) return;
  fets.forEach((p) => G.fetes.add(p));
  S.moure = null; S.tauler = null; S.genEstat = null;
  llegeixEstatGeneres();
  toast(`Fet: ${e.resultat.fetes.length} cançons.${e.resultat.llistes_dj ? ` ${e.resultat.llistes_dj} llistes DJ al dia.` : ""}${e.resultat.errors.length ? ` ${e.resultat.errors.length} no s'han pogut escriure (mira Activitat).` : ""} El programa n'aprèn per a la propera vegada.`, e.resultat.errors.length ? "avis" : "ok");
  if (S.vista === "generes") pintaPropostesGen();
}


/* ------------------------------------------------------------------ llistes DJ + gènere
   Les cançons de 2 Música repartides per l'etiqueta Gènere: la llista d'Spotify i la del
   rekordbox.xml són IGUALS (decidit amb l'usuari). Canviar una cançó de llista = posar-li
   el gènere a l'etiqueta. Després de moure cançons es posen al dia soles. */
S.dj = null;           // {cancons, generes, prefix, buscant, filtre, etiq, fet}
S.djLim = 300;
const prefixDJ = () => { const p = (S.ini.config.classificacio || {}).prefix_llistes; return p == null ? "DJ " : p; };
function pintaDJ() {
  const c = $("#g-dj");
  if (!c) return;
  const G = generesDesats();
  if (!G.length) {
    c.innerHTML = `<div class="fila"><div><h2 style="margin:0">Llistes «${h(prefixDJ())}+ gènere»</h2>
      <p class="suau petit" style="margin:4px 0 0">Quan tinguis la llista de gèneres, et faig una llista per gènere a Spotify i al rekordbox, amb els mateixos noms.</p></div></div>`;
    return;
  }
  const D = S.dj;
  c.innerHTML = `<div class="fila"><div><h2 style="margin:0">Llistes «${h(prefixDJ())}+ gènere» a Spotify i al rekordbox</h2>
      <p class="suau petit" style="margin:4px 0 0">Les cançons de <b>${h(S.ini.noms.coleccio)}</b> en ${G.length} llistes (${G.map((g) => h(prefixDJ() + g.nom)).join(", ")}), pel gènere de l'etiqueta. Un cop fetes, <b>es posen al dia soles</b> quan passes cançons a la col·lecció. Les llistes que ja tenies no les toco.</p></div></div>
    <div class="fila mt g-opcions"><details class="desplegable"><summary>Opcions</summary><div class="fila mt">
      <label class="fila petit suau" title="Per trobar la cançó exacta d'Spotify de cada fitxer"><input type="checkbox" id="dj-sp" ${S.djSp === false ? "" : "checked"}>Llegir també les meves llistes d'Spotify (per trobar la cançó exacta)</label>
      <label class="fila petit suau" title="Com comencen els noms de les llistes">Nom: <input type="text" id="dj-pref" value="${h(prefixDJ())}" style="width:70px">+ gènere</label></div></details>
      <span class="espai"></span><button class="btn prim" id="dj-proposa" ${D && D.buscant ? "disabled" : ""}>${ico("estrella")}Preparar les llistes</button></div>
    <div id="dj-res"></div>`;
  $("#dj-pref").onchange = async (ev) => {
    const v = ev.target.value.replace(/^\s+/, "");
    await api().desa_config({ classificacio: { prefix_llistes: v } });
    S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), prefix_llistes: v };
    pintaDJ();
  };
  $("#dj-proposa").onclick = proposaDJ;
  pintaResultatDJ();
}
async function proposaDJ() {
  const sp = $("#dj-sp").checked;
  S.djSp = sp;
  S.dj = { cancons: [], buscant: true, filtre: "", etiq: true, fet: null };
  S.djLim = 300;
  pintaDJ();
  const e = await feina("llistes_dj", { de_spotify: sp, _titol: "Preparant les llistes DJ" }, {
    enParcial: (acum) => { if (S.dj && S.dj.buscant) { S.dj.cancons = acum.cancons || []; pintaResultatDJ(); } },
  });
  if (!S.dj) return;
  S.dj.buscant = false;
  if (teResultat(e)) Object.assign(S.dj, { cancons: e.resultat.cancons, generes: e.resultat.generes, fetes: e.resultat.fetes || {}, plegat: e.resultat.plegat || "", no_tocar: e.resultat.no_tocar || [], esborrades: e.resultat.esborrades || [] });
  pintaDJ();
}
function pintaResultatDJ() {
  const c = $("#dj-res"), D = S.dj;
  if (!c || !D) return;
  const noms = generesDesats().map((g) => g.nom), pref = prefixDJ();
  const per = Object.fromEntries(noms.map((n) => [n, D.cancons.filter((x) => x.generes.includes(n) && hiVaDJ(x))]));
  const sense = D.cancons.filter((x) => !hiVaDJ(x)), perSp = (s) => D.cancons.filter((x) => !x.id && x.sp === s), noSp = perSp("no"), dubteSp = perSp("dubte"), pendSp = perSp("pendent");
  const filtres = [["", "Totes", D.cancons.length], ...noms.map((n) => [n, pref + n, per[n].length]), ["-", "Sense gènere de la llista", sense.length], ...(dubteSp.length ? [["?", "Per confirmar", dubteSp.length]] : []), ...(pendSp.length ? [["~", "Sense buscar a Spotify", pendSp.length]] : []), ["!", "No trobades a Spotify", noSp.length]];
  const llista = D.filtre === "" ? D.cancons : D.filtre === "-" ? sense : D.filtre === "!" ? noSp : D.filtre === "?" ? dubteSp : D.filtre === "~" ? pendSp : per[D.filtre] || [];
  const visibles = llista.slice(0, S.djLim);
  const perEtiq = D.cancons.filter(perEtiquetar);
  const dubtoses = D.cancons.filter((x) => x.de === "proposta" && x.generes.length && !perEtiquetar(x)).length;
  const nSp = noms.filter((n) => per[n].some((x) => x.id)).length;
  c.innerHTML = `<div class="fila mt mb"><h3 style="margin:0">${D.buscant ? `<span class="vinil petit gira" style="display:inline-block;vertical-align:middle"><span></span></span> ` : ""}${num(D.cancons.length)} cançons</h3>
      <span class="suau petit">${D.buscant ? "Llegint la col·lecció i mirant el gènere de cada cançó..." : "Per canviar una cançó de llista, tria'n una altra: se li posa aquest gènere a l'etiqueta (així el rekordbox la té igual)."}</span></div>
    ${!D.buscant && pendSp.length ? `<div class="info-caixa avis mb"><b>${pendSp.length === 1 ? "1 cançó no s'ha pogut buscar" : `${num(pendSp.length)} cançons no s'han pogut buscar`} a Spotify${D.plegat ? `: ${h(D.plegat)}` : ""}.</b> No vol dir que no hi siguin. No cal que facis res: amb el programa obert (o amagat a la safata) les buscaré quan Spotify em torni a deixar i les afegiré a les llistes que ja hagis fet. Mentrestant, pots fer-les amb la resta.</div>` : ""}
    ${!D.buscant && dubteSp.length && D.filtre !== "?" ? `<div class="info-caixa mb"><b>${num(dubteSp.length)} per confirmar:</b> a Spotify hi ha una cançó que s'hi assembla. <a href="#" id="dj-dubtes">Mira-les</a> i digues si és la teva.</div>` : ""}
    ${!D.buscant && perEtiq.length ? `<div class="info-caixa mb"><label class="fila dj-et"><input type="checkbox" id="dj-etiq" ${D.etiq ? "checked" : ""}><span><b>${perEtiq.length === 1 ? "A 1 cançó" : `A ${num(perEtiq.length)} cançons`} hi posaré el gènere a l'etiqueta</b> (proposat o canviat per tu). Si ho desmarques, no entren a les llistes.</span></label></div>` : ""}
    ${!D.buscant && dubtoses ? `<p class="petit suau mb">${dubtoses === 1 ? "1 dubtosa (menys" : `${num(dubtoses)} dubtoses (menys`} de ${String(minimGen()).replace(".", ",")} punts) no hi ${dubtoses === 1 ? "entra" : "entren"}: tria'n tu la llista a la fila.</p>` : ""}
    <div class="pastilles mb">${filtres.map(([v, t, n]) => `<span class="pastilla ${D.filtre === v ? "on" : ""}" data-djf="${h(v)}">${h(t)} <b>${num(n)}</b></span>`).join("")}</div>
    ${llista.length ? `<table class="taula g-taula g-dj-t"><thead><tr><th>Cançó</th><th>Llistes</th><th>D'on</th><th></th></tr></thead><tbody>
      ${visibles.map((x) => { const i = D.cancons.indexOf(x); return `<tr><td><div class="canco"><div class="txt"><div class="t">${h(x.titol)}</div><div class="a">${h(x.artista)}${x.llistes && x.llistes.length ? ` <span class="apagat">· a ${h(x.llistes.slice(0, 2).join(", "))}${x.llistes.length > 2 ? "…" : ""}</span>` : ""}</div>${!x.id && x.sp === "dubte" && x.dubte ? dubteDJ(x, i) : ""}</div></div></td>
        <td><div class="ge-fam">${x.subgenere && x.subgenere !== x.generes[0] && x.generes.length ? `<span class="apagat petit" title="Subgènere (el que va a l'etiqueta)">${h(x.subgenere)} ›</span>` : ""}${x.generes.map((g) => `<span class="etiqueta ${hiVaDJ(x) ? "" : "apagat"}" title="${hiVaDJ(x) ? "" : "Proposada: hi entra si li poses el gènere a l'etiqueta"}">${h(pref + g)}</span>`).join("")}
          ${x.path ? `<select class="dj-afeg" data-di="${i}" title="Canviar-la de llista (se li posa el gènere a l'etiqueta)"><option value="">${x.generes.length ? "canviar..." : "posar a..."}</option>${noms.filter((n) => !x.generes.includes(n) || !hiVaDJ(x)).map((n) => `<option value="${h(n)}">${h(pref + n)}</option>`).join("")}</select>` : ""}</div></td>
        <td class="petit">${x.de === "etiqueta" ? `<span class="etiqueta ok" title="L'etiqueta Gènere del fitxer">etiqueta</span>` : x.de === "proposta" ? `<span class="apagat">proposta</span> ${etiquetaPunts(x.punts, minimGen(), "com sona, el que en diu internet i les teves cançons semblants")}` : x.de === "teu" ? `<span class="etiqueta ok">tu</span>` : x.de === "llista" ? `<span class="etiqueta" title="L'has posada a mà a aquesta llista d'Spotify i encara no és a ${h(S.ini.noms.coleccio)}: s'hi queda fins que hi arribi">esperant que arribi</span>` : `<span class="apagat">—</span>`}${x.mou_de && x.mou_de.length ? `<div class="petit" style="color:var(--avis)" title="L'havies posada a mà a aquesta llista d'Spotify">era a ${h(x.mou_de.map((g) => prefixDJ() + g).join(", "))}: canvia de llista</div>` : ""}
          ${x.id ? "" : x.sp === "dubte" && x.dubte ? `<div class="petit" style="color:var(--avis)">per confirmar</div>` : `<div class="apagat petit">${x.sp === "no" ? "no trobada a Spotify" : "encara no buscada a Spotify"}</div>`}</td>
        <td class="acc">${x.path ? botonsFitxer(x.path, { track: { id: x.id, artista: x.artista, titol: x.titol }, rebusca: false, espectre: false }) : botoSpotify({ id: x.id, artista: x.artista, titol: x.titol })}</td></tr>`; }).join("")}
    </tbody></table>${llista.length > visibles.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(visibles.length)} de ${num(llista.length)}.</span><button class="btn petit" id="dj-mes">Mostra'n més</button></div>` : ""}`
    : `<p class="suau">${D.buscant ? "Les cançons van sortint aquí." : "Cap cançó."}</p>`}
    ${D.fet ? `<div class="info-caixa mt"><b>Fet.</b> ${D.fet.map((l) => `<a href="#" data-url="${h(l.url)}">${h(l.nom)}</a> (${num(l.n)}${l.nova ? ", nova" : ""})`).join(" · ")}. ${D.xml ? "El rekordbox.xml també està al dia: al rekordbox, importa la carpeta «Llistes DJ»." : "Al rekordbox: escriu el rekordbox.xml (Configuració > rekordbox) i importa la carpeta «Llistes DJ»."}</div>` : ""}
    ${D.buscant ? "" : `<div class="barra-accio"><span class="suau"><b style="color:var(--text)">${nSp}</b> ${nSp === 1 ? "llista" : "llistes"} a Spotify</span>
      <span class="espai"></span><button class="btn prim gran" id="dj-crea" ${nSp ? "" : "disabled"}>${ico("spotify")}Fer les llistes a Spotify</button></div>`}`;
  $$("[data-djf]", c).forEach((p) => (p.onclick = () => { D.filtre = p.dataset.djf; S.djLim = 300; pintaResultatDJ(); }));
  if ($("#dj-dubtes")) $("#dj-dubtes").onclick = (ev) => { ev.preventDefault(); D.filtre = "?"; S.djLim = 300; pintaResultatDJ(); };
  $$("[data-djsi],[data-djno]", c).forEach((b) => (b.onclick = async () => {
    const si = b.dataset.djsi !== undefined, x = D.cancons[+(si ? b.dataset.djsi : b.dataset.djno)], t = x.dubte;
    if (!t) return;
    if (si) { x.id = t.id; x.sp = ""; } else x.sp = "no";
    x.dubte = null;
    if (D.filtre === "?" && !D.cancons.some((y) => !y.id && y.sp === "dubte")) D.filtre = "";
    pintaResultatDJ();
    await api().dj_confirma(x.path || "", t.id, x.clau || "", si);
  }));
  $$(".dj-afeg", c).forEach((s) => (s.onchange = () => { if (!s.value) return; const x = D.cancons[+s.dataset.di]; if (x.generes[0] !== s.value) x.subgenere = s.value; x.generes = [s.value]; x.de = "teu"; pintaResultatDJ(); }));
  if ($("#dj-mes")) $("#dj-mes").onclick = () => { S.djLim += 300; pintaResultatDJ(); };
  if ($("#dj-etiq")) $("#dj-etiq").onchange = (ev) => { D.etiq = ev.target.checked; pintaResultatDJ(); };
  if ($("#dj-crea")) $("#dj-crea").onclick = creaDJ;
}
// una cançó d'Spotify que s'hi assembla però no és segura: l'usuari l'escolta i diu si és la seva
const minutsDJ = (s) => (s ? `${Math.floor(s / 60)}:${String(Math.round(s) % 60).padStart(2, "0")}` : "");
const dubteDJ = (x, i) => { const t = x.dubte; return `<div class="petit" style="margin-top:6px;white-space:normal"><div>A Spotify: ${h((t.artists || []).join(", "))} – <b>${h(t.title)}</b> <span class="apagat">${minutsDJ(t.dur)}</span></div><div style="color:var(--avis)">${h(t.motiu)}</div>
  <div class="fila" style="gap:6px;margin-top:4px">${botoSpotify(t)}<button class="btn petit" data-djsi="${i}">És aquesta</button><button class="btn petit fantasma" data-djno="${i}">No</button></div></div>`; };
// hi va (a Spotify i al rekordbox): la que té el gènere a l'etiqueta, la que has posat a mà i
// encara no ha arribat, i les proposades o canviades si se'ls posa a l'etiqueta
// (les proposades, només si arriben al mínim de punts: abans hi entraven totes, també les de 2 punts)
const perEtiquetar = (x) => !!(x.path && x.generes.length && (x.de === "teu" || (x.de === "proposta" && passaMinim(x.punts, minimGen()))));
const hiVaDJ = (x) => x.generes.length && (["etiqueta", "llista"].includes(x.de) || (perEtiquetar(x) && S.dj && S.dj.etiq));
async function creaDJ() {
  const D = S.dj, noms = generesDesats().map((g) => g.nom);
  const llistes = noms.map((n) => ({ genere: n, ids: D.cancons.filter((x) => x.id && x.generes.includes(n) && hiVaDJ(x)).map((x) => x.id) })).filter((l) => l.ids.length);
  const subDe = (x) => { const G = generesDesats().find((g) => g.nom === x.generes[0]); return G && x.subgenere && G.subgeneres.some((s) => s.nom === x.subgenere) ? x.subgenere : x.generes[0]; };
  const etiquetes = D.etiq ? D.cancons.filter(perEtiquetar).map((x) => ({ path: x.path, genere: subDe(x) })) : [];
  if (etiquetes.length) deixaAnar(etiquetes.map((x) => x.path));
  const e = await feina("llistes_dj_crea", { llistes, etiquetes, no_tocar: D.no_tocar || [], esborrades: D.esborrades || [], _titol: `Fent ${llistes.length} llistes DJ a Spotify` });
  if (!teResultat(e)) return;
  D.fet = e.resultat.llistes; D.xml = e.resultat.xml;
  if (e.resultat.etiquetes) { etiquetes.forEach((x) => { const c = D.cancons.find((y) => y.path === x.path); if (c) c.de = "etiqueta"; }); S.moure = null; S.tauler = null; S.genEstat = null; }
  D.esborrades = [];       // les que s'han tornat a fer ja hi són
  toast(`Fet: ${D.fet.length} llistes a Spotify.${(D.no_tocar || []).length ? `<br>No he tocat ${D.no_tocar.map((g) => h(prefixDJ() + g)).join(", ")}: no les he pogut llegir senceres. Torna-ho a provar més tard.` : ""}`, (D.no_tocar || []).length ? "avis" : "ok");
  pintaResultatDJ();
}
