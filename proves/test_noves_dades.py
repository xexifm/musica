# -*- coding: utf-8 -*-
"""Revisar les noves: les que ja tens amb un altre nom i les dades que falten (demanat per l'usuari, 27/12/2026)."""
import io
import os

import pytest
from mutagen.id3 import ID3

from nucli import biblioteca, config, dades, duplicats, empremta, etiquetar, etiquetes, noves, sistema
from nucli.feines import Feina
from test_duplicats import canco


def F():
    return Feina("noves", "Noves")


@pytest.fixture
def col(tmp_path, monkeypatch):
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}, "moure": {"qualitat_ok": False},
                       "rekordbox": {"activa": False}})
    k = config.carpetes()
    os.makedirs(k["coleccio"])
    os.makedirs(k["noves"])
    fora = tmp_path / "paperera"
    fora.mkdir()
    monkeypatch.setattr(sistema, "a_la_paperera", lambda p: os.replace(p, str(fora / os.path.basename(p))))
    monkeypatch.setattr(etiquetar, "_spotify_si_pot", lambda *a: None)
    monkeypatch.setattr(noves, "_calcula", lambda *a: None)
    noves._MIRADES.clear()
    return dict(k, paperera=str(fora))


def revisa():
    r = noves.revisa(F())
    return r, {x["nom"]: x for x in r["files"]}


def jpg(color=(200, 30, 30), mida=640):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (mida, mida), color).save(b, "JPEG")
    return b.getvalue()


# ------------------------------------------------------------------ ja la tens
def test_avisa_de_les_que_ja_tens(col, monkeypatch):
    c, n = col["coleccio"], col["noves"]
    canco(c + "/Chimo Bayo - Asi Me Gusta.mp3", 1, "Asi Me Gusta", "Chimo Bayo", ("-b:a", "128k"))
    canco(c + "/U2 - One.mp3", 5, "One", "U2")
    canco(c + "/Altra - Cosa.mp3", 8, "Cosa", "Altra")
    canco(n + "/Chimo Bayo - Así Me Gusta A Mi.mp3", 1, "Así Me Gusta A Mi", "Chimo Bayo", ("-b:a", "320k"))
    canco(n + "/Metallica - One.mp3", 6, "One", "Metallica")
    canco(n + "/Nova - Nova.mp3", 7, "Nova", "Nova")
    escoltades = []
    de_debo = empremta.calcula
    monkeypatch.setattr(empremta, "calcula", lambda p: (escoltades.append(os.path.basename(p)), de_debo(p))[1])
    _r, per = revisa()
    d = per["Chimo Bayo - Así Me Gusta A Mi.mp3"]["dup"]
    assert len(d) == 1 and d[0]["segur"] and d[0]["a_coleccio"] and d[0]["nom"] == "Chimo Bayo - Asi Me Gusta.mp3"
    assert "dup" not in per["Metallica - One.mp3"] and "dup" not in per["Nova - Nova.mp3"]
    # no s'escolta tota la col.leccio: nomes les noves i les que s'hi assemblen pel nom
    assert "Altra - Cosa.mp3" not in escoltades and "Chimo Bayo - Asi Me Gusta.mp3" in escoltades


def test_una_copia_de_la_festa_no_compta(col):
    festa = os.path.join(col["coleccio"], "Festa", "2026-11-28")
    os.makedirs(festa)
    canco(festa + "/Fisher - Losing It.mp3", 1, "Losing It", "Fisher")
    canco(col["noves"] + "/Fisher - Losing It.mp3", 1, "Losing It", "Fisher")
    _r, per = revisa()
    assert "dup" not in per["Fisher - Losing It.mp3"]


def test_dues_noves_iguals_i_no_es_la_mateixa(col):
    n = col["noves"]
    a = canco(n + "/A - Una.mp3", 1, "Una", "A")
    b = canco(n + "/A - Una (bis).mp3", 1, "Una bis", "A")
    _r, per = revisa()
    assert per["A - Una.mp3"]["dup"][0]["path"] == b and per["A - Una (bis).mp3"]["dup"][0]["path"] == a
    duplicats.descarta([a, b])
    _r, per = revisa()
    assert not any("dup" in x for x in per.values())


def test_quedar_me_la_nova(col):
    """Va al lloc de la que tenia (el rekordbox la segueix trobant), amb les meves etiquetes."""
    vella = canco(col["coleccio"] + "/A - Una.mp3", 1, "Una", "A", genere="House", energia="+4")
    nova = canco(col["noves"] + "/A - Una Mes.mp3", 1, "Una Mes", "A", ("-b:a", "320k"), genere="Pop", any="1998")
    etiquetes.aplica(nova, nova_caratula=jpg())
    biblioteca.desa_sid(vella, "sid1")
    mida = os.path.getsize(vella)
    r = noves.resol_dup(F(), nova, vella)
    assert r["path"] == vella and r["a_coleccio"] and not os.path.exists(nova) and os.path.getsize(vella) > mida
    t = ID3(vella)
    assert (str(t["TIT2"]), str(t["TCON"]), str(t["TALB"]), str(t["TDRC"])) == ("Una", "House", "+4", "1998")
    assert t.getall("APIC") and biblioteca.sid_de(vella) == "sid1"
    assert os.listdir(col["paperera"]) == ["A - Una.mp3"]


