/* Musica - etiquetes.js
   Etiquetes (proposar i aplicar). */
"use strict";

/* ================================================================== ETIQUETES */
VISTES.etiquetes = async () => {
  const bk = S.ini.backup;
  vista().innerHTML = capEina("Etiquetes", "Et proposo canvis (any, caràtula, títol i artista, treure brossa) i tu tries quins s'apliquen. <b>Àlbum (energia), gènere, BPM i tonalitat no es toquen mai.</b> L'energia i el gènere es posen a <b>Moure</b>.", "etiquetes",
    bk ? `<button class="btn" id="e-desfes" title="Còpia del ${h(bk.quan)}">Desfer l'últim (${bk.n} fitxers)</button>` : "") + `
    <div class="targeta fila mb">${selectorCarpeta("e-carpeta", S.etiqCarpeta || "noves")}
      <div class="pastilles" id="e-camps">${[["titol", "Títol i artista"], ["any", "Any"], ["caratula", "Caràtula"], ["brossa", "Treure brossa"]].map(([v, t]) => `<span class="pastilla ${(S.etiqCamps || ["any", "caratula", "brossa"]).includes(v) ? "on" : ""}" data-v="${v}">${t}</span>`).join("")}</div>
      <span class="espai"></span><button class="btn prim" id="e-proposa">${ico("etiqueta")}Proposar canvis</button></div>
    <div id="e-res"></div>`;
  $$("#e-camps .pastilla").forEach((p) => (p.onclick = () => p.classList.toggle("on")));
  if ($("#e-desfes")) $("#e-desfes").onclick = async () => {
    if (!(await confirma("Desfer l'últim etiquetatge", `Tornaré a posar els camps de text tal com eren el ${h(bk.quan)} (${bk.n} fitxers). Les caràtules no es poden desfer.`, "Desfer"))) return;
    const e = await feina("desfes", { _titol: "Desfent l'últim etiquetatge" });
    if (e && e.estat === "fet") toast(`${e.resultat.restaurats} fitxers restaurats.`, "ok");
  };
  $("#e-proposa").onclick = async () => {
    const camps = $$("#e-camps .pastilla.on").map((p) => p.dataset.v);
    if (!camps.length) return toast("Tria què vols repassar.", "avis");
    const c = await valorCarpeta("e-carpeta"); if (!c) return;
    S.etiqCarpeta = $("#e-carpeta").value; S.etiqCamps = camps;
    const e = await feina("etiquetar", { quina: c, camps, _titol: "Preparant canvis d'etiquetes" });
    if (e && e.estat === "fet") {
      S.etiq = e.resultat; S.etiqDec = {};
      S.etiq.propostes.forEach((p) => { S.etiqDec[p.path] = Object.fromEntries(Object.keys(p.canvis).map((k) => [k, true])); });
      if (S.vista === "etiquetes") pintaEtiquetes();
    }
  };
  if (S.etiq) pintaEtiquetes();
};
function pintaEtiquetes() {
  const P = S.etiq.propostes;
  const nCanvis = () => Object.values(S.etiqDec).reduce((a, d) => a + Object.values(d).filter(Boolean).length, 0);
  const img = (m, t) => `<figure>${m && m.src ? `<img src="${m.src}">` : `<div class="buit">cap</div>`}<figcaption>${t}${m && m.w ? ` · ${m.w}×${m.h} · ${m.kb} KB` : ""}</figcaption></figure>`;
  $("#e-res").innerHTML = `
    <div class="fila mb"><h2 style="margin:0">${P.length} fitxers amb canvis proposats</h2><span class="espai"></span>${botonsMarca("etiq")}</div>
    ${P.length ? P.map((p, i) => `<div class="targeta proposta"><div class="fila"><b>${h(p.nom)}</b><span class="espai"></span>${botonsFitxer(p.path)}</div>
      ${p.canvis.titol ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="titol" ${S.etiqDec[p.path].titol ? "checked" : ""}><span class="suau">Títol/artista</span><div class="de-a"><span class="vell">${h(p.canvis.titol.actual)}</span>→<span class="nou">${h(p.canvis.titol.proposat)}</span><span class="apagat petit">${h(p.canvis.titol.font)}</span></div></div>` : ""}
      ${p.canvis.any ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="any" ${S.etiqDec[p.path].any ? "checked" : ""}><span class="suau">Any</span><div class="de-a"><span class="vell">${h(p.canvis.any.actual || "(buit)")}</span>→<span class="nou">${h(p.canvis.any.proposat)}</span><span class="apagat petit">${h(p.canvis.any.font)}</span></div></div>` : ""}
      ${p.canvis.caratula ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="caratula" ${S.etiqDec[p.path].caratula ? "checked" : ""}><span class="suau">Caràtula</span><div class="caratules">${img(p.canvis.caratula.actual, "la teva")}<span class="suau">→</span>${img(p.canvis.caratula.proposat, "proposada")}</div></div>` : ""}
      ${p.canvis.brossa ? `<div class="canvi"><input type="checkbox" data-i="${i}" data-k="brossa" ${S.etiqDec[p.path].brossa ? "checked" : ""}><span class="suau">Brossa</span><div class="de-a"><span class="mono apagat">${h(p.canvis.brossa.camps.join(", "))}</span></div></div>` : ""}
    </div>`).join("") : `<div class="targeta suau">Res a proposar: tot està com toca.</div>`}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="e-n">${nCanvis()}</b> canvis marcats</span><span class="espai"></span><button class="btn prim gran" id="e-aplica">${ico("check")}Aplicar els marcats</button></div>`;
  $$("input[data-k]", $("#e-res")).forEach((x) => (x.onchange = () => { S.etiqDec[P[+x.dataset.i].path][x.dataset.k] = x.checked; $("#e-n").textContent = nCanvis(); }));
  $("[data-marca='etiq']").onclick = () => { P.forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = true))); pintaEtiquetes(); };
  $("[data-desmarca='etiq']").onclick = () => { P.forEach((p) => Object.keys(p.canvis).forEach((k) => (S.etiqDec[p.path][k] = false))); pintaEtiquetes(); };
  $("#e-aplica").onclick = async () => {
    const decisions = P.map((p) => ({ path: p.path, ...S.etiqDec[p.path] })).filter((d) => d.titol || d.any || d.caratula || d.brossa);
    if (!decisions.length) return toast("No hi ha cap canvi marcat.", "avis");
    const e = await feina("etiquetar_aplica", { feina_id: S.etiq.feina_id, decisions, _titol: "Aplicant etiquetes" });
    if (e && e.estat === "fet") { toast(`${e.resultat.fets.length} fitxers etiquetats.`, "ok"); S.etiq = null; S.ini = await api().estat_inicial(); mostra("etiquetes"); }
  };
}
