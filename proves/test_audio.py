# -*- coding: utf-8 -*-
"""Etiquetes, biblioteca i espectre amb mp3 de debo (fets amb ffmpeg)."""
import os
import shutil

from nucli import biblioteca, config, espectre, etiquetes


def test_espectre_distingeix_fakes(mp3_bo, mp3_tallat):
    assert espectre.disponible()
    bo, tallat = espectre.talla_khz(mp3_bo), espectre.talla_khz(mp3_tallat)
    assert bo >= 19, bo
    assert tallat < 17, tallat


def test_etiquetes_noves_i_biblioteca(tmp_path, mp3_bo):
    config.actualitza({"carpetes": {"base": str(tmp_path / "BASE")}})
    col = config.carpetes()["coleccio"]
    os.makedirs(col)
    p = os.path.join(col, "x.mp3")
    shutil.copy(mp3_bo, p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "2018", None)
    e = biblioteca.info(p)
    assert (e["a"], e["t"], e["y"], e["al"], e["g"], e["c"]) == ("Fisher", "Losing It", "2018", "", "", False)
    assert e["br"] >= 300
    idx = biblioteca.index_actual()
    assert idx.te(["FISHER"], "Losing It (Radio Edit)")
    assert not idx.te(["Altre"], "Una altra")


def test_aplicar_i_desfer(tmp_path, mp3_bo):
    from mutagen.id3 import ID3, COMM, TALB, TCON
    p = str(tmp_path / "y.mp3")
    shutil.copy(mp3_bo, p)
    etiquetes.escriu_nova(p, "A", "B", "", None)
    t = ID3(p)
    t.add(TALB(encoding=3, text="+3"))
    t.add(TCON(encoding=3, text="Tech House"))
    t.add(COMM(encoding=3, lang="eng", desc="", text="brossa"))
    t.save(p, v2_version=3)
    assert etiquetes.brossa(p) == ["COMM"]
    guarda = etiquetes.copia_tag(p)
    etiquetes.aplica(p, nou_any="1999", treu_brossa=True)
    t = ID3(p)
    assert str(t["TDRC"].text[0]) == "1999" and "TALB" in t and "TCON" in t and not t.getall("COMM")
    etiquetes.desa_backup([{"path": p, "canvis": ["any", "brossa"], "tag": guarda}])
    t.delall("TCON")
    t.add(TCON(encoding=3, text="House"))          # el genere que hi poses despres no s'ha de perdre
    t.save(p, v2_version=3)

    class F:
        def say(self, *a):
            pass
    etiquetes.desfes(F())
    t = ID3(p)
    assert str(t.getall("COMM")[0].text[0]) == "brossa" and "TDRC" not in t
    assert t["TCON"].text == ["House"] and t["TALB"].text == ["+3"]
    assert etiquetes.info_backup() is None


def test_estadistiques(tmp_path, mp3_bo):
    from mutagen.id3 import ID3, TALB, TCON
    config.actualitza({"carpetes": {"base": str(tmp_path / "BASE")}})
    k = config.carpetes()
    for carpeta, nom, en, gen in (("coleccio", "a.mp3", "+2", "Pop"), ("noves", "b.mp3", "", ""),
                                  ("noves", "c.mp3", "+4", "Techno")):
        os.makedirs(k[carpeta], exist_ok=True)
        p = os.path.join(k[carpeta], nom)
        shutil.copy(mp3_bo, p)
        etiquetes.escriu_nova(p, "Art", nom, "2001", None)
        if en:
            t = ID3(p)
            t.add(TALB(encoding=3, text=en))
            t.add(TCON(encoding=3, text=gen))
            t.save(p)
    s = biblioteca.estadistiques()
    assert s["col"]["total"] == 1 and s["nou"]["total"] == 2
    assert s["n_pendents"] == 1 and s["n_llestes"] == 1
    assert dict(s["col"]["energies"])["+2"] == 1


def test_espectrograma(mp3_tallat):
    import io
    from PIL import Image
    img, tall, durada = espectre.espectrograma(mp3_tallat, min_khz=19)
    assert img[:2] == b"\xff\xd8" and tall < 17 and 7 < durada < 9
    im = Image.open(io.BytesIO(img))
    assert im.size == (1600, 1024)
    # per sobre del tall (fila de 18 kHz) ha de ser fosc; per sota (5 kHz), clar
    fila = lambda khz: int((1 - khz / 22.05) * 1024)   # noqa: E731
    clar = lambda y: sum(im.getpixel((800, y)))           # noqa: E731
    assert clar(fila(18)) < 150 < clar(fila(5))


def test_reproductor_serveix_amb_rang(mp3_bo):
    import urllib.request
    from nucli import reproductor
    url = reproductor.url_de(mp3_bo)
    assert url.startswith("http://127.0.0.1:")
    req = urllib.request.Request(url, headers={"Range": "bytes=10-19"})
    with urllib.request.urlopen(req) as r:
        assert r.status == 206 and r.read() == open(mp3_bo, "rb").read()[10:20]
        assert r.headers["Content-Type"] == "audio/mpeg"
    # nomes els fitxers registrats
    import urllib.error
    try:
        urllib.request.urlopen(url.rsplit("/a/", 1)[0] + "/a/inventat/x.mp3")
        assert False
    except urllib.error.HTTPError as e:
        assert e.code == 404
