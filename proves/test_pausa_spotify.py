# -*- coding: utf-8 -*-
"""Report del 27/12/2026 (22:31): Spotify tanca la cerca hores (429 amb un Retry-After llarg) i el permis de
"Cancons que m'agraden" que faltava (regla 73)."""
import io
import json
import os
import time
import urllib.error

import pytest

from nucli import biblioteca, config, llistes_dj, spotify
from nucli.feines import Feina
from test_a_spotify import Sp, _proposa, _t, quatre  # noqa: F401 - 'quatre' es una fixture


@pytest.fixture
def net(monkeypatch):
    """Les respostes de l'API, en ordre: un dict, o ("429", segons)."""
    guio, fetes = [], []

    def obre(req, timeout=0):
        fetes.append(req.full_url)
        r = guio.pop(0) if guio else {"tracks": {"items": []}}
        if isinstance(r, tuple):
            raise urllib.error.HTTPError(req.full_url, 429, "", {"Retry-After": str(r[1])}, io.BytesIO(b""))
        return io.BytesIO(json.dumps(r).encode())
    monkeypatch.setattr(spotify.urllib.request, "urlopen", obre)
    monkeypatch.setattr(spotify, "CERCA_CADA", 0)
    config.actualitza({"spotify": {"client_id": "app1", "client_secret": "x", "refresh_token": "r",
                                   "scopes": "playlist-read-private"}})
    config.escriu_json(spotify._ruta_pausa(), {})
    yield guio, fetes
    config.escriu_json(spotify._ruta_pausa(), {})


def _sp():
    s = spotify.Spotify()
    s.token, s.token_fins = "t", time.time() + 3000
    return s


def test_recorda_fins_quan_i_no_hi_torna(net):
    guio, fetes = net
    guio.append(("429", 7200))
    t0 = time.time()
    with pytest.raises(spotify.ErrorSpotify) as e:
        _sp().cerca("una")
    assert len(fetes) == 1 and time.time() - t0 < 1             # ni espera ni hi torna: ha dit 2 hores
    assert e.value.espera == 7200 and "fins a l" in str(e.value)
    with pytest.raises(spotify.ErrorSpotify) as e:              # una altra pantalla, o el programa tornat a obrir
        _sp().cerca("altra")
    assert len(fetes) == 1 and 7100 < e.value.espera <= 7200
    guio.append({"id": "jo"})
    assert _sp().jo()["id"] == "jo"                             # la resta d'Spotify segueix anant
    assert not spotify.pausa_cerca("app2")                      # el limit es de cada app
    config.escriu_json(spotify._ruta_pausa(), {"app": "app1", "fins": time.time() - 1})
    assert _sp().cerca("una") == []


def test_l_hora():
    ara = list(time.localtime())
    mig = time.mktime((ara[0], ara[1], ara[2], 13, 5, 0, 0, 0, -1))
    assert spotify.hora_de(mig) == "a la 13:05"
    assert spotify.hora_de(mig + 14 * 3600).endswith("de demà")


def test_demana_el_permis_que_falta_encara_que_ja_estigui_connectat(net, monkeypatch):
    s, demanat = _sp(), []
    monkeypatch.setattr(s, "login_navegador", lambda: demanat.append(1) or "t2")
    net[0].append({"items": []})
    s.cancons_que_magraden()
    assert demanat
    s = _sp()
    s.feina = type("F", (), {"sense_finestra": True, "say": lambda *a: None, "aturant": False})()
    with pytest.raises(spotify.ErrorSpotify):                   # la baixada programada mai obre el navegador
        s.cancons_que_magraden()
    assert "Torna a connectar" in str(spotify.ErrorSpotify(403, "Insufficient client scope"))


def test_les_pendents_es_busquen_soles_mes_tard(quatre, monkeypatch):  # noqa: F811
    monkeypatch.setattr(Sp, "connecta", lambda *a, **k: "t", raising=False)
    monkeypatch.setattr(Sp, "cid", "app1", raising=False)
    config.escriu_json(spotify._ruta_pausa(), {})
    e = spotify.ErrorSpotify(429, "Too Many Requests")
    e.espera = 7200
    Sp.guio = [e]
    r, _ = _proposa()
    assert "fins a l" in r["plegat"]
    d = config.llegeix_json(llistes_dj._ruta_pendents(), {})
    assert len(d["paths"]) == 4 and not llistes_dj.toca_continuar()          # encara no: es deixa reposar
    config.escriu_json(llistes_dj._ruta_pendents(), dict(d, quan=0))
    config.escriu_json(spotify._ruta_pausa(), {"app": "app1", "fins": time.time() + 600})
    assert not llistes_dj.toca_continuar()
    config.escriu_json(spotify._ruta_pausa(), {})
    assert llistes_dj.toca_continuar()
    fetes = []
    monkeypatch.setattr(llistes_dj, "actualitza", lambda f: fetes.append(1) or {"llistes": []})
    r = llistes_dj.continua(Feina("dj_continua", "prova"))
    assert r == {"trobades": 2, "dubtes": 1, "pendents": 0, "al_dia": True} and fetes
    lev = [p for p in d["paths"] if "Levels" in os.path.basename(p)][0]
    assert biblioteca.sid_de(lev) == "lev" and not llistes_dj.toca_continuar()
    _, per = _proposa()
    assert per["Wonderwall"]["sp"] == "dubte" and per["Inventada"]["sp"] == "no"


def test_si_cal_tornar_a_connectar_no_ho_prova_cada_mitja_hora(quatre, monkeypatch):  # noqa: F811
    def no(*a, **k):
        raise spotify.ErrorSpotify(401, "Cal connectar")
    monkeypatch.setattr(Sp, "connecta", no, raising=False)
    config.escriu_json(llistes_dj._ruta_pendents(), {"paths": ["x.mp3"], "quan": 0})
    with pytest.raises(spotify.ErrorSpotify):
        llistes_dj.continua(Feina("dj_continua", "prova"))
    config_d = config.llegeix_json(llistes_dj._ruta_pendents(), {})
    assert config_d["paths"] == ["x.mp3"] and not llistes_dj.toca_continuar()
