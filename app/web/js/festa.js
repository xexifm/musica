/* Musica - festa.js
   Mode festa: una llista d'Spotify compartida on la gent afegeix cancons
   durant la sessio; el programa les baixa soles i les posa al rekordbox.xml. */
"use strict";

// estat de cada peticio -> el xip d'estat de sempre (estatXip a base.js)
const ESTAT_PETICIO = {
  pendent: ["en_cua", "a la cua"], baixant: ["corrent", "baixant…"], llesta: ["fet", "llesta"],
  ja_la_tens: ["fet", "ja la tenies"], no_trobada: ["error", "no surt"],
};

VISTES.festa = async () => {
  vista().innerHTML = capEina("Mode festa", "Una llista d'Spotify compartida on la gent hi afegeix cançons durant la sessió. El programa les baixa soles (sense mirar la qualitat ni demanar res) i les deixa al rekordbox.xml amb el gènere «" + h(S.ini.config.festa.genere || "Automatic") + "».", "festa") +
    `<div id="fs-cont"><div class="buit-gran"><div class="vinil gira"><span></span></div>Un moment...</div></div>`;
  S.festaVistes = S.festaVistes || new Set();
  await pintaFesta(true);
  clearInterval(S._festa);
  S._festa = setInterval(() => { if (S.vista === "festa") pintaFesta(false); else clearInterval(S._festa); }, 2000);
};

