# -*- coding: utf-8 -*-
"""
Etiquetes ID3.

Regles de sempre:
  - En una canco nova: s'esborra tot i s'escriu nomes titol, artista, any i
    caratula. Album (la teva energia) i genere queden EN BLANC a posta.
  - En repassar: Album, Genere, BPM i tonalitat no es toquen MAI.
  - Tot canvi de text es desa abans en una copia de seguretat per poder-lo desfer.
"""
import base64
import io
import os
import time

from . import config

CONSERVAR = {"TIT2", "TPE1", "TALB", "TCON", "TDRC", "APIC", "TBPM", "TKEY"}


def escriu_nova(path, artist, title, year, cover_bytes, prefix_remix="", conserva_bpm=False):
    """Deixa nomes titol, artista, any i caratula."""
    from mutagen.id3 import ID3, ID3NoHeaderError, TIT2, TPE1, TDRC, APIC
    guardats = []
    try:
        tags = ID3(path)
        if conserva_bpm:
            for k in ("TBPM", "TKEY"):
                if tags.get(k) is not None:
                    guardats.append(tags.get(k))
        tags.delete()
        tags = ID3()
    except ID3NoHeaderError:
        tags = ID3()
    if prefix_remix:
        artist = "%s %s" % (prefix_remix, artist)
    tags.add(TIT2(encoding=3, text=title))
    tags.add(TPE1(encoding=3, text=artist))
    if year:
        tags.add(TDRC(encoding=3, text=str(year)))
    if cover_bytes:
        tags.add(APIC(encoding=3, mime=_mime(cover_bytes), type=3, desc="Cover", data=cover_bytes))
    for fr in guardats:
        tags.add(fr)
    tags.save(path, v2_version=3)


def _mime(b):
    return "image/png" if b[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"


def any_i_caratula(path):
    from mutagen.id3 import ID3
    yr, cov = "", None
    try:
        tags = ID3(path)
    except Exception:
        return yr, cov
    fr = tags.get("TDRC")
    if fr and str(fr.text[0]).strip():
        yr = str(fr.text[0])[:4]
    for k in tags.keys():
        if k.startswith("APIC") and getattr(tags[k], "data", None):
            cov = tags[k].data
            break
    return yr, cov


def brossa(path):
    from mutagen.id3 import ID3
    try:
        return sorted(set(k.split(":")[0] for k in ID3(path).keys()) - CONSERVAR)
    except Exception:
        return []


def copia_frames(path):
    """Els camps de text del fitxer (per a la copia de seguretat)."""
    from mutagen.id3 import ID3
    guarda = {}
    try:
        tags = ID3(path)
    except Exception:
        return guarda
    for k, fr in tags.items():
        if k.split(":")[0] == "APIC":
            continue
        try:
            guarda[k] = [str(x) for x in fr.text]
        except Exception:
            pass
    return guarda


def aplica(path, nou_titol=None, nou_artista=None, nou_any=None, nova_caratula=None, treu_brossa=False):
    from mutagen.id3 import ID3, ID3NoHeaderError, TIT2, TPE1, TDRC, APIC
    try:
        tags = ID3(path)
    except ID3NoHeaderError:
        tags = ID3()
    fets = []
    if treu_brossa:
        for k in list(tags.keys()):
            if k.split(":")[0] not in CONSERVAR:
                del tags[k]
        fets.append("treta brossa")
    if nou_titol is not None:
        tags.delall("TIT2")
        tags.add(TIT2(encoding=3, text=nou_titol))
        fets.append("titol")
    if nou_artista is not None:
        tags.delall("TPE1")
        tags.add(TPE1(encoding=3, text=nou_artista))
        fets.append("artista")
    if nou_any:
        tags.delall("TDRC")
        tags.add(TDRC(encoding=3, text=str(nou_any)))
        fets.append("any %s" % nou_any)
    if nova_caratula:
        tags.delall("APIC")
        tags.add(APIC(encoding=3, mime=_mime(nova_caratula), type=3, desc="Cover", data=nova_caratula))
        fets.append("caratula")
    tags.save(path, v2_version=3)
    return fets


def copia_etiquetes(orig, desti):
    """Copia EXACTA de les etiquetes d'un fitxer a un altre (per a _MILLORS)."""
    from mutagen.id3 import ID3
    ID3(orig).save(desti, v2_version=3)


# ---------------------------------------------------------------------------
#  Copia de seguretat i desfer
# ---------------------------------------------------------------------------
def ruta_backup():
    return config.ruta_dades("backup_etiquetes.json")


def desa_backup(items):
    config.escriu_json(ruta_backup(), {"quan": time.strftime("%d/%m/%Y %H:%M"), "items": items})


def info_backup():
    d = config.llegeix_json(ruta_backup(), None)
    if not d:
        return None
    return {"quan": d.get("quan", "?"), "n": len(d.get("items", []))}


def desfes(feina):
    from mutagen.id3 import ID3, Frames
    d = config.llegeix_json(ruta_backup(), None)
    if not d:
        feina.say("   No hi ha cap copia de seguretat. No hi ha res a desfer.")
        return {"restaurats": 0}
    feina.say("   Copia del %s, amb %d fitxers." % (d.get("quan", "?"), len(d["items"])))
    n = 0
    for it in d["items"]:
        p = it.get("path")
        if not p or not os.path.exists(p):
            feina.say("   (ja no hi es: %s)" % p)
            continue
        try:
            tags = ID3(p)
            for k, val in it["frames"].items():
                cls = Frames.get(k.split(":")[0])
                if cls is None:
                    continue
                try:
                    tags.add(cls(encoding=3, text=val))
                except Exception:
                    pass
            tags.save(p, v2_version=3)
            n += 1
        except Exception as e:
            feina.say("   !! %s : %s" % (os.path.basename(p), e))
    feina.say("   Restaurats %d fitxers." % n)
    return {"restaurats": n}


# ---------------------------------------------------------------------------
#  Imatges
# ---------------------------------------------------------------------------
LLINDAR_IMATGE = 5.0


def mateixa_imatge(a, b):
    """True si dues caratules son visualment la mateixa (gris 16x16)."""
    if not a or not b:
        return False
    try:
        import numpy as np
        from PIL import Image

        def firma(x):
            im = Image.open(io.BytesIO(x)).convert("L").resize((16, 16))
            arr = np.asarray(im, dtype=np.float64)
            return arr - arr.mean()
        return float(np.mean(np.abs(firma(a) - firma(b)))) < LLINDAR_IMATGE
    except Exception:
        return False


def miniatura(b, mida=180):
    """data: URI petit per ensenyar una caratula a la finestra."""
    if not b:
        return ""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(b)).convert("RGB")
        w, h = im.size
        im.thumbnail((mida, mida))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=82)
        return {"src": "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("ascii"),
                "w": w, "h": h, "kb": len(b) // 1024}
    except Exception:
        return {"src": "", "w": 0, "h": 0, "kb": len(b) // 1024}


def caratula_de(path, mida=180):
    _y, c = any_i_caratula(path)
    return miniatura(c, mida) if c else None
