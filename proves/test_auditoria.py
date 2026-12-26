# -*- coding: utf-8 -*-
"""Auditoria del 26/12/2026: els errors que es van trobar, perque no tornin."""
import json
import os
import shutil
import subprocess
import threading
import time

import pytest

from nucli import accions, baixar, biblioteca, classifica, config, espectre, etiquetes, llistes_dj, opcions, organitza
from nucli.feines import Feina, Gestor
from nucli.spotify import ErrorSpotify
from nucli.text import atoks, es_cua, keys_titol, mateixa_versio, versio_de
from test_baixar import entorn  # noqa: F401 - el sockseek fals
from test_llistes_dj import SpotifyFals, _t


def _posa(path, orig, a, t, **camps):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    shutil.copy(orig, path)
    etiquetes.escriu_camps(path, dict({"artista": a, "titol": t}, **camps))
    return path


# ------------------------------------------------------------------ que no es perdi res
def test_config_malmesa_no_es_perd_la_configuracio():
    config.actualitza({"soulseek": {"usuari": "jo", "contrasenya": "secret"}, "llistes": {"seleccionades": ["a"]}})
    with open(config.ruta_config(), "w") as fh:
        fh.write('{"soulseek": {"usu')            # l'ordinador es va apagar a mig escriure
    c = config.carrega()
    assert c["soulseek"]["contrasenya"] == "secret" and c["llistes"]["seleccionades"] == ["a"]
    assert os.path.isfile(config.ruta_config() + ".malmesa")
    # sense cap copia bona: ho diu, i no escriu els valors per defecte a sobre
    for p in (config.ruta_config(), config.ruta_config() + ".bak"):
        with open(p, "w") as fh:
            fh.write("{")
    with pytest.raises(RuntimeError) as e:
        config.actualitza({"spotify": {"port": 1}})
    assert "configuracio" in str(e.value) and open(config.ruta_config()).read() == "{"


def test_canvis_alhora_no_es_trepitgen():
    ruta = config.ruta_dades("prova.json")

    def suma(n):
        for i in range(15):
            with config.canvia_json(ruta, {}) as d:
                d["%d-%d" % (n, i)] = 1
    fils = [threading.Thread(target=suma, args=(n,)) for n in range(4)]
    [t.start() for t in fils]
    [t.join() for t in fils]
    assert len(json.load(open(ruta))) == 60


def test_etiquetes_id3_v23_amb_l_any_on_toca(tmp_path, mp3_bo):
    from mutagen.id3 import ID3
    p = str(tmp_path / "a.mp3")
    shutil.copy(mp3_bo, p)
    etiquetes.escriu_nova(p, "Fisher", "Losing It", "2018", None)
    cru = ID3(p, translate=False)
    assert "TYER" in cru and "TDRC" not in cru              # abans hi quedava el camp de la 2.4
    assert biblioteca.info(p)["y"] == "2018"


@pytest.mark.parametrize("ext,codec", [("m4a", "aac"), ("flac", "flac"), ("wav", "pcm_s16le")])
def test_editar_un_que_no_es_mp3_no_el_malmet(tmp_path, ext, codec):
    p = str(tmp_path / ("a." + ext))
    subprocess.run([espectre.ffmpeg_exe(), "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=2", "-c:a", codec, p], check=True)
    cap = open(p, "rb").read(12)
    r = organitza.desa_etiquetes([{"path": p, "titol": "T", "artista": "A", "energia": "3", "genere": "House", "any": "2001"}])
    assert not r["errors"] and open(p, "rb").read(3) == cap[:3]      # segueix sent el mateix format (sense ID3 al davant)
    e = biblioteca.info(p)
    assert (e["t"], e["a"], e["al"], e["g"], e["y"]) == ("T", "A", "+3", "House", "2001")


def test_reescriure_etiquetes_no_perd_els_khz_ni_l_id(tmp_path, mp3_bo):
    p = _posa(str(tmp_path / "a.mp3"), mp3_bo, "A", "T")
    biblioteca.desa_khz(p, 20.4)
    biblioteca.desa_sid(p, "sp1")
    etiquetes.escriu_camps(p, {"genere": "House"})
    biblioteca.oblida(p)
    biblioteca.desa_cau()
    biblioteca._cau = None                                  # es tanca el programa abans de rellegir-la
    e = biblioteca.info(p)
    assert e["khz"] == 20.4 and e["sid"] == "sp1" and e["g"] == "House"
    biblioteca.oblida(p, so_nou=True)                       # un altre fitxer d'audio: els kHz no valen
    e = biblioteca.info(p)
    assert e.get("khz") is None and e["sid"] == "sp1"


