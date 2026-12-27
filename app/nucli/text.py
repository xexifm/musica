# -*- coding: utf-8 -*-
"""
Normalitzacio de titols i artistes: la peca que decideix si dues cancons
son la mateixa. Ve tal qual del musica.py antic (que ja encertava gairebe
tot amb la col.leccio real); nomes s'ha mogut aqui.
"""
import os
import re
import unicodedata

STOPMIX = (r'(original|extended|club|radio|single|album|dirty|clean|instrumental|acoustic|'
           r'live|video|uk|full|tanzen)?\s*(mix|edit|version|remix|remaster\w*|bootleg|rework|rmx|dub)')

BADKEYS = {'remix', 'mix', 'edit', 'version', 'original', 'radio', 'club', 'extended', 'dub',
           'rework', 'bootleg', 'rmx', 'remaster', 'remastered', 'single', 'album', 'live', 'video', 'feat'}

EXT_AUDIO = ('.mp3', '.flac', '.m4a', '.wav', '.aac', '.ogg', '.aiff', '.aif', '.opus')


def sa(s):
    """Sense accents i en minuscules."""
    return unicodedata.normalize('NFKD', s or "").encode('ascii', 'ignore').decode().lower()


def kt(t):
    """Nucli d'un titol: sense parentesis, feat., mix, BPM ni articles."""
    t = sa(t)
    t = re.sub(r'\.(mp3|wav|flac|m4a)$', '', t)
    t = re.sub(r'[\(\[\{].*$', '', t)
    t = re.sub(r'(?<=\s)(feat|ft|with|con|vs|pres)\b\.?.*$', '', t)
    t = re.sub(r'(?<=\s)' + STOPMIX + r'\b.*$', '', t)
    t = re.sub(r'\b\d{2,3}\s*bpm\b.*$', '', t)
    t = re.sub(r'[^a-z0-9]+', ' ', t).strip()
    t = re.sub(r'^(the|el|la|los|las|le|les)\s+', '', t)
    return t


def brut(s):
    """El text sencer en minuscules i sense accents ni signes, pero amb els alfabets que no son
       el llati ("Кино") i les paraules curtes: per a quan kt() o atoks() es queden sense res."""
    s = re.sub(r'\.(mp3|wav|flac|m4a)$', '', s or "", flags=re.I)
    s = "".join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c)).casefold()
    return re.sub(r'[\W_]+', ' ', s).strip()


_SEP = re.compile(r'\s+-\s+|\s+[–—]\s+')
_PAR_DAVANT = re.compile(r'^\s*[\(\[][^\)\]]*[\)\]]\s*(?=\S)')


def _nucli(tros):
    """kt(), i si el titol comenca amb un parentesi ("(I Can't Get No) Satisfaction") el que ve
       despres (kt talla al primer parentesi i es quedava sense res)."""
    return kt(tros) or kt(_PAR_DAVANT.sub("", tros or ""))


def _curtes(parts):
    """Claus "=..." dels trossos que no en donen cap de normal: "Go", "22", "Кино"...
       Nomes casen amb un titol sencer igual, i quan el que es busca tampoc en te cap altra."""
    return {"=" + brut(p) for p in parts if brut(p) and (len(_nucli(p)) <= 2 or _nucli(p) in BADKEYS)}


_SIGLES = re.compile(r"(?<![\w.])(?:\w\.){2,}\w?(?!\w)")


def iguala(s):
    """El mateix titol escrit d'una altra manera: "Don't Stop" = "Dont Stop", "Rock & Roll" = "Rock And
       Roll" = "Rock 'n' Roll", "T.N.T." = "TNT". (Abans constava que no la tenies i es baixava repetida.)"""
    s = _SIGLES.sub(lambda m: m.group(0).replace(".", ""), s or "")
    s = re.sub(r"['\u2018\u2019`\u00b4]", "", s)
    return re.sub(r"\s+(?:&|\+|n)\s+", " and ", s, flags=re.I)


