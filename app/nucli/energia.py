# -*- coding: utf-8 -*-
"""
Energia (camp Album): escala +1..+5.

Fins a la ronda 12 l'escala era +0..+4. `migra_escala` passa UNA vegada totes
les etiquetes de la base de +0..+4 a +1..+5 (+0 -> +1 ... +4 -> +5). Es fa sola
en obrir el programa si la config ve d'abans (`energia_per_migrar`). Cada fitxer
canviat s'apunta a `energia_migrada.json`: si la feina s'atura i es torna a
engegar, el que ja s'havia passat no es torna a sumar.
"""
import os
import re

from . import biblioteca, config, etiquetes
from .feines import escriu_report
from .text import EXT_AUDIO

ESCALA = ["+1", "+2", "+3", "+4", "+5"]
# Nomes el que segur que es energia: "+3", "+3 ...", o "3" sol.
_RE_VELLA = re.compile(r'^(\s*)(?:\+\s*([0-4])\b(.*)|([0-4]))\s*$', re.S)


def _ruta_diari():
    return config.ruta_dades("energia_migrada.json")


def nova_energia(album):
    """El text de l'Album amb l'energia passada a +1..+5 (o None si no n'es)."""
    m = _RE_VELLA.match(album or "")
    if not m:
        return None
    if m.group(4) is not None:
        return "+%d" % (int(m.group(4)) + 1)
    return "+%d%s" % (int(m.group(2)) + 1, (m.group(3) or "").rstrip())


def _llegeix_album(p):
    """(objecte, text de l'Album). Els mp3 amb ID3 directe (es desen en 2.3, com
       la resta del programa; el rekordbox les llegeix millor)."""
    if p.lower().endswith(".mp3"):
        from mutagen.id3 import ID3, ID3NoHeaderError
        try:
            t = ID3(p)
        except ID3NoHeaderError:
            return None, None
        fr = t.get("TALB")
        return t, (str(fr.text[0]) if fr and fr.text else "")
    from mutagen import File as MFile
    a = MFile(p, easy=True)
    if a is None or a.tags is None or not hasattr(a.tags, "get"):
        return None, None
    v = a.tags.get("album")
    return a, (v[0] if v else "")


def _escriu_album(p, obj, valor):
    if p.lower().endswith(".mp3"):
        from mutagen.id3 import TALB
        obj.delall("TALB")
        obj.add(TALB(encoding=3, text=valor))
        etiquetes.desa(obj, p)
    else:
        obj.tags["album"] = [valor]
        obj.save()


def _arrels(cfg):
    k = config.carpetes(cfg)
    base = (cfg.get("carpetes") or {}).get("base") or ""
    base = config._expandeix(base)
    if base and os.path.isdir(base):
        return [base]
    return [p for p in (k.get("noves"), k.get("coleccio")) if p and os.path.isdir(p)]


def _fitxers(arrels):
    vistos, out = set(), []
    for r in arrels:
        for dp, dn, fn in os.walk(r):
            dn[:] = [d for d in dn if not d.startswith((".", "_"))]
            for nom in sorted(fn):
                p = os.path.join(dp, nom)
                if nom.lower().endswith(EXT_AUDIO) and os.path.normcase(p) not in vistos:
                    vistos.add(os.path.normcase(p))
                    out.append(p)
    return out


def migra_escala(f):
    cfg = config.carrega()
    arrels = _arrels(cfg)
    if not arrels:
        config.actualitza({"energia_per_migrar": False})
        f.say("No hi ha cap carpeta de musica configurada: no hi ha res a passar.")
        return {"canviades": 0, "fitxers": 0}
    diari = config.llegeix_json(_ruta_diari(), {}) or {}
    f.say("== Passant l'energia de +0..+4 a +1..+5 ==")
    for r in arrels:
        f.say("   " + r)
    fitxers = _fitxers(arrels)
    canviades, errors, per_valor = [], [], {}
    f.parcial = lambda: {"canviades": len(canviades), "fitxers": len(fitxers)}
    for i, p in enumerate(fitxers, 1):
        f.comprova()
        if i % 25 == 1:
            f.progres(i - 1, len(fitxers), os.path.basename(p))
        clau = os.path.normcase(p)
        try:
            a, album = _llegeix_album(p)
            if a is None:
                continue
            if clau in diari and diari[clau] == album:
                continue                     # ja passada (una feina anterior es va aturar)
            nou = nova_energia(album)
            if nou is None:
                continue
            khz = biblioteca.khz_de(p)
            _escriu_album(p, a, nou)
            biblioteca.oblida(p)
            if khz is not None:
                biblioteca.desa_khz(p, khz)
            diari[clau] = nou
            canviades.append("%s -> %s   %s" % (album.strip(), nou, os.path.basename(p)))
            per_valor[nou[:2]] = per_valor.get(nou[:2], 0) + 1
            if len(canviades) % 50 == 0:
                config.escriu_json(_ruta_diari(), diari)
        except Exception as e:      # noqa: BLE001 - un fitxer dolent no atura la resta
            errors.append("%s: %s" % (p, e))
    config.escriu_json(_ruta_diari(), diari)
    biblioteca.desa_cau()
    f.progres(len(fitxers), len(fitxers), "")
    config.actualitza({"energia_per_migrar": False})
    f.say("   %d cancons canviades de %d fitxers mirats." % (len(canviades), len(fitxers)))
    for v in ESCALA:
        if per_valor.get(v):
            f.say("      %s: %d" % (v, per_valor[v]))
    if errors:
        f.say("   %d no s'han pogut canviar (vegeu el report)." % len(errors))
    escriu_report(f, "Energia de +1 a +5", [
        ("Fitxers mirats", len(fitxers)), ("Canviades", len(canviades)), ("Errors", len(errors))], [
        ("CANVIADES", "Album: valor vell -> valor nou. Al rekordbox, selecciona-les totes i fes "
                      "'Tornar a carregar l'etiqueta' (Reload Tag) perque hi surti el valor nou.", canviades),
        ("NO S'HAN POGUT CANVIAR", "Potser estaven obertes en un altre programa. Torna-ho a provar "
                                   "des de Configuracio > Biblioteca.", errors or None)])
    return {"canviades": len(canviades), "fitxers": len(fitxers), "errors": errors,
            "per_valor": per_valor}
