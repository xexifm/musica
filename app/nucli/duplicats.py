# -*- coding: utf-8 -*-
"""
Duplicats: agrupar copies de la mateixa canco i apartar les pitjors.
"""
import os
import re
from collections import defaultdict

from . import biblioteca, config, sistema
from .feines import escriu_report
from .text import atoks, kt, sa
from .comu import _arrel, _bitrate, _carpetes, _espectre, qualitat_tupla


# ---------------------------------------------------------------------------
#  DUPLICATS: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
def clau_duplicat(path):
    """Nomes la paraula 'remix' fa que dues cancons NO siguin duplicats."""
    art, tit = biblioteca.art_tit(path)
    tit = tit or os.path.splitext(os.path.basename(path))[0]
    low = sa(tit)
    if re.search(r'\bremix\b', low):
        s = re.sub(r'[\(\[]\s*(feat|ft|featuring|with|con)\b[^\)\]]*[\)\]]', ' ', low)
        s = re.sub(r'\s\b(feat|ft|featuring)\b\.?.*$', '', s)
        nucli = re.sub(r'[^a-z0-9]+', ' ', s).strip()
    else:
        nucli = kt(tit)
        n2 = re.sub(r'\s+', ' ', re.sub(r'\b(19|20)\d{2}\b', ' ', nucli)).strip()
        nucli = n2 or nucli
    return (nucli, "".join(sorted(atoks(art))))


def duplicats_proposa(f, quina):
    """'quina': una carpeta o una llista (p. ex. 2 Musica + 1 Noves, per trobar una
       canco nova que ja tenies a la col.leccio)."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    arrels = []
    for q in (quina if isinstance(quina, (list, tuple)) else [quina]):
        a = _arrel(cfg, q)
        if a and a not in arrels:
            arrels.append(a)
    if not arrels:
        raise RuntimeError("Tria alguna carpeta.")
    arrel = arrels[0]
    esp = _espectre()
    fitxers, vistos = [], set()
    for a in arrels:                         # Remixos es dins de 1 Noves: cada fitxer un cop
        for p in biblioteca.fitxers_audio(a, nomes_mp3=True):
            n = os.path.normcase(os.path.abspath(p))
            if n not in vistos:
                vistos.add(n)
                fitxers.append(p)
    biblioteca.escaneja(arrels, f)
    f.say("== Buscant duplicats a %s (%d fitxers) ==" % (", ".join(arrels), len(fitxers)))
    col = os.path.normcase(k["coleccio"] or "\0")
    base = k["base"] or os.path.dirname(k["coleccio"] or arrel)

    def on(p):
        try:
            r = os.path.relpath(os.path.dirname(p), base)
            return os.path.dirname(p) if r.startswith("..") else r
        except ValueError:
            return os.path.dirname(p)

    def ordre(p):
        # la de mes qualitat; si empaten, la que ja es a la col.leccio (el rekordbox la coneix)
        return (qualitat_tupla(p, esp), os.path.normcase(p).startswith(col))
    if esp is None:
        f.say("   [!] Sense ffmpeg/numpy no puc mirar l'espectre: trio per bitrate i mida.")
    grups = defaultdict(list)
    for p in fitxers:
        grups[clau_duplicat(p)].append(p)
    multi = [g for g in grups.values() if len(g) > 1]
    out = []
    f.parcial = {"arrel": arrel, "arrels": arrels, "grups": out}
    try:
        for i, g in enumerate(multi, 1):
            f.comprova()
            f.progres(i - 1, len(multi), os.path.basename(g[0]))
            g.sort(key=ordre, reverse=True)
            out.append({"fitxers": [{"path": p, "nom": os.path.basename(p),
                                     "carpeta": on(p),
                                     "khz": biblioteca.khz_de(p), "br": _bitrate(p),
                                     "mb": round(os.path.getsize(p) / 1048576, 1)} for p in g]})
    finally:
        biblioteca.desa_cau()
    f.say("   Grups amb duplicats: %d" % len(out))
    return {"arrel": arrel, "arrels": arrels, "grups": out}


def duplicats_aplica(f, quina, decisions):
    """decisions: [{conserva: path, treu: [paths]}] -> les 'treu' van a la paperera de Windows."""
    moguts = []
    f.parcial = lambda: {"moguts": len(moguts)}
    for d in decisions:
        for s in d.get("treu", []):
            if not os.path.exists(s) or s == d.get("conserva"):
                continue
            try:
                sistema.a_la_paperera(s)
                biblioteca.oblida(s)
                moguts.append((os.path.basename(s), os.path.basename(d.get("conserva", ""))))
                f.say("   %s  -> paperera" % os.path.basename(s))
            except Exception as e:
                f.say("   !! %s: %s" % (os.path.basename(s), e))
    biblioteca.desa_cau()
    escriu_report(f, "Netejar duplicats", [("Copies tretes", len(moguts))],
                  [("DUPLICATS TRETS  -> a la paperera de Windows (es poden recuperar)", "",
                    ["   %s\n        (es conserva: %s)" % m for m in moguts])])
    return {"moguts": len(moguts)}
