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


def test_pausar_reprendre_i_passar_davant():
    """Pausar la que corre: s'atura i en queda una continuacio en pausa (nomes amb el
       que faltava); la seguent de la cua comenca. Reprendre una de la cua la passa davant."""
    g = Gestor()
    fets = []

    def baixa(f, tracks):
        f.parcial = {"fets": fets}
        for t in tracks:
            while not f.aturant and t == "lenta":
                time.sleep(0.02)
            f.comprova()
            fets.append(t)
        return {"fets": list(fets)}

    def curta(f, nom):
        return {"nom": nom}

    g.per_reprendre = lambda f, args, kw: (args, {"tracks": [t for t in kw["tracks"] if t not in (f.instantania() or {}).get("fets", [])]})
    a = g.comenca("baixar", "Baixant 3", baixa, tracks=["u", "lenta", "tres"])
    b = g.comenca("remixos", "Remixos", curta, "r")
    assert _espera(lambda: fets == ["u"]) and b.estat == "en_cua"
    g.pausa(a)
    assert _espera(lambda: b.estat == "fet")                      # la de la cua passa davant
    assert a.estat == "aturada"
    cont = [x[0] for x in g.cua]
    assert len(cont) == 1 and cont[0].estat == "pausada" and cont[0].kw == {"tracks": ["lenta", "tres"]}
    assert cont[0].titol == "Baixant 3 (continua)"
    # en pausa no comenca sola; amb reprendre, si
    time.sleep(0.1)
    assert cont[0].estat == "pausada"
    c = g.comenca("qualitat", "Q", curta, "q")                     # una de nova comenca (la pausada no tapa)
    assert _espera(lambda: c.estat == "fet")
    g.reprendre(cont[0])
    assert _espera(lambda: cont[0].estat in ("corrent", "fet"))


def test_report_amb_hores_fases_i_esperes(tmp_path, monkeypatch):
    """El report porta l'hora de cada linia, el temps de cada fase i les esperes llargues."""
    import time as _t
    from nucli import feines
    monkeypatch.setattr(feines, "carpeta_reports", lambda: str(tmp_path))
    f = feines.Feina("baixar", "Prova")
    f.inici = 1_000_000.0
    linies = [("== Baixant 2 cancons ==", 0), ("   | searching: a", 5), ("   OK  a.mp3", 10),
              ("== Buscant amb noms mes simples ==", 20), ("   ??  b: 3 opcions", 400)]
    for text, seg in linies:
        f.log.append(text)
        f.hores.append(f.inici + seg)
    f.fi = f.inici + 410
    path = feines.escriu_report(f, "Prova", [("Estat", "fet")], [])
    txt = open(path, encoding="utf-8").read()
    assert "Durada ................ 6 min 50 s" in txt
    assert "6 min 30 s" in txt and "Buscant amb noms mes simples" in txt     # la fase llarga
    assert ">>> 6 min 20 s sense novetats" in txt                             # l'espera
    hora = _t.strftime("%H:%M:%S", _t.localtime(f.inici + 10))
    assert "%s     OK  a.mp3" % hora in txt
