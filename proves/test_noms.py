# -*- coding: utf-8 -*-
"""Els noms de les cancons (demanat per l'usuari, 27/12/2026; regla 64): "Artista - Titol", sense "Remastered", BPM...,
i els remixos "Artista - Titol (REMIX de qui)", al costat de l'original."""
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))

from nucli import a_spotify, biblioteca, classifica, config, etiquetes, noms, opcions, organitza      # noqa: E402
from nucli.feines import Feina                                                          # noqa: E402
from nucli.text import (art_tit_de_nom, artista_canco, clau_canco, nom_canco, remix_de, titols_canco,   # noqa: E402
                        versio_de)



def nom(artista, titol):
    a = artista_canco(artista, titol)
    return nom_canco(a, titols_canco(a, titol)[0])


@pytest.mark.parametrize("artista,titol,bo", [
    ("Van Morrison", "Moondance - 2013 Remaster", "Van Morrison - Moondance"),
    ("The Kinks", "Lola (2020 Stereo Remaster)", "The Kinks - Lola"),
    ("Avicii", "Levels - Radio Edit", "Avicii - Levels"),
    ("Kolter", "Trapped - Radio-Edit", "Kolter - Trapped"),
    ("John Summit", "La Danza (Extended Mix)", "John Summit - La Danza"),
    ("Massivedrum", "Oye Como Va (Clean Radio Edit) 126", "Massivedrum - Oye Como Va"),
    ("Redondo", "Inner Room (Clean) (Clean) 125", "Redondo - Inner Room"),
    ("Josh Ramz & VANDAM", "Magalenha (Clean Radio Edit) [www.dj-promo.org]", "Josh Ramz & VANDAM - Magalenha"),
    ("Bon Jovi", "It's My Life 128 BPM", "Bon Jovi - It's My Life"),
    ("Calvin Harris, Dua Lipa", "One Kiss (with Dua Lipa)", "Calvin Harris, Dua Lipa - One Kiss"),
    ("Beyoncé, JAŸ-Z", "Crazy In Love (feat. JAŸ-Z)", "Beyoncé, JAŸ-Z - Crazy In Love"),
    ("Dua", "Tema feat. Pep", "Dua - Tema feat. Pep"),                                  # el convidat no surt enlloc mes
    ("Simion", "Lost (feat Roland Clark - club mix)", "Simion - Lost (feat Roland Clark - club mix)"),
    ("Danza Invisible", "Sabor De Amor (, 1984)", "Danza Invisible - Sabor De Amor"),
    ("John Travolta", "You're The One That I Want - From “Grease”", "John Travolta - You're The One That I Want"),
    ("Sammy Virji (Original Mix)", "Sinking Sailor", "Sammy Virji - Sinking Sailor"),
    # el que es del titol, no es toca
    ("KC & The Sunshine Band", "(Shake, Shake, Shake) Shake Your Booty", "KC & The Sunshine Band - (Shake, Shake, Shake) Shake Your Booty"),
    ("Crystal Waters", "Gypsy Woman (She's Homeless) - Radio Edit", "Crystal Waters - Gypsy Woman (She's Homeless)"),
    ("Danny Ocean", "Stay (With Me)", "Danny Ocean - Stay (With Me)"),
    ("Prince", "1999", "Prince - 1999"), ("The xx", "Intro", "The xx - Intro"),
    ("New Order", "Blue Monday 1988", "New Order - Blue Monday 1988"),
    ("WILES (UK), Tough Love", "Feel It", "WILES (UK), Tough Love - Feel It"),
    ("Michel Teló", "Ai Se Eu Te Pego - Ao Vivo", "Michel Teló - Ai Se Eu Te Pego - Ao Vivo"),      # un directe es una altra cosa
    ("Кино", "Группа крови - Remastered", "Кино - Группа крови"),
    # remixos: al costat de l'original i de qui son
    ("Fisher", "Losing It (Chris Lake Remix)", "Fisher - Losing It (REMIX Chris Lake)"),
    ("REMIX Fisher", "Losing It (Chris Lake Remix)", "Fisher - Losing It (REMIX Chris Lake)"),
    ("Avicii", "Levels - Skrillex Remix", "Avicii - Levels (REMIX Skrillex)"),
    ("Archive", "Again (Maceo Plex Edit)", "Archive - Again (REMIX Maceo Plex)"),
    ("Adam F", "Circles (Oppidan Bootleg)", "Adam F - Circles (REMIX Oppidan)"),
    ("Maluma", "Hawái (Remix)", "Maluma - Hawái (REMIX)"),
    ("Parcels, Folamour", "Free - Folamour Remix", "Parcels - Free (REMIX Folamour)"),
    ("Kokiri", "Joy - Kokiri Remix", "Kokiri - Joy (REMIX Kokiri)"),
    ("BENNETT", "Vois sur ton chemin - Techno Mix", "BENNETT - Vois sur ton chemin"),
])
def test_el_nom(artista, titol, bo):
    assert nom(artista, titol) == bo
    a, t = bo.split(" - ", 1)
    assert nom(a, t) == bo                                                              # arreglar-la dos cops no canvia res


