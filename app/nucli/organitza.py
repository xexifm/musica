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

from . import biblioteca, config, etiquetes, sistema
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
        if c not in ("base", "alternatives", "confirmar") and p:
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


def _fila(p, e, cfg, k, gok=None):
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
        "llarga": etiquetes.es_marcada(biblioteca.comentari_de(p)),
        "falta": biblioteca.camps_que_falten(e, m["obligatoris"], minim, gok),
    }


def _dins(p, carpeta):
    """'p' es dins de 'carpeta' (o es la mateixa)."""
    if not p or not carpeta:
        return False
    a, b = os.path.normcase(os.path.abspath(p)), os.path.normcase(os.path.abspath(carpeta))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def comprova_carpetes(k):
    """Les noves i la col.leccio han de ser carpetes diferents: si son la mateixa,
       MOURE posaria cada canco al seu propi lloc amb un (2) al nom."""
    if k["noves"] and k["coleccio"] and _dins(k["noves"], k["coleccio"]) and _dins(k["coleccio"], k["noves"]):
        raise RuntimeError("La carpeta de les noves i la de la col.leccio son la mateixa (%s). "
                           "Canvia-ho a Configuracio > Carpetes > Canviar una carpeta concreta."
                           % k["coleccio"])


# Els "(2)", "(2) (2)"... que posava MOURE quan el desti ja tenia el mateix nom
_SUFIX = re.compile(r'^(?P<net>.+?)(?: \(\d+\))+$')


def noms_repetits(paths):
    """Fitxers amb " (2)" (o " (2) (2)"...) al final del nom. Per a cadascun, el nom
       net i si ja hi ha un fitxer amb aquest nom a la mateixa carpeta."""
    out = []
    for p in paths:
        stem, ext = os.path.splitext(os.path.basename(p))
        m = _SUFIX.match(stem)
        if not m:
            continue
        net = os.path.join(os.path.dirname(p), m.group("net") + ext)
        out.append({"path": p, "net": net, "existeix": os.path.exists(net)})
    return out


def neteja_noms(f, paths):
    """Treu els (2) dels noms. Si ja hi ha la mateixa canco amb el nom net, es queda
       la de mes qualitat amb el nom net i l'altra va a la paperera de Windows."""
    from .comu import _espectre, qualitat_tupla
    esp = _espectre()
    fets, paperera = [], []
    f.parcial = {"fets": fets, "paperera": paperera}
    # primer els de menys sufixos: "X (2)" abans que "X (2) (2)"
    for i, x in enumerate(sorted(noms_repetits(paths), key=lambda x: len(x["path"])), 1):
        f.comprova()
        p, net = x["path"], x["net"]
        f.progres(i - 1, len(paths), os.path.basename(p))
        if not os.path.isfile(p):
            continue
        try:
            if os.path.exists(net):
                if qualitat_tupla(p, esp) > qualitat_tupla(net, esp):
                    sistema.a_la_paperera(net)
                    biblioteca.oblida(net)
                    paperera.append(os.path.basename(net))
                else:
                    sistema.a_la_paperera(p)
                    biblioteca.oblida(p)
                    paperera.append(os.path.basename(p))
                    f.say("   %s  -> paperera (ja hi era, igual o millor)" % os.path.basename(p))
                    continue
            os.rename(p, net)
            biblioteca.mou_fitxer(p, net)
            fets.append(os.path.basename(net))
            f.say("   %s  ->  %s" % (os.path.basename(p), os.path.basename(net)))
        except Exception as e:
            f.say("   !! %s: %s" % (os.path.basename(p), e))
    biblioteca.desa_cau()
    if (fets or paperera) and config.carrega()["rekordbox"].get("activa", True):
        try:
            exporta_rekordbox(f)
        except Exception as e:
            f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % e)
    escriu_report(f, "Treure els (2) dels noms", [("Reanomenades", len(fets)), ("A la paperera", len(paperera))],
                  [("REANOMENADES", "", ["   " + x for x in fets]),
                   ("A LA PAPERERA  (copia repetida; es quedava la de mes qualitat)", "", ["   " + x for x in paperera])])
    return {"fets": fets, "paperera": paperera}


