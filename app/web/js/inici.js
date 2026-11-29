/* Musica - inici.js
   Inici: el cami de cada canco (que toca fer), les carpetes i com es la col.leccio. */
"use strict";

/* ================================================================== INICI */
VISTES.inici = async () => {
  const hora = new Date().getHours();
  const salut = hora < 6 ? "Bona nit" : hora < 14 ? "Bon dia" : hora < 21 ? "Bona tarda" : "Bona nit";
  const avui = new Date().toLocaleDateString("ca-ES", { weekday: "long", day: "numeric", month: "long" });
  vista().innerHTML = `
    <div class="cap"><div class="cap-txt"><h1>${salut}</h1><p>${avui[0].toUpperCase() + avui.slice(1)} · el que toca fer, en l'ordre del camí de cada cançó</p></div>
      <div class="cap-acc"><button class="btn" id="b-refresca">${ico("refresca")}Actualitzar</button></div></div>
    ${posadaAPunt()}
    ${S.ini.estructura_antiga ? `<div class="avis-b info mb">${ico("info")}<span class="txt"><b>Encara fas servir les carpetes d'abans.</b> Et proposo passar a <b>${h(S.ini.noms.noves)} · ${h(S.ini.noms.coleccio)}</b> (sense «2 Per revisar»).</span><button class="btn petit" id="b-reorg">Veure la proposta</button></div>` : ""}
    <div id="tauler"><div class="buit-gran"><div class="vinil gira"><span></span></div>Llegint la col·lecció…</div></div>`;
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
  return `<div class="targeta mb posada"><div class="fila mb"><h2 style="margin:0">Posem-ho a punt</h2>${estatXip("cua", `${fets} de ${p.length}`)}<span class="espai"></span>${S.ini.importat ? "" : `<button class="btn" id="pp-antic">Importar del ! MUSICA.bat</button>`}</div>
    <div class="barra gran mb"><i style="width:${(100 * fets) / p.length}%"></i></div>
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
    if (!teResultat(e)) { $("#tauler") && ($("#tauler").innerHTML = `<div class="avis-b err">${ico("alerta")}<span class="txt">No he pogut llegir la col·lecció${e && e.error ? ": " + h(e.error) : ""}.</span></div>`); return; }
    S.tauler = e.resultat;
  }
  const comp = await api().ultima_comparacio();
  S.ultimaComp = comp;
  actualitzaXips();
  if (S.vista !== "inici") return;
  pintaTauler(comp);
}

/* Que toca: el primer pas del cami que te feina pendent (el fan servir Inici i el menu) */
function pendentsCami(t = S.tauler, comp = S.ultimaComp) {
  const falten = comp && comp.llistes ? comp.llistes.reduce((a, l) => a + (l.falten || 0), 0) : null;
  const dubt = t ? t.col.dubtoses + t.nou.dubtoses : 0, sense = t ? t.col.sense_khz + t.nou.sense_khz : 0;
  const ordenar = t ? t.n_pendents + t.n_llestes : 0;
  return { falten, dubt, sense, ordenar, toca: [falten > 0, dubt + sense > 0, ordenar > 0].indexOf(true) };
}

