# -*- coding: utf-8 -*-
"""
OPCIONS PER TRIAR (la manera estandard quan una cerca no es segura).

Quan no es pot saber del cert quin fitxer es el bo (una canco que no surt amb
el nom exacte d'Spotify, un remix...), es busca a Soulseek SENSE baixar, es
trien fins a 3 fitxers DIFERENTS (per nom) i es baixen a una carpeta amagada.
L'usuari les escolta i en tria una: aquella va al seu lloc (amb les etiquetes
que toquen) i les altres s'esborren. Tambe pot dir "cap d'aquestes".

Cada grup d'opcions te:
    grup      id ("b:<clau de la canco>" per a les baixades, "r:<path>" per als remixos)
    tipus     "baixar" (la canco d'Spotify) o "remix"
    objectiu  el que es buscava (la canco d'Spotify, o la canco de la qual es vol el remix)
    opcions   [{path, nom_original, cerca, usuari, khz, durada, semblanca?}]
Es desa a <dades>/per_triar.json; els fitxers, a <base>/_per_confirmar (amagada).

NO TORNAR A PREGUNTAR EL MATEIX (report de l'usuari): una canco que ja te opcions
esperant no es torna a buscar (`grups_pendents`), i els fitxers que ja t'he ensenyat
d'un grup (els que has dit que no, "cap", i el que has triat) es recorden a
<dades>/opcions_vistes.json i no es tornen a oferir (`busca(..., grup=)`). Si surt un
fitxer NOU, si que el pregunta.
"""
import os
import re
import time

from . import biblioteca, config, sistema
from .comu import _bitrate, _carpetes, _durada, _tags_fitxer, posa_al_lloc
from .soulseek import SenseSoulseek
from .text import art_tit_de_nom, sa

N = 3     # quantes opcions per triar


def nom_net(nom):
    """Per no oferir dues vegades el mateix fitxer (amb un altre numero de pista...)."""
    t = sa(os.path.splitext(os.path.basename(nom or ""))[0])
    t = re.sub(r'^[\d\s._\-]+', '', t)                    # "01 - ", "2329. ", "03.-"
    t = re.sub(r'[^a-z0-9]+', ' ', t)
    return t.strip()


def dir_opcions(cfg=None):
    d = _carpetes(cfg or config.carrega()).get("confirmar")
    if d:
        os.makedirs(d, exist_ok=True)
        sistema.amaga(d)
    return d


def busca(f, ss, consultes, b, n=N, filtre=None, ordre=None, grup=None, certa=None):
    """Busca (per tandes) sense baixar, tria fins a 'n' fitxers diferents que passin
       'filtre(resultat)' i els baixa a la carpeta d'opcions, amb el control de
       qualitat de la baixada 'b' (bitrate i kHz). Torna la llista d'opcions.
       Amb 'grup', no ofereix els fitxers que ja t'havia ensenyat d'aquell grup.
       certa(path): si una opcio es la canco sense cap dubte no en busca mes i torna nomes
       aquella, amb "certa": True."""
    desti = dir_opcions(b.cfg)
    if not desti:
        return []
    ja_vistes = vistes(grup) if grup else set()
    if ja_vistes:
        f.say("        (%d fitxers que ja t'havia ensenyat no te'ls torno a oferir)" % len(ja_vistes))
    vistos, cands = set(ja_vistes), []
    for q in consultes:
        f.comprova()
        f.progres(text="Buscant: " + q)
        try:
            res = ss.cerca(q)
        except SenseSoulseek:
            raise                      # sense connexio no cal provar les altres
        except Exception as e:
            f.say("   !! cerca '%s': %s" % (q, e))
            res = []
        res.sort(key=ordre or (lambda r: (not r.get("lliure"), -(r.get("velocitat") or 0))))
        for r in res:
            k = nom_net(r.get("nom"))
            if not k or k in vistos or (filtre and not filtre(r)):
                continue
            vistos.add(k)
            cands.append(dict(r, cerca=q))
        if len(cands) >= n * 2:
            break
    out = []
    for r in cands:
        if len(out) >= n:
            break
        f.comprova()
        f.progres(text="Baixant opcio: " + r["nom"])
        p = ss.baixa_link(r["link"], desti, timeout=300)
        if not p:
            continue
        br = _bitrate(p)
        tall = None
        if br and br < b.min_br - 5:
            _fora(p)
            continue
        if b.esp is not None:
            ok, tall = b.esp.es_bona(p, b.min_khz)
            if not ok:
                f.say("        (%s: %s, no l'ofereixo)" % (r["nom"], "tallada a %.1f kHz" % tall if tall
                                                          else "el fitxer no es pot sentir"))
                _fora(p)
                continue
        out.append({"path": p, "nom_original": r["nom"], "cerca": r["cerca"], "usuari": r.get("usuari", ""),
                    "khz": tall, "durada": _durada(p), "br": br})
        if certa and certa(p):
            for o in out[:-1]:
                _fora(o["path"])
            return [dict(out[-1], certa=True)]
    return out


