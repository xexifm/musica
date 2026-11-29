# -*- coding: utf-8 -*-
"""
Ordenar: l'estructura de carpetes, MOURE a la col.leccio i rekordbox.

Estructura (numerada segons el cami de cada canco):

    MUSICA\\
    |-- 1 Noves\\                 <- el que es baixa (es revisa aqui)
    |   '-- Remixos\\
    |-- 2 Musica\\                <- la bona, per punxar (totes juntes)
    |-- _alternatives\\           <- amagada: Qualitat > tornar a buscar
    '-- rekordbox.xml

(Fins a la ronda 3 hi havia "2 Per revisar" i "3 Col.leccio": pla() proposa el
canvi i reorganitza() el fa.)

MOURE porta a la col.leccio les cancons de "1 Noves" que ja ho tenen tot
(titol, artista, energia, genere, any... es configura) i, si cal, actualitza
el rekordbox.xml perque el rekordbox les trobi en llistes.
"""
import os
import re
import shutil
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections import defaultdict

from . import biblioteca, config, sistema
from .feines import escriu_report
from .text import EXT_AUDIO, sa, unic

ANTIC = "Antic sistema (es pot esborrar)"
FITXERS_ANTICS = ("_sistema", "! MUSICA.bat", "! Com funciona (llegeix-me).pdf",
                  "! Report ultima execucio.txt", "! Configuracio.txt")


# ---------------------------------------------------------------------------
#  Reorganitzar les carpetes
# ---------------------------------------------------------------------------
def desti_nou(base):
    N = config.NOMS
    return {
        "coleccio": os.path.join(base, N["coleccio"]),
        "noves": os.path.join(base, N["noves"]),
        "remixos": os.path.join(base, N["noves"], N["remixos"]),
    }


PAPERERA = "(paperera de Windows)"


def _n_audio(p):
    return len(biblioteca.fitxers_audio(p)) if os.path.isdir(p) else 0