/* Quadre de comandament: el cami en 3 passos, les carpetes i els grafics (cada barra porta al seu llistat) */
const NOM_CAMP = { energia: "Energia", genere: "Gènere", decada: "Dècada", khz: "Qualitat", bitrate: "Bitrate" };
function pintaTauler(comp) {
  const t = S.tauler, n = S.ini.noms, on = S.tOn || "coleccio";
  const f = Object.fromEntries(t.flux.map((x) => [x.clau, x]));
  const P = pendentsCami(t, comp);
  const nomCamp = (c) => ({ titol: "títol", artista: "artista", energia: "energia", genere: "gènere", any: "any", caratula: "caràtula", qualitat: "qualitat" }[c] || c);
  const quefalta = (t.falten || []).slice(0, 3).map(([c, q]) => `${nomCamp(c)} ${num(q)}`).join(" · ");
  const rb = S.ini.rekordbox && S.ini.rekordbox.ultim;
  const nLlistes = comp && comp.llistes ? comp.llistes.filter((l) => l.falten > 0).length : 0;
  // l'estat de cada pas: el que toca, pendent o al dia
  const xipPas = (i, pend, text) => (P.toca === i ? estatXip("toca", "Ara toca") : pend ? estatXip("neutre", text) : estatXip("fet", "Al dia"));
  const boto = (i, txt, icona, extra) => `<button class="btn ${P.toca === i ? "prim" : ""}" ${extra}>${ico(icona)}${txt}</button>`;
  const pas = (i, nom, cos, det, acc) => `<article class="pas ${P.toca === i ? "toca" : ""}"><div class="pas-cap"><span class="pas-n">${i + 1}</span><b>${nom}</b><span class="espai"></span>${cos.xip}</div>
      <div class="pas-xifres">${cos.xifres}</div><div class="pas-det" title="${h(det)}">${det}</div><div class="pas-acc">${acc}</div></article>`;
  const xifra = (v, txt, cls = "") => `<div class="xifra ${cls}"><b>${v}</b><span>${txt}</span></div>`;
  const carp = (titol, xifraC, sub, attrs, boto2) => `<div class="carp" ${attrs}><span class="txt"><span>${titol}</span><b>${xifraC}</b><small title="${h(sub)}">${sub}</small></span>${boto2}</div>`;
  const de = on === "noves" ? t.nou : t.col;
  const sel = (camp, g) => S.tGrup && S.tGrup.on === on && S.tGrup.camp === camp && S.tGrup.valor === g ? "on" : "";
  // columnes verticals (energia, decades): "(sense ...)" va a part, ratllada
  const colsDe = (camp, llista, etiq) => {
    const max = Math.max(1, ...llista.map((x) => x[1]));
    return `<div class="cols">${llista.map(([g, v]) => {
      const sense = g.startsWith("(");
      const cls = sense ? "falta" : camp === "energia" ? "e" + Math.max(0, ENERGIES.indexOf(g)) : "";
      return `<a class="${sel(camp, g)}" data-grup='${q({ camp, valor: g })}' title="${h(g)}: ${num(v)} · veure-les"><em>${num(v)}</em><i class="${cls}" style="height:${Math.max(2, (100 * v) / max).toFixed(1)}%"></i><span>${h(etiq(g))}</span></a>`;
    }).join("") || `<span class="apagat petit">Res</span>`}</div>`;
  };
  const barresDe = (camp, llista, color = () => "") => {
    const max = Math.max(1, ...llista.map((x) => x[1]));
    return `<div class="bars">${llista.map(([g, v]) => `<a class="${sel(camp, g)} ${color(g)}" data-grup='${q({ camp, valor: g })}' title="${h(g)}: ${num(v)} · veure-les"><span>${h(g)}</span><i><u style="width:${Math.max(2, (100 * v) / max).toFixed(1)}%"></u></i><em>${num(v)}</em></a>`).join("") || `<span class="apagat petit">Res</span>`}</div>`;
  };
  const colorKhz = (g) => (g.startsWith("(") ? "gris" : /^(<|1[0-8])/.test(g) ? "dolenta" : "bona");
  const colorBr = (g) => (g.startsWith("(") ? "gris" : +g < 320 ? "dolenta" : "bona");
  const curt = (g) => (g.startsWith("(") ? "sense" : g.replace(/^\d\d(\d\d)s$/, "$1"));
  const generes = de.generes || [];
  $("#tauler").innerHTML = `
    <section class="cami" aria-label="El camí de cada cançó">
      ${pas(0, "Descarregar", { xip: xipPas(0, P.falten > 0, `${num(P.falten)} pendents`), xifres: xifra(P.falten == null ? "–" : num(P.falten), P.falten == null ? "encara no ho has mirat" : `et falten${nLlistes ? ` de ${nLlistes} llist${nLlistes === 1 ? "a" : "es"}` : ""}`) },
        comp ? `Mirat ${haFet(comp.quan)}` : "Marca les llistes d'Spotify i mira què et falta",
        boto(0, P.falten > 0 ? "Veure-les i baixar" : "Mirar què em falta", P.falten > 0 ? "baixa" : "cerca", `data-anar="llistes"`))}
      ${pas(1, "Comprovar", { xip: xipPas(1, P.dubt + P.sense > 0, `${num(P.dubt + P.sense)} pendents`), xifres: xifra(num(P.dubt), "de qualitat dubtosa", P.dubt ? "err" : "") + (P.sense ? xifra(num(P.sense), "sense mirar", "petita") : "") },
        P.sense ? "Les que no s'han mirat mai es miren a Qualitat" : "Totes les cançons ja s'han mirat",
        boto(1, "Comprovar", "qualitat", `data-anar="qualitat"`))}
      ${pas(2, "Ordenar", { xip: xipPas(2, P.ordenar > 0, `${num(P.ordenar)} pendents`), xifres: xifra(num(t.n_pendents), "per completar") + xifra(num(t.n_llestes), "llestes per moure", "petita " + (t.n_llestes ? "ok" : "")) },
        quefalta ? `Falta ${quefalta}` : `Res pendent a ${h(n.noves)}`,
        `<button class="btn ${P.toca === 2 && t.n_pendents ? "prim" : ""}" data-bib="completar">${ico("etiqueta")}Completar</button><button class="btn ${P.toca === 2 && !t.n_pendents ? "prim" : ""}" data-bib="llestes" ${t.n_llestes ? "" : "disabled"}>${ico("moure")}Moure ${num(t.n_llestes)}</button>`)}
    </section>
    <section class="carps" aria-label="Carpetes">
      ${carp(h(n.coleccio), num(t.col.total), [t.col.sense_energia && `${num(t.col.sense_energia)} sense energia`, t.col.sense_genere && `${num(t.col.sense_genere)} sense gènere`].filter(Boolean).join(" · ") || "totes amb energia i gènere", `data-bib="coleccio" title="Veure-les a Biblioteca"`, `<button class="ico" title="Obrir la carpeta" data-carpeta="coleccio">${ico("carpeta")}</button>`)}
      ${carp(h(n.noves), num(f.noves ? f.noves.n : 0), t.ultima_baixada ? `l'última baixada ${haFet(t.ultima_baixada)}` : "buida", `data-bib="noves" title="Veure-les a Biblioteca"`, `<button class="ico" title="Obrir la carpeta" data-carpeta="noves">${ico("carpeta")}</button>`)}
      ${carp(h(n.remixos), num(f.remixos ? f.remixos.n : 0), "dins de " + h(n.noves), `data-anar="remixos" title="Anar a Remixos"`, `<button class="ico" title="Obrir la carpeta" data-carpeta="remixos">${ico("carpeta")}</button>`)}
      ${carp("rekordbox.xml", rb ? num(rb.n) : "–", rb ? `actualitzat ${haFet(rb.quan)}` : "encara no s'ha escrit", `data-cfg="rekordbox" title="Configuració del rekordbox"`, `<span class="ico">${ico("config")}</span>`)}
    </section>
    <div class="fila mt mb"><h2 class="sec">Com és</h2><div class="segment">${[["coleccio", h(n.coleccio), t.col.total], ["noves", h(n.noves), t.nou.total]].map(([v, x, c]) => `<button class="${on === v ? "on" : ""}" data-ton="${v}">${x} <em>${num(c)}</em></button>`).join("")}</div>
      <span class="espai"></span><span class="apagat petit">Clica una barra per veure'n les cançons</span></div>
    <div class="grafics">
      <div class="graf"><h3>Energia<small>la poses tu</small></h3>${colsDe("energia", de.energies || [], (g) => (g.startsWith("(") ? "sense" : g))}</div>
      <div class="graf"><h3>Gèneres<small>${num(generes.filter(([g]) => !g.startsWith("(")).length)}</small></h3>${barresDe("genere", generes, (g) => (g.startsWith("(") ? "gris" : ""))}</div>
      <div class="graf"><h3>Dècades</h3>${colsDe("decada", de.decades || [], curt)}</div>
      <div class="graf"><h3>Qualitat<small>fins on arriba el so</small></h3>${barresDe("khz", de.khz || [], colorKhz)}<h3>Bitrate <small>kbps</small></h3>${barresDe("bitrate", de.bitrates || [], colorBr)}</div>
    </div>
    <div id="tauler-llista" class="mt"></div>`;
  $$("[data-anar]", $("#tauler")).forEach((b) => (b.onclick = (ev) => { if (ev.target.closest("[data-carpeta]")) return; ev.preventDefault(); mostra(b.dataset.anar); }));
  $$("[data-bib]", $("#tauler")).forEach((b) => (b.onclick = (ev) => {
    if (ev.target.closest("[data-carpeta]")) return;
    const v = b.dataset.bib;
    posaCarpetes("bib", v === "coleccio" ? ["coleccio"] : ["noves", "remixos"]);
    S.moureFiltre = v === "completar" ? "completar" : v === "llestes" ? "llestes" : "totes";
    S.moureText = ""; mostra("moure");
  }));
  $$("[data-ton]", $("#tauler")).forEach((b) => (b.onclick = () => { S.tOn = b.dataset.ton; S.tGrup = null; pintaTauler(comp); }));
  $$("[data-grup]", $("#tauler")).forEach((a) => (a.onclick = () => { const g = JSON.parse(a.dataset.grup); obreGrup({ on, ...g }, comp); }));
  if (S.tGrup && S.tGrup.on === on && S.tLlista) pintaGrup();
}
async function obreGrup(g, comp) {
  if (S.tGrup && S.tGrup.on === g.on && S.tGrup.camp === g.camp && S.tGrup.valor === g.valor) { S.tGrup = null; S.tLlista = null; return pintaTauler(comp); }
  S.tGrup = g; S.tLlista = null; S.tMax = 300;
  pintaTauler(comp);
  $("#tauler-llista").innerHTML = `<div class="buit-gran"><div class="vinil gira"><span></span></div>Buscant-les…</div>`;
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
  const nivell = (en) => { const i = ENERGIES.indexOf(en); return i < 0 ? `<span class="apagat">–</span>` : `<span class="nivell n${i}" title="${h(en)}"><i></i><i></i><i></i><i></i><i></i></span> <span class="suau petit">${h(en)}</span>`; };
  c.innerHTML = `<div class="targeta taula-c"><div class="targeta-cap"><h2 class="sec">${NOM_CAMP[g.camp]}: ${h(g.valor)} <span class="n">· ${num(ll.length)} a ${h(S.ini.noms[g.on] || g.on)}</span></h2><span class="espai"></span>
      <button class="ico" title="Tancar" id="tg-tanca">${ico("x")}</button></div>
    ${ll.length ? `<table class="taula"><thead><tr><th>Cançó</th><th>Energia</th><th>Gènere</th><th class="num">Any</th><th>Qualitat</th><th></th></tr></thead><tbody>${vis.map((x) => `<tr>
      <td><div class="canco"><div class="txt"><div class="t">${h(x.titol || x.nom)}</div><div class="a">${h(x.artista)}</div></div></div></td>
      <td>${nivell(x.energia)}</td><td class="suau">${h(x.genere)}</td><td class="num apagat">${h(x.any)}</td>
      <td>${khzBarra(x.khz, S.ini.config.qualitat.khz_minim)}</td>
      <td class="acc">${botonsFitxer(x.path, { track: { artista: x.artista, titol: x.titol } })}</td></tr>`).join("")}</tbody></table>
      ${ll.length > vis.length ? `<div class="fila" style="padding:10px 14px"><span class="apagat petit">Mostrant ${num(vis.length)} de ${num(ll.length)}.</span><button class="btn petit" id="tg-mes">Mostra'n més</button></div>` : ""}` : `<p class="suau" style="padding:0 14px">Cap cançó.</p>`}</div>`;
  $("#tg-tanca").onclick = () => { S.tGrup = null; S.tLlista = null; c.innerHTML = ""; $$("#tauler .on[data-grup]").forEach((x) => x.classList.remove("on")); };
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
