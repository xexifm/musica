# -*- coding: utf-8 -*-
"""
Les accions del programa. Cada funcio rep la Feina (per explicar que fa i
poder-la aturar) i torna un dict amb el resultat per a la finestra.

Es la mateixa logica del musica.py antic, pero sense preguntes per consola:
el que abans era "s/n a cada canvi" ara es fa en dos passos (PROPOSAR ->
la finestra t'ho ensenya i tries -> APLICAR), i res no es fa en bloc sense
que ho hagis vist.
"""
import os
import re
import shutil
import threading
import time
from collections import defaultdict

from . import biblioteca, config, dades, etiquetes, sistema
from .feines import escriu_report
from .soulseek import Sockseek, fitxers_mp3
from .spotify import LIKED, ErrorSpotify, Spotify
from .text import (art_tit_de_nom, atoks, clau_canco, es_remix, keys_from, kt,
                   netexja, sa, titol_net, unic)


# ---------------------------------------------------------------------------
#  Utilitats
# ---------------------------------------------------------------------------
def _espectre():
    try:
        from . import espectre
        return espectre if espectre.disponible() else None
    except Exception:
        return None


def _ffmpeg():
    try:
        from . import espectre
        return espectre.ffmpeg_exe()
    except Exception:
        return None


def _carpetes(cfg):
    k = config.carpetes(cfg)
    if not k["musica"]:
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    return k


def _bitrate(path):
    try:
        from mutagen import File as MFile
        a = MFile(path)
        return int(getattr(a.info, "bitrate", 0) / 1000)
    except Exception:
        return 0


def _durada(path):
    try:
        from mutagen import File as MFile
        return round(getattr(MFile(path).info, "length", 0) or 0)
    except Exception:
        return 0


def _tags_fitxer(path):
    try:
        from mutagen import File as MFile
        a = MFile(path, easy=True)
        if a is not None:
            return (a.get('artist') or [''])[0], (a.get('title') or [''])[0]
    except Exception:
        pass
    return "", ""


def qualitat_tupla(path, esp):
    """(tall, bitrate, mida): com mes gran, millor."""
    t = None
    if esp is not None:
        t = biblioteca.khz_de(path)
        if t is None:
            t = esp.talla_khz(path)
            if t is not None:
                biblioteca.desa_khz(path, t)
    try:
        mida = os.path.getsize(path)
    except Exception:
        mida = 0
    return (t if t is not None else -1.0, _bitrate(path), mida)


def mou(orig, carpeta):
    os.makedirs(carpeta, exist_ok=True)
    desti = unic(os.path.join(carpeta, os.path.basename(orig)))
    shutil.move(orig, desti)
    return desti


def _spotify_si_pot(f, cfg):
    """Un client d'Spotify si hi ha credencials i permis; si no, None
       (llavors es tira d'iTunes i MusicBrainz)."""
    sp = Spotify(f, cfg)
    if not sp.te_credencials() or not cfg["spotify"].get("refresh_token"):
        return None
    try:
        sp.connecta(permet_login=False)
        return sp
    except Exception:
        return None


def track_publica(t):
    """Una canco per enviar a la finestra (sense res que no es pugui serialitzar)."""
    return {k: t.get(k) for k in ("id", "title", "artists", "album", "year", "cover",
                                  "cover_petita", "dur", "llista", "clau", "ignorada", "tens")}


# ---------------------------------------------------------------------------
#  Ignorades ("no me la tornis a proposar")
# ---------------------------------------------------------------------------
def ignorades():
    return config.llegeix_json(config.ruta_dades("ignorades.json"), {}) or {}


def ignora(tracks, si=True):
    d = ignorades()
    for t in tracks:
        k = t.get("clau") or clau_canco(t["artists"], t["title"])
        if si:
            d[k] = {"artistes": t["artists"], "titol": t["title"], "quan": time.strftime("%d/%m/%Y")}
        else:
            d.pop(k, None)
    config.escriu_json(config.ruta_dades("ignorades.json"), d)
    return d


# ---------------------------------------------------------------------------
#  LLISTES: llegir-les i comparar amb el que tens
# ---------------------------------------------------------------------------
def llistes_disponibles(f):
    """Totes les teves llistes d'Spotify + les afegides a ma + 'Cancons que m'agraden'."""
    cfg = config.carrega()
    sp = Spotify(f, cfg)
    f.say("== Llegint les teves llistes d'Spotify ==")
    llistes = sp.les_meves_llistes()
    vistes = {l["id"] for l in llistes}
    for m in cfg["llistes"]["manuals"]:
        if m["id"] not in vistes:
            llistes.append({"id": m["id"], "nom": m["nom"], "propietari": "", "meva": False,
                            "total": None, "imatge": "", "manual": True})
    llistes.insert(0, {"id": LIKED, "nom": "Cancons que m'agraden", "propietari": "", "meva": True,
                       "total": None, "imatge": "", "liked": True})
    noms = dict(cfg["llistes"]["noms"])
    for l in llistes:
        noms[l["id"]] = l["nom"]
    config.actualitza({"llistes": {"noms": noms}})
    f.say("   %d llistes" % (len(llistes) - 1))
    return {"llistes": llistes, "seleccionades": cfg["llistes"]["seleccionades"]}


