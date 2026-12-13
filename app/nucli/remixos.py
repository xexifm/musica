# -*- coding: utf-8 -*-
"""
Remixos de cancons de la col.leccio.
"""
import os
import re
import shutil

from . import biblioteca, config
from . import opcions as op
from .feines import escriu_report
from .soulseek import Sockseek
from .text import art_tit_de_nom, clau_canco, es_remix, sa
from .baixar import Baixada, _soundcloud, tandes, titol_simple
from .comu import _carpetes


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


# un fitxer que es un remix (no l'original ni una "Extended Mix" / "Radio Edit")
_REMIX = re.compile(r'\b(remix|rmx|bootleg|rework|re-?edit|flip|vip|mashup|dub mix)\b', re.I)


def remixos(f, cancons, opcions=None):
    """De cada canco, fins a 3 remixos DIFERENTS per triar (opcions.py): no es busca amb
       el nom exacte sino per tandes, i el que tries va a 1 Noves/Remixos amb el prefix."""
    opcs = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    pref = cfg["etiquetes"]["prefix_remix"]
    usar_sc = opcs.get("soundcloud", cfg["fonts"].get("soundcloud", True))
    tmp = os.path.join(k["noves"], "_tmp_remix")
    os.makedirs(tmp, exist_ok=True)
    fets, sense, per_triar = [], [], []
    f.parcial = lambda: {"fets": fets, "per_triar": per_triar, "sense": list(sense) if f.aturant else [],
                         "gates": b.gates, "rebutjats": b.rebutjats}
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Buscant remixos de %d cancons (fins a %d opcions de cadascuna) ==" % (len(cancons), op.N))
            espera = op.grups_pendents()
            for i, c in enumerate(cancons, 1):
                f.comprova()
                art, tit = c["artista"], c["titol"]
                if "r:" + c["path"] in espera:
                    f.say("   [%d/%d] %s - %s: ja te remixos esperant que en triis un (Per triar)" % (
                        i, len(cancons), art, tit))
                    continue
                t = {"artists": [art], "title": tit}
                net = titol_simple(tit)
                consultes = [q + " remix" for q in tandes(t) if q.lower() != net.lower()]
                if len(net.split()) >= 2 or len(net) >= 6:
                    consultes.append(net + " remix")
                f.progres(i - 1, len(cancons), "%s - %s" % (art, tit))
                f.say("   [%d/%d] %s - %s" % (i, len(cancons), art, tit))

                def es_un_remix(r, net=net):
                    nom = os.path.splitext(r.get("nom") or "")[0]
                    return bool(_REMIX.search(nom)) and sa(net) in sa(nom.replace("_", " "))
                trobades = op.busca(f, ss, consultes, b, filtre=es_un_remix, grup="r:" + c["path"])
                if trobades:
                    g = {"grup": "r:" + c["path"], "tipus": "remix",
                         "objectiu": {"de": "%s - %s" % (art, tit), "artista": art, "titol": tit, "path": c["path"]},
                         "opcions": trobades}
                    op.registra(g["grup"], "remix", g["objectiu"], trobades)
                    per_triar.append(g)
                    f.say("        %d opcions: %s" % (len(trobades), ", ".join(o["nom_original"] for o in trobades)))
                else:
                    f.say("        cap remix")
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
    f.say("   Amb remixos per triar: %d   de SoundCloud: %d   sense remix: %d" % (len(per_triar), len(fets), len(sense)))
    escriu_report(f, "Remixos", [("Cancons", len(cancons)), ("Amb remixos per triar", len(per_triar)),
                                 ("De SoundCloud", len(fets)), ("Sense remix", len(sense))],
                  [("REMIXOS PER TRIAR  (a Activitat: escolta'ls i tria el que t'agradi; els altres s'esborren)", "",
                    ["   %s\n%s" % (g["objectiu"]["de"], "\n".join("        - %s" % o["nom_original"] for o in g["opcions"]))
                     for g in per_triar]),
                   ("REMIXOS DE SOUNDCLOUD  -> son a " + k["remixos"], "",
                    ["   %s\n        -> %s" % (x["de"], x["nom"]) for x in fets] or None),
                   ("SENSE REMIX", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in sense]),
                   ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)", "",
                    ["   %s\n        %s" % (g["per"], g["gate"]) for g in b.gates] or None)])
    return {"fets": fets, "per_triar": per_triar, "sense": sense, "gates": b.gates, "rebutjats": b.rebutjats}
