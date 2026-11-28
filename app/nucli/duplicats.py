# -*- coding: utf-8 -*-
"""
Duplicats: agrupar copies de la mateixa canco i apartar les pitjors.
"""
import os
import re
from collections import defaultdict

from . import biblioteca, config
from .feines import escriu_report
from .text import atoks, kt, sa
from .comu import _arrel, _bitrate, _espectre, mou, qualitat_tupla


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
    cfg = config.carrega()
    arrel = _arrel(cfg, quina)
    esp = _espectre()
    fitxers = biblioteca.fitxers_audio(arrel, nomes_mp3=True)
    biblioteca.escaneja([arrel], f)
    f.say("== Buscant duplicats a %s (%d fitxers) ==" % (arrel, len(fitxers)))
    if esp is None:
        f.say("   [!] Sense ffmpeg/numpy no puc mirar l'espectre: trio per bitrate i mida.")
    grups = defaultdict(list)
    for p in fitxers:
        grups[clau_duplicat(p)].append(p)
    multi = [g for g in grups.values() if len(g) > 1]
    out = []
    f.parcial = {"arrel": arrel, "grups": out}
    try:
        for i, g in enumerate(multi, 1):
            f.comprova()
            f.progres(i - 1, len(multi), os.path.basename(g[0]))
            g.sort(key=lambda p: qualitat_tupla(p, esp), reverse=True)
            out.append({"fitxers": [{"path": p, "nom": os.path.basename(p),
                                     "carpeta": os.path.relpath(os.path.dirname(p), arrel),
                                     "khz": biblioteca.khz_de(p), "br": _bitrate(p),
                                     "mb": round(os.path.getsize(p) / 1048576, 1)} for p in g]})
    finally:
        biblioteca.desa_cau()
    f.say("   Grups amb duplicats: %d" % len(out))
    return {"arrel": arrel, "grups": out}


def duplicats_aplica(f, quina, decisions):
    """decisions: [{conserva: path, treu: [paths]}] -> les 'treu' van a _rebutjats."""
    cfg = config.carrega()
    arrel = _arrel(cfg, quina)
    rebutjat = os.path.join(arrel, "_rebutjats")
    moguts = []
    f.parcial = lambda: {"moguts": len(moguts), "carpeta": rebutjat}
    for d in decisions:
        for s in d.get("treu", []):
            if not os.path.exists(s) or s == d.get("conserva"):
                continue
            try:
                mou(s, rebutjat)
                biblioteca.oblida(s)
                moguts.append((os.path.basename(s), os.path.basename(d.get("conserva", ""))))
                f.say("   %s  -> _rebutjats" % os.path.basename(s))
            except Exception as e:
                f.say("   !! %s: %s" % (os.path.basename(s), e))
    biblioteca.desa_cau()
    escriu_report(f, "Netejar duplicats", [("Copies tretes", len(moguts))],
                  [("DUPLICATS TRETS  -> son a " + rebutjat, "",
                    ["   %s\n        (es conserva: %s)" % m for m in moguts])])
    return {"moguts": len(moguts), "carpeta": rebutjat}
