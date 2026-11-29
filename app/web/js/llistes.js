/* Musica - llistes.js
   Llistes d'Spotify i "Mirar que em falta", en dues columnes: a l'esquerra les
   llistes (marcar, preferides, com de completes estan), a la dreta el que falta. */
"use strict";

/* ================================================================== LLISTES */
// amplades fixes perque totes les llistes quedin alineades (abans cada taula s'ajustava al seu contingut)
const COLS_LLISTA = '<colgroup><col style="width:42px"><col><col style="width:64px"><col style="width:60px"><col style="width:76px"></colgroup>';
VISTES.llistes = async () => {
  vista().classList.add("plena");
  vista().innerHTML = capEina("Llistes", "Marca les llistes d'Spotify que vols tenir a la col·lecció; a la dreta, el que et falta de cada una.", "spotify",
    `<button class="btn" id="b-afegeix">${ico("link")}Afegir per enllaç</button><button class="btn" id="b-recarrega">${ico("refresca")}Tornar a llegir</button>`) +
    `<div class="dues"><section class="panell-l" id="portades" aria-label="Les teves llistes"></section><section class="panell-r" id="comparacio" aria-label="Et falten"></section></div>`;
  $("#b-afegeix").onclick = afegeixLlista;
  $("#b-recarrega").onclick = () => carregaLlistes(true);
  carregaLlistes(false);
};

async function carregaLlistes(forca) {
  const cfg = S.ini.config;
  if (!cfg.spotify.client_id || !cfg.spotify.client_secret_posat) {
    $("#portades").innerHTML = `<div class="buit" style="display:grid"><b>Falten les credencials d'Spotify</b><span>Les pots posar a Configuració (hi ha els passos explicats).</span><button class="btn prim" data-cfg="spotify">Anar a Configuració</button></div>`;
    pintaComparacio();
    return;
  }
  if (!S.llistes || forca) {
    $("#portades").innerHTML = `<div class="buit"><div class="vinil gira"><span></span></div><span>Llegint les teves llistes d'Spotify…<br><span class="apagat petit">Si és el primer cop, s'obrirà el navegador perquè donis permís.</span></span></div>`;
    const e = await feina("llistes");
    if (!teResultat(e)) { $("#portades").innerHTML = `<div class="buit" style="display:grid"><b>No he pogut llegir les llistes</b><span class="suau">${h(e && e.error)}</span><button class="btn" onclick="carregaLlistes(true)">Tornar-ho a provar</button></div>`; return; }
    S.llistes = e.resultat.llistes;
    S.seleccio = new Set(e.resultat.seleccionades);
    S.preferides = new Set(e.resultat.preferides || S.ini.config.llistes.preferides || []);
  }
  pintaPortades();
  pintaComparacio();
  if (!S.comparacio && S.seleccio.size && !S.jaComparat && S.ini.carpetes.coleccio) { S.jaComparat = true; compara(); }
}

const llistesVisibles = () => S.llistes.filter((l) => !S.nomesPreferides || S.preferides.has(l.id));
async function desaSeleccio() { await api().desa_seleccio([...S.seleccio]); }

