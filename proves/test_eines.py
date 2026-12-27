# -*- coding: utf-8 -*-
"""Les eines Remixos i Dades d'Spotify (estudi del 27/12/2026). La festa: test_festa.py."""
import json
import os
import shutil

import pytest

from nucli import accions, biblioteca, config, dades, etiquetes
from nucli.feines import Feina
from nucli.soulseek import Sockseek
from nucli.text import clau_canco, es_de_la_canco, remix_de
from test_baixar import entorn          # noqa: F401 - el sockseek fals


def _canco(carpeta, artista, titol, bo=None, any_="", nom=None):
    os.makedirs(carpeta, exist_ok=True)
    p = os.path.join(carpeta, nom or "%s - %s.mp3" % (artista, titol))
    shutil.copy(bo or os.environ["FALS_BO"], p)
    etiquetes.escriu_nova(p, artista, titol, any_, None)
    return p


def _res(usuari, nom, carpeta="Musica"):
    return {"usuari": usuari, "fitxer": "%s\\%s.mp3" % (carpeta, nom), "nom": nom + ".mp3", "mida": len(nom), "bitrate": 320,
            "durada": 0, "velocitat": 1.0, "lliure": True, "link": "slsk://%s/%s/%s.mp3" % (usuari, carpeta, nom)}


# ---------------------------------------------------------------------------
#  REMIXOS
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("artista, titol, nom, qui", [
    ("Fisher", "Losing It", "fisher_-_losing_it_(chris_lake_remix).mp3", {"chris", "lake"}),
    ("The Killers", "Mr. Brightside", "The Killers - Mr. Brightside (Jacques Lu Cont Remix)", {"jacques", "lu", "cont"}),
    ("Dua Lipa", "Don't Start Now", "Dua Lipa - Dont Start Now (Kungs Remix)", {"kungs"}),
    ("Avicii", "Levels - Radio Edit", "Avicii - Levels (Skrillex Remix)", {"skrillex"}),
    ("Fisher", "Losing It", "Fisher - Losing It (Carlos Afro Edit)", {"carlos", "afro"}),
])
def test_reconeix_els_remixos_d_una_canco(artista, titol, nom, qui):
    assert set(remix_de(nom, titol)) == qui and es_de_la_canco(nom, nom, artista, titol)


@pytest.mark.parametrize("artista, titol, nom", [
    ("Zedd", "Stay", "Sam Smith - Stay With Me (Rainer Remix)"),              # una altra canco
    ("Swedish House Mafia", "One", "Swedish House Mafia - One More Time (X Remix)"),
    ("Zedd", "Stay", "Rihanna - Stay (Branchez Bootleg)"),                    # mateix titol, un altre artista
    ("Fisher", "Losing It", "Fisher - Losing It (Radio Edit)"),               # no es cap remix
    ("Fisher", "Losing It", "Fisher - Losing It (Extended Mix)"),
    ("Avicii", "Levels", "Avicii - Levels (Live)"),
])
def test_el_que_no_es_un_remix_d_aquella_canco(artista, titol, nom):
    assert not (remix_de(nom, titol) and es_de_la_canco(nom, nom, artista, titol))


def test_un_remix_no_te_la_clau_de_l_original():
    """"Levels" i "Levels (Skrillex Remix)" a la mateixa llista: la segona sortia com a repetida."""
    assert clau_canco("Avicii", "Levels") != clau_canco("Avicii", "Levels (Skrillex Remix)")
    assert clau_canco("Avicii", "Levels") == clau_canco("Avicii", "Levels - Radio Edit")
    accions.ignora([{"title": "Levels (Skrillex Remix)", "artists": ["Avicii"], "clau": "avicii|levels"}])   # desada abans
    assert list(accions.ignorades()) == [clau_canco("Avicii", "Levels (Skrillex Remix)")]


def test_candidates_surten_les_radio_edit_i_es_reconeix_el_remix_mogut(entorn):       # noqa: F811
    k = config.carpetes()
    _canco(k["coleccio"], "Avicii", "Levels - Radio Edit")
    _canco(k["coleccio"], "Fisher", "Losing It")
    _canco(k["coleccio"], "Zedd", "Stay")
    _canco(k["coleccio"], "Avicii", "Levels (Skrillex Remix)")                       # ja mogut a 2 Musica
    x = _canco(k["coleccio"], "Chris Lake", "Una altra cosa (Remix)")               # l'artista es qui fa el remix
    biblioteca.desa_remix_de(x, clau_canco("Fisher", "Losing It"))
    c = {x["titol"]: x["te_remix"] for x in accions.candidates_remix(Feina("c", "c"))["cancons"]}
    assert c == {"Levels - Radio Edit": True, "Losing It": True, "Stay": False}
    config.actualitza({"etiquetes": {"prefix_remix": ""}})          # sense prefix no sortia CAP canco
    assert len(accions.candidates_remix(Feina("c", "c"))["cancons"]) == 3


