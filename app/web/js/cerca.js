/* Musica - cerca.js
   El buscador de dalt (regla 69): primer la teva musica, al moment, i si no la tens te la busca per
   baixar-la (Spotify i Soulseek). I on es pot comprar una canco. */
"use strict";

/* On es pot comprar o baixar (enllac de cerca a cada botiga). El preu i si hi es
   no es poden saber de manera fiable: cap d'aquestes botigues te una API oberta. */
const BOTIGUES = {
  beatport: { nom: "Beatport", que: "compra · mp3, WAV, AIFF", url: (q) => "https://www.beatport.com/search?q=" + q },
  traxsource: { nom: "Traxsource", que: "compra · house, soulful, afro", url: (q) => "https://www.traxsource.com/search?term=" + q },
  bandcamp: { nom: "Bandcamp", que: "compra directa a l'artista · sovint FLAC", url: (q) => "https://bandcamp.com/search?item_type=t&q=" + q },
  juno: { nom: "Juno Download", que: "compra · electrònica", url: (q) => "https://www.junodownload.com/search/?q%5Ball%5D%5B%5D=" + q },
  itunes: { nom: "Apple Music / iTunes", que: "compra · AAC 256 (no mp3)", url: (q) => "https://music.apple.com/search?term=" + q },
  soundcloud: { nom: "SoundCloud", que: "a vegades descàrrega gratis", url: (q) => "https://soundcloud.com/search/sounds?q=" + q },
  djcity: { nom: "DJcity", que: "subscripció (record pool)", url: () => "https://www.djcity.com/" },
  zipdj: { nom: "ZIPDJ", que: "subscripció (record pool)", url: () => "https://www.zipdj.com/" },
  volumo: { nom: "VOLUMO", que: "subscripció · underground", url: () => "https://www.volumo.com/" },
};
function mostraBotigues(t) {
  const qq = encodeURIComponent(`${(t.artists || [t.artista || ""])[0] || ""} ${(t.title || t.titol || "").replace(/[\(\[].*$/, "")}`.trim());
  const on = (S.ini.config.botigues || Object.keys(BOTIGUES)).filter((k) => BOTIGUES[k]);
  modal(`<div class="fila mb"><h2 style="margin:0">On la pots aconseguir</h2><span class="espai"></span><button class="ico" onclick="tancaModal()">${ico("x")}</button></div>
    <div class="mb">${canco(t)}</div>
    ${t.tens ? `<div class="info-caixa mb fila"><span>${ico("check")} <b>Ja la tens</b>${t.path ? `: <span class="mono petit">${h(t.path)}</span>` : ""}</span><span class="espai"></span>${t.path ? botonsFitxer(t.path, { spotify: false, rebusca: false }) : ""}</div>` : ""}
    <div class="botigues">${on.map((k) => `<a class="botiga" data-url="${h(BOTIGUES[k].url(qq))}">${ico("cistella")}<span><b>${h(BOTIGUES[k].nom)}</b><br><small>${h(BOTIGUES[k].que)}</small></span></a>`).join("")}</div>
    <p class="apagat petit mt">Les botigues obren la cerca amb aquesta cançó; les de subscripció obren la web (cal entrar-hi amb el teu compte). Quines surten es tria a Configuració › Botigues.</p>`, { ample: true });
}

