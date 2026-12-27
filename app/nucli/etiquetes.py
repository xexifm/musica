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


def desa(tags, path):
    """Escriu les etiquetes ID3 en versio 2.3 (la que llegeixen be el Windows i el rekordbox).
       update_to_v23 passa l'any al camp d'aquesta versio (TYER): sense aixo quedava al de la
       2.4 (TDRC) dins d'una etiqueta 2.3 i molts programes no hi veien cap any."""
    tags.update_to_v23()
    tags.save(path, v2_version=3)


CAMPS_ID3 = {"titol": "TIT2", "artista": "TPE1", "energia": "TALB", "genere": "TCON", "any": "TDRC"}
CAMPS_FACILS = {"titol": "title", "artista": "artist", "energia": "album", "genere": "genre", "any": "date"}


def es_mp3(path):
    return path.lower().endswith(".mp3")


def escriu_camps(path, camps):
    """Escriu nomes aquests camps ({"titol", "artista", "energia", "genere", "any"}; buit = el
       treu) i no toca la resta. Els que no son mp3 (m4a, flac, wav...) amb el seu propi format:
       abans s'hi escrivia una etiqueta ID3 al davant i el fitxer quedava malmes."""
    if not es_mp3(path):
        return _escriu_no_mp3(path, camps)
    from mutagen import id3
    try:
        tags = id3.ID3(path)
    except id3.ID3NoHeaderError:
        tags = id3.ID3()
    for camp, valor in camps.items():
        clau = CAMPS_ID3[camp]
        tags.delall(clau)
        if valor:
            tags.add(getattr(id3, clau)(encoding=3, text=str(valor)))
    desa(tags, path)


def _escriu_no_mp3(path, camps):
    from mutagen import File as MFile
    a = MFile(path, easy=True)
    if a is None:
        raise RuntimeError("no se escriure etiquetes en aquest format (%s)" % os.path.splitext(path)[1])
    if a.tags is None:
        a.add_tags()
    if type(a.tags).__name__ in ("ID3", "_WaveID3", "_IFFID3"):       # wav i aiff: ID3 dins del seu bloc
        from mutagen import id3
        for camp, valor in camps.items():
            clau = CAMPS_ID3[camp]
            a.tags.delall(clau)
            if valor:
                a.tags.add(getattr(id3, clau)(encoding=3, text=str(valor)))
        a.tags.update_to_v23()
        a.save(v2_version=3)
        return
    for camp, valor in camps.items():
        clau = CAMPS_FACILS[camp]
        if valor:
            a.tags[clau] = [str(valor)]
        elif clau in a.tags:
            del a.tags[clau]
    a.save()


LLARGA = "Extended"      # al davant del Comentari de les versions llargues (el rekordbox l'ensenya a la columna Comments)


def comentari(path):
    """El camp Comentari del fitxer ("" si no en te)."""
    try:
        if es_mp3(path):
            from mutagen.id3 import ID3
            return next((str(c.text[0]).strip() for c in ID3(path).getall("COMM") if not c.desc and c.text), "")
        from mutagen import File as MFile
        return str(((MFile(path, easy=True) or {}).get("comment") or [""])[0]).strip()
    except Exception:
        return ""


def es_marcada(comentari_):
    return (comentari_ or "").lower().startswith(LLARGA.lower())


def marca_llarga(path, si=True):
    """Posa (o treu) "Extended" al davant del Comentari; el que ja hi havia es conserva. Torna si ha canviat res."""
    ara = comentari(path)
    if es_marcada(ara) == si or not es_mp3(path):
        return False
    nou = (LLARGA + (" - " + ara if ara else "")) if si else ara[len(LLARGA):].lstrip(" -")
    from mutagen import id3
    try:
        tags = id3.ID3(path)
    except id3.ID3NoHeaderError:
        tags = id3.ID3()
    for c in [c for c in tags.getall("COMM") if not c.desc]:
        tags.pop(c.HashKey, None)
    if nou:
        tags.add(id3.COMM(encoding=3, lang="eng", desc="", text=nou))
    desa(tags, path)
    return True


def escriu_nova(path, artist, title, year, cover_bytes, conserva_bpm=False):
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
    tags.add(TIT2(encoding=3, text=title))
    tags.add(TPE1(encoding=3, text=artist))
    if year:
        tags.add(TDRC(encoding=3, text=str(year)))
    if cover_bytes:
        tags.add(APIC(encoding=3, mime=_mime(cover_bytes), type=3, desc="Cover", data=cover_bytes))
    for fr in guardats:
        tags.add(fr)
    desa(tags, path)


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
        tags = ID3(path)
        # (el "Extended" que hi posa el programa no es brossa)
        return sorted(set(k.split(":")[0] for k in tags.keys() if k.split(":")[0] != "COMM" or
                          any(str(x) != LLARGA for x in tags[k].text)) - CONSERVAR)
    except Exception:
        return []


FRAMES = {"titol": ("TIT2", "TPE1"), "any": ("TDRC", "TYER", "TDAT"), "caratula": ("APIC",), "comentari": ("COMM",)}   # (brossa: la resta)


def copia_tag(path, amb_caratula=False):
    """L'etiqueta sencera del fitxer, en bytes (per poder-la desfer tal com era)."""
    from mutagen.id3 import ID3
    out = io.BytesIO()
    try:
        tags = ID3(path)
        if not amb_caratula:
            tags.delall("APIC")
        tags.save(out)
    except Exception:
        return b""
    return out.getvalue()