def test_quedar_me_la_que_ja_tenia(col):
    vella = canco(col["coleccio"] + "/A - Una.mp3", 1, "Una", "A", genere="House")
    nova = canco(col["noves"] + "/A - Una Mes.mp3", 1, "Una Mes", "A", genere="Pop", energia="+3")
    noves.resol_dup(F(), vella, nova)
    t = ID3(vella)
    assert not os.path.exists(nova) and str(t["TCON"]) == "House" and str(t["TALB"]) == "+3"
    with pytest.raises(RuntimeError, match="ja no hi és"):
        noves.resol_dup(F(), nova, vella)
    assert os.path.exists(vella)


# ------------------------------------------------------------------ les dades que falten
CAND = {"title": "Losing It", "artists": ["Fisher"], "year": "2018", "dur": 30, "cover": "http://x/c.jpg", "album": "Losing It"}


def test_dades_que_falten(col, monkeypatch):
    n = col["noves"]
    a = canco(n + "/Fisher - Losing It.mp3", 1)                                          # sense cap etiqueta
    canco(n + "/Ple - Tot.mp3", 2, "Tot", "Ple", any="2001")
    etiquetes.aplica(n + "/Ple - Tot.mp3", nova_caratula=jpg())
    cerques = []

    def candidats(sp, art, tit, **k):
        cerques.append((art, tit))
        return {"iTunes": [dict(CAND)]}
    monkeypatch.setattr(dades, "candidats", candidats)
    monkeypatch.setattr(dades, "baixa_caratula", lambda u: jpg())
    r, per = revisa()
    d = per["Fisher - Losing It.mp3"]["p_dades"]
    assert d["titol"]["proposat"] == "Losing It" and d["artista"]["proposat"] == "Fisher"
    assert d["any"]["proposat"] == "2018" and d["any"]["punts"] >= 7.5 and d["caratula"]["proposat"]["src"]
    assert "p_dades" not in per["Ple - Tot.mp3"] and cerques == [("Fisher", "Losing It")]
    assert not ID3_te(a)                                                                 # res escrit sense dir-ho (regla 4)
    # tornar a llegir no torna a preguntar
    _r, per2 = revisa()
    assert len(cerques) == 1 and per2["Fisher - Losing It.mp3"]["p_dades"] == d
    # l'usuari corregeix el titol, accepta l'any i la caratula, i posa genere i energia: es mou amb el nom bo
    res = noves.aplica(F(), [{"path": a, "titol": "Losing It (Extended)", "artista": "Fisher", "any": "2018",
                              "caratula": d["caratula"]["id"], "genere": "House", "energia": "+4", "moure": True}])
    desti = os.path.join(col["coleccio"], "Fisher - Losing It (Extended).mp3")
    assert res["dades"] == 1 and res["moguts"] == 1 and not res["errors"] and os.path.isfile(desti)
    t = ID3(desti)
    assert (str(t["TIT2"]), str(t["TPE1"]), str(t["TDRC"]), str(t["TCON"]), str(t["TALB"])) == (
        "Losing It (Extended)", "Fisher", "2018", "House", "+4")
    assert t.getall("APIC") and etiquetes.info_backup()                                  # i es pot desfer


def ID3_te(p):
    try:
        return bool(ID3(p).getall("TIT2"))
    except Exception:
        return False


def test_nomes_l_any_no_toca_la_resta(col, monkeypatch):
    p = canco(col["noves"] + "/X - Y.mp3", 1, "Y", "X", genere="House", energia="+2")
    res = noves.aplica(F(), [{"path": p, "any": "1999"}])
    t = ID3(p)
    assert res["dades"] == 1 and res["moguts"] == 0 and str(t["TDRC"]) == "1999" and str(t["TIT2"]) == "Y"
    assert str(t["TCON"]) == "House" and str(t["TALB"]) == "+2"


def test_un_flac_tambe(col):
    p = canco(col["noves"] + "/X - Y.flac", 1, args=())
    _r, per = revisa()
    assert per["X - Y.flac"]["p_dades"]["titol"]["proposat"] == "Y"
    res = noves.aplica(F(), [{"path": p, "titol": "Y", "artista": "X", "any": "1999"}])
    assert res["dades"] == 1 and (biblioteca.info(p)["t"], biblioteca.info(p)["a"], biblioteca.info(p)["y"]) == ("Y", "X", "1999")


def test_sense_internet_la_pantalla_serveix_igual(col, monkeypatch):
    for i in range(6):
        canco(col["noves"] + "/X - Y%d.mp3" % i, i, "Y%d" % i, "X", segons=8)
    r, per = revisa()                    # conftest: cap font contesta
    assert len(per) == 6 and r["avisos"]
    assert not noves._MIRADES            # i es tornara a provar


def test_moltes_sense_dades_es_van_fent(col, monkeypatch):
    monkeypatch.setattr(noves, "MAX_DADES", 2)
    for i in range(3):
        canco(col["noves"] + "/X - Y%d.mp3" % i, i, "Y%d" % i, "X", segons=8)
    vistes = []
    monkeypatch.setattr(dades, "candidats", lambda sp, a, t, **k: vistes.append(t) or {})
    monkeypatch.setattr(dades, "cerca_musicbrainz", lambda *a: None)
    r, _per = revisa()
    assert len(vistes) == 2 and r["avisos"]
    r, _per = revisa()                   # la tercera no queda tapada per les dues que no s'han trobat
    assert len(vistes) == 3 and not [a for a in r["avisos"] if "Falten dades" in a]
