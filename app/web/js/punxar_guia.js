/* Musica - punxar_guia.js
   Punxar > Triar cançons (les deu formes d'un set, les cinc preguntes i «Aquests dos temes lliguen?») i
   Punxar > Controls (el dibuix de la DDJ-FLX4). El text surt de punxar_dades.js. */
"use strict";

/* ========================================================= TRIAR CANÇONS */
const PxG = { forma: "onades", control: "eq", lb1: "117", lk1: "8A", lb2: "121", lk2: "9A", ex: PxTria.exemple(PxDades.EXEMPLE) };
const pxLlista = (l) => `<ul>${l.map((x) => `<li>${h(x)}</li>`).join("")}</ul>`;
const pxNumerada = (l) => `<ol class="px-num-l">${l.map(([a, b]) => `<li><div><b>${h(a)}</b><p>${h(b)}</p></div></li>`).join("")}</ol>`;
const PX_PREGUNTES = [["Ha de pujar, mantenir o baixar?", "Energia. És la decisió de debò; la resta són detalls."], ["Hi arribo sense estirar-la?", "Tempo. Fins a un 3 % no es nota; més d'un 6 % amb veu, sí."],
  ["El ritme hi lliga?", "Quatre per quatre amb quatre per quatre es mescla. Dembow amb house es talla."], ["La coneixen?", "Si l'última era nova, aquesta ha de ser coneguda."], ["Les melodies es barallen?", "Tonalitat. Només compta si han de sonar juntes."]];
const PX_ETIQUETES = [["Energia", "Àlbum conté +4", "De +2 a +5 és la intensitat i dibuixa la forma del set. +1 no és «fluixa»: és la que guardes per tancar."],
  ["Gènere", "Gènere conté House", "Com que el subgènere porta el nom del gènere, agafes Tech, Deep i House d'un sol cop."],
  ["Versions llargues", "Comentari conté Extended", "Són les que tenen intro i final per a mescles llargues i harmòniques."],
  ["Any", "", "Per al viatge en el temps, i per saber quines graelles has de comprovar."],
  ["BPM i tonalitat", "", "Els posa l'anàlisi del rekordbox. A Sets els pots llegir, i el programa els té en compte."],
  ["Valoració", "", "El programa no la toca. Al rekordbox, posa 5 estrelles a les que canta tothom i, en llegir els BPM, sabrà quines són les conegudes."]];

