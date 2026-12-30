# -*- coding: utf-8 -*-
"""La finestra mes senzilla, fase 3 (regla 69): el buscador de dalt, els botons a la fila i la configuracio curta."""
import os
import re

from test_classifica import _mp3
from nucli import accions, biblioteca, cerca, config

ARREL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "web")


def _llegeix(*nom):
    return open(os.path.join(ARREL, *nom), encoding="utf-8").read()


def _biblioteca(tmp_path, mp3):
    base = tmp_path / "BASE"
    for d in ("1 Noves", "2 M\u00fasica", "_alternatives"):
        (base / d).mkdir(parents=True)
    config.actualitza({"carpetes": {"base": str(base)}})
    k = config.carpetes(config.carrega())

    def posa(carpeta, artista, titol):
        return _mp3(str(base / carpeta / ("%s - %s.mp3" % (artista, titol))), mp3, artista, titol, "+3", "House")
    r = {"noves": posa("1 Noves", "Queen", "Don't Stop Me Now"), "col": posa("2 M\u00fasica", "Queen", "Dont Stop"),
         "altra": posa("2 M\u00fasica", "Chimo Bayo", "As\u00ed Me Gusta A M\u00ed"), "stone": posa("2 M\u00fasica", "Pep", "Stone"),
         "one": posa("2 M\u00fasica", "Zed", "The One"), "amagada": posa("_alternatives", "Queen", "Dont Stop Alternativa")}
    biblioteca.escaneja([k["coleccio"], k["noves"], str(base / "_alternatives")])
    return r


def test_el_buscador_troba_el_que_ja_tens(tmp_path, mp3_tallat):
    r = _biblioteca(tmp_path, mp3_tallat)

    def paths(t):
        return [os.path.basename(x["path"]) for x in cerca.cerca_meva(t)["cancons"]]
    # l'apostrof i els accents no compten; primer la de la col.leccio; el que hi ha a les carpetes amagades no surt
    assert paths("dont stop") == [os.path.basename(r["col"]), os.path.basename(r["noves"])]
    assert paths("asi me gusta") == [os.path.basename(r["altra"])] == paths("gusta CHIMO")
    assert paths("one") == [os.path.basename(r["one"]), os.path.basename(r["stone"])]          # la paraula sencera, davant
    assert cerca.cerca_meva("  ") == {"total": 0, "cancons": []} and not paths("no hi es")
    os.remove(r["altra"])                                                                    # esborrada fa un moment
    assert cerca.cerca_meva("asi me gusta") == {"total": 0, "cancons": []}
    assert accions.cerca_meva is cerca.cerca_meva


def test_el_buscador_diu_quantes_n_hi_ha_encara_que_no_les_ensenyi_totes(tmp_path, mp3_tallat):
    _biblioteca(tmp_path, mp3_tallat)
    r = cerca.cerca_meva("e", 2)
    assert len(r["cancons"]) == 2 < r["total"]


def test_els_botons_son_a_la_fila_i_no_hi_ha_panell():
    """L'usuari (27/12/2026): el panell de la dreta "no m'aporta res"."""
    tot = "".join(_llegeix("js", x) for x in os.listdir(os.path.join(ARREL, "js")))
    assert not re.search(r"pintaPanell|triaCanco\(|id=\"panell\"|S\.venia|nomesPreferides", tot)
    assert re.search(r"botonsFila\b[^\n]*\n?[^\n]*\n?[^\n]*botonsFitxer\(", _llegeix("js", "taula.js"))


def test_el_menu_curt_i_les_opcions_de_sempre():
    html = _llegeix("index.html")
    assert re.findall(r'<a href="#" data-v="(\w+)"><', html)[:6] == ["inici", "noves", "moure", "llistes", "punxar", "cerca"]      # i, a dins, les altres (regla 71)
    assert "nav-mes" not in html and 'id="cd-text"' in html
    camps = re.findall(r'data-k="([\w.]+)"', _llegeix("js", "config.js"))
    assert len(camps) == len(set(camps))                # cap opcio repetida (es desa sola: la darrera guanyaria)
    for x in ("qualitat", "khz_minim", "soulseek.usuari", "spotify.client_id", "programada"):
        assert x in _llegeix("js", "config.js"), x