/* La columna de l'esquerra: una fila per llista */
function pintaPortades() {
  if (S.vista !== "llistes" || !$("#portades")) return;
  const comp = S.comparacio ? Object.fromEntries(S.comparacio.llistes.map((l) => [l.id, l])) : {};
  const vis = llistesVisibles();
  $("#portades").innerHTML = `
    <div class="panell-cap"><div class="segment"><button class="${S.nomesPreferides ? "" : "on"}" data-pref="0">Totes <em>${S.llistes.length}</em></button><button class="${S.nomesPreferides ? "on" : ""}" data-pref="1">${ico("estrella")}Preferides <em>${S.preferides.size}</em></button></div></div>
    <div class="panell-cos"><div class="llistes">
    ${vis.length ? "" : `<p class="suau petit" style="margin:8px">Encara no tens cap llista preferida. Clica l'estrella d'una llista per marcar-la.</p>`}
    ${vis.map((l) => {
      const c = comp[l.id];
      const pend = c ? c.falten.filter((t) => !t.ignorada && !t.repetida).length : 0;
      const img = l.liked ? `<span class="ll-img cor">${ico("cor")}</span>` : l.imatge ? `<span class="ll-img" style="background-image:url(&quot;${h(l.imatge)}&quot;)"></span>` : `<span class="ll-img">${ico("llistes")}</span>`;
      const de = l.liked ? "les teves preferides" : l.manual ? "afegida per enllaç" : l.meva ? "teva" : "de " + h(l.propietari);
      return `<label class="ll ${S.seleccio.has(l.id) ? "on" : ""}" title="${h(l.nom)}"><input type="checkbox" data-ll="${h(l.id)}" ${S.seleccio.has(l.id) ? "checked" : ""}>${img}
        <span class="ll-txt"><b>${h(l.nom)}</b><small>${de}${l.total != null ? " · " + num(l.total) : ""}</small>${c ? `<span class="barra ${pend ? "" : "ok"}"><i style="width:${c.total ? (100 * c.tens) / c.total : 0}%"></i></span>` : ""}</span>
        <span class="ll-dreta"><button class="estrella ${S.preferides.has(l.id) ? "on" : ""}" data-estrella="${h(l.id)}" title="${S.preferides.has(l.id) ? "Treure de preferides" : "Marcar com a preferida"}">${ico(S.preferides.has(l.id) ? "estrella" : "estrella-buida")}</button>
          ${c ? `<span class="falta-n ${pend ? "" : "ok"}">${pend ? `falten ${pend}` : "completa"}</span>` : ""}</span></label>`;
    }).join("")}</div></div>
    <div class="panell-peu"><div class="fila petit"><span class="suau"><b style="color:var(--text)" id="n-sel">${S.seleccio.size}</b> marcades</span><span class="espai"></span>${botonsMarca("llistes", true)}</div>
      <button class="btn ${S.comparacio ? "" : "prim"} ple" id="b-compara" ${S.seleccio.size ? "" : "disabled"}>${ico("cerca")}${S.comparacio ? "Tornar a mirar què em falta" : "Mirar què em falta"}</button></div>`;
  $$("[data-pref]").forEach((b) => (b.onclick = () => { S.nomesPreferides = b.dataset.pref === "1"; pintaPortades(); }));
  lligaMarca("llistes", () => llistesVisibles().map((l) => l.id), S.seleccio, async () => { await desaSeleccio(); pintaPortades(); pintaComparacio(); });
  $$("input[data-ll]").forEach((x) => (x.onchange = async () => {
    const id = x.dataset.ll;
    x.checked ? S.seleccio.add(id) : S.seleccio.delete(id);
    x.closest(".ll").classList.toggle("on", x.checked);
    $("#n-sel").textContent = S.seleccio.size;
    $("#b-compara").disabled = !S.seleccio.size;
    await desaSeleccio();
    pintaComparacio();
  }));
  $$("[data-estrella]").forEach((b) => (b.onclick = async (e) => {
    e.preventDefault(); e.stopPropagation();
    const id = b.dataset.estrella;
    S.preferides.has(id) ? S.preferides.delete(id) : S.preferides.add(id);
    await api().desa_preferides([...S.preferides]);
    pintaPortades();
  }));
  $("#b-compara").onclick = compara;
}

async function afegeixLlista() {
  const m = modal(`<h2>Afegir una llista per enllaç</h2><p class="suau">Per a llistes que no surten a la teva biblioteca d'Spotify (d'altres persones o públiques).</p>
    <label class="camp mt"><span>Enllaç de la llista</span><input type="text" id="m-enllac" placeholder="https://open.spotify.com/playlist/..."></label>
    <label class="camp mt"><span>Nom (opcional)</span><input type="text" id="m-nom"></label>
    <div class="fila dreta mt2"><button class="btn fantasma" onclick="tancaModal()">Cancel·lar</button><button class="btn prim" id="m-ok">Afegir</button></div>`);
  $("#m-enllac", m).focus();
  $("#m-ok", m).onclick = async () => {
    const r = await api().afegeix_llista($("#m-enllac").value, $("#m-nom").value);
    if (r.error) return toast(h(r.error), "err");
    tancaModal(); toast("Llista afegida i marcada.", "ok"); carregaLlistes(true);
  };
}

