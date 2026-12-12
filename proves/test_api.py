# -*- coding: utf-8 -*-
import os

from api import Api
from nucli import config


def test_desa_config_no_esborra_secrets_buits():
    config.actualitza({"soulseek": {"contrasenya": "abc"}})
    r = Api().desa_config({"soulseek": {"usuari": "nou", "contrasenya": "", "contrasenya_posat": True}})
    c = config.carrega()
    assert c["soulseek"]["usuari"] == "nou" and c["soulseek"]["contrasenya"] == "abc"
    assert r["config"]["soulseek"]["contrasenya"] == ""


def test_missatges_d_altres_instancies():
    a = Api()
    a.rep_missatge({"accio": "auto"})
    assert a.novetats()["missatges"] == [{"tipus": "auto"}]
    assert a.novetats()["missatges"] == []


def test_totes_les_feines_tenen_funcio():
    from api import FEINES
    assert all(callable(fn) for _t, fn, _e in FEINES.values())


def test_llancador_estable(tmp_path, monkeypatch):
    from nucli import sistema
    monkeypatch.setattr(sistema, "pythonw", lambda: r"C:\Users\jo\AppData\Local\Musica\entorn\Scripts\pythonw.exe")
    monkeypatch.setattr(sistema, "main_py", lambda: r"C:\Users\jo\Documents\Programes\Música\app\main.py")
    vbs, ico = sistema.prepara_llancador()
    text = open(vbs, encoding="utf-16").read()
    assert vbs.endswith("Musica.vbs") and os.path.isfile(ico)
    assert r'sh.Run """C:\Users\jo\AppData\Local\Musica\entorn\Scripts\pythonw.exe"" ' \
           r'""C:\Users\jo\Documents\Programes\Música\app\main.py""" & args, 1, False' in text
    # cada linia de VBS te les cometes aparellades
    assert all(l.count('"') % 2 == 0 for l in text.splitlines())
    # l'ordre del boto ancorat no depen de la carpeta del programa
    assert sistema.ordre_llancador().endswith('"%s"' % vbs)
    assert "wscript.exe" in sistema.ordre_llancador().lower()


def test_reports_zip(tmp_path, monkeypatch):
    import zipfile
    from nucli.feines import Feina, escriu_report
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "Downloads").mkdir()
    p = escriu_report(Feina("x", "prova"), "Prova", [("a", 1)], [])
    fora = tmp_path / "secret.txt"
    fora.write_text("no")
    r = Api().reports_zip([p, str(fora)])
    assert r["n"] == 1 and os.path.dirname(r["path"]) == str(tmp_path / "Downloads")
    assert zipfile.ZipFile(r["path"]).namelist() == [os.path.basename(p)]
    assert "error" in Api().reports_zip([str(fora)])
