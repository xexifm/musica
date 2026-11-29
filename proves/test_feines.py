# -*- coding: utf-8 -*-
"""La cua de feines: les exclusives esperen torn i les de la cua es poden cancel.lar."""
import threading
import time

from nucli.feines import Gestor


def _espera(cond, t=5):
    fi = time.time() + t
    while not cond() and time.time() < fi:
        time.sleep(0.02)
    return cond()


def test_cua_de_feines_exclusives():
    g = Gestor()
    obre = threading.Event()
    ordre = []

    def llarga(f):
        obre.wait(5)
        ordre.append("a")
        return {"ok": 1}

    def curta(f, nom):
        ordre.append(nom)
        return {"nom": nom}

    a = g.comenca("baixar", "A", llarga)
    b = g.comenca("remixos", "B", curta, "b")
    c = g.comenca("qualitat", "C", curta, "c")
    lleugera = g.comenca("llistes", "L", curta, "l", exclusiva=False)
    assert a.estat == "corrent" and b.estat == "en_cua" and c.estat == "en_cua"
    assert _espera(lambda: lleugera.estat == "fet")          # les lleugeres no esperen
    c.aturar()                                              # cancel.lar una de la cua
    assert c.estat == "aturada" and c.estat_dict()["cancellada"]
    obre.set()
    assert _espera(lambda: b.estat == "fet")
    assert ordre == ["l", "a", "b"] and g.cua == []
    assert a.estat == "fet" and b.resultat == {"nom": "b"}
