# -*- coding: utf-8 -*-
"""Genere i energia proposats: families, agrupar en 8-10, veins i aplicar."""
import os
import shutil
import subprocess

import pytest
from collections import Counter

from mutagen.id3 import ID3, TALB, TCON

from conftest import _ffmpeg
from nucli import biblioteca, classifica, config, etiquetes
from nucli.feines import Feina


def test_families():
    f = classifica.familia
    assert f("Tech House") == "tech_house" and f("deep house") == "deep_house"
    assert f("house") == "house" and f("melodic techno") == "melodic" and f("techno") == "techno"
    assert f("latin trap") == "reggaeton" and f("trap") == "hiphop" and f("rap") == "hiphop"
    assert f("rumba catalana") == "catala" and f("catalan pop") == "catala"
    assert f("garage rock") == "rock" and f("uk garage") == "bass"
    assert f("dance pop") == "pop" and f("dance") == "edm"
    assert f("seen live") is None and f("80s") is None and f("parapop") is None
    # report del 14/12 (estils de Discogs): SFDK a Techno, Coldplay i Manel a Rock,
    # Vengaboys a House, Bob Marley a Urba
    assert f("Hardcore Hip-Hop") == "hiphop" and f("Hardcore") == "trance" and f("Post-Hardcore") == "rock"
    assert f("Pop Rock") == "pop" and f("Indie Pop") == "pop" and f("Ballad") == "pop"
    assert f("Alternative Rock") == "rock" and f("Indie Rock") == "rock"
    assert f("Euro House") == "edm" and f("Italodance") == "edm" and f("Makina") == "trance"
    assert f("Acid House") == "house" and f("Dub Techno") == "techno" and f("Hi NRG") == "disco"
    assert f("Reggae") == "reggae" and f("Ska") == "reggae" and f("Dancehall") == "afro"
    assert f("Rap/Hip Hop") == "hiphop" and f("Funk / Soul") == "disco" and f("Folk, World, & Country") == "other"


def test_agrupa_8_a_10_ben_diferents():
    comptes = {"tech_house": 600, "deep_house": 150, "house": 300, "melodic": 120, "techno": 140,
               "reggaeton": 480, "latin": 90, "pop": 400, "catala": 210, "disco": 160, "rock": 120,
               "hiphop": 100, "rnb": 30, "afro": 25, "chill": 40, "trance": 10, "other": 8}
    g = classifica.agrupa(comptes)
    assert 8 <= len(g) <= 10, g
    noms = [x["nom"] for x in g]
    assert len(set(noms)) == len(noms)
    tot = [k for x in g for k in x["families"]]
    # cap familia es perd, i les que ara no te van amb la que mes s'hi assembla ("Altres" no es
    # barreja mai amb un genere de debo: amb 8 cancons de 3.000 no surt)
    assert sorted(tot + ["other"]) == sorted(classifica.NOM_FAMILIA)
    assert "afro_house" in next(x for x in g if "tech_house" in x["families"])["families"]
    # els que es trepitgen van junts, encara que un sigui molt mes gran
    house = next(x for x in g if "tech_house" in x["families"])
    assert {"deep_house", "house"} <= set(house["families"]) and house["nom"] == "House"
    # cap parella de generes de la mateixa familia gran
    for i, a in enumerate(g):
        for b in g[i + 1:]:
            assert classifica._dist_grups(a, b) > 1, (a["nom"], b["nom"])
    # el nombre de cancons no decideix: el catala i els generes ben diferents, sols
    assert any(x["families"] == ["catala"] and x["nom"] == "Català" for x in g)


def test_agrupa_com_les_llistes_de_l_usuari():
    """Una col.leccio com la seva (27/12): Techno i Rock han de ser generes; un de 15 cancons, no.
       "Altres" (jazz, country) va a part i no gasta lloc."""
    g = classifica.agrupa({"reggaeton": 106, "latin": 44, "catala": 67, "chill": 74, "pop": 112, "rock": 68, "disco": 58,
                           "techno": 23, "tech_house": 23, "house": 33, "deep_house": 24, "afro_house": 18,
                           "melodic": 23, "edm": 40, "trance": 18, "bass": 12, "hiphop": 32, "rnb": 19, "afro": 12,
                           "reggae": 17, "other": 15})
    assert sorted(x["nom"] for x in g) == ["Altres", "Català", "Chill", "Disco", "EDM", "House", "Llatí", "Pop",
                                           "Rock", "Techno", "Urbà"]
    assert not classifica.avisos_noms(g)


