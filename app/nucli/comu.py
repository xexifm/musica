# -*- coding: utf-8 -*-
"""
Utilitats compartides per les accions (carpetes, fitxers, qualitat...).
"""
import os
import shutil

from . import biblioteca, config
from .spotify import Spotify
from .text import unic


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
    if not k["coleccio"]:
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


def _arrel(cfg, quina):
    k = _carpetes(cfg)
    if quina in ("coleccio", "noves", "millors", "remixos", "rebutjats"):
        return k[quina]
    if quina and os.path.isdir(quina):
        return quina
    raise RuntimeError("Carpeta desconeguda: %s" % quina)
