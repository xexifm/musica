# -*- coding: utf-8 -*-
"""El mode festa (estudi del 27/12/2026). La prova basica es a test_baixar.py."""
import os
import shutil
import time

import pytest

from nucli import biblioteca, config
from nucli.soulseek import Sockseek
from nucli.text import clau_canco
from test_baixar import entorn          # noqa: F401 - el sockseek fals


@pytest.fixture
def en_festa(entorn, monkeypatch):                                                   # noqa: F811
    """Una festa amb una llista que es pot anar canviant. Torna (llista, comenca, espera)."""
    from nucli import festa, spotify
    from nucli.feines import Gestor
    llista, g = [], Gestor()
    monkeypatch.setattr(spotify.Spotify, "te_credencials", lambda self: True)
    monkeypatch.setattr(spotify.Spotify, "connecta", lambda self, **kw: "token")
    monkeypatch.setattr(spotify.Spotify, "cancons_llista", lambda self, pid: ([dict(t) for t in llista], ""))
    vell = festa._Festa.__init__

    def init(self, *a):
        vell(self, *a)
        self.interval = 1                      # (el minim de debo son 15 s)
    monkeypatch.setattr(festa._Festa, "__init__", init)

    def comenca(**kw):
        return g.comenca("festa", "Festa", festa.festa, "L", "La festa", **kw)

    def espera(cond, segons=15):
        fi = time.time() + segons
        while time.time() < fi:
            est = {p["title"]: p for p in ((festa.estat() or {}).get("peticions") or {}).values()}
            if cond(est):
                return est
            time.sleep(0.1)
        raise AssertionError("no ha passat: %s\n%s" % (est, "\n".join(g.actual.log if g.actual else [])))
    yield llista, comenca, espera
    g.atura_tot(espera=10)


def _t(titol, artista="Algu", i=None, dur=8):
    return {"title": titol, "artists": [artista], "dur": dur, "id": i or titol, "year": "2024"}


def test_festa_original_i_remix_son_dues_peticions(en_festa):
    from nucli import festa
    llista, comenca, espera = en_festa
    llista += [_t("Levels", "Avicii"), _t("Levels (Skrillex Remix)", "Avicii"), _t("Levels - Radio Edit", "Avicii", "x")]
    comenca()
    est = espera(lambda e: len(e) == 2 and all(p["estat"] == festa.LLESTA for p in e.values()))
    assert biblioteca.sid_de(est["Levels"]["path"]) == "Levels"          # se sap quina canco d'Spotify es


def test_festa_mentre_baixa_segueix_mirant_la_llista(en_festa, monkeypatch):
    """Una que no s'acaba mai de baixar feia esperar totes les altres (i ni es veien les noves)."""
    from nucli import festa, organitza
    monkeypatch.setattr(festa, "LENTA", 5)
    monkeypatch.setattr(festa, "ENTRE_XML", 1)
    llista, comenca, espera = en_festa
    llista += [_t("Una bona"), _t("Una que es penja")]      # (el sockseek fals les fa una darrere de l'altra)
    f = comenca()
    espera(lambda e: e.get("Una bona", {}).get("estat") == festa.LLESTA)
    assert f.estat == "corrent"
    llista.append(_t("Demanada mes tard"))
    est = espera(lambda e: e.get("Demanada mes tard", {}).get("estat") == festa.LLESTA)
    assert est["Una que es penja"]["estat"] != festa.LLESTA
    assert "Demanada mes tard" in open(organitza.ruta_xml(), encoding="utf-8").read() or espera(
        lambda e: "Demanada mes tard" in open(organitza.ruta_xml(), encoding="utf-8").read(), 25)