def _fora(p):
    try:
        os.remove(p)
    except Exception:
        pass


# ---------------------------------------------------------------------------
#  Les que esperen que triis
# ---------------------------------------------------------------------------
def _ruta():
    return config.ruta_dades("per_triar.json")


def _llegeix():
    d = config.llegeix_json(_ruta(), None)
    if d is None:                       # les "per confirmar" de la versio d'abans (una opcio cadascuna)
        vell = config.llegeix_json(config.ruta_dades("per_confirmar.json"), []) or []
        d = [{"grup": "b:" + (x.get("track") or {}).get("clau", x.get("path", "")), "tipus": "baixar",
              "objectiu": x.get("track") or {}, "opcio": {k: v for k, v in x.items() if k != "track"},
              "quan": x.get("quan", time.time())} for x in vell]
        config.escriu_json(_ruta(), d)
    return d


def registra(grup, tipus, objectiu, opcions):
    _llegeix()                              # (si encara hi ha les de la versio d'abans, les passa)
    nous = {o["path"] for o in opcions}
    with config.canvia_json(_ruta(), []) as d:
        d[:] = [x for x in d if (x.get("opcio") or {}).get("path") not in nous]
        for o in opcions:
            d.append({"grup": grup, "tipus": tipus, "objectiu": objectiu, "opcio": o, "quan": time.time()})


def per_triar():
    """Els grups d'opcions que esperen que en triis una."""
    grups = {}
    for x in _llegeix():
        o = x.get("opcio") or {}
        if not os.path.isfile(o.get("path", "")):
            continue
        g = grups.setdefault(x["grup"], {"grup": x["grup"], "tipus": x["tipus"], "objectiu": x["objectiu"],
                                         "quan": x.get("quan", 0), "opcions": []})
        g["opcions"].append(o)
    return sorted(grups.values(), key=lambda g: -g["quan"])


def grups_pendents():
    """Els grups que tenen opcions esperant que en triis una (no es tornen a buscar)."""
    return {g["grup"] for g in per_triar()}


def _ruta_vistes():
    return config.ruta_dades("opcions_vistes.json")


def vistes(grup):
    return set((config.llegeix_json(_ruta_vistes(), {}) or {}).get(grup, []))


def _recorda_vistes(paths):
    """Els fitxers d'aquestes opcions (per nom) ja t'han sortit: no es tornen a oferir."""
    paths = set(paths)
    with config.canvia_json(_ruta_vistes(), {}) as d:
        for x in _llegeix():
            o = x.get("opcio") or {}
            if o.get("path") in paths and x.get("grup"):
                k = nom_net(o.get("nom_original") or o.get("path"))
                if k and k not in d.setdefault(x["grup"], []):
                    d[x["grup"]].append(k)


def _treu(paths):
    paths = set(paths)
    _llegeix()
    with config.canvia_json(_ruta(), []) as d:
        d[:] = [x for x in d if (x.get("opcio") or {}).get("path") not in paths]


def descarta(paths):
    """Aquestes opcions no: s'esborren (nomes de la carpeta d'opcions) i es recorden
       perque no es tornin a oferir ("cap d'aquestes" = descartar-les totes)."""
    _recorda_vistes(paths or [])
    dir_c = os.path.normcase(config.carpetes().get("confirmar") or "\0")
    n = 0
    for p in paths or []:
        if os.path.normcase(os.path.abspath(p)).startswith(dir_c) and os.path.isfile(p):
            _fora(p)
            n += 1
    _treu(paths or [])
    return n


