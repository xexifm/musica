/* Musica - punxar_tria.js
   Triar cancons per a un set (Punxar): quant costa posar una canco en un lloc, les alternatives i quina
   mescla toca entre dos temes. Logica pura, sense pantalla: es prova sola (proves/prova_seleccio.js).

   Una canco: {p: fitxer, t: titol, a: artista, g: genere de la teva llista, s: subgenere, f: com es mescla
   ("llati", "quatre" = 4x4, "pop" o ""), e: energia (0 = sense), b: BPM, k: tonalitat, y: any, d: segons,
   x: versio llarga, r: estrelles, c: quina canco es (l'original i els seus remixos, la mateixa)}. Ve de sets.py. */
"use strict";
const PxTria = (() => {
  const NOTES = { c: 0, "b#": 0, "c#": 1, db: 1, d: 2, "d#": 3, eb: 3, e: 4, fb: 4, f: 5, "e#": 5, "f#": 6, gb: 6, g: 7, "g#": 8, ab: 8, a: 9, "a#": 10, bb: 10, b: 11, cb: 11 };

  /* "Am", "A minor", "F#m", "8A", "08A" -> codi Camelot ("" si no s'enten) */
  function camelot(k) {
    k = String(k || "").trim().replace("♯", "#").replace("♭", "b");
    let m = /^0?(\d{1,2})\s*([ABab])$/.exec(k);
    if (m) return +m[1] >= 1 && +m[1] <= 12 ? +m[1] + m[2].toUpperCase() : "";
    m = /^([A-Ga-g][#b]?)\s*(m|min|minor|maj|major|M)?$/.exec(k);
    if (!m) return "";
    const menor = !!m[2] && /^m(in|inor)?$/.test(m[2]), n = NOTES[m[1].toLowerCase()];
    if (n === undefined) return "";
    const major = menor ? (n + 3) % 12 : n;            /* el relatiu major comparteix numero */
    return ((major * 7 + 7) % 12 + 1) + (menor ? "A" : "B");
  }
  /* 0 = igual o vei, 1 = acceptable (+2), 2 = xoca, null = no se sap */
  function distTo(a, b) {
    if (!a || !b) return null;
    const na = parseInt(a), nb = parseInt(b), d = Math.min((na - nb + 12) % 12, (nb - na + 12) % 12), igual = a.slice(-1) === b.slice(-1);
    if (d === 0 || (d === 1 && igual)) return 0;
    return (d === 2 && igual) || d === 1 ? 1 : 2;
  }
  /* Diferencia de tempo en %, comptant tambe el doble i la meitat. {pct, de: 1|2|.5} */
  function difBpm(a, b) {
    if (!a || !b) return null;
    let r = null;
    for (const f of [1, 2, .5]) { const p = (b * f / a - 1) * 100; if (!r || Math.abs(p) < Math.abs(r.pct) - (f === 1 ? 0 : .01)) r = { pct: p, de: f }; }
    return r;
  }
  const sansAcc = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const clauPista = (p) => p.p || sansAcc(p.a + "|" + p.t);
  const clauCanco = (p) => p.c || sansAcc(p.a + "|" + p.t);              // l'original i un remix seu: la mateixa
  const clauSub = (p) => p.g + "/" + p.s;                                // el que es marca als filtres
  const _art = new Map();                                                // (es demana centenars de milers de vegades)
  function artista(p) {
    let a = _art.get(p.a);
    if (a === undefined) _art.set(p.a, (a = sansAcc(p.a).split(/,|&| feat/)[0].trim()));
    return a;
  }

  /* El valor d'una automatitzacio o d'una corba [[t, valor], ...] al punt t */
  function valor(ks, t, def) {
    if (!ks || !ks.length) return def;
    if (t <= ks[0][0]) return ks[0][1];
    for (let i = 1; i < ks.length; i++) {
      if (t <= ks[i][0]) { const [a, va] = ks[i - 1], [b, vb] = ks[i]; return b === a ? vb : va + (vb - va) * (t - a) / (b - a); }
    }
    return ks[ks.length - 1][1];
  }
  const corba = (ks, t) => valor(ks, t, 3);
  function objectiu(F, i, n) {
    const t = n > 1 ? i / (n - 1) : 0, o = { t, e: corba(F.e, t), b: F.bpm ? corba(F.bpm, t) : 0, any: F.anys ? F.anys[0] + (F.anys[1] - F.anys[0]) * t : 0 };
    if (F.gen === 4) o.bloc = Math.min(3, Math.floor(t * 4 - (t === 1 ? .001 : 0)));
    if (F.ganxo) o.paper = i % 3 === 2 ? "nova" : "coneguda";
    return o;
  }
  function atzar(llavor) { let s = llavor >>> 0 || 1; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }

  /* Com de malament hi queda la canco p al lloc i. Com mes baix, millor. */
  function cost(p, F, ob, prev, set, i, ordre, rnd) {
    let c = p.e ? Math.abs(p.e - ob.e) * 2.2 : 2.5;
    if (ob.b) c += p.b ? Math.abs(p.b - ob.b) * .55 : 4;
    if (ob.any) c += p.y ? Math.abs(p.y - ob.any) * .22 : 4;
    if (ob.paper) c += p.r ? (ob.paper === "nova" ? (p.r >= 4 ? 2.5 : 0) : (p.r >= 4 ? -1.2 : 1)) : 0;
    if (ob.bloc !== undefined && ordre.length > 1) c += p.g === ordre[ob.bloc % ordre.length] ? 0 : 7;
    if (prev) {
      const d = difBpm(prev.b, p.b), canviBloc = ob.bloc !== undefined && i && objectiu(F, i - 1, set.n).bloc !== ob.bloc;
      if (d && !canviBloc) { const a = Math.abs(d.pct); c += a <= 3 ? 0 : a <= 6 ? 1.2 : a <= 12 ? 3.5 : 6; if (d.de !== 1) c += 1.5; }
      const to = distTo(camelot(prev.k), camelot(p.k));
      if (to !== null) c += to * (F.to ? 3.2 : .7); else if (F.to) c += 2;
      for (let j = 1; j <= 6 && set[i - j]; j++) if (artista(set[i - j]) === artista(p)) c += 5 / j + 1;
    }
    return c + rnd() * 1.1;
  }
  const passa = (gens) => { const s = new Set(gens); return (p) => !s.size || s.has(clauSub(p)); };
  /* L'ordre dels blocs: els generes marcats o, si hi son tots, els quatre de que tens mes musica */
  function ordreBlocs(pistes, gens) {
    const n = new Map();
    pistes.filter(passa(gens)).forEach((p) => p.e !== 1 && n.set(p.g, (n.get(p.g) || 0) + 1));
    const tots = [...n.keys()];
    return gens.length ? [...new Set(gens.map((g) => tots.find((x) => g.startsWith(x + "/"))).filter(Boolean))] : tots.sort((a, b) => n.get(b) - n.get(a)).slice(0, 4);
  }
  /* gens: subgeneres marcats ([] = tots). fixes: {posicio: canco}. tanca: acabar amb una de +1, que
     nomes pot anar al final (+1 vol dir "per tancar el set", no "fluixa": regla 65). */
  function fesSet(pistes, F, n, { gens = [], fixes = {}, llavor = 1, tanca = true } = {}) {
    const rnd = atzar(llavor), fixades = Object.values(fixes), usades = new Set(fixades.map(clauCanco)), set = [];
    const bones = pistes.filter(passa(gens)), lliures = bones.filter((p) => !usades.has(clauCanco(p)));
    const n1 = lliures.filter((p) => p.e === 1), cos = lliures.filter((p) => p.e !== 1);
    /* si no n'hi ha prou, el set es mes curt pero acaba igualment be */
    const dif = new Set(cos.map(clauCanco));
    n = Math.min(n, dif.size + fixades.length + (tanca && n1.some((p) => !dif.has(clauCanco(p))) && !fixades.some((p) => p.e === 1) ? 1 : 0));
    const al = Array(n).fill(null), ordre = F.gen === 4 ? ordreBlocs(pistes, gens) : [];
    const cues = Object.entries(fixes).map(([i, p]) => [+i, p]).sort((a, b) => (b[1].e === 1) - (a[1].e === 1) || b[0] - a[0]);
    for (const [i, p] of cues) {                        // una de fixada que ja no hi cap, a l'ultim lloc lliure; la +1, l'ultima
      let j = p.e === 1 ? n - 1 : Math.min(i, n - 1);
      while (j >= 0 && al[j]) j--;
      if (j < 0) j = al.findIndex((x) => !x);
      if (j >= 0) al[j] = p;
    }
    set.n = n;
    for (let i = 0; i < n; i++) {
      if (al[i]) { set[i] = al[i]; continue; }
      const ob = objectiu(F, i, n), final = tanca && i === n - 1 && n1.some((p) => !usades.has(clauCanco(p)));
      let mil = null, mc = Infinity;
      for (const p of final ? n1 : cos) {
        if (usades.has(clauCanco(p))) continue;
        const c = cost(final ? { ...p, e: Math.round(ob.e) } : p, F, ob, set[i - 1], set, i, ordre, rnd);
        if (c < mc) { mc = c; mil = p; }
      }
      if (!mil) break;
      usades.add(clauCanco(mil)); set[i] = mil;
    }
    return Array.from(set).filter(Boolean);
  }
  /* Alternatives per a un lloc, de millor a pitjor. A l'ultim lloc, si es tanca amb una de +1, primer aquestes. */
  function alternatives(pistes, F, set, i, gens = [], { tanca = true, quantes = 6 } = {}) {
    const us = new Set(set.filter((x, j) => x && j !== i).map(clauCanco)), jo = set[i] && clauPista(set[i]), n = Math.max(set.length, i + 1);
    const ob = objectiu(F, i, n), s = set.slice(), seg = set[i + 1], ordre = F.gen === 4 ? ordreBlocs(pistes, gens) : [], ultim = i === n - 1;
    const va = passa(gens);
    s.n = n;
    const punts = (p) => {
      let c = cost(p.e === 1 ? { ...p, e: Math.round(ob.e) } : p, F, ob, set[i - 1], s, i, ordre, () => 0);
      const d = seg && difBpm(p.b, seg.b);
      if (d) c += Math.min(4, Math.abs(d.pct) * .3);
      return c;
    };
    const les = (una) => {
      const vistes = new Set();
      return pistes.filter((p) => (p.e === 1) === una && clauPista(p) !== jo && !us.has(clauCanco(p)) && va(p))
        .map((p) => [punts(p), p]).sort((x, y) => x[0] - y[0]).map((x) => x[1])
        .filter((p) => !vistes.has(clauCanco(p)) && vistes.add(clauCanco(p)));
    };
    return [...(ultim && tanca ? les(true) : []), ...les(false)].slice(0, quantes);
  }
  /* Les formes d'un sol genere: aquell de que tens mes temes, i els que mes s'hi assemblen si no n'hi ha prou */
  function unGenere(pistes, generes, n) {
    const subs = new Map(), quants = new Map(), meus = generes.filter((g) => g.propi);
    pistes.forEach((p) => { if (p.e === 1) return; quants.set(p.g, (quants.get(p.g) || 0) + 1); (subs.get(p.g) || subs.set(p.g, new Set()).get(p.g)).add(clauSub(p)); });
    const top = meus.filter((g) => quants.get(g.nom)).sort((a, b) => quants.get(b.nom) - quants.get(a.nom))[0];
    if (!top) return [];
    const out = []; let tinc = 0;
    for (const g of [top.nom, ...top.veins]) { if (tinc >= n * 1.5) break; if (!quants.get(g)) continue; out.push(...subs.get(g)); tinc += quants.get(g); }
    return out;
  }

  /* Quina mescla toca entre dues cancons, i per que */
  function enllac(a, b) {
    const d = difBpm(a.b, b.b), q = a.f === "quatre" && b.f === "quatre", to = distTo(camelot(a.k), camelot(b.k));
    const txt = d ? Math.abs(d.pct) < .05 ? "Mateix tempo" : (d.pct >= 0 ? "+" : "−") + Math.abs(d.pct).toFixed(1).replace(".", ",") + " %" : "";
    if (!d) return { id: q ? "greus" : "tall", per: q ? "Tots dos porten bombo i baix" : "Hi ha veu de seguida: millor net", txt };
    const p = Math.abs(d.pct);
    if (d.de !== 1 && p <= 6) return { id: "tall", per: "Un va al doble de tempo que l'altre: talla a l'1", txt };
    if (p > 16) return { id: "eco", per: "Salt de tempo massa gran per mesclar", txt };
    if (p > 6) return { id: a.f === "llati" || b.f === "llati" ? "smart" : "eco", per: "Massa diferència de tempo per a una mescla llarga", txt };
    if (q && a.x && b.x) return { id: to === 0 ? "harmonica" : "llarga", per: to === 0 ? "Dues Extended i tonalitats veïnes" : "Dues Extended: tens intro i final", txt };
    if (q) return { id: "greus", per: to === 2 ? "Curta: les tonalitats xoquen" : "Tots dos porten bombo i baix", txt };
    if (b.f === "quatre" && a.f === "pop") return { id: "bateria", per: "Base nova sota un tema conegut", txt };
    if (a.f === "llati" && b.f === "llati") return { id: "tall", per: "Ritme llatí i veu als dos costats: ràpid i net", txt };
    return { id: "salt", per: "Fes caure la tornada a l'1", txt };
  }
  /* Les cancons d'exemple dels dibuixos de Triar cancons, amb la mateixa forma que les teves */
  const exemple = (dades) => dades.map(([t, a, g, e, b, k, y]) => ({ t, a, g: g === "Tech House" ? "House" : g === "Reggaeton Llatí" ? "Llatí" : g, s: g, e, b, k, y, d: 0, x: 0, r: 0, p: "",
    f: /llat/i.test(g) ? "llati" : /house|disco/i.test(g) ? "quatre" : /pop/i.test(g) ? "pop" : "" }));
  return { camelot, distTo, difBpm, sansAcc, clauPista, clauCanco, clauSub, valor, corba, objectiu, fesSet, alternatives, unGenere, enllac, exemple };
})();
if (typeof module !== "undefined") module.exports = PxTria;
