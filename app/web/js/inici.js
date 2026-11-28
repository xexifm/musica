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
    ${S.ini.estructura_antiga ? `<div class="info-caixa mb fila"><div><b>Encara fas servir les carpetes antigues</b> (MUSICA, _NOU, _MILLORS...). Et proposo passar a <b>1 Noves · 2 Per revisar · 3 Col·lecció</b>.</div><span class="espai"></span><button class="btn prim" id="b-reorg">Veure la proposta</button></div>` : ""}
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
    { id: "sockseek", fet: !f.has("sockseek"), text: "Baixa el sockseek (el programa que es connecta a Soulseek)", boto: "Baixar-lo", fes: async () => { const e = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (e && e.estat === "fet") { S.ini = await api().estat_inicial(); mostra("inici"); } } },
    { id: "soulseek", fet: !f.has("soulseek"), text: "Posa l'usuari i la contrasenya de Soulseek", boto: "Posar-los", fes: () => mostra("config", "soulseek") },
    { id: "spotify", fet: !f.has("spotify"), text: "Posa les credencials d'Spotify (hi ha els passos)", boto: "Posar-les", fes: () => mostra("config", "spotify") },
    { id: "connecta", fet: !!c.spotify.refresh_token_posat, text: "Connecta el teu compte d'Spotify", boto: "Connectar", fes: connectaSpotify, despres: "spotify" },
  ];
}
function posadaAPunt() {
  const p = passosPosada();
  if (p.every((x) => x.fet)) return "";
  const fets = p.filter((x) => x.fet).length;
  return `<div class="targeta mb posada"><div class="fila mb"><h2 style="margin:0">Posem-ho a punt</h2><span class="etiqueta lila">${fets} de ${p.length}</span><span class="espai"></span>${S.ini.importat ? "" : `<button class="btn fantasma" id="pp-antic">Importar del ! MUSICA.bat</button>`}</div>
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
  if (f && f.estat === "fet") { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.ini = await api().estat_inicial(); S.llistes = null; mostra(S.vista); }
}

async function carregaTauler(forca) {
  if (!S.ini.carpetes.base && !S.ini.carpetes.coleccio) { $("#tauler").innerHTML = ""; return; }
  if (!S.tauler || forca) {
    const e = await feina("tauler", {}, { silenci: true });
    if (!e || e.estat !== "fet") { $("#tauler") && ($("#tauler").innerHTML = `<div class="targeta suau">No he pogut llegir la col·lecció${e && e.error ? ": " + h(e.error) : ""}.</div>`); return; }
    S.tauler = e.resultat;
    actualitzaXips();
  }
  if (S.vista !== "inici") return;
  const t = S.tauler, comp = await api().ultima_comparacio();
  const f = Object.fromEntries(t.flux.map((x) => [x.clau, x]));
  const pas = (x, cls = "") => `<div class="pas ${cls}" data-carpeta="${x.clau}" title="Obrir ${h(x.path)}"><b>${num(x.n)}</b><small>${h(x.nom)}</small></div>`;
  const en = ENERGIES.map((k) => [k, (t.col.energies.find((x) => x[0] === k) || [k, 0])[1]]);
  const senseEn = (t.col.energies.find((x) => x[0] === "(buida)") || [0, 0])[1];
  if (senseEn) en.push(["(sense energia)", senseEn]);
  const falten = comp ? comp.llistes.reduce((a, l) => a + (l.falten || 0), 0) : null;
  const fa = comp ? haFet(comp.quan) : "";
  const dubt = t.col.dubtoses + t.nou.dubtoses, sense = t.col.sense_khz + t.nou.sense_khz;
  let primerPendent = true;     // nomes el primer pas pendent porta el boto destacat
  const pasFeina = (n, titol, xifra, desc, boto, vista, ok) => {
    const prim = !ok && primerPendent;
    if (!ok) primerPendent = false;
    return `<div class="targeta pas-feina ${ok ? "ok" : ""}">
      <div class="num-pas">${ok ? ico("check") : n}</div><div class="cos-pas"><div class="apagat petit">${titol}</div>
      <div class="xifra">${xifra}</div><div class="suau petit">${desc}</div></div>
      <button class="btn ${prim ? "prim" : ok ? "fantasma" : ""}" data-anar="${vista}">${boto}</button></div>`;
  };
  $("#tauler").innerHTML = `
    <div class="reixa c3 mb">
      ${pasFeina(1, "DESCARREGAR", falten == null ? "–" : num(falten), falten == null ? "Encara no has mirat què et falta de les llistes." : falten ? `cançons et falten de les llistes (mirat ${fa})` : `No et falta res de les llistes (mirat ${fa}).`, falten ? `${ico("baixa")}Veure i baixar` : `${ico("llistes")}Mirar ara`, "llistes", falten === 0)}
      ${pasFeina(2, "COMPROVAR", num(dubt), dubt ? `amb la qualitat dubtosa${sense ? ` · ${num(sense)} encara sense mirar` : ""}` : sense ? `cap de dubtosa, però n'hi ha ${num(sense)} sense mirar` : "Tot sona com ha de sonar.", `${ico("qualitat")}Comprovar`, "qualitat", !dubt && !sense)}
      ${pasFeina(3, "ORDENAR", num(t.n_llestes + t.n_pendents), t.n_llestes + t.n_pendents ? `noves a ${h(S.ini.noms.noves)}: <b>${num(t.n_llestes)}</b> llestes per moure, ${num(t.n_pendents)} per completar` : "No hi ha res pendent d'ordenar.", `${ico("moure")}Ordenar`, "moure", !(t.n_llestes + t.n_pendents))}
    </div>
    <div class="targeta mb"><div class="fila mb"><h2 style="margin:0">Les carpetes</h2><span class="espai"></span><span class="apagat petit">Clica una carpeta per obrir-la</span><button class="ico cfg" title="Configuració de les carpetes" data-cfg="carpetes">${ico("config")}</button></div>
      <div class="flux">
        <div class="grup-pas">${pas(f.noves)}${pas(f.remixos)}</div><div class="fl">${ico("fletxa")}</div>
        <div class="grup-pas">${pas(f.millors)}${pas(f.rebutjats)}</div><div class="fl">${ico("fletxa")}</div>
        <div class="grup-pas">${pas(f.coleccio, "col")}</div>
      </div></div>
    <div class="reixa c3 mb">
      <div class="targeta"><h2>Energia</h2>${barres(en, Math.max(1, ...en.map((x) => x[1])))}</div>
      <div class="targeta"><h2>Gèneres</h2>${barres(t.col.generes.slice(0, 9), Math.max(1, ...t.col.generes.map((g) => g[1])))}</div>
      <div class="targeta"><h2>Dècades</h2>${barres(t.col.decades.slice(0, 9), Math.max(1, ...t.col.decades.map((x) => x[1])))}</div>
    </div>
    <div class="targeta"><h2>Últimes baixades</h2>
      ${t.ultimes.length ? `<table class="taula"><tbody>${t.ultimes.map((p) => `<tr><td><div class="canco"><div class="txt"><div class="t">${h(p.titol || p.nom)}</div><div class="a">${h(p.artista)}</div></div></div></td><td class="num apagat">${haFet(p.quan)}</td><td class="num">${p.br ? p.br + " kbps" : ""}</td><td>${khzBarra(p.khz, t.khz_minim)}</td><td class="acc">${botonsFitxer(p.path)}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Encara no hi ha res a ${h(S.ini.noms.noves)}. Comença per <a href="#" data-anar="llistes">Llistes</a>.</p>`}
    </div>`;
  $$("[data-anar]", $("#tauler")).forEach((b) => (b.onclick = (ev) => { ev.preventDefault(); mostra(b.dataset.anar); }));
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