def _mateix(a, b):
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def pla():
    """Que s'hauria de moure per passar a l'estructura nova."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    base = k["base"]
    if not base:
        return {"base": "", "moviments": [], "programa_dins": False}
    nou = desti_nou(base)
    antigues = config.carpetes_antigues(cfg)
    etiq = {"coleccio": "La col.leccio", "remixos": "Els remixos", "noves": "Les noves",
            "rebutjats": "Les rebutjades (ja no cal guardar-les)",
            "millors": "Les millors versions (es revisen amb les noves)"}
    movs = []
    # primer les que viuen DINS d'una altra (remixos i rebutjades eren dins de _NOU)
    for clau in ("remixos", "rebutjats", "millors", "coleccio", "noves"):
        if clau in ("rebutjats", "millors"):
            de = antigues.get(clau, "")
            a = PAPERERA if clau == "rebutjats" else nou["noves"]
        else:
            de, a = k[clau], nou[clau]
        if de and not _mateix(de, a) and os.path.isdir(de):
            movs.append({"id": clau, "que": etiq[clau], "de": de, "a": a, "n": _n_audio(de),
                         "fusio": a != PAPERERA and os.path.exists(a)})
    for nom in FITXERS_ANTICS:
        p = os.path.join(base, nom)
        if os.path.exists(p):
            movs.append({"id": "antic:" + nom, "que": "Fitxer del sistema antic", "de": p,
                         "a": os.path.join(base, ANTIC, nom), "n": 0, "fusio": False})
    prog = os.path.normcase(config.ARREL_PROGRAMA).startswith(os.path.normcase(base) + os.sep)
    return {"base": base, "moviments": movs, "programa_dins": prog, "programa": config.ARREL_PROGRAMA,
            "estructura": [config.NOMS["noves"], config.NOMS["noves"] + "\\" + config.NOMS["remixos"],
                           config.NOMS["coleccio"]],
            "rekordbox": any(m["id"] == "coleccio" for m in movs)}


def _mou_arbre(de, a, f):
    """Mou una carpeta. Si el desti ja existeix, hi fusiona el contingut."""
    os.makedirs(os.path.dirname(a), exist_ok=True)
    if not os.path.exists(a):
        os.rename(de, a)
        biblioteca.reanomena_prefix(de, a)
        return
    os.makedirs(a, exist_ok=True)
    for nom in os.listdir(de):
        src, dst = os.path.join(de, nom), os.path.join(a, nom)
        if os.path.isdir(src) and os.path.isdir(dst):
            _mou_arbre(src, dst, f)
        else:
            dst = unic(dst)
            shutil.move(src, dst)
            if os.path.isdir(dst):
                biblioteca.reanomena_prefix(src, dst)
            else:
                biblioteca.mou_fitxer(src, dst)
    try:
        os.rmdir(de)
    except OSError:
        f.say("   (la carpeta %s no ha quedat buida: la deixo)" % de)


def reorganitza(f, ids):
    """Aplica els moviments triats del pla() i actualitza la configuracio."""
    p = pla()
    triats = [m for m in p["moviments"] if m["id"] in set(ids)]
    if not triats:
        return {"fets": 0}
    cfg = config.carrega()
    f.say("== Reorganitzant les carpetes de %s ==" % p["base"])
    fets = []
    f.parcial = lambda: {"fets": len(fets), "carpetes": config.carpetes()}
    for i, m in enumerate(triats, 1):
        f.comprova()
        f.progres(i - 1, len(triats), m["que"])
        if not os.path.exists(m["de"]):
            continue
        try:
            if m["a"] == PAPERERA:
                for x in biblioteca.fitxers_audio(m["de"]):
                    biblioteca.oblida(x)
                sistema.a_la_paperera(m["de"])
            elif os.path.isdir(m["de"]):
                _mou_arbre(m["de"], m["a"], f)
            else:
                os.makedirs(os.path.dirname(m["a"]), exist_ok=True)
                shutil.move(m["de"], unic(m["a"]))
            fets.append(m)
            f.say("   %s\n      %s\n   -> %s" % (m["que"], m["de"], m["a"]))
        except Exception as e:
            f.say("   !! %s: %s" % (m["de"], e))
    # les carpetes mogudes passen a derivar-se de la base; les altres es queden on son
    k = cfg["carpetes"]
    for m in fets:
        if m["id"] in ("coleccio", "noves", "remixos", "millors", "rebutjats"):
            k[m["id"]] = ""
        if m["id"] == "coleccio":
            from . import festa
            festa.reanomena_prefix(m["de"], m["a"])
    # la carpeta "2 Per revisar" de la ronda 2, si ha quedat buida
    revisar = os.path.join(p["base"], config.NOMS_ANTICS["revisar"])
    if os.path.isdir(revisar) and not any(os.scandir(revisar)):
        try:
            os.rmdir(revisar)
        except OSError:
            pass
    nou = desti_nou(p["base"])
    for c in nou:                       # les antigues que ja no existeixen, tambe fora
        if k.get(c) and not os.path.exists(k[c]):
            k[c] = ""
    antiga = any(k.get(c) and not _mateix(k[c], nou[c]) for c in nou)
    config.actualitza({"carpetes": k, "estructura_antiga": antiga})
    for c in nou:
        os.makedirs(config.carpetes()[c], exist_ok=True)
    biblioteca.desa_cau()
    if any(m["id"] == "coleccio" for m in fets) and cfg["rekordbox"].get("activa", True):
        try:
            exporta_rekordbox(f)
        except Exception as e:
            f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % e)
    escriu_report(f, "Reorganitzar carpetes", [("Moviments", len(fets))],
                  [("MOGUT", "", ["   %s\n        %s\n     -> %s" % (m["que"], m["de"], m["a"]) for m in fets])])
    return {"fets": len(fets), "carpetes": config.carpetes()}


def crea_estructura():
    """Crea les carpetes que falten (primer cop, sense sistema antic)."""
    for c, p in config.carpetes().items():
        if c not in ("base", "alternatives") and p:
            os.makedirs(p, exist_ok=True)


# ---------------------------------------------------------------------------
#  MOURE a la col.leccio
# ---------------------------------------------------------------------------
def _lloc(p, k):
    """A quina carpeta de l'estructura es: noves, remixos o coleccio."""
    n = os.path.normcase(p)
    for clau in ("remixos", "noves", "coleccio"):
        if k.get(clau) and n.startswith(os.path.normcase(k[clau]) + os.sep):
            return clau
    return ""


