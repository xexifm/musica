# -*- coding: utf-8 -*-
"""
Etiquetar: proposar canvis -> la finestra els ensenya -> aplicar els triats.
"""
import hashlib
import os
import time

from . import biblioteca, config, dades, etiquetes, noms
from .feines import escriu_report
from .text import artista_canco, atoks, clau_canco, kt, sense_prefix, titols_canco
from .comu import _arrels, _carpetes, _durada, _spotify_si_pot, fitxers_de
from .classifica import posa_al_dia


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


def _clau_descart(art, tit, camp, valor, versio=True):
    if isinstance(valor, (bytes, bytearray)):
        valor = hashlib.md5(valor).hexdigest()[:16]
    return "%s|%s|%s" % (clau_canco(art, tit, versio), camp, kt(str(valor)) if camp != "caratula" else valor)


# ---------------------------------------------------------------------------
#  ETIQUETAR: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
def _font(fonts, camp):
    """De 'any: Spotify, caratula: Cover Art Archive' treu la font d'aquell camp."""
    for x in (fonts or "").split(", "):
        if x.startswith(camp + ": "):
            return x[len(camp) + 2:]
    return fonts


def _any(y):
    """L'any com a numero, o None si no n'hi ha o no pot ser ("0", "1900" de farciment)."""
    y = (y or "")[:4]
    return int(y) if y.isdigit() and 1920 <= int(y) <= time.localtime().tm_year + 1 else None


SENSE_XARXA = 5          # cancons seguides sense que contesti cap font: no hi ha connexio


