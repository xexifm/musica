/* Musica - festa.js
   Mode festa: una llista d'Spotify compartida on la gent afegeix cancons
   durant la sessio; el programa les baixa soles i les posa al rekordbox.xml. */
"use strict";

const ESTAT_PETICIO = {
  pendent: ["avis", "a la cua"], baixant: ["lila", "baixant..."], llesta: ["ok", "llesta"],
  ja_la_tens: ["ok", "ja la tenies"], no_trobada: ["err", "no surt"], treta: ["", "treta"],
};
// (no l'UTC: passada la mitjanit deia el dia d'abans)
const avuiLocal = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };

VISTES.festa = async () => {
  vista().innerHTML = capEina("Mode festa", "Una llista d'Spotify compartida on la gent hi afegeix cançons durant la sessió. El programa les baixa soles (sense mirar els kHz ni demanar res) i les deixa al rekordbox.xml amb el gènere «" + h(S.ini.config.festa.genere || "Automatic") + "».", "festa") +
    `<div id="fs-cont"><div class="targeta buit-gran"><div class="vinil gira"><span></span></div>Un moment...</div></div>`;
  S.festaVistes = S.festaVistes || new Set();
  await pintaFesta(true);
  clearInterval(S._festa);
  S._festa = setInterval(() => { if (S.vista === "festa") pintaFesta(false); else clearInterval(S._festa); }, 2000);
};

async function pintaFesta(primer) {
  const e = await api().festa_estat();
  if (S.vista !== "festa") return;
  if (e && e.en_marxa) return pintaFestaEnMarxa(e, primer);
  if (e && e.cua) return pintaFestaEnCua(e);
  if (!primer && S._festaPintada === "repos") return;    // no repintis el formulari mentre el fas servir
  S._festaPintada = "repos";
  if (!S.llistes) {
    const r = await feina("llistes");
    if (teResultat(r)) { S.llistes = r.resultat.llistes; S.seleccio = new Set(r.resultat.seleccionades); S.preferides = new Set(r.resultat.preferides || []); }
  }
  const cfg = S.ini.config.festa;
  const avui = avuiLocal();
  const llistes = (S.llistes || []).filter((l) => !l.liked);
  const triada = cfg.llista || (e && e.llista) || "";
  const potContinuar = e && e.continuable;
  $("#fs-cont").innerHTML = `
    <div class="reixa c2">
      <div class="targeta"><h2>Començar</h2>
        <div class="formulari">
          <span class="etiq">Llista de la festa</span>
          <select id="fs-llista"><option value="">Tria la llista...</option>${llistes.map((l) => `<option value="${h(l.id)}" ${l.id === triada ? "selected" : ""}>${h(l.nom)}${l.meva ? "" : " (de " + h(l.propietari || "algú altre") + ")"}</option>`).join("")}</select>
          <span class="ajuda">Ha de ser una llista <b>teva</b>, col·laborativa (a Spotify: «Convida col·laboradors»). Si és d'una altra persona, Spotify només en deixa llegir les 100 primeres.</span>
          <span class="etiq">Les noves van a</span><span class="mono petit">${h(S.ini.noms.coleccio)}\\${h(cfg.subcarpeta || "Festa")}\\${avui}</span>
          <span class="etiq">Qualitat</span><span class="suau">prefereix 320 kbps, accepta des de ${h(cfg.kbps_minim)} kbps (sense mirar kHz)</span>
          <span class="etiq">Mira la llista cada</span><span class="suau">${h(cfg.interval)} segons</span>
        </div>
        <div class="fila mt2">${potContinuar ? `<button class="btn prim gran" id="fs-continua">${ico("play")}Continuar «${h(e.nom || e.data)}» (${e.peticions.length} peticions)</button><button class="btn" id="fs-nova">Començar-ne una de nova</button>` : `<button class="btn prim gran" id="fs-nova">${ico("festa")}Començar la festa</button>`}</div>
        <p class="apagat petit mt">Mentre la festa està en marxa, la resta de baixades esperen (Soulseek només deixa una connexió per usuari). Deixa el programa obert.</p></div>
      <div class="targeta"><h2>Com funciona</h2><ol class="passos">
        <li><div><b>Abans:</b> a Spotify, fes una llista i activa «Convida col·laboradors». Passa l'enllaç (o el codi QR) a la gent. Necessiten compte d'Spotify.</div></li>
        <li><div><b>A rekordbox (un sol cop):</b> crea una <b>llista intel·ligent</b> amb la regla <i>Gènere és «${h(cfg.genere || "Automatic")}»</i> i activa l'anàlisi automàtica en importar.</div></li>
        <li><div><b>Durant la festa:</b> les peticions es baixen soles, unes quantes alhora (d'1 a 5 minuts; alguna no sortirà). Quan n'hi ha de noves, al rekordbox: <b>rekordbox xml › Musica › Festes › Festa ${avui}</b> › clic dret › <b>Importar</b>. S'analitzen soles i surten a la llista intel·ligent.</div></li>
        <li><div><b>Després:</b> les de la festa són a la seva carpeta. Marca aquí sota (<i>Quines et quedes?</i>) les que et vulguis quedar i clica <b>Passar a la col·lecció</b>; la resta, les pots esborrar amb la carpeta.</div></li></ol></div>
    </div>
    <div id="fs-passar"></div><div id="fs-ultima"></div>`;
  pintaUltimaFesta(e);
  carregaPassar(e);
  const comenca = async (nova) => {
    const id = $("#fs-llista").value;
    if (!id) return toast("Tria la llista de la festa.", "avis");
    const l = llistes.find((x) => x.id === id);
    S._festaPintada = null;
    feina("festa", { llista: id, nom: l ? l.nom : "", nova, _titol: "Mode festa" });
    await dorm(800);
    pintaFesta(true);
  };
  if ($("#fs-continua")) $("#fs-continua").onclick = () => { $("#fs-llista").value = e.llista; comenca(false); };
  $("#fs-nova").onclick = () => comenca(!!potContinuar);
}

