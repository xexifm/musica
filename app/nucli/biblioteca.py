# -*- coding: utf-8 -*-
"""
La teva col.leccio: que tens i com ho tens.

Llegeix les etiquetes de MUSICA i _NOU (subcarpetes incloses) i en fa un
index per saber si una canco ja la tens. La lectura es desa en una memoria
cau (biblioteca.json a la carpeta de dades) i nomes es tornen a llegir els
fitxers que han canviat: la primera vegada triga, les seguents son
instantanies.

No es compara mai pel nom del fitxer sinó per les etiquetes (artista i
titol), normalitzades: vegeu text.py.
"""
import os
import re
import threading
import time
from collections import Counter, defaultdict

from . import config
from .text import EXT_AUDIO, atoks, keys_from, art_tit_de_nom

EXCLOU = {"_rebutjats", "_tmp", "_tmp_remix", "_tmp_millors", "_tmp_caratules", "_tmp_sc"}

_bloq = threading.Lock()
_cau = None


def _ruta_cau():
    return config.ruta_dades("biblioteca.json")


def _carrega_cau():
    global _cau
    if _cau is None:
        _cau = config.llegeix_json(_ruta_cau(), {}) or {}
    return _cau


def desa_cau():
    # dict(...) es fa d'una tirada (sense deixar correr altres fils): aixi una
    # altra feina que estigui llegint la col.leccio alhora no ens fa petar
    with _bloq:
        if _cau is not None:
            config.escriu_json(_ruta_cau(), dict(_cau))


def _llegeix_fitxer(p):
    """Etiquetes i dades tecniques d'un fitxer."""
    from mutagen import File as MFile
    d = {"a": "", "t": "", "al": "", "g": "", "y": "", "br": 0, "d": 0}
    try:
        a = MFile(p, easy=True)
        if a is not None:
            d["a"] = (a.get("artist") or [""])[0].strip()
            d["t"] = (a.get("title") or [""])[0].strip()
            d["al"] = (a.get("album") or [""])[0].strip()
            d["g"] = (a.get("genre") or [""])[0].strip()
            d["y"] = str((a.get("date") or [""])[0])[:4]
            info = getattr(a, "info", None)
            if info is not None:
                d["br"] = int((getattr(info, "bitrate", 0) or 0) / 1000)
                d["d"] = int(round(getattr(info, "length", 0) or 0))
    except Exception:
        pass
    d["c"] = te_caratula(p)
    return d


def te_caratula(p):
    try:
        from mutagen import File as MFile
        a = MFile(p)
        tags = getattr(a, "tags", None) or {}
        if any(str(k).startswith("APIC") for k in tags.keys()):
            return True
        return bool(getattr(a, "pictures", None)) or "covr" in tags or "metadata_block_picture" in tags
    except Exception:
        return False


def fitxers_audio(arrel, nomes_mp3=False):
    out = []
    if not arrel or not os.path.isdir(arrel):
        return out
    ext = (".mp3",) if nomes_mp3 else EXT_AUDIO
    for dp, dn, fn in os.walk(arrel):
        dn[:] = [d for d in dn if d not in EXCLOU]
        for f in sorted(fn):
            if f.lower().endswith(ext):
                out.append(os.path.join(dp, f))
    return out


def info(p, cau=None):
    """Dades d'un fitxer, de la memoria cau si no ha canviat."""
    cau = _carrega_cau() if cau is None else cau
    try:
        st = os.stat(p)
    except OSError:
        return None
    e = cau.get(p)
    if e and e.get("m") == int(st.st_mtime) and e.get("s") == st.st_size and "c" in e:
        return e
    d = _llegeix_fitxer(p)
    d["m"] = int(st.st_mtime)
    d["s"] = st.st_size
    if e and "khz" in e and e.get("s") == st.st_size:
        d["khz"] = e["khz"]          # el so no ha canviat (nomes les etiquetes)
    cau[p] = d
    return d


def oblida(p):
    _carrega_cau().pop(p, None)


