# -*- coding: utf-8 -*-
"""Les que treus de les llistes d'Spotify i encara tens al PC (demanat per l'usuari, 29/12/2026; regla 74)."""
import os

import pytest

from test_auditoria import _amb_llistes, _posa, _t, entorn  # noqa: F401
from nucli import accions, biblioteca, config, llistes, sistema, tretes
from nucli.feines import Feina

A, B, C = _t("a", "Fisher", "Losing It"), _t("b", "Avicii", "Levels"), _t("c", "Manel", "Teresa Rampell")


@pytest.fixture
def les_tres(entorn, mp3_bo, monkeypatch):  # noqa: F811
    col = config.carpetes()["coleccio"]
    for t in (A, B, C):
        _posa(os.path.join(col, "%s - %s.mp3" % (t["artists"][0], t["title"])), mp3_bo, t["artists"][0], t["title"])
    config.actualitza({"llistes": {"seleccionades": ["l1", "l2"], "noms": {"l1": "Estiu", "l2": "Festa major"}}})
    monkeypatch.setattr(sistema, "a_la_paperera", os.remove)

    def mira(l1, l2, ids=("l1", "l2")):
        _amb_llistes(monkeypatch, {"l1": l1, "l2": l2})
        accions.compara(Feina("compara", "p"), list(ids))
        return [x["title"] for x in tretes.pendents()]
    return mira


def _path(titol):
    return next(x["path"] for x in tretes.pendents() if x["title"] == titol)


def test_avisa_de_la_que_treus(les_tres):
    assert les_tres([A, B], [C]) == []                     # el primer cop no hi ha res amb que comparar
    assert les_tres([A], [C]) == ["Levels"]
    x = tretes.pendents()[0]
    assert x["llistes"] == ["Estiu"] and os.path.isfile(x["path"]) and x["lloc"] == os.path.basename(config.carpetes()["coleccio"])
    assert les_tres([A], [C]) == ["Levels"]                # segueix esperant que decideixis
    assert les_tres([A], [C, B]) == []                     # l'has tornat a posar: res a preguntar


def test_passar_les_a_una_altra_llista_no_es_treure_les(les_tres):
    les_tres([A, B], [C])
    assert les_tres([], [C, A, B]) == []                                  # una sola llista per a tot
    # ni canviar-la per una altra edicio de la mateixa canco
    assert les_tres([], [C, A, _t("b2", "Avicii", "Levels - Radio Edit")]) == []


def test_deixar_de_baixar_una_llista_no_es_treure_les(les_tres):
    les_tres([A, B], [C])
    config.actualitza({"llistes": {"seleccionades": ["l2"]}})
    assert les_tres([], [C], ids=["l2"]) == []


def test_una_llista_que_no_es_pot_llegir_no_diu_res(les_tres, monkeypatch):
    from nucli.spotify import ErrorSpotify, Spotify
    les_tres([A, B], [C])

    def falla(self, pid):
        if pid == "l1":
            raise ErrorSpotify(500, "ai")
        return [C], ""
    monkeypatch.setattr(Spotify, "cancons_llista", falla)
    accions.compara(Feina("compara", "p"), ["l1", "l2"])
    assert tretes.pendents() == []
    monkeypatch.setattr(Spotify, "cancons_llista", lambda self, pid: ([A], "nomes les 1 primeres de 2") if pid == "l1" else ([C], ""))
    accions.compara(Feina("compara", "p"), ["l1", "l2"])                    # a mitges, tampoc
    assert tretes.pendents() == []


def test_te_la_quedes_i_no_ho_torna_a_preguntar(les_tres):
    les_tres([A, B], [C])
    les_tres([A], [C])
    assert tretes.queda([tretes.pendents()[0]["clau"]]) == 0
    assert les_tres([A], [C]) == []
    les_tres([A, B], [C])
    assert les_tres([A], [C]) == ["Levels"]                                 # si la tornes a posar i a treure, si


