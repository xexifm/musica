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
    return `<a class="act-item ${S.actSel === R.id ? "on" : ""}" data-sel="${h(R.id)}">${xec(e.report)}<span class="act-punt ${ESTAT_CLS[R.estat] || ""}"></span>
      <span class="act-txt"><b>${h(R.titol)}</b><small>${txt}${pct}${e.segons && !["en_cua", "pausada"].includes(R.estat) ? " · " + mmss(e.segons) : ""}</small></span>
      <span class="act-botons">${botonsFeina(R)}</span></a>`;
  };
  const sel = S.repSel;      // seleccionant reports per desar-los en un .zip
  const xec = (path) => (sel && path ? `<input type="checkbox" class="act-xec" data-rep='${q(path)}' ${sel.has(path) ? "checked" : ""}>` : "");
  const filaRep = (r) => {
    const n = nomReport(r), err = /\(error\)/i.test(n.titol), at = /\(aturat\)/i.test(n.titol);
    return `<a class="act-item ${S.actSel === "r:" + r.path ? "on" : ""}" data-sel="${h("r:" + r.path)}">${xec(r.path)}<span class="act-punt ${err ? "err" : at ? "avis" : "ok"} buit"></span>
      <span class="act-txt"><b>${h(n.titol)}</b><small>${h(n.quan)}</small></span></a>`;
  };
  const grup = (clau, t, n, cos, extra = "", buit = "") => {
    const plegat = S.plegats.has(clau);
    return `<div class="act-grup ${plegat ? "plegat" : ""}"><div class="fila act-cap-grup" data-plega="${clau}"><span class="act-fletxa">${plegat ? "▸" : "▾"}</span><span class="act-sep">${t}${n != null ? ` (${n})` : ""}</span><span class="espai"></span>${extra}</div>
      ${plegat ? "" : cos || `<p class="apagat petit act-buit">${buit}</p>`}</div>`;
  };
  const html = grup("ara", "Ara", null, ara.map(fila).join(""), "", "Res en marxa.") +
    grup("cua", "En cua", cua.length, cua.map(fila).join(""), cua.length > 1 ? `<button class="btn petit" data-buida>Buidar</button>` : "", "No hi ha res esperant.") +
    grup("anteriors", "Anteriors", abans.length + reps.length,
      (sel ? `<div class="act-selbar"><button class="btn petit fantasma" data-rsel="${sel.size ? "cap" : "tots"}">${sel.size ? "Cap" : "Tots"}</button><span class="espai"></span>
             <button class="btn petit prim" data-rzip ${sel.size ? "" : "disabled"} title="Desa els triats en un .zip a Baixades">${ico("baixa")}Desar .zip (${sel.size})</button><button class="btn petit fantasma" data-rsel="surt" title="Deixar de seleccionar">✕</button></div>` : "") +
      abans.map(fila).join("") + reps.slice(0, 300).map(filaRep).join(""),
      sel ? "" : `<button class="btn petit" data-rsel="comenca" title="Tria reports i desa'ls en un .zip per enviar-los">Seleccionar</button>`,
      txt ? "Res no coincideix amb la cerca." : "Encara no hi ha res.");
  c.innerHTML = html;
  $$("[data-plega]", c).forEach((x) => (x.onclick = (ev) => { if (ev.target.closest("button")) return; plega(x.dataset.plega); }));
  lligaBotonsFeina(c);
  $$("[data-sel]", c).forEach((a) => (a.onclick = () => { S.actSel = a.dataset.sel; pintaLlistaFeines(); pintaDetallFeina(); }));
  $$("[data-buida]", c).forEach((b) => (b.onclick = () => api().buida_cua()));
  const visibles = () => [...abans.map((R) => R.e && R.e.report).filter(Boolean), ...reps.slice(0, 300).map((r) => r.path)];
  $$("[data-rsel]", c).forEach((b) => (b.onclick = () => {
    const a = b.dataset.rsel;
    if (a === "comenca") { S.repSel = new Set(); S.plegats.delete("anteriors"); }
    else if (a === "surt") S.repSel = null;
    else if (a === "tots") visibles().forEach((p) => S.repSel.add(p));
    else if (a === "cap") S.repSel.clear();
    pintaLlistaFeines();
  }));
  $$(".act-xec", c).forEach((x) => (x.onclick = (ev) => {
    ev.stopPropagation();
    const p = JSON.parse(x.dataset.rep);
    if (x.checked) S.repSel.add(p); else S.repSel.delete(p);
    pintaLlistaFeines();
  }));
  $$("[data-rzip]", c).forEach((b) => (b.onclick = async () => {
    const r = await api().reports_zip([...S.repSel]);
    if (!r || r.error) return toast(h(r ? r.error : "No s'ha pogut fer el .zip"), "err");
    S.repSel = null; pintaLlistaFeines();
    toast(`${r.n === 1 ? "1 report desat" : `${r.n} reports desats`} a <b>${h(r.path.split(/[\\/]/).pop())}</b> (carpeta Baixades).<br><small>Clica per veure'l a la carpeta i arrossega'l al xat amb Claude.</small>`, "ok", () => api().mostra(r.path));
  }));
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
      ${R.estat === "corrent" ? `<button class="btn" id="a-report-ara" title="Desa el report del que ha fet fins ara, sense aturar-la (per enviar-lo a Claude)">${ico("reports")}Report fins ara</button>` : ""}
      ${botonsFeina(R, true)}</div>
    ${R.estat === "en_cua" ? `<div class="info-caixa">Espera torn: començarà sola quan acabi el que hi ha en marxa (només en pot anar una alhora, per Soulseek). Amb <b>Passar davant</b> serà la següent.</div>` : ""}
    ${R.estat === "pausada" ? `<div class="info-caixa">En pausa: no començarà sola. Amb <b>Reprendre</b> passa davant de tot (i si no hi ha res en marxa, comença ara). Només farà el que faltava.</div>` : ""}
    ${e.pausada_com ? `<div class="info-caixa mb">L'has posada en pausa: el que ja s'havia fet es queda, i el que faltava és a la cua, en pausa.</div>` : ""}
    ${R.estat === "error" ? `<div class="avis-caixa mb">${h(e.error)}</div>` : ""}
    ${!["en_cua", "pausada"].includes(R.estat) ? `<details class="desplegable" ${acabada ? "" : "open"}><summary>Registre${acabada ? " (el que ha anat passant)" : ""}</summary><div class="consola mt" id="consola"></div></details>` : ""}</div>
    <div id="a-resultat" class="mt"></div>`;
  lligaBotonsFeina(d);
  $$("[data-obre-report]", d).forEach((b) => (b.onclick = () => api().obre(JSON.parse(b.dataset.obreReport))));
  const ra = $("#a-report-ara", d);
  if (ra) ra.onclick = async () => {
    ra.disabled = true;
    const r = await api().report_ara(R.id);
    ra.disabled = false;
    if (r.error) return toast(h(r.error), "err");
    S.reports = await api().reports();
    pintaLlistaFeines();
    toast(`Report desat: <b>${h(r.path.split(/[\\/]/).pop())}</b><br><small>La feina continua. El trobaràs a la llista de reports (Seleccionar → .zip). Clica per obrir-lo.</small>`, "ok", () => api().obre(r.path));
  };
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
/* Una seccio del resultat: totes iguals i totes es pleguen (es recorda quines). */
function seccio(clau, titol, n, cos, { extra = "", plegada = false, gira = false } = {}) {
  const k = "sec:" + clau;
  const plegat = S.plegats.has(k) || (plegada && !S.desplegats.has(k));
  return `<div class="targeta mt seccio ${plegat ? "plegat" : ""}"><div class="fila sec-cap" data-sec="${k}" data-sec-def="${plegada ? 1 : 0}">
      <span class="act-fletxa">${plegat ? "▸" : "▾"}</span>${gira ? `<div class="vinil petit gira"><span></span></div>` : ""}<h2>${titol}${n != null ? ` <span class="sec-n">${num(n)}</span>` : ""}</h2><span class="espai"></span>${extra}</div>
    ${plegat ? "" : `<div class="sec-cos">${cos}</div>`}</div>`;
}
S.desplegats = new Set();
function lligaSeccions(arrel) {
  $$("[data-sec]", arrel).forEach((x) => (x.onclick = (ev) => {
    if (ev.target.closest("button")) return;
    const k = x.dataset.sec;
    if (x.dataset.secDef === "1") { S.desplegats.has(k) ? S.desplegats.delete(k) : S.desplegats.add(k); }
    else plega(k);
    pintaDetallFeina();
  }));
}
function pintaResultat(e) {
  const r = e.resultat, d = $("#a-resultat");
  if (!r || !d) return;
  const minim = S.ini.config.qualitat.khz_minim;
  if (e.tipus === "al_dia" && !r.demanades) {       // encara mira les llistes
    const ll = r.llistes || [];
    d.innerHTML = `<div class="targeta"><h2>Mirant què et falta</h2><table class="taula"><tbody>${ll.map((l) => `<tr><td>${h(l.nom)}</td><td class="suau petit">${l.error ? `<span class="etiqueta err" title="${h(l.error)}">no l'he pogut llegir</span>` : `${num(l.tens)} de ${num(l.total)}`}</td></tr>`).join("")}</tbody></table></div>`;
  } else if (["baixar", "remixos", "al_dia", "festa_passa"].includes(e.tipus)) {
    const enMarxa = e.estat === "corrent";
    // les que ja has triat de "Per triar" passen a les baixades
    const triades = (r.per_triar || []).map((g) => S.tgTriades.get(g.grup)).filter(Boolean);
    const fets = [...(r.fets || []), ...triades];
    const fallats = r.fallats || r.sense || [];
    const perTriar = (r.per_triar || []).filter((g) => !S.tgFets.has(g.grup) && g.opcions && g.opcions.length);
    // el que encara falta: les que es van demanar menys les que ja han sortit
    const fetes = new Set([...fets, ...fallats].map((t) => t.clau).filter(Boolean));
    const falta = (r.demanades || (e.params && e.params.tracks) || []).filter((t) => !fetes.has(t.clau));
    const rebutjats = r.rebutjats || [];
    const passades = r.passades || [], jaHiSon = r.ja_hi_son || [];       // despres d'una festa
    d.innerHTML =
      (e.tipus === "festa_passa" ? seccio("passades", `Passades a ${h(S.ini.noms.noves)}`, passades.length,
        passades.length ? `<p class="apagat petit">Ja tenien prou qualitat.</p><table class="taula"><tbody>${passades.map((x) => `<tr><td>${canco({ title: x.titol, artists: [x.artista] })}</td><td>${khzBarra(x.khz, minim, x.path)}</td><td class="acc">${botonsFitxer(x.path, { track: { artista: x.artista, titol: x.titol } })}</td></tr>`).join("")}</tbody></table>`
          : `<p class="suau">${enMarxa ? "Encara cap. Primer miro la qualitat de cadascuna." : "Cap."}</p>`) +
        (jaHiSon.length ? seccio("jahison", "Ja les tenies fora de la festa", jaHiSon.length, `<p class="apagat petit">No les he tocat: les de la festa segueixen a la seva carpeta.</p><table class="taula"><tbody>${jaHiSon.map((x) => `<tr><td>${h(x.nom)}</td><td class="acc">${botonsFitxer(x.path)}</td></tr>`).join("")}</tbody></table>`, { plegada: true }) : "") : "") +
      (e.tipus === "festa_passa" && !(r.demanades || []).length ? "" :
      seccio("baixades", `${e.tipus === "festa_passa" ? "Baixades amb més qualitat" : "Baixades"}${enMarxa ? " fins ara" : ""}`, fets.length,
        fets.length ? `<p class="apagat petit">Han passat el control de qualitat (bitrate i tall de freqüències) i són a ${h(e.tipus === "remixos" ? S.ini.noms.noves + " › " + S.ini.noms.remixos : S.ini.noms.noves)}, etiquetades.</p>
          <table class="taula"><tbody>${fets.map((t) => `<tr><td>${t.title ? canco(t, t.grup ? ` <span class="etiqueta lila">triada</span>` : t.avis ? ` <span class="etiqueta avis" title="No dura el mateix que la d'Spotify: potser és l'Extended o una altra versió. Escolta-la.">${h(t.avis)}</span>` : "") : h(t.nom)}</td><td>${khzBarra(t.khz, minim, t.path)}</td><td class="acc">${t.path ? botonsFitxer(t.path, { track: t.title ? t : null }) : t.title ? botoSpotify(t) : ""}</td></tr>`).join("")}</tbody></table>`
          : `<p class="suau">${enMarxa ? "Encara cap. Van sortint a mesura que es baixen." : "Cap."}</p>`)) +
      ((r.per_triar || []).length ? seccio("pertriar", "Per triar", perTriar.length, `<div id="a-tg"></div>`,
        { extra: perTriar.some((g) => g.tipus === "baixar" && g.opcions[0].semblanca === "alta" && !g.opcions[0].fluixa) ? `<button class="btn petit" id="a-tg-clares">${ico("check")}Triar les clares</button>` : "" }) : "") +
      (rebutjats.length ? seccio("rebutjades", "Descartades pel control de qualitat", rebutjats.length,
        `<p class="apagat petit">Fitxers que s'havien baixat però <b>no eren bons</b>: tallats per sota de ${minim} kHz (mp3 de menys qualitat «inflats» a 320), de menys kbps, duplicats d'una que ja tenies, o que no he sabut de quina cançó eren. Quan és per qualitat, busco la cançó a una altra font.</p>
          <p class="suau petit">Provo <b>una altra font</b> de la mateixa cançó (sense tornar a la que ha fallat) i, si cap no arriba, noms més senzills. Si tampoc en surt cap de bona, <b>les millors surten a Per triar</b> amb l'etiqueta «menys qualitat», per si la vols igualment. Les altres s'esborren.</p>
          <table class="taula"><tbody>${rebutjats.map((x) => `<tr><td>${h(x.canco || x.nom)}${x.canco ? `<div class="suau petit">${h(x.nom)}</div>` : ""}</td><td class="suau petit">${h(x.motiu)}</td><td class="petit">${x.despres ? `<span class="${x.ok ? "ok" : "suau"}">${x.ok ? "✓ " : "→ "}${h(x.despres)}</span>` : ""}</td></tr>`).join("")}</tbody></table>`, { plegada: true }) : "") +
      (e.tipus === "festa_passa" && !(r.demanades || []).length ? "" : enMarxa
        ? seccio("perbaixar", "Per baixar", r.pendents != null ? r.pendents : falta.length,
          `<p class="apagat petit">Les vaig buscant. Les que surten passen a «Baixades» i ja les pots escoltar.</p>
            ${falta.length ? `<div class="per-baixar">${falta.slice(0, 300).map((t) => `<span class="pb">${t.cover_petita ? `<img src="${h(t.cover_petita)}" alt="">` : ""}<span><b>${h(t.title)}</b><small>${h((t.artists || []).join(", "))}</small></span></span>`).join("")}</div>` : ""}`, { gira: true })
        : seccio("notrobades", e.estat === "aturada" ? "No baixades" : "No trobades", fallats.length,
          fallats.length ? `<table class="taula"><tbody>${fallats.map((t, i) => `<tr><td>${t.title ? canco(t) : h(t.artista + " - " + t.titol)}</td><td class="acc">${t.title ? botoSpotify(t) : ""}${t.title ? `<button class="ico" title="Buscar-la tu mateix a Soulseek" data-ama="${i}">${ico("cerca")}</button>` : ""}</td></tr>`).join("")}</tbody></table>
            <p class="apagat petit">${e.tipus === "festa_passa" ? "Les de la festa segueixen a la seva carpeta: hi pots tornar més tard. " : ""}Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>` : `<p class="suau">Totes trobades!</p>`)) +
      ((r.gates || []).length ? seccio("gates", "Descàrrega gratuïta a SoundCloud (a mà)", r.gates.length,
        `<p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p><table class="taula"><tbody>${r.gates.map((g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`).join("")}</tbody></table>`) : "") +
      (fets.length + passades.length && !enMarxa ? `<div class="fila mt"><span class="espai"></span><button class="btn prim" onclick="mostra('noves')">${ico("moure")}Següent pas: revisar les noves</button></div>` : "");
    lligaSeccions(d);
    if ($("#a-tg", d)) {
      const repinta = () => pintaResultat(e);
      pintaPerTriar($("#a-tg", d), r.per_triar, { senseCap: true, enTriar: repinta });
      if ($("#a-tg-clares", d)) $("#a-tg-clares", d).onclick = (ev) => { ev.stopPropagation(); triaLesClares(r.per_triar, repinta); };
    }
    $$("[data-ama]", d).forEach((b) => (b.onclick = () => {
      const t = fallats[+b.dataset.ama];
      S.etiquetarCom = t; S.soulseekQ = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`; S.soulseek = null;
      mostra("cerca");
    }));
  } else if (e.tipus === "millors") {
    const G = (r.per_triar || []).filter((g) => !S.tgFets.has(g.grup) && g.opcions && g.opcions.length);
    const fetes = (r.per_triar || []).map((g) => S.tgTriades.get(g.grup)).filter(Boolean);
    const sense = r.sense || [];
    d.innerHTML =
      (fetes.length ? seccio("substituides", "Substituïdes", fetes.length, `<table class="taula"><tbody>${fetes.map((x) => `<tr><td>${h(x.nom)} <span class="etiqueta ok">triada</span></td><td>${khzBarra(x.khz, minim, x.path)}</td><td class="acc">${botonsFitxer(x.path)}</td></tr>`).join("")}</tbody></table>
        <p class="apagat petit">La que tenies és a la paperera de Windows (si era un remix i has triat «Tots dos», no).</p>`) : "") +
      seccio("pertriar", "Per triar", G.length, G.length ? `<div id="a-tg"></div>` : `<p class="suau">${e.estat === "corrent" ? "Encara busco..." : "No en queda cap per triar."}</p>`, { gira: e.estat === "corrent" }) +
      seccio("sense", "Sense opcions", sense.length, sense.length ? `<table class="taula"><tbody>${sense.map((x) => `<tr><td>${h(x.nom)}</td><td class="suau petit">${h(x.motiu)}</td><td class="acc">${botonsFitxer(x.path, { rebusca: false })}</td></tr>`).join("")}</tbody></table>
        <p class="apagat petit">Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>` : `<p class="suau">De totes n'he trobat alguna.</p>`, { plegada: true });
    lligaSeccions(d);
    if ($("#a-tg", d)) pintaPerTriar($("#a-tg", d), r.per_triar, { senseCap: true, enTriar: () => pintaResultat(e) });
  }
  else if (e.tipus === "diagnostic") d.innerHTML = taulaDiagnostic(r);
  else if (e.tipus === "duplicats_aplica") d.innerHTML = `<div class="targeta"><h2>${r.moguts} còpies a la paperera de Windows</h2><p class="suau">Si en vols recuperar alguna, és a la paperera.</p></div>`;
  else if (e.tipus === "moure") d.innerHTML = `<div class="targeta"><h2>${r.moguts} cançons a la col·lecció</h2>${r.rekordbox ? `<p class="suau">rekordbox.xml actualitzat: <span class="mono">${h(r.rekordbox)}</span></p>` : ""}</div>`;
}

