"""Revisar les noves (ronda 13): una sola pantalla per a les cancons de 1 Noves.

Cada canco amb la qualitat, el que li falta i el genere/energia PROPOSATS (nomes si
no en te o el genere no es de la teva llista). L'usuari decideix (regla 4) i amb un
clic s'escriuen les etiquetes i es mouen a 2 Musica (rekordbox.xml i llistes DJ).

Les propostes es calculen en acabar una baixada (`precalcula`) i es desen a
`propostes_noves.json` (per fitxer, amb la mida i la data: si el fitxer canvia, es
torna a calcular). Aixi, quan obres la pantalla, ja hi son.
"""
import hashlib
import json
import os
import time

from . import biblioteca, classifica, config
from .feines import escriu_report

MAX_PRECALCULA = 60     # si hi ha mes cancons sense escoltar, no ho fem en acabar la baixada


def _ruta():
    return os.path.join(config.carpeta_dades(), "propostes_noves.json")


def _clau(p):
    return os.path.normcase(os.path.abspath(p))


def _necessita(fila, gok):
    """(vol genere, vol energia) d'una fila de Biblioteca."""
    g = (fila.get("genere") or "").strip().lower()
    vol_gen = gok is not None and (not g or g not in gok)
    return vol_gen, not fila.get("energia")


DIES_SENSE = 3          # una que es va quedar sense proposta (sense internet...) es torna a mirar


