/* Musica - activitat.js
   Activitat: a l'esquerra totes les feines (la que corre, la cua i les anteriors),
   sempre al mateix lloc; a la dreta, la que tries: capcalera amb el progres i
   pestanyes (Baixades, Per baixar, No trobades... i el Registre). */
"use strict";

const hora = (d) => (d ? d.toLocaleTimeString("ca-ES", { hour: "2-digit", minute: "2-digit" }) : "");

/* ================================================================== ACTIVITAT */
VISTES.activitat = () => {
  vista().classList.add("plena");
  vista().innerHTML = capEina("Activitat", "El que fa el programa ara, el que espera torn (Soulseek, d'una en una) i el que ja ha fet.", "", `<button class="btn" onclick="mostra('reports')">${ico("reports")}Reports</button>`) +
    `<div class="act-g"><nav class="act-ll" id="act-llista" aria-label="Feines"></nav><section class="act-d" id="act-detall"></section></div>`;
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
    const pct = R.estat === "corrent" && e.total ? Math.round((100 * e.fet) / e.total) : null;
    const linia = R.estat === "corrent"
      ? `<span class="barra ${pct == null ? "indet" : ""}"><i style="width:${pct || 0}%"></i></span><span class="num">${e.total ? `${num(e.fet)} de ${num(e.total)}` : ""}${e.segons ? " · " + mmss(e.segons) : ""}</span>`
      : R.estat === "en_cua" ? `<span>Espera torn</span><span class="espai"></span><button class="ico petit" title="Treure-la de la cua" data-cancel="${h(R.id)}">${ico("x")}</button>`
      : `<span>${e.segons ? mmss(e.segons) + " · " : ""}${hora(R.hora)}</span>`;
    return `<a class="act-item ${S.actSel === R.id ? "on" : ""}" data-sel="${h(R.id)}"><b>${h(R.titol)}</b>${estatXip(R.estat, pct != null ? pct + "%" : null)}<small>${linia}</small></a>`;
  };
  const grup = (t, llista, extra = "") => llista.length ? `<div class="act-sep">${t}<span class="espai"></span>${extra}</div>${llista.map(fila).join("")}` : "";
  c.innerHTML = tots.length ? grup("Ara", ara) + grup(`A la cua · ${cua.length}`, cua, cua.length > 1 ? `<button class="btn fantasma petit" data-buida>Buidar</button>` : "") + grup("Abans", abans)
    : `<p class="suau petit" style="margin:8px">Encara no has fet res en aquesta sessió. Els reports de les feines d'altres dies són a <a href="#" onclick="mostra('reports');return false">Reports</a>.</p>`;
  $$("[data-sel]", c).forEach((a) => (a.onclick = () => { S.actSel = a.dataset.sel; S.actTria = null; pintaLlistaFeines(); pintaDetallFeina(); }));
  $$("[data-cancel]", c).forEach((b) => (b.onclick = (ev) => { ev.stopPropagation(); api().atura(b.dataset.cancel); }));
  $$("[data-buida]", c).forEach((b) => (b.onclick = () => api().buida_cua()));
}
function pintaDetallFeina() {
  const d = $("#act-detall");
  if (!d) return;
  const R = S.feines[S.actSel];
  if (!R) { d.innerHTML = `<div class="buit-gran"><div class="vinil"><span></span></div>Ara mateix no hi ha res en marxa.</div>`; return; }
  const e = R.e || {};
  const acabada = !["corrent", "en_cua"].includes(R.estat);
  d.innerHTML = `<div class="act-d-cap">
      <div class="fila"><div class="vinil mitja ${R.estat === "corrent" ? "gira" : ""}"><span></span></div><div class="act-d-tit"><b>${h(R.titol)}</b><span class="suau petit" id="a-estat">${ESTAT_TXT[R.estat] || ""}</span></div>
        <span id="a-xip">${estatXip(R.estat)}</span><span class="espai"></span>
        ${e.report ? `<button class="btn" data-obre-report='${q(e.report)}'>${ico("reports")}Report</button>` : ""}
        ${R.estat === "corrent" ? `<button class="btn perill" data-atura="${h(R.id)}">${ico("atura")}Aturar</button>` : ""}
        ${R.estat === "en_cua" ? `<button class="btn" data-atura="${h(R.id)}">${ico("x")}Treure de la cua</button>` : ""}</div>
      ${R.estat === "corrent" ? `<div class="barra gran" id="a-barra-p"><i id="a-barra"></i></div>` : ""}
      ${R.estat === "en_cua" ? `<div class="avis-b info">${ico("rellotge")}<span class="txt">Espera torn: començarà sola quan acabi el que hi ha en marxa (només en pot anar una alhora, per Soulseek).</span></div>` : ""}
      ${R.estat === "error" ? `<div class="avis-b err">${ico("alerta")}<span class="txt">${h(e.error)}</span></div>` : ""}
    </div>
    ${R.estat !== "en_cua" ? `<div class="tabs" id="a-tabs" role="tablist"></div><div class="act-cos" id="a-cos"><div id="a-resultat"></div><div id="a-registre" hidden><div class="consola" id="consola"></div></div></div>
      <div class="barra-accio" id="a-peu" hidden></div>` : ""}`;
  $$("[data-atura]", d).forEach((b) => (b.onclick = async () => {
    if (R.estat === "corrent" && !(await confirma("Aturar", `Aturo «${h(R.titol)}»? El que ja s'ha fet es conserva.`, "Aturar"))) return;
    api().atura(b.dataset.atura);
  }));
  $$("[data-obre-report]", d).forEach((b) => (b.onclick = () => api().obre(JSON.parse(b.dataset.obreReport))));
  if (R.estat === "en_cua") return;
  pintaPestanyes([]);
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
  if (!e || !$("#a-estat")) return;
  if (e.estat === "corrent") {
    const resta = e.total && e.fet && e.segons ? (e.segons / e.fet) * (e.total - e.fet) : null;
    $("#a-estat").textContent = `${e.total ? `${num(e.fet)} de ${num(e.total)} · ` : ""}${mmss(e.segons)}${resta ? ` · queden ~${Math.max(1, Math.round(resta / 60))} min` : ""} · aturar conserva el que ja s'ha fet`;
    const b = $("#a-barra-p");
    if (b) { b.classList.toggle("indet", !e.total); if (e.total) $("#a-barra").style.width = Math.min(100, (100 * e.fet) / e.total) + "%"; }
  } else {
    $("#a-estat").textContent = ({ fet: "Acabat", error: "Error", aturada: "Aturat" }[e.estat] || "") + " · " + mmss(e.segons);
    if ($("#a-xip")) $("#a-xip").innerHTML = estatXip(e.estat);
  }
}

