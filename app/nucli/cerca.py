# -*- coding: utf-8 -*-
"""
Cerca a ma: a Spotify i directament a Soulseek.
"""

from . import biblioteca, config, dades
from .soulseek import Sockseek
from .spotify import Spotify
from .text import clau_canco
from .comu import track_publica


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
