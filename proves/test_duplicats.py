# -*- coding: utf-8 -*-
"""Duplicats: pel nom i pel so (report de l'usuari, 27/12/2026: Chimo Bayo)."""
import os
import subprocess

import numpy as np
import pytest

from nucli import biblioteca, config, duplicats, empremta, espectre, etiquetes, sistema
from nucli.feines import Feina


def F():
    return Feina("duplicats", "Duplicats")


def canco(path, llavor, tit=None, art=None, args=("-b:a", "192k"), segons=30, **camps):
    """Una "canco" inventada (notes a l'atzar; la mateixa llavor = la mateixa gravacio)."""
    r, hz = np.random.default_rng(llavor), 22050
    x = []
    for _ in range(int(segons * 4)):
        t = np.arange(hz // 4) / hz
        x.append(sum(np.sin(2 * np.pi * f * t) for f in r.uniform(200, 2500, 5)) * np.exp(-3 * t) + r.normal(0, .05, len(t)))
    x = (np.concatenate(x) * 4000).astype(np.int16)
    subprocess.run([espectre.ffmpeg_exe(), "-v", "error", "-y", "-f", "s16le", "-ar", str(hz), "-ac", "1", "-i", "-", *args, str(path)],
                   input=x.tobytes(), check=True)
    camps = dict(camps, **{k: v for k, v in (("titol", tit), ("artista", art)) if v})
    if camps:
        etiquetes.escriu_camps(str(path), camps)
    return str(path)


@pytest.fixture
def col(tmp_path):
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}})
    k = config.carpetes()
    os.makedirs(k["coleccio"])
    os.makedirs(k["noves"])
    return k


def busca():
    r = duplicats.duplicats_proposa(F(), ["coleccio", "noves"])
    return {frozenset(x["nom"] for x in g["fitxers"]): g for g in r["grups"]}


def test_el_mateix_so_amb_noms_diferents(col):
    c, n = col["coleccio"], col["noves"]
    canco(c + "/Chimo Bayo - Asi Me Gusta.mp3", 1, "Asi Me Gusta", "Chimo Bayo")
    canco(n + "/Chimo Bayo - Así Me Gusta A Mi.mp3", 1, "Así Me Gusta A Mi", "Chimo Bayo", ("-ss", "0.7", "-b:a", "320k"))
    canco(c + "/Avicii - Levels.mp3", 2, "Levels", "Avicii")
    canco(c + "/Avicii - Levels (2).flac", 2, args=())                       # sense etiquetes i en un altre format
    canco(c + "/Avicii - Levels (Skrillex Remix).mp3", 3, "Levels (Skrillex Remix)", "Avicii, Skrillex")
    canco(c + "/track01.mp3", 4)
    canco(c + "/Fisher - Losing It.mp3", 4, "Losing It", "Fisher")
    canco(c + "/U2 - One.mp3", 5, "One", "U2")
    canco(c + "/Metallica - One.mp3", 6, "One", "Metallica")
    open(c + "/trencat.mp3", "wb").write(b"x" * 3000)
    open(c + "/buit.mp3", "wb").close()
    g = busca()
    assert g.pop(frozenset(["Chimo Bayo - Asi Me Gusta.mp3", "Chimo Bayo - Así Me Gusta A Mi.mp3"]))["segur"]
    assert g.pop(frozenset(["Avicii - Levels.mp3", "Avicii - Levels (2).flac"]))["segur"]
    dubte = g.pop(frozenset(["track01.mp3", "Fisher - Losing It.mp3"]))       # quin es el nom bo? que ho miri
    assert not dubte["segur"] and "es diuen diferent" in dubte["motiu"]
    assert not g


def test_nomes_s_escolten_un_cop(col, monkeypatch):
    a = canco(col["coleccio"] + "/A - Una.mp3", 1, "Una", "A")
    busca()
    crides = []
    monkeypatch.setattr(empremta, "calcula", lambda p: crides.append(p))
    etiquetes.escriu_camps(a, {"genere": "House"})
    biblioteca.oblida(a)
    nou = col["noves"] + "/A - Una.mp3"
    os.rename(a, nou)
    biblioteca.mou_fitxer(a, nou)
    busca()
    assert not crides


