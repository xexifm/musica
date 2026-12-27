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


# ---------------------------------------------------------------------------
#  Despres de la festa: passar-les a la col.leccio
# ---------------------------------------------------------------------------
def _a_la_festa(k, artista, titol, mp3, data="2026-12-27", genere="Automatic", sid="", **camps):
    from nucli import etiquetes
    p = os.path.join(k["coleccio"], "Festa", data, "%s - %s.mp3" % (artista, titol))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    shutil.copy(mp3, p)
    etiquetes.escriu_nova(p, artista, titol, "2008", None)
    etiquetes.escriu_camps(p, dict({"genere": genere}, **camps))
    if sid:
        biblioteca.desa_sid(p, sid)
    return p


def _estat_festa(ps):
    """festa.json amb aquestes peticions ja baixades."""
    from nucli import festa
    pets = {}
    for p in ps:
        art, tit = biblioteca.art_tit(p)
        pets[clau_canco([art], tit)] = {"id": "sp-" + tit, "title": tit, "artists": [art], "year": "2008", "cover": "",
                                        "dur": 8, "estat": festa.LLESTA, "intents": 1, "path": p}
    festa._desa({"data": "2026-12-27", "llista": "L", "carpeta": os.path.dirname(ps[0]), "peticions": pets, "ordre": list(pets)})


@pytest.fixture
def despres(entorn, monkeypatch):                                                    # noqa: F811
    from nucli import dades
    monkeypatch.setattr(dades, "any_de_debo", lambda a, t, y, d=0: "1983")
    return config.carpetes()


def test_passar_la_bona_va_a_noves_i_la_dolenta_es_torna_a_buscar(despres, mp3_bo, mp3_tallat):
    from nucli import accions, festa
    from nucli.feines import Feina
    k = despres
    bona = _a_la_festa(k, "Algu", "Una bona", mp3_bo, sid="spbona")
    dolenta = _a_la_festa(k, "Algu", "Una dolenta", mp3_tallat, genere="House", energia="+4")   # el genere, l'has posat tu
    _a_la_festa(k, "Algu", "No la vull", mp3_bo)
    _estat_festa([bona, dolenta])
    assert [x["titol"] for x in accions.festa_fitxers()["cancons"]] == ["No la vull", "Una bona", "Una dolenta"]
    f = Feina("festa_passa", "Passar")
    r = accions.festa_passa(f, [bona, dolenta])
    log = "\n".join(f.log)
    nb, nd = (os.path.join(k["noves"], os.path.basename(p)) for p in (bona, dolenta))
    assert [x["path"] for x in r["passades"]] == [nb] and [x["path"] for x in r["fets"]] == [nd], log
    assert not os.path.exists(bona) and not os.path.exists(dolenta)
    e, d = biblioteca.info(nb), biblioteca.info(nd)
    assert (e["g"], e["y"], e["sid"]) == ("", "1983", "spbona")          # sense "Automatic", amb l'any de la canco
    assert (d["g"], d["al"], d["sid"]) == ("House", "+4", "sp-Una dolenta") and biblioteca.khz_de(nd) >= 19
    assert os.listdir(os.path.join(config.carpeta_dades(), "paperera")) == ["Algu - Una dolenta.mp3"]
    assert {p["path"] for p in festa.estat()["peticions"].values()} == {nb, nd}
    assert [x["titol"] for x in accions.festa_fitxers()["cancons"]] == ["No la vull"]


def test_passar_si_no_n_hi_ha_cap_de_millor_es_queda(despres, mp3_tallat):
    from nucli import accions
    from nucli.feines import Feina
    p = _a_la_festa(despres, "Algu", "Una notrobada", mp3_tallat)
    config.actualitza({"fonts": {"cerca_simple": False}})
    r = accions.festa_passa(Feina("festa_passa", "Passar"), [p])
    assert os.path.isfile(p) and not r["passades"] and not r["fets"]
    assert [t["title"] for t in r["fallats"]] == ["Una notrobada"]


def test_passar_no_toca_les_de_fora_ni_les_que_ja_tens(despres, mp3_bo):
    from nucli import accions, etiquetes
    from nucli.feines import Feina
    k = despres
    p = _a_la_festa(k, "Algu", "Una meva", mp3_bo)
    fora = os.path.join(k["coleccio"], "Algu - Una meva.mp3")
    shutil.copy(mp3_bo, fora)
    etiquetes.escriu_nova(fora, "Algu", "Una meva", "2008", None)
    assert accions.festa_fitxers()["cancons"][0]["tens"] == fora
    r = accions.festa_passa(Feina("festa_passa", "Passar"), [p, fora])
    assert os.path.isfile(p) and os.path.isfile(fora) and not r["passades"]
    assert [x["path"] for x in r["ja_hi_son"]] == [fora]


def test_passar_una_per_triar_treu_la_de_la_festa(despres, mp3_bo, mp3_tallat):
    """Si surt a Per triar, la copia de la festa se'n va quan en tries una (no abans)."""
    from nucli import accions, opcions
    from nucli.comu import track_publica
    from nucli.feines import Feina
    p = _a_la_festa(despres, "Algu", "Una per triar", mp3_tallat)
    _estat_festa([p])
    from nucli import festa
    t = festa._track_de(p, list(festa.estat()["peticions"].values()), None)
    op = os.path.join(opcions.dir_opcions(), "opcio.mp3")
    shutil.copy(mp3_bo, op)
    opcions.registra("b:" + t["clau"], "baixar", track_publica(t), [{"path": op, "nom_original": "Una per triar.mp3", "cerca": "x"}])
    assert os.path.isfile(p)
    r = accions.tria_opcio(Feina("tria_opcio", "Tria"), op)
    assert os.path.isfile(r["fets"][0]["path"]) and not os.path.exists(p)


def test_passar_pausada_continua_amb_les_que_falten(despres, mp3_bo):
    import api
    from nucli.feines import Feina
    a, b = _a_la_festa(despres, "Algu", "Una", mp3_bo), _a_la_festa(despres, "Algu", "Dues", mp3_bo)
    os.remove(a)                                   # (ja passada)
    f = Feina("festa_passa", "Passar")
    assert api._per_reprendre(f, (), {"paths": [a, b]}) == ((), {"paths": [b]})
    os.remove(b)
    assert api._per_reprendre(f, (), {"paths": [a, b]}) is None


def test_passar_una_de_192_es_torna_a_buscar_sense_escoltar_la(despres, mp3_bo, monkeypatch):
    from nucli import accions, festa
    from nucli.feines import Feina
    p = _a_la_festa(despres, "Algu", "Una de fluixa", mp3_bo)
    monkeypatch.setattr(festa, "_bitrate", lambda x: 192)
    r = accions.festa_passa(Feina("festa_passa", "Passar"), [p])
    assert not r["passades"] and [t["title"] for t in r["fets"]] == ["Una de fluixa"] and not os.path.exists(p)
