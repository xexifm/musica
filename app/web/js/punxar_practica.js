/* Musica - punxar_practica.js
   Punxar > Practicar: què toca practicar, com portes cada mescla, el pla de 4 setmanes i el diari.
   Es desa a la carpeta de dades del programa (nucli/practica.py). */
"use strict";

/* ============================================================= PRACTICAR */
const PX_GRAUS = ["No l'he provat", "L'estic practicant", "Em surt a casa", "L'he fet en directe"];
const PxP = { d: null, nou: { dia: "", min: 20, tec: "", nota: "" } };      // nou: el que s'està apuntant (es conserva en canviar de pantalla)
const pxGrau = (id) => (PxP.d && PxP.d.tec[id]) || 0;
const pxDiaIso = (d = new Date()) => [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");
const pxDiaText = (s) => { const [a, m, d] = s.split("-").map(Number); return new Date(a, m - 1, d).toLocaleDateString("ca-ES", { weekday: "short", day: "numeric", month: "long", ...(a !== new Date().getFullYear() ? { year: "numeric" } : {}) }); };
const pxNomQue = (t) => (pxTecnica(t) ? pxTecnica(t).nom : t === "set" ? "Un set sencer" : "Pràctica lliure");
const pxToca = () => PxDades.TECNIQUES.find((t) => pxGrau(t.id) === 1) || PxDades.TECNIQUES.find((t) => pxGrau(t.id) < 2);
const pxPunt = (id) => `<i class="px-pt p${pxGrau(id)}" title="${PX_GRAUS[pxGrau(id)]}"></i>`;

/* Tot canvi torna l'estat sencer */
async function pxPractica(que, ...args) {
  try { PxP.d = await api()[que](...args); } catch (e) { toast("No ho he pogut desar: " + h(String(e.message || e)), "err"); return false; }
  if (S.vista === "practicar") pintaPractica();
  if (S.vista === "mescles") pxPintaGraus();
  return true;
}
VISTES.practicar = (tec = "") => {
  if (tec) PxP.nou.tec = tec;
  vista().innerHTML = capEina("Practicar", "Vint minuts al dia valen més que tres hores un diumenge. Aquí apuntes el que fas i veus com avances.") + `<div class="px" id="pp"></div>`;
  if (PxP.d) pintaPractica();
  pxPractica("practica").then(() => { if (tec && $("#pp-min")) { $("#pp-nou").scrollIntoView({ block: "center" }); $("#pp-min").focus({ preventScroll: true }); } });
};
function pintaPractica() {
  const D = PxP.d, T = PxDades.TECNIQUES, toca = pxToca(), ara = new Date(), avui = pxDiaIso(ara), des = pxDiaIso(new Date(ara.getFullYear(), ara.getMonth(), ara.getDate() - 6));
  const suma = (l) => l.reduce((s, x) => s + x.min, 0), setmana = suma(D.diari.filter((x) => x.dia >= des && x.dia <= avui)), tasques = PxDades.PLA.flatMap((w) => w.i), focus = document.activeElement && document.activeElement.id;
  const xifra = (v, t) => `<div class="targeta"><b>${v}</b><span>${t}</span></div>`;
  const surten = T.filter((t) => pxGrau(t.id) >= 2).length;
  $("#pp").innerHTML = `
    <div class="targeta ara"><div class="px-toca"><span class="suau">Et toca practicar</span>${toca ? `<h2>${h(toca.nom)}</h2><p>${h(toca.entrena)}</p>` : `<h2>Les tens totes</h2><p>Ara, sets sencers: tria una forma i grava't.</p>`}</div><span class="espai"></span>
      ${toca ? `<button class="btn" id="pp-apunta">Apuntar-ho</button><button class="btn prim gran" data-mescla="${toca.id}">Obrir la mescla</button>` : `<button class="btn prim gran" id="pp-sets">Fer un set</button>`}</div>
    <div class="px-xifres">${xifra(num(setmana), "minuts els últims 7 dies")}${xifra(pxNum(suma(D.diari) / 60), "hores en total")}${xifra(`${surten} de ${T.length}`, "mescles que et surten")}${xifra(`${tasques.filter((i) => D.pla[i[0]]).length} de ${tasques.length}`, "tasques del pla")}</div>
    <div class="px-dues">
      <div class="targeta"><h2>Avui he practicat</h2><form id="pp-nou" class="px-nou" novalidate>
        <label class="camp"><span>Dia</span><input type="date" id="pp-dia" max="${avui}" value="${PxP.nou.dia || avui}"></label>
        <label class="camp"><span>Minuts</span><input type="number" id="pp-min" min="1" max="1440" value="${h(PxP.nou.min)}"></label>
        <label class="camp tot"><span>Què</span><select id="pp-tec"><option value="">Pràctica lliure</option><option value="set">Un set sencer</option>${T.map((t) => `<option value="${t.id}">${h(t.nom)}</option>`).join("")}</select></label>
        <label class="camp tot"><span>Com ha anat</span><textarea id="pp-nota" rows="3" placeholder="El que ha sortit i el que encara costa">${h(PxP.nou.nota)}</textarea></label>
        <button class="btn prim" type="submit">Apuntar-ho</button></form></div>
      <div class="targeta"><h2>Diari</h2>${D.diari.length ? `<ul class="px-diari">${D.diari.map((x) => `<li><div><b>${h(pxDiaText(x.dia))}, ${num(x.min)} min</b><span>${h(pxNomQue(x.tec))}</span>${x.nota ? `<p>${h(x.nota)}</p>` : ""}</div><button class="ico" data-treu="${h(x.id)}" title="Esborrar" aria-label="Esborrar l'entrada del ${h(pxDiaText(x.dia))}">${ico("x")}</button></li>`).join("")}</ul>` : `<p class="suau">Encara no hi ha res. Apunta la primera pràctica i aquí veuràs com avances.</p>`}</div>
    </div>
    <div class="targeta mt"><h2>Com portes cada mescla</h2><div class="px-graus">${[1, 2, 3].map((n) => { const l = T.filter((t) => t.n === n), f = l.filter((t) => pxGrau(t.id) >= 2).length; return `<div><h3>${PX_NIV[n]} <small class="suau">${f} de ${l.length} et surten</small></h3>${l.map((t) => `<div class="px-grau"><button data-mescla="${t.id}">${pxPunt(t.id)}${h(t.nom)}</button><select data-grau="${t.id}" aria-label="Com portes ${h(t.nom)}">${PX_GRAUS.map((g, i) => `<option value="${i}" ${pxGrau(t.id) === i ? "selected" : ""}>${g}</option>`).join("")}</select></div>`).join("")}</div>`; }).join("")}</div></div>
    <div class="targeta mt"><h2>Quatre setmanes, 20 minuts al dia</h2><div class="px-pla">${PxDades.PLA.map((w) => `<div><h3>${h(w.t)} <small class="suau">${h(w.s)}</small></h3>${w.i.map(([id, t, m]) => `<div class="px-tasca"><label><input type="checkbox" id="pp-${id}" data-tasca="${id}" ${D.pla[id] ? "checked" : ""}><span>${h(t)}</span></label>${m ? `<button class="px-ves" data-mescla="${m}" title="Obrir la mescla" aria-label="Obrir ${h(pxTecnica(m).nom)}">${ico("play")}</button>` : ""}</div>`).join("")}</div>`).join("")}</div></div>`;
  $("#pp-tec").value = PxP.nou.tec;
  for (const k of ["dia", "min", "tec", "nota"]) $("#pp-" + k).oninput = (e) => (PxP.nou[k] = e.target.value);
  $("#pp-nou").onsubmit = async (e) => {
    e.preventDefault();
    const x = { dia: $("#pp-dia").value, min: +$("#pp-min").value, tec: $("#pp-tec").value, nota: $("#pp-nota").value };
    if (!x.dia) return toast("Tria el dia.", "avis");
    if (!(x.min >= 1 && x.min <= 1440)) return toast("Escriu quants minuts has practicat.", "avis");
    PxP.nou = { dia: "", min: x.min, tec: x.tec, nota: "" };
    if (await pxPractica("practica_apunta", x)) toast("Apuntat.", "ok"); else PxP.nou = x;
  };
  if (toca) $("#pp-apunta").onclick = () => { PxP.nou.tec = $("#pp-tec").value = toca.id; $("#pp-nou").scrollIntoView({ block: "center" }); $("#pp-min").focus({ preventScroll: true }); };
  else $("#pp-sets").onclick = () => mostra("sets");
  $$("[data-treu]", $("#pp")).forEach((b) => (b.onclick = async () => {
    const x = D.diari.find((y) => y.id === b.dataset.treu);
    if (await pxPractica("practica_treu", x.id)) toast("Entrada esborrada. <b>Clica aquí per desfer-ho.</b>", "ok", () => pxPractica("practica_apunta", x));
  }));
  $$("[data-grau]").forEach((s) => (s.onchange = () => pxPractica("practica_grau", s.dataset.grau, +s.value)));
  $$("[data-tasca]").forEach((c) => (c.onchange = () => pxPractica("practica_tasca", c.dataset.tasca, c.checked)));
  if (focus && focus.startsWith("pp-") && $("#" + focus)) $("#" + focus).focus({ preventScroll: true });
}
/* A la fitxa d'una mescla: com la portes, i els punts de la llista de l'esquerra */
function pxPintaGraus() {
  const id = PxMe.T.id, on = $("#pm-graus");
  if (!on) return;
  if (!PxP.d) return void pxPractica("practica");
  $$(".px-index [data-mescla]").forEach((b) => { const i = $("i", b); if (i) i.remove(); b.insertAdjacentHTML("afterbegin", pxPunt(b.dataset.mescla)); });
  on.innerHTML = `<h3>Com la portes?</h3><div class="fila">${PX_GRAUS.map((g, i) => `<button class="btn" data-g="${i}" aria-pressed="${pxGrau(id) === i}">${g}</button>`).join("")}<span class="espai"></span><button class="btn" id="pm-apunta">Apuntar una pràctica</button></div>`;
  $$("[data-g]", on).forEach((b) => (b.onclick = () => pxPractica("practica_grau", id, +b.dataset.g)));
  $("#pm-apunta").onclick = () => mostra("practicar", id);
}
