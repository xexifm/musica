# -*- coding: utf-8 -*-
"""
Llistes "DJ + Genere" (ronda 12): les teves cancons repartides en una llista
per genere (la llista de 8-10 generes de Genere i energia), iguals a Spotify i
al rekordbox.xml.

PROPOSAR (`proposa`) -> la finestra ho ensenya i ho pots canviar -> CREAR
(`crea`). A Spotify es fan llistes NOVES (les velles les esborra l'usuari);
les que ja va fer el programa es tornen a omplir (`llistes_dj.json`).

D'on surt el genere de cada canco:
  - si la tens baixada i l'etiqueta Genere es un dels teus generes: aquest;
  - si no, les etiquetes d'estil d'internet de l'artista (classifica.Etiquetes):
    el genere amb mes pes i, si n'hi ha un altre de prop, tambe aquest (una
    canco pot anar a dues llistes).
"""
import os
import time
from collections import Counter

from . import biblioteca, classifica, config
from .comu import _arrels, fitxers_de
from .feines import escriu_report
from .spotify import LIKED, SCOPES_LLISTES, ErrorSpotify, Spotify
from .text import artista_principal, clau_canco, punts_10

PREFIX = "DJ "
SEGON = 0.35          # un segon genere amb aquest pes (o mes) tambe hi va
PUNTS_ID = 7.5        # puntuacio minima (0-10, regla 46) per acceptar que un resultat d'Spotify es la teva canco


def prefix(cfg=None):
    cfg = cfg or config.carrega()
    p = (cfg.get("classificacio") or {}).get("prefix_llistes")
    return PREFIX if p is None else p


def _ruta_ids():
    return config.ruta_dades("spotify_ids.json")


def _ruta_fetes():
    return config.ruta_dades("llistes_dj.json")


def llistes_fetes():
    """{genere: {"id", "nom", "n", "quan"}} de les llistes que ja ha fet el programa."""
    return config.llegeix_json(_ruta_fetes(), {}) or {}


# ---------------------------------------------------------------------------
#  1. PROPOSAR
# ---------------------------------------------------------------------------
def _generes_internet(et, generes, art, tit):
    """([(genere, pes)] ordenats segons les etiquetes d'internet (pes 0-1), repartiment per families)."""
    if not art:
        return [], {}
    de_art = et.artista(art)
    rep = classifica.repartiment(de_art)
    if tit and (not rep or max(rep.values()) < 0.6):
        rep = classifica.repartiment(Counter(de_art) + Counter(et.canco(art, tit, de_art)))
    pg = classifica._per_genere(rep, generes)
    pg = {g: v for g, v in pg.items() if v > 0}
    s = sum(pg.values())
    return (sorted(((g, v / s) for g, v in pg.items()), key=lambda x: -x[1]) if s else []), rep


