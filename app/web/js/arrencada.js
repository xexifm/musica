/* Musica - arrencada.js
   Xips del menu, missatges d'altres instancies i arrencada. S'ha de carregar l'ULTIM. */
"use strict";

/* ------------------------------------------------------------------ xips i novetats */
/* El menu diu que toca fer: el compte de cada pas al costat de la seva pantalla, i el primer
   pas pendent (el mateix que destaca Inici) amb el degradat. */
function actualitzaXips() {
  $("#xip-config").hidden = !(S.ini.falta && S.ini.falta.length);
  const P = pendentsCami();
  const posa = (id, n, toca) => { const x = $(id); x.hidden = !n; x.textContent = num(n); x.classList.toggle("toca", !!toca); };
  const nMoure = S.moure ? S.moure.files.filter((f) => f.lloc !== "coleccio" && !f.falta.length).length : S.tauler ? S.tauler.n_llestes : 0;
  posa("#xip-llistes", P.falten || 0, P.toca === 0);
  posa("#xip-qualitat", P.dubt, P.toca === 1);
  posa("#xip-moure", nMoure, P.toca === 2);
  $("#xip-llistes").title = "Cançons que et falten de les llistes"; $("#xip-qualitat").title = "Cançons de qualitat dubtosa"; $("#xip-moure").title = "Llestes per moure a la col·lecció";
  [1, 2, 3].forEach((i) => $("#sep-" + i).classList.toggle("toca", P.toca === i - 1));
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
  lligaWidget();
  actualitzaXips();
  mostra("inici");
  if (S.ini.falta.includes("carpeta_musica") && !S.ini.importat) assistent();
  if (S.ini.feina && S.ini.feina.estat === "corrent") toast("Hi ha una feina en marxa: " + h(S.ini.feina.titol));
  bucleNovetats();
  if ((S.ini.config.actualitzacions || {}).en_obrir !== false) setTimeout(miraActualitzacions, 4000);
}

/* En obrir: si hi ha una versio nova a GitHub, pregunta si s'instal.la (es tria a Configuracio > Programa). */
async function miraActualitzacions() {
  const r = await api().comprova_actualitzacio();
  if (!r || !r.pendents) return;
  const canvis = await api().novetats_versio();
  const n = r.pendents;
  const m = modal(`<h2>Hi ha una versió nova</h2><p class="suau">${n === 1 ? "Hi ha 1 canvi nou" : `Hi ha ${n} canvis nous`} a GitHub:</p>
    ${canvis.length ? `<ul class="canvis-nous">${canvis.map((x) => `<li>${h(x)}</li>`).join("")}</ul>` : ""}
    <p class="apagat petit">Tancaré la finestra, baixaré la versió nova i el tornaré a obrir. La teva configuració no es toca.${S.feinaAct && S.feinaAct.estat === "corrent" ? " <b>Ara hi ha una feina en marxa:</b> et preguntaré si l'aturo (el que ja s'ha fet es queda)." : ""}</p>
    <div class="fila dreta mt2"><button class="btn fantasma" id="ac-no">Més tard</button><button class="btn prim" id="ac-si">${ico("refresca")}Actualitzar ara</button></div>`, { tanca: true });
  $("#ac-no", m).onclick = tancaModal;
  $("#ac-si", m).onclick = async () => { tancaModal(); await actualitza(true); };
}

if (window.pywebview && window.pywebview.api) arrenca();
else window.addEventListener("pywebviewready", arrenca);
