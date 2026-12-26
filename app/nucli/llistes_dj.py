# -*- coding: utf-8 -*-
"""
Llistes "DJ + Genere" (ronda 12): les teves cancons repartides en una llista
per genere (la llista de 8-10 generes de Genere i energia), iguals a Spotify i
al rekordbox.xml.

PROPOSAR (`proposa`) -> la finestra ho ensenya i ho pots canviar -> CREAR
(`crea`). A Spotify es fan llistes NOVES (les velles les esborra l'usuari);
les que ja va fer el programa es tornen a omplir (`llistes_dj.json`).

QUINES CANCONS (decidit amb l'usuari, ronda 13): nomes les de 2 Musica i pel
genere de l'ETIQUETA, igual que el rekordbox.xml: les dues llistes son identiques.
Una de 2 Musica sense genere de la llista surt amb el d'internet proposat, pero
nomes hi entra si li poses a l'etiqueta. El que l'usuari posa a ma en una llista
DJ i encara no es a 2 Musica s'hi queda fins que hi arriba. `actualitza` les
torna a omplir soles despres de moure (si ja existeixen).
"""
import os
import re
import time
from collections import Counter

from . import biblioteca, classifica, config
from .comu import _arrels, fitxers_de
from .feines import escriu_report
from .spotify import LIKED, SCOPES_LLISTES, ErrorSpotify, Spotify
from .text import artista_principal, clau_canco, kt, punts_10, sa

PREFIX = "DJ "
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


def clau_versio(artista, titol):
    """clau_canco no distingeix les versions ("Pasilda" i "Pasilda (Inpetto Remix)"): aqui cada
       una es la seva. Si no, la segona no sortia a la llista d'Spotify (i al rekordbox si) o
       es quedava amb l'id de l'altra."""
    kc = clau_canco([artista], titol)
    sencer = re.sub(r'[^a-z0-9]+', ' ', sa(titol)).strip()
    return kc if sencer in ("", kt(titol)) else kc + "|" + sencer


# ---------------------------------------------------------------------------
#  1. PROPOSAR
# ---------------------------------------------------------------------------
def _generes_internet(et, generes, art, tit, path=None):
    """([(genere, pes)] ordenats segons les etiquetes d'internet (pes 0-1), repartiment per families)."""
    if not art:
        return [], {}
    rep = classifica.rep_canco(et, art, tit, path)
    pg = classifica._per_genere(rep, generes)
    pg = {g: v for g, v in pg.items() if v > 0}
    s = sum(pg.values())
    return (sorted(((g, v / s) for g, v in pg.items()), key=lambda x: -x[1]) if s else []), rep


