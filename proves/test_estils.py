# -*- coding: utf-8 -*-
"""El model que reconeix l'estil pel so (estils.py). Sense baixar-lo: l'entrada es compara
   amb valors d'Essentia, i el model es fals."""
import os
import shutil

import numpy as np
import pytest

from nucli import biblioteca, classifica, config, espectre, estils, etiquetes
from nucli.feines import Feina


def test_entrada_igual_que_essentia():
    """Valors de TensorflowInputMusiCNN d'Essentia (26/12/2026) per a la trama que comenca a 1024."""
    t = np.arange(16000) / 16000
    y = (0.5 * np.sin(2 * np.pi * 440 * t) + 0.3 * np.sin(2 * np.pi * 3000 * t)
         + 0.1 * np.sin(2 * np.pi * 97 * t)).astype(np.float32)
    m = estils.mel(y)[5]                  # trama 5: de 5*256-256 = 1024 a 1536
    ref = {13: 6.08917, 14: 5.6748, 12: 5.38008, 65: 5.13622, 66: 4.96676, 2: 4.70773}
    for i, v in ref.items():
        assert abs(m[i] - v) < 1e-3, (i, m[i], v)
    assert abs(m.sum() - 55.4777) < 1e-2
    assert estils.mel(y).shape == (63, 96)


def test_etiquetes_del_model():
    st = {"Electronic---Afro House": 0.6, "Electronic---Tech House": 0.3, "Latin---Reggaeton": 0.2,
          "Electronic---Experimental": 0.4, "Hip Hop---Boom Bap": 0.1}
    e = estils.etiquetes(st)
    assert e["Afro House"] == 0.6 and e["Tech House"] == 0.3 and e["Reggaeton"] == 0.2
    assert "Experimental" not in e and "Electronic" not in e
    assert classifica.repartiment(e)["afro_house"] > 0.4


class _Fals:
    """Una sessio d'onnxruntime falsa: com mes greus, mes afro house; si no, techno."""
    def get_inputs(self):
        return [type("I", (), {"name": "melspectrogram"})()]

    def run(self, _o, d):
        X = d["melspectrogram"]
        n = len(X)
        act = np.zeros((n, 400), np.float32)
        greus = float(X[:, :, :10].mean() > X[:, :, 40:].mean())
        act[:, 0] = 0.8 * greus
        act[:, 1] = 0.8 * (1 - greus)
        emb = np.tile(np.array([greus, 1 - greus] + [0.0] * 1278, np.float32), (n, 1))
        return [act, emb]


@pytest.fixture
def model(monkeypatch):
    monkeypatch.setattr(estils, "prepara", lambda f=None: True)
    monkeypatch.setattr(estils, "disponible", lambda: True)
    monkeypatch.setattr(estils, "_ses", [_Fals()])
    monkeypatch.setattr(estils, "_classes", [["Electronic---Afro House", "Electronic---Techno"] + ["X---y%d" % i for i in range(398)]])


def test_proposa_generes_escolta_les_cancons(tmp_path, model, mp3_bo):
    if not espectre.disponible():
        pytest.skip("cal ffmpeg")
    base = tmp_path / "BASE" / "2 Música"
    os.makedirs(str(base))
    for i in range(4):
        p = str(base / ("A%d.mp3" % i))
        shutil.copy(mp3_bo, p)
        etiquetes.escriu_nova(p, "Artista%d" % i, "T", "2020", None)
    config.actualitza({"carpetes": {"base": str(tmp_path / "BASE")}})
    f = Feina("g", "prova")
    import unittest.mock as um
    with um.patch.dict(classifica.FONTS, {"spotify": lambda *a: {}, "musicbrainz": lambda *a: {},
                                          "lastfm": lambda *a: {}}):
        r = classifica.proposa_generes(f, ["coleccio"])
    assert any("Escoltant com sona" in x for x in f.log), "\n".join(f.log)
    p = str(base / "A0.mp3")
    assert estils.estils(p) and estils.vector(p) is not None and estils.vector(p).shape == (1280,)
    assert r["sense"] == 0 and r["grups"], r
    # sobreviu a reescriure les etiquetes
    biblioteca.oblida(p)
    etiquetes.escriu_nova(p, "Artista0", "T2", "2021", None)
    assert estils.estils(p)