def keys_from(raw):
    """Les claus d'un FITXER (etiqueta o nom "Artista - Titol"): cada tros pot ser el titol.
       Per a un titol d'Spotify, keys_titol()."""
    raw = re.sub(r"((?:^|\s)[-\u2013\u2014]\s+|^)REMIX\s+(?=\S)", r"\1", (raw or "").replace("_", " "))   # el prefix dels remixos
    parts = _SEP.split(raw)
    out = {_nucli(raw)}
    for i in range(len(parts)):
        out.add(_nucli(parts[i]))
        out.add(_nucli(iguala(parts[i])))
        out.add(_nucli(' - '.join(parts[i:])))
    return {k for k in out if len(k) > 2 and k not in BADKEYS} | _curtes(parts)


_CUA = BADKEYS | {'mono', 'stereo', 'acoustic', 'instrumental', 'from', 'with', 'con', 'ft', 'en', 'recorded',
                  'bonus', 'remasterizado', 'digital', 'digitally', 'deluxe', 'session', 'sessions', 'demo'}


def es_cua(tros):
    """True si un tros del titol d'Spotify no es cap titol, sino quina versio es:
       "Remastered 2009", "2011 Remaster", "Live At Wembley", "Skrillex Remix", "From ..."."""
    p = re.sub(r'[^a-z0-9]+', ' ', sa(tros)).split()
    return bool(p) and (p[0] in _CUA or p[-1] in _CUA or p[-1].startswith("remaster")
                        or all(re.fullmatch(r'(19|20)\d\d', w) or w in _CUA for w in p))


def keys_titol(titol):
    """Les claus d'un TITOL d'Spotify. Com keys_from(), sense les coletes: "Come Together -
       Remastered 2009" donava tambe la clau "remastered 2009" i, amb una sola canco dels
       Beatles remasteritzada, el programa creia que ja les tenies totes i no les baixava mai."""
    titol = titol or ""
    parts = _SEP.split(titol)
    out = {_nucli(titol), _nucli(parts[0]), _nucli(iguala(parts[0]))}
    for i in range(1, len(parts)):
        if not es_cua(parts[i]):
            out.add(_nucli(parts[i]))
            out.add(_nucli(iguala(parts[i])))
            out.add(_nucli(' - '.join(parts[i:])))
    out = {k for k in out if len(k) > 2 and k not in BADKEYS}
    return out or _curtes(parts[:1])


_NO_ARTISTA = {'the', 'and', 'feat', 'with', 'vs', 'con', 'pres', 'band', 'los', 'las', 'del'}


def atoks(a):
    """Les paraules d'un artista. Si no n'hi ha cap de normal ("U2", "MØ", "Кино"), les que hi ha."""
    p = re.sub(r'[^a-z0-9]+', ' ', sa(a)).split()
    return set(w for w in p if len(w) > 2 and w not in _NO_ARTISTA) or set(brut(a).split())


def atoks_tot(a):
    """Totes: per al costat dels fitxers (que "U2 - One.mp3" case amb "U2", i no amb "Metallica")."""
    return atoks(a) | set(brut(a).split()) | _artista_junt(a)


def _artista_junt(a):
    """El mateix nom escrit d'una altra manera: "P!nk" = "Pink", "Ke$ha" = "Kesha", "AC/DC" = "ACDC",
       "JAY-Z" = "JayZ"."""
    out = set()
    for x in re.split(r"\s*[,;&|]\s*|\s+-\s+", a or ""):
        out |= {w for w in brut(re.sub(r"(?<=\w)!(?=\w)", "i", x.replace("$", "s"))).split() if len(w) > 2 and w not in _NO_ARTISTA}
        if 1 < len(brut(x).split()) <= 3:
            out.add(brut(x).replace(" ", ""))
    return out


