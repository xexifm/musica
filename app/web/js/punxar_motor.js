/* Musica - punxar_motor.js
   El simulador de les mescles (Punxar): llegeix les automatitzacions d'una tecnica (en beats, punxar_dades.js), diu
   on es cada comandament i, si es vol, ho fa sonar amb WebAudio. Tot es sintetitzat: no fa servir cap canco.
   No toca la pantalla: avisa amb alCanvi, aLaFi i alSonar (per aturar el reproductor). */
"use strict";
const PxMotor = (() => {
  const { valor } = PxTria;
  const PARAMS = { f: 0, l: 1, m: 1, h: 1, x: 0, e: 0 };

  const dins = (trams, t) => (trams || []).some(([a, b]) => t >= a && t < b);

  function plat(T, d, malament) {
    const base = T[d], canvi = malament && T.mal && T.mal.canvi[d];
    return canvi ? { ...base, ...canvi } : base;
  }
  function estat(T, d, t, mal) {
    const p = plat(T, d, mal), s = {};
    for (const k in PARAMS) s[k] = valor(p[k], t, PARAMS[k]);
    return s;
  }
  /* Quant se sent de cada franja: fader x EQ x filtre x el que el tema porta en aquell moment */
  function nivells(T, d, t, mal) {
    const s = estat(T, d, t, mal), x = s.x, p = plat(T, d, mal);
    const hp = Math.max(0, x), lp = Math.max(0, -x);
    let sona = s.f;
    if (p.spin && t >= p.spin[1]) sona = 0;
    const baix = dins((T.senseBaix || {})[d], t) || dins(T.senseBombo, t) ? .12 : 1;
    return {
      l: sona * s.l * baix * Math.max(0, 1 - 2.5 * hp),
      m: sona * s.m * Math.max(0, 1 - 1.1 * hp) * Math.max(0, 1 - 1.1 * lp),
      h: sona * s.h * Math.max(0, 1 - 2.5 * lp)
    };
  }

  const PATRO = {
    house: { bombo: [0, 4, 8, 12], palma: [4, 12], plat: [2, 6, 10, 14], fi: [0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 15], baix: [[2, 0], [6, 0], [10, 0], [14, 7]], acord: [0, 3, 6, 11] },
    disco: { bombo: [0, 4, 8, 12], palma: [4, 12], plat: [2, 6, 10, 14], fi: [0, 4, 8, 12], baix: [[0, 0], [2, 12], [4, 0], [6, 12], [8, 0], [10, 12], [12, 0], [14, 12]], acord: [2, 5, 10, 13] },
    regga: { bombo: [0, 4, 8, 12], palma: [3, 6, 11, 14], plat: [0, 2, 4, 6, 8, 10, 12, 14], fi: [], baix: [[0, 0], [3, 0], [6, 0], [8, 0], [11, 0], [14, 0]], acord: [0, 6, 12] }
  };
  const ACORDS = [[57, 60, 64], [53, 57, 60], [60, 64, 67], [55, 59, 62]], FONAMENTALS = [33, 29, 36, 31];
  const MELODIA = [[0, 72], [3, 74], [6, 76], [10, 74], [12, 72]];

  const Motor = {
    estat, nivells, comandaments: plat,
    T: null, mal: false, so: false, viu: false, pas: 0, seguent: 0, ctx: null, ds: null, alCanvi: () => {}, aLaFi: () => {}, alSonar: () => {},
    carrega(T) { this.atura(); this.T = T; this.mal = false; this.pas = 0; },
    sona() { return this.viu && this.so; },
    tempo(t) { return this.T.tempo ? valor(this.T.tempo, t, this.T.bpm) : this.T.bpm; },
    ara() { return this.so && this.ctx ? this.ctx.currentTime : performance.now() / 1000; },
    beat() {
      if (!this.viu) return this.pas / 4;
      const t = this.pas / 4;
      return Math.max(0, Math.min(this.T.beats, t - (this.seguent - this.ara()) * this.tempo(t) / 60));
    },
    ves(b) { this.pas = Math.max(0, Math.min(this.T.beats * 4, Math.round(b * 4))); this.seguent = this.ara() + .06; if (this.ds) this.talla(); this.alCanvi(this.pas / 4); },
    talla() { for (const d of ["a", "b"]) this.ds[d].envia.gain.setTargetAtTime(0, this.ctx.currentTime, .01); },
    prepara() {
      const C = window.AudioContext || window.webkitAudioContext;
      if (!C) return false;
      if (!this.ctx) {
        const c = this.ctx = new C();
        const lim = c.createDynamicsCompressor(); lim.threshold.value = -8; lim.ratio.value = 6;
        this.sortida = c.createGain(); this.sortida.gain.value = .55; this.sortida.connect(lim); lim.connect(c.destination);
        const n = c.sampleRate, buf = c.createBuffer(1, n, n), dd = buf.getChannelData(0);
        for (let i = 0; i < n; i++) dd[i] = Math.random() * 2 - 1;
        this.soroll = buf; this.ds = {};
        for (const d of ["a", "b"]) {
          const o = { suma: c.createGain(), hp: c.createBiquadFilter(), lp: c.createBiquadFilter(), fader: c.createGain(), envia: c.createGain(), delay: c.createDelay(2), torna: c.createGain() };
          for (const k of ["l", "m", "h"]) { o[k] = c.createGain(); o[k].connect(o.suma); }
          o.hp.type = "highpass"; o.hp.frequency.value = 20; o.lp.type = "lowpass"; o.lp.frequency.value = 20000;
          o.fader.gain.value = 0; o.envia.gain.value = 0; o.torna.gain.value = .62;
          o.suma.connect(o.hp); o.hp.connect(o.lp); o.lp.connect(o.fader); o.fader.connect(this.sortida);
          o.fader.connect(o.envia); o.envia.connect(o.delay); o.delay.connect(o.torna); o.torna.connect(o.delay); o.delay.connect(this.sortida);
          this.ds[d] = o;
        }
      }
      this.ctx.resume();
      return true;
    },
    posaSo(si) { const v = this.viu; if (v) this.atura(); this.so = si && this.prepara(); if (v) this.engega(); return this.so; },
    engega() {
      if (this.pas >= this.T.beats * 4) this.pas = 0;
      if (this.so) { this.prepara(); clearTimeout(this.dorm); this.sortida.gain.setTargetAtTime(.55, this.ctx.currentTime, .01); this.alSonar(); }
      this.viu = true; this.seguent = this.ara() + .08;
      this.rellotge = setInterval(() => this.programa(), 25);
      const pinta = () => { if (!this.viu) return; this.alCanvi(this.beat()); this.quadre = requestAnimationFrame(pinta); };
      this.quadre = requestAnimationFrame(pinta);
    },
    /* cua: ha arribat al final i l'eco s'acaba de sentir; si no, calla de seguida */
    atura(cua = false) {
      if (this.viu) this.pas = Math.round(this.beat() * 4);
      else if (!cua && (!this.ctx || this.ctx.state === "suspended")) return;
      this.viu = false; clearInterval(this.rellotge); cancelAnimationFrame(this.quadre);
      if (this.ds) for (const d of ["a", "b"]) { this.ds[d].fader.gain.cancelScheduledValues(0); this.ds[d].fader.gain.setTargetAtTime(0, this.ctx.currentTime, .015); this.ds[d].envia.gain.setTargetAtTime(0, this.ctx.currentTime, .015); }
      if (!this.ctx) return;
      if (!cua) this.sortida.gain.setTargetAtTime(0, this.ctx.currentTime, .015);
      clearTimeout(this.dorm);
      this.dorm = setTimeout(() => { if (!this.sona()) this.ctx.suspend(); }, cua ? 4000 : 400);      // parat, que no gasti
    },
    programa() {
      while (this.viu && this.seguent < this.ara() + .13) {
        if (this.pas >= this.T.beats * 4) { this.atura(true); this.pas = 0; this.alCanvi(0); this.aLaFi(); return; }
        if (this.so) { this.toca("a", this.pas, this.seguent); this.toca("b", this.pas, this.seguent); }
        this.seguent += 15 / this.tempo(this.pas / 4); this.pas++;
      }
    },
    toca(d, pas, q) {
      const T = this.T, t = pas / 4, s = estat(T, d, t, this.mal), o = this.ds[d], p = plat(T, d, this.mal), v = (n, val) => n.setTargetAtTime(val, q, .012);
      v(o.l.gain, s.l); v(o.m.gain, s.m); v(o.h.gain, s.h); v(o.fader.gain, s.f * s.f);
      v(o.hp.frequency, 20 * Math.pow(200, Math.max(0, s.x))); v(o.lp.frequency, 20000 * Math.pow(.01, Math.max(0, -s.x)));
      v(o.envia.gain, s.e); o.delay.delayTime.setTargetAtTime(30 / this.tempo(t), q, .02);
      if (p.spin && t >= p.spin[0]) { if (t === p.spin[0]) this.gir(o, q, (p.spin[1] - p.spin[0]) * 60 / this.tempo(t)); return; }
      if (s.f < .005) return;
      let loc = pas + (p.off || 0) * 4;
      for (const [i, f, ll] of p.loop || []) if (t >= i && t < f) loc = p.loop[0][0] * 4 + ((pas - i * 4) % (ll * 4));
      const st = loc % 16, comp = Math.floor(loc / 16) % 4, P = PATRO[T.estil[d === "a" ? 0 : 1]], to = p.to || 0;
      const senseBombo = dins(T.senseBombo, t), senseBaix = senseBombo || dins((T.senseBaix || {})[d], t), seg = 15 / this.tempo(t);
      if (!senseBombo && P.bombo.includes(st)) this.bombo(o.l, q);
      if (!senseBaix) for (const [x, n] of P.baix) if (x === st) this.nota(o.l, q, FONAMENTALS[comp] + n + to, seg * 1.6, "sawtooth", 420, .5);
      if (P.palma.includes(st)) this.plat(o.m, q, 1700, "bandpass", .13, .5);
      if (P.plat.includes(st)) this.plat(o.h, q, 8000, "highpass", .07, .26);
      if (P.fi.includes(st)) this.plat(o.h, q, 10000, "highpass", .025, .12);
      if (P.acord.includes(st)) for (const n of ACORDS[comp]) this.nota(o.m, q, n + to + (d === "b" ? 12 : 0), seg * (d === "b" ? 1.1 : 1.8), d === "b" ? "square" : "sawtooth", d === "b" ? 1500 : 2100, .075);
      if (T.veu === d) for (const [x, n] of MELODIA) if (x === st) this.nota(o.m, q, n + to, seg * 2.6, "triangle", 5000, .4);
    },
    bombo(on, q) {
      const c = this.ctx, o = c.createOscillator(), g = c.createGain();
      o.frequency.setValueAtTime(150, q); o.frequency.exponentialRampToValueAtTime(46, q + .11);
      g.gain.setValueAtTime(.95, q); g.gain.exponentialRampToValueAtTime(.001, q + .27);
      o.connect(g); g.connect(on); o.start(q); o.stop(q + .28);
    },
    nota(on, q, midi, dur, forma, tall, vol) {
      const c = this.ctx, o = c.createOscillator(), f = c.createBiquadFilter(), g = c.createGain();
      o.type = forma; o.frequency.value = 440 * Math.pow(2, (midi - 69) / 12); f.type = "lowpass"; f.frequency.value = tall;
      g.gain.setValueAtTime(0, q); g.gain.linearRampToValueAtTime(vol, q + .008); g.gain.setTargetAtTime(0, q + dur * .6, dur * .18);
      o.connect(f); f.connect(g); g.connect(on); o.start(q); o.stop(q + dur * 1.6);
    },
    plat(on, q, fr, tipus, dur, vol) {
      const c = this.ctx, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain();
      s.buffer = this.soroll; f.type = tipus; f.frequency.value = fr; g.gain.setValueAtTime(vol, q); g.gain.exponentialRampToValueAtTime(.001, q + dur);
      s.connect(f); f.connect(g); g.connect(on); s.start(q, Math.random() * .7); s.stop(q + dur + .02);
    },
    gir(o, q, dur) {
      const c = this.ctx, osc = c.createOscillator(), f = c.createBiquadFilter(), g = c.createGain(), s = c.createBufferSource();
      osc.type = "sawtooth"; osc.frequency.setValueAtTime(900, q); osc.frequency.exponentialRampToValueAtTime(60, q + dur);
      s.buffer = this.soroll; s.loop = true; s.playbackRate.setValueAtTime(1.6, q); s.playbackRate.exponentialRampToValueAtTime(.12, q + dur);
      f.type = "bandpass"; f.Q.value = 1.2; f.frequency.setValueAtTime(3200, q); f.frequency.exponentialRampToValueAtTime(220, q + dur);
      g.gain.setValueAtTime(.5, q); g.gain.linearRampToValueAtTime(0, q + dur);
      osc.connect(f); s.connect(f); f.connect(g); g.connect(o.m); osc.start(q); s.start(q); osc.stop(q + dur); s.stop(q + dur);
    }
  };
  return Motor;
})();
if (typeof module !== "undefined") module.exports = PxMotor;