/* ================================================================== EL BUSCADOR DE DALT */
const ON_ES = { coleccio: "Col·lecció", noves: "Per revisar", remixos: "Per revisar" };
function lligaBuscador() {
  const camp = $("#cd-text"), llista = $("#cd-res");
  let torn = 0;
  const tanca = () => { llista.hidden = true; camp.setAttribute("aria-expanded", "false"); };
  const obre = async () => {
    const t = camp.value.trim(), meu = ++torn;
    $("#cd-treu").hidden = !camp.value;
    if (t.length < 2) return tanca();
    const r = esEnllac(t) ? { total: 0, cancons: [] } : await api().cerca_meva(t, 7);
    if (meu !== torn || document.activeElement !== camp && !llista.contains(document.activeElement)) return;     // ja s'ha escrit una altra cosa
    llista.innerHTML = (r.total ? `<div class="cd-t">A la teva música</div>` + r.cancons.map((f) => `<div class="cd-f"><button class="cd-nom" data-cd-veure="${h(f.titol || f.nom)}" title="Veure-la amb totes les opcions"><b>${h(f.titol || f.nom)}</b><small>${h([f.artista, f.genere, f.energia, ON_ES[f.lloc]].filter(Boolean).join(" · "))}</small></button>${khzNum(f.khz, S.ini.config.qualitat.khz_minim)}${jugaBoto(f.path)}</div>`).join("") +
        (r.total > r.cancons.length ? `<button class="cd-b" data-cd-tot>${ico("biblioteca")}<span>Veure les ${num(r.total)}</span></button>` : "") : esEnllac(t) ? "" : `<div class="cd-t">No la tens.</div>`) +
      `${r.total ? `<div class="cd-sep"></div>` : ""}<button class="cd-b" data-cd-baixa>${ico("baixa")}<span>${esEnllac(t) ? "Obrir aquest enllaç per baixar-ne les cançons" : `Buscar <b>«${h(t)}»</b> per baixar-la`}</span><kbd>Intro</kbd></button>`;
    llista.hidden = false; camp.setAttribute("aria-expanded", "true");
    marcaSonant();
    $$("[data-cd-veure]", llista).forEach((b) => (b.onclick = () => { tanca(); mostra("cerca", { text: b.dataset.cdVeure }); }));
    if ($("[data-cd-tot]", llista)) $("[data-cd-tot]", llista).onclick = () => { tanca(); mostra("cerca", { text: t }); };
    $("[data-cd-baixa]", llista).onclick = () => { tanca(); mostra("cerca", { text: t, baixar: true }); };
  };
  camp.oninput = () => { clearTimeout(S._cd); S._cd = setTimeout(obre, 140); $("#cd-treu").hidden = !camp.value; };
  camp.onfocus = () => { if (camp.value.trim().length > 1) obre(); };
  camp.onkeydown = (ev) => {
    if (ev.key === "Enter" && camp.value.trim()) { clearTimeout(S._cd); torn++; tanca(); mostra("cerca", { text: camp.value.trim(), baixar: true }); }
    else if (ev.key === "Escape") { torn++; tanca(); camp.blur(); }
    else if (ev.key === "ArrowDown" && !llista.hidden) { ev.preventDefault(); const p = $("button:not(.ico)", llista); if (p) p.focus(); }
  };
  llista.onkeydown = (ev) => {
    if (ev.key === "Escape") { tanca(); return camp.focus(); }
    if (ev.key !== "ArrowDown" && ev.key !== "ArrowUp") return;
    const b = $$("button:not(.ico)", llista), i = b.indexOf(document.activeElement) + (ev.key === "ArrowDown" ? 1 : -1);
    ev.preventDefault(); (i < 0 ? camp : b[Math.min(i, b.length - 1)]).focus();
  };
  $("#cd-treu").onclick = () => { camp.value = ""; torn++; $("#cd-treu").hidden = true; tanca(); camp.focus(); };
  document.addEventListener("mousedown", (ev) => { if (!ev.target.closest(".cd-camp, #cd-res")) { torn++; tanca(); } });
  document.addEventListener("keydown", (ev) => { if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "f" && $("#modal").hidden) { ev.preventDefault(); camp.focus(); camp.select(); } });
}
const esEnllac = (t) => /spotify\.com|^spotify:/.test(t);