def atoks_de(artistes):
    """Els artistes que es busquen (d'Spotify), tambe escrits d'una altra manera."""
    llista = [artistes] if isinstance(artistes, str) else list(artistes or [])
    return atoks(" ".join(llista)).union(*[_artista_junt(x) for x in llista])


# --- quina versio es ("Levels" i "Levels - Skrillex Remix" no son la mateixa per punxar) ---
# (sense passar d'un " - " a l'altre: "Fisher - Losing It - Radio Edit" no es la versio de "Losing It")
_VERSIO_DE = re.compile(r'(?:[\(\[]|\s-\s|\s[–—]\s)\s*((?:(?!\s[-–—]\s)[^\(\)\[\]])*?)\b(remix|rmx|bootleg|rework|flip|mashup|'
                        r're-?drum|edit|mix|dub|version)\b', re.I)
_GENERIQUES = {'original', 'extended', 'club', 'radio', 'single', 'album', 'dirty', 'clean', 'full', 'main', 'short',
               'long', 'video', 'uk', 'us', 'mono', 'stereo', 'the', 'and', 'inch', 'explicit', 'official', 'remaster',
               'remastered', 'digital', 'new', 'dj', 'vocal', 'master', 'edit', 'mix', 'version', 'remix', 'feat', 'with'}


_REMIX_DE = re.compile(r"[\(\[]REMIX ([^\(\)\[\]]+)[\)\]]")


def _remix_natural(s):
    """"(REMIX Chris Lake)", com ho escriu el programa (titols_canco) -> "(Chris Lake Remix)"."""
    return _REMIX_DE.sub(r"(\1 Remix)", s or "")


def versio_de(titol):
    """De qui es la versio: {"skrillex"} a "Levels - Skrillex Remix"; {"remix"} si no ho diu; set()
       si es l'original (o una Extended, Radio Edit, Remastered: compten com la mateixa)."""
    out = set()
    for m in _VERSIO_DE.finditer(_remix_natural(titol)):
        de = {w for w in brut(m.group(1)).split() if len(w) > 1 and w not in _GENERIQUES and not w.isdigit()}
        if de:
            out |= de
        elif m.group(2).lower() in ("remix", "rmx", "bootleg", "rework", "flip", "mashup"):
            out.add("remix")
    return out


def mateixa_versio(titol, artistes, fitxer_text):
    """False si un es un remix (de tal) i l'altre no ho diu enlloc. titol/artistes: d'Spotify;
       fitxer_text: el titol de l'etiqueta i el nom del fitxer."""
    a, b = versio_de(titol), versio_de(fitxer_text)
    if a and not (a & set(brut(fitxer_text).split())):
        return False
    if isinstance(artistes, (list, tuple)):
        artistes = " ".join(artistes)
    return not b or bool(b & set(brut("%s %s" % (titol, artistes)).split()))


def artista_principal(a):
    return re.split(r'[,;&/]|\bfeat\b|\bft\b|\bvs\b|\bwith\b', a or "", flags=re.I)[0].strip()


def titol_net(t):
    """El titol sense el que va entre parentesis (per buscar)."""
    return re.sub(r'[\(\[].*$', '', t or "").strip() or (t or "")


def netexja(s):
    """Un nom de fitxer valid a Windows."""
    s = (s or "").replace("/", "-").replace("\\", "-")
    s = "".join(c for c in s if ord(c) < 0x2190 or c in "‘’“”")
    s = re.sub(r'[:*?"<>|]', '', s)
    s = re.sub(r'\s*-\s*-\s*', ' - ', s)
    s = re.sub(r'\s+', ' ', s).strip(' .-')
    return s[:120]


def unic(path):
    """Si ja existeix, hi afegeix (2), (3)... en comptes de sobreescriure'l."""
    if not os.path.exists(path):
        return path
    a, e = os.path.splitext(path)
    i = 2
    while os.path.exists("%s (%d)%s" % (a, i, e)):
        i += 1
    return "%s (%d)%s" % (a, i, e)


