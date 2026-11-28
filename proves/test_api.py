# -*- coding: utf-8 -*-
from api import Api
from nucli import config


def test_desa_config_no_esborra_secrets_buits():
    config.actualitza({"soulseek": {"contrasenya": "abc"}})
    r = Api().desa_config({"soulseek": {"usuari": "nou", "contrasenya": "", "contrasenya_posat": True}})
    c = config.carrega()
    assert c["soulseek"]["usuari"] == "nou" and c["soulseek"]["contrasenya"] == "abc"
    assert r["config"]["soulseek"]["contrasenya"] == ""


def test_safata_i_eines():
    a = Api()
    import tempfile, os
    fd, p = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    a.rep_missatge({"accio": "safata", "eina": "qualitat", "fitxers": [p, "/no/existeix.mp3"]})
    assert [x["path"] for x in a.safata()] == [p]
    assert a.novetats()["missatges"][0]["eina"] == "qualitat"
    assert all("--eina" in e["parametre"] for e in a.eines_mp3tag())


def test_totes_les_feines_tenen_funcio():
    from api import FEINES
    assert all(callable(fn) for _t, fn, _e in FEINES.values())