def test_remixos_diferents_de_debo_i_no_els_que_ja_tens(entorn, monkeypatch):         # noqa: F811
    k = config.carpetes()
    p = _canco(k["coleccio"], "Fisher", "Losing It")
    _canco(k["coleccio"], "Fisher", "Losing It (Ja El Tinc Remix)")
    monkeypatch.setattr(Sockseek, "cerca", lambda self, q, tots_formats=False: [
        _res("a", "Fisher - Losing It (Chris Lake Remix)"), _res("b", "01 Losing It [Chris Lake Remix]", "Fisher"),
        _res("c", "fisher_losing_it_(chris_lake_remix)"), _res("a", "Fisher - Losing It (Ja El Tinc Remix)"),
        _res("a", "Fisher - Losing It (Pep Remix)"), _res("a", "Altres - Losing Italia (Nyap Remix)")])
    c = [x for x in accions.candidates_remix(Feina("c", "c"))["cancons"] if x["path"] == p]
    f = Feina("remixos", "p")
    r = accions.remixos(f, c, {"soundcloud": False})
    noms = [o["nom_original"] for o in r["per_triar"][0]["opcions"]]
    assert noms == ["Fisher - Losing It (Chris Lake Remix).mp3", "Fisher - Losing It (Pep Remix).mp3"], "\n".join(f.log)
    # si la mous de carpeta, no es torna a buscar: te opcions esperant
    nou = os.path.join(k["noves"], "Fisher - Losing It.mp3")
    os.makedirs(k["noves"], exist_ok=True)
    os.rename(p, nou)
    r2 = accions.remixos(Feina("remixos", "p"), [dict(c[0], path=nou)], {"soundcloud": False})
    assert r2["per_triar"] == [] and len(r2["esperant"]) == 1
    # el triat es diu com cal encara que el fitxer no porti etiquetes, i ja consta que en te
    t = accions.tria_opcio(Feina("t", "p"), r["per_triar"][0]["opcions"][0]["path"])
    assert t["fets"][0]["nom"] == "REMIX Fisher - Losing It (Chris Lake Remix).mp3"
    r3 = accions.remixos(Feina("remixos", "p"), [dict(c[0], path=nou)], {"soundcloud": False})
    assert r3["per_triar"] == [], "els descartats, el triat i els que ja tenies no es tornen a oferir"


def test_una_opcio_fallida_es_prova_d_un_altre_usuari(entorn, monkeypatch):          # noqa: F811
    k = config.carpetes()
    _canco(k["coleccio"], "Fisher", "Losing It")
    monkeypatch.setattr(Sockseek, "cerca", lambda self, q, tots_formats=False: [
        _res("dolent", "Fisher - Losing It (Pep Remix)"), dict(_res("bo", "Fisher - Losing It (Pep Remix)"), mida=99)])
    vell = Sockseek.baixa_link
    monkeypatch.setattr(Sockseek, "baixa_link", lambda self, link, d, timeout=None:
                        None if "dolent" in link else vell(self, link, d, timeout))
    c = accions.candidates_remix(Feina("c", "c"))["cancons"]
    r = accions.remixos(Feina("remixos", "p"), c, {"soundcloud": False})
    assert [o["usuari"] for o in r["per_triar"][0]["opcions"]] == ["bo"]


def test_els_de_soundcloud_tambe_es_trien(entorn, monkeypatch):                       # noqa: F811
    from nucli import soundcloud
    k = config.carpetes()
    _canco(k["coleccio"], "Fisher", "Losing It")
    monkeypatch.setattr(Sockseek, "cerca", lambda self, q, tots_formats=False: [])
    base = {"dur": 8, "caratula": "", "url": "u", "gate": "", "descarregable": True, "usuari": "DJ Pep"}
    monkeypatch.setattr(soundcloud, "cerca", lambda q, n=20: [
        dict(base, id=1, titol_sc="Fisher - Losing It (DJ Pep Bootleg) [FREE DL]", title="Losing It (DJ Pep Bootleg)", artists=["Fisher"]),
        dict(base, id=2, titol_sc="Fisher - Losing It (Gate Remix)", title="Losing It", artists=["Fisher"], descarregable=False, gate="http://g"),
        dict(base, id=3, titol_sc="Altres - Una altra (Remix)", title="Una altra", artists=["Altres"])])

    def baixa(r, d, ff=None, kbps=320):
        return shutil.copy(os.environ["FALS_BO"], os.path.join(d, "sc%d.mp3" % r["id"]))
    monkeypatch.setattr(soundcloud, "baixa", baixa)
    c = accions.candidates_remix(Feina("c", "c"))["cancons"]
    f = Feina("remixos", "p")
    r = accions.remixos(f, c, {"soundcloud": True})
    assert [len(g["opcions"]) for g in r["per_triar"]] == [1] and len(r["gates"]) == 1, "\n".join(f.log)
    t = accions.tria_opcio(Feina("t", "p"), r["per_triar"][0]["opcions"][0]["path"])
    assert t["fets"][0]["nom"] == "REMIX Fisher - Losing It (DJ Pep Bootleg).mp3"