def _mp3(path, origen, art, tit, energia="", genere=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    shutil.copy(origen, path)
    etiquetes.escriu_nova(path, art, tit, "2020", None)
    t = ID3(path)
    if energia:
        t.add(TALB(encoding=3, text=energia))
    if genere:
        t.add(TCON(encoding=3, text=genere))
    t.save(path)
    return path


@pytest.fixture(scope="module")
def to_greu(tmp_path_factory):
    p = str(tmp_path_factory.mktemp("so") / "greu.mp3")
    subprocess.run([_ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=80:duration=8",
                    "-af", "volume=0.05", "-ac", "2", "-codec:a", "libmp3lame", "-b:a", "320k", p], check=True)
    return p


def test_proposa_i_aplica(tmp_path, monkeypatch, mp3_bo, to_greu):
    base = tmp_path / "BASE"
    col, noves = base / "2 Música", base / "1 Noves"
    for i in range(12):
        _mp3(str(col / ("fort%d.mp3" % i)), mp3_bo, "Fisher", "Fort %d" % i, "+5", "Tech House")
        _mp3(str(col / ("suau%d.mp3" % i)), to_greu, "Txarango", "Suau %d" % i, "+2", "Català")
    for p in col.iterdir():                     # els ha posat l'usuari (dels que ja venien no se n'apren)
        biblioteca.desa_genere_teu(str(p), "Tech House" if p.name.startswith("fort") else "Català")
    a = _mp3(str(noves / "a.mp3"), mp3_bo, "Fisher", "Nova", genere="Deep House")
    b = _mp3(str(noves / "b.mp3"), to_greu, "Txarango", "Tranquil·la")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": [
        {"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]},
                                        {"nom": "Deep House", "families": ["deep_house"]},
                                        {"nom": "House", "families": ["house"]}]},
        {"nom": "Català", "families": ["catala"]}]}})
    tags = {"Fisher": {"tech house": 3, "house": 1}, "Txarango": {"catalan": 2, "reggae": 1}}
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: tags.get(art, {}))
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    monkeypatch.setitem(classifica.FONTS, "deezer", lambda *a: {})
    f = Feina("classifica", "prova")
    r = classifica.proposa(f, ["noves"])
    per = {os.path.basename(x["path"]): x for x in r["propostes"]}
    assert r["apresos"] == {"energia": 24, "genere": 24}, "\n".join(f.log)   # a.mp3 ja venia amb Deep House
    # dos nivells: genere House (llistes) > subgenere Tech House (etiqueta)
    assert per["a.mp3"]["genere"]["proposat"] == "Tech House" and per["a.mp3"]["genere"]["genere"] == "House"
    assert per["a.mp3"]["genere"]["punts_sub"] >= 7 and per["a.mp3"]["energia"]["proposat"] == "+5"
    assert r["arbre"][0] == {"nom": "House", "subs": ["Tech House", "Deep House", "House"]}
    assert per["b.mp3"]["genere"]["proposat"] == "Català" and per["b.mp3"]["energia"]["proposat"] == "+2"
    assert per["a.mp3"]["energia"]["punts"] >= 9 and per["b.mp3"]["genere"]["punts"] >= 7.5
    assert biblioteca.info(a).get("ft")                               # com sona, a la memoria
    # aplicar nomes el marcat; el descartat no es torna a proposar
    classifica.aplica(Feina("x", "prova"), [{"path": a, "genere": "Tech House", "energia": "+5"}],
                      [per["b.mp3"]["genere"]["descart"]])
    assert str(ID3(a)["TCON"]) == "Tech House" and str(ID3(a)["TALB"]) == "+5"
    assert biblioteca.info(a).get("ft")                               # no es perd en reescriure
    r2 = classifica.proposa(Feina("classifica", "prova"), ["noves"])
    per2 = {os.path.basename(x["path"]): x for x in r2["propostes"]}
    assert "a.mp3" not in per2 and "genere" not in per2["b.mp3"] and per2["b.mp3"]["energia"]["proposat"] == "+2"


