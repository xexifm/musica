/* ------------------------------------------------------------------ REVISAR (regles 67, 68 i 69)
   Tot el que espera que decideixis, a la mateixa taula que Biblioteca (taula.js): primer les que
   tenen mes d'una versio per triar (s'obren a sota de la fila) i, despres, les de 1 Noves. A les cel.les ja hi ha
   posat el que et proposo: normal si n'estic segur, en taronja amb un tic si no, i en taronja i buit
   si falta. Si d'una canco s'ha de decidir alguna cosa mes (ja la tens, te poca qualitat), surt en una
   linia sota la seva fila. Les marcades passen a 2 Musica amb el que hi veus escrit (regla 4: res s'escriu de les
   que no passes, si no hi has tocat res). Les propostes es preparen en acabar cada baixada. */
S.nov = null;        // {files, dec, minim, buscant, ...}
S.novVeu = null;     // null = totes; {quin, paths} = nomes les llestes o les que els falta alguna cosa
S.novLim = 300;
S.novText = "";
S.novOrdre = null;
S.novTriar = [];     // les que esperen que en triis una versio
const DADES_NOV = ["titol", "artista", "any", "caratula"];
const faltaDada = (f, k) => (k === "any" ? !/^\d{4}/.test(f.any || "") : !f[k]);
const segurDup = (f) => (f.dup || []).some((d) => d.segur);
const minimNov = () => (S.nov && S.nov.minim != null ? S.nov.minim : (S.ini.config.classificacio || {}).minim ?? 7.5);

