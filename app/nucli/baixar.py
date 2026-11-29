# -*- coding: utf-8 -*-
"""
Baixar: de Soulseek (i SoundCloud) a "1 Noves", amb el control de qualitat.
Tambe la baixada d'un resultat triat a ma i la baixada programada.
"""
import os
import re
import shutil
import threading
import time

from . import biblioteca, config, dades, etiquetes
from .feines import escriu_report
from .soulseek import Sockseek, fitxers_mp3
from .text import art_tit_de_nom, atoks, clau_canco, keys_from, netexja, titol_net
from .comu import (_bitrate, _carpetes, _durada, _espectre, _ffmpeg, _spotify_si_pot,
                   _tags_fitxer, mou, qualitat_tupla, track_publica)
from .llistes import compara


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
        self.fets, self.rebutjats, self.reintentar, self.gates = [], [], [], []

    def rebutja(self, fitxer, motiu):
        """Una baixada que no passa el control: s'esborra (nomes en queda el motiu)."""
        try:
            os.remove(fitxer)
        except Exception:
            pass
        self.rebutjats.append({"nom": os.path.basename(fitxer), "motiu": motiu})
        self.f.say("   xx  %s  (%s)" % (os.path.basename(fitxer), motiu))

    def coincideix(self, path, tracks):
        stem = os.path.splitext(os.path.basename(path))[0]
        art, tit = _tags_fitxer(path)
        fk = keys_from(tit or stem) | keys_from(stem)
        fa = atoks(art) | atoks(stem)
        millor, punts = None, 0
        for t in tracks:
            if t.get("_ok"):
                continue
            p = (2 if fk & keys_from(t["title"]) else 0) + (1 if fa & atoks(" ".join(t["artists"])) else 0)
            if p > punts:
                millor, punts = t, p
        return millor if punts >= 2 else None

    def processa(self, fitxer, pendents):
        """Un fitxer acabat de baixar: filtres, a quina canco correspon, etiquetes, a _NOU."""
        br = _bitrate(fitxer)
        if br and br < self.min_br - 5:
            return self.rebutja(fitxer, "%d kbps, per sota de %d" % (br, self.min_br))
        t = self.coincideix(fitxer, pendents)
        if self.esp is not None:
            ok, tall = self.esp.es_bona(fitxer, self.min_khz)
            if not ok:
                self.rebutja(fitxer, "tallada a %.1f kHz (per sota de %.0f): possible fake" % (tall, self.min_khz))
                if t is not None:
                    self.reintentar.append(t)
                return
        if t is None:
            return self.rebutja(fitxer, "no se a quina canco de la llista correspon")
        self.a_nou(fitxer, t)

    def a_nou(self, fitxer, t, carpeta=None, prefix=""):
        carpeta = carpeta or self.k["noves"]
        artist = ", ".join(t["artists"])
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
        nom = netexja("%s%s - %s" % (prefix + " " if prefix else "", artist, t["title"])) + ".mp3"
        desti = os.path.join(carpeta, nom)
        os.makedirs(carpeta, exist_ok=True)
        if os.path.exists(desti):
            if qualitat_tupla(fitxer, self.esp) > qualitat_tupla(desti, self.esp):
                try:
                    os.remove(desti)
                except Exception:
                    pass
                self.f.say("   ~~  %s  (substitueixo la copia anterior, de menys qualitat)" % nom)
            else:
                return self.rebutja(fitxer, "duplicat: ja hi ha una copia igual o millor")
        try:
            shutil.move(fitxer, desti)
        except Exception as e:
            self.rebutjats.append({"nom": os.path.basename(fitxer), "motiu": "no he pogut moure-la: %s" % e,
                                   "path": fitxer})
            return
        try:
            cover = t.get("_coverbytes") or dades.baixa_caratula(t.get("cover", ""))
            etiquetes.escriu_nova(desti, artist, t["title"], t.get("year"), cover, prefix_remix=prefix)
            self.f.say("   OK  %s" % nom)
        except Exception as e:
            self.f.say("   ??  %s  (baixada be, pero no he pogut etiquetar-la: %s)" % (nom, e))
        t["_ok"] = True
        t["_path"] = desti
        self.fets.append(t)
        if self.esp is not None:
            try:
                t["_khz"] = self.esp.talla_khz(desti)
                biblioteca.desa_khz(desti, t["_khz"])
            except Exception:
                pass
        return desti