def test_carpetes_de_treball_no_son_musica(tmp_path, mp3_bo):
    _posa(str(tmp_path / "_tmp_festa" / "x.mp3"), mp3_bo, "A", "X")
    bo = _posa(str(tmp_path / "b.mp3"), mp3_bo, "A", "B")
    assert [p for p, _e in biblioteca.escaneja([str(tmp_path)])] == [bo]


def test_si_no_es_pot_moure_la_nova_la_teva_es_queda(tmp_path, mp3_bo, monkeypatch):
    from nucli import comu, sistema
    teva, nova = str(tmp_path / "teva.mp3"), str(tmp_path / "x" / "nova.mp3")
    shutil.copy(mp3_bo, teva)
    os.makedirs(os.path.dirname(nova))
    shutil.copy(mp3_bo, nova)

    def falla(p):
        raise OSError("la paperera no va")
    monkeypatch.setattr(sistema, "a_la_paperera", falla)
    with pytest.raises(OSError):
        comu.posa_al_lloc(nova, teva)
    assert os.path.isfile(teva) and os.path.isfile(nova) and os.listdir(str(tmp_path / "x")) == ["nova.mp3"]


# ------------------------------------------------------------------ "ja la tens?"
def test_una_remasteritzada_no_vol_dir_tenir_les_totes():
    items = [("/m/The Beatles - Here Comes The Sun - Remastered 2009.mp3",
              {"a": "The Beatles", "t": "Here Comes The Sun - Remastered 2009"})]
    i = biblioteca.Index(items)
    assert i.te(["The Beatles"], "Here Comes The Sun")
    assert i.te(["The Beatles"], "Come Together - Remastered 2009") is None
    assert es_cua("2011 Remaster") and es_cua("Live At Wembley") and not es_cua("Una Canción")


def test_titols_que_no_donaven_cap_clau():
    items = [("/m/U2 - One.mp3", {"a": "U2", "t": "One"}), ("/m/Moby - Go.mp3", {"a": "Moby", "t": "Go"}),
             ("/m/b.mp3", {"a": "Кино", "t": "Группа крови"}),
             ("/m/c.mp3", {"a": "The Rolling Stones", "t": "(I Can't Get No) Satisfaction"})]
    i = biblioteca.Index(items)
    assert i.te(["U2"], "One") and i.te(["Moby"], "Go") and i.te(["Кино"], "Группа крови")
    assert i.te(["The Rolling Stones"], "(I Can't Get No) Satisfaction - Mono Version")
    assert i.te(["Metallica"], "One") is None and i.te(["Кино"], "Звезда") is None
    assert atoks("U2") == {"u2"} and keys_titol("22") == {"=22"}


def test_versions():
    assert versio_de("Levels - Skrillex Remix") == {"skrillex"} and versio_de("Losing It (Extended Mix)") == set()
    assert versio_de("Blue Monday - 2015 Remaster") == set() and versio_de("Song (Remix)") == {"remix"}
    assert mateixa_versio("Levels", ["Avicii"], "Levels (Extended Mix)")
    assert not mateixa_versio("Levels", ["Avicii"], "Levels (Skrillex Remix)")
    assert not mateixa_versio("Levels - Skrillex Remix", ["Avicii"], "Avicii - Levels")


def _amb_llistes(monkeypatch, per_id):
    from nucli import spotify

    def cancons(self, pid):
        if isinstance(per_id[pid], Exception):
            raise per_id[pid]
        return [dict(t) for t in per_id[pid]], ""
    monkeypatch.setattr(spotify.Spotify, "cancons_llista", cancons)