def etiquetar_proposa(f, quina, camps, paths=None, parcial=False):
    """'quina': una carpeta o una llista (el selector de carpetes de la finestra). paths: nomes aquests
       fitxers (Revisar les noves), sense tocar el resultat parcial de la feina si no es demana (la
       Posada a punt si que el demana: nomes les que els falta alguna dada)."""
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
    avisos, falles, memoria = [], {}, dades.Memoria()
    if (vol_any or vol_cover or vol_tit) and sp is None:
        f.say("   (Sense Spotify connectat: busco a iTunes i MusicBrainz.)")
        avisos.append("Spotify no està connectat: busco només a iTunes i MusicBrainz.")
    if "titol" in camps and any(not os.path.normcase(a).startswith(noves_dir) for a in arrels):
        avisos.append("El títol i l'artista només els repasso a %s: les altres ja les has revisat." % config.NOMS["noves"])
    tots = fitxers_de(arrels) if paths is None else [p for p in paths if os.path.isfile(p)]
    fitxers = [p for p in tots if etiquetes.es_mp3(p)]
    if len(tots) > len(fitxers):
        avisos.append("%d fitxers no són mp3 i no els puc repassar aquí." % (len(tots) - len(fitxers)))
    f.say("== Dades d'Spotify: %d fitxers de %s ==" % (len(fitxers), ", ".join(arrels)))
    f.say("   Nomes et proposo canvis; no toco res fins que no ho aprovis.")
    f.say("   Album (energia), genere, BPM i tonalitat no es toquen mai.")
    propostes = []
    caratules = {}
    desc = descartats()
    n_desc = [0]

    def nou(canvis, camp, valor, dada):
        clau = _clau_descart(art, tit, camp, valor)
        if clau in desc or _clau_descart(art, tit, camp, valor, versio=False) in desc:
            n_desc[0] += 1
            return
        dada["descart"] = clau
        canvis[camp] = dada
    res = {"propostes": propostes, "arrel": arrel, "arrels": arrels, "feina_id": f.id, "avisos": avisos,
           "minim": float(cfg["etiquetes"].get("minim", 7.5))}
    if paths is None or parcial:
        f.parcial = res                   # la finestra les va ensenyant a mesura que surten
    f.interna["caratules"] = caratules    # i les pots aplicar sense esperar que acabi
    remixos_dir = os.path.normcase(k["remixos"]) if k["remixos"] else "\0"
    pref = cfg["etiquetes"].get("prefix_remix") or ""
    llindar_d = float(cfg["etiquetes"]["llindar_dades"])
    sense_resposta = 0
    for i, p in enumerate(fitxers, 1):
        if f.aturant:
            memoria.desa()
        f.comprova()
        f.progres(i - 1, len(fitxers), os.path.basename(p))
        art, tit = biblioteca.art_tit(p)
        if not art and not tit:
            continue
        dur = _durada(p)
        remix = os.path.normcase(p).startswith(remixos_dir)
        es_nou = os.path.normcase(p).startswith(noves_dir)
        canvis = {}
        buscat = sense_prefix(art, pref)             # "REMIX Fisher": aixi no el troba ningu
        cands, exacta = {}, None
        if vol_any or vol_cover or (vol_tit and es_nou):
            abans = sum(falles.values())
            sid = biblioteca.sid_de(p)
            if sid and sp is not None:               # l'ha baixat el programa: ja se sap quina canco es
                try:
                    exacta = memoria.te("id " + sid, buscat, tit, lambda s=sid: [sp.canco(s)], tot=True)[0]
                except Exception:      # noqa: BLE001 - es busca pel nom, com les altres
                    exacta = None
            cands = dades.candidats(sp if not exacta else None, buscat, tit, falles=falles, memoria=memoria,
                                    itunes=vol_any or not exacta)
            if exacta:
                cands["Spotify"] = [dict(exacta, title=tit, artists=[buscat], dur=dur)]     # segur: puntua 10
            sense_resposta = 0 if cands or sum(falles.values()) == abans else sense_resposta + 1
            if sense_resposta >= SENSE_XARXA:
                memoria.desa()
                raise RuntimeError("No em contesta ni Spotify ni iTunes: mira la connexió a Internet i torna-ho a provar. "
                                   "El que ja havia trobat es conserva.")
        # (el titol d'una que ha baixat el programa ja es el d'Spotify: si es diferent, l'has canviat tu)
        if vol_tit and es_nou and not exacta:
            cand, font = dades.identifica(sp, buscat, tit, dur, llindar=llindar, cands=cands)
            if cand:
                arts = cand["artists"]
                if buscat and (atoks(buscat) & atoks(" ".join(arts))):
                    arts = [buscat]
                pa = ", ".join(arts)
                pt = titols_canco(pa, cand["title"])[0]        # sense "- Remastered 2009" (regla 64)
                if kt(pt) != kt(tit) or atoks(pa) != atoks(buscat):
                    nou(canvis, "titol", "%s - %s" % (pa, pt),
                        {"actual": "%s - %s" % (art, tit), "proposat": "%s - %s" % (pa, pt),
                         "artista": pa, "titol": pt, "font": font, "punts": cand.get("punts10")})
        cur_y, cur_c = etiquetes.any_i_caratula(p)
        if vol_any or vol_cover:
            info = {}
            py, pc, font = dades.busca_dades(sp, buscat, tit, vol_any, vol_cover, dur, llindar_d, info=info,
                                             cands=cands, falles=falles)
            # nomes si no en tens o si es mes antic: el d'una reedicio no es mai millor que el teu
            if vol_any and py and (_any(cur_y) is None or int(py) < _any(cur_y)):
                nou(canvis, "any", py, {"actual": cur_y, "proposat": py, "font": _font(font, "any"),
                                        "punts": info.get("any")})
            if vol_cover and pc and (not cur_c or (etiquetes.mida_imatge(pc)[0] >= etiquetes.mida_imatge(cur_c)[0]
                                                   and not etiquetes.mateixa_imatge(cur_c, pc))):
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
    memoria.desa()
    f.say("")
    f.say("   %d fitxers amb canvis proposats." % len(propostes))
    for font, n in sorted(falles.items()):
        avisos.append("%s no ha contestat per a %d cançons. Torna a clicar «Proposar canvis» d'aquí a una estona: només "
                      "preguntarà per aquestes." % (font, n))
        f.say("   [!] %s no ha contestat per a %d cancons." % (font, n))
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
                posa_al_dia(f, [x["path"] for x in copia])
            f.comprova()
        p = d["path"]
        prop = per_path.get(p)
        if not prop or not os.path.exists(p):
            continue
        c = prop["canvis"]
        f.progres(i - 1, len(decisions), prop["nom"])
        fets_aqui = [x for x in ("titol", "any", "caratula", "brossa") if d.get(x) and x in c]
        guarda = etiquetes.copia_tag(p, amb_caratula="caratula" in fets_aqui)
        nt = na = ny = ncov = None
        if d.get("titol") and "titol" in c:
            nt = c["titol"]["titol"]
            na = artista_canco(c["titol"]["artista"], nt, pref)
            if prop["remix"]:
                nt = titols_canco(na, nt, remix=True)[0]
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
            d2, _t, hi_es = noms.on_va(os.path.dirname(p), na, nt, dur=_durada(p), remix=prop["remix"], propi=p)
            nom_bo = os.path.basename(d2)
            if nom_bo.lower() != os.path.basename(p).lower():
                try:
                    if hi_es:                   # mai "(2)" (regla 24): la troba Duplicats
                        f.say("   ??  Ja hi ha un \"%s\": aquest es queda amb el nom que tenia." % nom_bo)
                    else:
                        os.rename(p, d2)
                        biblioteca.mou_fitxer(p, d2)       # que no es perdi l'id d'Spotify ni com sona
                        desti = d2
                except Exception:
                    pass
        copia.append({"path": desti, "abans": p, "canvis": fets_aqui, "tag": guarda})
        f.say("   %s: %s%s" % (prop["nom"], ", ".join(fet), ("  ->  " + os.path.basename(desti)) if desti != p else ""))
        fets.append({"nom": os.path.basename(desti), "fet": fet, "abans": p, "path": desti})
    if copia:
        etiquetes.desa_backup(copia)
        posa_al_dia(f, [x["path"] for x in copia])       # el rekordbox.xml i les llistes DJ (abans, no)
    f.say("")
    f.say("   Canviats: %d" % len(fets))
    escriu_report(f, "Etiquetar", [("Canviats", len(fets))],
                  [("FITXERS ETIQUETATS", "Album, genere, BPM i tonalitat no s'han tocat.",
                    ["   %s\n        - %s" % (x["nom"], ", ".join(x["fet"])) for x in fets])])
    return {"fets": fets}
