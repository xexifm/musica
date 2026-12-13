# -*- coding: utf-8 -*-
"""Llistes "DJ + Genere": repartir les cancons, fer-les a Spotify i al rekordbox."""
import os

from test_classifica import _mp3
from nucli import biblioteca, classifica, config, llistes_dj, organitza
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
    SpotifyFals.dur_local = round((biblioteca.info(b) or {}).get("d") or 0)   # la mateixa durada: segur

    f = Feina("llistes_dj", "prova")
    r = llistes_dj.proposa(f)
    per = {c["titol"]: c for c in r["cancons"]}
    # NOMES les de 2 Musica (les que nomes son a Spotify no hi van: igual que el rekordbox)
    assert set(per) == {"Losing It", "Local"}, "\n".join(f.log)
    # la que te un genere de la llista a l'etiqueta, lligada a la d'Spotify
    assert per["Losing It"]["path"] == a and per["Losing It"]["id"] == "sp-fisher"
    assert per["Losing It"]["generes"] == ["House"] and per["Losing It"]["de"] == "etiqueta"
    assert per["Losing It"]["subgenere"] == "Tech House"
    # sense genere: el d'internet proposat (no hi entra fins que el posis a l'etiqueta)
    assert per["Local"]["de"] == "internet" and per["Local"]["generes"] == ["House"]
    assert per["Local"]["id"] == "sp-local" and per["Local"]["subgenere"] == "Tech House"
    assert config.llegeix_json(config.ruta_dades("spotify_ids.json"), {})       # recorda els ids
    assert biblioteca.sid_de(b) == "sp-local"                                   # i per fitxer
    ll = {l["genere"]: l["ids"] for l in llistes_dj.llistes_de(r["cancons"], r["generes"])}
    assert ll["House"] == ["sp-fisher"] and ll["Català"] == []

    llistes = [l for l in llistes_dj.llistes_de(r["cancons"], r["generes"]) if l["ids"]]
    llistes[0]["ids"].append("sp-local")          # la finestra hi afegeix les que etiqueta
    f2 = Feina("llistes_dj_crea", "prova")
    r2 = llistes_dj.crea(f2, llistes, etiquetes=[{"path": b, "genere": "Tech House"}])
    assert [x["nom"] for x in r2["llistes"]] == ["DJ House"]
    assert ("connecta", llistes_dj.SCOPES_LLISTES) in SpotifyFals.crides
    put = [c for c in SpotifyFals.crides if c[0] == "PUT" and c[1].endswith("/items")]
    house = r2["llistes"][0]
    assert any(c[1] == "/playlists/%s/items" % house["id"] and
               c[2]["uris"] == ["spotify:track:sp-fisher", "spotify:track:sp-local"] for c in put)
    assert r2["etiquetes"]["fetes"] == [b]                                    # el genere a l'etiqueta

    # la segona vegada no fa llistes noves: torna a omplir les mateixes
    SpotifyFals.crides = []
    r3 = llistes_dj.crea(Feina("llistes_dj_crea", "prova"), llistes)
    assert not any(x["nova"] for x in r3["llistes"])
    assert not any(c[0] == "POST" and c[1] == "/me/playlists" for c in SpotifyFals.crides)

    # a ma a Spotify: una que no es a 2 Musica es queda on l'has posada (fins que hi arribi);
    # una de 2 Musica a la llista que no toca canvia a la del genere de l'etiqueta
    SpotifyFals.llistes["PPOP"] = "DJ Pop"
    llistes_dj.config.escriu_json(llistes_dj._ruta_fetes(), dict(llistes_dj.llistes_fetes(), Pop={"id": "PPOP"}))
    SpotifyFals.a_ma = {"DJ House": [_t("sp-tanca", "Txarango", "Tanca els ulls")],
                        "DJ Pop": [_t("sp-fisher", "Fisher", "Losing It")]}
    f4 = Feina("llistes_dj", "prova")
    per = {c["titol"]: c for c in llistes_dj.proposa(f4, de_spotify=False)["cancons"]}
    assert per["Tanca els ulls"]["generes"] == ["House"] and per["Tanca els ulls"]["de"] == "llista"
    assert per["Losing It"]["generes"] == ["House"] and per["Losing It"]["mou_de"] == ["Pop"]
    assert any("canvia de llista" in x for x in f4.log)

    # despres de moure: les llistes DJ es tornen a omplir soles, sense login
    SpotifyFals.crides = []
    r5 = llistes_dj.actualitza(Feina("moure", "prova"))
    uris = {c[1]: c[2]["uris"] for c in SpotifyFals.crides if c[0] == "PUT" and c[1].endswith("/items")}
    assert uris["/playlists/%s/items" % house["id"]] == ["spotify:track:sp-fisher", "spotify:track:sp-local",
                                                          "spotify:track:sp-tanca"]
    assert ("connecta", llistes_dj.SCOPES_LLISTES) in SpotifyFals.crides and r5["llistes"]
    SpotifyFals.a_ma = {}

    # el que baixa el programa recorda l'id d'Spotify (la mateixa canco, no una altra versio)
    llistes_dj.recorda_id("Fisher", "Local", "sp-baixada")
    assert config.llegeix_json(config.ruta_dades("spotify_ids.json"), {})[llistes_dj.clau_canco(["Fisher"], "Local")] == "sp-baixada"

    # el rekordbox fa les mateixes llistes
    monkeypatch.setattr(organitza, "_llistes_festa", lambda cfg, k: [])
    xml = open(organitza.exporta_rekordbox(Feina("rb", "prova")), encoding="utf-8").read()
    # al rekordbox la llista es diu com el genere (sense "DJ") i hi ha tots els subgeneres
    assert 'Name="Llistes DJ"' in xml and 'Name="House" Type="1" KeyType="0" Entries="2"' in xml
    assert 'Name="Pop"' not in xml and 'Name="Català"' not in xml       # les mateixes que a Spotify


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
