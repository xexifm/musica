# -*- coding: utf-8 -*-
"""
Remixos de cancons de la col.leccio.
"""
import os
import re
import shutil

from . import biblioteca, config
from .feines import escriu_report
from .soulseek import Sockseek
from .text import art_tit_de_nom, clau_canco, es_remix, sa, titol_net
from .baixar import Baixada, _soundcloud
from .comu import _bitrate, _carpetes, _durada, _tags_fitxer


# ---------------------------------------------------------------------------
#  REMIXOS
# ---------------------------------------------------------------------------
def candidates_remix(f):
    """Cancons de la col.leccio que poden tenir remix (per triar-ne)."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    pref = cfg["etiquetes"]["prefix_remix"].upper()
    items = biblioteca.escaneja([k["coleccio"], k["noves"]], f)
    ja = set()
    if os.path.isdir(k["remixos"]):
        for fn in os.listdir(k["remixos"]):
            a, t = art_tit_de_nom(fn)
            ja.add(clau_canco(re.sub(r'^%s\s+' % re.escape(pref), '', a, flags=re.I), t))
    out = []
    for p, e in items:
        if os.path.normcase(k["remixos"]) in os.path.normcase(p):
            continue
        art, tit = e.get("a", ""), e.get("t", "")
        if not art or not tit or art.upper().startswith(pref) or es_remix(tit):
            continue
        out.append({"path": p, "artista": art, "titol": tit, "genere": e.get("g", ""),
                    "energia": biblioteca.energia(e.get("al")), "any": e.get("y", ""),
                    "te_remix": clau_canco(art, tit) in ja})
    out.sort(key=lambda x: (sa(x["artista"]), sa(x["titol"])))
    return {"cancons": out}


def remixos(f, cancons, opcions=None):
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    pref = cfg["etiquetes"]["prefix_remix"]
    usar_sc = opcions.get("soundcloud", cfg["fonts"].get("soundcloud", True))
    tmp = os.path.join(k["noves"], "_tmp_remix")
    os.makedirs(tmp, exist_ok=True)
    fets, sense = [], []
    f.parcial = lambda: {"fets": fets, "sense": list(sense) if f.aturant else [], "gates": b.gates,
                         "rebutjats": b.rebutjats}
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Buscant remixos de %d cancons ==" % len(cancons))
            for i, c in enumerate(cancons, 1):
                f.comprova()
                art, tit = c["artista"], c["titol"]
                primer = re.split(r'[,&]', art)[0].strip()
                query = "%s %s remix" % (primer, titol_net(tit))
                f.progres(i - 1, len(cancons), query)
                f.say("   [%d/%d] %s" % (i, len(cancons), query))
                # amb el que diu el sockseek al registre: una cerca pot trigar minuts
                path, _out = ss.baixa_cerca(query, tmp, silenci=False)
                ok = False
                if path:
                    if _bitrate(path) < b.min_br - 5:
                        b.rebutja(path, "el remix trobat no arriba a %d kbps" % b.min_br)
                    elif b.esp is not None and not b.esp.es_bona(path, b.min_khz)[0]:
                        b.rebutja(path, "remix tallat per sota de %.0f kHz" % b.min_khz)
                    else:
                        ra, rt = _tags_fitxer(path)
                        if not rt:
                            ra, rt = art_tit_de_nom(path)
                        ra = ra or primer
                        tr = {"artists": [ra], "title": rt, "year": "", "cover": "", "dur": _durada(path)}
                        desti = b.a_nou(path, tr, k["remixos"], pref)
                        if desti:
                            fets.append({"de": "%s - %s" % (art, tit), "nom": os.path.basename(desti), "path": desti})
                            ok = True
                if not ok:
                    sense.append(c)
        if usar_sc and sense:
            f.say("")
            f.say("== Provant a SoundCloud els %d sense remix ==" % len(sense))
            trs = [{"artists": [c["artista"]], "title": c["titol"], "dur": 0, "_c": c} for c in sense]
            _soundcloud(f, b, trs, tmp, remix=True, carpeta=k["remixos"], prefix=pref)
            for t in trs:
                if t.get("_ok"):
                    fets.append({"de": "%s - %s" % (t["_c"]["artista"], t["_c"]["titol"]),
                                 "nom": "%s %s - %s" % (pref, ", ".join(t["_remix"]["artists"]), t["_remix"]["title"]),
                                 "path": t["_remix"].get("_path")})
                    sense.remove(t["_c"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    f.say("")
    f.say("   Remixos baixats: %d   sense remix: %d" % (len(fets), len(sense)))
    escriu_report(f, "Remixos", [("Cancons", len(cancons)), ("Remixos baixats", len(fets)),
                                 ("Sense remix", len(sense))],
                  [("REMIXOS BAIXATS  -> son a " + k["remixos"],
                    "El 'millor' es el millor resultat de Soulseek (usuaris rapids i amb poca cua),\n"
                    "no un ranquing de popularitat: compta que n'hauras de descartar uns quants.",
                    ["   %s\n        -> %s" % (x["de"], x["nom"]) for x in fets]),
                   ("SENSE REMIX", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in sense]),
                   ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)", "",
                    ["   %s\n        %s" % (g["per"], g["gate"]) for g in b.gates] or None)])
    return {"fets": fets, "sense": sense, "gates": b.gates, "rebutjats": b.rebutjats}
