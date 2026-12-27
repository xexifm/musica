# -*- coding: utf-8 -*-
"""El circuit sencer de baixada amb un sockseek fals."""
import os
import time
import sys

import pytest

from nucli import accions, config, dades
from nucli.feines import Feina

AQUI = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture
def entorn(tmp_path, monkeypatch, mp3_bo, mp3_tallat):
    if os.name == "nt":
        pytest.skip("el sockseek fals es un script (nomes Linux/Mac)")
    base = tmp_path / "BASE"
    base.mkdir()
    exe = str(tmp_path / "sockseek")
    with open(exe, "w") as fh:
        fh.write("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, os.path.join(AQUI, "fals_sockseek.py")))
    os.chmod(exe, 0o755)
    monkeypatch.setenv("FALS_BO", mp3_bo)
    monkeypatch.setenv("FALS_TALLAT", mp3_tallat)
    config.actualitza({"carpetes": {"base": str(base)},
                       "soulseek": {"usuari": "jo", "contrasenya": "secret", "sockseek": exe},
                       "fonts": {"soundcloud": False}})
    # sense Internet: l'any i la caratula "es troben" sols
    def busca_dades(*a, info=None, **k):
        if info is not None:
            info["any"] = 8.0
        return "2020", None, "any: prova"
    monkeypatch.setattr(dades, "busca_dades", busca_dades)
    return base


def test_baixar_filtra_reintenta_i_etiqueta(entorn):
    from mutagen import File as MFile
    tracks = [{"title": "Losing It", "artists": ["Fisher"], "dur": 8, "llista": "DJ"},
              {"title": "Cancó fake", "artists": ["Pep"], "dur": 8, "llista": "DJ"},
              {"title": "Una notrobada", "artists": ["Ningu"], "dur": 8, "llista": "DJ"},
              {"title": "Una nomestrany", "artists": ["Algu"], "dur": 8, "llista": "DJ"}]
    f = Feina("baixar", "prova")
    r = accions.baixar(f, tracks, {"soundcloud": False})
    noms = sorted(os.path.basename(t["path"]) for t in r["fets"])
    assert noms == ["Algu - Una nomestrany.mp3", "Fisher - Losing It.mp3", "Pep - Cancó fake.mp3"], "\n".join(f.log)
    # la que no surt amb el nom exacte: es busca amb un nom mes simple i queden 3 OPCIONS per triar
    assert r["fallats"] == [] and [g["objectiu"]["title"] for g in r["per_triar"]] == ["Una notrobada"]
    g = r["per_triar"][0]
    noms = sorted(o["nom_original"] for o in g["opcions"])
    assert noms == ["Ningu Una notrobada (Extended Mix).mp3", "Ningu Una notrobada (Pep Remix).mp3", "Ningu Una notrobada.mp3"]
    assert all(os.path.dirname(o["path"]) == config.carpetes()["confirmar"] for o in g["opcions"])
    assert [len(x["opcions"]) for x in accions.per_triar()] == [3]
    bona = [o for o in g["opcions"] if o["nom_original"] == "Ningu Una notrobada.mp3"][0]
    t = accions.tria_opcio(Feina("t", "prova"), bona["path"])
    assert t["fets"][0]["path"] == os.path.join(config.carpetes()["noves"], "Ningu - Una notrobada.mp3")
    assert t["descartades"] == 2 and accions.per_triar() == []
    assert os.listdir(config.carpetes()["confirmar"]) == []           # les altres dues, esborrades
    # la tallada es descarta i es torna a provar SENSE la font que l'havia donada (una sola xx)
    tall = [x for x in r["rebutjats"] if "tallada" in x["motiu"]]
    assert len(tall) == 1 and tall[0]["canco"] == "Pep - Cancó fake", r["rebutjats"]
    assert tall[0]["ok"] and tall[0]["despres"].startswith("baixada d'una altra font"), tall
    assert "_t" not in tall[0]
    i = next(i for i, x in enumerate(f.log) if "Reintentant" in x)
    assert not any("usuari_dolent" in x for x in f.log[i:]), "\n".join(f.log[i:])
    k = config.carpetes()
    a = MFile(os.path.join(k["noves"], "Fisher - Losing It.mp3"), easy=True)
    assert a["artist"] == ["Fisher"] and a["title"] == ["Losing It"] and a["date"] == ["2020"]
    from nucli import biblioteca
    # d'on ve a Soulseek (pista de genere per canco): es guarda abans d'etiquetar-la
    assert biblioteca.origen_de(os.path.join(k["noves"], "Fisher - Losing It.mp3"))["r"].endswith("Musica\\Fisher - Losing It.mp3")
    assert not os.path.exists(os.path.join(k["noves"], "_tmp"))
    # la tallada rebutjada s'ha esborrat: nomes queden les bones (i la confirmada)
    assert sum(1 for _d, _n, fs in os.walk(str(entorn)) for x in fs if x.endswith(".mp3")) == 4
    assert all(t["khz"] >= 19 for t in r["fets"])
    assert f.report and os.path.isfile(f.report)
    # el .conf temporal amb la contrasenya s'ha esborrat
    assert not [x for x in os.listdir(config.ruta_dades("tmp", "x").rsplit(os.sep, 1)[0]) if x.endswith(".conf")]


def test_cerca_i_baixa_resultat(entorn):
    f = Feina("cerca", "prova")
    r = accions.cerca_soulseek(f, "fisher losing")
    assert r["resultats"][0]["usuari"] == "pep"


def test_compara_amb_llistes(entorn, monkeypatch):
    from nucli import spotify, etiquetes
    import shutil
    os.makedirs(config.carpetes()["coleccio"])
    p = os.path.join(config.carpetes()["coleccio"], "x.mp3")
    shutil.copy(os.environ["FALS_BO"], p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "2018", None)
    llista = [{"title": "Losing It - Radio Edit", "artists": ["Fisher"], "dur": 1},
              {"title": "Nova", "artists": ["Algu"], "dur": 1}]
    monkeypatch.setattr(spotify.Spotify, "cancons_llista", lambda self, pid: (list(map(dict, llista)), ""))
    accions.ignora([{"title": "Ignorada", "artists": ["X"]}])
    llista.append({"title": "Ignorada", "artists": ["X"], "dur": 1})
    r = accions.compara(Feina("compara", "prova"), ["id1"])
    l = r["llistes"][0]
    assert l["tens"] == 1 and r["total_falten"] == 1
    assert [t["title"] for t in l["falten"] if not t["ignorada"]] == ["Nova"]
    assert l["les_tens"][0]["path"] == p


def test_sockseek_que_no_pot_entrar_ho_diu_clar(entorn, monkeypatch):
    monkeypatch.setenv("FALS_FALLA", "1")
    with pytest.raises(RuntimeError) as e:
        accions.baixar(Feina("baixar", "prova"), [{"title": "X", "artists": ["Y"], "dur": 1}],
                       {"soundcloud": False})
    assert "contrasenya" in str(e.value) and "INVALIDPASS" in str(e.value)


def test_errors_amables_i_report(entorn):
    import time
    from nucli.feines import Gestor, missatge_error
    assert missatge_error(RuntimeError("Falta X")) == "Falta X"
    assert "inesperat" in missatge_error(KeyError("musica"))
    g = Gestor()

    def peta(f):
        raise KeyError("musica")
    f = g.comenca("prova", "Prova", peta)
    while f.estat == "corrent":
        time.sleep(0.05)
    assert f.estat == "error" and "inesperat" in f.error and os.path.isfile(f.report)


def test_atura_tot_atura_la_feina():
    import time
    from nucli.feines import Gestor

    def llarga(f):
        while True:
            f.comprova()
            time.sleep(0.05)
    g = Gestor()
    f = g.comenca("llarga", "Llarga", llarga)
    time.sleep(0.1)
    g.atura_tot(espera=3)
    assert f.estat == "aturada"


def test_mode_festa(entorn, monkeypatch):
    import time
    import xml.etree.ElementTree as ET
    from mutagen import File as MFile
    from nucli import etiquetes, festa, organitza, spotify
    from nucli.feines import Gestor
    k = config.carpetes()
    os.makedirs(k["coleccio"])
    ja = os.path.join(k["coleccio"], "Ja - La tinc.mp3")
    import shutil
    shutil.copy(os.environ["FALS_BO"], ja)
    etiquetes.escriu_nova(ja, "Ja", "La tinc", "2001", None)
    llista = [{"title": "La tinc", "artists": ["Ja"], "dur": 8, "id": "a"},
              {"title": "Nova de la festa", "artists": ["Convidat"], "dur": 8, "id": "b", "year": "2024"}]
    monkeypatch.setattr(spotify.Spotify, "connecta", lambda self, **kw: "token")
    monkeypatch.setattr(spotify.Spotify, "cancons_llista", lambda self, pid: (list(map(dict, llista)), ""))
    g = Gestor()
    f = g.comenca("festa", "Festa", festa.festa, "llista1", "La festa")
    fi = time.time() + 20
    while time.time() < fi:
        e = festa.estat() or {}
        if any(p.get("estat") == festa.LLESTA for p in e.get("peticions", {}).values()):
            break
        time.sleep(0.2)
    g.atura_tot(espera=10)
    assert f.estat == "aturada", "\n".join(f.log)
    e = festa.estat()
    est = {p["title"]: p for p in e["peticions"].values()}
    assert est["La tinc"]["estat"] == festa.JA and est["La tinc"]["path"] == ja
    nova = est["Nova de la festa"]
    assert nova["estat"] == festa.LLESTA
    assert os.path.dirname(nova["path"]) == os.path.join(k["coleccio"], "Festa", time.strftime("%Y-%m-%d"))
    a = MFile(nova["path"], easy=True)
    assert a["genre"] == ["Automatic"] and a["title"] == ["Nova de la festa"] and a["artist"] == ["Convidat"]
    # el rekordbox.xml te la llista de la festa amb les dues
    arrel = ET.parse(organitza.ruta_xml()).getroot()
    nodes = {n.get("Name"): n for n in arrel.iter("NODE")}
    pl = nodes["Festa " + time.strftime("%Y-%m-%d")]
    assert len(pl.findall("TRACK")) == 2
    assert e["en_marxa"] is False


def test_resultat_parcial_es_veu_a_trossos_i_es_conserva_en_aturar():
    import time
    from nucli.feines import Gestor

    def llarga(f):
        trobades = []
        f.parcial = {"cancons": trobades, "mirades": 0}
        for i in range(1000):
            f.comprova()
            trobades.append({"n": i})
            f.parcial["mirades"] = i + 1
            time.sleep(0.02)
        return {"cancons": trobades}
    g = Gestor()
    f = g.comenca("llarga", "Llarga", llarga)
    time.sleep(0.2)
    e1 = f.estat_dict(0)
    n1 = e1["parcial_n"]["cancons"]
    assert n1 >= 3 and len(e1["parcial"]["cancons"]) == n1
    time.sleep(0.15)
    e2 = f.estat_dict(0, {"cancons": n1})          # nomes les noves
    assert e2["parcial"]["cancons"] and e2["parcial"]["cancons"][0]["n"] == n1
    g.atura_tot(espera=3)
    assert f.estat == "aturada"
    assert len(f.resultat["cancons"]) >= n1 and f.resultat["mirades"] == len(f.resultat["cancons"])
    assert f.estat_dict(0)["resultat"]["cancons"]
    assert os.path.isfile(f.report)


def test_tornar_a_buscar_opcions_per_triar_i_substituir(entorn, mp3_tallat):
    """Tornar-la a buscar = l'estandard: tandes de cerques i 3 opcions per triar.
       La triada va al lloc de la teva amb les teves etiquetes; la teva, a la paperera."""
    import shutil
    from nucli import biblioteca, etiquetes, opcions
    k = config.carpetes()
    os.makedirs(k["coleccio"])
    meva = os.path.join(k["coleccio"], "Fisher - Losing It.mp3")
    shutil.copy(mp3_tallat, meva)
    etiquetes.escriu_nova(meva, "Fisher", "Losing It", "2018", None)
    f = Feina("millors", "prova")
    r = accions.millors(f, [meva])
    assert r["mirades"] == [meva] and os.path.isfile(meva)                     # la teva no es toca
    assert len(r["per_triar"]) == 1, "\n".join(f.log)
    g = r["per_triar"][0]
    assert g["tipus"] == "millor" and g["objectiu"]["path"] == meva
    noms = [o["nom_original"] for o in g["opcions"]]
    assert noms and not any("Remix" in n for n in noms), noms                 # un remix no la substitueix
    assert len({opcions.nom_net(n) for n in noms}) == len(noms)                 # totes diferents
    assert all(o["millor"] for o in g["opcions"])
    assert [x["grup"] for x in opcions.per_triar()] == [g["grup"]]
    t = accions.tria_opcio(Feina("t", "prova"), g["opcions"][0]["path"])
    fet = t["fets"][0]
    assert fet["path"] == meva and fet["substituida"] and os.path.isfile(meva)
    assert biblioteca.khz_de(meva) >= 19
    assert biblioteca.art_tit(meva) == ("Fisher", "Losing It")                 # les teves etiquetes
    assert opcions.per_triar() == []
    assert not [x for x in os.listdir(k["confirmar"]) if x.endswith(".mp3")]
    # la vella, a la paperera (fora de Windows: <dades>/paperera)
    assert os.path.isfile(os.path.join(config.carpeta_dades(), "paperera", "Fisher - Losing It.mp3"))


def test_etiquetes_descartades_no_es_tornen_a_proposar(entorn):
    import shutil
    from nucli import etiquetes
    k = config.carpetes()
    os.makedirs(k["noves"])
    p = os.path.join(k["noves"], "x.mp3")
    shutil.copy(os.environ["FALS_BO"], p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "", None)
    r = accions.etiquetar_proposa(Feina("e", "prova"), "noves", ["any"])
    canvi = r["propostes"][0]["canvis"]["any"]
    assert canvi["proposat"] == "2020" and canvi["descart"]
    assert 0 <= canvi["punts"] <= 10 and r["minim"] == 7.5    # puntuacio estandard 0-10
    accions.descarta_etiquetes([canvi["descart"]])
    f = Feina("e", "prova")
    assert accions.etiquetar_proposa(f, "noves", ["any"])["propostes"] == []
    assert any("descartat" in x for x in f.log)


def test_no_torna_a_preguntar_el_mateix(entorn):
    """Report de l'usuari: la que ja te opcions per triar no es torna a buscar, i amb
       "cap d'aquestes" els mateixos fitxers no es tornen a oferir."""
    t = [{"title": "Una notrobada", "artists": ["Ningu"], "dur": 8, "llista": "DJ"}]
    r = accions.baixar(Feina("baixar", "prova"), t, {"soundcloud": False})
    assert len(r["per_triar"][0]["opcions"]) == 3
    # encara no has triat: la segona vegada no la busca (ni dona opcions noves)
    f = Feina("baixar", "prova")
    r2 = accions.baixar(f, t, {"soundcloud": False})
    assert r2["per_triar"] == [] and [len(g["opcions"]) for g in accions.per_triar()] == [3]
    assert any("esperant que en triis" in x for x in f.log)
    # "cap d'aquestes": la propera vegada es busca, pero els mateixos fitxers no surten
    accions.descarta_opcions([o["path"] for o in accions.per_triar()[0]["opcions"]])
    f = Feina("baixar", "prova")
    r3 = accions.baixar(f, t, {"soundcloud": False})
    assert r3["per_triar"] == [] and accions.per_triar() == [], "\n".join(f.log)
    assert any("ja t'havia ensenyat" in x for x in f.log)


def test_remixos_3_opcions_per_triar(entorn):
    """Remixos: no es busca amb el nom exacte; de cada canco surten fins a 3 remixos
       diferents per triar, el triat va a Remixos al costat de l'original i els altres s'esborren."""
    import shutil
    from nucli import etiquetes
    k = config.carpetes()
    os.makedirs(k["coleccio"])
    p = os.path.join(k["coleccio"], "Fisher - Losing It.mp3")
    shutil.copy(os.environ["FALS_BO"], p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "2018", None)
    c = accions.candidates_remix(Feina("c", "c"))["cancons"]
    f = Feina("remixos", "p")
    r = accions.remixos(f, c, {"soundcloud": False})
    assert r["fets"] == [] and len(r["per_triar"]) == 1, "\n".join(f.log)
    g = r["per_triar"][0]
    assert g["tipus"] == "remix" and g["objectiu"]["de"] == "Fisher - Losing It" and len(g["opcions"]) == 3
    assert all("remix" in o["nom_original"].lower() for o in g["opcions"])
    t = accions.tria_opcio(Feina("t", "p"), g["opcions"][0]["path"])
    desti = t["fets"][0]["path"]
    assert os.path.dirname(desti) == k["remixos"] and os.path.basename(desti).startswith("Fisher - Losing It (REMIX")
    assert accions.per_triar() == [] and os.listdir(k["confirmar"]) == []


def test_primera_cerca_sense_coletes_ni_tots_els_artistes():
    """Report de l'usuari (81 cancons, 61 'No search results'): amb tots els artistes i
       'Radio Edit' Soulseek no torna res. La primera passada busca mes net."""
    from nucli.baixar import consulta_csv
    c = lambda a, t: consulta_csv({"artists": a, "title": t})
    assert c(["Tom Hall", "Youan"], "Trust In Me - Radio Edit") == ("Tom Hall", "Trust In Me")
    assert c(["Kase.O", "SFDK"], "Ringui Dingui - con SFDK") == ("Kase.O", "Ringui Dingui")
    assert c(["Earth, Wind & Fire", "The Emotions"], "Boogie Wonderland (with The Emotions)") == ("Earth, Wind & Fire", "Boogie Wonderland")
    assert c(["Pedro Marin"], "Aire - Remastered") == ("Pedro Marin", "Aire")
    # el remix es mante (es una altra versio)
    assert c(["Helena Legend", "Inpetto"], "Pasilda - Inpetto Remix") == ("Helena Legend", "Pasilda (Inpetto Remix)")
    assert c(["Junior Jack", "Jolyon Petch"], "Stupidisco (Jolyon Petch Remix)")[1] == "Stupidisco (Jolyon Petch Remix)"


def test_reproductor_no_deixa_el_fitxer_obert(tmp_path):
    """Triar una opcio mentre sona: el servidor no ha de tenir el fitxer obert."""
    import urllib.request
    from nucli import reproductor
    f = tmp_path / "a.mp3"
    f.write_bytes(b"x" * 300000)
    url = reproductor.url_de(str(f))
    r = urllib.request.urlopen(url)
    r.read(1000)                                   # el navegador llegeix un tros i es queda en pausa
    nou = tmp_path / "b.mp3"
    os.replace(str(f), str(nou))                   # (a Windows fallaria si estigues obert)
    r.close()
    assert nou.exists()


def test_sockseek_encallat_es_para(entorn, monkeypatch):
    """Report del 22/12: l'ultima canco del lot no acabava mai i el sockseek va estar 59 min
       sense dir res. Ara, si un lot no diu res en SILENCI_LOT s, es para i es continua."""
    from nucli import soulseek
    monkeypatch.setattr(soulseek, "SILENCI_LOT", 3)
    tracks = [{"title": "Losing It", "artists": ["Fisher"], "dur": 8, "llista": "DJ"},
              {"title": "Una penja", "artists": ["Lent"], "dur": 8, "llista": "DJ"}]
    f = Feina("baixar", "prova")
    t0 = time.time()
    r = accions.baixar(f, tracks, {"soundcloud": False, "cerca_simple": False})
    assert time.time() - t0 < 120
    assert [os.path.basename(t["path"]) for t in r["fets"]] == ["Fisher - Losing It.mp3"]
    assert any("encallat" in x for x in f.log), "\n".join(f.log)
