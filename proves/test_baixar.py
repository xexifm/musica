# -*- coding: utf-8 -*-
"""El circuit sencer de baixada amb un sockseek fals."""
import os
import sys

import pytest

from nucli import accions, config, dades
from nucli.feines import Feina

AQUI = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture
def entorn(tmp_path, monkeypatch, mp3_bo, mp3_tallat):
    if os.name == "nt":
        pytest.skip("el sockseek fals es un script (nomes Linux/Mac)")
    base = tmp_path / "BASE"
    base.mkdir()
    exe = str(tmp_path / "sockseek")
    with open(exe, "w") as fh:
        fh.write("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, os.path.join(AQUI, "fals_sockseek.py")))
    os.chmod(exe, 0o755)
    monkeypatch.setenv("FALS_BO", mp3_bo)
    monkeypatch.setenv("FALS_TALLAT", mp3_tallat)
    config.actualitza({"carpetes": {"base": str(base)},
                       "soulseek": {"usuari": "jo", "contrasenya": "secret", "sockseek": exe},
                       "fonts": {"soundcloud": False}})
    # sense Internet: l'any i la caratula "es troben" sols
    monkeypatch.setattr(dades, "busca_dades", lambda *a, **k: ("2020", None, "prova"))
    return base


def test_baixar_filtra_reintenta_i_etiqueta(entorn):
    from mutagen import File as MFile
    tracks = [{"title": "Losing It", "artists": ["Fisher"], "dur": 8, "llista": "DJ"},
              {"title": "Cancó fake", "artists": ["Pep"], "dur": 8, "llista": "DJ"},
              {"title": "Una notrobada", "artists": ["Ningu"], "dur": 8, "llista": "DJ"}]
    f = Feina("baixar", "prova")
    r = accions.baixar(f, tracks, {"soundcloud": False})
    noms = sorted(os.path.basename(t["path"]) for t in r["fets"])
    assert noms == ["Fisher - Losing It.mp3", "Pep - Cancó fake.mp3"], "\n".join(f.log)
    assert [t["title"] for t in r["fallats"]] == ["Una notrobada"]
    assert any("tallada" in x["motiu"] for x in r["rebutjats"])
    k = config.carpetes()
    a = MFile(os.path.join(k["noves"], "Fisher - Losing It.mp3"), easy=True)
    assert a["artist"] == ["Fisher"] and a["title"] == ["Losing It"] and a["date"] == ["2020"]
    assert not os.path.exists(os.path.join(k["noves"], "_tmp"))
    assert os.path.isdir(k["rebutjats"])
    assert all(t["khz"] >= 19 for t in r["fets"])
    assert f.report and os.path.isfile(f.report)
    # el .conf temporal amb la contrasenya s'ha esborrat
    assert not [x for x in os.listdir(config.ruta_dades("tmp", "x").rsplit(os.sep, 1)[0]) if x.endswith(".conf")]


def test_cerca_i_baixa_resultat(entorn):
    f = Feina("cerca", "prova")
    r = accions.cerca_soulseek(f, "fisher losing")
    assert r["resultats"][0]["usuari"] == "pep"


def test_compara_amb_llistes(entorn, monkeypatch):
    from nucli import spotify, etiquetes
    import shutil
    os.makedirs(config.carpetes()["coleccio"])
    p = os.path.join(config.carpetes()["coleccio"], "x.mp3")
    shutil.copy(os.environ["FALS_BO"], p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "2018", None)
    llista = [{"title": "Losing It - Radio Edit", "artists": ["Fisher"], "dur": 1},
              {"title": "Nova", "artists": ["Algu"], "dur": 1}]
    monkeypatch.setattr(spotify.Spotify, "cancons_llista", lambda self, pid: (list(map(dict, llista)), ""))
    accions.ignora([{"title": "Ignorada", "artists": ["X"]}])
    llista.append({"title": "Ignorada", "artists": ["X"], "dur": 1})
    r = accions.compara(Feina("compara", "prova"), ["id1"])
    l = r["llistes"][0]
    assert l["tens"] == 1 and r["total_falten"] == 1
    assert [t["title"] for t in l["falten"] if not t["ignorada"]] == ["Nova"]
    assert l["les_tens"][0]["path"] == p


def test_sockseek_que_no_pot_entrar_ho_diu_clar(entorn, monkeypatch):
    monkeypatch.setenv("FALS_FALLA", "1")
    with pytest.raises(RuntimeError) as e:
        accions.baixar(Feina("baixar", "prova"), [{"title": "X", "artists": ["Y"], "dur": 1}],
                       {"soundcloud": False})
    assert "contrasenya" in str(e.value) and "INVALIDPASS" in str(e.value)


def test_errors_amables_i_report(entorn):
    import time
    from nucli.feines import Gestor, missatge_error
    assert missatge_error(RuntimeError("Falta X")) == "Falta X"
    assert "inesperat" in missatge_error(KeyError("musica"))
    g = Gestor()

    def peta(f):
        raise KeyError("musica")
    f = g.comenca("prova", "Prova", peta)
    while f.estat == "corrent":
        time.sleep(0.05)
    assert f.estat == "error" and "inesperat" in f.error and os.path.isfile(f.report)


def test_atura_tot_atura_la_feina():
    import time
    from nucli.feines import Gestor

    def llarga(f):
        while True:
            f.comprova()
            time.sleep(0.05)
    g = Gestor()
    f = g.comenca("llarga", "Llarga", llarga)
    time.sleep(0.1)
    g.atura_tot(espera=3)
    assert f.estat == "aturada"
