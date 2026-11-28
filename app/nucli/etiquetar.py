# -*- coding: utf-8 -*-
"""
Etiquetar: proposar canvis -> la finestra els ensenya -> aplicar els triats.
"""
import os

from . import biblioteca, config, dades, etiquetes
from .feines import escriu_report
from .text import atoks, kt, netexja, unic
from .comu import _arrel, _carpetes, _durada, _spotify_si_pot


# ---------------------------------------------------------------------------
#  ETIQUETAR: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
def etiquetar_proposa(f, quina, camps):
    cfg = config.carrega()
    k = _carpetes(cfg)
    arrel = _arrel(cfg, quina)
    es_nou = os.path.normcase(arrel).startswith(os.path.normcase(k["noves"])) if k["noves"] else False
    vol_tit = "titol" in camps and es_nou
    vol_any, vol_cover, vol_bros = "any" in camps, "caratula" in camps, "brossa" in camps
    llindar = float(cfg["etiquetes"]["llindar_titol"])
    sp = _spotify_si_pot(f, cfg) if (vol_any or vol_cover or vol_tit) else None
    if (vol_any or vol_cover or vol_tit) and sp is None:
        f.say("   (Sense Spotify connectat: busco a iTunes i MusicBrainz.)")
    fitxers = biblioteca.fitxers_audio(arrel, nomes_mp3=True)
    f.say("== Etiquetar: %d fitxers de %s ==" % (len(fitxers), arrel))
    f.say("   Nomes et proposo canvis; no toco res fins que no ho aprovis.")
    f.say("   Album (energia), genere, BPM i tonalitat no es toquen mai.")
    propostes = []
    caratules = {}
    res = {"propostes": propostes, "arrel": arrel, "feina_id": f.id}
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
        canvis = {}
        if vol_tit:
            cand, font = dades.identifica(sp, art, tit, dur, llindar=llindar)
            if cand:
                arts = cand["artists"]
                if art and (atoks(art) & atoks(" ".join(arts))) and not remix:
                    arts = [art]
                pa, pt = ", ".join(arts), cand["title"]
                if kt(pt) != kt(tit) or atoks(pa) != atoks(art):
                    canvis["titol"] = {"actual": "%s - %s" % (art, tit), "proposat": "%s - %s" % (pa, pt),
                                       "artista": pa, "titol": pt, "font": font}
        cur_y, cur_c = etiquetes.any_i_caratula(p)
        if vol_any or vol_cover:
            py, pc, font = dades.busca_dades(sp, art, tit, vol_any, vol_cover, dur,
                                             float(cfg["etiquetes"]["llindar_dades"]))
            if vol_any and py and py != cur_y:
                canvis["any"] = {"actual": cur_y, "proposat": py, "font": font}
            if vol_cover and pc and (not cur_c or not etiquetes.mateixa_imatge(cur_c, pc)):
                cid = "c%d" % len(caratules)
                caratules[cid] = pc
                canvis["caratula"] = {"actual": etiquetes.miniatura(cur_c) if cur_c else None,
                                      "proposat": etiquetes.miniatura(pc), "id": cid, "font": font}
        if vol_bros:
            br = etiquetes.brossa(p)
            if br:
                canvis["brossa"] = {"camps": br}
        if canvis:
            propostes.append({"path": p, "nom": os.path.basename(p), "artista": art, "titol": tit,
                              "remix": remix, "es_nou": es_nou, "canvis": canvis})
            f.say("   [%d/%d] %s - %s: %s" % (i, len(fitxers), art, tit, ", ".join(canvis)))
    f.progres(len(fitxers), len(fitxers), "")
    f.say("")
    f.say("   %d fitxers amb canvis proposats." % len(propostes))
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
