/* Musica - punxar_sets.js
   Punxar > Sets: fer un set amb la teva musica, retocar-lo i portar-lo al rekordbox (regla 75).
   Qui tria es PxTria (punxar_tria.js); les cancons i els sets desats venen de nucli/sets.py. */
"use strict";

/* ================================================================== SETS */
const PxS = {
  dades: null,            // {pistes, generes, bpm, tinc}
  per: new Map(),         // fitxer -> canço
  sets: [],               // els desats
  st: null,               // el que hi ha a la pantalla
  passat: [], obert: -1,  // per desfer / quin lloc es canvia (llista.length = afegir-ne un)
  desat: "", ver: 0, error: null,
};
const pxForma = (id) => PxDades.FORMES.find((f) => f.id === id) || PxDades.FORMES[0];
const pxTecnica = (id) => PxDades.TECNIQUES.find((t) => t.id === id);
const pxNum = (x, d = 1) => (+x).toLocaleString("ca-ES", { maximumFractionDigits: d });
const pxNou = () => ({ id: "", nom: "", forma: "onades", dur: 60, min: 3, gens: [], tanca: true, auto: false, fixes: [], llista: [] });
const pxViu = (x) => PxS.per.get(x.p) || { t: x.p.split(/[\\/]/).pop(), a: "", g: "", s: "", f: "", e: 0, b: 0, k: "", y: 0, d: 0, x: 0, r: 0, ...x };
const pxFirma = (s) => JSON.stringify([s.nom, s.forma, s.dur, s.min, s.gens, s.tanca, s.fixes, s.llista.map((x) => x.p)]);
const pxDia = (s) => new Date(s * 1000).toLocaleDateString("ca-ES", { day: "numeric", month: "short" });

VISTES.sets = () => {
  vista().innerHTML = capEina("Sets", "Tria una forma i quanta estona has de punxar. Et proposo un set amb la música de " + h(S.ini.noms.coleccio) + " i tu hi canvies el que vulguis.") + `<div class="px" id="ps"></div>`;
  if (PxS.dades) pintaSets(); else $("#ps").innerHTML = `<div class="targeta suau fila"><div class="vinil petit gira"><span></span></div>Llegint la teva música...</div>`;
  carregaSets();
};
VISTES.punxar = VISTES.sets;           // «Punxar», al menú, obre la primera (obrePantalla)

async function carregaSets() {
  const ver = PxS.ver, e = await feina("sets_pistes", { tinc: PxS.dades ? PxS.dades.tinc : "" }, { silenci: true });
  if (!teResultat(e)) { PxS.error = e; if (S.vista === "sets" && !PxS.dades) $("#ps").innerHTML = noLlegida(e) || `<div class="targeta suau">No he pogut llegir la teva música.</div>`; return; }
  if (!e.resultat.igual) { PxS.dades = e.resultat; PxS.per = new Map(e.resultat.pistes.map((p) => [p.p, p])); }
  const d = await api().sets();        // despres de llegir la musica: els fitxers que has mogut ja se segueixen
  posaSets(d.sets);
  if (ver === PxS.ver) {               // (si mentrestant hi has canviat res, mana el que hi ha a la pantalla)
    const b = d.esborrany;
    PxS.st = b ? { ...pxNou(), ...b, llista: b.llista.map(pxViu) } : PxS.st || pxNou();
    PxS.passat = PxS.passat.map((s) => ({ ...s, llista: s.llista.map(pxViu) }));
    const o = PxS.sets.find((s) => s.id === PxS.st.id);
    PxS.desat = o ? pxFirma(o) : "";
  } else PxS.st.llista = PxS.st.llista.map(pxViu);
  if (S.vista === "sets" && PxS.obert < 0 && !$("#ps :focus")) pintaSets();
  if (S.pxForma) { const f = S.pxForma; S.pxForma = null; if (PxS.dades.pistes.length) fesElSet(true, { forma: f, gens: [], auto: false }); }      // ve de Triar cançons
}
const posaSets = (l) => (PxS.sets = l.map((s) => ({ ...pxNou(), ...s, llista: s.llista.map(pxViu) })));

