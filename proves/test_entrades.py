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


def _bloqueig(monkeypatch, quines, paciencia=5):
    monkeypatch.setattr(soulseek, "SENSE_ENTRAR", 0.2)
    monkeypatch.setattr(soulseek, "ESPERES_PORTA", (0.3,) * paciencia)
    monkeypatch.setenv("FALS_BLOQUEIG", quines)


def test_bloquejat_espera_i_continua_sol(entorn, compte, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, "1,2")
    f = Feina("baixar", "p")
    r = accions.baixar(f, [{"title": "Losing It", "artists": ["Fisher"], "dur": 8}, {"title": "Altra", "artists": ["Pep"], "dur": 8}],
                       {"soundcloud": False})
    assert len(r["fets"]) == 2 and len(compte()) == 3, "\n".join(f.log)
    assert sum("No cal que facis res" in l for l in f.log) == 2


def test_una_cerca_a_ma_no_espera(entorn, compte, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, "1,2,3,4,5")
    with pytest.raises(SenseResposta, match="No he pogut entrar a Soulseek.*no em contesta"):
        accions.cerca_soulseek(Feina("cerca", "p"), "Fisher Losing It")
    assert len(compte()) == 1


def test_si_no_es_desbloqueja_mai_ho_diu(entorn, compte, monkeypatch):  # noqa: F811
    _bloqueig(monkeypatch, ",".join(map(str, range(1, 50))), paciencia=3)
    with pytest.raises(SenseResposta):
        accions.baixar(Feina("baixar", "p"), [{"title": "Losing It", "artists": ["Fisher"], "dur": 8}], {"soundcloud": False})
    assert len(compte()) == 4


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


def test_si_fa_estona_que_no_contesta_un_sol_intent(entorn, compte, monkeypatch):  # noqa: F811
    """Encara que tanquis i tornis a obrir el programa: no s'hi insisteix (el sockseek hi torna sol cada pocs segons)."""
    _bloqueig(monkeypatch, "1,2")
    vists = []
    monkeypatch.setattr(soulseek.sistema, "popen", lambda cmd, _v=soulseek.sistema.popen, **k: vists.append(_v(cmd, **k)) or vists[-1])
    for i in range(2):
        t0 = time.time()
        with Sockseek(None) as ss, pytest.raises(SenseResposta):
            ss.cerca("a")
        assert soulseek.mut_des() > 0
        if i:
            assert time.time() - t0 < 0.25 + 0.6          # al primer "no contesta", fora
    with Sockseek(None) as ss:
        ss.cerca("a")                                      # ja hi entra: oblidat
    assert soulseek.mut_des() == 0 and len(compte()) == 3


def test_el_missatge_distingeix_xarxa_i_bloqueig(entorn, monkeypatch):  # noqa: F811
    with Sockseek(None) as ss:
        assert "té bloquejat" in ss._per_que(0) and "mòbil" not in ss._per_que(0)
        assert "mòbil" in ss._per_que(time.time() - 4 * 3600)
        monkeypatch.setattr(soulseek, "servidor_hi_es", lambda: False)
        assert "no puc arribar al servidor" in ss._per_que(0)


def test_els_sockseek_que_han_quedat_sols_es_tanquen(monkeypatch):
    from types import SimpleNamespace
    from nucli import sistema
    jo = os.getpid()
    monkeypatch.setattr(sistema, "processos", lambda: [(jo, 1, "pythonw.exe"), (10, jo, "sockseek.exe"), (11, 999, "Sockseek.exe"),
                                                       (12, 50, "sockseek.exe"), (50, 1, "cmd.exe"), (13, 999, "altra.exe")])
    ordres = []
    monkeypatch.setattr(sistema, "run", lambda cmd, **k: ordres.append(cmd) or SimpleNamespace(returncode=0, stdout=""))
    assert sistema.tanca_orfes("C:\\x\\sockseek.exe") == (1, 1)
    assert ordres == [["taskkill", "/PID", "11", "/F"]]


def test_connecta():
    import socket
    from nucli import sistema
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    port = s.getsockname()[1]
    assert sistema.connecta("127.0.0.1", port) is not None
    s.close()
    assert sistema.connecta("127.0.0.1", port, 1) is None