def _fila(p, e, cfg, k):
    m = cfg["moure"]
    minim = cfg["qualitat"]["khz_minim"] if m.get("qualitat_ok") else None
    lloc = _lloc(p, k)
    arrel = k["coleccio"] if lloc == "coleccio" else k["noves"]
    return {
        "path": p, "nom": os.path.basename(p), "lloc": lloc,
        "carpeta": os.path.relpath(os.path.dirname(p), arrel) if arrel else "",
        "titol": e.get("t", ""), "artista": e.get("a", ""), "album": e.get("al", ""),
        "energia": biblioteca.energia(e.get("al")), "genere": e.get("g", ""), "any": e.get("y", ""),
        "khz": e.get("khz"), "br": e.get("br", 0), "caratula": bool(e.get("c")),
        "falta": biblioteca.camps_que_falten(e, m["obligatoris"], minim),
    }


def per_moure(f):
    """Biblioteca: les cancons de '1 Noves' (i Remixos), amb el que els falta per
       poder anar a la col.leccio, i les de '2 Musica' (per escoltar-les, comparar-les
       amb Spotify i corregir-ne les etiquetes)."""
    from .accions import _espectre
    cfg = config.carrega()
    k = config.carpetes(cfg)
    if not k["noves"]:
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    items = biblioteca.escaneja([k["noves"]], f)
    if not cfg["moure"].get("inclou_remixos", True) and k["remixos"]:
        r = os.path.normcase(k["remixos"])
        items = [(p, e) for p, e in items if not os.path.normcase(p).startswith(r)]
    esp = _espectre() if cfg["moure"].get("qualitat_ok") else None
    if esp is not None:
        sense = [(p, e) for p, e in items if e.get("khz") is None and p.lower().endswith(".mp3")]
        for i, (p, e) in enumerate(sense, 1):
            if f.aturant:            # si l'atures, ensenya el que hi ha (sense mesurar la resta)
                break
            f.progres(i - 1, len(sense), "Mirant la qualitat: " + os.path.basename(p))
            e["khz"] = esp.talla_khz(p)
        biblioteca.desa_cau()
    files = [_fila(p, e, cfg, k) for p, e in sorted(items, key=lambda x: -x[1].get("m", 0))]
    col = biblioteca.escaneja([k["coleccio"]], f) if k["coleccio"] and os.path.isdir(k["coleccio"]) else []
    files += [_fila(p, e, cfg, k) for p, e in sorted(col, key=lambda x: (sa(x[1].get("a", "")), sa(x[1].get("t", ""))))]
    generes = sorted({e.get("g") for _p, e in col + items if e.get("g")}, key=sa)
    return {"files": files, "generes": generes, "obligatoris": cfg["moure"]["obligatoris"],
            "qualitat_ok": cfg["moure"].get("qualitat_ok", True), "carpeta": k["noves"],
            "desti": k["coleccio"], "khz_minim": cfg["qualitat"]["khz_minim"]}


def desa_etiquetes(canvis):
    """Escriu els camps editats a la taula de Moure.
       canvis: [{path, titol?, artista?, energia?, genere?, any?}]"""
    from mutagen.id3 import ID3, ID3NoHeaderError, TALB, TCON, TDRC, TIT2, TPE1
    cfg = config.carrega()
    k = config.carpetes(cfg)
    out, errors = [], []
    for c in canvis:
        p = c.get("path")
        if not p or not os.path.isfile(p):
            continue
        try:
            try:
                tags = ID3(p)
            except ID3NoHeaderError:
                tags = ID3()
            for camp, Frame, clau in (("titol", TIT2, "TIT2"), ("artista", TPE1, "TPE1"),
                                      ("energia", TALB, "TALB"), ("genere", TCON, "TCON"),
                                      ("any", TDRC, "TDRC")):
                if camp in c:
                    v = (c[camp] or "").strip()
                    if camp == "energia" and v and not v.startswith("+"):
                        v = "+" + v
                    tags.delall(clau)
                    if v:
                        tags.add(Frame(encoding=3, text=v))
            tags.save(p, v2_version=3)
            khz = biblioteca.khz_de(p)
            biblioteca.oblida(p)             # que es torni a llegir (pot tenir la mateixa mida i hora)
            e = biblioteca.info(p) or {}
            if khz is not None:
                e["khz"] = khz
            out.append(_fila(p, e, cfg, k))
        except Exception as e:
            errors.append("%s: %s" % (os.path.basename(p), e))
    biblioteca.desa_cau()
    return {"files": out, "errors": errors}


