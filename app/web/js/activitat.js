/* Musica - activitat.js
   Activitat: la feina en marxa, el resultat i les anteriors. */
"use strict";

/* ================================================================== ACTIVITAT */
VISTES.activitat = () => {
  const f = S.feinaAct;
  const darrera = S.historial.find((x) => f && x.id === f.id) || null;
  const altres = S.historial.filter((x) => !f || x.id !== f.id);
  const estatTxt = { fet: "Fet", error: "Error", aturada: "Aturat" };
  vista().innerHTML = capEina("Activitat", "El que està fent el programa ara mateix i el resultat de l'última feina.", "", `<button class="btn" onclick="mostra('reports')">${ico("reports")}Reports</button>`) +
    (f ? `<div class="targeta"><div class="fila mb"><div class="vinil petit ${darrera ? "" : "gira"}"><span></span></div><div><b>${h(f.titol)}</b><div class="suau petit" id="a-estat"></div></div><span class="espai"></span>
        ${darrera && darrera.report ? `<button class="btn fantasma" data-obre-report='${q(darrera.report)}'>${ico("reports")}Report</button>` : ""}
        ${darrera ? "" : `<button class="btn perill" onclick="api().atura('${f.id}')">Aturar</button>`}</div>
      ${darrera && darrera.estat === "error" ? `<div class="avis-caixa mb">${h(darrera.error)}</div>` : ""}
      <details class="desplegable" ${darrera ? "" : "open"}><summary>Registre${darrera ? " (el que ha anat passant)" : ""}</summary><div class="consola mt" id="consola"></div></details></div>
      <div id="a-resultat" class="mt"></div>` :
      `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Ara mateix no hi ha res en marxa.</div>`) +
    (altres.length ? `<div class="targeta mt"><h2>Feines anteriors</h2><table class="taula"><tbody>${altres.map((x, i) => `<tr><td><b>${h(x.titol)}</b></td><td><span class="etiqueta ${x.estat === "fet" ? "ok" : x.estat === "error" ? "err" : "avis"}">${estatTxt[x.estat] || x.estat}</span></td><td class="num apagat">${mmss(x.segons)}</td><td class="acc"><button class="btn fantasma petit" data-hist="${i}">Veure</button></td></tr>`).join("")}</tbody></table></div>` : "");
  if (f) pintaConsola(darrera ? darrera.logComplet : f.log, darrera);
  if (darrera) pintaResultat(darrera);
  else if (f && f.parcial && Object.keys(f.parcial).length) pintaResultat({ tipus: f.tipus, estat: "corrent", resultat: f.parcial });
  $$("[data-hist]").forEach((b) => (b.onclick = () => { S.feinaAct = altres[+b.dataset.hist]; mostra("activitat"); }));
  $$("[data-obre-report]").forEach((b) => (b.onclick = () => api().obre(JSON.parse(b.dataset.obreReport))));
};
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
    const dreta = enMarxa
      ? `<div class="targeta"><h2>${r.pendents != null ? `Per baixar (${r.pendents})` : "Buscant..."}</h2><div class="fila"><div class="vinil petit gira"><span></span></div><p class="suau" style="margin:0">Les vaig buscant. Les que surten apareixen aquí al costat a mesura que es baixen, i ja les pots escoltar.</p></div></div>`
      : null;
    d.innerHTML = `<div class="reixa c2">
      <div class="targeta"><h2>Baixades${enMarxa ? " fins ara" : ""} (${fets.length})</h2>${fets.length ? `<p class="apagat petit">Totes han passat el control de qualitat (bitrate i tall de freqüències). Les tallades s'han rebutjat i s'ha buscat una altra font.</p><table class="taula"><tbody>${fets.map((t) => `<tr><td>${t.title ? canco(t) : h(t.nom)}</td><td>${t.khz !== undefined ? khzBarra(t.khz, minim) : ""}</td><td class="acc">${t.title ? botoSpotify(t) : ""}${t.path ? botonsFitxer(t.path) : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap.</p>`}</div>
      ${dreta || `<div class="targeta"><h2>${e.estat === "aturada" ? "No baixades" : "No trobades"} (${fallats.length})</h2>${fallats.length ? `<table class="taula"><tbody>${fallats.map((t, i) => `<tr><td>${t.title ? canco(t) : h(t.artista + " - " + t.titol)}</td><td class="acc">${t.title ? botoSpotify(t) : ""}${t.title ? `<button class="btn fantasma petit" data-ama="${i}">${ico("cerca")}Buscar a mà</button>` : ""}</td></tr>`).join("")}</tbody></table>
        <p class="apagat petit">Sovint és qüestió d'hora: al vespre i el cap de setmana hi ha molta més gent connectada.</p>` : `<p class="suau">Totes trobades!</p>`}</div>`}</div>
      ${(r.gates || []).length ? `<div class="targeta mt"><h2>Descàrrega gratuïta a SoundCloud (a mà)</h2><p class="suau petit">L'artista la regala però demana seguir-lo abans. Fes-ho des del navegador:</p><table class="taula"><tbody>${r.gates.map((g) => `<tr><td><b>${h(g.title)}</b><div class="suau petit">${h(g.artists.join(", "))}${g.per ? " · per a " + h(g.per) : ""}</div></td><td class="acc"><button class="btn petit" data-url="${h(g.gate)}">${ico("link")}Obrir</button></td></tr>`).join("")}</tbody></table></div>` : ""}
      ${(r.rebutjats || []).length ? `<details class="targeta mt desplegable"><summary>Rebutjades (${r.rebutjats.length}) — són a ${h(S.ini.noms.rebutjats)}</summary><table class="taula mt"><tbody>${r.rebutjats.map((x) => `<tr><td>${h(x.nom)}<div class="suau petit">${h(x.motiu)}</div></td><td class="acc">${x.path ? botonsFitxer(x.path, { mp3tag: false }) : ""}</td></tr>`).join("")}</tbody></table></details>` : ""}
      ${fets.length && !enMarxa ? `<div class="fila mt"><span class="espai"></span><button class="btn prim" onclick="mostra('moure')">${ico("moure")}Següent pas: completar i moure</button></div>` : ""}`;
    $$("[data-ama]", d).forEach((b) => (b.onclick = () => {
      const t = fallats[+b.dataset.ama];
      S.etiquetarCom = t; S.soulseekQ = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`; S.soulseek = null;
      mostra("cerca");
    }));
  } else if (e.tipus === "millors") { d.innerHTML = resultatMillors(r); lligaMillors(r); }
  else if (e.tipus === "diagnostic") d.innerHTML = taulaDiagnostic(r);
  else if (e.tipus === "duplicats_aplica") d.innerHTML = `<div class="targeta"><h2>${r.moguts} còpies mogudes</h2><button class="btn" data-mostra='${q(r.carpeta)}'>${ico("carpeta")}Obrir</button></div>`;
  else if (e.tipus === "moure") d.innerHTML = `<div class="targeta"><h2>${r.moguts} cançons a la col·lecció</h2>${r.rekordbox ? `<p class="suau">rekordbox.xml actualitzat: <span class="mono">${h(r.rekordbox)}</span></p>` : ""}</div>`;
}