/* Tot canvi passa per aquí: es pot desfer i queda desat encara que tanquis el programa */
function canviaSet(canvi, desfer = false) {
  if (desfer) { PxS.passat.push({ ...PxS.st }); PxS.passat = PxS.passat.slice(-40); }
  PxS.st = { ...PxS.st, ...canvi }; PxS.ver++;
  clearTimeout(PxS.tDesa);
  PxS.tDesa = setTimeout(() => api().set_esborrany(PxS.st), 250);
}
function fesElSet(nou = false, canvi = {}) {
  const st = { ...PxS.st, ...canvi }, D = PxS.dades, F = pxForma(st.forma), n = Math.max(4, Math.round(st.dur / st.min)), fixes = {};
  let { gens, auto } = st;
  if (auto) { gens = []; auto = false; }
  if (F.gen === 1 && !gens.length) { gens = PxTria.unGenere(D.pistes, D.generes, n); auto = true; }
  if (!nou) st.llista.forEach((p, i) => { if (st.fixes.includes(p.p) && !p.falta) fixes[i] = p; });
  const llista = PxTria.fesSet(D.pistes, F, n, { gens, fixes, llavor: Date.now() % 1e9, tanca: st.tanca });
  PxS.obert = -1;
  canviaSet({ ...canvi, gens, auto, llista, fixes: Object.values(fixes).map((p) => p.p), ...(nou ? { id: "", nom: "" } : {}) }, true);
  if (nou) PxS.desat = "";
  if (S.vista === "sets") pintaSets();
  if (llista.length < n) toast(llista.length ? `Amb aquests gèneres només hi ha ${num(llista.length)} temes per posar-hi.` : "Amb aquests gèneres no hi ha cap tema.", "avis");
}

