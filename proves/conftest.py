# -*- coding: utf-8 -*-
"""Configuracio comuna de les proves: carpeta de dades temporal i fitxers mp3 d'exemple."""
import os
import subprocess
import sys

import pytest

ARREL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ARREL, "app"))


@pytest.fixture(autouse=True)
def dades_temporals(tmp_path, monkeypatch):
    """Cada prova te la seva carpeta de dades (no toca mai la configuracio real)."""
    monkeypatch.setenv("MUSICA_DADES", str(tmp_path / "dades"))
    from nucli import biblioteca, classifica
    biblioteca._cau = None
    # sense xarxa: les fonts de generes de reserva no diuen res (les proves que en volen, les canvien)
    monkeypatch.setitem(classifica.FONTS, "deezer_discos", lambda art, *_: {})
    monkeypatch.setitem(classifica.FONTS, "deezer", lambda *a: {})
    monkeypatch.setitem(classifica.FONTS, "itunes", lambda *a: {})
    from nucli import dades, estils, soulseek
    monkeypatch.setattr(soulseek, "ENTRADA_CADA", 0)
    monkeypatch.setattr(soulseek, "ESPERES_PORTA", ())
    monkeypatch.setattr(soulseek, "servidor_hi_es", lambda: True)
    monkeypatch.setattr(soulseek.Sockseek, "_llistes", True)
    monkeypatch.setattr(soulseek.Sockseek, "_cerques", None)

    def sense_xarxa(url, *a, **k):
        raise OSError("les proves no surten a internet: " + url)
    monkeypatch.setattr(dades, "_http", sense_xarxa)
    monkeypatch.setattr(dades, "RITME_ITUNES", 0)
    monkeypatch.setattr(estils, "prepara", lambda f=None: False)     # el model (18 MB) no es baixa a les proves
    yield tmp_path / "dades"
    biblioteca._cau = None


def _ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def fes_mp3(path, fake=False, segons=8):
    """Un mp3 de 320 kbps amb soroll de banda ampla. Amb fake=True, es com un fake
       de debo: primer a 96 kbps (el LAME talla a ~15 kHz) i despres recodificat a 320."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    font = ["-f", "lavfi", "-i", "anoisesrc=color=white:amplitude=0.3:duration=%d:sample_rate=44100" % segons]
    if fake:
        baix = path + ".96.mp3"
        subprocess.run([_ffmpeg(), "-v", "error", "-y"] + font +
                       ["-ac", "2", "-codec:a", "libmp3lame", "-b:a", "96k", baix], check=True)
        font = ["-i", baix]
    subprocess.run([_ffmpeg(), "-v", "error", "-y"] + font +
                   ["-ac", "2", "-codec:a", "libmp3lame", "-b:a", "320k", path], check=True)
    if fake:
        os.remove(baix)
    return path


@pytest.fixture(scope="session")
def mp3_bo(tmp_path_factory):
    return fes_mp3(str(tmp_path_factory.mktemp("mp3") / "bo.mp3"))


@pytest.fixture(scope="session")
def mp3_tallat(tmp_path_factory):
    return fes_mp3(str(tmp_path_factory.mktemp("mp3") / "tallat.mp3"), fake=True)
