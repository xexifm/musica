// Captures de la finestra amb una API simulada (sense Python ni Windows).
//     node proves/ui/captures.js [carpeta_sortida]
// PART=vistes o PART=passos en fa nomes la meitat: es poden fer totes dues alhora.
// Serveix app/web, hi injecta mock_api.js i fa una captura de cada pantalla.
// Si hi ha errors de JavaScript, els escriu i acaba amb codi 1.
const { chromium } = require("playwright");
const http = require("http");
const fs = require("fs");
const path = require("path");

const WEB = path.join(__dirname, "..", "..", "app", "web");
const SORTIDA = process.argv[2] || path.join(__dirname, "captures");
const VISTES = ["inici", "llistes", "llistes-dj", "cerca", "activitat", "remixos", "festa", "sets", "triar", "mescles", "controls", "practicar", "qualitat", "etiquetes", "generes", "noves", "moure", "duplicats", "noms", "config"];
const TIPUS = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml" };

(async () => {
  fs.mkdirSync(SORTIDA, { recursive: true });
  const srv = http.createServer((req, res) => {
    const f = path.join(WEB, decodeURIComponent(req.url.split("?")[0]));
    if (!f.startsWith(WEB) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { "Content-Type": TIPUS[path.extname(f)] || "application/octet-stream" });
    res.end(fs.readFileSync(f));
  }).listen(0);
  const url = `http://127.0.0.1:${srv.address().port}/index.html`;
  const mock = fs.readFileSync(path.join(__dirname, "mock_api.js"), "utf8");
  const errors = [];
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, deviceScaleFactor: 1 });
  pg.on("pageerror", (e) => errors.push(String(e)));
  // els recursos de fora (Spotify) aqui no carreguen: no compten com a error
  pg.on("console", (m) => { if (m.type() === "error" && !/net::ERR_/.test(m.text())) errors.push(m.text()); });
  // ESPECTRE_JPG=fitxer.jpg: un espectrograma de debo per veure la finestra de l'espectre
  if (process.env.ESPECTRE_JPG) await pg.addInitScript(`window.__ESPECTRE = "data:image/jpeg;base64,${fs.readFileSync(process.env.ESPECTRE_JPG).toString("base64")}";`);
  await pg.addInitScript(mock);
  await pg.goto(url);
  await pg.waitForTimeout(1200);
  const espera = (ms) => pg.waitForTimeout(ms);
  const PART = process.env.PART || "", acaba = async () => { await b.close(); srv.close(); if (errors.length) { console.log("ERRORS JS:\n" + errors.join("\n")); process.exit(1); } console.log("Captures a", SORTIDA); };
  for (const v of PART === "passos" ? VISTES.filter((x) => ["llistes", "cerca", "generes", "noves", "qualitat", "etiquetes", "duplicats"].includes(x)) : VISTES) {
    await pg.evaluate((v) => (v === "llistes-dj" ? mostra("llistes", "dj") : mostra(v)), v);
    await espera(900);
    if (v === "llistes") { await pg.click("#b-compara"); await espera(1200); }
    if (v === "cerca") {                 // el buscador de dalt: mentre s'escriu i, amb Intro, tambe per baixar
      await pg.fill("#cd-text", "losing"); await espera(500);
      await pg.screenshot({ path: path.join(SORTIDA, "buscador.png") });
      await pg.press("#cd-text", "Enter"); await espera(1200);
      await pg.fill("#s-q", "fisher losing it").catch(async () => { await pg.click("#s-caixa summary"); await pg.fill("#s-q", "fisher losing it"); });
      await pg.click("#s-busca"); await espera(900);
    }
    if (["qualitat", "etiquetes", "duplicats"].includes(v)) {
      await pg.click({ qualitat: "#q-comprova", etiquetes: "#e-proposa", duplicats: "#d-busca" }[v]); await espera(1200);
      await pg.evaluate((v) => mostra(v), v); await espera(500);
    }
    if (v === "activitat") { await pg.evaluate(() => feina("baixar", { tracks: [], _titol: "Baixant 7 cançons" })); await espera(1500); await pg.evaluate(() => mostra("activitat")); await espera(600); }
    await pg.screenshot({ path: path.join(SORTIDA, v + ".png") });
  }
  if (PART === "vistes") return acaba();
  // Punxar > Sets: un set fet, canviant un tema, els BPM, i un de desat amb un fitxer que ja no hi es
  await pg.evaluate(() => mostra("sets"));
  await espera(500);
  await pg.click("#ps-fes"); await espera(300);
  await pg.click('#ps tr[data-i="2"] [data-px="canvia"]'); await espera(200);
  await pg.evaluate(() => (vista().scrollTop = 420));
  await pg.screenshot({ path: path.join(SORTIDA, "sets-canviant.png") });
  await pg.click("#ps-xml"); await espera(200);
  await pg.screenshot({ path: path.join(SORTIDA, "sets-bpm.png") });
  await pg.click("#bp-si"); await espera(800);
  await pg.screenshot({ path: path.join(SORTIDA, "sets-bpm-fet.png") });
  await pg.click("#bp-fet");
  await pg.click('[data-obre="s2"]'); await espera(300);
  await pg.screenshot({ path: path.join(SORTIDA, "sets-falta.png") });
  // Mescles: des d'un set, la fitxa de la mescla; el simulador (amb l'error) corre i s'atura en marxar; Enrere torna al set
  await pg.click('[data-obre="s1"]'); await pg.click("#ps [data-mescla]"); await espera(300);
  await pg.evaluate(() => { mostra("mescles", "greus"); $("#pm-mal").click(); $("#pm-play").click(); });
  await espera(1200);
  await pg.screenshot({ path: path.join(SORTIDA, "mescles-error.png") });
  if (!(await pg.evaluate(() => PxMotor.viu && PxMotor.beat() > 0))) errors.push("El simulador no es mou");
  await pg.evaluate(() => { tornaEnrere(); tornaEnrere(); });
  if (!(await pg.evaluate(() => S.vista === "sets" && !PxMotor.viu))) errors.push("De la mescla no es torna al set, o el simulador segueix");
  // etiquetes mentre encara busca (les propostes surten a mesura)
  await pg.evaluate(() => { window.__LENT = true; mostra("etiquetes"); });
  await espera(600);
  await pg.click("#e-proposa");
  await espera(1500);
  await pg.screenshot({ path: path.join(SORTIDA, "etiquetes-buscant.png") });
  await pg.evaluate(() => { window.__LENT = false; });
  await espera(1200);
  // mode festa en marxa
  await pg.evaluate(() => { window.__FESTA = "marxa"; mostra("festa"); });
  await espera(1500);
  await pg.screenshot({ path: path.join(SORTIDA, "festa-marxa.png") });
  // la festa a la cua: es diu, i es pot passar davant
  await pg.evaluate(() => { window.__FESTA = "cua"; mostra("festa"); });
  await espera(900);
  if (!(await pg.$("#fs-ara"))) errors.push("La festa a la cua no es diu a la pantalla");
  await pg.screenshot({ path: path.join(SORTIDA, "festa-cua.png") });
  await pg.evaluate(() => { window.__FESTA = "feta"; mostra("festa"); });
  await espera(900);
  await pg.screenshot({ path: path.join(SORTIDA, "festa-feta.png") });
  // despres de la festa: passar-les a la col.leccio
  await pg.click('[data-marca="passar"]');
  await pg.evaluate(() => { $("#fs-passar").scrollIntoView(); });
  await espera(400);
  await pg.screenshot({ path: path.join(SORTIDA, "festa-passar.png") });
  await pg.click("#fs-passa");
  await espera(400);
  await pg.screenshot({ path: path.join(SORTIDA, "festa-passar-confirma.png") });
  await pg.click("#modal .btn.prim");
  await espera(1500);
  if ((await pg.evaluate(() => S.vista)) !== "activitat") errors.push("Passar a la col.leccio no porta a Activitat");
  await pg.screenshot({ path: path.join(SORTIDA, "festa-passada.png") });
  await pg.evaluate(() => { window.__FESTA = "feta"; mostra("inici"); });
  await espera(500);
  // Inici: clicar una barra ensenya les seves cancons
  await pg.evaluate(() => mostra("inici"));
  await espera(900);
  await pg.click(".com-es > summary");
  await espera(300);
  await pg.click(".bc >> nth=3");
  await espera(800);
  await pg.evaluate(() => { vista().scrollTop = 0; });
  await pg.screenshot({ path: path.join(SORTIDA, "inici-grup.png"), fullPage: false });
  // «Posa'm al dia» amb un sol clic: acaba a Revisar
  await pg.evaluate(() => { vista().scrollTop = 0; });
  await pg.click("#b-aldia");
  await espera(1500);
  if ((await pg.evaluate(() => S.vista)) !== "noves") errors.push("Posa'm al dia no porta a Revisar");
  await pg.evaluate(() => mostra("activitat"));
  await espera(700);
  await pg.screenshot({ path: path.join(SORTIDA, "al-dia.png") });
  // la llista de posada a punt (primer cop)
  await pg.evaluate(() => { S.ini.falta = ["sockseek", "soulseek"]; S.ini.config.spotify.refresh_token_posat = false; mostra("inici"); });
  await espera(1200);
  await pg.screenshot({ path: path.join(SORTIDA, "inici-posada.png") });
  await pg.evaluate(() => { S.ini.falta = []; S.ini.config.spotify.refresh_token_posat = true; });
  // proposta de reorganitzar les carpetes antigues
  await pg.evaluate(() => proposaReorganitzar());
  await espera(800);
  await pg.screenshot({ path: path.join(SORTIDA, "reorganitzar.png") });
  await pg.evaluate(() => { tancaModal(); mostraEspectre("x"); });
  await espera(800);
  await pg.mouse.move(900, 330);
  await espera(200);
  await pg.screenshot({ path: path.join(SORTIDA, "espectre.png") });
  // reproductor + feina en marxa
  await pg.evaluate(() => { tancaModal(); window.__CORRENT = true; mostra("moure"); feina("baixar", { tracks: [], _titol: "Baixant 7 cançons" }); reprodueix("x"); });
  await espera(1500);
  await pg.screenshot({ path: path.join(SORTIDA, "reproductor.png") });
  // Spotify dins la finestra, al costat de l'arxiu
  await pg.evaluate(() => { window.__CORRENT = false; obreSpotify({ a: "Fisher", t: "Losing It", p: "x" }); });
  await espera(900);
  await pg.screenshot({ path: path.join(SORTIDA, "spotify.png") });
  await pg.evaluate(() => aturaReproductor());
  // Biblioteca: la col.leccio
  await pg.evaluate(() => { posaCarpetes("bib", ["coleccio", "noves"]); mostra("moure"); });
  await espera(900);
  await pg.screenshot({ path: path.join(SORTIDA, "biblioteca-musica.png") });
  // Qualitat: tornar a buscar les marcades (estandard: opcions per triar)
  await pg.evaluate(() => mostra("qualitat"));
  await espera(500);
  await pg.click("#q-comprova");
  await espera(1500);
  await pg.click("#q-marca-sosp");
  await pg.evaluate(() => tornaABuscar([...S.qualTriades]));
  await espera(1500);
  await pg.screenshot({ path: path.join(SORTIDA, "qualitat-per-triar.png"), fullPage: true });
  await pg.evaluate(() => mostra("activitat"));
  await espera(900);
  await pg.screenshot({ path: path.join(SORTIDA, "activitat-tornar-a-buscar.png"), fullPage: true });
  // Cerca: on es pot aconseguir
  await pg.evaluate(() => { mostra("cerca"); mostraBotigues(S.cerca[0].candidats[0]); });
  await espera(600);
  await pg.screenshot({ path: path.join(SORTIDA, "botigues.png") });
  await pg.evaluate(() => tancaModal());
  // Activitat: una baixada en marxa, una feina a la cua i el reproductor d'Spotify al lateral
  await pg.evaluate(() => {
    window.__CORRENT = true; window.__CUA = true;
    const tracks = [...window.__COMP.llistes.flatMap((l) => l.falten)];
    feina("baixar", { tracks, _titol: "Baixant 7 cançons" });
    feina("remixos", { cancons: [], _titol: "Remixos de 5 cançons" });
    window.__PAUSADA = true; sincronitzaCua();
    mostra("activitat");
  });
  await espera(1600);
  await pg.screenshot({ path: path.join(SORTIDA, "activitat-cua.png") });
  await pg.evaluate(() => { window.__CORRENT = false; window.__CUA = false; });
  // Activitat amb els reports d'abans i el cercador
  await pg.evaluate(() => { S.actSel = null; mostra("activitat"); });
  await espera(900);
  await pg.fill("#act-cerca", "tyets");
  await espera(800);
  await pg.click(".act-item >> nth=0");
  await espera(600);
  await pg.screenshot({ path: path.join(SORTIDA, "activitat-reports.png") });
  // per triar: 3 opcions de cada (una canco que no sortia i un remix)
  await pg.evaluate(() => mostra("noves"));
  await espera(1500);
  await pg.screenshot({ path: path.join(SORTIDA, "per-triar.png") });
  await pg.evaluate(() => $("#tb-files tr.det .dl") && $("#tb-files tr.det .dl").scrollIntoView({ block: "center" }));
  await espera(300);
  await pg.screenshot({ path: path.join(SORTIDA, "revisar-decidir.png") });
  await pg.evaluate(() => mostra("config", "programa"));
  await espera(700);
  await pg.screenshot({ path: path.join(SORTIDA, "config-programa.png") });
  // Posada a punt: ho mira tot, l'una darrere l'altra
  await pg.evaluate(() => { mostra("moure"); mostra("punt"); posaAPunt(); });
  await espera(5000);
  if (await pg.evaluate(() => !!S.punt.corrent || !Object.values(S.punt.passos).every((x) => x.estat === "fet"))) errors.push("La Posada a punt no acaba");
  await pg.screenshot({ path: path.join(SORTIDA, "posada-a-punt.png") });
  // Biblioteca ordenada per qualitat, amb una canco sonant
  await pg.evaluate(() => { posaCarpetes("bib", ["noves", "remixos"]); S.moureOrdre = { col: "khz", dir: 1 }; mostra("moure"); });
  await espera(1500);
  await pg.evaluate(async () => { const b = $("#mv-cont [data-play]"); await reprodueix(JSON.parse(b.dataset.play), b); Object.defineProperty(audio(), "paused", { get: () => false }); marcaSonant(); });
  await espera(700);
  await pg.screenshot({ path: path.join(SORTIDA, "biblioteca-ordre.png") });
  await pg.evaluate(() => { $("#rp-tanca").click(); S.moureOrdre = null; });
  // en obrir: hi ha una versio nova
  await pg.evaluate(() => { window.__ACTUALITZACIO = true; miraActualitzacions(); });
  await espera(700);
  await pg.screenshot({ path: path.join(SORTIDA, "actualitzacio.png") });
  await pg.evaluate(() => tancaModal());
  await pg.evaluate(() => mostra("config", "rekordbox"));
  await espera(1200);
  await pg.screenshot({ path: path.join(SORTIDA, "config-rekordbox.png") });
  await acaba();
})();