def proposa(f, quina=None, de_spotify=True, amb_internet=True):
    """Les cancons de 2 Musica repartides per l'etiqueta Genere (decidit amb l'usuari:
       la llista DJ d'Spotify te EXACTAMENT les mateixes cancons que la del rekordbox.xml).
       Les que encara no tenen un genere de la llista surten amb el proposat d'internet,
       pero nomes hi entren si li poses a l'etiqueta. Les llistes d'Spotify es llegeixen
       per saber l'id exacte (de_spotify) i, les DJ del programa, pel que hi has posat a ma.
       'quina' ja no es fa servir (abans: carpetes); es mante per compatibilitat."""
    cfg = config.carrega()
    generes = classifica.estructura((cfg.get("classificacio") or {}).get("generes"))
    if not generes:
        raise RuntimeError("Primer desa la teva llista de generes (a dalt, a Genere i energia).")
    mapa = classifica.mapa_etiquetes(generes)          # etiqueta (subgenere o genere) -> (genere, subgenere)
    per_nom = {g["nom"]: g for g in generes}
    pref = prefix(cfg)
    fetes = llistes_fetes()
    # les llistes DJ que ja va fer el programa tambe es llegeixen: el que l'usuari hi posa a ma
    gen_de_llista = {v.get("id"): g for g, v in fetes.items() if v.get("id")}
    cancons, per_clau, per_sid = [], {}, {}
    # no_tocar: llistes DJ que no s'han pogut llegir senceres. No es tornen a omplir (es perdria
    # el que hi has posat a ma). esborrades: les que ja no son a la teva biblioteca d'Spotify
    # (esborrar-ne una es deixar-la de seguir: existeix pero no la veus).
    no_tocar, esborrades = [], []
    res = {"cancons": cancons, "generes": [g["nom"] for g in generes], "prefix": pref,
           "fetes": fetes, "feina_id": f.id, "no_tocar": no_tocar, "esborrades": esborrades}
    f.parcial = lambda: {"cancons": cancons}

    # --- 1. les de 2 Musica ---
    k = config.carpetes(cfg)
    fitxers = fitxers_de([k["coleccio"]]) if k.get("coleccio") and os.path.isdir(k["coleccio"]) else []
    f.say("== Les cancons de %s (%d fitxers) ==" % (os.path.basename(k.get("coleccio") or ""), len(fitxers)))
    f.say("   Nomes les de la col.leccio: aixi la llista d'Spotify i la del rekordbox son iguals.")
    locals_ = []
    for i, p in enumerate(fitxers, 1):
        if i % 200 == 1:
            f.comprova()
            f.progres(i - 1, len(fitxers), "Llegint " + os.path.basename(p))
        e = biblioteca.info(p) or {}
        art, tit = biblioteca.art_tit(p)
        if not art or not tit:
            continue
        kc = clau_versio(art, tit)
        if kc in per_clau:                # la mateixa canco dues vegades: cada fitxer es una canco del rekordbox
            kc = "%s|%s" % (kc, os.path.basename(p))
        c = {"clau": kc, "artista": art, "titol": tit, "path": p, "nom": os.path.basename(p),
             "dur": e.get("d") or 0, "id": e.get("sid") or "", "genere_etiqueta": e.get("g", ""), "llistes": []}
        per_clau[kc] = c
        if c["id"]:
            per_sid.setdefault(c["id"], c)
        locals_.append(c)
    biblioteca.desa_cau()
    idx = biblioteca.Index([(c["path"], biblioteca.info(c["path"]) or {}) for c in locals_]) if locals_ else None
    per_path = {c["path"]: c for c in locals_}

    # --- 2. Spotify: l'id exacte de cada una i el que has posat a ma a les llistes DJ ---
    sp = Spotify(f, cfg)
    if sp.te_credencials() and (de_spotify or gen_de_llista):
        f.say("")
        f.say("== Llegint les teves llistes d'Spotify ==" if de_spotify else "== Llegint les llistes DJ ==")
        try:
            totes = sp.les_meves_llistes()
            llistes = [l for l in totes if l["id"] in gen_de_llista or (l.get("meva") and de_spotify)]
            esborrades += [g for pid, g in gen_de_llista.items() if pid not in {l["id"] for l in totes}]
        except ErrorSpotify as e:
            raise RuntimeError("No puc llegir les teves llistes d'Spotify (%s). Mira Configuracio > Spotify." % e)
        if de_spotify:
            llistes.insert(0, {"id": LIKED, "nom": "Cancons que m'agraden"})
        for i, l in enumerate(llistes, 1):
            f.comprova()
            f.progres(i - 1, len(llistes), "Llegint " + l["nom"])
            dj = gen_de_llista.get(l["id"])
            try:
                tr, avis = sp.cancons_llista(l["id"])
                if dj and avis:
                    raise ErrorSpotify(0, avis)
            except ErrorSpotify as e:
                f.say("   [!] %s: %s%s" % (l["nom"], e, " -> no la tocare, per no perdre el que hi has posat a ma"
                                           if dj else ""))
                if dj:
                    no_tocar.append(dj)
                continue
            esperant = 0
            for t in tr:
                if not t.get("id") or not t.get("title"):
                    continue
                kc = clau_versio(", ".join(t["artists"]), t["title"])
                c = per_sid.get(t["id"]) or per_clau.get(kc)
                if c is None and idx is not None:
                    pth = idx.te(t["artists"], t["title"])
                    c = per_path.get(pth) if pth else None
                if c is None:
                    if not dj:
                        continue          # no es a 2 Musica: encara no va a cap llista DJ
                    # l'has posada a ma en una llista DJ i encara no es a 2 Musica:
                    # es queda on l'has posada fins que hi arribi
                    c = {"clau": kc, "artista": ", ".join(t["artists"]), "titol": t["title"], "path": "",
                         "nom": "", "dur": t.get("dur") or 0, "id": t["id"], "genere_etiqueta": "",
                         "llistes": [], "esperant": True}
                    per_clau[kc] = c
                    per_sid[t["id"]] = c
                    locals_.append(c)
                    esperant += 1
                if not c["id"]:
                    c["id"] = t["id"]
                    per_sid[t["id"]] = c
                if dj:
                    c.setdefault("en_dj", [])
                    if dj not in c["en_dj"]:
                        c["en_dj"].append(dj)
                elif l["nom"] not in c["llistes"]:
                    c["llistes"].append(l["nom"])
            f.say("   %-28s %4d cancons%s" % (l["nom"][:28], len(tr),
                                             ("  [llista del programa; %d encara no son a 2 Musica]" % esperant)
                                             if dj else ""))
        f.progres(len(llistes), len(llistes), "")

    # --- 3. el genere de cada una (l'etiqueta) i l'id de les que encara no en tenen ---
    f.say("")
    f.say("== Repartint %d cancons entre els teus %d generes ==" % (len(locals_), len(generes)))
    ids = config.llegeix_json(_ruta_ids(), {}) or {}
    et = classifica.Etiquetes(f, cfg, sp if sp.te_credencials() else None) if amb_internet else None
    sense_id_buscar = not sp.te_credencials()
    cerques = 0
    for i, c in enumerate(locals_, 1):
        f.comprova()
        if i % 10 == 1:
            f.progres(i - 1, len(locals_), "%s - %s" % (c["artista"], c["titol"]))
        dj = [g for g in c.get("en_dj") or [] if g in per_nom]
        c["mou_de"] = []
        if c.get("esperant"):
            c.update(generes=dj[:1], subgenere=dj[0] if dj else "", de="llista", punts=0.0, alternatives=[])
            cancons.append(_publica(c))
            continue
        g_et = mapa.get((c["genere_etiqueta"] or "").strip().lower())
        if g_et:
            c.update(generes=[g_et[0]], subgenere=g_et[1], de="etiqueta", punts=10.0, alternatives=[])
        elif et is not None:
            gs, rep = _generes_internet(et, generes, artista_principal(c["artista"]), c["titol"], c.get("path"))
            if gs:
                sub, _p = classifica.tria_sub(per_nom[gs[0][0]], rep, {})
                c.update(generes=[gs[0][0]], subgenere=sub, de="internet", punts=round(10 * gs[0][1], 1),
                         alternatives=[g for g, _v in gs[1:4]])
            else:
                c.update(generes=[], subgenere="", de="", punts=0.0, alternatives=[])
        else:
            c.update(generes=[], subgenere="", de="", punts=0.0, alternatives=[])
        c["mou_de"] = [g for g in dj if g not in c["generes"]] if c["de"] == "etiqueta" else []
        if c["mou_de"]:
            f.say("   %s - %s: era a %s, pero l'etiqueta diu %s -> canvia de llista" % (
                c["artista"], c["titol"], ", ".join(pref + g for g in c["mou_de"]), c["subgenere"]))
        if not c["id"]:
            if ids.get(c["clau"]) is not None:
                c["id"] = ids[c["clau"]]
            elif not sense_id_buscar:
                try:
                    c["id"] = _busca_id(sp, c) or ""
                    ids[c["clau"]] = c["id"]
                    cerques += 1
                    if cerques % 25 == 0:
                        _desa_ids(ids)
                except ErrorSpotify as e:
                    f.say("   [!] Spotify: %s. Les que falten les buscare la propera vegada." % e)
                    sense_id_buscar = True
            if c["id"]:
                biblioteca.desa_sid(c["path"], c["id"])
        cancons.append(_publica(c))
    if et is not None:
        et.desa(forca=True)
    _desa_ids(ids)
    biblioteca.desa_cau()
    f.progres(len(locals_), len(locals_), "")

    per_gen = Counter(g for c in cancons if c["de"] in ("etiqueta", "llista") for g in c["generes"])
    sense = [c for c in cancons if c["de"] not in ("etiqueta", "llista")]
    no_sp = [c for c in cancons if not c["id"]]
    f.say("")
    for g in res["generes"]:
        f.say("   %-24s %5d" % (pref + g, per_gen.get(g, 0)))
    f.say("   %d sense un genere de la teva llista a l'etiqueta (no hi van fins que l'hi posis)." % len(sense))
    f.say("   %d no son a Spotify (o no les he trobat): nomes al rekordbox." % len(no_sp))
    escriu_report(f, "Proposta de llistes DJ", [
        ("Cancons", len(cancons)), ("Sense genere de la llista", len(sense)), ("No trobades a Spotify", len(no_sp))] +
        [(pref + g, per_gen.get(g, 0)) for g in res["generes"]], [
        ("SENSE GENERE DE LA LLISTA", "", ["   %s - %s  (%s)" % (c["artista"], c["titol"], c["genere_etiqueta"] or "-")
                                          for c in sense]),
        ("NO TROBADES A SPOTIFY", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in no_sp])])
    return res


