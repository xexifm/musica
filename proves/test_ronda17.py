# -*- coding: utf-8 -*-
"""Versions llargues al Comentari, "No m'agrada", l'energia +1 i el canvi de nom de la branca (regla 65)."""
import os
import subprocess

import pytest
from mutagen.id3 import COMM, ID3

import test_noms
from test_classifica import _mp3 as mp3
from test_llistes_dj import SpotifyFals, _t
from test_noms import F, _llista, _posa, carpetes          # noqa: F401 (fixture)
from nucli import baixar, biblioteca, classifica, config, etiquetes, llistes, llistes_dj, noms, noves, opcions, organitza, sistema
from nucli.text import es_llarga


@pytest.fixture(autouse=True)
def _m(mp3_bo):
    test_noms.MP3 = str(mp3_bo)


@pytest.mark.parametrize("nom,dur,si", [
    ("Levels (Extended Mix)", 340, True), ("Levels - Extended", 0, True), ("Losing It (Chris Lake Extended Remix)", 380, True),
    ("Show Me Love (Club Mix)", 400, True), ('Blue Monday (12" Version)', 450, True), ("Extended Mix", 300, True),
    ("Levels (Extended Mix)", 180, False), ("Levels - Radio Edit", 200, False), ("Levels (Extended Radio Edit)", 250, False),
    ("Extended Family", 300, False), ("Club Tropicana", 300, False), ("Levels", 400, False)])
def test_es_llarga(nom, dur, si):
    assert es_llarga(nom, dur) is si


def test_marca_conserva_el_comentari(carpetes):         # noqa: F811
    p = _posa(carpetes["noves"], "a.mp3", "A", "B")
    t = ID3(p)
    t.add(COMM(encoding=3, lang="eng", desc="", text="8A - bona per a l'estiu"))
    t.add(COMM(encoding=3, lang="eng", desc="iTunNORM", text="0000"))
    t.save(p, v2_version=3)
    assert etiquetes.marca_llarga(p) and etiquetes.comentari(p) == "Extended - 8A - bona per a l'estiu"
    assert not etiquetes.marca_llarga(p)                                   # no la posa dues vegades
    assert len(ID3(p).getall("COMM")) == 2
    assert etiquetes.marca_llarga(p, False) and etiquetes.comentari(p) == "8A - bona per a l'estiu"
    # treure la brossa no treu la marca, i la marca sola no es brossa
    etiquetes.marca_llarga(p)
    assert etiquetes.brossa(p) == ["COMM"]
    etiquetes.aplica(p, treu_brossa=True)
    assert etiquetes.comentari(p) == "Extended" and etiquetes.brossa(p) == []


def test_arreglar_els_noms_marca_les_llargues(carpetes, monkeypatch):         # noqa: F811
    k = carpetes
    monkeypatch.setattr(noms, "es_llarga", lambda x, d=0: es_llarga(x))       # (els mp3 de prova duren segons)
    a = _posa(k["coleccio"], "Avicii - Levels (Extended Mix).mp3", "Avicii", "Levels (Extended Mix)")
    b = _posa(k["coleccio"], "Fisher - Losing It.mp3", "Fisher", "Losing It")          # el nom ja es net: ho diu d'on ve
    biblioteca.info(b)
    biblioteca.desa_origen(b, "", "@@x\\Tech House\\Fisher - Losing It (Extended Mix).mp3")
    x = _llista()
    assert x[os.path.basename(a)]["llarga"] and x[os.path.basename(a)]["titol"] == "Levels"
    assert x[os.path.basename(b)]["llarga"] and not x[os.path.basename(b)]["titol"]
    noms.aplica(F(), [{"path": a}, {"path": b}])
    assert etiquetes.comentari(a) == etiquetes.comentari(b) == "Extended" and biblioteca.info(a)["t"] == "Levels"
    x = _llista()
    assert set(x) == {os.path.basename(a)} and not x[os.path.basename(a)]["llarga"]       # nomes en queda el nom del fitxer
    xml = open(organitza.exporta_rekordbox(F()), encoding="utf-8").read()
    assert xml.count('Comments="Extended"') == 2
    assert [f["llarga"] for f in organitza.per_moure(F())["files"]] == [True, True]
    etiquetes.desfes(F())
    assert etiquetes.comentari(a) == "" and biblioteca.info(a)["t"] == "Levels (Extended Mix)"


