# -*- coding: utf-8 -*-
"""
Configuracio d'AQUEST ordinador.

No hi ha cap ruta fixa al codi. Tot el que depen de l'ordinador (carpetes,
contrasenyes, quines llistes vols...) es desa a:

    %LOCALAPPDATA%\\Musica\\config.json

fora del repositori, aixi sobreviu a les actualitzacions i a tornar a baixar
el programa de zero. La contrasenya de Soulseek, el secret d'Spotify i el
permis d'Spotify es desen XIFRATS amb la proteccio de dades de Windows (DPAPI):
nomes el teu usuari d'aquest ordinador els pot desxifrar.

Per a les proves (o per tenir dues configuracions) es pot canviar la carpeta
amb la variable d'entorn MUSICA_DADES.
"""
import base64
import contextlib
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time

# ---------------------------------------------------------------------------
#  On viu cada cosa
# ---------------------------------------------------------------------------
ARREL_PROGRAMA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP_ID = "xexifm.Musica"          # identitat a la barra de tasques (AppUserModelID)
NOM_APP = "Musica"


def carpeta_dades():
    d = os.environ.get("MUSICA_DADES")
    if not d:
        if os.name == "nt":
            d = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Musica")
        else:
            d = os.path.join(os.path.expanduser("~"), ".local", "share", "Musica")
    os.makedirs(d, exist_ok=True)
    return d


