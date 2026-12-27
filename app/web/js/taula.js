/* Musica - taula.js
   La TAULA DE CANCONS: la mateixa a Revisar i a Biblioteca (regla 68). Cada pantalla dona un
   "adaptador" T i la taula hi posa la resta: les columnes, ordenar clicant la capcalera, editar a la
   cel.la, marcar, "a les marcades, posa..." i, a la dreta, el PANELL amb tot el que es pot fer amb la
   canco triada. T:
     clau                     "noves" | "moure" (es recorda la canco triada de cada pantalla)
     cont                     on es pinta ("#nv-cont")
     files, totes, grups      les files que es veuen, totes les que passen el filtre, i les "per triar"
     minim                    els kHz minims
     val(f, c), est(f, c)     el valor i com es: "" | canviat | prop (proposat) | dubte (falta el si) | cal (falta)
     tit(f, c)                que diu en passar-hi el ratoli
     marcada(f), marca(p, si), posa(p, c, v), accepta(p, c)
     estat(f)                 les etiquetes de la columna Estat
     ordre                    clau de S on es desa {col, dir}
     canvi()                  ha canviat alguna cosa: la barra de baix, al dia
     pinta()                  torna-ho a pintar tot
     panell(f), triat(g, cap) el que s'afegeix al panell; que fer quan se n'ha triat una */
"use strict";

S.taula = null;
S.tSel = {};                                   // clau -> la canco triada (el panell)
const AMPLE_PANELL = 1240;                     // amb menys amplada, el panell surt per sobre de la taula
const finestraAmpla = () => innerWidth >= AMPLE_PANELL;
function panellObert() {
  if (!finestraAmpla()) return !!S.panellSobre;
  try { return localStorage.getItem("panell") !== "0"; } catch (e) { return true; }
}
function posaPanell(si) {
  if (finestraAmpla()) { try { localStorage.setItem("panell", si ? "1" : "0"); } catch (e) { /* res */ } } else S.panellSobre = si;
  if ($("#amb-panell")) $("#amb-panell").classList.toggle("obert", si);
  if (si) pintaPanell();
}
window.addEventListener("resize", () => { if ($("#amb-panell")) $("#amb-panell").classList.toggle("obert", panellObert()); midaPanell(); });

