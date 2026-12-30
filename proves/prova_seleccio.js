// Punxar: la part sense pantalla (punxar_dades.js i punxar_tria.js).   node proves/prova_seleccio.js
// (la corre tambe el pytest: proves/test_punxar.py)
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
const JS = path.join(__dirname, "..", "app", "web", "js");
const src = ["punxar_dades.js", "punxar_tria.js", "punxar_motor.js"].map((f) => path.join(JS, f)).filter(fs.existsSync).map((f) => fs.readFileSync(f, "utf8")).join("\n");
const o = vm.runInNewContext("(()=>{const window={};const module=undefined;" + src +
  ";return {...PxDades,...PxTria,PxMotor: typeof PxMotor === 'undefined' ? null : PxMotor}})()", { console, performance, Math });

const esperat = { Am: "8A", C: "8B", Em: "9A", "F#m": "11A", Abm: "1A", "G#m": "1A", B: "1B", Bbm: "3A", Db: "3B", Dm: "7A", F: "7B", "8A": "8A", "08A": "8A", "A minor": "8A", xyz: "" };
for (const k in esperat) assert.strictEqual(o.camelot(k), esperat[k], k);
assert.strictEqual(o.distTo("8A", "9A"), 0); assert.strictEqual(o.distTo("8A", "8B"), 0); assert.strictEqual(o.distTo("8A", "2A"), 2); assert.strictEqual(o.distTo("8A", ""), null);
assert.strictEqual(o.difBpm(90, 180).de, .5);

const ids = new Set(o.TECNIQUES.map((t) => t.id));
if (o.PxMotor) for (const T of o.TECNIQUES) {
  for (const d of "ab") for (const k of "fhlmxe") for (const [b] of T[d][k] || []) assert(b <= T.beats, T.id);
  let dos = 0; for (let t = 0; t < T.beats; t++) if (o.PxMotor.nivells(T, "a", t).l > .5 && o.PxMotor.nivells(T, "b", t).l > .5) dos++;
  assert.strictEqual(dos, 0, T.id + ": dos baixos alhora");
}
for (const F of o.FORMES) for (const m of F.mescles) assert(ids.has(m), F.id + " -> " + m);
for (const w of o.PLA) for (const i of w.i) if (i[2]) assert(ids.has(i[2]), i[0]);

const P = o.exemple(o.EXEMPLE), forma = (id) => o.FORMES.find((f) => f.id === id);
const be = (s, n, que) => {
  assert.strictEqual(s.length, n, que);
  assert.strictEqual(new Set(s.map(o.clauCanco)).size, n, que + ": temes repetits");
  assert(s.slice(0, -1).every((p) => p.e !== 1), que + ": una de +1 abans del final");
};
for (const F of o.FORMES) for (let llavor = 1; llavor < 6; llavor++) {
  const s = o.fesSet(P, F, 14, { llavor });
  be(s, 14, F.id);
  assert.strictEqual(s[13].e, 1, F.id + ": ha de tancar amb la de +1");
  for (let i = 1; i < 14; i++) assert(ids.has(o.enllac(s[i - 1], s[i]).id));
}
assert(o.fesSet(P, forma("arc"), 14, { tanca: false }).every((p) => p.e !== 1), "sense tancar no hi ha cap +1");