def compara(f, ids):
    """Llegeix les llistes 'ids' i mira que en tens i que et falta."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    sp = Spotify(f, cfg)
    f.say("== Llegint les llistes d'Spotify ==")
    noms = cfg["llistes"]["noms"]
    dades_llistes = []
    for i, pid in enumerate(ids, 1):
        f.comprova()
        nom = noms.get(pid) or ("Cancons que m'agraden" if pid == LIKED else pid)
        f.progres(i - 1, len(ids), "Llegint " + nom)
        avis = ""
        try:
            tr, avis = sp.cancons_llista(pid)
        except ErrorSpotify as e:
            f.say("   [!] %s: %s" % (nom, e))
            if e.codi == 403:
                f.say("       Spotify no deixa llegir aquesta llista. Si no es teva, des del febrer del")
                f.say("       2026 nomes es pot llegir la pagina publica (fins a 100 cancons).")
            tr = []
        f.say("   %-24s %4d cancons%s" % (nom[:24], len(tr), ("   [!] " + avis) if avis else ""))
        dades_llistes.append((pid, nom, tr, avis))

    f.say("")
    f.say("== Mirant que ja tens ==")
    idx = biblioteca.index_actual(f, cfg)
    f.say("   %d fitxers a %s i %s" % (len(idx.items), os.path.basename(k["musica"]),
                                       os.path.basename(k["nou"] or "")))
    ign = ignorades()
    out, vistos, total_falten = [], set(), 0
    for pid, nom, tr, avis in dades_llistes:
        falten, tens = [], 0
        for t in tr:
            t["clau"] = clau_canco(t["artists"], t["title"])
            if idx.te(t["artists"], t["title"]):
                tens += 1
                continue
            t["llista"] = nom
            t["ignorada"] = t["clau"] in ign
            t["repetida"] = t["clau"] in vistos
            vistos.add(t["clau"])
            falten.append(track_publica(t) | {"repetida": t["repetida"]})
        n_pend = sum(1 for t in falten if not t["ignorada"] and not t["repetida"])
        total_falten += n_pend
        f.say("   %-24s en falten %3d de %3d" % (nom[:24], len(falten), len(tr)))
        out.append({"id": pid, "nom": nom, "total": len(tr), "tens": tens,
                    "falten": falten, "avis": avis})
    f.progres(len(ids), len(ids), "")
    f.say("")
    f.say("   TOTAL QUE ET FALTA: %d" % total_falten)
    config.escriu_json(config.ruta_dades("ultima_comparacio.json"), {
        "quan": time.time(),
        "llistes": [{"id": l["id"], "nom": l["nom"], "total": l["total"], "tens": l["tens"],
                     "falten": len([t for t in l["falten"] if not t["ignorada"]])} for l in out]})
    linies = []
    for l in out:
        for t in l["falten"]:
            if not t["ignorada"] and not t["repetida"]:
                linies.append("   [%-14s] %s - %s" % (l["nom"][:14], ", ".join(t["artists"]), t["title"]))
    escriu_report(f, "Mirar que falta", [("Llistes", len(out)), ("Et falten", total_falten)],
                  [("ET FALTEN", "", linies)])
    return {"llistes": out, "total_falten": total_falten}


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
        try:
            desti = mou(fitxer, self.k["rebutjats"])
        except Exception:
            desti = fitxer
        self.rebutjats.append({"nom": os.path.basename(fitxer), "motiu": motiu, "path": desti})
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
        carpeta = carpeta or self.k["nou"]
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
                biblioteca.desa_khz(desti, self.esp.talla_khz(desti))
            except Exception:
                pass
        return desti


def _prepara_nicotine(f, opcions):
    estava = False
    if opcions.get("tanca_nicotine") and sistema.nicotine_obert():
        estava = True
        f.say("   Tanco el Nicotine+ (comparteix el compte de Soulseek)...")
        sistema.tanca_nicotine()
    return estava


def _reobre_nicotine(f, estava, opcions):
    if estava and opcions.get("reobre_nicotine", True):
        f.say("   Torno a obrir el Nicotine+.")
        sistema.obre_nicotine()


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
    estava_nicotine = _prepara_nicotine(f, opcions)
    tmp = os.path.join(k["nou"], "_tmp")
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
        _reobre_nicotine(f, estava_nicotine, opcions)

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
         ("REBUTJADES  -> son a " + k["rebutjats"], "",
          ["   %s\n        motiu: %s" % (r["nom"], r["motiu"]) for r in b.rebutjats]),
         ("BAIXADES CORRECTAMENT", "Recorda posar-hi l'energia (+0..+4) a l'Album i el genere.",
          ["   %s - %s" % (", ".join(t["artists"]), t["title"]) for t in b.fets])])
    return {"fets": [track_publica(t) | {"path": t.get("_path")} for t in b.fets],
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


# ---------------------------------------------------------------------------
#  REMIXOS
# ---------------------------------------------------------------------------
def candidates_remix(f):
    """Cancons de la col.leccio que poden tenir remix (per triar-ne)."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    pref = cfg["etiquetes"]["prefix_remix"].upper()
    items = biblioteca.escaneja([k["musica"], k["nou"]], f)
    ja = set()
    if os.path.isdir(k["remixos"]):
        for fn in os.listdir(k["remixos"]):
            a, t = art_tit_de_nom(fn)
            ja.add(clau_canco(re.sub(r'^%s\s+' % re.escape(pref), '', a, flags=re.I), t))
    out = []
    for p, e in items:
        if os.path.normcase(k["remixos"]) in os.path.normcase(p):
            continue
        art, tit = e.get("a", ""), e.get("t", "")
        if not art or not tit or art.upper().startswith(pref) or es_remix(tit):
            continue
        out.append({"path": p, "artista": art, "titol": tit, "genere": e.get("g", ""),
                    "energia": biblioteca.energia(e.get("al")), "any": e.get("y", ""),
                    "te_remix": clau_canco(art, tit) in ja})
    out.sort(key=lambda x: (sa(x["artista"]), sa(x["titol"])))
    return {"cancons": out}


