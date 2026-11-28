# -*- coding: utf-8 -*-
import json
import os

from nucli import config


def test_per_defecte_sense_res(dades_temporals):
    c = config.carrega()
    assert c["qualitat"]["kbps_minim"] == 320
    assert config.carpetes(c)["coleccio"] == ""
    assert "carpeta_musica" in config.falta_per_comencar(c)


def test_carpetes_derivades(tmp_path):
    c = config.carrega()
    c["carpetes"]["base"] = str(tmp_path / "BASE")
    k = config.carpetes(c)
    assert k["noves"] == str(tmp_path / "BASE" / "1 Noves")
    assert k["remixos"] == str(tmp_path / "BASE" / "1 Noves" / "Remixos")
    assert k["millors"] == str(tmp_path / "BASE" / "2 Per revisar" / "Millors versions")
    assert k["rebutjats"] == str(tmp_path / "BASE" / "2 Per revisar" / "Rebutjades")
    assert k["coleccio"] == str(tmp_path / "BASE" / "3 Col\u00b7lecci\u00f3")


def test_migra_config_versio_1(tmp_path):
    vell = tmp_path / "VELL"
    config.escriu_json(config.ruta_config(), {"carpetes": {"musica": str(vell / "MUSICA")},
                                              "nicotine": {"tanca_abans": "sempre"}})
    c = config.carrega()
    k = config.carpetes(c)
    assert k["coleccio"] == str(vell / "MUSICA") and k["noves"] == str(vell / "_NOU")
    assert k["remixos"] == str(vell / "_NOU" / "REMIXOS") and k["millors"] == str(vell / "_MILLORS")
    assert c["estructura_antiga"] is True and "nicotine" not in c


def test_secrets_no_es_desen_en_clar_ni_surten_a_pantalla():
    config.actualitza({"soulseek": {"usuari": "jo", "contrasenya": "secret"}})
    cru = open(config.ruta_config(), encoding="utf-8").read()
    assert "secret" not in cru or os.name != "nt"
    assert config.carrega()["soulseek"]["contrasenya"] == "secret"
    p = config.per_a_pantalla()
    assert p["soulseek"]["contrasenya"] == "" and p["soulseek"]["contrasenya_posat"] is True


def test_importa_sistema_antic(tmp_path):
    base = tmp_path / "MUSICA_ANTIC"
    sis = base / "_sistema"
    sis.mkdir(parents=True)
    (sis / "sockseek.conf").write_text("username = usuari_prova\npassword = pw\nspotify-id = ID123\n"
                                       "spotify-secret = SEC\nfast-search = true\n", encoding="utf-8")
    (sis / "! Configuracio.txt").write_text("kbps_minim = 320\nkhz_minim = 18.5   # comentari\n"
                                            "llista = DJ | 1111111111aaaaaaaaaaaa\n", encoding="utf-8")
    (sis / "spotify.token").write_text(json.dumps({"refresh_token": "RT"}), encoding="utf-8")
    (sis / "sockseek.exe").write_bytes(b"MZ")
    resum = config.importa_sistema_antic(str(base))
    c = config.carrega()
    assert c["soulseek"]["usuari"] == "usuari_prova" and c["soulseek"]["contrasenya"] == "pw"
    assert c["spotify"]["refresh_token"] == "RT" and c["spotify"]["client_secret"] == "SEC"
    assert c["qualitat"]["khz_minim"] == 18.5
    assert c["llistes"]["seleccionades"] == ["1111111111aaaaaaaaaaaa"]
    assert config.carpetes(c)["coleccio"] == str(base / "MUSICA")
    assert config.carpetes(c)["noves"] == str(base / "_NOU") and c["estructura_antiga"]
    assert os.path.isfile(os.path.join(config.carpeta_dades(), "eines", "sockseek.exe"))
    assert any("sockseek" in r for r in resum)


def test_importa_llistes_del_musica_py_vell(tmp_path):
    sis = tmp_path / "VELL" / "_sistema"
    sis.mkdir(parents=True)
    (sis / "sockseek.conf").write_text("username = u\n", encoding="utf-8")
    (sis / "musica.py").write_text('PLAYLISTS = [\n    ("DJ",  "1111111111aaaaaaaaaaaa"),\n'
                                   '    ("DJ Chill", "2222222222bbbbbbbbbbbb"),\n]\nX = 1\n', encoding="utf-8")
    config.importa_sistema_antic(str(tmp_path / "VELL"))
    c = config.carrega()
    assert c["llistes"]["noms"] == {"1111111111aaaaaaaaaaaa": "DJ", "2222222222bbbbbbbbbbbb": "DJ Chill"}
