# -*- coding: utf-8 -*-
"""
GENERE I ENERGIA PROPOSATS (ronda 12). El programa proposa; l'usuari escolta i decideix.

1. ELS TEUS GENERES (`proposa_generes`): de cada canco se'n mira com sona (el model,
   `estils.families`) i que diu internet de l'artista (Deezer, Discogs i Last.fm si hi ha
   clau, Spotify; MusicBrainz si cap no en sap res). Tot va a parar a les 21 FAMILIES
   (Tech House, Reggaeton, Catala...) i s'agrupen fins a tenir uns 10 generes TAN
   DIFERENTS ENTRE ELLS COM ES POT (`agrupa`: s'ajunten els dos que mes s'assemblen,
   `distancia`). L'usuari els reanomena, ajunta o treu i els desa (config
   `classificacio.generes`: [{nom, subgeneres: [{nom, families}], families}]).

2. PROPOSAR (`proposa`): per a cada canco
   - GENERE: com sona i internet, MULTIPLICATS (`barreja`: han d'estar d'acord), les teves
     cancons que sonen igual i JA tenen genere (`PES_VEINS`) i el que has posat a l'artista
     (`vota_genere`). El catala va a part: es una llengua, no un so (`catala.py`).
   - ENERGIA (+1..+5): com sona (volum, dinamica, brillantor, greus, ritme...)
     comparada amb les teves cancons que ja tenen energia (veins mes propers).
   La PUNTUACIO (0-10) es com de segur n'esta: la part dels vots que se'n duu
   la proposta. Per sota del minim (7.5 per defecte) surt desmarcada.

3. APLICAR (`aplica`): escriu Genere (TCON) i Album (TALB) nomes de les que has
   marcat. El que descartes no es torna a proposar (`classifica_descartades.json`).

Les caracteristiques del so es desen a la memoria de la biblioteca ("ft"): la
primera vegada s'escolta tota la col.leccio (triga) i despres va de pressa.
"""
import functools
import json
import math
import os
import re
import subprocess
import threading
import time
import urllib.parse
from collections import Counter, deque

from . import biblioteca, config, espectre
from .comu import _arrels, _carpetes, _spotify_si_pot, fitxers_de
from . import catala, estils
from .feines import Aturada, escriu_report
from .text import artista_principal, sa, versio_de

ENERGIES = ["+1", "+2", "+3", "+4", "+5"]
# El +1 no diu com sona: l'usuari el posa a les de tancar el set (27/12/2026). No se n'apren ni es proposa mai.
ENERGIES_SO = ENERGIES[1:]
MINIM_DEFECTE = 7.5
VERSIO = 3             # si canvia la manera de proposar, les propostes preparades (noves.py) es refan
K_VEINS = 12

# ---------------------------------------------------------------------------
#  Families d'estil: (clau, nom, macro, etiquetes). Una etiqueta que no hi es
#  tal qual va a la familia de la paraula que surt MES AL FINAL (en angles el genere
#  va al final: "Hardcore Hip-Hop" es hip hop, "Acid House" es house); les que aixo
#  faria malament hi son tal qual ("Pop Rock" -> pop, "Euro House" -> EDM).
# ---------------------------------------------------------------------------
FAMILIES = [
    ("catala", "Català", "local", ["catalan", "català", "catala", "rumba catalana", "catalan pop", "catalan rock",
                                   "catalan indie", "musica catalana", "catalán", "en catalán"]),
    ("tech_house", "Tech House", "house", ["tech house", "tech-house", "minimal tech house"]),
    ("deep_house", "Deep House", "house", ["deep house", "deep-house", "soulful house", "lo-fi house", "deep tech"]),
    ("afro_house", "Afro House", "house", ["afro house", "afro tech", "amapiano", "afrohouse", "3 step",
                                           "afro & organic", "afro / organic", "afro-house"]),
    # Es de la branca House: mesurat (27/12, 48 artistes), sona molt mes a deep/afro/tech house que a techno
    ("melodic", "Melodic / Progressive", "house", ["melodic techno", "melodic house", "progressive house",
                                                    "progressive", "organic house", "indie dance", "melodic",
                                                    "melodic house & techno", "melodic house and techno"]),
    ("bass", "Bass / Garage / DnB", "bass", ["drum and bass", "drum & bass", "dnb", "jungle", "uk garage",
                                             "speed garage", "2-step", "2 step", "dubstep", "bass house",
                                             "bassline", "breakbeat", "breaks", "uk funky", "garage", "bass music",
                                             "drum n bass", "drum'n'bass", "breakcore", "big beat", "broken beat",
                                             "halftime", "juke", "footwork"]),
    ("trance", "Trance / Hard", "trance", ["trance", "psytrance", "psy-trance", "hard dance", "hardstyle",
                                           "hardcore", "hard trance", "goa", "makina", "happy hardcore",
                                           "hard house", "jumpstyle", "gabber", "bumping", "mákina", "speedcore", "donk",
                                           "hardcore techno"]),
    ("techno", "Techno", "techno", ["techno", "hard techno", "peak time techno", "industrial techno",
                                    "minimal", "acid", "detroit techno", "schranz", "ebm", "new beat",
                                    "electro industrial"]),
    ("edm", "EDM / Dance", "dance", ["edm", "big room", "electro house", "future house", "tropical house",
                                     "slap house", "eurodance", "hands up", "dance", "electronic dance",
                                     "progressive electro house", "complextro", "brazilian bass", "moombah",
                                     "euro house", "euro-house", "italodance", "italo dance", "italo house",
                                     "eurobeat", "bubblegum dance", "euro dance"]),
    ("house", "House", "house", ["house", "jackin house", "disco house", "funky house", "french house",
                                 "chicago house", "piano house", "vocal house", "electronic", "electronica",
                                 "club", "electro", "tribal", "electroclash"]),
    ("disco", "Disco / Funk / Soul", "classics", ["nu disco", "nu-disco", "disco", "funk", "soul", "boogie",
                                                  "motown", "italo disco", "italo", "philly soul", "p-funk",
                                                  "hi nrg", "hi-nrg", "euro-disco", "euro disco",
                                                  # "Rhythm & Blues" (amb totes les lletres) es el soul dels 50 i 60
                                                  "rhythm & blues", "rhythm and blues", "gospel", "freestyle"]),
    ("reggaeton", "Reggaeton", "latin", ["reggaeton", "reggaetón", "latin trap", "dembow", "perreo", "urbano latino",
                                         "urbano", "trap latino", "moombahton", "neoperreo"]),
    ("latin", "Llatí", "latin", ["salsa", "bachata", "merengue", "cumbia", "latin pop", "latin", "tropical",
                                 "rumba", "flamenco", "flamenco pop", "latin house", "son cubano", "bossa nova",
                                 "bolero", "ranchera", "copla", "nuevo flamenco", "latin music", "pop latino",
                                 "mambo", "samba", "tango", "vallenato", "guaracha", "boogaloo", "bossanova", "mpb",
                                 "cha-cha", "mariachi", "corrido", "corridos", "regional mexicano", "timba", "sertanejo"]),
    ("hiphop", "Hip hop / Rap", "urban", ["hip hop", "hip-hop", "hiphop", "rap", "trap", "drill", "grime",
                                          "boom bap", "spanish hip hop", "gangsta", "conscious",
                                          "hardcore hip-hop", "hardcore hip hop"]),
    ("rnb", "R&B", "urban", ["r&b", "rnb", "r and b", "contemporary r&b", "neo soul", "neo-soul", "r&b/soul",
                              "new jack swing", "swingbeat"]),
    ("afro", "Afrobeats / Dancehall", "urban", ["afrobeats", "afrobeat", "afropop", "afro pop", "dancehall",
                                                "afroswing", "soca", "ragga", "kizomba", "zouk", "kuduro", "highlife"]),
    ("reggae", "Reggae / Ska", "reggae", ["reggae", "ska", "dub", "roots reggae", "rocksteady", "lovers rock",
                                          "reggae-pop", "reggae pop"]),
    ("chill", "Chill / Downtempo", "chill", ["chill", "chillout", "chill out", "downtempo", "lounge", "ambient",
                                             "lo-fi", "lofi", "trip hop", "trip-hop", "balearic", "chillwave", "new age",
                                             "idm", "vaporwave", "illbient", "drone"]),
    ("rock", "Rock / Indie", "rock", ["rock", "indie", "alternative", "punk", "metal", "grunge", "new wave",
                                      "post-punk", "britpop", "garage rock", "indie rock", "rock and roll",
                                      "hard rock", "alternative rock", "post-hardcore", "metalcore",
                                      "melodic hardcore", "hardcore punk", "rockabilly", "surf", "emo", "shoegaze",
                                      "krautrock", "psychobilly", "coldwave", "darkwave"]),
    # "Pop Rock" i "Indie Pop" son pop (Discogs posa "Pop Rock" a Coldplay, Manel, Robbie Williams...)
    ("pop", "Pop", "pop", ["pop", "dance pop", "dance-pop", "synthpop", "synth-pop", "electropop", "k-pop",
                           "teen pop", "europop", "spanish pop", "pop urbano", "power pop", "adult contemporary",
                           "pop rock", "pop-rock", "indie pop", "soft rock", "ballad", "vocal", "chanson",
                           "schlager", "canzone", "euro pop", "synthwave", "italian pop", "bubblegum"]),
    ("other", "Altres", "other", ["jazz", "classical", "folk", "country", "blues", "soundtrack",
                                  "singer-songwriter", "cantautor", "world", "films/games", "score",
                                  "stage & screen", "children's", "kids", "religious", "spoken word",
                                  "brass & military", "non-music"]),
]
NOM_FAMILIA = {k: n for k, n, _m, _e in FAMILIES}
MACRO = {k: m for k, _n, m, _e in FAMILIES}
# Noms CURTS (una o dues paraules): son els que van a l'etiqueta Genere i el
# rekordbox busca amb "Genere conte ..." (els subgeneres porten el nom del genere).
NOM_MACRO = {"house": "House", "techno": "Techno", "bass": "Bass", "dance": "EDM", "classics": "Disco",
             "trance": "Trance", "reggae": "Reggae Ska",      # "Reggae" sol tambe sortiria a "Genere conte Reggae" + "Reggaeton"
             "latin": "Llatí", "urban": "Urbà", "chill": "Chill", "rock": "Rock", "pop": "Pop",
             "local": "Català", "other": "Altres"}
NOM_CURT = {"catala": "Català", "tech_house": "Tech House", "deep_house": "Deep House", "afro_house": "Afro House",
            "melodic": "Melodic", "bass": "Bass", "trance": "Trance", "techno": "Techno", "edm": "EDM",
            "house": "House", "disco": "Disco", "reggaeton": "Reggaeton", "latin": "Llatí", "hiphop": "Hip Hop",
            "rnb": "R&B", "afro": "Afrobeats", "reggae": "Reggae", "chill": "Chill", "rock": "Rock", "pop": "Pop", "other": "Altres"}
MAX_SUB = 3           # subgeneres per genere (com a molt)
PART_SUB = 0.10       # una familia amb menys del 10% del genere no fa subgenere sola
_EXACTES = {e: k for k, _n, _m, es in FAMILIES for e in es}


_PATRONS = [(k, len(e), re.compile(r'(?<![a-z])' + re.escape(e) + r'(?![a-z])'))
            for k, _n, _m, es in FAMILIES for e in es]


@functools.lru_cache(maxsize=4096)
def familia(tag):
    """A quina familia cau una etiqueta d'internet ("tech house" -> tech_house). None si cap.
       Tal qual a la llista; si no, la paraula que surt mes al final ("Hardcore Hip-Hop"
       -> hip hop, no "hardcore" -> trance: report de l'usuari, SFDK sortia a Techno)."""
    t = re.sub(r'\s+', ' ', (tag or "").lower().replace("_", " ")).strip()
    if not t:
        return None
    if t in _EXACTES:
        return _EXACTES[t]
    millor = None
    for k, n, pat in _PATRONS:
        for m in pat.finditer(t):
            if millor is None or (m.end(), n) > millor[0]:
                millor = ((m.end(), n), k)
    return millor[1] if millor else None


# Etiquetes AMPLES: no son d'una familia sola. Per a cada una, com de sovint la porta cada familia
# (1 = la que mes). Mesurat amb els generes de Deezer de 975 artistes coneguts (27/12/2026).
# Abans "Dance" era EDM i "Electronic" era House, i un disc de tech house amb "Dance" perdia punts.
_DANCE = {"edm": 1.00, "trance": 0.83, "bass": 0.64, "afro_house": 0.53, "house": 0.37, "melodic": 0.37,
          "deep_house": 0.28, "tech_house": 0.24, "disco": 0.16, "techno": 0.12, "chill": 0.10, "afro": 0.06,
          "rnb": 0.04, "pop": 0.04}
_ELECTRONICA = {"techno": 1.00, "tech_house": 0.91, "deep_house": 0.89, "melodic": 0.80, "house": 0.73,
                "chill": 0.72, "afro_house": 0.62, "bass": 0.48, "trance": 0.41, "edm": 0.21, "disco": 0.14}
_LLATI = {"latin": 1.00, "reggaeton": 0.56, "other": 0.05}
_POP = {"pop": 1.00, "disco": 0.32, "latin": 0.31, "other": 0.21, "rnb": 0.20, "reggae": 0.13, "edm": 0.10,
        "afro": 0.09, "rock": 0.08, "reggaeton": 0.07, "house": 0.06, "chill": 0.06, "hiphop": 0.04}
