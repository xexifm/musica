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

from . import config, etiquetes
from .text import EXT_AUDIO, atoks_de, atoks_tot, art_tit_de_nom, keys_from, keys_titol, mateixa_versio

EXCLOU = {"_rebutjats", "_alternatives", "_per_confirmar"}


def exclosa(carpeta):
    """Carpetes de treball del programa: el que hi ha a dins encara no es (o ja no es) musica
       teva. Totes les _tmp* (la del mode festa no hi era i s'hi llegien fitxers a mig baixar)."""
    return carpeta in EXCLOU or carpeta.startswith("_tmp")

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
    aplica_moguts()


# Fitxers que ara son en un altre lloc (moguts, amb un altre nom o substituits per una copia millor): els
# sets desats i els BPM del rekordbox, que es guarden a part, els segueixen (sets.segueix_moguts).
_moguts = []


def segueix(vell, nou):
    if vell and nou and vell != nou:
        _moguts.append((vell, nou))


def aplica_moguts():
    if not _moguts:
        return
    with _bloq:
        ara, _moguts[:] = list(_moguts), []
    from . import sets
    sets.segueix_moguts(ara)


def _llegeix_fitxer(p):
    """Etiquetes i dades tecniques d'un fitxer."""
    from mutagen import File as MFile
    d = {"a": "", "t": "", "al": "", "g": "", "y": "", "br": 0, "d": 0}
    try:
        a = MFile(p, easy=True)
        if a is not None:
            def camp(facil, frame):         # el wav i l'aiff porten l'ID3 a dins (sense noms facils)
                v = a.get(facil) or getattr(a.get(frame), "text", None) or [""]
                return str(v[0]).strip()
            d["a"], d["t"] = camp("artist", "TPE1"), camp("title", "TIT2")
            d["al"], d["g"] = camp("album", "TALB"), camp("genre", "TCON")
            d["y"] = camp("date", "TDRC")[:4]
            info = getattr(a, "info", None)
            if info is not None:
                d["br"] = int((getattr(info, "bitrate", 0) or 0) / 1000)
                d["d"] = int(round(getattr(info, "length", 0) or 0))
    except OSError:
        d["_agafat"] = True         # el te un altre programa: no es pot saber que hi posa
    except Exception as e:          # noqa: BLE001
        # mutagen embolcalla els errors del disc en els seus
        if isinstance(e.__cause__ or e.__context__, OSError):
            d["_agafat"] = True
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
        dn[:] = [d for d in dn if not exclosa(d)]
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
    if d.pop("_agafat", False):
        # no s'ha pogut obrir (sona, o l'esta copiant algu): abans quedava desada com si no
        # tingues etiquetes i es tornava a baixar. El que ja se'n sabia, i es tornara a mirar
        if e and "c" in e:
            return dict(e)
        return dict(d, **{k: v for k, v in (e or {}).items() if k in _GUARDA})
    d["m"] = int(st.st_mtime)
    d["s"] = st.st_size
    mateix_so = bool(e) and e.get("d") == d.get("d")
    if e and "khz" in e and (e.get("s") == st.st_size or (e.get("re") and mateix_so)):
        d["khz"] = e["khz"]          # el so no ha canviat (nomes les etiquetes)
    if mateix_so:
        for x in ("ft", "st", "stv", "em", "fp"):     # com sona (classifica, estils): no canvia en reescriure etiquetes
            if e.get(x) is not None:
                d[x] = e[x]
    if e and e.get("sid"):
        d["sid"] = e["sid"]          # quina canco d'Spotify es (encara que li canviis el titol)
    if e and e.get("og"):
        d["og"] = e["og"]            # d'on va venir (etiqueta i carpeta de Soulseek): pista de genere
    if e and e.get("gu"):
        d["gu"] = e["gu"]            # el genere que hi va posar l'usuari (o que va acceptar)
    if e and "g" in e and d.get("g") and d["g"].strip().lower() != (e["g"] or "").strip().lower():
        d["gu"] = d["g"].strip().lower()     # l'ha canviat des de fora (Mp3tag, rekordbox): tambe es seu
    cau[p] = d
    return d


_GUARDA = ("khz", "ft", "sid", "og", "st", "stv", "em", "d", "gu", "rd", "fp")


def desa_genere_teu(p, genere):
    """L'usuari ha posat (o acceptat) aquest genere: el programa n'apren i no el torna a discutir. Els
       que ja portava el fitxer quan es va baixar no compten (regla 43: no els fem servir)."""
    e = info(p)
    if e is not None and genere:
        e["gu"] = genere.strip().lower()


