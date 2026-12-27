# -*- coding: utf-8 -*-
"""Navegar pel programa i comparar "en tens una altra versio" (demanat per l'usuari, 27/12/2026; regla 71)."""
import os
import re

from test_auditoria import _amb_llistes, _posa, _t, entorn  # noqa: F401
from nucli import accions, config
from nucli.feines import Feina

ARREL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "web")


def _llegeix(*nom):
    return open(os.path.join(ARREL, *nom), encoding="utf-8").read()


def _js():
    html = _llegeix("index.html")
    return {n: _llegeix("js", n) for n in re.findall(r'src="js/(\w+\.js)"', html)}


def test_cap_pantalla_amagada():
    """Tota pantalla que existeix es al menu, i surt amb el mateix nom a la barra de dalt."""
    js, html = _js(), _llegeix("index.html")
    vistes = set(re.findall(r"VISTES\.(\w+) = ", "".join(js.values())))
    menu = {(v if a != "dj" else "dj"): nom for v, a, nom in
            re.findall(r'<a href="#" data-v="(\w+)"(?: data-a="(\w+)")?[^>]*>.*?<span>(.*?)</span>', html)}
    assert vistes | {"dj"} == set(menu)
    llocs = dict(re.findall(r'(\w+): \["([^"]+)"', re.search(r"const LLOCS = \{(.*?)\n\};", js["base.js"], re.S).group(1)))
    assert llocs == menu
    assert set(os.listdir(os.path.join(ARREL, "js"))) == set(js)              # cap fitxer que ja no s'obre
    assert not re.search(r"<h1", "".join(v for k, v in js.items() if k != "base.js"))   # un sol titol, el de dalt


def test_cap_nom_repetit_entre_fitxers():
    """Tots els .js comparteixen l'ambit global: un `const` repetit deixa un fitxer sencer sense carregar."""
    vistos = {}
    for fitxer, text in _js().items():
        for nom in re.findall(r"^(?:async )?(?:function|const|let|class) (\w+)", text, re.M):
            assert nom not in vistos, "%s es a %s i a %s" % (nom, vistos[nom], fitxer)
            vistos[nom] = fitxer


def test_l_altra_versio_porta_el_fitxer_per_comparar_la(entorn, monkeypatch, mp3_bo):  # noqa: F811
    p = os.path.join(config.carpetes()["coleccio"], "David Civera - Bye Bye.mp3")
    _posa(p, mp3_bo, "David Civera", "Bye Bye")
    config.actualitza({"llistes": {"seleccionades": ["l1"]}})
    _amb_llistes(monkeypatch, {"l1": [_t("a", "David Civera", "Bye Bye - Remix")]})
    t = accions.compara(Feina("compara", "p"), ["l1"])["llistes"][0]["falten"][0]
    assert t["altra_versio"] == "David Civera - Bye Bye.mp3" and os.path.samefile(t["altra_path"], p) and t["altra_dur"] > 0
    assert "data-play" in _llegeix("js", "llistes.js").split("const compara2")[1].split("const filaFalta1")[0]
