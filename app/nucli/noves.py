"""Revisar les noves (ronda 13): una sola pantalla per a les cancons de 1 Noves.

Cada canco amb la qualitat, el que li falta i el genere/energia PROPOSATS (nomes si
no en te o el genere no es de la teva llista). L'usuari decideix (regla 4) i amb un
clic s'escriuen les etiquetes i es mouen a 2 Musica (rekordbox.xml i llistes DJ).

Tambe hi surten (demanat per l'usuari, 27/12/2026) les que JA TENS encara que es diguin diferent
(`duplicats.de_les_noves`) i el titol, l'artista, l'any i la caratula que falten (`_dades`), per no haver
d'anar a cap altra pantalla.

Les propostes es calculen en acabar una baixada (`precalcula`) i es desen a
`propostes_noves.json` (per fitxer, amb la mida i la data: si el fitxer canvia, es
torna a calcular). Aixi, quan obres la pantalla, ja hi son.
"""
import hashlib
import json
import os
import time
import types

from . import biblioteca, classifica, config, etiquetes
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


MAX_DADES = 30          # cancons per buscar a internet cada cop (iTunes nomes en deixa una cada 3 s)
_CARATULES = {}         # id -> bytes de les caratules proposades
_MIRADES = {}           # ja buscades (fins que tanquis el programa): {clau: (mida, data, el que s'ha trobat)}


def _dades(f, files):
    """El titol, l'artista, l'any i la caratula que falten: x["p_dades"] = {camp: {proposat, font, punts}}."""
    from . import etiquetar
    from .text import art_tit_de_nom
    coixes = [x for x in files if not (x["titol"] and x["artista"] and (x["any"] or "")[:4].isdigit() and x["caratula"])]
    if not coixes:
        return []
    avisos = []
    for x in coixes:                       # el que diu el nom del fitxer ("Artista - Titol.mp3")
        a, t = art_tit_de_nom(x["path"])
        d = {c: {"proposat": v, "font": "nom del fitxer", "punts": None if a else 5.0}      # "pista 01": no es de fiar
             for c, v in (("titol", t), ("artista", a)) if v and not x[c]}
        if d:
            x["p_dades"] = d
    def segell(x):
        e = biblioteca.info(x["path"]) or {}
        return e.get("m"), e.get("s")
    busca = []
    for x in coixes:
        vist = _MIRADES.get(_clau(x["path"]))
        if vist and vist[0] == segell(x):
            if vist[1]:
                x["p_dades"] = {**x.get("p_dades", {}), **vist[1]}
        elif etiquetes.es_mp3(x["path"]):
            busca.append(x)
    if len(busca) > MAX_DADES:
        avisos.append("Falten dades a %d cançons: ara n'he buscat %d. Torna a llegir per a les següents, o fes-ho tot de cop a "
                      "Dades d'Spotify." % (len(busca), MAX_DADES))
        busca = busca[:MAX_DADES]
    if not busca:
        return avisos
    f.say("== Buscant les dades que falten a %d cancons ==" % len(busca))
    try:
        r = etiquetar.etiquetar_proposa(f, ["noves"], ["titol", "any", "caratula"], paths=[x["path"] for x in busca])
    except RuntimeError as e:              # sense internet: la resta de la pantalla serveix igual
        f.say("   (%s)" % e)
        return avisos + ["No he pogut buscar les dades que falten: no em contesta ni Spotify ni iTunes."]
    imatges = f.interna.pop("caratules", {})
    per = {x["path"]: x for x in busca}
    trobat = {}
    for pr in r["propostes"]:
        x, c = per[pr["path"]], pr["canvis"]
        d = trobat.setdefault(x["path"], {})
        if "titol" in c and not (x["titol"] and x["artista"]):
            for camp in ("titol", "artista"):
                if not x[camp]:
                    d[camp] = {"proposat": c["titol"][camp], "font": c["titol"]["font"], "punts": c["titol"]["punts"]}
        if "any" in c and not x["any"]:
            d["any"] = {"proposat": str(c["any"]["proposat"]), "font": c["any"]["font"], "punts": c["any"]["punts"]}
        if "caratula" in c and not x["caratula"]:
            ident = hashlib.md5(imatges[c["caratula"]["id"]]).hexdigest()[:12]
            _CARATULES[ident] = imatges[c["caratula"]["id"]]
            d["caratula"] = {"id": ident, "proposat": c["caratula"]["proposat"], "font": c["caratula"]["font"],
                             "punts": c["caratula"]["punts"]}
    falla = [a for a in r["avisos"] if "no ha contestat" in a]
    for x in busca:
        d = trobat.get(x["path"]) or {}
        if d:
            x["p_dades"] = {**x.get("p_dades", {}), **d}
        if d or not falla:                 # si una font ha fallat, les que no han sortit es tornen a mirar
            _MIRADES[_clau(x["path"])] = (segell(x), d)
    if falla:
        avisos.append("Alguna font no ha contestat i pot faltar alguna dada: torna a llegir d'aquí a una estona.")
    return avisos