def baixar(f, tracks, opcions=None):
    """Baixa les cancons 'tracks' (de compara() o de la cerca a ma)."""
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    pendents = [dict(t) for t in tracks]
    for t in pendents:
        t.setdefault("clau", clau_canco(t["artists"], t["title"]))
    if not pendents:
        f.say("   No hi ha res a baixar.")
        return {"fets": [], "fallats": [], "rebutjats": [], "gates": []}
    usar_sc = opcions.get("soundcloud", cfg["fonts"].get("soundcloud", True))
    # el que ja s'ha baixat es veu a mesura; si s'atura, les que falten son "no baixades"
    f.parcial = lambda: {
        "fets": [track_publica(t) | {"path": t.get("_path"), "khz": t.get("_khz")} for t in b.fets],
        "fallats": [track_publica(t) for t in pendents if not t.get("_ok")] if f.aturant else [],
        "rebutjats": b.rebutjats, "gates": b.gates,
        "pendents": sum(1 for t in pendents if not t.get("_ok"))}
    tmp = os.path.join(k["noves"], "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Baixant %d cancons de Soulseek (nomes mp3 %d kbps) ==" % (len(pendents), b.min_br))
            f.say("   Cada canco s'etiqueta i va a _NOU tan bon punt acaba de baixar-se.")
            if b.esp is not None:
                f.say("   Filtre de qualitat actiu: si una surt tallada per sota de %.0f kHz," % b.min_khz)
                f.say("   la rebutjo i despres en provo una altra font.")
            f.say("")
            f.progres(0, len(pendents), "Buscant a Soulseek")
            vistos = set()

            def passa_les_llestes(final=False):
                for fitxer in fitxers_mp3(tmp):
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
                        b.processa(fitxer, pendents)
                    except Exception as e:
                        f.say("   !! %s: %s" % (os.path.basename(fitxer), e))
                    f.progres(len(b.fets) + len(b.rebutjats), len(pendents))

            def en_linia(line):
                f.say("   | " + line)
                l = line.strip()
                if l and len(l) < 160:
                    f.progres(text=l)

            res = {}
            fil = threading.Thread(target=lambda: res.setdefault("r", ss.baixa_llista(pendents, tmp, en_linia)),
                                   daemon=True)
            fil.start()
            while fil.is_alive():
                passa_les_llestes()
                fil.join(2)
            passa_les_llestes(final=True)
            f.comprova()
            codi, sortida = res.get("r") or (None, "")
            if codi not in (0, None) and not b.fets and not b.rebutjats:
                ultimes = [l for l in (sortida or "").splitlines() if l.strip()][-3:]
                raise RuntimeError(
                    "El sockseek s'ha aturat sense baixar res (codi %s). Normalment es l'usuari o la "
                    "contrasenya de Soulseek, o un altre programa connectat amb el mateix usuari.%s"
                    % (codi, ("\nEl que ha dit: " + " | ".join(ultimes)) if ultimes else ""))

            # --- les tallades: provar altres fonts ---
            if b.esp is not None and b.reintentar:
                feina = []
                vist = set()
                for t in b.reintentar:
                    if t.get("_ok") or t["clau"] in vist:
                        continue
                    vist.add(t["clau"])
                    feina.append(t)
                if feina:
                    f.say("")
                    f.say("== Reintentant %d cancons tallades amb altres fonts ==" % len(feina))
                    for i, t in enumerate(feina, 1):
                        f.comprova()
                        primer = re.split(r'[,&]', t["artists"][0])[0].strip()
                        query = "%s %s" % (primer, titol_net(t["title"]))
                        f.say("   [%d/%d] %s - %s" % (i, len(feina), primer, t["title"]))
                        f.progres(text="Reintent: %s" % query)
                        nou, tall = ss.baixa_millor_font(query, tmp, b.min_khz,
                                                         int(cfg["qualitat"]["reintents_maxims"]), b.esp)
                        if nou:
                            b.a_nou(nou, t)
                        else:
                            f.say("        cap font arriba a %.0f kHz%s" % (
                                b.min_khz, (" (la millor: %.1f kHz)" % tall) if tall else ""))

        # --- SoundCloud per a les que no han sortit ---
        if usar_sc:
            falten = [t for t in pendents if not t.get("_ok")]
            if falten:
                f.say("")
                f.say("== Buscant a SoundCloud les %d que no han sortit (nomes descarregues obertes) ==" % len(falten))
                _soundcloud(f, b, falten, tmp, remix=False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        biblioteca.desa_cau()

    fallats = [t for t in pendents if not t.get("_ok")]
    f.say("")
    f.say("   Baixades i etiquetades: %d" % len(b.fets))
    f.say("   No trobades:            %d" % len(fallats))
    f.say("   Rebutjades:             %d" % len(b.rebutjats))
    escriu_report(
        f, "Baixar",
        [("Es buscaven", len(pendents)), ("Baixades i OK", len(b.fets)), ("NO trobades", len(fallats)),
         ("Rebutjades", len(b.rebutjats))],
        [("NO S'HAN POGUT BAIXAR",
          "Ningu les comparteix ara mateix en mp3 %d kbps. Torna-ho a provar mes tard\n"
          "(al vespre i el cap de setmana hi ha mes gent connectada), o busca-les a ma." % b.min_br,
          ["   [%-14s] %s - %s" % ((t.get("llista") or "")[:14], ", ".join(t["artists"]), t["title"])
           for t in fallats]),
         ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)",
          "Aquestes es poden baixar gratis pero l'artista demana seguir-lo abans:",
          ["   %s - %s\n        %s" % (", ".join(g["artists"]), g["title"], g["gate"]) for g in b.gates] or None),
         ("REBUTJADES  (esborrades)", "",
          ["   %s\n        motiu: %s" % (r["nom"], r["motiu"]) for r in b.rebutjats]),
         ("BAIXADES CORRECTAMENT", "Recorda posar-hi l'energia (+0..+4) a l'Album i el genere.",
          ["   %s - %s" % (", ".join(t["artists"]), t["title"]) for t in b.fets])])
    return {"fets": [track_publica(t) | {"path": t.get("_path"), "khz": t.get("_khz")} for t in b.fets],
            "fallats": [track_publica(t) for t in fallats],
            "rebutjats": b.rebutjats, "gates": b.gates}


