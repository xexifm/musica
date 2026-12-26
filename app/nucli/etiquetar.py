# -*- coding: utf-8 -*-
"""
Etiquetar: proposar canvis -> la finestra els ensenya -> aplicar els triats.
"""
import hashlib
import os
import time

from . import biblioteca, config, dades, etiquetes
from .feines import escriu_report
from .text import atoks, clau_canco, kt, netexja, unic
from .comu import _arrels, _carpetes, _durada, _spotify_si_pot, fitxers_de


# ---------------------------------------------------------------------------
#  Canvis descartats: no es tornen a proposar
# ---------------------------------------------------------------------------
def _ruta_descarts():
    return config.ruta_dades("etiquetes_descartades.json")


def descartats():
    return config.llegeix_json(_ruta_descarts(), {}) or {}


def descarta_etiquetes(claus):
    """claus: les 'descart' dels canvis que has tret (canco + camp + valor proposat)."""
    with config.canvia_json(_ruta_descarts(), {}) as d:
        for c in claus:
            if c:
                d[c] = time.strftime("%Y-%m-%d")
        return len(d)


def _clau_descart(art, tit, camp, valor):
    if isinstance(valor, (bytes, bytearray)):
        valor = hashlib.md5(valor).hexdigest()[:16]
    return "%s|%s|%s" % (clau_canco(art, tit), camp, kt(str(valor)) if camp != "caratula" else valor)


# ---------------------------------------------------------------------------
#  ETIQUETAR: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
def _font(fonts, camp):
    """De 'any: Spotify, caratula: Cover Art Archive' treu la font d'aquell camp."""
    for x in (fonts or "").split(", "):
        if x.startswith(camp + ": "):
            return x[len(camp) + 2:]
    return fonts