def reanomena_prefix(vell, nou):
    """Quan es mou una carpeta sencera, la memoria segueix els fitxers
       (aixi no es perden les etiquetes llegides ni els kHz mesurats)."""
    cau = _carrega_cau()
    v = os.path.normcase(os.path.normpath(vell)) + os.sep
    n = 0
    with _bloq:
        for p in list(cau):
            if os.path.normcase(p).startswith(v):
                cau[os.path.join(nou, p[len(v):])] = cau.pop(p)
                n += 1
    desa_cau()
    return n


def mou_fitxer(vell, nou):
    """Mou l'entrada d'un fitxer a la memoria (despres d'un shutil.move)."""
    cau = _carrega_cau()
    if vell in cau:
        cau[nou] = cau.pop(vell)


def desa_khz(p, khz):
    e = info(p)
    if e is not None:
        e["khz"] = khz


def khz_de(p):
    e = info(p)
    return e.get("khz") if e else None


def escaneja(arrels, feina=None):
    """Llista de (path, info) de tots els fitxers d'audio de les carpetes."""
    cau = _carrega_cau()
    fitxers = []
    for r in arrels:
        fitxers += fitxers_audio(r)
    out = []
    n = len(fitxers)
    t0 = time.time()
    for i, p in enumerate(fitxers, 1):
        if feina is not None:
            if i % 50 == 0:
                feina.comprova()
                feina.progres(i, n, "Llegint la col.leccio")
        e = info(p, cau)
        if e is not None:
            out.append((p, e))
    # treu de la memoria els fitxers que ja no hi son (de les carpetes mirades)
    vius = set(fitxers)
    for p in [p for p in list(cau) if p not in vius and any(
            os.path.normcase(p).startswith(os.path.normcase(r) + os.sep) for r in arrels if r)]:
        cau.pop(p, None)
    if time.time() - t0 > 0.5 or n:
        desa_cau()
    return out


class Index:
    """Que tens, per saber si una canco de la llista ja hi es."""

    def __init__(self, items):
        self.items = []
        self.idx = defaultdict(list)
        for p, e in items:
            stem = os.path.splitext(os.path.basename(p))[0]
            it = {"path": p,
                  "k": keys_from(e.get("t") or stem) | keys_from(stem),
                  "a": atoks(e.get("a", "")) | atoks(stem)}
            self.items.append(it)
            for k in it["k"]:
                self.idx[k].append(it)

    def te(self, artistes, titol):
        """Path del fitxer que ja tens d'aquesta canco, o None."""
        at = atoks(" ".join(artistes) if isinstance(artistes, (list, tuple)) else artistes)
        for k in keys_from(titol):
            for c in self.idx.get(k, []):
                if not at or not c["a"] or (c["a"] & at):
                    return c["path"]
        return None


def index_actual(feina=None, c=None):
    k = config.carpetes(c)
    return Index(escaneja([k["coleccio"], k["noves"]], feina))


def art_tit(p):
    """Artista i titol: primer les etiquetes; si no n'hi ha, el nom del fitxer."""
    e = info(p) or {}
    art, tit = e.get("a", ""), e.get("t", "")
    if not art or not tit:
        a2, t2 = art_tit_de_nom(p)
        art, tit = art or a2, tit or t2
    tit = re.sub(r'\.mp3$', '', tit, flags=re.I).replace("_", " ").strip()
    return art, tit


# ---------------------------------------------------------------------------
#  El tauler
# ---------------------------------------------------------------------------
RE_ENERGIA = re.compile(r'^\s*\+?\s*([0-9])\b')

CAMPS = {"titol": "Titol", "artista": "Artista", "energia": "Energia (Album)", "genere": "Genere",
         "any": "Any", "caratula": "Caratula"}


