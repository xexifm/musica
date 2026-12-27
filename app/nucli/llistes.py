# -*- coding: utf-8 -*-
"""
Llistes d'Spotify: llegir-les, comparar amb el que tens i ignorar cancons.
"""
import os
import time

from . import biblioteca, config
from .feines import escriu_report
from .spotify import LIKED, ErrorSpotify, Spotify
from .text import clau_canco
from .comu import _carpetes, track_publica


# ---------------------------------------------------------------------------
#  Ignorades ("no me la tornis a proposar")
# ---------------------------------------------------------------------------
def ignorades():
    ruta = config.ruta_dades("ignorades.json")
    d = config.llegeix_json(ruta, {}) or {}
    clau = lambda k, v: clau_canco(v["artistes"], v["titol"]) if v.get("titol") else k    # noqa: E731
    if any(clau(k, v) != k for k, v in d.items()):      # desades quan un remix tenia la clau de l'original
        with config.canvia_json(ruta, {}) as d:
            nou = {clau(k, v): v for k, v in d.items()}
            d.clear()
            d.update(nou)
    return d


def ignora(tracks, si=True):
    with config.canvia_json(config.ruta_dades("ignorades.json"), {}) as d:
        for t in tracks:
            k = t.get("clau") or clau_canco(t["artists"], t["title"])
            if si:
                d[k] = {"artistes": t["artists"], "titol": t["title"], "quan": time.strftime("%d/%m/%Y")}
            else:
                d.pop(k, None)
        return d


# ---------------------------------------------------------------------------
#  LLISTES: llegir-les i comparar amb el que tens
# ---------------------------------------------------------------------------
def llistes_disponibles(f):
    """Totes les teves llistes d'Spotify + les afegides a ma + 'Cancons que m'agraden'."""
    cfg = config.carrega()
    sp = Spotify(f, cfg)
    f.say("== Llegint les teves llistes d'Spotify ==")
    sense = not sp.te_credencials()
    if sense:
        f.say("   Sense connectar Spotify: nomes les llistes afegides per enllac (publiques).")
    llistes = [] if sense else sp.les_meves_llistes()
    vistes = {l["id"] for l in llistes}
    for m in cfg["llistes"]["manuals"]:
        if m["id"] not in vistes:
            llistes.append({"id": m["id"], "nom": m["nom"], "propietari": "", "meva": False,
                            "total": None, "imatge": "", "manual": True})
    if not sense:
        llistes.insert(0, {"id": LIKED, "nom": "Cancons que m'agraden", "propietari": "", "meva": True,
                           "total": None, "imatge": "", "liked": True})
    noms = dict(cfg["llistes"]["noms"])
    for l in llistes:
        noms[l["id"]] = l["nom"]
    config.actualitza({"llistes": {"noms": noms}})
    f.say("   %d llistes" % (len(llistes) - (0 if sense else 1)))
    return {"llistes": llistes, "seleccionades": cfg["llistes"]["seleccionades"], "sense_spotify": sense,
            "preferides": cfg["llistes"].get("preferides", [])}


