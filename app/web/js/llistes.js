/* Musica - llistes.js
   Llistes d'Spotify i "Mirar que em falta". */
"use strict";

/* ================================================================== LLISTES */
// amplades fixes perque totes les llistes quedin alineades (abans cada taula s'ajustava al seu contingut)
const COLS_LLISTA = '<colgroup><col style="width:40px"><col><col style="width:70px"><col style="width:64px"><col style="width:200px"></colgroup>';
/* Les d'Spotify (d'on es baixa) i, a dins (DJ + genere al menu), les teves (regles 69 i 71) */
VISTES.llistes = async (quina) => {
  const dj = quina === "dj";
  vista().innerHTML = `<div class="cap"><div><p>${dj ? "La teva col·lecció repartida per gèneres, a Spotify i al rekordbox." : "Marca les llistes d'Spotify d'on vols baixar: «Posa'm al dia» en baixa sempre el que hi falta."}</p></div>
      <div class="accions">${dj ? "" : `<button class="btn" id="b-afegeix">${ico("link")}Afegir per enllaç</button>`}<button class="ico" id="ll-menu" data-menu-b title="Més coses" aria-haspopup="menu"><b class="punts3">···</b></button></div></div>
    ${dj ? `<div class="targeta mb" id="g-dj"></div><div class="targeta" id="g-llista"></div>` : `<div id="tretes"></div><div id="portades"></div><div id="comparacio"></div>`}`;
  $("#ll-menu").onclick = (ev) => obreMenu(ev.currentTarget, [
    !dj && ["refresca", "Tornar a llegir les llistes", () => carregaLlistes(true)],
    ["spotify", "Connexió amb Spotify", () => mostra("config", "spotify")],
  ]);
  if (!dj) { $("#b-afegeix").onclick = afegeixLlista; pintaTretes(); miraTretes(); return carregaLlistes(false); }
  if (!S.genFam) S.genFam = await api().families_generes();
  // sense llista de generes, primer s'ha de fer
  if (!teLlista() && $("#g-llista")) $("#g-dj").before($("#g-llista"));
  pintaDJ(); pintaLlistaGeneres();
};

