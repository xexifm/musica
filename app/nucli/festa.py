# -*- coding: utf-8 -*-
"""
Mode festa: una llista d'Spotify compartida on la gent hi afegeix cancons
durant la sessio, i el programa les baixa soles i les posa al rekordbox.xml.

  - Cada 'interval' segons es llegeix la llista. Cada canco nova es una
    "peticio".
  - Si ja la tens a la col.leccio (o a 1 Noves), no es baixa: nomes surt a la
    llista de la festa del rekordbox.xml, apuntant al teu fitxer.
  - Si no, es busca a Soulseek (prefereix 320, accepta des de 'kbps_minim',
    SENSE mirar els kHz: a la festa mana la rapidesa) i es desa a
        3 Col.leccio\\Festa\\AAAA-MM-DD\\Artista - Titol.mp3
    amb titol, artista, any, caratula i el genere 'Automatic' (configurable),
    perque al rekordbox una llista intel.ligent (Genere = Automatic) les reculli.
  - Les que no surten es tornen a buscar mes tard (fins a 'reintents' cops).

L'estat es desa a %LOCALAPPDATA%\\Musica\\festa.json: si tanques i tornes a
obrir el programa el mateix dia, la festa continua on era.
"""
import os
import time

from . import biblioteca, config, dades, etiquetes
from .feines import escriu_report
from .soulseek import SenseSoulseek, Sockseek
from .spotify import ErrorSpotify, Spotify
from .text import clau_canco, netexja, titol_net, unic

PENDENT, BAIXANT, LLESTA, JA, NO_TROBADA = "pendent", "baixant", "llesta", "ja_la_tens", "no_trobada"
ESPERA_REINTENT = 300          # segons entre intents d'una que no surt


def ruta_estat():
    return config.ruta_dades("festa.json")


def estat():
    """L'estat de la festa (el que ensenya la finestra). None si no n'hi ha cap."""
    return config.llegeix_json(ruta_estat(), None)


def _desa(e):
    e["actualitzat"] = time.time()
    config.escriu_json(ruta_estat(), e)


def reanomena_prefix(de, a):
    """La col.leccio ha canviat de lloc: les rutes de festa.json la segueixen."""
    e = estat()
    if not e:
        return
    canvia = lambda p: (a + p[len(de):]) if p and os.path.normcase(p).startswith(os.path.normcase(de)) else p   # noqa: E731
    e["carpeta"] = canvia(e.get("carpeta", ""))
    for pet in (e.get("peticions") or {}).values():
        if pet.get("path"):
            pet["path"] = canvia(pet["path"])
    config.escriu_json(ruta_estat(), e)


def carpeta_festa(cfg, data):
    k = config.carpetes(cfg)
    return os.path.join(k["coleccio"], cfg["festa"].get("subcarpeta") or "Festa", data)


def nova_o_continua(cfg, llista_id, nom_llista, nova=False):
    """La festa d'avui amb aquesta llista (la continua) o una de nova."""
    avui = time.strftime("%Y-%m-%d")
    e = estat()
    if e and not nova and e.get("data") == avui and e.get("llista") == llista_id:
        e["nom"] = nom_llista or e.get("nom")
        return e
    data = avui
    if e and e.get("data", "").startswith(avui) and nova:
        data = "%s %s" % (avui, time.strftime("%Hh%M"))      # segona festa del mateix dia
    return {"data": data, "llista": llista_id, "nom": nom_llista, "inici": time.time(),
            "carpeta": carpeta_festa(cfg, data), "peticions": {}, "ordre": []}


def _etiqueta(path, t, genere):
    cover = dades.baixa_caratula(t.get("cover") or "")
    etiquetes.escriu_nova(path, ", ".join(t["artists"]), t["title"], t.get("year"), cover)
    if genere:
        etiquetes.escriu_camps(path, {"genere": genere})