// les peticions de l'ultima festa (les que encara es poden passar surten a l'altra taula)
function pintaUltimaFesta(e) {
  const hi = new Set((S.festaPassar ? S.festaPassar.cancons : []).map((x) => x.path));
  const peticions = e ? e.peticions.filter((p) => !(p.estat === "llesta" && hi.has(p.path))) : [];
  $("#fs-ultima").innerHTML = peticions.length ? `<div class="targeta mt"><div class="fila mb"><h2 style="margin:0">${hi.size ? "Altres peticions de l'última festa" : "Última festa"}: ${h(e.data)} · ${h(e.nom || "")}</h2><span class="espai"></span><button class="btn" data-mostra='${q(e.carpeta)}'>${ico("carpeta")}Obrir la carpeta</button></div>${taulaPeticions({ ...e, peticions })}</div>` : "";
  lligaPeticions();
}

/* DESPRES DE LA FESTA: quines et quedes. Les bones van a 1 Noves tal com son i, de les altres
   (menys kbps, o tallades), se'n busca una de bona com en una baixada normal. */
async function carregaPassar(e) {
  if (S.festaPassar) pintaPassar();
  const r = await feina("festa_fitxers");
  if (!teResultat(r) || S.vista !== "festa" || !$("#fs-passar")) return;
  S.festaPassar = r.resultat;
  S.passarTriades = new Set([...(S.passarTriades || [])].filter((p) => S.festaPassar.cancons.some((x) => x.path === p && !x.tens)));
  pintaPassar();
  pintaUltimaFesta(e);
}
function pintaPassar() {
  const P = S.festaPassar, c = $("#fs-passar");
  if (!c) return;
  if (!P.cancons.length) { c.innerHTML = ""; return; }
  const T = S.passarTriades = S.passarTriades || new Set();
  c.innerHTML = `<div class="targeta mt"><div class="fila"><h2 style="margin:0">Quines et quedes? <span class="sec-n">${num(P.cancons.length)}</span></h2><span class="espai"></span>${botonsMarca("passar")}</div>
      <p class="suau petit">Durant la festa es baixen de pressa, sense mirar-ne bé la qualitat. De les que marquis, les bones van a <b>${h(S.ini.noms.noves)}</b> tal com són i, de les altres, en busco una de millor.</p>
      <table class="taula"><thead><tr><th></th><th>Cançó</th><th>Festa</th><th class="num">kbps</th><th>kHz</th><th></th></tr></thead><tbody>
      ${P.cancons.map((x) => `<tr><td style="width:34px"><input type="checkbox" data-p="${h(x.path)}" ${T.has(x.path) ? "checked" : ""} ${x.tens ? "disabled" : ""}></td>
        <td>${canco({ title: x.titol, artists: [x.artista] }, x.tens ? ` <span class="etiqueta ok" title="${h(x.tens)}">ja la tens</span>` : "")}</td><td class="suau petit" style="white-space:nowrap">${h(x.festa)}</td>
        <td class="num" ${x.br && x.br < P.kbps - 5 ? `style="color:var(--err)"` : ""}>${x.br || ""}</td><td>${khzBarra(x.khz, P.minim, x.path)}</td>
        <td class="acc">${botonsFitxer(x.path, { track: { artista: x.artista, titol: x.titol } })}</td></tr>`).join("")}</tbody></table>
    <div class="barra-accio estatica"><span class="suau"><b style="color:var(--text)" id="fs-n">${T.size}</b> marcades</span><span class="espai"></span>
      <button class="btn prim gran" id="fs-passa">${ico("moure")}Passar a la col·lecció</button></div></div>`;
  lligaMarca("passar", () => P.cancons.filter((x) => !x.tens).map((x) => x.path), T, pintaPassar);
  $$("input[data-p]", c).forEach((x) => (x.onchange = () => { x.checked ? T.add(x.dataset.p) : T.delete(x.dataset.p); $("#fs-n").textContent = T.size; }));
  $("#fs-passa").onclick = async () => {
    const paths = P.cancons.filter((x) => T.has(x.path)).map((x) => x.path);
    if (!paths.length) return toast("Marca les cançons que et vols quedar.", "avis");
    if (!(await confirma("Passar a la col·lecció", `${paths.length === 1 ? "Aquesta cançó anirà" : `Aquestes ${paths.length} cançons aniran`} a ${h(S.ini.noms.noves)}, per posar-hi gènere i energia com a les altres. Si alguna no té prou qualitat, en busco una de bona i la de la festa va a la paperera; si no en trobo cap, es queda on és.<br><br>Al rekordbox, a la llista de la festa hi sortiran com a fitxers que falten: ja les en pots treure.`, "Passar-les"))) return;
    deixaAnar(paths);
    T.clear(); S.festaPassar = null;
    mostra("activitat");
    const r = await feina("festa_passa", { paths, _titol: `Passant ${paths.length === 1 ? "una cançó" : paths.length + " cançons"} de la festa a la col·lecció` });
    if (!teResultat(r)) return;
    S.tauler = null; S.comparacio = null; S.nov = null; S.moure = null;
    const n = (r.resultat.passades || []).length + (r.resultat.fets || []).length, t = (r.resultat.per_triar || []).length, no = (r.resultat.fallats || []).length;
    avisFet(`${n} ${n === 1 ? "cançó" : "cançons"} de la festa a ${h(S.ini.noms.noves)}.${t ? ` ${t} per triar.` : ""}${no ? ` ${no} es ${no === 1 ? "queda" : "queden"} a la carpeta de la festa: no n'he trobat cap de millor.` : ""}`);
  };
}

// una altra feina fa servir Soulseek: abans la festa quedava a la cua i la pantalla no en deia res
function pintaFestaEnCua(e) {
  const clau = "cua:" + e.cua.davant;
  if (S._festaPintada === clau) return;
  S._festaPintada = clau;
  $("#fs-cont").innerHTML = `<div class="targeta"><h2>La festa començarà quan acabi «${h(e.cua.davant || "la feina d'ara")}»</h2>
    <p class="suau">Soulseek només deixa una connexió per usuari. Si la pauses, després podràs reprendre-la on era.</p>
    <div class="fila mt2">${e.cua.davant_id ? `<button class="btn prim gran" id="fs-ara">${ico("festa")}Pausar-la i començar la festa</button>` : ""}<button class="btn" id="fs-treu">Cancel·lar la festa</button></div></div>`;
  if ($("#fs-ara")) $("#fs-ara").onclick = async () => { $("#fs-ara").disabled = true; await api().reprendre(e.cua.id); await api().pausa(e.cua.davant_id); };
  $("#fs-treu").onclick = async () => { await api().elimina(e.cua.id); S._festaPintada = null; pintaFesta(true); };
}

function taulaPeticions(e) {
  return `<table class="taula fixa"><colgroup><col><col style="width:130px"><col style="width:110px"><col style="width:215px"></colgroup><tbody>${e.peticions.map((p) => {
    const [cls, txt] = ESTAT_PETICIO[p.estat] || ["", p.estat];
    return `<tr><td>${canco(p)}</td><td><span class="etiqueta ${cls}">${p.passada ? "passada" : txt}</span>${p.estat === "no_trobada" ? `<div class="apagat petit">${p.intents === 1 ? "1 intent" : p.intents + " intents"}</div>` : ""}${p.motiu || p.avis ? `<div class="apagat petit">${h(p.motiu || p.avis)}</div>` : ""}</td>
      <td class="num apagat">${haFet(p.llesta || p.quan)}</td><td class="acc">${p.path ? botonsFitxer(p.path, { track: p }) : botoSpotify(p) + botonsPeticio(p)}</td></tr>`;
  }).join("")}</tbody></table>`;
}

const botonsPeticio = (p) =>
  (["no_trobada", "treta"].includes(p.estat) ? `<button class="ico" data-peticio="${h(p.clau)}" data-que="torna" title="Tornar-la a buscar ara">${ico("refresca")}</button>` : "") +
  (["no_trobada", "pendent"].includes(p.estat) ? `<button class="ico" data-peticio="${h(p.clau)}" data-que="treu" title="Treure-la: no la vull a la festa">${ico("x")}</button>` : "");
function lligaPeticions() {
  $$("[data-peticio]").forEach((b) => (b.onclick = async () => {
    b.disabled = true;
    await api().festa_ordre(b.dataset.peticio, b.dataset.que);
    S._festaHtml = null;
    const e = await api().festa_estat();
    if (!e || !e.en_marxa) pintaFesta(true);
    else toast(b.dataset.que === "torna" ? "La torno a buscar." : "Treta de la festa.", "ok");
  }));
}

function pintaFestaEnMarxa(e, primer) {
  // avisa de les noves que ja son llestes
  const llestes = e.peticions.filter((p) => p.estat === "llesta");
  if (S._festaPintada === "marxa") llestes.filter((p) => !S.festaVistes.has(p.clau)).forEach((p) => toast(`${ico("festa")} <b>Ja tens:</b> ${h(p.title)}<br><small>${h((p.artists || []).join(", "))}</small>`, "ok"));
  llestes.forEach((p) => S.festaVistes.add(p.clau));
  const n = {}; e.peticions.forEach((p) => (n[p.estat] = (n[p.estat] || 0) + 1));
  const queda = e.propera ? Math.max(0, Math.round(e.propera - Date.now() / 1000)) : null;
  const que = n.baixant ? `baixant ${n.baixant === 1 ? "una petició" : n.baixant + " peticions"}...` : queda != null ? `torno a mirar la llista d'aquí a ${queda} s` : "mirant la llista...";
  // nomes es repinta si ha canviat alguna cosa (abans, cada 2 s: els botons es perdien sota el ratoli)
  const nou = JSON.stringify([e.nom, e.avis, e.avis_ss, e.peticions.map((p) => [p.clau, p.estat, p.intents, p.motiu]), Math.floor(Date.now() / 60000)]);
  if (!primer && S._festaPintada === "marxa" && S._festaHtml === nou && $("#fs-que")) { $("#fs-que").textContent = que; return; }
  S._festaHtml = nou;
  const scroll = vista().scrollTop;
  $("#fs-cont").innerHTML = `
    ${[e.avis_ss, e.avis].filter(Boolean).map((t) => `<div class="targeta mb"><span class="etiqueta avis">atenció</span> ${h(t)}</div>`).join("")}
    <div class="targeta festa-viva"><div class="fila"><div class="vinil gira" style="width:52px;height:52px"><span></span></div>
      <div><h2 style="margin:0">Festa en marxa · ${h(e.nom || "")}</h2><div class="suau petit">${h(e.data)} · <span id="fs-que">${que}</span></div></div>
      <span class="espai"></span><button class="btn" data-mostra='${q(e.carpeta)}'>${ico("carpeta")}Carpeta</button><button class="btn perill" id="fs-atura">Aturar la festa</button></div>
      <div class="xifres-festa mt">${[["Peticions", e.peticions.length - (n.treta || 0), ""], ["Llestes", (n.llesta || 0), "ok"], ["Ja les tenies", n.ja_la_tens || 0, "ok"], ["A la cua", (n.pendent || 0) + (n.baixant || 0), "lila"], ["No surten", n.no_trobada || 0, "err"]].map(([t, v, c]) => `<div class="xifra-festa ${c}"><b>${num(v)}</b><small>${t}</small></div>`).join("")}</div></div>
    <div class="targeta mt"><h2>Peticions</h2>${e.peticions.length ? taulaPeticions(e) : `<p class="suau">Encara no hi ha cap cançó a la llista. Quan algú n'afegeixi, sortirà aquí en uns segons.</p>`}</div>`;
  vista().scrollTop = scroll;
  S._festaPintada = "marxa";
  lligaPeticions();
  $("#fs-atura").onclick = async () => {
    if (!(await confirma("Aturar la festa", "Deixaré de mirar la llista. El que ja s'ha baixat es queda a la carpeta de la festa i al rekordbox.xml.", "Aturar"))) return;
    await api().atura(e.feina_id);
    S._festaPintada = null;
    await dorm(1200);
    pintaFesta(true);
  };
}
