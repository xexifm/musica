/* Musica - activitat.js
   Activitat: a l'esquerra totes les feines (la que corre, la cua i les anteriors),
   sempre al mateix lloc; a la dreta, en gran, la que tries. */
"use strict";

const ESTAT_TXT = { corrent: "En marxa", en_cua: "A la cua", pausada: "En pausa", fet: "Fet", error: "Error", aturada: "Aturat" };
const ESTAT_CLS = { corrent: "lila", en_cua: "avis", pausada: "pausa", fet: "ok", error: "err", aturada: "avis" };
// els botons d'una feina, segons com esta (a la fitxa de la llista i al detall)
function botonsFeina(R, gran = false) {
  const b = (acc, icona, text, titol, cls = "") => gran
    ? `<button class="btn ${cls}" data-acc="${acc}" data-id="${h(R.id)}" title="${h(titol)}">${ico(icona)}${text}</button>`
    : `<button class="ico petit" data-acc="${acc}" data-id="${h(R.id)}" title="${h(titol)}">${ico(icona)}</button>`;
  if (R.estat === "corrent") return b("pausa", "pausa", "Pausar", "Pausar: s'atura, el que ja s'ha fet es queda i el que falta queda a la cua") + b("elimina", "x", "Eliminar", "Eliminar: s'atura i no es continua", gran ? "perill" : "");
  if (R.estat === "en_cua") return b("reprendre", "play", "Passar davant", "Passar davant de tot (si no hi ha res en marxa, comença ara)") + b("pausa", "pausa", "Pausar", "Deixar-la en pausa: no començarà sola") + b("elimina", "x", "Treure", "Treure-la de la cua");
  if (R.estat === "pausada") return b("reprendre", "play", "Reprendre", "Reprendre: passa davant de tot (si no hi ha res en marxa, comença ara)", gran ? "prim" : "") + b("elimina", "x", "Eliminar", "Eliminar-la (no es continuarà)");
  return "";
}
function lligaBotonsFeina(arrel) {
  $$("[data-acc]", arrel).forEach((b) => (b.onclick = (ev) => {
    ev.stopPropagation(); ev.preventDefault();
    const R = S.feines[b.dataset.id];
    if (R) ACCIO_FEINA[b.dataset.acc](R);
  }));
}
// grups plegables (es recorda quins)
S.plegats = (() => { try { return new Set(JSON.parse(localStorage.getItem("activitat:plegats") || "[]")); } catch (e) { return new Set(); } })();
function plega(clau) {
  S.plegats.has(clau) ? S.plegats.delete(clau) : S.plegats.add(clau);
  try { localStorage.setItem("activitat:plegats", JSON.stringify([...S.plegats])); } catch (e) { /* res */ }
  pintaLlistaFeines();
}

/* ================================================================== ACTIVITAT
   Feines d'aquesta sessio (ara, a la cua, fetes) i els REPORTS de totes les
   anteriors (abans era una pantalla a part), amb un cercador per a totes dues. */