_RAP = {"hiphop": 1.00, "reggaeton": 0.49, "rnb": 0.09, "afro": 0.08, "latin": 0.04, "chill": 0.04}
_RNB = {"rnb": 1.00, "disco": 0.60, "afro": 0.11}
_ALTERNATIVA = {"rock": 1.00, "chill": 0.34, "bass": 0.22, "reggae": 0.14, "pop": 0.13, "latin": 0.08,
                "rnb": 0.06, "disco": 0.04}
_HOUSE = {"house": 1.00, "deep_house": 0.70, "tech_house": 0.70, "afro_house": 0.50, "melodic": 0.50, "edm": 0.15}
AMPLES = {
    "dance": _DANCE, "electronic dance": _DANCE, "club": _DANCE,
    "electronic": _ELECTRONICA, "electronica": _ELECTRONICA, "electro": _ELECTRONICA, "house": _HOUSE,
    "latin": _LLATI, "latin music": _LLATI, "tropical": _LLATI, "pop": _POP, "vocal": _POP,
    "rap/hip hop": _RAP, "hip hop": _RAP, "hip-hop": _RAP, "rap": _RAP, "hip-hop/rap": _RAP, "trap": _RAP,
    "r&b": _RNB, "r&b/soul": _RNB, "soul": {"disco": 1.00, "rnb": 0.60}, "soul & funk": {"disco": 1.00, "rnb": 0.30},
    "alternative": _ALTERNATIVA, "indie": _ALTERNATIVA, "reggae": {"reggae": 1.00, "afro": 0.43},
    "rock": {"rock": 1.00, "other": 0.24, "disco": 0.11, "pop": 0.08, "reggae": 0.06, "trance": 0.04},
    "african music": {"afro": 1.00, "afro_house": 0.15},
    # els DJ de progressive dels 2010 (Avicii, Swedish House Mafia) son EDM; els d'ara, melodic
    "progressive house": {"melodic": 1.00, "edm": 0.70, "house": 0.30, "trance": 0.30, "deep_house": 0.20},
    "techno": {"techno": 1.00, "melodic": 0.30, "tech_house": 0.25, "trance": 0.20},
    "trance": {"trance": 1.00, "edm": 0.25, "melodic": 0.20, "techno": 0.15},
}
ESTILS = [k for k, _n, _m, _e in FAMILIES if k != "catala"]      # el catala es una llengua, no un so
EPS = 0.03


@functools.lru_cache(maxsize=4096)
def _suport(tag):
    """{familia: 0-1}: com de be lliga una etiqueta d'internet amb cada familia. None si no diu res."""
    t = re.sub(r'\s+', ' ', (tag or "").lower().replace("_", " ")).strip()
    if t in AMPLES:
        return {h: AMPLES[t].get(h, 0.0) + EPS for h in ESTILS}
    k = familia(t)
    if k is None or k == "catala":
        return None
    # una de concreta ("Tech House"): aquella, una mica les germanes i gairebe gens les altres
    return {h: 1.0 if x == 0 else 0.15 if x <= 1 else 0.05 if x < 2.5 else 0.015
            for h, x in ((h, distancia(k, h)) for h in ESTILS)}


def llegeix_tags(tags):
    """{familia: part} (suma 1) del que diuen unes etiquetes d'internet, tenint en compte que les amples
       ("Dance", "Electronic", "Pop") nomes descarten. {} si no diuen res de l'estil."""
    v = [(w, _suport(t)) for t, w in (tags or {}).items() if w > 0]
    v = [(w, s) for w, s in v if s]
    if not v:
        return {}
    tot = sum(w for w, _s in v)
    ll = {h: sum(w * math.log(s[h]) for w, s in v) / tot for h in ESTILS}
    return _exp(ll)


def _exp(ll):
    mx = max(ll.values())
    e = {k: math.exp(v - mx) for k, v in ll.items()}
    s = sum(e.values())
    return {k: v / s for k, v in e.items()}


def es_catala(tags):
    """0-1: internet diu que l'artista canta en catala (etiqueta "catalan", o els titols dels seus discos)."""
    mx = max((tags or {}).values(), default=0)
    w = max((w for t, w in (tags or {}).items() if familia(t) == "catala"), default=0)
    return 0.9 if mx and w >= 0.3 * mx else 0.0


def repartiment(tags):
    """{familia: pes} normalitzat (suma 1) a partir de {etiqueta: pes}."""
    d = Counter()
    for t, w in (tags or {}).items():
        k = familia(t)
        if k and w > 0:
            d[k] += w
    s = sum(d.values())
    return {k: v / s for k, v in d.items()} if s else {}


# ---------------------------------------------------------------------------
#  Etiquetes d'internet (amb memoria: generes_cau.json)
# ---------------------------------------------------------------------------
UA = "MusicaApp/2.0 (eina personal d'etiquetatge)"
_mb_ultim = [0.0, threading.Lock()]
_FEINA = [None]        # la feina que pregunta a internet: les esperes miren si l'han aturada


def _dorm(s):
    """time.sleep que s'atura de seguida si l'usuari atura la feina (abans una espera de
       MusicBrainz podia fer que 'Aturar' trigues 2 minuts)."""
    fi = time.time() + s
    while True:
        f = _FEINA[0]
        if f is not None:
            f.comprova()
        resta = fi - time.time()
        if resta <= 0:
            return
        time.sleep(min(0.25, resta))


def _torn(ultim, interval):
    """Una consulta cada `interval` s a una font, encara que la demanin diversos fils
       (ultim = [hora de l'ultima, candau])."""
    with ultim[1]:
        espera = interval - (time.time() - ultim[0])
        if espera > 0:
            _dorm(espera)
        ultim[0] = time.time()


def _http_json(url, timeout=15):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _musicbrainz(url):
    import urllib.error
    for intent in range(2):
        _torn(_mb_ultim, 1.15)                             # MusicBrainz: una consulta per segon
        try:
            return _http_json(url)
        except urllib.error.HTTPError as e:
            # 503 = saturat: un reintent rapid i prou. Si torna a fallar, l'artista es torna a
            # provar al final amb esperes llargues (abans s'esperava fins a 43 s aqui mateix)
            if e.code != 503 or intent:
                raise
            _dorm(3)


def _tags_spotify(sp, artista):
    if sp is None:
        return {}
    d = sp.api("/search?type=artist&limit=5&q=" + urllib.parse.quote(artista))
    items = [a for a in (d.get("artists") or {}).get("items", []) if a]
    a = next((x for x in items if sa(x.get("name", "")) == sa(artista)), items[0] if items else None)
    return {g: 2.0 for g in (a or {}).get("genres") or []}


def _tags_musicbrainz(artista):
    q = 'artist:"%s"' % artista.replace('"', "")
    d = _musicbrainz("https://musicbrainz.org/ws/2/artist/?fmt=json&limit=10&query=" + urllib.parse.quote(q))
    # el nom ha de ser el mateix: per a "Fisher" el primer resultat era "India Fisher", una actriu
    # de veu. Si n'hi ha diversos que es diuen igual, el que te mes etiquetes
    arts = [a for a in d.get("artists", []) if sa(a.get("name", "")).strip() == sa(artista).strip()]
    if not arts:
        return {}
    tags = max((a.get("tags") or [] for a in arts), key=lambda t: sum(x.get("count", 0) for x in t))
    mx = max([t.get("count", 0) for t in tags] + [1])
    return {t["name"]: 2.0 * max(t.get("count", 0), 1) / mx for t in tags if t.get("name")}


def _tags_lastfm(clau, artista, titol=None):
    if not clau:
        return {}
    if titol:
        url = ("https://ws.audioscrobbler.com/2.0/?method=track.gettoptags&autocorrect=1&format=json&artist=%s"
               "&track=%s&api_key=%s" % (urllib.parse.quote(artista), urllib.parse.quote(titol), clau))
    else:
        url = ("https://ws.audioscrobbler.com/2.0/?method=artist.gettoptags&autocorrect=1&format=json&artist=%s"
               "&api_key=%s" % (urllib.parse.quote(artista), clau))
    d = _http_json(url)
    tags = ((d.get("toptags") or {}).get("tag") or [])[:10]
    return {t["name"]: 3.0 * int(t.get("count", 0) or 0) / 100.0 for t in tags if t.get("name")}


_dg_ultim = [0.0, threading.Lock()]


def _discogs(url, token):
    """Discogs: amb token, 60 consultes per minut (una per segon i prou)."""
    import urllib.error
    import urllib.request
    for intent in range(2):
        _torn(_dg_ultim, 1.05)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json",
                                                   "Authorization": "Discogs token=%s" % token})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or intent:       # 429 = massa de pressa: esperar i tornar-hi un cop
                raise
            _dorm(5)


def _artista_discogs(titol):
    """'Fisher (3) - Losing It' -> 'fisher' (Discogs numera els artistes amb el mateix nom)."""
    a = (titol or "").split(" - ")[0]
    return sa(re.sub(r'\s*\(\d+\)', '', a)).strip()


_SEPARA = re.compile(r'\s*([&,/+]|and\b|feat\b|ft\b|featuring\b|vs\b|with\b|x\b|y\b|i\b|con\b|presents\b|pres\b)')


def es_el_mateix(a, jo, complet=""):
    """El disc de Discogs es d'aquest artista? 'Manel Fuentes' NO es 'Manel' (report de
       l'usuari); 'KC & The Sunshine Band' si que es 'KC', i 'Fred again.. & X' es
       'Fred again..' (col.laboracio)."""
    jo, complet = sa(jo).strip(), sa(complet).strip()
    if not a or not jo:
        return False
    if a == jo or (complet and a == complet):
        return True
    if complet and complet.startswith(a) and _SEPARA.match(complet[len(a):]):
        return True
    return a.startswith(jo) and bool(_SEPARA.match(a[len(jo):]))


def _estils_discogs(resultats, artista, complet=""):
    """Estils (concrets: Tech House, Deep House...) dels discos d'aquell artista; els
       generes (amplis: Electronic, Latin...) nomes si no hi ha estils. Pes relatiu:
       l'estil que mes surt = 2.5."""
    tags, amples, n = Counter(), Counter(), 0
    for r in resultats or []:
        a = _artista_discogs(r.get("title"))
        if not es_el_mateix(a, artista, complet):
            continue
        n += 1
        for x in r.get("style") or []:
            tags[x] += 1.0
        for x in r.get("genre") or []:
            amples[x] += 1.0
    # els generes amplis ("Electronic" ho es tot) nomes si no hi ha cap estil
    tags = tags or amples
    if not n or not tags:
        return {}
    mx = max(tags.values())
    return {k: 2.5 * v / mx for k, v in tags.items()}


def _tags_discogs(token, artista, complet=""):
    if not token:
        return {}
    d = _discogs("https://api.discogs.com/database/search?type=release&per_page=20&artist="
                 + urllib.parse.quote(artista), token)
    return _estils_discogs(d.get("results"), artista, complet)


def _tags_discogs_canco(token, artista, titol):
    """Els discos on surt AQUESTA canco: per triar el subgenere (Tech House o Deep House)."""
    if not token:
        return {}
    t = re.sub(r'[\(\[].*$', '', titol or "").strip()
    d = _discogs("https://api.discogs.com/database/search?type=release&per_page=10&artist=%s&track=%s"
                 % (urllib.parse.quote(artista), urllib.parse.quote(t)), token)
    return _estils_discogs(d.get("results"), artista)


_dz_ultim = [0.0, threading.Lock()]
_DZ_GENERES = {106: "Electronic", 113: "Dance", 132: "Pop", 116: "Rap/Hip Hop", 122: "Reggaeton", 152: "Rock",
               165: "R&B", 85: "Alternative", 466: "Folk", 144: "Reggae", 129: "Jazz", 84: "Country", 67: "Salsa",
               65: "Regional Mexicano", 98: "Classical", 173: "Films/Games", 464: "Metal", 169: "Soul & Funk",
               153: "Blues", 71: "Cumbia", 95: "Kids", 197: "Latin Music", 2: "African Music", 75: "Brazilian Music"}


def _deezer(url):
    _torn(_dz_ultim, 0.12)            # Deezer en deixa 50 cada 5 segons
    d = _http_json("https://api.deezer.com" + url)
    if (d.get("error") or {}).get("code") == 4:       # "Quota limit exceeded"
        _dorm(5)
        d = _http_json("https://api.deezer.com" + url)
    return d


def _tags_deezer_artista(artista, complet=""):
    """Els generes dels discos de l'artista a Deezer (sense clau i rapid). Son amplis (Dance, Rap/Hip Hop,
       Latin...), pero diuen be si es electronica, llati, rap, rock o pop. Es busca l'ARTISTA (abans es
       buscaven cancons amb aquest artista i nomes responia per 1 de cada 7: provat amb 231 el 27/12).
       complet = el nom sense tallar: "AC/DC", "Chase & Status" i "Earth, Wind & Fire" son UN artista
       (si no, es preguntava per "AC", "Chase" i "Earth", que son uns altres)."""
    jo = []
    if complet and sa(complet) != sa(artista) and not re.search(r'\b(feat|ft|vs)\b', complet, re.I):
        d = _deezer("/search/artist?limit=10&q=" + urllib.parse.quote(complet))
        jo = [x for x in d.get("data") or [] if sa(x.get("name", "")).strip() == sa(complet).strip()]
        artista = complet if jo else artista
    if not jo:
        d = _deezer("/search/artist?limit=10&q=" + urllib.parse.quote(artista))
        jo = [x for x in d.get("data") or [] if es_el_mateix(sa(x.get("name", "")).strip(), artista)]
    if not jo:
        return {}
    m = max(jo, key=lambda x: (sa(x.get("name", "")) == sa(artista), x.get("nb_fan") or 0))
    discos = _deezer("/artist/%s/albums?limit=50" % m["id"]).get("data") or []
    compte = Counter(_DZ_GENERES.get(x.get("genre_id")) for x in discos)
    compte.pop(None, None)
    mx = max(compte.values(), default=0)
    out = {g: 2.0 * n / mx for g, n in compte.items() if n >= 0.15 * mx}
    # nomes si algun disc en te pinta es gasta una consulta mes (les cancons)
    titols = [x.get("title") for x in discos]
    if any(catala.titol(t) >= 0.25 for t in titols):
        titols += [x.get("title") for x in _deezer("/artist/%s/top?limit=30" % m["id"]).get("data") or []]
        if catala.artista(titols):
            out["Català"] = 3.0
    return out


