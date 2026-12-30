# -*- coding: utf-8 -*-
"""
Qualitat real (tall de frequencies) i millors versions.
"""
import itertools
import os
import re

from . import biblioteca, config, etiquetes, sistema
from .feines import escriu_report
from .soulseek import Sockseek
from .text import art_tit_de_nom, es_transicio, titol_net, unic
from .comu import _arrels, _bitrate, _carpetes, _espectre, _ffmpeg, fitxers_de, mesura_khz, posa_al_lloc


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
    out, mirades = [], 0
    res = {"arrel": arrel, "arrels": arrels, "minim": minim, "cancons": out, "mirades": 0}
    f.parcial = res
    ja, per_mesurar = [], []
    for p in fitxers:
        f.comprova()
        t = biblioteca.khz_de(p)
        if t is None:
            per_mesurar.append(p)
        else:
            ja.append((p, t))
    f.say("   Ja mirades: %d. Per mirar: %d." % (len(ja), len(per_mesurar)))
    try:
        for p, t in itertools.chain(ja, mesura_khz(f, per_mesurar, esp)):
            mirades += 1
            res["mirades"] = mirades
            e = biblioteca.info(p) or {}
            if totes or (t is not None and t < minim):
                art, tit = biblioteca.art_tit(p)
                out.append({"path": p, "nom": os.path.basename(p), "khz": t, "artista": art, "titol": tit,
                            "br": e.get("br", 0), "dubtosa": t is not None and t < minim})
        f.comprova()
    finally:
        biblioteca.desa_cau()
    out.sort(key=lambda x: (x["khz"] is None, x["khz"] or 0))
    dol = [x for x in out if x["dubtosa"]]
    f.progres(len(fitxers), len(fitxers), "")
    f.say("")
    f.say("   Sospitoses (< %g kHz): %d de %d" % (minim, len(dol), mirades))
    escriu_report(f, "Qualitat real", [("Mirades", mirades), ("Sospitoses", len(dol))],
                  [("CANCONS TALLADES  (per sota de %g kHz)" % minim,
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


_ALTRA_VERSIO = re.compile(r'\b(remix|rmx|bootleg|acapella|a capella|instrumental|live|en directe|karaoke|cover|'
                           r'mashup|mash up|tributo?|tribute|en concierto|en concert|dj intro|hype intro)\b', re.I)


def _per_que_no(b, khz):
    """Per que no hi ha cap opcio (abans sempre deia "no surt a Soulseek", encara que hi fos)."""
    v = getattr(b, "vist", None) or {}
    if b.sostre:
        return "les altres copies arriben a uns %.1f kHz: aquesta canco es aixi" % b.sostre
    if v.get("tall"):
        return "la millor que ha arribat fa %.1f kHz (la teva %.1f, i en cal %.1f)%s" % (
            v["tall"], khz, b.min_khz, "; n'hi ha mes que ara no les envien" if v["no_enviades"] else "")
    if v.get("no_enviades"):
        return "n'hi ha, pero qui la te no l'ha enviat ara: torna-ho a provar mes tard"
    return "cap de millor ara mateix" if v.get("trobades") else "no surt a Soulseek ara mateix"


def millors(f, paths, opcions=None):
    """'Tornar-la a buscar' (ronda 12: l'estandard d'OPCIONS PER TRIAR, com les baixades).
       Per a cada canco: cerques de mes concreta a mes simple (baixar.tandes), fins a
       3 fitxers diferents que siguin la mateixa canco i no pitjors que la teva (kHz),
       baixats a la carpeta amagada d'opcions. Es desen a per_triar.json (tipus
       'millor'): en tries una i va al lloc de la teva amb les teves etiquetes.
       Un REMIX es diferent (demanat per l'usuari, 27/12/2026): es busca UN ALTRE remix de la mateixa canco, mai el
       mateix; el que tries va a 1 Noves/Remixos i el d'abans, a la paperera (o et quedes tots dos)."""
    import types
    from . import opcions as op
    from . import empremta, remixos
    from .baixar import _semblanca, d_un_altre, tandes, titol_simple
    from .comu import _durada
    from .text import atoks_de, atoks_tot, keys_from, keys_titol, remix_de, sa
    cfg = config.carrega()
    esp = _espectre()
    if esp is None:
        raise RuntimeError("Cal ffmpeg i numpy per comparar la qualitat.")
    if not op.dir_opcions(cfg):
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    marge = float(cfg["qualitat"]["khz_marge_millora"])
    min_khz = float(cfg["qualitat"]["khz_minim"])
    per_triar, mirades, sense = [], [], []
    f.parcial = {"per_triar": per_triar, "mirades": mirades, "sense": sense}
    with Sockseek(f, cfg) as ss:
        ss.paciencia = True
        f.say("== Tornant a buscar %d cancons ==" % len(paths))
        f.say("   Cerques de mes concreta a mes simple; fins a %d opcions per triar. La teva no es toca." % op.N)
        espera = op.grups_pendents()
        k, pref = _carpetes(cfg), remixos._pref(cfg)
        sc = {"si": cfg["fonts"].get("soundcloud", True)}
        sc["ffmpeg"] = _ffmpeg() if sc["si"] else None
        tinc = []                      # els remixos que ja tens (nomes es mira si n'hi ha algun per canviar)

        def un_altre_remix(i, p, art, tit, qui):
            nom, grup = os.path.splitext(os.path.basename(p))[0], op.grup_remix(art, tit)
            if grup in espera:
                f.say("   [%d/%d] %s: ja te remixos esperant que en triis un (Per triar)" % (i, len(paths), nom))
                return
            espera.add(grup)
            if not tinc:
                tinc.append(remixos.Tinc(biblioteca.escaneja([k["coleccio"], k["noves"]], None), k, pref))
            ja = tinc[0].de(art, tit) | {remixos.clau_remix(qui, nom)}
            f.say("   [%d/%d] %s: es un remix, en busco un altre" % (i, len(paths), nom))
            b = types.SimpleNamespace(cfg=cfg, esp=esp, min_br=int(cfg["qualitat"]["kbps_minim"]), min_khz=min_khz,
                                      sostre=None, gates=[])
            trobades = yield from remixos.busca_remixos(f, b, art, tit, (grup,), ja, sc)
            # el mateix amb un altre nom ("Oakenfold" i "Paul Oakenfold", o que no diu de qui es): es nota pel so
            meu, bones = empremta.calcula(p) if trobades else None, []
            for o in trobades:
                so = empremta.compara(meu, empremta.calcula(o["path"]))
                if so is not None and so <= empremta.IGUAL:
                    f.say("        (%s: es el mateix que ja tens)" % o["nom_original"])
                    op._fora(o["path"])
                else:
                    bones.append(o)
            mirades.append(p)
            if not bones:
                sense.append({"path": p, "nom": os.path.basename(p), "motiu": "cap altre remix ara mateix"})
                f.say("        cap altre remix de %s - %s" % (art, tit))
                return
            objectiu = {"de": "%s - %s" % (art, tit), "artista": art, "titol": tit, "path": p, "canvia": p, "nom": nom,
                        "khz": biblioteca.khz_de(p), "dur": _durada(p), "br": _bitrate(p)}
            op.registra(grup, "remix", objectiu, bones)
            per_triar.append({"grup": grup, "tipus": "remix", "objectiu": objectiu, "opcions": bones})
            f.say("        %d remixos per triar: %s" % (len(bones), ", ".join(o["nom_original"] for o in bones)))

        def una(i, p):
            if not os.path.isfile(p):
                return
            r = remixos.es_remix(p, k, pref)
            if r:
                yield from un_altre_remix(i, p, *r)
                return
            if "m:" + os.path.normcase(os.path.abspath(p)) in espera:
                f.say("   [%d/%d] %s: ja te opcions esperant que en triis una (Per triar)" % (
                    i, len(paths), os.path.basename(p)))
                return
            t_vell = biblioteca.khz_de(p)
            if t_vell is None:
                t_vell = esp.talla_khz(p) or 0
                biblioteca.desa_khz(p, t_vell)
            art, tit = biblioteca.art_tit(p)
            if not tit:
                art, tit = art_tit_de_nom(p)
            nom = os.path.splitext(os.path.basename(p))[0]
            f.say("   [%d/%d] %.1f kHz  %s - %s" % (i, len(paths), t_vell, art, tit))
            t = {"artists": [a.strip() for a in re.split(r'[,&]', art or "") if a.strip()] or [art or ""],
                 "title": tit or nom, "dur": _durada(p)}
            claus = keys_titol(t["title"]) | {sa(titol_simple(t["title"]))}
            versio_meva = bool(_ALTRA_VERSIO.search(t["title"]))
            p_norm = os.path.normcase(os.path.abspath(p))

            def sembla(r, t=t, claus=claus, versio_meva=versio_meva):
                n = os.path.splitext(r.get("nom") or "")[0]
                if not (claus & (keys_from(n) | {sa(titol_simple(n))}) or sa(titol_simple(t["title"])) in sa(n)):
                    return False
                if not versio_meva and (_ALTRA_VERSIO.search(r.get("fitxer") or n) or remix_de(n, t["title"])):      # un remix o un directe no la substitueix
                    return False
                if es_transicio(n) and not es_transicio(t["title"]):
                    return False
                dur, dt = r.get("durada") or 0, t.get("dur") or 0
                if dur and dt and abs(dur - dt) > 45:
                    return False
                if atoks_de(t["artists"]) & atoks_tot(r.get("fitxer") or r.get("nom") or ""):
                    return True
                return bool(dur and dt and abs(dur - dt) <= 3) and not d_un_altre(r.get("nom"), claus)
            # el control de la baixada, pero no pitjor que la teva
            b = types.SimpleNamespace(cfg=cfg, esp=esp, min_br=int(cfg["qualitat"]["kbps_minim"]),
                                      min_khz=max(min_khz, t_vell), sostre=None)
            # si cap no arriba al minim, una que almenys millori la teva
            trobades = yield from op.passos(f, tandes(t), b, filtre=sembla, grup="m:" + p_norm,
                                            fluixes=lambda khz: khz >= t_vell + marge)
            mirades.append(p)
            if not trobades:
                sense.append({"path": p, "nom": os.path.basename(p),
                              "motiu": _per_que_no(b, t_vell)})
                f.say("        cap opcio per a %s: %s" % (nom, sense[-1]["motiu"]))
                return
            for o in trobades:
                o["semblanca"] = _semblanca(o["path"], t)
                o["millor"] = (o.get("khz") or 0) >= t_vell + marge
                o["mb"] = round(os.path.getsize(o["path"]) / 1048576, 1)
            ordre = {"alta": 0, "mitjana": 1, "baixa": 2}
            trobades.sort(key=lambda o: (bool(o.get("fluixa")), ordre.get(o["semblanca"], 3), -(o.get("khz") or 0)))
            objectiu = {"path": p, "nom": nom, "artista": art, "titol": tit, "khz": t_vell,
                        "dur": t["dur"], "br": _bitrate(p)}
            g = {"grup": "m:" + p_norm, "tipus": "millor", "objectiu": objectiu, "opcions": trobades}
            op.registra(g["grup"], "millor", objectiu, trobades)
            per_triar.append(g)
            for o in trobades:
                f.say("        %s %.1f kHz  %s kbps  %s" % ("++" if o["millor"] else "  ", o.get("khz") or 0,
                                                       o.get("br") or "?", o["nom_original"]))
        op.en_grup(f, ss, paths, una)
    f.progres(len(paths), len(paths), "")
    n_op = sum(len(g["opcions"]) for g in per_triar)
    escriu_report(f, "Tornar a buscar", [("Cancons", len(paths)), ("Amb opcions", len(per_triar)),
                                         ("Opcions baixades", n_op), ("Sense", len(sense))],
                  [("PER TRIAR  (Activitat o Inici > Per triar: escolta-les i tria)", "",
                    ["   %s\n%s" % (os.path.basename(g["objectiu"]["path"]), "\n".join(
                        "        %.1f kHz  %s kbps  %s%s" % (o.get("khz") or 0, o.get("br") or "?", o["nom_original"],
                                                         "  MILLOR" if o.get("millor") else "") for o in g["opcions"]))
                     for g in per_triar]),
                   ("SENSE OPCIONS", "Prova-ho mes tard: al vespre i el cap de setmana hi ha mes gent connectada.",
                    ["   %s  (%s)" % (x["nom"], x["motiu"]) for x in sense])])
    return {"per_triar": per_triar, "mirades": mirades, "sense": sense}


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
        sid = biblioteca.sid_de(orig)
        posa_al_lloc(nou, desti, vell=orig)
        biblioteca.oblida(orig)
        biblioteca.oblida(desti, so_nou=True)
        biblioteca.segueix(orig, desti)
        biblioteca.desa_sid(desti, sid)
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
