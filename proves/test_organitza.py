# -*- coding: utf-8 -*-
"""Reorganitzar carpetes, Moure a la col.leccio i rekordbox.xml."""
import os
import shutil
import xml.etree.ElementTree as ET

from nucli import biblioteca, config, etiquetes, organitza
from nucli.feines import Feina


def _mp3(path, mp3_bo, art, tit, energia="", genere="", any_="2001"):
    from mutagen.id3 import ID3, TALB, TCON
    os.makedirs(os.path.dirname(path), exist_ok=True)
    shutil.copy(mp3_bo, path)
    etiquetes.escriu_nova(path, art, tit, any_, None)
    if energia or genere:
        t = ID3(path)
        if energia:
            t.add(TALB(encoding=3, text=energia))
        if genere:
            t.add(TCON(encoding=3, text=genere))
        t.save(path)
    return path


def test_reorganitza_estructura_antiga(tmp_path, mp3_bo):
    base = tmp_path / "MUSICA"
    _mp3(str(base / "MUSICA" / "a.mp3"), mp3_bo, "A", "Una")
    _mp3(str(base / "_NOU" / "b.mp3"), mp3_bo, "B", "Dues")
    _mp3(str(base / "_NOU" / "REMIXOS" / "c.mp3"), mp3_bo, "REMIX C", "Tres")
    _mp3(str(base / "_NOU" / "_rebutjats" / "d.mp3"), mp3_bo, "D", "Quatre")
    _mp3(str(base / "_MILLORS" / "e.mp3"), mp3_bo, "E", "Cinc")
    (base / "_sistema").mkdir()
    (base / "_sistema" / "musica.py").write_text("x")
    (base / "! MUSICA.bat").write_text("x")
    config.actualitza({"versio_config": 1, "carpetes": {"musica": str(base / "MUSICA")}})
    config.escriu_json(config.ruta_config(), {"carpetes": {"musica": str(base / "MUSICA")}})
    assert config.carrega()["estructura_antiga"]
    biblioteca.escaneja([str(base)])
    biblioteca.desa_khz(str(base / "MUSICA" / "a.mp3"), 20.5)
    p = organitza.pla()
    ids = [m["id"] for m in p["moviments"]]
    assert ids[:2] == ["remixos", "rebutjats"] and "coleccio" in ids and "noves" in ids
    assert "antic:_sistema" in ids and "antic:! MUSICA.bat" in ids
    r = organitza.reorganitza(Feina("r", "prova"), ids)
    assert r["fets"] == len(ids)
    k = config.carpetes()
    assert os.path.isfile(os.path.join(k["coleccio"], "a.mp3"))
    assert os.path.isfile(os.path.join(k["noves"], "b.mp3"))
    assert os.path.isfile(os.path.join(k["remixos"], "c.mp3"))
    assert os.path.isfile(os.path.join(k["noves"], "e.mp3"))       # les millors versions, a revisar
    assert not (base / "_MILLORS").exists()
    # les rebutjades, a la paperera (fora de Windows: <dades>/paperera)
    assert os.path.isfile(os.path.join(config.carpeta_dades(), "paperera", "_rebutjats", "d.mp3"))
    assert os.path.isfile(str(base / organitza.ANTIC / "_sistema" / "musica.py"))
    assert not (base / "_NOU").exists() and not (base / "MUSICA").exists()
    c = config.carrega()
    assert not c["estructura_antiga"] and c["carpetes"]["coleccio"] == ""
    assert k["coleccio"] == str(base / "2 M\u00fasica")
    # la memoria segueix els fitxers (no es perden els kHz mesurats)
    assert biblioteca.khz_de(os.path.join(k["coleccio"], "a.mp3")) == 20.5
    assert organitza.pla()["moviments"] == []