def ruta_dades(*parts):
    p = os.path.join(carpeta_dades(), *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


# ---------------------------------------------------------------------------
#  JSON: l'unica manera d'escriure'n un (atomica, UTF-8)
# ---------------------------------------------------------------------------
class FitxerIllegible(RuntimeError):
    """El fitxer hi es pero no s'ha pogut llegir (agafat per un altre programa o malmes)."""


# A Windows, l'antivirus o l'indexador poden tenir agafat un fitxer uns moments
_ESPERES = (0.05, 0.1, 0.2, 0.4, 0.8)


def _obre_json(path):
    """El contingut de 'path'. FileNotFoundError si no hi es; FitxerIllegible si hi es
       pero no es pot llegir (despres d'esperar una mica si esta agafat)."""
    for espera in _ESPERES + (None,):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            raise
        except ValueError as e:                  # a mig escriure o malmes: esperar no hi fa res
            raise FitxerIllegible("%s esta malmes (%s)" % (os.path.basename(path), e))
        except OSError as e:
            if espera is None:
                raise FitxerIllegible("%s no es pot llegir (%s)" % (os.path.basename(path), e))
            time.sleep(espera)


def llegeix_json(path, defecte=None):
    try:
        d = _obre_json(path)
    except (FileNotFoundError, FitxerIllegible):
        return copy.deepcopy(defecte)
    if isinstance(defecte, (dict, list)) and not isinstance(d, type(defecte)):
        return copy.deepcopy(defecte)          # hi ha una llista on hi hauria d'haver un diccionari: malmes
    return d


def _substitueix(tmp, path):
    """os.replace amb paciencia: si algu te el fitxer obert, Windows no el deixa canviar."""
    for espera in _ESPERES + (None,):
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if espera is None:
                raise
            time.sleep(espera)


def escriu_json(path, dades):
    """Escriu primer a un temporal i despres el reanomena: si es talla la llum a
       mig desar, el fitxer bo de sempre continua alla."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=os.path.dirname(path) or ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(dades, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())         # que sigui al disc abans de treure el bo
        _substitueix(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except Exception:
            pass
        raise


_bloq_json = threading.RLock()


@contextlib.contextmanager
def canvia_json(path, defecte=None):
    """with canvia_json(ruta, {}) as d: ...   Llegir, canviar i desar sense que una altra feina
       hi escrigui entremig (triar una opcio mentre una baixada n'afegeix: abans es podia
       perdre una de les dues). Si res no canvia, no s'escriu."""
    with _bloq_json:
        d = llegeix_json(path, None)
        if d is None:
            d = copy.deepcopy(defecte)
        abans = copy.deepcopy(d)
        yield d
        if d != abans or not os.path.exists(path):
            escriu_json(path, d)


# ---------------------------------------------------------------------------
#  Secrets xifrats (DPAPI a Windows; a Linux/proves, base64 marcat)
# ---------------------------------------------------------------------------
if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class _BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _blob(b):
        buf = ctypes.create_string_buffer(b, len(b))
        return _BLOB(len(b), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    def _dpapi(dades, xifra):
        entrada, _buf = _blob(dades)
        sortida = _BLOB()
        f = (ctypes.windll.crypt32.CryptProtectData if xifra
             else ctypes.windll.crypt32.CryptUnprotectData)
        ok = f(ctypes.byref(entrada), None, None, None, None, 0x01, ctypes.byref(sortida))
        if not ok:
            raise OSError("DPAPI ha fallat")
        try:
            return ctypes.string_at(sortida.pbData, sortida.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(sortida.pbData)
else:
    def _dpapi(dades, xifra):
        return dades


def xifra(text):
    if not text:
        return ""
    try:
        return "dpapi:" + base64.b64encode(_dpapi(text.encode("utf-8"), True)).decode("ascii")
    except Exception:
        return text


def desxifra(valor):
    if not valor or not isinstance(valor, str):
        return ""
    if not valor.startswith("dpapi:"):
        return valor
    try:
        return _dpapi(base64.b64decode(valor[6:]), False).decode("utf-8")
    except Exception:
        return ""


SECRETS = (("soulseek", "contrasenya"), ("spotify", "client_secret"), ("spotify", "refresh_token"),
           ("classificacio", "lastfm_key"), ("classificacio", "discogs_token"))

# ---------------------------------------------------------------------------
#  Valors per defecte
# ---------------------------------------------------------------------------
DIES = ["DL", "DT", "DC", "DJ", "DV", "DS", "DG"]

# Noms de l'estructura de carpetes (numerades segons el cami de cada canco)
NOMS = {
    "noves": "1 Noves",
    "remixos": "Remixos",
    "coleccio": "2 M\u00fasica",
    "alternatives": "_alternatives",   # amagada: versions per comparar a Qualitat
    "confirmar": "_per_confirmar",     # amagada: trobades amb una cerca mes simple (cal dir si son la canco)
}
# L'estructura anterior (ronda 2), per proposar el canvi a qui la fa servir
NOMS_ANTICS = {
    "coleccio": "3 Col\u00b7lecci\u00f3",
    "revisar": "2 Per revisar",
    "millors": "Millors versions",
    "rebutjats": "Rebutjades",
}

DEFECTE = {
    "versio_config": 4,
    # Ronda 12: l'energia passa de +0..+4 a +1..+5. True = cal passar les etiquetes
    # (es fa sola en obrir: energia.migra_escala).
    "energia_per_migrar": False,
    "carpetes": {
        # Nomes cal la BASE (la teva carpeta MUSICA). Les altres, buides, son:
        #   <base>\1 Noves                         <- el que es baixa (per revisar)
        #   <base>\1 Noves\Remixos
        #   <base>\2 Musica                        <- la bona, per punxar
        #   <base>\_alternatives                   <- amagada (Qualitat > tornar a buscar)
        # Les rebutjades s'esborren i les que treus van a la paperera de Windows.
        "base": "",
        "coleccio": "",
        "noves": "",
        "remixos": "",
    },
    "estructura_antiga": False,     # True mentre es fan servir MUSICA, _NOU, _MILLORS...
    "soulseek": {
        "usuari": "",
        "contrasenya": "",
        "sockseek": "",     # ruta de sockseek.exe. Buit = la de la carpeta de dades (eines)
        "cerca_rapida": True,
        "opcions_extra": "",
    },
    "spotify": {
        "client_id": "",
        "client_secret": "",
        "refresh_token": "",
        "scopes": "",
        "port": 48721,
        "sense": False,     # l'usuari no te (o no vol) app de desenvolupador: nomes enllacos publics
    },
    "llistes": {
        "seleccionades": [],   # ids de les llistes marcades (o "__liked__")
        "preferides": [],      # ids de les llistes amb estrella
        "noms": {},            # id -> nom (per ensenyar-les encara que no hi hagi connexio)
        "manuals": [],         # [{"id":..., "nom":...}] llistes afegides per enllac
    },
    "qualitat": {
        "kbps_minim": 320,
        "khz_minim": 19.0,
        "khz_marge_millora": 1.0,
        "reintents_maxims": 3,
    },
    "fonts": {
        "soundcloud": True,     # si Soulseek no la troba, prova descarregues gratuites de SoundCloud
        "cerca_simple": True,   # si no la troba amb el nom exacte, la busca amb noms mes simples (per confirmar)
    },
    "etiquetes": {
        "prefix_remix": "REMIX",
        "llindar_titol": 5.0,
        "llindar_dades": 4.5,
        "minim": 7.5,           # puntuacio 0-10: per sota, la proposta surt desmarcada (com a Genere i energia)
    },
    "moure": {
        # que ha de tenir una canco per poder anar a la col.leccio
        "obligatoris": ["titol", "artista", "energia", "genere", "any"],
        "qualitat_ok": True,     # i que no estigui tallada (kHz per sota del minim)
        "inclou_remixos": True,
    },
    "rekordbox": {
        "activa": True,          # actualitzar el rekordbox.xml cada cop que es mou a la col.leccio
        "xml": "",               # buit = <base>\rekordbox.xml
        "per_genere": True,
        "per_energia": True,
        "per_llista": True,
    },
    "programes": {
        "mp3tag": "",
    },
    # Cerca: on es pot comprar o baixar una canco (enllac de cerca a cada botiga)
    "botigues": ["beatport", "traxsource", "bandcamp", "juno", "itunes", "soundcloud",
                 "djcity", "zipdj", "volumo"],
    "festa": {
        # Mode festa: una llista compartida on la gent afegeix cancons i es baixen soles
        "llista": "",             # id de la llista d'Spotify
        "interval": 30,           # cada quants segons es mira la llista
        "kbps_minim": 192,        # prefereix 320, pero accepta des d'aqui (sense mirar kHz)
        "genere": "Automatic",    # etiqueta de genere (per a la llista intel.ligent del rekordbox)
        "subcarpeta": "Festa",    # dins de 2 Musica; a dins, una carpeta per festa (data)
        "reintents": 3,           # quants cops es torna a buscar una que no surt
    },
    "classificacio": {           # Genere i energia (classifica.py)
        "generes": [],           # la teva llista: [{nom, families}]
        "minim": 7.5,            # per sota d'aquesta puntuacio, la proposta surt desmarcada
        "lastfm_key": "",        # opcional: les etiquetes de Last.fm son les millors per a DJ
        "model_so": True,        # el model d'Essentia que reconeix l'estil pel so (nucli/estils.py)
        "apple_music": True,     # el genere de cada canco (iTunes): nomes de reserva, si el model no va
        "discogs_token": "",     # opcional (gratis): els estils de Discogs (Tech House, Deep House...)
        "prefix_llistes": "DJ ", # llistes "DJ + Genere" a Spotify i al rekordbox (llistes_dj.py)
    },
    "segon_pla": {
        "activa": True,          # tancar la finestra = continuar en segon pla (icona a la safata)
        "amb_windows": False,    # obrir-lo (nomes la safata) en engegar Windows
        "avisat": False,         # ja s'ha explicat un cop que continua a la safata
    },
    "actualitzacions": {
        "en_obrir": True,        # en obrir el programa, mirar si n'hi ha i preguntar si s'actualitza
    },
    "programada": {
        "activa": False,
        "hora": "03:30",
        "dies": list(DIES),
        "inclou_soundcloud": True,
    },
}

_bloqueig = threading.RLock()


def _fusiona(base, nou):
    out = copy.deepcopy(base)
    for k, v in (nou or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _fusiona(out[k], v)
        else:
            out[k] = v
    return out


def ruta_config():
    return ruta_dades("config.json")


def _migra(cru):
    """Configuracio de la versio 1 (carpetes musica/nou) -> versio 2 (base...).
       Es mantenen les carpetes de sempre fins que facis la reorganitzacio."""
    k = cru.get("carpetes") or {}
    if not cru:                              # instal.lacio nova: ja va amb l'escala +1..+5
        return {"versio_config": DEFECTE["versio_config"]}, True
    if cru.get("versio_config", 1) >= 4:
        return cru, False
    if cru.get("versio_config", 1) >= 3:
        return _migra_v4(cru), True
    if cru.get("versio_config", 1) >= 2 or "base" in k:
        return _migra_v4(_migra_v3(cru)), True
    musica = _expandeix(k.get("musica", ""))
    nou = _expandeix(k.get("nou", ""))
    nk = dict(DEFECTE["carpetes"])
    if musica:
        base = os.path.dirname(musica)
        nou = nou or os.path.join(base, "_NOU")
        nk.update({"base": base, "coleccio": musica, "noves": nou,
                   "remixos": _expandeix(k.get("remixos", "")) or os.path.join(nou, "REMIXOS"),
                   "rebutjats": _expandeix(k.get("rebutjats", "")) or os.path.join(nou, "_rebutjats"),
                   "millors": _expandeix(k.get("millors", "")) or os.path.join(base, "_MILLORS")})
        cru["estructura_antiga"] = True
    cru["carpetes"] = nk
    cru["versio_config"] = 2
    for vell in ("nicotine",):
        cru.pop(vell, None)
    return _migra_v4(_migra_v3(cru)), True


def _migra_v3(cru):
    """Versio 2 (1 Noves / 2 Per revisar / 3 Col.leccio) -> 3 (1 Noves / 2 Musica).
       Res es mou sol: si la col.leccio era a '3 Col.leccio' es continua fent servir
       alla (explicita a la config) fins que acceptis la reorganitzacio."""
    k = cru.setdefault("carpetes", {})
    base = _expandeix(k.get("base", ""))
    if base:
        vella = os.path.join(base, NOMS_ANTICS["coleccio"])
        if not k.get("coleccio") and os.path.isdir(vella) and not os.path.isdir(os.path.join(base, NOMS["coleccio"])):
            k["coleccio"] = vella
            cru["estructura_antiga"] = True
        for clau in ("millors", "rebutjats"):
            if not k.get(clau):
                p = os.path.join(base, NOMS_ANTICS["revisar"], NOMS_ANTICS[clau])
                if os.path.isdir(p):
                    k[clau] = p
                    cru["estructura_antiga"] = True
    cru["versio_config"] = 3
    return cru


def _migra_v4(cru):
    """Versio 3 -> 4: l'energia passa a +1..+5. Les etiquetes es passen en obrir
       la finestra (feina 'migra_energia'), no aqui: pot trigar."""
    cru["energia_per_migrar"] = True
    cru["versio_config"] = 4
    return cru


def _copia_config():
    return ruta_config() + ".bak"


def _llegeix_config():
    """El config.json. Si hi es pero no es pot llegir, la copia de l'ultim que es va desar be.
       MAI es torna buit per un error de lectura: carrega() ho prendria per una instal.lacio
       nova i escriuria els valors per defecte a sobre (es perdien contrasenyes i llistes)."""
    ruta = ruta_config()
    try:
        cru = _obre_json(ruta)
        if isinstance(cru, dict):
            return cru
        error = FitxerIllegible("config.json esta malmes")
    except FileNotFoundError:
        # pot haver desaparegut a mig substituir-lo; si no hi ha copia, es la primera vegada
        try:
            return _obre_json(_copia_config()) or {}
        except (FileNotFoundError, FitxerIllegible):
            return {}
    except FitxerIllegible as e:
        error = e
    try:
        cru = _obre_json(_copia_config())
    except (FileNotFoundError, FitxerIllegible):
        cru = None
    if not isinstance(cru, dict) or not cru:
        raise RuntimeError("No puc llegir la configuracio (%s). No l'he tocada: reinicia l'ordinador i torna-ho "
                           "a provar. Es a %s" % (error, ruta))
    try:                                         # el dolent es guarda a part, per si de cas
        shutil.copy2(ruta, ruta + ".malmesa")
        escriu_json(ruta, cru)
    except OSError:
        pass
    return cru


def _escriu_config(cru):
    """Desa el config.json i en deixa una copia (la que s'agafa si un dia no es pot llegir)."""
    escriu_json(ruta_config(), cru)
    try:
        escriu_json(_copia_config(), cru)
    except OSError:
        pass


def carrega():
    """La configuracio completa, amb els secrets ja desxifrats."""
    with _bloqueig:
        cru, migrada = _migra(_llegeix_config())
        if migrada:
            _escriu_config(cru)
        c = _fusiona(DEFECTE, cru)
        for sec, clau in SECRETS:
            c[sec][clau] = desxifra(c[sec].get(clau, ""))
        return c


def desa(c):
    with _bloqueig:
        d = copy.deepcopy(c)
        for sec, clau in SECRETS:
            d[sec][clau] = xifra(d[sec].get(clau, ""))
        _escriu_config(d)


def actualitza(canvis):
    """Fusiona 'canvis' (un dict parcial) amb la configuracio i la desa."""
    with _bloqueig:
        c = _fusiona(carrega(), canvis)
        desa(c)
        return c


@contextlib.contextmanager
def canvia():
    """with canvia() as c: ...   Com actualitza(), pero per treure coses de llistes o buidar secrets."""
    with _bloqueig:
        c = carrega()
        yield c
        desa(c)


def per_a_pantalla(c=None):
    """La configuracio per ensenyar: els secrets no surten mai, nomes si hi son."""
    c = copy.deepcopy(c or carrega())
    for sec, clau in SECRETS:
        c[sec][clau + "_posat"] = bool(c[sec].get(clau))
        c[sec][clau] = ""
    return c


# ---------------------------------------------------------------------------
#  Carpetes efectives
# ---------------------------------------------------------------------------
def _expandeix(p):
    return os.path.normpath(os.path.expandvars(os.path.expanduser(p.strip().strip('"')))) if p else ""


def carpetes(c=None):
    """Les carpetes de debo (les buides es deriven de la base)."""
    c = c or carrega()
    k = c["carpetes"]
    base = _expandeix(k.get("base", ""))
    q = lambda clau: _expandeix(k.get(clau, ""))   # noqa: E731
    deriva = lambda *parts: os.path.join(base, *parts) if base else ""   # noqa: E731
    noves = q("noves") or deriva(NOMS["noves"])
    coleccio = q("coleccio") or deriva(NOMS["coleccio"])
    arrel = base or os.path.dirname(coleccio) if (base or coleccio) else ""
    return {
        "base": base,
        "coleccio": coleccio,
        "noves": noves,
        "remixos": q("remixos") or (os.path.join(noves, NOMS["remixos"]) if noves else ""),
        "alternatives": os.path.join(arrel, NOMS["alternatives"]) if arrel else "",
        "confirmar": os.path.join(arrel, NOMS["confirmar"]) if arrel else "",
    }


def carpetes_antigues(c=None):
    """Carpetes de l'estructura anterior que encara tenen coses (per a la reorganitzacio)."""
    c = c or carrega()
    k = c["carpetes"]
    return {clau: _expandeix(k.get(clau, "")) for clau in ("millors", "rebutjats") if k.get(clau)}


def ruta_sockseek(c=None):
    c = c or carrega()
    p = _expandeix(c["soulseek"].get("sockseek", ""))
    if p:
        return p
    nom = "sockseek.exe" if os.name == "nt" else "sockseek"
    return os.path.join(carpeta_dades(), "eines", nom)


def falta_per_comencar(c=None):
    """Llista del que falta configurar abans de poder baixar (buida = tot a punt)."""
    c = c or carrega()
    falta = []
    k = carpetes(c)
    if not k["base"] and not k["coleccio"]:
        falta.append("carpeta_musica")
    if not os.path.exists(ruta_sockseek(c)):
        falta.append("sockseek")
    if not c["soulseek"]["usuari"] or not c["soulseek"]["contrasenya"]:
        falta.append("soulseek")
    if (not c["spotify"]["client_id"] or not c["spotify"]["client_secret"]) and not c["spotify"].get("sense"):
        falta.append("spotify")
    return falta


# ---------------------------------------------------------------------------
#  Importar el sistema antic (! MUSICA.bat + _sistema)
# ---------------------------------------------------------------------------
def _llegeix_kv(path):
    d, llistes = {}, []
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except Exception:
        return d, llistes
    with fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            k = k.strip().lower()
            v = re.sub(r"\s+#.*$", "", v).strip()
            if k == "llista" and "|" in v:
                nom, _, pid = v.partition("|")
                if nom.strip() and pid.strip():
                    llistes.append({"nom": nom.strip(), "id": pid.strip()})
            else:
                d[k] = v
    return d, llistes


def busca_sistema_antic():
    """Endevina on era el sistema antic (busca _sistema\\musica.py a prop de
       l'escriptori i dels documents). Torna la carpeta base o ''."""
    casa = os.path.expanduser("~")
    llocs = [os.path.join(casa, "Desktop"), os.path.join(casa, "Escriptori"),
             os.path.join(casa, "Documents"), os.path.join(casa, "Music"), casa]
    vistos = set()
    for arrel in llocs:
        if not os.path.isdir(arrel):
            continue
        for dp, dn, _fn in os.walk(arrel):
            prof = dp[len(arrel):].count(os.sep)
            if prof >= 3:
                dn[:] = []
            dn[:] = [d for d in dn if not d.startswith(".") and d.lower() not in
                     ("appdata", "node_modules", "musica", "_nou")]
            if dp in vistos:
                continue
            vistos.add(dp)
            if os.path.isfile(os.path.join(dp, "_sistema", "musica.py")):
                return dp
    return ""


def importa_sistema_antic(base):
    """Llegeix la configuracio del sistema antic i la passa a la nova.
       'base' es la carpeta on hi havia el ! MUSICA.bat. Torna un resum."""
    import shutil
    sis = os.path.join(base, "_sistema")
    if not os.path.isdir(sis):
        raise ValueError("A '%s' no hi ha cap carpeta _sistema." % base)
    resum = []
    c = carrega()
    conf, _ = _llegeix_kv(os.path.join(sis, "sockseek.conf"))
    cfg, llistes = _llegeix_kv(os.path.join(sis, "! Configuracio.txt"))

    if conf.get("username"):
        c["soulseek"]["usuari"] = conf["username"]
        resum.append("usuari de Soulseek")
    if conf.get("password") and "POSA" not in conf["password"].upper():
        c["soulseek"]["contrasenya"] = conf["password"]
        resum.append("contrasenya de Soulseek (xifrada)")
    if conf.get("spotify-id") and "POSA" not in conf["spotify-id"].upper():
        c["spotify"]["client_id"] = conf["spotify-id"]
        resum.append("Client ID d'Spotify")
    if conf.get("spotify-secret"):
        c["spotify"]["client_secret"] = conf["spotify-secret"]
        resum.append("secret d'Spotify (xifrat)")
    if conf.get("fast-search"):
        c["soulseek"]["cerca_rapida"] = conf["fast-search"].lower() == "true"

    tok = llegeix_json(os.path.join(sis, "spotify.token"), {}) or {}
    if tok.get("refresh_token"):
        c["spotify"]["refresh_token"] = tok["refresh_token"]
        c["spotify"]["scopes"] = "playlist-read-private playlist-read-collaborative"
        resum.append("permis d'Spotify (no caldra tornar a fer login)")

    num = {"kbps_minim": ("qualitat", "kbps_minim", int),
           "khz_minim": ("qualitat", "khz_minim", float),
           "khz_marge_millora": ("qualitat", "khz_marge_millora", float),
           "reintents_maxims": ("qualitat", "reintents_maxims", int),
           "llindar_titol": ("etiquetes", "llindar_titol", float),
           "llindar_dades": ("etiquetes", "llindar_dades", float)}
    for k, (sec, clau, tipus) in num.items():
        if cfg.get(k):
            try:
                c[sec][clau] = tipus(float(cfg[k]))
            except Exception:
                pass
    if cfg.get("prefix_remix"):
        c["etiquetes"]["prefix_remix"] = cfg["prefix_remix"]

    def ruta(v, defecte):
        if not v:
            return defecte
        v = _expandeix(v)
        return v if os.path.isabs(v) else os.path.join(base, v)

    # Les carpetes de sempre, tal com eren. Despres el programa et proposa
    # passar a l'estructura nova (1 Noves, 2 Musica).
    nou = ruta(cfg.get("carpeta_nou"), os.path.join(base, "_NOU"))
    c["carpetes"] = {
        "base": base,
        "coleccio": ruta(cfg.get("carpeta_musica"), os.path.join(base, "MUSICA")),
        "noves": nou,
        "remixos": os.path.join(nou, "REMIXOS"),
        "rebutjats": os.path.join(nou, "_rebutjats"),
        "millors": ruta(cfg.get("carpeta_millors"), os.path.join(base, "_MILLORS")),
    }
    c["estructura_antiga"] = True
    c["energia_per_migrar"] = True          # el sistema antic feia servir +0..+4
    resum.append("carpetes (MUSICA, _NOU, _MILLORS)")

    if not llistes:
        # versions velles: les llistes eren al bloc PLAYLISTS del musica.py
        try:
            codi = open(os.path.join(sis, "musica.py"), encoding="utf-8", errors="replace").read()
            bloc = re.search(r"PLAYLISTS\s*=\s*\[(.*?)\]", codi, re.S)
            if bloc:
                llistes = [{"nom": n, "id": i} for n, i in
                           re.findall(r'\(\s*"([^"]+)"\s*,\s*"([A-Za-z0-9]{10,})"\s*\)', bloc.group(1))]
        except Exception:
            pass
    for l in llistes:
        c["llistes"]["noms"][l["id"]] = l["nom"]
        if l["id"] not in c["llistes"]["seleccionades"]:
            c["llistes"]["seleccionades"].append(l["id"])
        if not any(m["id"] == l["id"] for m in c["llistes"]["manuals"]):
            c["llistes"]["manuals"].append(l)
    resum.append("%d llistes d'Spotify marcades" % len(llistes))

    for nom in ("sockseek.exe", "sockseek"):
        orig = os.path.join(sis, nom)
        if os.path.isfile(orig):
            desti = os.path.join(carpeta_dades(), "eines", nom)
            os.makedirs(os.path.dirname(desti), exist_ok=True)
            try:
                shutil.copy2(orig, desti)
                c["soulseek"]["sockseek"] = ""
                resum.append("sockseek.exe")
            except Exception:
                c["soulseek"]["sockseek"] = orig
            break

    bk = os.path.join(sis, "backup_etiquetes.json")
    if os.path.isfile(bk) and not os.path.exists(ruta_dades("backup_etiquetes.json")):
        try:
            shutil.copy2(bk, ruta_dades("backup_etiquetes.json"))
            resum.append("copia de seguretat de l'ultim etiquetatge")
        except Exception:
            pass
    c["importat_de"] = base
    desa(c)
    return resum


def es_windows():
    return os.name == "nt" or sys.platform.startswith("win")
