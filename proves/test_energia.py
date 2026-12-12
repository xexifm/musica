# -*- coding: utf-8 -*-
"""Energia: escala +1..+5 i pas (una sola vegada) de les etiquetes +0..+4."""
import os

from mutagen.id3 import ID3

from nucli import biblioteca, config, energia
from nucli.feines import Feina

from test_organitza import _mp3


def _album(p):
    fr = ID3(p).get("TALB")
    return str(fr.text[0]) if fr else ""


def test_nova_energia():
    assert energia.nova_energia("+0") == "+1"
    assert energia.nova_energia("+4") == "+5"
    assert energia.nova_energia(" 3 ") == "+4"
    assert energia.nova_energia("+2 festa") == "+3 festa"
    assert energia.nova_energia("2019 Remixes") is None
    assert energia.nova_energia("3 Feet High") is None
    assert energia.nova_energia("+5") is None and energia.nova_energia("") is None


def test_config_nova_no_migra_i_la_vella_si():
    assert config.carrega()["energia_per_migrar"] is False
    config.escriu_json(config.ruta_config(), {"versio_config": 3, "carpetes": {"base": "X"}})
    c = config.carrega()
    assert c["versio_config"] == 4 and c["energia_per_migrar"] is True


def test_migra_escala_una_sola_vegada(tmp_path, mp3_bo):
    base = tmp_path / "BASE"
    a = _mp3(str(base / "2 Música" / "a.mp3"), mp3_bo, "A", "a", energia="+0")
    b = _mp3(str(base / "1 Noves" / "b.mp3"), mp3_bo, "B", "b", energia="+4")
    c = _mp3(str(base / "2 Música" / "c.mp3"), mp3_bo, "C", "c", energia="Disc 1")
    d = _mp3(str(base / "_alternatives" / "d.mp3"), mp3_bo, "D", "d", energia="+2")
    config.escriu_json(config.ruta_config(), {"versio_config": 3, "carpetes": {"base": str(base)}})
    biblioteca.desa_khz(a, 20.5)
    r = energia.migra_escala(Feina("migra_energia", "prova"))
    assert r["canviades"] == 2
    assert (_album(a), _album(b), _album(c), _album(d)) == ("+1", "+5", "Disc 1", "+2")
    assert ID3(a).version[:2] == (2, 3)
    assert biblioteca.khz_de(a) == 20.5               # la memoria dels kHz es conserva
    assert config.carrega()["energia_per_migrar"] is False
    # si es torna a engegar (p. ex. s'havia aturat a mitges), no torna a sumar
    r = energia.migra_escala(Feina("migra_energia", "prova"))
    assert r["canviades"] == 0 and _album(a) == "+1"
    assert os.path.isfile(config.ruta_dades("energia_migrada.json"))
