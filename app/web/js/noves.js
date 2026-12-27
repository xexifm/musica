/* ------------------------------------------------------------------ revisar les noves
   Una sola pantalla per a 1 Noves (ronda 13): a dalt les que tens per triar; a sota
   cada canco amb la qualitat, el que li falta (tambe titol, artista, any i caratula: es
   completen aqui mateix), si ja la tens amb un altre nom, i el genere/energia PROPOSATS
   (nomes si no en te). Tu decideixes (regla 4) i "Aplicar i moure" escriu les etiquetes i mou
   les llestes a 2 Musica (rekordbox.xml i llistes DJ al dia). Les propostes es
   preparen en acabar cada baixada: normalment ja hi son quan obres la pantalla. */
S.nov = null;        // {files, dec, minim, buscant, ...}
S.novAmaga = false;
S.novLim = 200;
const DADES_NOV = ["titol", "artista", "any", "caratula"];
const faltaDada = (f, k) => (k === "any" ? !/^\d{4}/.test(f.any || "") : !f[k]);
const segurDup = (f) => (f.dup || []).some((d) => d.segur);
const minimNov = () => (S.nov && S.nov.minim != null ? S.nov.minim : (S.ini.config.classificacio || {}).minim ?? 7.5);

VISTES.noves = async () => {
  const n = S.ini.noms;
  vista().innerHTML = capEina("Revisar les noves", `Les cançons de <b>${h(n.noves)}</b> en un sol lloc: escolta-les, accepta o canvia el que et proposo i, amb un clic, les etiqueto i les passo a <b>${h(n.coleccio)}</b> (i al rekordbox.xml i a les llistes DJ).`, "moure",
    `<button class="btn" id="nv-recarrega">${ico("refresca")}Tornar a llegir</button>`) +
    `<div class="targeta mb" id="nv-tg" hidden></div><div id="nv-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint ${h(n.noves)}...</div></div>`;
  $("#nv-recarrega").onclick = () => { S.nov = null; VISTES.noves(); };
  pintaTriarNoves();
  if (S.nov && !S.nov.buscant) return pintaNoves();
  if (!S.nov) carregaNoves();
};
async function pintaTriarNoves() {
  const c = $("#nv-tg");
  if (!c) return;
  const G = ((await api().per_triar()) || []).filter((g) => g.tipus !== "millor");
  if (!$("#nv-tg")) return;
  c.hidden = !G.filter((g) => !S.tgFets.has(g.grup)).length;
  // la triada va a 1 Noves: es torna a llegir la llista
  if (!c.hidden) pintaPerTriar(c, G, { enTriar: () => { pintaTriarNoves(); S.nov = null; if (S.vista === "noves") carregaNoves(); } });
}
async function carregaNoves() {
  S.nov = { files: [], dec: {}, buscant: true };
  const e = await feina("noves", { _titol: "Revisant les noves" }, {
    enParcial: (acum) => { if (S.nov && S.nov.buscant && acum.files) { Object.assign(S.nov, acum); if (S.vista === "noves") pintaNoves(); } },
  });
  if (!S.nov) return;
  S.nov.buscant = false;
  if (teResultat(e)) Object.assign(S.nov, e.resultat);
  else if (e && e.error && !S.nov.files.length) {        // no es el mateix "no n'hi ha" que "no ho he pogut llegir"
    S.nov = null;
    if (S.vista === "noves" && $("#nv-cont")) $("#nv-cont").innerHTML = noLlegida(e);
    return;
  }
  // el que ja has tocat mentre buscava es queda com ho has deixat
  const tocades = S.nov.dec;
  S.nov.dec = {};
  marcaNoves();
  for (const [p, d] of Object.entries(S.nov.dec)) {
    const t = tocades[p];
    if (!t) continue;
    for (const k of ["g", "e"]) if (t[k].tocat) d[k] = t[k];
    for (const k in t.c) if (t.c[k].tocat && d.c[k]) d.c[k] = t.c[k];
    if (t.mouTocat) Object.assign(d, { mou: t.mou, mouTocat: true });
  }
  if (S.vista === "noves") pintaNoves();
}
function marcaNoves() {
  const N = S.nov, m = minimNov();
  for (const f of N.files) {
    if (N.dec[f.path]) continue;
    const g = f.p_genere, e = f.p_energia, c = {};
    for (const k of DADES_NOV) if (faltaDada(f, k)) {
      const p = (f.p_dades || {})[k];
      c[k] = { v: !p ? "" : k === "caratula" ? p.id : p.proposat, on: !!p && passaMinim(p.punts, m), tocat: false };
    }
    N.dec[f.path] = {
      g: { v: g ? g.proposat : "", on: !!g && passaMinim(g.punts, m), tocat: false },
      e: { v: e ? e.proposat : "", on: !!e && passaMinim(e.punts, m), tocat: false },
      c, mou: !segurDup(f),        // una que ja tens no es mou si no ho dius tu
    };
  }
}
// el que li faltaria despres d'aplicar el que has marcat
function faltaNova(f) {
  const d = S.nov.dec[f.path] || { g: {}, e: {}, c: {} };
  return f.falta.filter((x) => !(d.c[x] && d.c[x].on && d.c[x].v) && !((x === "genere" || x === "genere_llista") && d.g.on && d.g.v) && !(x === "energia" && d.e.on && d.e.v));
}
function cellaNova(f, k) {
  const N = S.nov, d = N.dec[f.path][k], m = minimNov();
  const p = k === "g" ? f.p_genere : f.p_energia;
  const actual = k === "g" ? f.genere : f.energia;
  const cal = k === "g" ? f.falta.includes("genere") || f.falta.includes("genere_llista") || (N.te_llista && !actual) : !actual;
  if (!cal && !p) return `<td class="petit">${h(actual || "—")}</td>`;
  if (k === "g" && !N.te_llista) return `<td class="petit apagat" title="Primer fes la teva llista de gèneres a Gènere i energia">${h(actual || "—")}</td>`;
  const opc = k === "g" ? opcionsGenere(d.v) : `<option value="" ${d.v ? "" : "selected"}>—</option>` + ENERGIES.map((o) => `<option ${o === d.v ? "selected" : ""}>${o}</option>`).join("");
  const det = !p ? "" : k === "g" ? [p.de_model != null && `com sona ${p.de_model}`, p.de_internet != null && `internet ${p.de_internet}`, p.de_so != null && `les teves semblants ${p.de_so}`, p.de_artista != null && `altres seves ${p.de_artista}`].filter(Boolean).join(" · ") : `mitjana dels veïns ${p.mitjana}`;
  return `<td><div class="g-cel ${d.on ? "" : "off"}"><input type="checkbox" data-nk="${k}" data-p='${q(f.path)}' ${d.on ? "checked" : ""} ${d.v ? "" : "disabled"}>
      ${actual ? `<span class="vell" title="Ara">${h(actual)}</span>→` : ""}
      <select data-nv="${k}" data-p='${q(f.path)}'>${opc}</select>
      ${p ? etiquetaPunts(p.punts, m, det) : `<span class="apagat petit" title="No tinc prou pistes per proposar-ne: tria-la tu">tria-la</span>`}</div></td>`;
}
// el titol, l'artista, l'any i la caratula que falten: es completen a la mateixa fila
function dadesNova(f) {
  const N = S.nov, d = N.dec[f.path].c, m = minimNov();
  const parts = DADES_NOV.filter((k) => d[k]).map((k) => {
    const p = (f.p_dades || {})[k];
    if (k === "caratula" && !p) return "";
    const nom = CAMP_NOM[k][0].toUpperCase() + CAMP_NOM[k].slice(1);
    return `<span class="nv-dada ${d[k].on ? "" : "off"}"><label class="fila"><input type="checkbox" data-nd="${k}" data-p='${q(f.path)}' ${d[k].on ? "checked" : ""} ${d[k].v ? "" : "disabled"}>${nom}</label>
      ${k === "caratula" ? `<img src="${h((p.proposat || {}).src || "")}" width="36" height="36" alt="Caràtula proposada">`
        : `<input type="text" class="${k}" data-ndv="${k}" data-p='${q(f.path)}' value="${h(d[k].v)}" ${k === "any" ? 'maxlength="4" inputmode="numeric" placeholder="any"' : `placeholder="escriu-lo"`} aria-label="${nom}">`}
      ${p ? etiquetaPunts(p.punts, m, p.font) : ""}</span>`;
  }).join("");
  return parts ? `<div class="nv-dades">${parts}</div>` : "";
}
// "ja la tens": una fila a sota per cada copia, amb les dues sortides
function dupNova(f) {
  const N = S.nov;
  return (f.dup || []).map((x, i) => {
    const que = x.segur ? "Ja la tens" : "Potser ja la tens";
    const dades = [x.dur ? mmss(x.dur) : "", x.br ? x.br + " kbps" : ""].filter(Boolean).join(" · ");
    const b = (nova) => `<button class="btn petit ${x.segur && nova === x.nova_millor ? "prim" : ""}" data-ndup='${q(f.path)}' data-i="${i}" data-nova="${nova ? 1 : ""}">${nova ? "Quedar-me aquesta" : x.a_coleccio ? "Quedar-me la que ja tinc" : "Quedar-me l'altra"}</button>`;
    return `<tr class="nv-dup"><td colspan="7"><div class="nv-dup-c"><div class="txt"><span class="etiqueta ${x.segur ? "avis" : ""}">${que}</span> <b>${h(x.nom)}</b> <span class="suau petit">a&nbsp;${h(x.carpeta).replace(" ", "&nbsp;")}${dades ? " · " + dades : ""}</span>
        <div class="petit suau">${h(x.motiu)} ${x.segur ? (x.nova_millor ? "La nova té més qualitat." : "La nova no és millor.") : ""}</div></div>
      ${khzBarra(x.khz, N.khz_minim, x.path)}<span class="acc">${botonsFitxer(x.path, { spotify: false, rebusca: false, mp3tag: false, carpeta: false })}</span>
      <span class="nv-dup-b">${x.nova_millor ? b(true) + b(false) : b(false) + b(true)}<button class="btn petit fantasma" data-ndno='${q(f.path)}' data-i="${i}" title="Són dues cançons diferents: no m'ho tornis a dir">No és la mateixa</button></span></div></td></tr>`;
  }).join("");
}
async function quedaNova(f, x, nova) {
  const [conserva, treu] = nova ? [f.path, x.path] : [x.path, f.path];
  deixaAnar([conserva, treu]);
  const e = await feina("noves_dup", { conserva, treu, _titol: "Quedant-me amb una de les dues" });
  if (!e || e.estat !== "fet") return;
  S.tauler = null; S.moure = null;
  toast(e.resultat.a_coleccio && nova ? `La nova és ara a ${h(S.ini.noms.coleccio)}, amb les teves etiquetes. L'altra, a la paperera.` : "Fet: l'altra és a la paperera de Windows.", "ok");
  const N = S.nov;
  if (!N) return;
  // si la nova ha anat al lloc de la vella, aquella ruta segueix existint (i una altra de nova encara hi pot ser igual)
  const fora = e.resultat.path === treu ? conserva : treu;
  N.files = N.files.filter((y) => y.path !== fora);
  N.files.forEach((y) => { if (!y.dup) return; y.dup = y.dup.filter((z) => z.path !== fora); y.dup.forEach((z) => { if (z.path === e.resultat.path) Object.assign(z, { khz: null, nova_millor: false }); }); alliberaNova(y); });
  if (S.vista === "noves") pintaNoves();
}
function alliberaNova(f) { const d = S.nov.dec[f.path]; if (d && !segurDup(f) && !d.mouTocat) d.mou = true; }
function pintaNoves() {
  const c = $("#nv-cont"), N = S.nov;
  if (!c || !N) return;
  if (!N.dec) N.dec = {};
  marcaNoves();
  const n = S.ini.noms, m = minimNov();
  if (!N.files.length && !N.buscant) {
    c.innerHTML = `<div class="targeta buit-gran">${ico("check")}<div>No hi ha res a <b>${h(n.noves)}</b>. Quan baixis cançons, les revisaràs aquí.</div></div>`;
    return;
  }
  const amb = (f) => ["g", "e"].some((k) => { const p = k === "g" ? f.p_genere : f.p_energia; return p && passaMinim(p.punts, m); });
  const llista = S.novAmaga ? N.files.filter((f) => amb(f) || !faltaNova(f).length) : N.files;
  const vis = llista.slice(0, S.novLim);
  const llestes = N.files.filter((f) => !faltaNova(f).length);
  const aMoure = llestes.filter((f) => N.dec[f.path].mou);
  const nEtiq = N.files.filter((f) => [N.dec[f.path].g, N.dec[f.path].e, ...Object.values(N.dec[f.path].c)].some((d) => d.on && d.v)).length;
  const nDup = N.files.filter(segurDup).length, nPot = N.files.filter((f) => (f.dup || []).length && !segurDup(f)).length;
  const nProp = N.files.filter((f) => f.p_genere || f.p_energia).length;
  c.innerHTML = `<div class="fila mb"><h2 style="margin:0">${N.buscant ? `<span class="vinil petit gira" style="display:inline-block;vertical-align:middle"><span></span></span> ` : ""}${num(N.files.length)} cançons a ${h(n.noves)}</h2>
      <span class="suau petit">${N.buscant ? "Mirant si ja en tens alguna i preparant les propostes..." : `${num(llestes.length)} llestes per moure · ${num(nProp)} amb proposta${nDup ? ` · <b>${num(nDup)} que ja tens</b>` : ""}${nPot ? ` · ${num(nPot)} que potser ja tens` : ""}`}</span></div>
    ${(N.avisos || []).map((a) => `<p class="avis-caixa petit">${h(a)}</p>`).join("")}
    ${!N.te_llista ? `<p class="avis-caixa petit">Encara no tens la llista de gèneres: només et proposo l'energia. <a data-v-anar="generes">Fer-la a Gènere i energia</a></p>` : ""}
    <div class="targeta"><div class="mb">${filtrePunts("nov", m, S.novAmaga, EXPLICA_GEN)}</div>
    <table class="taula g-taula nv-taula"><thead><tr><th>Cançó</th><th>Qualitat</th><th>Gènere</th><th>Energia</th><th>Li falta</th><th title="Moure-la a ${h(n.coleccio)}">Moure</th><th></th></tr></thead><tbody>
    ${vis.map((f) => {
      const falta = faltaNova(f), d = N.dec[f.path];
      return `<tr class="${falta.length ? "" : "nv-llesta"}"><td><div class="canco"><div class="txt"><div class="t">${h(f.titol || f.nom)}${f.llarga ? ` <span class="etiqueta" title="Versió llarga, amb entrada i sortida per barrejar">extended</span>` : ""}</div><div class="a">${h(f.artista)}${f.carpeta && f.carpeta !== "." ? ` <span class="etiqueta lila">${h(f.carpeta)}</span>` : ""}</div></div></div>${dadesNova(f)}</td>
        <td>${khzBarra(f.khz, N.khz_minim, f.path)}</td>
        ${cellaNova(f, "g")}${cellaNova(f, "e")}
        <td>${falta.length ? falta.map((x) => `<span class="etiqueta ${x === "qualitat" ? "err" : "avis"}">${CAMP_NOM[x] || x}</span>`).join(" ") : `<span class="etiqueta ok">llesta</span>`}</td>
        <td><input type="checkbox" data-nm='${q(f.path)}' ${!falta.length && d.mou ? "checked" : ""} ${falta.length ? `disabled title="Encara li falta: ${h(falta.map((x) => CAMP_NOM[x] || x).join(", "))}"` : ""}></td>
        <td class="acc">${botonsFitxer(f.path, { track: { artista: f.artista, titol: f.titol }, mp3tag: false, carpeta: false, treu: true })}</td></tr>${dupNova(f)}`;
    }).join("")}</tbody></table>
    ${llista.length > vis.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(vis.length)} de ${num(llista.length)}.</span><button class="btn petit" id="nv-mes">Mostra'n més</button></div>` : ""}
    <p class="suau petit mt">Per canviar un títol o un any que ja hi és, ves a <a data-v-anar="moure">Biblioteca</a>. Si la qualitat és dolenta, el botó «Tornar a buscar» de la fila en baixa unes altres per triar.</p></div>
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)">${nEtiq}</b> amb dades per escriure · <b style="color:var(--text)">${aMoure.length}</b> per moure</span><span class="espai"></span>
      ${botonsMarca("nov")}<button class="btn prim gran" id="nv-aplica" ${(nEtiq || aMoure.length) && !N.buscant ? "" : "disabled"}>${ico("check")}${aMoure.length ? `Aplicar i moure (${aMoure.length})` : "Aplicar"}</button></div>`;
  lligaFiltrePunts("nov", {
    desa: async (v) => { await api().desa_config({ classificacio: { minim: v } }); S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), minim: v }; N.minim = v; N.dec = {}; },
    amaga: (v) => { S.novAmaga = v; }, repinta: pintaNoves });
  $$("[data-v-anar]", c).forEach((a) => (a.onclick = () => mostra(a.dataset.vAnar)));
  if ($("#nv-mes")) $("#nv-mes").onclick = () => { S.novLim += 200; pintaNoves(); };
  $$("[data-nk]", c).forEach((x) => (x.onchange = () => { const d = N.dec[JSON.parse(x.dataset.p)][x.dataset.nk]; d.on = x.checked; d.tocat = true; pintaNoves(); }));
  $$("[data-nv]", c).forEach((x) => (x.onchange = () => { const d = N.dec[JSON.parse(x.dataset.p)][x.dataset.nv]; d.v = x.value; d.on = !!x.value; d.tocat = true; pintaNoves(); }));
  $$("[data-nm]", c).forEach((x) => (x.onchange = () => { N.dec[JSON.parse(x.dataset.nm)].mou = x.checked; N.dec[JSON.parse(x.dataset.nm)].mouTocat = true; pintaNoves(); }));
  $$("[data-nd]", c).forEach((x) => (x.onchange = () => { Object.assign(N.dec[JSON.parse(x.dataset.p)].c[x.dataset.nd], { on: x.checked, tocat: true }); pintaNoves(); }));
  $$("[data-ndv]", c).forEach((x) => {
    const val = () => { const v = x.value.trim(); return x.dataset.ndv === "any" && !/^(19|20)\d{2}$/.test(v) ? "" : v; };
    x.oninput = () => { const v = val(); Object.assign(N.dec[JSON.parse(x.dataset.p)].c[x.dataset.ndv], { v, on: !!v, tocat: true }); };
    x.onchange = () => { if (x.dataset.ndv === "any" && x.value.trim() && !val()) toast("L'any ha de tenir quatre xifres, com 1998.", "avis"); setTimeout(pintaNoves, 150); };   // (150 ms: que el clic que ha tret el focus arribi al seu boto)
  });
  const deDup = (x, k) => { const f = N.files.find((y) => y.path === JSON.parse(x.dataset[k])); return [f, f.dup[+x.dataset.i]]; };
  $$("[data-ndup]", c).forEach((x) => (x.onclick = () => { const [f, d] = deDup(x, "ndup"); $$("[data-ndup]", c).forEach((y) => (y.disabled = true)); quedaNova(f, d, !!x.dataset.nova).finally(() => S.vista === "noves" && pintaNoves()); }));
  $$("[data-ndno]", c).forEach((x) => (x.onclick = async () => {
    const [f, d] = deDup(x, "ndno");
    await api().duplicats_descarta([f.path, d.path]);
    for (const [y, altre] of [[f, d.path], [N.files.find((z) => z.path === d.path), f.path]]) if (y && y.dup) { y.dup = y.dup.filter((z) => z.path !== altre); alliberaNova(y); }
    pintaNoves();
  }));
  const tots = (on) => {
    N.files.forEach((f) => { const d = N.dec[f.path]; ["g", "e"].forEach((k) => { if (d[k].v && (k === "g" ? f.p_genere : f.p_energia)) Object.assign(d[k], { on, tocat: true }); }); Object.values(d.c).forEach((x) => { if (x.v) Object.assign(x, { on, tocat: true }); }); d.mou = on && !segurDup(f); d.mouTocat = true; });
    pintaNoves();
  };
  if ($('[data-marca="nov"]')) $('[data-marca="nov"]').onclick = () => tots(true);
  if ($('[data-desmarca="nov"]')) $('[data-desmarca="nov"]').onclick = () => tots(false);
  $("#nv-aplica").onclick = aplicaNoves;
}
async function aplicaNoves() {
  const N = S.nov, decisions = [], descarts = [];
  for (const f of N.files) {
    const d = N.dec[f.path], x = { path: f.path };
    let dades = false;
    for (const k in d.c) if (d.c[k].on && d.c[k].v) { x[k] = d.c[k].v; dades = true; }
    if (d.g.on && d.g.v) x.genere = d.g.v;
    else if (d.g.tocat && f.p_genere) descarts.push(f.p_genere.descart);    // l'has desmarcada: no te la torno a proposar
    if (d.e.on && d.e.v) x.energia = d.e.v;
    else if (d.e.tocat && f.p_energia) descarts.push(f.p_energia.descart);
    if (!faltaNova(f).length && d.mou) x.moure = true;
    if (dades || x.genere || x.energia || x.moure) decisions.push(x);
  }
  if (!decisions.length) return toast("No hi ha res marcat.", "avis");
  deixaAnar(decisions.map((x) => x.path));
  const e = await feina("noves_aplica", { decisions, descarts, _titol: `Aplicant i movent les noves (${decisions.length})` });
  if (!teResultat(e)) return;
  const r = e.resultat;
  S.moure = null; S.tauler = null; S.nov = null;
  toast(`Fet: ${r.dades ? `${r.dades} amb dades completades, ` : ""}${r.escrites} amb gènere o energia, ${r.moguts} a ${h(S.ini.noms.coleccio)}.${r.rekordbox ? " rekordbox.xml al dia." : ""}${r.llistes_dj ? ` ${r.llistes_dj} llistes DJ al dia.` : ""}${r.no_moguts.length ? ` ${r.no_moguts.length} no s'han mogut (els falta alguna cosa).` : ""}${r.errors.length ? ` ${r.errors.length} errors (mira Activitat).` : ""}`, r.errors.length || r.no_moguts.length ? "avis" : "ok");
  if (S.vista === "noves") VISTES.noves();
}
