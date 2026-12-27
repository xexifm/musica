# -*- coding: utf-8 -*-
"""
Baixar: de Soulseek (i SoundCloud) a "1 Noves", amb el control de qualitat.
Tambe la baixada d'un resultat triat a ma i la baixada programada.
"""
import os
import re
import shutil
import tempfile
import threading
import time

from . import biblioteca, config, dades, etiquetes, noms, opcions
from . import opcions as opcions_mod      # dins de baixar(), 'opcions' es el parametre
from .feines import escriu_report
from .soulseek import SILENCI_REINTENT, SenseResposta, Sockseek, fitxers_mp3
from .text import art_tit_de_nom, artista_canco, atoks_de, atoks_tot, brut, clau_canco, es_llarga, es_transicio, iguala, keys_from, keys_titol, mateixa_versio, remix_de, sa, titol_net, versio_de
from .comu import (_bitrate, _carpetes, _durada, _espectre, _ffmpeg, _spotify_si_pot,
                   _tags_fitxer, mou, mou_amb_paciencia, posa_al_lloc, qualitat_tupla, track_publica)
from .llistes import compara


# ---------------------------------------------------------------------------
#  ES LA VERSIO QUE VOLIES?
# ---------------------------------------------------------------------------
# El sockseek tria per nom i bitrate: de vegades el fitxer es un karaoke, un remix que no has
# demanat o una baixada tallada a la meitat, i anava a 1 Noves com si res.
_NO_ES = re.compile(r'\b(karaoke|instrumental|acapella|a cappella|nightcore|sped up|speed up|slowed|8d|tribute|'
                    r'in the style of|made famous|originally performed|ringtone|chipmunk)\b')
_DIRECTE = re.compile(r'\b(live|en directo|en vivo|en directe|unplugged)\b')
CURTA = 0.75          # menys d'aquesta part de la durada d'Spotify: no es la canco sencera
MARGE_DURADA = 15     # s: fins aqui, la mateixa versio