async function carregaLlistes(forca) {
  const cfg = S.ini.config;
  const senseApp = !cfg.spotify.client_id || !cfg.spotify.client_secret_posat;
  if (senseApp && !cfg.spotify.sense && !(cfg.llistes.manuals || []).length) {
    $("#portades").innerHTML = `<div class="targeta"><h2>Falten les credencials d'Spotify</h2><p class="suau">Les pots posar a Configuració (hi ha els passos explicats).</p><button class="btn prim" data-cfg="spotify">Anar a Configuració</button></div>`;
    return;
  }
  if (!S.llistes || forca) {
    $("#portades").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Llegint les teves llistes d'Spotify...<br><span class="apagat petit">Si és el primer cop, s'obrirà el navegador perquè donis permís.</span></div>`;
    const e = await feina("llistes");
    if (!teResultat(e)) { $("#portades").innerHTML = `<div class="targeta"><h2>No he pogut llegir les llistes</h2><p class="suau">${h(e && e.error)}</p><button class="btn" onclick="carregaLlistes(true)">Tornar-ho a provar</button></div>`; return; }
    S.llistes = e.resultat.llistes;
    S.senseSpotify = !!e.resultat.sense_spotify;
    S.seleccio = new Set(e.resultat.seleccionades);
  }
  pintaPortades();
  if (S.comparacio) pintaComparacio();
  else if (S.seleccio.size && !S.jaComparat && S.ini.carpetes.coleccio) { S.jaComparat = true; compara(); }
}

// que es veu: les marcades (si n'hi ha) o totes. Una que desmarques no desapareix de cop. (L'estrella de
// "preferides" es va treure: nomes filtrava i es confonia amb marcar-les, que es el que fa baixar)
const veuLlistes = () => S.veuLlistes || (S.seleccio.size ? "seg" : "totes");
const llistesVisibles = () => { const v = veuLlistes(); return S.llistes.filter((l) => v === "totes" || S.seleccio.has(l.id) || (S.desmarcades || new Set()).has(l.id)); };
async function desaSeleccio() { await api().desa_seleccio([...S.seleccio]); }

function pintaPortades() {
  if (!$("#portades")) return;
  const comp = S.comparacio ? Object.fromEntries(S.comparacio.llistes.map((l) => [l.id, l])) : {};
  const vis = llistesVisibles();
  $("#portades").innerHTML = `
    ${S.senseSpotify ? `<div class="info-caixa mb fila"><div>Sense connectar Spotify: aquí surten les llistes que afegeixes amb <b>Afegir per enllaç</b> (han de ser públiques; se'n llegeixen fins a 100 cançons). ${S.llistes.length ? "" : "Encara no n'has afegit cap."}</div><span class="espai"></span><button class="btn" data-cfg="spotify">Connectar Spotify</button></div>` : ""}
    <div class="fila mb"><div class="segment">${[["seg", `Les que baixo (${S.seleccio.size})`], ["totes", `Totes les del meu Spotify (${S.llistes.length})`]].map(([v, t]) => `<button class="${veuLlistes() === v ? "on" : ""}" data-veull="${v}">${t}</button>`).join("")}</div>
      <span class="espai"></span>${veuLlistes() === "seg" ? "" : botonsMarca("llistes")}</div>
    ${vis.length ? "" : `<div class="targeta suau">Encara no en baixes cap: mira-les totes i marca les que vulguis.</div>`}
    <div class="portades ${S.comparacio ? "compactes" : ""}">${vis.map((l) => {
      const c = comp[l.id];
      const pend = c ? c.falten.filter((t) => !t.ignorada && !t.repetida && !t.per_triar).length : 0;
      const img = l.liked ? `<div class="img cor">${ico("cor")}</div>` : l.imatge ? `<div class="img" style="background-image:url(&quot;${h(l.imatge)}&quot;)"></div>` : `<div class="img buida">${ico("llistes")}</div>`;
      return `<div class="portada ${S.seleccio.has(l.id) ? "on" : ""}" data-id="${h(l.id)}" title="Clica per marcar-la o desmarcar-la">${img}
        <span class="marc">${ico("check")}</span>
        <div class="nom" title="${h(l.nom)}">${h(l.nom)}</div>
        <div class="de">${l.liked ? "les del cor d'Spotify" : l.manual ? "afegida per enllaç" : (l.meva ? "teva" : "de " + h(l.propietari))}${l.total != null ? " · " + num(l.total) : ""}</div>
        ${c ? `<div class="completesa"><div class="pista"><i style="width:${c.total ? (100 * c.tens) / c.total : 0}%"></i></div><div class="apagat petit" style="margin-top:4px">${num(c.tens)} de ${num(c.total)} · ${pend ? `<b style="color:var(--mag)">en falten ${pend}</b>` : "<span style='color:var(--ok)'>completa</span>"}</div></div>` : ""}
      </div>`;
    }).join("")}</div>
    <div class="barra-accio ${S.comparacio ? "estatica" : ""}"><span class="suau"><b style="color:var(--text)" id="n-sel">${S.seleccio.size}</b> llistes marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="b-compara" ${S.seleccio.size ? "" : "disabled"}>${ico("cerca")}Mirar què em falta</button></div>`;
  $$("[data-veull]").forEach((b) => (b.onclick = () => { S.veuLlistes = b.dataset.veull; S.desmarcades = null; pintaPortades(); }));
  lligaMarca("llistes", () => llistesVisibles().map((l) => l.id), S.seleccio, async () => { await desaSeleccio(); pintaPortades(); pintaComparacio(); });
  $$(".portada").forEach((p) => (p.onclick = async () => {
    const id = p.dataset.id;
    S.veuLlistes = veuLlistes();          // que la pantalla no salti en marcar la primera o treure l'ultima
    if (S.seleccio.has(id)) { S.seleccio.delete(id); (S.desmarcades = S.desmarcades || new Set()).add(id); } else S.seleccio.add(id);
    if ($('[data-veull="seg"]')) $('[data-veull="seg"]').textContent = `Les que baixo (${S.seleccio.size})`;
    p.classList.toggle("on");
    $("#n-sel").textContent = S.seleccio.size;
    $("#b-compara").disabled = !S.seleccio.size;
    await desaSeleccio();
    pintaComparacio();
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
  if (!$("#comparacio")) return;
  $("#comparacio").innerHTML = `<div class="targeta buit-gran mt"><div class="vinil gira"><span></span></div>Llegint les llistes i comparant amb la col·lecció...</div>`;
  S.triades = new Set();
  let vistes = 0;
  const posa = (r) => {
    r.llistes.slice(vistes).forEach((l) => l.falten.forEach((t) => { if (!t.ignorada && !t.repetida && !t.per_triar && !t.altra_versio) S.triades.add(t.clau); }));
    vistes = r.llistes.length;
    S.comparacio = r;
    pintaPortades();
    pintaComparacio();
  };
  // cada llista surt tan bon punt s'ha llegit i comparat
  const e = await feina("compara", { ids: [...S.seleccio], _titol: "Mirant què et falta" }, {
    enParcial: (acum) => { if (acum.llistes && acum.llistes.length > vistes) posa({ ...acum, enMarxa: true }); },
  });
  if (!teResultat(e)) { if (!S.comparacio) $("#comparacio").innerHTML = ""; return; }
  posa(e.resultat);
  if (await miraTretes()) return;         // el que has tret surt a dalt: la pantalla no salta a sota
  const c = $("#comparacio");
  if (c) c.scrollIntoView({ behavior: "smooth", block: "start" });
}

/* Les que has tret d'Spotify i encara tens (regla 74). Cap de marcada: res s'esborra sense que ho triïs */
function pintaTretes() {
  const on = $("#tretes"), ll = S.tretes || [];
  if (!on) return;
  if (!ll.length) { on.innerHTML = ""; return; }
  const M = S.tretesTriades = new Set([...(S.tretesTriades || [])].filter((k) => ll.some((t) => t.clau === k)));
  on.innerHTML = `<div class="targeta mb">
    <div class="fila mb"><div class="ara-txt"><h2>Les has tret d'Spotify i encara les tens (${num(ll.length)})</h2>
      <p class="suau">Ja no són a cap de les llistes que baixes, o les has tret d'una llista «DJ». Marca-les i digues què en faig.${ll.length > 15 ? " <b>Si les has passat a una altra llista</b>, marca aquella llista aquí sota i torna a «Mirar què em falta»: desapareixeran d'aquí." : ""}</p></div>${botonsMarca("tretes")}</div>
    <div class="tretes-t"><table class="taula fixa"><colgroup><col style="width:40px"><col><col style="width:26%"><col style="width:84px"><col style="width:130px"></colgroup>
    <thead><tr><th></th><th>Cançó</th><th>Treta de</th><th class="num">Durada</th><th></th></tr></thead><tbody>${ll.map((t) => `<tr><td><input type="checkbox" data-treta="${h(t.clau)}" ${M.has(t.clau) ? "checked" : ""}></td>
      <td>${canco(t, [t.genere, t.energia].filter(Boolean).map((x) => " · " + h(x)).join(""))}</td><td><div class="canco"><div class="txt"><div class="t treta-de">${h(t.llistes.join(", "))}</div><div class="a">la tens a ${h(t.lloc)}</div></div></div></td><td class="num apagat">${mmss(t.dur)}</td>
      <td class="acc">${botonsFitxer(t.path, { track: t, espectre: false, rebusca: false, mp3tag: false })}</td></tr>`).join("")}</tbody></table></div>
    <div class="fila mt"><span class="suau"><b style="color:var(--text)" id="n-tretes">${M.size}</b> marcades</span><span class="espai"></span>
      <button class="btn" id="tr-queda">${ico("check")}Me les quedo</button><button class="btn perill" id="tr-fora">${ico("paperera")}Eliminar-les del PC</button></div></div>`;
  marcaSonant();
  const botons = () => { $("#n-tretes").textContent = M.size; $("#tr-queda").disabled = $("#tr-fora").disabled = !M.size; };
  botons();
  $$("[data-treta]").forEach((x) => (x.onchange = () => { x.checked ? M.add(x.dataset.treta) : M.delete(x.dataset.treta); botons(); }));
  lligaMarca("tretes", () => ll.map((t) => t.clau), M, pintaTretes);
  $("#tr-queda").onclick = async () => { const n = M.size; await api().tretes_queda([...M]); toast(`${n === 1 ? "Te la quedes" : `Te'n quedes ${num(n)}`}: no t'ho torno a preguntar.`, "ok"); miraTretes(); };
  $("#tr-fora").onclick = () => noMagrada(ll.filter((t) => M.has(t.clau)).map((t) => t.path), true);
}

// boto amb text que fa sonar una canco (marcaSonant el torna a pintar mentre sona: per aixo el data-text)
const botoText = (icona, attr, val, text, titol) => `<button class="btn petit ${attr === "data-spotify" ? "sp-verd" : ""}" ${attr}='${q(val)}' data-text="${h(text)}" title="${h(titol)}">${ico(icona)}${h(text)}</button>`;
function pintaComparacio() {
  if (!S.comparacio || !$("#comparacio")) return;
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
  const clausVisibles = new Set(totes.filter((t) => !t.ignorada && !t.altra_versio && passa(t)).map((t) => t.clau));
  const disponibles = new Set(totes.filter((t) => !t.ignorada && !t.per_triar).map((t) => t.clau));
  [...S.triades].forEach((k) => { if (!disponibles.has(k)) S.triades.delete(k); });   // el filtre no desmarca res
  const nFalten = totes.filter((t) => !t.ignorada && !t.per_triar && !t.altra_versio).length, nAltra = totes.filter((t) => !t.ignorada && !t.per_triar && t.altra_versio).length;
  const lesTens = (l) => (l.les_tens || []).filter(passa);
  const filaTens = (t) => `<tr><td></td><td>${canco(t, ` · <span style="color:var(--ok)">ja la tens</span>: ${h(t.nom)}`)}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td><td class="acc">${botonsFitxer(t.path, { track: t })}</td></tr>`;
  // en tens una altra versio (l'original i la llista porta el remix...): s'escolten l'una rere l'altra i es decideix
  const compara2 = (t) => `<tr class="det ll-altra"><td></td><td colspan="4"><div class="dl"><span class="dl-t">En tens una altra versió: <b>${h(t.altra_versio.replace(/\.\w{2,4}$/, ""))}</b><small>Escolta-les totes dues. Si també vols la de la llista, marca-la.</small></span>
      ${botoText("play", "data-play", t.altra_path, `La teva${t.altra_dur ? " · " + mmss(t.altra_dur) : ""}`, "Escoltar el fitxer que tens")}${botoText("spotify", "data-spotify", dadesSp(t), `La de la llista · ${mmss(t.dur)}`, "Escoltar-ne un tros de 30 s d'Spotify")}
      <button class="btn petit fantasma" data-ign="${h(t.clau)}" title="No la baixo ni te la torno a proposar">Ja em va bé la meva</button></div></td></tr>`;
  const filaFalta = (t) => (t.altra_versio && !t.per_triar && !t.ignorada ? filaFalta1(t, "amb-det") + compara2(t) : filaFalta1(t));
  const filaFalta1 = (t, cls = "") => `<tr class="${cls} ${t.ignorada ? "ignorada" : ""}"><td><input type="checkbox" data-clau="${h(t.clau)}" ${S.triades.has(t.clau) && !t.per_triar ? "checked" : ""} ${t.ignorada || t.per_triar ? "disabled" : ""}></td>
    <td>${canco(t, t.per_triar ? ` · <span style="color:var(--avis)" title="Ja la vaig trobar amb un nom més simple: tria-la a Revisar">té opcions per triar</span>` : "")}</td><td class="num apagat">${mmss(t.dur)}</td><td class="num apagat">${h(t.year || "")}</td>
    <td class="acc">${botoSpotify(t)}<button class="ico" data-ign="${h(t.clau)}" title="${t.ignorada ? "Tornar-la a proposar" : "Ignorar-la: no me la tornis a proposar"}">${ico(t.ignorada ? "refresca" : "amaga")}</button></td></tr>`;
  $("#comparacio").innerHTML = ll.length ? `
    <div class="fila mt2 mb"><h2 style="margin:0">Et falten ${num(nFalten)} cançons</h2>${nAltra ? `<span class="suau petit" title="Tens l'original i la llista porta un remix, o al revés. Surten sense marcar.">i ${num(nAltra)} en una altra versió</span>` : ""}
      <input type="text" id="c-filtre" placeholder="Filtra-les" value="${h(S.filtreFalten || "")}" style="width:150px"><span class="espai"></span>
      <label class="fila petit suau"><input type="checkbox" id="c-tens" ${S.mostraTens ? "checked" : ""}>Les que ja tinc</label>
      <label class="fila petit suau"><input type="checkbox" id="c-ign" ${S.mostraIgnorades ? "checked" : ""}>Ignorades</label>
      ${botonsMarca("falten")}</div>
    ${ll.filter((l) => falten(l).length || l.avis || l.error || (S.mostraTens && lesTens(l).length)).map((l) => `
      <details class="grup" open><summary><b>${h(l.nom)}</b><span class="suau petit">${num(l.tens)} de ${num(l.total)}</span><div class="pista"><i style="width:${l.total ? (100 * l.tens) / l.total : 0}%"></i></div>${l.avis ? `<span class="etiqueta avis" title="${h(l.avis)}">${h(l.avis.slice(0, 60))}</span>` : ""}<span class="espai"></span>${l.error ? `<span class="etiqueta err" title="${h(l.error)}">no l'he pogut llegir: torna-ho a provar</span>` : `<span class="etiqueta">${falten(l).filter((t) => !t.altra_versio).length} per baixar</span>`}</summary>
      <div class="dins"><table class="taula fixa">${COLS_LLISTA}<tbody>${falten(l).map(filaFalta).join("")}${S.mostraTens ? lesTens(l).map(filaTens).join("") : ""}</tbody></table></div></details>`).join("")}
    <div class="barra-accio"><span class="suau"><b style="color:var(--text)" id="n-triades">${S.triades.size}</b> cançons triades</span>
      <label class="fila petit suau" title="Si Soulseek no la troba, prova les descàrregues gratuïtes de SoundCloud"><input type="checkbox" id="c-sc" ${S.ini.config.fonts.soundcloud ? "checked" : ""}>També SoundCloud</label>
      <span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les triades</button></div>` : "";
  if (!ll.length) return;
  marcaSonant();
  $$("input[data-clau]").forEach((x) => (x.onchange = () => { x.checked ? S.triades.add(x.dataset.clau) : S.triades.delete(x.dataset.clau); $("#n-triades").textContent = S.triades.size; }));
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
    const opcions = { soundcloud: $("#c-sc") ? $("#c-sc").checked : true };   // abans de canviar de pantalla
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions, _titol: `Baixant ${tracks.length} cançons` });
    if (teResultat(e)) { S.comparacio = null; S.tauler = null; avisFet(`${e.resultat.fets.length} cançons noves a ${h(S.ini.noms.noves)}.`); }
  };
}
function avisFet(t) { toast("<b>Fet!</b> " + t, "ok"); }
