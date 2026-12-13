# -*- coding: utf-8 -*-
"""Llistes "DJ + Genere": repartir les cancons, fer-les a Spotify i al rekordbox."""
import os

from test_classifica import _mp3
from nucli import classifica, config, llistes_dj, organitza
from nucli.feines import Feina
from nucli.spotify import LIKED


def _t(id_, art, tit, dur=200):
    return {"id": id_, "title": tit, "artists": [art], "dur": dur}


class SpotifyFals:
    crides = []
    llistes = {}          # id -> nom (les que existeixen a "Spotify")

    def __init__(self, f, cfg):
        pass

    def te_credencials(self):
        return True

    def connecta(self, permet_login=True, scopes_necessaris=""):
        SpotifyFals.crides.append(("connecta", scopes_necessaris))
        return "tok"

    a_ma = {}             # nom de llista DJ -> cancons que l'usuari hi ha posat a ma
    dur_local = 0

    def les_meves_llistes(self):
        return [{"id": "L1", "nom": "Barreja", "meva": True},
                {"id": "ALIENA", "nom": "D'un altre", "meva": False}] + [
            {"id": pid, "nom": nom, "meva": True} for pid, nom in SpotifyFals.llistes.items()]

    def cancons_llista(self, pid):
        if pid == LIKED:
            return [_t("sp-cat", "Txarango", "Musica al carrer")], ""
        if pid == "L1":
            return [_t("sp-fisher", "Fisher", "Losing It"), _t("sp-dues", "Ambdos", "Les dues"),
                    _t("sp-res", "Ningu", "Sense etiquetes")], ""
        if pid in SpotifyFals.llistes:
            return SpotifyFals.a_ma.get(SpotifyFals.llistes[pid], []), ""
        raise AssertionError("no ha de llegir les llistes que no son teves")

    def cerca(self, q, limit=10):
        if "Local" in q:
            return [_t("sp-local", "Fisher", "Local", SpotifyFals.dur_local)]
        return []

    def jo(self):
        return {"id": "jo"}

    def api(self, url, timeout=20, metode="GET", cos=None):
        SpotifyFals.crides.append((metode, url, cos))
        if url == "/me/playlists" and metode == "POST":
            pid = "P%d" % (len(SpotifyFals.llistes) + 1)
            SpotifyFals.llistes[pid] = cos["name"]
            return {"id": pid}
        if url.startswith("/playlists/") and "?fields" in url:
            pid = url.split("/")[2].split("?")[0]
            if pid not in SpotifyFals.llistes:
                from nucli.spotify import ErrorSpotify
                raise ErrorSpotify(404, "Not found")
            return {"id": pid, "name": SpotifyFals.llistes[pid]}
        return {}


