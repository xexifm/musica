/* Musica - config.js
   Configuracio, reorganitzar carpetes i assistent del primer cop. */
"use strict";

/* ================================================================== CONFIGURACIO */
VISTES.config = async (anar) => {
  S.ini = await api().estat_inicial();
  const c = S.ini.config, k = S.ini.carpetes, n = S.ini.noms, prog = c.programada, rb = c.rekordbox, mv = c.moure;
  const v = (sec, cl) => h(c[sec][cl] ?? "");
  const ruta = (sec, cl, placeholder, fitxer = false) => `<div class="ruta"><input type="text" data-k="${sec}.${cl}" value="${v(sec, cl)}" placeholder="${h(placeholder || "")}"><button class="btn" data-tria="${sec}.${cl}" data-fitxer="${fitxer ? 1 : ""}">Tria...</button></div>`;
  const interr = (key, on) => `<label class="interruptor"><input type="checkbox" data-k="${key}" ${on ? "checked" : ""}><i></i></label>`;
  const ign = await api().ignorades();
  const arbre = k.base ? `${h(k.base)}\\\n├─ ${h(n.noves)}\\          ← el que es baixa (aquí es revisa)\n│   └─ ${h(n.remixos)}\\\n├─ ${h(n.coleccio)}\\         ← la bona, per punxar\n└─ rekordbox.xml` : "";
  vista().innerHTML = `
    <div class="cap"><div><h1>Configuració</h1><p>Tot el que depèn d'aquest ordinador. Es desa a <span class="mono">${h(S.ini.dades)}</span>, fora del programa: les actualitzacions no ho toquen.</p></div>
      <div class="accions"><span class="desat" id="cf-estat">${ico("check")}Els canvis es desen sols</span></div></div>
    <div class="index-cfg"><a class="pastilla" data-sec="carpetes">Carpetes</a><a class="pastilla" data-sec="soulseek">Soulseek</a><a class="pastilla" data-sec="spotify">Spotify</a><a class="pastilla" data-sec="qualitat">Qualitat</a><a class="pastilla" data-sec="etiquetes">Dades d'Spotify</a><a class="pastilla" data-sec="moure">Biblioteca</a><a class="pastilla" data-sec="cerca">Cerca</a><a class="pastilla" data-sec="rekordbox">rekordbox</a><a class="pastilla" data-sec="festa">Mode festa</a><a class="pastilla" data-sec="programada">Baixada programada</a><a class="pastilla" data-sec="ignorades">Ignorades</a><a class="pastilla" data-sec="programa">Programa</a></div>

    <div class="targeta" id="sec-carpetes"><h2>Carpetes</h2>
      <div class="formulari"><span class="etiq">Carpeta de música</span>${ruta("carpetes", "base", "Tria la teva carpeta MUSICA")}
        <span class="ajuda">Només cal aquesta. A dins, el programa fa servir aquesta estructura:</span></div>
      ${arbre ? `<div class="reixa c2 mt"><div class="targeta" style="background:rgba(0,0,0,.2)"><div class="arbre">${arbre}</div></div>
        <div>${S.ini.estructura_antiga ? `<div class="avis-caixa"><b>Ara mateix fas servir les carpetes d'abans.</b><div class="fila mt"><button class="btn prim" id="cf-reorg">Veure la proposta per passar a la nova</button></div></div>` : `<div class="info-caixa">Totes les carpetes estan al seu lloc.<div class="fila mt"><button class="btn" id="cf-crea">Crear les que falten</button><button class="btn" data-carpeta="base">${ico("carpeta")}Obrir</button></div></div>`}</div></div>` : ""}
      <details class="desplegable mt"><summary>Canviar una carpeta concreta (normalment no cal)</summary><div class="formulari mt">
        <span class="etiq">${h(n.noves)}</span>${ruta("carpetes", "noves", k.noves)}
        <span class="etiq">${h(n.remixos)}</span>${ruta("carpetes", "remixos", k.remixos)}
        <span class="etiq">${h(n.coleccio)}</span>${ruta("carpetes", "coleccio", k.coleccio)}
        <span class="ajuda">Buides = les de l'estructura (en gris).</span></div></details></div>

    <div class="targeta" id="sec-soulseek"><h2>Soulseek</h2><div class="formulari">
      <span class="etiq">Usuari</span><input type="text" data-k="soulseek.usuari" value="${v("soulseek", "usuari")}">
      <span class="etiq">Contrasenya</span><input type="password" data-k="soulseek.contrasenya" placeholder="${c.soulseek.contrasenya_posat ? "•••••••• (desada i xifrada)" : ""}">
      <span class="etiq">sockseek.exe</span>${ruta("soulseek", "sockseek", S.ini.sockseek, true)}
      <span class="ajuda">${S.ini.sockseek_hi_es ? `<span style="color:var(--ok)">Trobat.</span>` : `<span style="color:var(--avis)">No hi és.</span>`} <a href="#" id="cf-baixa-ss">Baixar l'última versió de GitHub</a></span>
      <span class="etiq">Cerca ràpida</span>${interr("soulseek.cerca_rapida", c.soulseek.cerca_rapida)}
      <span class="ajuda">Soulseek només deixa una connexió per usuari: si tens obert un altre programa de Soulseek amb el mateix usuari, un dels dos quedarà fora.</span></div></div>

    <div class="targeta" id="sec-spotify"><h2>Spotify</h2><div class="formulari">
      <span class="etiq">Client ID</span><input type="text" data-k="spotify.client_id" value="${v("spotify", "client_id")}">
      <span class="etiq">Client secret</span><input type="password" data-k="spotify.client_secret" placeholder="${c.spotify.client_secret_posat ? "•••••••• (desat i xifrat)" : ""}">
      <span class="etiq">Redirect URI</span><span class="mono"><span class="copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span></span>
      <span class="etiq">Connexió</span><div class="fila">${c.spotify.refresh_token_posat ? `<span class="etiqueta ok">connectat</span>` : `<span class="etiqueta avis">no connectat</span>`}<button class="btn" id="sp-connecta">Connectar${c.spotify.refresh_token_posat ? " de nou" : ""}</button>${c.spotify.refresh_token_posat ? `<button class="btn" id="sp-desconnecta">Desconnectar</button>` : ""}</div></div>
      <details class="desplegable mt"><summary>Com aconseguir el Client ID i el secret (un sol cop)</summary><ol class="passos mt">
        <li><div>Ves a <a href="#" data-url="https://developer.spotify.com/dashboard">developer.spotify.com/dashboard</a> i entra amb el teu compte.</div></li>
        <li><div><b>Create app</b>. Nom: el que vulguis. Redirect URI: <span class="mono copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span> (clica per copiar-la), <b>Add</b>. Marca <b>Web API</b> i desa.</div></li>
        <li><div>A <b>Settings</b> hi ha el Client ID; el secret, a <b>View client secret</b>. Enganxa'ls aquí, desa i clica <b>Connectar</b>.</div></li>
        <li><div>Spotify demana que el propietari de l'app tingui Premium, i les llistes que no són teves només es poden llegir per la pàgina pública (fins a 100 cançons).</div></li></ol></details></div>

    <div class="targeta" id="sec-qualitat"><h2>Qualitat</h2><div class="formulari">
      <span class="etiq">Bitrate mínim (kbps)</span><input type="number" data-k="qualitat.kbps_minim" value="${v("qualitat", "kbps_minim")}" style="width:110px">
      <span class="etiq">Tall mínim (kHz)</span><input type="number" step="0.5" data-k="qualitat.khz_minim" value="${v("qualitat", "khz_minim")}" style="width:110px">
      <span class="ajuda">Per sota, la cançó es considera un «fake» (un mp3 pitjor recodificat). 19 kHz és un bon punt. Es comprova en baixar cada cançó.</span>
      <span class="etiq">Marge per a millors versions (kHz)</span><input type="number" step="0.5" data-k="qualitat.khz_marge_millora" value="${v("qualitat", "khz_marge_millora")}" style="width:110px">
      <span class="etiq">Fonts alternatives</span><input type="number" data-k="qualitat.reintents_maxims" value="${v("qualitat", "reintents_maxims")}" style="width:110px">
      <span class="ajuda">Quantes fonts més prova quan una cançó surt tallada.</span>
      <span class="etiq">També SoundCloud</span>${interr("fonts.soundcloud", c.fonts.soundcloud)}
      <span class="ajuda">Si Soulseek no la troba, prova les descàrregues que l'artista ha deixat obertes a SoundCloud (mai l'streaming).</span></div></div>

    <div class="targeta" id="sec-etiquetes"><h2>Dades d'Spotify i etiquetes</h2><div class="formulari">
      <span class="etiq">Prefix dels remixos</span><input type="text" data-k="etiquetes.prefix_remix" value="${v("etiquetes", "prefix_remix")}" style="width:160px">
      <span class="etiq">Exigència per títol/artista</span><input type="number" step="0.5" data-k="etiquetes.llindar_titol" value="${v("etiquetes", "llindar_titol")}" style="width:110px">
      <span class="etiq">Exigència per any/caràtula</span><input type="number" step="0.5" data-k="etiquetes.llindar_dades" value="${v("etiquetes", "llindar_dades")}" style="width:110px">
      <span class="ajuda">Normalment no cal tocar-ho. Més alt = més exigent abans de proposar un canvi.</span>
      <span class="etiq">Mp3tag (opcional)</span>${ruta("programes", "mp3tag", S.ini.programes.mp3tag || "no instal·lat (no cal)", true)}
      <span class="ajuda">No cal: les etiquetes es poden editar a Biblioteca. Si el tens, cada cançó té un botó per obrir-la (només aquella) amb el Mp3tag.</span></div></div>

    <div class="targeta" id="sec-moure"><h2>Biblioteca: moure a la col·lecció</h2><div class="formulari">
      <span class="etiq">Una cançó està llesta si té</span><div class="pastilles" id="mv-obl">${["titol", "artista", "energia", "genere", "any", "caratula"].map((x) => `<span class="pastilla ${mv.obligatoris.includes(x) ? "on" : ""}" data-v="${x}">${CAMP_NOM[x]}</span>`).join("")}</div>
      <span class="ajuda">L'energia és el camp Àlbum (+0 a +4). La dècada surt de l'any.</span>
      <span class="etiq">I la qualitat és bona</span>${interr("moure.qualitat_ok", mv.qualitat_ok)}
      <span class="ajuda">No deixa moure les que tenen el tall de freqüències per sota del mínim.</span>
      <span class="etiq">Incloure els remixos</span>${interr("moure.inclou_remixos", mv.inclou_remixos)}</div></div>

    <div class="targeta" id="sec-cerca"><h2>Cerca</h2><div class="formulari">
      <span class="etiq">On es pot aconseguir</span><div class="pastilles" id="cf-botigues">${Object.entries(BOTIGUES).map(([k, b]) => `<span class="pastilla ${(c.botigues || []).includes(k) ? "on" : ""}" data-v="${k}">${h(b.nom)}</span>`).join("")}</div>
      <span class="ajuda">Les que surten al botó ${ico("cistella")} de cada cançó de la Cerca. Les de subscripció (DJcity, ZIPDJ, VOLUMO) obren la web: allà cal entrar amb el teu compte.</span></div></div>

    <div class="targeta" id="sec-rekordbox"><h2>rekordbox</h2><div class="formulari">
      <span class="etiq">Actualitzar el rekordbox.xml</span>${interr("rekordbox.activa", rb.activa)}
      <span class="ajuda">Cada cop que mous cançons a la col·lecció. Hi ha tota la col·lecció i llistes fetes.</span>
      <span class="etiq">Fitxer</span><input type="text" data-k="rekordbox.xml" value="${v("rekordbox", "xml")}" placeholder="${h(S.ini.rekordbox.xml)}">
      <span class="ajuda">Buit = a la carpeta de música. Normalment no cal canviar-lo.</span>
      <span class="etiq">Llistes</span><div class="fila">${[["per_genere", "Per gènere"], ["per_energia", "Per energia"], ["per_llista", "Per llista d'Spotify"]].map(([x, t]) => `<label class="fila petit">${interr("rekordbox." + x, rb[x])}${t}</label>`).join("")}</div>
      <span></span><div class="fila"><button class="btn" id="rb-ara">Escriure'l ara</button><span class="suau petit">${S.ini.rekordbox.ultim ? `Últim: ${new Date(S.ini.rekordbox.ultim.quan * 1000).toLocaleString("ca-ES")} · ${num(S.ini.rekordbox.ultim.n)} cançons` : "Encara no s'ha escrit mai."}</span></div></div>
      <details class="desplegable mt"><summary>Com connectar-lo al rekordbox (un sol cop)</summary><ol class="passos mt">
        <li><div>rekordbox › <b>Preferències › Visualització › Disposició</b>: marca <b>rekordbox xml</b> (perquè surti a l'arbre de l'esquerra).</div></li>
        <li><div><b>Preferències › Avançat › Base de dades › rekordbox xml › Biblioteca importada</b>: tria el fitxer <span class="mono">${h(S.ini.rekordbox.xml)}</span>.</div></li>
        <li><div><b>Preferències › Anàlisi</b>: activa l'<b>anàlisi automàtica</b> en importar (BPM, tonalitat, forma d'ona...).</div></li>
        <li><div>A l'arbre, <b>rekordbox xml › Musica</b>: clic dret a una llista (o a tota la carpeta) › <b>Importar</b>. Les noves s'analitzen soles; les que ja tenies no es perden.</div></li>
        <li><div>Després de moure cançons a la col·lecció (Biblioteca), al rekordbox: clic dret a <b>rekordbox xml</b> › <b>Actualitzar</b> i torna a importar.</div></li></ol>
        <p class="apagat petit">Els noms dels menús poden variar una mica segons la versió del rekordbox. L'anàlisi la fa sempre el rekordbox: el programa li deixa les cançons preparades i ordenades en llistes.</p></details></div>

    <div class="targeta" id="sec-festa"><h2>Mode festa</h2><div class="formulari">
      <span class="etiq">Gènere que posa</span><input type="text" data-k="festa.genere" value="${v("festa", "genere")}" style="width:200px">
      <span class="ajuda">El de la llista intel·ligent del rekordbox (Gènere és «${v("festa", "genere")}»). Només el mode festa omple el gènere.</span>
      <span class="etiq">Subcarpeta</span><input type="text" data-k="festa.subcarpeta" value="${v("festa", "subcarpeta")}" style="width:200px">
      <span class="ajuda">Dins de ${h(n.coleccio)}; a dins, una carpeta per festa (la data).</span>
      <span class="etiq">Bitrate mínim (kbps)</span><input type="number" data-k="festa.kbps_minim" value="${v("festa", "kbps_minim")}" style="width:110px">
      <span class="ajuda">Prefereix 320, però accepta des d'aquí. No mira els kHz: a la festa mana la rapidesa.</span>
      <span class="etiq">Mira la llista cada (s)</span><input type="number" data-k="festa.interval" value="${v("festa", "interval")}" style="width:110px">
      <span class="etiq">Intents per cançó</span><input type="number" data-k="festa.reintents" value="${v("festa", "reintents")}" style="width:110px">
      <span class="ajuda">Si una no surt, la torna a buscar cada 5 minuts fins a aquest nombre de cops.</span></div></div>

    <div class="targeta" id="sec-programada"><h2>Baixada programada</h2><div class="formulari">
      <span class="etiq">Activa</span><label class="interruptor"><input type="checkbox" id="pg-activa" ${prog.activa ? "checked" : ""}><i></i></label>
      <span class="etiq">Hora</span><input type="time" id="pg-hora" value="${h(prog.hora)}" style="width:120px">
      <span class="etiq">Dies</span><div class="pastilles" id="pg-dies">${["DL", "DT", "DC", "DJ", "DV", "DS", "DG"].map((d) => `<span class="pastilla ${prog.dies.includes(d) ? "on" : ""}" data-d="${d}">${d}</span>`).join("")}</div>
      <span class="etiq">També SoundCloud</span><label class="interruptor"><input type="checkbox" id="pg-sc" ${prog.inclou_soundcloud ? "checked" : ""}><i></i></label>
      <span class="ajuda">Baixa sola el que falta de les llistes marcades (menys les ignorades) i t'avisa amb una notificació. L'ordinador ha d'estar encès (si no, ho fa en engegar-lo).</span>
      <span></span><div class="fila"><button class="btn prim" id="pg-desa">Desar la programació</button><span class="suau petit" id="pg-estat"></span></div></div></div>

    <div class="targeta" id="sec-ignorades"><div class="fila mb"><h2 style="margin:0">Cançons ignorades (${ign.length})</h2><span class="espai"></span></div>${ign.length ? `<table class="taula"><tbody>${ign.slice(0, 200).map((x) => `<tr><td><b>${h(x.titol)}</b> <span class="suau">${h((x.artistes || []).join(", "))}</span></td><td class="apagat petit">${h(x.quan)}</td><td class="acc"><button class="btn petit" data-desig="${h(x.clau)}">Recuperar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap. A «Llistes», el botó Ignorar fa que una cançó no te la torni a proposar.</p>`}</div>

    <div class="targeta" id="sec-programa"><h2>Programa</h2>
      <p class="suau">Versió <b style="color:var(--text)">${h(S.ini.versio.commit || "?")}</b> · ${h(S.ini.versio.data || "")} · branca ${h(S.ini.versio.branca || "?")}<br><span class="apagat petit">${h(S.ini.versio.missatge || "")}</span></p>
      <div class="formulari mb"><span class="etiq">Mirar si n'hi ha en obrir</span>${interr("actualitzacions.en_obrir", (c.actualitzacions || {}).en_obrir !== false)}
        <span class="ajuda">Cada cop que obres el programa mira si hi ha una versió nova a GitHub i et pregunta si l'instal·les.</span></div>
      <div class="fila"><button class="btn" id="pr-comprova">${ico("refresca")}Buscar actualitzacions</button><button class="btn" id="pr-acces">Crear l'accés directe (barra de tasques)</button><button class="btn" id="pr-diag">Diagnòstic</button><button class="btn" id="cf-importa">Importar del sistema antic</button><button class="btn" data-mostra='${q(S.ini.dades)}'>${ico("carpeta")}Carpeta de dades</button></div>
      <div id="pr-res" class="mt"></div></div>`;

  $$("[data-tria]").forEach((b) => (b.onclick = async () => {
    const inp = $(`input[data-k="${b.dataset.tria}"]`);
    const r = b.dataset.fitxer ? await api().tria_fitxer(inp.value || inp.placeholder) : await api().tria_carpeta(inp.value || inp.placeholder);
    if (r) { inp.value = r; inp.dispatchEvent(new Event("change")); }
  }));
  // desat automatic: cada canvi es desa sol (els secrets, en sortir del camp)
  const desaAra = async (x) => {
    clearTimeout(S._cfg);
    S._cfg = setTimeout(async () => {
      await desaConfig(true);
      const e = $("#cf-estat");
      if (e) { e.classList.add("fet"); e.innerHTML = `${ico("check")}Desat`; setTimeout(() => { e.classList.remove("fet"); e.innerHTML = `${ico("check")}Els canvis es desen sols`; }, 1800); }
      if (x && x.type === "password" && x.value) { x.value = ""; x.placeholder = "•••••••• (desada i xifrada)"; }
      if (x && x.dataset.k === "carpetes.base") mostra("config", "carpetes");
    }, x && x.type === "text" ? 500 : 150);
  };
  $$("[data-k]").forEach((x) => x.addEventListener("change", () => desaAra(x)));
  $$("#mv-obl .pastilla, #cf-botigues .pastilla").forEach((x) => x.addEventListener("click", () => desaAra(null)));
  $$("[data-sec]").forEach((x) => (x.onclick = () => { const t = $("#sec-" + x.dataset.sec); if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); }));
  $("#cf-importa").onclick = assistent;
  if ($("#cf-reorg")) $("#cf-reorg").onclick = proposaReorganitzar;
  if ($("#cf-crea")) $("#cf-crea").onclick = async () => { await api().crea_estructura(); toast("Carpetes creades.", "ok"); };
  $$("#mv-obl .pastilla, #pg-dies .pastilla, #cf-botigues .pastilla").forEach((x) => (x.onclick = () => x.classList.toggle("on")));
  $("#cf-baixa-ss").onclick = async (e) => { e.preventDefault(); const f = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (teResultat(f)) { toast(`sockseek ${h(f.resultat.versio)} a punt.`, "ok"); mostra("config", "soulseek"); } };
  $("#sp-connecta").onclick = async () => {
    await desaConfig(true);
    toast("T'he obert el navegador: dona-li a «Agree».", "");
    const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" });
    if (teResultat(f)) { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); S.llistes = null; mostra("config", "spotify"); }
  };
  if ($("#sp-desconnecta")) $("#sp-desconnecta").onclick = async () => { await api().spotify_desconnecta(); mostra("config", "spotify"); };
  $("#rb-ara").onclick = async () => { await desaConfig(true); const e = await feina("rekordbox", { _titol: "Escrivint el rekordbox.xml" }); if (teResultat(e)) toast("rekordbox.xml escrit.", "ok"); };
  api().estat_programada().then((e) => { if ($("#pg-estat")) $("#pg-estat").textContent = e ? `Programada. Propera: ${e.propera || "?"}` : (S.ini.windows ? "No programada." : ""); });
  $("#pg-desa").onclick = async () => {
    const r = await api().programada({ activa: $("#pg-activa").checked, hora: $("#pg-hora").value, dies: $$("#pg-dies .pastilla.on").map((x) => x.dataset.d), inclou_soundcloud: $("#pg-sc").checked });
    if (!r.ok) toast("No s'ha pogut programar: " + h(r.error), "err");
    else toast(r.config.activa ? "Baixada programada desada." : "Baixada programada desactivada.", "ok");
    $("#pg-estat").textContent = r.estat ? `Programada. Propera: ${r.estat.propera || "?"}` : "No programada.";
  };
  $$("[data-desig]").forEach((b) => (b.onclick = async () => { await api().designora([b.dataset.desig]); b.closest("tr").remove(); }));
  $("#pr-comprova").onclick = async () => {
    $("#pr-res").innerHTML = `<span class="suau">Mirant GitHub...</span>`;
    const r = await api().comprova_actualitzacio();
    $("#pr-res").innerHTML = r.pendents == null ? `<span class="suau">No ho he pogut comprovar (sense connexió, sense git, o el repositori és privat i en aquest ordinador encara no has entrat a GitHub: fes-ho un cop amb <b>Actualitzar.bat</b>).</span>` :
      r.pendents === 0 ? `<span class="etiqueta ok">Tens l'última versió</span>` :
        `<div class="info-caixa fila"><b>Hi ha ${r.pendents} canvis nous.</b><span class="espai"></span><button class="btn prim" id="pr-actualitza">Actualitzar ara</button></div>`;
    if ($("#pr-actualitza")) $("#pr-actualitza").onclick = () => actualitza();
  };
  $("#pr-acces").onclick = async () => {
    const r = await api().acces_directe();
    if (r.ok) modal(`<h2>Accés directe creat</h2><p class="suau">N'hi ha un a l'escriptori i un al menú Inici, amb la icona del vinil.</p><ol class="passos mt"><li><div>Clic dret damunt de l'accés directe de l'escriptori.</div></li><li><div>«Ancora a la barra de tasques» (al Windows 11, primer «Mostra més opcions»).</div></li><li><div>Si a la barra hi tens un Musica d'abans (en blanc o el Python), treu-lo primer: clic dret › Desancora.</div></li></ol><p class="apagat petit">També pots ancorar directament la finestra oberta: clic dret a la icona de la barra › Ancora. Si després mous la carpeta del programa, obre'l un cop amb Musica.bat de la carpeta nova i el botó ancorat tornarà a funcionar.</p><div class="fila dreta mt2"><button class="btn prim" onclick="tancaModal()">Entesos</button></div>`);
    else toast("No s'ha pogut crear: " + h(r.error), "err");
  };
  $("#pr-diag").onclick = async () => {
    $("#pr-res").innerHTML = `<span class="suau">Provant-ho tot...</span>`;
    const e = await feina("diagnostic", { _titol: "Diagnòstic" });
    if (teResultat(e)) $("#pr-res").innerHTML = taulaDiagnostic(e.resultat);
  };
  if (anar) {
    const s = $("#sec-" + anar);
    if (s) { s.scrollIntoView({ behavior: "smooth", block: "start" }); s.classList.add("ressalta"); setTimeout(() => s.classList.remove("ressalta"), 1700); }
  }
};
function taulaDiagnostic(r) {
  return `<table class="taula"><tbody>${r.proves.map((p) => `<tr><td>${p.ok ? `<span class="etiqueta ok">OK</span>` : `<span class="etiqueta err">Falla</span>`}</td><td><b>${h(p.nom)}</b></td><td class="suau petit">${h(p.detall)}</td></tr>`).join("")}</tbody></table>`;
}
async function desaConfig(silenci) {
  const canvis = {};
  $$("[data-k]").forEach((x) => {
    const [sec, cl] = x.dataset.k.split(".");
    canvis[sec] = canvis[sec] || {};
    let v = x.type === "checkbox" ? x.checked : x.value;
    if (x.type === "number") { v = x.step && x.step !== "1" ? parseFloat(v) : parseInt(v, 10); if (isNaN(v)) return; }
    if (x.type === "password" && !v) return;
    canvis[sec][cl] = v;
  });
  if ($("#mv-obl")) { canvis.moure = canvis.moure || {}; canvis.moure.obligatoris = $$("#mv-obl .pastilla.on").map((x) => x.dataset.v); }
  if ($("#cf-botigues")) canvis.botigues = $$("#cf-botigues .pastilla.on").map((x) => x.dataset.v);
  const r = await api().desa_config(canvis);
  S.ini = { ...S.ini, ...r };
  S.moure = null; S.tauler = null;
  actualitzaXips();
  if (!silenci) { toast("Configuració desada.", "ok"); mostra("config"); }
}
async function actualitza(preguntat = false) {
  if (!preguntat && !(await confirma("Actualitzar el programa", "Tancaré la finestra, baixaré l'última versió de GitHub i el tornaré a obrir. La teva configuració no es toca.", "Actualitzar"))) return false;
  let r = await api().actualitza(false);
  if (!r.ok && r.ocupat) {
    // hi ha una feina en marxa: la pots aturar (el que ja s'ha fet es queda) i actualitzar igualment
    if (!(await confirma("Hi ha una feina en marxa", `Ara mateix està en marxa <b>${h(r.ocupat)}</b>. Si actualitzes, l'aturo: el que ja s'ha fet es queda, i la pots tornar a engegar després (el que ja tens no es torna a baixar).`, "Aturar-la i actualitzar"))) return false;
    toast("Aturant la feina...");
    r = await api().actualitza(true);
  }
  if (!r.ok) toast(h(r.error), "err");
  return r.ok;
}