const COLUMNES = [["titol", "Títol"], ["artista", "Artista"], ["energia", "Energia"], ["genere", "Gènere"], ["any", "Any"], ["khz", "Qualitat"], ["estat", "Estat"]];
const teLlista = () => generesDesats().length > 0;
/* El que falta, en una sola etiqueta: quin camp es ja es veu en taronja a la cel.la */
function etiquetaFalta(falta) {
  const F = falta.filter((x) => x !== "qualitat"), noms = F.map((x) => CAMP_NOM[x] || x);
  return (F.length ? `<span class="etiqueta avis" title="Falta: ${h(noms.join(", "))}">${F.length === 1 ? (F[0] === "genere_llista" ? "canvia el gènere" : `falta ${F[0] === "caratula" ? "la " : F[0] === "energia" || F[0] === "artista" || F[0] === "any" ? "l'" : "el "}${noms[0]}`) : `falten ${F.length} dades`}</span>` : "")
    + (falta.includes("qualitat") ? ` <span class="etiqueta err">poca qualitat</span>` : "");
}
const esRemix = (f) => f.lloc === "remixos" || /\(REMIX\b/i.test(f.titol || "");

/* ------------------------------------------------------------------ les files */
function casella(T, f, c) {
  const v = T.val(f, c) || "", est = T.est(f, c), dades = `data-p='${q(f.path)}' data-c="${c}" title="${h(T.tit ? T.tit(f, c) : "")}"`;
  // els desplegables s'omplen en obrir-los (300 files amb tots els generes son milers d'opcions)
  const camp = c === "energia" || (c === "genere" && teLlista())
    ? `<select class="ed ${est}" ${dades} aria-label="${CAMP_NOM[c]}"><option value="${h(v)}" selected>${h(v) || (est === "cal" ? (c === "genere" ? "Gènere?" : "?") : "–")}</option></select>`
    : `<input type="text" class="ed ${est}" ${dades} value="${h(v)}" aria-label="${CAMP_NOM[c]}" ${c === "any" ? 'maxlength="4" inputmode="numeric"' : ""} ${c === "genere" ? 'list="generes"' : ""} ${est === "cal" ? 'placeholder="?"' : ""}>`;
  return `<div class="cel">${camp}${est === "dubte" ? `<button class="rv-si" data-si="${c}" data-p='${q(f.path)}' title="Sí, és correcte">${ico("check")}</button>` : ""}</div>`;
}
function omplDesplegable(s) {
  if (s.dataset.ple) return;
  s.dataset.ple = "1";
  const v = s.value;
  s.innerHTML = s.dataset.c === "energia" ? `<option value="">–</option>${ENERGIES.map((x) => `<option ${x === v ? "selected" : ""}>${x}</option>`).join("")}`
    : opcionsGenere(v) + (v ? `<option value="">(cap)</option>` : "");
  s.value = v;
}
const celes = (T, f) => [
  ["c-sel", `<input type="checkbox" data-sel='${q(f.path)}' aria-label="Marcar-la" ${T.marcada(f) ? "checked" : ""}>`],
  ["c-play", jugaBoto(f.path)],
  ...["titol", "artista", "energia", "genere"].map((c) => ["ed-c", casella(T, f, c)]),
  ["ed-c c-any", casella(T, f, "any")],
  ["c-khz", khzBarra(f.khz, T.minim, f.path)],
  ["c-estat", T.estat(f)],
  ["acc", `<button class="ico" title="No m'agrada: eliminar-la i no tornar-la a baixar" data-nomagrada='${q(f.path)}'>${ico("paperera")}</button><button class="ico obre-panell" title="Tot el que hi pots fer">${ico("fletxa")}</button>`],
];
function filaCanco(T, f) {
  return `<tr data-fila='${q(f.path)}' class="${S.tSel[T.clau] === f.path ? "triada" : ""}">${celes(T, f).map(([cls, x]) => `<td class="${cls}">${x}</td>`).join("")}</tr>`;
}
// una que encara s'ha de triar entre diverses versions: es fa al panell
const clauGrup = (g) => "g:" + g.grup;
const nomGrup = (g) => { const o = g.objectiu || {}; return g.tipus === "baixar" ? [o.title, (o.artists || []).join(", ")] : [o.titol || o.nom, o.artista]; };
function filaGrup(T, g) {
  const [t, a] = nomGrup(g), n = g.opcions.length;
  const que = g.tipus === "remix" ? "tria el remix" : g.tipus === "millor" ? "còpia millor" : "tria la versió";
  return `<tr data-fila='${q(clauGrup(g))}' class="per-triar ${S.tSel[T.clau] === clauGrup(g) ? "triada" : ""}"><td class="c-sel"></td><td class="c-play">${jugaBoto(g.opcions[0].path)}</td>
    <td class="fix"><span class="talla">${h(t)}</span></td><td class="fix"><span class="talla">${h(a)}</span></td><td></td><td></td><td class="c-any"></td><td class="c-khz">${khzBarra(g.opcions[0].khz, T.minim)}</td>
    <td class="c-estat"><span class="etiqueta lila">${que}${n > 1 ? ` (${n})` : ""}</span></td><td class="acc"><button class="ico obre-panell" title="Triar-la">${ico("fletxa")}</button></td></tr>`;
}
function ordenaFiles(T, files) {
  const O = S[T.ordre];
  if (!O) return files;
  const m = (c, buit) => (f) => String(T.val(f, c) || buit).toLowerCase();
  const clau = { titol: m("titol", "~"), artista: m("artista", "~"), energia: m("energia", "~"), genere: m("genere", "~"), any: m("any", "9999"), khz: (f) => (f.khz == null ? 99 : f.khz), estat: T.pes || ((f) => f.falta.length) }[O.col];
  return [...files].sort((a, b) => { const x = clau(a), y = clau(b); return (x < y ? -1 : x > y ? 1 : 0) * O.dir; });
}
function htmlTaula(T) {
  S.taula = T;
  const O = S[T.ordre];
  return `<div class="amb-panell ${panellObert() ? "obert" : ""}" id="amb-panell"><div class="targeta ap-taula"><table class="taula moure cancons">
      <colgroup><col style="width:30px"><col style="width:34px"><col class="c-titol"><col class="c-artista"><col class="c-energia"><col class="c-genere"><col class="c-any" style="width:56px"><col class="c-khz"><col class="c-estat"><col class="c-acc"></colgroup>
      <thead><tr><th><input type="checkbox" id="tb-totes" title="Marcar-les o desmarcar-les totes" aria-label="Marcar-les totes"></th><th></th>${COLUMNES.map(([c, t]) => `<th class="ordena ${c === "any" ? "c-any" : ""} ${O && O.col === c ? "on" : ""}" data-ordre="${c}" title="Ordenar">${c === "khz" ? `<span class="llarg">${t}</span><span class="curt">kHz</span>` : t}${O && O.col === c ? (O.dir > 0 ? " ▲" : " ▼") : ""}</th>`).join("")}<th></th></tr></thead>
      <tbody id="tb-files">${(T.grups || []).map((g) => filaGrup(T, g)).join("")}${T.files.map((f) => filaCanco(T, f)).join("")}</tbody></table>
      ${T.files.length || (T.grups || []).length ? "" : `<p class="suau" style="padding:10px">${T.buit || "Res per aquí."}</p>`}
      ${T.totes.length > T.files.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(T.files.length)} de ${num(T.totes.length)}.</span><button class="btn petit" id="tb-mes">Mostra'n més</button><span class="apagat petit">o busca per trobar-les.</span></div>` : ""}</div>
    <aside class="panell" id="panell" aria-label="La cançó triada"></aside></div>
    ${teLlista() ? "" : `<datalist id="generes">${(T.generes || []).map((g) => `<option value="${h(g)}">`).join("")}</datalist>`}`;
}
/* "A les marcades": sempre al mateix lloc, perque la taula no salti en marcar la primera */
function htmlMarcades() {
  return `<div class="massiu mb" id="tb-marc"><span class="suau" id="tb-marc-n"></span>
      <select id="tb-en" aria-label="Energia per a les marcades"><option value="">energia...</option>${ENERGIES.map((x) => `<option>${x}</option>`).join("")}</select>
      ${teLlista() ? `<select id="tb-gen" style="width:128px" aria-label="Gènere per a les marcades"><option value="">gènere...</option>${generesDesats().map((g) => `<optgroup label="${h(g.nom)}">${[...new Set([g.nom, ...g.subgeneres.map((x) => x.nom)])].map((o) => `<option value="${h(o)}">${h(o)}</option>`).join("")}</optgroup>`).join("")}</select>`
      : `<input type="text" id="tb-gen" list="generes" placeholder="gènere..." style="width:128px">`}
      <input type="text" id="tb-any" placeholder="any..." maxlength="4" style="width:66px"><button class="btn petit" id="tb-posa">Posar-ho</button><span class="espai"></span>
      <button class="btn petit" id="tb-altra" title="Una còpia millor de cadascuna o, dels remixos, un altre remix: te'n dono fins a 3 per triar">${ico("refresca")}Buscar-ne una altra</button>
      <button class="btn petit" id="tb-remix" title="Fins a 3 remixos de cadascuna, per triar">${ico("remix")}Remixos</button>
      <button class="btn petit" id="tb-fora" title="Elimina les marcades (a la paperera de Windows) i no les torna a baixar">${ico("paperera")}Eliminar</button></div>`;
}
const marcadesDe = (T) => T.totes.filter((f) => T.marcada(f));       // nomes de les que passen el filtre
function pintaMarcades() {
  const T = S.taula, n = marcadesDe(T).length, t = $("#tb-totes");
  if (!$("#tb-marc")) return;
  $("#tb-marc-n").innerHTML = n ? `A ${n === 1 ? "la marcada" : `les <b style="color:var(--text)">${num(n)}</b> marcades`}, posa:` : "A les que marquis, posa:";
  $("#tb-marc").classList.toggle("cap", !n);
  $$("select, input, button", $("#tb-marc")).forEach((x) => (x.disabled = !n));
  t.checked = n > 0 && n === T.totes.length; t.indeterminate = n > 0 && n < T.totes.length; t.disabled = !T.totes.length;
}
// torna a pintar una fila sense tocar la cel.la on estas escrivint
function refrescaFila(T, p) {
  const f = T.files.find((x) => x.path === p), tr = $$("#tb-files tr").find((x) => JSON.parse(x.dataset.fila) === p);
  if (f && tr) celes(T, f).forEach(([, x], i) => {
    const td = tr.children[i], e = $(".ed", td);
    if (e && e === document.activeElement) {
      const est = T.est(f, e.dataset.c), si = $(".rv-si", td);
      e.className = "ed " + est;
      if (si && est !== "dubte") si.remove();
      return;
    }
    const nou = document.createElement("td");
    nou.innerHTML = x;
    if ($(".ed", nou) && e && e.dataset.ple) { td.innerHTML = x; return; }
    if (nou.innerHTML !== td.innerHTML || ($("input[type=checkbox]", nou) && $("input[type=checkbox]", nou).checked !== $("input[type=checkbox]", td).checked)) td.innerHTML = x;
  });
  pintaMarcades();
  T.canvi();
  if (S.tSel[T.clau] === p) pintaPanell(); else marcaSonant();
}
/* Pinta la pantalla sense perdre el que s'estava escrivint: el buscador conserva el cursor i, si hi ha
   una cel.la a mig escriure, s'espera que acabis (les feines van trobant coses mentre hi treballes). */
function pintaTaula(T, html, abansDe) {
  const a = document.activeElement, id = a && a.id, cur = id && a.selectionStart != null ? [a.selectionStart, a.selectionEnd] : null;
  $(T.cont).innerHTML = html;
  if (abansDe) abansDe();
  lligaTaula(T);
  if (id && $("#" + id) && $("#" + id) !== document.activeElement && $("#" + id).closest(T.cont)) { $("#" + id).focus(); if (cur) try { $("#" + id).setSelectionRange(...cur); } catch (e) { /* no es de text */ } }
}
function escrivint(torna) {
  const a = document.activeElement;
  if (!a || !a.matches || !a.matches("#tb-files .ed, #panell .ed") || a.tagName !== "INPUT") return false;
  if (!S._esperaCela) { S._esperaCela = true; a.addEventListener("blur", () => setTimeout(() => { S._esperaCela = false; torna(); }, 200), { once: true }); }
  return true;
}
function lligaTaula(T) {
  const c = $(T.cont);
  c.onclick = (ev) => {
    const b = ev.target.closest("[data-si]");
    if (b) { T.accepta(JSON.parse(b.dataset.p), b.dataset.si); return refrescaFila(T, JSON.parse(b.dataset.p)); }
    const th = ev.target.closest("[data-ordre]");
    if (th) { const x = th.dataset.ordre, O = S[T.ordre]; S[T.ordre] = O && O.col === x ? (O.dir > 0 ? { col: x, dir: -1 } : null) : { col: x, dir: 1 }; return T.pinta(); }
    const tr = ev.target.closest("#tb-files tr");
    if (!tr || ev.target.closest("input[type=checkbox]")) return;
    triaCanco(T, JSON.parse(tr.dataset.fila), !ev.target.closest(".ed"));
  };
  c.onchange = (ev) => {
    const x = ev.target;
    if (x.dataset.sel) { const p = JSON.parse(x.dataset.sel); T.marca(p, x.checked); return refrescaFila(T, p); }
    if (!x.classList.contains("ed")) return;
    const p = JSON.parse(x.dataset.p), k = x.dataset.c;
    if (k === "any" && x.value.trim() && !/^(19|20)\d{2}$/.test(x.value.trim())) { toast("L'any ha de tenir quatre xifres, com 1998.", "avis"); x.value = T.val(T.files.find((f) => f.path === p), "any") || ""; return; }
    T.posa(p, k, x.value.trim());
    setTimeout(() => S.taula === T && refrescaFila(T, p), 150);        // que el clic que ha tret el focus arribi al seu boto
  };
  ["pointerdown", "focusin"].forEach((ev) => $("#tb-files").addEventListener(ev, (e) => { if (e.target.matches("select.ed")) omplDesplegable(e.target); }));
  $("#tb-totes").onchange = (ev) => { const si = ev.target.checked; T.totes.forEach((f) => T.marca(f.path, si)); T.pinta(); };
  if ($("#tb-mes")) $("#tb-mes").onclick = () => T.mes();
  if ($("#tb-marc")) {
    $("#tb-posa").onclick = () => {
      const v = { energia: $("#tb-en").value, genere: $("#tb-gen").value.trim(), any: $("#tb-any").value.trim() };
      if (!v.energia && !v.genere && !v.any) return toast("Tria què vols posar.", "avis");
      if (v.any && !/^(19|20)\d{2}$/.test(v.any)) return toast("L'any ha de tenir quatre xifres, com 1998.", "avis");
      const M = marcadesDe(T);
      M.forEach((f) => Object.entries(v).forEach(([k, x]) => x && T.posa(f.path, k, x)));
      T.pinta();
      toast(`Posat a ${num(M.length)}. ${T.avisPosat || ""}`);
    };
    $("#tb-altra").onclick = () => tornaABuscar(marcadesDe(T).map((f) => f.path));
    $("#tb-remix").onclick = () => buscaRemixos(marcadesDe(T).filter((f) => !esRemix(f)).map((f) => ({ path: f.path, artista: f.artista, titol: f.titol })));
    $("#tb-fora").onclick = () => noMagrada(marcadesDe(T).map((f) => f.path));
  }
  pintaMarcades();
  T.canvi();
  pintaPanell();
  marcaSonant();
}
function triaCanco(T, clau, obre = true) {
  S.tSel[T.clau] = clau;
  $$("#tb-files tr").forEach((tr) => tr.classList.toggle("triada", JSON.parse(tr.dataset.fila) === clau));
  if (obre && !panellObert()) posaPanell(true); else if (panellObert()) pintaPanell();
}

/* ------------------------------------------------------------------ el panell de la dreta */
function pintaPanell() {
  const T = S.taula, el = $("#panell");
  if (!T || !el || !panellObert()) return;
  const a = document.activeElement;
  if (a && el.contains(a) && a.matches(".ed") && JSON.parse(a.dataset.p) === S.tSel[T.clau]) return;      // hi estas escrivint
  const G = T.grups || [];
  let k = S.tSel[T.clau];
  let g = G.find((x) => clauGrup(x) === k), f = g ? null : T.files.find((x) => x.path === k);
  if (!g && !f) {                                // la que hi havia ja no es veu: la primera
    g = G[0]; f = g ? null : T.files[0]; k = g ? clauGrup(g) : f ? f.path : null;
    S.tSel[T.clau] = k;
    $$("#tb-files tr").forEach((tr) => tr.classList.toggle("triada", JSON.parse(tr.dataset.fila) === k));
  }
  const x = `<button class="ico pn-x" id="pn-x" title="Tancar aquest panell">${ico("x")}</button>`;
  if (!k) el.innerHTML = `${x}<p class="suau">Clica una cançó i aquí veuràs tot el que hi pots fer.</p>`;
  else if (g) {
    el.innerHTML = `${x}<div id="pn-tg"></div>`;
    pintaPerTriar($("#pn-tg"), [g], { senseCap: true, enTriar: T.triat });
  } else {
    const titol = T.val(f, "titol") || f.nom, artista = T.val(f, "artista"), track = { artista, titol };
    const b = (attr, val, icona, text, cls = "") => `<button class="${cls}" ${attr}='${q(val)}'>${ico(icona)}${text}</button>`;
    el.innerHTML = `${x}<div class="pn-cap"><div class="pn-cov" id="pn-cov"></div><div><h3>${h(titol)}</h3><div class="suau">${h(artista || "sense artista")}</div></div></div>
      <div class="pn-escolta"><button class="btn" data-play='${q(f.path)}' data-text=" Escoltar">${ico("play")} Escoltar</button><button class="btn" data-spotify='${q({ id: "", a: artista, t: titol, p: f.path })}' data-text=" Spotify" title="El tros de 30 s d'Spotify, per comparar">${ico("spotify")} Spotify</button></div>
      ${T.panell ? T.panell(f) : ""}
      <div class="pn-dades"><span>Any</span><div class="pn-any">${casella(T, f, "any")}</div><span>Qualitat</span><b>${khzBarra(f.khz, T.minim, f.path)}</b>${f.br ? `<span>Bitrate</span><b>${f.br} kbps</b>` : ""}<span>Carpeta</span><b class="talla">${h(nomLloc(f))}${f.carpeta && f.carpeta !== "." && f.carpeta !== nomLloc(f) ? " › " + h(f.carpeta) : ""}</b>${f.llarga ? `<span>Versió</span><b>llarga (Extended)</b>` : ""}</div>
      <div class="pn-acc">${b("data-rebusca", f.path, "refresca", esRemix(f) ? "Buscar un altre remix" : "Buscar-ne una còpia millor")}
        ${esRemix(f) || !f.titol || !f.artista ? "" : b("data-remixa", { path: f.path, artista: f.artista, titol: f.titol }, "remix", "Buscar-ne remixos")}
        ${b("data-espectre", f.path, "espectre", "Veure l'espectre")}${S.ini.programes.mp3tag ? b("data-mp3tag", f.path, "tag", "Obrir amb Mp3tag") : ""}${b("data-mostra", f.path, "carpeta", "Mostrar a la carpeta")}
        ${b("data-nomagrada", f.path, "paperera", "No m'agrada: eliminar-la", "perill")}</div>`;
    if (T.lligaPanell) T.lligaPanell(el, f);
    posaCaratula(f);
  }
  $("#pn-x").onclick = () => posaPanell(false);
  midaPanell();
  marcaSonant();
}
// el panell arriba fins a la barra de baix (i no mes avall: si no, l'ultim boto queda tapat)
function midaPanell() {
  const el = $("#panell");
  if (el) el.style.maxHeight = finestraAmpla() ? Math.max(260, innerHeight - Math.max(0, el.getBoundingClientRect().top) - (document.body.classList.contains("amb-rp") ? ($("#act").hidden ? 170 : 160) : $(".barra-accio:not([hidden])") ? 84 : 24) - ($("#act").hidden ? 0 : $("#act").offsetHeight)) + "px" : "";
}
vista().addEventListener("scroll", midaPanell);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && S.taula && !finestraAmpla() && S.panellSobre && $("#modal").hidden && !$("#menu-mes")) posaPanell(false); });
const nomLloc = (f) => (f.lloc === "altra" ? f.arrel.split(/[\\/]/).filter(Boolean).pop() : S.ini.noms[f.lloc] || f.lloc);
async function posaCaratula(f) {
  if (!f.caratula) return;
  const c = await api().caratula(f.path), el = $("#pn-cov");
  if (c && c.src && el && S.tSel[S.taula.clau] === f.path) el.style.backgroundImage = `url("${c.src}")`;
}

/* Fins a 3 remixos de cada canco, per triar a Revisar */
async function buscaRemixos(cancons, opcions = { soundcloud: S.ini.config.fonts.soundcloud }) {
  cancons = cancons.filter((c) => c.titol && c.artista);
  if (!cancons.length) return toast("Marca alguna cançó que no sigui un remix.", "avis");
  const e = await feina("remixos", { cancons, opcions, _titol: cancons.length === 1 ? `Remixos de ${cancons[0].titol}` : `Remixos de ${cancons.length} cançons` });
  if (!teResultat(e)) return e;
  const n = e.resultat.per_triar.length, esp = (e.resultat.esperant || []).length;
  toast(n + esp ? `${n ? `${num(n)} ${n === 1 ? "cançó amb remixos" : "cançons amb remixos"} per triar.` : ""}${esp ? ` ${num(esp)} ja en ${esp === 1 ? "tenia" : "tenien"} esperant.` : ""} <small>Clica per triar-los a Revisar</small>` : "No n'he trobat cap remix que no tinguis.", n ? "ok" : "avis", n + esp ? () => mostra("noves") : null);
  return e;
}