/* Pestanyes: les seccions del resultat i el Registre (sempre l'ultima) */
function pintaPestanyes(seccions) {
  const t = $("#a-tabs");
  if (!t) return;
  // la que has triat tu; si no, la primera amb resultat; si no n'hi ha, el registre
  const ids = seccions.map((x) => x.id).concat("registre");
  S.actTab = ids.includes(S.actTria) ? S.actTria : seccions.length ? seccions[0].id : "registre";
  t.innerHTML = seccions.concat([{ id: "registre", nom: "Registre" }]).map((x) =>
    `<button role="tab" class="${S.actTab === x.id ? "on" : ""}" data-tab="${x.id}">${x.nom}${x.n != null ? `<em class="${x.cls || ""}">${num(x.n)}</em>` : ""}</button>`).join("");
  const sec = seccions.find((x) => x.id === S.actTab);
  $("#a-resultat").innerHTML = sec ? sec.html : "";
  $("#a-resultat").hidden = !sec;
  $("#a-registre").hidden = S.actTab !== "registre";
  if (S.actTab === "registre") { const c = $("#consola"); c.scrollTop = c.scrollHeight; }
  $$("[data-tab]", t).forEach((b) => (b.onclick = () => { S.actTria = b.dataset.tab; pintaPestanyes(seccions); if ($("#a-alts")) repintaAlternatives(); lligaSeccions(); }));
  S._seccions = seccions;
}
function lligaSeccions() { if (S._lligaSec) S._lligaSec(); }