def _tags_deezer(artista, titol):
    q = 'artist:"%s" track:"%s"' % (artista.replace('"', ""), re.sub(r'[\(\[].*$', '', titol).replace('"', ""))
    d = _http_json("https://api.deezer.com/search?limit=1&q=" + urllib.parse.quote(q))
    data = d.get("data") or []
    if not data:
        return {}
    alb = (data[0].get("album") or {}).get("id")
    if not alb:
        return {}
    a = _http_json("https://api.deezer.com/album/%s" % alb)
    return {g["name"]: 1.0 for g in ((a.get("genres") or {}).get("data") or []) if g.get("name")}


# Les fonts es poden canviar a les proves (sense xarxa)
_it_ultim = [0.0, threading.Lock()]
GENERICS = {"dance", "electronic", "electronica", "electronic dance", "pop", "music", "alternative",
            "worldwide", "world", "vocal", "club"}     # diuen poc: pesen menys


def _tags_itunes(artista, titol):
    """Apple Music (cerca publica d'iTunes, sense clau): el genere de CADA CANCO, el que hi posa la
       discografica en publicar-la ("House", "Techno", "Hip-Hop/Rap", "Urbano latino"...).
       Apple demana unes 20 consultes per minut com a molt: una cada 3,2 s."""
    import urllib.error
    net = lambda x: sa(re.sub(r'\s*[\(\[].*$', '', x or "")).strip()
    for intent in range(2):
        _torn(_it_ultim, 3.2)
        try:
            d = _http_json("https://itunes.apple.com/search?media=music&entity=song&limit=15&country=ES&lang=en_us"
                           "&term=" + urllib.parse.quote("%s %s" % (artista, net(titol) or titol)))
            break
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429) or intent:      # 403/429 = massa de pressa: espero i un reintent
                raise
            _dorm(60)
    jo, tt, remix = sa(artista), net(titol), "remix" in (titol or "").lower() or "mix)" in (titol or "").lower()
    millor, punts = None, 0
    for r in d.get("results") or []:
        a, t = sa(r.get("artistName", "")), r.get("trackName", "")
        if not (jo and (jo in a or a in jo)) or net(t) != tt:
            continue
        p = 2 + (1 if remix == ("remix" in t.lower()) else 0)
        if p > punts:
            millor, punts = r, p
    g = (millor or {}).get("primaryGenreName") or ""
    if not g:
        return {}
    return {g: 1.0 if g.lower() in GENERICS else 3.0}


def pistes_fitxer(path):
    """Pistes de genere del mateix fitxer, sense internet: el genere que portava a Soulseek i les
       carpetes d'on ve (les de botigues i "pools" de DJ porten el genere: "Afro House 23 AUG",
       "Melodic House & Techno"). Nomes les que encaixen amb una familia."""
    og = biblioteca.origen_de(path) if path else {}
    out = Counter()
    for g in re.split(r'[;,/|]', og.get("g") or ""):
        g = g.strip()
        if g and familia(g):
            out[g] += 1.0 if g.lower() in GENERICS else 2.5
    carpetes = (og.get("r") or "").replace("/", "\\").split("\\")[1:-1]   # sense l'usuari ni el fitxer
    for i, c in enumerate(reversed(carpetes[-4:])):
        c = re.sub(r'\s+', ' ', re.sub(r'[\d_\-\.\[\]\(\)]+', ' ', c)).strip()
        if c and familia(c) and c.lower() not in GENERICS:
            out[c] += 1.5 if i == 0 else 0.8
    return dict(out)


FONTS = {"spotify": _tags_spotify, "musicbrainz": _tags_musicbrainz, "lastfm": _tags_lastfm, "deezer": _tags_deezer,
         "deezer_discos": _tags_deezer_artista, "discogs": _tags_discogs, "discogs_canco": _tags_discogs_canco,
         "itunes": _tags_itunes}
SEGUITS_PER_PLEGAR = 4      # errors seguits d'una font: la deixo estar fins a la passada seguent
ESPERES_REINTENT = (60, 180, 600)   # passades al final per als artistes que han fallat (segons d'espera)
NOMS_FONT = {"spotify": "Spotify", "musicbrainz": "MusicBrainz", "lastfm": "Last.fm", "deezer": "Deezer",
             "deezer_discos": "Deezer", "discogs": "Discogs", "discogs_canco": "Discogs", "itunes": "Apple Music"}


class Etiquetes:
    """Les etiquetes d'estil d'un artista i d'una canco, amb memoria a disc
       (generes_cau.json). Cada font es desa a part ("fa" artistes, "fc" cancons:
       {font: {clau: etiquetes}}): una font que falla es torna a mirar la propera
       vegada sense tornar a preguntar les altres, i si una font es corregeix
       (Discogs, 14/12) se'n pot esborrar nomes el seu."""

    V = 4

    def __init__(self, f, cfg, sp=None, model=False):
        self.f, self.cfg, self.sp = f, cfg, sp
        self.clau_lfm = (cfg.get("classificacio") or {}).get("lastfm_key", "")
        self.token_dg = (cfg.get("classificacio") or {}).get("discogs_token", "")
        self.ruta = config.ruta_dades("generes_cau.json")
        self.cau = self._migra(config.llegeix_json(self.ruta, {}) or {})
        # Spotify ja no dona estils a les apps noves: si l'ultima vegada no en va donar
        # cap, no s'hi pregunta en 30 dies (cada consulta gasta del limit de l'app)
        if self.sp is not None and time.time() - self.cau.get("sp_buit", 0) < 30 * 86400:
            self.sp = None
        self.errors = Counter()
        self.seguits = Counter()
        self.plegades = set()
        self.respostes = Counter()    # font -> quants artistes ha dit alguna cosa (per al report)
        self._sp_mirats = 0
        self.no_mirats = 0            # artistes que no s'han pogut mirar del tot (no es desen)
        self._canvis = 0
        self._ara = {}                # el que ja s'ha mirat en aquesta feina (no tornar a provar el que falla)
        self.fallats = set()          # artistes amb alguna font que ha fallat (es tornen a provar al final)
        self.fallats_c = set()        # cancons amb alguna font que ha fallat
        # Apple Music nomes si no hi ha el model que escolta: amb el model no hi aporta res (152 cancons,
        # 27/12: 85,5% sense i 82-86% amb) i era, de molt, la font mes lenta (45 min per 850 cancons)
        self.itunes = (cfg.get("classificacio") or {}).get("apple_music", True) and not model
        self._lock = threading.Lock()
        self._fallat_ara = set()      # (on, font, clau) que han fallat en aquesta passada: no insistir

    @classmethod
    def _migra(cls, cau):
        if cau.get("v") == cls.V:
            for k in ("fa", "fc"):
                cau.setdefault(k, {})
            return cau
        if cau.get("v") == 3:
            # MusicBrainz podia dir el d'un altre artista ("Fisher" -> "India Fisher") i Deezer gairebe
            # mai no responia: es tornen a mirar. La resta (Discogs, Spotify, cancons) es queda.
            for n in ("antic", "musicbrainz", "deezer_artista"):
                (cau.get("fa") or {}).pop(n, None)
            return dict(cau, v=cls.V, fa=cau.get("fa") or {}, fc=cau.get("fc") or {})
        # v1/v2: tot barrejat a "a" i "c". El que es va mirar a Discogs el 14/12 porta
        # estils d'altres artistes ("Manel Fuentes" a "Manel"): fora, es torna a mirar.
        dg = cau.get("dg") or {}
        nou = {"v": cls.V, "fa": {}, "fc": {"antic": {}}}
        for k, v in (cau.get("c") or {}).items():
            if v and "c:" + k not in dg:
                nou["fc"]["antic"][k] = v
        return nou

    def _font(self, nom, *args):
        """Les etiquetes d'una font; None si ha fallat (i llavors no es desa res)."""
        if nom in self.plegades:
            return None
        try:
            r = FONTS[nom](*args) or {}
            self.seguits[nom] = 0
            return r
        except Aturada:
            raise
        except Exception as e:      # noqa: BLE001 - una font que falla no atura res
            self.errors[nom] += 1
            self.seguits[nom] += 1
            if self.f is not None and self.errors[nom] == 1:
                self.f.say("   (%s no respon: %s)" % (NOMS_FONT.get(nom, nom), e))
            # Spotify amb 429: no insistir (el limit es de l'app i faria fallar la resta)
            if self.seguits[nom] >= SEGUITS_PER_PLEGAR or (nom == "spotify" and "429" in str(e)):
                self.plega(nom, "ha fallat %d vegades seguides" % self.seguits[nom]
                           if nom != "spotify" or "429" not in str(e) else "diu que anem massa de pressa")
            return None

    def torna_a_provar(self):
        """Per a una nova passada: les fonts plegades (menys Spotify) tornen a estar
           actives i els artistes que havien fallat es tornen a preguntar."""
        arts = sorted(self.fallats)
        self.plegades = {x for x in self.plegades if x == "spotify"}
        self.seguits.clear()
        for a in arts:
            self._ara.pop("a:" + sa(artista_principal(a)), None)
        self.fallats.clear()
        self._fallat_ara.clear()
        self.no_mirats = 0
        return arts

    def plega(self, nom, perque):
        if nom in self.plegades:
            return
        self.plegades.add(nom)
        if self.f is not None:
            self.f.say("   (%s %s: la deixo estar per aquesta vegada)" % (NOMS_FONT.get(nom, nom), perque))

    def desa(self, forca=False):
        with self._lock:
            if self._canvis and (forca or self._canvis >= 25):
                config.escriu_json(self.ruta, self.cau)
                self._canvis = 0

    def _desa_resp(self, on, n, k, r):
        if r is None:
            with self._lock:
                self._fallat_ara.add((on, n, k))
            return
        with self._lock:
            self.cau[on].setdefault(n, {})[k] = dict(r)
            self._canvis += 1
            if on == "fa" and r:
                self.respostes[n] += 1
        if n == "spotify":
            self._spotify_util(bool(r))

    def _ja(self, on, n, k):
        return k in self.cau[on].get(n, {})

    def _consulta(self, on, k, peticions):
        """Pregunta (alhora, cada font te el seu limit) les fonts que encara no s'han mirat
           per a k; desa el que responen. Torna True si alguna ha fallat."""
        falten = [(n, a) for n, a in peticions if not self._ja(on, n, k) and n not in self.plegades
                  and (on, n, k) not in self._fallat_ara]
        fallat = any((n in self.plegades or (on, n, k) in self._fallat_ara) and not self._ja(on, n, k)
                     for n, _a in peticions)
        if not falten:
            return fallat
        if len(falten) == 1:
            res = [self._font(falten[0][0], *falten[0][1])]
        else:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=len(falten)) as ex:
                res = list(ex.map(lambda x: self._font(x[0], *x[1]), falten))
        for (n, _a), r in zip(falten, res):
            fallat = fallat or r is None
            self._desa_resp(on, n, k, r)
        return fallat

    def _spotify_util(self, amb_estils):
        """Si Spotify no dona estils a cap dels primers 20 artistes, no hi pregunto mes
           (en 30 dies): nomes gasta el limit de consultes de l'app."""
        self._sp_mirats += 1
        if amb_estils:
            self._sp_mirats = -10 ** 9
        elif self._sp_mirats >= 20 and self.sp is not None:
            self.cau["sp_buit"] = time.time()
            self.sp = None            # no compta com a font que falla
            if self.f is not None:
                self.f.say("   (Spotify no dona estils a la teva app: no hi pregunto mes en 30 dies)")

    def _junta(self, on, k):
        tot = Counter()
        for n, d in self.cau[on].items():
            if k in d and (n != "itunes" or self.itunes):
                tot.update(d[k])
        return dict(tot)

    def _pet_artista(self, art):
        nom = artista_principal(art or "")
        k = sa(nom)
        pet = []
        if self.sp is not None:
            pet.append(("spotify", (self.sp, nom)))
        if self.clau_lfm:
            pet.append(("lastfm", (self.clau_lfm, nom)))
        if self.token_dg:
            pet.append(("discogs", (self.token_dg, nom, art or "")))
        pet.append(("deezer_discos", (nom, art or "")))      # rapid i respon per a gairebe tothom
        return nom, k, pet

    def _pet_canco(self, art, tit):
        k = sa(artista_principal(art or "")) + "|" + sa(re.sub(r'[\(\[].*$', '', tit or ""))
        antic = k in self.cau["fc"].get("antic", {})
        pet = []
        if self.clau_lfm and not antic:
            pet.append(("lastfm", (self.clau_lfm, artista_principal(art), tit)))
        if self.token_dg:
            pet.append(("discogs_canco", (self.token_dg, artista_principal(art), tit)))
        if self.itunes:
            pet.append(("itunes", (artista_principal(art), tit)))
        return k, antic, pet

    def precarrega(self, artistes=(), cancons=()):
        """Ho pregunta TOT d'entrada, cada font pel seu compte: un fil per font, que va fent
           artista rere artista al seu ritme (Discogs 1 per segon, Apple Music 1 cada 3,2 s...).
           Aixi una font lenta o saturada no fa esperar les altres (abans, per a cada artista
           s'esperava la mes lenta). Despres artista()/canco() ja ho troben a la memoria."""
        cues, vist = {}, set()

        def posa(on, k, pet):
            for n, a in pet:
                if (on, n, k) in vist or self._ja(on, n, k) or n in self.plegades:
                    continue
                vist.add((on, n, k))
                cues.setdefault(MATEIX_RITME.get(n, n), []).append((on, k, n, a))
        for art in artistes:
            _nom, k, pet = self._pet_artista(art)
            if k:
                posa("fa", k, pet)
        for art, tit in cancons:          # l'artista i la canco seguits: aixi la primera ja te tot el seu
            if art:
                _nom, k, pet = self._pet_artista(art)
                if k:
                    posa("fa", k, pet)
            if art and tit:
                k, _antic, pet = self._pet_canco(art, tit)
                posa("fc", k, pet)
        return Precarrega(self, cues)

    def pendents(self, art, tit):
        """Les fonts que encara no han dit res d'aquesta canco (ni han fallat): [(on, font, clau)]."""
        out = []
        if art:
            _nom, k, pet = self._pet_artista(art)
            out += [("fa", n, k) for n, _a in pet if k]
            if tit:
                k, _antic, pet = self._pet_canco(art, tit)
                out += [("fc", n, k) for n, _a in pet]
        return [x for x in out if x[1] not in self.plegades and x not in self._fallat_ara and not self._ja(*x)]

    def artista(self, art):
        nom, k, pet = self._pet_artista(art)
        if not k:
            return {}
        if "a:" + k in self._ara:
            return self._ara["a:" + k]
        fallat = self._consulta("fa", k, pet)
        tags = self._junta("fa", k)
        if not llegeix_tags(tags):
            # MusicBrainz nomes de reserva: un artista per segon i molt sovint saturada (503). El 26/12 va fer
            # durar la proposta 36 min i el 27/12 contestava 3 artistes per minut; Deezer respon per a tots
            fallat = self._consulta("fa", k, [("musicbrainz", (nom,))]) or fallat
            tags = self._junta("fa", k)
        if fallat:
            self.fallats.add(art)
        if fallat and not llegeix_tags(tags):
            self.no_mirats += 1       # la propera vegada es torna a provar el que ha fallat
        self.desa()
        self._ara["a:" + k] = tags
        return tags

    def canco(self, art, tit, de_artista, path=None):
        """Etiquetes de la CANCO: Discogs, Last.fm (Apple Music sense el model); Deezer si no hi ha res mes; i les
           pistes del fitxer (d'on es va baixar)."""
        k, antic, pet = self._pet_canco(art, tit)
        if "c:" + k in self._ara:
            return self._ara["c:" + k]
        if self._consulta("fc", k, pet):
            self.fallats_c.add(k)
        tags = self._junta("fc", k)
        if not antic and not llegeix_tags(de_artista) and not llegeix_tags(tags):
            self._consulta("fc", k, [("deezer", (artista_principal(art), tit))])
            tags = self._junta("fc", k)
        self.desa()
        self._ara["c:" + k] = tags
        if path:
            tags = dict(Counter(tags) + Counter(pistes_fitxer(path)))
        return tags