def test_moure_i_rekordbox(tmp_path, mp3_bo):
    config.actualitza({"carpetes": {"base": str(tmp_path / "M")}})
    organitza.crea_estructura()
    k = config.carpetes()
    llesta = _mp3(os.path.join(k["noves"], "Llesta.mp3"), mp3_bo, "Art", "Llesta", "+3", "House", "2019")
    falta = _mp3(os.path.join(k["noves"], "Falta.mp3"), mp3_bo, "Art", "Falta")
    r = organitza.per_moure(Feina("m", "prova"))
    per = {f["nom"]: f for f in r["files"]}
    assert per["Llesta.mp3"]["falta"] == [] and set(per["Falta.mp3"]["falta"]) == {"energia", "genere"}
    assert per["Llesta.mp3"]["khz"] >= 19
    # editar a la taula
    d = organitza.desa_etiquetes([{"path": falta, "energia": "2", "genere": "Pop"}])
    assert d["files"][0]["energia"] == "+2" and d["files"][0]["falta"] == []
    m = organitza.mou(Feina("m", "prova"), [llesta, falta])
    assert m["moguts"] == 2 and os.path.isfile(os.path.join(k["coleccio"], "Llesta.mp3"))
    xml = m["rekordbox"]
    assert xml == os.path.join(k["base"], "rekordbox.xml")
    arrel = ET.parse(xml).getroot()
    tracks = arrel.find("COLLECTION").findall("TRACK")
    assert len(tracks) == 2 and {t.get("Genre") for t in tracks} == {"House", "Pop"}
    loc = [t.get("Location") for t in tracks if t.get("Name") == "Llesta"][0]
    assert loc.startswith("file://localhost/") and "2%20M%C3%BAsica/Llesta.mp3" in loc
    noms = [n.get("Name") for n in arrel.iter("NODE")]
    assert "Per genere" in noms and "+3" in noms and "House" in noms
    # la Biblioteca ensenya tambe les de la col.leccio
    r = organitza.per_moure(Feina("m", "prova"))
    assert {f["lloc"] for f in r["files"]} == {"coleccio"} and len(r["files"]) == 2


def test_passa_de_3_colleccio_a_2_musica(tmp_path, mp3_bo):
    base = tmp_path / "M"
    vella = base / "3 Col\u00b7lecci\u00f3"
    _mp3(str(vella / "a.mp3"), mp3_bo, "A", "Una", "+1", "House")
    _mp3(str(base / "2 Per revisar" / "Millors versions" / "b.mp3"), mp3_bo, "B", "Dues")
    _mp3(str(base / "2 Per revisar" / "Rebutjades" / "c.mp3"), mp3_bo, "C", "Tres")
    config.escriu_json(config.ruta_config(), {"versio_config": 2, "carpetes": {"base": str(base)}})
    assert config.carpetes()["coleccio"] == str(vella)
    p = organitza.pla()
    assert {m["id"] for m in p["moviments"]} == {"coleccio", "millors", "rebutjats"} and p["rekordbox"]
    organitza.reorganitza(Feina("r", "prova"), [m["id"] for m in p["moviments"]])
    k = config.carpetes()
    assert k["coleccio"] == str(base / "2 M\u00fasica")
    assert os.path.isfile(os.path.join(k["coleccio"], "a.mp3")) and os.path.isfile(os.path.join(k["noves"], "b.mp3"))
    assert not vella.exists() and not (base / "2 Per revisar").exists()
    assert not config.carrega()["estructura_antiga"] and organitza.pla()["moviments"] == []
    assert "2%20M%C3%BAsica/a.mp3" in open(str(base / "rekordbox.xml"), encoding="utf-8").read()


def test_location_windows():
    assert organitza.location(r"C:\Users\jo\Música\a b.mp3").endswith("/a%20b.mp3") or os.name != "nt"


