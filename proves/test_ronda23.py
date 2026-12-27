# -*- coding: utf-8 -*-
"""Per triar: les dades per decidir, sempre a la vista (demanat per l'usuari, 27/12/2026; regla 72)."""
import os
import shutil

import pytest

from test_auditoria import entorn  # noqa: F401
from nucli import baixar, opcions
from nucli.text import es_transicio, remix_de


def _op(nom, mp3, **k):
    p = os.path.join(opcions.dir_opcions(), nom)
    shutil.copy(mp3, p)
    return dict({"path": p, "nom_original": nom, "cerca": "x", "khz": 20.0}, **k)


def test_cada_opcio_porta_durada_kbps_mida_i_format(entorn, mp3_bo, tmp_path):  # noqa: F811
    meva = str(tmp_path / "Mystic - Ritmo de la Noche.mp3")
    shutil.copy(mp3_bo, meva)
    ops = [_op("Mystic - Ritmo de la noche (David Van Bylen Redrum).mp3", mp3_bo, millor=True),
           _op("Mystic - Ritmo de la noche (Extended mix).mp3", mp3_bo, millor=True)]
    opcions.registra("m:1", "millor", {"path": meva, "nom": "Mystic - Ritmo de la Noche", "artista": "Mystic",
                                       "titol": "Ritmo de la Noche", "khz": 18.2}, ops)
    g = opcions.per_triar(dades=True)[0]
    for x in g["opcions"]:
        assert x["durada"] > 0 and x["br"] > 0 and x["mb"] > 0 and x["format"] == "mp3"
    assert g["objectiu"]["dur"] > 0 and g["objectiu"]["br"] > 0 and g["objectiu"]["mb"] > 0
    # un "Redrum" d'un altre es un remix: no es "millor que la teva" ni surt el primer
    ext, red = g["opcions"]
    assert "Extended" in ext["nom_original"] and ext["millor"] and not ext.get("altra")
    assert red["altra"] and not red["millor"]


def test_les_que_ja_esperaven_tambe(entorn, mp3_bo):  # noqa: F811
    """Les opcions desades abans no porten la mida ni els kbps: es completen en ensenyar-les."""
    from nucli import config
    x = _op("Klangphonics - Find It.mp3", mp3_bo)
    config.escriu_json(opcions._ruta(), [{"grup": "b:x", "tipus": "baixar", "objectiu": {"title": "Find It", "artists": ["Klangphonics"]},
                                          "opcio": x, "quan": 1}])
    o = opcions.per_triar(dades=True)[0]["opcions"][0]
    assert o["br"] > 0 and o["mb"] > 0 and o["durada"] > 0


def test_redrum_es_un_remix_pero_no_quan_es_el_titol():
    assert "bylen" in remix_de("Mystic - Ritmo de la noche (David Van Bylen Redrum).mp3", "Ritmo de la noche")
    assert remix_de("21 Savage - redrum.mp3", "redrum") is None
    assert remix_de("21 Savage - Redrum (Clean).mp3", "redrum") is None


@pytest.mark.parametrize("nom, es", [
    ("Omega - Si Te Vas (JPTheDJ Salsa To Mambo Transition 95-125) (Clean Extended).mp3", True),
    ("X - Y (128 to 100 BPM Transition).mp3", True), ("X - Y (Transición 95 a 128).mp3", True),
    ("Transitions 23 ABR\\Omega - Si Te Vas (Clean) 125.mp3", False), ("John Coltrane - Transition.mp3", False),
    ("X - Y (Transition 125).mp3", False), ("DJ Pack Transition 2023-24\\X - Y.mp3", False)])
def test_reconeix_una_transicio(nom, es):
    assert es_transicio(nom) is es


def test_una_transicio_no_passa_per_la_canco(entorn, tmp_path, mp3_bo):  # noqa: F811
    """Report del 27/12/2026 (18:47): la "Transition 95-125" de "Si Te Vas" passava per l'original."""
    nom = "Omega - Si Te Vas (Salsa To Mambo Transition 95-125).mp3"
    dolenta, bona = str(tmp_path / nom), str(tmp_path / "Omega - Si Te Vas.mp3")
    shutil.copy(mp3_bo, dolenta)
    shutil.copy(mp3_bo, bona)
    t = {"title": "Si Te Vas", "artists": ["Omega"], "dur": baixar._durada(bona)}
    assert "transicio" in baixar.revisa_versio(dolenta, t)[0]
    assert "transicio" in baixar.revisa_versio(bona, t, "usuari\\" + nom)[0]        # nomes ho diu el nom de Soulseek
    assert baixar.revisa_versio(bona, t) == ("", "")
    assert baixar.revisa_versio(dolenta, dict(t, title="Si Te Vas (Transition 95-125)"))[0] == ""      # si es la que demanes, si
    ops = [_op(nom, mp3_bo, millor=True), _op("Omega - Si Te Vas (Clean).mp3", mp3_bo, millor=True)]
    opcions._completa("millor", {"path": bona, "nom": "Omega - Si Te Vas.mp3", "titol": "Si Te Vas"}, ops)
    assert ops[0]["altra"] and not ops[0]["millor"] and ops[1]["millor"] and not ops[1].get("altra")