def mmss(s):
    return "%d:%02d" % (s // 60, s % 60)


def revisa_versio(path, t, ruta=""):
    """(motiu per no quedar-se-la, avis per ensenyar). Buits si tot quadra amb la d'Spotify."""
    stem = os.path.splitext(os.path.basename(path))[0]
    _a, tit = _tags_fitxer(path)
    nom = "%s | %s" % (tit, stem)
    text = brut(nom)
    demanat = brut("%s %s %s" % (t["title"], " ".join(t["artists"]), t.get("album") or ""))
    dur, dt = _durada(path), t.get("dur") or 0
    igual = bool(dur and dt and abs(dur - dt) <= 3)
    m = _NO_ES.search(text) or (None if igual else _DIRECTE.search(text))
    if m and m.group(0) not in demanat:
        return "es una altra versio (%s)" % m.group(0), ""
    if (es_transicio(nom) or es_transicio(ruta)) and not es_transicio(t["title"]):
        return "es una altra versio (transicio: canvia de velocitat)", ""
    # que duri igual no el salva si diu ben clar de qui es el remix ("La jungla (Chris Lake Remix)")
    remix = remix_de(nom, t["title"]) or set()
    altri = bool(remix - {"remix"}) and not remix & set(demanat.split())
    if (altri or not igual) and not mateixa_versio(t["title"], t["artists"], nom + " | " + (ruta or "")):
        de = versio_de(t["title"]) or versio_de(nom)
        return "no es la versio que demanaves (%s)" % " ".join(sorted(de)), ""
    if dur and dt:
        if dur < dt * CURTA and dt - dur > 20:
            return "dura %s i la d'Spotify %s: incompleta o una altra versio" % (mmss(dur), mmss(dt)), ""
        if abs(dur - dt) > MARGE_DURADA:
            return "", "dura %s (Spotify %s)" % (mmss(dur), mmss(dt))
    return "", ""


# ---------------------------------------------------------------------------
#  BAIXAR
# ---------------------------------------------------------------------------
class Baixada:
    """Tot el que cal per passar una canco baixada a _NOU ben etiquetada."""

    def __init__(self, f, cfg):
        self.f = f
        self.cfg = cfg
        self.k = _carpetes(cfg)
        self.esp = _espectre()
        self.sp = _spotify_si_pot(f, cfg)
        q = cfg["qualitat"]
        self.min_br = int(q["kbps_minim"])
        self.min_khz = float(q["khz_minim"])
        self.viu = True         # els minims es poden canviar a Configuracio a mitja feina
        self.fets, self.rebutjats, self.reintentar, self.gates = [], [], [], []
        self.mapa = {}          # nom del fitxer -> canco (el que diu el sockseek en baixar-la)
        self.rutes = {}         # nom del fitxer -> d'on ve a Soulseek ("usuari\\...\\Afro House\\x.mp3")

    def usuari_de(self, fitxer):
        ruta = self.rutes.get(os.path.basename(fitxer).lower(), "")
        return ruta.replace("/", "\\").split("\\")[0].strip() if ruta else ""

    def refresca(self):
        """L'usuari va baixar el minim de 19,5 a 19 a mitja baixada i no en va fer cas (27/12/2026)."""
        if self.viu:
            q = config.carrega()["qualitat"]
            self.min_br, self.min_khz = int(q["kbps_minim"]), float(q["khz_minim"])

    def guarda_fluixa(self, t, path, nom, br, tall, cerca="", usuari=""):
        """Una que no passa la qualitat no s'esborra encara: si no en surt cap de bona, l'usuari la pot triar igualment
           (demanat, 27/12/2026). Se'n guarden les millors, fins a N."""
        t.setdefault("_mides", set()).add(os.path.getsize(path))
        net, ja = opcions.nom_net(nom), t.setdefault("_reserva", [])
        if t.get("festa") or net in opcions.vistes("b:" + t["clau"]) or \
                revisa_versio(path, t, self.rutes.get(nom.lower(), nom))[0] or _semblanca(path, t) == "baixa":
            return opcions._fora(path)
        if os.path.dirname(path) != opcions.dir_opcions(self.cfg):
            path = mou(path, opcions.dir_opcions(self.cfg))
        ja.append({"path": path, "nom_original": nom, "cerca": cerca, "usuari": usuari, "khz": tall, "durada": _durada(path),
                   "br": br, "versio": net, "fluixa": True, "_mida": os.path.getsize(path)})
        ja.sort(key=lambda o: (-(o["khz"] or 0), -(o["br"] or 0)))
        vistes, queden = set(), []
        for o in ja:                   # el mateix fitxer de dos usuaris, un sol cop
            if len(queden) < opcions.N and not {o["versio"], o["_mida"]} & vistes:
                queden.append(o)
                vistes |= {o["versio"], o["_mida"]}
            else:
                opcions._fora(o["path"])
        t["_reserva"] = queden

    def rebutja(self, fitxer, motiu, t=None, tall=None, guarda=False):
        """Una baixada que no passa el control: s'esborra (nomes en queda el motiu). Si se sap
           de quina canco es, es torna a provar d'altres fonts (i, si cap no arriba, amb noms mes
           simples): `despres` diu com ha acabat (es veu a Activitat). guarda: nomes falla la qualitat."""
        if guarda and t is not None:
            nom = os.path.basename(fitxer)
            self.guarda_fluixa(t, fitxer, nom, _bitrate(fitxer), tall or (self.esp.talla_khz(fitxer) if self.esp else None),
                               "%s %s" % (t.get("_ca") or "", t.get("_ct") or ""), self.usuari_de(fitxer))
        else:
            opcions._fora(fitxer)
        x = {"nom": os.path.basename(fitxer), "motiu": motiu}
        if t is not None:
            x["canco"] = "%s - %s" % (", ".join(t["artists"]), t["title"])
            x["_t"] = t
            if tall:
                t["_millor_tall"] = max(tall, t.get("_millor_tall") or 0)
            u = self.usuari_de(fitxer)
            if u:
                t.setdefault("_bandejats", []).append(u)
            self.reintentar.append(t)
        self.rebutjats.append(x)
        self.f.say("   xx  %s  (%s)" % (os.path.basename(fitxer), motiu))

    def com_ha_acabat(self, per_triar=()):
        """Per a cada descartada: que n'ha passat despres (baixada d'una altra font, per triar...)."""
        triar = set()
        for g in per_triar or []:
            o = g.get("objectiu") or {}
            if o.get("clau"):
                triar.add(o["clau"])
        for x in self.rebutjats:
            t = x.pop("_t", None)
            if t is None:
                continue
            if t.get("_ja_hi_era"):
                x["despres"] = "ja en tens una copia igual o millor"
                x["ok"] = True
            elif t.get("_ok"):
                x["despres"] = "baixada d'una altra font" + (" (%.1f kHz)" % t["_khz"] if t.get("_khz") else "")
                x["ok"] = True
            elif t.get("_fluixa"):
                x["despres"] = "cap font arriba a %g kHz: la tens a Per triar, per si la vols igualment" % self.min_khz
                x["ok"] = True
            elif t["clau"] in triar or t.get("_confirmar"):
                x["despres"] = "trobada amb un nom mes simple: la tens a Per triar"
                x["ok"] = True
            elif t.get("_millor_tall"):
                x["despres"] = "cap font arriba a %g kHz (la millor: %.1f kHz)" % (self.min_khz, t["_millor_tall"])
            else:
                x["despres"] = "no s'ha trobat en cap altra font"

    def coincideix(self, path, tracks):
        stem = os.path.splitext(os.path.basename(path))[0]
        art, tit = _tags_fitxer(path)
        fk = keys_from(tit or stem) | keys_from(stem)
        fa = atoks_tot(art) | atoks_tot(stem)
        millor, punts = None, 0
        for t in tracks:
            if t.get("_ok"):
                continue
            p = (2 if fk & keys_titol(t["title"]) else 0) + (1 if fa & atoks_de(t["artists"]) else 0)
            if p > punts:
                millor, punts = t, p
        return millor if punts >= 2 else None

    def processa(self, fitxer, pendents, final=True, simple=False):
        """Un fitxer acabat de baixar: filtres, a quina canco correspon, etiquetes, a _NOU.
           Torna False si encara no se sap de quina canco es (i no es final): es torna a mirar."""
        self.refresca()
        br = _bitrate(fitxer)
        # el sockseek diu per a quina canco ha baixat cada fitxer; si no, pel nom i les etiquetes
        t = self.mapa.get(os.path.basename(fitxer).lower())
        if t is None or t.get("_ok"):
            t = self.coincideix(fitxer, pendents) or t
        if t is None and not final:
            return False
        if br and br < self.min_br - 5:
            return self.rebutja(fitxer, "%d kbps, per sota de %d" % (br, self.min_br), t, guarda=True)
        if t is None:
            return self.rebutja(fitxer, "no se a quina canco de la llista correspon")
        motiu, avis = revisa_versio(fitxer, t, self.rutes.get(os.path.basename(fitxer).lower(), ""))
        if motiu:
            return self.rebutja(fitxer, motiu, t)
        tall = None
        if self.esp is not None:
            ok, tall = self.esp.es_bona(fitxer, self.min_khz)
            if not ok:
                return self.rebutja(fitxer, "tallada a %.1f kHz (per sota de %g): possible fake" % (tall, self.min_khz)
                                    if tall else "el fitxer no es pot sentir (trencat o a mitges)", t, tall, guarda=bool(tall))
        if simple and _semblanca(fitxer, t) != "alta":        # buscada amb un nom simple: nomes si es clar
            self.f.say("   ..  %s: potser no es %s - %s; te'n buscare opcions per triar" % (
                os.path.basename(fitxer), ", ".join(t["artists"]), t["title"]))
            try:
                os.remove(fitxer)
            except OSError:
                pass
            return None
        if avis:
            t["_avis"] = avis
            self.f.say("   ??  %s: %s. Mira que sigui la versio que vols." % (os.path.basename(fitxer), avis))
        self.a_nou(fitxer, t, khz=tall)

    def a_nou(self, fitxer, t, carpeta=None, remix=False, khz=None):
        """(Abans d'etiquetar-la es guarda el genere que portava i d'on ve: pista de genere.)"""
        carpeta = carpeta or self.k["noves"]
        artist = ", ".join(t["artists"])
        if t.get("year") and not remix:         # el de l'album: sovint, el d'una reedicio
            t["year"] = dades.any_de_debo(artist, t["title"], t["year"], t.get("dur") or 0)
        if not t.get("year") or not t.get("cover"):
            a2, c2, font = dades.busca_dades(self.sp, artist, t["title"], not t.get("year"),
                                             not t.get("cover"), t.get("dur") or 0,
                                             self.cfg["etiquetes"]["llindar_dades"])
            if a2:
                t["year"] = a2
            if c2:
                t["_coverbytes"] = c2
            if font:
                self.f.say("   ..  %s - %s  (%s)" % (artist, t["title"], font))
        os.makedirs(carpeta, exist_ok=True)
        artist = artista_canco(artist, t["title"])
        desti, titol, substitueix = noms.on_va(carpeta, artist, t["title"], dur=_durada(fitxer), remix=remix)     # regla 64
        nom = os.path.basename(desti)
        teu = {}                            # el que tu ja havies posat a la copia que es substitueix
        if substitueix:
            if qualitat_tupla(fitxer, self.esp) > qualitat_tupla(desti, self.esp):
                e = biblioteca.info(desti) or {}
                teu = {k: v for k, v in (("energia", e.get("al")), ("genere", e.get("g"))) if v}
                self.f.say("   ~~  %s  (substitueixo la copia anterior, de menys qualitat)" % nom)
            else:
                t["_ja_hi_era"] = desti       # (Per triar: no es un error, ja la tens)
                t["_ok"] = True               # i no cal tornar-la a buscar a les passades seguents
                return self.rebutja(fitxer, "duplicat: ja hi ha una copia igual o millor")
        orig_gen, ruta = _genere_original(fitxer), self.rutes.get(os.path.basename(fitxer).lower(), "")
        # la versio llarga es marca al Comentari (el nom ja no ho diu): regla 65
        dur = _durada(fitxer)
        llarga = any(es_llarga(x, dur) for x in (t["title"], re.split(r"[\\/]", ruta)[-1], t.get("_nom_original") or
                                                 os.path.basename(fitxer)))
        try:
            if substitueix:
                posa_al_lloc(fitxer, desti)          # la d'abans, a la paperera (regla 7)
                biblioteca.oblida(desti, so_nou=True)
            else:
                mou_amb_paciencia(fitxer, desti)
        except Exception as e:
            self.rebutjats.append({"nom": os.path.basename(fitxer), "motiu": "no he pogut moure-la: %s" % e,
                                   "path": fitxer})
            return
        try:
            cover = t.get("_coverbytes") or dades.baixa_caratula(t.get("cover", ""))
            etiquetes.escriu_nova(desti, artist, titol, t.get("year"), cover)
            if teu:
                etiquetes.escriu_camps(desti, teu)
            if llarga:
                etiquetes.marca_llarga(desti)
            self.f.say("   OK  %s" % nom)
        except Exception as e:
            self.f.say("   ??  %s  (baixada be, pero no he pogut etiquetar-la: %s)" % (nom, e))
        t["_ok"] = True
        t["_path"] = desti
        self.fets.append(t)
        if orig_gen or ruta:
            biblioteca.desa_origen(desti, orig_gen, ruta)
        if t.get("id") and not remix:          # un remix ja no es aquella canco d'Spotify
            biblioteca.desa_sid(desti, t["id"])   # per fitxer: segueix encara que li canviis el titol
            try:
                from .llistes_dj import recorda_id
                recorda_id(artist, titol, t["id"])
            except Exception:                     # noqa: BLE001 - nomes es una memoria
                pass
        # els kHz: els que ja s'han mesurat en passar el control (abans es tornaven a mesurar
        # i, si fallava, sortia "sense mirar" encara que la canco s'hagues mirat)
        if khz is None and self.esp is not None:
            try:
                khz = self.esp.talla_khz(desti)
            except Exception:
                khz = None
        if khz is not None:
            t["_khz"] = khz
            biblioteca.desa_khz(desti, khz)
        if t.get("festa") and os.path.isfile(t["festa"]):      # la copia de la festa ja no cal (festa.passa)
            from .festa import rellevada
            rellevada(self.f, t["festa"], desti)
        return desti


def _feta(t):
    return track_publica(t) | {"path": t.get("_path"), "khz": t.get("_khz"), "avis": t.get("_avis") or ""}


def _sense_repetir(tracks):
    vist, out = set(), []
    for t in tracks:
        if t["clau"] not in vist:
            vist.add(t["clau"])
            out.append(t)
    return out


def _lot(f, b, ss, tracks, tmp, total, bandejats=(), simple=False, quiet=None, cada=None):
    """Un lot del sockseek: tot el que va arribant passa pel control i va a 1 Noves de seguida.
       Torna (codi, sortida) del sockseek. cada(): es crida cada 2 s mentre baixa (mode festa)."""
    dir_lot = tempfile.mkdtemp(prefix="lot_", dir=tmp)
    vistos = set()
    primer = not bandejats and not simple

    def passa_les_llestes(final=False):
        for fitxer in fitxers_mp3(dir_lot):
            if fitxer in vistos:
                continue
            if not final:
                try:
                    if time.time() - os.path.getmtime(fitxer) < 4:
                        continue
                except OSError:
                    continue
            vistos.add(fitxer)
            try:
                if b.processa(fitxer, tracks, final=final or _vell(fitxer), simple=simple) is False:
                    vistos.discard(fitxer)      # encara no se de quina canco es: despres
                    continue
            except Exception as e:
                f.say("   !! %s: %s" % (os.path.basename(fitxer), e))
            f.progres(min(total, len(b.fets) + (len(b.rebutjats) if primer else 0)), total)

    etiquetes_csv = {"%s - %s" % (t["_ca"], t["_ct"]): t for t in tracks}

    def en_linia(line):
        f.say("   | " + line)
        l = line.strip()
        if l and len(l) < 160:
            f.progres(text=l)
        # "SongJob: succeeded: <Artista - Titol>: <usuari\...\fitxer.mp3>"
        if "succeeded: " in l:
            resta = l.split("succeeded: ", 1)[1]
            for etiq, t in etiquetes_csv.items():
                if resta.startswith(etiq + ": "):
                    nom = resta[len(etiq) + 2:].replace("\\", "/").split("/")[-1].strip()
                    b.mapa[nom.lower()] = t
                    b.rutes[nom.lower()] = resta[len(etiq) + 2:].strip()
                    break

    res = {}

    def corre():
        falten = tracks
        try:
            while falten:
                try:
                    res["r"] = ss.baixa_llista(falten, dir_lot, en_linia, bandejats=bandejats,
                                               quiet_max=quiet or (None if primer else SILENCI_REINTENT))
                    break
                except SenseResposta as e:       # espera i continua nomes amb les que faltaven
                    ss.espera_porta(e)
                    falten = [t for t in tracks if not t.get("_ok") and not any(t is x for x in b.reintentar)]
        except Exception as e:      # noqa: BLE001 - es torna a llancar al fil de la feina
            res["error"] = e
    fil = threading.Thread(target=corre, daemon=True)
    fil.start()
    while fil.is_alive():
        passa_les_llestes()
        if cada:
            cada()
        fil.join(2)
    passa_les_llestes(final=True)
    f.comprova()
    if res.get("error"):
        raise res["error"]
    return res.get("r") or (None, "")


def baixar(f, tracks, opcions=None):
    """Baixa les cancons 'tracks' (de compara(), de la cerca a ma o d'una festa). opcions: "soundcloud";
       "mes" (el que ha de dur tambe el resultat parcial) i "seccions" (del report), si es part d'una altra feina."""
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    pendents = [dict(t) for t in tracks]
    for t in pendents:
        t.setdefault("clau", clau_canco(t["artists"], t["title"]))
        t["_ca"], t["_ct"] = consulta_csv(t)
    # les que ja tenen opcions esperant que en triis una: no es tornen a buscar ni a preguntar
    espera = opcions_mod.grups_pendents()
    ja = [t for t in pendents if "b:" + t["clau"] in espera]
    if ja:
        f.say("   %d ja tenen opcions esperant que en triis una (Per triar): no les torno a buscar." % len(ja))
        for t in ja:
            f.say("      %s - %s" % (", ".join(t["artists"]), t["title"]))
        pendents = [t for t in pendents if "b:" + t["clau"] not in espera]
    if not pendents:
        f.say("   No hi ha res a baixar.")
        return {"fets": [], "fallats": [], "rebutjats": [], "gates": [], "per_triar": [], "demanades": []}
    demanades = [track_publica(t) for t in pendents]
    usar_sc = opcions.get("soundcloud", cfg["fonts"].get("soundcloud", True))
    # el que ja s'ha baixat es veu a mesura; si s'atura, les que falten son "no baixades"
    f.parcial = lambda: {
        **(opcions.get("mes") or {}),
        "fets": [_feta(t) for t in b.fets],
        "fallats": [track_publica(t) for t in pendents if not t.get("_ok")] if f.aturant else [],
        "rebutjats": [{k: v for k, v in x.items() if k != "_t"} for x in b.rebutjats],
        "gates": b.gates, "per_triar": per_triar, "demanades": demanades,
        "pendents": sum(1 for t in pendents if not t.get("_ok"))}
    per_triar = []
    tmp = os.path.join(k["noves"], "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    try:
        with Sockseek(f, cfg) as ss:
            ss.paciencia = True
            f.say("== Baixant %d cancons de Soulseek (nomes mp3 %d kbps) ==" % (len(pendents), b.min_br))
            f.say("   Cada canco s'etiqueta i va a 1 Noves tan bon punt acaba de baixar-se.")
            if b.esp is not None:
                f.say("   Filtre de qualitat actiu: si una surt tallada per sota de %g kHz," % b.min_khz)
                f.say("   la rebutjo i despres en provo una altra font.")
            f.say("")
            f.progres(0, len(pendents), "Buscant a Soulseek")
            codi, sortida = _lot(f, b, ss, pendents, tmp, len(pendents))
            if codi not in (0, None) and not b.fets and not b.rebutjats:
                ultimes = [l for l in (sortida or "").splitlines() if l.strip()][-3:]
                raise RuntimeError(
                    "El sockseek s'ha aturat sense baixar res (codi %s). Normalment es l'usuari o la "
                    "contrasenya de Soulseek, o un altre programa connectat amb el mateix usuari.%s"
                    % (codi, ("\nEl que ha dit: " + " | ".join(ultimes)) if ultimes else ""))

            # --- les descartades: provar altres fonts (sense les que ja han fallat). Totes alhora
            #     en un lot, com el primer: d'una en una eren uns minuts per canco ---
            for ronda in range(1, max(1, int(cfg["qualitat"]["reintents_maxims"])) + 1):
                feina = _sense_repetir(t for t in b.reintentar if not t.get("_ok"))
                b.reintentar = []
                if not feina:
                    break
                dolents = {u for t in pendents for u in t.get("_bandejats") or ()}
                f.say("")
                f.say("== Reintentant %d cancons descartades, amb altres fonts (ronda %d) ==" % (len(feina), ronda))
                _lot(f, b, ss, feina, tmp, len(pendents), bandejats=dolents)
            for t in _sense_repetir(t for t in pendents if t.get("_millor_tall") and not t.get("_ok")):
                f.say("   ..  %s - %s: cap font arriba a %g kHz (la millor: %.1f kHz)" % (
                    ", ".join(t["artists"]), t["title"], b.min_khz, t["_millor_tall"]))

            # --- una segona passada amb el nom mes simple, tambe en lot: el que surt i es clarament
            #     la canco (artista, titol, durada i qualitat) va a 1 Noves sense preguntar ---
            if cfg["fonts"].get("cerca_simple", True):
                feina = []
                for t in pendents:
                    ca, ct = consulta_simple(t)
                    if not t.get("_ok") and (sa(ca), sa(ct)) != (sa(t["_ca"]), sa(t["_ct"])):
                        feina.append(t)
                        t["_ca"], t["_ct"] = ca, ct
                if feina:
                    f.say("")
                    f.say("== Buscant amb un nom mes simple %d que no han sortit ==" % len(feina))
                    _lot(f, b, ss, feina, tmp, len(pendents), simple=True,
                         bandejats={u for t in feina for u in t.get("_bandejats") or ()})

            # --- les que no han sortit (tambe les descartades que cap font ha salvat): noms mes
            #     simples = altres fitxers, i que les confirmi l'usuari ---
            if cfg["fonts"].get("cerca_simple", True):
                falten = [t for t in pendents if not t.get("_ok")]
                if falten:
                    cerca_simple(f, b, ss, falten, per_triar)

        # --- SoundCloud per a les que no han sortit ---
        if usar_sc:
            falten = [t for t in pendents if not t.get("_ok")]
            if falten:
                f.say("")
                f.say("== Buscant a SoundCloud les %d que no han sortit (nomes descarregues obertes) ==" % len(falten))
                _soundcloud(f, b, falten, tmp)
        ofereix_fluixes(f, b, pendents, per_triar)
    finally:
        for t in pendents:                  # (les d'una que al final ha sortit, o si s'ha aturat)
            for o in t.pop("_reserva", None) or []:
                opcions_mod._fora(o["path"])
        shutil.rmtree(tmp, ignore_errors=True)
        biblioteca.desa_cau()
        from .llistes import ja_no_falten
        ja_no_falten([t.get("clau") for t in b.fets] + [g["objectiu"].get("clau") for g in per_triar])

    b.com_ha_acabat(per_triar)
    fallats = [t for t in pendents if not t.get("_ok") and not t.get("_confirmar")]
    f.say("")
    f.say("   Baixades i etiquetades: %d" % len(b.fets))
    if per_triar:
        n = sum(1 for g in per_triar if g["opcions"][0].get("fluixa"))
        f.say("   Per triar:              %d%s" % (len(per_triar), "  (%d nomes amb menys qualitat de la que demanes)" % n if n else ""))
    f.say("   No trobades:            %d" % len(fallats))
    f.say("   Rebutjades:             %d" % len(b.rebutjats))
    if b.fets and not (opcions or {}).get("festa"):
        from . import noves      # per a Revisar les noves: que les propostes ja hi siguin
        noves.precalcula(f)
    escriu_report(
        f, "Baixar",
        [("Es buscaven", len(pendents)), ("Baixades i OK", len(b.fets)), ("NO trobades", len(fallats)),
         ("Rebutjades", len(b.rebutjats))],
        (opcions.get("seccions") or []) +
        [("NO S'HAN POGUT BAIXAR",
          "Ningu les comparteix ara mateix en mp3 %d kbps. Torna-ho a provar mes tard\n"
          "(al vespre i el cap de setmana hi ha mes gent connectada), o busca-les a ma." % b.min_br,
          ["   [%-14s] %s - %s" % ((t.get("llista") or "")[:14], ", ".join(t["artists"]), t["title"])
           for t in fallats]),
         ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)",
          "Aquestes es poden baixar gratis pero l'artista demana seguir-lo abans:",
          ["   %s - %s\n        %s" % (", ".join(g["artists"]), g["title"], g["gate"]) for g in b.gates] or None),
         ("PER TRIAR  (trobades amb un nom mes simple, o amb menys qualitat: tria la bona a Activitat)", "",
          ["   %s - %s\n%s" % (", ".join(g["objectiu"]["artists"]), g["objectiu"]["title"],
                            "\n".join("        - %s  (cerca: %s)%s" % (o["nom_original"], o["cerca"], "  %.1f kHz, %s kbps" % (
                                o.get("khz") or 0, o.get("br") or "?") if o.get("fluixa") else "") for o in g["opcions"]))
           for g in per_triar] or None),
         ("REBUTJADES  (esborrades)", "",
          ["   %s\n        motiu: %s%s" % (r["nom"], r["motiu"], ("\n        despres: " + r["despres"]) if r.get("despres") else "")
           for r in b.rebutjats]),
         ("BAIXADES CORRECTAMENT", "Recorda posar-hi l'energia (+1..+5) a l'Album i el genere.",
          ["   %s - %s%s" % (", ".join(t["artists"]), t["title"], "   (%s)" % t["_avis"] if t.get("_avis") else "")
           for t in b.fets])])
    return {"fets": [_feta(t) for t in b.fets],
            "fallats": [track_publica(t) for t in fallats],
            "rebutjats": b.rebutjats, "gates": b.gates, "per_triar": per_triar, "demanades": demanades}