def etiquetar_proposa(f, quina, camps):
    """'quina': una carpeta o una llista (el selector de carpetes de la finestra)."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    arrels = _arrels(cfg, quina)
    arrel = arrels[0]
    noves_dir = os.path.normcase(k["noves"]) if k["noves"] else "\0"
    # titol i artista nomes es proposen per a les noves (les de la col.leccio ja estan revisades)
    vol_tit = "titol" in camps and any(os.path.normcase(a).startswith(noves_dir) for a in arrels)
    vol_any, vol_cover, vol_bros = "any" in camps, "caratula" in camps, "brossa" in camps
    llindar = float(cfg["etiquetes"]["llindar_titol"])
    sp = _spotify_si_pot(f, cfg) if (vol_any or vol_cover or vol_tit) else None
    if (vol_any or vol_cover or vol_tit) and sp is None:
        f.say("   (Sense Spotify connectat: busco a iTunes i MusicBrainz.)")
    fitxers = fitxers_de(arrels, nomes_mp3=True)
    f.say("== Dades d'Spotify: %d fitxers de %s ==" % (len(fitxers), ", ".join(arrels)))
    f.say("   Nomes et proposo canvis; no toco res fins que no ho aprovis.")
    f.say("   Album (energia), genere, BPM i tonalitat no es toquen mai.")
    propostes = []
    caratules = {}
    desc = descartats()
    n_desc = [0]

    def nou(canvis, camp, valor, dada):
        clau = _clau_descart(art, tit, camp, valor)
        if clau in desc:
            n_desc[0] += 1
            return
        dada["descart"] = clau
        canvis[camp] = dada
    res = {"propostes": propostes, "arrel": arrel, "arrels": arrels, "feina_id": f.id,
           "minim": float(cfg["etiquetes"].get("minim", 7.5))}
    f.parcial = res                       # la finestra les va ensenyant a mesura que surten
    f.interna["caratules"] = caratules    # i les pots aplicar sense esperar que acabi
    remixos_dir = os.path.normcase(k["remixos"]) if k["remixos"] else "\0"
    for i, p in enumerate(fitxers, 1):
        f.comprova()
        f.progres(i - 1, len(fitxers), os.path.basename(p))
        art, tit = biblioteca.art_tit(p)
        if not art and not tit:
            continue
        dur = _durada(p)
        remix = os.path.normcase(p).startswith(remixos_dir)
        es_nou = os.path.normcase(p).startswith(noves_dir)
        canvis = {}
        if vol_tit and es_nou:
            cand, font = dades.identifica(sp, art, tit, dur, llindar=llindar)
            if cand:
                arts = cand["artists"]
                if art and (atoks(art) & atoks(" ".join(arts))) and not remix:
                    arts = [art]
                pa, pt = ", ".join(arts), cand["title"]
                if kt(pt) != kt(tit) or atoks(pa) != atoks(art):
                    nou(canvis, "titol", "%s - %s" % (pa, pt),
                        {"actual": "%s - %s" % (art, tit), "proposat": "%s - %s" % (pa, pt),
                         "artista": pa, "titol": pt, "font": font, "punts": cand.get("punts10")})
        cur_y, cur_c = etiquetes.any_i_caratula(p)
        if vol_any or vol_cover:
            info = {}
            py, pc, font = dades.busca_dades(sp, art, tit, vol_any, vol_cover, dur,
                                             float(cfg["etiquetes"]["llindar_dades"]), info=info)
            if vol_any and py and py != cur_y:
                nou(canvis, "any", py, {"actual": cur_y, "proposat": py, "font": _font(font, "any"),
                                        "punts": info.get("any")})
            if vol_cover and pc and (not cur_c or not etiquetes.mateixa_imatge(cur_c, pc)):
                cid = "c%d" % len(caratules)
                nou(canvis, "caratula", pc, {"actual": etiquetes.miniatura(cur_c) if cur_c else None,
                                             "proposat": etiquetes.miniatura(pc), "id": cid,
                                             "font": _font(font, "caratula"), "punts": info.get("caratula")})
                if "caratula" in canvis:
                    caratules[cid] = pc
        if vol_bros:
            br = etiquetes.brossa(p)
            if br:
                nou(canvis, "brossa", ",".join(sorted(br)), {"camps": br})
        if canvis:
            propostes.append({"path": p, "nom": os.path.basename(p), "artista": art, "titol": tit,
                              "remix": remix, "es_nou": es_nou, "canvis": canvis})
            f.say("   [%d/%d] %s - %s: %s" % (i, len(fitxers), art, tit, ", ".join(
                k + ("" if canvis[k].get("punts") is None else " %.1f" % canvis[k]["punts"]) for k in canvis)))
    f.progres(len(fitxers), len(fitxers), "")
    f.say("")
    f.say("   %d fitxers amb canvis proposats." % len(propostes))
    if n_desc[0]:
        f.say("   (%d canvis que ja havies descartat no es tornen a proposar)" % n_desc[0])
    return res


def etiquetar_aplica(f, feina_proposta, decisions):
    """decisions: [{path, titol:bool, any:bool, caratula:bool, brossa:bool}]"""
    cfg = config.carrega()
    pref = cfg["etiquetes"]["prefix_remix"]
    res = feina_proposta.resultat or feina_proposta.instantania() or {}
    caratules = feina_proposta.interna.get("caratules", {})
    per_path = {p["path"]: p for p in res.get("propostes", [])}
    copia, fets = [], []
    f.parcial = {"fets": fets}
    for i, d in enumerate(decisions, 1):
        if f.aturant:            # la copia de seguretat del que ja s'ha canviat s'ha de desar igualment
            if copia:
                etiquetes.desa_backup(copia)
            f.comprova()
        p = d["path"]
        prop = per_path.get(p)
        if not prop or not os.path.exists(p):
            continue
        c = prop["canvis"]
        f.progres(i - 1, len(decisions), prop["nom"])
        guarda = etiquetes.copia_frames(p)
        nt = na = ny = ncov = None
        if d.get("titol") and "titol" in c:
            nt = c["titol"]["titol"]
            na = ("%s %s" % (pref, c["titol"]["artista"])) if prop["remix"] else c["titol"]["artista"]
        if d.get("any") and "any" in c:
            ny = c["any"]["proposat"]
        if d.get("caratula") and "caratula" in c:
            ncov = caratules.get(c["caratula"]["id"])
        try:
            fet = etiquetes.aplica(p, nt, na, ny, ncov, bool(d.get("brossa") and "brossa" in c))
            biblioteca.oblida(p)
        except Exception as e:
            f.say("   !! %s: %s" % (prop["nom"], e))
            continue
        desti = p
        if nt and prop["es_nou"]:
            nom_bo = netexja("%s - %s" % (na, nt)) + ".mp3"
            if nom_bo.lower() != os.path.basename(p).lower():
                d2 = unic(os.path.join(os.path.dirname(p), nom_bo))
                try:
                    os.rename(p, d2)
                    biblioteca.mou_fitxer(p, d2)       # que no es perdi l'id d'Spotify ni com sona
                    desti = d2
                except Exception:
                    pass
        copia.append({"path": desti, "frames": guarda})
        f.say("   %s: %s%s" % (prop["nom"], ", ".join(fet), ("  ->  " + os.path.basename(desti)) if desti != p else ""))
        fets.append({"nom": os.path.basename(desti), "fet": fet})
    if copia:
        etiquetes.desa_backup(copia)
    f.say("")
    f.say("   Canviats: %d" % len(fets))
    escriu_report(f, "Etiquetar", [("Canviats", len(fets))],
                  [("FITXERS ETIQUETATS", "Album, genere, BPM i tonalitat no s'han tocat.",
                    ["   %s\n        - %s" % (x["nom"], ", ".join(x["fet"])) for x in fets])])
    return {"fets": fets}