VISTES.triar = (id = "") => {
  if (PxDades.FORMES.some((f) => f.id === id)) PxG.forma = id;
  const mini = (F) => { const l = F.e.map(([t, e]) => `${t * 100} ${40 - (e - 1.4) / 3.6 * 38}`).join("L"); return `<svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><path class="ple" d="M0 40L${l}L100 40Z"/><path d="M${l}"/></svg>`; };
  const camp = (k, nom) => `<label class="camp"><span>${nom}</span><input type="text" id="pt-${k}" value="${h(PxG[k])}" maxlength="6" autocomplete="off" ${k[1] === "b" ? `inputmode="decimal"` : ""}></label>`;
  vista().innerHTML = capEina("Triar cançons", "La mescla fa que no es noti el canvi; la tria fa que ballin. Aquí tens deu formes de construir un set: tria'n una i mira com puja i baixa.") + `<div class="px">
    <div class="px-formes">${PxDades.FORMES.map((F) => `<button data-f="${F.id}">${mini(F)}<b>${h(F.nom)}</b><small>${h(F.sub)}</small></button>`).join("")}</div>
    <div class="targeta" id="pt-forma"></div>
    <div class="px-dues">
      <div class="targeta"><h2>Quina poso ara?</h2><p class="suau">Mentre sona un tema, fes-te aquestes preguntes en aquest ordre. Si falla la primera, les altres ja no importen.</p>${pxNumerada(PX_PREGUNTES)}</div>
      <div class="targeta"><h2>Aquests dos temes lliguen?</h2><p class="suau">Posa-hi el que et diu el rekordbox.</p>
        <div class="px-lliguen"><div><h3>El que sona</h3>${camp("lb1", "BPM")}${camp("lk1", "Tonalitat")}</div><div><h3>El que entra</h3>${camp("lb2", "BPM")}${camp("lk2", "Tonalitat")}</div></div>
        <div class="info-caixa mt" id="pt-lliguen" aria-live="polite"></div></div>
    </div>
    <div class="targeta mt"><h2>Les teves etiquetes ja et fan mitja feina</h2><p class="suau">Al rekordbox pots fer llistes intel·ligents amb el que el programa ja escriu a cada cançó.</p>
      <div class="px-etiquetes">${PX_ETIQUETES.map(([a, c, b]) => `<div><h3>${h(a)}</h3>${c ? `<b class="px-cond">${h(c)}</b>` : ""}<p class="suau">${h(b)}</p></div>`).join("")}</div></div></div>`;
  $$(".px-formes [data-f]").forEach((b) => (b.onclick = () => { PxG.forma = b.dataset.f; pxPintaForma(); $("#pt-forma").scrollIntoView({ block: "nearest", behavior: "smooth" }); }));
  for (const k of ["lb1", "lk1", "lb2", "lk2"]) $("#pt-" + k).oninput = (e) => { PxG[k] = e.target.value; pxLliguen(); };
  pxPintaForma(); pxLliguen();
};
function pxPintaForma() {
  const F = pxForma(PxG.forma), gens = F.gen === 1 ? ["House/House", "House/Tech House", "Disco/Disco"] : [];
  S.lloc.a = F.id;
  $$(".px-formes [data-f]").forEach((b) => { b.classList.toggle("on", b.dataset.f === F.id); b.setAttribute("aria-pressed", b.dataset.f === F.id); });
  $("#pt-forma").innerHTML = `<div class="fila mb"><div><h2>${h(F.nom)}</h2><p class="suau">${h(F.sub)}</p></div><span class="espai"></span><button class="btn prim gran" id="pt-usa">Fer-ne un amb la meva música</button></div>
    <div class="px-graf" id="pt-graf"></div>
    <div class="px-dues"><div><p class="px-idea">${h(F.idea)}</p><h3>Com tries la següent</h3>${pxLlista(F.tria)}<h3>Mescles que hi van</h3><div class="fila">${F.mescles.map((m) => `<button class="btn petit" data-mescla="${m}">${h(pxTecnica(m).nom)}</button>`).join("")}</div></div>
      <div><h3>Quan va bé</h3><p>${h(F.va)}</p><h3>On falla</h3><p>${h(F.risc)}</p><h3>Al rekordbox</h3>${pxLlista(F.llista)}</div></div>`;
  $("#pt-usa").onclick = () => { S.pxForma = F.id; mostra("sets"); };
  pxDibuixaForma(F, gens);
}
const pxDibuixaForma = (F, gens = F.gen === 1 ? ["House/House", "House/Tech House", "Disco/Disco"] : []) => pxGrafic($("#pt-graf"), F, PxTria.fesSet(PxG.ex, F, 14, { llavor: 5, gens }), true);
window.addEventListener("resize", () => { if (S.vista === "triar" && $("#pt-graf")) pxDibuixaForma(pxForma(PxG.forma)); });

function pxLliguen() {
  const n = (k) => parseFloat(PxG[k].replace(",", ".")) || 0, k1 = PxTria.camelot(PxG.lk1), k2 = PxTria.camelot(PxG.lk2), b1 = n("lb1"), b2 = n("lb2");
  const d = b1 >= 40 && b2 >= 40 && b1 < 300 && b2 < 300 ? PxTria.difBpm(b1, b2) : null, to = PxTria.distTo(k1, k2);
  let s = "";
  if (d) {
    const p = Math.abs(d.pct), cal = -(d.pct / (100 + d.pct)) * 100, mig = d.de === 2 ? ", comptant-lo al doble de tempo" : d.de === .5 ? ", comptant-lo a la meitat de tempo" : "";
    s += `<h3>${p <= 3 ? "Sí, i amb calma" : p <= 6 ? "Sí, però curta" : p <= 16 ? "Només amb un truc" : "No els estiris"}</h3><p>${p < .05 ? `Van al mateix tempo${mig}.` : `Has de moure el que entra un <b>${cal > 0 ? "+" : "−"}${pxNum(Math.abs(cal))} %</b>${mig}.`} ${p <= 3 ? "Pots fer una mescla llarga." : p <= 6 ? "Amb veu, activa el Master Tempo i no l'allarguis gaire." : p <= 16 ? "Eco, Smart Fader o la pujada de tempo amb loop." : "Eco i entrada neta, o busca un tema pont."}</p>`;
  } else s += "<p>Escriu els BPM dels dos temes.</p>";
  s += to !== null ? `<p>De ${k1} a ${k2}: ${["les tonalitats lliguen, poden sonar melodies juntes.", "passable. Millor si un dels dos és només ritme.", "xoquen si hi ha melodia als dos costats. Fes-la curta."][to]}</p>` : `<p class="suau">Per saber si les melodies es barallen, escriu les dues tonalitats: 8A o Am.</p>`;
  $("#pt-lliguen").innerHTML = s;
}

