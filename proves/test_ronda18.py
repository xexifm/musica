# -*- coding: utf-8 -*-
"""Triar entre les descartades per qualitat, un altre remix en "Tornar a buscar" i els reports del 27/12 (regla 66)."""
import os
import time

import pytest

from test_baixar import entorn          # noqa: F401 (fixture)
from test_eines import _canco, _res
from nucli import accions, baixar, biblioteca, config, empremta, feines, llistes, opcions, soulseek
from nucli.feines import Feina
from nucli.soulseek import Sockseek


def _t(titol, artista="Artista", dur=0):
    return {"artists": [artista], "title": titol, "year": "2020", "cover": "", "dur": dur, "id": ""}


def _amagats():
    d = config.carpetes()["confirmar"]
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


def test_les_de_menys_qualitat_es_poden_triar(entorn):  # noqa: F811
    f = Feina("baixar", "p")
    r = accions.baixar(f, [_t("Sempre Tallada"), _t("Bona")], {"soundcloud": False})
    log = "\n".join(f.log)
    assert len(r["fets"]) == 1 and r["fallats"] == [], log
    g, = r["per_triar"]
    assert all(o["fluixa"] and o["khz"] < 19 for o in g["opcions"]) and len(g["opcions"]) >= 1, log
    assert sorted(os.path.basename(o["path"]) for o in g["opcions"]) == _amagats(), "ni fitxers perduts ni opcions sense fitxer"
    assert any("Per triar" in x.get("despres", "") for x in r["rebutjats"])
    assert "menys qualitat" in open(f.report, encoding="utf-8").read()
    # mentre no la triis, no es torna a baixar
    assert accions.baixar(Feina("baixar", "p"), [_t("Sempre Tallada")], {"soundcloud": False})["demanades"] == []
    x = accions.tria_opcio(Feina("t", "p"), g["opcions"][0]["path"])["fets"][0]
    assert os.path.basename(x["path"]) == "Artista - Sempre Tallada.mp3" and _amagats() == []


def test_si_dius_que_cap_no_es_torna_a_oferir(entorn):  # noqa: F811
    g, = accions.baixar(Feina("baixar", "p"), [_t("Sempre Tallada")], {"soundcloud": False})["per_triar"]
    opcions.descarta([o["path"] for o in g["opcions"]])
    r = accions.baixar(Feina("baixar", "p"), [_t("Sempre Tallada")], {"soundcloud": False})
    noms = {opcions.nom_net(o["nom_original"]) for o in g["opcions"]}
    assert not noms & {opcions.nom_net(o["nom_original"]) for g2 in r["per_triar"] for o in g2["opcions"]}


def test_si_surt_una_de_bona_les_altres_no_queden_pel_mig(entorn):  # noqa: F811
    r = accions.baixar(Feina("baixar", "p"), [_t("Canco Fake")], {"soundcloud": False})
    assert len(r["fets"]) == 1 and r["per_triar"] == [] and _amagats() == []


def test_baixar_el_minim_a_mitja_baixada(entorn, monkeypatch):  # noqa: F811
    """Report del 27/12: de 19,5 a 19 a mitja feina. Al final, la que ara ja val va a 1 Noves sense preguntar."""
    config.actualitza({"qualitat": {"khz_minim": 19.5}})
    f = Feina("baixar", "p")
    fa, vist = baixar.ofereix_fluixes, []

    def final(*a):
        config.actualitza({"qualitat": {"khz_minim": 5}})
        vist.append(1)
        return fa(*a)
    monkeypatch.setattr(baixar, "ofereix_fluixes", final)
    r = accions.baixar(f, [_t("Sempre Tallada")], {"soundcloud": False})
    assert vist and len(r["fets"]) == 1 and r["per_triar"] == [] and _amagats() == [], "\n".join(f.log)
    assert any("per sota de 19.5)" in x["motiu"] for x in r["rebutjats"]), "abans hi deia 20"


def test_tornar_a_buscar_dona_la_que_millora_encara_que_no_arribi(entorn, monkeypatch):  # noqa: F811
    p = _canco(config.carpetes()["coleccio"], "Artista", "Tallada Sempre")
    biblioteca.desa_khz(p, 8.0)
    r = accions.millors(Feina("m", "p"), [p])
    g, = r["per_triar"]
    assert g["tipus"] == "millor" and all(o["fluixa"] and o["millor"] for o in g["opcions"])
    opcions.descarta([o["path"] for o in g["opcions"]])
    config.escriu_json(config.ruta_dades("opcions_vistes.json"), {})
    biblioteca.desa_khz(p, 18.9)                                     # la teva es millor que tot el que surt
    r = accions.millors(Feina("m", "p"), [p])
    assert r["per_triar"] == [] and len(r["sense"]) == 1 and _amagats() == []


def _remix(monkeypatch, res, so=lambda p: None):
    monkeypatch.setattr(Sockseek, "cerca", lambda self, q, tots_formats=False: res)
    monkeypatch.setattr(empremta, "calcula", lambda p, segons=600: os.path.basename(p))
    monkeypatch.setattr(empremta, "compara", lambda a, b: 0.05 if so(b) else 0.45)
    config.actualitza({"fonts": {"soundcloud": False}})