def aplica(path, nou_titol=None, nou_artista=None, nou_any=None, nova_caratula=None, treu_brossa=False):
    from mutagen.id3 import ID3, ID3NoHeaderError, TIT2, TPE1, TDRC, APIC, COMM
    try:
        tags = ID3(path)
    except ID3NoHeaderError:
        tags = ID3()
    fets = []
    if treu_brossa:
        llarga = es_marcada(comentari(path))
        for k in list(tags.keys()):
            if k.split(":")[0] not in CONSERVAR:
                del tags[k]
        if llarga:
            tags.add(COMM(encoding=3, lang="eng", desc="", text=LLARGA))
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
    desa(tags, path)
    return fets


def copia_etiquetes(orig, desti):
    """Copia EXACTA de les etiquetes d'un fitxer a un altre (per a _MILLORS)."""
    from mutagen.id3 import ID3
    if es_mp3(orig) and es_mp3(desti):
        desa(ID3(orig), desti)
        return
    # formats diferents: els camps de text, un per un
    from mutagen import File as MFile
    a = MFile(orig, easy=True)
    if a is None or a.tags is None:
        return
    escriu_camps(desti, {camp: (a.tags.get(facil) or [""])[0] for camp, facil in CAMPS_FACILS.items()
                         if hasattr(a.tags, "get")})


# ---------------------------------------------------------------------------
#  Copia de seguretat i desfer
# ---------------------------------------------------------------------------
MAX_LOTS = 5           # quants "Aplicar" es poden desfer (d'un en un)


def ruta_backup():
    return config.ruta_dades("backup_etiquetes.json")


def _dir_backup():
    return os.path.join(config.carpeta_dades(), "etiquetes_abans")


def _lots():
    d = config.llegeix_json(ruta_backup(), None) or {}
    return d["lots"] if "lots" in d else ([d] if d.get("items") else [])     # (la d'abans: nomes l'ultim)


def _desa_lots(lots):
    config.escriu_json(ruta_backup(), {"lots": lots})
    bons = {it["tag"] for l in lots for it in l["items"] if it.get("tag")}
    if os.path.isdir(_dir_backup()):
        for n in os.listdir(_dir_backup()):
            if n.endswith(".id3") and n not in bons:
                try:
                    os.remove(os.path.join(_dir_backup(), n))
                except OSError:
                    pass


def desa_backup(items):
    """items: [{path, abans (la ruta d'abans), canvis [titol, any, caratula, brossa], tag (bytes de copia_tag)}].
       Abans cada "Aplicar" esborrava la copia de l'anterior, i se'n fan uns quants seguits."""
    os.makedirs(_dir_backup(), exist_ok=True)
    lot = {"quan": time.strftime("%d/%m/%Y %H:%M"), "items": []}
    for n, it in enumerate(items):
        nom = ""
        if it.get("tag"):
            nom = "%d_%d.id3" % (time.time_ns(), n)
            with open(os.path.join(_dir_backup(), nom), "wb") as fh:
                fh.write(it["tag"])
        lot["items"].append(dict(it, tag=nom))
    _desa_lots((_lots() + [lot])[-MAX_LOTS:])


def info_backup():
    lots = _lots()
    if not lots:
        return None
    return {"quan": lots[-1].get("quan", "?"), "n": len(lots[-1].get("items", [])), "lots": len(lots)}


def _restaura(it):
    """Torna NOMES el que s'havia canviat: el genere, l'energia o el que hi hagis posat despres, no es toca."""
    from mutagen.id3 import ID3, ID3NoHeaderError, Frames
    p = it["path"]
    try:
        tags = ID3(p)
    except ID3NoHeaderError:
        tags = ID3()
    if "frames" in it:                         # una copia de la versio d'abans (nomes text)
        for k in ("TIT2", "TPE1", "TDRC"):
            if k not in it["frames"]:
                tags.delall(k)
        for k, val in it["frames"].items():
            cls = Frames.get(k.split(":")[0])
            if cls is not None and k.split(":")[0] not in ("TALB", "TCON", "TBPM", "TKEY"):
                tags.add(cls(encoding=3, text=val))
        return desa(tags, p)
    abans = ID3(os.path.join(_dir_backup(), it["tag"])) if it.get("tag") else ID3()
    for c in it.get("canvis") or []:
        if c == "brossa":
            for k, fr in abans.items():
                if k.split(":")[0] not in CONSERVAR:
                    tags.add(fr)
            continue
        for fid in FRAMES[c]:
            tags.delall(fid)
            for fr in abans.getall(fid):
                tags.add(fr)
    return desa(tags, p)


def desfes(feina):
    """L'ultim "Aplicar" que encara no s'hagi desfet: etiquetes, caratules i noms de fitxer."""
    from . import biblioteca
    lots = _lots()
    if not lots:
        feina.say("   No hi ha cap copia de seguretat. No hi ha res a desfer.")
        return {"restaurats": 0, "queden": 0}
    d = lots[-1]
    feina.say("   Copia del %s, amb %d fitxers." % (d.get("quan", "?"), len(d["items"])))
    n = 0
    for it in d["items"]:
        p = it.get("path")
        if not p or not os.path.exists(p):
            feina.say("   (ja no hi es: %s)" % p)
            continue
        try:
            if "frames" in it or it.get("canvis"):       # (si nomes va canviar el nom, l'etiqueta no es toca)
                _restaura(it)
                biblioteca.oblida(p)
            abans = it.get("abans") or p
            if abans != p and not os.path.exists(abans):
                os.rename(p, abans)
                biblioteca.mou_fitxer(p, abans)
            n += 1
        except Exception as e:
            feina.say("   !! %s : %s" % (os.path.basename(p), e))
    _desa_lots(lots[:-1])
    feina.say("   Restaurats %d fitxers." % n)
    return {"restaurats": n, "queden": len(lots) - 1}


def mida_imatge(b):
    """(amplada, alcada) o (0, 0)."""
    try:
        from PIL import Image
        return Image.open(io.BytesIO(b)).size
    except Exception:
        return 0, 0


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
