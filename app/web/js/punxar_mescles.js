/* Musica - punxar_mescles.js
   Punxar > Mescles: les 15 mescles, pas a pas, amb el simulador (PxMotor) i la línia de temps. */
"use strict";

/* =============================================================== MESCLES */
const PX_NIV = ["", "Per començar", "Més recursos", "Per lluir-te"];
const PxMe = { T: PxDades.TECNIQUES[0], L: { esq: 62, fila: 24, dalt: 30 } };
const pxCompas = (b) => Math.floor(b / 4) + 1;

VISTES.mescles = (id = "") => {
  const T = PxMe.T = pxTecnica(id) || PxMe.T, seg = PxDades.TECNIQUES[PxDades.TECNIQUES.indexOf(T) + 1], M = PxMotor;
  S.lloc.a = T.id;                      // tornant enrere, la que miraves
  M.carrega(T);
  vista().innerHTML = capEina("Mescles", "Quinze maneres de passar d'un tema a l'altre. Mira com es fa, escolta-ho i copia-ho a la controladora.") + `<div class="px px-mescles">
    <nav class="px-index" aria-label="Mescles">${[1, 2, 3].map((n) => `<h3>${PX_NIV[n]}</h3>` + PxDades.TECNIQUES.filter((t) => t.n === n).map((t) => `<button data-mescla="${t.id}" class="${t === T ? "on" : ""}" ${t === T ? `aria-current="true"` : ""}>${h(t.nom)}</button>`).join("")).join("")}</nav>
    <div class="px-fitxa">
      <h2>${h(T.nom)}</h2><p>${h(T.quan)}</p>
      <div class="targeta">
        <div class="fila"><button class="btn prim" id="pm-play"></button><button class="btn" id="pm-so" aria-pressed="${M.so}">${ico("volum")}Amb so</button>${T.mal ? `<button class="btn" id="pm-mal" aria-pressed="false">Prova l'error: ${h(T.mal.nom.toLowerCase())}</button>` : ""}<span class="espai"></span><span class="px-compte" id="pm-compte"></span></div>
        <p class="px-avis" id="pm-mal-text" hidden></p>
        <div class="px-linia" id="pm-linia"></div>
        <input type="range" id="pm-pos" min="0" max="${T.beats}" step="0.25" value="0" aria-label="Posició dins la mescla">
        <div class="px-plats">${["a", "b"].map((d) => `<div class="px-plat ${d}" id="pm-${d}"><div class="px-disc"></div><div><b>${d === "a" ? "A · el que surt" : "B · el que entra"}</b><div class="px-poms">${["HI", "MID", "LOW", "CFX"].map((k) => `<div><div class="px-pom" data-k="${k}"></div>${k}</div>`).join("")}</div></div><div class="px-fad" title="Fader"><i></i></div></div>`).join("")}</div>
      </div>
      <p class="suau petit">${T.beats} beats, que són ${T.beats / 4} compassos. A ${T.bpm} BPM dura uns ${Math.round(T.beats * 60 / T.bpm)} segons.</p>
      <ol class="px-passos">${T.passos.map(([b, t], n) => `<li data-b="${b}" title="Anar-hi"><b>${n + 1}</b><span>${b >= T.beats ? "Al final" : "Compàs " + pxCompas(b)}</span><p>${h(t)}</p></li>`).join("")}</ol>
      <div class="px-dues"><div class="targeta"><h3>Truc</h3><p>${h(T.truc)}</p></div><div class="targeta"><h3>Per entrenar-la</h3><p>${h(T.entrena)}</p></div></div>
      <div id="pm-graus"></div>
      ${seg ? `<button class="btn mt" data-mescla="${seg.id}">Següent: ${h(seg.nom)}</button>` : ""}
    </div></div>`;
  $("#pm-play").onclick = () => { M.viu ? M.atura() : M.engega(); pxBotoMotor(); };
  $("#pm-so").onclick = () => { M.posaSo(!M.so); if (M.so && !M.viu) M.engega(); pxBotoMotor(); };
  if (T.mal) $("#pm-mal").onclick = () => {
    M.mal = !M.mal;
    $("#pm-mal").setAttribute("aria-pressed", M.mal);
    $("#pm-mal-text").hidden = !M.mal; $("#pm-mal-text").textContent = T.mal.que;
    pxLinia();
  };
  $("#pm-pos").oninput = (e) => M.ves(+e.target.value);
  $$(".px-passos li").forEach((li) => (li.onclick = () => M.ves(+li.dataset.b)));
  pxBotoMotor(); pxLinia(); pxPintaGraus();
};
function pxBotoMotor() {
  if (!$("#pm-play")) return;
  $("#pm-play").innerHTML = PxMotor.viu ? `${ico("pausa")}Aturar` : `${ico("play")}Veure-la`;
  $("#pm-so").setAttribute("aria-pressed", PxMotor.so);
}
function pxAturaMotor() { PxMotor.atura(); pxBotoMotor(); }

/* Què se sent de cada tema (greus, mitjos i aguts) al llarg de la mescla, amb els passos a dalt */
function pxLinia() {
  const cx = $("#pm-linia");
  if (!cx || !cx.clientWidth) return;
  const T = PxMe.T, L = PxMe.L, M = PxMotor, W = cx.clientWidth, w = W - L.esq - 8, X = (b) => L.esq + b / T.beats * w, baix = L.dalt + 6 * L.fila + 12, alt = baix + 24 + (T.tempo ? 22 : 0);
  const files = [["a", "h", "Aguts"], ["a", "m", "Mitjos"], ["a", "l", "Greus"], ["b", "h", "Aguts"], ["b", "m", "Mitjos"], ["b", "l", "Greus"]], cada = T.beats > 96 && W < 640 ? 32 : 16;
  let s = "";
  for (let b = 0; b <= T.beats; b += 4) {
    s += `<path class="${b % 32 ? "cp" : "fr"}" d="M${X(b)} ${L.dalt - 4}V${baix}"/>`;
    if (b % cada === 0 && b < T.beats) s += `<text x="${X(b) + 4}" y="${baix + 16}">${b === 0 ? "Compàs 1" : pxCompas(b)}</text>`;
  }
  files.forEach(([d, k, nom], i) => {
    const y = L.dalt + i * L.fila + (i > 2 ? 12 : 0) + L.fila / 2, up = [], dn = [];
    for (let b = 0; b <= T.beats; b += .25) { const v = M.nivells(T, d, Math.min(b, T.beats - .01), M.mal)[k] * (L.fila / 2 - 2); up.push(`${X(b).toFixed(1)} ${(y - v).toFixed(1)}`); dn.unshift(`${X(b).toFixed(1)} ${(y + v).toFixed(1)}`); }
    s += `<text x="0" y="${y + 4}">${nom}</text><path class="eix" d="M${L.esq} ${y}h${w}"/><path class="${d} ${k}" d="M${up.join("L")}L${dn.join("L")}Z"/>`;
  });
  const marca = (b0, b1, t) => `<path class="marca" d="M${X(b0) + 1} ${L.dalt}H${X(b1) - 1}"/>` + (X(b1) - X(b0) > 44 ? `<text class="fort" x="${X(b0) + 3}" y="${L.dalt + 15}">${t}</text>` : "");
  for (const [i, f, ll] of T.a.loop || []) s += marca(i, f, "loop " + ll);
  if (T.a.spin) s += marca(T.a.spin[0], T.a.spin[1], "");
  if (T.a.e) { const act = T.a.e.filter((k) => k[1] > 0).map((k) => k[0]); s += marca(Math.min(...act), Math.max(...act), "eco"); }
  if (T.tempo) s += `<text x="0" y="${alt - 6}">Tempo</text>` + T.tempo.filter((k, i, a) => i === 0 || k[1] !== a[i - 1][1]).map(([b, v], i, a) => (a[i + 1] && X(a[i + 1][0]) - X(b) < 62 ? "" : `<text class="fort" x="${Math.min(X(b) + 4, W - 60)}" y="${alt - 6}">${v} BPM</text>`)).join("");
  T.passos.forEach(([b], n) => { const x = Math.min(Math.max(X(b), L.esq), W - 11); s += `<circle cx="${x}" cy="13" r="11"/><text class="pas" x="${x}" y="17" text-anchor="middle">${n + 1}</text>`; });
  cx.innerHTML = `<svg height="${alt}" viewBox="0 0 ${W} ${alt}" aria-hidden="true">${s}<path id="pm-cap" d="M0 ${L.dalt - 6}V${baix + 2}"/></svg>`;
  const sv = cx.firstChild, va = (e) => { const r = sv.getBoundingClientRect(); M.ves(Math.max(0, Math.min(T.beats, (e.clientX - r.left - L.esq) / w * T.beats))); };
  sv.onpointerdown = (e) => { sv.setPointerCapture(e.pointerId); va(e); sv.onpointermove = va; };
  sv.onpointerup = sv.onpointercancel = () => (sv.onpointermove = null);
  pxMou(M.beat());
}
/* On som: la ratlla, els pomells, els faders i el pas que toca */
function pxMou(t) {
  const T = PxMe.T, L = PxMe.L, M = PxMotor, cap = $("#pm-cap");
  if (!cap) return;
  cap.setAttribute("transform", `translate(${L.esq + t / T.beats * ($("#pm-linia").clientWidth - L.esq - 8)} 0)`);
  const pos = $("#pm-pos");
  if (document.activeElement !== pos || M.viu) pos.value = t;
  pos.style.setProperty("--p", t / T.beats * 100 + "%");
  const tt = Math.min(t, T.beats - .01), falten = Math.ceil((32 - tt % 32) / 4);
  $("#pm-compte").textContent = `Compàs ${pxCompas(tt)}, beat ${Math.floor(tt % 4) + 1}. ${falten === 1 ? "Últim compàs de la frase" : `Falten ${falten} compassos per a l'1`}`;
  for (const d of ["a", "b"]) {
    const s = M.estat(T, d, tt, M.mal), p = $("#pm-" + d), v = { HI: s.h, MID: s.m, LOW: s.l }, pl = M.comandaments(T, d, M.mal), gira = pl.spin && tt > pl.spin[0] ? -(Math.min(tt, pl.spin[1]) - pl.spin[0]) * 500 : 0;
    $$(".px-pom", p).forEach((k) => k.style.setProperty("--g", (k.dataset.k === "CFX" ? s.x * 135 : (v[k.dataset.k] - 1) * 135) + "deg"));
    $(".px-fad", p).style.setProperty("--v", s.f);
    $(".px-disc", p).style.transform = `rotate(${s.f > 0 || d === "a" ? tt * 72 + gira : 0}deg)`;
    p.style.opacity = s.f > .01 || s.e > .01 ? 1 : .55;
  }
  let act = null;
  $$(".px-passos li").forEach((li) => { li.classList.remove("ara"); if (+li.dataset.b <= t + .01) act = li; });
  if (act) act.classList.add("ara");
}
PxMotor.alCanvi = pxMou;
PxMotor.aLaFi = pxBotoMotor;
/* El simulador i el reproductor no sonen mai alhora: mana l'últim que s'engega */
PxMotor.alSonar = () => audio().pause();
$("#audio").addEventListener("play", () => { if (PxMotor.sona()) pxAturaMotor(); });
document.addEventListener("visibilitychange", () => { if (document.hidden) pxAturaMotor(); });
window.addEventListener("resize", () => { if (S.vista === "mescles") pxLinia(); });
/* Qualsevol botó amb data-mescla o data-forma porta a la seva fitxa (des d'un set, d'una forma, del pla...) */
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-mescla], [data-forma]");
  if (b) b.dataset.mescla ? mostra("mescles", b.dataset.mescla) : mostra("triar", b.dataset.forma);
});