def test_compara_altra_versio_i_llista_que_no_es_pot_llegir(entorn, monkeypatch, mp3_bo):  # noqa: F811
    _posa(os.path.join(config.carpetes()["coleccio"], "Avicii - Levels.mp3"), mp3_bo, "Avicii", "Levels")
    config.actualitza({"llistes": {"seleccionades": ["l1", "l2"]}})
    _amb_llistes(monkeypatch, {"l1": [_t("a", "Avicii", "Levels - Skrillex Remix"), _t("b", "Algu", "Nova")],
                               "l2": [_t("c", "Avicii", "Levels")]})
    r = accions.compara(Feina("compara", "p"), ["l1", "l2"])
    f = {t["title"]: t for t in r["llistes"][0]["falten"]}
    assert f["Levels - Skrillex Remix"]["altra_versio"] == "Avicii - Levels.mp3" and not f["Nova"]["altra_versio"]
    assert r["total_falten"] == 1 and r["llistes"][1]["tens"] == 1
    # Spotify falla en una: es diu, i el que se'n sabia no s'esborra
    _amb_llistes(monkeypatch, {"l1": ErrorSpotify(502, "Bad gateway"), "l2": [_t("c", "Avicii", "Levels")]})
    r = accions.compara(Feina("compara", "p"), ["l1", "l2"])
    assert "502" in r["llistes"][0]["error"] or "gateway" in r["llistes"][0]["error"]
    u = {l["id"]: l for l in config.llegeix_json(config.ruta_dades("ultima_comparacio.json"))["llistes"]}
    assert u["l1"]["total"] == 2 and u["l1"]["falten"] == 1


# ------------------------------------------------------------------ descarregues
def test_fitxer_trencat_no_passa_el_control(tmp_path, mp3_bo):
    p = str(tmp_path / "x.mp3")
    with open(p, "wb") as fh:
        fh.write(b"<html>no soc audio</html>" * 2000)
    assert espectre.es_bona(p) == (False, None)
    assert espectre.es_bona(mp3_bo)[0]


def test_revisa_versio(tmp_path, mp3_bo, monkeypatch):
    def mira(nom, titol, dur_f, dur_s, artista="Avicii", ruta=""):
        p = str(tmp_path / nom)
        shutil.copy(mp3_bo, p)
        monkeypatch.setattr(baixar, "_durada", lambda _p: dur_f)
        return baixar.revisa_versio(p, {"title": titol, "artists": [artista], "dur": dur_s}, ruta)
    assert mira("Avicii - Levels.mp3", "Levels", 200, 201) == ("", "")
    assert "karaoke" in mira("Avicii - Levels (Karaoke).mp3", "Levels", 200, 201)[0]
    assert "skrillex" in mira("Avicii - Levels (Skrillex Remix).mp3", "Levels", 280, 200)[0]
    assert "skrillex" in mira("Avicii - Levels.mp3", "Levels - Skrillex Remix", 200, 280)[0]
    assert "live" in mira("Avicii - Levels (Live at X).mp3", "Levels", 260, 200)[0]
    assert mira("Avicii - Live Forever.mp3", "Live Forever", 260, 250) == ("", "")
    assert "incompleta" in mira("Avicii - Levels.mp3", "Levels", 60, 200)[0]
    motiu, avis = mira("Avicii - Levels (Extended Mix).mp3", "Levels", 330, 200)
    assert not motiu and "5:30" in avis                    # se la queda, pero ho diu


def test_reintent_en_un_sol_lot_sense_les_fonts_dolentes(entorn):  # noqa: F811
    tracks = [{"title": "Fake %d" % i, "artists": ["Pep"], "dur": 8} for i in range(5)]
    f = Feina("baixar", "p")
    r = accions.baixar(f, tracks, {"soundcloud": False})
    assert len(r["fets"]) == 5 and all(x["ok"] for x in r["rebutjats"]), "\n".join(f.log)
    assert sum(1 for l in f.log if "Reintentant 5 cancons" in l) == 1


def test_la_clara_no_cal_triar_la(entorn, monkeypatch):  # noqa: F811
    """No surt amb el nom del lot, pero la cerca simple troba la mateixa (artista, titol, durada)."""
    monkeypatch.setattr(baixar, "_semblanca", lambda p, t: "alta" if os.path.basename(p) == "Ningu Una notrobada.mp3" else "mitjana")
    f = Feina("baixar", "p")
    r = accions.baixar(f, [{"title": "Una notrobada", "artists": ["Ningu"], "dur": 8}], {"soundcloud": False})
    assert [os.path.basename(t["path"]) for t in r["fets"]] == ["Ningu - Una notrobada.mp3"], "\n".join(f.log)
    assert not r["per_triar"] and not opcions.per_triar() and os.listdir(config.carpetes()["confirmar"]) == []