def test_el_programa_reconeix_els_noms_nous():
    n = "Fisher - Losing It (REMIX Chris Lake)"
    assert remix_de(n) == versio_de(n) == {"chris", "lake"} and remix_de("Fisher - Losing It (REMIX)") == {"remix"}
    assert clau_canco("Fisher", "Losing It (REMIX Chris Lake)") == clau_canco("Fisher", "Losing It - Chris Lake Remix")
    idx = biblioteca.Index([("/m/%s.mp3" % n, {"a": "Fisher", "t": "Losing It (REMIX Chris Lake)"})])
    assert idx.busca(["Fisher"], "Losing It (Chris Lake Remix)") == ("/m/%s.mp3" % n, True)
    assert idx.busca(["Fisher"], "Losing It")[1] is False and idx.busca(["Fisher"], "Losing It - Skrillex Remix")[1] is False
    assert biblioteca.Index([("/m/%s.mp3" % n, {})]).busca(["Fisher"], "Losing It - Chris Lake Remix")[1] is True
    # escrit a ma amb el REMIX davant del titol
    assert art_tit_de_nom("Fisher - REMIX Losing It.mp3") == ("Fisher", "Losing It (Remix)")
    sp = {"id": "x", "title": "Losing It - Chris Lake Remix", "artists": ["Fisher", "Chris Lake"], "dur": 200}
    assert a_spotify.troba(lambda q: [sp], "Fisher", "Losing It (REMIX Chris Lake)", 200)[1] == a_spotify.SEGURA
    # els remixos surten amb l'artista i el titol de l'original
    o = {"artista": "Fisher", "titol": "Losing It - Radio Edit"}
    assert opcions.nom_remix("/no/hi/es.mp3", "x\\03 fisher - losing it (Chris Lake Remix).mp3", o) == ("Fisher", "Losing It (Chris Lake Remix)")


# ---------------------------------------------------------------------------
@pytest.fixture
def carpetes(tmp_path, monkeypatch):
    monkeypatch.setenv("MUSICA_DADES", str(tmp_path / "dades"))
    config.actualitza({"carpetes": {"base": str(tmp_path / "m")}, "rekordbox": {"activa": False}})
    monkeypatch.setattr(biblioteca, "_cau", None, raising=False)
    monkeypatch.setattr(organitza.sistema, "a_la_paperera", lambda p: os.remove(p) or True)
    monkeypatch.setattr(classifica, "posa_al_dia", lambda f, paths: 0)
    from nucli import llistes_dj
    monkeypatch.setattr(llistes_dj, "actualitza", lambda f: None)
    k = config.carpetes()
    for c in ("noves", "remixos", "coleccio"):
        os.makedirs(k[c], exist_ok=True)
    return k


def _posa(carpeta, fitxer, artista, titol, segons=0, durades=None):
    p = os.path.join(carpeta, fitxer)
    shutil.copy(MP3, p)
    if artista or titol:
        etiquetes.escriu_nova(p, artista, titol, "2018", None)
    biblioteca.oblida(p)
    if durades is not None:
        durades[os.path.normcase(p)] = segons
    return p


MP3 = ""


@pytest.fixture(autouse=True)
def _mp3(mp3_bo):
    global MP3
    MP3 = str(mp3_bo)


def F():
    return Feina("noms_aplica", "p")


def _llista():
    k = config.carpetes()
    return {x["nom"]: x for x in noms.pendents(biblioteca.escaneja([k["noves"], k["coleccio"]], None))}


