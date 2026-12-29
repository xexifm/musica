# -*- coding: utf-8 -*-
"""
Cancons que l'usuari ha tret de les seves llistes d'Spotify i que encara te al PC (regla 74): el programa avisa i
l'usuari decideix si tambe les elimina o se les queda. Aqui no s'esborra mai res.

Es mira a dos llocs:
- les llistes d'on baixa: el que hi havia l'ultima vegada que es van llegir i ara no es a CAP de les marcades;
- les "DJ + genere": el que hi va posar el programa perque ho tens i ja no hi es (si no, les tornava a omplir).

tretes_spotify.json: {"tretes": {clau: {artistes, titol, id, path, llistes, dj, quan}}, "quedes": {clau: quan}}
"""
import os
import time

from . import biblioteca, config
from .spotify import ErrorSpotify
from .text import clau_canco


def _ruta():
    return config.ruta_dades("tretes_spotify.json")


def _n(p):
    return os.path.normcase(p or "")


def _clau(c):
    return c.get("id") or clau_canco(c["artistes"], c["titol"])


def _de(l):
    """Les cancons desades d'una llista (ultima_comparacio.json) com a [{artistes, titol, id}]."""
    return [{"artistes": x[0], "titol": x[1], "id": x[2] if len(x) > 2 else ""} for x in l.get("cancons") or []]


class _On:
    """Quin fitxer teu es una canco d'Spotify ("" si no la tens, o nomes en una altra versio)."""

    def __init__(self, idx):
        self.idx = idx
        self.per_sid = {it["sid"]: it["path"] for it in idx.items if it.get("sid")}

    def __call__(self, c):
        p = self.per_sid.get(c.get("id"))
        if p:
            return p
        p, mateixa = self.idx.busca(c["artistes"], c["titol"])
        return p if p and mateixa else ""


def _desa(noves, hi_son=None):
    """Apunta les noves. hi_son(entrada) -> torna a ser en una llista: ja no cal preguntar-ho."""
    with config.canvia_json(_ruta(), {}) as d:
        t = d.setdefault("tretes", {})
        if hi_son:
            for k in [k for k, v in t.items() if not v.get("dj") and hi_son(v)]:
                del t[k]
        fetes = {_n(v.get("path")): k for k, v in t.items()}
        for c in noves:
            k = fetes.setdefault(_n(c["path"]), _clau(c))       # el mateix fitxer, un sol cop
            v = t.setdefault(k, dict(c, llistes=[], quan=time.time()))
            v["dj"] = bool(v.get("dj") or c.get("dj"))
            v["llistes"] += [x for x in c["llistes"] if x not in v["llistes"]]
    return len({_n(c["path"]) for c in noves})


def de_les_llistes(f, abans, ara, idx):
    """abans: les llistes de l'ultima comparacio; ara: les que s'acaben de llegir (compara()).
       Una llista que no s'ha pogut llegir sencera no diu que falti res, i el que hi havia hi segueix comptant."""
    on = _On(idx)
    senceres = {l["id"] for l in ara if not l["error"] and not l["avis"]}
    noms = {l["id"]: l["nom"] for l in ara}              # (el d'ara: li pots haver canviat el nom)
    ids, claus, paths = set(), set(), set()
    for l in ara:
        for t in l["les_tens"] + l["falten"]:
            ids.add(t.get("id"))
            claus.add(clau_canco(t["artists"], t["title"]))
        paths |= {_n(t["path"]) for t in l["les_tens"]}
    marcades = set(config.carrega()["llistes"].get("seleccionades") or [])
    for l in abans:
        if l.get("id") not in senceres and l.get("id") in marcades | {x["id"] for x in ara}:
            for c in _de(l):
                ids.add(c["id"])
                claus.add(clau_canco(c["artistes"], c["titol"]))
                paths.add(_n(on(c)))
    ids -= {"", None}
    paths.discard("")

    def hi_es(c):
        return c.get("id") in ids or clau_canco(c["artistes"], c["titol"]) in claus or _n(c.get("path")) in paths
    noves = []
    for l in abans:
        if l.get("id") not in senceres:
            continue
        for c in _de(l):
            if hi_es(c):
                continue
            c["path"] = on(c)
            if c["path"] and not hi_es(c):
                noves.append(dict(c, llistes=[noms.get(l["id"]) or l["nom"]], dj=False))
    n = _desa(noves, hi_es)
    if n:
        f.say("   %d cancons que tens ja no son a cap de les teves llistes: decideix que en fas a Llistes." % n)


def _tretes_dj(genere, feta, actuals, tens, d):
    """Les que el programa va posar a la llista d'aquest genere i ja no son a cap llista DJ.
       actuals: ids que hi ha ara; tens(sid) -> path si la tens i no es en cap llista DJ."""
    out = []
    for sid in feta.get("teves") or []:
        if sid in actuals or (d.get("quedes") or {}).get(sid, 0) > (feta.get("quan") or 0):
            continue            # (te l'has quedat i la llista encara no s'ha tornat a omplir)
        p = tens(sid)
        if p:
            a, t = biblioteca.art_tit(p)
            out.append({"artistes": [x.strip() for x in a.split(",") if x.strip()], "titol": t, "id": sid, "path": p,
                        "llistes": [feta.get("nom") or genere], "dj": True})
    return out


