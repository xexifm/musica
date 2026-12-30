// API simulada per provar la finestra en un navegador normal (sense Python).
// La carrega proves/ui/captures.py abans de l'app; no es fa servir mai al programa real.
(function () {
  const cov = (c1, c2) => "data:image/svg+xml;utf8," + encodeURIComponent(
    `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='${c1}'/><stop offset='1' stop-color='${c2}'/></linearGradient></defs><rect width='10' height='10' fill='url(#g)'/><circle cx='5' cy='5' r='2.2' fill='rgba(0,0,0,.25)'/></svg>`);
  const pals = [["#ff7a59", "#7b2ff7"], ["#00c6ff", "#0072ff"], ["#f7971e", "#ffd200"], ["#11998e", "#38ef7d"], ["#fc466b", "#3f5efb"], ["#8e2de2", "#4a00e0"], ["#f953c6", "#b91d73"], ["#43cea2", "#185a9d"]];
  const C = (i) => cov(...pals[i % pals.length]);
  const tr = (a, t, y, d, i, llista) => ({ title: t, artists: a, year: y, dur: d, cover: C(i), cover_petita: C(i), clau: (a.join() + t).toLowerCase(), llista, ignorada: false, repetida: false });
  const P = "C:\\Users\\jo\\Musica\\";
  const cfg = {
    classificacio: { generes: [], minim: 7.5, lastfm_key: "", lastfm_key_posat: false, prefix_llistes: "DJ " },
    segon_pla: { activa: true, amb_windows: false },
    carpetes: { base: P.slice(0, -1), coleccio: "", noves: "", remixos: "" },
    botigues: ["beatport", "traxsource", "bandcamp", "juno", "itunes", "soundcloud", "djcity", "zipdj", "volumo"],
    soulseek: { usuari: "usuari_prova", contrasenya: "", contrasenya_posat: true, sockseek: "", cerca_rapida: true },
    spotify: { client_id: "abcd1234efgh", client_secret: "", client_secret_posat: true, refresh_token_posat: true, port: 48721 },
    llistes: { seleccionades: ["a", "b", "__liked__"], noms: {}, manuals: [] },
    qualitat: { kbps_minim: 320, khz_minim: 19, khz_marge_millora: 1, reintents_maxims: 3 },
    fonts: { soundcloud: true }, etiquetes: { prefix_remix: "REMIX", llindar_titol: 5, llindar_dades: 4.5, minim: 7.5 },
    programes: { mp3tag: "" },
    moure: { obligatoris: ["titol", "artista", "energia", "genere", "any"], qualitat_ok: true, inclou_remixos: true },
    rekordbox: { activa: true, xml: "", per_genere: true, per_energia: true, per_llista: true },
    festa: { llista: "a", interval: 30, kbps_minim: 192, genere: "Automatic", subcarpeta: "Festa", reintents: 3 },
    programada: { activa: true, hora: "03:30", dies: ["DL", "DT", "DC", "DJ", "DV", "DS", "DG"], inclou_soundcloud: true },
  };
  const ini = {
    versio: { commit: "a1b2c3d", data: "28/11/2026 18:40", missatge: "Programa nou de musica", branca: "main", git: true },
    config: cfg, carpetes: { base: P.slice(0, -1), coleccio: P + "2 Música", noves: P + "1 Noves", remixos: P + "1 Noves\\Remixos", alternatives: P + "_alternatives" },
    noms: { noves: "1 Noves", remixos: "Remixos", coleccio: "2 Música", alternatives: "_alternatives" },
    estructura_antiga: true, rekordbox: { xml: P + "rekordbox.xml", ultim: { quan: Date.now() / 1000 - 7200, n: 3184 } },
    falta: window.__FALTA || [], sockseek: "C:\\Users\\jo\\AppData\\Local\\Musica\\eines\\sockseek.exe", sockseek_hi_es: true,
    redirect: "http://127.0.0.1:48721/callback", windows: true, feina: null,
    programes: { mp3tag: "C:\\Program Files\\Mp3tag\\Mp3tag.exe" },
    dades: "C:\\Users\\jo\\AppData\\Local\\Musica", importat: P, backup: { quan: "27/11/2026 21:10", n: 14, lots: 2 },
  };
  const llistes = [
    { id: "__liked__", nom: "Cançons que m'agraden", liked: true, meva: true, total: null },
    { id: "a", nom: "DJ", meva: true, total: 100, imatge: C(0) }, { id: "b", nom: "DJ Chill", meva: true, total: 87, imatge: C(1) },
    { id: "c", nom: "DJ Reggaeton", meva: true, total: 99, imatge: C(2) }, { id: "d", nom: "DJ 80", meva: true, total: 89, imatge: C(3) },
    { id: "e", nom: "DJ Vocal", meva: true, total: 20, imatge: C(4) }, { id: "f", nom: "Tech House Weekly", meva: false, propietari: "Spotify", total: 100, imatge: C(5) },
    { id: "g", nom: "DJ italia", meva: true, total: 23, imatge: C(6) }, { id: "h", nom: "Garage", meva: false, propietari: "pau.dj", manual: true, total: null },
  ];
  const comp = {
    total_falten: 7, llistes: [
      { id: "a", nom: "DJ", total: 100, tens: 96, avis: "", les_tens: [Object.assign(tr(["Dom Dolla"], "Saving Up", "2023", 190, 5, "DJ"), { path: P + "3 Col·lecció\\Dom Dolla - Saving Up.mp3", nom: "Dom Dolla - Saving Up.mp3" })], falten: [tr(["Alok", "Ella Eyre"], "Deep Down (feat. Never Dull)", "2019", 196, 0, "DJ"), tr(["Fisher"], "Losing It", "2018", 247, 1, "DJ"), tr(["Mau P"], "Drugs From Amsterdam", "2022", 158, 2, "DJ"), tr(["John Summit"], "Where You Are", "2023", 178, 3, "DJ"), Object.assign(tr(["Avicii"], "Levels - Skrillex Remix", "2011", 280, 4, "DJ"), { altra_versio: "Avicii - Levels.mp3", altra_path: P + "2 Música\\Avicii - Levels.mp3", altra_dur: 199, altra_path: P + "2 Música\\Avicii - Levels.mp3" })] },
      { id: "b", nom: "DJ Chill", total: 87, tens: 85, avis: "", falten: [tr(["Paul Kalkbrenner"], "Feed Your Head", "2012", 312, 4, "DJ Chill"), Object.assign(tr(["Bonobo"], "Kerala", "2017", 245, 5, "DJ Chill"), { ignorada: true })] },
      { id: "__liked__", nom: "Cançons que m'agraden", total: 412, tens: 410, avis: "", falten: [tr(["Rosalía"], "Despechá", "2022", 157, 6, "Cançons que m'agraden"), tr(["Bad Bunny"], "Tití Me Preguntó", "2022", 243, 7, "Cançons que m'agraden")] },
    ],
  };
  window.__COMP = comp;
  const op = (nom, cerca, khz, durada, semblanca, u) => ({ path: P + "_per_confirmar\\" + nom, nom_original: nom, cerca, khz, durada, semblanca, usuari: u, br: 320, mb: Math.round(durada * 0.4) / 10, format: "mp3" });
  const PERTRIAR = [
    { grup: "b:1", tipus: "baixar", objectiu: tr(["Kase.O", "SFDK"], "Ringui Dingui - con SFDK", "2021", 205, 2), opcions: [
      Object.assign(op("01 Ringui Dingui (Con SFDK).mp3", "Kase.O Ringui Dingui", 19.9, 205, "alta", "aajzugi"), { tag_titol: "Ringui Dingui", tag_artista: "Kase.O, SFDK", tag_caratula: C(2) }), Object.assign(op("Kase-O - Ringui Dingui (directe).mp3", "Kase.O Ringui Dingui", 19.6, 248, "mitjana", "morfeo"), { tag_titol: "Ringui Dingui (En directe)", tag_artista: "Kase.O" }), op("Ringui Dingui (Instrumental).mp3", "Ringui Dingui", 20.1, 203, "baixa", "beats")] },
    { grup: "r:2", tipus: "remix", objectiu: { de: "Dua Lipa - Levitating", artista: "Dua Lipa", titol: "Levitating", path: P + "2 Música\\Dua Lipa - Levitating.mp3" }, opcions: [
      op("Dua Lipa - Levitating (Purple Disco Machine Remix).mp3", "Dua Lipa Levitating remix", 20.2, 312, null, "housefan"), op("Levitating (Blessed Madonna Remix).mp3", "Dua Lipa Levitating remix", 19.8, 355, null, "djmaster"), op("Levitating (Kungs Remix).mp3", "Levitating remix", 19.6, 190, null, "anna")] },
    { grup: "m:3", tipus: "millor", objectiu: { path: P + "2 Música\\Nada - Amore Disperato.mp3", nom: "Nada - Amore Disperato", artista: "Nada", titol: "Amore Disperato", khz: 15.9, dur: 236, br: 320, mb: 9.4, format: "mp3" }, opcions: [
      Object.assign(op("Nada - Amore Disperato.mp3", "Nada Amore Disperato", 20.1, 236, "alta", "djmaster"), { millor: true, br: 320 }), Object.assign(op("02 Amore disperato.mp3", "Nada Amore Disperato", 19.4, 238, "mitjana", "anna"), { millor: true, br: 320 }), Object.assign(op("Nada - Amore Disperato (DJ Prova Redrum).mp3", "Nada Amore Disperato", 20.3, 207, "baixa", "beats"), { millor: false, altra: "és un remix" })] },
    { grup: "b:4", tipus: "baixar", objectiu: tr(["Klangphonics"], "Find It", "2020", 214, 1), opcions: [
      Object.assign(op("Klangphonics - Find It.mp3", "Klangphonics Find It", 16.1, 214, "alta", "anna"), { fluixa: true, br: 320 })] },
    { grup: "r:5", tipus: "remix", objectiu: { de: "Fisher - Losing It", artista: "Fisher", titol: "Losing It", path: P + "1 Noves\\Remixos\\Fisher - Losing It (REMIX Chris Lake).mp3", canvia: P + "1 Noves\\Remixos\\Fisher - Losing It (REMIX Chris Lake).mp3", nom: "Fisher - Losing It (REMIX Chris Lake)", khz: 19.8, dur: 248, br: 320, mb: 9.9, format: "mp3" }, opcions: [
      op("Fisher - Losing It (Pep Remix).mp3", "Fisher Losing It remix", 20.1, 301, null, "housefan"), op("Fisher - Losing It (Anna Remix).mp3", "Fisher Losing It remix", 19.7, 288, null, "djmaster")] }];
  const tauler = {
    col: { total: 3184, generes: [["Tech House", 612], ["Reggaeton", 488], ["Pop", 402], ["House", 351], ["Català", 214], ["Garage", 160], ["80s", 155], ["Techno", 121], ["Chill", 97]], energies: [["+1", 210], ["+2", 644], ["+3", 1022], ["+4", 803], ["+5", 391], ["(sense energia)", 114]], decades: [["1970s", 81], ["1980s", 340], ["1990s", 288], ["2000s", 412], ["2010s", 1203], ["2020s", 812], ["(sense any)", 48]], dubtoses: 23, sense_khz: 410, baix_bitrate: 5,
      khz: [["< 16 kHz", 4], ["16-17 kHz", 6], ["17-18 kHz", 5], ["18-19 kHz", 8], ["19-20 kHz", 1320], ["(sense mirar)", 410], [">= 20 kHz", 1431]].sort((a, b) => ["< 16 kHz", "16-17 kHz", "17-18 kHz", "18-19 kHz", "19-20 kHz", ">= 20 kHz", "(sense mirar)"].indexOf(a[0]) - ["< 16 kHz", "16-17 kHz", "17-18 kHz", "18-19 kHz", "19-20 kHz", ">= 20 kHz", "(sense mirar)"].indexOf(b[0])),
      bitrates: [["192", 3], ["256", 2], ["320", 3179]], sense_energia: 114, sense_genere: 37, sense_caratula: 60 },
    nou: { total: 46, generes: [["(sense genere)", 40], ["House", 6]], energies: [["(sense energia)", 46]], decades: [["2010s", 20], ["2020s", 26]], khz: [["19-20 kHz", 20], [">= 20 kHz", 24], ["(sense mirar)", 2]], bitrates: [["320", 46]], dubtoses: 2, sense_khz: 0, baix_bitrate: 0, sense_energia: 46, sense_genere: 40 },
    falten: [["energia", 31], ["genere", 28], ["any", 3]], ultima_baixada: Date.now() / 1000 - 5400,
    pendents: [["Fisher", "Losing It"], ["Mau P", "Drugs From Amsterdam"], ["Rosalía", "Despechá"], ["Bad Bunny", "Tití Me Preguntó"], ["Alok, Ella Eyre", "Deep Down"]].map(([a, t], i) => ({ path: P + "_NOU\\" + a + " - " + t + ".mp3", nom: a + " - " + t + ".mp3", artista: a, titol: t, falta: i % 2 ? ["energia", "genere"] : ["genere"] })),
    n_pendents: 31,
    llestes: [["Dom Dolla", "Saving Up", "+3", "Tech House"], ["Chris Lake", "Turn Off The Lights", "+4", "Tech House"], ["Morat", "Besos en Guerra", "+1", "Pop"]].map(([a, t, e, g]) => ({ path: P + "_NOU\\" + a + " - " + t + ".mp3", nom: "", artista: a, titol: t, energia: e, genere: g })),
    n_llestes: 15, n_gen_en: 38,
    ultimes: [["Fisher", "Losing It", 320, 20.1], ["Mau P", "Drugs From Amsterdam", 320, 19.8], ["Rosalía", "Despechá", 320, 16.2], ["Bad Bunny", "Tití Me Preguntó", 320, 20.0]].map(([a, t, br, k], i) => ({ path: P + "_NOU\\x.mp3", artista: a, titol: t, br, khz: k, quan: Date.now() / 1000 - i * 3600 })),
    khz_minim: 19,
    flux: [{ clau: "noves", nom: "1 Noves", n: 31 }, { clau: "remixos", nom: "Remixos", n: 15 }, { clau: "coleccio", nom: "2 Música", n: 3184 }],
  };
  const fila = (a, t, al, g, y, k, falta, rmx, col) => ({ path: P + (col ? "2 Música\\" : "1 Noves\\") + a + " - " + t + ".mp3", nom: a + " - " + t + ".mp3", lloc: col ? "coleccio" : rmx ? "remixos" : "noves", carpeta: rmx ? "Remixos" : col === "festa" ? "Festa\\2026-11-28" : ".", titol: t, artista: a, album: al, energia: al, genere: g, any: y, khz: k, br: 320, caratula: true, falta });
  const moure = { files: [fila("Fisher", "Losing It", "+4", "Tech House", "2018", 20.1, []), fila("Mau P", "Drugs From Amsterdam", "", "Tech House", "2022", 19.8, ["energia"]),
    fila("Rosalía", "Despechá", "", "", "2022", 20.0, ["energia", "genere"]), fila("Bad Bunny", "Tití Me Preguntó", "+3", "Reggaeton", "2022", 16.2, ["qualitat"]),
    fila("Dua Lipa", "Levitating (REMIX Purple Disco Machine)", "+3", "House", "2020", 19.9, [], true),
    fila("Dom Dolla", "Saving Up", "+3", "Tech House", "2023", 20.2, [], false, true), fila("Chris Lake", "Turn Off The Lights", "+4", "Tech House", "2019", 19.9, [], false, true),
    fila("Morat", "Besos en Guerra", "+1", "Pop", "2018", 20.0, [], false, true), fila("Dua Lipa", "Houdini", "", "Automatic", "2023", 19.6, ["energia"], false, "festa")],
    repetits: [{ path: P + "2 Música\\ABBA - Mamma Mia (2) (2).mp3", net: P + "2 Música\\ABBA - Mamma Mia.mp3", existeix: false }],
    noms: [
      { path: P + "1 Noves\\Van Morrison - Moondance - 2013 Remaster.mp3", nom: "Van Morrison - Moondance - 2013 Remaster.mp3", nou: "Van Morrison - Moondance.mp3", nom_igual: false, titol: "Moondance", artista: null, abans_titol: "Moondance - 2013 Remaster", abans_artista: "Van Morrison" },
      { path: P + "1 Noves\\REMIX Dua Lipa - Levitating (Purple Disco Machine Remix).mp3", nom: "REMIX Dua Lipa - Levitating (Purple Disco Machine Remix).mp3", nou: "Dua Lipa - Levitating (REMIX Purple Disco Machine).mp3", nom_igual: false, titol: "Levitating (REMIX Purple Disco Machine)", artista: "Dua Lipa", abans_titol: "Levitating (Purple Disco Machine Remix)", abans_artista: "REMIX Dua Lipa" },
      { path: P + "2 Música\\Dom Dolla - Saving Up.mp3", nom: "Dom Dolla - Saving Up (Extended Mix) 126.mp3", nou: "Dom Dolla - Saving Up.mp3", nom_igual: false, titol: "Saving Up", artista: null, abans_titol: "Saving Up (Extended Mix)", abans_artista: "Dom Dolla" },
      { path: P + "2 Música\\Morat - Besos en Guerra.mp3", nom: "Morat - Besos en Guerra (Radio Edit).mp3", nou: "Morat - Besos en Guerra.mp3", nom_igual: false, titol: null, artista: null, abans_titol: "Besos en Guerra", abans_artista: "Morat" }],
    generes: ["Tech House", "House", "Reggaeton", "Pop", "Català"], obligatoris: ["titol", "artista", "energia", "genere", "any"], qualitat_ok: true, khz_minim: 19 };
  const log = ["== Baixant 7 cançons de Soulseek (nomes mp3 320 kbps) ==", "   Cada canco s'etiqueta i va a _NOU tan bon punt acaba de baixar-se.", "", "   | Searching: Fisher - Losing It", "   | Downloading: Fisher - Losing It.mp3 from 'djmaster'", "   OK  Fisher - Losing It.mp3", "   | Searching: Mau P - Drugs From Amsterdam", "   OK  Mau P - Drugs From Amsterdam.mp3", "   xx  Rosalia - Despecha.mp3  (tallada a 16.2 kHz (per sota de 19): possible fake)", "== Reintentant 1 cancons tallades amb altres fonts ==", "   [1/1] Rosalía - Despechá", "   OK  Rosalía - Despechá.mp3"];
  const resultats = {
    tauler: tauler, llistes: { llistes, seleccionades: ["a", "b", "__liked__"] }, compara: comp,
    baixar: { per_triar: PERTRIAR.slice(0, 1), fets: comp.llistes[0].falten.slice(0, 3).map((t) => ({ ...t, path: P + "_NOU\\a.mp3" })), fallats: [comp.llistes[2].falten[1]], rebutjats: [{ nom: "Rosalia - Despecha.mp3", motiu: "tallada a 16.2 kHz (per sota de 19): possible fake", path: "x" }], gates: [{ artists: ["Mau P"], title: "Drugs From Amsterdam (VIP Edit)", gate: "https://hypeddit.com/x", per: "Mau P - Drugs From Amsterdam" }] },
    qualitat: { arrel: P + "MUSICA", minim: 19, mirades: 3184, cancons: [["Nada", "Amore Disperato", 15.9], ["La Frontera", "El Límite", 16.4], ["Van Morrison", "Moondance", 17.1], ["Mozart La Para", "Mujeres", 18.6], ["Matthias Meyer", "Tout Va Bien", 19.6]].map(([a, t, k], i) => ({ path: P + "MUSICA\\" + a + ".mp3", nom: a + " - " + t + ".mp3", khz: k, artista: a, titol: t, br: 320, dubtosa: k < 19 })) },
    etiquetar: { feina_id: "x", arrel: P + "_NOU", minim: 7.5, avisos: ["iTunes no ha contestat per a 3 cançons. Torna a clicar «Proposar canvis» d'aquí a una estona: només preguntarà per aquestes."], propostes: [
      { path: "p1", nom: "Fisher - Losing It.mp3", artista: "Fisher", titol: "Losing It", canvis: { any: { actual: "2019", proposat: "2018", font: "Spotify", punts: 8.0, descart: "d1" }, caratula: { actual: null, proposat: { src: C(1), w: 640, h: 640, kb: 88 }, font: "Cover Art Archive", punts: null, descart: "d2" }, brossa: { camps: ["COMM", "TRCK", "TPUB", "TXXX"], descart: "d3" } } },
      { path: "p2", nom: "Alok - Deep Down.mp3", artista: "Alok", titol: "Deep Down", canvis: { titol: { actual: "Alok - Deep Down", proposat: "Alok, Ella Eyre, Kenny Dope - Deep Down (feat. Never Dull)", font: "Spotify", punts: 6.4 }, caratula: { actual: { src: C(4), w: 300, h: 300, kb: 31 }, proposat: { src: C(0), w: 640, h: 640, kb: 102 }, font: "Spotify", punts: 6.4 } } }] },
    duplicats: { arrel: P + "MUSICA", grups: [{ segur: true, motiu: "Les he escoltat i són la mateixa gravació.", fitxers: [{ path: "d1", nom: "Fisher - Losing It.mp3", carpeta: "Tech House", khz: 20.1, br: 320, mb: 9.6 }, { path: "d2", nom: "Fisher - Losing It (Original Mix).mp3", carpeta: "Tech House", khz: 16.0, br: 320, mb: 14.2 }] }, { segur: false, motiu: "És la mateixa gravació, però una dura 5:24 i l'altra 3:28: potser una és la versió llarga, o està retallada.", fitxers: [{ path: "d3", nom: "Chimo Bayo - Así Me Gusta A Mí.mp3", carpeta: "2 Música", khz: 20.0, br: 320, mb: 12.4, dur: 324 }, { path: "d4", nom: "Chimo Bayo - Asi Me Gusta.mp3", carpeta: "1 Noves", khz: 19.6, br: 320, mb: 8.0, dur: 208 }] }] },
    per_moure: moure, moure: { moguts: 2, rekordbox: P + "rekordbox.xml" },
    noves: { ...moure, te_llista: true, minim: 7.5, files: moure.files.filter((f) => f.lloc !== "coleccio").map((f) => ({ ...f,
      ...(f.falta.includes("genere") ? { p_genere: { proposat: "Reggaeton Llatí", genere: "Llatí", punts: 6.4, descart: "g", de_internet: 7.0, de_so: 5.1 } } : {}),
      ...(f.falta.includes("energia") ? { p_energia: { proposat: f.titol.startsWith("Drugs") ? "+5" : "+3", punts: f.titol.startsWith("Drugs") ? 8.6 : 7.8, descart: "e", mitjana: 3.9 } } : {}),
      ...(f.titol === "Losing It" ? { dup: [{ path: P + "2 Música\\Fisher - Loosing It.mp3", nom: "Fisher - Loosing It.mp3", carpeta: "2 Música", a_coleccio: true, khz: 16.4, br: 320, dur: 248, segur: true, motiu: "Les he escoltat i són la mateixa gravació.", nova_millor: true }] } : {}),
      ...(f.artista === "Bad Bunny" ? { dup: [{ path: P + "2 Música\\Bad Bunny - Titi.mp3", nom: "Bad Bunny - Titi.mp3", carpeta: "2 Música", a_coleccio: true, khz: 20.1, br: 320, dur: 243, segur: false, motiu: "És la mateixa gravació, però una dura 4:03 i l'altra 3:28.", nova_millor: false }] } : {}),
      ...(f.titol.startsWith("Drugs") ? { any: "", caratula: false, falta: ["energia", "any"], p_dades: { any: { proposat: "2022", font: "iTunes", punts: 9.1 }, caratula: { id: "c0", proposat: { src: C(2), w: 640, h: 640, kb: 88 }, font: "Spotify", punts: 9.1 } } } : {}),
      ...(f.artista === "Rosalía" ? { any: "", falta: ["energia", "genere", "any"] } : {}) })) },
    noves_dup: { path: P + "2 Música\\Fisher - Loosing It.mp3", a_coleccio: true },
    noves_aplica: { escrites: 2, moguts: 3, no_moguts: [], errors: [], rekordbox: P + "rekordbox.xml", llistes_dj: 4 },
    festa_fitxers: { minim: 19, kbps: 320, cancons: [["Dua Lipa", "Houdini", 320, 20.1], ["Bad Bunny", "Tití Me Preguntó", 192, 16.1], ["Rosalía", "Bizcochito", 320, 15.8], ["Oques Grasses", "Sta guai", 320, 20.3, true]].map(([a, t, br, khz, te]) => ({ path: P + a + ".mp3", artista: a, titol: t, br, khz, festa: "2026-11-28", tens: te ? P + "2 Música\\x.mp3" : "" })) },
    festa_passa: { passades: [{ path: P + "1 Noves\\Dua Lipa - Houdini.mp3", nom: "Dua Lipa - Houdini.mp3", artista: "Dua Lipa", titol: "Houdini", khz: 20.1 }], ja_hi_son: [], per_triar: [], fets: [{ title: "Tití Me Preguntó", artists: ["Bad Bunny"], clau: "bb", path: P + "1 Noves\\b.mp3", khz: 20.2 }], fallats: [{ title: "Bizcochito", artists: ["Rosalía"], clau: "rb" }], rebutjats: [], gates: [], demanades: [{ title: "Tití Me Preguntó", artists: ["Bad Bunny"], clau: "bb" }, { title: "Bizcochito", artists: ["Rosalía"], clau: "rb" }] },
    candidates_remix: { cancons: [["Dua Lipa", "Levitating", "Pop", "+3", "2020"], ["The Weeknd", "Blinding Lights", "Pop", "+3", "2019"], ["Rosalía", "Malamente", "Pop", "+2", "2018"], ["Fisher", "Losing It", "Tech House", "+4", "2018", true], ["Txarango", "Tanca els ulls", "Català", "+2", "2015", false, true]].map(([a, t, g, e, y, te, pt]) => ({ path: P + a + t, artista: a, titol: t, genere: g, energia: e, any: y, te_remix: !!te, per_triar: !!pt })) },
    diagnostic: { proves: [{ nom: "Carpeta MUSICA", ok: true, detall: P + "MUSICA" }, { nom: "sockseek", ok: true, detall: "3.1.0" }, { nom: "Spotify: connexio", ok: true, detall: "usuari_spotify (premium)" }, { nom: "Mp3tag (opcional)", ok: true, detall: "no instal.lat (no cal)" }] },
    cerca_spotify: { linies: [{ linia: "Fisher - Losing It", candidats: [Object.assign(tr(["Fisher"], "Losing It", "2018", 247, 1), { tens: true, path: P + "2 Música\\Fisher - Losing It.mp3" }), tr(["Fisher"], "Losing It - Radio Edit", "2018", 180, 2)] }] },
    millors: { mirades: [P + "MUSICA\\Nada.mp3", P + "MUSICA\\Van Morrison.mp3"], per_triar: PERTRIAR.slice(2), sense: [{ path: P + "MUSICA\\Van Morrison.mp3", nom: "Van Morrison - Moondance.mp3", motiu: "no surt a Soulseek ara mateix" }] },
    generes_proposa: { artistes: 812, cancons: 3215, sense: 140, grups: [["House", [["Tech House", ["tech_house"], 640], ["Deep House", ["deep_house"], 210], ["House", ["house", "afro_house"], 200]], ["Fisher", "Chris Lake", "Purple Disco Machine"]], ["Llatí", [["Reggaeton Llatí", ["reggaeton"], 470], ["Llatí", ["latin"], 190]], ["Bad Bunny", "Karol G", "Marc Anthony"]], ["Pop", [["Pop", ["pop", "other"], 430]], ["Dua Lipa", "The Weeknd"]], ["Català", [["Català", ["catala"], 260]], ["Txarango", "Oques Grasses", "Manel"]], ["Disco", [["Disco", ["disco"], 210]], ["Daft Punk", "Chic"]], ["Urbà", [["Hip Hop Urbà", ["hiphop"], 110], ["R&B Urbà", ["rnb", "afro"], 70]], ["Drake", "Burna Boy"]], ["Techno", [["Techno", ["techno", "trance"], 95], ["Melodic Techno", ["melodic"], 55]], ["Anyma", "Tale Of Us"]], ["Rock", [["Rock", ["rock", "chill"], 140]], ["Arctic Monkeys", "Bombay Bicycle Club"]]].map(([nom, subs, exemples]) => { const subgeneres = subs.map(([n, f, c]) => ({ nom: n, families: f, n: c })); const n = subgeneres.reduce((a, x) => a + x.n, 0); return { nom, subgeneres, families: subgeneres.flatMap((x) => x.families), n, pct: Math.round(1000 * n / 3080) / 10, exemples }; }) },
    classifica: { minim: 7.5, generes: [], arbre: [{ nom: "House", subs: ["Tech House", "Deep House", "House"] }, { nom: "Llatí", subs: ["Reggaeton Llatí", "Llatí"] }, { nom: "Pop", subs: ["Pop"] }, { nom: "Català", subs: ["Català"] }], apresos: { energia: 2970, genere: 1830 }, propostes: [["Fisher", "Losing It", "Tech House", "", "Tech House", "House", 9.1, 8.2, "+4", 8.3], ["Mau P", "Drugs From Amsterdam", "", "", "Tech House", "House", 8.4, 6.1, "+5", 6.9], ["Rosalía", "Despechá", "Pop", "", "Reggaeton Llatí", "Llatí", 6.2, 7.4, "+3", 7.8], ["Txarango", "Tanca els ulls", "", "", "Català", "Català", 9.8, null, "+2", 8.8], ["Bad Bunny", "Tití Me Preguntó", "Reggaeton", "", null, null, 0, null, "+4", 9.2]].map(([a, t, ga, ea, g, gg, gp, sp, e, ep], i) => ({ path: P + "1 Noves\\" + a + " - " + t + ".mp3", nom: a + " - " + t + ".mp3", artista: a, titol: t, genere_actual: ga, energia_actual: ea, ...(g ? { genere: { proposat: g, genere: gg, punts: gp, punts_sub: sp, descart: "g" + i, de_internet: gp, de_so: null } } : {}), energia: { proposat: e, punts: ep, descart: "e" + i, mitjana: parseInt(e) - 0.2 } })) },
    classifica_aplica: { fetes: ["x"], errors: [], llistes_dj: 4 },
    generes_reanomena: { fetes: ["x"], errors: [], llistes_dj: 1 }, generes_al_dia: 4,
    llistes_dj: { generes: [], prefix: "DJ ", fetes: {}, cancons: [
      ["Fisher", "Losing It", "2 Música\\Fisher - Losing It.mp3", "sp1", ["House"], "etiqueta", 10, ["Barreja"]],
      ["Mau P", "Drugs From Amsterdam", "1 Noves\\Mau P - Drugs From Amsterdam.mp3", "sp2", ["House"], "proposta", 9.2, ["Barreja", "Estiu"]],
      ["Txarango", "Músic de carrer", "", "sp3", ["Català"], "proposta", 9.6, ["Cançons que m'agraden"]],
      ["Bad Bunny", "Tití Me Preguntó", "", "sp4", ["Llatí"], "proposta", 8.8, ["Festa"], ["House"]],
      ["Rosalía", "Despechá", "2 Música\\Rosalía - Despechá.mp3", "sp5", ["Llatí", "Pop"], "proposta", 5.4, ["Festa"]],
      ["Purple Disco Machine", "Hypnotized", "2 Música\\Purple Disco Machine - Hypnotized.mp3", "sp6", ["House"], "etiqueta", 10, []],
      ["Anyma", "Eternity", "2 Música\\Anyma - Eternity.mp3", "", ["Techno"], "proposta", 7.9, ["Barreja"]],
      ["Qui Sap", "Una de la festa", "", "sp8", ["Pop"], "llista", 0, []],
      ["DJ Local", "Edit privat", "1 Noves\\DJ Local - Edit privat.mp3", "", ["House"], "proposta", 6.1, []],
      ["Desconegut", "Bootleg 2019", "1 Noves\\Desconegut - Bootleg 2019.mp3", "", [], "", 0, []],
    ].map(([artista, titol, p, id, generes, de, punts, llistes, mou_de]) => ({ artista, titol, path: p ? P + p : "", nom: p ? p.split("\\").pop() : "", id, generes, de, punts, llistes, mou_de: mou_de || [], alternatives: [], clau: artista + titol, sp: id ? "" : artista === "DJ Local" ? "dubte" : artista === "Anyma" ? "pendent" : "no",
      dubte: artista === "DJ Local" ? { id: "spd", title: "Edit privat - Live", artists: ["DJ Local"], dur: 245, motiu: "un és en directe, acústic o instrumental i l'altre no" } : null })) },
    llistes_dj_crea: { llistes: [["Tech House", 640], ["Reggaeton", 470], ["Català", 260], ["House", 410]].map(([g, n], i) => ({ genere: g, nom: "DJ " + g, id: "pl" + i, n, nova: true, url: "https://open.spotify.com/playlist/pl" + i })), etiquetes: null, xml: P + "rekordbox.xml" },
    remixos: { fets: [], per_triar: PERTRIAR.slice(1), sense: [], esperant: [], gates: [], rebutjats: [] },
    tria_opcio: { fets: [{ path: P + "1 Noves\\x.mp3", nom: "x.mp3" }], descartades: 2 },
    substitueix: { substituides: 1, fetes: [{ path: P + "MUSICA\\Nada.mp3", nou: P + "MUSICA\\Nada.mp3", khz: 20.1 }] },
    cerca_soulseek: { query: "fisher losing it", resultats: [{ usuari: "djmaster", fitxer: "Music\\Fisher\\Fisher - Losing It.mp3", nom: "Fisher - Losing It.mp3", mida: 9.8e6, bitrate: 320, durada: 247, velocitat: 2.4, lliure: true, link: "slsk://x" }, { usuari: "housefan", fitxer: "a\\Losing It (Original Mix).mp3", nom: "Losing It (Original Mix).mp3", mida: 14e6, bitrate: 320, durada: 370, velocitat: 0.6, lliure: false, link: "slsk://y" }] },
  };
  // «Posa'm al dia»: el mateix que una baixada + el que s'ha demanat i les llistes que no s'han pogut llegir
  // --- Punxar: una col·leccio de 400 cancons (mig amb BPM) i dos sets desats, un amb un tema que ja no hi es
  const PX_G = [["House", "Tech House", "quatre"], ["House", "Deep House", "quatre"], ["Llatí", "Reggaeton Llatí", "llati"], ["Pop", "Pop", "pop"], ["Disco", "Disco", "quatre"], ["Català", "Català", ""]];
  const PX_T = ["Losing It", "Gasolina", "Bon Dia", "Finally", "Levitating", "Coti x Coti", "Freed from Desire", "Titi Me Preguntó", "One More Time", "Un títol llarguíssim per veure què fa la taula amb els noms que no hi caben", "Rock & <b>Roll</b>"], PX_A = ["Fisher", "Daddy Yankee", "Els Pets", "CeCe Peniston", "Dua Lipa", "The Tyets", "Gala", "Bad Bunny", "Daft Punk", "Txarango, Oques Grasses"];
  const pxPistes = Array.from({ length: 400 }, (_, i) => { const [g, s, f] = PX_G[i % 6]; return { p: P + "2 Música\\" + i + ".mp3", t: PX_T[i % 11] + (i > 10 ? " " + i : ""), a: PX_A[(i * 7) % 10], g, s, f, e: i % 9 === 0 ? 1 : 2 + (i * 3) % 4, y: 1978 + i % 46, d: 190 + i % 90, x: i % 4 === 0 ? 1 : 0,
    b: window.__SENSEBPM || i % 5 === 0 ? 0 : [124, 121.5, 95, 118, 116, 104][i % 6] + i % 7, k: window.__SENSEBPM || i % 5 === 0 ? "" : ["Am", "8B", "F#m", "9A", "Db"][i % 5], r: i % 6 === 0 ? 5 : 0, c: "c" + i }; });
  const pxTema = (i, mes) => { const { p, t, a, g, d, e, b, k } = pxPistes[i]; return { p, t, a, g, d, e, b, k, ...mes }; };
  let pxSets = [{ id: "s1", nom: "Sopar de dissabte", forma: "arc", dur: 60, min: 4, gens: [], tanca: true, fixes: [], quan: Date.now() / 1000 - 9e4, llista: [3, 14, 25, 31, 47, 9].map((i) => pxTema(i)) },
    { id: "s2", nom: "Boda", forma: "tornada", dur: 90, min: 3, gens: ["Llatí/Reggaeton Llatí"], tanca: false, fixes: [], quan: Date.now() / 1000 - 9e5, llista: [2, 8, 20].map((i, j) => pxTema(i, j === 1 ? { p: "C:\\no\\hi es.mp3", falta: true } : {})) }], pxEsb = null;
  const pxFa = (n) => { const d = new Date(Date.now() - n * 864e5); return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-"); };
  let pxPrac = { tec: { fosa: 3, greus: 2, filtre: 1, tall: 2 }, pla: { "c0-0": true, "c0-1": true, "c0-3": true, "c1-0": true },
    diari: [{ id: "d1", dia: pxFa(0), min: 25, tec: "filtre", nota: "El CFX al centre just a l'1 encara costa. <i>Repetir-ho</i> amb dos temes de disco." }, { id: "d2", dia: pxFa(2), min: 40, tec: "set", nota: "" }, { id: "d3", dia: pxFa(12), min: 20, tec: "", nota: "Comptar frases." }] };
  resultats.sets_pistes = { pistes: pxPistes, tinc: "1", bpm: { quan: Date.now() / 1000 - 3e5, fitxer: "C:\\bpm.xml", n: window.__SENSEBPM ? 0 : 320 },
    generes: ["House", "Llatí", "Pop", "Disco", "Català"].map((nom, i, l) => ({ nom, propi: true, n: pxPistes.filter((p) => p.g === nom).length, veins: l.filter((x) => x !== nom), subs: [...new Set(pxPistes.filter((p) => p.g === nom).map((p) => p.s))].map((s) => ({ nom: s, n: pxPistes.filter((p) => p.s === s).length })) })) };
  resultats.bpm_rekordbox = { al_fitxer: 412, total: 400, trobades: 392, pel_nom: 3, sense: 8, sense_bpm: 1, exemples: ["Fisher - Losing It.mp3", "Els Pets - Bon Dia.mp3"] };
  resultats.al_dia = { ...resultats.baixar, demanades: [...comp.llistes[0].falten.slice(0, 4), ...comp.llistes[2].falten], no_llegides: [{ nom: "DJ Chill", error: "Spotify no respon (502)" }],
    fets: resultats.baixar.fets.map((t, i) => (i === 1 ? { ...t, avis: "dura 5:30 i la d'Spotify 4:07" } : t)) };
  let tretes = [["x1", "Mambo Nou", "Fisher", ["Estiu"], "Tech House", "+4", 214], ["x2", "Tornarem", "Els Exemples", ["DJ Català"], "Català", "+3", 188]].map(([clau, title, a, llistes, genere, energia, dur]) =>
    ({ clau, title, artists: [a], llistes, genere, energia, dur, id: "", dj: llistes[0].startsWith("DJ"), nom: a + " - " + title + ".mp3", path: P + "2 Música\\" + a + " - " + title + ".mp3", lloc: "2 Música", quan: 1 }));
  let n = 0; const feines = {};
  const impl = {
    estat_inicial: () => ini, novetats: () => ({ missatges: [] }),
    ultima_comparacio: () => ({ quan: Date.now() / 1000 - 86400, n_falten: 9, llistes: comp.llistes.map((l) => ({ ...l, falten: l.falten.length })).concat([{ falten: 0 }, { falten: 0 }]) }),
    tretes: () => tretes, tretes_queda: (claus) => { tretes = tretes.filter((t) => !claus.includes(t.clau)); return tretes.length; },
    comenca: (tipus, params) => { const id = tipus + ++n; const cua = !!(window.__CUA && tipus === "remixos"); feines[id] = { tipus, params, t: 0, cua }; return { id, en_cua: cua, davant: "Baixant 7 cançons" }; },
    buida_cua: () => 1, pausa: () => true, reprendre: () => true, elimina: () => true,
    cua: () => [...Object.entries(feines).filter(([, f]) => f.cua).map(([id, f]) => ({ id, tipus: f.tipus, titol: f.params._titol, estat: "en_cua", params: {} })),
      ...(window.__PAUSADA ? [{ id: "baixar-p", tipus: "baixar", titol: "Baixant 81 cançons (continua)", estat: "pausada", params: { tracks: [] } }] : [])], novetats_versio: () => ["Moure: la finestra vella de la memoria cau movia la col.leccio", "Cua de feines i Activitat nova"],
    comprova_actualitzacio: () => (window.__ACTUALITZACIO ? { pendents: 2, versio: {} } : { pendents: 0 }),
    feina: (id) => { const f = feines[id] || (feines[id] = { tipus: "baixar", params: {}, t: 0 }); f.t++;
      if (f.tipus === "etiquetar" && (f.t === 1 || window.__LENT)) {   // les propostes arriben a trossos
        const r = resultats.etiquetar;
        return { id, tipus: f.tipus, titol: "Preparant canvis d'etiquetes", estat: "corrent", fet: 1, total: 5, text: "", log: [], log_n: 0, segons: 3, exclusiva: false,
          parcial: { propostes: f.t === 1 ? r.propostes.slice(0, 1) : [], feina_id: "x", arrel: r.arrel, minim: r.minim }, parcial_n: { propostes: 1 } };
      }
      if (id === "baixar-p") return { id, tipus: "baixar", titol: "Baixant 81 cançons (continua)", estat: "pausada", fet: 0, total: 0, text: "", log: [], log_n: 0, segons: 0, exclusiva: true };
      if (f.cua) return { id, tipus: f.tipus, titol: f.params._titol, estat: "en_cua", fet: 0, total: 0, text: "", log: f.t === 1 ? ["A la cua: començarà quan acabi Baixant 7 cançons."] : [], log_n: 1, segons: 0, exclusiva: true };
      const corrent = window.__CORRENT && f.tipus === "baixar";
      if (corrent && f.params.tracks && f.params.tracks.length) {
        const tr = f.params.tracks;
        return { id, tipus: f.tipus, titol: f.params._titol, estat: "corrent", fet: 2, total: tr.length, text: "", log: f.t === 1 ? log : [], log_n: log.length, segons: 242, exclusiva: true,
          parcial: f.t === 1 ? { fets: tr.slice(0, 2).map((t) => ({ ...t, path: P + "1 Noves\\" + t.title + ".mp3", khz: 20.1 })), pendents: tr.length - 2, rebutjats: [], gates: [] } : { pendents: tr.length - 2 }, parcial_n: { fets: 2 } };
      }
      return { id, tipus: f.tipus, titol: (f.params && f.params._titol) || f.tipus, estat: corrent ? "corrent" : "fet", fet: 3, total: 7, text: "Downloading: Mau P - Drugs From Amsterdam.mp3", log: f.t === 1 ? log : [], log_n: log.length, error: "", resultat: corrent ? null : resultats[f.tipus], segons: 154, report: "x", exclusiva: true }; },
    audio: (p) => ({ url: "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=", titol: "Losing It", artista: "Fisher", khz: 20.1, caratula: null }),
    espectre: () => ({ src: window.__ESPECTRE || C(5), khz: 17.1, minim: 19, durada: 360, nyquist: 22.05, br: 320, artista: "Rosalía", titol: "Despechá", nom: "x.mp3" }),
    festa_ordre: () => true,
    festa_estat: () => window.__FESTA === "cua" ? ({ data: "", peticions: [], cua: { id: "festa1", davant: "Posant-me al dia", davant_id: "f1" } }) : window.__FESTA ? ({ continuable: window.__FESTA !== "marxa", data: "2026-11-28", nom: "Festa d'aniversari", llista: "a", carpeta: P + "2 Música\\Festa\\2026-11-28", en_marxa: window.__FESTA === "marxa", feina_id: "festa1", propera: Date.now() / 1000 + 18,
      peticions: [["Mau P", "Drugs From Amsterdam", "baixant", 2], ["Rosalía", "Despechá", "pendent", 6], ["Dua Lipa", "Houdini", "llesta", 1], ["Fisher", "Losing It", "ja_la_tens", 5], ["Txarango", "Tanca els ulls", "no_trobada", 3], ["Bad Bunny", "Tití Me Preguntó", "llesta", 7]]
        .map(([a, t, e, i], k) => ({ clau: a + t, title: t, artists: [a], estat: e, intents: 2, cover_petita: C(i), path: e === "llesta" || e === "ja_la_tens" ? P + a + ".mp3" : "", quan: Date.now() / 1000 - 600 * k, llesta: e === "llesta" ? Date.now() / 1000 - 300 * k : 0 })) }) : null,
    feina_actual: () => null, obre_spotify: () => true,
    practica: () => pxPrac, practica_grau: (id, g) => (pxPrac = { ...pxPrac, tec: { ...pxPrac.tec, [id]: g } }), practica_tasca: (id, v) => (pxPrac = { ...pxPrac, pla: { ...pxPrac.pla, [id]: v } }),
    practica_apunta: (e) => (pxPrac = { ...pxPrac, diari: [{ id: "d" + Math.random(), ...e }, ...pxPrac.diari].sort((a, b) => b.dia.localeCompare(a.dia)) }), practica_treu: (id) => (pxPrac = { ...pxPrac, diari: pxPrac.diari.filter((x) => x.id !== id) }),
    sets: () => ({ sets: pxSets, esborrany: pxEsb }), set_desa: (s) => { s = { ...s, id: s.id || "s" + (pxSets.length + 1), quan: Date.now() / 1000 }; pxSets = [...pxSets.filter((x) => x.id !== s.id), s]; return s; },
    set_esborra: (id) => { pxSets = pxSets.filter((x) => x.id !== id); return true; }, set_esborrany: (s) => { pxEsb = JSON.parse(JSON.stringify(s)); return true; },
    set_m3u8: (nom, l) => ({ ruta: "C:\\" + nom + ".m3u8", n: l.length, falten: 0 }), tria_fitxer: () => "C:\\bpm.xml",
    dj_toca: () => false, dj_confirma: () => true, duplicats_descarta: () => true, spotify_id: () => ({ id: "4yQw9yZ7J8u8M1cWkTn6Bq" }), khz: () => 20.3,
    spotify_tros: () => ({ id: "4yQw9yZ7J8u8M1cWkTn6Bq", url: "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=", titol: "Losing It", artistes: ["Fisher"], caratula: "" }), spotify_sona: () => ({ ok: true, motiu: "" }),
    cerca_meva: (text, maxim = 60) => {
      const net = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(), w = net(text).split(/[^a-z0-9]+/).filter(Boolean);
      const r = w.length ? moure.files.filter((f) => w.every((x) => net(`${f.artista} ${f.titol}`).includes(x))) : [];
      return { total: r.length, cancons: r.slice(0, maxim) };
    },
    cancons_grup: (on, camp, valor) => ["Dom Dolla|Saving Up", "Chris Lake|Turn Off The Lights", "Fisher|Losing It", "John Summit|Where You Are", "Mau P|Drugs From Amsterdam"].map((x, i) => { const [a, t] = x.split("|"); return { path: P + "2 Música\\" + x + ".mp3", nom: x, artista: a, titol: t, energia: "+" + (i % 5), genere: camp === "genere" ? valor : "Tech House", any: String(2018 + i), khz: 19.6 + i * 0.2, br: 320 }; }),
    descarta_alternatives: () => 1, descarta_etiquetes: () => 1, festa_ordre: () => true,
    pla_carpetes: () => ({ base: P.slice(0, -1), programa_dins: false, programa: "", estructura: ["1 Noves", "1 Noves\\Remixos", "2 Música"], rekordbox: true,
      moviments: [{ id: "rebutjats", que: "Les rebutjades (ja no cal guardar-les)", de: P + "2 Per revisar\\Rebutjades", a: "(paperera de Windows)", n: 12 },
        { id: "millors", que: "Les millors versions (es revisen amb les noves)", de: P + "2 Per revisar\\Millors versions", a: P + "1 Noves", n: 4, fusio: true },
        { id: "coleccio", que: "La col·lecció", de: P + "3 Col·lecció", a: P + "2 Música", n: 3184 }] }),
    reports: () => [{ nom: "2026-12-01 195203 - Baixar", path: "r1" }, { nom: "2026-11-30 181500 - Mirar que falta", path: "r2" }, { nom: "2026-11-29 120000 - Qualitat real (aturat)", path: "r3" }, { nom: "2026-11-28 100000 - Baixar (error)", path: "r4" }],
    reports_zip: (ps) => ({ path: "C:\\Users\\jo\\Downloads\\Reports Musica 2026-12-12 1030.zip", n: ps.length }),
    cerca_reports: (t) => (t.toLowerCase().includes("tyets") ? ["r1"] : []),
    report_ara: (id) => ({ path: "C:\\Musica\\reports\\2026-12-26 190000 - Proposant (en marxa).txt" }),
    families_generes: () => [["catala", "Català"], ["tech_house", "Tech House"], ["deep_house", "Deep House"], ["afro_house", "Afro House"], ["melodic", "Melodic / Progressive"], ["bass", "Bass / Garage / DnB"], ["trance", "Trance / Hard"], ["techno", "Techno"], ["edm", "EDM / Dance"], ["house", "House"], ["disco", "Disco / Funk / Soul"], ["reggaeton", "Reggaeton"], ["latin", "Llatí"], ["hiphop", "Hip hop / Rap"], ["rnb", "R&B"], ["afro", "Afrobeats / Dancehall"], ["chill", "Chill / Downtempo"], ["rock", "Rock / Indie"], ["pop", "Pop"], ["other", "Altres"]].map(([clau, nom]) => ({ clau, nom })),
    desa_generes: (g) => g, descarta_classifica: () => 1,
    estat_generes: () => ({ total: 3215, genere: 2674, teus: 2674, energia: 3010 }), quantes_amb_genere: () => 143,
    per_triar: () => PERTRIAR, n_per_triar: () => PERTRIAR.length, descarta_opcions: () => 1,
    llegeix_report: () => "==========\nREPORT  -  Baixar  -  28/11/2026 18:30\n==========\n\nRESUM\n   Es buscaven ........... 7\n   Baixades i OK ......... 6",
    ignorades: () => [{ clau: "k", titol: "Kerala", artistes: ["Bonobo"], quan: "20/11/2026" }],
    estat_programada: () => ({ estat: "Ready", propera: "29/11/2026 3:30:00" }), busca_antic: () => P,
  };
  window.pywebview = { api: new Proxy({}, { get: (_, k) => (...a) => Promise.resolve(impl[k] ? impl[k](...a) : null) }) };
})();