def clau_canco(artistes, titol, versio=True):
    """Clau estable d'una canco (per ignorar-la, per no repetir-la...). Un remix en te una altra:
       "Levels (Skrillex Remix)" quedava igual que "Levels" i, amb totes dues a les llistes (o
       demanades a la festa), la segona es donava per repetida i no es baixava mai.
       versio=False: la clau d'abans (per reconeixer el que es va desar amb aquella)."""
    if isinstance(artistes, (list, tuple)):
        artistes = ", ".join(artistes)
    nucli = _nucli(titol) or sa(titol).strip() or brut(titol)
    de = sorted(versio_de(titol) - set(nucli.split())) if versio else []
    return "%s|%s" % (" ".join(sorted(atoks(artistes))), " ".join([nucli] + de))


# ---------------------------------------------------------------------------
#  Remixos: de quina canco es un fitxer i de qui es el remix (remixos.py, opcions.py)
# ---------------------------------------------------------------------------
_EXT = re.compile(r'\.(mp3|wav|flac|m4a|aac|ogg|aiff?|opus)$', re.I)
_ES_REMIX = re.compile(r"\b(?:remix(?:ed|es)?|rmx|bootleg|rework(?:ed)?|re-?edit|flip|mash-?up|dub mix)\b|"
                       r"(?:(?<=\w )|(?<=[\(\[]))re-?drum\b|"          # "(X Redrum)"; "21 Savage - redrum" es un titol
                       r"\bvip\b(?=\s*(?:mix|edit|remix|[\)\]]|$))", re.I)
_NO_REMIX = {'acoustic', 'live', 'instrumental', 'karaoke', 'acapella', 'cappella', 'piano', 'unplugged', 'demo',
             'orchestral', 'symphonic', 'lyric', 'lyrics', 'cover', 'backing', 'tribute', 'nightcore', 'slowed'}


def pla(s):
    """El text per comparar noms de fitxer: sense accents, signes, guions baixos ni apostrofs
       ("Don't Start Now" = "dont_start_now")."""
    return brut(re.sub(r"['\u2018\u2019`\u00b4]", "", _EXT.sub("", s or "")))


def sense_prefix(artista, prefix):
    """"REMIX Fisher" -> "Fisher" (el prefix que posa Remixos davant de l'artista)."""
    p = (prefix or "").strip()
    return re.sub(r'^%s\s+' % re.escape(p), '', artista or "", flags=re.I) if p else (artista or "")


def remix_de(nom, titol=""):
    """De qui es el remix que hi ha en un fitxer: {"chris", "lake"}; {"remix"} si no ho diu; None si
       no es cap remix (l'original, una Extended Mix, una Radio Edit, un directe...)."""
    s = _remix_natural(_EXT.sub("", nom or "").replace("_", " "))
    te = _ES_REMIX.search(s)
    qui = set()
    for m in _VERSIO_DE.finditer(s):
        if te or m.group(2).lower() in ("edit", "mix", "dub"):       # "(Taylor's Version)" no es cap remix
            qui |= {w for w in pla(m.group(1)).split() if len(w) > 1 and w not in _GENERIQUES and not w.isdigit()}
    if not te and (not qui or qui & _NO_REMIX):
        return None
    if te and not qui:                  # "Fisher Losing It Chris Lake Remix": el que hi ha entre el titol i "remix"
        abans, t = " %s " % pla(s[:te.start()]), " %s " % pla(titol)
        if t.strip() and t in abans:
            qui = {w for w in abans.split(t, 1)[1].split() if len(w) > 1 and w not in _GENERIQUES and not w.isdigit()}
    return frozenset(qui - {"remix"}) or frozenset({"remix"})