/* ------------------------------------------------------------------ la pantalla */
function pintaSets() {
  const st = PxS.st, D = PxS.dades, l = st.llista, F = pxForma(st.forma);
  if (!D.pistes.length) { $("#ps").innerHTML = `<div class="targeta suau">Encara no hi ha cap cançó a ${h(S.ini.noms.coleccio)}. Quan n'hi hagi, aquí en podràs fer sets.</div>`; return; }
  const marcats = new Set(st.gens), tots = !st.gens.length;
  const gen = (g) => {
    const claus = g.subs.map((s) => g.nom + "/" + s.nom), on = claus.filter((c) => marcats.has(c)).length;
    return `<span class="px-gen"><button class="pastilla ${on ? "on" : ""}" data-gen="${h(g.nom)}">${h(g.nom)} <small>${num(g.n)}</small></button>${on && g.subs.length > 1 ? g.subs.map((s, i) =>
      `<button class="pastilla px-sub ${marcats.has(claus[i]) ? "on" : ""}" data-sub="${h(claus[i])}">${h(s.nom)} <small>${num(s.n)}</small></button>`).join("") : ""}</span>`;
  };
  const opc = (v, vals) => vals.map(([x, t]) => `<option value="${x}" ${x === v ? "selected" : ""}>${t}</option>`).join("");
  $("#ps").innerHTML = `
    <div class="fila mb px-desats">${PxS.sets.length ? `<span class="suau">Sets desats:</span>` : ""}${PxS.sets.map((s) => `<button class="pastilla ${s.id === st.id ? "on" : ""}" data-obre="${h(s.id)}" title="${h(pxForma(s.forma).nom)}, ${pxDia(s.quan)}">${h(s.nom)} <small>${num(s.llista.length)}</small></button>`).join("")}
      ${st.id || l.length ? `<button class="btn petit" id="ps-nou">Començar-ne un de nou</button>` : ""}</div>
    <div class="targeta">
      <div class="px-opc">
        <label class="camp"><span>Forma</span><select id="ps-forma">${opc(st.forma, PxDades.FORMES.map((f) => [f.id, `${f.nom}: ${f.sub.toLowerCase()}`]))}</select></label>
        <label class="camp"><span>Durada</span><select id="ps-dur">${opc(st.dur, [[30, "30 min"], [45, "45 min"], [60, "1 hora"], [90, "1 h 30"], [120, "2 hores"], [180, "3 hores"], [240, "4 hores"]])}</select></label>
        <label class="camp"><span>Cada tema sona</span><select id="ps-min">${opc(st.min, [2, 3, 4, 5].map((n) => [n, `${n} min`]))}</select></label>
        <label class="fila px-tanca"><input type="checkbox" id="ps-tanca" ${st.tanca ? "checked" : ""}>Acabar amb una de +1</label>
      </div>
      <div class="px-gens" role="group" aria-label="Gèneres"><button class="pastilla ${tots ? "on" : ""}" data-gen="">Tots els gèneres</button>${D.generes.map(gen).join("")}</div>
      <div class="fila mt"><div class="px-bpm" id="ps-bpm">${pxBpmText()}</div><span class="espai"></span>
        <div class="fila"><button class="btn" id="ps-desfer" ${PxS.passat.length ? "" : "disabled"}>Desfer</button>
        <button class="btn ${l.length ? "" : "prim gran"}" id="ps-fes">${l.length ? "Fer-ne un altre" : "Fer el set"}</button></div></div>
    </div>
    ${pxAvisos(F).map((t) => `<p class="px-avis">${t}</p>`).join("")}
    ${l.length ? `<div class="targeta"><div class="px-graf" id="ps-graf"></div>
      <table class="taula px-set"><colgroup><col style="width:44px"><col><col style="width:112px"><col style="width:84px"><col style="width:58px"><col style="width:200px"></colgroup>
      <thead><tr><th></th><th>Tema</th><th>Energia</th><th>BPM</th><th>To</th><th></th></tr></thead><tbody>${l.map(pxFila).join("")}</tbody></table>
      ${PxS.obert === l.length ? pxCanvia() : `<button class="btn mt" id="ps-afegeix">Afegir un tema</button>`}</div>
      <div class="info-caixa mt px-rb"><b>Per tenir-lo al rekordbox:</b> desa'l aquí i, al rekordbox, obre «rekordbox xml» (columna de l'esquerra), clica la fletxa rodona per refrescar-lo i ves a Musica › Sets. Clic dret a la llista i «Importar lista de reproducción». <b>Si després canvies el set, torna-la a importar</b>: el rekordbox no ho fa sol.</div>
      <div class="barra-accio"><label class="px-nom"><input type="text" id="ps-nom" maxlength="80" value="${h(st.nom)}" placeholder="Nom del set (p. ex. Sopar de dissabte)" aria-label="Nom del set"></label>
        <span class="suau petit" id="ps-estat"></span><span class="espai"></span>
        ${st.id ? `<button class="btn fantasma" id="ps-esborra">${ico("paperera")}Esborrar</button>` : ""}
        <button class="btn" id="ps-copia">Copiar el text</button>
        <button class="btn" id="ps-m3u">Desar com a .m3u8</button>
        <button class="btn prim gran" id="ps-desa">Desar el set</button></div>`
    : `<div class="targeta suau">Clica «Fer el set» i aquí sortiran els temes, amb la mescla que toca entre l'un i l'altre.</div>`}`;
  lligaSets();
  pxEstat();
  if (l.length) pxGrafic($("#ps-graf"), F, l);
  if (PxS.obert >= 0) pintaAlternatives("");
  marcaSonant();
}
function pxBpmText() {
  const b = PxS.dades.bpm, n = PxS.dades.pistes.length;
  return (b.n ? `<span class="suau">BPM de ${num(b.n)} de les ${num(n)} cançons (llegits el ${pxDia(b.quan)})</span>` : `<span class="suau">Encara no sé els BPM: només els té el rekordbox.</span>`) + `<button class="btn petit" id="ps-xml">${b.n ? "Tornar-los a llegir" : "Llegir els BPM del rekordbox"}</button>`;
}
/* El que li falta a aquesta forma per sortir bé */
function pxAvisos(F) {
  const D = PxS.dades, n = D.pistes.length, amb = (k) => D.pistes.filter((p) => p[k]).length, out = [];
  if ((F.bpm || F.to) && D.bpm.n < n * .5) out.push(`«${h(F.nom)}» es basa en ${F.to ? "la tonalitat" : "els BPM"}. ${D.bpm.n ? `Només ho sé de ${num(D.bpm.n)} cançons` : "Encara no ho sé de cap cançó"}: de moment m'he de guiar per l'energia i el gènere.`);
  if (F.ganxo && !amb("r")) out.push("Per saber quines són les conegudes, posa 4 o 5 estrelles al rekordbox a les que sap tothom i torna a llegir els BPM (les estrelles venen al mateix fitxer).");
  if (amb("e") < n * .5) out.push(`${num(n - amb("e"))} cançons no tenen energia. <button class="btn petit" data-ves="generes">Posar gènere i energia</button>`);
  return out;
}
const pxEnergia = (e) => (e === 1 ? `<span class="px-en"><b>+1</b><small>tancar</small></span>` : `<span class="px-en" title="Energia">${[2, 3, 4, 5].map((n) => `<i class="${n <= e ? "p" : ""}" style="height:${(n - 1) * 25}%"></i>`).join("")}<b>${e ? "+" + e : "?"}</b></span>`);
function pxFila(x, i, l) {
  const st = PxS.st, F = pxForma(st.forma), seg = l[i + 1], m = seg && !x.falta && !seg.falta && PxTria.enllac(x, seg), fixa = st.fixes.includes(x.p), ob = PxTria.objectiu(F, i, l.length), c = PxTria.camelot(x.k);
  const boto = (que, icona, t, extra = "") => `<button class="ico ${extra}" data-px="${que}" title="${t}" aria-label="${t}: ${h(x.t)}">${ico(icona)}</button>`;
  const mou = (d) => (d < 0 ? i > 0 && x.e !== 1 : seg && seg.e !== 1);            // la +1 no es mou del final
  const buit = `<button class="ico" disabled></button>`;
  return `<tr data-i="${i}" class="amb-det ${x.falta ? "px-falta" : ""}"><td class="px-n">${i + 1}</td>
    <td><div class="px-t"><b>${h(x.t)}</b><small>${h(x.a)}${ob.paper ? ` · ${ob.paper}` : ""}${x.e === 1 && seg ? ` · <span class="px-mal">+1: hauria d'anar al final</span>` : ""}</small></div></td>
    <td>${pxEnergia(x.e)}</td><td class="px-num">${x.b ? pxNum(x.b) : "–"}</td><td class="px-num" title="${h(x.k)}">${h(c || x.k || "–")}</td>
    <td class="acc"><span class="bots">${x.falta ? buit : `<button class="ico" title="Escoltar" data-play='${q(x.p)}'>${ico("play")}</button>`}${boto("canvia", "canvia", "Canviar-la per una altra", PxS.obert === i ? "on" : "")}${x.falta ? buit : boto("fixa", "fixa", fixa ? "Deixar-la anar" : "Fixar-la: es queda aquí encara que facis un altre set", fixa ? "on" : "")}${mou(-1) ? boto("puja", "amunt", "Moure-la amunt") : buit}${mou(1) ? boto("baixa", "avall", "Moure-la avall") : buit}${boto("treu", "x", "Treure-la del set")}</span></td></tr>
    <tr class="det"><td></td><td colspan="5">${x.falta ? `<div class="dl"><span class="dl-t">Aquest fitxer ja no hi és: l'has eliminat o és en una altra carpeta.</span><button class="btn petit" data-px="canvia">Triar-ne una altra</button><button class="btn petit" data-px="treu">Treure-la</button></div>` : ""}
      ${PxS.obert === i ? pxCanvia() : ""}${m ? `<div class="px-pas">${pxMescla(m.id)}<span>${m.txt ? h(m.txt) + ". " : ""}${h(m.per)}.</span></div>` : ""}</td></tr>`;
}
const pxMescla = (id) => `<button data-mescla="${id}" title="Veure com es fa">${h(pxTecnica(id).nom)}</button>`;
const pxCanvia = () => `<div class="px-alt"><input type="search" id="ps-q" placeholder="Busca a la teva música" aria-label="Busca a la teva música"><div id="ps-alt"></div></div>`;
function pintaAlternatives(text) {
  const st = PxS.st, l = st.llista, D = PxS.dades, F = pxForma(st.forma), i = PxS.obert, nou = i === l.length, ultim = l[l.length - 1], tanca = ultim && ultim.e === 1;
  const w = PxTria.sansAcc(text).split(/\s+/).filter(Boolean), al_final = nou ? !tanca : i === l.length - 1;
  let r, peu = "";
  if (w.length) {
    const son = new Set(l.map((x) => x.p)), t = D.pistes.filter((x) => !son.has(x.p) && w.every((k) => PxTria.sansAcc(x.t + " " + x.a).includes(k)));
    r = t.filter((x) => x.e !== 1 || al_final).slice(0, 10);
    const una = t.length - t.filter((x) => x.e !== 1 || al_final).length;
    if (una) peu = `${una === 1 ? "Una és" : `${num(una)} són`} de +1 (per tancar el set): només ${una === 1 ? "pot" : "poden"} anar a l'últim lloc.`;
  } else r = nou ? PxTria.alternatives(D.pistes, F, tanca ? l.slice(0, -1) : l, tanca ? i - 1 : i, st.gens, { tanca: false }) : PxTria.alternatives(D.pistes, F, l, i, st.gens, { tanca: st.tanca || (l[i] && l[i].e === 1) });
  PxS.alt = r;
  $("#ps-alt").innerHTML = `${w.length ? "" : `<p class="suau petit">Les que hi queden millor:</p>`}${r.map((x, j) => `<div class="px-af"><button class="ico" title="Escoltar" data-play='${q(x.p)}'>${ico("play")}</button><div class="px-t"><b>${h(x.t)}</b><small>${h(x.a)}${x.s ? " · " + h(x.s) : ""}</small></div>${pxEnergia(x.e)}<span class="px-num">${x.b ? pxNum(x.b) + " BPM" : ""}</span><span class="px-num">${h(PxTria.camelot(x.k))}</span><button class="btn petit" data-alt="${j}">Posar-la</button></div>`).join("") || `<p class="suau">Cap cançó.</p>`}${peu ? `<p class="suau petit">${peu}</p>` : ""}`;
  $$("[data-alt]", $("#ps-alt")).forEach((b) => (b.onclick = () => posaAlSet(PxS.alt[+b.dataset.alt])));
  marcaSonant();
}
function posaAlSet(x) {
  const l = PxS.st.llista.slice(), i = PxS.obert;
  if (i === l.length) l.splice(l.length && l[l.length - 1].e === 1 && x.e !== 1 ? l.length - 1 : l.length, 0, x);
  else l[i] = x;
  PxS.obert = -1;
  canviaSet({ llista: l, fixes: PxS.st.fixes.filter((p) => l.some((y) => y.p === p)) }, true);
  pintaSets();
}
function pxEstat() {
  const e = $("#ps-estat");
  if (e) e.textContent = PxS.st.id && PxS.desat === pxFirma(PxS.st) ? "Desat" : PxS.st.id ? "Hi ha canvis sense desar" : "";
}
function lligaSets() {
  const st = PxS.st, D = PxS.dades, on = (id, fn) => { const x = $("#" + id); if (x) x.onclick = fn; };
  const opcio = (canvi) => { canviaSet(canvi); pintaSets(); };
  $("#ps-forma").onchange = (e) => opcio({ forma: e.target.value, ...(st.auto ? { gens: [], auto: false } : {}) });
  $("#ps-dur").onchange = (e) => opcio({ dur: +e.target.value });
  $("#ps-min").onchange = (e) => opcio({ min: +e.target.value });
  $("#ps-tanca").onchange = (e) => opcio({ tanca: e.target.checked });
  $$("[data-gen]").forEach((b) => (b.onclick = () => {
    const g = D.generes.find((x) => x.nom === b.dataset.gen), claus = g ? g.subs.map((s) => g.nom + "/" + s.nom) : [], hi = claus.some((c) => st.gens.includes(c));
    opcio({ auto: false, gens: !g ? [] : hi ? st.gens.filter((c) => !claus.includes(c)) : [...st.gens, ...claus] });
  }));
  $$("[data-sub]").forEach((b) => (b.onclick = () => { const c = b.dataset.sub; opcio({ auto: false, gens: st.gens.includes(c) ? st.gens.filter((x) => x !== c) : [...st.gens, c] }); }));
  $$("[data-ves]", $("#ps")).forEach((b) => (b.onclick = () => mostra(b.dataset.ves)));
  on("ps-xml", llegeixBpm);
  on("ps-fes", () => fesElSet());
  on("ps-desfer", () => { const s = PxS.passat.pop(); if (!s) return; PxS.obert = -1; canviaSet(s); const o = PxS.sets.find((x) => x.id === s.id); PxS.desat = o ? pxFirma(o) : ""; pintaSets(); });
  on("ps-nou", () => { PxS.obert = -1; canviaSet({ id: "", nom: "", llista: [], fixes: [] }, true); PxS.desat = ""; pintaSets(); vista().scrollTop = 0; });
  $$("[data-obre]").forEach((b) => (b.onclick = () => obreSet(b.dataset.obre)));
  on("ps-afegeix", () => { PxS.obert = st.llista.length; pintaSets(); $("#ps-q").focus({ preventScroll: true }); $("#ps-q").scrollIntoView({ block: "center" }); });
  if ($("#ps-q")) $("#ps-q").oninput = (e) => pintaAlternatives(e.target.value);
  $$("[data-px]", $("#ps")).forEach((b) => (b.onclick = () => accioSet(b.dataset.px, +(b.closest("tr[data-i]") || b.closest("tr").previousElementSibling).dataset.i)));
  if (!st.llista.length) return;
  $("#ps-nom").oninput = (e) => { canviaSet({ nom: e.target.value }); pxEstat(); };
  on("ps-desa", desaSet);
  on("ps-esborra", esborraSet);
  on("ps-copia", async () => { await navigator.clipboard.writeText(pxText(PxS.st)); toast("Llista copiada.", "ok"); });
  on("ps-m3u", async () => {
    const s = PxS.st, r = await api().set_m3u8(s.nom || pxNomDefecte(), s.llista);
    if (r && r.error) toast(h(r.error), "err");
    else if (r) toast(`Desada amb ${num(r.n)} temes${r.falten ? ` (${num(r.falten)} ja no hi són)` : ""}. Al rekordbox: File › Import › Import Playlist.`, "ok");
  });
}
function accioSet(que, i) {
  const l = PxS.st.llista.slice(), x = l[i];
  let { fixes } = PxS.st;
  if (que === "canvia") {
    PxS.obert = PxS.obert === i ? -1 : i; pintaSets();
    if (PxS.obert >= 0) $("#ps-q").focus({ preventScroll: true });
    return;
  }
  PxS.obert = -1;
  if (que === "fixa") fixes = fixes.includes(x.p) ? fixes.filter((p) => p !== x.p) : [...fixes, x.p];
  if (que === "treu") { l.splice(i, 1); fixes = fixes.filter((p) => p !== x.p); }
  if (que === "puja" || que === "baixa") { const j = i + (que === "puja" ? -1 : 1); [l[i], l[j]] = [l[j], l[i]]; }
  canviaSet({ llista: l, fixes }, true);
  pintaSets();
}
function obreSet(id) {
  const s = PxS.sets.find((x) => x.id === id);
  if (!s) return;
  PxS.obert = -1;
  canviaSet({ ...s, auto: false, llista: s.llista.map(pxViu) }, PxS.st.llista.length > 0);
  PxS.desat = pxFirma(PxS.st);
  pintaSets();
  const falten = s.llista.filter((x) => x.falta).length;
  if (falten) toast(`${falten === 1 ? "Un tema d'aquest set ja no hi és" : `${num(falten)} temes d'aquest set ja no hi són`}: en vermell a la llista.`, "avis");
}
const pxNomDefecte = () => `${pxForma(PxS.st.forma).nom} ${new Date().toLocaleDateString("ca-ES", { day: "numeric", month: "short" })}`;
function pxText(s) {
  return s.llista.map((x, i) => { const seg = s.llista[i + 1]; return `${i + 1}. ${x.a} - ${x.t}${x.b ? `  ${Math.round(x.b)} BPM` : ""}${PxTria.camelot(x.k) ? `  ${PxTria.camelot(x.k)}` : ""}${seg ? `\n    > ${pxTecnica(PxTria.enllac(x, seg).id).nom}` : ""}`; }).join("\n");
}
async function desaSet() {
  const s = await api().set_desa({ ...PxS.st, nom: PxS.st.nom.trim() || pxNomDefecte() });
  canviaSet({ id: s.id, nom: s.nom });
  posaSets((await api().sets()).sets);
  PxS.desat = pxFirma(PxS.st);
  if (S.vista === "sets") pintaSets();
  toast(`<b>${h(s.nom)}</b> desat.`, "ok");
  setsAlRekordbox();
}
async function setsAlRekordbox() {
  if (S.ini.config.rekordbox.activa === false) return;
  const e = await feina("rekordbox", {}, { silenci: true });
  if (e && e.estat === "error") toast("El set és desat, però no he pogut escriure el rekordbox.xml: " + h(e.error || ""), "err");
}
async function esborraSet() {
  const s = PxS.sets.find((x) => x.id === PxS.st.id);
  if (!s) return;
  await api().set_esborra(s.id);
  posaSets((await api().sets()).sets);
  canviaSet({ id: "" }); PxS.desat = "";
  pintaSets();
  toast(`Set esborrat. Els temes encara són a la pantalla: si te'n penedeixes, torna'l a desar.`, "ok");
  setsAlRekordbox();
}

/* ------------------------------------------------------------------ els BPM del rekordbox */
function llegeixBpm() {
  const m = modal(`<h2>Llegir els BPM del rekordbox</h2>
    <p class="suau">Els BPM i la tonalitat només els sap el rekordbox. Els llegeixo d'un fitxer que fa ell i me'ls guardo a part: a les teves cançons no hi escric res.</p>
    <ol class="px-ol"><li>Al rekordbox, a dalt a l'esquerra: <b>File</b> (Archivo) › <b>Export Collection in xml format</b> (exportar la col·lecció en xml).</li>
    <li>Desa'l amb el nom <b>bpm.xml</b>. No el posis a sobre de «rekordbox.xml»: aquell l'escriu aquest programa i no porta els BPM.</li>
    <li>Tria'l aquí.</li></ol>
    <p class="suau petit">Quan tinguis música nova analitzada al rekordbox, torna-ho a fer.</p>
    <div class="fila dreta mt2"><button class="btn fantasma" id="bp-no">Cancel·lar</button><button class="btn prim" id="bp-si">Triar el fitxer</button></div>`);
  $("#bp-no", m).onclick = tancaModal;
  $("#bp-si", m).onclick = async () => {
    const fitxer = await api().tria_fitxer(PxS.dades.bpm.fitxer || "", "Fitxer del rekordbox (*.xml)");
    if (!fitxer) return;
    m.innerHTML = `<div class="fila"><div class="vinil petit gira"><span></span></div>Llegint els BPM...</div>`;
    const e = await feina("bpm_rekordbox", { fitxer }, { silenci: true });
    if (!teResultat(e) || e.estat !== "fet") { tancaModal(); return toast(h((e && e.error) || "No s'ha pogut llegir."), "err"); }
    const r = e.resultat;
    modal(`<h2>${r.trobades ? "BPM llegits" : "No n'he trobat cap"}</h2>
      <p>De les ${num(r.total)} cançons de ${h(S.ini.noms.coleccio)}, ara sé els BPM de <b>${num(r.trobades)}</b>. ${r.sense ? `En falten <b>${num(r.sense)}</b>.` : "Hi són totes."}</p>
      ${r.sense ? `<p class="suau">${r.trobades ? "Són cançons que encara no has importat o analitzat al rekordbox, o que hi tens amb un altre nom de fitxer." : "Les rutes d'aquest fitxer no són les de la teva música: comprova que el rekordbox troba les cançons i torna a exportar la col·lecció."}</p>
      <details class="desplegable"><summary>Quines falten</summary><div class="px-falten">${r.exemples.map((x) => `<div>${h(x)}</div>`).join("")}${r.sense > r.exemples.length ? `<div class="suau">i ${num(r.sense - r.exemples.length)} més</div>` : ""}</div></details>` : ""}
      <div class="fila dreta mt2"><button class="btn prim" id="bp-fet">D'acord</button></div>`);
    $("#bp-fet").onclick = tancaModal;
    carregaSets();
  };
}

/* ------------------------------------------------------------------ el dibuix d'un set
   Les barres són els temes (energia) i la línia, la forma; a sota, els BPM si se saben. */
function pxGrafic(cx, F, set, exemple = false) {
  const W = cx.clientWidth;
  if (!W || !set.length) { cx.innerHTML = ""; return; }
  const n = set.length, pas = W / n, H = 180, y = (e) => H - 6 - (e - .6) / 4.4 * (H - 34), bs = set.map((p) => p.b).filter(Boolean), etq = pas > 74, forat = pas > 14 ? 4 : 1;
  let s = "";
  set.forEach((p, i) => {
    const x = i * pas + forat / 2, tanca = p.e === 1, e = tanca ? PxTria.corba(F.e, n > 1 ? i / (n - 1) : 0) : p.e || 3;
    s += `<g><title>${h(p.t)}, ${h(p.a)}</title><rect class="${tanca ? "tanca" : p.e ? "" : "sense"}" x="${x}" y="${y(e)}" width="${Math.max(1, pas - forat)}" height="${H - y(e)}" rx="3" ${tanca ? "" : `style="fill-opacity:${.25 + e * .13}"`}/>${etq ? `<foreignObject x="${x}" y="${H + 4}" width="${pas - forat}" height="36"><div class="px-ge" xmlns="http://www.w3.org/1999/xhtml">${h(p.t)}</div></foreignObject>` : ""}</g>`;
  });
  s += `<path class="forma" d="M${Array.from({ length: 80 }, (_, i) => { const t = i / 79; return `${(pas / 2 + t * (W - pas)).toFixed(1)} ${y(PxTria.corba(F.e, t)).toFixed(1)}`; }).join("L")}"/>`;
  let alt = H + (etq ? 44 : 6);
  if (bs.length) {
    const mi = Math.min(...bs), ma = Math.max(...bs), y0 = alt + 34, yb = (b) => y0 - (ma > mi ? (b - mi) / (ma - mi) * 24 : 12), cada = Math.ceil(46 / pas);
    s += `<path class="bpm" d="M${set.map((p, i) => (p.b ? `${(i * pas + pas / 2).toFixed(1)} ${yb(p.b).toFixed(1)}` : "")).filter(Boolean).join("L")}"/>`;
    set.forEach((p, i) => { if (p.b) s += `<circle class="bpm" cx="${i * pas + pas / 2}" cy="${yb(p.b)}" r="${pas > 14 ? 4 : 2}"/>${i % cada === 0 ? `<text x="${i * pas + pas / 2}" y="${y0 + 22}" text-anchor="middle">${Math.round(p.b)}</text>` : ""}`; });
    alt = y0 + 28;
  }
  cx.innerHTML = `<svg height="${alt}" viewBox="0 0 ${W} ${alt}" role="img" aria-label="Energia${bs.length ? " i BPM" : ""} de cada tema">${s}</svg>
    <p class="suau petit">La línia és la forma i cada barra, l'energia d'un tema.${bs.length ? " En blau, els BPM." : ""}${set.some((p) => p.e === 1) ? " La barra buida és la +1, la de tancar." : ""}${exemple ? " És un exemple amb temes coneguts: els BPM són aproximats i l'energia, orientativa." : ""}</p>`;
}
window.addEventListener("resize", () => { if (S.vista === "sets" && $("#ps-graf")) pxGrafic($("#ps-graf"), pxForma(PxS.st.forma), PxS.st.llista); });