def remixos(f, cancons, opcions=None):
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    pref = cfg["etiquetes"]["prefix_remix"]
    usar_sc = opcions.get("soundcloud", cfg["fonts"].get("soundcloud", True))
    estava = _prepara_nicotine(f, opcions)
    tmp = os.path.join(k["nou"], "_tmp_remix")
    os.makedirs(tmp, exist_ok=True)
    fets, sense = [], []
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Buscant remixos de %d cancons ==" % len(cancons))
            for i, c in enumerate(cancons, 1):
                f.comprova()
                art, tit = c["artista"], c["titol"]
                primer = re.split(r'[,&]', art)[0].strip()
                query = "%s %s remix" % (primer, titol_net(tit))
                f.progres(i - 1, len(cancons), query)
                f.say("   [%d/%d] %s" % (i, len(cancons), query))
                path, _out = ss.baixa_cerca(query, tmp)
                ok = False
                if path:
                    if _bitrate(path) < b.min_br - 5:
                        b.rebutja(path, "el remix trobat no arriba a %d kbps" % b.min_br)
                    elif b.esp is not None and not b.esp.es_bona(path, b.min_khz)[0]:
                        b.rebutja(path, "remix tallat per sota de %.0f kHz" % b.min_khz)
                    else:
                        ra, rt = _tags_fitxer(path)
                        if not rt:
                            ra, rt = art_tit_de_nom(path)
                        ra = ra or primer
                        tr = {"artists": [ra], "title": rt, "year": "", "cover": "", "dur": _durada(path)}
                        desti = b.a_nou(path, tr, k["remixos"], pref)
                        if desti:
                            fets.append({"de": "%s - %s" % (art, tit), "nom": os.path.basename(desti), "path": desti})
                            ok = True
                if not ok:
                    sense.append(c)
        if usar_sc and sense:
            f.say("")
            f.say("== Provant a SoundCloud els %d sense remix ==" % len(sense))
            trs = [{"artists": [c["artista"]], "title": c["titol"], "dur": 0, "_c": c} for c in sense]
            _soundcloud(f, b, trs, tmp, remix=True, carpeta=k["remixos"], prefix=pref)
            for t in trs:
                if t.get("_ok"):
                    fets.append({"de": "%s - %s" % (t["_c"]["artista"], t["_c"]["titol"]),
                                 "nom": "%s %s - %s" % (pref, ", ".join(t["_remix"]["artists"]), t["_remix"]["title"]),
                                 "path": t["_remix"].get("_path")})
                    sense.remove(t["_c"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        _reobre_nicotine(f, estava, opcions)
    f.say("")
    f.say("   Remixos baixats: %d   sense remix: %d" % (len(fets), len(sense)))
    escriu_report(f, "Remixos", [("Cancons", len(cancons)), ("Remixos baixats", len(fets)),
                                 ("Sense remix", len(sense))],
                  [("REMIXOS BAIXATS  -> son a " + k["remixos"],
                    "El 'millor' es el millor resultat de Soulseek (usuaris rapids i amb poca cua),\n"
                    "no un ranquing de popularitat: compta que n'hauras de descartar uns quants.",
                    ["   %s\n        -> %s" % (x["de"], x["nom"]) for x in fets]),
                   ("SENSE REMIX", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in sense]),
                   ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)", "",
                    ["   %s\n        %s" % (g["per"], g["gate"]) for g in b.gates] or None)])
    return {"fets": fets, "sense": sense, "gates": b.gates, "rebutjats": b.rebutjats}


# ---------------------------------------------------------------------------
#  QUALITAT REAL (tall de frequencies) i MILLORS VERSIONS
# ---------------------------------------------------------------------------
def _arrel(cfg, quina):
    k = _carpetes(cfg)
    if quina in ("musica", "nou", "millors", "remixos"):
        return k[quina]
    if quina and os.path.isdir(quina):
        return quina
    raise RuntimeError("Carpeta desconeguda: %s" % quina)