def proposa(f, quina=None, de_spotify=True):
    cfg = config.carrega()
    generes = classifica.estructura((cfg.get("classificacio") or {}).get("generes"))
    if not generes:
        raise RuntimeError("Primer desa la teva llista de generes (a dalt, a Genere i energia).")
    mapa = classifica.mapa_etiquetes(generes)          # etiqueta (subgenere o genere) -> (genere, subgenere)
    per_nom = {g["nom"]: g for g in generes}
    pref = prefix(cfg)
    fetes = llistes_fetes()
    # les llistes DJ que ja va fer el programa tambe es llegeixen: el que hi posis a ma
    # (a Spotify) es reparteix com les altres i, si no es d'aquell genere, canvia de llista
    gen_de_llista = {v.get("id"): g for g, v in fetes.items() if v.get("id")}
    cancons, per_clau = [], {}
    res = {"cancons": cancons, "generes": [g["nom"] for g in generes], "prefix": pref,
           "fetes": fetes, "feina_id": f.id}
    f.parcial = lambda: {"cancons": cancons}

    # --- 1. les que tens (carpetes triades) ---
    fitxers = fitxers_de(_arrels(cfg, quina)) if quina else []
    f.say("== Les teves cancons (%d fitxers) ==" % len(fitxers))
    locals_ = []
    for i, p in enumerate(fitxers, 1):
        if i % 200 == 1:
            f.comprova()
            f.progres(i - 1, len(fitxers), "Llegint " + os.path.basename(p))
        e = biblioteca.info(p) or {}
        art, tit = biblioteca.art_tit(p)
        if not art or not tit:
            continue
        k = clau_canco([art], tit)
        if k in per_clau:
            continue
        c = {"clau": k, "artista": art, "titol": tit, "path": p, "nom": os.path.basename(p),
             "dur": e.get("d") or 0, "id": "", "genere_etiqueta": e.get("g", ""), "llistes": []}
        per_clau[k] = c
        locals_.append(c)
    biblioteca.desa_cau()
    idx = biblioteca.Index([(c["path"], biblioteca.info(c["path"]) or {}) for c in locals_]) if locals_ else None

    # --- 2. les de les teves llistes d'Spotify (i les que t'agraden) ---
    sp = Spotify(f, cfg)
    if de_spotify:
        f.say("")
        f.say("== Les cancons de les teves llistes d'Spotify ==")
        try:
            llistes = [l for l in sp.les_meves_llistes() if l.get("meva")]
        except ErrorSpotify as e:
            raise RuntimeError("No puc llegir les teves llistes d'Spotify (%s). Mira Configuracio > Spotify." % e)
        llistes.insert(0, {"id": LIKED, "nom": "Cancons que m'agraden"})
        for i, l in enumerate(llistes, 1):
            f.comprova()
            f.progres(i - 1, len(llistes), "Llegint " + l["nom"])
            try:
                tr, _avis = sp.cancons_llista(l["id"])
            except ErrorSpotify as e:
                f.say("   [!] %s: %s" % (l["nom"], e))
                continue
            nous = 0
            dj = gen_de_llista.get(l["id"])
            for t in tr:
                if not t.get("id") or not t.get("title"):
                    continue
                k = clau_canco(t["artists"], t["title"])
                c = per_clau.get(k)
                if c is None and idx is not None:
                    p = idx.te(t["artists"], t["title"])
                    c = next((x for x in locals_ if x["path"] == p), None) if p else None
                    if c is not None:
                        per_clau[k] = c
                if c is None:
                    c = {"clau": k, "artista": ", ".join(t["artists"]), "titol": t["title"], "path": "",
                         "nom": "", "dur": t.get("dur") or 0, "id": "", "genere_etiqueta": "", "llistes": []}
                    per_clau[k] = c
                    locals_.append(c)
                    nous += 1
                c["id"] = c["id"] or t["id"]
                if dj:
                    c.setdefault("en_dj", [])
                    if dj not in c["en_dj"]:
                        c["en_dj"].append(dj)
                elif l["nom"] not in c["llistes"]:
                    c["llistes"].append(l["nom"])
            f.say("   %-28s %4d cancons (%d que no tens baixades)%s" % (
                l["nom"][:28], len(tr), nous, "  [llista del programa]" if dj else ""))
        f.progres(len(llistes), len(llistes), "")

    # --- 3. el genere de cada una i l'id d'Spotify de les que nomes tens en local ---
    f.say("")
    f.say("== Repartint %d cancons entre els teus %d generes ==" % (len(locals_), len(generes)))
    ids = config.llegeix_json(_ruta_ids(), {}) or {}
    et = classifica.Etiquetes(f, cfg, sp if sp.te_credencials() else None)
    sense_id_buscar = False
    cerques = 0
    for i, c in enumerate(locals_, 1):
        f.comprova()
        if i % 10 == 1:
            f.progres(i - 1, len(locals_), "%s - %s" % (c["artista"], c["titol"]))
        g_et = mapa.get((c["genere_etiqueta"] or "").strip().lower())
        if g_et:
            c.update(generes=[g_et[0]], subgenere=g_et[1], de="etiqueta", punts=10.0, alternatives=[])
        else:
            gs, rep = _generes_internet(et, generes, artista_principal(c["artista"]), c["titol"])
            if gs:
                tria = [gs[0][0]] + [g for g, v in gs[1:2] if v >= SEGON]
                sub, _p = classifica.tria_sub(per_nom[gs[0][0]], rep, {})
                c.update(generes=tria, subgenere=sub, de="internet", punts=round(10 * gs[0][1], 1),
                         alternatives=[g for g, _v in gs[1:4]])
            else:
                c.update(generes=[], subgenere="", de="", punts=0.0, alternatives=[])
        dj = [g for g in c.get("en_dj") or [] if g in per_nom]
        if dj and not c["generes"]:
            # no se'n sap res mes: es queda on l'has posada
            c.update(generes=dj[:2], subgenere=dj[0], de="llista", punts=0.0)
        c["mou_de"] = [g for g in dj if g not in c["generes"]]
        if c["mou_de"]:
            f.say("   %s - %s: era a %s, pero es %s -> canvia de llista" % (
                c["artista"], c["titol"], ", ".join(pref + g for g in c["mou_de"]),
                ", ".join(c["generes"]) or "(sense genere)"))
        if not c["id"] and c["path"]:
            if c["clau"] in ids:
                c["id"] = ids[c["clau"]]
            elif not sense_id_buscar and sp.te_credencials():
                try:
                    c["id"] = _busca_id(sp, c) or ""
                    ids[c["clau"]] = c["id"]
                    cerques += 1
                    if cerques % 25 == 0:
                        config.escriu_json(_ruta_ids(), ids)
                except ErrorSpotify as e:
                    f.say("   [!] Spotify: %s. Les que falten les buscare la propera vegada." % e)
                    sense_id_buscar = True
        cancons.append(_publica(c))
    et.desa(forca=True)
    config.escriu_json(_ruta_ids(), ids)
    f.progres(len(locals_), len(locals_), "")

    per_gen = Counter(g for c in cancons for g in c["generes"])
    sense = sum(1 for c in cancons if not c["generes"])
    no_sp = sum(1 for c in cancons if not c["id"])
    f.say("")
    for g in res["generes"]:
        f.say("   %-24s %5d" % (pref + g, per_gen.get(g, 0)))
    f.say("   %-24s %5d" % ("(sense genere)", sense))
    f.say("   %d no son a Spotify (o no les he trobat): nomes aniran al rekordbox." % no_sp)
    escriu_report(f, "Proposta de llistes DJ", [
        ("Cancons", len(cancons)), ("Sense genere", sense), ("No trobades a Spotify", no_sp)] +
        [(pref + g, per_gen.get(g, 0)) for g in res["generes"]], [
        ("SENSE GENERE", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in cancons if not c["generes"]]),
        ("NO TROBADES A SPOTIFY", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in cancons if not c["id"]])])
    return res


