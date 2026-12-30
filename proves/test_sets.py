# -*- coding: utf-8 -*-
"""Punxar > Sets (regla 75): els BPM del rekordbox, la carpeta "Sets" del rekordbox.xml i els sets desats."""
import os
import shutil
import urllib.parse
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import pytest

from nucli import biblioteca, bpm_rekordbox, config, etiquetes, organitza, sets
from nucli.feines import Feina

GENERES = [{"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]}, {"nom": "House", "families": ["house"]}]},
           {"nom": "Llatí", "subgeneres": [{"nom": "Reggaeton Llatí", "families": ["reggaeton"]}]},
           {"nom": "Pop", "subgeneres": [{"nom": "Pop", "families": ["pop"]}]}]


@pytest.fixture()
def base(tmp_path, mp3_bo):
    b = tmp_path / "Música & més"
    config.actualitza({"carpetes": {"base": str(b)}, "classificacio": {"generes": GENERES}})
    k = config.carpetes()

    def posa(nom, titol, artista, genere="", energia="", any_="", carpeta="", sid="", llarga=False):
        p = os.path.join(k["coleccio"], carpeta, nom) if carpeta != "noves" else os.path.join(k["noves"], nom)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        shutil.copy(mp3_bo, p)
        etiquetes.escriu_nova(p, artista, titol, any_, None)
        etiquetes.escriu_camps(p, {c: v for c, v in (("genere", genere), ("energia", energia)) if v})
        if llarga:
            etiquetes.marca_llarga(p, True)
        if sid:
            biblioteca.desa_sid(p, sid)
        return p
    return posa


def F():
    return Feina("x", "x")


def _xml(ruta, files, producte="rekordbox", arrel="DJ_PLAYLISTS"):
    """Com l'exporta el rekordbox: file://localhost/C:/... amb %XX i &amp; a l'XML."""
    tr = "".join('<TRACK TrackID="%d" Name="%s" Artist="A" TotalTime="%s" AverageBpm="%s" Tonality="%s" Rating="%s" Location="%s">'
                 '<TEMPO Inizio="0.02" Bpm="%s"/></TRACK>' % (i, escape(os.path.basename(p)), d, b, k, r, escape(loc), b)
                 for i, (p, loc, d, b, k, r) in enumerate(files, 1))
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<%s Version="1.0.0"><PRODUCT Name="%s" Version="7.3.0"/>'
                 '<COLLECTION Entries="%d">%s</COLLECTION><PLAYLISTS><NODE Type="0" Name="ROOT"><NODE Name="x" Type="1">'
                 '<TRACK Key="1"/></NODE></NODE></PLAYLISTS></%s>' % (arrel, producte, len(files), tr, arrel))
    return str(ruta)


def _loc(p):
    return "file://localhost" + urllib.parse.quote(p, safe="/:")


# ------------------------------------------------------------------ els BPM
def test_rutes_de_windows_del_rekordbox():
    r = bpm_rekordbox.ruta_de("file://localhost/C:/Users/jo/M%C3%BAsica/2%20M%C3%BAsica/A%20%26%20B%20-%20100%25%20(R).mp3")
    assert bpm_rekordbox.clau_ruta(r) == bpm_rekordbox.clau_ruta("C:\\Users\\jo\\Música\\2 Música\\A & B - 100% (R).mp3")
    # el Mac i alguns programes escriuen l'accent a part: es la mateixa ruta
    assert bpm_rekordbox.clau_ruta("C:/Mu\u0301sica/a.mp3") == bpm_rekordbox.clau_ruta("c:\\M\u00fasica\\A.mp3")


