/* Musica - reports.js
   Reports. */
"use strict";

/* ================================================================== REPORTS */
VISTES.reports = async () => {
  const rs = await api().reports();
  vista().innerHTML = capEina("Reports", "Cada feina deixa un report: el resum, què no s'ha trobat i per què, i el registre sencer.", "") +
    (rs.length ? `<div class="reports"><div class="targeta llista">${rs.map((r, i) => `<a data-i="${i}">${h(r.nom)}</a>`).join("")}</div><div class="targeta visor"><div class="fila mb"><span class="espai"></span><button class="btn fantasma" id="rp-obre">Obrir al Bloc de notes</button></div><div class="pre" id="rp-text"></div></div></div>` : `<div class="targeta buit-gran"><div class="vinil"><span></span></div>Encara no hi ha cap report.</div>`);
  const obre = async (i) => {
    $$(".reports .llista a").forEach((a) => a.classList.toggle("actiu", +a.dataset.i === i));
    $("#rp-text").textContent = await api().llegeix_report(rs[i].path);
    $("#rp-obre").onclick = () => api().obre(rs[i].path);
  };
  $$(".reports .llista a").forEach((a) => (a.onclick = () => obre(+a.dataset.i)));
  if (rs.length) obre(0);
};