def paths_festa(e=None):
    """Els fitxers de la festa (baixats i els que ja tenies), per al rekordbox.xml."""
    e = e or estat()
    if not e:
        return None, []
    out = []
    for clau in e.get("ordre", []):
        p = e["peticions"].get(clau, {})
        if p.get("estat") in (LLESTA, JA) and p.get("path") and os.path.isfile(p["path"]):
            out.append(p["path"])
    return "Festa %s" % e.get("data", ""), out


def festa(f, llista, nom="", nova=False):
    """El bucle de la festa. Corre fins que l'atures."""
    cfg = config.carrega()
    fc = cfg["festa"]
    k = config.carpetes(cfg)
    if not k["coleccio"]:
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    if not llista:
        raise RuntimeError("Tria la llista d'Spotify de la festa.")
    sp = Spotify(f, cfg)
    sp.connecta()
    e = nova_o_continua(cfg, llista, nom, nova)
    os.makedirs(e["carpeta"], exist_ok=True)
    config.actualitza({"festa": {"llista": llista}})
    interval = max(15, int(fc.get("interval") or 30))
    minim = int(fc.get("kbps_minim") or 192)
    genere = (fc.get("genere") or "").strip()
    max_intents = int(fc.get("reintents") or 3)
    tmp = os.path.join(k["noves"] or e["carpeta"], "_tmp_festa")
    os.makedirs(tmp, exist_ok=True)
    e["en_marxa"] = True
    _desa(e)
    f.say("== Mode festa: %s ==" % (nom or llista))
    f.say("   Les noves van a %s (genere '%s'), des de %d kbps." % (e["carpeta"], genere, minim))
    f.say("   Miro la llista cada %d segons. Atura-ho quan acabi la festa." % interval)
    try:
        with Sockseek(f, cfg) as ss:
            while not f.aturant:
                canvis = _ronda(f, sp, ss, e, tmp, minim, genere, max_intents)
                if canvis:
                    try:
                        from . import organitza
                        organitza.exporta_rekordbox(f)
                    except Exception as ex:
                        f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % ex)
                e["propera"] = time.time() + interval
                _desa(e)
                fi = time.time() + interval
                while time.time() < fi and not f.aturant:
                    time.sleep(0.5)
    finally:
        e["en_marxa"] = False
        e.pop("propera", None)
        for p in e["peticions"].values():
            if p.get("estat") == BAIXANT:
                p["estat"] = PENDENT
        _desa(e)
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
        biblioteca.desa_cau()
        n = _comptes(e)
        escriu_report(f, "Mode festa %s" % e["data"],
                      [("Peticions", n["total"]), ("Baixades", n[LLESTA]), ("Ja les tenies", n[JA]),
                       ("No trobades", n[NO_TROBADA] + n[PENDENT])],
                      [("BAIXADES  -> " + e["carpeta"], "",
                        ["   %s - %s" % (", ".join(p["artists"]), p["title"])
                         for p in e["peticions"].values() if p["estat"] == LLESTA]),
                       ("NO TROBADES", "", ["   %s - %s" % (", ".join(p["artists"]), p["title"])
                                            for p in e["peticions"].values() if p["estat"] in (NO_TROBADA, PENDENT)])])
    return {"festa": e["data"], "comptes": _comptes(e)}


def _comptes(e):
    n = {PENDENT: 0, BAIXANT: 0, LLESTA: 0, JA: 0, NO_TROBADA: 0}
    for p in e["peticions"].values():
        n[p["estat"]] = n.get(p["estat"], 0) + 1
    n["total"] = len(e["peticions"])
    return n


