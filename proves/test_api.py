# -*- coding: utf-8 -*-
from api import Api
from nucli import config


def test_desa_config_no_esborra_secrets_buits():
    config.actualitza({"soulseek": {"contrasenya": "abc"}})
    r = Api().desa_config({"soulseek": {"usuari": "nou", "contrasenya": "", "contrasenya_posat": True}})
    c = config.carrega()
    assert c["soulseek"]["usuari"] == "nou" and c["soulseek"]["contrasenya"] == "abc"
    assert r["config"]["soulseek"]["contrasenya"] == ""


def test_missatges_d_altres_instancies():
    a = Api()
    a.rep_missatge({"accio": "auto"})
    assert a.novetats()["missatges"] == [{"tipus": "auto"}]
    assert a.novetats()["missatges"] == []


def test_totes_les_feines_tenen_funcio():
    from api import FEINES
    assert all(callable(fn) for _t, fn, _e in FEINES.values())
