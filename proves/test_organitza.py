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
    assert os.path.isfile(os.path.join(k["rebutjats"], "d.mp3"))
    assert os.path.isfile(str(base / organitza.ANTIC / "_sistema" / "musica.py"))
    assert not (base / "_NOU").exists() and not (base / "MUSICA").exists()
    c = config.carrega()
    assert not c["estructura_antiga"] and c["carpetes"]["coleccio"] == ""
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
    assert loc.startswith("file://localhost/") and "Col%C2%B7lecci%C3%B3/Llesta.mp3" in loc
    noms = [n.get("Name") for n in arrel.iter("NODE")]
    assert "Per genere" in noms and "+3" in noms and "House" in noms


def test_location_windows():
    assert organitza.location(r"C:\Users\jo\Música\a b.mp3").endswith("/a%20b.mp3") or os.name != "nt"