# ------------------------------------------------------------------ moltes cancons, poques entrades
def _cancons(n=12):
    import shutil
    from nucli import etiquetes
    d = config.carpetes()["coleccio"]
    os.makedirs(d, exist_ok=True)
    out = []
    for i in range(n):
        p = os.path.join(d, "Artista%d - Canco%d.mp3" % (i, i))
        shutil.copy(os.environ["FALS_BO"], p)
        etiquetes.escriu_camps(p, {"titol": "Canco%d" % i, "artista": "Artista%d" % i})
        out.append(p)
    return out


def test_tornar_a_buscar_moltes_cancons_amb_poques_entrades(entorn, compte):  # noqa: F811
    ps = _cancons()
    f = Feina("millors", "p")
    r = accions.millors(f, ps)
    assert len(r["per_triar"]) == 12, "\n".join(f.log)
    for g in r["per_triar"]:                # cada opcio, a la seva canco
        assert all(g["objectiu"]["titol"] + " " in o["nom_original"].replace(".mp3", " ") for o in g["opcions"])
    # abans: unes 40 (una per cerca i una per fitxer)
    assert len(compte()) <= 10, compte()


@pytest.mark.parametrize("com", ["1", "buit"])
def test_un_sockseek_que_no_fa_moltes_cerques_alhora(entorn, compte, monkeypatch, com):  # noqa: F811
    monkeypatch.setenv("FALS_SENSE_LLISTES", com)
    f = Feina("x", "x")
    with Sockseek(f) as ss:
        r = ss.cerca_moltes(["Fisher Losing It", "Avicii Levels", "Mecano Un Año Más"])
    assert all(len(r[q]) == 4 for q in r) and len(r) == 3 and Sockseek._cerques is False
    assert len(compte()) == 4 and any("d'una en una" in l for l in f.log)


def test_aturar_a_mig_grup_no_deixa_fitxers_perduts(entorn, monkeypatch):  # noqa: F811
    ps = _cancons(4)
    f = Feina("millors", "p")
    vell = Sockseek.baixa_links

    def baixa(self, links, d, timeout=None):
        r = vell(self, links, d, timeout)
        f._aturar.set()
        return r
    monkeypatch.setattr(Sockseek, "baixa_links", baixa)
    with pytest.raises(Aturada):
        accions.millors(f, ps)
    d = opcions.dir_opcions(config.carrega())
    desats = {o["path"] for g in f.parcial["per_triar"] for o in g["opcions"]}
    assert {os.path.join(d, n) for n in os.listdir(d)} == desats


def test_ritme_segur(monkeypatch):
    """Mesurat: 56 i 69 entrades en 20 min van acabar en bloqueig; 41, no."""
    monkeypatch.setattr(soulseek, "ENTRADA_CADA", 45)
    ara, hores = 9e8, []
    while ara < 9e8 + 3600:
        e = soulseek.torn_entrada(ara)
        if e:
            ara += e
        else:
            hores.append(ara)
    assert max(sum(1 for h in hores if t - 1200 < h <= t) for t in hores) <= 35


def test_qui_no_envia_es_deixa_estar(entorn, compte, monkeypatch):  # noqa: F811
    res = [_r("pool", "Pista%s noarriba.mp3" % n) for n in "abcdef"] + [_r("bo", "Bona.mp3")]
    o, f, b = _busca(monkeypatch, res)
    assert [x["nom_original"] for x in o] == ["Bona.mp3"] and len(compte()) == 2
    assert b.vist["no_enviades"] == 3 and f.interna["no_envien"] == {"pool": 3, "bo": 0}


def test_diu_per_que_no_hi_ha_opcions(entorn, monkeypatch):  # noqa: F811
    from nucli.qualitat import _per_que_no
    _o, _f, b = _busca(monkeypatch, [])
    assert "no surt a Soulseek" in _per_que_no(b, 15)
    _o, _f, b = _busca(monkeypatch, [_r("a", "Una noarriba.mp3")])
    assert "no l'ha enviat ara" in _per_que_no(b, 15)
    _o, _f, b = _busca(monkeypatch, [_r("a", "Una noarriba.mp3"), _r("b", "tallada.mp3")])
    assert "la millor que ha arribat fa" in _per_que_no(b, 12.5) and "mes que ara no" in _per_que_no(b, 12.5)
