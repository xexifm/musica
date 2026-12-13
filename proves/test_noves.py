# -*- coding: utf-8 -*-
"""Revisar les noves: propostes preparades en acabar la baixada, aplicar i moure d'un cop."""
import os

from mutagen.id3 import ID3

from test_classifica import _mp3, to_greu  # noqa: F401  (fixture)
from nucli import classifica, config, noves
from nucli.feines import Feina


def test_revisa_i_aplica(tmp_path, monkeypatch, mp3_bo, to_greu):  # noqa: F811
    base = tmp_path / "BASE"
    col, nov = base / "2 Música", base / "1 Noves"
    for i in range(12):
        _mp3(str(col / ("fort%d.mp3" % i)), mp3_bo, "Fisher", "Fort %d" % i, "+5", "Tech House")
        _mp3(str(col / ("suau%d.mp3" % i)), to_greu, "Txarango", "Suau %d" % i, "+1", "Català")
    a = _mp3(str(nov / "a.mp3"), mp3_bo, "Fisher", "Nova", genere="Deep House")   # genere bo, sense energia
    b = _mp3(str(nov / "b.mp3"), to_greu, "Txarango", "Tranquil·la")             # sense res
    config.actualitza({"carpetes": {"base": str(base)}, "moure": {"qualitat_ok": False}, "classificacio": {"generes": [
        {"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]},
                                        {"nom": "Deep House", "families": ["deep_house"]}]},
        {"nom": "Català", "families": ["catala"]}]}})
    tags = {"Fisher": {"tech house": 3, "house": 1}, "Txarango": {"catalan": 2, "reggae": 1}}
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: tags.get(art, {}))
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    monkeypatch.setitem(classifica.FONTS, "deezer", lambda *a: {})

    # en acabar una baixada: les propostes queden preparades
    noves.precalcula(Feina("baixar", "prova"))
    assert len(config.llegeix_json(noves._ruta(), {})) == 2

    # en obrir la pantalla ja no cal tornar a escoltar res
    monkeypatch.setattr(classifica, "proposa", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ja hi era")))
    r = noves.revisa(Feina("noves", "prova"))
    per = {os.path.basename(x["path"]): x for x in r["files"]}
    assert set(per) == {"a.mp3", "b.mp3"} and r["te_llista"]
    assert "p_genere" not in per["a.mp3"]                      # el genere ja es de la llista: no es toca
    assert per["a.mp3"]["p_energia"]["proposat"] == "+5"
    assert per["b.mp3"]["p_genere"]["proposat"] == "Català" and per["b.mp3"]["p_energia"]["proposat"] == "+1"
    assert set(per["b.mp3"]["falta"]) == {"genere", "energia"}

    # aplicar i moure d'un cop (la que no queda llesta no es mou)
    res = noves.aplica(Feina("noves_aplica", "prova"), [
        {"path": a, "energia": "+5", "moure": True},
        {"path": b, "genere": "Català", "moure": True}])            # sense energia: no queda llesta
    assert res["escrites"] == 2 and res["moguts"] == 1
    assert [x["falta"] for x in res["no_moguts"]] == [["energia"]]
    assert os.path.isfile(str(col / "a.mp3")) and not os.path.exists(a)
    assert str(ID3(str(col / "a.mp3"))["TALB"]) == "+5" and str(ID3(b)["TCON"]) == "Català"
    assert res["rekordbox"] and os.path.isfile(res["rekordbox"])
