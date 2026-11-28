# -*- coding: utf-8 -*-
"""Etiquetes, biblioteca i espectre amb mp3 de debo (fets amb ffmpeg)."""
import shutil

from nucli import biblioteca, config, espectre, etiquetes


def test_espectre_distingeix_fakes(mp3_bo, mp3_tallat):
    assert espectre.disponible()
    bo, tallat = espectre.talla_khz(mp3_bo), espectre.talla_khz(mp3_tallat)
    assert bo >= 19, bo
    assert tallat < 17, tallat


def test_etiquetes_noves_i_biblioteca(tmp_path, mp3_bo):
    col = tmp_path / "BASE" / "MUSICA"
    col.mkdir(parents=True)
    p = str(col / "x.mp3")
    shutil.copy(mp3_bo, p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "2018", None)
    config.actualitza({"carpetes": {"musica": str(col)}})
    e = biblioteca.info(p)
    assert (e["a"], e["t"], e["y"], e["al"], e["g"]) == ("Fisher", "Losing It", "2018", "", "")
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
    guarda = etiquetes.copia_frames(p)
    etiquetes.aplica(p, nou_any="1999", treu_brossa=True)
    t = ID3(p)
    assert str(t["TDRC"].text[0]) == "1999" and "TALB" in t and "TCON" in t and not t.getall("COMM")
    etiquetes.desa_backup([{"path": p, "frames": guarda}])

    class F:
        def say(self, *a):
            pass
    etiquetes.desfes(F())
    assert ID3(p).getall("COMM")


def test_estadistiques(tmp_path, mp3_bo):
    from mutagen.id3 import ID3, TALB, TCON
    base = tmp_path / "BASE"
    for carpeta, nom, en, gen in (("MUSICA", "a.mp3", "+2", "Pop"), ("_NOU", "b.mp3", "", ""),
                                  ("_NOU", "c.mp3", "+4", "Techno")):
        d = base / carpeta
        d.mkdir(parents=True, exist_ok=True)
        p = str(d / nom)
        shutil.copy(mp3_bo, p)
        etiquetes.escriu_nova(p, "Art", nom, "2001", None)
        if en:
            t = ID3(p)
            t.add(TALB(encoding=3, text=en))
            t.add(TCON(encoding=3, text=gen))
            t.save(p)
    config.actualitza({"carpetes": {"musica": str(base / "MUSICA")}})
    s = biblioteca.estadistiques()
    assert s["col"]["total"] == 1 and s["nou"]["total"] == 2
    assert s["n_pendents"] == 1 and s["n_llestes"] == 1
    assert dict(s["col"]["energies"])["+2"] == 1