def test_substituir_la_copia_pitjor_conserva_genere_i_energia(entorn, mp3_tallat):  # noqa: F811
    noves = config.carpetes()["noves"]
    vella = _posa(os.path.join(noves, "Fisher - Losing It.mp3"), mp3_tallat, "Fisher", "Losing It", genere="Tech House", energia="+4")
    r = accions.baixar(Feina("baixar", "p"), [{"title": "Losing It", "artists": ["Fisher"], "dur": 8, "id": "sp"}], {"soundcloud": False})
    e = biblioteca.info(vella)
    assert r["fets"][0]["path"] == vella and e["g"] == "Tech House" and e["al"] == "+4" and e["khz"] >= 19
    assert os.path.isfile(os.path.join(config.carpeta_dades(), "paperera", os.path.basename(vella)))


def test_soulseek_no_respon_no_es_queda_provant_per_sempre(entorn, monkeypatch):  # noqa: F811
    from nucli import soulseek
    from nucli.feines import Gestor
    monkeypatch.setenv("FALS_SENSE", "1")
    monkeypatch.setattr(soulseek, "SENSE_ENTRAR", 0.5)
    g = Gestor()
    t0 = time.time()
    f = g.comenca("baixar", "p", accions.baixar, [{"title": "Losing It", "artists": ["Fisher"], "dur": 8}], {"soundcloud": False})
    while f.estat == "corrent" and time.time() - t0 < 15:
        time.sleep(0.05)
    assert f.estat == "error" and "No he pogut entrar a Soulseek" in f.error, "\n".join(f.log)
    assert f.resultat["fets"] == [] and len(f.resultat["demanades"]) == 1      # segueix pendent, no "no trobada"
    with soulseek.Sockseek(None) as ss, pytest.raises(soulseek.SenseSoulseek):
        ss.cerca("Fisher Losing It")


def test_una_repetida_no_es_torna_a_buscar(entorn, mp3_bo):  # noqa: F811
    teva = os.path.join(config.carpetes()["noves"], "Fisher - Losing It.mp3")
    _posa(teva, mp3_bo, "Fisher", "Losing It", energia="+5")
    f = Feina("baixar", "p")
    r = accions.baixar(f, [{"title": "Losing It", "artists": ["Fisher"], "dur": 8}], {"soundcloud": False})
    assert not r["fets"] and not r["fallats"] and "duplicat" in r["rebutjats"][0]["motiu"]
    assert not any("mes simple" in l for l in f.log) and biblioteca.info(teva)["al"] == "+5"


def test_posa_m_al_dia(entorn, monkeypatch):  # noqa: F811
    config.actualitza({"llistes": {"seleccionades": ["l1"]}})
    _amb_llistes(monkeypatch, {"l1": [_t("a", "Algu", "Nova", 8), _t("b", "Un altre", "Ignorada", 8)]})
    accions.ignora([{"title": "Ignorada", "artists": ["Un altre"]}])
    f = Feina("al_dia", "p")
    r = accions.automatic(f, soundcloud=False)
    assert [t["title"] for t in r["fets"]] == ["Nova"] and [t["title"] for t in r["demanades"]] == ["Nova"], "\n".join(f.log)
    r = accions.automatic(Feina("al_dia", "p"), soundcloud=False)          # ja hi es tot
    assert r["fets"] == [] and r["demanades"] == []