def test_festa_no_accepta_una_altra_versio_i_la_reintenta(en_festa, monkeypatch):
    from nucli import festa
    vell = Sockseek.baixa_llista
    intents = []

    def baixa_llista(self, tracks, outdir, en_linia=None, bandejats=(), quiet_max=None):
        intents.append(sorted(bandejats))
        if not bandejats:
            shutil.copy(os.environ["FALS_BO"], os.path.join(outdir, "Algu - La bona (Karaoke Version).mp3"))
            en_linia("[1] SongJob: succeeded: Algu - La bona: karaokes\\Algu - La bona (Karaoke Version).mp3")
            return 0, ""
        return vell(self, tracks, outdir, en_linia, bandejats, quiet_max)
    monkeypatch.setattr(Sockseek, "baixa_llista", baixa_llista)
    llista, comenca, espera = en_festa
    llista.append(_t("La bona"))
    comenca()
    est = espera(lambda e: e.get("La bona", {}).get("estat") == festa.LLESTA)
    assert est["La bona"]["intents"] == 2 and intents[:2] == [[], ["karaokes"]]


def test_festa_les_tretes_de_la_llista_no_es_baixen(en_festa):
    from nucli import festa
    llista, comenca, espera = en_festa
    llista += [_t("Una notrobada"), _t("Una altra notrobada", "Pep")]
    comenca()
    espera(lambda e: len(e) == 2 and all(p["estat"] == festa.NO_TROBADA for p in e.values()))
    del llista[0]
    espera(lambda e: e["Una notrobada"]["estat"] == festa.TRETA)
    clau = clau_canco("Pep", "Una altra notrobada")
    assert festa.ordena(clau, "treu")
    espera(lambda e: e["Una altra notrobada"]["estat"] == festa.TRETA)
    time.sleep(1.5)                                      # encara es a la llista, pero no la vols
    assert festa.estat()["peticions"][clau]["estat"] == festa.TRETA
    assert festa.ordena(clau, "torna")
    espera(lambda e: e["Una altra notrobada"]["intents"] >= 1)


def test_festa_sense_soulseek_no_gasta_intents(en_festa, monkeypatch):
    from nucli import festa, soulseek
    monkeypatch.setattr(soulseek, "SENSE_ENTRAR", 0.5)
    monkeypatch.setenv("FALS_SENSE", "1")
    llista, comenca, espera = en_festa
    llista.append(_t("Una"))
    f = comenca()
    fi = time.time() + 10
    while time.time() < fi and not (festa.estat() or {}).get("avis_ss"):
        time.sleep(0.1)
    e = festa.estat()
    assert "Soulseek" in e["avis_ss"] and f.estat == "corrent"
    p = list(e["peticions"].values())[0]
    assert p["estat"] == festa.PENDENT and p["intents"] == 0


def test_festa_continua_passada_la_mitjanit(entorn, monkeypatch):                    # noqa: F811
    from nucli import festa
    cfg = config.carrega()
    ara = [time.mktime((2026, 12, 31, 23, 0, 0, 0, 0, -1))]
    real = time.strftime
    monkeypatch.setattr(festa, "time", type("T", (), {
        "time": staticmethod(lambda: ara[0]), "strftime": staticmethod(lambda f: real(f, time.localtime(ara[0])))}))
    e = festa.nova_o_continua(cfg, "L", "Festa")
    e["peticions"]["x"] = {"estat": "llesta"}
    festa._desa(e)
    ara[0] += 2 * 3600                                     # la 1 de la matinada: abans en comencava una de buida
    assert festa.nova_o_continua(cfg, "L", "Festa")["data"] == "2026-12-31"
    assert not festa.pot_continuar(festa.estat(), "UNA ALTRA")
    n = festa.nova_o_continua(cfg, "L", "Festa", nova=True)
    assert n["data"] == "2027-01-01" and not n["peticions"]
    n["peticions"]["y"] = {}
    festa._desa(n)
    ara[0] += 3600
    n2 = festa.nova_o_continua(cfg, "L", "Festa", nova=True)
    n2["peticions"]["z"] = {}
    festa._desa(n2)
    assert n2["data"] == "2027-01-01 02h00" and festa.nova_o_continua(cfg, "L", "Festa")["data"] == n2["data"]
    ara[0] += 20 * 3600
    assert not festa.pot_continuar(festa.estat())