def de_les_dj(f, fetes, contingut, tens):
    """fetes: llistes_dj.json; contingut: {genere: [ids que hi ha ara]}. Si alguna no s'ha pogut llegir no
       es mira res: la canco hi pot ser."""
    amb = {g: v for g, v in fetes.items() if v.get("teves")}
    if not amb or any(g not in contingut for g in amb):
        return
    actuals = {x for v in contingut.values() for x in v}
    d = config.llegeix_json(_ruta(), {}) or {}
    n = _desa([c for g, v in amb.items() for c in _tretes_dj(g, v, actuals, tens, d)])
    if n:
        f.say("   %d cancons les has tret de les llistes DJ: decideix que en fas a Llistes." % n)


def mira_dj(f, sp, idx):
    """Llegeix les llistes DJ del programa i hi busca el que n'has tret. Mai fa fallar res."""
    from . import llistes_dj
    fetes = {g: v for g, v in llistes_dj.llistes_fetes().items() if v.get("id") and v.get("teves")}
    if not fetes or not sp.te_credencials():
        return
    on, contingut, paths = _On(idx), {}, set()
    try:
        for g, v in fetes.items():
            f.comprova()
            tr, avis = sp.cancons_llista(v["id"])
            if avis:
                return
            contingut[g] = [t.get("id") for t in tr]
            paths |= {_n(on({"id": t.get("id"), "artistes": t["artists"], "titol": t["title"]})) for t in tr}
    except (OSError, ErrorSpotify) as e:
        f.say("   [!] No he pogut mirar les llistes DJ: %s" % e)
        return
    de_les_dj(f, fetes, contingut, lambda sid: "" if _n(on.per_sid.get(sid)) in paths else on.per_sid.get(sid) or "")


# ---------------------------------------------------------------------------
#  El que veu l'usuari
# ---------------------------------------------------------------------------
def pendents():
    """Les que esperen que decideixis, amb el fitxer on es ara (pot haver canviat de carpeta o de nom)."""
    d = config.llegeix_json(_ruta(), {}) or {}
    if not d.get("tretes"):
        return []
    cfg = config.carrega()
    k = config.carpetes(cfg)
    from . import organitza
    on, out, fora, vistos = None, [], [], set()
    for clau, v in d["tretes"].items():
        p = v.get("path")
        if not os.path.isfile(p or ""):
            if on is None:
                on = _On(biblioteca.Index([(x, e) for x, e in list(biblioteca._carrega_cau().items())
                                           if organitza._lloc(x, k) and os.path.isfile(x)]))
            p = on(v)
        if not p or _n(p) in vistos:
            if p or os.path.isdir(os.path.dirname(v.get("path") or "")):      # (disc desconnectat: no vol dir que ja no hi sigui)
                fora.append(clau)
            continue
        vistos.add(_n(p))
        e = biblioteca.info(p) or {}
        out.append({"clau": clau, "path": p, "nom": os.path.basename(p), "title": e.get("t") or v["titol"],
                    "artists": [e["a"]] if e.get("a") else v["artistes"], "id": v.get("id") or "", "dur": e.get("d") or 0,
                    "genere": e.get("g") or "", "energia": biblioteca.energia(e.get("al")), "llistes": v["llistes"], "dj": bool(v.get("dj")),
                    "quan": v.get("quan") or 0, "lloc": os.path.basename(k.get(organitza._lloc(p, k)) or os.path.dirname(p))})
    if fora:
        with config.canvia_json(_ruta(), {}) as d:
            for c in fora:
                (d.get("tretes") or {}).pop(c, None)
    return sorted(out, key=lambda x: (x["llistes"][0].lower(), x["nom"].lower()))


def queda(claus):
    """Te les quedes: no es torna a preguntar (fins que les tornis a posar i a treure)."""
    with config.canvia_json(_ruta(), {}) as d:
        for c in claus or []:
            v = (d.get("tretes") or {}).pop(c, None)
            if v:
                d.setdefault("quedes", {})[v.get("id") or c] = time.time()
    return len(pendents())


def cal_ignorar(p):
    """En eliminar-la: cal apuntar que no es torni a baixar? No, si nomes te la preguntavem perque ja no es a cap
       llista: el dia que l'hi tornis a posar es que la vols."""
    d = (config.llegeix_json(_ruta(), {}) or {}).get("tretes") or {}
    v = next((v for v in d.values() if _n(v.get("path")) == _n(p)), None) or d.get(biblioteca.sid_de(p) or "-")
    if not v or v.get("dj"):
        return True
    on = _On(biblioteca.Index([(p, biblioteca.info(p) or {})]))
    comp = config.llegeix_json(config.ruta_dades("ultima_comparacio.json"), {}) or {}
    return any(on(c) for l in comp.get("llistes") or [] for c in _de(l))