def _busca_id(sp, c):
    """L'id d'Spotify d'una canco que nomes tens en local (o None si no es segur)."""
    from . import dades
    res = sp.cerca("%s %s" % (artista_principal(c["artista"]), c["titol"]), 10)
    if not res:
        return None
    m = dades._millor(res, c["artista"], c["titol"], c.get("dur") or 0, True)
    return m.get("id") if m and punts_10(m.get("punts", 0)) >= PUNTS_ID else None


def _publica(c):
    return {k: c.get(k) for k in ("clau", "artista", "titol", "path", "nom", "id", "generes", "de",
                                  "punts", "alternatives", "genere_etiqueta", "llistes", "subgenere", "en_dj", "mou_de")}


def recorda_id(artista, titol, sid):
    """Quan el programa baixa una canco d'una llista d'Spotify, en desa l'id: aixi, a les
       llistes DJ, va a la MATEIXA canco d'Spotify (no a una altra versio del mateix artista)."""
    if not sid:
        return
    ids = config.llegeix_json(_ruta_ids(), {}) or {}
    k = clau_canco([artista], titol)
    if ids.get(k) != sid:
        ids[k] = sid
        config.escriu_json(_ruta_ids(), ids)


# ---------------------------------------------------------------------------
#  2. CREAR (Spotify) i, si ho vols, posar el genere a les etiquetes
# ---------------------------------------------------------------------------
def crea(f, llistes, etiquetes=None):
    """llistes: [{"genere", "ids": [id d'Spotify...]}]. etiquetes: [{"path", "genere"}]
       (nomes les que l'usuari ha marcat) per escriure el Genere als fitxers."""
    cfg = config.carrega()
    pref = prefix(cfg)
    sp = Spotify(f, cfg)
    fetes = llistes_fetes()
    resum = []
    res = {"llistes": resum, "etiquetes": None}
    f.parcial = lambda: {"llistes": resum}
    llistes = [l for l in llistes if l.get("ids")]
    if llistes:
        f.say("== Fent les llistes a Spotify ==")
        sp.connecta(scopes_necessaris=SCOPES_LLISTES)
    for i, l in enumerate(llistes, 1):
        f.comprova()
        g = l["genere"]
        nom = pref + g
        uris = ["spotify:track:" + x for x in dict.fromkeys(l["ids"]) if x]
        f.progres(i - 1, len(llistes), nom)
        pid, nova = _llista(sp, fetes.get(g, {}).get("id"), nom, len(uris))
        _omple(sp, pid, uris)
        fetes[g] = {"id": pid, "nom": nom, "n": len(uris), "quan": time.time()}
        config.escriu_json(_ruta_fetes(), fetes)
        f.say("   %s %-24s %4d cancons" % ("NOVA " if nova else "AL DIA", nom, len(uris)))
        resum.append({"genere": g, "nom": nom, "id": pid, "n": len(uris), "nova": nova,
                      "url": "https://open.spotify.com/playlist/" + pid})
    f.progres(len(llistes), len(llistes), "")
    if etiquetes:
        f.say("")
        res["etiquetes"] = classifica.aplica(f, [{"path": x["path"], "genere": x["genere"]} for x in etiquetes])
    if cfg["rekordbox"].get("activa", True):
        from . import organitza
        f.say("")
        try:
            res["xml"] = organitza.exporta_rekordbox(f)      # les mateixes llistes al rekordbox
        except Exception as e:     # noqa: BLE001 - Spotify ja esta fet
            f.say("   [!] No he pogut escriure el rekordbox.xml: %s" % e)
    escriu_report(f, "Llistes DJ a Spotify", [("Llistes", len(resum)),
                                              ("Noves", sum(1 for x in resum if x["nova"]))],
                  [("LLISTES", "", ["   %-24s %4d  %s" % (x["nom"], x["n"], x["url"]) for x in resum])])
    return res