def test_llegir_els_bpm(base, tmp_path):
    a = base("Beyoncé & JAY-Z - Déjà Vu 100%.mp3", "Déjà Vu", "Beyoncé", "Pop", "+4")
    b = base("Fisher - Losing It.mp3", "Losing It", "Fisher", "Tech House", "+5")
    c = base("Sense - BPM.mp3", "BPM", "Sense", "Pop", "+2")
    abans = {p: open(p, "rb").read() for p in (a, b, c)}
    x = _xml(tmp_path / "bpm.xml", [(a, _loc(a), 8, "99.90", "Bbm", 255), (b, _loc("/un/altre/lloc/Fisher - Losing It.mp3"), 8, "125.00", "8A", 102),
                                    ("z", _loc("C:/no/hi/es.mp3"), 8, "90.00", "", 0)])
    r = bpm_rekordbox.importa(F(), x)
    assert (r["total"], r["trobades"], r["sense"], r["pel_nom"], r["al_fitxer"]) == (3, 2, 1, 1, 3)
    assert r["exemples"] == [os.path.basename(c)]
    ps = {p["p"]: p for p in sets.pistes(F())["pistes"]}
    assert (ps[a]["b"], ps[a]["k"], ps[a]["r"]) == (99.9, "Bbm", 5) and (ps[b]["b"], ps[b]["k"], ps[b]["r"]) == (125, "8A", 2)
    assert not ps[c]["b"]
    assert {p: open(p, "rb").read() for p in (a, b, c)} == abans          # mai a les etiquetes (regla 4)
    # el que un altre fitxer no diu es conserva
    bpm_rekordbox.importa(F(), _xml(tmp_path / "bpm2.xml", [(a, _loc(a), 8, "0.00", "", 0), (c, _loc(c), 8, "101.00", "C", 0)]))
    ps = {p["p"]: p for p in sets.pistes(F())["pistes"]}
    assert ps[a]["b"] == 99.9 and ps[b]["b"] == 125 and ps[c]["b"] == 101


def test_el_fitxer_equivocat(base, tmp_path):
    base("a - b.mp3", "b", "a")
    propi = organitza.exporta_rekordbox(F())
    abans = open(propi, "rb").read()
    with pytest.raises(RuntimeError, match="que escriu el programa"):
        bpm_rekordbox.importa(F(), propi)
    copia = shutil.copy(propi, tmp_path / "copia.xml")
    with pytest.raises(RuntimeError, match="que escriu el programa"):
        bpm_rekordbox.importa(F(), str(copia))
    assert open(propi, "rb").read() == abans
    for nom, text in (("a.xml", "no soc cap xml"), ("b.xml", "<plist><dict/></plist>"), ("c.xml", "")):
        (tmp_path / nom).write_text(text)
        with pytest.raises(RuntimeError, match="no és un xml del rekordbox"):
            bpm_rekordbox.importa(F(), str(tmp_path / nom))
    p = _xml(tmp_path / "tallat.xml", [("a", _loc("/a.mp3"), 1, "1", "", 0)])
    open(p, "r+").truncate(os.path.getsize(p) - 60)
    with pytest.raises(RuntimeError, match="tallat o malmès"):
        bpm_rekordbox.importa(F(), p)
    with pytest.raises(RuntimeError, match="No puc obrir"):
        bpm_rekordbox.importa(F(), str(tmp_path / "no.xml"))


# -------------------------------------------------------------- les cancons
def test_les_cancons_porten_el_genere_de_la_teva_llista(base):
    a = base("a.mp3", "Losing It", "Fisher", "Tech House", "+4", "2018", llarga=True)
    b = base("b.mp3", "Gasolina", "Daddy Yankee", "Reggaeton Llatí", "+1", "2004")
    c = base("c.mp3", "Rar", "Qui Sap", "Zydeco", "", "")
    d = base("d.mp3", "Res", "Ningu")
    base("Festa - Copia.mp3", "Copia", "Festa", "Automatic", "", carpeta=os.path.join("Festa", "2026-12-01"))
    r = sets.pistes(F())
    ps = {p["p"]: p for p in r["pistes"]}
    assert set(ps) == {a, b, c, d}                         # les copies de les festes no hi entren
    assert (ps[a]["g"], ps[a]["s"], ps[a]["f"], ps[a]["e"], ps[a]["y"], ps[a]["x"]) == ("House", "Tech House", "quatre", 4, 2018, 1)
    assert (ps[b]["g"], ps[b]["f"], ps[b]["e"], ps[b]["x"]) == ("Llatí", "llati", 1, 0)
    assert ps[c]["g"] == sets.FORA and ps[d]["g"] == sets.SENSE and ps[d]["e"] == 0
    assert [(g["nom"], g["n"]) for g in r["generes"]] == [("House", 1), ("Llatí", 1), (sets.FORA, 1), (sets.SENSE, 1)]
    assert sorted(r["generes"][0]["veins"]) == ["Llatí", "Pop"]
    assert sets.pistes(F(), r["tinc"]) == {"tinc": r["tinc"], "igual": True}
    etiquetes.escriu_camps(a, {"energia": "+5"})
    biblioteca.oblida(a)
    assert sets.pistes(F(), r["tinc"])["pistes"]