def test_moure_no_mou_les_que_ja_son_a_la_colleccio_i_arregla_els_2(tmp_path, mp3_bo):
    """Ronda 4: la pantalla vella (de la memoria cau) va enviar a MOURE cancons que ja
       eren a la col.leccio i les va deixar amb "(2)" i "(2) (2)" al nom."""
    config.actualitza({"carpetes": {"base": str(tmp_path / "M")}})
    organitza.crea_estructura()
    k = config.carpetes()
    a = _mp3(os.path.join(k["coleccio"], "A - Una.mp3"), mp3_bo, "A", "Una")
    m = organitza.mou(Feina("m", "prova"), [a])
    assert m["moguts"] == 0 and os.listdir(k["coleccio"]) == ["A - Una.mp3"]
    # la mateixa canco a 1 Noves: no fa "(2)", es queda una sola copia
    b = _mp3(os.path.join(k["noves"], "A - Una.mp3"), mp3_bo, "A", "Una")
    organitza.mou(Feina("m", "prova"), [b])
    assert os.listdir(k["coleccio"]) == ["A - Una.mp3"] and not os.path.exists(b)
    # els noms que van quedar amb (2): tornen al de sempre
    os.rename(a, os.path.join(k["coleccio"], "A - Una (2) (2).mp3"))
    _mp3(os.path.join(k["coleccio"], "B - Dues (2).mp3"), mp3_bo, "B", "Dues")
    _mp3(os.path.join(k["coleccio"], "B - Dues.mp3"), mp3_bo, "B", "Dues")
    r = organitza.per_moure(Feina("m", "prova"))
    assert sorted(os.path.basename(x["path"]) for x in r["repetits"]) == ["A - Una (2) (2).mp3", "B - Dues (2).mp3"]
    n = organitza.neteja_noms(Feina("n", "prova"), [x["path"] for x in r["repetits"]])
    assert n["fets"] == ["A - Una.mp3"] and len(n["paperera"]) == 1
    assert sorted(os.listdir(k["coleccio"])) == ["A - Una.mp3", "B - Dues.mp3"]
    assert organitza.per_moure(Feina("m", "prova"))["repetits"] == []


def test_noves_i_colleccio_la_mateixa_carpeta(tmp_path):
    import pytest
    config.actualitza({"carpetes": {"base": str(tmp_path / "M"), "noves": str(tmp_path / "X"), "coleccio": str(tmp_path / "X")}})
    with pytest.raises(RuntimeError, match="mateixa"):
        organitza.per_moure(Feina("m", "prova"))


def test_tauler_grups_i_llistat(tmp_path, mp3_bo):
    from nucli import biblioteca
    config.actualitza({"carpetes": {"base": str(tmp_path / "M")}})
    organitza.crea_estructura()
    k = config.carpetes()
    _mp3(os.path.join(k["coleccio"], "a.mp3"), mp3_bo, "A", "Una", "+3", "House", "1998")
    _mp3(os.path.join(k["coleccio"], "b.mp3"), mp3_bo, "B", "Dues", "", "House", "2005")
    _mp3(os.path.join(k["noves"], "c.mp3"), mp3_bo, "C", "Tres")
    t = biblioteca.estadistiques()
    assert dict(t["col"]["generes"])["House"] == 2 and dict(t["col"]["energies"])["(sense energia)"] == 1
    assert dict(t["col"]["decades"]) == {"1990s": 1, "2000s": 1} and t["col"]["sense_energia"] == 1
    assert dict(t["falten"])["energia"] == 1
    ll = biblioteca.cancons_grup("coleccio", "decada", "1990s")
    assert [x["titol"] for x in ll] == ["Una"] and ll[0]["energia"] == "+3"
    assert [x["titol"] for x in biblioteca.cancons_grup("noves", "genere", "(sense genere)")] == ["Tres"]


def test_duplicats_entre_carpetes(tmp_path, mp3_bo):
    from nucli import accions
    config.actualitza({"carpetes": {"base": str(tmp_path / "M")}})
    organitza.crea_estructura()
    k = config.carpetes()
    _mp3(os.path.join(k["coleccio"], "A - Una.mp3"), mp3_bo, "A", "Una")
    _mp3(os.path.join(k["noves"], "A - Una.mp3"), mp3_bo, "A", "Una")
    assert accions.duplicats_proposa(Feina("d", "p"), "coleccio")["grups"] == []
    r = accions.duplicats_proposa(Feina("d", "p"), ["coleccio", "noves", "remixos"])
    g = r["grups"][0]["fitxers"]
    assert len(r["grups"]) == 1 and len(g) == 2
    assert g[0]["carpeta"] == "2 Música"          # si empaten, es queda la de la col.leccio