def test_proposa_generes(tmp_path, monkeypatch, mp3_bo):
    base = tmp_path / "BASE"
    arts = {"A%d" % i: {"tech house": 3} for i in range(5)}
    arts.update({"B%d" % i: {"reggaeton": 2} for i in range(4)})
    arts.update({"C%d" % i: {"catalan": 2, "pop": 1} for i in range(3)})
    for art in arts:
        _mp3(str(base / "2 Música" / (art + ".mp3")), mp3_bo, art, "X")
    config.actualitza({"carpetes": {"base": str(base)}})
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: arts.get(art, {}))
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    r = classifica.proposa_generes(Feina("g", "prova"), ["coleccio"])
    noms = [g["nom"] for g in r["grups"]]
    assert noms[0] == "House" and "Llatí" in noms and "Català" in noms
    assert r["grups"][0]["exemples"][:1] == ["A0"]
    # el subgenere porta el nom del genere (llista intel.ligent "Genere conte House")
    assert [x["nom"] for x in r["grups"][0]["subgeneres"]] == ["Tech House"]
    assert [x["nom"] for x in next(g for g in r["grups"] if g["nom"] == "Llatí")["subgeneres"]] == ["Reggaeton Llatí"]
    desat = classifica.desa_generes([
        {"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]},
                                        {"nom": "Deep House", "families": ["deep_house", "tech_house"]}]},
        {"nom": "house", "families": []},
        {"nom": "Urbà", "families": ["reggaeton", "inventada"]}])
    assert desat == [{"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]},
                                                     {"nom": "Deep House", "families": ["deep_house"]}],
                      "families": ["tech_house", "deep_house"]},
                     {"nom": "Urbà", "subgeneres": [{"nom": "Urbà", "families": ["reggaeton"]}],
                      "families": ["reggaeton"]}]
    assert config.carrega()["classificacio"]["generes"] == desat
    m = classifica.mapa_etiquetes(desat)
    assert m["tech house"] == ("House", "Tech House") and m["house"] == ("House", "House")
    av = classifica.avisos_noms([{"nom": "Techno", "subgeneres": [{"nom": "Trance", "families": []}]},
                                 {"nom": "Pop", "subgeneres": [{"nom": "Pop", "families": []}]},
                                 {"nom": "Rock", "subgeneres": [{"nom": "Pop Rock", "families": []}]}])
    assert {(a["sub"], a["tipus"]) for a in av} == {("Trance", "falta"), ("Pop Rock", "altre")}


def test_font_que_falla_no_es_desa(monkeypatch):
    """Report de l'usuari: MusicBrainz caigut (503) i 608 de 828 cancons 'sense etiquetes',
       desat a la memoria per sempre. Ara: el que falla no es desa, una font que falla
       seguit es deixa estar, i MusicBrainz nomes es de reserva (Deezer respon per a gairebe tots)."""
    crides = Counter()

    def cau(*a):
        crides["mb"] += 1
        raise OSError("HTTP Error 503")
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", cau)
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    monkeypatch.setitem(classifica.FONTS, "deezer_discos", lambda art, *_: {"Dance": 1.0} if art == "Snap!" else {})
    f = Feina("generes_proposa", "prova")
    et = classifica.Etiquetes(f, config.carrega())
    assert et.artista("Snap!") == {"Dance": 1.0}             # Deezer: a MusicBrainz ni s'hi pregunta
    for a in ("Un", "Dos", "Tres", "Quatre", "Cinc"):
        assert et.artista(a) == {}
    assert et.artista("Un") == {} and crides["mb"] == classifica.SEGUITS_PER_PLEGAR   # deixa estar MB
    assert et.no_mirats == 5
    assert "snap!" in et.cau["fa"]["deezer_discos"] and "un" not in et.cau["fa"].get("musicbrainz", {})
    et.desa(forca=True)
    # la propera vegada nomes es torna a preguntar el que havia fallat
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: {"house": 1.0})
    monkeypatch.setitem(classifica.FONTS, "deezer_discos", lambda art, *_: 1 / 0)
    et2 = classifica.Etiquetes(None, config.carrega())
    assert et2.artista("Snap!") == {"Dance": 1.0} and et2.artista("Un") == {"house": 1.0}