# ---------------------------------------------------------------------------
#  DADES D'SPOTIFY
# ---------------------------------------------------------------------------
class SpFals:
    """Spotify: l'any es el de l'album (una reedicio)."""

    def __init__(self, any_="2008", falla=False):
        self.any_, self.falla, self.n = any_, falla, 0

    def cerca(self, q, limit=10):
        from nucli.spotify import ErrorSpotify
        self.n += 1
        if self.falla:
            raise ErrorSpotify(0, "sense connexio")
        return [{"id": "sp1", "title": "Billie Jean", "artists": ["Michael Jackson"], "year": self.any_, "cover": "", "dur": 0}]

    def canco(self, id_):
        self.n += 1
        return {"id": id_, "title": "Billie Jean", "artists": ["Michael Jackson"], "year": self.any_, "cover": "", "dur": 0}


@pytest.fixture
def dades_prova(tmp_path, monkeypatch):
    from nucli import etiquetar
    config.actualitza({"carpetes": {"base": str(tmp_path / "BASE")}})
    sp = SpFals()
    monkeypatch.setattr(etiquetar, "_spotify_si_pot", lambda f, c: sp)
    peticions = []

    def http(url, *a, **k):
        peticions.append(url)
        if "itunes" not in url:
            raise OSError("no")
        return json.dumps({"results": [{"trackName": "Billie Jean", "artistName": "Michael Jackson",
                                        "releaseDate": "1982-11-30T08:00:00Z", "trackTimeMillis": 8000}]}).encode()
    monkeypatch.setattr(dades, "_http", http)
    return config.carpetes(), sp, peticions


def _proposa(camps=("any",), quina="noves"):
    f = Feina("e", "prova")
    return accions.etiquetar_proposa(f, quina, list(camps)), f


def test_l_any_es_el_de_la_canco_i_nomes_si_es_mes_antic(dades_prova, mp3_bo):
    k, sp, _pet = dades_prova
    a = _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "2008")
    b = _canco(k["remixos"], "REMIX Michael Jackson", "Billie Jean", mp3_bo, "")      # el prefix no fa nosa per buscar
    _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "1979", nom="x.mp3")       # el teu ja es mes antic
    r, _f = _proposa()
    assert {p["path"]: p["canvis"]["any"]["proposat"] for p in r["propostes"]} == {a: "1982", b: "1982"}
    assert all(p["canvis"]["any"]["font"] == "iTunes" and p["canvis"]["any"]["punts"] >= 7.5 for p in r["propostes"])


def test_en_baixar_l_any_no_es_el_d_una_reedicio(dades_prova):
    assert dades.any_de_debo("Michael Jackson", "Billie Jean", "2008") == "1982"
    assert dades.any_de_debo("Michael Jackson", "Billie Jean", "1980") == "1980"
    assert dades.any_de_debo("Un altre", "Una altra", "2020") == "2020"


def test_no_es_pregunta_dues_vegades_el_mateix(dades_prova, mp3_bo):
    k, sp, pet = dades_prova
    _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "2008")
    _proposa(("titol", "any", "caratula"))
    n, m = sp.n, len([u for u in pet if "itunes" in u])
    assert m == 1                                     # abans, dues (per al titol i per a l'any)
    r, _f = _proposa(("titol", "any", "caratula"))
    assert sp.n == n and len([u for u in pet if "itunes" in u]) == m and r["propostes"]


def test_la_que_ha_baixat_el_programa_es_busca_per_l_id(dades_prova, mp3_bo):
    k, sp, _pet = dades_prova
    p = _canco(k["noves"], "Michael Jackson", "El titol que hi he posat jo", mp3_bo, "2008")
    biblioteca.desa_sid(p, "sp1")
    sp.any_ = "2001"
    for _ in range(2):                                # (la segona, de la memoria)
        r, f = _proposa(("titol", "any"))
        c = r["propostes"][0]["canvis"]
        assert "titol" not in c and c["any"]["proposat"] == "2001" and c["any"]["punts"] == 10, "\n".join(f.log)