# ------------------------------------------------------------------ llistes DJ
def test_llista_dj_que_no_es_pot_llegir_no_es_toca(tmp_path, monkeypatch, mp3_bo):
    from nucli import spotify
    base = tmp_path / "BASE"
    p = _posa(str(base / "2 Música" / "f.mp3"), mp3_bo, "Fisher", "Losing It", genere="House")
    q = _posa(str(base / "2 Música" / "g.mp3"), mp3_bo, "Fisher", "Losing It - Pep Remix", genere="House")
    config.actualitza({"carpetes": {"base": str(base)}, "classificacio": {"generes": [
        {"nom": "House", "families": ["house"]}, {"nom": "Pop", "families": ["pop"]}]}})
    biblioteca.desa_sid(p, "sp-f")
    biblioteca.desa_sid(q, "sp-r")
    config.escriu_json(llistes_dj._ruta_fetes(), {"House": {"id": "PH"}, "Pop": {"id": "PP", "n": 3}})

    class Sp(SpotifyFals):
        falla = True

        def cancons_llista(self, pid):
            if pid == "PH" and Sp.falla:
                raise ErrorSpotify(502, "Bad gateway")
            return [], ""
    monkeypatch.setattr(llistes_dj, "Spotify", Sp)
    monkeypatch.setattr(spotify, "Spotify", Sp)
    monkeypatch.setattr(SpotifyFals, "llistes", {"PH": "DJ House", "PP": "DJ Pop"})
    monkeypatch.setattr(SpotifyFals, "crides", [])

    def omplertes():
        return {c[1]: c[2]["uris"] for c in SpotifyFals.crides if c[0] == "PUT" and c[1].endswith("/items")}
    llistes_dj.actualitza(Feina("moure", "p"))
    assert omplertes() == {"/playlists/PP/items": []}       # la que ja no te cap canco es buida; la que falla no es toca
    Sp.falla = False
    SpotifyFals.crides = []
    llistes_dj.actualitza(Feina("moure", "p"))
    assert sorted(omplertes()["/playlists/PH/items"]) == ["spotify:track:sp-f", "spotify:track:sp-r"]   # original i remix


# ------------------------------------------------------------------ energia
def test_energia_tria_la_manera_que_encerta_mes():
    import numpy as np
    r = np.random.default_rng(3)
    en = [int(x) for x in r.integers(1, 6, 150)]
    y = ["+%d" % e for e in en]
    soroll = [list(r.normal(size=9)) for _ in en]                          # les 9 mesures no diuen res
    dir_ = r.normal(size=64)
    em = [r.normal(size=64) * 0.3 + dir_ * (e - 3) for e in en]             # el model, si
    v = classifica.VeinsEnergia(soroll, y, em)
    assert v.com != "ft" and v.encert["un"] >= 90 and v.encert["n"] == 150
    assert classifica.VeinsEnergia(soroll, y).com == "ft"


# ------------------------------------------------------------------ feines i baixada programada
def test_una_feina_que_corre_no_s_oblida():
    g = Gestor()
    para = threading.Event()
    f = g.comenca("generes_proposa", "Llarga", lambda f: para.wait(10), exclusiva=False)
    for _ in range(30):
        g.comenca("llistes", "Curta", lambda f: None, exclusiva=False)
    assert g.troba(f.id) is f
    para.set()


def test_obrir_el_programa_durant_la_baixada_programada(monkeypatch):
    """Es la mateixa instancia la que obre la finestra, amb la baixada en marxa."""
    import main
    from nucli import instancia
    port = 27821          # (fora dels ports que el sistema dona a les connexions de sortida)
    monkeypatch.setattr(instancia.Servidor.__init__, "__defaults__", (port,))
    oberta, para = [], threading.Event()
    monkeypatch.setattr(accions, "automatic", lambda f, **kw: para.wait(10))

    def obre(debug=False, amagat=False, servidor=None):
        from nucli.feines import GESTOR
        oberta.append((servidor is not None, GESTOR.actual.estat, amagat))
        return 0
    monkeypatch.setattr(main, "obre_finestra", obre)
    fil = threading.Thread(target=main.baixada_programada)
    fil.start()
    fi = time.time() + 5
    while time.time() < fi and not instancia.envia({"accio": "mostra"}, port=port):
        time.sleep(0.05)
    fil.join(5)
    para.set()
    assert oberta == [(True, "corrent", False)]


def test_port_ocupat_per_un_altre_programa_no_deixa_la_baixada_sense_fer(monkeypatch):
    import socket
    import main
    from nucli import instancia
    altre = socket.socket()
    altre.bind(("127.0.0.1", 27822))
    altre.listen(1)
    monkeypatch.setattr(instancia.Servidor.__init__, "__defaults__", (27822,))
    monkeypatch.setattr(instancia.envia, "__defaults__", (27822, 0.3))
    fetes = []
    monkeypatch.setattr(accions, "automatic", lambda f, **kw: fetes.append(kw) or {})
    try:
        assert main.baixada_programada() == 0
    finally:
        altre.close()
    assert fetes and fetes[0]["sense_finestra"] is True
