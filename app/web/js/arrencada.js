/* Musica - arrencada.js
   Xips del menu, missatges d'altres instancies i arrencada. S'ha de carregar l'ULTIM. */
"use strict";

/* ------------------------------------------------------------------ xips i novetats */
function actualitzaXips() {
  $("#xip-config").hidden = !(S.ini.falta && S.ini.falta.length);
  const n = S.moure ? S.moure.files.filter((f) => f.lloc !== "coleccio" && !f.falta.length).length : S.tauler ? S.tauler.n_llestes : 0;
  $("#xip-moure").hidden = !n; $("#xip-moure").textContent = n;
}
async function bucleNovetats() {
  for (;;) {
    await dorm(1500);
    try {
      const n = await api().novetats();
      for (const m of n.missatges) if (m.tipus === "auto") { toast("Ha arribat l'hora de la baixada programada."); autoDesDeFinestra(); }
      const f = await api().feina_actual();
      const festa = !!(f && f.tipus === "festa" && f.estat === "corrent");
      $("#xip-festa").hidden = !festa;
    } catch (e) { /* la finestra s'està tancant */ }
  }
}
async function autoDesDeFinestra() {
  const cfg = S.ini.config;
  if (!cfg.llistes.seleccionades.length) return;
  const e = await feina("compara", { ids: cfg.llistes.seleccionades, _titol: "Baixada programada: mirant què falta" });
  if (!teResultat(e)) return;
  const tracks = e.resultat.llistes.flatMap((l) => l.falten.filter((t) => !t.ignorada && !t.repetida));
  if (!tracks.length) return toast("Baixada programada: no falta res.", "ok");
  await feina("baixar", { tracks, opcions: { soundcloud: cfg.programada.inclou_soundcloud }, _titol: `Baixada programada: ${tracks.length} cançons` });
}

/* ------------------------------------------------------------------ inici */
async function arrenca() {
  S.ini = await api().estat_inicial();
  const v = S.ini.versio;
  $("#versio").innerHTML = v.commit ? `Versió ${h(v.commit)} · ${h(v.data)}` : "";
  lligaReproductor();
  actualitzaXips();
  mostra("inici");
  if (S.ini.falta.includes("carpeta_musica") && !S.ini.importat) assistent();
  if (S.ini.feina && S.ini.feina.estat === "corrent") toast("Hi ha una feina en marxa: " + h(S.ini.feina.titol));
  bucleNovetats();
}

if (window.pywebview && window.pywebview.api) arrenca();
else window.addEventListener("pywebviewready", arrenca);