def test_proposa_i_crea(tmp_path, monkeypatch, mp3_bo):
    base = tmp_path / "BASE"
    col = base / "2 Música"
    a = _mp3(str(col / "fisher.mp3"), mp3_bo, "Fisher", "Losing It", genere="Tech House")
    b = _mp3(str(col / "local.mp3"), mp3_bo, "Fisher", "Local")             # sense genere ni a Spotify
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": [
        {"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]},
                                        {"nom": "House", "families": ["house"]}]},
        {"nom": "Català", "families": ["catala"]},
        {"nom": "Pop", "families": ["pop"]}]}})
    tags = {"Fisher": {"tech house": 3}, "Txarango": {"catalan": 3},
            "Ambdos": {"catalan": 2, "pop": 2}}
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: tags.get(art, {}))
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    monkeypatch.setitem(classifica.FONTS, "deezer", lambda *a: {})
    monkeypatch.setattr(llistes_dj, "Spotify", SpotifyFals)
    SpotifyFals.crides, SpotifyFals.llistes = [], {}
    from nucli import biblioteca
    SpotifyFals.dur_local = round((biblioteca.info(b) or {}).get("d") or 0)   # la mateixa durada: segur

    f = Feina("llistes_dj", "prova")
    r = llistes_dj.proposa(f, ["coleccio"])
    per = {c["titol"]: c for c in r["cancons"]}
    assert set(per) == {"Losing It", "Local", "Musica al carrer", "Les dues", "Sense etiquetes"}, "\n".join(f.log)
    # la que tens amb un genere de la llista: el de l'etiqueta, i lligada a la d'Spotify
    assert per["Losing It"]["path"] == a and per["Losing It"]["id"] == "sp-fisher"
    # l'etiqueta es el subgenere (Tech House): va a la llista del genere (House)
    assert per["Losing It"]["generes"] == ["House"] and per["Losing It"]["de"] == "etiqueta"
    assert per["Losing It"]["subgenere"] == "Tech House" and per["Local"]["subgenere"] == "Tech House"
    # nomes en local: genere d'internet i l'id buscat a Spotify
    assert per["Local"]["path"] == b and per["Local"]["id"] == "sp-local" and per["Local"]["generes"] == ["House"]
    assert per["Local"]["de"] == "internet"
    # nomes a Spotify; i una que va a dues llistes
    assert per["Musica al carrer"]["generes"] == ["Català"] and not per["Musica al carrer"]["path"]
    assert sorted(per["Les dues"]["generes"]) == ["Català", "Pop"]
    assert per["Sense etiquetes"]["generes"] == []
    assert config.llegeix_json(config.ruta_dades("spotify_ids.json"), {})       # recorda els ids

    llistes = [{"genere": g, "ids": [c["id"] for c in r["cancons"] if g in c["generes"] and c["id"]]}
               for g in r["generes"]]
    f2 = Feina("llistes_dj_crea", "prova")
    r2 = llistes_dj.crea(f2, llistes, etiquetes=[{"path": b, "genere": "House"}])
    noms = sorted(x["nom"] for x in r2["llistes"])
    assert noms == ["DJ Català", "DJ House", "DJ Pop"]
    assert ("connecta", llistes_dj.SCOPES_LLISTES) in SpotifyFals.crides
    put = [c for c in SpotifyFals.crides if c[0] == "PUT" and c[1].endswith("/items")]
    house = next(x for x in r2["llistes"] if x["genere"] == "House")
    assert any(c[1] == "/playlists/%s/items" % house["id"] and
               c[2]["uris"] == ["spotify:track:sp-fisher", "spotify:track:sp-local"] for c in put)
    assert r2["etiquetes"]["fetes"] == [b]                                    # el genere a l'etiqueta

    # la segona vegada no fa llistes noves: torna a omplir les mateixes
    SpotifyFals.crides = []
    r3 = llistes_dj.crea(Feina("llistes_dj_crea", "prova"), llistes)
    assert not any(x["nova"] for x in r3["llistes"])
    assert not any(c[0] == "POST" and c[1] == "/me/playlists" for c in SpotifyFals.crides)

    # l'usuari posa cancons a ma a les llistes DJ: la que no es d'aquell genere canvia de llista
    # i la que no se'n sap res es queda on l'ha posada
    SpotifyFals.a_ma = {"DJ House": [_t("sp-tanca", "Txarango", "Tanca els ulls")],
                        "DJ Pop": [_t("sp-qui", "Qui Sap", "Res")]}
    f4 = Feina("llistes_dj", "prova")
    per = {c["titol"]: c for c in llistes_dj.proposa(f4, ["coleccio"])["cancons"]}
    assert per["Tanca els ulls"]["generes"] == ["Català"] and per["Tanca els ulls"]["mou_de"] == ["House"]
    assert per["Res"]["generes"] == ["Pop"] and per["Res"]["de"] == "llista" and not per["Res"]["mou_de"]
    assert any("canvia de llista" in x for x in f4.log)
    SpotifyFals.a_ma = {}

    # el que baixa el programa recorda l'id d'Spotify (la mateixa canco, no una altra versio)
    llistes_dj.recorda_id("Fisher", "Local", "sp-baixada")
    assert config.llegeix_json(config.ruta_dades("spotify_ids.json"), {})[llistes_dj.clau_canco(["Fisher"], "Local")] == "sp-baixada"

    # el rekordbox fa les mateixes llistes
    monkeypatch.setattr(organitza, "_llistes_festa", lambda cfg, k: [])
    xml = open(organitza.exporta_rekordbox(Feina("rb", "prova")), encoding="utf-8").read()
    # al rekordbox la llista es diu com el genere (sense "DJ") i hi ha tots els subgeneres
    assert 'Name="Llistes DJ"' in xml and 'Name="House" Type="1" KeyType="0" Entries="2"' in xml


def test_sense_app_d_spotify(monkeypatch):
    """Sense Client ID (p. ex. sense Premium): nomes les llistes per enllac, llegides de la pagina publica."""
    from nucli import llistes, spotify
    config.actualitza({"spotify": {"client_id": "", "client_secret": "", "sense": True},
                       "llistes": {"manuals": [{"id": "PUB", "nom": "Publica"}]}})
    assert "spotify" not in config.falta_per_comencar()
    monkeypatch.setattr(spotify, "playlist_embed", lambda pid: [_t("e1", "Fisher", "Losing It")])
    r = llistes.llistes_disponibles(Feina("llistes", "prova"))
    assert r["sense_spotify"] and [l["id"] for l in r["llistes"]] == ["PUB"]
    tr, _avis = spotify.Spotify(None, config.carrega()).cancons_llista("PUB")
    assert tr[0]["id"] == "e1"


def test_genere_fora_de_la_llista_no_esta_llesta():
    """Una canco amb un genere que no es de la llista de l'usuari no sortiria a les
       llistes DJ (ni del rekordbox ni d'Spotify): no esta llesta per moure."""
    from nucli import biblioteca
    config.actualitza({"classificacio": {"generes": [
        {"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]}]}]}})
    gok = biblioteca.generes_valids()
    e = {"t": "x", "a": "y", "al": "+3", "y": "2020", "g": "Tech House"}
    assert biblioteca.camps_que_falten(e, ["genere", "energia"], None, gok) == []
    assert biblioteca.camps_que_falten(dict(e, g="House"), ["genere"], None, gok) == []
    assert biblioteca.camps_que_falten(dict(e, g="Garage"), ["genere"], None, gok) == ["genere_llista"]
    config.actualitza({"classificacio": {"generes": []}})
    assert biblioteca.generes_valids() is None