def _escriu_dades(f, decisions):
    """El titol, l'artista, l'any i la caratula que has acceptat o escrit. Es pot desfer des de Dades
       d'Spotify. Si el titol canvia, el fitxer tambe canvia de nom: les decisions en segueixen la ruta."""
    from . import etiquetar, organitza
    from .text import sense_prefix
    cfg = config.carrega()
    k = config.carpetes(cfg)
    rem = os.path.normcase(k["remixos"]) + os.sep if k["remixos"] else "\0"
    propostes, vol, altres = [], [], []
    for d in decisions:
        p, c = d.get("path") or "", {}
        nous = {x: str(d[x]).strip() for x in ("titol", "artista", "any") if str(d.get(x) or "").strip()}
        if not os.path.isfile(p) or not (nous or d.get("caratula") in _CARATULES):
            continue
        if not etiquetes.es_mp3(p):
            altres.append(dict(nous, path=p))
            continue
        a, t = biblioteca.art_tit(p)
        remix = os.path.normcase(p).startswith(rem)
        if nous.get("titol") or nous.get("artista"):
            art = nous.get("artista") or a
            c["titol"] = {"titol": nous.get("titol") or t,
                          "artista": sense_prefix(art, cfg["etiquetes"].get("prefix_remix")) if remix else art}
        if nous.get("any"):
            c["any"] = {"proposat": nous["any"][:4]}
        if d.get("caratula") in _CARATULES:
            c["caratula"] = {"id": d["caratula"]}
        propostes.append({"path": p, "nom": os.path.basename(p), "remix": remix, "es_nou": True, "canvis": c})
        vol.append(dict({"path": p}, **{x: True for x in c}))
    n, errors = 0, []
    if vol:
        r = etiquetar.etiquetar_aplica(f, types.SimpleNamespace(resultat={"propostes": propostes},
                                                                 interna={"caratules": _CARATULES}), vol)
        ruta = {x["abans"]: x["path"] for x in r["fets"]}
        errors = ["%s: no he pogut escriure-hi les dades" % x["nom"] for x in propostes if x["path"] not in ruta]
        for d in decisions:
            d["path"] = ruta.get(d.get("path"), d.get("path"))
        n = len(ruta)
    if altres:
        r = organitza.desa_etiquetes(altres)
        n, errors = n + len(r["files"]), errors + r["errors"]
    return n, errors


DIES_SENSE = 3          # una que es va quedar sense proposta (sense internet...) es torna a mirar


