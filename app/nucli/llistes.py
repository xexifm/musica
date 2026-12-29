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


class Ignorades:
    """Les que no s'han de proposar: les ignorades i les que has eliminat amb "No m'agrada" (aquestes es reconeixen per
       l'id d'Spotify i com es reconeix "ja la tens": el nom del fitxer no sempre es el d'Spotify)."""

    def __init__(self):
        self.d = ignorades()
        self.ids = {v["id"] for v in self.d.values() if v.get("id")}
        self.fora = biblioteca.Index([("%s - %s.mp3" % (", ".join(v["artistes"]), v["titol"].replace("/", " ").replace("\\", " ")),
                                       {"a": ", ".join(v["artistes"]), "t": v["titol"], "sid": k})
                                      for k, v in self.d.items() if v.get("eliminada")])

    def te(self, t):
        return clau_canco(t["artists"], t["title"]) in self.d or bool(t.get("id") and t["id"] in self.ids) or \
            self.fora.busca(t["artists"], t["title"])[1]


def elimina(p):
    """El fitxer a la paperera i la canco apuntada perque no es torni a baixar. (Llanca l'error si no es pot treure.)"""
    from . import sistema, tretes
    art, tit = biblioteca.art_tit(p)
    sid = biblioteca.sid_de(p)
    apunta = tretes.cal_ignorar(p)
    sistema.a_la_paperera(p)
    if tit and apunta:
        artistes = [a.strip() for a in art.split(",") if a.strip()]
        with config.canvia_json(config.ruta_dades("ignorades.json"), {}) as d:
            d[clau_canco(artistes, tit)] = {"artistes": artistes, "titol": tit, "id": sid, "eliminada": True,
                                            "quan": time.strftime("%d/%m/%Y")}
    biblioteca.oblida(p)


def no_magrada(f, paths):
    """El fitxer, a la paperera de Windows, i la canco no es torna a baixar encara que segueixi a les llistes d'Spotify.
       Es pot recuperar: el fitxer, de la paperera; la canco, a Configuracio > Ignorades."""
    from . import opcions
    from .classifica import posa_al_dia
    fets, no = [], []
    f.parcial = {"fets": fets, "no": no}
    f.say("== Eliminant %d cancons que no t'agraden ==" % len(paths or []))
    for i, p in enumerate(paths or []):
        if f.aturant:
            break
        nom = os.path.basename(p or "")
        f.progres(i, len(paths), nom)
        if not os.path.isfile(p or ""):
            continue
        try:
            elimina(p)
        except Exception as e:      # noqa: BLE001 - la resta s'han de poder treure
            f.say("   !! %s: %s" % (nom, e))
            no.append({"nom": nom, "motiu": str(e)})
            continue
        opcions.descarta([o["path"] for g in opcions.per_triar() if g["tipus"] == "millor" and
                          os.path.normcase((g["objectiu"] or {}).get("path") or "") == os.path.normcase(p) for o in g["opcions"]])
        fets.append(p)
        f.say("   %s  -> paperera, i no la tornare a baixar" % nom)
    biblioteca.desa_cau()
    n = posa_al_dia(f, fets) if fets else 0
    escriu_report(f, "No m'agraden", [("Eliminades", len(fets)), ("No s'han pogut", len(no))],
                  [("A LA PAPERERA DE WINDOWS  (i no es tornaran a baixar)", "", ["   " + os.path.basename(p) for p in fets]),
                   ("NO S'HAN POGUT", "", ["   %s: %s" % (x["nom"], x["motiu"]) for x in no])])
    return {"fets": fets, "no": no, "llistes_dj": n}


def ignora(tracks, si=True):
    with config.canvia_json(config.ruta_dades("ignorades.json"), {}) as d:
        for t in tracks:
            k = t.get("clau") or clau_canco(t["artists"], t["title"])
            if si:
                d[k] = {"artistes": t["artists"], "titol": t["title"], "quan": time.strftime("%d/%m/%Y")}
            else:                    # (una d'eliminada amb "No m'agrada" pot tenir una altra clau)
                for x in [x for x, v in d.items() if x == k or (t.get("id") and v.get("id") == t["id"]) or
                          (v.get("eliminada") and biblioteca.Index([("x", {"a": ", ".join(v["artistes"]), "t": v["titol"]})])
                           .busca(t["artists"], t["title"])[1])]:
                    d.pop(x)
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


def _per_baixar(falten):
    return [t for t in falten if not (t["ignorada"] or t["per_triar"] or t["altra_versio"])]


def ultima_comparacio():
    """L'ultima mirada, amb 'n_falten' = les que queden per baixar (una canco que es a dues llistes
       compta un cop) sense les que s'han baixat despres."""
    c = config.llegeix_json(config.ruta_dades("ultima_comparacio.json"), None)
    if c:
        ll = c.get("llistes") or []
        c["n_falten"] = len({k for l in ll for k in l.get("falten_claus") or []}) + \
            sum(l.get("falten") or 0 for l in ll if "falten_claus" not in l)
    return c


def ja_no_falten(claus):
    """Acabades de baixar (o esperant que en triis una): Inici no ha de dir que encara falten."""
    claus = {c for c in claus if c}
    ruta = config.ruta_dades("ultima_comparacio.json")
    if not claus or not os.path.exists(ruta):
        return
    with config.canvia_json(ruta, {}) as d:
        for l in d.get("llistes") or []:
            if "falten_claus" in l:
                l["falten_claus"] = [k for k in l["falten_claus"] if k not in claus]
                l["falten"] = len(l["falten_claus"])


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
    ign = Ignorades()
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
            t["ignorada"] = ign.te(t)
            t["repetida"] = t["clau"] in vistos
            vistos.add(t["clau"])
            # altra_versio: nomes en tens un remix (o tens l'original i la llista en porta el remix).
            # Abans sortia com si ja la tinguessis i no ho sabies mai. S'ensenya, sense marcar
            falten.append(track_publica(t) | {"repetida": t["repetida"],
                                              "per_triar": "b:" + t["clau"] in espera,
                                              "altra_versio": os.path.basename(path) if path else "",
                                              "altra_path": path or "",
                                              "altra_dur": (biblioteca.info(path) or {}).get("d", 0) if path else 0})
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
    from . import tretes
    tretes.de_les_llistes(f, abans.get("llistes") or [], out, idx)       # abans de desar: compara amb l'ultima vegada
    tretes.mira_dj(f, sp, idx)
    config.escriu_json(config.ruta_dades("ultima_comparacio.json"), {
        "quan": time.time(),
        "llistes": [{"id": l["id"], "nom": l["nom"], "total": l["total"], "tens": l["tens"],
                     "falten": len(_per_baixar(l["falten"])), "falten_claus": [t["clau"] for t in _per_baixar(l["falten"])],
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