def es_de_la_canco(nom, ruta, artista, titol):
    """2 si el fitxer es d'aquesta canco (titol i artista), 1 si ho sembla (el titol i prou, pero es llarg) i
       0 si no. "Stay With Me" no es "Stay": un titol curt ha de ser sencer. nom: el del fitxer; ruta: amb les
       carpetes, que de vegades es l'unic lloc on surt l'artista."""
    treu = lambda x: re.sub(r"['\u2018\u2019`\u00b4]", "", _EXT.sub("", x or "").replace("_", " "))   # noqa: E731
    net = pla(re.split(r'\s[-\u2013\u2014]\s|(?<=\S)\s*[\(\[]', titol or "")[0]) or pla(titol)
    art = bool(atoks(artista) & atoks_tot(ruta or nom))
    llarg = len(net) >= 8 and len(net.split()) >= 2
    if keys_from(treu(nom)) & (keys_titol(treu(titol)) | {net}):
        return 2 if art else (1 if llarg else 0)
    dins = " %s " % net in " %s " % pla(nom) or (len(net) >= 10 and net.replace(" ", "") in pla(nom).replace(" ", ""))
    return 1 if art and dins and len(net) >= 7 else 0


VERSIO = re.compile(r'\b(remix|rmx|bootleg|rework|extended|edit|mix|version|versio|'
                    r'instrumental|acoustic|live|radio|club|dub|remaster\w*|intro|outro)\b', re.I)


def paraules(t):
    return set(w for w in re.sub(r'[^a-z0-9 ]', ' ', sa(t)).split() if len(w) > 1) or set(brut(t).split())


def versions(t):
    return set(m.group(0).lower() for m in VERSIO.finditer(sa(t)))


def es_remix(titol):
    return bool(re.search(r'\b(remix|bootleg|rework|edit|rmx)\b', titol or "", re.I))


def puntua(cand_tit, cand_arts, cand_dur, tit, art, dur, estricte=True):
    """Com de segur estic que aquest resultat es la mateixa canco.
       estricte=True  -> ha de ser la MATEIXA GRAVACIO (per posar titol i nom)
       estricte=False -> n'hi ha prou que sigui la MATEIXA CANCO (any i caratula)"""
    a, b = paraules(tit), paraules(cand_tit)
    if not b:
        return -99.0
    ta, tb = atoks(art), atoks(" ".join(cand_arts))
    if ta and tb and not (ta & tb):
        return -99.0
    p = 0.0
    if sa(tit).strip() == sa(cand_tit).strip():
        p += 4
    if estricte:
        p += 3.0 * len(a & b) / max(len(a | b), 1)
    else:
        p += 3.0 * max(len(a & b) / max(len(a), 1), len(a & b) / max(len(b), 1))
    if ta and tb:
        p += 3
        if len(tb - ta) >= 2 and (ta - tb):
            p -= 2.5
    if not estricte:
        return p
    igual_durada = False
    if dur and cand_dur:
        d = abs(dur - cand_dur)
        igual_durada = d <= 3
        p += 4 if d <= 3 else (2 if d <= 8 else (0 if d <= 15 else -5))
    va, vb = versions(tit), versions(cand_tit)
    if (va - vb) or (vb - va):
        p -= 1 if igual_durada else 4
    return p


# Maxim que pot sumar puntua(): estricte = titol exacte 4 + paraules 3 + artista 3 + durada 4;
# no estricte = 4 + 3 + 3. La finestra ensenya els punts sobre 10 (la mateixa escala que
# Genere i energia).
MAX_PUNTS = {True: 14.0, False: 10.0}


def punts_10(punts, estricte=True):
    """Els punts de puntua() en l'escala 0-10 de la finestra."""
    return round(max(0.0, min(10.0, 10.0 * punts / MAX_PUNTS[bool(estricte)])), 1)