def qualitat(f, quina, totes=False):
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Per mirar la qualitat real cal ffmpeg i numpy. Torna a obrir el programa "
                           "amb Musica.bat perque els instal.li.")
    cfg = config.carrega()
    arrel = _arrel(cfg, quina)
    minim = float(cfg["qualitat"]["khz_minim"])
    fitxers = biblioteca.fitxers_audio(arrel, nomes_mp3=True)
    f.say("== Comprovant la qualitat real de %d cancons (%s) ==" % (len(fitxers), arrel))
    f.say("   Descodifico un minut del centre de cada canco i miro on talla l'espectre.")
    f.say("   Les que ja havia mirat i no han canviat no es tornen a mirar.")
    out, mirades, noves = [], 0, 0
    try:
        for i, p in enumerate(fitxers, 1):
            f.comprova()
            f.progres(i - 1, len(fitxers), os.path.basename(p))
            e = biblioteca.info(p) or {}
            t = e.get("khz")
            if t is None:
                t = esp.talla_khz(p)
                biblioteca.desa_khz(p, t)
                noves += 1
                if noves % 25 == 0:
                    biblioteca.desa_cau()
            mirades += 1
            if totes or (t is not None and t < minim):
                art, tit = biblioteca.art_tit(p)
                out.append({"path": p, "nom": os.path.basename(p), "khz": t, "artista": art, "titol": tit,
                            "br": e.get("br", 0), "dubtosa": t is not None and t < minim})
    finally:
        biblioteca.desa_cau()
    out.sort(key=lambda x: (x["khz"] is None, x["khz"] or 0))
    dol = [x for x in out if x["dubtosa"]]
    f.progres(len(fitxers), len(fitxers), "")
    f.say("")
    f.say("   Sospitoses (< %.0f kHz): %d de %d" % (minim, len(dol), mirades))
    escriu_report(f, "Qualitat real", [("Mirades", mirades), ("Sospitoses", len(dol))],
                  [("CANCONS TALLADES  (per sota de %.0f kHz)" % minim,
                    "Poden ser recodificacions d'un mp3 pitjor. Obre-les amb l'Spek per veure-ho\n"
                    "i, si vols, busca'n una versio millor.",
                    ["   %5.1f kHz   %s" % (x["khz"], os.path.relpath(x["path"], arrel)) for x in dol])])
    return {"arrel": arrel, "minim": minim, "cancons": out, "mirades": mirades}


def qualitat_fitxers(f, paths):
    """El tall de frequencies de fitxers concrets (p. ex. enviats des de Mp3tag)."""
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Per mirar la qualitat real cal ffmpeg i numpy.")
    minim = float(config.carrega()["qualitat"]["khz_minim"])
    out = []
    try:
        for i, p in enumerate(paths, 1):
            f.comprova()
            f.progres(i - 1, len(paths), os.path.basename(p))
            t = esp.talla_khz(p)
            biblioteca.desa_khz(p, t)
            art, tit = biblioteca.art_tit(p)
            e = biblioteca.info(p) or {}
            out.append({"path": p, "nom": os.path.basename(p), "khz": t, "artista": art, "titol": tit,
                        "br": e.get("br", 0), "dubtosa": t is not None and t < minim})
            f.say("   %s  %s" % (("%5.1f kHz" % t) if t else "   ?    ", os.path.basename(p)))
    finally:
        biblioteca.desa_cau()
    return {"arrel": "", "minim": minim, "cancons": out, "mirades": len(out)}