def test_memoria_vella():
    """La memoria d'abans (tot barrejat): el que no es de Discogs es guarda com a 'antic';
       el que es va mirar a Discogs el 14/12 (amb estils d'altres artistes) es torna a mirar."""
    ruta = config.ruta_dades("generes_cau.json")
    config.escriu_json(ruta, {"v": 2, "a": {"vell": {}, "bo": {"house": 1}, "manel": {"Pop Rock": 2.5}},
                              "c": {"bo|x": {"house": 1}}, "dg": {"manel": 1}})
    et = classifica.Etiquetes(None, config.carrega())
    assert et.cau["fa"] == {} and et.cau["fc"]["antic"] == {"bo|x": {"house": 1}}
    assert et.cau["v"] == classifica.Etiquetes.V
    # v3 -> v4: MusicBrainz (podia ser un altre artista amb el mateix nom) i Deezer es tornen a mirar
    config.escriu_json(ruta, {"v": 3, "fa": {"musicbrainz": {"fisher": {"traditional pop": 2}}, "deezer_artista": {"fisher": {}},
                              "discogs": {"fisher": {"Tech House": 2}}}, "fc": {"itunes": {"fisher|x": {"House": 3}}}})
    et = classifica.Etiquetes(None, config.carrega())
    assert et.cau["fa"] == {"discogs": {"fisher": {"Tech House": 2}}} and et.cau["fc"]["itunes"]


def test_discogs(monkeypatch):
    """Discogs: estils dels discos de l'artista (no dels d'un altre amb nom semblant) i,
       amb el token posat despres, la memoria es completa un sol cop."""
    res = [{"title": "Fisher (3) - Losing It", "style": ["Tech House"], "genre": ["Electronic"]},
           {"title": "Fisher - Stop It", "style": ["Tech House", "House"], "genre": ["Electronic"]},
           {"title": "Fisherspooner - Emerge", "style": ["Electroclash"], "genre": ["Electronic"]},
           {"title": "Fisher Fuentes - Una", "style": ["Flamenco"], "genre": ["Latin"]},
           {"title": "Fisher & Chris Lake - Atmosphere", "style": ["Deep House"], "genre": ["Electronic"]}]
    tags = classifica._estils_discogs(res, "Fisher")
    assert tags["Tech House"] == 2.5 and "Electroclash" not in tags and "Flamenco" not in tags
    assert "Deep House" in tags                                  # col.laboracio: si
    rep = classifica.repartiment(tags)
    assert max(rep, key=rep.get) == "tech_house"
    assert classifica._artista_discogs("Fisher (3) - Losing It") == "fisher"
    m = classifica.es_el_mateix
    assert not m("manel fuentes", "Manel") and m("manel", "Manel")
    assert m("kc & the sunshine band", "KC", "KC & The Sunshine Band")
    assert m("earth, wind & fire", "Earth", "Earth, Wind & Fire")

    crides = Counter()

    def dg(token, art, complet=""):
        crides[art] += 1
        return {"Deep House": 2.5}
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: {"house": 1.0})
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    monkeypatch.setitem(classifica.FONTS, "discogs", dg)
    et = classifica.Etiquetes(None, config.carrega())
    assert et.artista("Kerri Chandler") == {"house": 1.0}            # sense token: no hi va
    et.desa(forca=True)
    config.actualitza({"classificacio": {"discogs_token": "tok"}})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: 1 / 0)   # ja no s'hi pregunta
    et2 = classifica.Etiquetes(None, config.carrega())
    assert et2.artista("Kerri Chandler") == {"house": 1.0, "Deep House": 2.5}   # completada
    et2.desa(forca=True)
    et3 = classifica.Etiquetes(None, config.carrega())
    assert et3.artista("Kerri Chandler") and crides["Kerri Chandler"] == 1     # un sol cop


def test_spotify_sense_estils(monkeypatch):
    """Spotify ja no dona estils a les apps noves: despres de 20 artistes sense res, no s'hi
       pregunta mes (ni la propera vegada); un 429 la deixa estar de seguida."""
    crides = Counter()

    def sp(s, art):
        crides["sp"] += 1
        return {}
    monkeypatch.setitem(classifica.FONTS, "spotify", sp)
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", lambda art: {"house": 1.0})
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    et = classifica.Etiquetes(None, config.carrega(), sp=object())
    for i in range(30):
        et.artista("Artista %d" % i)
    assert crides["sp"] == 20 and et.no_mirats == 0
    et.desa(forca=True)
    assert classifica.Etiquetes(None, config.carrega(), sp=object()).sp is None

    def sp429(s, art):
        crides["429"] += 1
        raise OSError("Spotify HTTP 429 Too Many Requests")
    monkeypatch.setitem(classifica.FONTS, "spotify", sp429)
    config.escriu_json(config.ruta_dades("generes_cau.json"), {})
    et = classifica.Etiquetes(None, config.carrega(), sp=object())
    for i in range(5):
        et.artista("Altre %d" % i)
    assert crides["429"] == 1