def test_en_baixar_i_en_substituir(carpetes, monkeypatch, tmp_path):         # noqa: F811
    k = carpetes
    for m in (baixar, noms):
        monkeypatch.setattr(m, "es_llarga", lambda x, d=0: es_llarga(x))
    monkeypatch.setattr(baixar.dades, "any_de_debo", lambda a, t, y, d: y)
    monkeypatch.setattr(baixar.dades, "busca_dades", lambda *a, **q: ("", None, ""))
    b = baixar.Baixada(F(), config.carrega())
    fora = tmp_path / "fora"
    fora.mkdir()
    f1 = _posa(str(fora), "x1.mp3", "", "")
    b.rutes["x1.mp3"] = "Music\\Avicii - Levels (Extended Mix).mp3"
    d = b.a_nou(f1, {"artists": ["Avicii"], "title": "Levels", "year": "2011"})
    assert os.path.basename(d) == "Avicii - Levels.mp3" and etiquetes.comentari(d) == "Extended"
    d2 = b.a_nou(_posa(str(fora), "x2.mp3", "", ""), {"artists": ["Fisher"], "title": "Losing It", "year": "2018"})
    assert etiquetes.comentari(d2) == ""
    # tornar a buscar: la marca es la del fitxer nou, no la del vell
    monkeypatch.setattr(noms, "_durada", lambda p: 200 if "nova" in p else 340)
    nova = _posa(k["confirmar"], "nova.mp3", "", "") if os.path.isdir(k["confirmar"]) else None
    if nova is None:
        os.makedirs(k["confirmar"], exist_ok=True)
        nova = _posa(k["confirmar"], "nova.mp3", "", "")
    opcions._substitueix(F(), {"grup": "m:x", "objectiu": {"path": d}, "opcions": [{"path": nova, "nom_original": "Avicii - Levels.mp3"}]}, nova)
    assert etiquetes.comentari(d) == "" and biblioteca.info(d)["t"] == "Levels"


def test_no_magrada(carpetes, monkeypatch):         # noqa: F811
    k = carpetes
    a = _posa(k["coleccio"], "Parcels - Free (REMIX Folamour).mp3", "Parcels", "Free (REMIX Folamour)")
    b = _posa(k["coleccio"], "Queen - Radio Ga Ga.mp3", "Queen", "Radio Ga Ga")
    c = _posa(k["coleccio"], "Queen - One Vision.mp3", "Queen", "One Vision")
    biblioteca.info(b)
    biblioteca.desa_sid(b, "sp-ga")
    paperera = []
    monkeypatch.setattr(sistema, "a_la_paperera", lambda p: (paperera.append(p), os.remove(p)))
    r = llistes.no_magrada(F(), [a, b, os.path.join(k["coleccio"], "ja no hi es.mp3")])
    assert r["fets"] == [a, b] and not os.path.exists(a) and not os.path.exists(b) and os.path.isfile(c)
    assert paperera == [a, b]

    class Sp:
        def __init__(self, *a):
            pass

        def cancons_llista(self, pid):
            return [_t("x1", "Parcels", "Free - Folamour Remix"), _t("sp-ga", "Queen", "Radio Ga Ga - Remastered 2011"),
                    _t("x2", "Queen", "Radio Ga Ga"), _t("x3", "Queen", "One Vision"), _t("x4", "Parcels", "Free"),
                    _t("x5", "Queen", "Innuendo")], ""
    monkeypatch.setattr(llistes, "Spotify", Sp)

    def falten():
        return {t["id"]: t["ignorada"] for t in llistes.compara(F(), ["L"])["llistes"][0]["falten"]}
    # la canco no torna, es digui com es digui a Spotify; les altres del mateix artista (i l'original del remix), si
    assert falten() == {"x1": True, "sp-ga": True, "x2": True, "x4": False, "x5": False}
    # recuperar-la des de Llistes, encara que alla es digui diferent
    llistes.ignora([_t("x1", "Parcels", "Free - Folamour Remix"), _t("sp-ga", "Queen", "Radio Ga Ga - Remastered 2011")], False)
    assert not any(falten().values()) and not llistes.ignorades()