def test_si_una_font_falla_es_diu(dades_prova, mp3_bo, monkeypatch):
    k, sp, _pet = dades_prova
    sp.falla = True
    _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "2008")
    r, _f = _proposa()
    assert r["propostes"] and any("Spotify no ha contestat" in x for x in r["avisos"])
    # sense cap font: abans deia "Res a proposar: tot esta com toca"
    monkeypatch.setattr(dades, "_http", lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    for i in range(6):
        _canco(k["noves"], "Algu %d" % i, "Una %d" % i, mp3_bo)
    with pytest.raises(RuntimeError, match="connexió"):
        _proposa()


def test_una_caratula_mes_petita_no_es_proposa(dades_prova, mp3_bo, monkeypatch):
    import io
    from PIL import Image

    def imatge(mida, color):
        b = io.BytesIO()
        im = Image.new("RGB", (mida, mida), color)
        im.paste((255, 255, 255), (0, 0, mida // 2, mida // 3))
        im.save(b, "JPEG")
        return b.getvalue()
    k, _sp, _pet = dades_prova
    p = _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "1982")
    etiquetes.aplica(p, nova_caratula=imatge(1000, (200, 0, 0)))
    nova = [imatge(300, (0, 0, 120))]
    monkeypatch.setattr(dades, "busca_dades", lambda *a, info=None, **k: ("", nova[0], "caratula: Spotify"))
    assert _proposa(("caratula",))[0]["propostes"] == []
    nova[0] = imatge(1200, (0, 0, 120))
    assert _proposa(("caratula",))[0]["propostes"]


def test_desfer_diversos_lots_noms_i_caratules_sense_perdre_el_genere(dades_prova, mp3_bo):
    k, _sp, _pet = dades_prova
    a = _canco(k["noves"], "Michael Jackson", "billie jean", mp3_bo, "2008", nom="a.mp3")
    b = _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "2009", nom="b.mp3")

    class Prop:
        interna = {"caratules": {"c0": b"\xff\xd8una imatge"}}
        resultat = {"propostes": [
            {"path": a, "nom": "a.mp3", "remix": False, "es_nou": True, "canvis": {
                "titol": {"titol": "Billie Jean", "artista": "Michael Jackson"}, "any": {"proposat": "1982"}, "caratula": {"id": "c0"}}},
            {"path": b, "nom": "b.mp3", "remix": False, "es_nou": True, "canvis": {"any": {"proposat": "1982"}, "titol": {
                "titol": "Billie Jean", "artista": "Michael Jackson"}}}]}
    accions.etiquetar_aplica(Feina("a", "a"), Prop, [{"path": a, "titol": True, "any": True, "caratula": True}])
    accions.etiquetar_aplica(Feina("a", "a"), Prop, [{"path": b, "any": True, "titol": True}])
    na = os.path.join(k["noves"], "Michael Jackson - Billie Jean.mp3")
    assert os.path.isfile(na) and not os.path.exists(a)
    assert os.path.isfile(b), "ja n'hi ha una amb aquell nom: mai (2)"
    etiquetes.escriu_camps(na, {"genere": "Disco", "energia": "+4"})
    assert etiquetes.info_backup()["lots"] == 2
    etiquetes.desfes(Feina("d", "d"))
    assert etiquetes.any_i_caratula(b)[0] == "2009" and etiquetes.any_i_caratula(na)[0] == "1982"
    etiquetes.desfes(Feina("d", "d"))
    biblioteca._cau = None
    e = biblioteca.info(a)
    assert (e["t"], e["y"], e["g"], e["al"]) == ("billie jean", "2008", "Disco", "+4")
    assert etiquetes.any_i_caratula(a)[1] is None and etiquetes.info_backup() is None


def test_desfer_una_copia_de_la_versio_d_abans(dades_prova, mp3_bo):
    k, _sp, _pet = dades_prova
    p = _canco(k["noves"], "Michael Jackson", "Billie Jean", mp3_bo, "1982")
    etiquetes.escriu_camps(p, {"genere": "Disco"})
    config.escriu_json(etiquetes.ruta_backup(), {"quan": "ahir", "items": [
        {"path": p, "frames": {"TIT2": ["billie"], "TPE1": ["MJ"], "TCON": ["Pop"], "TDRC": ["2008"]}}]})
    assert etiquetes.info_backup() == {"quan": "ahir", "n": 1, "lots": 1}
    etiquetes.desfes(Feina("d", "d"))
    e = biblioteca.info(p)
    assert (e["a"], e["t"], e["y"], e["g"]) == ("MJ", "billie", "2008", "Disco")