def test_dubtes_i_no_es_un_duplicat(col):
    c = col["coleccio"]
    llarga = canco(c + "/Fisher - Losing It (Extended Mix).mp3", 1, "Losing It (Extended Mix)", "Fisher", segons=60)
    curta = canco(c + "/Fisher - Losing It.mp3", 1, "Losing It", "Fisher")
    canco(c + "/Estopa - Tu Calorro.mp3", 2, "Tu Calorro", "Estopa")
    canco(c + "/Estopa, Muchachito - Tu Calorro.mp3", 3, "Tu Calorro", "Estopa, Muchachito")
    canco(c + "/Estopa - Tu Calorro (Live).mp3", 4, "Tu Calorro (Live)", "Estopa")
    g = busca()
    assert len(g) == 2 and not any(x["segur"] for x in g.values())
    assert "0:30" in g[frozenset(map(os.path.basename, (llarga, curta)))]["motiu"]
    duplicats.descarta([llarga, curta])
    assert len(busca()) == 1


def test_sense_ffmpeg_pel_nom(col, monkeypatch):
    c = col["coleccio"]
    canco(c + "/ACDC - TNT.mp3", 1, "TNT", "ACDC")
    canco(c + "/AC-DC - T.N.T..mp3", 1, "T.N.T.", "AC/DC")
    canco(c + "/Bizarrap - Vol 52.mp3", 2, "Music Sessions Vol. 52", "Bizarrap")
    canco(c + "/Bizarrap - Vol 53.mp3", 3, "Music Sessions Vol. 53", "Bizarrap")
    monkeypatch.setattr(empremta, "disponible", lambda: False)
    monkeypatch.setattr(duplicats, "_espectre", lambda: None)
    g = busca()
    assert list(g) == [frozenset(["ACDC - TNT.mp3", "AC-DC - T.N.T..mp3"])] and list(g.values())[0]["segur"]


def test_treure_no_perd_el_genere_ni_deixa_sense_cap(col, monkeypatch):
    fora = []
    monkeypatch.setattr(sistema, "a_la_paperera", lambda p: (fora.append(p), os.remove(p)))
    a = canco(col["coleccio"] + "/A - Una.mp3", 1, "Una", "A", genere="Tech House", energia="+4")
    b = canco(col["noves"] + "/A - Una.mp3", 1, "Una", "A", ("-b:a", "320k"))
    # una segona decisio (vella) que volia quedar-se la que ja no hi es: no en treu cap
    r = duplicats.duplicats_aplica(F(), ["noves"], [{"conserva": b, "treu": [a]}, {"conserva": a, "treu": [b]}])
    assert r["moguts"] == 1 and fora == [a] and os.path.exists(b)
    e = biblioteca.info(b)
    assert (e["g"], e["al"]) == ("Tech House", "+4")


def test_noms_gairebe_iguals_que_no_sonen_igual(col):
    """El cas de Chimo Bayo si fossin dues gravacions: que ho decideixi l'usuari."""
    c = col["coleccio"]
    canco(c + "/Chimo Bayo - Asi Me Gusta.mp3", 1, "Asi Me Gusta", "Chimo Bayo", segons=20)
    canco(c + "/Chimo Bayo - Así Me Gusta A Mi.mp3", 2, "Así Me Gusta A Mi", "Chimo Bayo", segons=30)
    g = busca()
    assert len(g) == 1 and not list(g.values())[0]["segur"]


def test_magatzem_malmes(col):
    open(config.ruta_dades("empremtes.db"), "wb").write(b"no soc cap base de dades" * 100)
    canco(col["coleccio"] + "/A - Una.mp3", 1, "Una", "A")
    assert busca() == {}