def test_una_eliminada_se_n_va_de_la_llista_dj(tmp_path, monkeypatch, mp3_bo):
    base = tmp_path / "B"
    col = base / "2 Música"
    ps = {t: mp3(str(col / (t + ".mp3")), mp3_bo, "Fisher", t, "+4", "House") for t in ("Losing It", "Stop It", "Yeah")}
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": [{"nom": "House", "families": ["house"]}]}})
    monkeypatch.setattr(llistes_dj, "Spotify", SpotifyFals)
    monkeypatch.setattr(organitza, "_llistes_festa", lambda cfg, k: [])
    SpotifyFals.crides, SpotifyFals.llistes = [], {"PH": "DJ House"}
    for i, (t, p) in enumerate(ps.items()):
        biblioteca.info(p)
        biblioteca.desa_sid(p, "s%d" % i)
    config.escriu_json(llistes_dj._ruta_fetes(), {"House": {"id": "PH", "nom": "DJ House"}})
    a_ma = _t("ma", "Fisher", "Una altra")
    SpotifyFals.a_ma = {"DJ House": [a_ma]}
    try:
        def uris():
            SpotifyFals.crides = []
            llistes_dj.actualitza(F())
            u = [c[2]["uris"] for c in SpotifyFals.crides if c[0] == "PUT" and c[1].endswith("/items")][-1]
            ids = [x.rsplit(":", 1)[1] for x in u]
            SpotifyFals.a_ma = {"DJ House": [a_ma] + [_t(i, "Fisher", list(ps)[int(i[1])]) for i in ids if i != "ma"]}
            return sorted(ids)
        assert uris() == ["ma", "s0", "s1", "s2"]
        assert sorted(llistes_dj.llistes_fetes()["House"]["teves"]) == ["s0", "s1", "s2"]
        llistes.no_magrada(F(), [ps["Losing It"]])
        assert uris() == ["ma", "s1", "s2"]                 # la que hi has posat a ma es queda
        os.remove(ps["Yeah"])                              # esborrada amb l'explorador: tambe se'n va
        assert uris() == ["ma", "s1"]
    finally:
        SpotifyFals.a_ma = {}


def test_el_mes_u_no_es_com_sona(tmp_path, monkeypatch, mp3_bo):
    base = tmp_path / "B"
    col, nov = base / "2 Música", base / "1 Noves"
    for i in range(22):
        mp3(str(col / ("c%d.mp3" % i)), mp3_bo, "X", "C%d" % i, "+4")
    tanca = [mp3(str(col / ("t%d.mp3" % i)), mp3_bo, "X", "T%d" % i, "+1") for i in range(30)]
    n = mp3(str(nov / "n.mp3"), mp3_bo, "X", "N")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": []}})
    r = classifica.proposa(F(), ["noves", "coleccio"], camps=("energia",), totes_energia=True)
    assert r["apresos"]["energia"] == 22                    # de les 30 de tancar el set no n'apren
    per = {x["path"]: x["energia"]["proposat"] for x in r["propostes"]}
    assert per == {n: "+4"} and not set(tanca) & set(per)   # i no te les vol canviar mai
    assert classifica.decideix_energia({"+2": 0.4, "+3": 0.3, "+4": 0.3})[0] in classifica.ENERGIES_SO


def test_les_propostes_es_refan_quan_ha_apres_mes():
    ent = {"m": 1, "s": 2, "ll": "x", "quan": 9e12, "ap": 100, "energia": {"proposat": "+3"}}
    e = {"m": 1, "s": 2}
    assert noves._valida(ent, e, "x", 110) and not noves._valida(ent, e, "x", 200) and noves._valida(ent, e, "x")


def test_la_branca_passa_a_main(tmp_path, monkeypatch):
    """Una instal.lacio que segueix el nom vell de la branca ha de rebre les actualitzacions de main."""
    vella = "claude/wonderful-rubin-rrzc53"

    def git(d, *a):
        r = subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", "-C", str(d)] + list(a), capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()
    orig, pc = tmp_path / "orig", tmp_path / "pc"
    orig.mkdir()
    git(orig, "init", "-q", "-b", vella)
    git(orig, "commit", "-q", "--allow-empty", "-m", "u")
    git(tmp_path, "clone", "-q", str(orig), str(pc))
    monkeypatch.setattr(config, "ARREL_PROGRAMA", str(pc))
    assert sistema.hi_ha_actualitzacio() == 0 and git(pc, "branch", "--show-current") == vella      # encara no hi ha main
    git(orig, "checkout", "-q", "-b", "main")
    git(orig, "commit", "-q", "--allow-empty", "-m", "dos")
    assert sistema.hi_ha_actualitzacio() == 1 and sistema.canvis_nous() == ["dos"]
    assert git(pc, "branch", "--show-current") == "main" and git(pc, "rev-parse", "--abbrev-ref", "@{u}") == "origin/main"
    git(pc, "merge", "-q", "--ff-only", "@{u}")
    git(orig, "branch", "-D", vella)                        # el nom vell ja es pot esborrar
    git(pc, "fetch", "-q", "--prune", "origin")
    assert sistema.hi_ha_actualitzacio() == 0