MATEIX_RITME = {"discogs_canco": "discogs", "deezer": "deezer_discos"}   # comparteixen el limit


FILS_FONT = {"deezer_discos": 4}    # Deezer deixa 10 consultes per segon: d'una en una en feiem 3


class Precarrega:
    """Els fils de Etiquetes.precarrega: un per font (Deezer, 4)."""

    def __init__(self, et, cues):
        self.et, self.cues = et, cues
        self.fets = Counter()
        self.parat = False
        self.total = sum(len(v) for v in cues.values())
        self._bloq = threading.Lock()
        self.de_grup = {}
        for g, v in cues.items():
            cua = deque(v)
            self.de_grup[g] = [threading.Thread(target=self._corre, args=(g, cua), daemon=True)
                               for _ in range(FILS_FONT.get(g, 1))]
        self.fils = [t for v in self.de_grup.values() for t in v]
        for t in self.fils:
            t.start()

    def _corre(self, g, cua):
        et = self.et
        while True:
            try:
                on, k, n, a = cua.popleft()
            except IndexError:
                break
            if self.parat or n in et.plegades or (n == "spotify" and et.sp is None):
                break
            if not et._ja(on, n, k):
                try:
                    r = et._font(n, *a)
                except Aturada:
                    self.parat = True
                    break
                except Exception:      # noqa: BLE001
                    r = None
                et._desa_resp(on, n, k, r)
                et.desa()
            with self._bloq:
                self.fets[g] += 1

    def viu(self):
        return any(t.is_alive() for t in self.fils)

    def espera_canco(self, f, art, tit):
        """Espera nomes el que cal per a AQUESTA canco: les propostes van sortint des del primer minut
           (abans no en sortia cap fins que internet havia acabat amb totes: 45 min amb 850 cancons)."""
        while any(t.is_alive() for _on, n, _k in self.et.pendents(art, tit)
                  for t in self.de_grup.get(MATEIX_RITME.get(n, n), ())):
            f.comprova()
            time.sleep(0.1)

    def atura(self):
        self.parat = True

    def com_va(self):
        return ", ".join("%s %d/%d" % (NOMS_FONT.get(g, g), self.fets[g], len(v)) for g, v in self.cues.items())

    def espera(self, f, t0, cada=None):
        """Espera que totes les fonts acabin, dient com van. cada(): cada 40 s (resultats parcials)."""
        if not self.total:
            return
        if self.viu():
            f.say("")
            f.say("== Acabant de preguntar a internet (cada font al seu ritme) ==")
        ultim = time.time()
        while self.viu():
            f.comprova()
            f.progres(sum(self.fets.values()), self.total, "Internet: " + self.com_va())
            if time.time() - ultim >= 60:
                f.say("   %s (%s)" % (self.com_va(), _durada(time.time() - t0)))
                ultim = time.time()
                if cada:
                    cada()
            time.sleep(0.5)
        self.et.desa(forca=True)
        f.say("   Internet fet: %s (%s)" % (self.com_va(), _durada(time.time() - t0)))


# ---------------------------------------------------------------------------
#  Com sona: caracteristiques del so (ffmpeg + numpy)
# ---------------------------------------------------------------------------
NOMS_FT = ["volum", "dinamica", "brillantor", "greus", "aguts", "atac", "tempo", "pols", "soroll"]
SEGONS = 45


# Com es combinen les fonts: es MULTIPLIQUEN (cada una elevada al seu pes), no es fa la mitjana.
# Internet diu "es Dance" (o sigui: ni rock ni salsa) i el model, "sona a tech house": junts, tech
# house segur; la mitjana ho deixava en un 5 (provat el 27/12 amb 3.788 cancons d'artistes que el
# model no havia sentit: genere 68% -> 82%, i les que passen del 7,5, del 23% al 67%).
PES_FONTS = (("model", 1.0),       # el model d'Essentia: escolta AQUESTA canco (estils.py)
             ("canco", 1.2),       # internet per a aquesta canco (Discogs) + d'on es va baixar
             ("artista", 1.0))     # internet per a l'artista (Deezer, Discogs, MusicBrainz...)


def reps_canco(et, art, tit, path=None):
    """{font: repartiment per families} d'UNA canco (les que en diuen alguna cosa). A part,
       "catala": {"catala": 0-1} si l'artista canta en catala (no es un estil: barreja)."""
    out = {}
    so = so_families(path) if path else {}
    if so:
        out["model"] = so
    de_art = et.artista(art) if et is not None and art else {}
    if et is not None and art and tit:
        de_c = et.canco(art, tit, de_art, path)
    else:
        de_c = pistes_fitxer(path) if path else {}
    for nom, tags in (("canco", de_c), ("artista", de_art)):
        r = llegeix_tags(tags)
        if r:
            out[nom] = r
    cat = max(es_catala(de_c), es_catala(de_art), 0.8 if catala.titol(tit) >= 0.8 else 0.0)
    if cat:
        out["catala"] = {"catala": cat}
    return out


def so_families(path):
    """{familia: part} segons com sona (el traductor; si no hi ha vector, pels noms dels estils)."""
    return estils.families(path) or repartiment(estils.etiquetes(estils.estils(path)))


def barreja(reps):
    """Els repartiments de cada font -> un de sol (PES_FONTS). El catala no es un estil: si l'artista
       canta en catala, aquella part se l'endu "catala" i la resta es queda com sona."""
    fonts = [(w, reps[nom]) for nom, w in PES_FONTS if reps.get(nom)]
    cat = (reps.get("catala") or {}).get("catala", 0.0)
    if not fonts:
        return {"catala": 1.0} if cat else {}
    out = _exp({h: sum(w * math.log(r.get(h, 0.0) + 1e-4) for w, r in fonts) for h in ESTILS})
    out = {k: v * (1 - cat) for k, v in out.items() if v > 0.002}
    if cat:
        out["catala"] = cat
    return out


def rep_canco(et, art, tit, path=None):
    """Repartiment per families d'UNA canco: el model (com sona), el que diu internet de la
       canco i el de l'artista (un artista pot fer tech house i afro house)."""
    return barreja(reps_canco(et, art, tit, path))


def caracteristiques(p):
    """Vector de 9 numeros que descriu com sona (del tros del mig). None si no es pot."""
    e = biblioteca.info(p)
    if e is not None and e.get("ft"):
        return e["ft"]
    ft = _mesura(p)
    if ft is not None and e is not None:
        e["ft"] = ft
    return ft


def _mesura_moltes(f, paths):
    """Les mesures del so de les que encara no en tenen, amb uns quants fils (com els kHz): amb una
       col.leccio sencera, una darrere l'altra eren uns quants minuts de mes."""
    from concurrent.futures import ThreadPoolExecutor
    falten = [p for p in paths if (biblioteca.info(p) or {}).get("ft") is None and biblioteca.info(p) is not None]
    if not falten:
        return
    f.say("   Mesurant com sonen %d cancons que encara no coneixia (nomes la primera vegada)..." % len(falten))
    fils = max(1, min(4, (os.cpu_count() or 2) - 1))
    with ThreadPoolExecutor(fils) as ex:
        for i in range(0, len(falten), fils * 4):
            f.comprova()
            tros = falten[i:i + fils * 4]
            f.progres(i, len(falten), "Mesurant com sona: " + os.path.basename(tros[0]))
            list(ex.map(caracteristiques, tros))
            if i % (fils * 48) == 0:
                biblioteca.desa_cau()
    biblioteca.desa_cau()


def _bpm_etiqueta(p):
    try:
        from mutagen import File as MFile
        a = MFile(p, easy=True)
        v = (a.get("bpm") or [""])[0] if a is not None else ""
        b = float(str(v).replace(",", "."))
        return b if 50 <= b <= 220 else None
    except Exception:
        return None


