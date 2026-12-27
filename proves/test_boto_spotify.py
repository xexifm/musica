# -*- coding: utf-8 -*-
"""El boto d'Spotify de cada canco (report de l'usuari, 27/12/2026; regla 70)."""
import pytest

import api
from test_classifica import _mp3
from nucli import biblioteca, spotify

CERCA = [{"id": "orig", "title": "Levels - Radio Edit", "artists": ["Avicii"], "dur": 0, "album": ""},
         {"id": "remix", "title": "Levels - Skrillex Remix", "artists": ["Avicii", "Skrillex"], "dur": 0, "album": ""}]


@pytest.fixture
def sp(monkeypatch):
    """Spotify fals: que s'ha buscat i quins ids donen tros."""
    class Fals:
        cerques, trossos, resultats, sense_tros, falla = [], [], CERCA, set(), None

        def connecta(self, **k):
            if Fals.falla:
                raise Fals.falla

        def cerca(self, q, limit=10):
            Fals.cerques.append(q)
            return Fals.resultats
        troba_id = spotify.Spotify.troba_id

    def tros(i):
        Fals.trossos.append(i)
        return {} if i in Fals.sense_tros else {"url": "http://x/" + i, "titol": "T", "artistes": ["A"]}
    Fals.cerques, Fals.trossos, Fals.sense_tros = [], [], set()
    monkeypatch.setattr(spotify, "Spotify", Fals)
    monkeypatch.setattr(spotify, "tros_embed", tros)
    monkeypatch.setattr(api, "_IDS", {})
    monkeypatch.setattr(api, "_TROSSOS", {})
    return Fals


def test_si_ja_sap_quina_es_no_la_busca(tmp_path, mp3_tallat, sp):
    p = _mp3(str(tmp_path / "Avicii - Levels.mp3"), mp3_tallat, "Avicii", "Levels", "+3", "House")
    biblioteca.desa_sid(p, "exacta")
    r = api.Api().spotify_tros("", "Avicii", "Levels", p)
    assert r["id"] == "exacta" and r["url"] and not r["dubte"] and not sp.cerques
    api.Api().spotify_tros("", "Avicii", "Levels", p)
    assert sp.trossos == ["exacta"]                       # el segon cop sona de seguida


def test_si_aquella_edicio_no_te_tros_en_busca_una_altra(tmp_path, mp3_tallat, sp):
    p = _mp3(str(tmp_path / "Avicii - Levels.mp3"), mp3_tallat, "Avicii", "Levels", "+3", "House")
    biblioteca.desa_sid(p, "exacta")
    sp.sense_tros = {"exacta"}
    r = api.Api().spotify_tros("", "Avicii", "Levels", p)
    assert r["id"] == "orig" and r["url"]
    sp.sense_tros = {"exacta", "orig"}
    api._TROSSOS.clear()
    r = api.Api().spotify_tros("", "Avicii", "Levels", p)
    assert r["id"] == "exacta" and not r.get("url")       # es queda amb la bona: es pot obrir a l'app


def test_avisa_si_no_es_ben_be_la_teva(tmp_path, mp3_tallat, sp):
    # el nom del fitxer diu que es un remix, encara que el titol no ho digui
    p = _mp3(str(tmp_path / "Avicii - Levels (Skrillex Remix).mp3"), mp3_tallat, "Avicii", "Levels", "+3", "House")
    assert api.Api().spotify_tros("", "Avicii", "Levels", p)["id"] == "remix"
    sp.resultats = CERCA[1:]
    r = api.Api().spotify_tros("", "Avicii", "Levels")
    assert r["id"] == "remix" and "remix" in r["dubte"]


def test_un_no_o_un_error_no_es_recorda(sp):
    sp.resultats = []
    r = api.Api().spotify_tros("", "Avicii", "Levels")
    assert not r["id"] and "trobada" in r["error"] and (r["artista"], r["titol"]) == ("Avicii", "Levels")
    sp.resultats, sp.falla = CERCA, RuntimeError("sense xarxa")
    assert "sense xarxa" in api.Api().spotify_tros("", "Avicii", "Levels")["error"]
    sp.falla = None
    assert api.Api().spotify_tros("", "Avicii", "Levels")["id"] == "orig"
