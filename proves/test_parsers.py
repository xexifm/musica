# -*- coding: utf-8 -*-
from nucli.soulseek import parseja_resultats, usuari_font
from nucli.spotify import extreu_items, id_de_llista


def test_resultats_sockseek_dos_formats():
    pla = 'linia de log\n[{"User":{"Username":"pep","UploadSpeed":2.5,"HasFreeUploadSlot":true},' \
          '"File":{"Filename":"Music\\\\A\\\\x.mp3","Size":100,"Bitrate":320,"Length":200}}]'
    r = parseja_resultats(pla)
    assert r[0]["usuari"] == "pep" and r[0]["nom"] == "x.mp3" and r[0]["link"] == "slsk://pep/Music/A/x.mp3"
    grups = '[{"Artist":"A","Title":"B","Results":[{"User":{"Username":"u v"},"File":{"Filename":"d\\\\b c.mp3","Size":1}}]}]'
    assert parseja_resultats(grups)[0]["link"] == "slsk://u%20v/d/b%20c.mp3"
    assert parseja_resultats("res") == []


def test_usuari_font():
    assert usuari_font("Downloading: x.mp3 from 'pep'\nSucceeded from 'joan'") == "joan"


def test_items_spotify_format_nou_i_vell():
    vell = [{"track": {"name": "T", "artists": [{"name": "A"}], "album": {"name": "Al", "release_date": "2001-02-03",
                                                                        "images": [{"url": "u", "width": 640}]}, "duration_ms": 200000}}]
    nou = [{"item": {"type": "track", "name": "T2", "artists": [{"name": "B"}], "album": {}, "duration_ms": 1000}},
           {"item": {"type": "episode", "name": "podcast"}}]
    assert extreu_items(vell)[0]["year"] == "2001" and extreu_items(vell)[0]["dur"] == 200
    assert [t["title"] for t in extreu_items(nou)] == ["T2"]


def test_id_de_llista():
    assert id_de_llista("https://open.spotify.com/playlist/1111111111aaaaaaaaaaaa?si=0183") == "1111111111aaaaaaaaaaaa"
    assert id_de_llista("hola") == ""
