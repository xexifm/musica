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


def keys_from(raw):
    out = set()
    raw = raw or ""
    parts = re.split(r'\s+-\s+|\s+[–—]\s+', raw)
    out.add(kt(raw))
    for i in range(len(parts)):
        out.add(kt(parts[i]))
        out.add(kt(' - '.join(parts[i:])))
    return {k for k in out if len(k) > 2 and k not in BADKEYS}


def atoks(a):
    a = re.sub(r'[^a-z0-9]+', ' ', sa(a))
    return set(w for w in a.split() if len(w) > 2 and w not in
               {'the', 'and', 'feat', 'with', 'vs', 'con', 'pres', 'band', 'los', 'las', 'del'})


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


def clau_canco(artistes, titol):
    """Clau estable d'una canco (per ignorar-la, per no repetir-la...)."""
    if isinstance(artistes, (list, tuple)):
        artistes = ", ".join(artistes)
    return "%s|%s" % (" ".join(sorted(atoks(artistes))), kt(titol) or sa(titol).strip())


VERSIO = re.compile(r'\b(remix|rmx|bootleg|rework|extended|edit|mix|version|versio|'
                    r'instrumental|acoustic|live|radio|club|dub|remaster\w*|intro|outro)\b', re.I)


def paraules(t):
    return set(w for w in re.sub(r'[^a-z0-9 ]', ' ', sa(t)).split() if len(w) > 1)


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
        return a.strip(), t.replace("_", " ").strip()
    return "", net.replace("_", " ").strip()