def _llista(sp, pid, nom, n):
    """La llista del programa per a aquest genere: la que ja hi havia (amb el nom
       al dia) o una de nova. Torna (id, nova)."""
    desc = "Feta pel programa Musica: les teves cancons d'aquest genere (%d)." % n
    if pid:
        try:
            ara = sp.api("/playlists/%s?fields=id,name" % pid)
            if ara.get("name") != nom:
                sp.api("/playlists/" + pid, metode="PUT", cos={"name": nom})
            return pid, False
        except ErrorSpotify as e:
            if e.codi not in (403, 404):
                raise
    cos = {"name": nom, "public": False, "description": desc}
    try:
        d = sp.api("/me/playlists", metode="POST", cos=cos)
    except ErrorSpotify as e:
        if e.codi not in (403, 404, 405):
            raise
        d = sp.api("/users/%s/playlists" % sp.jo()["id"], metode="POST", cos=cos)
    return d["id"], True


def _omple(sp, pid, uris):
    """Deixa la llista amb exactament aquestes cancons (de 100 en 100)."""
    def crida(metode, tros):
        try:
            return sp.api("/playlists/%s/items" % pid, metode=metode, cos={"uris": tros})
        except ErrorSpotify as e:
            if e.codi != 404:
                raise
            return sp.api("/playlists/%s/tracks" % pid, metode=metode, cos={"uris": tros})
    crida("PUT", uris[:100])
    for i in range(100, len(uris), 100):
        crida("POST", uris[i:i + 100])