def test_sense_llista_de_generes(base):
    config.actualitza({"classificacio": {"generes": []}})
    base("a.mp3", "Losing It", "Fisher", "Tech House", "+4")
    r = sets.pistes(F())
    assert (r["pistes"][0]["g"], r["pistes"][0]["f"]) == ("Tech House", "quatre") and r["generes"][0]["veins"] == []


# ------------------------------------------------------------ els sets desats
def _tema(p):
    e = biblioteca.info(p)
    return {"p": p, "t": e["t"], "a": e["a"], "d": e["d"], "e": 3, "b": 120, "brossa": "no es desa"}


def test_desar_rellegir_i_esborrar(base):
    a, b = base("a.mp3", "Una", "X", sid="s1"), base("b.mp3", "Dues", "Y")
    s = sets.desa({"nom": " Sopar ", "forma": "arc", "dur": 90, "min": 4, "gens": ["House"], "tanca": False, "fixes": [b], "llista": [_tema(b), _tema(a)]})
    q = sets.tots()["sets"]
    assert [x["p"] for x in q[0]["llista"]] == [b, a] and q[0]["nom"] == "Sopar" and q[0]["fixes"] == [b]
    assert q[0]["llista"][1]["sid"] == "s1" and "brossa" not in q[0]["llista"][0] and not q[0]["tanca"]
    sets.desa(dict(s, nom="Dinar", llista=[_tema(a)]))
    q = sets.tots()["sets"]
    assert len(q) == 1 and q[0]["nom"] == "Dinar" and len(q[0]["llista"]) == 1
    sets.desa_esborrany({"nom": "", "forma": "arc", "llista": [_tema(b)], "auto": True})
    assert sets.tots()["esborrany"]["llista"][0]["p"] == b
    sets.esborra(s["id"])
    assert sets.tots()["sets"] == [] and sets.tots()["esborrany"]


def test_un_fitxer_que_canvia_de_nom_es_segueix(base, tmp_path):
    a, b, c = base("a.mp3", "Una", "X"), base("b.mp3", "Dues", "Y", sid="s2"), base("c.mp3", "Tres (Zed Remix)", "Z")
    bpm_rekordbox.importa(F(), _xml(tmp_path / "bpm.xml", [(p, _loc(p), 8, "120.00", "Am", 0) for p in (a, b, c)]))
    sets.pistes(F())
    sets.desa({"nom": "S", "fixes": [a], "llista": [_tema(a), _tema(b), _tema(c)]})
    # el programa
    a2 = os.path.join(os.path.dirname(a), "X - Una.mp3")
    os.rename(a, a2)
    biblioteca.mou_fitxer(a, a2)
    s = sets.tots()["sets"][0]
    assert s["llista"][0]["p"] == a2 and s["fixes"] == [a2] and bpm_rekordbox.desats()["pistes"][a2]["b"] == 120
    # tu, amb l'explorador, i encara l'etiqueta: es troba per la canco d'Spotify; l'altra, pel nom
    b2, c2 = os.path.join(os.path.dirname(a), "Y - Dues.mp3"), os.path.join(os.path.dirname(a), "Z.mp3")
    os.rename(b, b2)
    biblioteca.oblida(b)
    biblioteca.desa_sid(b2, "s2")
    etiquetes.escriu_camps(b2, {"titol": "Un altre titol"})
    os.rename(c, c2)
    biblioteca._cau.pop(c, None)                       # (com si la memoria no n'hagues sabut mai res)
    assert [x["p"] for x in sets.tots()["sets"][0]["llista"]] == [a2, b2, c2]