def _llista(cfg=None):
    """Una empremta de la teva llista de generes: si la canvies, les propostes desades (que
       podien ser d'un genere que ja no hi es) es tornen a fer. Tambe si canvia la manera de proposar."""
    g = [classifica.VERSIO, classifica.estructura(((cfg or config.carrega()).get("classificacio") or {}).get("generes"))]
    return hashlib.md5(json.dumps(g, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def _apres():
    """De quantes cancons classificades per l'usuari s'apren ara mateix."""
    x = classifica.estat()
    return x["teus"] + x["energia"]


def _valida(entrada, e, llista, apres=None):
    # n'ha classificat unes quantes mes des d'aleshores: ara es pot proposar millor
    if entrada and apres is not None and apres > 1.15 * entrada.get("ap", 0) + 10:
        return False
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
    llista, apres = _llista(), _apres()
    for p in paths:
        e = biblioteca.info(p) or {}
        x = per.get(_clau(p))
        cau[_clau(p)] = {"m": e.get("m"), "s": e.get("s"), "ll": llista, "quan": time.time(), "ap": apres,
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
           "repetits": r["repetits"], "avisos": []}
    f.parcial = res
    try:
        from . import duplicats
        for p, v in duplicats.de_les_noves(f, [x["path"] for x in files]).items():
            next(x for x in files if x["path"] == p)["dup"] = v
    except Exception as e:      # noqa: BLE001 - la resta de la pantalla serveix igual
        if type(e).__name__ == "Aturada":
            raise
        f.say("   (No he pogut mirar si ja en tens alguna: %s)" % e)
    res["avisos"] += _dades(f, files)
    cau = config.llegeix_json(_ruta(), {}) or {}
    falten, llista, apres = [], _llista(cfg), _apres()
    for x in files:
        vg, ve = _necessita(x, gok)
        if (vg or ve) and not _valida(cau.get(_clau(x["path"])), biblioteca.info(x["path"]) or {}, llista, apres):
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
            f.say("   (Les propostes de genere i energia es faran quan obris Revisar: "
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
    """decisions: [{path, titol?, artista?, any?, caratula? (id), genere?, energia?, moure: bool, igualment?}].
       Escriu el que has acceptat i mou a 2 Musica les marcades que ja estan llestes. 'igualment': la vol
       encara que no arribi a la qualitat minima."""
    from . import organitza
    decisions = [dict(d) for d in decisions or []]
    n_dades, err_dades = _escriu_dades(f, decisions)
    f.parcial = None
    canvis = [d for d in decisions or [] if d.get("genere") or d.get("energia")]
    escrites = {"fetes": [], "errors": []}
    if canvis or descarts:
        escrites = classifica.aplica(f, canvis, descarts)
    escrites["errors"] = err_dades + list(escrites["errors"])
    # el que les etiquetes reescrites hagin canviat
    cfg = config.carrega()
    k = config.carpetes(cfg)
    gok = biblioteca.generes_valids(cfg)
    vol = [d["path"] for d in decisions or [] if d.get("moure") and os.path.isfile(d.get("path") or "")]
    igualment = {d["path"] for d in decisions if d.get("igualment")}
    llestes, no = [], []
    for p in vol:
        biblioteca.oblida(p)
        e = biblioteca.info(p) or {}
        fila = organitza._fila(p, e, cfg, k, gok)
        if p in igualment:
            fila["falta"] = [x for x in fila["falta"] if x != "qualitat"]
        (no if fila["falta"] else llestes).append(fila)
    for x in no:
        f.say("   No la moc (li falta: %s): %s" % (", ".join(x["falta"]), x["nom"]))
    mou = {}
    if moure and llestes:
        f.say("")
        mou = organitza.mou(f, [x["path"] for x in llestes])
    escriu_report(f, "Revisar les noves", [
        ("Titol, artista, any o caratula escrits", n_dades),
        ("Genere o energia escrits", len(escrites["fetes"])), ("Mogudes a 2 Musica", mou.get("moguts", 0)),
        ("No mogudes (els falta alguna cosa)", len(no))], [
        ("NO MOGUDES", "Que els falta", ["   %s: %s" % (x["nom"], ", ".join(x["falta"])) for x in no]),
        ("ERRORS", "", ["   " + e for e in escrites["errors"]])])
    return {"escrites": len(escrites["fetes"]), "dades": n_dades, "errors": escrites["errors"],
            "moguts": mou.get("moguts", 0), "no_moguts": [{"path": x["path"], "nom": x["nom"], "falta": x["falta"]}
                                                          for x in no],
            "rekordbox": mou.get("rekordbox"), "llistes_dj": mou.get("llistes_dj", 0), "desti": mou.get("desti")}


def resol_dup(f, conserva, treu):
    """La que et quedes i la que se'n va (una nova que ja tenies)."""
    from . import duplicats
    return duplicats.resol(f, conserva, treu)
