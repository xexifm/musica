# -*- coding: utf-8 -*-
"""
Llistes "DJ + Genere" (ronda 12): les teves cancons repartides en una llista
per genere (la llista d'uns 10 generes de Genere i energia), iguals a Spotify i
al rekordbox.xml.

PROPOSAR (`proposa`) -> la finestra ho ensenya i ho pots canviar -> CREAR
(`crea`). A Spotify es fan llistes NOVES (les velles les esborra l'usuari);
les que ja va fer el programa es tornen a omplir (`llistes_dj.json`).

QUINES CANCONS (decidit amb l'usuari, ronda 13): nomes les de 2 Musica i pel
genere de l'ETIQUETA, igual que el rekordbox.xml: les dues llistes son identiques.
Una de 2 Musica sense genere de la llista surt amb el proposat, pero
nomes hi entra si li poses a l'etiqueta (marcat si arriba al minim de punts). El que l'usuari posa a ma en una llista
DJ i encara no es a 2 Musica s'hi queda fins que hi arriba. `actualitza` les
torna a omplir soles despres de moure (si ja existeixen).
"""
import os
import re
import time
from collections import Counter

from . import a_spotify, biblioteca, classifica, config, tretes
from .comu import _arrels, fitxers_de
from .feines import escriu_report
from .spotify import LIKED, SCOPES_LLISTES, ErrorSpotify, Spotify, pausa_cerca
from .text import clau_canco, kt, sa

PREFIX = "DJ "
DIES_NO = 30          # els dies que es recorda que una canco no s'ha trobat a Spotify (abans: per sempre)
VERSIO_CERCA = 1      # si canvia la manera de buscar (a_spotify.py), el que no es va trobar es torna a mirar


def prefix(cfg=None):
    cfg = cfg or config.carrega()
    p = (cfg.get("classificacio") or {}).get("prefix_llistes")
    return PREFIX if p is None else p


def _ruta_ids():
    return config.ruta_dades("spotify_ids.json")