def compara(f, ids):
    """Llegeix les llistes 'ids' i mira que en tens i que et falta. Cada llista
       es compara tan bon punt es llegeix: la finestra les va ensenyant una a una."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    sp = Spotify(f, cfg)
    noms = cfg["llistes"]["noms"]
    f.say("== Mirant que ja tens ==")
    idx = biblioteca.index_actual(f, cfg)
    f.say("   %d fitxers a %s i %s" % (len(idx.items), os.path.basename(k["coleccio"]),
                                       os.path.basename(k["noves"] or "")))
    f.say("")
    f.say("== Llegint les llistes d'Spotify ==")
    ign = ignorades()
    from . import opcions
    espera = opcions.grups_pendents()       # ja tenen opcions per triar: no es tornen a baixar
    # quin fitxer es cada canco d'Spotify (l'id desat en baixar-la): encara que li hagis
    # canviat el titol o l'artista, la tens i no es torna a baixar
    per_sid = {it["sid"]: it["path"] for it in idx.items if it.get("sid")}
    out, vistos = [], set()
    total = [0]
    f.parcial = lambda: {"llistes": out, "total_falten": total[0]}
    for i, pid in enumerate(ids, 1):
        f.comprova()
        nom = noms.get(pid) or ("Cancons que m'agraden" if pid == LIKED else pid)
        f.progres(i - 1, len(ids), "Llegint " + nom)
        avis, error = "", ""
        try:
            tr, avis = sp.cancons_llista(pid)
        except ErrorSpotify as e:
            error = str(e)
            f.say("   [!] %s: %s" % (nom, e))
            if e.codi == 403:
                f.say("       Spotify no deixa llegir aquesta llista. Si no es teva, des del febrer del")
                f.say("       2026 nomes es pot llegir la pagina publica (fins a 100 cancons).")
            tr = []
        falten, tens, les_tens = [], 0, []
        for t in tr:
            t["clau"] = clau_canco(t["artists"], t["title"])
            path, mateixa = per_sid.get(t.get("id")), True
            if not path:
                path, mateixa = idx.busca(t["artists"], t["title"])
            if path and mateixa:
                tens += 1
                les_tens.append(track_publica(t) | {"path": path, "nom": os.path.basename(path)})
                continue
            t["llista"] = nom
            t["ignorada"] = t["clau"] in ign
            t["repetida"] = t["clau"] in vistos
            vistos.add(t["clau"])
            # altra_versio: nomes en tens un remix (o tens l'original i la llista en porta el remix).
            # Abans sortia com si ja la tinguessis i no ho sabies mai. S'ensenya, sense marcar
            falten.append(track_publica(t) | {"repetida": t["repetida"],
                                              "per_triar": "b:" + t["clau"] in espera,
                                              "altra_versio": os.path.basename(path) if path else "",
                                              "altra_path": path or ""})
        total[0] += sum(1 for t in falten if not (t["ignorada"] or t["repetida"] or t["per_triar"] or t["altra_versio"]))
        if not error:
            f.say("   %-24s %4d cancons, en falten %3d%s" % (nom[:24], len(tr), sum(1 for t in falten if not t["altra_versio"]),
                                                             ("   [!] " + avis) if avis else ""))
        out.append({"id": pid, "nom": nom, "total": len(tr), "tens": tens,
                    "falten": falten, "les_tens": les_tens, "avis": avis, "error": error})
    total_falten = total[0]
    f.progres(len(ids), len(ids), "")
    f.say("")
    f.say("   TOTAL QUE ET FALTA: %d" % total_falten)
    # es combina amb l'anterior: si avui mires nomes una llista, les altres no desapareixen
    # del rekordbox.xml ("Llistes Spotify") ni d'Inici (nomes les que encara tens marcades)
    abans = config.llegeix_json(config.ruta_dades("ultima_comparacio.json"), {}) or {}
    # una que no s'ha pogut llegir (sense connexio, Spotify no respon...) tampoc: abans quedava
    # desada amb 0 cancons, desapareixia del rekordbox.xml i semblava que no hi faltava res
    llegides = [l for l in out if not l["error"]]
    ara = {l["id"] for l in llegides}
    marcades = set(cfg["llistes"].get("seleccionades") or [])
    config.escriu_json(config.ruta_dades("ultima_comparacio.json"), {
        "quan": time.time(),
        "llistes": [{"id": l["id"], "nom": l["nom"], "total": l["total"], "tens": l["tens"],
                     "falten": len([t for t in l["falten"] if not (t["ignorada"] or t["per_triar"] or t["altra_versio"])]),
                     "cancons": [[t["artists"], t["title"], t.get("id") or ""] for t in l["les_tens"] + l["falten"]]}
                    for l in llegides] + [l for l in abans.get("llistes", [])
                                     if l.get("id") not in ara and l.get("id") in marcades]})
    linies = []
    for l in out:
        for t in l["falten"]:
            if not t["ignorada"] and not t["repetida"]:
                linies.append("   [%-14s] %s - %s" % (l["nom"][:14], ", ".join(t["artists"]), t["title"]))
    no_llegides = [l for l in out if l["error"]]
    if out and len(no_llegides) == len(out):
        raise RuntimeError("No he pogut llegir cap llista: %s" % no_llegides[0]["error"])
    escriu_report(f, "Mirar que falta", [("Llistes", len(out)), ("Et falten", total_falten),
                                         ("No s'han pogut llegir", len(no_llegides))],
                  [("NO S'HAN POGUT LLEGIR", "Torna-ho a provar mes tard: no s'ha tocat el que se'n sabia.",
                    ["   %s: %s" % (l["nom"], l["error"]) for l in no_llegides] or None),
                   ("ET FALTEN", "", linies)])
    return {"llistes": out, "total_falten": total_falten}
