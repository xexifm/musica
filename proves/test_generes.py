# -*- coding: utf-8 -*-
"""Estudi del genere i l'energia (27/12): vocabulari del model, puntuacio, artista, noms i llistes DJ al dia."""
import os

import pytest
from mutagen.id3 import ID3, TCON

from test_classifica import _mp3, to_greu  # noqa: F401
from test_llistes_dj import SpotifyFals
from nucli import biblioteca, classifica, config, estils, llistes_dj, noves, organitza
from nucli.feines import Feina

LLISTA = [{"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]},
                                          {"nom": "House", "families": ["house"]}]},
          {"nom": "Català", "families": ["catala"]}, {"nom": "Pop", "families": ["pop"]}]


@pytest.fixture
def sense_internet(monkeypatch):
    tags = {}
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: tags.get(art, {}))
    monkeypatch.setitem(classifica.FONTS, "itunes", lambda *a: {})
    return tags


def _k(estil):
    return {classifica.familia(t) for t in estils.etiquetes({estil: 1.0})}


def test_estils_del_model():
    """El mateix nom segons el genere de Discogs, i els que no es reconeixien."""
    assert _k("Electronic---Drum n Bass") == {"bass"}                    # es perdia
    assert _k("Rock---Hardcore") == {"rock"} and _k("Electronic---Hardcore") == {"trance"}
    assert _k("Funk / Soul---Rhythm & Blues") == {"disco"}               # anava a Altres (blues)
    assert _k("Funk / Soul---Contemporary R&B") == {"rnb"}
    assert _k("Electronic---Tribal") == {"house"} and _k("Electronic---New Beat") == {"techno"}
    assert _k("Electronic---Experimental") == set()


def test_el_que_no_encaixa_resta_punts():
    """Jazz amb una mica de pop i sense cap genere de jazz: abans era Pop amb un 10."""
    p = classifica._norm_genere({"other": 0.9, "pop": 0.1}, LLISTA)
    assert p["Pop"] < 0.6
    # una familia que no es a la llista va a la mes semblant, amb mig pes
    p = classifica._norm_genere({"deep_house": 1.0}, LLISTA)
    assert p == {"House": 0.5}


def test_noms_dels_generes():
    g = {x["nom"]: x for x in classifica.agrupa({
        "melodic": 70, "techno": 45, "trance": 14, "house": 90, "reggaeton": 95, "latin": 45, "reggae": 22,
        "pop": 150, "rock": 80, "disco": 80, "hiphop": 35, "edm": 60, "chill": 40, "other": 20, "bass": 12})}
    assert "Melodic House" in [x["nom"] for x in g["House"]["subgeneres"]] and "Techno" in g
    assert not classifica.avisos_noms(list(g.values()))                  # "Reggaeton" conte "Reggae"


def test_no_apren_dels_que_ja_venien_ni_toca_els_teus(tmp_path, mp3_bo, sense_internet):
    base = tmp_path / "BASE"
    col = base / "2 Música"
    a = _mp3(str(col / "a.mp3"), mp3_bo, "Fisher", "Una", genere="Pop")          # ja venia amb Pop
    b = _mp3(str(col / "b.mp3"), mp3_bo, "Manel", "Dues")
    c = _mp3(str(col / "c.mp3"), mp3_bo, "Manel", "Tres")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": LLISTA, "model_so": False}})
    sense_internet.update(Fisher={"tech house": 3}, Manel={"pop": 3})
    organitza.desa_etiquetes([{"path": b, "genere": "Català"}])                  # aquest l'has posat tu
    assert classifica.estat() == {"total": 3, "genere": 2, "teus": 1, "energia": 0}
    r = classifica.proposa(Feina("classifica", "prova"), ["coleccio"], ["genere"])
    per = {x["path"]: x["genere"] for x in r["propostes"]}
    assert r["apresos"]["genere"] == 1 and b not in per                          # el teu no es discuteix
    assert per[a]["proposat"] == "Tech House"                                    # el que ja venia, si
    assert per[c]["de_artista"] is not None or per[c]["proposat"] == "Català"    # l'altra de Manel compta
    r = classifica.proposa(Feina("classifica", "prova"), ["coleccio"], ["genere"], totes_genere=True)
    assert b in {x["path"] for x in r["propostes"]}
    # el que canvies des de fora (Mp3tag) tambe es teu
    t = ID3(c)
    t["TCON"] = TCON(encoding=3, text="Català")
    t.save(c)
    os.utime(c, (1, 1))
    assert biblioteca.genere_teu(biblioteca.info(c))