/* ============================================================== CONTROLS */
VISTES.controls = () => {
  vista().innerHTML = capEina("Controls", "La DDJ-FLX4, peça a peça. Clica qualsevol part i et dic què en pots treure mentre punxes.") + `<div class="px">
    <div class="px-taula" id="pc-taula">${pxDibuixTaula()}</div>
    <div class="fila px-peces">${Object.entries(PxDades.CONTROLS).map(([id, c]) => `<button class="pastilla" data-c="${id}">${h(c.nom)}</button>`).join("")}</div>
    <div class="targeta mt" id="pc-det" aria-live="polite"></div>
    <div class="px-dues">
      <div class="targeta"><h2>Cada tema nou, abans d'entrar al set</h2><p class="suau">Quatre minuts per tema. És la feina que fa que la nit surti rodona.</p>${pxNumerada(PxDades.PREPARA)}</div>
      <div class="targeta"><h2>Quan alguna cosa va malament</h2><p class="suau">A tothom li passa. El que compta és tenir la sortida apresa.</p><dl class="px-rescat">${PxDades.RESCAT.map(([a, b]) => `<dt>${h(a)}</dt><dd>${h(b)}</dd>`).join("")}</dl></div>
    </div></div>`;
  const vist = new Set();
  $$("#pc-taula [data-c]").forEach((g) => {      // (hi ha dos plats: amb el teclat, cada peca un sol cop)
    const id = g.dataset.c;
    g.setAttribute("role", "button"); g.setAttribute("aria-label", PxDades.CONTROLS[id].nom); g.setAttribute("tabindex", vist.has(id) ? -1 : 0); vist.add(id);
    g.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pxControl(id); } };
  });
  $$(".px [data-c]").forEach((b) => (b.onclick = () => pxControl(b.dataset.c)));
  pxControl(PxG.control);
};
function pxControl(id) {
  const c = PxDades.CONTROLS[id];
  PxG.control = id;
  $$("#pc-taula [data-c]").forEach((g) => g.classList.toggle("on", g.dataset.c === id));
  $$(".px-peces [data-c]").forEach((b) => { b.classList.toggle("on", b.dataset.c === id); b.setAttribute("aria-pressed", b.dataset.c === id); });
  $("#pc-det").innerHTML = `<div class="px-dues"><div><h2>${h(c.nom)}</h2><p>${h(c.que)}</p></div>${pxLlista(c.trucs)}</div>`;
}
function pxDibuixTaula() {
  const T = (x, y, r = 17, g = 0) => `<circle class="t" cx="${x}" cy="${y}" r="${r}"/><path class="r" transform="rotate(${g} ${x} ${y})" d="M${x} ${y - 4}V${y - r + 3}"/>`;
  const B = (x, y, w, h, r = 4) => `<rect class="t" x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}"/>`;
  const N = (x, y, w, h, r = 3) => `<rect class="n" x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}"/>`;
  const O = (x, y, r) => `<circle class="t" cx="${x}" cy="${y}" r="${r}"/>`;
  const G = (id, z, dins) => `<g class="c" data-c="${id}">${dins}<rect class="z" x="${z[0]}" y="${z[1]}" width="${z[2]}" height="${z[3]}" rx="10"/></g>`;
  const X = (x, y, s) => `<text x="${x}" y="${y}">${s}</text>`;
  const plat = (o, d) => `<g class="${d}" transform="translate(${o} 0)">` +
    G("loop", [12, 22, 232, 50], O(34, 47, 12) + O(72, 47, 12) + O(110, 47, 14) + B(150, 36, 38, 22) + B(196, 36, 38, 22) + X(169, 52, "◁") + X(215, 52, "▷")) +
    G("jog", [18, 82, 228, 228], `<circle class="vora" cx="132" cy="196" r="110"/><circle class="n" cx="132" cy="196" r="92"/><circle class="solc" cx="132" cy="196" r="60"/><circle class="col" cx="132" cy="196" r="30"/><path class="agulla" d="M132 110v34"/>`) +
    G("tempo", [258, 22, 60, 288], B(268, 32, 40, 24) + N(285, 88, 6, 206) + B(268, 178, 40, 22, 3) + `<path class="r" d="M272 189h32"/>` + X(288, 49, "SYNC")) +
    G("play", [12, 326, 74, 144], B(28, 334, 42, 16) + O(49, 384, 25) + `<circle class="t play" cx="49" cy="440" r="25"/>` + X(49, 389, "CUE") + X(49, 445, "▶")) +
    G("pads", [96, 326, 222, 144], [0, 1, 2, 3].map((i) => B(104 + i * 53, 334, 47, 13, 3)).join("") + [0, 1].map((f) => [0, 1, 2, 3].map((i) => `<rect class="${i === 0 && !f ? "col" : "t"}" x="${104 + i * 53}" y="${360 + f * 54}" width="47" height="46" rx="5"/>`).join("")).join("")) + `</g>`;
  return `<svg viewBox="0 0 1000 482" role="group" aria-label="Dibuix de la controladora DDJ-FLX4"><rect class="cos" x="0" y="0" width="1000" height="476" rx="20"/><rect class="mig" x="342" y="1" width="318" height="474"/>` +
    plat(4, "a") + plat(666, "b") +
    G("browse", [350, 14, 216, 62], B(362, 32, 50, 24) + O(458, 44, 22) + `<circle class="n" cx="458" cy="44" r="13"/>` + B(504, 32, 50, 24) + X(387, 49, "LOAD") + X(529, 49, "LOAD")) +
    G("eq", [350, 84, 72, 222], [104, 144, 184, 224, 276].map((y) => T(386, y, 16)).join("")) +
    G("eq", [494, 84, 72, 222], [104, 144, 184, 224, 276].map((y, i) => T(530, y, 16, i === 3 ? -130 : 0)).join("")) +
    X(458, 109, "TRIM") + X(458, 149, "HI") + X(458, 189, "MID") + X(458, 229, "LOW") +
    G("smart", [426, 246, 64, 58], B(434, 256, 48, 17) + B(434, 281, 48, 17)) +
    G("fader", [350, 340, 216, 128], N(383, 350, 6, 68) + N(527, 350, 6, 68) + B(370, 354, 32, 16, 3) + B(514, 396, 32, 16, 3) + [0, 1, 2, 3, 4, 5].map((i) => `<rect class="${i < 1 ? "off" : "led"}" x="440" y="${352 + i * 11}" width="14" height="7"/><rect class="off" x="462" y="${352 + i * 11}" width="14" height="7"/>`).join("") + N(398, 444, 120, 6) + B(450, 434, 16, 26, 3)) +
    G("cues", [350, 308, 216, 30], B(366, 314, 40, 18) + B(510, 314, 40, 18) + X(386, 328, "CUE") + X(530, 328, "CUE") + O(440, 323, 11) + O(476, 323, 11)) +
    G("fx", [574, 84, 80, 296], B(588, 98, 52, 20) + B(588, 128, 24, 18) + B(616, 128, 24, 18) + N(606, 164, 16, 44, 8) + O(614, 186, 9) + T(614, 250, 24) + `<circle class="t fx" cx="614" cy="332" r="25"/>` + X(614, 113, "FX") + X(614, 337, "ON")) +
    G("mic", [574, 14, 80, 62], T(614, 44, 18, -130)) + `</svg>`;
}