def genere_teu(e):
    """El genere de l'etiqueta es el que hi va posar l'usuari (i no l'ha canviat ningu des de fora)."""
    return bool(e.get("gu")) and e["gu"] == (e.get("g") or "").strip().lower()


def oblida(p, so_nou=False):
    """Que es torni a llegir: el programa n'ha reescrit les etiquetes, o el fitxer ja no hi es.
       El que se'n sap i no depen de les etiquetes (kHz, com sona, quina canco d'Spotify es) es
       queda a la memoria marcat amb "re": abans nomes es guardava mentre el programa era obert
       i, si el tancaves abans de rellegir-la, es perdia i s'havia de tornar a escoltar.
       so_nou: hi ha posat un altre fitxer d'audio (nomes es conserva quina canco es)."""
    cau = _carrega_cau()
    e = cau.pop(p, None)
    if not e or not os.path.isfile(p):
        return
    guarda = {k: e[k] for k in (("sid",) if so_nou else _GUARDA) if e.get(k) is not None}
    if guarda:
        cau[p] = dict(guarda, m=0, s=-1, re=True)


def reanomena_prefix(vell, nou):
    """Quan es mou una carpeta sencera, la memoria segueix els fitxers
       (aixi no es perden les etiquetes llegides ni els kHz mesurats)."""
    cau = _carrega_cau()
    v = os.path.normcase(os.path.normpath(vell)) + os.sep
    n = 0
    with _bloq:
        for p in list(cau):
            if os.path.normcase(p).startswith(v):
                desti = os.path.join(nou, p[len(v):])
                cau[desti] = cau.pop(p)
                segueix(p, desti)
                n += 1
    desa_cau()
    return n


def mou_fitxer(vell, nou):
    """Mou l'entrada d'un fitxer a la memoria (despres d'un shutil.move o un rename)."""
    cau = _carrega_cau()
    if vell in cau:
        cau[nou] = cau.pop(vell)
    segueix(vell, nou)


def desa_sid(p, sid):
    """Quina canco d'Spotify es aquest fitxer (el programa l'ha baixat d'una llista)."""
    e = info(p)
    if e is not None and sid:
        e["sid"] = sid


def desa_remix_de(p, clau):
    """De quina canco es aquest remix (text.clau_canco): encara que el fitxer porti un altre titol o
       l'artista sigui qui fa el remix, i el moguis on el moguis, Remixos sap que ja en tens."""
    e = info(p)
    if e is not None and clau:
        e["rd"] = clau


def desa_origen(p, genere="", ruta=""):
    """El que deia el fitxer original de Soulseek abans d'etiquetar-lo: el genere que hi va
       posar qui el compartia i la carpeta d'on ve ("...\\Afro House 23 AUG\\..."). Es una
       pista de genere per CANCO (classifica.pistes_fitxer); l'etiqueta es reescriu i es perdria."""
    e = info(p)
    if e is not None and (genere or ruta):
        e["og"] = {"g": (genere or "")[:120], "r": (ruta or "")[:400]}


def comentari_de(p):
    """El Comentari de l'etiqueta (es llegeix el primer cop que cal i es recorda)."""
    e = info(p)
    if e is None:
        return ""
    if "co" not in e:
        e["co"] = etiquetes.comentari(p)
    return e["co"]


def origen_de(p):
    e = info(p)
    return (e or {}).get("og") or {}


def sid_de(p):
    e = info(p)
    return (e or {}).get("sid") or ""


def empremtes_vives():
    """Els ids d'empremta (empremta.py) de tots els fitxers coneguts."""
    return {e.get("fp") for e in list(_carrega_cau().values()) if e.get("fp")}


def desa_khz(p, khz):
    e = info(p)
    if e is not None:
        e["khz"] = khz


def khz_de(p):
    e = info(p)
    return e.get("khz") if e else None


def comprova_carpetes(c=None):
    """Error clar si la carpeta de musica que tens configurada ha desaparegut (un disc extern desconnectat,
       una carpeta amb el nom canviat). Abans el programa se la tornava a crear buida, creia que no tenies
       res i ho tornava a baixar tot; i el rekordbox.xml i la memoria quedaven buits."""
    k = config.carpetes(c)
    col = k["coleccio"]
    if not col:
        return
    base = k["base"] or os.path.dirname(col)
    falta = base if not os.path.isdir(base) else ""
    if not falta and not os.path.isdir(col):
        v = os.path.normcase(col) + os.sep          # una de nova, encara per crear, no es cap problema
        if any(os.path.normcase(p).startswith(v) for p in list(_carrega_cau())):
            falta = col
    if falta:
        raise RuntimeError("No trobo la teva carpeta de música: %s. Si és en un disc extern, connecta'l; si l'has "
                           "canviada de lloc o de nom, digues-me on és a Configuració > Carpetes. No he tocat res." % falta)


