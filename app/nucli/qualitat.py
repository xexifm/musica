# -*- coding: utf-8 -*-
"""
Qualitat real (tall de frequencies) i millors versions.
"""
import os
import re
import shutil

from . import biblioteca, config, etiquetes, sistema
from .feines import escriu_report
from .soulseek import Sockseek
from .text import titol_net, unic
from .comu import _arrels, _bitrate, _carpetes, _espectre, fitxers_de


def qualitat(f, quina, totes=False):
    """'quina': una carpeta o una llista (el selector de carpetes de la finestra)."""
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Per mirar la qualitat real cal ffmpeg i numpy. Torna a obrir el programa "
                           "amb Musica.bat perque els instal.li.")
    cfg = config.carrega()
    arrels = _arrels(cfg, quina)
    arrel = arrels[0]
    minim = float(cfg["qualitat"]["khz_minim"])
    fitxers = fitxers_de(arrels, nomes_mp3=True)
    f.say("== Comprovant la qualitat real de %d cancons (%s) ==" % (len(fitxers), ", ".join(arrels)))
    f.say("   Descodifico un minut del centre de cada canco i miro on talla l'espectre.")
    f.say("   Les que ja havia mirat i no han canviat no es tornen a mirar.")
    out, mirades, noves = [], 0, 0
    res = {"arrel": arrel, "arrels": arrels, "minim": minim, "cancons": out, "mirades": 0}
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
                    ["   %5.1f kHz   %s" % (x["khz"], x["path"]) for x in dol])])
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
    """'Tornar-la a buscar': baixa versions alternatives de cada canco (de fonts diferents)
       a la carpeta amagada d'alternatives, amb les mateixes etiquetes, perque les
       compares a Qualitat i triis si substitueixes la teva."""
    opcions = opcions or {}
    cfg = config.carrega()
    k = _carpetes(cfg)
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Cal ffmpeg i numpy per comparar la qualitat.")
    if not k["alternatives"]:
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    marge = float(cfg["qualitat"]["khz_marge_millora"])
    intents = int(cfg["qualitat"]["reintents_maxims"]) + 1
    alt_dir = k["alternatives"]
    os.makedirs(alt_dir, exist_ok=True)
    sistema.amaga(alt_dir)
    tmp = os.path.join(alt_dir, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    alternatives, mirades, sense = [], [], []
    f.parcial = {"alternatives": alternatives, "mirades": mirades, "sense": sense}
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Buscant alternatives de %d cancons ==" % len(paths))
            f.say("   Baixo versions de fonts diferents perque les escoltis i triis. La teva no es toca.")
            for i, p in enumerate(paths, 1):
                f.comprova()
                if not os.path.isfile(p):
                    continue
                t_vell = biblioteca.khz_de(p)
                if t_vell is None:
                    t_vell = esp.talla_khz(p) or 0
                    biblioteca.desa_khz(p, t_vell)
                art, tit = biblioteca.art_tit(p)
                f.progres(i - 1, len(paths), "%s - %s" % (art, tit))
                f.say("   [%d/%d] %.1f kHz  %s - %s" % (i, len(paths), t_vell, art, tit))
                query = "%s %s" % (re.split(r'[,&]', art)[0].strip(), titol_net(tit))
                objectiu = t_vell + marge
                trobades = [0]

                def nova(fitxer, usuari, p=p, t_vell=t_vell, objectiu=objectiu):
                    t_nou = esp.talla_khz(fitxer)
                    trobades[0] += 1
                    stem = os.path.splitext(os.path.basename(p))[0]
                    desti = unic(os.path.join(alt_dir, "%s (alternativa %d).mp3" % (stem, trobades[0])))
                    shutil.move(fitxer, desti)
                    try:
                        etiquetes.copia_etiquetes(p, desti)
                    except Exception as e:
                        f.say("        (no he pogut copiar totes les etiquetes: %s)" % e)
                    biblioteca.desa_khz(desti, t_nou)
                    br = _bitrate(desti)
                    millor = t_nou is not None and t_nou >= objectiu
                    f.say("        %s %.1f kHz  %d kbps  de %s" % ("++" if millor else "  ", t_nou or 0, br, usuari or "?"))
                    alternatives.append({"de": p, "path": desti, "khz": t_nou, "br": br, "usuari": usuari,
                                         "millor": millor, "mb": round(os.path.getsize(desti) / 1048576, 1)})
                    return desti

                trobats = ss.baixa_alternatives(
                    query, tmp, intents,
                    en_trobada=nova, es_bona=lambda d, objectiu=objectiu: (biblioteca.khz_de(d) or 0) >= objectiu)
                mirades.append(p)
                if not trobats:
                    sense.append({"path": p, "nom": os.path.basename(p), "motiu": "no surt a Soulseek ara mateix"})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bones = [a for a in alternatives if a["millor"]]
    escriu_report(f, "Tornar a buscar", [("Cancons", len(paths)), ("Alternatives baixades", len(alternatives)),
                                         ("Millors que la teva", len(bones))],
                  [("ALTERNATIVES  (Qualitat > escolta-les i tria si substitueixes)", "",
                    ["   %s\n        %.1f kHz  %d kbps  %s" % (os.path.basename(a["de"]), a["khz"] or 0, a["br"],
                                                           "MILLOR" if a["millor"] else "") for a in alternatives]),
                   ("SENSE ALTERNATIVA", "", ["   %s" % x["nom"] for x in sense])])
    return {"alternatives": alternatives, "mirades": mirades, "sense": sense}


def substitueix(f, parelles):
    """Posa l'alternativa triada al lloc de la teva (mateix nom i etiquetes).
       La teva va a la paperera de Windows; les altres alternatives d'aquella canco s'esborren."""
    n = 0
    fetes = []
    f.parcial = {"fetes": fetes}
    for par in parelles:
        f.comprova()
        orig, nou = par["path"], par["nou"]
        if not (os.path.exists(orig) and os.path.exists(nou)):
            f.say("   (ja no hi es: %s)" % os.path.basename(orig))
            continue
        khz = biblioteca.khz_de(nou)
        desti = os.path.splitext(orig)[0] + ".mp3"
        sistema.a_la_paperera(orig)
        biblioteca.oblida(orig)
        shutil.move(nou, desti)
        biblioteca.oblida(desti)
        if khz is not None:
            biblioteca.desa_khz(desti, khz)
        for altra in par.get("altres") or []:
            descarta([altra])
        f.say("   %s  (la vella, a la paperera)" % os.path.basename(desti))
        fetes.append({"path": orig, "nou": desti, "khz": khz})
        n += 1
    biblioteca.desa_cau()
    return {"substituides": n, "fetes": fetes}


def descarta(paths):
    """Esborra alternatives que no vols (nomes de la carpeta d'alternatives)."""
    alt = os.path.normcase(config.carpetes()["alternatives"] or "\0")
    n = 0
    for p in paths or []:
        if os.path.normcase(os.path.abspath(p)).startswith(alt) and os.path.isfile(p):
            try:
                os.remove(p)
                biblioteca.oblida(p)
                n += 1
            except Exception:
                pass
    return n


def neteja_alternatives(dies=14):
    """Les alternatives que fa mes de 'dies' que hi son i ningu ha triat."""
    import time
    d = config.carpetes()["alternatives"]
    if not d or not os.path.isdir(d):
        return
    limit = time.time() - dies * 86400
    for nom in os.listdir(d):
        p = os.path.join(d, nom)
        try:
            if os.path.isfile(p) and os.path.getmtime(p) < limit:
                os.remove(p)
        except Exception:
            pass
