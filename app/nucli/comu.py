# -*- coding: utf-8 -*-
"""
Utilitats compartides per les accions (carpetes, fitxers, qualitat...).
"""
import os
import shutil
import time

from . import biblioteca, config, sistema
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


def mesura_khz(f, paths, esp, text="Mirant la qualitat"):
    """Mesura els kHz de molts fitxers amb uns quants fils alhora (una canco triga prop d'un segon
       i l'ordinador te mes d'un nucli) i els desa a la memoria. Va donant (path, khz) a mesura que
       surten, en ordre. Si s'atura la feina, plega (el que ja s'ha mesurat es queda)."""
    from concurrent.futures import ThreadPoolExecutor
    fils = max(1, min(4, (os.cpu_count() or 2) - 1))
    fetes = 0
    with ThreadPoolExecutor(fils) as ex:
        for i in range(0, len(paths), fils * 3):
            if f is not None and f.aturant:
                return
            tros = paths[i:i + fils * 3]
            for p, t in zip(tros, ex.map(esp.talla_khz, tros)):
                biblioteca.desa_khz(p, t)
                fetes += 1
                if f is not None:
                    f.progres(fetes, len(paths), "%s: %s" % (text, os.path.basename(p)))
                yield p, t
            biblioteca.desa_cau()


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


def mou_amb_paciencia(src, desti, intents=12):
    """shutil.move, pero a Windows un fitxer que acaba de sonar o de mesurar-se pot
       estar agafat uns moments: es torna a provar durant uns segons."""
    for k in range(intents):
        try:
            return shutil.move(src, desti)
        except PermissionError:
            if k == intents - 1:
                raise RuntimeError("el fitxer l'esta fent servir un altre programa (tanca'l i torna-ho a provar)")
            time.sleep(0.5)


def posa_al_lloc(nou, desti, vell=None):
    """'nou' passa a ser 'desti' i la que hi havia ('vell', o la mateixa 'desti') va a la
       paperera. Primer es porta la nova al costat: si no es pot (disc ple, fitxer agafat...)
       la teva no s'ha tocat. Abans la vella se n'anava primer i, si fallava, et quedaves sense."""
    vell = vell or desti
    pas = os.path.join(os.path.dirname(desti), "." + os.path.basename(desti) + ".arribant")
    mou_amb_paciencia(nou, pas)
    try:
        if os.path.exists(vell):
            sistema.a_la_paperera(vell)
        if os.path.exists(desti):            # (vell i desti amb extensions diferents)
            sistema.a_la_paperera(desti)
        mou_amb_paciencia(pas, desti)
    except Exception:
        if os.path.exists(pas):
            shutil.move(pas, nou)
        raise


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
                                  "cover_petita", "dur", "llista", "clau", "ignorada", "tens", "festa")}


def _arrels(cfg, quina):
    """Una carpeta o una llista (claus 'coleccio', 'noves', 'remixos' o rutes):
       totes les que existeixen, sense repetir. Es el selector de carpetes de la
       finestra (Qualitat, Dades d'Spotify, Duplicats, Biblioteca)."""
    out = []
    for q in (quina if isinstance(quina, (list, tuple)) else [quina]):
        a = _arrel(cfg, q)
        if a and a not in out:
            out.append(a)
    if not out:
        raise RuntimeError("Tria alguna carpeta.")
    return out


def fitxers_de(arrels, nomes_mp3=False):
    """Els fitxers d'audio de diverses carpetes, cada un un sol cop (Remixos es
       dins de 1 Noves: si tries les dues, no surten repetits)."""
    out, vistos = [], set()
    for a in arrels:
        for p in biblioteca.fitxers_audio(a, nomes_mp3=nomes_mp3):
            n = os.path.normcase(os.path.abspath(p))
            if n not in vistos:
                vistos.add(n)
                out.append(p)
    return out


def _arrel(cfg, quina):
    k = _carpetes(cfg)
    if quina in ("coleccio", "noves", "remixos"):
        return k[quina]
    if quina and os.path.isdir(quina):
        return quina
    raise RuntimeError("Carpeta desconeguda: %s" % quina)