def _ronda(f, sp, ss, e, tmp, minim, genere, max_intents):
    """Una passada: llegir la llista, apuntar les noves i baixar les pendents.
       Torna True si hi ha hagut canvis per al rekordbox."""
    canvis = False
    try:
        tr, _avis = sp.cancons_llista(e["llista"])
    except ErrorSpotify as ex:
        f.say("   [!] No puc llegir la llista ara (%s). Ho torno a provar d'aqui a una estona." % ex)
        return False
    except Exception as ex:
        f.say("   [!] Sense connexio amb Spotify (%s)." % ex)
        return False
    noves = [t for t in tr if clau_canco(t["artists"], t["title"]) not in e["peticions"]]
    idx = biblioteca.index_actual(None) if noves else None
    for t in noves:
        clau = clau_canco(t["artists"], t["title"])
        p = {"title": t["title"], "artists": t["artists"], "year": t.get("year", ""), "cover": t.get("cover", ""),
             "cover_petita": t.get("cover_petita") or t.get("cover", ""), "id": t.get("id", ""),
             "dur": t.get("dur", 0), "estat": PENDENT, "intents": 0, "quan": time.time(), "path": ""}
        ja, mateixa = idx.busca(t["artists"], t["title"]) if idx else (None, True)
        ja = ja if mateixa else None           # si demanen el remix i tens l'original, es baixa
        if ja:
            p["estat"], p["path"] = JA, ja
            canvis = True
            f.say("   ==  Ja la tens: %s - %s" % (", ".join(t["artists"]), t["title"]))
        else:
            f.say("   ++  Nova peticio: %s - %s" % (", ".join(t["artists"]), t["title"]))
        e["peticions"][clau] = p
        e["ordre"].append(clau)
    if noves:
        _desa(e)
    ara = time.time()
    feina = [c for c in e["ordre"] if e["peticions"][c]["estat"] == PENDENT or (
        e["peticions"][c]["estat"] == NO_TROBADA and e["peticions"][c]["intents"] < max_intents
        and ara - e["peticions"][c].get("ultim", 0) > ESPERA_REINTENT)]
    pendents_tot = sum(1 for p in e["peticions"].values() if p["estat"] in (PENDENT, NO_TROBADA))
    f.progres(len(e["peticions"]) - pendents_tot, len(e["peticions"]),
              "Mirant la llista" if not feina else "Baixant peticions")
    for clau in feina:
        if f.aturant:
            break
        p = e["peticions"][clau]
        p["estat"], p["intents"], p["ultim"] = BAIXANT, p["intents"] + 1, time.time()
        _desa(e)
        art = ", ".join(p["artists"])
        f.progres(text="Baixant: %s - %s" % (art, p["title"]))
        primer = p["artists"][0].split(",")[0].split("&")[0].strip() if p["artists"] else ""
        query = "%s %s" % (primer, titol_net(p["title"]))
        try:
            path, _sortida = ss.baixa_cerca(query, tmp, minim=minim, extra=["--pref-min-bitrate", "320"], timeout=300)
        except SenseSoulseek as ex:        # la festa continua: la peticio no gasta intent i es torna a provar
            p["estat"], p["intents"] = PENDENT, p["intents"] - 1
            _desa(e)
            f.say("   [!] %s" % ex)
            return canvis
        if not path:
            p["estat"] = NO_TROBADA
            f.say("   ..  No surt (intent %d): %s - %s" % (p["intents"], art, p["title"]))
            _desa(e)
            continue
        os.makedirs(e["carpeta"], exist_ok=True)
        desti = unic(os.path.join(e["carpeta"], netexja("%s - %s" % (art, p["title"])) + ".mp3"))
        try:
            import shutil
            shutil.move(path, desti)
            _etiqueta(desti, p, genere)
        except Exception as ex:
            f.say("   !! %s: %s" % (os.path.basename(desti), ex))
            if not os.path.isfile(desti):      # no s'ha pogut deixar al seu lloc: no es "llesta"
                p["estat"] = NO_TROBADA
                _desa(e)
                continue
        p["estat"], p["path"], p["llesta"] = LLESTA, desti, time.time()
        canvis = True
        f.say("   OK  %s" % os.path.basename(desti))
        from . import sistema
        if not sistema.finestra_al_davant():
            sistema.notifica_fons("Ja tens: " + p["title"], art + "  (Festa)")
        _desa(e)
    return canvis