def test_un_fitxer_eliminat_es_diu_i_no_fa_fallar_res(base):
    a, b = base("a.mp3", "Una", "X"), base("b.mp3", "Dues", "Y")
    base("c.mp3", "Dues (Zed Remix)", "Y")               # una altra versio no val
    sets.desa({"nom": "S", "llista": [_tema(a), _tema(b)]})
    os.remove(b)
    biblioteca.oblida(b)
    s = sets.tots()["sets"][0]
    assert [bool(x.get("falta")) for x in s["llista"]] == [False, True] and s["llista"][1]["t"] == "Dues"
    assert sets.per_rekordbox() == [("S", [a])]
    organitza.exporta_rekordbox(F())
    # el disc desconnectat no vol dir que les hagis eliminat
    col = config.carpetes()["coleccio"]
    os.rename(col, col + "_x")
    assert not sets.tots()["sets"][0]["llista"][0].get("falta")
    os.rename(col + "_x", col)
    assert [bool(x.get("falta")) for x in sets.tots()["sets"][0]["llista"]] == [False, True]


def test_les_dues_copies_d_una_que_es_treu_com_a_duplicat(base):
    a, b = base("a.mp3", "Una", "X"), base("b.mp3", "Una", "X")
    sets.desa({"nom": "S", "llista": [_tema(a), _tema(b)]})
    sets.desa({"nom": "T", "llista": [_tema(b)]})
    os.remove(b)
    biblioteca.oblida(b)
    biblioteca.segueix(b, a)
    q = {s["nom"]: [x["p"] for x in s["llista"]] for s in sets.tots()["sets"]}
    assert q == {"S": [a], "T": [a]}


# ----------------------------------------------------------- cap al rekordbox
def test_la_carpeta_sets_del_rekordbox_xml(base):
    a, b, c = base("a & b.mp3", "Una", "X", "Pop", "+2"), base("b.mp3", "Dues", "Y", "Pop", "+3"), base("ç.mp3", "Tres", "Z", "Pop", "+1")
    sets.desa({"nom": "Sopar & ball", "llista": [_tema(c), _tema(a), _tema(b)]})
    sets.desa({"nom": "sopar & ball", "llista": [_tema(b)]})
    arrel = ET.parse(organitza.exporta_rekordbox(F())).getroot()
    loc = {t.get("TrackID"): t.get("Location") for t in arrel.find("COLLECTION")}
    nd = next(n for n in arrel.iter("NODE") if n.get("Name") == "Sets")
    ll = {n.get("Name"): [bpm_rekordbox.ruta_de(loc[t.get("Key")]) for t in n] for n in nd}
    assert nd.get("Count") == "2" and ll == {"Sopar & ball": [c, a, b], "sopar & ball (2)": [b]}   # en l'ordre del set
    assert len(loc) == 3


def test_m3u8(base, tmp_path):
    a, b = base("Beyoncé - Déjà Vu.mp3", "Déjà Vu", "Beyoncé"), base("b.mp3", "Dues", "Y")
    os.remove(b)
    r = sets.m3u8(str(tmp_path / "llista"), [{"p": a, "t": "Déjà\nVu", "a": "Beyoncé", "d": 8}, {"p": b, "t": "Dues", "a": "Y"}])
    assert (r["n"], r["falten"]) == (1, 1) and r["ruta"].endswith("llista.m3u8")
    assert open(r["ruta"], "rb").read().decode("utf-8") == "#EXTM3U\r\n#EXTINF:8,Beyoncé - Déjà Vu\r\n%s\r\n" % a
    with pytest.raises(RuntimeError):
        sets.m3u8(str(tmp_path / "buida"), [{"p": b}])
    assert sets.nom_fitxer('Sopar 12/12: "ball"?') == "Sopar 1212 ball"