def llistes_de(cancons, generes):
    """Les llistes que es fan: per a cada genere, els ids de les que hi van (l'etiqueta
       o les que hi has posat a ma i encara no son a 2 Musica)."""
    return [{"genere": g, "ids": [c["id"] for c in cancons
                                  if c["id"] and g in c["generes"] and c["de"] in ("etiqueta", "llista", "teu")]}
            for g in generes]


def actualitza(f):
    """Despres de moure cancons (o d'una baixada programada): si ja tens les llistes DJ a
       Spotify, les torna a omplir soles perque siguin iguals que les del rekordbox.xml.
       No fa login (si cal tornar a connectar, ho diu i ja esta)."""
    cfg = config.carrega()
    if not llistes_fetes() or not (cfg.get("classificacio") or {}).get("dj_auto", True):
        return None
    if not classifica.estructura((cfg.get("classificacio") or {}).get("generes")):
        return None
    f.say("")
    f.say("== Posant al dia les llistes DJ d'Spotify ==")
    try:
        r = proposa(f, de_spotify=False, amb_internet=False)
        # una que es queda sense cap canco tambe es posa al dia (abans hi quedaven les velles), i
        # una que has esborrat d'Spotify no es torna a fer sola (es fa des de Genere i energia)
        llistes = [l for l in llistes_de(r["cancons"], r["generes"])
                   if l["genere"] not in r["esborrades"] and (l["ids"] or l["genere"] in r["fetes"])]
        return crea(f, llistes, rekordbox=False, permet_login=False, no_tocar=r["no_tocar"])
    except Exception as e:      # noqa: BLE001 - el que s'ha fet abans ja esta fet
        f.say("   [!] No he pogut posar al dia les llistes DJ: %s" % e)
        return None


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


