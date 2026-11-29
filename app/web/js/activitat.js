/* Musica - activitat.js
   Activitat: a l'esquerra totes les feines (la que corre, la cua i les anteriors),
   sempre al mateix lloc; a la dreta, en gran, la que tries. */
"use strict";

const ESTAT_TXT = { corrent: "En marxa", en_cua: "A la cua", fet: "Fet", error: "Error", aturada: "Aturat" };
const ESTAT_CLS = { corrent: "lila", en_cua: "avis", fet: "ok", error: "err", aturada: "avis" };

/* ================================================================== ACTIVITAT */
VISTES.activitat = () => {
  vista().innerHTML = capEina("Activitat", "El que fa el programa ara mateix, el que espera torn i el que ha fet.", "", `<button class="btn" onclick="mostra('reports')">${ico("reports")}Reports</button>`) +
    `<div class="act-graella"><div class="targeta act-llista" id="act-llista"></div><div id="act-detall"></div></div>`;
  if (!S.actSel || !S.feines[S.actSel]) S.actSel = (S.feinaAct && S.feinaAct.id) || S.ordreFeines[0] || null;
  pintaLlistaFeines();
  pintaDetallFeina();
};
function pintaLlistaFeines() {
  const c = $("#act-llista");
  if (!c) return;
  const tots = S.ordreFeines.map((id) => S.feines[id]).filter(Boolean);
  const ara = tots.filter((R) => R.estat === "corrent"), cua = tots.filter((R) => R.estat === "en_cua").reverse(), abans = tots.filter((R) => !["corrent", "en_cua"].includes(R.estat));
  const fila = (R) => {
    const e = R.e || {};
    const pct = R.estat === "corrent" && e.total ? ` · ${Math.round((100 * e.fet) / e.total)}%` : "";
    return `<a class="act-item ${S.actSel === R.id ? "on" : ""}" data-sel="${h(R.id)}"><span class="act-punt ${ESTAT_CLS[R.estat] || ""}"></span>
      <span class="act-txt"><b>${h(R.titol)}</b><small>${ESTAT_TXT[R.estat] || R.estat}${pct}${e.segons && R.estat !== "en_cua" ? " · " + mmss(e.segons) : ""}</small></span>
      ${R.estat === "en_cua" ? `<button class="ico petit" title="Treure-la de la cua" data-cancel="${h(R.id)}">${ico("x")}</button>` : ""}</a>`;
  };
  const grup = (t, llista, extra = "") => llista.length ? `<div class="act-grup"><div class="fila"><span class="act-sep">${t}</span><span class="espai"></span>${extra}</div>${llista.map(fila).join("")}</div>` : "";
  c.innerHTML = tots.length ? grup("Ara", ara) + grup(`A la cua (${cua.length})`, cua, cua.length > 1 ? `<button class="btn petit" data-buida>Buidar</button>` : "") + grup("Anteriors", abans)
    : `<p class="suau petit" style="margin:4px">Encara no has fet res en aquesta sessió. Els reports de les feines d'altres dies són a <a href="#" onclick="mostra('reports');return false">Reports</a>.</p>`;
  $$("[data-sel]", c).forEach((a) => (a.onclick = () => { S.actSel = a.dataset.sel; pintaLlistaFeines(); pintaDetallFeina(); }));
  $$("[data-cancel]", c).forEach((b) => (b.onclick = (ev) => { ev.stopPropagation(); api().atura(b.dataset.cancel); }));
  $$("[data-buida]", c).forEach((b) => (b.onclick = () => api().buida_cua()));
}
function pintaDetallFeina() {
  const d = $("#act-detall");
  if (!d) return;
  const R = S.feines[S.actSel];
  if (!R) { d.innerHTML = `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Ara mateix no hi ha res en marxa.</div>`; return; }
  const e = R.e || {};
  const acabada = !["corrent", "en_cua"].includes(R.estat);
  d.innerHTML = `<div class="targeta"><div class="fila mb"><div class="vinil petit ${R.estat === "corrent" ? "gira" : ""}"><span></span></div><div><b>${h(R.titol)}</b><div class="suau petit" id="a-estat">${ESTAT_TXT[R.estat] || ""}</div></div><span class="espai"></span>
      ${e.report ? `<button class="btn" data-obre-report='${q(e.report)}'>${ico("reports")}Report</button>` : ""}
      ${R.estat === "corrent" ? `<button class="btn perill" data-atura="${h(R.id)}">${ico("atura")}Aturar</button>` : ""}
      ${R.estat === "en_cua" ? `<button class="btn" data-atura="${h(R.id)}">${ico("x")}Treure de la cua</button>` : ""}</div>
    ${R.estat === "en_cua" ? `<div class="info-caixa">Espera torn: començarà sola quan acabi el que hi ha en marxa (només en pot anar una alhora, per Soulseek).</div>` : ""}
    ${R.estat === "error" ? `<div class="avis-caixa mb">${h(e.error)}</div>` : ""}
    ${R.estat !== "en_cua" ? `<details class="desplegable" ${acabada ? "" : "open"}><summary>Registre${acabada ? " (el que ha anat passant)" : ""}</summary><div class="consola mt" id="consola"></div></details>` : ""}</div>
    <div id="a-resultat" class="mt"></div>`;
  $$("[data-atura]", d).forEach((b) => (b.onclick = async () => {
    if (R.estat === "corrent" && !(await confirma("Aturar", `Aturo «${h(R.titol)}»? El que ja s'ha fet es conserva.`, "Aturar"))) return;
    api().atura(b.dataset.atura);
  }));
  $$("[data-obre-report]", d).forEach((b) => (b.onclick = () => api().obre(JSON.parse(b.dataset.obreReport))));
  if (R.estat === "en_cua") return;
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
      ${(r.gates || []).length ? `<div class="targeta mt"><h2>Descàrrega gratuïta a SoundCloud (a mà)</h2><p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p><table class="taula"><tbody>${r.gates.map((g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`).join("")}</tbody></table></div>` : ""}
      ${(r.rebutjats || []).length ? `<details class="targeta mt desplegable"><summary>Rebutjades i esborrades (${r.rebutjats.length})</summary><table class="taula mt"><tbody>${r.rebutjats.map((x) => `<tr><td>${h(x.nom)}<div class="suau petit">${h(x.motiu)}</div></td></tr>`).join("")}</tbody></table></details>` : ""}
      ${fets.length && !enMarxa ? `<div class="fila mt"><span class="espai"></span><button class="btn prim" onclick="mostra('moure')">${ico("moure")}Següent pas: completar i moure</button></div>` : ""}`;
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