def _llista(cfg=None):
    """Una empremta de la teva llista de generes: si la canvies, les propostes desades (que
       podien ser d'un genere que ja no hi es) es tornen a fer. Tambe si canvia la manera de proposar."""
    g = [classifica.VERSIO, classifica.estructura(((cfg or config.carrega()).get("classificacio") or {}).get("generes"))]
    return hashlib.md5(json.dumps(g, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def _valida(entrada, e, llista):
    if not entrada or entrada.get("m") != e.get("m") or entrada.get("s") != e.get("s") or entrada.get("ll") != llista:
        return False
    if entrada.get("genere") or entrada.get("energia"):
        return True
    return time.time() - entrada.get("quan", 0) < DIES_SENSE * 86400


def _calcula(f, paths, cau):
    """Proposa genere i energia per a 'paths' i ho desa a la memoria (tambe les que
       no tenen proposta, perque no es tornin a mirar)."""
    if not paths:
        return
    r = classifica.proposa(f, paths=paths, parcial=False, report=False)
    per = {_clau(x["path"]): x for x in r["propostes"]}
    llista = _llista()
    for p in paths:
        e = biblioteca.info(p) or {}
        x = per.get(_clau(p))
        cau[_clau(p)] = {"m": e.get("m"), "s": e.get("s"), "ll": llista, "quan": time.time(),
                         "genere": (x or {}).get("genere"), "energia": (x or {}).get("energia")}
    # nomes el que encara existeix
    for c in [c for c in cau if not os.path.isfile(c)]:
        cau.pop(c, None)
    config.escriu_json(_ruta(), cau)


def revisa(f):
    from . import organitza
    cfg = config.carrega()
    gok = biblioteca.generes_valids(cfg)
    r = organitza.per_moure(f)
    files = [x for x in r["files"] if x["lloc"] != "coleccio"]
    cl = cfg.get("classificacio") or {}
    generes = classifica.estructura(cl.get("generes"))
    res = {"files": files, "generes": r["generes"], "obligatoris": r["obligatoris"],
           "khz_minim": r["khz_minim"], "qualitat_ok": r["qualitat_ok"], "desti": r["desti"],
           "minim": float(cl.get("minim", classifica.MINIM_DEFECTE)), "te_llista": bool(generes),
           "arbre": [{"nom": g["nom"], "subs": [s["nom"] for s in g["subgeneres"]]} for g in generes],
           "repetits": r["repetits"]}
    f.parcial = res
    cau = config.llegeix_json(_ruta(), {}) or {}
    falten, llista = [], _llista(cfg)
    for x in files:
        vg, ve = _necessita(x, gok)
        if (vg or ve) and not _valida(cau.get(_clau(x["path"])), biblioteca.info(x["path"]) or {}, llista):
            falten.append(x["path"])
    if falten:
        f.say("== Proposant genere i energia per a %d cancons noves ==" % len(falten))
        _calcula(f, falten, cau)
    n = 0
    for x in files:
        vg, ve = _necessita(x, gok)
        c = cau.get(_clau(x["path"])) or {}
        if vg and c.get("genere"):
            x["p_genere"] = c["genere"]
            n += 1
        if ve and c.get("energia"):
            x["p_energia"] = c["energia"]
            n += 1
    llestes = sum(1 for x in files if not x["falta"])
    f.say("   %d cancons a 1 Noves: %d ja llestes, %d propostes de genere o energia." % (len(files), llestes, n))
    return res


def precalcula(f):
    """En acabar una baixada: deixa les propostes fetes per a quan obris la pantalla.
       No ho fa si s'haurien d'escoltar massa cancons (seria massa llarg)."""
    try:
        cfg = config.carrega()
        k = config.carpetes(cfg)
        if not k.get("noves") or not os.path.isdir(k["noves"]):
            return
        from .comu import fitxers_de
        from . import espectre
        if not espectre.disponible():
            return
        gok = biblioteca.generes_valids(cfg)
        base = [x for x in (k.get("noves"), k.get("coleccio")) if x and os.path.isdir(x)]
        sense = sum(1 for p in fitxers_de(base) if not (biblioteca.info(p) or {}).get("ft"))
        if sense > MAX_PRECALCULA:
            f.say("   (Les propostes de genere i energia es faran quan obris Revisar les noves: "
                  "primer he d'escoltar %d cancons.)" % sense)
            return
        cau = config.llegeix_json(_ruta(), {}) or {}
        falten, llista = [], _llista(cfg)
        for p in fitxers_de([k["noves"]]):
            e = biblioteca.info(p) or {}
            fila = {"genere": e.get("g", ""), "energia": biblioteca.energia(e.get("al"))}
            vg, ve = _necessita(fila, gok)
            if (vg or ve) and not _valida(cau.get(_clau(p)), e, llista):
                falten.append(p)
        if falten:
            f.say("")
            f.say("== Preparant les propostes de genere i energia de %d noves ==" % len(falten))
            _calcula(f, falten, cau)
    except Exception as e:      # no ha de fer fallar la baixada
        if type(e).__name__ == "Aturada":
            raise
        f.say("   (No he pogut preparar les propostes de genere i energia: %s)" % e)


def aplica(f, decisions, descarts=None, moure=True):
    """decisions: [{path, genere?, energia?, moure: bool}]. Escriu el genere i
       l'energia acceptats i mou a 2 Musica les marcades que ja estan llestes."""
    from . import organitza
    canvis = [d for d in decisions or [] if d.get("genere") or d.get("energia")]
    escrites = {"fetes": [], "errors": []}
    if canvis or descarts:
        escrites = classifica.aplica(f, canvis, descarts)
    # el que les etiquetes reescrites hagin canviat
    cfg = config.carrega()
    k = config.carpetes(cfg)
    gok = biblioteca.generes_valids(cfg)
    vol = [d["path"] for d in decisions or [] if d.get("moure") and os.path.isfile(d.get("path") or "")]
    llestes, no = [], []
    for p in vol:
        biblioteca.oblida(p)
        e = biblioteca.info(p) or {}
        fila = organitza._fila(p, e, cfg, k, gok)
        (no if fila["falta"] else llestes).append(fila)
    for x in no:
        f.say("   No la moc (li falta: %s): %s" % (", ".join(x["falta"]), x["nom"]))
    mou = {}
    if moure and llestes:
        f.say("")
        mou = organitza.mou(f, [x["path"] for x in llestes])
    escriu_report(f, "Revisar les noves", [
        ("Genere o energia escrits", len(escrites["fetes"])), ("Mogudes a 2 Musica", mou.get("moguts", 0)),
        ("No mogudes (els falta alguna cosa)", len(no))], [
        ("NO MOGUDES", "Que els falta", ["   %s: %s" % (x["nom"], ", ".join(x["falta"])) for x in no]),
        ("ERRORS", "", ["   " + e for e in escrites["errors"]])])
    return {"escrites": len(escrites["fetes"]), "errors": escrites["errors"],
            "moguts": mou.get("moguts", 0), "no_moguts": [{"path": x["path"], "nom": x["nom"], "falta": x["falta"]}
                                                          for x in no],
            "rekordbox": mou.get("rekordbox"), "llistes_dj": mou.get("llistes_dj", 0), "desti": mou.get("desti")}