def test_l_artista_ensenya():
    pa = classifica.PerArtista()
    for i in range(4):
        pa.afegeix("p%d" % i, "Manel", ("Català", "Català"))
    g, _s, n = pa.vota("nova", "Manel feat. X")
    assert g == {"Català": 1.0} and n == 4 and pa.vota("p0", "Manel")[2] == 3
    net = {"Pop": 0.7, "Català": 0.3}
    assert classifica.vota_genere(net, {}, {}, 0).most_common(1)[0][0] == "Pop"
    v = classifica.vota_genere(net, {}, g, n)
    assert v.most_common(1)[0][0] == "Català"
    assert classifica.vota_genere(net, {}, g, n, remix=True).most_common(1)[0][0] == "Pop"


def test_reanomena_i_posa_al_dia(tmp_path, monkeypatch, mp3_bo, sense_internet):
    base = tmp_path / "BASE"
    p = _mp3(str(base / "2 Música" / "a.mp3"), mp3_bo, "Fisher", "Una", genere="House")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": LLISTA, "model_so": False}})
    monkeypatch.setattr(llistes_dj, "Spotify", SpotifyFals)
    monkeypatch.setattr(organitza, "_llistes_festa", lambda cfg, k: [])
    SpotifyFals.crides, SpotifyFals.llistes, SpotifyFals.a_ma = [], {"P1": "DJ House"}, {}
    biblioteca.desa_sid(p, "sp-una")
    config.escriu_json(llistes_dj._ruta_fetes(), {"House": {"id": "P1", "nom": "DJ House"}})
    nova = [dict(LLISTA[0], nom="Electrònica", subgeneres=[{"nom": "Electrònica", "families": ["house"]}])] + LLISTA[1:]
    classifica.desa_generes(nova)
    r = classifica.reanomena(Feina("generes_reanomena", "prova"), {"House": "Electrònica"})
    assert r["fetes"] == [p] and str(ID3(p)["TCON"]) == "Electrònica"
    fetes = llistes_dj.llistes_fetes()
    assert fetes["Electrònica"]["id"] == "P1" and "House" not in fetes           # la mateixa llista d'Spotify
    assert ("PUT", "/playlists/P1", {"name": "DJ Electrònica"}) in SpotifyFals.crides
    xml = open(organitza.ruta_xml(), encoding="utf-8").read()
    assert 'Name="Electrònica" Type="1" KeyType="0" Entries="1"' in xml
    # canviar el genere d'una de 2 Musica torna a fer el rekordbox i les llistes sense haver de moure res
    SpotifyFals.crides = []
    r = classifica.aplica(Feina("classifica_aplica", "prova"), [{"path": p, "genere": "Pop"}])
    assert r["llistes_dj"] == 2                    # la de Pop (nova) i la que s'ha quedat buida
    assert ("PUT", "/playlists/P1/items", {"uris": []}) in SpotifyFals.crides
    assert 'Name="Pop" Type="1"' in open(organitza.ruta_xml(), encoding="utf-8").read()


def test_les_dj_fan_servir_el_mateix_classificador(tmp_path, monkeypatch, mp3_bo, sense_internet):
    base = tmp_path / "BASE"
    p = _mp3(str(base / "2 Música" / "a.mp3"), mp3_bo, "Fisher", "Una")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": LLISTA, "model_so": False}})
    sense_internet.update(Fisher={"tech house": 2, "pop": 1})
    monkeypatch.setattr(llistes_dj, "Spotify", SpotifyFals)
    SpotifyFals.llistes, SpotifyFals.a_ma = {}, {}
    x = classifica.proposa(Feina("c", "prova"), ["coleccio"], ["genere"])["propostes"][0]["genere"]
    c = llistes_dj.proposa(Feina("l", "prova"))["cancons"][0]
    assert (c["generes"], c["subgenere"], c["punts"], c["de"]) == ([x["genere"]], x["proposat"], x["punts"], "proposta")
    assert c["path"] == p