def per_moure(f, altres=None):
    """Biblioteca: les cancons de '1 Noves' (i Remixos), amb el que els falta per
       poder anar a la col.leccio, i les de '2 Musica' (per escoltar-les, comparar-les
       amb Spotify i corregir-ne les etiquetes)."""
    from .comu import _espectre, mesura_khz
    cfg = config.carrega()
    k = config.carpetes(cfg)
    if not k["noves"]:
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    comprova_carpetes(k)
    items = biblioteca.escaneja([k["noves"]], f)
    # si una carpeta es dins de l'altra, cada canco nomes a la seva
    if _dins(k["coleccio"], k["noves"]):
        items = [(p, e) for p, e in items if not _dins(p, k["coleccio"])]
    if not cfg["moure"].get("inclou_remixos", True) and k["remixos"]:
        r = os.path.normcase(k["remixos"])
        items = [(p, e) for p, e in items if not os.path.normcase(p).startswith(r)]
    gok = biblioteca.generes_valids(cfg)
    esp = _espectre() if cfg["moure"].get("qualitat_ok") else None
    if esp is not None:
        per_path = dict(items)
        # (si l'atures, ensenya el que hi ha sense mesurar la resta)
        for p, t in mesura_khz(f, [p for p, e in items if e.get("khz") is None and p.lower().endswith(".mp3")], esp):
            per_path[p]["khz"] = t
    files = [_fila(p, e, cfg, k, gok) for p, e in sorted(items, key=lambda x: -x[1].get("m", 0))]
    col = biblioteca.escaneja([k["coleccio"]], f) if k["coleccio"] and os.path.isdir(k["coleccio"]) else []
    if _dins(k["noves"], k["coleccio"]):
        col = [(p, e) for p, e in col if not _dins(p, k["noves"])]
    files += [_fila(p, e, cfg, k, gok) for p, e in sorted(col, key=lambda x: (sa(x[1].get("a", "")), sa(x[1].get("t", ""))))]
    # altres carpetes de l'ordinador (el selector de carpetes): es poden editar i moure a 2 Musica
    extra = []
    for a in altres or []:
        if not a or not os.path.isdir(a) or _dins(a, k["noves"]) or _dins(a, k["coleccio"]):
            continue
        for p, e in biblioteca.escaneja([a], f):
            fila = _fila(p, e, cfg, k, gok)
            fila.update({"lloc": "altra", "arrel": a,
                         "carpeta": os.path.relpath(os.path.dirname(p), os.path.dirname(a.rstrip("\\/")))})
            files.append(fila)
            extra.append((p, e))
    from . import classifica, noms
    teus = classifica.estructura((cfg.get("classificacio") or {}).get("generes"))
    if teus:      # nomes els de la teva llista: si no, la canco no surt a les llistes DJ
        generes = list(dict.fromkeys(s["nom"] for g in teus for s in g["subgeneres"]))
        generes += [g["nom"] for g in teus if g["nom"] not in generes]
    else:
        generes = sorted({e.get("g") for _p, e in col + items + extra if e.get("g")}, key=sa)
    return {"files": files, "generes": generes, "obligatoris": cfg["moure"]["obligatoris"],
            "repetits": noms_repetits([x["path"] for x in files]), "noms": noms.pendents(items + col, cfg),
            "qualitat_ok": cfg["moure"].get("qualitat_ok", True), "carpeta": k["noves"],
            "desti": k["coleccio"], "khz_minim": cfg["qualitat"]["khz_minim"]}