def art_tit_de_nom(nom_fitxer):
    """Artista i titol a partir del nom 'Artista - Titol.mp3'."""
    stem = os.path.splitext(os.path.basename(nom_fitxer))[0]
    net = re.sub(r'^\s*\d{1,3}\s*[-._)]\s*', '', stem)
    if " - " in net:
        a, _, t = net.partition(" - ")
        t = t.replace("_", " ").strip()
        if t.startswith("REMIX ") and not versio_de(t[6:]):      # "Fisher - REMIX Losing It"
            t = t[6:].strip() + " (Remix)"
        return a.strip(), t
    return "", net.replace("_", " ").strip()


# ---------------------------------------------------------------------------
#  El nom de les cancons: "Artista - Titol" i "Artista - Titol (REMIX de qui)" (regla 64)
# ---------------------------------------------------------------------------
_GRUP = re.compile(r"\s*[\(\[\{]([^\(\)\[\]\{\}]*(?:[\(\[][^\(\)\[\]]*[\)\]][^\(\)\[\]\{\}]*)?)[\)\]\}]")
_BROSSA = re.compile(r"\bre-?master|\bremasteri[zs]|\bwww\.|\w\.(?:com|net|org|ru|app|info|me|club)\b|\b\d{2,3} ?k(?:bps|b/s)\b|"
                     r"\b\d{2,3} ?bpm\b|\bbpm ?\d{2,3}\b|\bfree ?(?:dl|download)\b|\bprod(?:uced)?\.? (?:by )?|"
                     r"\boriginal (?:mix|version)\b|\bofficial (?:video|audio|music)", re.I)
_CONVIDAT = re.compile(r"^(?:feat|ft|featuring)\b\.?", re.I)
_AMB = re.compile(r"^(?:with|con|amb|w/)\s+(.+)$", re.I)
_DE_PELI = re.compile(r"^(?:music |theme )?(?:from|de)\b.*(?:[\"\u201c\u201d\u00ab]|soundtrack|motion picture|film\b|movie|pel[i\u00ed]cula|"
                      r"banda sonora|musical)", re.I)
_GEN_VERSIO = {"original", "extended", "club", "radio", "single", "album", "clean", "dirty", "explicit", "full", "length", "main",
               "short", "long", "video", "audio", "official", "mono", "stereo", "uk", "us", "inch", "in", "digital", "mix", "edit",
               "version", "versio", "versi\u00f3n", "intro", "outro", "hq", "hd", "4k", "lyric", "lyrics", "rerecorded", "re", "recorded",
               "deluxe", "bonus", "track", "vinyl", "rip", "mp3", "wav", "flac", "vocal", "quick", "hit", "dj", "mixshow", "bpm", "kbps",
               "7", "12", "10", "cut", "the", "feat", "promo", "only", "new", "maxi", "tv", "airplay"}
_ESTILS_MIX = {"techno", "house", "tech", "deep", "disco", "trance", "latin", "afro", "melodic", "dance", "garage", "chill", "sunset",
               "summer", "party", "night", "late", "pop", "rock", "jungle", "breaks", "hard", "progressive", "electro"}
_TO = r"(?:1[0-2]|[1-9])[ABab]"
_FORA_CUA = re.compile(r"(?:\s+[-_]?\s*(?:%s|\d{2,3}(?:[.,]\d)?\s*bpm|bpm\s*\d{2,3}|\d{3}\s*k(?:bps)?|www\.\S+|\S+\.(?:com|net|org|ru)))+$" % _TO, re.I)


