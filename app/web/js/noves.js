/* ------------------------------------------------------------------ REVISAR (regla 67)
   Tot el que espera que decideixis: a dalt, "Quina versio vols?"; a sota, cada canco de 1 Noves
   en UNA fila: marca, escoltar, nom, qualitat, genere i energia (ja posats si n'estic segur) i,
   nomes si cal, una linia a sota amb el que li falta o si ja la tens. En taronja, el que cal
   mirar. Les marcades passen a 2 Musica amb el que hi veus escrit (regla 4: res s'escriu de les
   que no marques, si no hi has tocat res). Les propostes es preparen en acabar cada baixada. */
S.nov = null;        // {files, dec, minim, buscant, ...}
S.novVeu = null;     // null = totes; {quin, paths} = nomes les llestes o les que els falta alguna cosa
S.novLim = 200;
const DADES_NOV = ["titol", "artista", "any", "caratula"];
const faltaDada = (f, k) => (k === "any" ? !/^\d{4}/.test(f.any || "") : !f[k]);
const segurDup = (f) => (f.dup || []).some((d) => d.segur);
const minimNov = () => (S.nov && S.nov.minim != null ? S.nov.minim : (S.ini.config.classificacio || {}).minim ?? 7.5);

VISTES.noves = async () => {
  vista().innerHTML = `<div class="cap"><div><h1 id="nv-titol">Revisar</h1></div>
      <div class="accions"><button class="ico cfg" id="nv-recarrega" title="Tornar a llegir ${h(S.ini.noms.noves)}">${ico("refresca")}</button></div></div>
    <div id="nv-tg" hidden></div><div id="nv-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les noves...</div></div>`;
  titolNoves();
  $("#nv-recarrega").onclick = () => { S.nov = null; VISTES.noves(); };
  pintaTriarNoves();
  if (S.nov && !S.nov.buscant) return pintaNoves();
  if (!S.nov) carregaNoves();
};
async function pintaTriarNoves() {
  const c = $("#nv-tg");
  if (!c) return;
  const G = (await api().per_triar()) || [];
  if ($("#nv-tg") !== c) return;
  S.nTriar = G.filter((g) => !S.tgFets.has(g.grup)).length;
  titolNoves(); actualitzaXips();
  if (S.nov && !S.nov.buscant && !S.nov.files.length) pintaNoves();
  c.hidden = !S.nTriar;
  if (c.hidden) c.innerHTML = "";
  // la triada va a 1 Noves: es torna a llegir la llista (una de "millor" substitueix la teva: no cal)
  if (!c.hidden) pintaPerTriar(c, G, { max: 5, enTriar: (g, cap) => { pintaTriarNoves(); if (!cap && g && g.tipus !== "millor" && S.nov) rellegeixNoves(); } });
}
function titolNoves() {
  const n = perRevisar();
  if ($("#nv-titol")) $("#nv-titol").textContent = n ? `${num(n)} ${n === 1 ? "cançó" : "cançons"} per revisar` : "Revisar";
}
// hi ha una canco nova: es torna a llegir sense perdre el que ja has tocat ni el que es veu
async function rellegeixNoves() {
  if (!S.nov || S.nov.buscant) { S.novAltre = true; return; }
  const dec = S.nov.dec, files = S.nov.files;
  S.nov = null;
  await carregaNoves({ dec, files });
}
async function carregaNoves(abans = null) {
  S.nov = { files: [], dec: {}, buscant: true, ...(abans || {}) };
  const e = await feina("noves", { _titol: "Llegint les noves" }, {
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
  conservaTocat(tocades);
  actualitzaXips();
  if (S.vista === "noves") pintaNoves();
  if (S.novAltre) { S.novAltre = false; rellegeixNoves(); }
}
function conservaTocat(tocades) {
  for (const [p, d] of Object.entries(S.nov.dec)) {
    const t = tocades[p];
    if (!t) continue;
    for (const k of ["g", "e"]) if (t[k].tocat) d[k] = t[k];
    for (const k in t.c) if (t.c[k].tocat && d.c[k]) d.c[k] = t.c[k];
    if (t.igualment) d.igualment = true;
    if (t.mouTocat) Object.assign(d, { mou: t.mou, mouTocat: true });
  }
}
// ha canviat alguna cosa a ma, que es desara encara que la canco no passi
const canvisNova = (f) => { const d = S.nov.dec[f.path]; return [d.g, d.e, ...Object.values(d.c)].some((x) => x.on && x.v && x.tocat); };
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
// el que li faltaria despres d'escriure el que hi veus (la qualitat, si l'has donat per bona, no compta)
function faltaNova(f) {
  const d = S.nov.dec[f.path] || { g: {}, e: {}, c: {} };
  return f.falta.filter((x) => !(x === "qualitat" && d.igualment) && !(d.c[x] && d.c[x].on && d.c[x].v) && !((x === "genere" || x === "genere_llista") && d.g.on && d.g.v) && !(x === "energia" && d.e.on && d.e.v));
}
/* Cada camp te tres estats: "" (be), "cal" (en taronja: falta) i "dubte" (en taronja, amb el ✓: t'ho
   proposo pero no n'estic prou segur; no s'escriu fins que ho acceptes o ho canvies). */
const estatCamp = (d) => (d.on && d.v ? "" : d.v ? "dubte" : "cal");
const siNova = (f, k, que) => `<button class="rv-si" data-nsi="${k}" data-p='${q(f.path)}' title="Sí, ${que}">${ico("check")}</button>`;
function perQueNova(f, k) {              // en passar-hi el ratoli: d'on surt la proposta
  const p = k === "g" ? f.p_genere : f.p_energia, m = minimNov();
  if (!p) return "No tinc prou pistes per proposar-ne: tria'l tu.";
  const det = k === "g" ? [p.de_model != null && `com sona ${p.de_model}`, p.de_internet != null && `internet ${p.de_internet}`, p.de_so != null && `les teves semblants ${p.de_so}`, p.de_artista != null && `altres seves ${p.de_artista}`].filter(Boolean).join(" · ") : "mirant les teves cançons que sonen semblant";
  return `T'ho proposo amb un ${p.punts} de 10 (${det}).${passaMinim(p.punts, m) ? "" : " No n'estic prou segur: escolta-la i digues-m'ho."}`;
}
function campNova(f, k) {
  const N = S.nov, d = N.dec[f.path][k], p = k === "g" ? f.p_genere : f.p_energia, actual = k === "g" ? f.genere : f.energia;
  const cal = k === "g" ? f.falta.includes("genere") || f.falta.includes("genere_llista") || (N.te_llista && !actual) : !actual;
  const nom = k === "g" ? "Gènere" : "Energia";
  if (k === "g" && !N.te_llista && !actual) return `<span class="rv-camp g cal"><button class="btn petit" data-v-anar="generes" title="Primer fes la teva llista de gèneres">Gènere?</button></span>`;
  if ((!cal && !p) || (k === "g" && !N.te_llista)) return `<span class="rv-camp ${k} fix" title="${nom}">${h(actual || "—")}</span>`;
  const est = estatCamp(d), buit = `<option value="" ${d.v ? "" : "selected"}>${nom}?</option>`;
  const opc = k === "g" ? opcionsGenere(d.v) + (d.v ? `<option value="">(cap)</option>` : "") : buit + ENERGIES.map((o) => `<option ${o === d.v ? "selected" : ""}>${o}</option>`).join("");
  return `<span class="rv-camp ${k} ${est}"><select data-nv="${k}" data-p='${q(f.path)}' aria-label="${nom}" title="${h((actual ? `Ara: ${actual}, que no és de la teva llista. ` : "") + perQueNova(f, k))}">${opc}</select>${est === "dubte" ? siNova(f, k, "és aquest") : ""}</span>`;
}
// el titol, l'artista, l'any i la caratula que falten: es completen a la mateixa fila
function dadesNova(f) {
  const d = S.nov.dec[f.path].c;
  return DADES_NOV.filter((k) => d[k]).map((k) => {
    const p = (f.p_dades || {})[k], est = estatCamp(d[k]), nom = CAMP_NOM[k][0].toUpperCase() + CAMP_NOM[k].slice(1);
    if (k === "caratula") {
      if (!p || (d[k].tocat && !d[k].on)) return "";
      return `<span class="rv-dada ${est}">${nom} <img src="${h((p.proposat || {}).src || "")}" width="30" height="30" alt="Caràtula proposada">${est ? siNova(f, k, "és aquesta") : ""}<button class="rv-no" data-nno="${k}" data-p='${q(f.path)}' title="No la posis">${ico("x")}</button></span>`;
    }
    return `<label class="rv-dada ${est}">${nom} <input type="text" class="${k}" data-ndv="${k}" data-p='${q(f.path)}' value="${h(d[k].v)}" ${k === "any" ? 'maxlength="4" inputmode="numeric"' : ""} placeholder="${k === "any" ? "" : "escriu-lo"}" title="${p ? h(`Ho he trobat a: ${p.font}`) : ""}">${est === "dubte" ? siNova(f, k, "és correcte") : ""}</label>`;
  }).filter(Boolean).join("");
}
function qualitatNova(f) {
  if (!f.falta.includes("qualitat")) return "";
  const d = S.nov.dec[f.path];
  return d.igualment ? `<span class="rv-dada">La passes encara que tingui poca qualitat <button class="rv-no" data-nig="" data-p='${q(f.path)}' title="Desfer-ho">${ico("x")}</button></span>`
    : `<span class="rv-dada cal">No arriba a la qualitat que demanes <button class="btn petit" data-rebusca='${q(f.path)}'>Buscar-ne una altra</button><button class="btn petit" data-nig="1" data-p='${q(f.path)}'>La vull igualment</button></span>`;
}
// "ja la tens": l'altra copia, amb les dues sortides
function dupNova(f) {
  return (f.dup || []).map((x, i) => {
    const b = (nova) => `<button class="btn petit ${x.segur && nova === x.nova_millor ? "prim" : ""}" data-ndup='${q(f.path)}' data-i="${i}" data-nova="${nova ? 1 : ""}">${nova ? "Em quedo la nova" : x.a_coleccio ? "Em quedo la que tinc" : "Em quedo l'altra"}</button>`;
    return `<div class="rv-dup">${jugaBoto(x.path)}<div class="txt"><b>${x.segur ? "Ja la tens" : "Potser ja la tens"}${x.segur ? (x.nova_millor ? ", però la nova és millor" : " igual o millor") : ""}</b>
        <small title="${h(`${x.nom} (${x.carpeta})${x.dur ? " · " + mmss(x.dur) : ""}${x.br ? ` · ${x.br} kbps` : ""}. ${x.motiu}`)}">${h(x.nom)}${x.segur ? "" : " · " + h(x.motiu)}</small></div>
      ${khzPunt(x.khz, S.nov.khz_minim, x.path)}<span class="rv-dup-b">${x.nova_millor ? b(true) + b(false) : b(false) + b(true)}<button class="btn petit fantasma" data-ndno='${q(f.path)}' data-i="${i}" title="Són dues cançons diferents: no m'ho tornis a dir">No és la mateixa</button></span></div>`;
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
  titolNoves();
  const m = minimNov(), nomCol = h(S.ini.noms.coleccio);
  if (!N.files.length && !N.buscant) {
    c.innerHTML = S.nTriar ? "" : `<div class="targeta buit-gran">${ico("check")}<div><b>Tot revisat.</b><br>Quan baixis cançons noves, les trobaràs aquí.</div></div>`;
    return;
  }
  const llesta = (f) => !faltaNova(f).length;
  const aMoure = N.files.filter((f) => llesta(f) && N.dec[f.path].mou);
  const nDesa = N.files.filter((f) => !aMoure.includes(f) && canvisNova(f)).length;
  const nLl = N.files.filter(llesta).length, nFa = N.files.length - nLl;
  const V = S.novVeu, llista = V ? N.files.filter((f) => V.paths.has(f.path)) : N.files, vis = llista.slice(0, S.novLim);
  const veu = (quin, text) => `<button class="${(V ? V.quin : "") === quin ? "on" : ""}" data-nveu="${quin}">${text}</button>`;
  c.innerHTML = `${(N.avisos || []).map((a) => `<p class="avis-caixa petit">${h(a)}</p>`).join("")}
    ${!N.te_llista && !N.buscant ? `<p class="avis-caixa petit">Encara no tens la llista de gèneres: només et proposo l'energia. <a data-v-anar="generes">Fer-la a Gènere i energia</a></p>` : ""}
    <div class="fila mb rv-cap"><label class="fila"><input type="checkbox" id="nv-totes" ${aMoure.length && aMoure.length === nLl ? "checked" : ""} ${nLl ? "" : "disabled"}>${N.buscant ? "Mirant-les..." : "Totes les llestes"}</label><span class="espai"></span>
      ${nFa && nLl || V ? `<div class="segment">${veu("", `Totes (${num(N.files.length)})`)}${veu("llestes", `Llestes (${num(nLl)})`)}${veu("falta", `Els falta alguna cosa (${num(nFa)})`)}</div>` : ""}</div>
    <div class="rv">${vis.map((f) => {
      const falta = faltaNova(f), d = N.dec[f.path], sota = dadesNova(f) + qualitatNova(f);
      const queFalta = falta.map((x) => CAMP_NOM[x] || x).join(", ");
      return `<div class="rv-fila ${falta.length ? "falta" : d.mou ? "si" : ""}"><input type="checkbox" data-nm='${q(f.path)}' aria-label="Passar-la a ${nomCol}" ${!falta.length && d.mou ? "checked" : ""} ${falta.length ? `disabled title="Encara li falta: ${h(queFalta)}"` : `title="Passar-la a ${nomCol}"`}>
        ${jugaBoto(f.path)}<div class="rv-nom"><b>${h(f.titol || f.nom)}</b><small>${h(f.artista || "sense artista")}${f.llarga ? " · versió llarga" : ""}${f.carpeta && f.carpeta !== "." ? " · " + h(f.carpeta) : ""}</small></div>
        ${khzPunt(f.khz, N.khz_minim, f.path)}${campNova(f, "g")}${campNova(f, "e")}
        ${botoMes(f.path, { track: { artista: f.artista, titol: f.titol } })}<button class="ico" title="No m'agrada: eliminar-la i no tornar-la a baixar" data-nomagrada='${q(f.path)}'>${ico("paperera")}</button>
        ${sota ? `<div class="rv-sota">${sota}</div>` : ""}${dupNova(f)}</div>`;
    }).join("")}</div>
    ${llista.length > vis.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(vis.length)} de ${num(llista.length)}.</span><button class="btn petit" id="nv-mes">Mostra'n més</button></div>` : ""}
    <details class="desplegable mt petit" id="nv-segur" ${S.novSegur ? "open" : ""}><summary>Com decideixo el gènere i l'energia</summary><div class="mt">${filtrePunts("nov", m, null, EXPLICA_GEN)}<p class="suau">El que té menys puntuació surt en taronja, amb un ✓ per acceptar-ho.</p></div></details>
    <div class="barra-accio"><span class="suau">${N.buscant ? "Mirant si ja en tens alguna i preparant les propostes..." : nFa ? `A ${num(nFa)} ${nFa === 1 ? "li" : "els"} falta alguna cosa` : ""}${nDesa && aMoure.length ? ` · també desaré els canvis que has fet a ${num(nDesa)} més` : ""}</span><span class="espai"></span>
      <button class="btn prim gran" id="nv-aplica" ${(nDesa || aMoure.length) && !N.buscant ? "" : "disabled"}>${ico("check")}${aMoure.length || !nDesa ? `Passar ${aMoure.length ? num(aMoure.length) + " " : ""}a la col·lecció` : `Desar els canvis (${num(nDesa)})`}</button></div>`;
  lligaFiltrePunts("nov", {
    desa: async (v) => { await api().desa_config({ classificacio: { minim: v } }); S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), minim: v }; N.minim = v; const vell = N.dec; N.dec = {}; marcaNoves(); conservaTocat(vell); },
    repinta: pintaNoves });
  $("#nv-segur").ontoggle = (ev) => { S.novSegur = ev.target.open; };
  $$("[data-v-anar]", c).forEach((a) => (a.onclick = () => mostra(a.dataset.vAnar)));
  if ($("#nv-mes")) $("#nv-mes").onclick = () => { S.novLim += 200; pintaNoves(); };
  // (les que es veuen no canvien mentre hi treballes: una que completes no desapareix de sota el ratoli)
  $$("[data-nveu]", c).forEach((x) => (x.onclick = () => { const quin = x.dataset.nveu; S.novVeu = quin ? { quin, paths: new Set(N.files.filter((f) => llesta(f) === (quin === "llestes")).map((f) => f.path)) } : null; pintaNoves(); }));
  const camp = (x, k) => { const d = N.dec[JSON.parse(x.dataset.p)]; return d[k] || d.c[k]; };
  $$("[data-nv]", c).forEach((x) => (x.onchange = () => { Object.assign(camp(x, x.dataset.nv), { v: x.value, on: !!x.value, tocat: true }); pintaNoves(); }));
  $$("[data-nsi]", c).forEach((x) => (x.onclick = () => { Object.assign(camp(x, x.dataset.nsi), { on: true, tocat: true }); pintaNoves(); }));
  $$("[data-nno]", c).forEach((x) => (x.onclick = () => { Object.assign(camp(x, x.dataset.nno), { on: false, tocat: true }); pintaNoves(); }));
  $$("[data-nig]", c).forEach((x) => (x.onclick = () => { N.dec[JSON.parse(x.dataset.p)].igualment = !!x.dataset.nig; pintaNoves(); }));
  $$("[data-nm]", c).forEach((x) => (x.onchange = () => { Object.assign(N.dec[JSON.parse(x.dataset.nm)], { mou: x.checked, mouTocat: true }); pintaNoves(); }));
  $("#nv-totes").indeterminate = aMoure.length > 0 && aMoure.length < nLl;
  $("#nv-totes").onchange = (ev) => { const on = ev.target.checked; N.files.filter(llesta).forEach((f) => { if (!on || !segurDup(f)) Object.assign(N.dec[f.path], { mou: on, mouTocat: true }); }); pintaNoves(); };
  $$("[data-ndv]", c).forEach((x) => {
    const val = () => { const v = x.value.trim(); return x.dataset.ndv === "any" && !/^(19|20)\d{2}$/.test(v) ? "" : v; };
    x.oninput = () => { const v = val(); Object.assign(camp(x, x.dataset.ndv), { v, on: !!v, tocat: true }); };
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
  $("#nv-aplica").onclick = aplicaNoves;
}
async function aplicaNoves() {
  const N = S.nov, decisions = [], descarts = [];
  for (const f of N.files) {
    const d = N.dec[f.path], x = { path: f.path };
    let dades = false;
    const passa = !faltaNova(f).length && d.mou, vull = (k) => k.on && k.v && (passa || k.tocat);    // de les que no passen, nomes el que has tocat
    if (vull(d.g)) x.genere = d.g.v;
    else if (d.g.tocat && !d.g.on && f.p_genere) descarts.push(f.p_genere.descart);    // l'has desmarcada: no te la torno a proposar
    for (const k in d.c) if (vull(d.c[k])) { x[k] = d.c[k].v; dades = true; }
    if (vull(d.e)) x.energia = d.e.v;
    else if (d.e.tocat && !d.e.on && f.p_energia) descarts.push(f.p_energia.descart);
    if (passa) { x.moure = true; if (d.igualment) x.igualment = true; }
    if (dades || x.genere || x.energia || x.moure) decisions.push(x);
  }
  if (!decisions.length) return toast("No hi ha res marcat.", "avis");
  deixaAnar(decisions.map((x) => x.path));
  const e = await feina("noves_aplica", { decisions, descarts, _titol: `Passant les noves a ${S.ini.noms.coleccio} (${decisions.length})` });
  if (!teResultat(e)) return;
  const r = e.resultat;
  S.moure = null; S.tauler = null; S.nov = null;
  toast(`Fet: ${r.dades ? `${r.dades} amb dades completades, ` : ""}${r.escrites} amb gènere o energia, ${r.moguts} a ${h(S.ini.noms.coleccio)}.${r.rekordbox ? " rekordbox.xml al dia." : ""}${r.llistes_dj ? ` ${r.llistes_dj} llistes DJ al dia.` : ""}${r.no_moguts.length ? ` ${r.no_moguts.length} no s'han mogut (els falta alguna cosa).` : ""}${r.errors.length ? ` ${r.errors.length} errors (mira Activitat).` : ""}`, r.errors.length || r.no_moguts.length ? "avis" : "ok");
  if (S.vista === "noves") VISTES.noves(); else actualitzaXips();
}
