# -*- coding: utf-8 -*-
"""
Quina canco d'Spotify es un fitxer teu (llistes DJ i "Escoltar a Spotify").

No es el mateix que dades.py: alla cal la MATEIXA GRAVACIO, perque se'n copien el titol i
la durada a les etiquetes. Aqui n'hi ha prou que sigui la mateixa canco del mateix artista:
"Levels - Radio Edit", "Come Together - Remastered 2009" o una de 12 segons mes curta son la
teva. Amb els punts d'alla (7,5 de 10) es donaven per "no son a Spotify" (regla 60).

El que NO es accepta mai sol: un remix per l'original (o al reves), un directe, un karaoke o un
altre artista. Si nomes hi ha aixo surt com a dubte i l'usuari ho confirma.
"""
import re
import time
from difflib import SequenceMatcher

from .spotify import ErrorSpotify
from .text import (_SEP, _nucli, artista_principal, atoks, brut, es_cua, keys_from, keys_titol, mateixa_versio,
                   sa, sense_prefix, versio_de, versions)

SEGURA, DUBTE, NO = 2, 1, 0

_ARTISTES = re.compile(r"[,;/&+|]|\s(?:and|y|i|x|vs|feat|ft|featuring|with|con|pres|presents|meets)\b\.?\s", re.I)
_IMITACIO = re.compile(r"\b(karaoke|tribute|made famous|in the style of|originally performed|cover version|"
                       r"backing track|8 ?bit|lullaby|ringtone|workout)\b", re.I)
_DIRECTE = re.compile(r"\b(live|directo|directe|en vivo|en viu|unplugged|acoustic|acustic[oa]?|instrumental|acapella|"
                      r"a cappella|dub|demo|sped up|slowed|nightcore)\b", re.I)
_APOSTROF = re.compile(r"['\u2018\u2019`\u00b4]")


def _junt(s):
    """Tot junt, per a "Camel Phat" = "CamelPhat" i "AC/DC" = "ACDC"."""
    return brut(s).replace(" ", "")


def _noms(artistes):
    """Els noms d'artista d'un text o d'una llista, sencers i separats."""
    out = []
    for a in ([artistes] if isinstance(artistes, str) else artistes or []):
        out += [a] + _ARTISTES.split(" %s " % (a or ""))
    return [x.strip() for x in out if x and x.strip()]


def grau_artista(teus, seus):
    """2 si hi ha un artista en comu (el nom sencer), 1 si nomes s'assemblen ("Bob Marley" i "Bob
       Marley Wailers", "John Newman" i "John Legend"), 0 si no."""
    a, b = _noms(teus), _noms(seus)
    ja, jb = {_junt(x) for x in a}, {_junt(x) for x in b}
    if (ja & jb) - {""}:
        return SEGURA
    ta, tb = {frozenset(atoks(x)) for x in a} - {frozenset()}, {frozenset(atoks(x)) for x in b} - {frozenset()}
    if ta & tb:
        return SEGURA
    if any(x & y for x in ta for y in tb):
        return DUBTE
    # "Beyonce" i "Beyonse": una lletra
    return DUBTE if any(len(x) >= 5 and len(y) >= 5 and SequenceMatcher(None, x, y).ratio() >= 0.85
                        for x in ja for y in jb) else NO


def grau_titol(teu, seu, artista=""):
    """2 si es el mateix titol (sense comptar Radio Edit, Remastered, feat...), 1 si s'hi assembla, 0 si no."""
    teu, seu = (_APOSTROF.sub("", (x or "").replace("_", " ")) for x in (teu, seu))
    ka, kb = keys_titol(teu), keys_titol(seu)
    if " - " in teu and _SEP.split(teu)[0].strip() and grau_artista(artista, _SEP.split(teu)[0]) == SEGURA:
        ka |= keys_from(teu)                       # l'etiqueta del titol porta "Artista - Titol"
    if ka & kb or {k.replace(" ", "") for k in ka} & {k.replace(" ", "") for k in kb}:
        return SEGURA
    if _junt(teu) and _junt(teu) == _junt(seu):
        return SEGURA
    a, b = _nucli(teu), _nucli(_SEP.split(seu)[0])
    if len(a) >= 5 and len(b) >= 5:
        if SequenceMatcher(None, a, b).ratio() >= 0.87:
            return DUBTE
        pa, pb = set(a.split()), set(b.split())
        if min(len(pa), len(pb)) >= 2 and (pa <= pb or pb <= pa):
            return DUBTE
    return NO


