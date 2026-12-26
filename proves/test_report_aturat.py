# -*- coding: utf-8 -*-
"""Una feina aturada a mig cami SEMPRE deixa report (l'usuari, 26/12: va aturar la
   proposta de generes i no en va sortir cap). I es pot treure el report d'una que corre."""
import os
import shutil
import time

from nucli import classifica, config, etiquetes, feines


def _espera(cond, s=20):
    fi = time.time() + s
    while time.time() < fi and not cond():
        time.sleep(0.1)
    return cond()


def test_proposa_generes_aturada_deixa_report(tmp_path, monkeypatch, mp3_bo):
    base = tmp_path / "BASE" / "2 Música"
    os.makedirs(str(base))
    for i in range(10):
        p = str(base / ("A%d.mp3" % i))
        shutil.copy(mp3_bo, p)
        etiquetes.escriu_nova(p, "Artista%d" % i, "T", "2020", None)
    config.actualitza({"carpetes": {"base": str(tmp_path / "BASE")}})

    def lent(*a):
        time.sleep(2)
        return {"techno": 2}
    for k in ("spotify", "musicbrainz", "lastfm", "deezer", "deezer_artista"):
        monkeypatch.setitem(classifica.FONTS, k, lent)
    g = feines.Gestor()
    f = g.comenca("generes_proposa", "Proposant la teva llista de gèneres",
                  classifica.proposa_generes, ["coleccio"], exclusiva=False)
    assert _espera(lambda: f.fet >= 1)
    # el report d'una feina que corre (boto d'Activitat)
    p = feines.report_ara(f)
    assert os.path.isfile(p) and "en marxa" in open(p, encoding="utf-8").read()
    f.aturar()
    assert _espera(lambda: f.estat == "aturada"), f.estat
    assert f.report and os.path.isfile(f.report) and f.report != p
    assert "aturad" in os.path.basename(f.report) and "GENERES PROPOSATS FINS ARA" in open(f.report, encoding="utf-8").read()


def test_aturar_no_espera_els_reintents(monkeypatch):
    """Les esperes de MusicBrainz (fins a 30 s) s'acaben de seguida si s'atura la feina."""
    f = feines.Feina("g", "prova")
    classifica._FEINA[0] = f
    try:
        f.aturar()
        t0 = time.time()
        try:
            classifica._dorm(30)
            assert False
        except feines.Aturada:
            pass
        assert time.time() - t0 < 1
    finally:
        classifica._FEINA[0] = None
