# -*- coding: utf-8 -*-
"""
Buscar dades a Internet: identificar una canco, l'any i la caratula.

Ordre: Spotify i iTunes (es queda amb el millor dels dos); si no n'hi ha
prou, MusicBrainz (any de primera publicacio) i el Cover Art Archive.
"""
import json
import re
import time
import urllib.parse
import urllib.request

from .spotify import ErrorSpotify, UA_WEB
from .text import artista_principal, keys_from, keys_titol, punts_10, puntua, titol_net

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


def cerca_spotify(sp, artist, title, dur=0, estricte=True, detall=None):
    if sp is None:
        return None
    net = titol_net(title)
    vistos, cands, ultim = set(), [], ""
    for q in ("%s %s" % (net, artista_principal(artist)),
              "%s %s" % (title, artista_principal(artist)), net):
        if not q.strip():
            continue
        try:
            res = sp.cerca(q.strip(), 10)
        except ErrorSpotify as e:
            ultim = "HTTP %s %s" % (e.codi, e.missatge[:40])
            if e.codi in (429, 0, 401):
                break
            continue
        except Exception as e:
            ultim = "%s: %s" % (type(e).__name__, str(e)[:50])
            continue
        for it in res:
            if it.get("id") in vistos:
                continue
            vistos.add(it.get("id"))
            cands.append(it)
        if len(cands) >= 10:
            break
    if not cands:
        if detall is not None and ultim:
            detall.append("Spotify ha fallat: " + ultim)
        return None
    return _millor(cands, artist, title, dur, estricte)


def cerca_itunes(artist, title, dur=0, estricte=True):
    net = titol_net(title)
    for q in ("%s %s" % (net, artista_principal(artist)), net):
        q = q.strip()
        if not q:
            continue
        try:
            d = json.loads(_http("https://itunes.apple.com/search?entity=song&limit=15"
                                 "&country=ES&term=" + urllib.parse.quote(q), timeout=15)
                           .decode("utf-8", "replace"))
        except Exception:
            continue
        cands = []
        for r in d.get("results", []):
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
        m = _millor(cands, artist, title, dur, estricte)
        if m and m["punts"] > -50:
            return m
    return None


def identifica(sp, artist, title, dur=0, llindar=5.0, estricte=True, detall=None):
    """(candidat, 'Font') o (None, ''). El candidat porta "punts10": la puntuacio 0-10."""
    opcions = []
    try:
        s = cerca_spotify(sp, artist, title, dur, estricte, detall)
        if s:
            opcions.append((s["punts"], s, "Spotify"))
            if detall is not None:
                detall.append("Spotify %.1f: %s - %s" % (s["punts"], ", ".join(s["artists"])[:24], s["title"][:30]))
        elif detall is not None:
            detall.append("Spotify: cap resultat")
    except Exception as e:
        if detall is not None:
            detall.append("Spotify: %s" % type(e).__name__)
    try:
        it = cerca_itunes(artist, title, dur, estricte)
        if it:
            opcions.append((it["punts"], it, "iTunes"))
            if detall is not None:
                detall.append("iTunes %.1f: %s - %s" % (it["punts"], ", ".join(it["artists"])[:24], it["title"][:30]))
        elif detall is not None:
            detall.append("iTunes: cap resultat")
    except Exception as e:
        if detall is not None:
            detall.append("iTunes: %s" % type(e).__name__)
    if not opcions:
        return None, ""
    opcions.sort(key=lambda x: -x[0])
    punts, cand, font = opcions[0]
    if punts < llindar:
        return None, ""
    cand["punts10"] = punts_10(punts, estricte)
    return cand, font


_mb_ultim = [0.0]


def cerca_musicbrainz(artist, title):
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


def busca_dades(sp, artist, title, vol_any, vol_cover, dur=0, llindar=4.5, info=None):
    """(any, bytes_caratula, font). Si es passa 'info' (dict), hi deixa la puntuacio 0-10 de
       cada dada: info["any"], info["caratula"] (None si ve de MusicBrainz, que no puntua)."""
    any_, cover, fonts = "", None, []
    info = {} if info is None else info
    cand, font = identifica(sp, artist, title, dur, llindar=llindar, estricte=False)
    if cand:
        if vol_any and cand.get("year"):
            any_ = cand["year"]
            info["any"] = cand.get("punts10")
            fonts.append("any: " + font)
        if vol_cover and cand.get("cover"):
            cover = baixa_caratula(cand["cover"])
            if cover:
                info["caratula"] = cand.get("punts10")
                fonts.append("caratula: " + font)
    if (vol_any and not any_) or (vol_cover and not cover):
        mb = cerca_musicbrainz(artist, title)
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