def _desa_ids(ids):
    """Suma els trobats als que hi ha (una baixada en pot haver afegit mentrestant)."""
    with config.canvia_json(_ruta_ids(), {}) as d:
        for k, v in ids.items():
            if v or k not in d:
                d[k] = v


def recorda_id(artista, titol, sid):
    """Quan el programa baixa una canco d'una llista d'Spotify, en desa l'id: aixi, a les
       llistes DJ, va a la MATEIXA canco d'Spotify (no a una altra versio del mateix artista)."""
    if not sid:
        return
    with config.canvia_json(_ruta_ids(), {}) as ids:
        ids[clau_canco([artista], titol)] = sid


# ---------------------------------------------------------------------------
#  2. CREAR (Spotify) i, si ho vols, posar el genere a les etiquetes
# ---------------------------------------------------------------------------
def crea(f, llistes, etiquetes=None, rekordbox=True, permet_login=True, no_tocar=None, esborrades=None):
    """llistes: [{"genere", "ids": [id d'Spotify...]}]. etiquetes: [{"path", "genere"}]
       (nomes les que l'usuari ha marcat) per escriure el Genere als fitxers.
       no_tocar i esborrades: els de proposa()."""
    cfg = config.carrega()
    pref = prefix(cfg)
    sp = Spotify(f, cfg)
    fetes = llistes_fetes()
    resum = []
    res = {"llistes": resum, "etiquetes": None}
    f.parcial = lambda: {"llistes": resum}
    for g in no_tocar or []:
        f.say("   [!] %s: no l'he pogut llegir sencera i no la toco. Torna-ho a provar mes tard." % (pref + g))
    llistes = [l for l in llistes if (l.get("ids") or l["genere"] in fetes) and l["genere"] not in (no_tocar or [])]
    if llistes:
        f.say("== Fent les llistes a Spotify ==")
        sp.connecta(permet_login=permet_login, scopes_necessaris=SCOPES_LLISTES)
    for i, l in enumerate(llistes, 1):
        f.comprova()
        g = l["genere"]
        nom = pref + g
        uris = ["spotify:track:" + x for x in dict.fromkeys(l["ids"]) if x]
        f.progres(i - 1, len(llistes), nom)
        pid, nova = _llista(sp, None if g in (esborrades or []) else fetes.get(g, {}).get("id"), nom, len(uris))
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
    if rekordbox and cfg["rekordbox"].get("activa", True):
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