def _per_nom(cau, arrels, vius):
    """Les entrades de la memoria de fitxers que ja no son on eren, per (nom, mida)."""
    out = {}
    dins = [os.path.normcase(r) + os.sep for r in arrels if r]
    for p, e in cau.items():
        if p not in vius and e.get("s") and any(os.path.normcase(p).startswith(r) for r in dins) and not os.path.exists(p):
            out[(os.path.basename(p).lower(), e["s"])] = p
    return out


def escaneja(arrels, feina=None):
    """Llista de (path, info) de tots els fitxers d'audio de les carpetes."""
    cau = _carrega_cau()
    fitxers = []
    for r in arrels:
        fitxers += fitxers_audio(r)
    out = []
    n = len(fitxers)
    t0 = time.time()
    # un fitxer que has mogut tu amb l'explorador: la memoria el segueix (quina canco d'Spotify es, com
    # sona, els kHz). Abans es perdia i s'havia de tornar a escoltar
    vius = set(fitxers)
    nous = [p for p in fitxers if p not in cau]
    if nous:
        moguts = _per_nom(dict(cau), arrels, vius)
        for p in nous if moguts else []:
            try:
                vell = moguts.pop((os.path.basename(p).lower(), os.path.getsize(p)), None)
            except OSError:
                continue
            if vell and vell in cau:
                cau[p] = cau.pop(vell)
                segueix(vell, p)
    for i, p in enumerate(fitxers, 1):
        if feina is not None:
            if i % 50 == 0:
                feina.comprova()
                feina.progres(i, n, "Llegint la col.leccio")
        e = info(p, cau)
        if e is not None:
            out.append((p, e))
    # treu de la memoria els fitxers que ja no hi son (de les carpetes mirades que existeixen: amb el
    # disc desconnectat no s'ha esborrat res)
    arrels = [r for r in arrels if r and os.path.isdir(r)]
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
            it = {"path": p, "sid": e.get("sid") or "",
                  "k": keys_from(e.get("t") or stem) | keys_from(stem),
                  "a": atoks_tot(e.get("a", "")) | atoks_tot(stem),
                  "txt": "%s | %s" % (e.get("t") or "", stem)}
            if not e.get("t") and " - " not in stem.replace("_", " ") and "-" in stem:
                it["k"] |= keys_from(stem.split("-", 1)[1])          # "Darude-Sandstorm.mp3", sense etiquetes
            self.items.append(it)
            for k in it["k"]:
                self.idx[k].append(it)

    def te(self, artistes, titol):
        """Path del fitxer que ja tens d'aquesta canco (millor si es la mateixa versio), o None."""
        return self.busca(artistes, titol)[0]

    def busca(self, artistes, titol):
        """(path, mateixa_versio). Si nomes en tens una altra (un remix i es busca l'original, o al
           reves) torna aquella amb False."""
        at = atoks_de(artistes)
        altra = None
        for k in sorted(keys_titol(titol)):
            for c in self.idx.get(k, []):
                if not at or not c["a"] or (c["a"] & at):
                    if mateixa_versio(titol, artistes, c["txt"]):
                        return c["path"], True
                    altra = altra or c["path"]
        return altra, False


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


def generes_valids(cfg=None):
    """Les etiquetes Genere que valen (subgeneres i generes de la llista de l'usuari, en
       minuscules), o None si encara no te llista (llavors val qualsevol)."""
    from . import classifica
    cfg = cfg or config.carrega()
    g = classifica.estructura((cfg.get("classificacio") or {}).get("generes"))
    return set(classifica.mapa_etiquetes(g)) if g else None


def camps_que_falten(e, obligatoris, khz_min=None, generes_ok=None):
    """Que li falta a una canco per poder anar a la col.leccio. Amb 'generes_ok', un
       genere que no es de la llista de l'usuari no val: no sortiria a les llistes DJ."""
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
        elif c == "genere" and generes_ok is not None and e["g"].strip().lower() not in generes_ok:
            falta.append("genere_llista")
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


# Els grups dels grafics del tauler (Inici). La mateixa funcio serveix per comptar
# i per treure el llistat d'un grup quan el cliques.
KHZ_TRAMS = [(0, 16, "< 16 kHz"), (16, 17, "16-17 kHz"), (17, 18, "17-18 kHz"), (18, 19, "18-19 kHz"),
             (19, 20, "19-20 kHz"), (20, 99, ">= 20 kHz")]