function pintaResultat(e) {
  const r = e.resultat;
  if (!r || !$("#a-resultat")) return;
  const minim = S.ini.config.qualitat.khz_minim;
  const seccions = [];
  let peu = "";
  S._lligaSec = null;
  const taulaCancons = (llista, fila) => `<table class="taula"><tbody>${llista.map(fila).join("")}</tbody></table>`;
  if (e.tipus === "baixar" || e.tipus === "remixos") {
    const fets = r.fets || [];
    const fallats = r.fallats || r.sense || [];
    const enMarxa = e.estat === "corrent";
    // el que encara falta: les que es van demanar menys les que ja han sortit
    const fetes = new Set([...fets, ...fallats].map((t) => t.clau).filter(Boolean));
    const falta = e.tipus === "baixar" && e.params && e.params.tracks ? e.params.tracks.filter((t) => !fetes.has(t.clau)) : [];
    seccions.push({ id: "baixades", nom: "Baixades", n: fets.length, html: fets.length
      ? `<p class="apagat petit">Totes han passat el control de qualitat (bitrate i tall de freqüències). Les tallades s'han rebutjat i s'ha buscat una altra font.${enMarxa ? " Ja les pots escoltar." : ""}</p>` +
        taulaCancons(fets, (t) => `<tr><td>${t.title ? canco(t) : h(t.nom)}</td><td style="width:150px">${t.khz !== undefined ? khzBarra(t.khz, minim) : ""}</td><td class="acc">${t.path ? botonsFitxer(t.path, { track: t.title ? t : null }) : t.title ? botoSpotify(t) : ""}</td></tr>`)
      : `<div class="buit">${enMarxa ? `<div class="vinil gira"><span></span></div>Buscant la primera…` : "Cap."}</div>` });
    if (enMarxa && e.tipus === "baixar") seccions.push({ id: "perbaixar", nom: "Per baixar", n: r.pendents != null ? r.pendents : falta.length, html:
      `<p class="apagat petit">Les vaig buscant d'una en una. Quan una surt, passa a «Baixades».</p>` +
      (falta.length ? `<div class="per-baixar">${falta.slice(0, 300).map((t, i) => `<span class="pb ${i === 0 ? "ara" : ""}">${t.cover_petita ? `<img src="${h(t.cover_petita)}" alt="">` : ""}<span><b>${h(t.title)}</b><small>${h((t.artists || []).join(", "))}</small></span></span>`).join("")}</div>` : "") });
    if (!enMarxa) seccions.push({ id: "fallades", nom: e.estat === "aturada" ? "No baixades" : "No trobades", n: fallats.length, cls: fallats.length ? "err" : "", html: fallats.length
      ? taulaCancons(fallats, (t, i) => `<tr><td>${t.title ? canco(t) : h(t.artista + " - " + t.titol)}</td><td class="acc">${t.title ? botoSpotify(t) : ""}${t.title ? `<button class="ico" title="Buscar-la tu mateix a Soulseek" data-ama="${i}">${ico("cerca")}</button>` : ""}</td></tr>`) +
        `<p class="apagat petit">Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>`
      : `<div class="buit">${ico("check")}Totes trobades!</div>` });
    if ((r.gates || []).length) seccions.push({ id: "gates", nom: "SoundCloud a mà", n: r.gates.length, html:
      `<p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p>` +
      taulaCancons(r.gates, (g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`) });
    if ((r.rebutjats || []).length) seccions.push({ id: "rebutjades", nom: "Rebutjades", n: r.rebutjats.length, cls: "err", html:
      `<p class="apagat petit">No han passat el control de qualitat: s'han esborrat i s'ha buscat una altra font.</p>` +
      taulaCancons(r.rebutjats, (x) => `<tr><td>${h(x.nom)}<div class="suau petit">${h(x.motiu)}</div></td></tr>`) });
    if (fets.length && !enMarxa) peu = `<span class="compte"><b>${num(fets.length)}</b> noves a ${h(S.ini.noms.noves)}</span><span class="espai"></span><button class="btn prim gran" onclick="mostra('moure')">${ico("moure")}Següent pas: completar i moure</button>`;
    S._lligaSec = () => $$("[data-ama]", $("#a-resultat")).forEach((b) => (b.onclick = () => {
      const t = fallats[+b.dataset.ama];
      S.etiquetarCom = t; S.soulseekQ = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`; S.soulseek = null;
      mostra("cerca");
    }));
  } else if (e.tipus === "millors") seccions.push({ id: "alts", nom: "Alternatives", n: null, html: `<div id="a-alts"></div>` });
  else if (e.tipus === "diagnostic") seccions.push({ id: "diag", nom: "Diagnòstic", html: taulaDiagnostic(r) });
  else if (e.tipus === "duplicats_aplica") seccions.push({ id: "res", nom: "Resultat", html: `<h2>${r.moguts} còpies a la paperera de Windows</h2><p class="suau">Si en vols recuperar alguna, és a la paperera.</p>` });
  else if (e.tipus === "moure") seccions.push({ id: "res", nom: "Resultat", html: `<h2>${r.moguts} cançons a la col·lecció</h2>${r.rekordbox ? `<p class="suau">rekordbox.xml actualitzat: <span class="mono">${h(r.rekordbox)}</span></p>` : ""}` });
  pintaPestanyes(seccions);
  if (e.tipus === "millors") repintaAlternatives();
  lligaSeccions();
  const p = $("#a-peu");
  if (p) { p.innerHTML = peu; p.hidden = !peu; }
}