const nomReport = (r) => {
  const m = (r.nom || "").match(/^(\d{4})-(\d\d)-(\d\d)[ _](\d\d)(\d\d)\d\d[ _]-[ _](.*)$/);
  return m ? { titol: m[6].replace(/_/g, " "), quan: `${m[3]}/${m[2]}/${m[1]} ${m[4]}:${m[5]}` } : { titol: r.nom, quan: "" };
};
VISTES.activitat = async () => {
  vista().innerHTML = capEina("Activitat", "El que fa el programa ara mateix, el que espera torn i tot el que ha fet (amb el seu report).", "") +
    `<div class="act-graella"><div class="targeta act-llista"><input type="search" id="act-cerca" placeholder="Busca feines i reports..." value="${h(S.actCerca || "")}">
      <div id="act-llista"></div></div><div id="act-detall"></div></div>`;
  if (!S.actSel || (!S.feines[S.actSel] && !String(S.actSel).startsWith("r:"))) S.actSel = (S.feinaAct && S.feinaAct.id) || S.ordreFeines[0] || null;
  $("#act-cerca").oninput = (ev) => {
    S.actCerca = ev.target.value; clearTimeout(S._ac);
    S._ac = setTimeout(async () => {   // tambe dins dels reports (que no surti nomes pel nom)
      S.actTrobats = S.actCerca.trim().length >= 3 ? new Set(await api().cerca_reports(S.actCerca.trim())) : null;
      pintaLlistaFeines();
    }, 300);
  };
  pintaLlistaFeines();
  pintaDetallFeina();
  S.reports = await api().reports();
  if (S.vista !== "activitat") return;
  if (!S.actSel && S.reports.length) S.actSel = "r:" + S.reports[0].path;
  pintaLlistaFeines();
  if (String(S.actSel).startsWith("r:")) pintaDetallFeina();
};
VISTES.reports = () => mostra("activitat");     // la pantalla de Reports ara es dins d'Activitat
function pintaLlistaFeines() {
  const c = $("#act-llista");
  if (!c) return;
  const txt = (S.actCerca || "").trim().toLowerCase();
  const passa = (t) => !txt || t.toLowerCase().includes(txt);
  const tots = S.ordreFeines.map((id) => S.feines[id]).filter((R) => R && passa(R.titol));
  const ordre = S.ordreCua || [];
  const posCua = (R) => (ordre.indexOf(R.id) + 1 || 999);
  const ara = tots.filter((R) => R.estat === "corrent");
  const cua = tots.filter((R) => ["en_cua", "pausada"].includes(R.estat)).sort((a, b) => posCua(a) - posCua(b));
  const abans = tots.filter((R) => !["corrent", "en_cua", "pausada"].includes(R.estat));
  const deSessio = new Set(Object.values(S.feines).map((R) => R.e && R.e.report).filter(Boolean));
  const reps = (S.reports || []).filter((r) => !deSessio.has(r.path) && (passa(r.nom) || (S.actTrobats && S.actTrobats.has(r.path))));
  const fila = (R) => {
    const e = R.e || {};
    const pct = R.estat === "corrent" && e.total ? ` · ${Math.round((100 * e.fet) / e.total)}%` : "";
    const txt = e.pausada_com ? "En pausa (continua a la cua)" : ESTAT_TXT[R.estat] || R.estat;
    return `<a class="act-item ${S.actSel === R.id ? "on" : ""}" data-sel="${h(R.id)}"><span class="act-punt ${ESTAT_CLS[R.estat] || ""}"></span>
      <span class="act-txt"><b>${h(R.titol)}</b><small>${txt}${pct}${e.segons && !["en_cua", "pausada"].includes(R.estat) ? " · " + mmss(e.segons) : ""}</small></span>
      <span class="act-botons">${botonsFeina(R)}</span></a>`;
  };
  const filaRep = (r) => {
    const n = nomReport(r), err = /\(error\)/i.test(n.titol), at = /\(aturat\)/i.test(n.titol);
    return `<a class="act-item ${S.actSel === "r:" + r.path ? "on" : ""}" data-sel="${h("r:" + r.path)}"><span class="act-punt ${err ? "err" : at ? "avis" : "ok"} buit"></span>
      <span class="act-txt"><b>${h(n.titol)}</b><small>${h(n.quan)}</small></span></a>`;
  };
  const grup = (clau, t, n, cos, extra = "", buit = "") => {
    const plegat = S.plegats.has(clau);
    return `<div class="act-grup ${plegat ? "plegat" : ""}"><div class="fila act-cap-grup" data-plega="${clau}"><span class="act-fletxa">${plegat ? "▸" : "▾"}</span><span class="act-sep">${t}${n != null ? ` (${n})` : ""}</span><span class="espai"></span>${extra}</div>
      ${plegat ? "" : cos || `<p class="apagat petit act-buit">${buit}</p>`}</div>`;
  };
  const html = grup("ara", "Ara", null, ara.map(fila).join(""), "", "Res en marxa.") +
    grup("cua", "En cua", cua.length, cua.map(fila).join(""), cua.length > 1 ? `<button class="btn petit" data-buida>Buidar</button>` : "", "No hi ha res esperant.") +
    grup("anteriors", "Anteriors", abans.length + reps.length, abans.map(fila).join("") + reps.slice(0, 300).map(filaRep).join(""), "", txt ? "Res no coincideix amb la cerca." : "Encara no hi ha res.");
  c.innerHTML = html;
  $$("[data-plega]", c).forEach((x) => (x.onclick = (ev) => { if (ev.target.closest("button")) return; plega(x.dataset.plega); }));
  lligaBotonsFeina(c);
  $$("[data-sel]", c).forEach((a) => (a.onclick = () => { S.actSel = a.dataset.sel; pintaLlistaFeines(); pintaDetallFeina(); }));
  $$("[data-buida]", c).forEach((b) => (b.onclick = () => api().buida_cua()));
}
async function pintaReport(path) {
  const d = $("#act-detall");
  const r = (S.reports || []).find((x) => x.path === path) || { nom: path.split(/[\\/]/).pop(), path };
  const n = nomReport(r);
  d.innerHTML = `<div class="targeta"><div class="fila mb"><div><b>${h(n.titol)}</b><div class="suau petit">${h(n.quan)}</div></div><span class="espai"></span>
      <button class="btn" id="rp-obre">${ico("reports")}Obrir al Bloc de notes</button></div><div class="pre report-text" id="rp-text">Llegint...</div></div>`;
  $("#rp-obre").onclick = () => api().obre(path);
  const text = await api().llegeix_report(path);
  if (S.actSel !== "r:" + path || !$("#rp-text")) return;
  const t = (S.actCerca || "").trim();
  $("#rp-text").innerHTML = t.length >= 3 ? h(text).replace(new RegExp(t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/[&<>"']/g, (x) => h(x)), "gi"), (m) => `<mark>${m}</mark>`) : h(text);
  const primer = $("#rp-text mark");
  if (primer) primer.scrollIntoView({ block: "center" });
}
function pintaDetallFeina() {
  const d = $("#act-detall");
  if (!d) return;
  if (String(S.actSel).startsWith("r:")) return pintaReport(S.actSel.slice(2));
  const R = S.feines[S.actSel];
  if (!R) { d.innerHTML = `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Ara mateix no hi ha res en marxa.</div>`; return; }
  const e = R.e || {};
  const acabada = !["corrent", "en_cua"].includes(R.estat);
  d.innerHTML = `<div class="targeta"><div class="fila mb"><div class="vinil petit ${R.estat === "corrent" ? "gira" : ""}"><span></span></div><div><b>${h(R.titol)}</b><div class="suau petit" id="a-estat">${ESTAT_TXT[R.estat] || ""}</div></div><span class="espai"></span>
      ${e.report ? `<button class="btn" data-obre-report='${q(e.report)}'>${ico("reports")}Report</button>` : ""}
      ${botonsFeina(R, true)}</div>
    ${R.estat === "en_cua" ? `<div class="info-caixa">Espera torn: començarà sola quan acabi el que hi ha en marxa (només en pot anar una alhora, per Soulseek). Amb <b>Passar davant</b> serà la següent.</div>` : ""}
    ${R.estat === "pausada" ? `<div class="info-caixa">En pausa: no començarà sola. Amb <b>Reprendre</b> passa davant de tot (i si no hi ha res en marxa, comença ara). Només farà el que faltava.</div>` : ""}
    ${e.pausada_com ? `<div class="info-caixa mb">L'has posada en pausa: el que ja s'havia fet es queda, i el que faltava és a la cua, en pausa.</div>` : ""}
    ${R.estat === "error" ? `<div class="avis-caixa mb">${h(e.error)}</div>` : ""}
    ${!["en_cua", "pausada"].includes(R.estat) ? `<details class="desplegable" ${acabada ? "" : "open"}><summary>Registre${acabada ? " (el que ha anat passant)" : ""}</summary><div class="consola mt" id="consola"></div></details>` : ""}</div>
    <div id="a-resultat" class="mt"></div>`;
  lligaBotonsFeina(d);
  $$("[data-obre-report]", d).forEach((b) => (b.onclick = () => api().obre(JSON.parse(b.dataset.obreReport))));
  if (["en_cua", "pausada"].includes(R.estat)) return;
  pintaConsola(acabada && e.logComplet ? e.logComplet : R.log, R.e);
  if (acabada) pintaResultat({ ...e, params: R.params });
  else if (Object.keys(R.parcial).length) pintaResultat({ tipus: R.tipus, estat: "corrent", resultat: R.parcial, params: R.params });
}
function pintaConsola(log, e) {
  const c = $("#consola");
  if (!c) return;
  const avall = c.scrollHeight - c.scrollTop - c.clientHeight < 40;
  c.innerHTML = log.slice(-1500).map((l) => {
    const cls = /^\s*(OK|Fet)/.test(l) ? "ok" : /^\s*(!!|xx|\[!\])/.test(l) ? "err" : /^==/.test(l) ? "titol" : /^\s*\|/.test(l) ? "ss" : "";
    return cls ? `<span class="${cls}">${h(l)}</span>` : h(l);
  }).join("\n");
  if (avall) c.scrollTop = c.scrollHeight;
  if (e && $("#a-estat")) $("#a-estat").textContent = e.estat === "corrent" ? `${e.total ? `${num(e.fet)} de ${num(e.total)} · ` : ""}${mmss(e.segons)}` : ({ fet: "Acabat", error: "Error: " + e.error, aturada: "Aturat" }[e.estat]) + " · " + mmss(e.segons);
}
function pintaResultat(e) {
  const r = e.resultat, d = $("#a-resultat");
  if (!r || !d) return;
  const minim = S.ini.config.qualitat.khz_minim;
  if (e.tipus === "baixar" || e.tipus === "remixos") {
    const fets = r.fets || [];
    const fallats = r.fallats || r.sense || [];
    const enMarxa = e.estat === "corrent";
    // el que encara falta: les que es van demanar menys les que ja han sortit
    const fetes = new Set([...fets, ...fallats].map((t) => t.clau).filter(Boolean));
    const falta = e.tipus === "baixar" && e.params && e.params.tracks ? e.params.tracks.filter((t) => !fetes.has(t.clau)) : [];
    const dreta = enMarxa
      ? `<div class="targeta mt"><div class="fila mb"><div class="vinil petit gira"><span></span></div><h2 style="margin:0">${r.pendents != null ? `Per baixar (${r.pendents})` : "Buscant..."}</h2><span class="suau petit">Les vaig buscant. Les que surten passen a dalt i ja les pots escoltar.</span></div>
          ${falta.length ? `<div class="per-baixar">${falta.slice(0, 300).map((t) => `<span class="pb">${t.cover_petita ? `<img src="${h(t.cover_petita)}" alt="">` : ""}<span><b>${h(t.title)}</b><small>${h((t.artists || []).join(", "))}</small></span></span>`).join("")}</div>` : ""}</div>`
      : null;
    d.innerHTML = `<div>
      <div class="targeta"><h2>Baixades${enMarxa ? " fins ara" : ""} (${fets.length})</h2>${fets.length ? `<p class="apagat petit">Totes han passat el control de qualitat (bitrate i tall de freqüències). Les tallades s'han rebutjat i s'ha buscat una altra font.</p><table class="taula"><tbody>${fets.map((t) => `<tr><td>${t.title ? canco(t) : h(t.nom)}</td><td>${t.khz !== undefined ? khzBarra(t.khz, minim) : ""}</td><td class="acc">${t.path ? botonsFitxer(t.path, { track: t.title ? t : null }) : t.title ? botoSpotify(t) : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap.</p>`}</div>
      ${dreta || `<div class="targeta mt"><h2>${e.estat === "aturada" ? "No baixades" : "No trobades"} (${fallats.length})</h2>${fallats.length ? `<table class="taula"><tbody>${fallats.map((t, i) => `<tr><td>${t.title ? canco(t) : h(t.artista + " - " + t.titol)}</td><td class="acc">${t.title ? botoSpotify(t) : ""}${t.title ? `<button class="ico" title="Buscar-la tu mateix a Soulseek" data-ama="${i}">${ico("cerca")}</button>` : ""}</td></tr>`).join("")}</tbody></table>
        <p class="apagat petit">Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>` : `<p class="suau">Totes trobades!</p>`}</div>`}</div>
      ${(r.per_triar || []).length ? `<div class="targeta mt" id="a-tg"></div>` : ""}
      ${(r.gates || []).length ? `<div class="targeta mt"><h2>Descàrrega gratuïta a SoundCloud (a mà)</h2><p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p><table class="taula"><tbody>${r.gates.map((g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`).join("")}</tbody></table></div>` : ""}
      ${(r.rebutjats || []).length ? `<details class="targeta mt desplegable"><summary>Rebutjades i esborrades (${r.rebutjats.length})</summary><table class="taula mt"><tbody>${r.rebutjats.map((x) => `<tr><td>${h(x.nom)}<div class="suau petit">${h(x.motiu)}</div></td></tr>`).join("")}</tbody></table></details>` : ""}
      ${fets.length && !enMarxa ? `<div class="fila mt"><span class="espai"></span><button class="btn prim" onclick="mostra('moure')">${ico("moure")}Següent pas: completar i moure</button></div>` : ""}`;
    if ($("#a-tg", d)) pintaPerTriar($("#a-tg", d), r.per_triar);
    $$("[data-ama]", d).forEach((b) => (b.onclick = () => {
      const t = fallats[+b.dataset.ama];
      S.etiquetarCom = t; S.soulseekQ = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`; S.soulseek = null;
      mostra("cerca");
    }));
  } else if (e.tipus === "millors") { d.innerHTML = `<div class="targeta"><h2>Alternatives</h2><div id="a-alts"></div></div>`; repintaAlternatives(); }
  else if (e.tipus === "diagnostic") d.innerHTML = taulaDiagnostic(r);
  else if (e.tipus === "duplicats_aplica") d.innerHTML = `<div class="targeta"><h2>${r.moguts} còpies a la paperera de Windows</h2><p class="suau">Si en vols recuperar alguna, és a la paperera.</p></div>`;
  else if (e.tipus === "moure") d.innerHTML = `<div class="targeta"><h2>${r.moguts} cançons a la col·lecció</h2>${r.rekordbox ? `<p class="suau">rekordbox.xml actualitzat: <span class="mono">${h(r.rekordbox)}</span></p>` : ""}</div>`;
}

/* ------------------------------------------------------------------ PER TRIAR (estandard)
   Quan una cerca no es segura (una canco que no surt amb el nom exacte, un remix),
   el programa baixa fins a 3 opcions diferents i aqui en tries una: aquella va al
   seu lloc i les altres s'esborren. Tambe pots dir "cap d'aquestes". */
S.tgFets = new Set();
const SEMBLA = { alta: ["ok", "sembla la mateixa"], mitjana: ["avis", "potser"], baixa: ["err", "dubtosa"] };
function pintaPerTriar(c, grups) {
  const G = (grups || []).filter((g) => !S.tgFets.has(g.grup) && g.opcions && g.opcions.length);
  if (!G.length) { c.innerHTML = `<h2>Per triar</h2><p class="suau">Ja les has triades totes.</p>`; return; }
  const minim = S.ini.config.qualitat.khz_minim;
  const clares = G.filter((g) => g.tipus === "baixar" && g.opcions[0].semblanca === "alta");
  c.innerHTML = `<div class="fila mb"><h2 style="margin:0">Per triar (${G.length})</h2><span class="espai"></span>
      ${clares.length ? `<button class="btn" data-tg-clares title="De les cançons on la primera opció sembla la mateixa, tria aquesta">${ico("check")}Triar les clares (${clares.length})</button>` : ""}</div>
    <p class="suau petit">De cadascuna t'he baixat fins a ${G[0].opcions.length > 1 ? "3" : "unes quantes"} opcions diferents. Escolta-les (també a Spotify) i tria la bona: aquella va al seu lloc i les altres s'esborren.</p>
    ${G.map((g, gi) => {
      const o = g.objectiu || {};
      const cap = g.tipus === "remix"
        ? `<div class="tg-que"><span class="etiqueta lila">remix de</span> <b>${h(o.titol)}</b> <span class="suau">· ${h(o.artista)}</span></div>`
        : `<div class="tg-que">${canco(o)}</div>`;
      return `<div class="tg-grup"><div class="fila tg-cap">${cap}<span class="espai"></span>${g.tipus === "remix" && o.path ? botonsFitxer(o.path, { rebusca: false, mp3tag: false, carpeta: false, espectre: false }) : ""}
          <button class="btn petit" data-tg-cap="${gi}" title="Cap d'aquestes: s'esborren totes">${ico("x")}Cap</button></div>
        ${g.opcions.map((x, oi) => `<div class="fila tg-op"><span class="tg-lletra">${"ABC"[oi] || oi + 1}</span>
          <div class="tg-nom"><b>${h(x.nom_original)}</b><small>cerca: «${h(x.cerca)}» · ${mmss(x.durada)}${g.tipus !== "remix" && o.dur ? ` (Spotify ${mmss(o.dur)})` : ""}${x.usuari ? " · " + h(x.usuari) : ""}</small></div>
          ${x.semblanca ? `<span class="etiqueta ${(SEMBLA[x.semblanca] || SEMBLA.baixa)[0]}">${(SEMBLA[x.semblanca] || SEMBLA.baixa)[1]}</span>` : ""}
          ${khzBarra(x.khz, minim)}
          <span class="acc">${botonsFitxer(x.path, { track: g.tipus === "remix" ? null : o, spotify: g.tipus !== "remix", rebusca: false, mp3tag: false, carpeta: false })}</span>
          <button class="btn prim petit" data-tg-si="${gi}:${oi}" title="Aquesta: ${g.tipus === "remix" ? "a Remixos amb el prefix" : "etiquetar-la i a 1 Noves"}; les altres s'esborren">${ico("check")}Aquesta</button></div>`).join("")}</div>`;
    }).join("")}`;
  const tria = async (g, x) => {
    if (S.sonant && g.opcions.some((y) => y.path === S.sonant)) $("#rp-tanca").click();
    const e = await feina("tria_opcio", { path: x.path, _titol: "Posant al seu lloc l'opció triada" });
    if (!teResultat(e)) return false;
    S.tgFets.add(g.grup);
    return true;
  };
  $$("[data-tg-si]", c).forEach((b) => (b.onclick = async () => {
    const [gi, oi] = b.dataset.tgSi.split(":").map(Number);
    if (await tria(G[gi], G[gi].opcions[oi])) { toast(G[gi].tipus === "remix" ? `A ${h(S.ini.noms.remixos)}. Les altres, esborrades.` : `A ${h(S.ini.noms.noves)}, etiquetada amb les dades d'Spotify.`, "ok"); S.tauler = null; pintaPerTriar(c, grups); }
  }));
  $$("[data-tg-cap]", c).forEach((b) => (b.onclick = async () => {
    const g = G[+b.dataset.tgCap];
    if (S.sonant && g.opcions.some((y) => y.path === S.sonant)) $("#rp-tanca").click();
    await api().descarta_opcions(g.opcions.map((x) => x.path));
    S.tgFets.add(g.grup);
    pintaPerTriar(c, grups);
  }));
  if ($("[data-tg-clares]", c)) $("[data-tg-clares]", c).onclick = async () => {
    let n = 0;
    for (const g of clares) if (await tria(g, g.opcions[0])) n++;
    toast(`${n} triades i a ${h(S.ini.noms.noves)}.`, "ok");
    S.tauler = null;
    pintaPerTriar(c, grups);
  };
}
async function obrePerTriar() {
  const G = await api().per_triar();
  const m = modal(`<div class="fila mb"><span class="espai"></span><button class="ico" onclick="tancaModal()">${ico("x")}</button></div><div id="m-tg"></div>`, { ample: true, classe: "alternatives per-conf" });
  pintaPerTriar($("#m-tg", m), G);
}
