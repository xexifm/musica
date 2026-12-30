# -*- coding: utf-8 -*-
"""
Punxar > Sets (regla 75): les cancons de 2 Musica per fer-ne un set, i els sets desats.

Qui tria les cancons es la finestra (app/web/js/punxar_tria.js: s'ha de poder canviar un tema a l'instant).
Aqui hi ha el que necessita: que en se de cada canco (genere de la teva llista, energia, any, BPM del
rekordbox...) i on son els fitxers. Un set desat (sets.json) segueix els fitxers: si el programa els mou
o els canvia de nom, per biblioteca.segueix; si ho fas tu, per la canco d'Spotify o pel nom. Si ja no hi
es, es queda al set marcat ("falta").
"""
import hashlib
import json
import os
import re
import time
import uuid
from collections import Counter

from . import biblioteca, bpm_rekordbox, classifica, config
from .text import clau_canco

FORA, SENSE = "Fora de la teva llista", "Sense gènere"
_QUATRE = {"tech_house", "deep_house", "afro_house", "melodic", "house", "techno", "trance", "edm", "disco"}
_LLATI = {"reggaeton", "latin"}
_POP = {"pop", "rock"}
_CAMPS = ("p", "t", "a", "g", "d", "e", "b", "k", "sid")


# ---------------------------------------------------------------- les cancons
def _tipus(families):
    """Com es mescla, segons les families del genere: "llati", "quatre" (4x4), "pop" o ""."""
    fams = set(families or [])
    if fams & _LLATI:
        return "llati"
    if fams and fams <= _QUATRE:
        return "quatre"
    return "pop" if fams & _POP else ""


def _generes(cfg):
    """(funcio etiqueta -> (genere, subgenere, tipus), [genere de la llista], {genere: els mes semblants primer})"""
    est = classifica.estructura((cfg.get("classificacio") or {}).get("generes"))
    if not est:                       # sense llista: les families de sempre
        def fam(g):
            k = classifica.familia(g)
            return (SENSE, SENSE, "") if not g else (FORA, FORA, "") if not k else (classifica.NOM_CURT[k],) * 2 + (_tipus([k]),)
        return fam, [classifica.NOM_CURT[k] for k, *_ in classifica.FAMILIES], {}
    mapa = classifica.mapa_etiquetes(est)
    tipus = {g["nom"]: _tipus(g["families"]) for g in est}
    tsub = {(g["nom"], x["nom"]): _tipus(x.get("families")) for g in est for x in g["subgeneres"]}

    def teu(g):
        x = mapa.get(g.lower())
        if not x:
            return (FORA, FORA, _tipus([classifica.familia(g)])) if g else (SENSE, SENSE, "")
        return x[0], x[1], tsub.get(x) or tipus[x[0]]

    def lluny(a, b):
        return classifica._dist_grups(a, b) if a["families"] and b["families"] else 9
    veins = {a["nom"]: [b["nom"] for b in sorted((b for b in est if b is not a), key=lambda b: lluny(a, b))] for a in est}
    return teu, [g["nom"] for g in est], veins


def _carpeta_festa(cfg, k):
    return os.path.normcase(os.path.join(k["coleccio"], cfg["festa"].get("subcarpeta") or "Festa")) + os.sep