def _es_brossa(tros, artistes):
    """Un tros entre parentesis (o despres d'un guio) que no es titol: remastered, radio edit, bpm, feat., la web..."""
    t = tros.strip(" ,.-")
    if not t:
        return True
    m = _AMB.match(t) or _CONVIDAT.match(t)
    if m:                    # "(with Dua Lipa)", "(feat. NEIMY)": ja es a l'artista. "(With You)" es titol; un convidat
        return bool(atoks(t[m.end():] if m.re is _CONVIDAT else m.group(1)) & atoks(artistes))      # que no hi es, es queda
    if _BROSSA.search(t) or _DE_PELI.match(t):
        return True
    p = brut(t).split()
    if all(w.isdigit() for w in p):          # "(, 1984)"
        return len(p) == 1 and bool(re.fullmatch(r"(?:19|20)\d\d", p[0]))
    if p[-1] in ("mix", "edit", "version") and p != ["mix"] and all(w in _GEN_VERSIO or w in _ESTILS_MIX for w in p):
        return True
    return all(w in _GEN_VERSIO or w.isdigit() for w in p) and p[0] != "mix" and p not in (["the"], ["us"], ["in"], ["re"], ["new"], ["hit"], ["cut"])


def _tros_remix(tros):
    """De qui es el remix que diu el tros ("Chris Lake Remix" -> "Chris Lake"; "Remix" -> ""). None si no ho es."""
    p = set(brut(tros).split())
    if _CONVIDAT.match(tros.strip()) or not remix_de("(%s)" % tros) or "original" in p and not _ES_REMIX.search(tros):
        return None
    if not _ES_REMIX.search(tros) and p <= _GEN_VERSIO | _ESTILS_MIX:         # "Techno Mix": no es de ningu
        return None
    de = re.sub(r"\b(?:official|extended|original|radio|clean|dirty|re-?mix(?:ed)?|rmx|bootleg|re-?work(?:ed)?|re-?edit|edit|mix|by)\b|"
                r"\bclub (?=mix|edit)|\b\d{1,2} ?(?:''|\"|inch\b)", " ", tros, flags=re.I)
    return re.sub(r"\s+", " ", de).strip(" ,.-")


def parts_titol(titol, artistes=""):
    """(titol net, remix, versio). remix: None si no ho es, o de qui es ("" si no ho diu). versio: l'"Extended Mix" que
       s'ha tret (per si cal per distingir dos fitxers). "Levels - Radio Edit" -> ("Levels", None, "Radio Edit")."""
    s = re.sub(r"\s+", " ", _remix_natural(_EXT.sub("", titol or ""))).strip()
    remix, versio, tret = None, "", False
    if s.startswith("REMIX ") and len(s) > 8:
        s, remix = s[6:].strip(), ""

    def mira(tros):
        nonlocal remix, versio, tret
        de = _tros_remix(tros)
        if de is not None:
            remix = remix or de
        elif _es_brossa(tros, artistes):
            if not (_BROSSA.search(tros) or _CONVIDAT.match(tros) or _AMB.match(tros) or _DE_PELI.match(tros)
                    or brut(tros).replace(" ", "").isdigit()):
                versio = versio or tros.strip(" ,.-")
        else:
            return False
        tret = True
        return True

    net = _GRUP.sub(lambda m: " " if mira(m.group(1)) else m.group(0), s)
    trossos = re.split(r"\s+[-\u2013\u2014]\s+(?![^\(\[]*[\)\]])", net.strip())        # (els guions de dins d'un parentesi, no)
    net = " - ".join([trossos[0]] + [t for t in trossos[1:] if not mira(t)])
    net = re.sub(r"(?<=\S)\s+((?:feat|ft|featuring)\b\.?\s+[^\(\[]*)",
                 lambda m: " " if _es_brossa(m.group(1), artistes) else m.group(0), net, flags=re.I)
    net = _FORA_CUA.sub("", net)
    if tret:                                 # "Oye Como Va (Clean Radio Edit) 126", "... 6A 108"
        net = re.sub(r"(?:\s+(?:%s|\d{2,3}))+$" % _TO, "", net) if re.search(r"[\)\]]\s*[\dABab ]+$", s) else net
    m = re.match(r"(.*\S)\s+(?:remix|rmx|bootleg)$", net, re.I)
    if m and len(m.group(1)) > 2:            # "Losing It Chris Lake Remix": on acaba el titol no es pot saber
        net, remix = m.group(1), remix or ""
    net = re.sub(r"\s+([,;.!?])", r"\1", re.sub(r"\s+", " ", net)).strip(" -,_") if tret or net != s else net
    if not brut(net):
        return s, None, ""
    return net, remix, versio


