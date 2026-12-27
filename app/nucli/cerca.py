# -*- coding: utf-8 -*-
"""
Cerca a ma: a la teva musica (al moment), a Spotify i directament a Soulseek.
"""

import os
from functools import lru_cache

from . import biblioteca, config, dades
from .soulseek import Sockseek
from .spotify import Spotify
from .text import brut, clau_canco, iguala
from .comu import track_publica


@lru_cache(maxsize=20000)
def _pla(s):
    """Per comparar el que s'escriu amb el que hi ha: sense accents ni signes ("dont stop" = "Don't Stop")."""
    return brut(iguala(s))


def cerca_meva(text, maxim=60):
    """El buscador de dalt: les teves cancons que tenen TOTES les paraules (a l'artista, el titol o el nom).
       Mira la memoria de la biblioteca (no llegeix les carpetes): respon mentre s'escriu.
       {"total", "cancons"}: primer les que comencen pel que has escrit i les de la col.leccio."""
    from . import organitza
    paraules = _pla(text or "").split()
    if not paraules:
        return {"total": 0, "cancons": []}
    cfg = config.carrega()
    k = config.carpetes(cfg)
    junt, out = " ".join(paraules), []
    for p, e in list(biblioteca._carrega_cau().items()):
        nom = os.path.splitext(os.path.basename(p))[0]
        t, a = _pla(e.get("t") or ""), _pla(e.get("a") or "")
        tot = " %s %s %s" % (a, t, _pla(nom))
        if not all(w in tot for w in paraules):
            continue
        lloc = organitza._lloc(p, k)
        if not lloc or any(biblioteca.exclosa(x) for x in os.path.normpath(p).split(os.sep)):
            continue
        paraula = all(" " + w in tot for w in paraules)           # "one" abans a "One" que a "Stone"
        out.append(((not (t.startswith(junt) or a.startswith(junt)), not paraula, lloc != "coleccio", a, t), p, e))
    out.sort(key=lambda x: x[0])
    hi_son = [(p, e) for _, p, e in out[:maxim * 2] if os.path.isfile(p)]
    fora = min(len(out), maxim * 2) - len(hi_son)
    return {"total": len(out) - fora, "cancons": [organitza._fila(p, e, cfg, k) for p, e in hi_son[:maxim]]}


# ---------------------------------------------------------------------------
#  CERCA A MA
# ---------------------------------------------------------------------------
def cerca_spotify(f, text):
    """Cada linia: 'Artista - Titol' o un enllac d'Spotify (canco, album, llista).
       Torna, per a cada linia, els candidats d'Spotify (el primer es el millor)."""
    cfg = config.carrega()
    sp = Spotify(f, cfg)
    sp.connecta()
    idx = None
    try:
        idx = biblioteca.index_actual(f, cfg)
    except Exception:
        pass
    linies = [l.strip() for l in (text or "").splitlines() if l.strip()]
    out = []
    f.parcial = {"linies": out}
    for i, l in enumerate(linies, 1):
        f.comprova()
        f.progres(i - 1, len(linies), l)
        if "spotify.com" in l or l.startswith("spotify:"):
            nom, trs = sp.de_enllac(l)
            for t in trs:
                t["clau"] = clau_canco(t["artists"], t["title"])
                ruta = idx.te(t["artists"], t["title"]) if idx else None
                t["tens"] = bool(ruta)
                out.append({"linia": "%s  [%s]" % (nom or l, l[:40]), "candidats": [dict(track_publica(t), path=ruta)]})
            f.say("   %s: %d cancons" % (nom or l, len(trs)))
            continue
        art, tit = (l.split(" - ", 1) + [""])[:2] if " - " in l else ("", l)
        res = sp.cerca(l, 10)
        if art:
            dades._millor(res, art, tit, 0, True)
        for t in res:
            t["clau"] = clau_canco(t["artists"], t["title"])
            t["_path"] = idx.te(t["artists"], t["title"]) if idx else None
            t["tens"] = bool(t["_path"])
        out.append({"linia": l, "candidats": [dict(track_publica(t), path=t["_path"]) for t in res[:6]]})
        f.say("   %s: %d resultats" % (l, len(res)))
    return {"linies": out}


def cerca_soulseek(f, query, tots_formats=False):
    cfg = config.carrega()
    with Sockseek(f, cfg) as ss:
        f.say("== Buscant a Soulseek: %s ==" % query)
        f.progres(0, 1, "Buscant: " + query)
        res = ss.cerca(query, tots_formats)
    f.say("   %d resultats" % len(res))
    return {"query": query, "resultats": res}