async function compara() {
  if ($("#comparacio")) $("#comparacio").innerHTML = `<div class="buit-gran"><div class="vinil gira"><span></span></div>Llegint les llistes i comparant amb la col·lecció…</div>`;
  S.triades = new Set();
  let vistes = 0;
  const posa = (r) => {
    r.llistes.slice(vistes).forEach((l) => l.falten.forEach((t) => { if (!t.ignorada && !t.repetida) S.triades.add(t.clau); }));
    vistes = r.llistes.length;
    S.comparacio = r;
    // el menu i Inici ho saben al moment
    S.ultimaComp = { quan: Date.now() / 1000, llistes: r.llistes.map((l) => ({ falten: l.falten.filter((t) => !t.ignorada && !t.repetida).length })) };
    actualitzaXips();
    pintaPortades();
    pintaComparacio();
  };
  // cada llista surt tan bon punt s'ha llegit i comparat
  const e = await feina("compara", { ids: [...S.seleccio], _titol: "Mirant què et falta" }, {
    enParcial: (acum) => { if (acum.llistes && acum.llistes.length > vistes) posa({ ...acum, enMarxa: true }); },
  });
  if (!teResultat(e)) { if (!S.comparacio) pintaComparacio(); return; }
  posa(e.resultat);
}

/* La columna de la dreta: el que falta, agrupat per llista */
function pintaComparacio() {
  const c = $("#comparacio");
  if (S.vista !== "llistes" || !c) return;
  if (!S.comparacio) {
    c.innerHTML = `<div class="buit-gran"><div class="vinil"><span></span></div><span>Marca les llistes a l'esquerra i clica <b>Mirar què em falta</b>.<br><span class="apagat petit">Et diré, llista per llista, què tens i què no.</span></span></div>`;
    return;
  }
  // nomes les llistes que encara estan marcades; una canco que es a dues llistes
  // surt nomes a la primera de les marcades (es calcula aqui perque depen de quines ho estan)
  const ll = S.comparacio.llistes.filter((l) => S.seleccio.has(l.id));
  const primera = {};
  ll.forEach((l) => l.falten.forEach((t) => { if (!(t.clau in primera)) primera[t.clau] = l.id; }));
  const ftxt = (S.filtreFalten || "").toLowerCase();
  const passa = (t) => !ftxt || (t.title + " " + (t.artists || []).join(" ")).toLowerCase().includes(ftxt);
  const unica = (l) => l.falten.filter((t) => primera[t.clau] === l.id);
  const falten = (l) => unica(l).filter((t) => (S.mostraIgnorades || !t.ignorada) && passa(t));
  const totes = ll.flatMap(unica);
  const perClau = Object.fromEntries(totes.map((t) => [t.clau, t]));
  const clausVisibles = new Set(totes.filter((t) => !t.ignorada && passa(t)).map((t) => t.clau));
  const disponibles = new Set(totes.filter((t) => !t.ignorada).map((t) => t.clau));
  [...S.triades].forEach((k) => { if (!disponibles.has(k)) S.triades.delete(k); });   // el filtre no desmarca res
  const nFalten = totes.filter((t) => !t.ignorada).length;
  const lesTens = (l) => (l.les_tens || []).filter(passa);
  const filaTens = (t) => `<tr><td></td><td>${canco(t, ` · <span class="ok-t">ja la tens</span>: ${h(t.nom)}`)}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td><td class="acc">${botonsFitxer(t.path, { track: t })}</td></tr>`;
  const filaFalta = (t) => `<tr class="${t.ignorada ? "ignorada" : S.triades.has(t.clau) ? "triada" : ""}"><td><input type="checkbox" data-clau="${h(t.clau)}" ${S.triades.has(t.clau) ? "checked" : ""} ${t.ignorada ? "disabled" : ""}></td>
    <td>${canco(t)}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td>
    <td class="acc">${botoSpotify(t)}<button class="ico" data-ign="${h(t.clau)}" title="${t.ignorada ? "Tornar-la a proposar" : "Ignorar-la: no me la tornis a proposar"}">${ico(t.ignorada ? "refresca" : "amaga")}</button></td></tr>`;
  const grups = ll.filter((l) => falten(l).length || l.avis || (S.mostraTens && lesTens(l).length));
  c.innerHTML = `
    <div class="panell-cap"><h2 class="sec">${S.comparacio.enMarxa ? `<span class="vinil petit gira"><span></span></span>` : ""}Et falten ${num(nFalten)} cançons</h2>
      <label class="cerca-c" style="width:200px">${ico("cerca")}<input type="text" id="c-filtre" placeholder="Filtra per títol o artista" value="${h(S.filtreFalten || "")}"></label><span class="espai"></span>
      <label class="opc"><span class="interruptor"><input type="checkbox" id="c-tens" ${S.mostraTens ? "checked" : ""}><i></i></span>Les que ja tinc</label>
      <label class="opc"><span class="interruptor"><input type="checkbox" id="c-ign" ${S.mostraIgnorades ? "checked" : ""}><i></i></span>Ignorades</label></div>
    <div class="panell-cos">
    ${grups.map((l) => `
      <details class="grup-ll" open><summary><b>${h(l.nom)}</b><span class="suau petit num">${num(l.tens)} de ${num(l.total)}</span><span class="barra"><i style="width:${l.total ? (100 * l.tens) / l.total : 0}%"></i></span>${l.avis ? `<span class="etiqueta avis" title="${h(l.avis)}">${h(l.avis.slice(0, 60))}</span>` : ""}<span class="espai"></span><span class="etiqueta">${falten(l).length} per baixar</span></summary>
      <table class="taula fixa">${COLS_LLISTA}<tbody>${falten(l).map(filaFalta).join("")}${S.mostraTens ? lesTens(l).map(filaTens).join("") : ""}</tbody></table></details>`).join("")
      || `<div class="buit">${ico("check")}${ll.length ? "No et falta res de les llistes marcades." : "Marca alguna llista a l'esquerra."}</div>`}</div>
    <div class="barra-accio"><span class="compte"><b id="n-triades">${S.triades.size}</b> cançons triades</span>${botonsMarca("falten", true)}<span class="sep-v"></span>
      <label class="opc" title="Si Soulseek no la troba, prova les descàrregues gratuïtes de SoundCloud"><input type="checkbox" id="c-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label>
      <span class="espai"></span><button class="btn prim gran" id="c-baixa" ${S.triades.size ? "" : "disabled"}>${ico("baixa")}Baixar les triades</button></div>`;
  $$("input[data-clau]").forEach((x) => (x.onchange = () => {
    x.checked ? S.triades.add(x.dataset.clau) : S.triades.delete(x.dataset.clau);
    x.closest("tr").classList.toggle("triada", x.checked);
    $("#n-triades").textContent = S.triades.size; $("#c-baixa").disabled = !S.triades.size;
  }));
  $("#c-ign").onchange = (e) => { S.mostraIgnorades = e.target.checked; pintaComparacio(); };
  $("#c-filtre").oninput = (e) => {
    S.filtreFalten = e.target.value;
    clearTimeout(S._cf);
    S._cf = setTimeout(() => { pintaComparacio(); const x = $("#c-filtre"); x.focus(); x.setSelectionRange(x.value.length, x.value.length); }, 250);
  };
  $("#c-tens").onchange = (e) => { S.mostraTens = e.target.checked; pintaComparacio(); };
  lligaMarca("falten", () => [...clausVisibles], S.triades, pintaComparacio);
  $$("[data-ign]").forEach((b) => (b.onclick = async () => {
    const t = perClau[b.dataset.ign];
    const si = !t.ignorada;
    await api().ignora([t], si);
    S.comparacio.llistes.forEach((l) => l.falten.forEach((x) => { if (x.clau === t.clau) x.ignorada = si; }));
    if (si) S.triades.delete(t.clau);
    pintaComparacio();
  }));
  $("#c-baixa").onclick = async () => {
    const tracks = [...S.triades].map((k) => perClau[k]).filter(Boolean);
    if (!tracks.length) return toast("No has triat cap cançó.", "avis");
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: { soundcloud: $("#c-sc") ? $("#c-sc").checked : true }, _titol: `Baixant ${tracks.length} cançons` });
    if (teResultat(e)) { S.comparacio = null; S.tauler = null; avisFet(`${e.resultat.fets.length} cançons noves a ${h(S.ini.noms.noves)}.`); }
  };
}
function avisFet(t) { toast("<b>Fet!</b> " + t, "ok"); }