def _mesura(p):
    np = espectre._numpy()
    exe = espectre.ffmpeg_exe()
    if np is None or not exe:
        return None
    sr = 22050
    dur = espectre._durada(p) or 0
    inici = max(0.0, dur * 0.3 - 5) if dur > SEGONS + 20 else 0.0
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    try:
        r = subprocess.run([exe, "-v", "error", "-ss", "%.1f" % inici, "-t", str(SEGONS), "-i", p,
                            "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120, **kw)
    except Exception:
        return None
    x = np.frombuffer(r.stdout or b"", dtype=np.float32).astype(np.float64)
    if x.size < sr * 5:
        return None
    N, H = 2048, 1024
    n = 1 + (x.size - N) // H
    idx = np.arange(N)[None, :] + H * np.arange(n)[:, None]
    fr = x[idx] * np.hanning(N)
    rms = np.sqrt(np.mean(fr ** 2, axis=1)) + 1e-9
    if float(np.median(rms)) < 1e-4:
        return None
    S = np.abs(np.fft.rfft(fr, axis=1))
    P = S ** 2
    f = np.fft.rfftfreq(N, 1.0 / sr)
    tot = P.sum(axis=1) + 1e-12
    db = 20 * np.log10(rms)
    volum = float(np.mean(db))
    dinamica = float(np.percentile(db, 90) - np.percentile(db, 10))
    brillantor = float(np.mean((P * f).sum(axis=1) / tot) / 1000.0)
    greus = float(np.mean(P[:, f < 150].sum(axis=1) / tot))
    aguts = float(np.mean(P[:, (f >= 2000) & (f < 8000)].sum(axis=1) / tot))
    flux = np.maximum(np.diff(np.log1p(S), axis=0), 0).sum(axis=1)
    atac = float(np.mean(flux) / (S.shape[1] ** 0.5))
    soroll = float(np.mean(np.exp(np.mean(np.log(S + 1e-9), axis=1)) / (np.mean(S, axis=1) + 1e-9)))
    # tempo: autocorrelacio de l'envolupant d'atacs (60-180 BPM; o el BPM de l'etiqueta)
    env = flux - flux.mean()
    ac = np.correlate(env, env, mode="full")[env.size - 1:]
    fps = sr / H
    lags = np.arange(ac.size)
    rang = (lags >= fps * 60 / 180) & (lags <= fps * 60 / 60)
    pols = 0.0
    tempo = 0.0
    if rang.any() and ac[0] > 0:
        lag = lags[rang][int(np.argmax(ac[rang]))]
        tempo = 60.0 * fps / lag
        pols = float(ac[lag] / ac[0])
    bpm = _bpm_etiqueta(p)
    if bpm:
        tempo = bpm
    while tempo and tempo < 85:       # 64 i 128 son el mateix ball
        tempo *= 2
    while tempo > 175:
        tempo /= 2
    return [round(v, 4) for v in (volum, dinamica, brillantor, greus, aguts, atac, tempo, pols, soroll)]


# ---------------------------------------------------------------------------
#  Veins mes propers (el que ja has classificat tu ensenya el programa)
# ---------------------------------------------------------------------------
class Veins:
    def __init__(self, X, y, k=K_VEINS, cosinus=False):
        import numpy as np
        self.np = np
        self.cosinus = cosinus
        self.X = np.array(X, dtype=float)
        if cosinus and len(y):
            # vectors del model (1280): s'assemblen si apunten cap al mateix lloc
            self.X = self.X / (np.linalg.norm(self.X, axis=1, keepdims=True) + 1e-9)
        self.y = list(y)
        self.k = k
        self.mu = self.X.mean(axis=0) if len(self.y) else None
        sd = self.X.std(axis=0) if len(self.y) else None
        self.sd = np.where(sd > 1e-9, sd, 1.0) if sd is not None else None
        self.Z = (self.X - self.mu) / self.sd if len(self.y) else None

    def __len__(self):
        return len(self.y)

    def vota(self, ft, exclou=None):
        """{etiqueta: part dels vots} dels k veins (ponderats per la distancia)."""
        np = self.np
        if not len(self.y) or ft is None:
            return {}
        if self.cosinus:
            v = np.array(ft, dtype=float)
            d = 1.0 - self.X @ (v / (np.linalg.norm(v) + 1e-9))      # 0 = igual, 1 = res a veure
        else:
            z = (np.array(ft, dtype=float) - self.mu) / self.sd
            d = np.sqrt(((self.Z - z) ** 2).sum(axis=1))
        if exclou is not None:
            d[exclou] = np.inf
        ordre = np.argsort(d)[:self.k]
        vots = Counter()
        for i in ordre:
            if np.isfinite(d[i]):
                vots[self.y[i]] += 1.0 / ((0.05 if self.cosinus else 0.25) + d[i])
        s = sum(vots.values())
        return {k: v / s for k, v in vots.items()} if s else {}


# ---------------------------------------------------------------------------
#  1. Proposar la llista de generes
# ---------------------------------------------------------------------------
# Com s'assemblen les families (per ajuntar primer les que es trepitgen):
#   mateixa macro 1 (Tech House ~ Deep House), macros veines 1.5-2.8 (com mes baix,
#   mes s'assemblen: Catala ~ Pop, House ~ Techno...), mateix gran bloc 3
#   (electronica / ritmes / cancons), res a veure 4.
BLOC = {"house": "electronica", "techno": "electronica", "bass": "electronica", "dance": "electronica",
        "trance": "electronica", "reggae": "ritmes",
        "chill": "electronica", "classics": "ritmes", "latin": "ritmes", "urban": "ritmes",
        "pop": "cancons", "rock": "cancons", "local": "cancons", "other": "cancons"}
VEINES = {frozenset(k): d for k, d in [
    # segons quant se les confon el model (3.788 cancons, 27/12). Per ordre, el que s'ajunta si n'hi
    # ha mes de 10: Trance amb EDM, Bass amb House, Reggae amb Urba; House, Techno, Pop i Rock, sols
    (("local", "pop"), 1.5),          # (nomes si hi ha poca musica en catala)
    (("dance", "trance"), 2.0), (("techno", "trance"), 2.2), (("house", "bass"), 2.3), (("reggae", "urban"), 2.4),
    (("house", "techno"), 2.45), (("house", "dance"), 2.5), (("house", "chill"), 2.5), (("techno", "bass"), 2.5),
    (("trance", "bass"), 2.5), (("dance", "pop"), 2.6), (("classics", "pop"), 2.6), (("house", "classics"), 2.6),
    (("local", "rock"), 2.6), (("rock", "pop"), 2.65), (("reggae", "latin"), 2.7), (("latin", "urban"), 2.7),
    (("other", "pop"), 2.7), (("other", "rock"), 2.8), (("bass", "chill"), 2.8)]}
PRESENCIA_CATALA = 0.03
PRESENCIA = 0.025     # una familia amb menys d'aixo de les cancons no fa genere sola...
POQUES = 25           # ...si no arriba a 25 cancons


def distancia(a, b):
    """0 (la mateixa) .. 4 (res a veure) entre dues families."""
    if a == b:
        return 0
    ma, mb = MACRO[a], MACRO[b]
    if ma == mb:
        return 1
    v = VEINES.get(frozenset((ma, mb)))
    if v:
        return v
    return 3 if BLOC[ma] == BLOC[mb] else 4


def _dist_grups(g1, g2):
    d = [distancia(a, b) for a in g1["families"] for b in g2["families"]]
    return sum(d) / len(d)


def agrupa(comptes, minim=4, maxim=10):
    """De {familia: n cancons} a uns 10 generes (com a molt) TAN DIFERENTS COM ES POT entre ells:
       s'ajunten sempre els dos grups que mes s'assemblen (el nombre de cancons
       nomes desempata). Torna [{nom, families, n}] del mes gran al mes petit.
       Dos van a part: el catala, si n'hi ha prou (no es com sona, es la llengua: s'hauria ajuntat
       al pop encara que en tinguessis cent), i "Altres" (jazz, classica, country...), que no s'ajunta
       mai amb un genere de debo ni en gasta cap lloc."""
    total = sum(comptes.values()) or 1
    grups = [{"families": [k], "n": float(v)} for k, v in comptes.items() if v > 0]
    sols = []
    for g in list(grups):
        if len(grups) > 1 and g["families"] in (["other"], ["catala"]) and (
                g["families"] == ["other"] or g["n"] >= total * PRESENCIA_CATALA):
            grups.remove(g)
            if g["families"] == ["catala"]:
                minim, maxim = max(1, minim - 1), max(1, maxim - 1)
            if g["n"] >= total * 0.01:           # si gairebe no n'hi ha, "Altres" no surt a la llista
                sols.append(g)

    def ajunta(a, b):
        a["families"] += b["families"]
        a["n"] += b["n"]
        grups.remove(b)

    # 1. el que gairebe no hi es no fa genere (una llista de 15 cancons no fa servei i trauria el lloc
    #    a un genere mes diferent)
    poc = min(total * PRESENCIA, POQUES)
    grans = [g for g in grups if g["n"] >= poc] or sorted(grups, key=lambda g: -g["n"])[:1]
    petits, grups[:] = [g for g in grups if g not in grans], grans

    # 2. mentre en sobrin, o mentre n'hi hagi dos de la mateixa familia gran
    #    (distancia 1) i quedin mes del minim: s'ajunten els dos mes semblants
    while len(grups) > 1:
        d, n, a, b = min((_dist_grups(a, b), a["n"] + b["n"], ai, bi)
                         for ai, a in enumerate(grups) for bi, b in enumerate(grups) if ai < bi)
        if len(grups) > maxim or (d <= 1 and len(grups) > minim):
            ga, gb = grups[a], grups[b]
            if gb["n"] > ga["n"]:
                ga, gb = gb, ga
            ajunta(ga, gb)
        else:
            break

    # 3. ...va amb el que mes s'hi assembla; si no s'assembla a res, es queda fora
    for g in petits:
        k = g["families"][0]
        d, _n, m = min(((min(distancia(k, h) for h in x["families"]), -x["n"], x) for x in grups), key=lambda t: t[:2])
        if d < 3:
            m["families"].append(k)
            m["n"] += g["n"]
    grups += sols

    def macro_de(g):
        """La familia gran del grup, si gairebe tot es d'una (hip hop + R&B + una mica de reggae: Urba)."""
        ms = Counter()
        for k in g["families"]:
            ms[MACRO[k]] += comptes.get(k, 0)
        m, n = ms.most_common(1)[0]
        return m if len(ms) == 1 or n >= 0.7 * g["n"] else None

    grups.sort(key=lambda g: -g["n"])
    for g in grups:
        m = macro_de(g)
        top = max(g["families"], key=lambda k: comptes.get(k, 0))
        if len(g["families"]) == 1 or comptes.get(top, 0) >= 0.85 * g["n"]:
            g["nom"] = NOM_MACRO[MACRO[top]] if m else NOM_CURT[top]
        elif m:
            g["nom"] = NOM_MACRO[m]
        else:
            # "Melodic" o "Deep House" son maneres de fer techno o house, no el nom d'un genere
            # (abans sortia el genere "Melodic" amb els subgeneres "Techno Melodic" i "Trance Melodic")
            g["nom"] = NOM_MACRO[MACRO[top]] if MACRO[top] in ("house", "techno") else NOM_CURT[top]
        g["n"] = int(round(g["n"]))
        g["pct"] = round(100.0 * g["n"] / total, 1)
    noms = Counter(g["nom"] for g in grups)          # sense noms repetits
    for g in grups:
        if noms[g["nom"]] > 1:
            g["nom"] = NOM_CURT[max(g["families"], key=lambda k: comptes.get(k, 0))]
    for g in grups:
        g["subgeneres"] = subdivideix(g, comptes)
    # les families que ara no tens (el primer dancehall pot arribar dema): amb la que mes s'hi
    # assembla. Abans no eren a cap genere i la canco es quedava sense proposta o, pitjor, se
    # n'anava a un altre amb un 10. Si no s'assemblen a res del que tens, es queden fora.
    hi_son = {k for g in grups for k in g["families"]}
    per_afegir = [(k, _mes_proper(k, grups)) for k in NOM_FAMILIA if k not in hi_son and k != "other"]
    for k, on in per_afegir:
        if on is not None:
            on[0]["families"].append(k)
            on[1]["families"].append(k)
    return grups


def _mes_proper(k, generes):
    """(genere, subgenere) amb la familia que mes s'assembla a k; None si no n'hi ha cap de veina."""
    d, _i, g, x = min(((distancia(k, h), i, g, x) for i, g in enumerate(generes) for x in g["subgeneres"]
                       for h in x["families"]), key=lambda t: t[:2], default=(9, 0, None, None))
    return (g, x) if d < 3 else None


def nom_sub(familia_, genere):
    """El nom d'un subgenere: sempre amb el nom del genere dins (Tech House, Melodic
       Techno...), perque la llista intel.ligent "Genere conte House" el reculli."""
    base = NOM_CURT.get(familia_, familia_)
    if genere.lower() in base.lower():
        return base
    if base.lower() in genere.lower():
        return genere
    return "%s %s" % (base, genere)


def subdivideix(g, comptes):
    """1-3 subgeneres d'un genere: les families amb mes pes (>=10%) i la resta amb
       la que mes s'hi assembla. [{nom, families, n}]"""
    fams = sorted(g["families"], key=lambda k: -comptes.get(k, 0))
    tot = sum(comptes.get(k, 0) for k in fams) or 1
    caps = [k for k in fams if comptes.get(k, 0) >= PART_SUB * tot][:MAX_SUB] or fams[:1]
    subs = {k: [k] for k in caps}
    for k in fams:
        if k not in subs:
            desti = min(caps, key=lambda c: (distancia(k, c), -comptes.get(c, 0)))
            subs[desti].append(k)
    out, vistos = [], set()
    for k in caps:
        nom = nom_sub(k, g["nom"])
        if nom.lower() in vistos:                 # dues families amb el mateix nom: van juntes
            next(x for x in out if x["nom"].lower() == nom.lower())["families"] += subs[k]
            continue
        vistos.add(nom.lower())
        out.append({"nom": nom, "families": subs[k], "n": int(round(sum(comptes.get(x, 0) for x in subs[k])))})
    return out


# ---------------------------------------------------------------------------
#  Estructura desada: [{nom, subgeneres: [{nom, families}]}] (+ "families" = totes)
# ---------------------------------------------------------------------------
def estructura(generes):
    """La llista de l'usuari amb subgeneres (les velles, sense, en tenen un: el genere)."""
    out = []
    for g in generes or []:
        subs = [x for x in (g.get("subgeneres") or []) if (x.get("nom") or "").strip()]
        if not subs:
            subs = [{"nom": g["nom"], "families": list(g.get("families") or [])}]
        # una familia d'una altra versio del programa, que ja no existeix, feia petar totes les propostes
        subs = [dict(x, families=[k for k in x.get("families") or [] if k in NOM_FAMILIA]) for x in subs]
        fams = [k for x in subs for k in x.get("families") or []]
        out.append({"nom": g["nom"], "subgeneres": subs, "families": fams})
    return out


def mapa_etiquetes(generes):
    """{etiqueta Genere en minuscules: (genere, subgenere)}. El nom del genere sol
       tambe val (una canco que es House pero no de cap subgenere)."""
    m = {}
    for g in estructura(generes):
        m[g["nom"].strip().lower()] = (g["nom"], g["nom"])
        for x in g["subgeneres"]:
            m.setdefault(x["nom"].strip().lower(), (g["nom"], x["nom"]))
    return m


def avisos_noms(generes):
    """Subgeneres que la llista intel.ligent del rekordbox ("Genere conte X") no
       recolliria be: sense el nom del seu genere, o amb el d'un altre genere."""
    est = estructura(generes)
    out = []
    for g in est:
        for x in g["subgeneres"]:
            n = x["nom"].lower()
            if g["nom"].lower() not in n:
                out.append({"genere": g["nom"], "sub": x["nom"], "tipus": "falta"})
            for h in est:
                if h is not g and h["nom"].lower() in n and h["nom"].lower() not in g["nom"].lower():
                    out.append({"genere": g["nom"], "sub": x["nom"], "tipus": "altre", "altre": h["nom"]})
    return out


def _linies_grups(grups):
    return ["   %s  (%d, %.1f%%)\n        %s\n        %s" % (
        g["nom"], g["n"], g["pct"],
        " · ".join("%s [%s]" % (x["nom"], ", ".join(NOM_FAMILIA[k] for k in x["families"]))
                   for x in g.get("subgeneres") or []),
        ", ".join(g.get("exemples") or [])) for g in grups]


def proposa_generes(f, quina=None):
    """Aturada a mig cami (o pausada): report amb el que s'havia trobat fins aleshores."""
    _FEINA[0] = f
    try:
        return _proposa_generes(f, quina)
    except Aturada:
        r = f.instantania() or {}
        try:
            escriu_report(f, "Proposta de generes (aturada)",
                          [("Estat", "aturada a peticio teva"), ("Artistes", r.get("artistes", 0)),
                           ("Artistes mirats", "%d de %d" % (f.fet, f.total) if f.total else "-")],
                          [("GENERES PROPOSATS FINS ARA", "Amb els artistes mirats abans d'aturar. El que "
                            "s'havia mirat queda desat: la propera vegada no es torna a preguntar.",
                            _linies_grups(r.get("grups") or []))])
        except Exception as e:      # noqa: BLE001 - el report no ha de tapar l'aturada
            f.say("   (no he pogut escriure el report: %s)" % e)
        raise
    finally:
        _FEINA[0] = None


def _proposa_generes(f, quina=None):
    cfg = config.carrega()
    arrels = _arrels(cfg, quina or ["noves", "coleccio"])
    fitxers = fitxers_de(arrels)
    sp = _spotify_si_pot(f, cfg)
    et = Etiquetes(f, cfg, sp)
    f.say("== Mirant de quin estil es la teva musica (%d cancons) ==" % len(fitxers))
    f.say("   Fonts: com sona cada canco i, a internet, %s" % ", ".join(
        x for x, si in (("Deezer", True), ("Discogs", et.token_dg), ("Spotify", et.sp), ("Last.fm", et.clau_lfm),
                        ("MusicBrainz si cap no en sap res", True)) if si))
    per_artista, complet, canco_art = Counter(), {}, []
    for p in fitxers:
        art, _tit = biblioteca.art_tit(p)
        if art:
            per_artista[artista_principal(art)] += 1
            complet.setdefault(artista_principal(art), art)     # "KC & The Sunshine Band" (per Discogs)
        canco_art.append((p, artista_principal(art) if art else ""))
    t0 = time.time()
    res = {"grups": [], "artistes": len(per_artista), "cancons": len(fitxers), "sense": 0}
    f.parcial = lambda: res
    de_art = {}

    # Internet: cada font comenca ja pel seu compte (fils), mentre aqui s'escolta
    pre = et.precarrega([complet.get(a, a) for a in per_artista])
    try:
        return _proposa_generes_2(f, fitxers, per_artista, complet, canco_art, et, pre, t0, res, de_art)
    finally:
        pre.atura()


def _escolta_totes(f, fitxers, t0, de=""):
    """El model escolta les que encara no ha escoltat (ffmpeg i model alhora), dient com va."""
    falten = [p for p in fitxers if estils.estils(p) is None]
    if not falten:
        return
    f.say("")
    f.say("== Escoltant com sona cada canco%s (%d de %d encara no les havia escoltat) ==" % (de, len(falten), len(fitxers)))

    def cada(i, n, p):
        if i % 10 == 1:
            f.progres(i - 1, n, "Escoltant: " + os.path.basename(p))
        if i % 100 == 0:
            biblioteca.desa_cau()
            f.say("   %d de %d escoltades (%s)" % (i, n, _durada(time.time() - t0)))
    estils.escolta_moltes(falten, f.comprova, cada, lambda t: f.say("   (%s)" % t))
    biblioteca.desa_cau()
    f.say("   Escoltades (%s)" % _durada(time.time() - t0))


def _proposa_generes_2(f, fitxers, per_artista, complet, canco_art, et, pre, t0, res, de_art):
    # 1) Com sona cada canco (el model d'Essentia, sense internet): el que mes pesa
    cfg = et.cfg
    model = _model_a_punt(f, cfg.get("classificacio") or {})
    if model:
        _escolta_totes(f, fitxers, t0)

    de_so = {}

    def suma():
        """Per CANCO: el model (com sona) i el que diu internet de l'artista, amb PES_FONTS."""
        comptes, exemples, etiquetes, sense = Counter(), {}, {}, 0
        for p, art in canco_art:
            reps = {}
            tags = de_art.get(art) or {}
            r = llegeix_tags(tags)
            if r:
                reps["artista"] = r
            if es_catala(tags):
                reps["catala"] = {"catala": es_catala(tags)}
            tags_so = estils.etiquetes(estils.estils(p)) if model else {}
            if model:
                if p not in de_so:
                    de_so[p] = so_families(p)
                if de_so[p]:
                    reps["model"] = de_so[p]
            rep = barreja(reps)
            if not rep:
                sense += 1
                continue
            # al quadrat: que compti sobretot l'estil que te mes numeros (si no, mig punt aqui i mig
            # alla de cada canco fan sortir estils que no tens)
            tot2 = sum(w * w for w in rep.values())
            for k, w in rep.items():
                comptes[k] += w * w / tot2
                if w >= 0.3 and art:
                    exemples.setdefault(k, [])
                    if len(exemples[k]) < 6 and art not in exemples[k]:
                        exemples[k].append(art)
            n_art = per_artista.get(art) or 1
            for t, w in (de_art.get(art) or {}).items():
                k = familia(t)
                if k:
                    etiquetes.setdefault(k, Counter())[t.lower()] += w / n_art
            for t, w in tags_so.items():
                k = familia(t)
                if k:
                    etiquetes.setdefault(k, Counter())[t.lower()] += 2 * w
        return comptes, exemples, etiquetes, sense

    def parcial():
        with et._lock:
            for a in per_artista:
                de_art[a] = et._junta("fa", sa(a))
        c, e, t, sn = suma()
        res.update(grups=_amb_exemples(agrupa(c), e, t), sense=sn)
    pre.espera(f, t0, parcial)
    f.say("")
    f.say("== Ajuntant el que diu cada font per a cada artista ==")
    for i, (art, n) in enumerate(per_artista.most_common(), 1):
        f.comprova()
        f.progres(i - 1, len(per_artista), art)
        de_art[art] = et.artista(complet.get(art, art))
        if i % 50 == 0:
            f.say("   %d de %d artistes mirats (%s)" % (i, len(per_artista), _durada(time.time() - t0)))
        if i % 40 == 0:
            c, e, t, sn = suma()
            res.update(grups=_amb_exemples(agrupa(c), e, t), sense=sn)
    et.desa(forca=True)
    # Els que han fallat (MusicBrainz saturat, Discogs que diu prou...) es tornen a
    # provar al final, amb paciencia: l'usuari prefereix esperar a uns generes mal fets.
    # si no ha contestat cap font per a cap artista no es que estiguin saturades: no hi ha internet, i
    # esperar 14 minuts no hi fa res
    tall = len(et.fallats) >= max(1, 0.9 * len(per_artista)) and not sum(et.respostes.values())
    if tall:
        f.say("   !! Cap font d'internet no respon: mira la connexio. Et proposo els generes nomes per com sonen.")
    for passada, espera in enumerate(ESPERES_REINTENT, 1):
        if not et.fallats or tall:
            break
        torna = et.torna_a_provar()
        f.say("")
        f.say("== Torno a provar %d artistes que no s'han pogut mirar del tot (passada %d de %d, "
              "espero %s) ==" % (len(torna), passada, len(ESPERES_REINTENT), _durada(espera)))
        fi = time.time() + espera
        while time.time() < fi:
            f.comprova()
            time.sleep(min(1.0, max(0.0, fi - time.time())))
        p2 = et.precarrega(torna)
        try:
            p2.espera(f, t0)
        finally:
            p2.atura()
        for j, a in enumerate(torna, 1):
            f.comprova()
            f.progres(j - 1, len(torna), a)
            de_art[artista_principal(a)] = et.artista(a)
        et.desa(forca=True)
        f.say("   Encara en falten %d" % len(et.fallats))
    f.progres(len(per_artista), len(per_artista), "")
    if et.respostes:
        f.say("   Han dit l'estil: %s (de %d artistes; la resta ja era a la memoria o no en diuen res)"
              % (", ".join("%s %d" % (NOMS_FONT.get(n, n), v) for n, v in et.respostes.most_common()),
                 len(per_artista)))
    comptes, exemples, etiquetes, sn = suma()
    sense = [sn]
    grups = _amb_exemples(agrupa(comptes), exemples, etiquetes)
    if tall and not grups:
        raise RuntimeError("No em contesta cap web de les que diuen l'estil dels artistes: mira la connexió a Internet i torna-ho a provar.")
    res.update(grups=grups, sense=sense[0], families=[{"clau": k, "nom": NOM_FAMILIA[k], "n": int(round(v))}
                                                     for k, v in comptes.most_common()])
    f.say("")
    f.say("== Proposta: %d generes ==" % len(grups))
    for g in grups:
        f.say("   %-24s %5d cancons (%4.1f%%)   %s" % (g["nom"], g["n"], g["pct"], ", ".join(g["exemples"][:4])))
        f.say("      %s" % " · ".join(x["nom"] for x in g["subgeneres"]))
    if sense[0]:
        f.say("   (%d cancons sense cap pista d'estil: ni internet ni el model)" % sense[0])
    res["no_mirats"] = et.no_mirats
    if et.no_mirats:
        f.say("")
        f.say("   !! %d artistes no s'han pogut mirar perque les fonts no responien (%s). No ho he"
              % (et.no_mirats, ", ".join(sorted(NOMS_FONT.get(x, x) for x in et.errors))))
        f.say("      desat: torna a fer la proposta mes tard i es tornaran a mirar (la resta ja no).")
    escriu_report(f, "Proposta de generes", [("Cancons", len(fitxers)), ("Artistes", len(per_artista)),
                                            ("Generes", len(grups)),
                                            ("Artistes que no s'han pogut mirar", et.no_mirats)],
                  [("GENERES PROPOSATS", "Genere (cancons), subgeneres (el que va a l'etiqueta) i artistes d'exemple.",
                    _linies_grups(grups))])
    return res


def _durada(s):
    s = int(s)
    return "%d min %02d s" % (s // 60, s % 60) if s >= 60 else "%d s" % s


def _amb_exemples(grups, exemples, etiquetes):
    for g in grups:
        ex = []
        for k in g["families"]:
            ex += [a for a in exemples.get(k, []) if a not in ex]
        g["exemples"] = ex[:6]
        tg = Counter()
        for k in g["families"]:
            tg.update(etiquetes.get(k, {}))
        g["etiquetes"] = [t for t, _ in tg.most_common(6)]
    return grups


def desa_generes(generes):
    """[{nom, subgeneres: [{nom, families}]}] -> config. Torna la llista desada.
       Una familia nomes pot ser a un subgenere; un nom (genere o subgenere) un sol cop."""
    net, vistos, fams_vistes = [], set(), set()
    for g in generes or []:
        nom = (g.get("nom") or "").strip()
        if not nom or nom.lower() in vistos:
            continue
        vistos.add(nom.lower())
        subs = g.get("subgeneres") or [{"nom": nom, "families": g.get("families") or []}]
        subs_net = []
        for x in subs:
            ns = (x.get("nom") or "").strip()
            fams = [k for k in x.get("families") or [] if k in NOM_FAMILIA and k not in fams_vistes]
            fams_vistes.update(fams)
            if not ns:
                continue
            if ns.lower() in vistos and ns.lower() != nom.lower():
                continue
            vistos.add(ns.lower())
            subs_net.append({"nom": ns, "families": fams})
        if not subs_net:
            subs_net = [{"nom": nom, "families": []}]
        net.append({"nom": nom, "subgeneres": subs_net, "families": [k for x in subs_net for k in x["families"]]})
    config.actualitza({"classificacio": {"generes": net}})
    return net


# ---------------------------------------------------------------------------
#  2. Proposar genere i energia de cada canco
# ---------------------------------------------------------------------------
def _ruta_descarts():
    return config.ruta_dades("classifica_descartades.json")


def _clau_descart(p, camp, valor):
    art, tit = biblioteca.art_tit(p)
    return "%s|%s|%s|%s" % (sa(art), sa(tit), camp, (valor or "").lower())


def descarta(claus):
    with config.canvia_json(_ruta_descarts(), {}) as d:
        for c in claus or []:
            if c:
                d[c] = time.strftime("%Y-%m-%d")
        return len(d)


def _per_genere(rep, generes):
    """Repartiment per families -> {nom del genere: pes} (generes = estructura()). Una familia que
       no es a cap genere va al que mes s'hi assembla, pero nomes amb mig pes."""
    out, est = Counter(), estructura(generes)
    on = {k: g["nom"] for g in est for k in g["families"]}
    for k, v in rep.items():
        if k in on:
            out[on[k]] += v
        else:
            prop = _mes_proper(k, est)
            if prop is not None:
                out[prop[0]["nom"]] += 0.5 * v
    return out


def genere_catala(generes):
    """El genere que es NOMES per a la musica en catala, o None. Si el catala va junt amb un altre
       estil (Pop), mana com sona la canco: un reggaeton en catala va a Llati."""
    return next((g["nom"] for g in estructura(generes) if g["families"] == ["catala"]), None)


def _normalitza(d):
    d = {k: v for k, v in d.items() if v > 0}
    s = sum(d.values())
    return {k: v / s for k, v in d.items()} if s else {}


def tria_sub(G, rep_net, vots_so):
    """El subgenere dins del genere G: (nom, pes 0-1). Si no esta clar (<0.4), el
       nom del genere sol (la canco es d'aquest genere pero de cap subgenere)."""
    subs = [x["nom"] for x in G["subgeneres"]]
    if len(subs) == 1:
        return subs[0], 1.0
    p_net = _normalitza({x["nom"]: sum(rep_net.get(k, 0.0) for k in x["families"]) for x in G["subgeneres"]})
    p_so = _normalitza({k: v for k, v in (vots_so or {}).items() if k in subs})
    if p_net and p_so:
        ps = Counter({k: 0.65 * v for k, v in p_net.items()}) + Counter({k: 0.35 * v for k, v in p_so.items()})
    else:
        ps = Counter(p_net or p_so)
    if not ps:
        return G["nom"], 0.0
    sub, pes = ps.most_common(1)[0]
    return (sub if pes >= 0.4 else G["nom"]), pes


def _norm_genere(rep, generes):
    """{genere: part del total}. El que no encaixa amb cap genere de la llista NO es reparteix
       entre els altres: resta punts (abans una canco de jazz amb una mica de pop era Pop amb un 10)."""
    if "catala" in rep and genere_catala(generes) is None and len(rep) > 1:
        rep = {k: v for k, v in rep.items() if k != "catala"}
    s = sum(rep.values())
    return {g: v / s for g, v in _per_genere(rep, generes).items() if v > 0} if s else {}


def _model_a_punt(f, cl):
    """El model que escolta (estils.py): el baixa la primera vegada. False si no es pot."""
    from . import estils
    if not cl.get("model_so", True):
        return False
    if not estils.disponible():
        f.say("   (No puc fer servir el model que reconeix l'estil pel so: %s.)" % estils.per_que_no())
        return False
    try:
        return estils.prepara(f)
    except Aturada:
        raise
    except Exception as e:      # noqa: BLE001 - sense model es fa com abans
        f.say("   (No he pogut baixar el model que reconeix l'estil pel so: %s. Ho faig sense.)" % e)
        return False


def _escolta(f, p):
    from . import estils
    try:
        estils.analitza(p)
    except Aturada:
        raise
    except Exception as e:      # noqa: BLE001
        f.say("   (no he pogut escoltar %s: %s)" % (os.path.basename(p), e))


class PerArtista:
    """El genere que TU has posat a les altres cancons del mateix artista. Es la pista mes segura
       del que internet i el so no saben: que Els Catarres van a "Catala" i no a Pop."""

    def __init__(self):
        self.gen, self.sub, self.de = {}, {}, {}

    @staticmethod
    def clau(art):
        return sa(artista_principal(art or ""))

    def afegeix(self, p, art, gs):
        k = self.clau(art)
        if k:
            self.gen.setdefault(k, Counter())[gs[0]] += 1
            self.sub.setdefault(k, Counter())[gs[1]] += 1
            self.de[os.path.normcase(p)] = (k, gs)

    def vota(self, p, art):
        """({genere: part}, {subgenere: part}, quantes) sense comptar la mateixa canco."""
        k = self.clau(art)
        g, s = Counter(self.gen.get(k) or {}), Counter(self.sub.get(k) or {})
        jo = self.de.get(os.path.normcase(p))
        if jo and jo[0] == k:
            g[jo[1][0]] -= 1
            s[jo[1][1]] -= 1
        g, s = +g, +s
        return _normalitza(g), _normalitza(s), sum(g.values())


PES_VEINS = 0.25        # les cancons teves que sonen semblant (la resta: el model i internet)
PES_ARTISTA = 0.5       # com a molt, el que has posat a altres cancons del mateix artista


def _sense(d, g):
    return _normalitza({k: v for k, v in (d or {}).items() if k != g})


def vota_genere(p_net, p_so, p_art, n_art, remix=False, cat=None):
    """Els vots de cada genere (0-1). Els altres temes de l'artista pesen mes com mes n'hi ha
       (1 = 25%, 3 = 37%...) i menys si es un remix (sona com qui l'ha remesclat).
       cat = el genere nomes per al catala (o None): va a part, perque com sona no diu en quina llengua
       es. Ho diuen internet i, sobretot, on has posat les altres del mateix artista."""
    if cat:
        pc, meu = p_net.get(cat, 0.0), (p_art or {}).get(cat, 0.0)
        if n_art and meu >= 0.5:
            pc = max(pc, meu * (1 - 0.4 / n_art))
        elif n_art >= 2:                # el seu artista el poses en un altre genere
            pc /= n_art
        resta = vota_genere(_sense(p_net, cat), _sense(p_so, cat), _sense(p_art, cat), n_art, remix)
        pg = Counter({g: (1 - pc) * v for g, v in resta.items()})
        if pc:
            pg[cat] = pc
        return pg
    if p_net and p_so:
        pg = Counter({g: (1 - PES_VEINS) * v for g, v in p_net.items()})
        pg.update({g: PES_VEINS * v for g, v in p_so.items()})
    elif p_net:
        pg = Counter(p_net)
    else:
        pg = Counter({g: 0.8 * v for g, v in p_so.items()})
    if p_art and n_art:
        w = PES_ARTISTA * n_art / (n_art + 1.0) * (0.4 if remix else 1.0)
        pg = Counter({g: (1 - w) * v for g, v in pg.items()})
        pg.update({g: w * v for g, v in p_art.items()})
    return pg


def decideix_energia(vots):
    """(energia, puntuacio 0-1, mitjana) a partir dels vots dels veins. Es una escala: els vots del grau
       del costat compten la meitat (un +4 amb veins de +3 i +5 es bon senyal). Abans nomes comptaven els
       exactes i quasi cap proposta arribava al 7,5; ara hi arriben un 15-30% i un 90-94% d'aquestes
       encerten amb un grau de marge (simulat, 27/12)."""
    en, pes = max(vots.items(), key=lambda kv: kv[1])
    # l'energia mitjana dels veins (mes estable quan els vots es reparteixen)
    mitjana = sum(int(x[1]) * w for x, w in vots.items())
    if pes < 0.5:
        en = "+%d" % max(2, min(5, int(round(mitjana))))
        pes = vots.get(en, pes)
    n = int(en[1])
    return en, min(1.0, pes + 0.5 * sum(vots.get("+%d" % k, 0.0) for k in (n - 1, n + 1))), mitjana


class VeinsEnergia:
    """L'energia segons les teves cancons mes semblants. "Semblants" es pot mesurar de tres maneres
       (les 9 mesures del so, el model que escolta, o totes dues): es proven amb LES TEVES cancons
       que ja tenen energia, amagant-ne una cada cop, i es fa servir la que encerta mes."""
    MOSTRA = 500          # com a molt, amb quantes es prova
    NOMS = {"ft": "volum, ritme i brillantor", "em": "el model que escolta", "tot": "el model i les mesures del so"}

    def __init__(self, ft, y, em=None, minim=MINIM_DEFECTE):
        self.y = y
        self.v = {"ft": Veins(ft, y)}
        em = em or [None] * len(y)
        self.amb_em = [i for i, x in enumerate(em) if x is not None]
        self.pos_em = {i: j for j, i in enumerate(self.amb_em)}
        if len(self.amb_em) >= 0.9 * len(y):
            self.v["em"] = Veins([em[i] for i in self.amb_em], [y[i] for i in self.amb_em], cosinus=True)
        self.com, self.encert = "ft", None
        self._prova(ft, em, minim)

    def vota(self, ft, em, exclou=None, com=None):
        com = com or self.com
        a = self.v["ft"].vota(ft, exclou) if com != "em" else {}
        b = self.v["em"].vota(em, self.pos_em.get(exclou)) if com != "ft" and em is not None and "em" in self.v else {}
        if a and b:
            return {k: (a.get(k, 0) + b.get(k, 0)) / 2 for k in set(a) | set(b)}
        return a or b or self.v["ft"].vota(ft, exclou)

    def _prova(self, ft, em, minim):
        """De cada manera: quantes n'encerta (exacte, i amb un grau de marge)."""
        n = len(self.y)
        quins = range(n) if n <= self.MOSTRA else [int(i * n / self.MOSTRA) for i in range(self.MOSTRA)]
        millor = None
        for com in ["ft"] + (["em", "tot"] if "em" in self.v else []):
            err, segures = [], []
            for i in quins:
                en, pes, _m = decideix_energia(self.vota(ft[i], em[i], i, com))
                e = abs(int(en[1]) - int(self.y[i][1]))
                err.append(e)
                if 10 * pes >= minim:
                    segures.append(e)
            mitja = sum(err) / len(err)
            if millor is None or mitja < millor - 0.01:        # (si empaten, la mes senzilla)
                millor, self.com = mitja, com
                pct = lambda x, lim: int(round(100.0 * sum(1 for e in x if e <= lim) / len(x))) if x else None  # noqa: E731
                self.encert = {"exacte": pct(err, 0), "un": pct(err, 1), "n": len(err), "com": self.NOMS[com],
                               "segures": len(segures), "segures_exacte": pct(segures, 0), "segures_un": pct(segures, 1)}


def _apres_abans(cfg):
    """Qui ja havia classificat amb el programa abans que es desés quins generes havia posat ell
       ("gu"): si ja va fer les llistes DJ o va descartar propostes, els que te son seus."""
    from . import llistes_dj
    return bool(llistes_dj.llistes_fetes() or config.llegeix_json(_ruta_descarts(), {}))


def _generes_teus(paths, mapa, cfg):
    """Els fitxers amb un genere de la llista posat (o acceptat) per l'usuari."""
    amb = [p for p in paths if (biblioteca.info(p) or {}).get("g", "").strip().lower() in mapa]
    teus = {p for p in amb if biblioteca.genere_teu(biblioteca.info(p))}
    if not teus and amb and _apres_abans(cfg):
        for p in amb:
            biblioteca.desa_genere_teu(p, biblioteca.info(p)["g"])
        teus = set(amb)
    return teus


def proposa(f, quina=None, camps=("genere", "energia"), totes_energia=False, minim=None,
            paths=None, parcial=True, report=True, totes_genere=False):
    """paths: nomes aquests fitxers (Revisar les noves); parcial/report a False quan
       la crida una altra feina que ja fa el seu resultat i el seu report.
       totes_genere: tambe a les que ja tenen un genere de la llista que hi has posat tu."""
    cfg = config.carrega()
    cl = cfg.get("classificacio") or {}
    generes = estructura(cl.get("generes"))
    mapa = mapa_etiquetes(generes)
    per_nom = {g["nom"]: g for g in generes}
    minim = float(minim if minim is not None else cl.get("minim", MINIM_DEFECTE))
    vol_gen = "genere" in camps and bool(generes)
    vol_en = "energia" in camps
    if "genere" in camps and not generes:
        f.say("   Encara no has desat la teva llista de generes: nomes proposo l'energia.")
    if paths is not None:
        arrels = ["les noves"]
        fitxers = [p for p in paths if os.path.isfile(p)]
    else:
        arrels = _arrels(cfg, quina or ["noves"])
        fitxers = fitxers_de(arrels)
    k = _carpetes(cfg)
    base = [x for x in (k.get("noves"), k.get("coleccio")) if x and os.path.isdir(x)]
    desc = config.llegeix_json(_ruta_descarts(), {}) or {}
    propostes = []
    res = {"propostes": propostes, "minim": minim, "generes": [g["nom"] for g in generes], "feina_id": f.id,
           "apresos": {}, "arbre": [{"nom": g["nom"], "subs": [x["nom"] for x in g["subgeneres"]]} for g in generes]}
    if parcial:
        f.parcial = res
    so = espectre.disponible()
    model = _model_a_punt(f, cl)          # tambe per a l'energia (VeinsEnergia)
    t0 = time.time()
    # Internet comenca ja, cada font pel seu compte (fils), mentre aqui s'escolta i s'apren
    sp = _spotify_si_pot(f, cfg) if vol_gen else None
    et = Etiquetes(f, cfg, sp, model) if vol_gen else None
    pre = None
    if et is not None:
        at = [biblioteca.art_tit(p) for p in fitxers]
        pre = et.precarrega(cancons=at)
    try:
        return _proposa_2(f, cfg, cl, generes, mapa, per_nom, minim, vol_gen, vol_en, arrels, fitxers, base,
                          desc, propostes, res, so, model, t0, et, pre, totes_energia, parcial, report, camps,
                          totes_genere)
    finally:
        if pre is not None:
            pre.atura()


def _proposa_2(f, cfg, cl, generes, mapa, per_nom, minim, vol_gen, vol_en, arrels, fitxers, base,
               desc, propostes, res, so, model, t0, et, pre, totes_energia, parcial, report, camps, totes_genere):
    # --- el que ja tens classificat ensenya el programa (veins) ---
    f.say("== Aprenent de les teves cancons ==")
    if not so:
        f.say("   (Sense ffmpeg/numpy no puc escoltar com sonen: l'energia no es pot proposar.)")
    X_en, y_en, X_gen, y_gen, y_sub, idx = [], [], [], [], [], {}
    em_en = []
    X_em, y_em, y_em_sub = [], [], []
    totes = fitxers_de(base)
    teus = _generes_teus(totes, mapa, cfg)
    mostra_ = [p for p in totes if p in teus or biblioteca.energia((biblioteca.info(p) or {}).get("al")) in ENERGIES_SO]
    per_artista = PerArtista()
    for p in teus:
        per_artista.afegeix(p, biblioteca.art_tit(p)[0], mapa[biblioteca.info(p)["g"].strip().lower()])
    if so:
        if model:
            ja = set(mostra_)
            _escolta_totes(f, mostra_ + [p for p in fitxers if p not in ja], t0)
        _mesura_moltes(f, list(dict.fromkeys(mostra_ + fitxers)))
        for i, p in enumerate(mostra_, 1):
            f.comprova()
            if i % 20 == 1:
                f.progres(i - 1, len(mostra_), "Escoltant: " + os.path.basename(p))
            ft = caracteristiques(p)
            if model:
                _escolta(f, p)
            if i % 200 == 0:
                biblioteca.desa_cau()
            if ft is None:
                continue
            e = biblioteca.info(p) or {}
            en = biblioteca.energia(e.get("al"))
            if en in ENERGIES_SO:
                idx.setdefault(os.path.normcase(p), {})["en"] = len(y_en)
                X_en.append(ft)
                y_en.append(en)
                em_en.append(estils.vector(p) if model else None)
            gs = mapa.get((e.get("g") or "").strip().lower()) if p in teus else None
            if gs:
                idx.setdefault(os.path.normcase(p), {})["gen"] = len(y_gen)
                X_gen.append(ft)
                y_gen.append(gs[0])
                y_sub.append(gs[1])
                em = estils.vector(p) if model else None
                if em is not None:
                    idx[os.path.normcase(p)]["gem"] = len(y_em)
                    X_em.append(em)
                    y_em.append(gs[0])
                    y_em_sub.append(gs[1])
        biblioteca.desa_cau()
    v_en = VeinsEnergia(X_en, y_en, em_en, minim) if vol_en and len(y_en) >= 20 else None
    amb_em = len(y_em) >= 30           # com sona segons el model: molt millor que les 9 mesures
    if amb_em:
        v_gen, v_sub = Veins(X_em, y_em, cosinus=True), Veins(X_em, y_em_sub, cosinus=True)
        f.say("   Les compararé amb el model que escolta (%d cancons teves amb genere)." % len(y_em))
    else:
        v_gen = Veins(X_gen, y_gen) if len(y_gen) >= 30 else None
        v_sub = Veins(X_gen, y_sub) if len(y_gen) >= 30 else None
    res["apresos"] = {"energia": len(y_en), "genere": len(y_gen)}
    f.say("   %d cancons amb energia i %d amb un dels teus generes per comparar." % (len(y_en), len(y_gen)))
    if v_en is not None:
        x = res["encert_energia"] = v_en.encert
        f.say("   Energia: comparo %s. Provat amb %d cancons teves (amagant-ne l'energia): n'encerto el %d%% "
              "exactes i el %d%% amb un grau de marge." % (x["com"], x["n"], x["exacte"], x["un"]))
        if x["segures"]:
            f.say("   De les que tenen %.1f punts o mes (%d): %d%% exactes, %d%% amb un grau de marge." % (
                minim, x["segures"], x["segures_exacte"], x["segures_un"]))
    if vol_en and v_en is None:
        f.say("   Per proposar l'energia em calen almenys 20 cancons teves amb energia de +2 a +5.")

    # --- les propostes ---
    cat = genere_catala(generes)
    f.say("")
    f.say("== Proposant per a %d cancons de %s ==" % (len(fitxers), ", ".join(arrels)))
    f.say("   Nomes et proposo canvis: no toco res fins que no ho apliquis.")
    ultim = time.time()
    for i, p in enumerate(fitxers, 1):
        f.comprova()
        viu = pre is not None and pre.viu()
        f.progres(i - 1, len(fitxers), os.path.basename(p) + ("  (internet: %s)" % pre.com_va() if viu else ""))
        e = biblioteca.info(p) or {}
        art, tit = biblioteca.art_tit(p)
        if viu:
            pre.espera_canco(f, art, tit)
            if time.time() - ultim >= 60:
                ultim = time.time()
                f.say("   %d de %d cancons mirades. Internet: %s (%s)" % (i - 1, len(fitxers), pre.com_va(),
                                                                          _durada(time.time() - t0)))
        ft = caracteristiques(p) if so else None
        if model:
            _escolta(f, p)
        jo = idx.get(os.path.normcase(p), {})
        vg, jg = (estils.vector(p), jo.get("gem")) if amb_em else (ft, jo.get("gen"))
        fila = {"path": p, "nom": os.path.basename(p), "artista": art, "titol": tit,
                "genere_actual": e.get("g", ""), "energia_actual": biblioteca.energia(e.get("al")),
                "khz": e.get("khz"), "dur": e.get("d")}
        hi_ha = False
        if vol_gen and (totes_genere or p not in teus):
            reps = reps_canco(et, art, tit, p)
            rep_net = barreja(reps)
            p_net = _norm_genere(rep_net, generes)
            p_model = _norm_genere(reps.get("model") or {}, generes)
            p_int = _norm_genere(barreja({k: v for k, v in reps.items() if k != "model"}), generes)
            p_so = v_gen.vota(vg, jg) if v_gen is not None and vg is not None else {}
            p_art, s_art, n_art = per_artista.vota(p, art)
            pg = vota_genere(p_net, p_so, p_art, n_art, bool(versio_de(tit)), cat)
            if pg:
                g, pes = pg.most_common(1)[0]
                G = per_nom[g]
                vots_sub = Counter(v_sub.vota(vg, jg) if v_sub is not None and vg is not None else {})
                vots_sub.update(s_art)
                sub, psub = tria_sub(G, rep_net, vots_sub)
                if sub.lower() != (fila["genere_actual"] or "").strip().lower():
                    clau = _clau_descart(p, "genere", sub)
                    if clau not in desc:
                        fila["genere"] = {"proposat": sub, "genere": g, "punts": round(10 * pes, 1), "descart": clau,
                                          "punts_sub": round(10 * psub, 1) if len(G["subgeneres"]) > 1 else None,
                                          "de_model": round(10 * p_model.get(g, 0), 1) if p_model else None,
                                          "de_internet": round(10 * p_int.get(g, 0), 1) if p_int else None,
                                          "de_so": round(10 * p_so.get(g, 0), 1) if p_so else None,
                                          "de_artista": round(10 * p_art.get(g, 0), 1) if p_art else None,
                                          "altres": [x for x, _ in pg.most_common(3)[1:]]}
                        hi_ha = True
                elif 10 * pes >= minim:
                    biblioteca.desa_genere_teu(p, sub)       # ja el tenia i hi estem d'acord: tambe ensenya
        if vol_en and v_en is not None and ft is not None and (totes_energia and
                fila["energia_actual"] != "+1" or not fila["energia_actual"]):
            vots = v_en.vota(ft, estils.vector(p) if model else None, jo.get("en"))
            if vots:
                en, pes, mitjana = decideix_energia(vots)
                if en != fila["energia_actual"]:
                    clau = _clau_descart(p, "energia", en)
                    if clau not in desc:
                        fila["energia"] = {"proposat": en, "punts": round(10 * pes, 1), "descart": clau,
                                           "mitjana": round(mitjana, 1)}
                        hi_ha = True
        if hi_ha:
            propostes.append(fila)
        if i % 100 == 0:
            biblioteca.desa_cau()
    if et is not None:
        et.desa(forca=True)
    biblioteca.desa_cau()
    f.progres(len(fitxers), len(fitxers), "")
    passen = [x for x in propostes if any((x.get(c) or {}).get("punts", 0) >= minim for c in ("genere", "energia"))]
    f.say("")
    f.say("   %d propostes (%d amb una puntuacio de %.1f o mes)." % (len(propostes), len(passen), minim))
    if not report:
        return res
    escriu_report(f, "Proposta de genere i energia", [
        ("Cancons mirades", len(fitxers)), ("Propostes", len(propostes)), ("Per sobre del minim", len(passen)),
        ("Apres de", "%d amb energia, %d amb genere" % (len(y_en), len(y_gen)))], [
        ("PROPOSTES", "Canco: genere actual -> proposat (punts) | energia actual -> proposada (punts)",
         ["   %s\n        %s%s" % (x["nom"],
                                   "genere %s -> %s (%.1f)   " % (x["genere_actual"] or "-", x["genere"]["proposat"],
                                                                 x["genere"]["punts"]) if x.get("genere") else "",
                                   "energia %s -> %s (%.1f)" % (x["energia_actual"] or "-", x["energia"]["proposat"],
                                                                x["energia"]["punts"]) if x.get("energia") else "")
          for x in propostes])])
    return res


def estat():
    """Quantes cancons ja tenen un genere de la llista i energia (1 Noves i 2 Musica), per saber
       quantes en falten: {"total", "genere", "energia", "teus"}."""
    cfg = config.carrega()
    mapa = mapa_etiquetes((cfg.get("classificacio") or {}).get("generes"))
    k = _carpetes(cfg)
    fitxers = fitxers_de([x for x in (k.get("noves"), k.get("coleccio")) if x and os.path.isdir(x)])
    es = [biblioteca.info(p) or {} for p in fitxers]
    amb = [e for e in es if (e.get("g") or "").strip().lower() in mapa]
    return {"total": len(es), "genere": len(amb), "teus": sum(1 for e in amb if biblioteca.genere_teu(e)),
            "energia": sum(1 for e in es if biblioteca.energia(e.get("al")) in ENERGIES)}


def amb_genere(noms):
    """Els fitxers (1 Noves i 2 Musica) que porten algun d'aquests generes a l'etiqueta."""
    vol = {(n or "").strip().lower() for n in noms or []} - {""}
    k = _carpetes(config.carrega())
    return [p for p in fitxers_de([x for x in (k.get("noves"), k.get("coleccio")) if x and os.path.isdir(x)])
            if ((biblioteca.info(p) or {}).get("g") or "").strip().lower() in vol]


def reanomena(f, canvis):
    """Has canviat el nom d'un genere o l'has ajuntat amb un altre: {nom d'abans: nom d'ara}. Es canvia a
       l'etiqueta de les cancons que el portaven (si no, deixaven de ser de cap llista) i a la
       llista DJ d'Spotify, que es la mateixa amb el nom nou."""
    from . import llistes_dj, organitza
    canvis = {v.strip().lower(): n.strip() for v, n in (canvis or {}).items() if v.strip() and n.strip()}
    fitxers = amb_genere(canvis)
    f.say("== Canviant el nom del genere a %d cancons ==" % len(fitxers))
    for v, n in canvis.items():
        f.say("   %s -> %s" % (v, n))
    fetes, errors = [], []
    for i in range(0, len(fitxers), 25):
        f.comprova()
        f.progres(i, len(fitxers), os.path.basename(fitxers[i]))
        r = organitza.desa_etiquetes([{"path": p, "genere": canvis[biblioteca.info(p)["g"].strip().lower()]}
                                      for p in fitxers[i:i + 25]])
        fetes += [x["path"] for x in r["files"]]
        errors += r["errors"]
    f.progres(len(fitxers), len(fitxers), "")
    for e in errors:
        f.say("   !! " + e)
    with config.canvia_json(llistes_dj._ruta_fetes(), {}) as d:
        for vell in [g for g in d if g.strip().lower() in canvis]:
            nou = canvis[vell.strip().lower()]
            if nou in d:
                f.say("   La llista \"%s\" d'Spotify ja no es fa servir: les seves cancons van a \"%s\". La pots esborrar."
                      % (d[vell].get("nom") or vell, d[nou].get("nom") or nou))
                d.pop(vell)
            else:
                d[nou] = d.pop(vell)
    return {"fetes": fetes, "errors": errors, "llistes_dj": posa_al_dia(f, fetes)}


# ---------------------------------------------------------------------------
#  3. Aplicar
# ---------------------------------------------------------------------------
def aplica(f, canvis, descarts=None, al_dia=True):
    """canvis: [{path, genere?, energia?}] (nomes el que l'usuari ha marcat).
       descarts: claus del que ha desmarcat o tret (no es tornara a proposar).
       al_dia: si n'hi ha de 2 Musica, el rekordbox.xml i les llistes DJ d'Spotify (si ja les tens)
       es tornen a fer (abans quedaven velles fins que movies alguna canco)."""
    from . import organitza
    f.say("== Escrivint genere i energia a %d cancons ==" % len(canvis))
    net = []
    for c in canvis or []:
        d = {"path": c.get("path")}
        if c.get("genere"):
            d["genere"] = c["genere"]
        if c.get("energia") in ENERGIES:
            d["energia"] = c["energia"]
        if len(d) > 1:
            net.append(d)
    r = organitza.desa_etiquetes(net)
    if descarts:
        descarta(descarts)
    for e in r["errors"]:
        f.say("   !! " + e)
    f.say("   Fet: %d." % len(r["files"]))
    res = {"fetes": [x["path"] for x in r["files"]], "errors": r["errors"], "llistes_dj": 0}
    if al_dia:
        res["llistes_dj"] = posa_al_dia(f, res["fetes"])
    return res


def posa_al_dia(f, paths):
    """El rekordbox.xml i les llistes DJ d'Spotify, si algun d'aquests fitxers es de 2 Musica.
       Torna quantes llistes d'Spotify s'han posat al dia. El que ja s'ha escrit no es perd si falla."""
    from . import llistes_dj, organitza
    cfg = config.carrega()
    col = _carpetes(cfg).get("coleccio")
    if not col or not any(organitza._dins(os.path.dirname(p), col) for p in paths or []):
        return 0
    if cfg["rekordbox"].get("activa", True):
        try:
            organitza.exporta_rekordbox(f)
        except Exception as e:      # noqa: BLE001
            f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % e)
    dj = llistes_dj.actualitza(f)
    return len((dj or {}).get("llistes") or [])