def grup_de(camp, e):
    if camp == "genere":
        return e.get("g") or "(sense genere)"
    if camp == "energia":
        return energia(e.get("al")) or "(sense energia)"
    if camp == "decada":
        y = e.get("y") or ""
        return (y[:3] + "0s") if y[:4].isdigit() else "(sense any)"
    if camp == "khz":
        kz = e.get("khz")
        if kz is None:
            return "(sense mirar)"
        return next((t for a, b, t in KHZ_TRAMS if a <= kz < b), ">= 20 kHz")
    if camp == "bitrate":
        br = e.get("br") or 0
        return "320" if br >= 300 else "256" if br >= 250 else "192" if br >= 180 else "(menys de 192)" if br else "(?)"
    return ""


def _ordena(c, camp):
    if camp == "genere":
        return sorted(c.items(), key=lambda x: (x[0].startswith("("), -x[1], x[0]))
    if camp == "khz":
        ordre = [t for _a, _b, t in KHZ_TRAMS] + ["(sense mirar)"]
        return sorted(c.items(), key=lambda x: ordre.index(x[0]) if x[0] in ordre else 99)
    return sorted(c.items(), key=lambda x: (x[0].startswith("("), x[0]))


def cancons_grup(on, camp, valor, feina=None):
    """Les cancons d'un grup del tauler (p. ex. genere = House a la col.leccio)."""
    k = config.carpetes()
    arrel = k.get(on) or k["coleccio"]
    out = []
    for p, e in escaneja([arrel], feina) if arrel else []:
        if grup_de(camp, e) == valor:
            out.append({"path": p, "nom": os.path.basename(p), "artista": e.get("a", ""), "titol": e.get("t", ""),
                        "energia": energia(e.get("al")), "genere": e.get("g", ""), "any": e.get("y", ""),
                        "khz": e.get("khz"), "br": e.get("br", 0)})
    out.sort(key=lambda x: (x["artista"].lower(), x["titol"].lower()))
    return out


def estadistiques(feina=None):
    cfg = config.carrega()
    k = config.carpetes(cfg)
    khz_min = cfg["qualitat"]["khz_minim"]
    col = escaneja([k["coleccio"]], feina) if k["coleccio"] else []
    nou = escaneja([k["noves"]], feina) if k["noves"] else []

    def resum(items):
        c = {camp: Counter() for camp in ("genere", "energia", "decada", "khz", "bitrate")}
        dubtoses, sense_khz, baix_br, sense_caratula = 0, 0, 0, 0
        for _p, e in items:
            for camp in c:
                c[camp][grup_de(camp, e)] += 1
            kz = e.get("khz")
            if kz is None:
                sense_khz += 1
            elif kz < khz_min:
                dubtoses += 1
            if e.get("br") and e["br"] < 300:
                baix_br += 1
            if not e.get("c"):
                sense_caratula += 1
        return {
            "total": len(items),
            "generes": _ordena(c["genere"], "genere"),
            "energies": _ordena(c["energia"], "energia"),
            "decades": _ordena(c["decada"], "decada"),
            "khz": _ordena(c["khz"], "khz"),
            "bitrates": _ordena(c["bitrate"], "bitrate"),
            "dubtoses": dubtoses, "sense_khz": sense_khz, "baix_bitrate": baix_br,
            "sense_caratula": sense_caratula,
            "sense_energia": c["energia"].get("(sense energia)", 0),
            "sense_genere": c["genere"].get("(sense genere)", 0),
        }

    m = cfg["moure"]
    gok = generes_valids(cfg)
    pendents, llestes = [], []
    falten = Counter()                  # que falta a les noves per poder-les moure
    for p, e in nou:
        falta = camps_que_falten(e, m["obligatoris"], khz_min if m.get("qualitat_ok") else None, gok)
        falten.update(falta)
        fitxa = {"path": p, "nom": os.path.basename(p), "falta": falta,
                 "artista": e.get("a", ""), "titol": e.get("t", ""),
                 "energia": energia(e.get("al")), "genere": e.get("g", "")}
        (pendents if falta else llestes).append(fitxa)
    rmx = os.path.normcase(k["remixos"] or "\0")
    n_remix = sum(1 for p, _e in nou if os.path.normcase(p).startswith(rmx))
    flux = [
        {"clau": "noves", "nom": config.NOMS["noves"], "n": len(nou) - n_remix, "path": k["noves"]},
        {"clau": "remixos", "nom": config.NOMS["remixos"], "n": n_remix, "path": k["remixos"]},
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
        # les que esperen Genere i energia (la pantalla que les proposa)
        "n_gen_en": sum(1 for x in pendents if {"energia", "genere", "genere_llista"} & set(x["falta"])),
        "falten": falten.most_common(),
        "ultima_baixada": max((e.get("m", 0) for _p, e in nou), default=0),
        "khz_minim": khz_min,
    }