RES = [_res("a", "Fisher - Losing It (Chris Lake Remix)"), _res("b", "Losing It (Lake Remix) Fisher"),
       _res("a", "Fisher - Losing It (Pep Remix)"), _res("a", "Fisher - Losing It (Anna Remix)"), _res("a", "Fisher - Losing It")]


@pytest.mark.parametrize("titol", ["Losing It (REMIX Chris Lake)", "Losing It - Chris Lake Remix", "Losing It (Chris Lake Remix)"])
def test_tornar_a_buscar_un_remix_en_dona_un_altre(entorn, monkeypatch, titol):  # noqa: F811
    p = _canco(config.carpetes()["coleccio"], "Fisher", titol)
    # "Lake Remix" es el mateix amb un altre nom: es nota pel so
    _remix(monkeypatch, RES, so=lambda b: "(Lake Remix)" in b)
    f = Feina("m", "p")
    g, = accions.millors(f, [p])["per_triar"]
    assert g["tipus"] == "remix" and g["objectiu"]["canvia"] == p and g["objectiu"]["titol"] == "Losing It"
    noms = [o["nom_original"] for o in g["opcions"]]
    assert sorted(noms) == ["Fisher - Losing It (Anna Remix).mp3", "Fisher - Losing It (Pep Remix).mp3"], "\n".join(f.log)
    paperera = []
    monkeypatch.setattr("nucli.sistema.a_la_paperera", lambda x: (paperera.append(x), os.remove(x)))
    fet = accions.tria_opcio(Feina("t", "p"), next(o["path"] for o in g["opcions"] if "Pep" in o["path"]))["fets"][0]
    assert fet["nom"] == "Fisher - Losing It (REMIX Pep).mp3" and fet["canviat"] and paperera == [p]
    assert os.path.dirname(fet["path"]) == config.carpetes()["remixos"]
    # el que has canviat no es torna a baixar (si es a una llista) ni a oferir a Remixos; l'original, si
    ign = llistes.Ignorades()
    assert ign.te(_t("Losing It - Chris Lake Remix", "Fisher")) and not ign.te(_t("Losing It", "Fisher"))
    assert "chris lake" in opcions.vistes(g["grup"])


def test_un_altre_remix_i_et_quedes_tots_dos(entorn, monkeypatch):  # noqa: F811
    p = _canco(config.carpetes()["remixos"], "Fisher", "Losing It (REMIX Chris Lake)")
    _remix(monkeypatch, RES[2:3])
    g, = accions.millors(Feina("m", "p"), [p])["per_triar"]
    fet = accions.tria_opcio(Feina("t", "p"), g["opcions"][0]["path"], conserva=True)["fets"][0]
    assert os.path.isfile(p) and os.path.isfile(fet["path"]) and not llistes.ignorades()


def test_una_radio_edit_no_es_cap_remix(entorn, monkeypatch):  # noqa: F811
    p = _canco(config.carpetes()["coleccio"], "Fisher", "Losing It - Radio Edit")
    _remix(monkeypatch, RES)
    g, = accions.millors(Feina("m", "p"), [p])["per_triar"]
    assert g["tipus"] == "millor" and [o["nom_original"] for o in g["opcions"]] == ["Fisher - Losing It.mp3"]


def test_una_que_no_arriba_no_fa_esperar_quatre_minuts(entorn, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(soulseek, "SENSE_ARRIBAR", 2)
    f = Feina("x", "p")
    t0 = time.time()
    with Sockseek(f, config.carrega()) as ss:
        r = ss.baixa_links(["slsk://a/Una.mp3", "slsk://b/cuaplena.mp3"], str(tmp_path))
    assert list(r) == ["slsk://a/Una.mp3"] and time.time() - t0 < 30


@pytest.mark.parametrize("nom,si", [
    ("Tierra Santa - 03 - Sólo se vive una vez", True), ("129. Mónica Naranjo - Solo Se Vive Una Vez", True),
    ("03 - Solo se vive una vez", False), ("Solo se vive una vez", False), ("Solo Se Vive Una Vez - 3XL", False),
    ("Unknown Artist - Solo se vive una vez", False)])
def test_una_d_un_altre_artista_no_s_ofereix(nom, si):
    from nucli.text import keys_titol
    assert baixar.d_un_altre(nom + ".mp3", keys_titol("Solo Se Vive una Vez")) is si


def test_artista_titol_radio_edit_al_nom_del_fitxer():
    """"Fisher - Losing It - Chris Lake Remix.mp3" passava per l'original (i no es baixava mai), i la Radio Edit, per remix."""
    from nucli.text import remix_de, versio_de
    assert remix_de("Fisher - Losing It - Radio Edit") is None and versio_de("Fisher - Losing It - Radio Edit") == set()
    assert versio_de("Fisher - Losing It - Chris Lake Remix") == {"chris", "lake"}
    i = biblioteca.Index([("Fisher - Losing It - Chris Lake Remix.mp3", {})])
    assert i.busca(["Fisher"], "Losing It")[1] is False and i.busca(["Fisher"], "Losing It - Chris Lake Remix")[1] is True


def test_un_report_esborrat_mentre_es_llegeixen(tmp_path, monkeypatch):
    monkeypatch.setenv("MUSICA_DADES", str(tmp_path))
    monkeypatch.setattr(feines.os, "listdir", lambda d: ["un.txt"])
    assert feines.llista_reports() == []