def test_reintenta_els_que_fallen(tmp_path, monkeypatch, mp3_bo):
    """L'usuari prefereix esperar: els artistes que han fallat (MusicBrainz saturat) es
       tornen a provar al final, i nomes ells."""
    base = tmp_path / "BASE"
    for art in ("A", "B", "C"):
        _mp3(str(base / "2 Música" / (art + ".mp3")), mp3_bo, art, "X")
    config.actualitza({"carpetes": {"base": str(base)}})
    crides = Counter()

    def mb(art):
        crides[art] += 1
        if art == "B" and crides[art] < 3:
            raise OSError("HTTP Error 503")
        return {"techno": 2}
    monkeypatch.setattr(classifica, "ESPERES_REINTENT", (0, 0, 0))
    monkeypatch.setitem(classifica.FONTS, "spotify", lambda sp, art: {})
    monkeypatch.setitem(classifica.FONTS, "musicbrainz", mb)
    monkeypatch.setitem(classifica.FONTS, "lastfm", lambda *a: {})
    f = Feina("g", "prova")
    r = classifica.proposa_generes(f, ["coleccio"])
    assert crides == {"A": 1, "B": 3, "C": 1} and r["no_mirats"] == 0 and r["sense"] == 0
    assert any("Torno a provar 1 artistes" in x for x in f.log)


def test_apple_music_per_canco(monkeypatch):
    """Apple Music dona el genere de cada canco: nomes si l'artista i el titol coincideixen."""
    resultats = {"results": [
        {"artistName": "Altre", "trackName": "Losing It", "primaryGenreName": "Pop"},
        {"artistName": "FISHER", "trackName": "Losing It (Extended Mix)", "primaryGenreName": "House"},
        {"artistName": "Fisher", "trackName": "Losing It", "primaryGenreName": "Dance"}]}
    monkeypatch.setattr(classifica, "_http_json", lambda url, timeout=15: resultats)
    monkeypatch.setattr(classifica, "_dorm", lambda s: None)
    t = classifica._tags_itunes
    assert t("Fisher", "Losing It") in ({"House": 3.0}, {"Dance": 1.0})
    assert t("Fisher", "Losing It (Extended Mix)") == {"House": 3.0}       # el remix/mix, si n'hi ha
    assert t("Ningu", "Losing It") == {}


def test_pistes_del_fitxer(tmp_path, monkeypatch, mp3_bo):
    """D'on es va baixar: el genere original i les carpetes de Soulseek."""
    p = str(tmp_path / "2 Música" / "x.mp3")
    _mp3(p, mp3_bo, "Tom Enzy", "El Alma")
    biblioteca.desa_origen(p, "Afro House", "g4b4g00l\\..\\selex_tagged\\House - Afro & Organic\\Tom Enzy - El Alma.mp3")
    pi = classifica.pistes_fitxer(p)
    assert classifica.familia("House - Afro & Organic") == "afro_house"
    assert set(pi) == {"Afro House", "House Afro & Organic"} and classifica.repartiment(pi) == {"afro_house": 1.0}
    # sobreviu a reescriure les etiquetes
    biblioteca.oblida(p)
    etiquetes.escriu_nova(p, "Tom Enzy", "El Alma", "2021", None)
    assert biblioteca.origen_de(p)["g"] == "Afro House"
    # la canco pesa mes que l'artista
    et = classifica.Etiquetes(None, config.carrega())
    monkeypatch.setattr(et, "artista", lambda a: {"tech house": 2.0})
    monkeypatch.setattr(et, "_consulta", lambda *a: False)
    r = classifica.rep_canco(et, "Tom Enzy", "El Alma", p)
    assert max(r, key=r.get) == "afro_house"
    assert classifica.familia("Melodic House & Techno") == "melodic" and classifica.familia("R&B/Soul") == "rnb"