def desa_etiquetes(canvis):
    """Escriu els camps editats a la taula de Moure.
       canvis: [{path, titol?, artista?, energia?, genere?, any?}]"""
    from . import etiquetes
    cfg = config.carrega()
    k = config.carpetes(cfg)
    gok = biblioteca.generes_valids(cfg)
    out, errors = [], []
    for c in canvis:
        p = c.get("path")
        if not p or not os.path.isfile(p):
            continue
        try:
            camps = {}
            for camp in etiquetes.CAMPS_ID3:
                if camp in c:
                    v = (c[camp] or "").strip()
                    if camp == "energia" and v and not v.startswith("+"):
                        v = "+" + v
                    camps[camp] = v
            etiquetes.escriu_camps(p, camps)
            biblioteca.oblida(p)             # que es torni a llegir (pot tenir la mateixa mida i hora)
            e = biblioteca.info(p) or {}
            if camps.get("genere"):
                biblioteca.desa_genere_teu(p, camps["genere"])
            out.append(_fila(p, e, cfg, k, gok))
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
    comprova_carpetes(k)
    from . import etiquetes, noms
    from .comu import _durada, _espectre, mou_amb_paciencia, posa_al_lloc, qualitat_tupla
    esp = _espectre()
    os.makedirs(k["coleccio"], exist_ok=True)
    f.say("== Movent %d cancons a %s ==" % (len(paths), k["coleccio"]))
    moguts, paperera, ja = [], [], []
    f.parcial = lambda: {"moguts": len(moguts), "desti": k["coleccio"], "rekordbox": None}
    for i, p in enumerate(paths, 1):
        if f.aturant:            # les que ja s'han mogut han de sortir igualment al rekordbox.xml
            break
        f.progres(i - 1, len(paths), os.path.basename(p))
        if not os.path.isfile(p):
            continue
        if _dins(os.path.dirname(p), k["coleccio"]):
            ja.append(p)                       # ja hi es: no la moguis sobre ella mateixa
            continue
        desti = os.path.join(k["coleccio"], os.path.basename(p))
        try:
            hi_es = os.path.exists(desti)
            if hi_es:                          # el mateix nom, pero una altra versio (l'Extended): no es trepitja
                a, t = biblioteca.art_tit(p)
                if not noms.mateixa(desti, a, t, _durada(p)):
                    desti, t2, hi_es = noms.on_va(k["coleccio"], a, t, os.path.splitext(p)[1], _durada(p))
                    if not hi_es and t2 != t:
                        etiquetes.escriu_camps(p, {"titol": t2})
                        biblioteca.oblida(p)
            if hi_es:
                # la mateixa canco (mateix nom) ja hi es: es queda la de mes qualitat, sense "(2)"
                if qualitat_tupla(p, esp) > qualitat_tupla(desti, esp):
                    posa_al_lloc(p, desti)
                    biblioteca.oblida(desti, so_nou=True)
                    paperera.append(os.path.basename(desti) + "  (la que hi havia, pitjor)")
                    f.say("   ~~ %s: la nova es millor, la d'abans a la paperera" % os.path.basename(p))
                else:
                    sistema.a_la_paperera(p)
                    biblioteca.oblida(p)
                    paperera.append(os.path.basename(p) + "  (ja hi era igual o millor)")
                    f.say("   == %s: ja hi era (igual o millor); la de 1 Noves a la paperera" % os.path.basename(p))
                    continue
            else:
                mou_amb_paciencia(p, desti)    # a Windows, un fitxer que acaba de sonar pot estar agafat
        except Exception as e:
            f.say("   !! %s: %s" % (os.path.basename(p), e))
            continue
        biblioteca.mou_fitxer(p, desti)
        moguts.append(desti)
        f.say("   %s" % os.path.basename(desti))
    if ja:
        f.say("   (%d ja eren a la col.leccio)" % len(ja))
    biblioteca.desa_cau()
    xml = None
    if moguts and cfg["rekordbox"].get("activa", True):
        try:
            xml = exporta_rekordbox(f)
        except Exception as e:
            f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % e)
    f.comprova()
    dj = None
    if moguts:
        from . import llistes_dj         # les llistes DJ d'Spotify, iguals que les del rekordbox
        dj = llistes_dj.actualitza(f)
    escriu_report(f, "Moure a la col.leccio", [("Mogudes", len(moguts)), ("Repetides (paperera)", len(paperera))],
                  [("MOGUDES  -> " + k["coleccio"], "", ["   " + os.path.basename(x) for x in moguts]),
                   ("JA HI ERAN AMB EL MATEIX NOM  -> paperera de Windows", "", ["   " + x for x in paperera])])
    return {"moguts": len(moguts), "desti": k["coleccio"], "rekordbox": xml, "repetides": len(paperera),
            "llistes_dj": len((dj or {}).get("llistes") or [])}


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
    from . import sets
    norm = {os.path.normcase(p): p for p, _e in items}
    els_sets = [(n, [norm.get(os.path.normcase(p), p) for p in ps]) for n, ps in sets.per_rekordbox()]
    dins = {p for p, _e in items}
    for _n, ps in festes + els_sets:                # peticions que ja tenies fora de la col.leccio (a 1 Noves)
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
                      Comments=biblioteca.comentari_de(p), Year=(e.get("y") or "")[:4], BitRate=str(e.get("br", 0)), SampleRate="44100",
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
    carpeta("Sets", els_sets)            # en l'ordre del set (regla 75)
    if rb.get("per_genere", True):
        g = defaultdict(list)
        cl = cfg.get("classificacio") or {}
        from . import classifica
        teus = classifica.estructura(cl.get("generes"))
        if teus:
            # una llista per GENERE amb tots els seus subgeneres (Tech House, Deep House...
            # -> "House"); els mateixos generes que les llistes "DJ ..." d'Spotify
            mapa = classifica.mapa_etiquetes(teus)
            for p, e in items:
                gs = mapa.get((e.get("g") or "").strip().lower())
                g[gs[0] if gs else "(sense genere de la teva llista)"].append(p)
            ordre = [x["nom"] for x in teus] + ["(sense genere de la teva llista)"]
            carpeta("Llistes DJ", [(n, g[n]) for n in ordre])
        else:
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
        per_sid = {e["sid"]: p for p, e in items if e.get("sid")}
        grups = []
        for l in comp.get("llistes", []):
            ps = []
            for a, t, *sid in l.get("cancons", []):
                # primer pel fitxer que se sap que es aquesta canco (encara que li hagis canviat el nom)
                p = per_sid.get(sid[0] if sid else None) or idx.te(a, t)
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
