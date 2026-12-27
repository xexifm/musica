# -*- coding: utf-8 -*-
"""La finestra mes senzilla, fase 1 (regla 67): el que Inici i Revisar demanen al nucli."""
import os

from test_classifica import _mp3
from nucli import biblioteca, config, llistes, noves
from nucli.feines import Feina


def test_la_vull_igualment(tmp_path, mp3_tallat):
    """Una canco que m'agrada pero no arriba a la qualitat: abans no hi havia manera de passar-la."""
    base = tmp_path / "BASE"
    (base / "2 Música").mkdir(parents=True)
    a = _mp3(str(base / "1 Noves" / "a.mp3"), mp3_tallat, "Fisher", "Una", "+3", "House")
    b = _mp3(str(base / "1 Noves" / "b.mp3"), mp3_tallat, "Fisher", "Dues", "+3", "House")
    c = _mp3(str(base / "1 Noves" / "c.mp3"), mp3_tallat, "Fisher", "Tres", "+3", "")
    config.actualitza({"carpetes": {"base": str(base)}, "qualitat": {"khz_minim": 19},
                       "moure": {"qualitat_ok": True, "obligatoris": ["titol", "artista", "energia", "genere"]}})
    from nucli import espectre
    from nucli.comu import mesura_khz
    list(mesura_khz(Feina("x", "x"), [a, b, c], espectre))
    r = noves.aplica(Feina("noves_aplica", "p"), [{"path": a, "moure": True}, {"path": b, "moure": True, "igualment": True},
                                                  {"path": c, "moure": True, "igualment": True}])
    assert r["moguts"] == 1 and os.path.isfile(str(base / "2 Música" / "b.mp3"))
    falta = {x["nom"]: x["falta"] for x in r["no_moguts"]}
    assert falta == {"a.mp3": ["qualitat"], "c.mp3": ["genere"]}      # nomes perdona la qualitat


def test_per_baixar_compta_cancons_i_baixa_en_baixar_ne(tmp_path):
    """«Per baixar» d'Inici: una canco que es a dues llistes compta un cop, i les que ja s'han baixat no hi son
       (abans deia 41 quan en faltaven 26, i seguia dient-ho despres de baixar-les)."""
    ruta = config.ruta_dades("ultima_comparacio.json")
    assert llistes.ultima_comparacio() is None
    llistes.ja_no_falten(["a|b"])                     # sense cap mirada encara: no fa res
    assert not os.path.exists(ruta)
    config.escriu_json(ruta, {"quan": 1, "llistes": [{"id": "1", "falten": 2, "falten_claus": ["a|b", "c|d"]},
                                                     {"id": "2", "falten": 2, "falten_claus": ["a|b", "e|f"]}]})
    assert llistes.ultima_comparacio()["n_falten"] == 3
    llistes.ja_no_falten(["a|b", None])
    c = llistes.ultima_comparacio()
    assert c["n_falten"] == 2 and [l["falten"] for l in c["llistes"]] == [1, 1]
    # una mirada feta amb la versio d'abans (sense les claus)
    config.escriu_json(ruta, {"quan": 1, "llistes": [{"id": "1", "falten": 4}]})
    assert llistes.ultima_comparacio()["n_falten"] == 4
    biblioteca.desa_cau()