def millors(f, paths, opcions=None):
    """Busca versions millors de 'paths'. Van a _MILLORS amb el mateix nom i etiquetes."""
    opcions = opcions or {}
    cfg = config.carrega()
    k = _carpetes(cfg)
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Cal ffmpeg i numpy per comparar la qualitat.")
    marge = float(cfg["qualitat"]["khz_marge_millora"])
    intents = int(cfg["qualitat"]["reintents_maxims"])
    estava = _prepara_nicotine(f, opcions)
    tmp = os.path.join(k["nou"], "_tmp_millors")
    os.makedirs(tmp, exist_ok=True)
    fets, sense = [], []
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Buscant millors versions de %d cancons ==" % len(paths))
            f.say("   Les que millorin van a %s amb el mateix nom i etiquetes; l'original no es toca." % k["millors"])
            for i, p in enumerate(paths, 1):
                f.comprova()
                t_vell = biblioteca.khz_de(p)
                if t_vell is None:
                    t_vell = esp.talla_khz(p) or 0
                art, tit = biblioteca.art_tit(p)
                f.progres(i - 1, len(paths), "%s - %s" % (art, tit))
                f.say("   [%d/%d] %.1f kHz  %s - %s" % (i, len(paths), t_vell, art, tit))
                query = "%s %s" % (re.split(r'[,&]', art)[0].strip(), titol_net(tit))
                objectiu = t_vell + marge
                nou, t_nou = ss.baixa_millor_font(query, tmp, objectiu, intents, esp)
                if not nou:
                    sense.append({"path": p, "nom": os.path.basename(p),
                                  "motiu": "cap versio supera els %.1f kHz%s" % (
                                      objectiu, (" (millor vista: %.1f)" % t_nou) if t_nou else "")})
                    continue
                t_nou = t_nou or esp.talla_khz(nou) or objectiu
                desti = os.path.join(k["millors"], os.path.basename(p))
                os.makedirs(k["millors"], exist_ok=True)
                if os.path.exists(desti):
                    os.remove(desti)
                shutil.move(nou, desti)
                try:
                    etiquetes.copia_etiquetes(p, desti)
                except Exception as e:
                    f.say("        (no he pogut copiar totes les etiquetes: %s)" % e)
                f.say("        -> %s   (%.1f -> %.1f kHz)" % (os.path.basename(desti), t_vell, t_nou))
                fets.append({"path": p, "nou": desti, "nom": os.path.basename(p), "abans": t_vell, "ara": t_nou})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        _reobre_nicotine(f, estava, opcions)
    escriu_report(f, "Millors versions", [("Buscades", len(paths)), ("Millorades", len(fets)),
                                          ("Sense millora", len(sense))],
                  [("MILLORES TROBADES  -> son a " + k["millors"],
                    "Duen el mateix nom i etiquetes que la teva. Si t'agraden, fes servir\n"
                    "'Substituir' (la teva va a _rebutjats) o arrossega-les a ma.",
                    ["   %s\n        %.1f kHz  ->  %.1f kHz" % (x["nom"], x["abans"], x["ara"]) for x in fets]),
                   ("SENSE MILLORA", "", ["   %-45s %s" % (x["nom"][:45], x["motiu"]) for x in sense])])
    return {"fets": fets, "sense": sense}