def pistes(f, tinc=""):
    """Totes les cancons de 2 Musica (menys les copies de les festes) amb el que cal per triar-les.
       'tinc': l'empremta de la llista que ja te la finestra; si no ha canviat res, no es torna a enviar."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    items = biblioteca.escaneja([k["coleccio"]], f)
    festa = _carpeta_festa(cfg, k)
    rb = bpm_rekordbox.desats()
    genere, ordre, veins = _generes(cfg)
    out, llegits = [], False
    for p, e in items:
        if os.path.normcase(p).startswith(festa):
            continue
        a, t = biblioteca.art_tit(p)
        gen, sub, tipus = genere((e.get("g") or "").strip())
        en = biblioteca.energia(e.get("al"))
        x = rb["pistes"].get(p) or {}
        llegits = llegits or "co" not in e
        any_ = re.match(r"\d{4}", e.get("y") or "")
        out.append({"p": p, "t": t, "a": a, "g": gen, "s": sub, "f": tipus, "e": int(en[1:]) if en else 0,
                    "y": int(any_.group()) if any_ else 0, "d": e.get("d") or 0,
                    "x": 1 if re.search(r"\bextended\b", biblioteca.comentari_de(p) or "", re.I) else 0,
                    "b": round(x.get("b") or 0, 1), "k": x.get("k") or "", "r": x.get("r") or 0,
                    "c": clau_canco(a, t, versio=False)})
    if llegits:
        biblioteca.desa_cau()                # els comentaris que s'han llegit ara
    n, ns = Counter(x["g"] for x in out), Counter((x["g"], x["s"]) for x in out)
    gens = [{"nom": g, "n": n[g], "propi": g not in (FORA, SENSE), "veins": veins.get(g, []),
             "subs": [{"nom": s, "n": m} for (g2, s), m in sorted(ns.items(), key=lambda z: -z[1]) if g2 == g]}
            for g in ordre + [FORA, SENSE] if n[g]]
    r = {"pistes": out, "generes": gens,
         "bpm": {"quan": rb.get("quan"), "fitxer": rb.get("fitxer") or "", "n": sum(1 for x in out if x["b"])}}
    r["tinc"] = hashlib.md5(json.dumps(r, sort_keys=True).encode()).hexdigest()
    return {"tinc": r["tinc"], "igual": True} if tinc and r["tinc"] == tinc else r


# ----------------------------------------------------------- els sets desats
def _ruta():
    return config.ruta_dades("sets.json")


def _neta(llista):
    """El que es desa de cada tema (i quina canco d'Spotify es, per trobar-lo si canvies el nom del fitxer)."""
    out = []
    for x in llista or []:
        if isinstance(x, dict) and x.get("p"):
            y = {c: x[c] for c in _CAMPS if x.get(c) not in (None, "")}
            sid = biblioteca.sid_de(x["p"]) or x.get("sid")
            out.append(dict(y, sid=sid) if sid else y)
    return out


def _net(s):
    return {"id": s.get("id") or uuid.uuid4().hex[:12], "nom": (s.get("nom") or "").strip()[:80] or "Set",
            "forma": str(s.get("forma") or ""), "dur": s.get("dur") or 60, "min": s.get("min") or 3,
            "gens": [str(g) for g in s.get("gens") or []], "tanca": bool(s.get("tanca", True)),
            "fixes": [str(p) for p in s.get("fixes") or []], "quan": time.time(), "llista": _neta(s.get("llista"))}


def _de(d):
    return (d.get("sets") or []) + ([d["esborrany"]] if d.get("esborrany") else [])


class _Busca:
    """Troba un tema d'un set que ja no es on era: per la canco d'Spotify i, si no, per l'artista i el titol
       (la mateixa versio). Nomes es prepara si en falta algun."""

    def __init__(self):
        k = config.carpetes()
        self.arrels = [r for r in (k["coleccio"], k["noves"]) if r]
        # amb el disc desconnectat no se sap res: no es diu que falten
        self.hi_es = bool(k["coleccio"]) and os.path.isdir(k["coleccio"])

    def prepara(self):
        self.idx = biblioteca.Index(biblioteca.escaneja(self.arrels))
        self.sids = {i["sid"]: i["path"] for i in self.idx.items if i["sid"]}
        biblioteca.aplica_moguts()               # els que has mogut tu amb l'explorador

    def on(self, x):
        p = self.sids.get(x.get("sid") or None)
        if not p:
            p, mateixa = self.idx.busca(x.get("a") or "", x.get("t") or "") if x.get("t") else (None, False)
            p = p if mateixa else None
        return p


def _segueix(llista, busca):
    """Posa al dia les rutes. Torna True si n'ha canviat cap."""
    canvi, son = False, {x["p"] for x in llista}
    for x in llista:
        falta = busca.hi_es and not os.path.isfile(x["p"])
        if falta and hasattr(busca, "idx"):
            p = busca.on(x)
            if p and p not in son:
                son.add(p)
                x["p"], falta, canvi = p, False, True
        if bool(x.get("falta")) != falta:
            canvi = True
            x.pop("falta", None)
            if falta:
                x["falta"] = True
    return canvi


def tots():
    """{"sets": [...], "esborrany": el que tens a mig fer} amb els fitxers on son ara."""
    biblioteca.aplica_moguts()
    busca = _Busca()
    if busca.hi_es and any(not os.path.isfile(x["p"]) for s in _de(config.llegeix_json(_ruta(), {}) or {})
                           for x in s.get("llista") or []):
        busca.prepara()                          # (abans d'obrir el fitxer per canviar-lo)
    with config.canvia_json(_ruta(), {"sets": [], "esborrany": None}) as d:
        for s in _de(d):
            _segueix(s.get("llista") or [], busca)
            if busca.hi_es:
                vius = {x["p"] for x in s.get("llista") or []}
                s["fixes"] = [p for p in s.get("fixes") or [] if p in vius]
    return {"sets": sorted(d.get("sets") or [], key=lambda s: -(s.get("quan") or 0)), "esborrany": d.get("esborrany")}


def desa(s):
    nou = _net(s or {})
    with config.canvia_json(_ruta(), {"sets": [], "esborrany": None}) as d:
        altres = [x for x in d.get("sets") or [] if x.get("id") != nou["id"]]
        noms, nom, n = {x["nom"].lower() for x in altres}, nou["nom"], 2
        while nou["nom"].lower() in noms:        # dues llistes amb el mateix nom al rekordbox es confondrien
            nou["nom"], n = "%s (%d)" % (nom, n), n + 1
        d["sets"] = altres + [nou]
    return nou


def esborra(sid):
    with config.canvia_json(_ruta(), {"sets": [], "esborrany": None}) as d:
        d["sets"] = [x for x in d.get("sets") or [] if x.get("id") != sid]
    return True


def desa_esborrany(s):
    """El set que tens a la pantalla, encara que no l'hagis desat: hi es en tornar a obrir el programa."""
    with config.canvia_json(_ruta(), {"sets": [], "esborrany": None}) as d:
        d["esborrany"] = dict(_net(s), id=s.get("id") or "", nom=(s.get("nom") or "")[:80], auto=bool(s.get("auto"))) if s else None
    return True


def segueix_moguts(parelles):
    """El programa ha mogut o canviat el nom d'aquests fitxers: [(vell, nou)] (biblioteca.aplica_moguts)."""
    ruta = bpm_rekordbox._ruta()
    if os.path.exists(ruta):
        with config.canvia_json(ruta, {}) as d:
            ps = d.setdefault("pistes", {})
            for vell, nou in parelles:
                if vell in ps:
                    v = ps.pop(vell)
                    if not (ps.get(nou) or {}).get("b"):
                        ps[nou] = v
    if os.path.exists(_ruta()):
        with config.canvia_json(_ruta(), {"sets": [], "esborrany": None}) as d:
            for s in _de(d):
                per_p = {x["p"]: x for x in s.get("llista") or []}
                fixes = s.get("fixes") or []
                for vell, nou in parelles:
                    x = per_p.get(vell)
                    if x and nou in per_p:           # eren dues copies de la mateixa i ja hi ha l'altra
                        s["llista"].remove(x)
                        del per_p[vell]
                    elif x:
                        x["p"] = nou
                        per_p[nou] = per_p.pop(vell)
                        fixes = [nou if q == vell else q for q in fixes]
                s["fixes"] = fixes


# --------------------------------------------------------- cap al rekordbox
def per_rekordbox():
    """[(nom del set, [fitxers en ordre])] per a la carpeta "Sets" del rekordbox.xml."""
    out = []
    for s in tots()["sets"]:
        ps = [x["p"] for x in s.get("llista") or [] if not x.get("falta") and os.path.isfile(x["p"])]
        if ps:
            out.append((s["nom"], ps))
    return out


def m3u8(ruta, llista):
    """La llista en un fitxer .m3u8 (el rekordbox tambe els llegeix). Torna {n, falten}."""
    if not ruta.lower().endswith(".m3u8"):
        ruta += ".m3u8"
    linies, n, falten = ["#EXTM3U"], 0, 0
    for x in _neta(llista):
        if not os.path.isfile(x["p"]):
            falten += 1
            continue
        nom = re.sub(r"\s+", " ", "%s - %s" % (x.get("a") or "", x.get("t") or "")).strip(" -")
        linies += ["#EXTINF:%d,%s" % (x.get("d") or -1, nom or os.path.basename(x["p"])), x["p"]]
        n += 1
    if not n:
        raise RuntimeError("No hi ha cap fitxer per posar a la llista.")
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write("\r\n".join(linies) + "\r\n")
    os.replace(tmp, ruta)
    return {"ruta": ruta, "n": n, "falten": falten}


def nom_fitxer(nom):
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", nom or "").strip(" .") or "Set"
