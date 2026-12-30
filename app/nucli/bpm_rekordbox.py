# -*- coding: utf-8 -*-
"""
Els BPM, la tonalitat i les estrelles que sap el rekordbox (regla 75).

El programa no els calcula ni els escriu MAI a les etiquetes (regla 4). Es llegeixen del fitxer que
fa el rekordbox (File > Export Collection in xml format), s'aparellen amb els fitxers per la ruta
(Location) i es desen a part (bpm_rekordbox.json). No s'ha de confondre amb el rekordbox.xml que
ESCRIU el programa (organitza.exporta_rekordbox): aquell no porta BPM i aqui no es toca mai.
"""
import os
import re
import time
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET

from . import biblioteca, config


def _ruta():
    return config.ruta_dades("bpm_rekordbox.json")


def desats():
    """{"quan", "fitxer", "pistes": {ruta: {"b": bpm, "k": tonalitat, "r": estrelles}}}"""
    biblioteca.aplica_moguts()
    d = config.llegeix_json(_ruta(), None) or {}
    d.setdefault("pistes", {})
    return d


def clau_ruta(p):
    """La mateixa ruta escrita igual vingui d'on vingui: accents compostos o no, barres i majuscules."""
    return unicodedata.normalize("NFC", p or "").replace("\\", "/").lstrip("/").lower()


def ruta_de(location):
    """file://localhost/C:/M%C3%BAsica/a%20b.mp3 -> C:/Música/a b.mp3"""
    return urllib.parse.unquote(re.sub(r"^file://(localhost)?", "", location or "", flags=re.I))


def _numero(s):
    try:
        return float((s or "0").replace(",", "."))
    except ValueError:
        return 0.0


def _llegeix(fitxer, f=None):
    """[{ruta, d, b, k, r}] de totes les cancons de l'xml. RuntimeError si no es el que toca."""
    propi = ("Aquest és el rekordbox.xml que escriu el programa i no porta els BPM. Al rekordbox, fes "
             "File > Export Collection in xml format, desa'l amb un altre nom (per exemple, bpm.xml) i tria aquell.")
    from .organitza import ruta_xml
    if os.path.normcase(os.path.abspath(fitxer)) == os.path.normcase(os.path.abspath(ruta_xml())):
        raise RuntimeError(propi)
    out, arrel = [], None
    try:
        for ev, el in ET.iterparse(fitxer, events=("start", "end")):
            if arrel is None:
                arrel = el
                if el.tag != "DJ_PLAYLISTS":
                    break
            if ev != "end":
                continue
            if el.tag == "PRODUCT" and el.get("Name") == "Musica":
                raise RuntimeError(propi)
            if el.tag == "TRACK" and el.get("Location"):
                out.append({"ruta": ruta_de(el.get("Location")), "d": int(_numero(el.get("TotalTime"))),
                            "b": round(_numero(el.get("AverageBpm")), 2), "k": (el.get("Tonality") or "").strip(),
                            "r": max(0, min(5, int(round(_numero(el.get("Rating")) / 51))))})
                if f is not None and len(out) % 500 == 0:
                    f.comprova()
            if el.tag == "TRACK":
                el.clear()
    except ET.ParseError:
        arrel = None if not out else arrel
        if out:
            raise RuntimeError("El fitxer està tallat o malmès: torna a exportar la col·lecció des del rekordbox.")
    except OSError as e:
        raise RuntimeError("No puc obrir el fitxer: %s" % e)
    if arrel is None or arrel.tag != "DJ_PLAYLISTS":
        raise RuntimeError("Aquest fitxer no és un xml del rekordbox. Fes-lo des del rekordbox: File > Export Collection in xml format.")
    return out


def importa(f, fitxer):
    """Llegeix l'xml del rekordbox i desa els BPM. Diu quantes de 2 Musica ha trobat i quantes no."""
    k = config.carpetes()
    f.say("== Llegint els BPM del rekordbox ==")
    f.say("   %s" % fitxer)
    xml = _llegeix(fitxer, f)
    f.say("   Cancons al fitxer: %d" % len(xml))
    col = biblioteca.escaneja([k["coleccio"]], f)
    tots = col + [x for x in biblioteca.escaneja([k["noves"]], f)]
    per_ruta, per_nom = {}, {}
    for p, e in tots:
        per_ruta[clau_ruta(p)] = p
        per_nom.setdefault(clau_ruta(os.path.basename(p)), []).append((p, e.get("d") or 0))
    noves, pel_nom = {}, 0
    segons = []                                # els que no son on diu el rekordbox: pel nom, si nomes n'hi ha un
    for x in xml:
        p = per_ruta.get(clau_ruta(x["ruta"]))
        if p:
            noves[p] = {c: x[c] for c in "bkr"}
        else:
            segons.append(x)
    for x in segons:
        c = per_nom.get(clau_ruta(re.split(r"[\\/]", x["ruta"])[-1]), [])
        if len(c) == 1 and c[0][0] not in noves and (not x["d"] or not c[0][1] or abs(x["d"] - c[0][1]) <= 2):
            noves[c[0][0]] = {c2: x[c2] for c2 in "bkr"}
            pel_nom += 1
    biblioteca.aplica_moguts()
    vius = {p for p, _e in tots}
    with config.canvia_json(_ruta(), {}) as d:
        abans = {p: v for p, v in (d.get("pistes") or {}).items() if p in vius}
        for p, v in noves.items():             # el que aquest fitxer no diu es conserva de l'altre cop
            abans[p] = {c: v[c] or (abans.get(p) or {}).get(c) or v[c] for c in "bkr"}
        d.update(quan=time.time(), fitxer=fitxer, pistes=abans)
    sense = [os.path.basename(p) for p, _e in col if not (abans.get(p) or {}).get("b")]
    r = {"al_fitxer": len(xml), "total": len(col), "trobades": len(col) - len(sense), "pel_nom": pel_nom,
         "sense": len(sense), "exemples": sense[:200], "sense_bpm": sum(1 for v in noves.values() if not v["b"])}
    f.say("   De la teva musica: %d amb BPM, %d sense." % (r["trobades"], r["sense"]))
    return r