// una col·leccio com la teva: cada canco amb el seu remix al costat, sense BPM ni tonalitat
const gen = [["House", "Tech House", "quatre"], ["House", "Deep House", "quatre"], ["Llatí", "Reggaeton Llatí", "llati"], ["Disco", "Disco", "quatre"], ["Pop", "Pop", "pop"], ["Català", "Català", ""]];
const G = Array.from({ length: 3000 }, (_, i) => { const [g, s, f] = gen[(i >> 1) % 6]; return { p: "C:\\m\\" + i + ".mp3", t: "T" + (i >> 1) + (i % 2 ? " (REMIX X)" : ""), a: "Artista " + (i % 211), c: "c" + (i >> 1), g, s, f, e: 1 + i % 5, y: 1970 + i % 55, b: 0, k: "", d: 200, x: i % 3 === 0 ? 1 : 0, r: 0 }; });
const generes = ["House", "Llatí", "Disco", "Pop", "Català"].map((nom, i, l) => ({ nom, propi: true, veins: l.filter((x) => x !== nom) })).concat([{ nom: "Fora", propi: false, veins: [] }]);
for (const F of o.FORMES) {
  const t0 = performance.now(), s = o.fesSet(G, F, 60, { llavor: 3 }), ms = performance.now() - t0;
  be(s, 60, F.id + " amb 3.000");
  assert(ms < 4000, F.id + ": massa lent, " + ms);
  const err = s.slice(0, 59).reduce((x, p, i) => x + Math.abs(p.e - o.objectiu(F, i, 60).e), 0) / 59;
  assert(err < 1.2, F.id + ": sense BPM ha de seguir igualment l'energia (" + err + ")");
}
{ // blocs: quatre generes diferents, cadascun junt
  const s = o.fesSet(G, forma("blocs"), 21, {}), b = s.slice(0, 20).map((p) => p.g).filter((g, i, l) => g !== l[i - 1]);
  assert.strictEqual(b.length, 4, b.join()); assert.strictEqual(new Set(b).size, 4);
}
{ // filtres: nomes els subgeneres marcats; si no n'hi ha prou, mes curt pero sense fallar
  assert(o.fesSet(G, forma("arc"), 20, { gens: ["House/Deep House"] }).every((p) => p.s === "Deep House"));
  be(o.fesSet(G.slice(0, 40), forma("arc"), 60, {}), new Set(G.slice(0, 40).filter((p) => p.e !== 1).map(o.clauCanco)).size, "poques cançons");
  assert.strictEqual(o.fesSet([], forma("arc"), 20, {}).length, 0);
}
{ // un sol genere: el de que en tens mes, amb els veins nomes si cal
  assert.deepStrictEqual([...o.unGenere(G, generes, 20)].sort(), ["House/Deep House", "House/Tech House"]);
  assert(o.unGenere(G.slice(0, 24), generes, 20).length > 2);
  assert.strictEqual(o.unGenere([], generes, 20).length, 0);
}
{ // fixades: al seu lloc; si el set es fa curt, hi caben igualment; una +1 fixada, l'ultima
  const a = G[4 * 7 + 1], z = G.find((p) => p.e === 1), s = o.fesSet(G, forma("arc"), 10, { fixes: { 3: a, 15: G[9], 5: z } });
  be(s, 10, "fixades"); assert(s[3] === a && s.includes(G[9]) && s[9] === z);
  assert(!s.some((p) => p !== a && p.c === a.c), "ni el remix d'una de fixada");
}
{ // alternatives: cap de repetida ni de +1 pel mig; a l'ultim lloc, les de tancar primer
  const F = forma("arc"), s = o.fesSet(G, F, 12, {}), t0 = performance.now(), m = o.alternatives(G, F, s, 4), u = o.alternatives(G, F, s, 11);
  assert(performance.now() - t0 < 1000);
  assert(m.length === 6 && m.every((p) => p.e !== 1 && !s.some((x, i) => i !== 4 && x.c === p.c)));
  assert(u.length === 6 && u.every((p) => p.e === 1 && p !== s[11]));
  assert(o.alternatives(G, F, s, 11, [], { tanca: false }).every((p) => p.e !== 1));
  assert.strictEqual(o.alternatives(G, F, s, 12).length, 6);       // afegir-ne un al final
}
{ // quina mescla toca
  const c = (f, b, k, x) => ({ f, b, k, x, a: "", t: "", e: 3 });
  assert.strictEqual(o.enllac(c("quatre", 124, "Am", 1), c("quatre", 125, "9A", 1)).id, "harmonica");
  assert.strictEqual(o.enllac(c("quatre", 0, ""), c("quatre", 0, "")).id, "greus");
  assert.strictEqual(o.enllac(c("llati", 0, ""), c("quatre", 0, "")).id, "tall");
  assert.strictEqual(o.enllac(c("llati", 95, ""), c("quatre", 124, "")).id, "eco");
  assert.strictEqual(o.enllac(c("llati", 110, ""), c("quatre", 124, "")).id, "smart");
  assert.strictEqual(o.enllac(c("pop", 124, ""), c("quatre", 124, "")).id, "bateria");
}
console.log("Tot be: %d mescles, %d formes de set.", o.TECNIQUES.length, o.FORMES.length);