def compara(cand, artista, titol, dur=0, nom=""):
    """(grau, motiu, punts): SEGURA, DUBTE (amb la frase per a l'usuari) o NO. nom: el del fitxer,
       que de vegades es l'unic lloc on diu de qui es el remix. punts: per triar entre iguals."""
    ct, ca = cand.get("title") or "", cand.get("artists") or []
    gt = grau_titol(titol, ct, artista)
    if not gt:
        return NO, "", 0.0
    ga = grau_artista(artista, ca)
    teu = "%s %s" % (titol or "", re.sub(r"\.\w{2,4}$", "", nom or ""))
    if not ga:                                     # el remixador o el convidat, a l'etiqueta del titol
        ga = DUBTE if any(len(_junt(x)) >= 4 and " %s " % brut(x) in " %s " % brut(teu) for x in _noms(ca)) else NO
    if not ga or gt + ga < 3:                      # nomes s'assemblen el titol I l'artista: es una altra
        return NO, "", 0.0
    seu = "%s %s %s" % (ct, " ".join(ca), cand.get("album") or "")
    if _IMITACIO.search(sa(seu)) and not _IMITACIO.search(sa("%s %s" % (artista, teu))):
        return NO, "", 0.0
    cd = cand.get("dur") or 0
    dif = abs(dur - cd) if dur and cd else None
    punts = 2.0 * gt + 2.0 * ga
    if dif is not None:
        punts += max(0.0, 3.0 - dif / 10.0)
    punts -= 0.3 * len(versions(titol) ^ versions(ct))
    if brut(titol) == brut(ct):
        punts += 1
    motiu = ""
    # mateixa_versio mira el text del fitxer: amb el nom, "x (Skrillex Remix).mp3" es un remix encara que el titol no ho digui
    if not mateixa_versio(ct, ca, teu):
        motiu = "a Spotify hi ha un remix, no la teva" if versio_de(ct) else "el teu és un remix i a Spotify he trobat l'original"
    elif bool(_DIRECTE.search(sa(ct))) != bool(_DIRECTE.search(sa(titol))):
        motiu = "un és en directe, acústic o instrumental i l'altre no"
    elif gt < SEGURA and not (ga == SEGURA and dif is not None and dif <= 3):
        motiu = "el títol no és ben bé igual"
    elif ga < SEGURA and not (gt == SEGURA and dif is not None and dif <= 2 and _inclou(artista, ca)):
        motiu = "l'artista no és ben bé igual"
    elif dur and cd and max(dur, cd) > 3 * min(dur, cd):
        motiu = "dura molt diferent"
    return (DUBTE if motiu else SEGURA), motiu, punts - (4 if motiu else 0)


def _inclou(teus, seus):
    """True si un dels noms es l'altre amb alguna paraula mes ("Bob Marley" i "Bob Marley Wailers")."""
    ta = [atoks(x) for x in _noms(teus)]
    tb = [atoks(x) for x in _noms(seus)]
    return any(x and y and (x <= y or y <= x) for x in ta for y in tb)


def tria(cands, artista, titol, dur=0, nom=""):
    """(la millor, grau, motiu) d'uns resultats; (None, NO, "") si cap no s'hi assembla."""
    millor = (None, NO, "", 0.0)
    for c in cands:
        if not c.get("id"):
            continue
        g, motiu, p = compara(c, artista, titol, dur, nom)
        if g and (g, p) > (millor[1], millor[3]):
            millor = (c, g, motiu, p)
    return millor[:3]


