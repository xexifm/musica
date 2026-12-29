/* Musica - inici.js
   Inici (regla 67): UNA cosa per fer, tres xifres i, plegat, com es la col.leccio. */
"use strict";

/* ================================================================== INICI */
VISTES.inici = async () => {
  const hora = new Date().getHours();
  const salut = hora < 6 ? "Bona nit" : hora < 14 ? "Bon dia" : hora < 21 ? "Bona tarda" : "Bona nit";
  vista().innerHTML = `
    <div class="cap"><div><h2>${salut}</h2></div>
      <div class="accions"><button class="ico cfg" id="b-refresca" title="Tornar a llegir les carpetes">${ico("refresca")}</button></div></div>
    ${posadaAPunt()}
    ${S.ini.estructura_antiga ? `<div class="info-caixa mb fila"><div><b>Encara fas servir les carpetes d'abans.</b> Et proposo passar a <b>${h(S.ini.noms.noves)} · ${h(S.ini.noms.coleccio)}</b> (sense «2 Per revisar»).</div><span class="espai"></span><button class="btn prim" id="b-reorg">Veure la proposta</button></div>` : ""}
    <div id="tauler"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció...</div></div>`;
  $("#b-refresca").onclick = () => carregaTauler(true);
  lligaPosadaAPunt();
  if ($("#b-reorg")) $("#b-reorg").onclick = proposaReorganitzar;
  carregaTauler(false);
};
function nomFalta(f) { return { carpeta_musica: "la carpeta de música", sockseek: "el sockseek", soulseek: "l'usuari de Soulseek", spotify: "les credencials d'Spotify" }[f] || f; }

/* Llista per acabar de posar a punt el programa (nomes surt si falta alguna cosa) */
function passosPosada() {
  const f = new Set(S.ini.falta), c = S.ini.config;
  return [
    { id: "carpeta_musica", fet: !f.has("carpeta_musica"), text: "Tria la carpeta de música", boto: "Triar", fes: assistent },
    { id: "sockseek", fet: !f.has("sockseek"), text: "Baixa el sockseek (el programa que es connecta a Soulseek)", boto: "Baixar-lo", fes: async () => { const e = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (teResultat(e)) { S.ini = await api().estat_inicial(); mostra("inici"); } } },
    { id: "soulseek", fet: !f.has("soulseek"), text: "Posa l'usuari i la contrasenya de Soulseek", boto: "Posar-los", fes: () => mostra("config", "soulseek") },
    { id: "spotify", fet: !f.has("spotify"), text: "Posa les credencials d'Spotify (hi ha els passos)", boto: "Posar-les", fes: () => mostra("config", "spotify") },
    { id: "connecta", fet: !!c.spotify.refresh_token_posat, text: "Connecta el teu compte d'Spotify", boto: "Connectar", fes: connectaSpotify, despres: "spotify" },
  ];
}
function posadaAPunt() {
  const p = passosPosada();
  if (p.every((x) => x.fet)) return "";
  const fets = p.filter((x) => x.fet).length;
  return `<div class="targeta mb posada"><div class="fila mb"><h2 style="margin:0">Posem-ho a punt</h2><span class="etiqueta lila">${fets} de ${p.length}</span><span class="espai"></span>${S.ini.importat ? "" : `<button class="btn" id="pp-antic">Importar del ! MUSICA.bat</button>`}</div>
    <div class="pista mb"><i style="width:${(100 * fets) / p.length}%"></i></div>
    ${p.map((x) => `<div class="pas-posada ${x.fet ? "fet" : ""}"><span class="check">${x.fet ? ico("check") : ""}</span><span>${x.text}</span><span class="espai"></span>${x.fet ? "" : `<button class="btn ${p.find((y) => !y.fet) === x ? "prim" : ""}" data-pas="${x.id}" ${x.despres && p.some((y) => y.id === x.despres && !y.fet) ? "disabled" : ""}>${x.boto}</button>`}</div>`).join("")}</div>`;
}
function lligaPosadaAPunt() {
  const p = passosPosada();
  $$("[data-pas]").forEach((b) => (b.onclick = () => p.find((x) => x.id === b.dataset.pas).fes()));
  if ($("#pp-antic")) $("#pp-antic").onclick = assistent;
}
async function connectaSpotify() {
  toast("T'he obert el navegador: dona-li a «Agree».");
  const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" });
  if (teResultat(f)) { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.ini = await api().estat_inicial(); S.llistes = null; obreLloc(S.lloc); }
}

async function carregaTauler(forca) {
  if (!S.ini.carpetes.base && !S.ini.carpetes.coleccio) { $("#tauler").innerHTML = ""; return; }
  if (!S.tauler || forca) {
    const e = await feina("tauler", {}, { silenci: true });
    if (!teResultat(e)) { $("#tauler") && ($("#tauler").innerHTML = noLlegida(e)); return; }
    posaTauler(e.resultat);
  }
  if (S.vista !== "inici") return;
  S.nTriar = await api().n_per_triar();
  await miraTretes();
  const comp = await api().ultima_comparacio();
  actualitzaXips();
  if (S.vista === "inici" && S.tauler) pintaTauler(comp);
}

/* La targeta gran: el que toca ara, amb UN boto (i, com a molt, una altra opcio en petit) */
const alDiaViu = () => S.ordreFeines.map((id) => S.feines[id]).find((R) => R && R.tipus === "al_dia" && ["corrent", "en_cua"].includes(R.estat));
function queToca(falten) {
  const marcades = S.ini.config.llistes.seleccionades.length, n = perRevisar();
  if (!passosPosada().every((x) => x.fet || x.id === "connecta")) return "";      // primer, la posada a punt
  const marc = (titol, text, botons) => `<div class="targeta ara"><div class="ara-txt"><h2>${titol}</h2><p>${text}</p></div><div class="ara-b">${botons}</div></div>`;
  if (alDiaViu()) return `<div class="targeta ara" id="ara-viu"><div class="ara-txt"><h2>Posant-te al dia</h2><p id="ara-text">Començant...</p><div class="barra indet" id="ara-barra"><i></i></div></div>
      <div class="ara-b"><button class="btn" id="ara-detall">Veure el detall</button></div></div>`;
  const aldia = (cls) => `<button class="btn ${cls}" id="b-aldia" title="Mira les ${num(marcades)} llistes marcades, baixa el que hi falta i et prepara el gènere i l'energia">${ico("baixa")}Posa'm al dia</button>`;
  if (n) return marc(`Tens ${n === 1 ? "1 cançó" : `${num(n)} cançons`} per revisar`, "Escolta-les, mira si el gènere i l'energia que et proposo són bons i passa-les a la col·lecció.",
    `<button class="btn prim gran" data-anar="noves">${ico("check")}Revisar-les</button>${marcades ? aldia("") : ""}`);
  if (!marcades) return marc("De quines llistes d'Spotify vols baixar?", "Marca-les un cop i, a partir d'aquí, un sol clic baixa tot el que hi vagis afegint.",
    `<button class="btn prim gran" data-anar="llistes">${ico("spotify")}Marcar llistes</button>`);
  return marc("Posa'm al dia", `Miro ${marcades === 1 ? "la llista que tens marcada" : `les ${num(marcades)} llistes que tens marcades`}, baixo el que hi falta i et preparo el gènere i l'energia.`, aldia("prim gran"));
}
// mentre es posa al dia: per on va, en paraules
function pintaAlDiaViu(R) {
  if (!$("#ara-text")) return;
  const e = R.e || {}, r = R.parcial, dem = (r.demanades || []).length, ll = (r.llistes || []).length, fets = (r.fets || []).length;
  $("#ara-text").textContent = R.estat === "en_cua" ? "Començarà quan acabi el que hi ha en marxa." : dem ? `Baixades ${num(fets)} de les ${num(dem)} que et falten. Pots fer altres coses mentrestant.` : `Mirant les llistes${ll ? ` (${num(ll)} de ${num(S.ini.config.llistes.seleccionades.length)})` : ""}...`;
  const pct = dem ? (100 * fets) / dem : e.total ? (100 * e.fet) / e.total : null;
  $("#ara-barra").classList.toggle("indet", pct == null);
  if (pct != null) $("#ara-barra i").style.width = Math.min(100, pct) + "%";
}
const NOM_CAMP = { energia: "Energia", genere: "Gènere", decada: "Dècada", khz: "Qualitat", bitrate: "Bitrate" };
function pintaTauler(comp) {
  const t = S.tauler, n = S.ini.noms, c = t.col;
  const falten = comp ? comp.n_falten : null;
  const n3 = (anar, etiq, xifra, sub) => `<button class="tres-c" ${anar}><span>${etiq}</span><b>${xifra}</b><small>${sub}</small></button>`;
  const rev = perRevisar(), rb = S.ini.rekordbox && S.ini.rekordbox.ultim;
  // el que es pot arreglar de la col.leccio: tot es fa a la Posada a punt
  const millora = [[c.dubtoses, "de poca qualitat"], [c.sense_genere, "sense gènere"], [c.sense_energia, "sense energia"], [c.sense_caratula, "sense caràtula"]].filter((x) => x[0]);
  const tr = (S.tretes || []).length;
  $("#tauler").innerHTML = `${queToca(falten)}
    ${tr ? `<div class="targeta mb fila"><div class="ara-txt"><h2>Has tret ${tr === 1 ? "1 cançó" : `${num(tr)} cançons`} de les teves llistes d'Spotify</h2><p class="suau">Encara ${tr === 1 ? "la" : "les"} tens al PC. Tria si ${tr === 1 ? "la vols eliminar o te la quedes" : "les vols eliminar o te les quedes"}.</p></div><button class="btn" data-anar="llistes">Decidir-ho</button></div>` : ""}
    <div class="tres">
      ${n3(`data-anar="llistes"`, "Per baixar", falten == null ? "–" : num(falten), comp ? `mirat ${haFet(comp.quan)}` : "encara no ho has mirat")}
      ${n3(`data-anar="noves"`, "Per revisar", num(rev), rev ? `${num(t.n_llestes)} ja ho tenen tot` : "res pendent")}
      ${n3(`data-bib="coleccio"`, "A la col·lecció", num(c.total), rb ? `rekordbox.xml actualitzat ${haFet(rb.quan)}` : "encara sense rekordbox.xml")}
    </div>
    ${millora.length ? `<div class="targeta mt fila"><div class="ara-txt"><h2>Per millorar la col·lecció</h2><p class="suau">${millora.map(([n, que]) => `${num(n)} ${que}`).join(" · ")}</p></div><button class="btn" data-anar="punt">${ico("estrella")}Posada a punt</button></div>` : ""}
    <details class="desplegable mt com-es" ${S.comEs ? "open" : ""}><summary>Com és la meva música: energia, gèneres, dècades...</summary><div id="com-es"></div></details>`;
  const T = $("#tauler");
  if ($("#b-aldia")) $("#b-aldia").onclick = posaAlDia;
  if ($("#ara-viu")) { pintaAlDiaViu(alDiaViu()); $("#ara-detall").onclick = () => { S.actSel = alDiaViu()?.id || S.actSel; mostra("activitat"); }; }
  $$("[data-anar]", T).forEach((b) => (b.onclick = () => mostra(b.dataset.anar)));
  $$("[data-bib]", T).forEach((b) => (b.onclick = () => { posaCarpetes("bib", ["coleccio"]); S.moureFiltre = "totes"; S.moureText = ""; mostra("moure"); }));
  $(".com-es").ontoggle = (ev) => { S.comEs = ev.target.open; if (S.comEs) pintaComEs(comp); };
  if (S.comEs) pintaComEs(comp);
}
/* Els grafics (plegats): cada barra porta al seu llistat */
function pintaComEs(comp) {
  const t = S.tauler, n = S.ini.noms, on = S.tOn || "coleccio", de = on === "noves" ? t.nou : t.col;
  const barresDe = (camp, llista) => {
    const max = Math.max(1, ...llista.map((x) => x[1]));
    return `<div class="barres-c">${llista.map(([g, v]) => {
      const sel = S.tGrup && S.tGrup.on === on && S.tGrup.camp === camp && S.tGrup.valor === g;
      return `<a class="bc ${sel ? "on" : ""} ${g.startsWith("(") || (camp === "khz" && /^(<|1[6-8])/.test(g)) ? "fluix" : ""}" data-grup='${q({ camp, valor: g })}' title="Veure-les"><span>${h(g)}</span><i><u style="width:${(100 * v) / max}%"></u></i><em>${num(v)}</em></a>`;
    }).join("") || `<span class="apagat petit">Res</span>`}</div>`;
  };
  const graf = (camp, titol, llista, cls = "") => `<div class="targeta graf ${cls}"><h3>${titol}</h3>${barresDe(camp, llista)}</div>`;
  $("#com-es").innerHTML = `<div class="fila mb mt"><div class="segment">${[["coleccio", `${h(n.coleccio)} (${num(t.col.total)})`], ["noves", `${h(n.noves)} (${num(t.nou.total)})`]].map(([v, x]) => `<button class="${on === v ? "on" : ""}" data-ton="${v}">${x}</button>`).join("")}</div>
      <span class="espai"></span><span class="apagat petit">Clica una barra per veure'n les cançons</span></div>
    <div class="grafics">
      ${graf("energia", "Energia", de.energies)}
      ${graf("genere", "Gèneres", de.generes, "llarg")}
      ${graf("decada", "Dècades", de.decades)}
      <div class="targeta graf"><h3>Qualitat (fins on arriba el so)</h3>${barresDe("khz", de.khz || [])}<h3>Bitrate (kbps)</h3>${barresDe("bitrate", de.bitrates || [])}</div>
    </div>
    <div id="tauler-llista" class="mt"></div>`;
  $$("[data-ton]", $("#com-es")).forEach((b) => (b.onclick = () => { S.tOn = b.dataset.ton; S.tGrup = null; pintaComEs(comp); }));
  $$("[data-grup]", $("#com-es")).forEach((a) => (a.onclick = () => { const g = JSON.parse(a.dataset.grup); obreGrup({ on, ...g }, comp); }));
  if (S.tGrup && S.tGrup.on === on && S.tLlista) pintaGrup();
}
async function obreGrup(g, comp) {
  if (S.tGrup && S.tGrup.on === g.on && S.tGrup.camp === g.camp && S.tGrup.valor === g.valor) { S.tGrup = null; S.tLlista = null; return pintaComEs(comp); }
  S.tGrup = g; S.tLlista = null; S.tMax = 300;
  pintaComEs(comp);
  $("#tauler-llista").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant-les...</div>`;
  $("#tauler-llista").scrollIntoView({ behavior: "smooth", block: "start" });
  const ll = await api().cancons_grup(g.on, g.camp, g.valor);
  if (S.tGrup !== g) return;
  S.tLlista = ll || [];
  pintaGrup();
}
function pintaGrup() {
  const g = S.tGrup, ll = S.tLlista, c = $("#tauler-llista");
  if (!c || !g || !ll) return;
  const vis = ll.slice(0, S.tMax || 300);
  c.innerHTML = `<div class="targeta"><div class="fila mb"><h2 style="margin:0">${NOM_CAMP[g.camp]}: ${h(g.valor)} <span class="suau">(${num(ll.length)})</span></h2><span class="espai"></span>
      <span class="apagat petit">a ${h(S.ini.noms[g.on] || g.on)}</span><button class="ico" title="Tancar" id="tg-tanca">${ico("x")}</button></div>
    ${ll.length ? `<table class="taula"><thead><tr><th>Cançó</th><th>Energia</th><th>Gènere</th><th class="num">Any</th><th>Qualitat</th><th></th></tr></thead><tbody>${vis.map((x) => `<tr>
      <td><div class="canco"><div class="txt"><div class="t">${h(x.titol || x.nom)}</div><div class="a">${h(x.artista)}</div></div></div></td>
      <td>${x.energia ? `<span class="etiqueta lila">${h(x.energia)}</span>` : ""}</td><td class="suau">${h(x.genere)}</td><td class="num apagat">${h(x.any)}</td>
      <td>${khzBarra(x.khz, S.ini.config.qualitat.khz_minim, x.path)}</td>
      <td class="acc">${botonsFitxer(x.path, { track: { artista: x.artista, titol: x.titol } })}</td></tr>`).join("")}</tbody></table>
      ${ll.length > vis.length ? `<div class="fila mt"><span class="apagat petit">Mostrant ${num(vis.length)} de ${num(ll.length)}.</span><button class="btn petit" id="tg-mes">Mostra'n més</button></div>` : ""}` : `<p class="suau">Cap cançó.</p>`}</div>`;
  $("#tg-tanca").onclick = () => { S.tGrup = null; S.tLlista = null; c.innerHTML = ""; $$(".bc.on").forEach((x) => x.classList.remove("on")); };
  if ($("#tg-mes")) $("#tg-mes").onclick = () => { S.tMax = (S.tMax || 300) + 500; pintaGrup(); };
}
function haFet(seg) {
  const d = Date.now() / 1000 - seg;
  if (d < 90) return "ara mateix";
  if (d < 3600) return `fa ${Math.round(d / 60)} min`;
  if (d < 86400) return `fa ${Math.round(d / 3600)} h`;
  if (d < 2 * 86400) return "ahir";
  if (d < 30 * 86400) return `fa ${Math.round(d / 86400)} dies`;
  return new Date(seg * 1000).toLocaleDateString("ca-ES");
}
