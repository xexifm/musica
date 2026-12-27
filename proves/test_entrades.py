# -*- coding: utf-8 -*-
"""Entrar poc a Soulseek (report del 27/12/2026: 24 entrades en 2 min i mig i el servidor el va bloquejar)."""
import os
import time

import pytest

from nucli import accions, config, opcions, soulseek
from nucli.feines import Aturada, Feina
from nucli.soulseek import SenseResposta, Sockseek
from test_baixar import entorn  # noqa: F401  (fixture)


@pytest.fixture
def compte(tmp_path, monkeypatch):
    p = tmp_path / "entrades"
    monkeypatch.setenv("FALS_ENTRADES", str(p))
    return lambda: p.read_text(encoding="utf-8").splitlines() if p.exists() else []


def _r(u, nom, mida=1):
    return {"usuari": u, "fitxer": "M\\" + nom, "nom": nom, "mida": mida, "bitrate": 320, "durada": 8, "velocitat": 1,
            "lliure": True, "link": soulseek.link_slsk(u, "M\\" + nom)}


def _busca(monkeypatch, res, **k):
    from types import SimpleNamespace
    from nucli import espectre
    monkeypatch.setattr(Sockseek, "cerca", lambda self, q, tots_formats=False: list(res))
    cfg = config.carrega()
    f = Feina("x", "x")
    b = SimpleNamespace(cfg=cfg, esp=espectre, min_br=320, min_khz=19.0, sostre=None)
    with Sockseek(f, cfg) as ss:
        return opcions.busca(f, ss, ["q"], b, ordre=lambda r: 0, **k), f, b


def test_les_opcions_en_una_sola_entrada(entorn, compte, monkeypatch):  # noqa: F811
    o, _f, _b = _busca(monkeypatch, [_r("a", "A - Una (Café & Più) #1.mp3"), _r("b", "Dues.mp3"), _r("c", "Tres.mp3"), _r("d", "Quatre.mp3")])
    assert [x["nom_original"] for x in o] == ["A - Una (Café & Più) #1.mp3", "Dues.mp3", "Tres.mp3"]
    assert len(compte()) == 1 and all(os.path.isfile(x["path"]) for x in o)
    assert len({x["path"] for x in o}) == 3


def test_les_que_fallen_es_canvien_per_altres(entorn, compte, monkeypatch):  # noqa: F811
    o, _f, _b = _busca(monkeypatch, [_r("a", "Una tallada.mp3"), _r("b", "Dues noarriba.mp3"), _r("c", "Tres.mp3"), _r("d", "Quatre.mp3"),
                                     _r("e", "Cinc.mp3")])
    assert [x["nom_original"] for x in o] == ["Tres.mp3", "Quatre.mp3", "Cinc.mp3"] and len(compte()) == 2


def test_si_totes_son_iguals_no_en_busca_mes(entorn, compte, monkeypatch):  # noqa: F811
    o, f, b = _busca(monkeypatch, [_r("u%d" % i, "tallada %s.mp3" % n, i) for i, n in enumerate("abcdefghijklmnop")])
    assert o == [] and b.sostre and b.sostre < 19 and len(compte()) == 2
    assert any("aquesta canco es aixi" in l for l in f.log)


def test_un_sockseek_que_no_enten_les_llistes(entorn, compte, monkeypatch):  # noqa: F811
    monkeypatch.setenv("FALS_SENSE_LLISTES", "1")
    o, _f, _b = _busca(monkeypatch, [_r("a", "Una.mp3"), _r("b", "Dues.mp3"), _r("c", "Tres.mp3")])
    assert len(o) == 3 and not Sockseek._llistes and len(compte()) == 4


def test_dos_amb_el_mateix_nom(entorn, compte):  # noqa: F811
    d = str(config.carpeta_dades())
    with Sockseek(None) as ss:
        r = ss.baixa_links([_r("a", "Una.mp3")["link"], _r("b", "Una.mp3")["link"], _r("c", "Dues.mp3")["link"]], d)
    assert len(r) == 3 and len(set(r.values())) == 3


