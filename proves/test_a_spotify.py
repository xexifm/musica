# -*- coding: utf-8 -*-
"""Quina canco d'Spotify es un fitxer teu (regla 60): les llistes DJ en donaven moltes per "no es a
Spotify" quan si que hi eren."""
import time

import pytest

from test_classifica import _mp3
from nucli import a_spotify as A, biblioteca, config, llistes_dj
from nucli.feines import Feina
from nucli.spotify import ErrorSpotify


def _t(art, tit, dur=200, id_="x", album=""):
    return {"id": id_, "title": tit, "artists": art if isinstance(art, list) else [art], "dur": dur, "album": album}


@pytest.mark.parametrize("teu, seu", [
    (("Fisher", "Losing It", 0), _t("FISHER", "Losing It", 248)),                         # sense durada
    (("Fisher", "Losing It", 260), _t("FISHER", "Losing It", 248)),                       # uns segons de mes
    (("Avicii", "Levels", 203), _t("Avicii", "Levels - Radio Edit", 203)),
    (("The Beatles", "Come Together", 259), _t("The Beatles", "Come Together - Remastered 2009", 259)),
    (("DJ Snake", "Taki Taki", 212), _t("DJ Snake", "Taki Taki (with Selena Gomez, Ozuna & Cardi B)", 212)),
    (("CamelPhat", "Cola (Club Mix)", 420), _t(["CamelPhat", "Elderbrook"], "Cola", 223)),
    (("Camel Phat", "Cola", 223), _t("CamelPhat", "Cola", 223)),
    (("AC-DC", "Thunderstruck", 292), _t("AC/DC", "Thunderstruck", 292)),
    (("Dua Lipa", "Don_t Start Now", 183), _t("Dua Lipa", "Don't Start Now", 183)),
    (("Avicii", "Avicii - Levels", 203), _t("Avicii", "Levels", 200)),
    (("Bob Marley", "Jamming", 211), _t("Bob Marley & The Wailers", "Jamming", 211)),
    (("Skrillex", "Levels (Skrillex Remix)", 280), _t(["Avicii", "Skrillex"], "Levels - Skrillex Remix", 281)),
])
def test_es_la_mateixa(teu, seu):
    assert A.compara(seu, *teu)[0] == A.SEGURA


@pytest.mark.parametrize("teu, seu, grau", [
    (("Avicii", "Levels", 200), _t(["Avicii", "Skrillex"], "Levels - Skrillex Remix", 200), A.DUBTE),
    (("Avicii", "Levels (Skrillex Remix)", 280), _t("Avicii", "Levels", 200), A.DUBTE),
    (("Oasis", "Wonderwall", 258), _t("Oasis", "Wonderwall - Live at Wembley", 258), A.DUBTE),
    (("John Newman", "Love Me Again", 239), _t("John Legend", "Love Me Again", 180), A.DUBTE),
    (("Fisher", "Losing It", 248), _t("Karaoke Hits", "Losing It", 248), A.NO),
    (("Adele", "Hello", 295), _t("Adele", "Hello (Karaoke Version)", 295), A.NO),
    (("Manel", "La jungla", 200), _t("Els Pets", "La jungla", 200), A.NO),
    (("Robbie Williams", "The Christmas Song", 192), _t("Andy Williams", "A Song and a Christmas Tree", 235), A.NO),
])
def test_no_es_la_mateixa(teu, seu, grau):
    assert A.compara(seu, *teu)[0] == grau


def test_tria_la_versio_que_dura_igual():
    c = [_t("Fisher", "Losing It - Radio Edit", 163, "curta"), _t("Fisher", "Losing It - Extended", 360, "llarga"),
         _t("Fisher", "Losing It (X Remix)", 360, "rmx")]
    assert A.tria(c, "Fisher", "Losing It (Extended Mix)", 361)[0]["id"] == "llarga"
    assert A.tria(c, "Fisher", "Losing It", 165)[0]["id"] == "curta"


def test_un_remix_amb_el_prefix_no_es_l_original():
    m, grau, _ = A.troba(lambda q: [_t("Fisher", "Losing It", 200)], "REMIX Fisher", "Losing It", 200, prefix="REMIX")
    assert grau == A.DUBTE and m


def _err(codi, espera=0):
    e = ErrorSpotify(codi, "prova")
    e.espera = espera
    return e


class Sp:
    """Un Spotify amb les respostes comptades. 'guio': errors que surten abans de contestar."""
    guio, dades, fetes = [], [], []

    def __init__(self, f=None, cfg=None):
        pass

    def te_credencials(self):
        return True

    def cerca(self, q, limit=10):
        Sp.fetes.append(q)
        if Sp.guio:
            e = Sp.guio.pop(0)
            if e:
                raise e
        return [dict(t) for t in Sp.dades if t["title"].split()[0].lower() in q.lower()]


