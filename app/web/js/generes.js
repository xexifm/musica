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
  vista().innerHTML = capEina("Gènere i energia", "Et proposo el <b>gènere</b> (d'una llista teva, de gèneres ben diferents) i l'<b>energia</b> (+1 a +5) de cada cançó. Escolta-la i decideix: no es toca res fins que no ho apliques.", "biblioteca") + `
    <div class="targeta mb" id="g-llista"></div>
    <div class="targeta mb" id="g-dj"></div>
    <div class="targeta mb"><div class="barra-carpetes mb"><span class="suau">Carpetes:</span>${triaCarpetes("generes", ["noves"])}</div>
      <div class="fila g-opcions"><span class="suau">Què proposo:</span><div class="pastilles" id="g-camps">${[["genere", "Gènere"], ["energia", "Energia"]].map(([v, t]) => `<span class="pastilla ${(S.genCamps || ["genere", "energia"]).includes(v) ? "on" : ""}" data-v="${v}">${t}</span>`).join("")}</div>
        <label class="fila petit suau" title="Per defecte només a les que no en tenen (les que ja tenen energia les has posat tu)"><input type="checkbox" id="g-totes" ${S.genTotes ? "checked" : ""}>També les que ja tenen energia</label>
        <label class="fila petit suau" title="Les propostes amb menys punts surten desmarcades">Puntuació mínima <input type="number" id="g-minim" min="0" max="10" step="0.5" value="${h(cl.minim ?? 7.5)}" style="width:70px"></label>
        <span class="espai"></span><button class="btn prim" id="g-proposa">${ico("estrella")}Proposar</button></div></div>
    <div id="g-res"></div>`;
  lligaTriaCarpetes("generes");
  $$("#g-camps .pastilla").forEach((p) => (p.onclick = () => p.classList.toggle("on")));
  $("#g-minim").onchange = async (ev) => {
    const v = Math.max(0, Math.min(10, parseFloat(ev.target.value) || 0));
    await api().desa_config({ classificacio: { minim: v } });
    S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), minim: v };
    if (S.gen) { marcaPerDefecte(S.gen.propostes); pintaPropostesGen(); }
  };
  if (S.gen && S.gen.buscant) $("#g-proposa").disabled = true;
  $("#g-proposa").onclick = proposaGeneres;
  if (!S.genFam) S.genFam = await api().families_generes();
  pintaLlistaGeneres();
  pintaDJ();
  if (S.gen) pintaPropostesGen();
};

const minimGen = () => parseFloat((S.ini.config.classificacio || {}).minim ?? 7.5);
const generesDesats = () => (S.ini.config.classificacio || {}).generes || [];
const nomFamilia = (k) => ((S.genFam || []).find((f) => f.clau === k) || { nom: k }).nom;

