# -*- coding: utf-8 -*-
"""Punxar > Practicar (regla 75): el progres i el diari es desen a la carpeta de dades."""
import json
import re

import pytest

from nucli import config, practica

WEB = config.__file__.replace("nucli/config.py", "web/js/")


def _dades():
    return open(WEB + "punxar_dades.js", encoding="utf-8").read()


def test_desar_i_rellegir_el_progres():
    assert practica.tot() == {"tec": {}, "pla": {}, "diari": []}
    practica.grau("greus", 2)
    practica.grau("tall", 9)
    practica.tasca("c0-0", True)
    practica.tasca("c0-1", True)
    d = practica.tasca("c0-1", False)
    assert d["tec"] == {"greus": 2, "tall": 3} and d["pla"] == {"c0-0": True}
    assert practica.grau("tall", 0)["tec"] == {"greus": 2}
    assert json.load(open(config.ruta_dades("practica.json"), encoding="utf-8"))["pla"]["c0-0"] is True


def test_el_diari():
    practica.apunta({"dia": "2026-12-01", "min": "20", "tec": "fosa", "nota": "  Bé, però l'última \"galopava\" <b> \n"})
    d = practica.apunta({"dia": "2026-12-28", "min": 45, "tec": "set"})
    assert [x["dia"] for x in d["diari"]] == ["2026-12-28", "2026-12-01"]                 # la mes nova, primer
    assert d["diari"][1]["nota"] == "Bé, però l'última \"galopava\" <b>" and d["tec"] == {"fosa": 1}
    x = d["diari"][1]
    assert [y["dia"] for y in practica.treu(x["id"])["diari"]] == ["2026-12-28"]
    assert practica.apunta(x)["diari"][1] == x                                            # desfer: la mateixa
    practica.grau("fosa", 3)
    assert practica.apunta({"dia": "2026-12-29", "min": 5, "tec": "fosa"})["tec"]["fosa"] == 3
    for dolent in ({"dia": "", "min": 5}, {"dia": "2026-02-31", "min": 5}, {"dia": "2026-12-01", "min": 0}, {"dia": "2026-12-01", "min": "x"}):
        with pytest.raises(RuntimeError):
            practica.apunta(dolent)


def test_un_fitxer_malmes_no_fa_fallar_res():
    for text in ("", "[]", '{"tec": {"a": "x", "b": 2}, "diari": [1, {"id": "z"}, {"id": "q", "dia": "2026-01-02", "min": 3}]}'):
        open(config.ruta_dades("practica.json"), "w").write(text)
        assert practica.tot()["pla"] == {}
    assert practica.tot()["tec"] == {"b": 2} and len(practica.tot()["diari"]) == 1


def test_els_ids_del_pla_no_canvien():
    """Es desen: si canvien, es perd el que hi ha marcat."""
    s = _dades()
    assert re.findall(r'\["(c\d-\d)"', s) == ["c%d-%d" % (i, j) for i in range(4) for j in range(5)]
    assert re.findall(r'\{ id: "(\w+)", n: ', s) == ["fosa", "greus", "filtre", "tall", "eco", "llarga", "loop", "frenada", "salt", "veu", "smart", "tempo", "harmonica", "bateria", "doble"]