def substitueix_millors(f, parelles):
    """Posa la versio de _MILLORS al lloc de l'original (l'original va a _rebutjats)."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    n = 0
    for par in parelles:
        orig, nou = par["path"], par["nou"]
        if not (os.path.exists(orig) and os.path.exists(nou)):
            f.say("   (ja no hi es: %s)" % os.path.basename(orig))
            continue
        vell = mou(orig, k["rebutjats"])
        shutil.move(nou, orig)
        biblioteca.oblida(orig)
        f.say("   %s  (la vella: %s)" % (os.path.basename(orig), vell))
        n += 1
    biblioteca.desa_cau()
    return {"substituides": n}


# ---------------------------------------------------------------------------
#  ETIQUETAR: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
def etiquetar_proposa(f, quina, camps):
    cfg = config.carrega()
    k = _carpetes(cfg)
    arrel = _arrel(cfg, quina)
    es_nou = os.path.normcase(arrel).startswith(os.path.normcase(k["nou"])) if k["nou"] else False
    vol_tit = "titol" in camps and es_nou
    vol_any, vol_cover, vol_bros = "any" in camps, "caratula" in camps, "brossa" in camps
    llindar = float(cfg["etiquetes"]["llindar_titol"])
    sp = _spotify_si_pot(f, cfg) if (vol_any or vol_cover or vol_tit) else None
    if (vol_any or vol_cover or vol_tit) and sp is None:
        f.say("   (Sense Spotify connectat: busco a iTunes i MusicBrainz.)")
    fitxers = biblioteca.fitxers_audio(arrel, nomes_mp3=True)
    f.say("== Etiquetar: %d fitxers de %s ==" % (len(fitxers), arrel))
    f.say("   Nomes et proposo canvis; no toco res fins que no ho aprovis.")
    f.say("   Album (energia), genere, BPM i tonalitat no es toquen mai.")
    propostes = []
    caratules = {}
    remixos_dir = os.path.normcase(k["remixos"]) if k["remixos"] else "\0"
    for i, p in enumerate(fitxers, 1):
        f.comprova()
        f.progres(i - 1, len(fitxers), os.path.basename(p))
        art, tit = biblioteca.art_tit(p)
        if not art and not tit:
            continue
        dur = _durada(p)
        remix = os.path.normcase(p).startswith(remixos_dir)
        canvis = {}
        if vol_tit:
            cand, font = dades.identifica(sp, art, tit, dur, llindar=llindar)
            if cand:
                arts = cand["artists"]
                if art and (atoks(art) & atoks(" ".join(arts))) and not remix:
                    arts = [art]
                pa, pt = ", ".join(arts), cand["title"]
                if kt(pt) != kt(tit) or atoks(pa) != atoks(art):
                    canvis["titol"] = {"actual": "%s - %s" % (art, tit), "proposat": "%s - %s" % (pa, pt),
                                       "artista": pa, "titol": pt, "font": font}
        cur_y, cur_c = etiquetes.any_i_caratula(p)
        if vol_any or vol_cover:
            py, pc, font = dades.busca_dades(sp, art, tit, vol_any, vol_cover, dur,
                                             float(cfg["etiquetes"]["llindar_dades"]))
            if vol_any and py and py != cur_y:
                canvis["any"] = {"actual": cur_y, "proposat": py, "font": font}
            if vol_cover and pc and (not cur_c or not etiquetes.mateixa_imatge(cur_c, pc)):
                cid = "c%d" % len(caratules)
                caratules[cid] = pc
                canvis["caratula"] = {"actual": etiquetes.miniatura(cur_c) if cur_c else None,
                                      "proposat": etiquetes.miniatura(pc), "id": cid, "font": font}
        if vol_bros:
            br = etiquetes.brossa(p)
            if br:
                canvis["brossa"] = {"camps": br}
        if canvis:
            propostes.append({"path": p, "nom": os.path.basename(p), "artista": art, "titol": tit,
                              "remix": remix, "es_nou": es_nou, "canvis": canvis})
            f.say("   [%d/%d] %s - %s: %s" % (i, len(fitxers), art, tit, ", ".join(canvis)))
    f.progres(len(fitxers), len(fitxers), "")
    f.interna["caratules"] = caratules
    f.say("")
    f.say("   %d fitxers amb canvis proposats." % len(propostes))
    return {"propostes": propostes, "arrel": arrel, "feina_id": f.id}


def etiquetar_aplica(f, feina_proposta, decisions):
    """decisions: [{path, titol:bool, any:bool, caratula:bool, brossa:bool}]"""
    cfg = config.carrega()
    pref = cfg["etiquetes"]["prefix_remix"]
    res = feina_proposta.resultat or {}
    caratules = feina_proposta.interna.get("caratules", {})
    per_path = {p["path"]: p for p in res.get("propostes", [])}
    copia, fets = [], []
    for i, d in enumerate(decisions, 1):
        f.comprova()
        p = d["path"]
        prop = per_path.get(p)
        if not prop or not os.path.exists(p):
            continue
        c = prop["canvis"]
        f.progres(i - 1, len(decisions), prop["nom"])
        guarda = etiquetes.copia_frames(p)
        nt = na = ny = ncov = None
        if d.get("titol") and "titol" in c:
            nt = c["titol"]["titol"]
            na = ("%s %s" % (pref, c["titol"]["artista"])) if prop["remix"] else c["titol"]["artista"]
        if d.get("any") and "any" in c:
            ny = c["any"]["proposat"]
        if d.get("caratula") and "caratula" in c:
            ncov = caratules.get(c["caratula"]["id"])
        try:
            fet = etiquetes.aplica(p, nt, na, ny, ncov, bool(d.get("brossa") and "brossa" in c))
        except Exception as e:
            f.say("   !! %s: %s" % (prop["nom"], e))
            continue
        desti = p
        if nt and prop["es_nou"]:
            nom_bo = netexja("%s - %s" % (na, nt)) + ".mp3"
            if nom_bo.lower() != os.path.basename(p).lower():
                d2 = unic(os.path.join(os.path.dirname(p), nom_bo))
                try:
                    os.rename(p, d2)
                    desti = d2
                except Exception:
                    pass
        copia.append({"path": desti, "frames": guarda})
        f.say("   %s: %s%s" % (prop["nom"], ", ".join(fet), ("  ->  " + os.path.basename(desti)) if desti != p else ""))
        fets.append({"nom": os.path.basename(desti), "fet": fet})
    if copia:
        etiquetes.desa_backup(copia)
    f.say("")
    f.say("   Canviats: %d" % len(fets))
    escriu_report(f, "Etiquetar", [("Canviats", len(fets))],
                  [("FITXERS ETIQUETATS", "Album, genere, BPM i tonalitat no s'han tocat.",
                    ["   %s\n        - %s" % (x["nom"], ", ".join(x["fet"])) for x in fets])])
    return {"fets": fets}


# ---------------------------------------------------------------------------
#  DUPLICATS: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
def clau_duplicat(path):
    """Nomes la paraula 'remix' fa que dues cancons NO siguin duplicats."""
    art, tit = biblioteca.art_tit(path)
    tit = tit or os.path.splitext(os.path.basename(path))[0]
    low = sa(tit)
    if re.search(r'\bremix\b', low):
        s = re.sub(r'[\(\[]\s*(feat|ft|featuring|with|con)\b[^\)\]]*[\)\]]', ' ', low)
        s = re.sub(r'\s\b(feat|ft|featuring)\b\.?.*$', '', s)
        nucli = re.sub(r'[^a-z0-9]+', ' ', s).strip()
    else:
        nucli = kt(tit)
        n2 = re.sub(r'\s+', ' ', re.sub(r'\b(19|20)\d{2}\b', ' ', nucli)).strip()
        nucli = n2 or nucli
    return (nucli, "".join(sorted(atoks(art))))


def duplicats_proposa(f, quina):
    cfg = config.carrega()
    arrel = _arrel(cfg, quina)
    esp = _espectre()
    fitxers = biblioteca.fitxers_audio(arrel, nomes_mp3=True)
    biblioteca.escaneja([arrel], f)
    f.say("== Buscant duplicats a %s (%d fitxers) ==" % (arrel, len(fitxers)))
    if esp is None:
        f.say("   [!] Sense ffmpeg/numpy no puc mirar l'espectre: trio per bitrate i mida.")
    grups = defaultdict(list)
    for p in fitxers:
        grups[clau_duplicat(p)].append(p)
    multi = [g for g in grups.values() if len(g) > 1]
    out = []
    try:
        for i, g in enumerate(multi, 1):
            f.comprova()
            f.progres(i - 1, len(multi), os.path.basename(g[0]))
            g.sort(key=lambda p: qualitat_tupla(p, esp), reverse=True)
            out.append({"fitxers": [{"path": p, "nom": os.path.basename(p),
                                     "carpeta": os.path.relpath(os.path.dirname(p), arrel),
                                     "khz": biblioteca.khz_de(p), "br": _bitrate(p),
                                     "mb": round(os.path.getsize(p) / 1048576, 1)} for p in g]})
    finally:
        biblioteca.desa_cau()
    f.say("   Grups amb duplicats: %d" % len(out))
    return {"arrel": arrel, "grups": out}


def duplicats_aplica(f, quina, decisions):
    """decisions: [{conserva: path, treu: [paths]}] -> les 'treu' van a _rebutjats."""
    cfg = config.carrega()
    arrel = _arrel(cfg, quina)
    rebutjat = os.path.join(arrel, "_rebutjats")
    moguts = []
    for d in decisions:
        for s in d.get("treu", []):
            if not os.path.exists(s) or s == d.get("conserva"):
                continue
            try:
                mou(s, rebutjat)
                biblioteca.oblida(s)
                moguts.append((os.path.basename(s), os.path.basename(d.get("conserva", ""))))
                f.say("   %s  -> _rebutjats" % os.path.basename(s))
            except Exception as e:
                f.say("   !! %s: %s" % (os.path.basename(s), e))
    biblioteca.desa_cau()
    escriu_report(f, "Netejar duplicats", [("Copies tretes", len(moguts))],
                  [("DUPLICATS TRETS  -> son a " + rebutjat, "",
                    ["   %s\n        (es conserva: %s)" % m for m in moguts])])
    return {"moguts": len(moguts), "carpeta": rebutjat}


# ---------------------------------------------------------------------------
#  CERCA A MA
# ---------------------------------------------------------------------------
def cerca_spotify(f, text):
    """Cada linia: 'Artista - Titol' o un enllac d'Spotify (canco, album, llista).
       Torna, per a cada linia, els candidats d'Spotify (el primer es el millor)."""
    cfg = config.carrega()
    sp = Spotify(f, cfg)
    sp.connecta()
    idx = None
    try:
        idx = biblioteca.index_actual(f, cfg)
    except Exception:
        pass
    linies = [l.strip() for l in (text or "").splitlines() if l.strip()]
    out = []
    for i, l in enumerate(linies, 1):
        f.comprova()
        f.progres(i - 1, len(linies), l)
        if "spotify.com" in l or l.startswith("spotify:"):
            nom, trs = sp.de_enllac(l)
            for t in trs:
                t["clau"] = clau_canco(t["artists"], t["title"])
                t["tens"] = bool(idx and idx.te(t["artists"], t["title"]))
                out.append({"linia": "%s  [%s]" % (nom or l, l[:40]), "candidats": [track_publica(t)]})
            f.say("   %s: %d cancons" % (nom or l, len(trs)))
            continue
        art, tit = (l.split(" - ", 1) + [""])[:2] if " - " in l else ("", l)
        res = sp.cerca(l, 10)
        if art:
            dades._millor(res, art, tit, 0, True)
        for t in res:
            t["clau"] = clau_canco(t["artists"], t["title"])
            t["tens"] = bool(idx and idx.te(t["artists"], t["title"]))
        out.append({"linia": l, "candidats": [track_publica(t) for t in res[:6]]})
        f.say("   %s: %d resultats" % (l, len(res)))
    return {"linies": out}