def test_eliminar_la_no_la_ignora_per_sempre(les_tres):
    """Si un dia la tornes a posar a una llista es que la vols: s'ha de poder tornar a baixar."""
    les_tres([A, B], [C])
    les_tres([A], [C])
    p = _path("Levels")
    r = llistes.no_magrada(Feina("no_magrada", "p"), [p])
    assert r["fets"] == [p] and not os.path.exists(p) and tretes.pendents() == []
    assert llistes.ignorades() == {}
    # i una d'eliminada amb la paperera que encara es a la llista, com sempre: no es torna a baixar
    llistes.no_magrada(Feina("no_magrada", "p"), [os.path.join(config.carpetes()["coleccio"], "Fisher - Losing It.mp3")])
    assert len(llistes.ignorades()) == 1


def test_segueix_el_fitxer_i_no_s_espanta_sense_el_disc(les_tres):
    les_tres([A, B], [C])
    les_tres([A], [C])
    p = _path("Levels")
    nou = os.path.join(os.path.dirname(p), "Avicii - Levels (nou nom).mp3")
    os.rename(p, nou)
    biblioteca.mou_fitxer(p, nou)
    assert os.path.samefile(_path("Levels"), nou)
    col = config.carpetes()["coleccio"]
    os.rename(col, col + "_fora")
    assert tretes.pendents() == []
    os.rename(col + "_fora", col)
    assert len(tretes.pendents()) == 1                                      # no s'ha perdut l'avis
    os.remove(nou)
    assert tretes.pendents() == []                                          # l'ha esborrada l'usuari amb l'explorador


def test_les_que_treus_d_una_llista_dj(les_tres, monkeypatch):
    """Abans la tornava a posar a la llista sense dir res."""
    from nucli import llistes_dj
    from nucli.spotify import Spotify
    les_tres([A, B], [C])
    for t in (A, B):
        biblioteca.desa_sid(os.path.join(config.carpetes()["coleccio"], "%s - %s.mp3" % (t["artists"][0], t["title"])), t["id"])
    config.escriu_json(llistes_dj._ruta_fetes(), {"House": {"id": "dj1", "nom": "DJ House", "quan": 1, "teves": ["a", "b"]}})
    monkeypatch.setattr(Spotify, "te_credencials", lambda self: True)
    dj = {"dj1": [A, dict(B, id="b-relligada")]}
    monkeypatch.setattr(Spotify, "cancons_llista", lambda self, pid: ({"l1": [A, B], "l2": [C], **dj}[pid], ""))

    def mira():
        accions.compara(Feina("compara", "p"), ["l1", "l2"])
        return tretes.pendents()
    assert mira() == []                                     # Spotify de vegades torna la mateixa canco amb un altre id
    dj["dj1"] = [A]
    x = mira()
    assert [(v["title"], v["llistes"], v["dj"]) for v in x] == [("Levels", ["DJ House"], True)]
    assert len(mira()) == 1                                 # encara es a l1: l'avis no se'n va sol
    assert tretes.queda([x[0]["clau"]]) == 0 and mira() == []
    # la llista es torna a omplir (hi torna) i la tornes a treure: es torna a preguntar, i si l'elimines no es torna a baixar
    config.escriu_json(llistes_dj._ruta_fetes(), {"House": {"id": "dj1", "nom": "DJ House", "quan": 9e9, "teves": ["a", "b"]}})
    p = mira()[0]["path"]
    llistes.no_magrada(Feina("no_magrada", "p"), [p])
    assert [v["titol"] for v in llistes.ignorades().values()] == ["Levels"]


def test_a_1_noves_abans_de_tenir_2_musica(les_tres):
    """El primer dia "2 Musica" encara no existeix: s'ha d'avisar igual (trobat al simulador)."""
    k = config.carpetes()
    les_tres([A, B], [C])
    os.rename(k["coleccio"], k["noves"]) if not os.path.isdir(k["noves"]) else [
        os.rename(os.path.join(k["coleccio"], x), os.path.join(k["noves"], x)) for x in os.listdir(k["coleccio"])] and os.rmdir(k["coleccio"])
    assert les_tres([A], [C]) == ["Levels"] and tretes.pendents()[0]["lloc"] == os.path.basename(k["noves"])