/* ------------------------------------------------------------------ la teva llista */
function pintaLlistaGeneres() {
  const c = $("#g-llista");
  if (!c) return;
  if (S.genEdit) return pintaEditorGeneres(c);
  const G = generesDesats();
  if (S.genProp && S.genProp.buscant) {
    c.innerHTML = `<div class="fila"><div class="vinil petit gira"><span></span></div><div><b>Mirant de quin estil és la teva música...</b><div class="suau petit">Busco cada artista a Spotify, MusicBrainz${(S.ini.config.classificacio || {}).lastfm_key_posat ? " i Last.fm" : ""}. La primera vegada triga una estona (després ho recorda). Ho pots seguir a Activitat.</div></div></div>`;
    return;
  }
  if (!G.length) {
    c.innerHTML = `<div class="fila"><div><h2 style="margin:0">Primer: la teva llista de gèneres</h2>
        <p class="suau petit" style="margin:4px 0 0">Miro de quin estil és la teva música (a internet: Spotify, MusicBrainz${(S.ini.config.classificacio || {}).lastfm_key_posat ? ", Last.fm" : ""}) i et proposo <b>8 a 10 gèneres</b> tan diferents entre ells com es pugui: els que s'assemblen (Tech House i Deep House, per exemple) els ajunto en un de sol. Tu els reanomenes, ajuntes o treus. Els gèneres que tens ara no els faig servir.</p></div>
      <span class="espai"></span><button class="btn prim" id="g-prop-llista">${ico("estrella")}Proposa'm una llista</button></div>`;
  } else {
    c.innerHTML = `<div class="fila"><h2 style="margin:0">Els teus gèneres <span class="sec-n">${G.length}</span></h2><span class="espai"></span>
        <button class="btn" id="g-edita">Editar</button><button class="btn" id="g-prop-llista">${ico("refresca")}Tornar a proposar</button></div>
      <div class="pastilles mt">${G.map((g) => `<span class="pastilla on" title="${h(g.families.map(nomFamilia).join(", "))}">${h(g.nom)}</span>`).join("")}</div>`;
    $("#g-edita").onclick = () => { S.genEdit = G.map((g) => ({ ...g, families: [...g.families] })); pintaLlistaGeneres(); };
  }
  $("#g-prop-llista").onclick = proposaLlista;
}
async function proposaLlista() {
  S.genProp = { buscant: true };
  pintaLlistaGeneres();
  const e = await feina("generes_proposa", { quina: ["noves", "coleccio"], _titol: "Proposant la teva llista de gèneres" });
  S.genProp = null;
  if (teResultat(e) && e.resultat.grups.length) {
    S.genEdit = e.resultat.grups.map((g) => ({ ...g, families: [...g.families] }));
    S.genSense = e.resultat.sense;
  } else if (teResultat(e)) toast("No he trobat etiquetes d'estil a internet per a cap artista. Comprova la connexió (o posa una clau de Last.fm a Configuració).", "avis");
  if (S.vista === "generes") pintaLlistaGeneres();
}
function pintaEditorGeneres(c) {
  const E = S.genEdit;
  const usades = new Set(E.flatMap((g) => g.families));
  const lliures = (S.genFam || []).filter((f) => !usades.has(f.clau));
  const total = E.reduce((s, g) => s + (g.n || 0), 0);
  c.innerHTML = `<div class="fila mb"><h2 style="margin:0">La teva llista de gèneres <span class="sec-n">${E.length}</span></h2><span class="espai"></span>
      <button class="btn fantasma" id="ge-cancel">Cancel·lar</button><button class="btn prim" id="ge-desa">${ico("check")}Desar aquesta llista</button></div>
    <p class="suau petit">Canvia'ls el nom, ajunta'ls o treu-los. Cada gènere agrupa unes <b>famílies d'estil</b> (les etiquetes que posa la gent a internet); les pots moure d'un a l'altre. ${total ? "La barra és quantes cançons teves hi entren." : ""}${S.genSense ? ` <span class="apagat">${num(S.genSense)} cançons són d'artistes sense etiquetes a internet: les proposaré per com sonen.</span>` : ""}</p>
    <div class="ge-llista">${E.map((g, i) => `<div class="ge-fila">
        <input type="text" class="ge-nom" data-gi="${i}" value="${h(g.nom)}">
        ${total ? `<div class="ge-barra" title="${num(g.n)} cançons"><i style="width:${Math.max(2, (100 * (g.n || 0)) / Math.max(...E.map((x) => x.n || 0), 1))}%"></i><span>${num(g.n || 0)}${g.pct != null ? ` · ${g.pct}%` : ""}</span></div>` : ""}
        <div class="ge-fam">${g.families.map((k) => `<span class="etiqueta">${h(nomFamilia(k))}<button class="ico mini" title="Treure-la d'aquest gènere" data-treu-fam="${i}:${k}">${ico("x")}</button></span>`).join("")}
          ${lliures.length ? `<select class="ge-afeg" data-gi="${i}"><option value="">+ família...</option>${lliures.map((f) => `<option value="${f.clau}">${h(f.nom)}</option>`).join("")}</select>` : ""}
          ${g.exemples && g.exemples.length ? `<div class="apagat petit ge-ex">p. ex. ${h(g.exemples.slice(0, 4).join(", "))}</div>` : ""}</div>
        <select class="ge-ajunta" data-gi="${i}" title="Ajuntar aquest gènere amb un altre"><option value="">Ajuntar amb...</option>${E.map((x, j) => (j === i ? "" : `<option value="${j}">${h(x.nom)}</option>`)).join("")}</select>
        <button class="ico" title="Treure aquest gènere" data-treu-gen="${i}">${ico("x")}</button></div>`).join("")}</div>
    <div class="fila mt"><button class="btn" id="ge-nou">+ Afegir un gènere</button>${E.length < 8 || E.length > 10 ? `<span class="suau petit">Ara en tens ${E.length}: el millor són entre 8 i 10.</span>` : ""}</div>`;
  $$(".ge-nom", c).forEach((x) => (x.oninput = () => { E[+x.dataset.gi].nom = x.value; }));
  $$("[data-treu-fam]", c).forEach((b) => (b.onclick = () => { const [i, k] = b.dataset.treuFam.split(":"); E[+i].families = E[+i].families.filter((x) => x !== k); pintaLlistaGeneres(); }));
  $$(".ge-afeg", c).forEach((s) => (s.onchange = () => { if (s.value) E[+s.dataset.gi].families.push(s.value); pintaLlistaGeneres(); }));
  $$(".ge-ajunta", c).forEach((s) => (s.onchange = () => {
    if (s.value === "") return;
    const a = E[+s.dataset.gi], b = E[+s.value];
    b.families.push(...a.families); b.n = (b.n || 0) + (a.n || 0); b.pct = b.pct != null && a.pct != null ? Math.round((b.pct + a.pct) * 10) / 10 : b.pct;
    b.exemples = [...(b.exemples || []), ...(a.exemples || [])];
    E.splice(+s.dataset.gi, 1); pintaLlistaGeneres();
  }));
  $$("[data-treu-gen]", c).forEach((b) => (b.onclick = () => { E.splice(+b.dataset.treuGen, 1); pintaLlistaGeneres(); }));
  $("#ge-nou").onclick = () => { E.push({ nom: "Gènere nou", families: [] }); pintaLlistaGeneres(); };
  $("#ge-cancel").onclick = () => { S.genEdit = null; pintaLlistaGeneres(); };
  $("#ge-desa").onclick = async () => {
    const buits = E.filter((g) => !g.nom.trim());
    if (buits.length) return toast("Posa nom a tots els gèneres.", "avis");
    const desat = await api().desa_generes(E.map((g) => ({ nom: g.nom.trim(), families: g.families })));
    S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), generes: desat };
    S.genEdit = null;
    toast(`Llista desada: ${desat.length} gèneres. Ara ja et puc proposar el gènere de cada cançó.`, "ok");
    pintaLlistaGeneres(); pintaDJ();
  };
}

/* ------------------------------------------------------------------ propostes per canco */
async function proposaGeneres() {
  const camps = $$("#g-camps .pastilla.on").map((p) => p.dataset.v);
  if (!camps.length) return toast("Tria què vols que et proposi.", "avis");
  if (camps.includes("genere") && !generesDesats().length && !camps.includes("energia")) return toast("Primer desa la teva llista de gèneres (a dalt).", "avis");
  const c = carpetesTriades("generes");
  if (!c.length) return toast("Tria alguna carpeta.", "avis");
  S.genCamps = camps; S.genTotes = $("#g-totes").checked;
  S.gen = { propostes: [], buscant: true, dec: {}, fetes: new Set() };
  $("#g-proposa").disabled = true;
  pintaPropostesGen();
  const afegeix = (llista) => {
    const nous = llista.slice(S.gen.propostes.length);
    marcaPerDefecte(nous);
    S.gen.propostes.push(...nous);
    if (S.vista === "generes" && nous.length) pintaPropostesGen();
  };
  const e = await feina("classifica", { quina: c, camps, totes_energia: S.genTotes, _titol: "Proposant gènere i energia" }, {
    enParcial: (acum) => { if (S.gen && S.gen.buscant) { S.gen.apresos = acum.apresos; afegeix(acum.propostes || []); } },
  });
  if (!S.gen) return;
  S.gen.buscant = false;
  if (teResultat(e)) { S.gen.apresos = e.resultat.apresos; afegeix(e.resultat.propostes); }
  if ($("#g-proposa")) $("#g-proposa").disabled = false;
  if (S.vista === "generes") pintaPropostesGen();
}
// per sobre del minim, marcada; per sota, desmarcada (si no l'has tocat tu)
function marcaPerDefecte(props) {
  const m = minimGen();
  for (const p of props) {
    const d = (S.gen.dec[p.path] = S.gen.dec[p.path] || {});
    for (const k of ["genere", "energia"]) {
      if (!p[k]) continue;
      d[k] = d[k] || { v: p[k].proposat };
      if (!d[k].tocat) d[k].on = p[k].punts >= m;
    }
  }
}
const colorPunts = (pt, m) => (pt >= m ? "ok" : pt >= m - 2 ? "avis" : "");
function cellaGen(p, k, opcions) {
  const x = p[k];
  if (!x) return `<td class="apagat petit">${h(k === "genere" ? p.genere_actual || "" : p.energia_actual || "")}</td>`;
  const d = S.gen.dec[p.path][k], m = minimGen();
  const actual = k === "genere" ? p.genere_actual : p.energia_actual;
  const det = k === "genere" ? [x.de_internet != null && `internet ${x.de_internet}`, x.de_so != null && `so ${x.de_so}`].filter(Boolean).join(" · ") : `mitjana dels veïns ${x.mitjana}`;
  return `<td><div class="g-cel ${d.on ? "" : "off"}"><input type="checkbox" data-gk="${k}" data-p='${q(p.path)}' ${d.on ? "checked" : ""}>
      <span class="vell" title="Ara">${h(actual || "—")}</span>→
      <select data-gv="${k}" data-p='${q(p.path)}'>${[...new Set([d.v, ...opcions])].map((o) => `<option ${o === d.v ? "selected" : ""}>${h(o)}</option>`).join("")}</select>
      <span class="etiqueta ${colorPunts(x.punts, m)}" title="Puntuació (0-10): ${h(det)}">${x.punts.toFixed(1)}</span></div></td>`;
}
function pintaPropostesGen() {
  const c = $("#g-res");
  if (!c || !S.gen) return;
  const G = S.gen, m = minimGen();
  const props = G.propostes.filter((p) => !G.fetes.has(p.path) && (p.genere || p.energia));
  const visibles = (S.genAmaga ? props.filter((p) => ["genere", "energia"].some((k) => p[k] && p[k].punts >= m)) : props).slice(0, S.genLim);
  const noms = generesDesats().map((g) => g.nom);
  const nMarcats = props.reduce((s, p) => s + ["genere", "energia"].filter((k) => p[k] && G.dec[p.path][k].on).length, 0);
  const ap = G.apresos;
  c.innerHTML = `<div class="fila mb"><h2 style="margin:0">${G.buscant ? `<span class="vinil petit gira" style="display:inline-block;vertical-align:middle"><span></span></span> ` : ""}${num(props.length)} propostes</h2>
      ${ap ? `<span class="suau petit">Aprenc de ${num(ap.energia)} cançons teves amb energia i ${num(ap.genere)} amb un dels teus gèneres.</span>` : ""}
      <span class="espai"></span><label class="fila petit suau"><input type="checkbox" id="g-amaga" ${S.genAmaga ? "checked" : ""}>Només les de ${m} punts o més</label></div>
    <div class="targeta"><div class="llegenda mb"><span><b>Puntuació (0-10)</b>: com de segur n'estic. 10 = totes les pistes diuen el mateix.</span>
      <span><b>Gènere</b>: les etiquetes d'internet de l'artista i com sona comparada amb les teves cançons d'aquell gènere.</span>
      <span><b>Energia</b>: com sona (volum, ritme, greus, brillantor) comparada amb les teves cançons que ja en tenen.</span>
      <span>Per sota de <b>${m}</b> surten desmarcades. Escolta-les ▶ abans de decidir.</span></div>
    ${props.length ? `<table class="taula g-taula"><thead><tr><th>Cançó</th><th>Gènere</th><th>Energia</th><th></th></tr></thead><tbody>
      ${visibles.map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td>
        ${cellaGen(p, "genere", noms)}${cellaGen(p, "energia", ENERGIES)}
        <td class="acc">${botonsFitxer(p.path, { track: { artista: p.artista, titol: p.titol }, rebusca: false })}<button class="ico" title="Descartar: no m'ho tornis a proposar" data-g-desc='${q(p.path)}'>${ico("x")}</button></td></tr>`).join("")}
    </tbody></table>${props.length > visibles.length && !S.genAmaga ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(visibles.length)} de ${num(props.length)}.</span><button class="btn petit" id="g-mes">Mostra'n més</button></div>` : ""}`
    : `<p class="suau">${G.buscant ? "Escoltant i buscant... les propostes van sortint aquí." : "Cap proposta: tot està com jo ho posaria (o ja ho havies descartat)."}</p>`}</div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)">${nMarcats}</b> canvis marcats</span><span class="espai"></span>
      ${botonsMarca("gen")}<button class="btn prim gran" id="g-aplica" ${nMarcats ? "" : "disabled"}>${ico("check")}Aplicar els marcats</button></div>`;
  $("#g-amaga").onchange = (ev) => { S.genAmaga = ev.target.checked; pintaPropostesGen(); };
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
  S.moure = null; S.tauler = null;
  toast(`Fet: ${e.resultat.fetes.length} cançons.${e.resultat.errors.length ? ` ${e.resultat.errors.length} no s'han pogut escriure (mira Activitat).` : ""} El programa n'aprèn per a la propera vegada.`, e.resultat.errors.length ? "avis" : "ok");
  if (S.vista === "generes") pintaPropostesGen();
}