def cerca_soulseek(f, query, tots_formats=False):
    cfg = config.carrega()
    with Sockseek(f, cfg) as ss:
        f.say("== Buscant a Soulseek: %s ==" % query)
        f.progres(0, 1, "Buscant: " + query)
        res = ss.cerca(query, tots_formats)
    f.say("   %d resultats" % len(res))
    return {"query": query, "resultats": res}


def baixa_resultat(f, link, track=None, opcions=None):
    """Baixa un resultat concret de Soulseek i el deixa a _NOU etiquetat."""
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    estava = _prepara_nicotine(f, opcions)
    tmp = os.path.join(b.k["nou"], "_tmp")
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
            desti = mou(path, b.k["nou"])
            return {"path": desti}
        desti = b.a_nou(path, track)
        if b.esp is not None and desti:
            t = b.esp.talla_khz(desti)
            f.say("   Tall de frequencies: %s" % (("%.1f kHz" % t) if t else "no mesurable"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        _reobre_nicotine(f, estava, opcions)
    return {"path": desti, "rebutjats": b.rebutjats}


# ---------------------------------------------------------------------------
#  MOURE A LA COL.LECCIO
# ---------------------------------------------------------------------------
def mou_a_col(f, paths):
    """Mou cancons de _NOU (ja etiquetades) a MUSICA."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    n = 0
    for p in paths:
        if not os.path.exists(p):
            continue
        desti = unic(os.path.join(k["musica"], os.path.basename(p)))
        shutil.move(p, desti)
        biblioteca.oblida(p)
        n += 1
        f.say("   %s  -> %s" % (os.path.basename(p), k["musica"]))
    return {"moguts": n}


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
    if sistema.nicotine_obert() and not prog.get("tanca_nicotine", True):
        f.say("El Nicotine+ esta obert i has dit que no el tanqui: avui no baixo res.")
        return {"fets": 0, "fallats": 0, "nicotine": True}
    r = compara(f, ids)
    pend = [t for l in r["llistes"] for t in l["falten"] if not t["ignorada"] and not t.get("repetida")]
    if not pend:
        return {"fets": 0, "fallats": 0}
    res = baixar(f, pend, {"tanca_nicotine": prog.get("tanca_nicotine", True),
                           "reobre_nicotine": prog.get("reobre_nicotine", True),
                           "soundcloud": prog.get("inclou_soundcloud", True)})
    return {"fets": len(res["fets"]), "fallats": len(res["fallats"])}


# ---------------------------------------------------------------------------
#  DIAGNOSTIC
# ---------------------------------------------------------------------------
def diagnostic(f):
    cfg = config.carrega()
    k = config.carpetes(cfg)
    files = []

    def prova(nom, fn):
        try:
            r = fn()
            files.append({"nom": nom, "ok": True, "detall": str(r or "")})
            f.say("   %-30s OK    %s" % (nom, r or ""))
        except Exception as e:
            files.append({"nom": nom, "ok": False, "detall": "%s: %s" % (type(e).__name__, str(e)[:160])})
            f.say("   %-30s FALLA %s" % (nom, e))

    f.say("== Diagnostic ==")

    def cal(valor, msg):
        if not valor:
            raise RuntimeError(msg)
        return valor

    def carpeta(c):
        def fn():
            if not k[c]:
                raise RuntimeError("no configurada")
            if not os.path.isdir(k[c]):
                raise RuntimeError("no existeix: %s" % k[c])
            return k[c]
        return fn
    prova("Carpeta MUSICA", carpeta("musica"))
    prova("Carpeta _NOU", lambda: k["nou"] + ("" if os.path.isdir(k["nou"]) else "  (es creara)"))

    def ss():
        p = config.ruta_sockseek(cfg)
        if not os.path.isfile(p):
            raise RuntimeError("no hi es: %s" % p)
        r = sistema.run([p, "--version"], timeout=30)
        return (r.stdout or "").strip().splitlines()[-1][:60] if r.stdout else p
    prova("sockseek", ss)
    prova("Usuari de Soulseek", lambda: cal(cfg["soulseek"]["usuari"], "buit"))
    prova("Contrasenya de Soulseek", lambda: cal(cfg["soulseek"]["contrasenya"] and "posada", "buida"))
    sp = Spotify(f, cfg)

    def spme():
        sp.connecta(permet_login=False)
        j = sp.jo()
        return "%s (%s)" % (j.get("display_name") or j.get("id"), j.get("product", "?"))
    prova("Spotify: connexio", spme)
    prova("Spotify: les teves llistes", lambda: "%d llistes" % len(sp.les_meves_llistes()))
    if cfg["llistes"]["seleccionades"]:
        pid = [x for x in cfg["llistes"]["seleccionades"] if x != LIKED][:1]
        if pid:
            prova("Spotify: llegir una llista", lambda: "%d cancons" % len(sp.cancons_llista(pid[0])[0]))
    from .spotify import playlist_embed
    prova("Pagina publica d'Spotify", lambda: "%d cancons" % len(playlist_embed("37i9dQZF1DXcBWIGoYBM5M")))
    prova("iTunes", lambda: (dades.cerca_itunes("a-ha", "Take on Me", 225) or {}).get("title"))
    prova("MusicBrainz", lambda: (dades.cerca_musicbrainz("a-ha", "Take on Me") or {}).get("year"))

    def scl():
        from . import soundcloud
        return "%d resultats" % len(soundcloud.cerca("bootleg", 3))
    prova("SoundCloud", scl)
    prova("ffmpeg + numpy (qualitat)", lambda: cal(_espectre() and "OK",
                                                  "no disponibles: el filtre de kHz queda desactivat"))
    for nom, etiq in (("mp3tag", "Mp3tag"), ("spek", "Spek"), ("nicotine", "Nicotine+")):
        prova(etiq, lambda nom=nom: cal(sistema.troba_programa(nom, cfg),
                                       "no el trobo (posa'n la ruta a Configuracio)"))
    prova("Nicotine+ obert ara", lambda: "SI (es tancara abans de baixar)" if sistema.nicotine_obert() else "no")
    escriu_report(f, "Diagnostic", [("Proves", len(files)), ("Fallen", sum(1 for x in files if not x["ok"]))],
                  [("RESULTAT", "", ["   %-30s %s  %s" % (x["nom"], "OK   " if x["ok"] else "FALLA", x["detall"])
                                     for x in files])])
    return {"proves": files}
