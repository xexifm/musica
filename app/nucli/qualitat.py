# -*- coding: utf-8 -*-
"""
Qualitat real (tall de frequencies) i millors versions.
"""
import os
import re
import shutil

from . import biblioteca, config, etiquetes
from .feines import escriu_report
from .soulseek import Sockseek
from .text import titol_net
from .comu import _arrel, _carpetes, _espectre, mou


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
    res = {"arrel": arrel, "minim": minim, "cancons": out, "mirades": 0}
    f.parcial = res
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
            res["mirades"] = mirades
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
                    "Poden ser recodificacions d'un mp3 pitjor. Mira'n l'espectre al programa per veure-ho\n"
                    "i, si vols, busca'n una versio millor.",
                    ["   %5.1f kHz   %s" % (x["khz"], os.path.relpath(x["path"], arrel)) for x in dol])])
    return res


def qualitat_fitxers(f, paths):
    """El tall de frequencies de fitxers concrets (p. ex. enviats des de Mp3tag)."""
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Per mirar la qualitat real cal ffmpeg i numpy.")
    minim = float(config.carrega()["qualitat"]["khz_minim"])
    out = []
    f.parcial = {"arrel": "", "minim": minim, "cancons": out, "mirades": 0}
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
    tmp = os.path.join(k["noves"], "_tmp_millors")
    os.makedirs(tmp, exist_ok=True)
    fets, sense = [], []
    f.parcial = {"fets": fets, "sense": sense}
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
    f.parcial = lambda: {"substituides": n}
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