def mou(f, paths):
    """Mou a la col.leccio (totes juntes) i actualitza el rekordbox.xml."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    if not k["coleccio"]:
        raise RuntimeError("No hi ha carpeta de col.leccio configurada.")
    os.makedirs(k["coleccio"], exist_ok=True)
    f.say("== Movent %d cancons a %s ==" % (len(paths), k["coleccio"]))
    moguts = []
    f.parcial = lambda: {"moguts": len(moguts), "desti": k["coleccio"], "rekordbox": None}
    for i, p in enumerate(paths, 1):
        f.comprova()
        f.progres(i - 1, len(paths), os.path.basename(p))
        if not os.path.isfile(p):
            continue
        desti = unic(os.path.join(k["coleccio"], os.path.basename(p)))
        shutil.move(p, desti)
        biblioteca.mou_fitxer(p, desti)
        moguts.append(desti)
        f.say("   %s" % os.path.basename(desti))
    biblioteca.desa_cau()
    xml = None
    if moguts and cfg["rekordbox"].get("activa", True):
        try:
            xml = exporta_rekordbox(f)
        except Exception as e:
            f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % e)
    escriu_report(f, "Moure a la col.leccio", [("Mogudes", len(moguts))],
                  [("MOGUDES  -> " + k["coleccio"], "", ["   " + os.path.basename(x) for x in moguts])])
    return {"moguts": len(moguts), "desti": k["coleccio"], "rekordbox": xml}


# ---------------------------------------------------------------------------
#  rekordbox.xml
# ---------------------------------------------------------------------------
def ruta_xml(cfg=None):
    cfg = cfg or config.carrega()
    p = (cfg["rekordbox"].get("xml") or "").strip()
    if p:
        return p
    k = config.carpetes(cfg)
    base = k["base"] or os.path.dirname(k["coleccio"])
    return os.path.join(base, "rekordbox.xml")


def location(path):
    """Com escriu el rekordbox les rutes: file://localhost/C:/carpeta/fitxer.mp3"""
    p = os.path.abspath(path).replace("\\", "/")
    if not p.startswith("/"):
        p = "/" + p
    return "file://localhost" + urllib.parse.quote(p, safe="/:")


def _kind(path):
    return {".mp3": "MP3 File", ".m4a": "M4A File", ".flac": "FLAC File", ".wav": "WAV File",
            ".aiff": "AIFF File", ".aif": "AIFF File"}.get(os.path.splitext(path)[1].lower(), "MP3 File")


