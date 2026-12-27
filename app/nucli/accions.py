# -*- coding: utf-8 -*-
"""
Totes les accions del programa, en un sol lloc per a api.py i les proves.

El codi viu en un modul per tasca:
    comu.py        utilitats compartides
    llistes.py     llistes d'Spotify, comparar, ignorar
    baixar.py      baixar (Soulseek/SoundCloud), resultat a ma, baixada programada
    remixos.py     remixos
    qualitat.py    qualitat real i millors versions
    etiquetar.py   proposar i aplicar etiquetes
    duplicats.py   duplicats
    cerca.py       cerca a ma
    diagnostic.py  diagnostic
    festa.py       mode festa
"""
from .comu import (
    _arrel,
    _bitrate,
    _carpetes,
    _durada,
    _espectre,
    _ffmpeg,
    _spotify_si_pot,
    _tags_fitxer,
    mou,
    qualitat_tupla,
    track_publica)
from .llistes import (
    compara,
    ignora,
    ignorades,
    no_magrada,
    llistes_disponibles)
from .baixar import (
    Baixada,
    automatic,
    baixa_resultat,
    baixar)
from .opcions import (
    descarta as descarta_opcions,
    per_triar,
    tria as tria_opcio)
from .remixos import (
    candidates_remix,
    remixos)
from .qualitat import (
    millors,
    qualitat,
    qualitat_fitxers,
    substitueix,
    descarta)
from .etiquetar import (
    etiquetar_aplica,
    etiquetar_proposa,
    descarta_etiquetes)
from .duplicats import (
    duplicats_aplica,
    duplicats_proposa)
from .cerca import (
    cerca_soulseek,
    cerca_meva, cerca_spotify)
from .festa import festa, passa as festa_passa, per_passar as festa_fitxers
from .diagnostic import (
    diagnostic)

__all__ = [
    "festa",
    "festa_fitxers",
    "festa_passa",
    "_arrel",
    "_bitrate",
    "_carpetes",
    "_durada",
    "_espectre",
    "_ffmpeg",
    "_spotify_si_pot",
    "_tags_fitxer",
    "mou",
    "qualitat_tupla",
    "track_publica",
    "compara",
    "ignora",
    "ignorades",
    "no_magrada",
    "llistes_disponibles",
    "Baixada",
    "automatic",
    "baixa_resultat",
    "baixar",
    "descarta_opcions",
    "per_triar",
    "tria_opcio",
    "candidates_remix",
    "remixos",
    "millors",
    "qualitat",
    "qualitat_fitxers",
    "substitueix",
    "descarta",
    "descarta_etiquetes",
    "etiquetar_aplica",
    "etiquetar_proposa",
    "duplicats_aplica",
    "duplicats_proposa",
    "cerca_meva",
    "cerca_soulseek",
    "cerca_spotify",
    "diagnostic",
]