def test_el_429_s_espera_i_continua():
    Sp.guio, Sp.dades, Sp.fetes, esperes = [_err(429, 30), _err(429, 2)], [_t("A", "Una")], [], []
    c = A.Cercador(Sp(), dorm=esperes.append)
    assert c("una") and not c.plegat and max(esperes) == 30
    Sp.guio = [_err(429, 3600)]                       # massa: es plega i es diu
    with pytest.raises(ErrorSpotify):
        c("una")
    assert "consultes" in c.plegat
    Sp.guio, c = [_err(429, 1)], A.Cercador(Sp(), dorm=esperes.append, paciencia=False)
    with pytest.raises(ErrorSpotify):                 # en posar-les al dia soles no s'espera
        c("una")


@pytest.fixture
def quatre(tmp_path, monkeypatch, mp3_bo):
    base = tmp_path / "BASE"
    col = base / "2 Música"
    for a, t in (("Avicii", "Levels"), ("Oasis", "Wonderwall"), ("Ningu", "Inventada"), ("Beatles", "Yesterday")):
        _mp3(str(col / ("%s - %s.mp3" % (a, t))), mp3_bo, a, t, genere="House")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": [
        {"nom": "House", "families": ["house"]}]}})
    monkeypatch.setattr(llistes_dj, "Spotify", Sp)
    monkeypatch.setattr(llistes_dj, "_dorm", lambda f, s: None)
    Sp.guio, Sp.fetes = [], []
    Sp.dades = [_t("Avicii", "Levels - Radio Edit", 0, "lev"), _t("Oasis", "Wonderwall - Live", 0, "won"),
                _t("The Beatles", "Yesterday - Remastered 2009", 0, "yes")]     # (l'mp3 de prova es molt curt)
    for n in ("spotify_ids.json", "spotify_no_trobades.json", "llistes_dj.json"):
        config.escriu_json(config.ruta_dades(n), {})


def _proposa(**k):
    r = llistes_dj.proposa(Feina("llistes_dj", "prova"), de_spotify=False, **k)
    return r, {c["titol"]: c for c in r["cancons"]}


def test_proposa_distingeix_no_trobada_dubte_i_sense_buscar(quatre):
    # el "no" que va desar la versio d'abans no compta: es torna a buscar
    config.escriu_json(config.ruta_dades("spotify_ids.json"), {llistes_dj.clau_versio("Avicii", "Levels"): ""})
    r, per = _proposa()
    assert per["Levels"]["id"] == "lev" and per["Yesterday"]["id"] == "yes" and per["Levels"]["sp"] == ""
    assert per["Wonderwall"]["sp"] == "dubte" and per["Wonderwall"]["dubte"]["id"] == "won"
    assert per["Inventada"]["sp"] == "no" and not r["plegat"]
    # la segona vegada no es torna a preguntar res (ni es perd el dubte)
    Sp.fetes = []
    _, per = _proposa()
    assert not Sp.fetes and per["Wonderwall"]["dubte"]["id"] == "won" and per["Inventada"]["sp"] == "no"
    # al cap d'un mes, la que no hi era es torna a mirar
    with config.canvia_json(llistes_dj._ruta_no(), {}) as d:
        for v in d.values():
            v["quan"] = time.time() - 40 * 86400
    _proposa()
    assert any("Inventada" in q for q in Sp.fetes)


def test_confirmar_i_rebutjar(quatre):
    _, per = _proposa()
    x = per["Wonderwall"]
    assert llistes_dj.confirma(x["path"], "won", x["clau"], si=False)
    _, per = _proposa()
    assert per["Wonderwall"]["sp"] == "no"                       # no es torna a oferir
    with config.canvia_json(llistes_dj._ruta_no(), {}) as d:     # ni quan es torna a buscar
        d[x["clau"]]["quan"] = 0
    _, per = _proposa()
    assert per["Wonderwall"]["sp"] == "no"
    assert llistes_dj.confirma(x["path"], "won", x["clau"])
    _, per = _proposa()
    assert per["Wonderwall"]["id"] == "won" and biblioteca.sid_de(x["path"]) == "won"


def test_un_error_no_es_un_no(quatre):
    Sp.guio = [_err(429, 9999)]
    r, per = _proposa()
    assert {c["sp"] for c in per.values()} == {"pendent"} and "consultes" in r["plegat"]
    assert len(Sp.fetes) == 1                                    # no insisteix
    r, per = _proposa()                                          # i la propera vegada es busquen
    assert per["Levels"]["id"] == "lev" and per["Yesterday"]["id"] == "yes"


def test_un_error_d_una_canco_no_atura_les_altres(quatre):
    Sp.guio = [_err(500)]
    r, per = _proposa()
    assert [c["sp"] for c in per.values()].count("pendent") == 1 and not r["plegat"]
    assert sum(1 for c in per.values() if c["id"]) >= 1
