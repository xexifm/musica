# -*- coding: utf-8 -*-
"""La finestra mes senzilla, fase 2 (regla 68): el que la Posada a punt demana al nucli."""
import os
import re

from test_classifica import _mp3
from nucli import config, dades, duplicats, etiquetar, sistema
from nucli.feines import Feina

ARREL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "web")


def _base(tmp_path):
    base = tmp_path / "BASE"
    (base / "2 M\u00fasica").mkdir(parents=True)
    config.actualitza({"carpetes": {"base": str(base)}})
    return base / "2 M\u00fasica"


def test_dades_nomes_d_aquestes_i_van_sortint(tmp_path, mp3_tallat, monkeypatch):
    """Nomes les que els falta alguna dada, i es veuen a mesura que surten (Revisar, en canvi, no ho demana:
       alla el resultat parcial es el de la seva propia feina)."""
    c = _base(tmp_path)
    a = _mp3(str(c / "a.mp3"), mp3_tallat, "Fisher", "Una", "+3", "House")
    b = _mp3(str(c / "b.mp3"), mp3_tallat, "Fisher", "Dues", "+3", "House")
    monkeypatch.setattr(dades, "busca_dades", lambda *x, **k: ("1999", None, "Spotify"))
    f = Feina("etiquetar", "x")
    r = etiquetar.etiquetar_proposa(f, ["coleccio"], ["any"], paths=[a], parcial=True)
    assert f.parcial and [p["path"] for p in r["propostes"]] == [a]
    f = Feina("noves", "x")
    etiquetar.etiquetar_proposa(f, ["coleccio"], ["any"], paths=[b])
    assert not f.parcial


def test_netejar_duplicats_diu_quins_ha_tret(tmp_path, mp3_tallat, monkeypatch):
    c = _base(tmp_path)
    a, b, d = [_mp3(str(c / n), mp3_tallat, "Fisher", "Una", "+3", "House") for n in ("a.mp3", "b.mp3", "d.mp3")]
    monkeypatch.setattr(sistema, "a_la_paperera", os.remove)
    r = duplicats.duplicats_aplica(Feina("duplicats_aplica", "x"), ["coleccio"],
                                   [{"conserva": a, "treu": [b]}, {"conserva": str(c / "no_hi_es.mp3"), "treu": [d]}])
    assert r["trets"] == [b] and r["moguts"] == 1 and os.path.isfile(d)


def test_la_finestra_carrega_tots_els_seus_fitxers():
    """Un .js nou que no es posi a index.html deixa la pantalla en blanc."""
    html = open(os.path.join(ARREL, "index.html"), encoding="utf-8").read()
    js = re.findall(r'src="js/([^"]+)"', html)
    assert sorted(js) == sorted(os.listdir(os.path.join(ARREL, "js"))) and js[0] == "base.js" and js[-1] == "arrencada.js"
    tot = "".join(open(os.path.join(ARREL, "js", x), encoding="utf-8").read() for x in js)
    for v in re.findall(r'data-v="(\w+)"', html):
        assert re.search(r"VISTES\.%s = " % v, tot), v
