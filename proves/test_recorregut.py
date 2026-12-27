# -*- coding: utf-8 -*-
"""El recorregut per tot el programa (27/12/2026): el cami sencer amb el simulador i els errors que hi van sortir."""
import json
import os
import subprocess
import sys

import pytest

from nucli import accions, baixar, biblioteca, classifica, config, etiquetes, soulseek, spotify
from nucli.feines import Feina
from conftest import fes_mp3

AQUI = os.path.dirname(os.path.abspath(__file__))


def F(tipus="x"):
    return Feina(tipus, tipus)


def test_el_cami_sencer(tmp_path):
    r = subprocess.run([sys.executable, os.path.join(AQUI, "simulador", "recorregut.py"), str(tmp_path / "sim")],
                       capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("fitxer, artistes, titol", [
    ("Queen - Dont Stop Me Now.mp3", ["Queen"], "Don't Stop Me Now - Remastered 2011"),
    ("Joan Jett - I Love Rock and Roll.mp3", ["Joan Jett & the Blackhearts"], "I Love Rock 'N Roll"),
    ("ACDC - TNT.mp3", ["AC/DC"], "T.N.T."),
    ("Pink - So What.mp3", ["P!nk"], "So What"),
    ("One Republic - Apologize.mp3", ["OneRepublic"], "Apologize"),
    ("Darude-Sandstorm.mp3", ["Darude"], "Sandstorm"),
    ("Dua_Lipa_-_Levitating.mp3", ["Dua Lipa"], "Levitating"),
])
def test_ja_la_tens_escrita_d_una_altra_manera(tmp_path, mp3_bo, fitxer, artistes, titol):
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}})
    c = config.carpetes()["coleccio"]
    os.makedirs(c)
    fes_mp3(os.path.join(c, fitxer), segons=1)
    idx = biblioteca.index_actual()
    assert idx.busca(artistes, titol)[1]
    assert not idx.busca(["Metallica"], titol)[0] and not idx.busca(artistes, "Una altra cosa")[0]


def test_un_remix_no_es_dona_per_bo_encara_que_duri_igual(tmp_path):
    t = {"title": "La jungla", "artists": ["Manel"], "dur": 4}
    assert baixar.revisa_versio(fes_mp3(str(tmp_path / "Manel - La jungla (Chris Lake Remix).mp3"), segons=4), t)[0]
    assert not baixar.revisa_versio(fes_mp3(str(tmp_path / "Manel - La jungla.mp3"), segons=4), t)[0]


def test_disc_desconnectat(tmp_path):
    """Sense el disc de la musica: abans es tornava a crear la carpeta buida i es baixava tot altre cop."""
    import api
    base = tmp_path / "m"
    config.actualitza({"carpetes": {"base": str(base)}, "llistes": {"seleccionades": ["a"]}})
    c = config.carpetes()["coleccio"]
    os.makedirs(c)
    fes_mp3(os.path.join(c, "A - Una.mp3"), segons=1)
    biblioteca.index_actual()
    os.rename(base, tmp_path / "fora")
    for nom in ("tauler", "compara", "baixar", "rekordbox", "noves", "festa"):
        with pytest.raises(RuntimeError, match="No trobo la teva carpeta"):
            api._amb_carpeta(api.FEINES[nom][1])(F())
    with pytest.raises(RuntimeError, match="No trobo la teva carpeta"):
        accions.automatic(F())
    assert not base.exists()
    biblioteca.escaneja([c])
    assert biblioteca._carrega_cau()                      # i la memoria no s'ha buidat
    os.rename(tmp_path / "fora", base)
    biblioteca.comprova_carpetes()


def test_carpeta_nova_no_es_cap_error(tmp_path):
    os.makedirs(tmp_path / "m")
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}})
    biblioteca.comprova_carpetes()


def test_un_fitxer_mogut_amb_l_explorador_conserva_el_que_se_n_sap(tmp_path):
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}})
    k = config.carpetes()
    os.makedirs(k["noves"])
    os.makedirs(k["coleccio"])
    a, b = os.path.join(k["noves"], "A - Una.mp3"), os.path.join(k["coleccio"], "A - Una.mp3")
    fes_mp3(a, segons=1)
    biblioteca.index_actual()
    biblioteca.desa_sid(a, "id1")
    biblioteca.desa_khz(a, 20.1)
    os.rename(a, b)
    biblioteca.index_actual()
    assert biblioteca.sid_de(b) == "id1" and biblioteca.khz_de(b) == 20.1


@pytest.mark.parametrize("linia, mal", [
    ("[error] Login failed: INVALIDPASS", True),
    ("Soulseek login failed: The server rejected login attempt: INVALIDUSERNAME", True),
    ("Soulseek login failed: The wait timed out after 5000 milliseconds", False),
    ("No search results", False),
])
def test_contrasenya_dolenta(linia, mal):
    assert bool(soulseek.refusat(linia)) == mal


def test_una_familia_que_ja_no_existeix_no_atura_les_propostes():
    e = classifica.estructura([{"nom": "House", "families": ["house", "familia_vella"], "subgeneres": []}])
    assert "familia_vella" not in json.dumps(e)


def test_el_wifi_d_un_hotel(monkeypatch):
    class R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def read(self, *a):
            return b"<html>Benvingut a l'hotel</html>"
    monkeypatch.setattr(spotify.urllib.request, "urlopen", lambda *a, **k: R())
    with pytest.raises(spotify.ErrorSpotify, match="wifi"):
        spotify._token_request({}, "a", "b")


def test_generes_sense_internet_no_espera_un_quart_d_hora(tmp_path, monkeypatch):
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}})
    c = config.carpetes()["coleccio"]
    os.makedirs(c)
    for i in range(5):
        p = fes_mp3(os.path.join(c, "Artista %d - Una.mp3" % i), segons=1)
        etiquetes.escriu_camps(p, {"artista": "Artista %d" % i, "titol": "Una"})

    def cap(*a):
        raise OSError("sense internet")
    for n in classifica.FONTS:
        monkeypatch.setitem(classifica.FONTS, n, cap)
    monkeypatch.setattr(classifica, "_torn", lambda *a: None)
    monkeypatch.setattr(classifica, "_dorm", lambda *a: None)
    monkeypatch.setattr(classifica, "ESPERES_REINTENT", (3600,))
    with pytest.raises(RuntimeError, match="connexió a Internet"):
        classifica.proposa_generes(F())
