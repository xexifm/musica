/* Musica - inici.js
   Inici: que toca fer, posada a punt, carpetes i grafics. */
"use strict";

/* ================================================================== INICI */
VISTES.inici = async () => {
  const hora = new Date().getHours();
  const salut = hora < 6 ? "Bona nit" : hora < 14 ? "Bon dia" : hora < 21 ? "Bona tarda" : "Bona nit";
  vista().innerHTML = `
    <div class="cap"><div><h1>${salut}</h1><p>Què toca fer avui i com està la col·lecció.</p></div>
      <div class="accions"><button class="btn" id="b-refresca">${ico("refresca")}Actualitzar</button></div></div>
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
  if (teResultat(f)) { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.ini = await api().estat_inicial(); S.llistes = null; mostra(S.vista); }
}

async function carregaTauler(forca) {
  if (!S.ini.carpetes.base && !S.ini.carpetes.coleccio) { $("#tauler").innerHTML = ""; return; }
  if (!S.tauler || forca) {
    const e = await feina("tauler", {}, { silenci: true });
    if (!teResultat(e)) { $("#tauler") && ($("#tauler").innerHTML = `<div class="targeta suau">No he pogut llegir la col·lecció${e && e.error ? ": " + h(e.error) : ""}.</div>`); return; }
    S.tauler = e.resultat;
    actualitzaXips();
  }
  if (S.vista !== "inici") return;
  S.nTriar = ((await api().per_triar()) || []).length;
  pintaTauler(await api().ultima_comparacio());
}

/* Quadre de comandament: xifres petites (clicables) i grafics on cada barra porta al seu llistat */
const NOM_CAMP = { energia: "Energia", genere: "Gènere", decada: "Dècada", khz: "Qualitat", bitrate: "Bitrate" };
function pintaTauler(comp) {
  const t = S.tauler, n = S.ini.noms, on = S.tOn || "noves";
  const f = Object.fromEntries(t.flux.map((x) => [x.clau, x]));
  const falten = comp ? comp.llistes.reduce((a, l) => a + (l.falten || 0), 0) : null;
  const dubt = t.col.dubtoses + t.nou.dubtoses, sense = t.col.sense_khz + t.nou.sense_khz;
  const nomCamp = (c) => ({ titol: "títol", artista: "artista", energia: "energia", genere: "gènere", genere_llista: "gènere fora de la llista", any: "any", caratula: "caràtula", qualitat: "qualitat" }[c] || c);
  const quefalta = (t.falten || []).slice(0, 3).map(([c, q]) => `${nomCamp(c)} ${num(q)}`).join(" · ");
  const rb = S.ini.rekordbox && S.ini.rekordbox.ultim;
  // el primer pas pendent queda destacat
  const genEn = t.n_gen_en || 0;
  const pendent = [falten > 0, S.nTriar > 0, dubt + sense > 0, genEn > 0, t.n_pendents + t.n_llestes > 0].indexOf(true);
  const kpi = ({ pas, etiq, xifra, sub, anar, cls = "", carpeta = "", extra = "" }) =>
    `<div class="kpi2 ${cls} ${pas && pas - 1 === pendent ? "toca" : ""}" ${anar ? `data-anar="${anar}"` : ""} ${extra}>
      <div class="kpi2-cap">${pas ? `<span class="kpi2-pas">${pas}</span>` : ""}<span>${etiq}</span><span class="espai"></span>${carpeta ? `<button class="ico petit" title="Obrir la carpeta" data-carpeta="${carpeta}">${ico("carpeta")}</button>` : ""}</div>
      <b>${xifra}</b><small>${sub || "&nbsp;"}</small></div>`;
  const base = t.col;
  const de = on === "noves" ? t.nou : t.col;
  const barresDe = (camp, llista) => {
    const max = Math.max(1, ...llista.map((x) => x[1]));
    return `<div class="barres-c">${llista.map(([g, v]) => {
      const sel = S.tGrup && S.tGrup.on === on && S.tGrup.camp === camp && S.tGrup.valor === g;
      return `<a class="bc ${sel ? "on" : ""} ${g.startsWith("(") || (camp === "khz" && /^(<|1[6-8])/.test(g)) ? "fluix" : ""}" data-grup='${q({ camp, valor: g })}' title="Veure-les"><span>${h(g)}</span><i><u style="width:${(100 * v) / max}%"></u></i><em>${num(v)}</em></a>`;
    }).join("") || `<span class="apagat petit">Res</span>`}</div>`;
  };
  const graf = (camp, titol, llista, cls = "") => `<div class="targeta graf ${cls}"><h3>${titol}</h3>${barresDe(camp, llista)}</div>`;
  const marcades = S.ini.config.llistes.seleccionades.length, aPunt = passosPosada().every((x) => x.fet || x.id === "connecta");
  const enMarxa = S.feinaAct && S.feinaAct.estat === "corrent";
  $("#tauler").innerHTML = `
    ${aPunt ? `<div class="targeta mb al-dia"><div class="al-dia-txt"><b>Posa'm al dia</b><div class="suau petit">${marcades ? `Miro ${marcades === 1 ? "la llista marcada" : `les ${num(marcades)} llistes marcades`}, baixo tot el que hi falta i et preparo el gènere i l'energia. Després només has de revisar-les.` : "Primer marca quines llistes d'Spotify vols seguir (només cal fer-ho un cop)."}</div></div>
      ${marcades ? `<button class="btn fantasma" data-anar="llistes">Triar-ne només algunes</button><button class="btn prim gran" id="b-aldia" ${enMarxa ? `title="Ara hi ha una feina en marxa: es posarà a la cua"` : ""}>${ico("baixa")}Posa'm al dia</button>` : `<button class="btn prim gran" data-anar="llistes">${ico("spotify")}Marcar llistes</button>`}</div>` : ""}
    <div class="kpis2">
      ${kpi({ pas: 1, etiq: "Et falten", xifra: falten == null ? "–" : num(falten), sub: comp ? `de les llistes · mirat ${haFet(comp.quan)}` : "encara no ho has mirat", anar: "llistes" })}
      ${kpi({ pas: 2, etiq: "Per triar", xifra: num(S.nTriar || 0), sub: S.nTriar ? "escolta-les i tria la bona" : "cap opció esperant", extra: S.nTriar ? `data-tg-obre` : "" })}
      ${kpi({ pas: 3, etiq: "Qualitat dubtosa", xifra: num(dubt), sub: sense ? `${num(sense)} encara sense mirar` : "totes mirades", anar: "qualitat" })}
      ${kpi({ pas: 4, etiq: "Gènere i energia", xifra: num(genEn), sub: genEn ? `de ${h(n.noves)}: te'ls proposo` : "totes en tenen", anar: "noves" })}
      ${kpi({ pas: 5, etiq: "Per completar", xifra: num(t.n_pendents), sub: quefalta ? `falta ${quefalta}` : `a ${h(n.noves)}`, extra: `data-bib="completar"` })}
      ${kpi({ pas: 6, etiq: "Llestes per moure", xifra: num(t.n_llestes), sub: `a ${h(n.coleccio)} i al rekordbox.xml`, cls: t.n_llestes ? "ok" : "", anar: "noves" })}
      ${kpi({ etiq: h(n.coleccio), xifra: num(base.total), sub: [base.sense_energia && `${num(base.sense_energia)} sense energia`, base.sense_genere && `${num(base.sense_genere)} sense gènere`].filter(Boolean).join(" · ") || "totes amb energia i gènere", carpeta: "coleccio", extra: `data-bib="coleccio"` })}
      ${kpi({ etiq: h(n.noves), xifra: num(f.noves ? f.noves.n : 0), sub: t.ultima_baixada ? `l'última baixada ${haFet(t.ultima_baixada)}` : "buida", carpeta: "noves", extra: `data-bib="noves"` })}
      ${kpi({ etiq: h(n.remixos), xifra: num(f.remixos ? f.remixos.n : 0), sub: "dins de " + h(n.noves), carpeta: "remixos", anar: "remixos" })}
      ${kpi({ etiq: "rekordbox.xml", xifra: rb ? num(rb.n) : "–", sub: rb ? `actualitzat ${haFet(rb.quan)}` : "encara no s'ha escrit", extra: `data-cfg="rekordbox"` })}
    </div>
    <div class="fila mb mt"><h2 style="margin:0">Com és</h2><div class="segment">${[["noves", `${h(n.noves)} (${num(t.nou.total)})`], ["coleccio", `${h(n.coleccio)} (${num(t.col.total)})`]].map(([v, x]) => `<button class="${on === v ? "on" : ""}" data-ton="${v}">${x}</button>`).join("")}</div>
      <span class="espai"></span><span class="apagat petit">Clica una barra per veure'n les cançons</span></div>
    <div class="grafics">
      ${graf("energia", "Energia", de.energies)}
      ${graf("genere", "Gèneres", de.generes, "llarg")}
      ${graf("decada", "Dècades", de.decades)}
      <div class="targeta graf"><h3>Qualitat (fins on arriba el so)</h3>${barresDe("khz", de.khz || [])}<h3>Bitrate (kbps)</h3>${barresDe("bitrate", de.bitrates || [])}</div>
    </div>
    <div id="tauler-llista" class="mt"></div>`;
  if ($("#b-aldia")) $("#b-aldia").onclick = posaAlDia;
  $$("[data-anar]", $("#tauler")).forEach((b) => (b.onclick = (ev) => { if (ev.target.closest("[data-carpeta]")) return; ev.preventDefault(); mostra(b.dataset.anar); }));
  $$("[data-bib]", $("#tauler")).forEach((b) => (b.onclick = (ev) => {
    if (ev.target.closest("[data-carpeta]")) return;
    const v = b.dataset.bib;
    posaCarpetes("bib", v === "coleccio" ? ["coleccio"] : ["noves", "remixos"]);
    S.moureFiltre = v === "completar" ? "completar" : v === "llestes" ? "llestes" : "totes";
    S.moureText = ""; mostra("moure");
  }));
  $$("[data-tg-obre]", $("#tauler")).forEach((b) => (b.onclick = obrePerTriar));
  $$("[data-ton]", $("#tauler")).forEach((b) => (b.onclick = () => { S.tOn = b.dataset.ton; S.tGrup = null; pintaTauler(comp); }));
  $$("[data-grup]", $("#tauler")).forEach((a) => (a.onclick = () => { const g = JSON.parse(a.dataset.grup); obreGrup({ on, ...g }, comp); }));
  if (S.tGrup && S.tGrup.on === on && S.tLlista) pintaGrup();
}
async function obreGrup(g, comp) {
  if (S.tGrup && S.tGrup.on === g.on && S.tGrup.camp === g.camp && S.tGrup.valor === g.valor) { S.tGrup = null; S.tLlista = null; return pintaTauler(comp); }
  S.tGrup = g; S.tLlista = null; S.tMax = 300;
  pintaTauler(comp);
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