def camps_que_falten(e, obligatoris, khz_min=None):
    """Que li falta a una canco per poder anar a la col.leccio."""
    falta = []
    for c in obligatoris:
        if c == "titol" and not e.get("t"):
            falta.append(c)
        elif c == "artista" and not e.get("a"):
            falta.append(c)
        elif c == "energia" and not energia(e.get("al")):
            falta.append(c)
        elif c == "genere" and not e.get("g"):
            falta.append(c)
        elif c == "any" and not (e.get("y") or "")[:4].isdigit():
            falta.append(c)
        elif c == "caratula" and not e.get("c"):
            falta.append(c)
    if khz_min is not None and e.get("khz") is not None and e["khz"] < khz_min:
        falta.append("qualitat")
    return falta


def energia(album):
    m = RE_ENERGIA.match(album or "")
    return ("+%s" % m.group(1)) if m else ""


def estadistiques(feina=None):
    cfg = config.carrega()
    k = config.carpetes(cfg)
    khz_min = cfg["qualitat"]["khz_minim"]
    col = escaneja([k["coleccio"]], feina) if k["coleccio"] else []
    nou = escaneja([k["noves"]], feina) if k["noves"] else []

    def resum(items):
        genres, energies, decades = Counter(), Counter(), Counter()
        dubtoses, sense_khz, baix_br = 0, 0, 0
        for _p, e in items:
            genres[e.get("g") or "(sense genere)"] += 1
            energies[energia(e.get("al")) or "(buida)"] += 1
            y = e.get("y") or ""
            decades[(y[:3] + "0s") if y[:4].isdigit() else "(sense any)"] += 1
            kz = e.get("khz")
            if kz is None:
                sense_khz += 1
            elif kz < khz_min:
                dubtoses += 1
            if e.get("br") and e["br"] < 300:
                baix_br += 1
        return {
            "total": len(items),
            "generes": genres.most_common(14),
            "energies": sorted(energies.items(), key=lambda x: (x[0].startswith("("), x[0])),
            "decades": sorted(decades.items(), key=lambda x: (x[0].startswith("("), x[0])),
            "dubtoses": dubtoses, "sense_khz": sense_khz, "baix_bitrate": baix_br,
        }

    m = cfg["moure"]
    pendents, llestes = [], []
    for p, e in nou:
        falta = camps_que_falten(e, m["obligatoris"], khz_min if m.get("qualitat_ok") else None)
        fitxa = {"path": p, "nom": os.path.basename(p), "falta": falta,
                 "artista": e.get("a", ""), "titol": e.get("t", ""),
                 "energia": energia(e.get("al")), "genere": e.get("g", "")}
        (pendents if falta else llestes).append(fitxa)
    ultimes = sorted(nou, key=lambda x: -x[1].get("m", 0))[:12]
    rmx = os.path.normcase(k["remixos"] or "\0")
    n_remix = sum(1 for p, _e in nou if os.path.normcase(p).startswith(rmx))
    flux = [
        {"clau": "noves", "nom": config.NOMS["noves"], "n": len(nou) - n_remix, "path": k["noves"]},
        {"clau": "remixos", "nom": config.NOMS["remixos"], "n": n_remix, "path": k["remixos"]},
        {"clau": "millors", "nom": config.NOMS["millors"], "n": len(fitxers_audio(k["millors"])), "path": k["millors"]},
        {"clau": "rebutjats", "nom": config.NOMS["rebutjats"], "n": len(fitxers_audio(k["rebutjats"])), "path": k["rebutjats"]},
        {"clau": "coleccio", "nom": config.NOMS["coleccio"], "n": len(col), "path": k["coleccio"]},
    ]
    return {
        "carpetes": k,
        "flux": flux,
        "estructura_antiga": cfg.get("estructura_antiga", False),
        "col": resum(col),
        "nou": resum(nou),
        "pendents": pendents[:300],
        "n_pendents": len(pendents),
        "llestes": llestes[:300],
        "n_llestes": len(llestes),
        "ultimes": [{"path": p, "nom": os.path.basename(p), "artista": e.get("a", ""),
                     "titol": e.get("t", ""), "quan": e.get("m", 0), "khz": e.get("khz"),
                     "br": e.get("br", 0)} for p, e in ultimes],
        "khz_minim": khz_min,
    }