def tria(f, path):
    """Aquesta es la bona: al seu lloc amb les etiquetes que toquen; les altres del grup, fora."""
    from .baixar import Baixada
    cfg = config.carrega()
    grups = {o["path"]: g for g in per_triar() for o in g["opcions"]}
    g = grups.get(path)
    if g is None:
        raise RuntimeError("Aquesta opcio ja no hi es (potser ja l'havies triada o descartada).")
    f.parcial = {"fets": []}
    if g["tipus"] == "millor":
        return _substitueix(f, g, path)
    b = Baixada(f, cfg)
    if g["tipus"] == "remix":
        ra, rt = _tags_fitxer(path)
        if not rt:
            ra, rt = art_tit_de_nom(path)
        o = g["objectiu"]
        ra = ra or re.split(r'[,&]', o.get("artista", ""))[0].strip()
        t = {"artists": [ra], "title": rt or os.path.splitext(os.path.basename(path))[0],
             "year": "", "cover": "", "dur": _durada(path)}
        desti = b.a_nou(path, t, b.k["remixos"], cfg["etiquetes"]["prefix_remix"])
    else:
        t = dict(g["objectiu"])
        b.a_nou(path, t, khz=next((o.get("khz") for o in g["opcions"] if o["path"] == path), None))
        desti = t.get("_path")
    altres = [o["path"] for o in g["opcions"] if o["path"] != path]
    _recorda_vistes([path])
    descarta(altres)
    _treu([path])
    biblioteca.desa_cau()
    ja = False
    if not desti and g["tipus"] != "remix" and t.get("_ja_hi_era") and os.path.isfile(t["_ja_hi_era"]):
        # report de l'usuari: sortia com a error. Ja la tens a 1 Noves (igual o millor):
        # la triada sobra i les opcions ja s'han esborrat
        desti, ja = t["_ja_hi_era"], True
        f.say("   Ja la tenies, igual o millor: %s (aquesta l'he esborrada)" % os.path.basename(desti))
    if not desti:
        motiu = "; ".join(r["motiu"] for r in b.rebutjats) or "no se per que"
        raise RuntimeError("No l'he pogut posar al seu lloc: %s" % motiu)
    if not ja:
        f.say("   %s" % os.path.basename(desti))
    o = next((o for o in g["opcions"] if o["path"] == path), {})
    fet = {"path": desti, "nom": os.path.basename(desti), "khz": o.get("khz"), "grup": g["grup"], "ja_hi_era": ja}
    if g["tipus"] != "remix":
        fet.update({k: v for k, v in g["objectiu"].items() if k in ("title", "artists", "cover", "cover_petita", "clau", "dur", "id")})
    return {"fets": [fet], "descartades": len(altres)}


def _substitueix(f, g, path):
    """Tornar a buscar: l'opcio triada va al lloc de la teva (mateix nom i les teves
       etiquetes); la teva, a la paperera de Windows; les altres opcions, fora."""
    from . import etiquetes
    orig = g["objectiu"].get("path", "")
    o = next((o for o in g["opcions"] if o["path"] == path), {})
    if not os.path.isfile(orig):
        raise RuntimeError("La teva canco ja no hi es (%s): potser l'has moguda." % os.path.basename(orig))
    try:
        etiquetes.copia_etiquetes(orig, path)
    except Exception as e:
        f.say("   (no he pogut copiar totes les etiquetes: %s)" % e)
    desti = os.path.splitext(orig)[0] + os.path.splitext(path)[1].lower()
    sid = biblioteca.sid_de(orig)
    posa_al_lloc(path, desti, vell=orig)
    biblioteca.oblida(orig)
    biblioteca.oblida(desti, so_nou=True)
    biblioteca.desa_sid(desti, sid)              # segueix sent la mateixa canco d'Spotify
    if o.get("khz") is not None:
        biblioteca.desa_khz(desti, o["khz"])
    altres = [x["path"] for x in g["opcions"] if x["path"] != path]
    descarta(altres)
    _treu([path])
    biblioteca.desa_cau()
    f.say("   %s  (la vella, a la paperera)" % os.path.basename(desti))
    fet = {"path": desti, "nom": os.path.basename(desti), "khz": o.get("khz"), "grup": g["grup"],
           "de": orig, "substituida": True}
    return {"fets": [fet], "descartades": len(altres)}