async function pintaFesta(primer) {
  const e = await api().festa_estat();
  if (S.vista !== "festa") return;
  if (e && e.en_marxa) return pintaFestaEnMarxa(e, primer);
  if (!primer && S._festaPintada === "repos") return;    // no repintis el formulari mentre el fas servir
  S._festaPintada = "repos";
  if (!S.llistes) {
    const r = await feina("llistes");
    if (teResultat(r)) { S.llistes = r.resultat.llistes; S.seleccio = new Set(r.resultat.seleccionades); S.preferides = new Set(r.resultat.preferides || []); }
  }
  const cfg = S.ini.config.festa;
  const avui = new Date().toISOString().slice(0, 10);
  const llistes = (S.llistes || []).filter((l) => !l.liked);
  const triada = cfg.llista || (e && e.llista) || "";
  const potContinuar = e && e.data && e.data.startsWith(avui) && e.llista === triada && e.peticions.length;
  $("#fs-cont").innerHTML = `
    <div class="reixa c2">
      <div class="targeta"><h2>Començar</h2>
        <div class="formulari">
          <span class="etiq">Llista de la festa</span>
          <select id="fs-llista"><option value="">Tria la llista...</option>${llistes.map((l) => `<option value="${h(l.id)}" ${l.id === triada ? "selected" : ""}>${h(l.nom)}${l.meva ? "" : " (de " + h(l.propietari || "algú altre") + ")"}</option>`).join("")}</select>
          <span class="ajuda">Ha de ser una llista <b>teva</b>, col·laborativa (a Spotify: «Convida col·laboradors»). Si és d'una altra persona, Spotify no deixa llegir-la bé.</span>
          <span class="etiq">Les noves van a</span><span class="mono petit">${h(S.ini.noms.coleccio)}\\${h(cfg.subcarpeta || "Festa")}\\${avui}</span>
          <span class="etiq">Qualitat</span><span class="suau">prefereix 320 kbps, accepta des de ${h(cfg.kbps_minim)} kbps (sense mirar kHz)</span>
          <span class="etiq">Mira la llista cada</span><span class="suau">${h(cfg.interval)} segons</span>
        </div>
        <div class="fila mt2">${potContinuar ? `<button class="btn prim gran" id="fs-continua">${ico("play")}Continuar la festa d'avui (${e.peticions.length} peticions)</button><button class="btn" id="fs-nova">Començar-ne una de nova</button>` : `<button class="btn prim gran" id="fs-nova">${ico("festa")}Començar la festa</button>`}</div>
        <p class="apagat petit mt">Mentre la festa està en marxa, la resta de baixades esperen (Soulseek només deixa una connexió per usuari). Deixa el programa obert.</p></div>
      <div class="targeta"><h2>Com funciona</h2><ol class="passos">
        <li><div><b>Abans:</b> a Spotify, fes una llista i activa «Convida col·laboradors». Passa l'enllaç (o el codi QR) a la gent. Necessiten compte d'Spotify.</div></li>
        <li><div><b>A rekordbox (un sol cop):</b> crea una <b>llista intel·ligent</b> amb la regla <i>Gènere és «${h(cfg.genere || "Automatic")}»</i> i activa l'anàlisi automàtica en importar.</div></li>
        <li><div><b>Durant la festa:</b> les peticions es baixen soles (d'1 a 5 minuts cadascuna; alguna no sortirà). Quan n'hi ha de noves, al rekordbox: <b>rekordbox xml › Musica › Festes › Festa ${avui}</b> › clic dret › <b>Importar</b>. S'analitzen soles i surten a la llista intel·ligent.</div></li>
        <li><div><b>Després:</b> les de la festa són a la seva carpeta. Les pots repassar (Qualitat, Dades d'Spotify) i quedar-te-les, o esborrar la carpeta.</div></li></ol></div>
    </div>
    ${e && e.peticions.length ? `<div class="targeta mt"><div class="fila mb"><h2 style="margin:0">Última festa: ${h(e.data)} · ${h(e.nom || "")}</h2><span class="espai"></span><button class="btn" data-mostra='${q(e.carpeta)}'>${ico("carpeta")}Obrir la carpeta</button></div>${taulaPeticions(e)}</div>` : ""}`;
  const comenca = async (nova) => {
    const id = $("#fs-llista").value;
    if (!id) return toast("Tria la llista de la festa.", "avis");
    const l = llistes.find((x) => x.id === id);
    S._festaPintada = null;
    feina("festa", { llista: id, nom: l ? l.nom : "", nova, _titol: "Mode festa" });
    await dorm(800);
    pintaFesta(true);
  };
  if ($("#fs-continua")) $("#fs-continua").onclick = () => comenca(false);
  $("#fs-nova").onclick = () => comenca(!!potContinuar);
}

function taulaPeticions(e) {
  return `<table class="taula fixa"><colgroup><col><col style="width:130px"><col style="width:110px"><col style="width:150px"></colgroup><tbody>${e.peticions.map((p) => {
    const [cls, txt] = ESTAT_PETICIO[p.estat] || ["", p.estat];
    return `<tr><td>${canco(p)}</td><td>${estatXip(cls, txt)}${p.estat === "no_trobada" ? `<div class="apagat petit">${p.intents} intents</div>` : ""}</td>
      <td class="num apagat">${haFet(p.llesta || p.quan)}</td><td class="acc">${p.path ? botonsFitxer(p.path, { track: p }) : botoSpotify(p)}</td></tr>`;
  }).join("")}</tbody></table>`;
}

function pintaFestaEnMarxa(e, primer) {
  // avisa de les noves que ja son llestes
  const llestes = e.peticions.filter((p) => p.estat === "llesta");
  if (S._festaPintada === "marxa") llestes.filter((p) => !S.festaVistes.has(p.clau)).forEach((p) => toast(`${ico("festa")} <b>Ja tens:</b> ${h(p.title)}<br><small>${h((p.artists || []).join(", "))}</small>`, "ok"));
  llestes.forEach((p) => S.festaVistes.add(p.clau));
  const n = {}; e.peticions.forEach((p) => (n[p.estat] = (n[p.estat] || 0) + 1));
  const queda = e.propera ? Math.max(0, Math.round(e.propera - Date.now() / 1000)) : null;
  const scroll = vista().scrollTop;
  $("#fs-cont").innerHTML = `
    <div class="targeta festa-viva"><div class="fila"><div class="vinil gira" style="width:52px;height:52px"><span></span></div>
      <div><h2 style="margin:0">Festa en marxa · ${h(e.nom || "")}</h2><div class="suau petit">${h(e.data)} · ${n.baixant ? "baixant una petició..." : queda != null ? `torno a mirar la llista d'aquí a ${queda} s` : "mirant la llista..."}</div></div>
      <span class="espai"></span><button class="btn" data-mostra='${q(e.carpeta)}'>${ico("carpeta")}Carpeta</button><button class="btn perill" id="fs-atura">Aturar la festa</button></div>
      <div class="xifres-festa mt">${[["Peticions", e.peticions.length, ""], ["Llestes", (n.llesta || 0), "ok"], ["Ja les tenies", n.ja_la_tens || 0, "ok"], ["A la cua", (n.pendent || 0) + (n.baixant || 0), "lila"], ["No surten", n.no_trobada || 0, "err"]].map(([t, v, c]) => `<div class="xifra-festa ${c}"><b>${num(v)}</b><small>${t}</small></div>`).join("")}</div></div>
    <div class="targeta mt"><h2>Peticions</h2>${e.peticions.length ? taulaPeticions(e) : `<p class="suau">Encara no hi ha cap cançó a la llista. Quan algú n'afegeixi, sortirà aquí en uns segons.</p>`}</div>`;
  vista().scrollTop = scroll;
  S._festaPintada = "marxa";
  $("#fs-atura").onclick = async () => {
    if (!(await confirma("Aturar la festa", "Deixaré de mirar la llista. El que ja s'ha baixat es queda a la carpeta de la festa i al rekordbox.xml.", "Aturar"))) return;
    await api().atura(e.feina_id);
    S._festaPintada = null;
    await dorm(1200);
    pintaFesta(true);
  };
}