/* ------------------------------------------------------------------ reorganitzar carpetes */
async function proposaReorganitzar() {
  const p = await api().pla_carpetes();
  if (!p.moviments.length) { toast("Ja està tot al seu lloc.", "ok"); return; }
  const m = modal(`<h2>Ordenar les carpetes</h2>
    <p class="suau">Les carpetes seguiran el camí de cada cançó: <b>${h(S.ini.noms.noves)}</b> (el que es baixa, i on es revisa) → <b>${h(S.ini.noms.coleccio)}</b> (la bona, per punxar). Les cançons només es mouen o canvien de carpeta; les rebutjades d'abans van a la paperera de Windows. La memòria del programa (etiquetes llegides, kHz) segueix els fitxers.</p>
    <div class="targeta mt" style="background:rgba(0,0,0,.2)"><div class="arbre">${h(p.base)}\\\n${p.estructura.map((x) => "   " + h(x) + "\\").join("\n")}</div></div>
    <table class="taula mt"><tbody>${p.moviments.map((x, i) => `<tr><td style="width:30px"><input type="checkbox" data-mov="${i}" checked></td><td><b>${h(x.que)}</b>${x.n ? ` <span class="apagat petit">(${num(x.n)} cançons)</span>` : ""}<div class="mono apagat">${h(x.de)}</div><div class="mono">→ ${h(x.a)}</div>${x.fusio ? `<div class="petit" style="color:var(--avis)">La carpeta de destí ja existeix: s'hi afegirà el contingut.</div>` : ""}</td></tr>`).join("")}</tbody></table>
    ${p.programa_dins ? `<div class="avis-caixa mt petit"><b>El programa és dins de la carpeta de música</b> (${h(p.programa)}). Mentre està obert no el puc moure. Quan acabis, tanca'l i mou la carpeta del programa a <b>Documents\\Programes\\Musica</b>; després torna a crear l'accés directe (Configuració › Programa).</div>` : ""}
    ${p.rekordbox ? `<div class="info-caixa mt petit"><b>rekordbox:</b> com que la col·lecció canvia de nom, el rekordbox dirà que no troba les cançons. Ho arregles un sol cop i no perds res (cues, beatgrids, llistes): <b>File › Display All Missing Files › Relocate</b> (o <i>Auto Relocate</i>) i tria la carpeta <b>${h(S.ini.noms.coleccio)}</b>. El rekordbox.xml del programa ja s'actualitza sol.</div>` : ""}
    <div class="avis-caixa mt petit">Tanca el rekordbox, el Mp3tag i qualsevol programa que tingui obertes cançons d'aquestes carpetes abans de continuar.</div>
    <div class="fila dreta mt2"><button class="btn fantasma" onclick="tancaModal()">Ara no</button><button class="btn prim" id="rg-ok">Ordenar les marcades</button></div>`, { ample: true });
  $("#rg-ok", m).onclick = async () => {
    const ids = $$("input[data-mov]", m).filter((x) => x.checked).map((x) => p.moviments[+x.dataset.mov].id);
    tancaModal();
    if (!ids.length) return;
    const e = await feina("reorganitza", { ids, _titol: "Ordenant les carpetes" });
    if (teResultat(e)) { toast(`${e.resultat.fets} carpetes ordenades.`, "ok"); S.ini = await api().estat_inicial(); S.tauler = null; mostra("inici"); }
  };
}

/* ------------------------------------------------------------------ assistent */
async function assistent() {
  const antic = await api().busca_antic();
  const m = modal(`<div class="fila" style="gap:16px"><div class="vinil gira" style="width:56px;height:56px"><span></span></div><div><h2 style="margin:0">Benvingut a Musica</h2><p class="suau" style="margin:4px 0 0">Posem-ho a punt en un minut.</p></div></div>
    <div class="targeta mt2"><h3>Ja feies servir el «! MUSICA.bat»?</h3><p class="suau petit">Importo la configuració (carpetes, usuari de Soulseek, credencials i permís d'Spotify, llistes) i el sockseek. Les contrasenyes es desen xifrades.</p>
      <div class="ruta mt"><input type="text" id="as-ruta" value="${h(antic)}" placeholder="La carpeta on hi ha el ! MUSICA.bat i _sistema"><button class="btn" id="as-tria">Tria...</button></div>
      <div class="fila dreta mt"><button class="btn prim" id="as-importa">Importar</button></div><div id="as-res"></div></div>
    <div class="targeta mt"><h3>És el primer cop</h3><p class="suau petit">Tria la carpeta on vols la música (es crearan <b>1 Noves</b> i <b>2 Música</b>) i baixo el sockseek.</p>
      <div class="ruta mt"><input type="text" id="as-base" placeholder="Per exemple: Documents\\Música"><button class="btn" id="as-tria2">Tria...</button></div>
      <div class="fila dreta mt"><button class="btn" id="as-nou">Començar de zero</button></div></div>
    <div class="fila dreta mt"><button class="btn fantasma" onclick="tancaModal()">Més tard</button></div>`, { tanca: false });
  $("#as-tria", m).onclick = async () => { const r = await api().tria_carpeta($("#as-ruta").value); if (r) $("#as-ruta").value = r; };
  $("#as-tria2", m).onclick = async () => { const r = await api().tria_carpeta($("#as-base").value); if (r) $("#as-base").value = r; };
  $("#as-nou", m).onclick = async () => {
    const base = $("#as-base").value.trim();
    if (!base) return toast("Tria una carpeta.", "avis");
    await api().desa_config({ carpetes: { base } });
    await api().crea_estructura();
    tancaModal();
    S.ini = await api().estat_inicial(); actualitzaXips();
    if (!S.ini.sockseek_hi_es) await feina("baixa_sockseek", { _titol: "Baixant sockseek" });
    S.ini = await api().estat_inicial(); actualitzaXips();
    mostra("config", "soulseek");
    toast("Carpetes creades. Ara posa l'usuari de Soulseek i les credencials d'Spotify.", "ok");
  };
  $("#as-importa", m).onclick = async () => {
    const r = await api().importa_antic($("#as-ruta").value);
    if (!r.ok) { $("#as-res").innerHTML = `<p style="color:var(--err)">${h(r.error)}</p>`; return; }
    S.ini = await api().estat_inicial(); actualitzaXips();
    $("#as-res").innerHTML = `<div class="info-caixa mt"><b>Importat:</b><ul>${r.resum.map((x) => `<li>${h(x)}</li>`).join("")}</ul>
      ${S.ini.falta.length ? `<p>Encara falta: ${S.ini.falta.map(nomFalta).join(", ")}.</p>` : ""}
      <div class="fila dreta"><button class="btn prim" id="as-fi">Següent: ordenar les carpetes</button></div></div>`;
    $("#as-fi").onclick = async () => {
      tancaModal(); S.tauler = null;
      if (!S.ini.sockseek_hi_es) await feina("baixa_sockseek", { _titol: "Baixant sockseek" });
      S.ini = await api().estat_inicial(); actualitzaXips();
      mostra("inici");
      proposaReorganitzar();
    };
  };
}
