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
  // cada opcio: el nom i una frase que l'explica a l'esquerra, el control a la dreta
  const fila = (nom, ajuda, control, cls = "") => `<div class="cf-fila ${cls}"><div class="cf-txt"><b>${nom}</b>${ajuda ? `<small>${ajuda}</small>` : ""}</div><div class="cf-ctl">${control}</div></div>`;
  const num_ = (key, val, step = 1, unitat = "") => `<span class="cf-num"><input type="number" data-k="${key}" value="${h(val ?? "")}" step="${step}">${unitat ? `<em>${unitat}</em>` : ""}</span>`;
  const estat = (ok, si, no) => `<span class="etiqueta ${ok ? "ok" : "avis"}">${ok ? si : no}</span>`;
  const ssOk = !!(c.soulseek.usuari && c.soulseek.contrasenya_posat && S.ini.sockseek_hi_es);
  const spOk = !!c.spotify.refresh_token_posat;
  const SECCIONS = [
    ["carpetes", "carpeta", "Carpetes", k.base ? "" : "falta"],
    ["connexions", "link", "Soulseek i Spotify", ssOk && spOk ? "" : "falta"],
    ["baixades", "baixa", "Baixades i qualitat", ""],
    ["biblioteca", "biblioteca", "Biblioteca i etiquetes", ""],
    ["rekordbox", "llistes", "rekordbox", ""],
    ["programada", "refresca", "Baixada programada", ""],
    ["festa", "festa", "Mode festa", ""],
    ["cerca", "cistella", "Botigues", ""],
    ["ignorades", "amaga", "Ignorades", ""],
    ["programa", "config", "Programa", ""],
  ];
  const ALIES = { soulseek: "connexions", spotify: "connexions", qualitat: "baixades", etiquetes: "biblioteca", moure: "biblioteca" };
  let actual = ALIES[anar] || anar;
  if (!SECCIONS.some((x) => x[0] === actual)) { try { actual = localStorage.getItem("cfg:sec"); } catch (e) { actual = null; } }
  if (!SECCIONS.some((x) => x[0] === actual)) actual = k.base ? "carpetes" : "carpetes";
  const sec = (id, titol, desc, cos) => `<section class="cf-sec" id="sec-${id}" ${id === actual ? "" : "hidden"}><div class="cf-sec-cap"><h2>${titol}</h2>${desc ? `<p>${desc}</p>` : ""}</div>${cos}</section>`;
  const grup = (titol, cos) => `<div class="cf-grup">${titol ? `<h3>${titol}</h3>` : ""}<div class="targeta cf-files">${cos}</div></div>`;
  const avancat = (cos) => `<details class="cf-avancat"><summary>Opcions avançades <span class="apagat">(normalment no cal tocar-les)</span></summary><div class="targeta cf-files">${cos}</div></details>`;

  vista().innerHTML = `
    <div class="cap"><div><h1>Configuració</h1><p>El que depèn d'aquest ordinador. Es desa sol a <span class="mono">${h(S.ini.dades)}</span>, fora del programa (les actualitzacions no ho toquen).</p></div>
      <div class="accions"><span class="desat" id="cf-estat">${ico("check")}Els canvis es desen sols</span></div></div>
    <div class="cf-marc">
      <nav class="cf-menu">${SECCIONS.map(([id, ic, t, falta]) => `<a data-sec="${id}" class="${id === actual ? "on" : ""}">${ico(ic)}<span>${t}</span>${falta ? `<i class="cf-falta" title="Falta configurar-ho"></i>` : ""}</a>`).join("")}</nav>
      <div class="cf-cos">

    ${sec("carpetes", "Carpetes", "Només cal triar la carpeta de música. A dins, el programa hi fa aquestes carpetes:",
      grup("", fila("Carpeta de música", "On tens (o vols tenir) tota la música.", ruta("carpetes", "base", "Tria la teva carpeta de música"))) +
      (k.base ? `<div class="cf-arbre targeta">
        <div class="cf-node arrel">${ico("carpeta")}<b>${h(k.base.split(/[\\/]/).filter(Boolean).pop() || k.base)}</b></div>
        <div class="cf-node">${ico("carpeta")}<b>${h(n.noves)}</b><span>El que es baixa. Aquí ho escoltes, ho completes i ho revises.</span></div>
        <div class="cf-node fill">${ico("carpeta")}<b>${h(n.remixos)}</b><span>Els remixos que tries.</span></div>
        <div class="cf-node">${ico("carpeta")}<b>${h(n.coleccio)}</b><span>La col·lecció bona, la que punxes. S'hi arriba des de Biblioteca › Moure.</span></div>
        <div class="cf-node">${ico("llistes")}<b>rekordbox.xml</b><span>La col·lecció i les llistes, per importar al rekordbox.</span></div>
        <div class="fila mt">${S.ini.estructura_antiga ? `<div class="avis-caixa" style="flex:1"><b>Fas servir les carpetes d'abans.</b> <button class="btn prim petit" id="cf-reorg">Veure com passar a les noves</button></div>` : `<span class="etiqueta ok">${ico("check")}Totes al seu lloc</span><span class="espai"></span><button class="btn petit" id="cf-crea">Crear les que falten</button><button class="btn petit" data-carpeta="base">${ico("carpeta")}Obrir</button>`}</div></div>` : "") +
      avancat(fila(h(n.noves), "Buit = la de l'estructura.", ruta("carpetes", "noves", k.noves)) +
        fila(h(n.remixos), "Buit = la de l'estructura.", ruta("carpetes", "remixos", k.remixos)) +
        fila(h(n.coleccio), "Buit = la de l'estructura.", ruta("carpetes", "coleccio", k.coleccio))))}

    ${sec("connexions", "Soulseek i Spotify", "D'on surten les cançons (Soulseek) i les llistes (Spotify). Les contrasenyes es desen xifrades.",
      grup(`Soulseek ${estat(ssOk, "a punt", "falta configurar")}`,
        fila("Usuari", "El teu usuari de Soulseek.", `<input type="text" data-k="soulseek.usuari" value="${v("soulseek", "usuari")}">`) +
        fila("Contrasenya", c.soulseek.contrasenya_posat ? "Desada i xifrada. Escriu-ne una de nova només si l'has canviat." : "", `<input type="password" data-k="soulseek.contrasenya" placeholder="${c.soulseek.contrasenya_posat ? "••••••••" : ""}">`) +
        fila("Programa sockseek", S.ini.sockseek_hi_es ? `<span style="color:var(--ok)">Trobat.</span> És el que busca i baixa de Soulseek.` : `<span style="color:var(--avis)">No el trobo.</span> <a href="#" id="cf-baixa-ss">Baixa'l de GitHub amb un clic</a>.`, ruta("soulseek", "sockseek", S.ini.sockseek, true)) +
        `<p class="cf-nota">Soulseek només deixa una connexió per usuari: si tens obert un altre programa de Soulseek amb el mateix usuari, un dels dos queda fora.</p>`) +
      grup(`Spotify ${estat(spOk, "connectat", "no connectat")}`,
        fila("Connexió", spOk ? "El programa pot llegir les teves llistes." : "Connecta-hi per llegir les teves llistes.", `<div class="fila"><button class="btn ${spOk ? "" : "prim"}" id="sp-connecta">${ico("spotify")}Connectar${spOk ? " de nou" : ""}</button>${spOk ? `<button class="btn" id="sp-desconnecta">Desconnectar</button>` : ""}</div>`) +
        (spOk ? "" : fila("Sense app d'Spotify", "Si no tens Premium (o no vols crear l'app): a Llistes només surten les que afegeixes per enllaç (públiques, fins a 100 cançons).", interr("spotify.sense", !!c.spotify.sense))) +
        fila("Client ID", "De la teva app de developer.spotify.com (mira els passos a sota).", `<input type="text" data-k="spotify.client_id" value="${v("spotify", "client_id")}">`) +
        fila("Client secret", c.spotify.client_secret_posat ? "Desat i xifrat." : "", `<input type="password" data-k="spotify.client_secret" placeholder="${c.spotify.client_secret_posat ? "••••••••" : ""}">`) +
        fila("Redirect URI", "Clica per copiar-la: s'ha de posar igual a l'app d'Spotify.", `<span class="mono copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span>`) +
        `<details class="desplegable cf-nota"><summary>Com aconseguir el Client ID i el secret (un sol cop)</summary><ol class="passos mt">
          <li><div>Ves a <a href="#" data-url="https://developer.spotify.com/dashboard">developer.spotify.com/dashboard</a> i entra amb el teu compte.</div></li>
          <li><div><b>Create app</b>. Nom: el que vulguis. Redirect URI: <span class="mono copia" data-copia="${h(S.ini.redirect)}">${h(S.ini.redirect)}</span>, <b>Add</b>. Marca <b>Web API</b> i desa.</div></li>
          <li><div>A <b>Settings</b> hi ha el Client ID; el secret, a <b>View client secret</b>. Enganxa'ls aquí i clica <b>Connectar</b>.</div></li>
          <li><div>Spotify demana que el propietari de l'app tingui Premium, i les llistes que no són teves només es poden llegir per la pàgina pública (fins a 100 cançons).</div></li></ol></details>`) +
      grup(`Com sona ${estat((c.classificacio || {}).model_so !== false, "activat", "desactivat")}`,
        fila("Reconèixer l'estil pel so", "El programa escolta cada cançó amb un model que distingeix 400 estils de Discogs (Tech House, Afro House, Melodic Techno, Reggaeton...). És la font que més pesa. Es baixa un sol cop (18 MB) i després funciona sense internet (menys d'un segon per cançó).", interr("classificacio.model_so", (c.classificacio || {}).model_so !== false)) +
        `<div class="suau petit cf-nota">Model Discogs-EffNet d'Essentia (Music Technology Group, Universitat Pompeu Fabra), llicència CC BY-NC-SA 4.0: <b>només per a ús no comercial</b>.</div>`) +
      grup(`Apple Music ${estat((c.classificacio || {}).apple_music !== false, "activat", "desactivat")}`,
        fila("Gènere de cada cançó", "Gratis i sense compte. Apple Music té el gènere que hi posa la discogràfica a cada cançó (House, Techno, Hip-Hop/Rap, Urbano latino...). Va lent (unes 20 cançons per minut) però només es pregunta un cop per cançó.", interr("classificacio.apple_music", (c.classificacio || {}).apple_music !== false))) +
      grup(`Last.fm ${estat(!!(c.classificacio || {}).lastfm_key_posat, "posada", "opcional")}`,
        fila("Clau de l'API", `Només si ja en tenies una d'abans de l'1 de desembre de 2026: ara Last.fm demana la subscripció Pro per fer-ne una de nova (no cal: Apple Music i Discogs ja fan aquesta feina). ${(c.classificacio || {}).lastfm_key_posat ? "Desada i xifrada." : ""}`, `<input type="password" data-k="classificacio.lastfm_key" placeholder="${(c.classificacio || {}).lastfm_key_posat ? "••••••••" : "enganxa-la aquí"}">`)) +
      grup(`Discogs ${estat(!!(c.classificacio || {}).discogs_token_posat, "posat", "opcional")}`,
        fila("Token personal", `Opcional i gratis. Per proposar el <b>gènere</b> i, sobretot, el <b>subgènere</b>: Discogs té l'estil de cada disc (Tech House, Deep House, Afro House, Melodic Techno...). ${(c.classificacio || {}).discogs_token_posat ? "Desat i xifrat." : ""}`, `<input type="password" data-k="classificacio.discogs_token" placeholder="${(c.classificacio || {}).discogs_token_posat ? "••••••••" : "enganxa'l aquí"}">`) +
        `<details class="desplegable cf-nota"><summary>Com aconseguir-lo (gratis, 2 minuts, sense crear cap app)</summary><ol class="passos mt">
          <li><div>Fes-te un compte a <a href="#" data-url="https://accounts.discogs.com/register">discogs.com</a> (si no en tens) i confirma el correu.</div></li>
          <li><div>Ves a <a href="#" data-url="https://www.discogs.com/settings/developers">discogs.com/settings/developers</a> i clica <b>Generate new token</b>.</div></li>
          <li><div>Copia el token i enganxa'l aquí. Després, a <b>Gènere i energia</b>, clica <b>Tornar a proposar</b>: el que ja s'havia mirat es completa amb Discogs.</div></li></ol></details>`))}

    ${sec("baixades", "Baixades i qualitat", "Com es busquen les cançons i què es considera prou bo. Es comprova cada cançó en baixar-la.",
      grup("Qualitat mínima",
        fila("Bitrate mínim", "Només es baixen mp3 d'aquest bitrate o més.", num_("qualitat.kbps_minim", c.qualitat.kbps_minim, 1, "kbps")) +
        fila("Fins on ha d'arribar el so", "Si el so es talla per sota, és un «fake» (un mp3 pitjor inflat a 320) i es rebutja. 19 kHz és un bon punt.", num_("qualitat.khz_minim", c.qualitat.khz_minim, 0.5, "kHz"))) +
      grup("Si no la troba o surt dolenta",
        fila("Provar altres fonts", "Quantes fonts més prova quan una cançó surt tallada.", num_("qualitat.reintents_maxims", c.qualitat.reintents_maxims, 1, "fonts")) +
        fila("Buscar-la amb noms més simples", "Si no surt amb el nom d'Spotify, la busca de més maneres i et baixa fins a 3 opcions perquè triïs la bona (Activitat › Per triar).", interr("fonts.cerca_simple", (c.fonts || {}).cerca_simple !== false)) +
        fila("També a SoundCloud", "Les descàrregues que l'artista ha deixat obertes (mai l'streaming).", interr("fonts.soundcloud", c.fonts.soundcloud))) +
      avancat(
        fila("Cerca ràpida", "El sockseek no espera totes les respostes de Soulseek: va més de pressa.", interr("soulseek.cerca_rapida", c.soulseek.cerca_rapida)) +
        fila("Marge per a millors versions", "A Qualitat › Tornar-la a buscar, una versió nova ha de superar la teva com a mínim en això.", num_("qualitat.khz_marge_millora", c.qualitat.khz_marge_millora, 0.5, "kHz"))))}

    ${sec("biblioteca", "Biblioteca i etiquetes", "Quan una cançó és llesta per passar a la col·lecció, i com es proposen les dades d'Spotify.",
      grup(`Llesta per moure a ${h(n.coleccio)}`,
        fila("Ha de tenir", "L'energia és el camp Àlbum (+1 a +5). La dècada surt de l'any.", `<div class="pastilles" id="mv-obl">${["titol", "artista", "energia", "genere", "any", "caratula"].map((x) => `<span class="pastilla ${mv.obligatoris.includes(x) ? "on" : ""}" data-v="${x}">${CAMP_NOM[x]}</span>`).join("")}</div>`) +
        fila("I bona qualitat", "No deixa moure les que tenen el so tallat per sota del mínim.", interr("moure.qualitat_ok", mv.qualitat_ok)) +
        fila("Incloure els remixos", `També es mouen les de ${h(n.remixos)}.`, interr("moure.inclou_remixos", mv.inclou_remixos))) +
      grup("Etiquetes",
        fila("Prefix dels remixos", "Es posa davant de l'artista dels remixos que tries.", `<input type="text" data-k="etiquetes.prefix_remix" value="${v("etiquetes", "prefix_remix")}" style="width:160px">`) +
        fila("Mp3tag", "Opcional: les etiquetes ja es poden editar a Biblioteca. Si el tens, cada cançó té un botó per obrir-la amb el Mp3tag.", ruta("programes", "mp3tag", S.ini.programes.mp3tag || "no instal·lat (no cal)", true))) +
      grup("Puntuació de les propostes (0 a 10)",
        fila("Dades d'Spotify", "Les propostes amb menys punts surten desmarcades. 10 = segur que és la mateixa gravació; 7,5 = la mateixa cançó amb algun detall que no lliga. També es canvia a la mateixa pantalla.", num_("etiquetes.minim", c.etiquetes.minim ?? 7.5, 0.5, "de 10")) +
        fila("Gènere i energia", "10 = totes les pistes diuen el mateix; 7,5 = tres de cada quatre.", num_("classificacio.minim", (c.classificacio || {}).minim ?? 7.5, 0.5, "de 10"))) +
      avancat(
        fila("Mínim per proposar títol i artista", "Per sota d'aquí ni te'l proposo. Escala interna de 0 a 14 (5 = 3,6 sobre 10).", num_("etiquetes.llindar_titol", c.etiquetes.llindar_titol, 0.5)) +
        fila("Mínim per proposar any i caràtula", "Escala de 0 a 10 (4,5 = 4,5 sobre 10).", num_("etiquetes.llindar_dades", c.etiquetes.llindar_dades, 0.5))))}

    ${sec("rekordbox", "rekordbox", "El programa escriu un rekordbox.xml amb la col·lecció i llistes fetes; el rekordbox l'importa i analitza les cançons.",
      grup("",
        fila("Actualitzar el rekordbox.xml", "Cada cop que mous cançons a la col·lecció.", interr("rekordbox.activa", rb.activa)) +
        fila("Llistes que hi fa", "", `<div class="cf-xecs">${[["per_genere", "Per gènere"], ["per_energia", "Per energia"], ["per_llista", "Per llista d'Spotify"]].map(([x, t]) => `<label>${interr("rekordbox." + x, rb[x])}${t}</label>`).join("")}</div>`) +
        fila("Escriure'l ara", S.ini.rekordbox.ultim ? `Últim: ${new Date(S.ini.rekordbox.ultim.quan * 1000).toLocaleString("ca-ES")} · ${num(S.ini.rekordbox.ultim.n)} cançons` : "Encara no s'ha escrit mai.", `<button class="btn" id="rb-ara">${ico("refresca")}Escriure'l ara</button>`) +
        `<details class="desplegable cf-nota"><summary>Com connectar-lo al rekordbox (un sol cop)</summary><ol class="passos mt">
          <li><div>rekordbox › <b>Preferències › Visualització › Disposició</b>: marca <b>rekordbox xml</b>.</div></li>
          <li><div><b>Preferències › Avançat › Base de dades › rekordbox xml › Biblioteca importada</b>: tria <span class="mono">${h(S.ini.rekordbox.xml)}</span>.</div></li>
          <li><div><b>Preferències › Anàlisi</b>: activa l'<b>anàlisi automàtica</b> en importar.</div></li>
          <li><div>A l'arbre, <b>rekordbox xml › Musica</b>: clic dret a una llista (o a tota la carpeta) › <b>Importar</b>.</div></li>
          <li><div>Després de moure cançons: clic dret a <b>rekordbox xml</b> › <b>Actualitzar</b> i torna a importar.</div></li></ol></details>`) +
      avancat(fila("On es desa", "Buit = a la carpeta de música.", `<input type="text" data-k="rekordbox.xml" value="${v("rekordbox", "xml")}" placeholder="${h(S.ini.rekordbox.xml)}">`)))}

    ${sec("programada", "Baixada programada", "Baixa sola el que falta de les llistes marcades (menys les ignorades) i t'avisa amb una notificació. L'ordinador ha d'estar encès (si no, ho fa en engegar-lo).",
      grup("",
        fila("Activa", "", `<label class="interruptor"><input type="checkbox" id="pg-activa" ${prog.activa ? "checked" : ""}><i></i></label>`) +
        fila("Hora", "", `<input type="time" id="pg-hora" value="${h(prog.hora)}" style="width:120px">`) +
        fila("Dies", "", `<div class="pastilles" id="pg-dies">${["DL", "DT", "DC", "DJ", "DV", "DS", "DG"].map((d) => `<span class="pastilla ${prog.dies.includes(d) ? "on" : ""}" data-d="${d}">${d}</span>`).join("")}</div>`) +
        fila("També SoundCloud", "", `<label class="interruptor"><input type="checkbox" id="pg-sc" ${prog.inclou_soundcloud ? "checked" : ""}><i></i></label>`) +
        `<div class="fila cf-nota"><button class="btn prim" id="pg-desa">Desar la programació</button><span class="suau petit" id="pg-estat"></span></div>`))}

    ${sec("festa", "Mode festa", "Una llista d'Spotify on la gent hi afegeix cançons i el programa les baixa soles.",
      grup("",
        fila("Gènere que posa", "El de la llista intel·ligent del rekordbox. Només el mode festa omple el gènere.", `<input type="text" data-k="festa.genere" value="${v("festa", "genere")}" style="width:200px">`) +
        fila("Subcarpeta", `Dins de ${h(n.coleccio)}; a dins, una carpeta per festa (la data).`, `<input type="text" data-k="festa.subcarpeta" value="${v("festa", "subcarpeta")}" style="width:200px">`) +
        fila("Bitrate mínim", "Prefereix 320, però accepta des d'aquí. No mira els kHz: a la festa mana la rapidesa.", num_("festa.kbps_minim", c.festa.kbps_minim, 1, "kbps")) +
        fila("Mira la llista cada", "", num_("festa.interval", c.festa.interval, 1, "segons")) +
        fila("Intents per cançó", "Si una no surt, la torna a buscar cada 5 minuts fins a aquest nombre de cops.", num_("festa.reintents", c.festa.reintents, 1, "cops"))))}

    ${sec("cerca", "Botigues", "Les que surten al botó de comprar de cada cançó de la Cerca.",
      grup("", fila("On es pot aconseguir", "Les de subscripció (DJcity, ZIPDJ, VOLUMO) obren la web: allà cal entrar amb el teu compte.", `<div class="pastilles" id="cf-botigues">${Object.entries(BOTIGUES).map(([kk, b]) => `<span class="pastilla ${(c.botigues || []).includes(kk) ? "on" : ""}" data-v="${kk}">${h(b.nom)}</span>`).join("")}</div>`)))}

    ${sec("ignorades", `Cançons ignorades <span class="sec-n">${ign.length}</span>`, "A Llistes, el botó Ignorar fa que una cançó no te la torni a proposar. Aquí les pots recuperar.",
      `<div class="targeta">${ign.length ? `<table class="taula"><tbody>${ign.slice(0, 200).map((x) => `<tr><td><b>${h(x.titol)}</b> <span class="suau">${h((x.artistes || []).join(", "))}</span></td><td class="apagat petit">${h(x.quan)}</td><td class="acc"><button class="btn petit" data-desig="${h(x.clau)}">Recuperar</button></td></tr>`).join("")}</tbody></table>` : `<p class="suau">Cap.</p>`}</div>`)}

    ${sec("programa", "Programa", "",
      grup("",
        fila("Versió", h(S.ini.versio.missatge || ""), `<span><b>${h(S.ini.versio.commit || "?")}</b> <span class="suau">· ${h(S.ini.versio.data || "")}</span></span>`) +
        fila("Mirar si n'hi ha de noves en obrir", "Cada cop que obres el programa mira GitHub i et pregunta si l'actualitzes.", interr("actualitzacions.en_obrir", (c.actualitzacions || {}).en_obrir !== false)) +
        fila("Actualitzacions", "", `<button class="btn" id="pr-comprova">${ico("refresca")}Buscar-ne ara</button>`) +
        `<div id="pr-res" class="cf-nota"></div>`) +
      grup("En segon pla",
        fila("Tancar la finestra = continuar en segon pla", `El programa queda a la safata (al costat del rellotge): les feines, la baixada programada i el mode festa continuen. Per tornar-lo a obrir, clica la icona; per tancar-lo del tot, clic dret › Sortir del tot.${S.ini.safata === false ? " <b>Ara no hi ha icona a la safata: fes Actualitzar perquè s'instal·li el que falta.</b>" : ""}`, interr("segon_pla.activa", (c.segon_pla || {}).activa !== false)) +
        fila("Obrir-lo en engegar Windows", "Comença en segon pla, només amb la icona de la safata (sense finestra).", interr("segon_pla.amb_windows", !!(c.segon_pla || {}).amb_windows))) +
      grup("Eines",
        fila("Accés directe", "A l'escriptori i al menú Inici, per ancorar-lo a la barra de tasques.", `<button class="btn" id="pr-acces">Crear-lo</button>`) +
        fila("Diagnòstic", "Prova que tot funcioni (sockseek, ffmpeg, Spotify, carpetes...).", `<button class="btn" id="pr-diag">Provar-ho tot</button>`) +
        fila("Sistema antic", "Importa la configuració del ! MUSICA.bat.", `<button class="btn" id="cf-importa">Importar</button>`) +
        fila("Carpeta de dades", "Configuració, reports i memòria del programa.", `<button class="btn" data-mostra='${q(S.ini.dades)}'>${ico("carpeta")}Obrir</button>`)))}
      </div></div>`;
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
  // una seccio a la vegada (es recorda l'ultima)
  $$(".cf-menu [data-sec]").forEach((x) => (x.onclick = () => {
    $$(".cf-menu [data-sec]").forEach((y) => y.classList.toggle("on", y === x));
    $$(".cf-sec").forEach((t) => (t.hidden = t.id !== "sec-" + x.dataset.sec));
    try { localStorage.setItem("cfg:sec", x.dataset.sec); } catch (e) { /* res */ }
    vista().scrollTop = 0;
  }));
  $("#cf-importa").onclick = assistent;
  if ($("#cf-reorg")) $("#cf-reorg").onclick = proposaReorganitzar;
  if ($("#cf-crea")) $("#cf-crea").onclick = async () => { await api().crea_estructura(); toast("Carpetes creades.", "ok"); };
  $$("#mv-obl .pastilla, #pg-dies .pastilla, #cf-botigues .pastilla").forEach((x) => (x.onclick = () => x.classList.toggle("on")));
  if ($("#cf-baixa-ss")) $("#cf-baixa-ss").onclick = async (e) => { e.preventDefault(); const f = await feina("baixa_sockseek", { _titol: "Baixant sockseek" }); if (teResultat(f)) { toast(`sockseek ${h(f.resultat.versio)} a punt.`, "ok"); mostra("config", "soulseek"); } };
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
    const s = $("#sec-" + (ALIES[anar] || anar));
    if (s) { s.classList.add("ressalta"); setTimeout(() => s.classList.remove("ressalta"), 1700); }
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
  if (r.avis) toast(h(r.avis), "err");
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

/* ------------------------------------------------------------------ assistent
   El primer cop, pas a pas i amb preguntes (també per a algú que no ho ha fet mai):
   0 sistema antic? · 1 carpeta · 2 Soulseek · 3 Spotify · 4 fet. Cada pas desa sol. */
S.as = null;
async function assistent() {
  S.as = { pas: 0, antic: await api().busca_antic(), ss: null, sp: null };
  modal(`<div id="as"></div>`, { tanca: false });
  pintaAssistent();
}
const PASSOS_AS = ["Benvinguda", "Carpeta", "Soulseek", "Spotify", "Fet"];
function triaAs(clau, opcions) {
  return `<div class="as-opcions">${opcions.map(([v, t, d]) => `<button class="as-op ${S.as[clau] === v ? "on" : ""}" data-as-tria="${clau}:${v}"><b>${t}</b>${d ? `<span>${d}</span>` : ""}</button>`).join("")}</div>`;
}
function pintaAssistent() {
  const A = S.as, c = $("#as");
  if (!c) return;
  const cfg = S.ini.config, red = S.ini.redirect;
  const cap = `<div class="fila" style="gap:16px"><div class="vinil ${A.pas < 4 ? "gira" : ""}" style="width:48px;height:48px"><span></span></div><div><h2 style="margin:0">${A.pas === 0 ? "Benvingut a Musica" : PASSOS_AS[A.pas]}</h2>
      <div class="as-passos">${PASSOS_AS.map((p, i) => `<span class="${i < A.pas ? "fet" : i === A.pas ? "ara" : ""}">${i + 1}. ${p}</span>`).join("")}</div></div></div>`;
  let cos = "", peu = "";
  if (A.pas === 0) {
    cos = `<p class="suau">Et faré unes quantes preguntes i ho deixarem a punt en uns minuts. Tot es pot canviar després a Configuració.</p>
      <h3>Ja feies servir el «! MUSICA.bat»?</h3>${triaAs("antic_si", [["si", "Sí", "Importo la configuració que ja tenies"], ["no", "No, és el primer cop", "Ho posem a punt de zero"]])}
      ${A.antic_si === "si" ? `<div class="targeta mt"><p class="suau petit">Importo les carpetes, l'usuari de Soulseek, les credencials i el permís d'Spotify, les llistes i el sockseek. Les contrasenyes es desen xifrades.</p>
        <div class="ruta mt"><input type="text" id="as-ruta" value="${h(A.antic || "")}" placeholder="La carpeta on hi ha el ! MUSICA.bat i _sistema"><button class="btn" id="as-tria">Tria...</button></div>
        <div class="fila dreta mt"><button class="btn prim" id="as-importa">Importar</button></div><div id="as-res"></div></div>` : ""}`;
    peu = A.antic_si === "no" ? `<button class="btn prim" data-as-seg>Següent</button>` : "";
  } else if (A.pas === 1) {
    cos = `<p class="suau">On vols la música? Tria una carpeta (per exemple <b>Documents\\Música</b>). Hi faré dues carpetes: <b>1 Noves</b> (el que baixes) i <b>2 Música</b> (la col·lecció, quan l'has revisat).</p>
      <div class="ruta mt"><input type="text" id="as-base" value="${h(S.ini.carpetes.base || "")}" placeholder="Per exemple: Documents\\Música"><button class="btn" id="as-tria2">Tria...</button></div>`;
    peu = `<button class="btn prim" id="as-carpeta">Crear les carpetes i seguir</button>`;
  } else if (A.pas === 2) {
    cos = `<p class="suau">La música es baixa de <b>Soulseek</b>, una xarxa on la gent comparteix música. Cal un usuari.</p>
      <h3>Tens compte de Soulseek?</h3>${triaAs("ss", [["si", "Sí", "Posa el teu usuari i contrasenya"], ["no", "No", "Te'l fas ara, en 10 segons"]])}
      ${A.ss ? `<div class="targeta mt">${A.ss === "no" ? `<p class="petit">No cal registrar-se enlloc: <b>inventa't un nom d'usuari</b> (que sigui estrany, perquè no existeixi) i <b>una contrasenya</b>. El compte es crea sol la primera vegada que el programa entra a Soulseek. <b>Apunta-te-la</b>: si la perds, no es pot recuperar.</p>` : ""}
        <label class="camp"><span>Usuari</span><input type="text" id="as-ssu" value="${h(cfg.soulseek.usuari || "")}" autocomplete="off"></label>
        <label class="camp mt"><span>Contrasenya</span><input type="password" id="as-ssp" placeholder="${cfg.soulseek.contrasenya_posat ? "•••••••• (desada)" : ""}"></label>
        <p class="apagat petit mt">Soulseek només deixa una connexió per usuari: no facis servir el mateix usuari en un altre programa alhora.</p></div>` : ""}`;
    peu = `<button class="btn fantasma" data-as-salta>Ara no</button>${A.ss ? `<button class="btn prim" id="as-ss">Desar i seguir</button>` : ""}`;
  } else if (A.pas === 3) {
    cos = `<p class="suau">Amb <b>Spotify</b> el programa llegeix les teves llistes i et diu què et falta. Per fer-ho, Spotify demana crear una «app» (5 minuts, un sol cop) i que el seu propietari tingui <b>Premium</b>.</p>
      <h3>Tens Spotify?</h3>${triaAs("sp", [["premium", "Sí, Premium", "Creem l'app pas a pas"], ["gratis", "Sí, gratuït", "Algú amb Premium t'hi pot afegir"], ["no", "No en tinc", "Pots fer servir enllaços de llistes"]])}
      ${A.sp === "premium" ? `<div class="targeta mt"><ol class="passos">
          <li><div>Obre <a href="#" data-url="https://developer.spotify.com/dashboard">developer.spotify.com/dashboard</a> i entra amb el teu compte d'Spotify (accepta les condicions si t'ho demana).</div></li>
          <li><div>Clica <b>Create app</b>. Nom i descripció: el que vulguis (p. ex. «Musica»).</div></li>
          <li><div>A <b>Redirect URIs</b> enganxa això (clica per copiar-ho): <span class="mono copia" data-copia="${h(red)}">${h(red)}</span> i clica <b>Add</b>.</div></li>
          <li><div>Marca <b>Web API</b>, accepta i <b>Save</b>.</div></li>
          <li><div>A <b>Settings</b> copia el <b>Client ID</b> i, a <b>View client secret</b>, el secret. Enganxa'ls aquí:</div></li></ol>
        <label class="camp mt"><span>Client ID</span><input type="text" id="as-cid" value="${h(cfg.spotify.client_id || "")}" autocomplete="off"></label>
        <label class="camp mt"><span>Client secret</span><input type="password" id="as-csec" placeholder="${cfg.spotify.client_secret_posat ? "•••••••• (desat)" : ""}"></label>
        <p class="apagat petit mt">En clicar «Connectar» s'obre el navegador: entra amb el teu Spotify i dona-li a <b>Agree</b>.</p></div>`
      : A.sp === "gratis" ? `<div class="targeta mt"><p class="petit">Spotify només deixa crear l'app a comptes Premium. Tens dues opcions:</p><ol class="passos">
          <li><div><b>Algú amb Premium</b> (per exemple qui t'ha passat el programa) crea l'app com al pas de «Premium», a <b>User Management</b> hi afegeix el <b>correu del teu Spotify</b> i et passa el Client ID i el secret. Llavors tria «Sí, Premium» i enganxa'ls.</div></li>
          <li><div><b>Sense app</b>: afegeix les teves llistes amb <b>Afegir per enllaç</b> a Llistes (a Spotify: ··· › Compartir › Copiar l'enllaç). Han de ser públiques i se'n llegeixen fins a 100 cançons. També pots escriure les cançons a <b>Cerca</b>.</div></li></ol></div>`
      : A.sp === "no" ? `<div class="targeta mt"><p class="petit">Cap problema. Pots escriure les cançons que vols a <b>Cerca</b>, o enganxar l'enllaç d'una llista pública d'Spotify a <b>Llistes › Afegir per enllaç</b> (no cal compte).</p></div>` : ""}`;
    peu = `<button class="btn fantasma" data-as-salta>Ara no</button>${A.sp === "premium" ? `<button class="btn prim" id="as-spc">${ico("spotify")}Connectar</button>` : A.sp ? `<button class="btn prim" id="as-sense">Seguir sense app</button>` : ""}`;
  } else {
    const f = new Set(S.ini.falta), ok = (x) => `<span style="color:${x ? "var(--ok)" : "var(--avis)"}">${x ? "✓" : "—"}</span>`;
    cos = `<p class="suau">Ja està. Això és el que tens:</p><ul class="as-resum">
        <li>${ok(!f.has("carpeta_musica"))} Carpeta de música: <b>${h(S.ini.carpetes.base || "—")}</b></li>
        <li>${ok(!f.has("sockseek"))} sockseek (el que baixa de Soulseek)${f.has("sockseek") ? ` <span class="apagat">— l'estic baixant; si falla, Configuració › Soulseek</span>` : ""}</li>
        <li>${ok(!f.has("soulseek"))} Usuari de Soulseek${f.has("soulseek") ? " <span class=\"apagat\">— el pots posar a Configuració › Soulseek</span>" : ""}</li>
        <li>${ok(cfg.spotify.client_id && cfg.spotify.client_secret_posat)} Spotify${cfg.spotify.sense ? " <span class=\"apagat\">— sense app: llistes per enllaç i Cerca</span>" : ""}</li></ul>
      <p class="suau petit">Per començar: <b>Llistes</b> (marca les que vols tenir i et dic què et falta) o <b>Cerca</b> (escriu cançons). El que baixis va a <b>1 Noves</b>; quan ho hagis revisat, ho passes a <b>2 Música</b> des de Biblioteca.</p>`;
    peu = `<button class="btn" data-as-anar="cerca">Anar a Cerca</button><button class="btn prim" data-as-anar="llistes">Anar a Llistes</button>`;
  }
  c.innerHTML = cap + `<div class="mt2">${cos}</div><div class="fila dreta mt2">${A.pas > 0 && A.pas < 4 ? `<button class="btn fantasma" data-as-enrere>Enrere</button><span class="espai"></span>` : A.pas === 0 ? `<button class="btn fantasma" onclick="tancaModal()">Més tard</button><span class="espai"></span>` : ""}${peu}</div>`;
  lligaAssistent(c);
}
function lligaAssistent(c) {
  const A = S.as, seg = () => { A.pas += 1; pintaAssistent(); };
  const refresca = async () => { S.ini = await api().estat_inicial(); actualitzaXips(); };
  $$("[data-as-tria]", c).forEach((b) => (b.onclick = () => { const [k, v] = b.dataset.asTria.split(":"); A[k] = v; pintaAssistent(); }));
  $$("[data-as-seg]", c).forEach((b) => (b.onclick = seg));
  $$("[data-as-salta]", c).forEach((b) => (b.onclick = seg));
  $$("[data-as-enrere]", c).forEach((b) => (b.onclick = () => { A.pas -= 1; pintaAssistent(); }));
  $$("[data-as-anar]", c).forEach((b) => (b.onclick = () => { tancaModal(); S.as = null; S.llistes = null; mostra(b.dataset.asAnar); }));
  if ($("#as-tria")) $("#as-tria").onclick = async () => { const r = await api().tria_carpeta($("#as-ruta").value); if (r) $("#as-ruta").value = r; };
  if ($("#as-tria2")) $("#as-tria2").onclick = async () => { const r = await api().tria_carpeta($("#as-base").value); if (r) $("#as-base").value = r; };
  if ($("#as-importa")) $("#as-importa").onclick = async () => {
    const r = await api().importa_antic($("#as-ruta").value);
    if (!r.ok) { $("#as-res").innerHTML = `<p style="color:var(--err)">${h(r.error)}</p>`; return; }
    await refresca();
    $("#as-res").innerHTML = `<div class="info-caixa mt"><b>Importat:</b><ul>${r.resum.map((x) => `<li>${h(x)}</li>`).join("")}</ul>
      ${S.ini.falta.length ? `<p>Encara falta: ${S.ini.falta.map(nomFalta).join(", ")}.</p>` : ""}
      <div class="fila dreta"><button class="btn prim" id="as-fi">Següent: ordenar les carpetes</button></div></div>`;
    $("#as-fi").onclick = async () => {
      tancaModal(); S.as = null; S.tauler = null;
      if (!S.ini.sockseek_hi_es) await feina("baixa_sockseek", { _titol: "Baixant sockseek" });
      await refresca();
      mostra("inici");
      proposaReorganitzar();
    };
  };
  if ($("#as-carpeta")) $("#as-carpeta").onclick = async () => {
    const base = $("#as-base").value.trim();
    if (!base) return toast("Tria una carpeta.", "avis");
    await api().desa_config({ carpetes: { base } });
    await api().crea_estructura();
    await refresca();
    if (!S.ini.sockseek_hi_es) feina("baixa_sockseek", { _titol: "Baixant sockseek" }).then(refresca);   // mentrestant, seguim
    seg();
  };
  if ($("#as-ss")) $("#as-ss").onclick = async () => {
    const usuari = $("#as-ssu").value.trim(), contrasenya = $("#as-ssp").value;
    if (!usuari || (!contrasenya && !S.ini.config.soulseek.contrasenya_posat)) return toast("Posa l'usuari i la contrasenya.", "avis");
    await api().desa_config({ soulseek: { usuari, contrasenya } });
    await refresca(); seg();
  };
  if ($("#as-sense")) $("#as-sense").onclick = async () => { await api().desa_config({ spotify: { sense: true } }); await refresca(); seg(); };
  if ($("#as-spc")) $("#as-spc").onclick = async () => {
    const client_id = $("#as-cid").value.trim(), client_secret = $("#as-csec").value.trim();
    if (!client_id || (!client_secret && !S.ini.config.spotify.client_secret_posat)) return toast("Enganxa el Client ID i el secret.", "avis");
    await api().desa_config({ spotify: { client_id, client_secret, sense: false } });
    toast("T'he obert el navegador: entra a Spotify i dona-li a «Agree».", "");
    const f = await feina("connecta_spotify", { _titol: "Connectant Spotify" });
    await refresca();
    if (teResultat(f)) { toast(`Spotify connectat com a ${h(f.resultat.nom)}.`, "ok"); seg(); }
    else toast("No s'ha pogut connectar. Comprova el Client ID, el secret i la Redirect URI.", "err");
  };
}