def _ruta_no():
    """{clau: {"v", "quan", "dubte": {canco, "motiu"} o None, "treu": [ids que l'usuari diu que no]}}"""
    return config.ruta_dades("spotify_no_trobades.json")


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
def proposa(f, quina=None, de_spotify=True, amb_internet=True):
    """Les cancons de 2 Musica repartides per l'etiqueta Genere (decidit amb l'usuari:
       la llista DJ d'Spotify te EXACTAMENT les mateixes cancons que la del rekordbox.xml).
       Les que encara no tenen un genere de la llista surten amb el proposat (el MATEIX que a
       Genere i energia: classifica.proposa), pero nomes hi entren si els el poses a l'etiqueta. Les llistes d'Spotify es llegeixen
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

    from .llistes import Ignorades
    ign = Ignorades()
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
            posades = set((fetes.get(dj) or {}).get("teves") or [])
            for t in tr:
                if not t.get("id") or not t.get("title"):
                    continue
                kc = clau_versio(", ".join(t["artists"]), t["title"])
                c = per_sid.get(t["id"]) or per_clau.get(kc)
                if c is None and idx is not None:
                    # nomes si es la mateixa versio: si no, el teu original es quedava l'id d'un remix
                    pth, mateixa = idx.busca(t["artists"], t["title"])
                    c = per_path.get(pth) if pth and mateixa else None
                if c is None:
                    if not dj:
                        continue          # no es a 2 Musica: encara no va a cap llista DJ
                    # la hi va posar el programa perque la tenies, i ja no hi es (l'has eliminada): fora. Abans es
                    # prenia per una de posada a ma i no se n'anava mai de la llista d'Spotify
                    if t["id"] in posades or ign.te(t):
                        f.say("   %s - %s: ja no la tens -> fora de %s" % (", ".join(t["artists"]), t["title"], l["nom"]))
                        continue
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
        # el que has tret tu d'una llista DJ (ara es tornara a omplir): queda apuntat perque decideixis que en fas
        if not no_tocar and not esborrades:
            tretes.de_les_dj(f, fetes, {g: [] for g in gen_de_llista.values()}, lambda sid: (
                per_sid[sid]["path"] if sid in per_sid and not per_sid[sid].get("en_dj") else ""))

    # --- 3. el genere de cada una (l'etiqueta) i l'id de les que encara no en tenen ---
    f.say("")
    f.say("== Repartint %d cancons entre els teus %d generes ==" % (len(locals_), len(generes)))
    ids = config.llegeix_json(_ruta_ids(), {}) or {}
    propostes = {}
    if amb_internet:
        falten = [c["path"] for c in locals_ if c.get("path")
                  and (c["genere_etiqueta"] or "").strip().lower() not in mapa]
        if falten:
            f.say("   %d encara no tenen un genere de la teva llista: te'l proposo." % len(falten))
            r = classifica.proposa(f, paths=falten, camps=("genere",), parcial=False, report=False)
            propostes = {x["path"]: x["genere"] for x in r["propostes"] if x.get("genere")}
    no_trobades = config.llegeix_json(_ruta_no(), {}) or {}
    prefix_rmx = (cfg.get("etiquetes") or {}).get("prefix_remix", "")
    cercador = a_spotify.Cercador(sp, dorm=lambda s: _dorm(f, s), avisa=f.say, paciencia=amb_internet)
    if not sp.te_credencials():
        cercador.plegat = "Spotify no està connectat"
    cerques, fallades = 0, 0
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
        elif c["path"] in propostes:
            x = propostes[c["path"]]
            c.update(generes=[x["genere"]], subgenere=x["proposat"], de="proposta", punts=x["punts"],
                     alternatives=x["altres"])
        else:
            c.update(generes=[], subgenere="", de="", punts=0.0, alternatives=[])
        c["mou_de"] = [g for g in dj if g not in c["generes"]] if c["de"] == "etiqueta" else []
        if c["mou_de"]:
            f.say("   %s - %s: era a %s, pero l'etiqueta diu %s -> canvia de llista" % (
                c["artista"], c["titol"], ", ".join(pref + g for g in c["mou_de"]), c["subgenere"]))
        if not c["id"]:
            memoria = no_trobades.get(c["clau"]) or {}
            recent = (memoria.get("v") == VERSIO_CERCA and time.time() - memoria.get("quan", 0) < DIES_NO * 86400)
            if ids.get(c["clau"]):
                c["id"] = ids[c["clau"]]
            elif recent or (not amb_internet and c["clau"] in ids):
                # (en posar-les al dia soles no es tornen a buscar totes les d'abans: es fa a la pantalla)
                c["dubte"] = memoria.get("dubte")
                c["sp"] = "dubte" if c.get("dubte") else ("no" if recent else "pendent")
            elif cercador.plegat:
                c["sp"] = "pendent"
            else:
                try:
                    _busca_id(cercador, c, ids, no_trobades, prefix_rmx)
                    cerques += 1
                    if cerques % 25 == 0:
                        _desa_ids(ids)
                        _desa_no(no_trobades, ids)
                except ErrorSpotify as e:
                    # un error no vol dir que no hi sigui: no es desa, i nomes es plega si no hi ha res a fer
                    c["sp"] = "pendent"
                    fallades += 1
                    if cercador.plegat:
                        f.say("   [!] %s. Les que falten les buscare soles mes tard, amb el programa obert." % cercador.plegat)
                    elif fallades <= 5:
                        f.say("   [!] %s - %s: %s" % (c["artista"], c["titol"], e))
            if c["id"]:
                biblioteca.desa_sid(c["path"], c["id"])
        cancons.append(_publica(c))
    _desa_ids(ids)
    _desa_no(no_trobades, ids)
    biblioteca.desa_cau()
    f.progres(len(locals_), len(locals_), "")

    per_gen = Counter(g for c in cancons if c["de"] in ("etiqueta", "llista") for g in c["generes"])
    sense = [c for c in cancons if c["de"] not in ("etiqueta", "llista")]
    no_sp = [c for c in cancons if c["sp"] == "no"]
    dubtes = [c for c in cancons if c["sp"] == "dubte"]
    pendents = [c for c in cancons if c["sp"] == "pendent"]
    res["plegat"] = cercador.plegat if pendents else ""
    config.escriu_json(_ruta_pendents(), {"paths": [c["path"] for c in pendents if c.get("path")], "quan": time.time()})
    f.say("")
    for g in res["generes"]:
        f.say("   %-24s %5d" % (pref + g, per_gen.get(g, 0)))
    f.say("   %d sense un genere de la teva llista a l'etiqueta (no hi van fins que l'hi posis)." % len(sense))
    if dubtes:
        f.say("   %d per confirmar: a Spotify hi ha una canco que s'hi assembla." % len(dubtes))
    if pendents:
        f.say("   %d sense buscar a Spotify%s." % (len(pendents), (": " + cercador.plegat) if cercador.plegat else ""))
    f.say("   %d no trobades a Spotify: nomes al rekordbox." % len(no_sp))
    escriu_report(f, "Proposta de llistes DJ", [
        ("Cancons", len(cancons)), ("Sense genere de la llista", len(sense)), ("No trobades a Spotify", len(no_sp)),
        ("Per confirmar", len(dubtes)), ("Sense buscar a Spotify", len(pendents))] +
        [(pref + g, per_gen.get(g, 0)) for g in res["generes"]], [
        ("SENSE GENERE DE LA LLISTA", "", ["   %s - %s  (%s)" % (c["artista"], c["titol"], c["genere_etiqueta"] or "-")
                                          for c in sense]),
        ("NO TROBADES A SPOTIFY", "", ["   %s - %s  [%s s]" % (c["artista"], c["titol"], c["dur"] or "?") for c in no_sp]),
        ("PER CONFIRMAR", "", ["   %s - %s  [%s s]  ->  %s - %s  [%s s]  (%s)" % (
            c["artista"], c["titol"], c["dur"] or "?", ", ".join(c["dubte"]["artists"] or []), c["dubte"]["title"],
            c["dubte"]["dur"], c["dubte"]["motiu"]) for c in dubtes]),
        ("SENSE BUSCAR A SPOTIFY", "", ["   %s - %s" % (c["artista"], c["titol"]) for c in pendents])])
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


# ---------------------------------------------------------------------------
#  Les que han quedat sense buscar perque Spotify no en deixava mes: es continua sol
# ---------------------------------------------------------------------------
REPOSA = 1800         # entre un intent i el seguent


def _ruta_pendents():
    return config.ruta_dades("dj_pendents.json")


def toca_continuar():
    """Hi ha cancons sense buscar i Spotify ja hi torna a deixar? (Ho mira la finestra de tant en tant.)"""
    d = config.llegeix_json(_ruta_pendents(), {}) or {}
    if not d.get("paths") or time.time() - d.get("quan", 0) < REPOSA:
        return False
    sp = Spotify()
    return sp.te_credencials() and not pausa_cerca(sp.cid)


def _busca_id(cercador, c, ids, no_trobades, prefix_rmx):
    """Busca una canco a Spotify i en desa el resultat (id, dubte o "no"). Llanca ErrorSpotify si no contesta."""
    memoria = no_trobades.get(c["clau"]) or {}
    m, grau, motiu = a_spotify.troba(cercador, c["artista"], c["titol"], c.get("dur") or 0, c["nom"],
                                     prefix_rmx, memoria.get("treu") or ())
    if grau == a_spotify.SEGURA:
        c["id"] = ids[c["clau"]] = m["id"]
        no_trobades.pop(c["clau"], None)
        return
    c["dubte"] = dict({k: m.get(k) for k in ("id", "title", "artists", "dur")}, motiu=motiu) if m else None
    c["sp"] = "dubte" if m else "no"
    no_trobades[c["clau"]] = {"v": VERSIO_CERCA, "quan": time.time(), "dubte": c["dubte"], "treu": memoria.get("treu") or []}


def continua(f):
    """Busca a Spotify les que van quedar pendents i, si ja tens les llistes DJ fetes, les hi afegeix."""
    cfg = config.carrega()
    paths = (config.llegeix_json(_ruta_pendents(), {}) or {}).get("paths") or []
    config.escriu_json(_ruta_pendents(), {"paths": paths, "quan": time.time()})
    f.say("== Buscant a Spotify les %d cancons que havien quedat pendents ==" % len(paths))
    sp = Spotify(f, cfg)
    try:
        sp.connecta(permet_login=False)
    except ErrorSpotify as e:
        if e.codi == 401:             # cal tornar a connectar: no ho provis (ni en deixis un report) cada mitja hora
            config.escriu_json(_ruta_pendents(), {"paths": paths, "quan": time.time() + 86400})
        raise
    ids, no = config.llegeix_json(_ruta_ids(), {}) or {}, config.llegeix_json(_ruta_no(), {}) or {}
    prefix_rmx = (cfg.get("etiquetes") or {}).get("prefix_remix", "")
    cercador = a_spotify.Cercador(sp, dorm=lambda s: _dorm(f, s), avisa=f.say)
    trobades, dubtes, queden = 0, 0, []
    try:
        for i, p in enumerate(paths, 1):
            f.comprova()
            f.progres(i - 1, len(paths), os.path.basename(p))
            art, tit = biblioteca.art_tit(p) if os.path.isfile(p) else ("", "")
            if not art or not tit or biblioteca.sid_de(p):
                continue                                  # ja no hi es, o ja se sap quina es
            c = {"clau": clau_versio(art, tit), "artista": art, "titol": tit, "nom": os.path.basename(p),
                 "dur": (biblioteca.info(p) or {}).get("d") or 0, "id": ""}
            if cercador.plegat:
                queden.append(p)
                continue
            try:
                _busca_id(cercador, c, ids, no, prefix_rmx)
            except ErrorSpotify as e:
                queden.append(p)
                f.say("   [!] %s" % e)
                continue
            if c["id"]:
                biblioteca.desa_sid(p, c["id"])
                trobades += 1
            dubtes += c.get("sp") == "dubte"
    finally:
        _desa_ids(ids)
        _desa_no(no, ids)
        biblioteca.desa_cau()
    f.progres(len(paths), len(paths), "")
    config.escriu_json(_ruta_pendents(), {"paths": queden, "quan": time.time()})
    f.say("   %d trobades, %d per confirmar, %d encara pendents." % (trobades, dubtes, len(queden)))
    al_dia = actualitza(f) if trobades else None
    return {"trobades": trobades, "dubtes": dubtes, "pendents": len(queden), "al_dia": bool(al_dia)}


def _dorm(f, segons):
    fi = time.time() + segons
    while time.time() < fi:
        f.comprova()                      # Aturar ha de respondre tambe mentre s'espera
        time.sleep(min(0.5, max(0.01, fi - time.time())))


def confirma(path, sid, clau="", si=True):
    """L'usuari diu si la canco d'Spotify dels dubtes es la seva. Si no ho es, no se li torna a oferir."""
    if not sid or not (clau or path):
        return False
    clau = clau or clau_versio(*biblioteca.art_tit(path))
    with config.canvia_json(_ruta_no(), {}) as d:
        if si:
            d.pop(clau, None)
        else:
            treu = [x for x in (d.get(clau) or {}).get("treu") or [] if x != sid] + [sid]
            d[clau] = {"v": VERSIO_CERCA, "quan": time.time(), "dubte": None, "treu": treu}
    if si:
        with config.canvia_json(_ruta_ids(), {}) as ids:
            ids[clau] = sid
        if path:
            biblioteca.desa_sid(path, sid)
            biblioteca.desa_cau()
    return True


def _publica(c):
    c["sp"] = "" if c.get("id") else c.get("sp") or "pendent"
    return {k: c.get(k) for k in ("clau", "artista", "titol", "path", "nom", "id", "generes", "de",
                                  "punts", "alternatives", "genere_etiqueta", "llistes", "subgenere", "en_dj", "mou_de",
                                  "sp", "dubte", "dur")}


def _desa_ids(ids):
    """Suma els trobats als que hi ha (una baixada en pot haver afegit mentrestant)."""
    with config.canvia_json(_ruta_ids(), {}) as d:
        for k, v in ids.items():
            if v:
                d[k] = v


def _desa_no(no, ids):
    """El que s'ha buscat ara (sense trepitjar el que l'usuari hagi confirmat mentrestant)."""
    with config.canvia_json(_ruta_no(), {}) as d:
        for k, v in no.items():
            if v.get("quan", 0) > (d.get(k) or {}).get("quan", 0):
                d[k] = v
        for k in [k for k in d if ids.get(k)]:
            del d[k]


def recorda_id(artista, titol, sid):
    """Quan el programa baixa una canco d'una llista d'Spotify, en desa l'id: aixi, a les
       llistes DJ, va a la MATEIXA canco d'Spotify (no a una altra versio del mateix artista)."""
    if not sid:
        return
    with config.canvia_json(_ruta_ids(), {}) as ids:
        ids[clau_versio(artista, titol)] = sid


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
    k = config.carpetes(cfg)
    meus = {biblioteca.sid_de(p) for p in (fitxers_de([k["coleccio"]]) if os.path.isdir(k.get("coleccio") or "") else [])}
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
        fetes[g] = {"id": pid, "nom": nom, "n": len(uris), "quan": time.time(),
                    "teves": [x for x in dict.fromkeys(l["ids"]) if x and x in meus]}      # hi son perque les tens
        config.escriu_json(_ruta_fetes(), fetes)
        f.say("   %s %-24s %4d cancons" % ("NOVA " if nova else "AL DIA", nom, len(uris)))
        resum.append({"genere": g, "nom": nom, "id": pid, "n": len(uris), "nova": nova,
                      "url": "https://open.spotify.com/playlist/" + pid})
    f.progres(len(llistes), len(llistes), "")
    if etiquetes:
        f.say("")
        res["etiquetes"] = classifica.aplica(f, [{"path": x["path"], "genere": x["genere"]} for x in etiquetes],
                                             al_dia=False)       # les llistes i el rekordbox ja es fan aqui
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