def exporta_rekordbox(f):
    """Escriu el rekordbox.xml amb tota la col.leccio i llistes per genere,
       per energia i per llista d'Spotify. Torna la ruta."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    rb = cfg["rekordbox"]
    items = [(p, e) for p, e in biblioteca.escaneja([k["coleccio"]], f) if p.lower().endswith(EXT_AUDIO)]
    festes = _llistes_festa(cfg, k)
    dins = {p for p, _e in items}
    for _n, ps in festes:                # peticions que ja tenies fora de la col.leccio (a 1 Noves)
        for p in ps:
            if p not in dins and os.path.isfile(p):
                e = biblioteca.info(p)
                if e is not None:
                    items.append((p, e))
                    dins.add(p)
    f.say("== Escrivint el rekordbox.xml (%d cancons) ==" % len(items))
    arrel = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
    ET.SubElement(arrel, "PRODUCT", Name="Musica", Version="2", Company="")
    col = ET.SubElement(arrel, "COLLECTION", Entries=str(len(items)))
    ids = {}
    for i, (p, e) in enumerate(items, 1):
        ids[p] = str(i)
        ET.SubElement(col, "TRACK", TrackID=str(i), Name=e.get("t") or os.path.splitext(os.path.basename(p))[0],
                      Artist=e.get("a", ""), Album=e.get("al", ""), Genre=e.get("g", ""),
                      Kind=_kind(p), Size=str(e.get("s", 0)), TotalTime=str(e.get("d", 0)),
                      Year=(e.get("y") or "")[:4], BitRate=str(e.get("br", 0)), SampleRate="44100",
                      Location=location(p))
    pls = ET.SubElement(arrel, "PLAYLISTS")
    root = ET.SubElement(pls, "NODE", Type="0", Name="ROOT", Count="1")
    musica = ET.SubElement(root, "NODE", Type="0", Name="Musica")
    carpetes = []

    def carpeta(nom, grups):
        grups = [(n, ps) for n, ps in grups if ps]
        if not grups:
            return
        nd = ET.SubElement(musica, "NODE", Type="0", Name=nom, Count=str(len(grups)))
        for n, ps in grups:
            pl = ET.SubElement(nd, "NODE", Name=n, Type="1", KeyType="0", Entries=str(len(ps)))
            for p in ps:
                ET.SubElement(pl, "TRACK", Key=ids[p])
        carpetes.append(nom)

    carpeta("Festes", festes)
    if rb.get("per_genere", True):
        g = defaultdict(list)
        for p, e in items:
            g[e.get("g") or "(sense genere)"].append(p)
        carpeta("Per genere", sorted(g.items(), key=lambda x: sa(x[0])))
    if rb.get("per_energia", True):
        g = defaultdict(list)
        for p, e in items:
            g[biblioteca.energia(e.get("al")) or "(sense energia)"].append(p)
        carpeta("Per energia", sorted(g.items()))
    if rb.get("per_llista", True):
        comp = config.llegeix_json(config.ruta_dades("ultima_comparacio.json"), {}) or {}
        idx = biblioteca.Index(items)
        grups = []
        for l in comp.get("llistes", []):
            ps = []
            for a, t in l.get("cancons", []):
                p = idx.te(a, t)
                if p and p in ids and p not in ps:
                    ps.append(p)
            grups.append((l.get("nom") or l.get("id"), ps))
        carpeta("Llistes Spotify", grups)
    musica.set("Count", str(len(carpetes)))
    desti = ruta_xml(cfg)
    os.makedirs(os.path.dirname(desti), exist_ok=True)
    tmp = desti + ".tmp"
    ET.ElementTree(arrel).write(tmp, encoding="UTF-8", xml_declaration=True)
    os.replace(tmp, desti)
    f.say("   %s" % desti)
    config.escriu_json(config.ruta_dades("rekordbox.json"), {"quan": time.time(), "n": len(items), "xml": desti})
    return desti


def _llistes_festa(cfg, k):
    """Una llista per festa: el que hi ha a cada carpeta 2 Musica/Festa/<data>
       i, de la festa actual, tambe les peticions que ja tenies."""
    from . import festa
    base = os.path.join(k["coleccio"], cfg["festa"].get("subcarpeta") or "Festa")
    grups = {}
    if os.path.isdir(base):
        for d in sorted(os.listdir(base), reverse=True):
            cami = os.path.join(base, d)
            if os.path.isdir(cami):
                grups["Festa " + d] = biblioteca.fitxers_audio(cami)
    nom, ps = festa.paths_festa()
    if nom:
        actual = grups.setdefault(nom, [])
        for p in ps:
            if p not in actual:
                actual.append(p)
    return [(n, ps) for n, ps in grups.items() if ps]


def estat_rekordbox():
    d = config.llegeix_json(config.ruta_dades("rekordbox.json"), None)
    return {"xml": ruta_xml(), "ultim": d}


def neteja_nom(s):
    return re.sub(r'[\\/:*?"<>|]', "", s or "").strip()