def _soundcloud(f, b, tracks, tmp, remix=False, carpeta=None, prefix=""):
    from . import soundcloud
    ff = _ffmpeg()
    for i, t in enumerate(tracks, 1):
        f.comprova()
        art = ", ".join(t["artists"])
        q = "%s %s%s" % (re.split(r'[,&]', art)[0].strip(), titol_net(t["title"]), " remix" if remix else "")
        f.progres(text="SoundCloud: " + q)
        try:
            res = soundcloud.cerca(q, 20)
        except Exception as e:
            f.say("   SoundCloud no respon (%s). Ho deixo correr." % e)
            return
        desc, gates = soundcloud.tria(res, t["artists"], t["title"], t.get("dur") or 0, remix=remix)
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
                    b.rebutja(path, "SoundCloud: tallada a %.1f kHz" % tall)
                    continue
            if remix:
                tr = {"artists": desc["artists"], "title": desc["title"], "year": "", "cover": desc["caratula"],
                      "dur": desc["dur"], "clau": clau_canco(desc["artists"], desc["title"])}
                b.a_nou(path, tr, carpeta, prefix)
                t["_ok"] = True
                t["_remix"] = tr
            else:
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
#  MODE AUTOMATIC (baixada programada)
# ---------------------------------------------------------------------------
def automatic(f):
    cfg = config.carrega()
    prog = cfg["programada"]
    ids = cfg["llistes"]["seleccionades"]
    if not ids:
        f.say("No hi ha cap llista marcada. Res a fer.")
        return {"fets": 0, "fallats": 0}
    r = compara(f, ids)
    pend = [t for l in r["llistes"] for t in l["falten"] if not t["ignorada"] and not t.get("repetida")]
    if not pend:
        return {"fets": 0, "fallats": 0}
    res = baixar(f, pend, {"soundcloud": prog.get("inclou_soundcloud", True)})
    return {"fets": len(res["fets"]), "fallats": len(res["fallats"])}
