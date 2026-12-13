# -*- coding: utf-8 -*-
from nucli.text import clau_canco, keys_from, kt, netexja, puntua, punts_10, atoks, art_tit_de_nom, unic


def test_kt_treu_versions_i_accents():
    assert kt("Start Me Up - Remastered 2009") == kt("Start Me Up")
    assert kt("Despechá") == "despecha"
    assert kt("Tout Va Bien (Original Mix)") == "tout va bien"
    assert kt("The Weeknd") == "weeknd"


def test_keys_i_artistes():
    assert "losing it" in keys_from("Losing It - Radio Edit")
    assert atoks("Rosalía feat. J Balvin") == {"rosalia", "balvin"}


def test_clau_canco_estable():
    assert clau_canco(["Rosalía"], "Despechá") == clau_canco("ROSALIA", "Despecha (Remastered)")


def test_puntua_diferencia_gravacions():
    bo = puntua("Losing It", ["Fisher"], 247, "Losing It", "Fisher", 248)
    remix = puntua("Losing It - Chris Lake Remix", ["Fisher", "Chris Lake"], 330, "Losing It", "Fisher", 248)
    altre = puntua("Losing It", ["Altra Gent"], 247, "Losing It", "Fisher", 248)
    assert bo > 5 > remix
    assert altre == -99


def test_punts_sobre_10():
    """La mateixa escala 0-10 que Genere i energia: 10 = la mateixa gravacio segur."""
    bo = puntua("Losing It", ["Fisher"], 247, "Losing It", "Fisher", 248)
    assert punts_10(bo) == 10.0
    assert punts_10(puntua("Losing It", ["Fisher"], 0, "Losing It", "Fisher", 0)) == 7.1   # sense durada
    assert punts_10(-99) == 0.0 and punts_10(12, estricte=False) == 10.0


def test_noms_de_fitxer(tmp_path):
    assert netexja('AC/DC: "Back" in <Black>?') == "AC-DC Back in Black"
    p = tmp_path / "a.mp3"
    p.write_bytes(b"x")
    assert unic(str(p)).endswith("a (2).mp3")
    assert art_tit_de_nom("03 - Fisher - Losing It.mp3") == ("Fisher", "Losing It")