/* ------------------------------------------------------------------ llistes DJ + gènere
   Les teves cançons (carpetes + les teves llistes d'Spotify) repartides en una llista
   per gènere, igual a Spotify i al rekordbox.xml. Proposo -> ho canvies -> les faig. */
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
      <p class="suau petit" style="margin:4px 0 0">Reparteixo les teves cançons en ${G.length} llistes (${G.map((g) => h(prefixDJ() + g.nom)).join(", ")}). A Spotify en faig de <b>noves</b> (les velles no les toco) i el rekordbox.xml té les mateixes. Una cançó pot anar a dues llistes.</p></div></div>
    <div class="fila mt g-opcions"><div class="barra-carpetes"><span class="suau">Cançons de:</span>${triaCarpetes("llistesdj", ["noves", "coleccio"])}</div>
      <label class="fila petit suau"><input type="checkbox" id="dj-sp" ${S.djSp === false ? "" : "checked"}>i de les meves llistes d'Spotify (i les que m'agraden)</label>
      <label class="fila petit suau" title="Com comencen els noms de les llistes">Nom: <input type="text" id="dj-pref" value="${h(prefixDJ())}" style="width:70px">+ gènere</label>
      <span class="espai"></span><button class="btn prim" id="dj-proposa" ${D && D.buscant ? "disabled" : ""}>${ico("estrella")}Preparar les llistes</button></div>
    <div id="dj-res"></div>`;
  lligaTriaCarpetes("llistesdj");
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
  const c = carpetesTriades("llistesdj"), sp = $("#dj-sp").checked;
  if (!c.length && !sp) return toast("Tria alguna carpeta o les teves llistes d'Spotify.", "avis");
  S.djSp = sp;
  S.dj = { cancons: [], buscant: true, filtre: "", etiq: false, fet: null };
  S.djLim = 300;
  pintaDJ();
  const e = await feina("llistes_dj", { quina: c.length ? c : null, de_spotify: sp, _titol: "Preparant les llistes DJ" }, {
    enParcial: (acum) => { if (S.dj && S.dj.buscant) { S.dj.cancons = acum.cancons || []; if (S.vista === "generes") pintaResultatDJ(); } },
  });
  if (!S.dj) return;
  S.dj.buscant = false;
  if (teResultat(e)) Object.assign(S.dj, { cancons: e.resultat.cancons, generes: e.resultat.generes, fetes: e.resultat.fetes || {} });
  if (S.vista === "generes") pintaDJ();
}
function pintaResultatDJ() {
  const c = $("#dj-res"), D = S.dj;
  if (!c || !D) return;
  const noms = generesDesats().map((g) => g.nom), pref = prefixDJ();
  const per = Object.fromEntries(noms.map((n) => [n, D.cancons.filter((x) => x.generes.includes(n))]));
  const sense = D.cancons.filter((x) => !x.generes.length), noSp = D.cancons.filter((x) => !x.id);
  const filtres = [["", "Totes", D.cancons.length], ...noms.map((n) => [n, pref + n, per[n].length]), ["-", "Sense gènere", sense.length], ["!", "No són a Spotify", noSp.length]];
  const llista = D.filtre === "" ? D.cancons : D.filtre === "-" ? sense : D.filtre === "!" ? noSp : per[D.filtre] || [];
  const visibles = llista.slice(0, S.djLim);
  const perEtiq = D.cancons.filter((x) => x.path && x.de !== "etiqueta" && x.generes.length);
  const nSp = noms.filter((n) => per[n].some((x) => x.id)).length;
  c.innerHTML = `<div class="fila mt mb"><h3 style="margin:0">${D.buscant ? `<span class="vinil petit gira" style="display:inline-block;vertical-align:middle"><span></span></span> ` : ""}${num(D.cancons.length)} cançons</h3>
      <span class="suau petit">${D.buscant ? "Llegint les teves llistes i mirant el gènere de cada cançó..." : "Canvia la llista d'una cançó amb les fitxes: la ✕ la treu, «+» la posa a una altra."}</span></div>
    <div class="pastilles mb">${filtres.map(([v, t, n]) => `<span class="pastilla ${D.filtre === v ? "on" : ""}" data-djf="${h(v)}">${h(t)} <b>${num(n)}</b></span>`).join("")}</div>
    ${llista.length ? `<table class="taula g-taula"><thead><tr><th>Cançó</th><th>Llistes</th><th>D'on</th><th></th></tr></thead><tbody>
      ${visibles.map((x) => { const i = D.cancons.indexOf(x); return `<tr><td><div class="canco"><div class="txt"><div class="t">${h(x.titol)}</div><div class="a">${h(x.artista)}${x.llistes && x.llistes.length ? ` <span class="apagat">· a ${h(x.llistes.slice(0, 2).join(", "))}${x.llistes.length > 2 ? "…" : ""}</span>` : ""}</div></div></div></td>
        <td><div class="ge-fam">${x.generes.map((g) => `<span class="etiqueta">${h(pref + g)}<button class="ico mini" title="Treure-la d'aquesta llista" data-dj-treu="${i}:${h(g)}">${ico("x")}</button></span>`).join("")}
          <select class="dj-afeg" data-di="${i}"><option value="">+</option>${noms.filter((n) => !x.generes.includes(n)).map((n) => `<option value="${h(n)}">${h(pref + n)}</option>`).join("")}</select></div></td>
        <td class="petit">${x.de === "etiqueta" ? `<span class="etiqueta ok" title="L'etiqueta Gènere del fitxer">etiqueta</span>` : x.de === "internet" ? `<span class="etiqueta ${colorPunts(x.punts, minimGen())}" title="Etiquetes d'estil de l'artista a internet (puntuació 0-10)">internet ${x.punts.toFixed(1)}</span>` : x.de === "teu" ? `<span class="etiqueta ok">tu</span>` : `<span class="apagat">—</span>`}
          ${x.id ? "" : `<div class="apagat petit">no és a Spotify</div>`}</td>
        <td class="acc">${x.path ? botonsFitxer(x.path, { track: { id: x.id, artista: x.artista, titol: x.titol }, rebusca: false, espectre: false }) : botoSpotify({ id: x.id, artista: x.artista, titol: x.titol })}</td></tr>`; }).join("")}
    </tbody></table>${llista.length > visibles.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(visibles.length)} de ${num(llista.length)}.</span><button class="btn petit" id="dj-mes">Mostra'n més</button></div>` : ""}`
    : `<p class="suau">${D.buscant ? "Les cançons van sortint aquí." : "Cap cançó."}</p>`}
    ${D.fet ? `<div class="info-caixa mt"><b>Fet.</b> ${D.fet.map((l) => `<a href="#" data-url="${h(l.url)}">${h(l.nom)}</a> (${num(l.n)}${l.nova ? ", nova" : ""})`).join(" · ")}. ${D.xml ? "El rekordbox.xml també està al dia: al rekordbox, importa la carpeta «Llistes DJ»." : "Al rekordbox: escriu el rekordbox.xml (Configuració > rekordbox) i importa la carpeta «Llistes DJ»."}</div>` : ""}
    ${D.buscant ? "" : `<div class="barra-accio"><span class="suau"><b style="color:var(--text)">${nSp}</b> llistes a Spotify</span>
      ${perEtiq.length ? `<label class="fila petit suau" title="Perquè surtin també a les llistes del rekordbox (que fa servir l'etiqueta Gènere)"><input type="checkbox" id="dj-etiq" ${D.etiq ? "checked" : ""}>Posa el gènere a l'etiqueta de les ${num(perEtiq.length)} baixades que no el tenen</label>` : ""}
      <span class="espai"></span><button class="btn prim gran" id="dj-crea" ${nSp ? "" : "disabled"}>${ico("spotify")}Fer les llistes a Spotify</button></div>`}`;
  $$("[data-djf]", c).forEach((p) => (p.onclick = () => { D.filtre = p.dataset.djf; S.djLim = 300; pintaResultatDJ(); }));
  $$("[data-dj-treu]", c).forEach((b) => (b.onclick = () => {
    const [i, g] = [+b.dataset.djTreu.split(":")[0], b.dataset.djTreu.slice(b.dataset.djTreu.indexOf(":") + 1)];
    const x = D.cancons[i]; x.generes = x.generes.filter((y) => y !== g); x.de = x.generes.length ? "teu" : ""; pintaResultatDJ();
  }));
  $$(".dj-afeg", c).forEach((s) => (s.onchange = () => { if (!s.value) return; const x = D.cancons[+s.dataset.di]; x.generes.push(s.value); x.de = "teu"; pintaResultatDJ(); }));
  if ($("#dj-mes")) $("#dj-mes").onclick = () => { S.djLim += 300; pintaResultatDJ(); };
  if ($("#dj-etiq")) $("#dj-etiq").onchange = (ev) => { D.etiq = ev.target.checked; };
  if ($("#dj-crea")) $("#dj-crea").onclick = creaDJ;
}
async function creaDJ() {
  const D = S.dj, noms = generesDesats().map((g) => g.nom);
  const llistes = noms.map((n) => ({ genere: n, ids: D.cancons.filter((x) => x.id && x.generes.includes(n)).map((x) => x.id) })).filter((l) => l.ids.length);
  const etiquetes = D.etiq ? D.cancons.filter((x) => x.path && x.de !== "etiqueta" && x.generes.length).map((x) => ({ path: x.path, genere: x.generes[0] })) : [];
  if (etiquetes.length) deixaAnar(etiquetes.map((x) => x.path));
  const e = await feina("llistes_dj_crea", { llistes, etiquetes, _titol: `Fent ${llistes.length} llistes DJ a Spotify` });
  if (!teResultat(e)) return;
  D.fet = e.resultat.llistes; D.xml = e.resultat.xml;
  if (e.resultat.etiquetes) { etiquetes.forEach((x) => { const c = D.cancons.find((y) => y.path === x.path); if (c) c.de = "etiqueta"; }); S.moure = null; S.tauler = null; }
  toast(`Fet: ${D.fet.length} llistes a Spotify.`, "ok");
  if (S.vista === "generes") pintaResultatDJ();
}