def test_pes_de_les_fonts():
    """Les fonts es multipliquen: internet descarta i el model afina (abans, mitjana: tot quedava a mig)."""
    model = {"tech_house": 0.45, "hiphop": 0.35, "house": 0.20}
    ll = classifica.llegeix_tags({"Dance": 2.0, "Electronic": 1.0})
    assert ll["hiphop"] < 0.02 < ll["tech_house"]                       # "Dance" no diu quin: diu quin no
    b = classifica.barreja({"model": model, "artista": ll})
    assert b["tech_house"] > 0.6 and b.get("hiphop", 0) < 0.05 and abs(sum(b.values()) - 1) < 0.02
    # el catala es una llengua, no un so: es queda la seva part i la resta segueix com sona
    b = classifica.barreja({"model": {"reggaeton": 1.0}, "catala": {"catala": 0.9}})
    assert b["catala"] == 0.9 and max((k for k in b if k != "catala"), key=b.get) == "reggaeton"
    assert classifica.llegeix_tags({"qualsevol cosa": 1}) == {} == classifica.barreja({})


def test_traductor(tmp_path, monkeypatch):
    """families_so.npz: del vector del model a les families de DJ."""
    import base64
    import numpy as np
    with np.load(os.path.join(os.path.dirname(estils.__file__), "families_so.npz")) as d:
        W, noms = d["W"].astype(np.float32), [str(x) for x in d["families"]]
    assert set(noms) == set(classifica.ESTILS) and W.shape == (20, 1280)
    v = W[noms.index("reggaeton")]                     # un vector que estira cap al reggaeton
    em = base64.b64encode((v / np.abs(v).max()).astype(np.float16).tobytes()).decode()
    monkeypatch.setattr(estils.biblioteca, "info", lambda p: {"em": em} if p == "x" else {})
    f = estils.families("x")
    assert max(f, key=f.get) == "reggaeton" and abs(sum(f.values()) - 1) < 0.01
    assert estils.families("y") == {}


def test_les_fonts_no_s_esperen_entre_elles(tmp_path, monkeypatch):
    """Cada font va pel seu compte: si Deezer es lent amb uns artistes i Discogs amb uns
       altres, abans es sumaven (s'esperava la mes lenta de cada artista); ara no."""
    import time as _t
    import unittest.mock as um
    from nucli import config as cfgm
    monkeypatch.setenv("MUSICA_DADES", str(tmp_path))
    arts = ["Artista%d" % i for i in range(10)]

    def mb(nom, *_):
        _t.sleep(0.3 if int(nom[-1]) % 2 == 0 else 0)
        return {"house": 1.0}

    def dg(_tok, nom, _c=""):
        _t.sleep(0.3 if int(nom[-1]) % 2 == 1 else 0)
        return {"Techno": 1.0}
    cfg = {"classificacio": {"discogs_token": "x", "apple_music": False}}
    with um.patch.dict(classifica.FONTS, {"deezer_discos": mb, "discogs": dg}):
        f = Feina("g", "prova")
        et = classifica.Etiquetes(f, cfg, None)
        t0 = _t.time()
        pre = et.precarrega(arts)
        pre.espera(f, t0)
        dur = _t.time() - t0
        assert dur < 2.4, dur            # junts haurien estat 10 x 0.3 = 3 s
        t1 = _t.time()
        for a in arts:
            tags = et.artista(a)
            assert tags.get("house") and tags.get("Techno"), tags
        assert _t.time() - t1 < 0.5      # ja era tot a la memoria


def test_una_font_que_falla_no_es_torna_a_preguntar_a_la_mateixa_passada(tmp_path, monkeypatch):
    import unittest.mock as um
    monkeypatch.setenv("MUSICA_DADES", str(tmp_path))
    crides = []

    def mb(nom, *_):
        crides.append(nom)
        raise OSError("503")
    with um.patch.dict(classifica.FONTS, {"musicbrainz": mb, "deezer_discos": lambda *a: {}}):
        f = Feina("g", "prova")
        et = classifica.Etiquetes(f, {"classificacio": {}}, None)
        pre = et.precarrega(["A", "B"])
        pre.espera(f, 0)
        et.artista("A")
        et.artista("B")
        assert sorted(crides) == ["A", "B"]          # un cop cadascun, no dos
        assert et.fallats == {"A", "B"}               # es tornaran a provar al final
        assert et.torna_a_provar() == ["A", "B"]


def test_escolta_moltes_en_ordre(tmp_path, model, mp3_bo):
    if not espectre.disponible():
        pytest.skip("cal ffmpeg")
    ps = []
    for i in range(5):
        p = str(tmp_path / ("c%d.mp3" % i))
        shutil.copy(mp3_bo, p)
        ps.append(p)
    vistos = []
    n = estils.escolta_moltes(ps, None, lambda i, t, p: vistos.append(p))
    assert vistos == ps and n == 5
    assert all(estils.estils(p) for p in vistos)
    assert estils.escolta_moltes(ps) == 0            # ja escoltades
