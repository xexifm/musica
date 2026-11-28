# -*- coding: utf-8 -*-
"""
SoundCloud com a segona font: NOMES descarregues que l'artista ha deixat
obertes (boto "Download" de SoundCloud). Molts remixos i bootlegs nomes hi son.

  - Si la pista te la descarrega oberta, es baixa l'arxiu original que va
    pujar l'artista (wav, aiff, flac o mp3) i, si no es mp3, es converteix a
    mp3 320 amb ffmpeg. Despres passa pel mateix filtre de qualitat (kHz).
  - Si la "descarrega gratuita" va per un enllac extern (Hypeddit, Toneden...,
    que demanen fer-se seguidor), no es pot automatitzar: l'enllac surt al
    report i a la pantalla per fer-ho a ma.
  - El que nomes es pot escoltar en streaming NO es baixa: la qualitat es
    baixa (128 kbps) i no passaria el filtre.
"""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config
from .spotify import UA_WEB
from .text import puntua, unic, netexja

API = "https://api-v2.soundcloud.com"


def _http(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA_WEB})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def client_id(forca=False):
    """El client_id public de la web de SoundCloud (es desa un dia)."""
    cau = config.ruta_dades("soundcloud.json")
    d = config.llegeix_json(cau, {}) or {}
    if not forca and d.get("client_id") and time.time() - d.get("quan", 0) < 86400:
        return d["client_id"]
    html = _http("https://soundcloud.com/").decode("utf-8", "replace")
    for js in reversed(re.findall(r'src="(https://[^"]+\.js)"', html)):
        try:
            code = _http(js).decode("utf-8", "replace")
        except Exception:
            continue
        m = re.search(r'client_id\s*[:=]\s*"([0-9A-Za-z]{20,40})"', code)
        if m:
            config.escriu_json(cau, {"client_id": m.group(1), "quan": time.time()})
            return m.group(1)
    raise RuntimeError("no trobo el client_id de SoundCloud")


def _api(ruta, params=None, intent=0):
    cid = client_id(forca=intent > 0)
    p = dict(params or {})
    p["client_id"] = cid
    url = API + ruta + ("&" if "?" in ruta else "?") + urllib.parse.urlencode(p)
    try:
        return json.loads(_http(url).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and intent == 0:
            return _api(ruta, params, 1)
        raise


def neteja_titol(raw):
    """(artistes, titol) d'un titol de SoundCloud ('Artista - Titol [label]')."""
    s = re.sub(r'^\s*(premiere|prem|free\s*(dl|download)|out\s*now|exclusive)\s*[:\-]\s*',
               '', raw or "", flags=re.I)
    s = re.sub(r'\[[^\]]*\]', '', s)
    s = re.sub(r'\bfree\s*(dl|download)\b', '', s, flags=re.I)
    s = re.sub(r'\s+', ' ', s).strip(" -")
    if re.search(r'\s[-–—]\s', s):
        a, ti = re.split(r'\s[-–—]\s', s, maxsplit=1)
        return ([a.strip()] if a.strip() else []), ti.strip()
    return [], s


def _es_gate(t):
    pt = (t.get("purchase_title") or "").lower()
    return bool(t.get("purchase_url")) and ("free" in pt or "download" in pt or "dl" in pt.split())


def cerca(query, limit=20):
    d = _api("/search/tracks", {"q": query, "limit": limit})
    out = []
    for t in d.get("collection") or []:
        if not isinstance(t, dict) or not t.get("id"):
            continue
        arts, tit = neteja_titol(t.get("title", ""))
        if not arts:
            arts = [((t.get("user") or {}).get("username") or "").strip()]
        out.append({
            "id": t["id"], "titol_sc": t.get("title", ""), "title": tit, "artists": arts,
            "usuari": (t.get("user") or {}).get("username", ""),
            "dur": round((t.get("full_duration") or t.get("duration") or 0) / 1000),
            "descarregable": bool(t.get("downloadable")) and t.get("has_downloads_left", True) is not False,
            "gate": t.get("purchase_url") if _es_gate(t) else "",
            "url": t.get("permalink_url", ""),
            "caratula": (t.get("artwork_url") or "").replace("-large.", "-t500x500."),
        })
    return out


def tria(resultats, artistes, titol, dur=0, remix=False):
    """El millor resultat per a una canco: (descarregable_o_None, gates[])."""
    art = ", ".join(artistes) if isinstance(artistes, (list, tuple)) else artistes
    bons = []
    for r in resultats:
        p = puntua(r["title"], r["artists"] + [r["usuari"]], r["dur"], titol, art, dur,
                   estricte=not remix)
        if remix and not re.search(r'\b(remix|bootleg|rework|edit|flip|rmx)\b', r["titol_sc"], re.I):
            continue
        r["punts"] = p
        if p >= (4.0 if remix else 5.0):
            bons.append(r)
    bons.sort(key=lambda r: -r["punts"])
    desc = next((r for r in bons if r["descarregable"]), None)
    gates = [r for r in bons if r["gate"] and not r["descarregable"]][:3]
    return desc, gates


def baixa(r, outdir, ffmpeg=None, kbps=320):
    """Baixa l'original d'una pista descarregable. Torna el path del mp3."""
    d = _api("/tracks/%s/download" % r["id"])
    url = d.get("redirectUri")
    if not url:
        raise RuntimeError("SoundCloud no dona l'enllac de descarrega")
    req = urllib.request.Request(url, headers={"User-Agent": UA_WEB})
    with urllib.request.urlopen(req, timeout=300) as resp:
        nom = ""
        cd = resp.headers.get("Content-Disposition") or ""
        m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', cd)
        if m:
            nom = urllib.parse.unquote(m.group(1))
        ext = os.path.splitext(nom)[1].lower() or os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".mp3"
        base = netexja("%s - %s" % (", ".join(r["artists"]), r["title"])) or str(r["id"])
        os.makedirs(outdir, exist_ok=True)
        path = unic(os.path.join(outdir, base + ext))
        with open(path, "wb") as fh:
            while True:
                b = resp.read(1 << 16)
                if not b:
                    break
                fh.write(b)
    if ext != ".mp3":
        if not ffmpeg:
            raise RuntimeError("l'original es %s i no tinc ffmpeg per passar-lo a mp3" % ext)
        mp3 = unic(os.path.splitext(path)[0] + ".mp3")
        from . import sistema
        rr = sistema.run([ffmpeg, "-v", "error", "-y", "-i", path, "-map", "0:a:0",
                          "-codec:a", "libmp3lame", "-b:a", "%dk" % kbps, mp3], timeout=600)
        try:
            os.remove(path)
        except Exception:
            pass
        if rr.returncode != 0 or not os.path.exists(mp3):
            raise RuntimeError("no he pogut convertir a mp3: %s" % (rr.stdout or "")[-200:])
        path = mp3
    return path