def test_una_font_lenta_no_atura_les_propostes(tmp_path, monkeypatch, mp3_bo, sense_internet):
    """Les propostes surten a mesura que cada canco te el seu, no quan internet ha acabat amb totes."""
    import time
    base = tmp_path / "BASE"
    for i in range(6):
        _mp3(str(base / "1 Noves" / ("%d.mp3" % i)), mp3_bo, "Fisher", "Tema %d" % i)
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": LLISTA, "model_so": False}})
    sense_internet.update(Fisher={"tech house": 2})

    respostes, quan = [], []

    def lenta(art, tit):
        time.sleep(0.3)
        respostes.append(tit)
        return {"House": 3.0}
    monkeypatch.setitem(classifica.FONTS, "itunes", lenta)
    reps = classifica.reps_canco
    monkeypatch.setattr(classifica, "reps_canco", lambda *a: quan.append(len(respostes)) or reps(*a))
    r = classifica.proposa(Feina("classifica", "prova"), ["noves"], ["genere"])
    assert len(r["propostes"]) == 6 and len(respostes) == 6
    assert quan[0] <= 2 and quan[-1] == 6             # la primera no espera les altres


def test_deezer_artista(monkeypatch):
    """Els discos de l'artista a Deezer: el nom sencer (AC/DC no es "AC"), el mes conegut si n'hi ha dos
       amb el mateix nom, i el catala pels titols."""
    demanat = []
    arts = {"ac/dc": [{"id": 1, "name": "AC/DC", "nb_fan": 9}], "ac": [{"id": 2, "name": "AC", "nb_fan": 1}],
            "fisher": [{"id": 3, "name": "Fisher", "nb_fan": 5}, {"id": 4, "name": "Fisher", "nb_fan": 900}],
            "buhos": [{"id": 5, "name": "Buhos", "nb_fan": 5}]}
    discos = {1: [{"genre_id": 152, "title": "Back in Black"}], 4: [{"genre_id": 113, "title": "Losing It"}] * 3 + [
              {"genre_id": 106, "title": "Stop It"}],
              5: [{"genre_id": 132, "title": t} for t in ("Lluna plena", "Natura salvatge", "El dia de la victòria", "Volcans")]}

    def deezer(url):
        import urllib.parse as up
        demanat.append(url)
        if "/search/artist" in url:
            return {"data": arts.get(up.unquote(url.split("q=")[1]).lower(), [])}
        n = int(url.split("/")[2])
        return {"data": discos[n] if "albums" in url else [{"title": "Quan somrius"}, {"title": "Sweet Caroline"}]}
    monkeypatch.setattr(classifica, "_deezer", deezer)
    t = classifica._tags_deezer_artista
    assert t("AC", "AC/DC") == {"Rock": 2.0}
    assert t("Fisher", "Fisher, Chris Lake") == {"Dance": 2.0, "Electronic": 2.0 / 3}
    assert not any("top" in u for u in demanat)                       # la consulta de mes, nomes si fa pinta de catala
    assert t("Buhos")["Català"] == 3.0 and classifica.es_catala(t("Buhos")) == 0.9


def test_catala():
    """El catala va a part: com sona no diu en quina llengua canta."""
    from nucli import catala
    assert catala.titol("Hem vingut a jugar") >= 0.8 and catala.titol("Barcelona s'il·lumina") >= 0.8
    for t in ("La vida es un carnaval", "Vida loca", "Reggae Music Never Dies", "Gli altri siamo noi", "Mon amour"):
        assert catala.titol(t) < 0.8, t
    assert not catala.artista(["Hijo de la luna", "Me cuesta tanto olvidarte", "Maquillaje", "Ay que pesado"])
    v = classifica.vota_genere
    sol = v({"Català": 0.9, "Pop": 0.1}, {"Pop": 1.0}, {}, 0, cat="Català")
    assert sol["Català"] == 0.9                                       # els veins (que sonen a pop) no li resten punts
    assert v({"Pop": 1.0}, {"Pop": 1.0}, {"Català": 1.0}, 2, cat="Català")["Català"] == 0.8     # on poses l'artista, mana
    assert v({"Català": 0.9, "Rock": 0.1}, {}, {"Rock": 1.0}, 3, cat="Català").most_common(1)[0][0] == "Rock"
    # si el catala va junt amb el pop, mana com sona
    junts = [{"nom": "Pop", "families": ["pop", "catala"]}, {"nom": "Llatí", "families": ["reggaeton", "latin"]}]
    p = classifica._norm_genere(classifica.barreja({"model": {"reggaeton": 1.0}, "catala": {"catala": 0.9}}), junts)
    assert max(p, key=p.get) == "Llatí" and p["Llatí"] > 0.9
