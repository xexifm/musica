/* Musica - cerca.js
   Cerca a ma (Spotify i Soulseek). */
"use strict";

/* ================================================================== CERCA */
VISTES.cerca = () => {
  vista().innerHTML = capEina("Cerca a mà", "Busca cançons concretes. A Spotify per triar la cançó exacta (i etiquetar-la bé), o directament a Soulseek per triar el fitxer.", "soulseek") + `
    <div class="reixa c2">
      <div class="targeta"><h2>A Spotify</h2>
        <textarea id="c-text" placeholder="Una per línia:&#10;Artista - Títol&#10;https://open.spotify.com/track/...&#10;https://open.spotify.com/album/...">${h(S.cercaText || "")}</textarea>
        <div class="fila mt"><span class="apagat petit">Accepta enllaços de cançons, àlbums i llistes.</span><span class="espai"></span><button class="btn prim" id="c-busca">${ico("cerca")}Buscar</button></div></div>
      <div class="targeta"><h2>Directament a Soulseek</h2>
        <div class="fila"><input type="text" id="s-q" style="flex:1" placeholder="artista títol" value="${h(S.soulseekQ || "")}"><button class="btn prim" id="s-busca">${ico("cerca")}Buscar</button></div>
        <label class="fila petit suau mt"><input type="checkbox" id="s-tots">Ensenya'm també els que no són mp3 ${h(S.ini.config.qualitat.kbps_minim)} kbps</label>
        <div id="s-etiq" class="mt"></div></div>
    </div>
    <div id="c-res" class="mt2"></div><div id="s-res" class="mt2"></div>`;
  $("#c-busca").onclick = cercaSpotify;
  $("#s-busca").onclick = cercaSoulseek;
  $("#s-q").onkeydown = (e) => { if (e.key === "Enter") cercaSoulseek(); };
  pintaEtiquetarCom();
  if (S.cerca) pintaCerca();
  if (S.soulseek) pintaSoulseek();
};
function pintaEtiquetarCom() {
  const t = S.etiquetarCom;
  $("#s-etiq").innerHTML = t ? `<div class="info-caixa fila">${canco(t)}<span class="espai"></span><span class="petit suau">El que baixis d'aquí s'etiquetarà com aquesta cançó</span><button class="ico" id="s-treu" title="Treure">${ico("x")}</button></div>` : `<p class="apagat petit">Consell: a la cerca d'Spotify, el botó <b>Soulseek</b> d'una cançó la busca aquí i l'etiqueta amb les dades d'Spotify.</p>`;
  if ($("#s-treu")) $("#s-treu").onclick = () => { S.etiquetarCom = null; pintaEtiquetarCom(); };
}
async function cercaSpotify() {
  S.cercaText = $("#c-text").value;
  if (!S.cercaText.trim()) return;
  $("#c-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant a Spotify...</div>`;
  S.cerca = null; S.cercaTriades = {};
  const posa = (linies) => {
    const abans = S.cerca ? S.cerca.length : 0;
    linies.slice(abans).forEach((l, j) => { if (l.candidats.length && !l.candidats[0].tens) S.cercaTriades[abans + j] = 0; });
    S.cerca = linies;
    if (S.vista === "cerca") pintaCerca();
  };
  // cada linia surt tan bon punt s'ha trobat
  const e = await feina("cerca_spotify", { text: S.cercaText }, { enParcial: (acum) => acum.linies && acum.linies.length > (S.cerca ? S.cerca.length : 0) && posa(acum.linies) });
  if (!teResultat(e)) { if (!S.cerca) $("#c-res").innerHTML = ""; return; }
  posa(e.resultat.linies);
}
function pintaCerca() {
  $("#c-res").innerHTML = `<div class="fila mb"><h2 style="margin:0">Resultats d'Spotify</h2><span class="espai"></span>${botonsMarca("cerca")}</div>${S.cerca.map((l, i) => `
    <div class="targeta"><div class="fila mb"><label class="fila"><input type="checkbox" data-linia="${i}" ${S.cercaTriades[i] != null ? "checked" : ""}><b>${h(l.linia)}</b></label></div>
      ${l.candidats.length ? `<table class="taula"><tbody>${l.candidats.map((t, j) => `<tr><td style="width:30px"><input type="radio" name="r${i}" data-i="${i}" data-j="${j}" ${(S.cercaTriades[i] ?? 0) === j ? "checked" : ""}></td>
        <td>${canco(t, t.album ? " · " + h(t.album) : "")}</td><td class="num apagat">${h(t.year || "")}</td><td class="num apagat">${mmss(t.dur)}</td>
        <td>${t.tens ? `<span class="etiqueta ok">ja la tens</span>` : ""}</td>
        <td class="acc">${botoSpotify(t)}<button class="btn fantasma petit" data-ss="${i}:${j}">${ico("cerca")}Soulseek</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap resultat.</p>`}</div>`).join("")}
    <div class="barra-accio estatica"><span class="espai"></span><button class="btn prim gran" id="c-baixa">${ico("baixa")}Baixar les marcades</button></div>`;
  const marca = { add: (i) => (S.cercaTriades[i] = S.cercaTriades[i] ?? 0), clear: () => (S.cercaTriades = {}) };
  $("[data-marca='cerca']").onclick = () => { S.cerca.forEach((l, i) => l.candidats.length && marca.add(i)); pintaCerca(); };
  $("[data-desmarca='cerca']").onclick = () => { marca.clear(); pintaCerca(); };
  $$("input[data-linia]").forEach((x) => (x.onchange = () => { const i = +x.dataset.linia; if (x.checked) marca.add(i); else delete S.cercaTriades[i]; }));
  $$("input[type=radio][data-i]").forEach((x) => (x.onchange = () => { S.cercaTriades[+x.dataset.i] = +x.dataset.j; $(`input[data-linia="${x.dataset.i}"]`).checked = true; }));
  $$("[data-ss]").forEach((b) => (b.onclick = () => {
    const [i, j] = b.dataset.ss.split(":").map(Number);
    const t = S.cerca[i].candidats[j];
    S.etiquetarCom = t;
    $("#s-q").value = `${(t.artists[0] || "").split(/[,&]/)[0].trim()} ${t.title.replace(/[\(\[].*$/, "").trim()}`;
    pintaEtiquetarCom(); cercaSoulseek(); vista().scrollTop = 0;
  }));
  $("#c-baixa").onclick = async () => {
    const tracks = Object.entries(S.cercaTriades).map(([i, j]) => S.cerca[i].candidats[j]).filter(Boolean);
    if (!tracks.length) return toast("No has marcat cap cançó.", "avis");
    mostra("activitat");
    const e = await feina("baixar", { tracks, opcions: {}, _titol: `Baixant ${tracks.length} cançons` });
    if (teResultat(e)) avisFet(`${e.resultat.fets.length} cançons noves a ${h(S.ini.noms.noves)}.`);
  };
}
async function cercaSoulseek() {
  const qq = $("#s-q").value.trim();
  if (!qq) return;
  S.soulseekQ = qq;
  $("#s-res").innerHTML = `<div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Buscant «${h(qq)}» a Soulseek...</div>`;
  const e = await feina("cerca_soulseek", { query: qq, tots_formats: $("#s-tots").checked, _titol: "Buscant a Soulseek" });
  if (!teResultat(e)) { $("#s-res").innerHTML = ""; return; }
  S.soulseek = e.resultat;
  pintaSoulseek();
}
function pintaSoulseek() {
  const r = S.soulseek;
  $("#s-res").innerHTML = `<div class="targeta"><div class="fila mb"><h2 style="margin:0">Soulseek: «${h(r.query)}»</h2><span class="espai"></span><span class="etiqueta">${r.resultats.length} resultats</span></div>
    ${r.resultats.length ? `<table class="taula"><thead><tr><th>Fitxer</th><th>Usuari</th><th class="num">kbps</th><th class="num">MB</th><th class="num">Durada</th><th class="num">Velocitat</th><th></th></tr></thead><tbody>
    ${r.resultats.slice(0, 120).map((x, i) => `<tr><td title="${h(x.fitxer)}">${h(x.nom)}</td><td class="suau">${h(x.usuari)} ${x.lliure ? `<span class="etiqueta ok">lliure</span>` : `<span class="etiqueta">cua</span>`}</td>
      <td class="num">${x.bitrate || "?"}</td><td class="num">${(x.mida / 1048576).toFixed(1)}</td><td class="num">${mmss(x.durada)}</td><td class="num">${x.velocitat ? x.velocitat + " MB/s" : ""}</td>
      <td class="acc"><button class="btn petit" data-baixa="${i}">${ico("baixa")}Baixar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Ningú connectat la comparteix ara mateix. Prova-ho més tard o amb menys paraules.</p>`}</div>`;
  $$("[data-baixa]").forEach((b) => (b.onclick = async () => {
    const x = r.resultats[+b.dataset.baixa];
    const e = await feina("baixa_resultat", { link: x.link, track: S.etiquetarCom, opcions: {}, _titol: "Baixant " + x.nom });
    if (teResultat(e)) avisFet(`A ${h(S.ini.noms.noves)}: ${h(e.resultat.path.split(/[\\/]/).pop())}`);
  }));
}