def consultes(artista, titol):
    """Les cerques que es fan, per ordre, fins que una troba la canco segura."""
    titol = re.sub(r"\s+", " ", (titol or "").replace("_", " ")).strip()
    parts = _SEP.split(titol)
    if len(parts) > 1 and grau_artista(artista, parts[0]) == SEGURA:
        parts = parts[1:]                          # "Avicii - Levels" a l'etiqueta del titol
    sencer = " ".join(parts)
    net = re.sub(r"\s*[\(\[].*$", "", " ".join([parts[0]] + [p for p in parts[1:] if not es_cua(p)]))
    net = re.sub(r"\s(feat|ft|featuring)\b\.?.*$", "", net, flags=re.I).strip() or sencer
    qui = artista_principal(artista) or (artista or "")
    # d'un remix, primer amb el nom del remixador: la cerca neta nomes ensenya l'original
    qs = [re.sub(r"[\(\)\[\]]", " ", "%s %s" % (sencer, qui))] if versio_de(titol) else []
    qs += ["%s %s" % (net, qui), 'track:"%s" artist:"%s"' % (net.replace('"', ""), qui.replace('"', "")),
           "%s %s" % (sencer, artista or ""), net]
    return [q for q in dict.fromkeys(re.sub(r"\s+", " ", q).strip() for q in qs) if q]


def troba(cerca, artista, titol, dur=0, nom="", prefix="", treu=()):
    """(canco, grau, motiu). cerca(q) -> resultats. treu: ids que l'usuari ja ha dit que no son. Llanca ErrorSpotify si Spotify no contesta: un
       error NO vol dir que la canco no hi sigui."""
    net = sense_prefix(artista, prefix)
    if net != (artista or "") and not versio_de(titol):
        nom = "%s (Remix)" % re.sub(r"\.\w{2,4}$", "", nom or "")      # "REMIX Fisher": el titol no ho diu, pero ho es
    artista = net
    vistos, cands, millor = set(treu), [], (None, NO, "")
    for q in consultes(artista, titol):
        for c in cerca(q):
            if c.get("id") and c["id"] not in vistos:
                vistos.add(c["id"])
                cands.append(c)
        millor = tria(cands, artista, titol, dur, nom)
        if millor[1] == SEGURA:
            break
    return millor


class Cercador:
    """Cerques a Spotify amb paciencia: si diu "massa consultes" (429) espera el que demana i hi
       torna. Abans, al primer 429 totes les que faltaven quedaven com a "no es a Spotify"."""
    ESPERA_MAX = 90            # si demana mes que aixo, es deixa per a un altre dia
    SEGUIDES = 3               # talls seguits de la xarxa abans de plegar

    def __init__(self, sp, dorm=time.sleep, avisa=None, paciencia=True):
        self.sp, self.dorm, self.avisa, self.paciencia = sp, dorm, avisa or (lambda t: None), paciencia
        self.ritme, self.errors, self.plegat = 0.0, 0, ""

    def __call__(self, q):
        for intent in range(6):
            if self.ritme:
                self.dorm(self.ritme)
            try:
                r = self.sp.cerca(q, 10)
                self.errors = 0
                return r
            except ErrorSpotify as e:
                if e.codi == 429:
                    espera = max(getattr(e, "espera", 0) or 0, 5 * (intent + 1))
                    if self.paciencia and espera <= self.ESPERA_MAX and intent < 5:
                        self.ritme = min(1.0, self.ritme + 0.25)       # i a partir d'ara, mes a poc a poc
                        self.avisa("   Spotify demana una pausa: %d s." % espera)
                        self.dorm(espera)
                        continue
                    self.plegat = str(e) if espera > 60 else "Spotify no deixa fer més consultes per ara"
                elif e.codi == 400:
                    return []                      # una consulta que no li agrada: la seguent
                elif e.codi in (401, 403):
                    self.plegat = "Spotify no deixa buscar (HTTP %s %s)" % (e.codi, e.missatge)
                else:
                    self.errors += 1
                    if self.errors >= self.SEGUIDES:
                        self.plegat = "Spotify no respon"
                raise
        raise ErrorSpotify(429, "Too Many Requests")
