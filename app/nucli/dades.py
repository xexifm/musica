# -*- coding: utf-8 -*-
"""
Buscar dades a Internet: identificar una canco, l'any i la caratula.

Ordre: Spotify i iTunes (es queda amb el millor dels dos; de l'any, amb el mes antic);
si no n'hi ha prou, MusicBrainz (any de primera publicacio) i el Cover Art Archive.
"""
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config
from .spotify import ErrorSpotify, UA_WEB
from .text import artista_principal, keys_from, keys_titol, punts_10, puntua, sa, titol_net

UA_MB = "MusicaApp/2.0 (eina personal d'etiquetatge)"


def _http(url, ua=UA_WEB, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def baixa_caratula(url):
    if not url:
        return None
    try:
        return _http(url, timeout=30)
    except Exception:
        return None


def _millor(cands, artist, title, dur, estricte):
    for c in cands:
        c["punts"] = puntua(c["title"], c["artists"], c.get("dur") or 0, title, artist, dur, estricte)
    cands.sort(key=lambda c: -c["punts"])
    if not cands:
        return None
    millor = dict(cands[0])
    bons = [c for c in cands if c["punts"] >= millor["punts"] - 0.5]
    anys = sorted(c["year"] for c in bons if (c.get("year") or "").isdigit())
    if anys:
        millor["year"] = anys[0]          # l'any mes antic: no el del recopilatori
    return millor


def _cands_spotify(sp, artist, title, detall=None):
    """Els resultats d'Spotify. Llanca l'error si no ha contestat a cap consulta."""
    net = titol_net(title)
    vistos, cands, error, contesta = set(), [], None, False
    for q in dict.fromkeys(("%s %s" % (net, artista_principal(artist)),
                            "%s %s" % (title, artista_principal(artist)), net)):
        if not q.strip():
            continue
        try:
            res = sp.cerca(q.strip(), 10)
            contesta = True
        except ErrorSpotify as e:
            error = e
            if detall is not None:
                detall.append("Spotify ha fallat: HTTP %s %s" % (e.codi, e.missatge[:40]))
            if e.codi in (429, 0, 401):
                break
            continue
        except Exception as e:      # noqa: BLE001
            error = e
            continue
        for it in res:
            if it.get("id") not in vistos:
                vistos.add(it.get("id"))
                cands.append(it)
        if len(cands) >= 10:
            break
    if not contesta and error is not None:
        raise error
    return cands


def cerca_spotify(sp, artist, title, dur=0, estricte=True, detall=None):
    if sp is None:
        return None
    try:
        return _millor(_cands_spotify(sp, artist, title, detall), artist, title, dur, estricte)
    except Exception:      # noqa: BLE001
        return None


# Apple demana unes 20 consultes per minut; si en rep mes (i de vegades sense motiu), diu 403
RITME_ITUNES = 3.0
_it_ultim = [0.0, threading.Lock()]


def _itunes(q):
    for intent in range(4):
        with _it_ultim[1]:
            espera = (RITME_ITUNES if not intent else RITME_ITUNES / 2) - (time.time() - _it_ultim[0])
            if espera > 0:
                time.sleep(espera)
            _it_ultim[0] = time.time()
        try:
            return json.loads(_http("https://itunes.apple.com/search?entity=song&limit=15"
                                    "&country=ES&term=" + urllib.parse.quote(q), timeout=15).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429) or intent == 3:
                raise


def _cands_itunes(artist, title):
    net = titol_net(title)
    for q in dict.fromkeys(("%s %s" % (net, artista_principal(artist)), net)):
        if not q.strip():
            continue
        cands = []
        for r in _itunes(q.strip()).get("results", []):
            if not r.get("trackName"):
                continue
            art100 = r.get("artworkUrl100") or ""
            cands.append({
                "title": r["trackName"], "artists": [r.get("artistName", "")],
                "year": (r.get("releaseDate") or "")[:4],
                "cover": art100.replace("100x100bb", "600x600bb").replace("100x100", "600x600"),
                "cover_petita": art100,
                "dur": round((r.get("trackTimeMillis") or 0) / 1000),
            })
        if any(puntua(c["title"], c["artists"], c["dur"], title, artist, 0, False) > -50 for c in cands):
            return cands
    return []


def cerca_itunes(artist, title, dur=0, estricte=True):
    """El millor resultat d'iTunes, o None. Llanca l'error si no contesta."""
    m = _millor(_cands_itunes(artist, title), artist, title, dur, estricte)
    return m if m and m["punts"] > -50 else None


class Memoria:
    """El que ha contestat cada font per a cada canco (dades_cau.json): repassar dues vegades la mateixa
       carpeta no ho torna a preguntar tot (amb iTunes, son 3 s per canco)."""
    DIES, DIES_BUIT, MAX = 60, 7, 4000

    def __init__(self):
        self.ruta = config.ruta_dades("dades_cau.json")
        self.d = config.llegeix_json(self.ruta, {}) or {}
        self.nous = 0

    def te(self, font, artist, title, busca, tot=False):
        k = "%s|%s|%s" % (font, sa(artist), sa(title))
        x = self.d.get(k)
        if x and time.time() - x["q"] < 86400 * (self.DIES if x["c"] else self.DIES_BUIT):
            return [dict(c) for c in x["c"]]
        cands = busca()                       # si falla, llanca i no es desa
        bons = sorted((puntua(c["title"], c["artists"], 0, title, artist, 0, False), n) for n, c in enumerate(cands))
        self.d[k] = {"q": int(time.time()), "c": [
            {x: cands[n].get(x) for x in ("id", "title", "artists", "year", "cover", "cover_petita", "dur")}
            for p, n in reversed(bons[-6:]) if p > 0 or tot]}
        self.nous += 1
        if self.nous % 25 == 0:
            self.desa()
        return cands

    def desa(self):
        if self.nous:
            for k in sorted(self.d, key=lambda k: self.d[k]["q"])[:-self.MAX]:
                del self.d[k]
            config.escriu_json(self.ruta, self.d)


def candidats(sp, artist, title, detall=None, falles=None, memoria=None, itunes=True):
    """{"Spotify": [...], "iTunes": [...]}: el que diu cada font, per puntuar-ho despres (com a mateixa
       gravacio o com a mateixa canco) sense tornar-ho a preguntar. falles: compta les que no contesten."""
    out = {}
    for font, busca in (("Spotify", (lambda: _cands_spotify(sp, artist, title, detall)) if sp is not None else None),
                        ("iTunes", (lambda: _cands_itunes(artist, title)) if itunes else None)):
        if busca is None:
            continue
        try:
            out[font] = memoria.te(font, artist, title, busca) if memoria else busca()
            if detall is not None and not out[font]:
                detall.append("%s: cap resultat" % font)
        except Exception as e:      # noqa: BLE001 - l'altra font pot contestar
            if falles is not None:
                falles[font] = falles.get(font, 0) + 1
            if detall is not None:
                detall.append("%s: %s" % (font, type(e).__name__))
    return out


def _de_cada(cands, artist, title, dur, estricte, detall=None):
    """[(punts, candidat, font)], el millor de cada font, de mes a menys."""
    out = []
    for font, cs in cands.items():
        m = _millor([dict(c) for c in cs], artist, title, dur, estricte)
        if m and m["punts"] > -50:
            out.append((m["punts"], m, font))
            if detall is not None:
                detall.append("%s %.1f: %s - %s" % (font, m["punts"], ", ".join(m["artists"])[:24], m["title"][:30]))
    return sorted(out, key=lambda x: -x[0])


def identifica(sp, artist, title, dur=0, llindar=5.0, estricte=True, detall=None, cands=None):
    """(candidat, 'Font') o (None, ''). El candidat porta "punts10": la puntuacio 0-10."""
    if cands is None:
        cands = candidats(sp, artist, title, detall)
    trobats = _de_cada(cands, artist, title, dur, estricte, detall)
    if not trobats or trobats[0][0] < llindar:
        return None, ""
    punts, cand, font = trobats[0]
    cand["punts10"] = punts_10(punts, estricte)
    return cand, font


MARGE_ANY = 1.5        # l'any d'una font val si s'hi assembla (quasi) tant com la millor


def any_original(cands, artist, title, dur=0, llindar=4.5):
    """(any, font, punts 0-10): el MES ANTIC dels que donen les fonts que han trobat la canco. Spotify dona
       el de l'album, sovint una reedicio ("Billie Jean", 2008); iTunes gairebe sempre el de la canco
       (mesurat amb 60 classics: +-1 any en 54; el de l'album nomes en 31)."""
    trobats = _de_cada(cands, artist, title, dur, False)
    if not trobats or trobats[0][0] < llindar:
        return "", "", None
    anys = [(c["year"], font, punts_10(p, False)) for p, c, font in trobats
            if p >= max(llindar, trobats[0][0] - MARGE_ANY) and (c.get("year") or "").isdigit()]
    return min(anys, key=lambda x: x[0]) if anys else ("", "", None)


def any_de_debo(artist, title, any_, dur=0):
    """En baixar una canco d'una llista: l'any de l'album d'Spotify, o el d'iTunes si es mes antic."""
    try:
        y, _font, _p = any_original({"iTunes": _cands_itunes(artist, title)}, artist, title, dur)
    except Exception:      # noqa: BLE001 - sense iTunes, es queda el d'Spotify
        return any_
    return min(y, any_) if y and any_ else (any_ or y)


_mb_ultim = [0.0]


def cerca_musicbrainz(artist, title, falles=None):
    espera = 1.15 - (time.time() - _mb_ultim[0])
    if espera > 0:
        time.sleep(espera)
    _mb_ultim[0] = time.time()
    q = 'recording:"%s" AND artist:"%s"' % (
        re.sub(r'["\(\[].*$', '', title).strip(), artista_principal(artist))
    try:
        d = json.loads(_http("https://musicbrainz.org/ws/2/recording/?fmt=json&limit=8&query="
                             + urllib.parse.quote(q), ua=UA_MB, timeout=15))
    except Exception:
        if falles is not None:
            falles["MusicBrainz"] = falles.get("MusicBrainz", 0) + 1
        return None
    tk = keys_titol(title)
    anys, rgid = [], None
    for rec in d.get("recordings", []):
        if not (keys_from(rec.get("title", "")) & tk):
            continue
        y = (rec.get("first-release-date") or "")[:4]
        if y.isdigit():
            anys.append(y)
        for rel in rec.get("releases", []) or []:
            g = (rel.get("release-group") or {}).get("id")
            if g and not rgid:
                rgid = g
    if not anys and not rgid:
        return None
    return {"year": sorted(anys)[0] if anys else "", "rgid": rgid}


def caratula_coverart(rgid):
    if not rgid:
        return None
    try:
        return _http("https://coverartarchive.org/release-group/%s/front-500" % rgid, ua=UA_MB, timeout=25)
    except Exception:
        return None


def busca_dades(sp, artist, title, vol_any, vol_cover, dur=0, llindar=4.5, info=None, cands=None, falles=None):
    """(any, bytes_caratula, font). Si es passa 'info' (dict), hi deixa la puntuacio 0-10 de
       cada dada: info["any"], info["caratula"] (None si ve de MusicBrainz, que no puntua)."""
    any_, cover, fonts = "", None, []
    info = {} if info is None else info
    if cands is None:
        cands = candidats(sp, artist, title, falles=falles)
    if vol_any:
        any_, font, punts = any_original(cands, artist, title, dur, llindar)
        if any_:
            info["any"] = punts
            fonts.append("any: " + font)
    if vol_cover:
        cand, font = identifica(sp, artist, title, dur, llindar=llindar, estricte=False, cands=cands)
        cover = baixa_caratula(cand["cover"]) if cand and cand.get("cover") else None
        if cover:
            info["caratula"] = cand.get("punts10")
            fonts.append("caratula: " + font)
    if (vol_any and not any_) or (vol_cover and not cover):
        mb = cerca_musicbrainz(artist, title, falles)
        if mb:
            if vol_any and not any_ and mb["year"]:
                any_ = mb["year"]
                info["any"] = None
                fonts.append("any: MusicBrainz")
            if vol_cover and not cover:
                cover = caratula_coverart(mb.get("rgid"))
                if cover:
                    info["caratula"] = None
                    fonts.append("caratula: Cover Art Archive")
    return any_, cover, ", ".join(fonts)