# ---------------------------------------------------------------------------
#  CERCA MES SIMPLE (per tandes) -> PER CONFIRMAR
# ---------------------------------------------------------------------------
# Sovint el sockseek no troba una canco perque la busca amb el nom exacte d'Spotify
# ("Kase.O, SFDK - Ringui Dingui - con SFDK"), i a Soulseek el fitxer es diu d'una
# altra manera. Aqui es torna a buscar amb noms cada cop mes simples. Com que pot
# sortir una altra canco, el que es troba no va a 1 Noves: va a una carpeta amagada
# i l'usuari l'escolta i l'accepta (o la descarta) a Activitat.
_COLETES = re.compile(r'\s+-\s+(radio|original|extended|club|single|album|clean|explicit|edit|version|'
                      r'remaster|remastered|mono|stereo|\d{4}).*$', re.I)


def titol_simple(titol):
    t = re.sub(r'\.(mp3|wav|flac)$', '', titol or "", flags=re.I)
    t = _COLETES.sub("", t)
    t = re.sub(r'\s+-\s+(con|with|feat\.?|ft\.?)\s+.*$', '', t, flags=re.I)
    if not t.lstrip().startswith(("(", "[")):
        t = re.sub(r'\s*[\(\[].*$', '', t)               # "(with ...)", "[Remix]" al final, fora
    t = re.sub(r'[\(\)\[\]:;,.!?¡¿"_|/]+', ' ', t)
    t = re.sub(r'\s+-\s+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def consulta_csv(t):
    """Com es busca a la primera passada (artista, titol). Amb el nom exacte d'Spotify
       ("Tom Hall, Youan - Trust In Me - Radio Edit") Soulseek sovint no torna RES: a
       la cerca hi han de ser totes les paraules. Aqui: nomes el primer artista i el
       titol sense coletes (Radio Edit, Remastered, "with ...", "con ..."). El remix es
       mante ("Pasilda - Inpetto Remix" -> "Pasilda (Inpetto Remix)"). La durada d'Spotify
       segueix anant al CSV, i el sockseek prefereix la versio que dura el mateix."""
    tit = t["title"] or ""
    tit = re.sub(r'\s*[\(\[](?:with|feat\.?|ft\.?|con)\s[^\)\]]*[\)\]]', '', tit, flags=re.I)
    tit = re.sub(r'\s+-\s+(?:con|with|feat\.?|ft\.?)\s+.*$', '', tit, flags=re.I)
    tit = _COLETES.sub("", tit)
    tit = re.sub(r'\s+-\s+([^-]*\b(?:remix|mix|rework|bootleg|dub|edit|vip|version)\b[^-]*)$', r' (\1)', tit,
                 flags=re.I)
    tit = re.sub(r'\s+', ' ', tit).strip() or t["title"]
    return primer_artista(t["artists"]) or ", ".join(t["artists"]), tit


def consulta_simple(t):
    """La segona passada (artista, titol): sense accents, signes ni el que va entre parentesis,
       pero amb el nom de qui fa el remix si es un remix (si no, sortiria l'original)."""
    tit = titol_simple(re.sub(r'\s+-\s+[^-]*\b(remix|mix|rework|bootleg|dub|edit|vip|version)\b[^-]*$', '',
                              t["title"] or "", flags=re.I))
    de = versio_de(t["title"])
    if de:
        paraules = [w for w in brut(t["title"]).split() if w in de]
        tit = " ".join([tit] + paraules + ([] if "remix" in de else ["remix"] if re.search(
            r'\b(remix|rmx)\b', t["title"], re.I) else []))
    return sa(primer_artista(t["artists"], curt=True)) or primer_artista(t["artists"]), sa(tit).strip() or t["title"]


def _vell(fitxer, segons=40):
    """Un fitxer que fa estona que hi es: si el sockseek encara no ha dit de quina canco es, ja no ho dira."""
    try:
        return time.time() - os.path.getmtime(fitxer) > segons
    except OSError:
        return True


def primer_artista(artistes, curt=False):
    """El primer artista (Spotify ja els dona separats: "Earth, Wind & Fire" es un de sol).
       curt=True: nomes fins a la primera coma o & (com feia el reintent de sempre)."""
    a = re.split(r'\s+(?:feat\.?|ft\.?)\s+', (artistes or [""])[0], flags=re.I)[0].strip()
    return re.split(r'\s*[,&]\s*', a)[0].strip() if curt else a


def tandes(t):
    """Les cerques, de mes concreta a mes simple. Sense repetir."""
    tit = titol_simple(t["title"])
    out = []
    for art in (primer_artista(t["artists"]), primer_artista(t["artists"], curt=True)):
        q = tit if sa(tit).startswith(sa(art)) else "%s %s" % (art, tit)   # "Stars On 45 - Stars On 45..."
        out += [q, sa(q)]
    # "MALAMENTE - Cap.1: Augurio" nomes es diu aixi a Spotify; "T.N.T." a Soulseek es "TNT"
    curt = titol_simple(re.split(r'\s+-\s+', iguala(t["title"]))[0])
    if curt and sa(curt) != sa(tit) and not versio_de(t["title"]):
        q = "%s %s" % (primer_artista(t["artists"], curt=True), curt)
        out += [q, sa(q)]
    if len(tit.split()) >= 2 and len(tit) >= 8:          # nomes el titol: el mes arriscat, l'ultim
        out.append(tit)
    vist, net = set(), []
    for q in out:
        q = re.sub(r'\s+', ' ', q).strip()
        if q and q.lower() not in vist:
            vist.add(q.lower())
            net.append(q)
    return net


def _semblanca(fitxer, t):
    """Com de segur es que el fitxer es la canco: 'alta', 'mitjana' o 'baixa'."""
    stem = os.path.splitext(os.path.basename(fitxer))[0]
    art, tit = _tags_fitxer(fitxer)
    fk = keys_from(tit or stem) | keys_from(stem) | {sa(titol_simple(tit or stem))}
    fa = atoks_tot(art) | atoks_tot(stem)
    punts = (2 if fk & (keys_titol(t["title"]) | {sa(titol_simple(t["title"]))}) else 0) + \
            (1 if fa & atoks_de(t["artists"]) else 0)
    dur, dt = _durada(fitxer), t.get("dur") or 0
    durada_ok = bool(dur and dt and abs(dur - dt) <= 8)
    if punts >= 3 and (durada_ok or not dt):
        return "alta"
    return "mitjana" if punts >= 2 or durada_ok else "baixa"


def _ordre_candidat(r, t):
    """Primer els que duren el mateix i porten l'artista: hi ha mes possibilitats que sigui la bona."""
    dur, dt = r.get("durada") or 0, t.get("dur") or 0
    fora = 0 if dur and dt and abs(dur - dt) <= 3 else 1 if not dur or not dt or abs(dur - dt) <= 8 else 2
    amb = bool(atoks_de(t["artists"]) & atoks_tot(r.get("nom") or ""))
    return (fora, not amb, not r.get("lliure"), -(r.get("velocitat") or 0))


def d_un_altre(nom, claus):
    """"Tierra Santa - 03 - Solo se vive una vez": el nom diu ben clar que es d'un altre artista (report del 27/12: sortia
       com a opcio d'una d'Afro Nation). Per a quan l'artista no surt enlloc i nomes quadren el titol i la durada."""
    a, tit = art_tit_de_nom(nom or "")
    paraules = [w for w in brut(a).split() if not w.isdigit()]
    return bool(paraules and set(paraules) - {"unknown", "artist", "track", "va", "various", "artists", "desconegut", "pista"}
                and claus & keys_from(re.sub(r"^[\d\s.\-_]+", "", tit)))


def ofereix_fluixes(f, b, tracks, per_triar):
    """Les que nomes han sortit amb menys qualitat de la que demanes: tries si la vols igualment (i ja la milloraras
       amb Tornar a buscar)."""
    dites = False
    for t in tracks:
        ops = t.get("_reserva") or []
        if not ops or t.get("_ok") or t.get("_confirmar"):
            continue
        b.refresca()
        # has baixat el minim mentre baixava: ara potser ja val
        bona = next((o for o in ops if b.esp is not None and (o["khz"] or 0) >= b.min_khz and (not o["br"] or o["br"] >= b.min_br - 5)
                     and _semblanca(o["path"], t) == "alta" and revisa_versio(o["path"], t) == ("", "")), None)
        if bona and b.a_nou(bona["path"], t, khz=bona["khz"]):
            continue
        ops = t["_reserva"] = [o for o in ops if os.path.isfile(o["path"])]
        if not ops:
            continue
        if not dites:
            f.say("")
            f.say("== No arriben a la qualitat que demanes, pero les pots triar igualment ==")
            dites = True
        _registra_opcions(t, ops, per_triar)
        t["_fluixa"] = True
        f.say("   ??  %s - %s: %s" % (", ".join(t["artists"]), t["title"],
                                     ", ".join("%.1f kHz" % o["khz"] if o["khz"] else "%s kbps" % o["br"] for o in ops)))


def _registra_opcions(t, ops, per_triar):
    for o in ops:
        o.pop("_mida", None)
        o["semblanca"] = _semblanca(o["path"], t)
        altra = revisa_versio(o["path"], t, o["nom_original"])[0]
        if altra:                 # un remix o un directe de la mateixa canco no pot sortir el primer
            o["semblanca"], o["altra"] = "baixa", altra
    ordre = {"alta": 0, "mitjana": 1, "baixa": 2}
    ops.sort(key=lambda o: (bool(o.get("fluixa")), ordre.get(o["semblanca"], 3)))
    g = {"grup": "b:" + t["clau"], "tipus": "baixar", "objectiu": track_publica(t), "opcions": ops}
    opcions.registra(g["grup"], "baixar", g["objectiu"], ops)
    per_triar.append(g)
    t["_confirmar"], t["_reserva"] = True, []


def cerca_simple(f, b, ss, falten, per_triar):
    """Les que no han sortit amb el nom exacte: per tandes amb noms mes simples, fins a
       3 opcions diferents de cadascuna perque l'usuari tri la bona (opcions.py)."""
    f.say("")
    f.say("== Buscant amb noms mes simples les %d que no han sortit ==" % len(falten))
    f.say("   El que surti pot no ser la canco exacta: et dono fins a %d opcions per triar." % opcions.N)

    def una(_i, t):
        claus = keys_titol(t["title"]) | {sa(titol_simple(t["title"]))}

        def sembla(r, t=t, claus=claus):
            nom = os.path.splitext(r.get("nom") or "")[0]
            if not (claus & (keys_from(nom) | {sa(titol_simple(nom))}) or sa(titol_simple(t["title"])) in sa(nom)):
                return False
            dur, dt = r.get("durada") or 0, t.get("dur") or 0
            if dur and dt and abs(dur - dt) > 45:                 # una altra versio molt diferent, no
                return False
            # l'artista ha de sortir al nom o a les carpetes ("Oques Grasses\\Fruit del Deliri\\03 - Gossejar");
            # si no hi es (cerca nomes pel titol: "La jungla" de qualsevol), nomes si dura el mateix
            if atoks_de(t["artists"]) & atoks_tot(r.get("fitxer") or r.get("nom") or ""):
                return True
            return bool(dur and dt and abs(dur - dt) <= 3) and not d_un_altre(r.get("nom"), claus)

        def certa(p, t=t):
            return _semblanca(p, t) == "alta" and revisa_versio(p, t) == ("", "")
        trobades = yield from opcions.passos(f, tandes(t), b, filtre=sembla, grup="b:" + t["clau"], certa=certa,
                                 ordre=lambda r, t=t: _ordre_candidat(r, t), mides=t.get("_mides") or (),
                                 fluixes=lambda khz: True)
        for o in trobades:
            if o.get("fluixa"):
                b.guarda_fluixa(t, o["path"], o["nom_original"], o["br"], o["khz"], o["cerca"], o["usuari"])
        trobades = [o for o in trobades if not o.get("fluixa")]
        if not trobades:                      # si tampoc es a SoundCloud, ja s'oferiran (ofereix_fluixes)
            return
        if trobades[0].get("certa"):          # no cal que la triis: artista, titol, durada i qualitat quadren
            if b.a_nou(trobades[0]["path"], t, khz=trobades[0].get("khz")):
                return
            trobades = [o for o in trobades if os.path.isfile(o["path"])]
            if not trobades:
                return
        fluixes = t.get("_reserva") or []
        lloc = opcions.N - len(trobades)
        for o in fluixes[lloc:]:
            opcions._fora(o["path"])
        trobades += fluixes[:lloc]
        _registra_opcions(t, trobades, per_triar)
        f.say("   ??  %s - %s: %d opcions (%s)" % (", ".join(t["artists"]), t["title"], len(trobades),
                                                 ", ".join(o["nom_original"] for o in trobades)))
    opcions.en_grup(f, ss, falten, una)
    f.progres(len(falten), len(falten), "")


def _soundcloud(f, b, tracks, tmp):
    from . import soundcloud
    ff = _ffmpeg()
    for i, t in enumerate(tracks, 1):
        f.comprova()
        art = ", ".join(t["artists"])
        q = "%s %s" % (re.split(r'[,&]', art)[0].strip(), titol_net(t["title"]))
        f.progres(text="SoundCloud: " + q)
        try:
            res = soundcloud.cerca(q, 20)
        except Exception as e:
            f.say("   SoundCloud no respon (%s). Ho deixo correr." % e)
            return
        desc, gates = soundcloud.tria(res, t["artists"], t["title"], t.get("dur") or 0)
        if desc:
            f.say("   [%d/%d] %s -> %s" % (i, len(tracks), q, desc["titol_sc"]))
            try:
                path = soundcloud.baixa(desc, tmp, ff, b.min_br)
            except Exception as e:
                f.say("        no s'ha pogut baixar: %s" % e)
                continue
            if b.esp is not None:
                ok, tall = b.esp.es_bona(path, b.min_khz)
                if not ok:
                    b.rebutja(path, "SoundCloud: " + ("tallada a %.1f kHz" % tall if tall else "el fitxer no es pot sentir"),
                              t, tall, guarda=bool(tall))
                    continue
            b.a_nou(path, t)
        else:
            for g in gates:
                b.gates.append({"artists": g["artists"], "title": g["title"], "gate": g["gate"],
                                "url": g["url"], "per": "%s - %s" % (art, t["title"])})
            if gates:
                f.say("   [%d/%d] %s -> nomes amb descarrega 'gate' (a ma)" % (i, len(tracks), q))


def baixa_resultat(f, link, track=None, opcions=None):
    """Baixa un resultat concret de Soulseek i el deixa a _NOU etiquetat."""
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    tmp = os.path.join(b.k["noves"], "_tmp")
    os.makedirs(tmp, exist_ok=True)
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Baixant %s ==" % link)
            path = ss.baixa_link(link, tmp)
        if not path:
            raise RuntimeError("No s'ha pogut baixar (l'usuari s'ha desconnectat o te la cua plena). "
                               "Prova un altre resultat.")
        if not track:
            a, t = _tags_fitxer(path)
            if not t:
                a, t = art_tit_de_nom(path)
            track = {"artists": [a] if a else ["?"], "title": t, "year": "", "cover": "", "dur": _durada(path)}
        track = dict(track)
        if not path.lower().endswith(".mp3"):
            f.say("   Atencio: no es mp3 (%s). El deixo a _NOU sense etiquetar." % os.path.splitext(path)[1])
            desti = mou(path, b.k["noves"])
            return {"path": desti}
        desti = b.a_nou(path, track)
        if b.esp is not None and desti:
            t = b.esp.talla_khz(desti)
            f.say("   Tall de frequencies: %s" % (("%.1f kHz" % t) if t else "no mesurable"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"path": desti, "rebutjats": b.rebutjats}


# ---------------------------------------------------------------------------
#  POSAR-SE AL DIA (el boto d'Inici i la baixada programada: la mateixa feina)
# ---------------------------------------------------------------------------
def automatic(f, soundcloud=None, sense_finestra=False):
    """Mira les llistes marcades i baixa tot el que hi falta (menys les ignorades, les que ja
       tenen opcions per triar i les que tens en una altra versio). Torna el mateix que baixar()
       i les llistes que no s'han pogut llegir. sense_finestra: no hi ha ningu, res de logins."""
    f.sense_finestra = sense_finestra
    biblioteca.comprova_carpetes()
    cfg = config.carrega()
    ids = cfg["llistes"]["seleccionades"]
    buit = {"fets": [], "fallats": [], "rebutjats": [], "gates": [], "per_triar": [], "demanades": []}
    if not ids:
        f.say("No hi ha cap llista marcada (Llistes d'Spotify). Res a fer.")
        return dict(buit, sense_llistes=True)
    r = compara(f, ids)
    no_llegides = [{"nom": l["nom"], "error": l["error"]} for l in r["llistes"] if l["error"]]
    pend = [t for l in r["llistes"] for t in l["falten"]
            if not (t["ignorada"] or t["repetida"] or t["per_triar"] or t["altra_versio"])]
    if not pend:
        f.say("   No falta res: ho tens tot.")
        return dict(buit, no_llegides=no_llegides)
    if soundcloud is None:
        soundcloud = cfg["fonts"].get("soundcloud", True)
    f.say("")
    return dict(baixar(f, pend, {"soundcloud": soundcloud}), no_llegides=no_llegides)


def _genere_original(path):
    """El genere que portava el fitxer tal com l'ha compartit l'altre usuari (sovint d'una
       botiga per a DJs: "Afro House", "Melodic House & Techno"). Es llegeix abans d'etiquetar."""
    try:
        from mutagen import File as MFile
        a = MFile(path, easy=True)
        return "; ".join(a.get("genre") or []) if a is not None else ""
    except Exception:          # noqa: BLE001
        return ""