def test_arreglar_les_que_ja_tens_i_desfer(carpetes, monkeypatch):
    k = carpetes
    a = _posa(k["noves"], "Van Morrison - Moondance - 2013 Remaster.mp3", "Van Morrison", "Moondance - 2013 Remaster")
    b = _posa(k["remixos"], "REMIX Fisher - Losing It (Chris Lake Remix).mp3", "REMIX Fisher", "Losing It (Chris Lake Remix)")
    c = _posa(k["coleccio"], "Avicii - Levels - Radio Edit.mp3", "Avicii", "Levels - Radio Edit")
    _posa(k["coleccio"], "ABBA - Mamma Mia.mp3", "ABBA", "Mamma Mia")
    _posa(k["coleccio"], "ABBA - Waterloo - Remastered (2).mp3", "ABBA", "Waterloo")     # te el seu propi boto
    d = _posa(k["coleccio"], "Dov'è Liana - Perché (Original Mix).mp3", "", "")          # sense etiquetes
    g = _posa(k["coleccio"], "Bona - Canco - Remastered.mp3", "Unknown", "Track 01")      # l'etiqueta parla d'una altra cosa
    fes = os.path.join(k["coleccio"], "Festa", "2026-12-24")
    os.makedirs(fes)
    _posa(fes, "Queen - Radio Ga Ga - Remastered 2011.mp3", "Queen", "Radio Ga Ga - Remastered 2011")
    etiquetes.escriu_camps(c, {"genere": "House", "energia": "+4"})
    biblioteca.oblida(c)
    biblioteca.info(c)
    biblioteca.desa_sid(c, "sp1")
    x = _llista()
    assert {n: v["nou"] for n, v in x.items()} == {
        os.path.basename(a): "Van Morrison - Moondance.mp3", os.path.basename(b): "Fisher - Losing It (REMIX Chris Lake).mp3",
        os.path.basename(c): "Avicii - Levels.mp3", os.path.basename(d): "Dov'è Liana - Perché.mp3",
        os.path.basename(g): "Bona - Canco.mp3"}
    assert x[os.path.basename(b)]["artista"] == "Fisher" and x[os.path.basename(b)]["titol"] == "Losing It (REMIX Chris Lake)"
    assert not x[os.path.basename(g)]["titol"] and not x[os.path.basename(g)]["artista"]
    # a 2 Musica nomes l'etiqueta: el fitxer es queda on era i el rekordbox el segueix trobant
    f = F()
    r = noms.aplica(f, [{"path": a, "fitxer": True}, {"path": b, "fitxer": True}, {"path": c, "fitxer": False}])
    assert len(r["fets"]) == 3 and not r["no"], "\n".join(f.log)
    e = biblioteca.info(c)
    assert os.path.isfile(c) and (e["t"], e["g"], e["al"], biblioteca.sid_de(c)) == ("Levels", "House", "+4", "sp1")
    nb = os.path.join(k["remixos"], "Fisher - Losing It (REMIX Chris Lake).mp3")
    assert biblioteca.art_tit(nb) == ("Fisher", "Losing It (REMIX Chris Lake)") and not os.path.exists(b)
    # i si ho vols, tambe el fitxer
    noms.aplica(F(), [{"path": c, "fitxer": True}])
    assert biblioteca.sid_de(os.path.join(k["coleccio"], "Avicii - Levels.mp3")) == "sp1"
    assert set(_llista()) == {os.path.basename(d), os.path.basename(g)}
    # desfer: primer l'ultim, despres els altres tres
    etiquetes.desfes(F())
    assert os.path.isfile(c) and biblioteca.info(c)["t"] == "Levels" and biblioteca.info(c)["g"] == "House"
    etiquetes.desfes(F())
    assert os.path.isfile(a) and os.path.isfile(b) and biblioteca.art_tit(b) == ("REMIX Fisher", "Losing It (Chris Lake Remix)")
    assert biblioteca.info(c)["t"] == "Levels - Radio Edit" and biblioteca.info(c)["g"] == "House"


def test_la_curta_i_la_llarga_no_es_trepitgen(carpetes, monkeypatch):
    k, dur = carpetes, {}
    monkeypatch.setattr(noms, "_durada", lambda p: dur.get(os.path.normcase(p), 0))
    from nucli import comu
    monkeypatch.setattr(comu, "_durada", lambda p: dur.get(os.path.normcase(p), 0))
    monkeypatch.setattr(comu, "_espectre", lambda *a: None)
    curta = _posa(k["coleccio"], "Avicii - Levels.mp3", "Avicii", "Levels", 200, dur)
    # una de nova: la mateixa / una altra versio
    assert noms.on_va(k["coleccio"], "Avicii", "Levels - Radio Edit", dur=203) == (curta, "Levels", True)
    p, t, hi_es = noms.on_va(k["coleccio"], "Avicii", "Levels (Extended Mix)", dur=340)
    assert (os.path.basename(p), t, hi_es) == ("Avicii - Levels (Extended Mix).mp3", "Levels (Extended Mix)", False)
    # moure: abans la llarga hauria anat a la paperera (o la curta), per tenir el mateix nom
    llarga = _posa(k["noves"], "Avicii - Levels.mp3", "Avicii", "Levels", 340, dur)
    r = organitza.mou(F(), [llarga])
    assert r["moguts"] == 1 and r["repetides"] == 0
    assert sorted(os.listdir(k["coleccio"])) == ["Avicii - Levels (Original).mp3", "Avicii - Levels.mp3"]
    # arreglar dos noms que donarien el mateix
    x = _posa(k["noves"], "Fisher - Losing It.mp3", "Fisher", "Losing It", 200, dur)
    y = _posa(k["noves"], "Fisher - Losing It (Extended Mix).mp3", "Fisher", "Losing It (Extended Mix)", 360, dur)
    z = _posa(k["noves"], "Fisher - Losing It - Radio Edit.mp3", "Fisher", "Losing It - Radio Edit", 201, dur)
    r = noms.aplica(F(), [{"path": y, "fitxer": True}, {"path": z, "fitxer": True}])
    assert os.path.isfile(x) and os.path.isfile(y) and os.path.isfile(z)
    assert [n["nom"] for n in r["no"]] == [os.path.basename(z)] and "Duplicats" in r["no"][0]["motiu"]
    assert biblioteca.info(y)["t"] == "Losing It (Extended Mix)"