def test_el_compte_de_les_entrades(monkeypatch):
    monkeypatch.setattr(soulseek, "ENTRADA_CADA", 20)
    assert [soulseek.torn_entrada(1000) for _ in range(5)] == [0] * 5
    assert soulseek.torn_entrada(1000) == 20 and soulseek.torn_entrada(1010) == 10
    assert soulseek.torn_entrada(1020) == 0 and soulseek.torn_entrada(1020) == 20
    # en els 160 s que van bastar per al bloqueig (24 entrades), ara com a molt una dotzena
    ara, n = 5000.0, 0
    while ara < 5160:
        e = soulseek.torn_entrada(ara)
        n, ara = (n + 1, ara) if e == 0 else (n, ara + e)
    assert n <= 13
    assert soulseek.torn_entrada(10) == 0            # si canvien l'hora de l'ordinador, no s'encalla


def test_s_espera_i_es_pot_aturar(entorn, monkeypatch):  # noqa: F811
    monkeypatch.setattr(soulseek, "ENTRADA_CADA", 1000)
    monkeypatch.setattr(soulseek, "ENTRADES_SEGUIDES", 1)
    f = Feina("x", "x")
    with Sockseek(f) as ss:
        ss.cerca("a")
        f.aturar()
        t0 = time.time()
        with pytest.raises(Aturada):
            ss.cerca("b")
    assert time.time() - t0 < 3


def _bloqueig(monkeypatch, quines, paciencia=100):
    monkeypatch.setattr(soulseek, "SENSE_ENTRAR", 0.2)
    monkeypatch.setattr(soulseek, "ESPERA_PORTA", 0.3)
    monkeypatch.setattr(soulseek, "PACIENCIA_PORTA", paciencia)
    monkeypatch.setenv("FALS_BLOQUEIG", quines)


def test_bloquejat_espera_i_continua_sol(entorn, compte, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, "1,2")
    f = Feina("baixar", "p")
    r = accions.baixar(f, [{"title": "Losing It", "artists": ["Fisher"], "dur": 8}, {"title": "Altra", "artists": ["Pep"], "dur": 8}],
                       {"soundcloud": False})
    assert len(r["fets"]) == 2 and len(compte()) == 3, "\n".join(f.log)
    assert sum("no cal que facis res" in l for l in f.log) == 2


def test_una_cerca_a_ma_no_espera(entorn, compte, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, "1,2,3,4,5")
    with pytest.raises(SenseResposta, match="No he pogut entrar a Soulseek.*cap a les"):
        accions.cerca_soulseek(Feina("cerca", "p"), "Fisher Losing It")
    assert len(compte()) == 1


def test_si_no_es_desbloqueja_mai_ho_diu(entorn, compte, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, ",".join(map(str, range(1, 50))), paciencia=1)
    with pytest.raises(SenseResposta):
        accions.baixar(Feina("baixar", "p"), [{"title": "Losing It", "artists": ["Fisher"], "dur": 8}], {"soundcloud": False})
    assert 2 <= len(compte()) <= 5


def test_un_tall_a_mig_lot_no_torna_a_baixar_les_que_ja_hi_son(entorn, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, "0")
    vell, demanades = Sockseek.baixa_llista, []

    def baixa_llista(self, tracks, outdir, *a, **k):
        demanades.append([t["title"] for t in tracks])
        if len(demanades) == 1:
            vell(self, tracks[:1], outdir, *a, **k)
            time.sleep(7)                       # (la que ha arribat, al seu lloc)
            raise SenseResposta("No he pogut entrar a Soulseek")
        return vell(self, tracks, outdir, *a, **k)
    monkeypatch.setattr(Sockseek, "baixa_llista", baixa_llista)
    r = accions.baixar(Feina("baixar", "p"), [{"title": "Losing It", "artists": ["Fisher"], "dur": 8},
                                              {"title": "Altra", "artists": ["Pep"], "dur": 8}], {"soundcloud": False})
    assert demanades == [["Losing It", "Altra"], ["Altra"]] and len(r["fets"]) == 2