VISTES.noves = async () => {
  vista().innerHTML = `<div class="cap"><div><h1 id="nv-titol">Revisar</h1><p>El que surt en taronja és el que has de mirar.</p></div>
      <div class="accions"><button class="btn" id="nv-recarrega">${ico("refresca")}Tornar a llegir</button></div></div>
    <div id="nv-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les noves...</div></div>`;
  titolNoves();
  $("#nv-recarrega").onclick = () => { S.nov = null; VISTES.noves(); };
  if (S.nov && !S.nov.buscant) pintaNoves();
  else if (!S.nov) carregaNoves();
  pintaTriarNoves();
};
// les que esperen que en triis una: es tornen a llegir i son les primeres files de la taula
async function pintaTriarNoves() {
  const G = ((await api().per_triar()) || []).filter((g) => !S.tgFets.has(g.grup) && g.opcions && g.opcions.length);
  const abans = JSON.stringify(S.novTriar.map((g) => [g.grup, g.opcions.length]));
  S.novTriar = G; S.nTriar = G.length;
  titolNoves(); actualitzaXips();
  if (S.vista === "noves" && S.nov && (abans !== JSON.stringify(G.map((g) => [g.grup, g.opcions.length])) || !$("#tb-files"))) pintaNoves();
}
// n'has triat una (o cap): la seguent. La triada va a 1 Noves (una de "millor" substitueix la teva: no cal rellegir)
function triadaNova(g, cap) {
  const i = S.novTriar.findIndex((x) => g && x.grup === g.grup);
  S.novTriar = S.novTriar.filter((x) => !S.tgFets.has(x.grup)); S.nTriar = S.novTriar.length;
  const seg = S.novTriar[i] || S.novTriar[0];
  S.grupObert = seg ? clauGrup(seg) : null;
  actualitzaXips(); pintaNoves();
  if (!cap && g && g.tipus !== "millor" && S.nov) rellegeixNoves();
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
    for (const k in t.c) if (t.c[k].tocat) d.c[k] = t.c[k];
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
/* Cada cel.la: el que hi ha a l'etiqueta, o el que proposo o has escrit tu ({v, on, tocat}; on = s'escriura) */
const decNova = (p, k) => { const d = S.nov.dec[p] || { c: {} }; return k === "genere" ? d.g : k === "energia" ? d.e : d.c[k]; };
const propNova = (f, k) => (k === "genere" ? f.p_genere : k === "energia" ? f.p_energia : (f.p_dades || {})[k]);
function valNova(f, k) { const d = decNova(f.path, k); return d && d.v ? d.v : f[k]; }
function calNova(f, k) {
  if (k === "genere") return f.falta.includes("genere") || f.falta.includes("genere_llista") || !f.genere;
  return f.falta.includes(k) || (k === "any" ? faltaDada(f, k) : !f[k]);
}
function estNova(f, k) {
  const d = decNova(f.path, k);
  if (d && d.v) return !d.on ? "dubte" : d.tocat ? "canviat" : "prop";
  return calNova(f, k) ? "cal" : "";
}
function posaNova(p, k, v) {
  const f = S.nov.files.find((x) => x.path === p), d = S.nov.dec[p], igual = v === (f[k] || "");
  const x = { v: igual ? "" : v, on: !igual && !!v, tocat: true };
  if (k === "genere") d.g = x; else if (k === "energia") d.e = x;
  else if (x.on || d.c[k]) d.c[k] = x;
}
function titNova(f, k) {                 // en passar-hi el ratoli: d'on surt
  const p = propNova(f, k), est = estNova(f, k), ara = f[k] && est && est !== "cal" ? ` Ara hi ha: ${f[k]}.` : "";
  if (est === "canviat") return "L'has posat tu." + ara;
  if (est === "cal") return k === "genere" || k === "energia" ? "Falta: no tinc prou pistes per proposar-ne, tria'l tu." : "Falta: escriu-lo.";
  if (!p || !est) return "";
  if (k !== "genere" && k !== "energia") return `Proposat: ho he trobat a ${p.font}.${ara}`;
  return `Proposat, amb un ${p.punts} de 10 (${pistesNova(p, k)}).${est === "dubte" ? " No n'estic prou segur: escolta-la i digues-m'ho." : ""}${ara}`;
}
const pistesNova = (p, k) => (k === "genere" ? [p.de_model != null && `com sona ${p.de_model}`, p.de_internet != null && `internet ${p.de_internet}`, p.de_so != null && `les teves semblants ${p.de_so}`, p.de_artista != null && `altres seves ${p.de_artista}`].filter(Boolean).join(" · ") : "mirant les teves cançons que sonen semblant");
// marcada = passara (una a qui falta alguna cosa, nomes si la marques tu; en completar-la es marca sola)
function marcadaNova(f) { const d = S.nov.dec[f.path]; return d.mouTocat ? d.mou : d.mou && !faltaNova(f).length; }
function marcaNova(p, si) {
  const f = S.nov.files.find((x) => x.path === p), d = S.nov.dec[p];
  Object.assign(d, !si && faltaNova(f).length ? { mou: !segurDup(f), mouTocat: false } : { mou: si, mouTocat: true });
}
function estatNova(f) {
  const falta = faltaNova(f), d = S.nov.dec[f.path];
  const e = falta.length ? [etiquetaFalta(falta)] : [];
  if ((f.dup || []).length) e.unshift(`<span class="etiqueta avis" title="A sota tries amb quina et quedes">${segurDup(f) ? "ja la tens" : "potser ja la tens"}</span>`);
  else if (!falta.length) e.push(`<span class="etiqueta ok">llesta</span>`);
  if (d.igualment) e.push(`<span class="etiqueta" title="La passes encara que tingui poca qualitat">qualitat justa</span>`);
  if (f.lloc === "remixos") e.push(`<span class="etiqueta lila">remix</span>`);
  if (f.llarga) e.push(`<span class="etiqueta" title="Versió llarga, amb entrada i sortida per barrejar">extended</span>`);
  return e.join(" ");
}
/* Sota la fila, nomes si cal: el que has de decidir d'aquesta canco, cada cosa en una linia */
const detallNova = (f) => dupNova(f) + qualitatNova(f);
function qualitatNova(f) {
  if (!f.falta.includes("qualitat")) return "";
  return S.nov.dec[f.path].igualment ? `<div class="dl"><span class="dl-t">La passes encara que tingui poca qualitat.</span><button class="btn petit" data-nig="">Desfer-ho</button></div>`
    : `<div class="dl"><span class="dl-t"><b>Poca qualitat.</b> No arriba al que demanes (${String(S.nov.khz_minim).replace(".", ",")} kHz).</span><button class="btn petit" data-rebusca='${q(f.path)}'>${ico("refresca")}Buscar-ne una altra</button><button class="btn petit" data-nig="1">La vull igualment</button></div>`;
}
// "ja la tens": l'altra copia, amb les dues sortides
function dupNova(f) {
  return (f.dup || []).map((x, i) => {
    const b = (nova) => `<button class="btn petit ${x.segur && nova === x.nova_millor ? "prim" : ""}" data-ndup="${i}" data-nova="${nova ? 1 : ""}">${nova ? "Em quedo la nova" : x.a_coleccio ? "Em quedo la que tinc" : "Em quedo l'altra"}</button>`;
    const frase = x.segur ? `Ja la tens${x.nova_millor ? ", però la nova és millor" : ", igual o millor"}` : "Potser ja la tens";
    return `<div class="dl"><div class="dl-t"><b>${frase}:</b> ${h(x.nom)}<small>${[x.khz != null && khzNum(x.khz, S.nov.khz_minim) + " kHz", ...[x.br && x.br + " kbps", x.dur && mmss(x.dur), x.carpeta, !x.segur && x.motiu].filter(Boolean).map(h)].filter(Boolean).join(" · ")}</small></div>
      ${jugaBoto(x.path)}${x.nova_millor ? b(true) + b(false) : b(false) + b(true)}<button class="btn petit fantasma" data-ndno="${i}" title="Són dues cançons diferents: no m'ho tornis a dir">No és la mateixa</button></div>`;
  }).join("");
}
/* La caratula que li falta: la proposada, en petit davant del titol (en taronja si no n'estic segur) */
function caratulaNova(f) {
  const c = S.nov.dec[f.path].c.caratula, p = (f.p_dades || {}).caratula;
  if (!c || !p || !(p.proposat || {}).src) return "";
  return `<button class="cov-n ${c.on ? "on" : c.tocat ? "no" : "dubte"}" data-ncov='${q(f.path)}' style="background-image:url(&quot;${h(p.proposat.src)}&quot;)" title="${c.on ? "No en té: hi posaré aquesta caràtula" : c.tocat ? "No hi posaré caràtula" : "No té caràtula. És aquesta?"} (clica per veure-la)"></button>`;
}
function triaCaratula(f) {
  const c = decNova(f.path, "caratula"), p = f.p_dades.caratula, T = S.taula;
  const m = modal(`<h2>La caràtula</h2><p class="suau">«${h(valNova(f, "titol") || f.nom)}» no en té. He trobat aquesta a ${h(p.font)}:</p><img src="${h(p.proposat.src)}" alt="Caràtula proposada" class="cov-gran">
    <div class="fila dreta mt2"><button class="btn" id="cv-no">No la posis</button><button class="btn prim" id="cv-si">${ico("check")}Posar-la</button></div>`, { tanca: true });
  const posa = (on) => { Object.assign(c, { on, tocat: true }); tancaModal(); if (S.taula === T) refrescaFila(T, f.path); };
  $("#cv-si", m).onclick = () => posa(true);
  $("#cv-no", m).onclick = () => posa(false);
}
function lligaDetallNova(el, f) {
  const N = S.nov, d = N.dec[f.path], T = S.taula;
  $$("[data-nig]", el).forEach((x) => (x.onclick = () => { d.igualment = !!x.dataset.nig; refrescaFila(T, f.path); }));
  $$("[data-ndup]", el).forEach((x) => (x.onclick = () => { $$("[data-ndup]", el).forEach((y) => (y.disabled = true)); quedaNova(f, f.dup[+x.dataset.ndup], !!x.dataset.nova).finally(() => S.vista === "noves" && pintaNoves()); }));
  $$("[data-ndno]", el).forEach((x) => (x.onclick = async () => {
    const o = f.dup[+x.dataset.ndno];
    await api().duplicats_descarta([f.path, o.path]);
    for (const [y, altre] of [[f, o.path], [N.files.find((z) => z.path === o.path), f.path]]) if (y && y.dup) { y.dup = y.dup.filter((z) => z.path !== altre); alliberaNova(y); }
    pintaNoves();
  }));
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
const passaNova = (f) => !faltaNova(f).length && marcadaNova(f);
function pintaNoves() {
  const c = $("#nv-cont"), N = S.nov;
  if (!c || !N || escrivint(pintaNoves)) return;
  if (!N.dec) N.dec = {};
  marcaNoves();
  titolNoves();
  const m = minimNov(), G = S.novTriar.filter((g) => !S.tgFets.has(g.grup));
  if (!N.files.length && !G.length) {
    c.innerHTML = N.buscant ? `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les noves...</div>`
      : `<div class="targeta buit-gran">${ico("check")}<div><b>Tot revisat.</b><br>Quan baixis cançons noves, les trobaràs aquí.</div></div>`;
    return;
  }
  const llesta = (f) => !faltaNova(f).length, nLl = N.files.filter(llesta).length, nFa = N.files.length - nLl;
  if (S.novVeu && S.novVeu.quin === "triar" && !G.length) S.novVeu = null;
  const V = S.novVeu, txt = pla(S.novText), quin = V ? V.quin : "", cont = (...x) => !txt || pla(x.join(" ")).includes(txt);
  const T = {
    clau: "noves", cont: "#nv-cont", ordre: "novOrdre", minim: N.khz_minim, generes: N.generes,
    val: valNova, est: estNova, tit: titNova, marcada: marcadaNova, marca: marcaNova, posa: posaNova,
    accepta: (p, k) => Object.assign(decNova(p, k), { on: true, tocat: true }),
    estat: estatNova, pes: (f) => faltaNova(f).length + ((f.dup || []).length ? 0.5 : 0),
    davant: caratulaNova, detall: detallNova, lligaDetall: lligaDetallNova, triat: triadaNova, pinta: pintaNoves, canvi: peuNoves, mes: () => { S.novLim += 500; pintaNoves(); },
    avisPosat: "S'escriurà en passar-les.",
    grups: quin && quin !== "triar" ? [] : G.filter((g) => cont(...nomGrup(g))),
  };
  T.totes = ordenaFiles(T, quin === "triar" ? [] : (V ? N.files.filter((f) => V.paths.has(f.path)) : N.files).filter((f) => cont(valNova(f, "artista"), valNova(f, "titol"), f.nom, valNova(f, "genere"), f.llarga ? "extended" : "")));
  T.files = T.totes.slice(0, S.novLim);
  const veu = (v, text) => `<button class="${quin === v ? "on" : ""}" data-nveu="${v}">${text}</button>`;
  const clares = G.filter((g) => g.tipus === "baixar" && g.opcions[0].semblanca === "alta" && !g.opcions[0].fluixa);
  pintaTaula(T, `${(N.avisos || []).map((a) => `<p class="avis-caixa petit">${h(a)}</p>`).join("")}
    ${!N.te_llista && !N.buscant ? `<p class="avis-caixa petit">Encara no tens la llista de gèneres: només et proposo l'energia. <button class="btn petit" data-v-anar="dj">Fer la llista</button></p>` : ""}
    <div class="fila mb"><div class="segment">${veu("", `Totes (${num(N.files.length + G.length)})`)}${G.length ? veu("triar", `Per triar (${num(G.length)})`) : ""}${veu("falta", `Per completar (${num(nFa)})`)}${veu("llestes", `Llestes (${num(nLl)})`)}</div>
      <input type="text" id="nv-text" placeholder="Busca per artista, títol o gènere" value="${h(S.novText)}" style="flex:1;min-width:130px">
      ${clares.length > 1 ? `<button class="btn" id="nv-clares" title="De les cançons on la primera opció sembla la mateixa, tria aquesta">${ico("check")}Triar les ${num(clares.length)} clares</button>` : ""}</div>
    ${htmlMarcades()}${htmlTaula(T)}
    <details class="desplegable mt petit" id="nv-segur" ${S.novSegur ? "open" : ""}><summary>Com decideixo el gènere i l'energia</summary><div class="mt">${filtrePunts("nov", m, null, EXPLICA_GEN)}<p class="suau">El que té menys puntuació surt en taronja, amb un ✓ per acceptar-ho.</p></div></details>
    <div class="barra-accio"><span class="suau" id="nv-peu"></span><span class="espai"></span><button class="btn prim gran" id="nv-aplica"></button></div>`);
  lligaFiltrePunts("nov", {
    desa: async (v) => { await api().desa_config({ classificacio: { minim: v } }); S.ini.config.classificacio = { ...(S.ini.config.classificacio || {}), minim: v }; N.minim = v; const vell = N.dec; N.dec = {}; marcaNoves(); conservaTocat(vell); },
    repinta: pintaNoves });
  $("#nv-segur").ontoggle = (ev) => { S.novSegur = ev.target.open; };
  $$("[data-v-anar]", c).forEach((a) => (a.onclick = () => mostra("llistes", a.dataset.vAnar)));
  $("#nv-text").oninput = (ev) => { S.novText = ev.target.value; clearTimeout(S._nt); S._nt = setTimeout(pintaNoves, 250); };
  if ($("#nv-clares")) $("#nv-clares").onclick = () => triaLesClares(G, (g) => triadaNova(g));
  // (les que es veuen no canvien mentre hi treballes: una que completes no desapareix de sota el ratoli)
  $$("[data-nveu]", c).forEach((x) => (x.onclick = () => { const v = x.dataset.nveu; S.novVeu = v ? { quin: v, paths: new Set(N.files.filter((f) => llesta(f) === (v === "llestes")).map((f) => f.path)) } : null; pintaNoves(); }));
  $("#tb-files").addEventListener("click", (ev) => { const b = ev.target.closest("[data-ncov]"); if (b) triaCaratula(N.files.find((f) => f.path === JSON.parse(b.dataset.ncov))); });
  $("#nv-aplica").onclick = aplicaNoves;
}
function peuNoves() {
  const N = S.nov, passen = N.files.filter(passaNova).length, nFa = N.files.filter((f) => faltaNova(f).length).length;
  const nDesa = N.files.filter((f) => !passaNova(f) && canvisNova(f)).length, b = $("#nv-aplica");
  $("#nv-peu").textContent = N.buscant ? "Mirant si ja en tens alguna i preparant les propostes..." : (nFa ? `A ${num(nFa)} ${nFa === 1 ? "li" : "els"} falta alguna cosa` : "") + (nDesa && passen ? `${nFa ? " · t" : "T"}ambé desaré els canvis que has fet a ${num(nDesa)} més` : "");
  b.disabled = !(nDesa || passen) || !!N.buscant;
  b.innerHTML = ico("check") + (passen || !nDesa ? `Passar ${passen ? num(passen) + " " : ""}a la col·lecció` : `Desar els canvis (${num(nDesa)})`);
}
async function aplicaNoves() {
  const N = S.nov, decisions = [], descarts = [];
  for (const f of N.files) {
    const d = N.dec[f.path], x = { path: f.path };
    let dades = false;
    const passa = passaNova(f), vull = (k) => k.on && k.v && (passa || k.tocat);    // de les que no passen, nomes el que has tocat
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