/* Els resultats. que = {text, baixar}: baixar = tambe a Spotify (si no, nomes quan es demana) */
VISTES.cerca = async (que) => {
  if (que && que.text != null) {
    if (que.text !== S.cercaText) { S.cerca = null; S.soulseek = null; S.etiquetarCom = null; S.soulseekQ = ""; }
    S.cercaText = que.text; S.cercaMevaDe = que.text;
  }
  const t = S.cercaMevaDe || "", senseSp = !S.ini.config.spotify.client_id || S.ini.config.spotify.sense;
  $("#cd-text").value = t; $("#cd-treu").hidden = !t;
  vista().innerHTML = `<div class="cap"><div>${t ? `<h2>«${h(t.length > 70 ? t.slice(0, 70) + "…" : t)}»</h2>` : ""}<p>${t ? "Primer el que ja tens; a sota, per baixar-la." : "Escriu el títol o l'artista a la caixa de dalt i clica Intro: primer surt el que ja tens i, a sota, per baixar-la."}</p></div></div>
    <div id="c-meva" class="mb"></div>
    <div id="c-res" class="mb"></div>
    <div id="s-res" class="mb"></div>
    <details class="desplegable mb" id="s-caixa" ${S.etiquetarCom || senseSp || S.soulseek ? "open" : ""}><summary>Buscar-la directament a Soulseek i triar el fitxer</summary>
      <div class="fila mt"><input type="text" id="s-q" style="flex:1" placeholder="artista títol" value="${h(S.soulseekQ || (esEnllac(t) ? "" : t))}"><button class="btn" id="s-busca">${ico("cerca")}Buscar a Soulseek</button></div>
      <label class="fila petit suau mt"><input type="checkbox" id="s-tots">Ensenya'm també els que no són mp3 de ${h(S.ini.config.qualitat.kbps_minim)} kbps</label>
      <div id="s-etiq" class="mt"></div></details>
    <details class="desplegable" id="c-caixa" ${t ? "" : "open"}><summary>Buscar-ne moltes de cop, o per enllaç d'Spotify</summary>
      <textarea id="c-text" class="mt" placeholder="Una per línia:&#10;Artista - Títol&#10;https://open.spotify.com/track/...&#10;https://open.spotify.com/album/...">${h(S.cercaText || "")}</textarea>
      <div class="fila mt"><span class="apagat petit">Accepta enllaços de cançons, àlbums i llistes.</span><span class="espai"></span><button class="btn" id="c-busca">${ico("cerca")}Buscar-les a Spotify</button></div></details>`;
  $("#c-busca").onclick = () => { S.cercaText = $("#c-text").value; cercaSpotify(); vista().scrollTop = 0; };
  $("#s-busca").onclick = cercaSoulseek;
  $("#s-q").onkeydown = (e) => { if (e.key === "Enter") cercaSoulseek(); };
  if (!t) $("#cd-text").focus();
  pintaEtiquetarCom();
  if (S.soulseek) pintaSoulseek();
  if (t && !esEnllac(t)) {
    S.meva = await api().cerca_meva(t);
    if (S.vista !== "cerca" || S.cercaMevaDe !== t) return;
    pintaMeva();
  }
  if (S.cerca) pintaCerca();
  else if (que && que.baixar && !senseSp) cercaSpotify();
  else if (que && que.baixar && !esEnllac(t)) cercaSoulseek();
  else if (t && !S.etiquetarCom) {
    $("#c-res").innerHTML = `<button class="btn" id="c-vull">${ico("baixa")}Buscar «${h(t)}» per baixar-la</button>`;
    $("#c-vull").onclick = () => (senseSp ? cercaSoulseek() : cercaSpotify());
  }
};
function pintaMeva() {
  const r = S.meva, c = $("#c-meva"), m = S.ini.config.qualitat.khz_minim;
  if (!c || !r) return;
  c.innerHTML = r.total ? `<div class="fila mb"><h2 style="margin:0">A la teva música <span class="sec-n">${num(r.total)}</span></h2><span class="espai"></span><button class="btn petit" id="c-bib">${ico("biblioteca")}Corregir-les a Biblioteca</button></div>
    <div class="targeta ap-taula"><table class="taula moure cancons nomes"><colgroup><col class="c-titol"><col class="c-artista"><col class="c-energia"><col class="c-genere"><col class="c-any"><col class="c-khz"><col class="c-estat"><col class="c-acc ${S.ini.programes.mp3tag ? "vuit" : ""}"></colgroup><tbody>
    ${r.cancons.map((f) => `<tr><td><span class="talla"><b>${h(f.titol || f.nom)}</b></span></td><td><span class="talla">${h(f.artista)}</span></td><td>${h(f.energia)}</td><td><span class="talla">${h(f.genere)}</span></td><td class="c-any">${h(f.any)}</td><td class="c-khz">${khzNum(f.khz, m, f.path)}</td><td class="c-estat"><span class="etiqueta">${ON_ES[f.lloc] || ""}</span></td>
      <td class="acc"><div class="bots">${botonsFitxer(f.path, { track: { artista: f.artista, titol: f.titol }, remixa: !esRemix(f) && f.titol && f.artista ? { path: f.path, artista: f.artista, titol: f.titol } : null, treu: true })}</div></td></tr>`).join("")}</tbody></table>
      ${r.total > r.cancons.length ? `<p class="apagat petit" style="padding:8px 6px 2px">Mostrant ${r.cancons.length} de ${num(r.total)}. Escriu alguna paraula més, o mira-les a Biblioteca.</p>` : ""}</div>` : `<div class="info-caixa">No tens cap cançó que es digui així.</div>`;
  if ($("#c-bib")) $("#c-bib").onclick = () => {
    const llocs = [...new Set(r.cancons.map((f) => f.lloc))];
    estatCarpetes("bib", ["coleccio"]);
    posaCarpetes("bib", [...new Set([...S.carp.bib.sel, ...llocs])]);
    S.moureText = S.cercaMevaDe; S.moureFiltre = "totes";
    mostra("moure");
  };
  mesuraPendents(); marcaSonant();
}
function pintaEtiquetarCom() {
  const t = S.etiquetarCom;
  $("#s-etiq").innerHTML = t ? `<div class="info-caixa fila">${canco(t)}<span class="espai"></span><span class="petit suau">El que baixis d'aquí s'etiquetarà com aquesta cançó</span><button class="ico" id="s-treu" title="Treure">${ico("x")}</button></div>` : "";
  if ($("#s-treu")) $("#s-treu").onclick = () => { S.etiquetarCom = null; pintaEtiquetarCom(); };
}
async function cercaSpotify() {
  if (!(S.cercaText || "").trim()) return;
  const meva = (S.nCerca = (S.nCerca || 0) + 1);        // si mentrestant en busques una altra, aquesta ja no es pinta
  $("#c-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant a Spotify...</div>`;
  S.cerca = null; S.cercaTriades = {};
  const posa = (linies) => {
    if (meva !== S.nCerca) return;
    const abans = S.cerca ? S.cerca.length : 0;
    linies.slice(abans).forEach((l, j) => { if (l.candidats.length && !l.candidats[0].tens) S.cercaTriades[abans + j] = 0; });
    S.cerca = linies;
    if (S.vista === "cerca") pintaCerca();
  };
  // cada linia surt tan bon punt s'ha trobat
  const e = await feina("cerca_spotify", { text: S.cercaText }, { enParcial: (acum) => meva === S.nCerca && acum.linies && acum.linies.length > (S.cerca ? S.cerca.length : 0) && posa(acum.linies) });
  if (meva !== S.nCerca) return;
  if (!teResultat(e)) { if (!S.cerca && $("#c-res")) $("#c-res").innerHTML = `<div class="info-caixa">No ho he pogut buscar a Spotify${e && e.error ? `: ${h(e.error)}` : "."}</div>`; return; }
  posa(e.resultat.linies);
}
function pintaCerca() {
  if (!$("#c-res")) return;
  const una = S.cerca.length === 1;            // una sola canco: cada resultat te el seu "Baixar" i prou
  $("#c-res").innerHTML = `<div class="fila mb"><h2 style="margin:0">Per baixar</h2><span class="espai"></span>${una ? "" : botonsMarca("cerca")}</div>${S.cerca.map((l, i) => `
    <div class="targeta">${una ? "" : `<div class="fila mb"><label class="fila"><input type="checkbox" data-linia="${i}" ${S.cercaTriades[i] != null ? "checked" : ""}><b>${h(l.linia)}</b></label></div>`}
      ${l.candidats.length ? `<table class="taula"><tbody>${l.candidats.map((t, j) => `<tr>${una ? "" : `<td style="width:30px"><input type="radio" name="r${i}" data-i="${i}" data-j="${j}" ${(S.cercaTriades[i] ?? 0) === j ? "checked" : ""}></td>`}
        <td>${canco(t, t.album ? " · " + h(t.album) : "")}</td><td class="num apagat">${h(t.year || "")}</td><td class="num apagat">${mmss(t.dur)}</td>
        <td>${t.tens ? `<span class="etiqueta ok">ja la tens</span>` : ""}</td>
        <td class="acc">${t.path ? `<button class="ico" title="Escoltar la teva" data-play='${q(t.path)}'>${ico("play")}</button>` : ""}${botoSpotify(t)}<button class="ico" title="Triar jo el fitxer a Soulseek" data-ss="${i}:${j}">${ico("cerca")}</button><button class="ico" title="On la pots aconseguir" data-botigues="${i}:${j}">${ico("cistella")}</button>${una ? `<button class="btn petit ${t.tens ? "" : "prim"}" data-baixa-una="${j}" style="margin-left:8px">${ico("baixa")}Baixar</button>` : ""}</td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap resultat.</p>`}</div>`).join("")}
    ${una ? "" : `<div class="barra-accio"><span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les marcades</button></div>`}`;
  const marca = { add: (i) => (S.cercaTriades[i] = S.cercaTriades[i] ?? 0), clear: () => (S.cercaTriades = {}) };
  if (!una) $("[data-marca='cerca']").onclick = () => { S.cerca.forEach((l, i) => l.candidats.length && marca.add(i)); pintaCerca(); };
  if (!una) $("[data-desmarca='cerca']").onclick = () => { marca.clear(); pintaCerca(); };
  $$("input[data-linia]").forEach((x) => (x.onchange = () => { const i = +x.dataset.linia; if (x.checked) marca.add(i); else delete S.cercaTriades[i]; }));
  $$("input[type=radio][data-i]").forEach((x) => (x.onchange = () => { S.cercaTriades[+x.dataset.i] = +x.dataset.j; $(`input[data-linia="${x.dataset.i}"]`).checked = true; }));
  $$("[data-ss]").forEach((b) => (b.onclick = () => {
    const [i, j] = b.dataset.ss.split(":").map(Number);
    const t = S.cerca[i].candidats[j];
    S.etiquetarCom = t;
    $("#s-q").value = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`;
    $("#s-caixa").open = true;
    pintaEtiquetarCom(); cercaSoulseek(); $("#s-res").scrollIntoView({ block: "center" });
  }));
  $$("[data-botigues]").forEach((b) => (b.onclick = () => { const [i, j] = b.dataset.botigues.split(":").map(Number); mostraBotigues(S.cerca[i].candidats[j]); }));
  const baixa = async (tracks) => {
    if (!tracks.length) return toast("No has marcat cap cançó.", "avis");
    if (tracks.length > 1) mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: {}, _titol: tracks.length === 1 ? `Baixant ${tracks[0].title}` : `Baixant ${tracks.length} cançons` });
    if (!teResultat(e)) return;
    S.nov = null; actualitzaXips();
    const n = e.resultat.fets.length, tria = (e.resultat.per_triar || []).length;
    avisFet(n || tria ? `${n ? `${n === 1 ? "1 cançó nova" : `${n} cançons noves`} per revisar.` : ""}${tria ? ` ${tria === 1 ? "D'una" : `De ${tria}`} has de triar la versió, a Revisar.` : ""}` : "No l'he trobat a Soulseek. Prova de triar tu el fitxer, o mira on es pot comprar.");
  };
  $$("[data-baixa-una]").forEach((b) => (b.onclick = () => { b.disabled = true; b.textContent = "Baixant..."; baixa([S.cerca[0].candidats[+b.dataset.baixaUna]]); }));
  if (!una) $("#c-baixa").onclick = () => baixa(Object.entries(S.cercaTriades).map(([i, j]) => S.cerca[i].candidats[j]).filter(Boolean));
}
async function cercaSoulseek() {
  const qq = $("#s-q").value.trim();
  if (!qq) return;
  S.soulseekQ = qq;
  $("#s-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant «${h(qq)}» a Soulseek...</div>`;
  const e = await feina("cerca_soulseek", { query: qq, tots_formats: $("#s-tots").checked, _titol: "Buscant a Soulseek" });
  if (!teResultat(e)) { if ($("#s-res")) $("#s-res").innerHTML = ""; return; }
  S.soulseek = e.resultat;
  pintaSoulseek();
}
function pintaSoulseek() {
  const r = S.soulseek;
  if (!$("#s-res")) return;
  $("#s-res").innerHTML = `<div class="targeta"><div class="fila mb"><h2 style="margin:0">Soulseek: «${h(r.query)}»</h2><span class="espai"></span><span class="etiqueta">${r.resultats.length} resultats</span></div>
    ${r.resultats.length ? `<table class="taula"><thead><tr><th>Fitxer</th><th>Usuari</th><th class="num">kbps</th><th class="num">MB</th><th class="num">Durada</th><th class="num">Velocitat</th><th></th></tr></thead><tbody>
    ${r.resultats.slice(0, 120).map((x, i) => `<tr><td title="${h(x.fitxer)}">${h(x.nom)}</td><td class="suau">${h(x.usuari)} ${x.lliure ? `<span class="etiqueta ok">lliure</span>` : `<span class="etiqueta">cua</span>`}</td>
      <td class="num">${x.bitrate || "?"}</td><td class="num">${(x.mida / 1048576).toFixed(1)}</td><td class="num">${mmss(x.durada)}</td><td class="num">${x.velocitat ? x.velocitat + " MB/s" : ""}</td>
      <td class="acc"><button class="ico" title="Baixar aquest fitxer" data-baixa="${i}">${ico("baixa")}</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Ningú connectat la comparteix ara mateix. Prova-ho més tard o amb menys paraules.</p>`}</div>`;
  $$("[data-baixa]").forEach((b) => (b.onclick = async () => {
    const x = r.resultats[+b.dataset.baixa];
    const e = await feina("baixa_resultat", { link: x.link, track: S.etiquetarCom, opcions: {}, _titol: "Baixant " + x.nom });
    if (teResultat(e)) avisFet(`A ${h(S.ini.noms.noves)}: ${h(e.resultat.path.split(/[\\/]/).pop())}`);
  }));
}