def artista_net(artista, prefix="REMIX"):
    """Sense el "REMIX" d'abans al davant ni el "(Extended Mix)" que algunes botigues hi posen."""
    de = lambda m: "" if re.search(r"\b(?:mix|edit|version|remaster\w*)$|\bwww\.", m.group(1).strip(), re.I) else m.group(0)   # noqa: E731
    return re.sub(r"\s+", " ", _GRUP.sub(de, sense_prefix(artista, prefix))).strip() or (artista or "").strip()


def artista_canco(artista, titol, prefix="REMIX"):
    """L'artista com s'ha de veure: sense el remixador ("Parcels, Folamour" - "Free (Folamour Remix)" -> "Parcels"), perque el
       remix quedi al costat de l'original. El primer artista no es treu mai."""
    art = artista_net(artista, prefix)
    de = set(brut(parts_titol(titol, art)[1] or "").split())
    primer, *altres = re.split(r"\s*[,;]\s+", art)
    queden = [x for x in altres if not (de and set(brut(x).split()) <= de)]
    return art if len(queden) == len(altres) else ", ".join([primer] + queden)


def titols_canco(artista, titol, remix=False):
    """El titol com s'ha de veure al nom del fitxer i a l'etiqueta: "Losing It" o "Losing It (REMIX Chris Lake)". El REMIX va
       darrere (demanat per l'usuari: al costat de l'original, al PC i al rekordbox). El segon es per si aquell nom ja el
       te una altra versio de la mateixa canco: "Losing It (Extended Mix)"."""
    net, de, versio = parts_titol(titol, artista)
    if remix or de is not None:
        curt = "%s (%s)" % (net, ("REMIX %s" % (de or "")).strip())
        return [curt, "%s (%s)" % (net, ("REMIX %s %s" % (de or "", versio)).strip())] if versio else [curt]
    return [net, "%s (%s)" % (net, versio or "Original")]


_LLARGA = re.compile(r"[\(\[\-\u2013][^\(\)\[\]]*\bextended\b|\bextended (?:\w+ )?(?:re-?mix|mix|version|edit)\b|\bclub (?:mix|version|edit)\b|"
                     r"\blong (?:mix|version)\b|\bfull[- ]length\b|\b12 ?(?:''|\"|\u2033|inch\b)", re.I)


def es_llarga(nom, dur=0):
    """El nom diu que es la versio llarga (amb entrada i sortida per barrejar)? Si dura menys de 4 minuts, no ho es."""
    return bool(_LLARGA.search(nom or "")) and not re.search(r"\bradio\b", nom, re.I) and (not dur or dur >= 240)


_BPM_A_BPM = r"(\d{2,3})\s*(?:bpm)?\s*(?:-|\u2013|>|to|a)\s*(\d{2,3})\s*(?:bpm)?"
_TRANSICIO = re.compile(r"\btransi(?:tion|cion|ci\u00f3n|cio|ci\u00f3)\W*" + _BPM_A_BPM + r"\b|\b" + _BPM_A_BPM + r"\W*transi(?:tion|ci)", re.I)


def es_transicio(nom):
    """Una versio per a DJ que canvia de velocitat a mitja canco ("Salsa To Mambo Transition 95-125"): no es la canco
       normal. Ha de dir de quants BPM a quants: "Transition" sol pot ser el titol o el nom d'una carpeta."""
    for m in _TRANSICIO.finditer(nom or ""):
        a, b = [int(x) for x in m.groups() if x]
        if 60 <= a <= 200 and 60 <= b <= 200 and a != b:
            return True
    return False


def nom_canco(artista, titol):
    return netexja(" - ".join(x for x in (artista, titol) if x))