/* ------------------------------------------------------------------ PER TRIAR (estandard)
   Quan una cerca no es segura (una canco que no surt amb el nom exacte, un remix),
   el programa baixa fins a 3 opcions diferents i aqui en tries una: aquella va al
   seu lloc i les altres s'esborren. Tambe pots dir "cap d'aquestes". */
S.tgFets = new Set();
S.tgTriades = new Map();      // grup -> la canco ja posada al seu lloc (surt a "Baixades")
const LLETRES = "ABCDEFGHIJKLMNOP";
const SEMBLA = { alta: ["ok", "sembla la mateixa"], mitjana: ["avis", "potser"], baixa: ["err", "dubtosa"] };
function pintaPerTriar(c, grups, { senseCap = false, enTriar = null } = {}) {
  const G = (grups || []).filter((g) => !S.tgFets.has(g.grup) && g.opcions && g.opcions.length);
  if (!G.length) { c.innerHTML = `${senseCap ? "" : "<h2>Per triar</h2>"}<p class="suau">Ja les has triades totes.</p>`; return; }
  const minim = S.ini.config.qualitat.khz_minim;
  const clares = G.filter((g) => g.tipus === "baixar" && g.opcions[0].semblanca === "alta" && !g.opcions[0].fluixa);
  const despres = () => (enTriar ? enTriar() : pintaPerTriar(c, grups));
  c.innerHTML = `${senseCap ? "" : `<div class="fila mb"><h2 style="margin:0">Per triar (${G.length})</h2><span class="espai"></span>
      ${clares.length ? `<button class="btn" data-tg-clares title="De les cançons on la primera opció sembla la mateixa, tria aquesta">${ico("check")}Triar les clares (${clares.length})</button>` : ""}</div>`}
    <p class="suau petit">De cadascuna t'he baixat fins a ${G[0].opcions.length > 1 ? "3" : "unes quantes"} opcions diferents. Escolta-les (també a Spotify) i tria la bona: aquella va al seu lloc i les altres s'esborren.</p>
    ${G.map((g, gi) => {
      const o = g.objectiu || {};
      const millor = g.tipus === "millor";
      const cap = g.tipus === "remix"
        ? `<div class="tg-que"><span class="etiqueta lila">${o.canvia ? "un altre remix de" : "remix de"}</span> <b>${h(o.titol)}</b> <span class="suau">· ${h(o.artista)}${o.canvia ? ` · ara tens: ${h(o.nom)}` : ""}</span></div>`
        : millor ? `<div class="tg-que"><span class="etiqueta">la teva</span> <b>${h(o.titol || o.nom)}</b> <span class="suau">· ${h(o.artista)}${o.br ? ` · ${o.br} kbps` : ""}</span></div>${khzBarra(o.khz, minim, o.path)}`
        : `<div class="tg-que">${canco(o)}</div>`;
      return `<div class="tg-grup"><div class="fila tg-cap">${cap}<span class="espai"></span>${(g.tipus === "remix" || millor) && o.path ? botonsFitxer(o.path, { rebusca: false, mp3tag: false, carpeta: false, espectre: millor, track: millor ? { artista: o.artista, titol: o.titol } : null, spotify: millor }) : ""}
          <button class="btn petit" data-tg-cap="${gi}" title="${millor || o.canvia ? "Cap d'aquestes: em quedo la meva (les opcions s'esborren)" : "Cap d'aquestes: s'esborren totes"}">${ico("x")}${millor || o.canvia ? "Em quedo la meva" : "Cap"}</button></div>
        ${g.opcions.map((x, oi) => `<div class="fila tg-op"><span class="tg-lletra">${LLETRES[oi] || oi + 1}</span>
          <span class="tg-cov">${cover(x.tag_caratula, 40)}</span>
          <div class="tg-nom">${x.tag_titol ? `<b>${h(x.tag_titol)}<span class="tg-art"> · ${h(x.tag_artista || "sense artista")}</span></b><small>${h(x.nom_original)}</small>` : `<b>${h(x.nom_original)}</b><small class="apagat">el fitxer no porta títol ni artista</small>`}<small>cerca: «${h(x.cerca)}» · ${mmss(x.durada)}${g.tipus !== "remix" && o.dur ? ` (${millor ? "la teva" : "Spotify"} ${mmss(o.dur)})` : ""}${x.br ? ` · ${x.br} kbps` : ""}${x.usuari ? " · " + h(x.usuari) : ""}</small></div>
          <div class="tg-ctl">${millor ? `<span class="etiqueta ${x.millor ? "ok" : ""}">${x.millor ? "millor" : "semblant"}</span>` : ""}
          ${x.fluixa ? `<span class="etiqueta avis" title="No arriba al mínim de qualitat que demanes (${minim} kHz i ${S.ini.config.qualitat.kbps_minim} kbps), però no n'he trobat cap de millor. Si la vols igualment, tria-la: més endavant la pots millorar amb Tornar a buscar.">menys qualitat</span>` : ""}
          ${x.altra ? `<span class="etiqueta avis" title="${h(x.altra)}">una altra versió</span>` : x.semblanca ? `<span class="etiqueta ${(SEMBLA[x.semblanca] || SEMBLA.baixa)[0]}">${(SEMBLA[x.semblanca] || SEMBLA.baixa)[1]}</span>` : ""}
          ${khzBarra(x.khz, minim, x.path)}
          <span class="acc">${botonsFitxer(x.path, { track: g.tipus === "baixar" ? o : null, spotify: g.tipus === "baixar", rebusca: false, mp3tag: false, carpeta: false })}</span>
          ${o.canvia ? `<button class="btn petit" data-tg-si="${gi}:${oi}" data-dos="1" title="Aquesta va a Remixos i el que ja tens es queda">Tots dos</button>` : ""}
          <button class="btn prim petit" data-tg-si="${gi}:${oi}" title="Aquesta: ${o.canvia ? "a Remixos, i el que tens a la paperera de Windows" : g.tipus === "remix" ? "a Remixos" : millor ? "al lloc de la teva, amb les teves etiquetes (la teva a la paperera)" : "etiquetar-la i a 1 Noves"}; les altres s'esborren">${ico("check")}Aquesta</button></div></div>`).join("")}</div>`;
    }).join("")}`;
  $$("[data-tg-si]", c).forEach((b) => (b.onclick = async () => {
    const [gi, oi] = b.dataset.tgSi.split(":").map(Number);
    b.disabled = true;
    const r = await triaOpcio(G[gi], G[gi].opcions[oi], !!b.dataset.dos);
    if (r) {
      if (r.ja_hi_era) toast(`Ja la tenies a ${h(S.ini.noms.noves)} (igual o millor). Les opcions, esborrades.`, "ok");
      else toast(r.canviat ? `A ${h(S.ini.noms.remixos)}. El d'abans és a la paperera de Windows i no el tornaré a baixar.` : G[gi].tipus === "remix" ? `A ${h(S.ini.noms.remixos)}. Les altres, esborrades.` : G[gi].tipus === "millor" ? "Substituïda, amb les teves etiquetes. La teva és a la paperera de Windows." : `A ${h(S.ini.noms.noves)}, etiquetada amb les dades d'Spotify.`, "ok");
      S.tauler = null; despres();
    }
    else b.disabled = false;
  }));
  $$("[data-tg-cap]", c).forEach((b) => (b.onclick = async () => {
    const g = G[+b.dataset.tgCap];
    deixaAnar(g.opcions.map((x) => x.path));
    await api().descarta_opcions(g.opcions.map((x) => x.path));
    S.tgFets.add(g.grup);
    despres();
  }));
  if ($("[data-tg-clares]", c)) $("[data-tg-clares]", c).onclick = () => triaLesClares(grups, despres);
}
// Aquesta es la bona: al seu lloc (si sona, primer es para: si no, Windows no la deixa moure)
async function triaOpcio(g, x, conserva = false) {
  deixaAnar([...g.opcions.map((y) => y.path), ...(g.tipus === "millor" || g.objectiu.canvia ? [g.objectiu.path] : [])]);
  const e = await feina("tria_opcio", { path: x.path, conserva, _titol: g.tipus === "millor" ? "Substituint per l'opció triada" : "Posant al seu lloc l'opció triada" });
  if (!teResultat(e)) return false;
  S.tgFets.add(g.grup);
  const fet = (e.resultat.fets || [])[0];
  if (fet) S.tgTriades.set(g.grup, fet);
  if (fet && fet.canviat) {                        // un remix per un altre: el d'abans ja no hi es
    if (S.qualitat) S.qualitat.cancons = S.qualitat.cancons.filter((c) => c.path !== fet.de);
    S.qualTriades.delete(fet.de); S.moureTriades.delete(fet.de); S.moure = null; S.nov = null;
  }
  if (fet && fet.substituida && S.qualitat) {     // a Qualitat, la canco passa a tenir els kHz nous
    S.qualitat.cancons = S.qualitat.cancons.map((c) => (c.path === fet.de ? { ...c, path: fet.path, khz: fet.khz, dubtosa: fet.khz != null && fet.khz < S.ini.config.qualitat.khz_minim } : c));
    S.qualTriades.delete(fet.de);
  }
  return fet || true;
}
async function triaLesClares(grups, despres) {
  const clares = (grups || []).filter((g) => !S.tgFets.has(g.grup) && g.tipus === "baixar" && g.opcions && g.opcions.length && g.opcions[0].semblanca === "alta" && !g.opcions[0].fluixa);
  let n = 0;
  for (const g of clares) if (await triaOpcio(g, g.opcions[0])) n++;
  toast(`${n} triades i a ${h(S.ini.noms.noves)}.`, "ok");
  S.tauler = null;
  despres();
}
async function obrePerTriar() {
  const G = await api().per_triar();
  const m = modal(`<div class="fila mb"><span class="espai"></span><button class="ico" onclick="tancaModal()">${ico("x")}</button></div><div id="m-tg"></div>`, { ample: true, classe: "alternatives per-conf" });
  pintaPerTriar($("#m-tg", m), G);
}
