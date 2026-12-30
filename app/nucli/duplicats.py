# -*- coding: utf-8 -*-
"""
Duplicats: agrupar copies de la mateixa canco i apartar les pitjors.

Report de l'usuari (27/12/2026): "Asi Me Gusta" i "Así Me Gusta A Mi" de Chimo Bayo no sortien. Nomes
s'agrupaven les que tenien EXACTAMENT el mateix titol i artista, i nomes els mp3. Ara tambe s'escolten
(empremta.py): el so diu si es la mateixa gravacio, i el nom, si son versions diferents.
"""
import os
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from itertools import combinations

from . import biblioteca, config, empremta, etiquetes, sistema
from .feines import escriu_report
from .text import atoks_tot, brut, iguala, keys_from, keys_titol, kt, pla, remix_de
from .comu import _arrels, _bitrate, _carpetes, _espectre, fitxers_de, mesura_khz, posa_al_lloc, qualitat_tupla


# ---------------------------------------------------------------------------
#  DUPLICATS: proposar -> triar -> aplicar
# ---------------------------------------------------------------------------
class Fitxa:
    """El que cal saber d'un fitxer per dir si es la mateixa canco que un altre."""

    def __init__(self, path):
        self.path = path
        e = biblioteca.info(path) or {}
        self.nom = os.path.splitext(os.path.basename(path))[0]
        self.nom = re.sub(r"\s*(?:\(\d{1,2}\)|- c[oò]pia|- copia|- copy)$", "", self.nom, flags=re.I)
        art, tit = biblioteca.art_tit(path)
        self.tit = re.sub(r"^\s*(?:\d{1,3}\s*[.)-]\s+|REMIX\s+(?=.* - ))", "", tit or self.nom)
        self.artistes = atoks_tot(art) | (atoks_tot(self.nom.split(" - ")[0]) if " - " in self.nom else set())
        self.sencer = set(pla(self.nom + " " + (tit or "")).split())
        self.dur = e.get("d") or 0
        self.sid = e.get("sid") or ""
        trossos = keys_titol(self.tit) | keys_from(self.tit)
        # "Artista - Titol" dins l'etiqueta del titol: el nom de l'artista tot sol no identifica cap canco
        self.claus = {c for c in trossos if not set(c.split()) <= self.artistes} or trossos
        self.pla = re.sub(r"\b(?:19|20)\d\d\b", " ", kt(iguala(self.tit)) or brut(self.tit)).split()
        text = self.tit + " " + self.nom
        self.remix = remix_de(self.tit) or remix_de(self.nom)
        self.marques = {w for w in pla(text).split() if w in _MARQUES}

    def mateix_artista(self, o):
        if self.artistes and o.artistes:
            return bool(self.artistes & o.artistes)
        return bool(self.artistes & o.sencer or o.artistes & self.sencer) or not (self.artistes or o.artistes)


_MARQUES = {"live", "directo", "directe", "instrumental", "karaoke", "acoustic", "acustico", "acustic", "acapella",
            "unplugged", "sped", "slowed", "demo", "cover", "tribute"}


def _noms(a, b):
    """"igual", "semblant" ("Asi Me Gusta" / "Así Me Gusta A Mi") o "" segons el que hi posa."""
    if a.sid and a.sid == b.sid:
        return "igual"
    if not a.mateix_artista(b):
        return ""
    if a.claus & b.claus or a.pla == b.pla:
        return "igual"
    curt, llarg = sorted((a.pla, b.pla), key=len)
    if len(curt) >= 3 and llarg[:len(curt)] == curt:
        return "semblant"
    x, y = "".join(a.pla), "".join(b.pla)
    # una lletra o dues mal escrites; "Part 1" i "Part 2" no
    if min(len(x), len(y)) < 6 or abs(len(x) - len(y)) > 0.25 * max(len(x), len(y)):
        return ""
    s = SequenceMatcher(None, x, y)
    if s.quick_ratio() >= 0.88 and s.ratio() >= 0.88 and re.sub(r"\D", "", x) == re.sub(r"\D", "", y):
        return "semblant"
    return ""


def _temps(s):
    return "%d:%02d" % (s // 60, s % 60)


def compara(a, b, so, noms=None):
    """(segur, motiu) si son la mateixa canco; None si no. so: empremta.compara, o None si no s'han
       pogut escoltar. Nomes les segures surten marcades per netejar."""
    noms = _noms(a, b) if noms is None else noms
    igual_so = so is not None and so <= empremta.IGUAL
    dif = abs(a.dur - b.dur) if a.dur and b.dur else 0
    mateixa_durada = dif <= max(8, 0.04 * max(a.dur, b.dur))
    altra_versio = a.remix != b.remix or a.marques != b.marques
    if igual_so:
        if not mateixa_durada:
            return False, "És la mateixa gravació, però una dura %s i l'altra %s: potser una és la versió llarga, o està retallada." % (
                _temps(a.dur), _temps(b.dur))
        if altra_versio:
            return False, "Sonen igual, però pel nom serien versions diferents: una de les dues deu tenir el nom equivocat."
        if not noms:
            return False, "Sonen igual, però es diuen diferent: mira quin és el nom bo abans de treure'n una."
        return True, "Les he escoltat i són la mateixa gravació."
    if altra_versio or not noms:
        return None
    if so is None:
        if noms == "igual" and mateixa_durada and a.dur and b.dur:
            return True, "Tenen el mateix nom i duren el mateix (no les he pogut escoltar)."
        return False, "Es diuen %s, però no les he pogut escoltar." % ("igual" if noms == "igual" else "gairebé igual")
    if noms == "igual":
        return False, "Es diuen igual, però no sonen igual: pot ser una altra gravació, una altra barreja o una altra cançó."
    return False, "Es diuen gairebé igual, però no sonen igual: pot ser una altra versió de la mateixa cançó, o una altra cançó."


def _agrupa(n, arestes):
    """Components connectats: [[indexs]] de 2 o mes."""
    pare = list(range(n))

    def arrel(i):
        while pare[i] != i:
            pare[i] = pare[pare[i]]
            i = pare[i]
        return i
    for i, j in arestes:
        pare[arrel(i)] = arrel(j)
    g = defaultdict(list)
    for i in range(n):
        g[arrel(i)].append(i)
    return [x for x in g.values() if len(x) > 1]


def _id_descart(p):
    e = biblioteca.info(p) or {}
    return "%s|%s" % (os.path.basename(p).lower(), e.get("d") or 0)


def _clau_descart(a, b):
    return " // ".join(sorted((_id_descart(a), _id_descart(b))))


def descarta(paths):
    """L'usuari diu que no son la mateixa: aquest grup no torna a sortir."""
    with config.canvia_json(config.ruta_dades("duplicats_descartats.json"), {}) as d:
        for a, b in combinations(paths, 2):
            d[_clau_descart(a, b)] = 1


def _escolta(f, fitxers, quins=None):
    """L'empremta de cada fitxer (None si no s'ha pogut), escoltant nomes els que no s'havien escoltat mai.
       quins: els indexs que val la pena escoltar (de la resta, nomes la que ja es tingui)."""
    if not empremta.disponible():
        return [None] * len(fitxers)
    out = [None] * len(fitxers)
    with empremta.Magatzem() as mag:
        falten = []
        for i, p in enumerate(fitxers):
            out[i] = mag.treu((biblioteca.info(p) or {}).get("fp"))
            if out[i] is None and (quins is None or i in quins):
                falten.append(i)
        if falten:
            f.say("   N'escolto %d (cada canco nomes s'escolta el primer cop)" % len(falten))
        fils = max(1, min(4, (os.cpu_count() or 2) - 1))
        with ThreadPoolExecutor(fils) as ex:
            for k in range(0, len(falten), fils * 4):
                f.comprova()
                tros = falten[k:k + fils * 4]
                for i, e in zip(tros, ex.map(empremta.calcula, [fitxers[x] for x in tros])):
                    out[i] = e
                    fitxa = biblioteca.info(fitxers[i])
                    if e is not None and fitxa is not None:
                        fitxa["fp"] = mag.posa(e)
                mag.db.commit()
                f.progres(min(len(falten), k + len(tros)), len(falten), "Escoltant: %s" % os.path.basename(fitxers[tros[-1]]))
        biblioteca.desa_cau()
        mag.neteja(biblioteca.empremtes_vives())
    return out


def _parelles(f, fitxers, nomes=None):
    """({(i, j): motiu} segures, {(i, j): motiu} dubtoses). nomes: els indexs que interessen (les noves):
       aleshores s'escolten nomes aquestes i les que s'hi assemblen pel nom."""
    fitxes = [Fitxa(p) for p in fitxers]
    fora = config.llegeix_json(config.ruta_dades("duplicats_descartats.json"), {}) or {}
    candidats = set()
    # pel nom: nomes es miren les que comparteixen artista (o que no en diuen cap)
    per_art = defaultdict(set)
    for i, x in enumerate(fitxes):
        for t in (x.artistes or x.sencer or {""}):
            per_art[t].add(i)
        if x.sid:
            per_art["sid:" + x.sid].add(i)
    noms = {}
    for t, ids in per_art.items():
        f.comprova()
        ids = sorted(ids)
        for i, j in (combinations(ids, 2) if nomes is None else
                     {(min(a, b), max(a, b)) for a in ids if a in nomes for b in ids if a != b}):
            if (i, j) not in noms:
                noms[(i, j)] = _noms(fitxes[i], fitxes[j])
                if noms[(i, j)]:
                    candidats.add((i, j))
    if nomes is None:
        emp = _escolta(f, fitxers)
        candidats |= set(empremta.parelles(emp))
    else:
        emp = _escolta(f, fitxers, set(nomes) | {x for c in candidats for x in c})
        candidats |= set(empremta.parelles_de(emp, nomes))
    segures, dubtoses = {}, {}
    for i, j in sorted(candidats):
        if _clau_descart(fitxers[i], fitxers[j]) in fora:
            continue
        r = compara(fitxes[i], fitxes[j], empremta.compara(emp[i], emp[j]), noms.get((i, j)))
        if r:
            (segures if r[0] else dubtoses)[(i, j)] = r[1]
    return segures, dubtoses


def troba(f, fitxers):
    """[(indexs, segur, motiu)]: primer els grups segurs i despres els dubtosos."""
    segures, dubtoses = _parelles(f, fitxers)
    grups = _agrupa(len(fitxers), segures)
    out = [(g, True, next(m for (i, j), m in segures.items() if i in g)) for g in grups]
    de = {i: n for n, g in enumerate(grups) for i in g}
    # un dubte entre copies de dos grups segurs ja no cal: primer es netegen, i si en queden dues tornara a sortir
    # (i de tres fitxers que s'assemblen, dues parelles i no tres)
    dub, unio = {}, {}

    def cap(x):
        while unio.get(x, x) != x:
            x = unio[x]
        return x
    for (i, j), m in dubtoses.items():
        a, b = de.get(i, "f%d" % i), de.get(j, "f%d" % j)
        if cap(a) != cap(b):
            unio[cap(a)] = cap(b)
            dub[(i, j)] = m
    return out + [(list(p), False, m) for p, m in dub.items()]


def _ordre(p, esp, col):
    """La de mes qualitat; si empaten, la que ja es a la col.leccio (el rekordbox la coneix)."""
    nom = os.path.splitext(os.path.basename(p))[0]
    return (qualitat_tupla(p, esp), os.path.normcase(p).startswith(col), not re.search(r"\(\d{1,2}\)$", nom))


def de_les_noves(f, noves):
    """Quines de 1 Noves ja tens (a 2 Musica o a la mateixa 1 Noves), encara que es diguin diferent:
       {path: [{path, nom, carpeta, khz, br, dur, segur, motiu, nova_millor}]}. Les copies de les festes no compten:
       van sense control de qualitat i s'esperen que en tinguis una de bona (regla 59)."""
    from . import festa
    cfg = config.carrega()
    k = _carpetes(cfg)
    noves = [p for p in noves if os.path.isfile(p)]
    if not noves:
        return {}
    festes = festa._arrel_festes(cfg, k)
    meves = {os.path.normcase(p) for p in noves}
    altres = [p for p in fitxers_de([x for x in (k["coleccio"], k["noves"]) if x])
              if os.path.normcase(p) not in meves and not festa._a_les_festes(p, festes)]
    tots = noves + altres
    segures, dubtoses = _parelles(f, tots, set(range(len(noves))))
    esp, col = _espectre(), os.path.normcase(k["coleccio"] or "\0")
    out = defaultdict(list)
    for (i, j), motiu, segur in [(c, m, True) for c, m in segures.items()] + [(c, m, False) for c, m in dubtoses.items()]:
        f.comprova()
        for a, b in ((i, j), (j, i)):
            if a >= len(noves):
                continue
            p, q = tots[a], tots[b]
            e = biblioteca.info(q) or {}
            a_col = os.path.normcase(q).startswith(col)
            out[p].append({"path": q, "nom": os.path.basename(q), "segur": segur, "motiu": motiu, "a_coleccio": a_col,
                           "carpeta": config.NOMS["coleccio" if a_col else "noves"], "br": e.get("br", 0), "dur": e.get("d") or 0,
                           "nova_millor": _ordre(p, esp, col) > _ordre(q, esp, col)})
            out[p][-1]["khz"] = biblioteca.khz_de(q)
    biblioteca.desa_cau()
    return {p: sorted(v, key=lambda x: not x["segur"])[:3] for p, v in out.items()}


def resol(f, conserva, treu):
    """Revisar les noves: et quedes una de les dues i l'altra va a la paperera. Si et quedes la nova i l'altra
       era a 2 Musica, la nova va al seu lloc amb les teves etiquetes (el rekordbox segueix trobant-la)."""
    for p in (conserva, treu):
        if not os.path.isfile(p or ""):
            raise RuntimeError("%s ja no hi és: torna a llegir la carpeta." % os.path.basename(p or "?"))
    if os.path.normcase(os.path.abspath(conserva)) == os.path.normcase(os.path.abspath(treu)):
        raise RuntimeError("És el mateix fitxer.")
    k = _carpetes(config.carrega())
    col = os.path.normcase(k["coleccio"] or "\0") + os.sep
    mateix_format = os.path.splitext(conserva)[1].lower() == os.path.splitext(treu)[1].lower()
    a_col = os.path.normcase(treu).startswith(col)
    desti = conserva
    if a_col and mateix_format and not os.path.normcase(conserva).startswith(col):
        nova, vella = biblioteca.info(conserva) or {}, biblioteca.info(treu) or {}
        khz, sid = biblioteca.khz_de(conserva), vella.get("sid") or nova.get("sid")
        emplena = {c: nova[x] for c, x in (("titol", "t"), ("artista", "a"), ("genere", "g"), ("energia", "al"), ("any", "y"))
                   if nova.get(x) and not vella.get(x) and (c != "energia" or biblioteca.energia(nova[x]))}
        cap = etiquetes.any_i_caratula(conserva)[1] if etiquetes.es_mp3(conserva) and not vella.get("c") else None
        from .noms import llarga_nova
        llarga = llarga_nova(conserva, treu)
        etiquetes.copia_etiquetes(treu, conserva)
        etiquetes.marca_llarga(conserva, llarga)
        if emplena:
            etiquetes.escriu_camps(conserva, emplena)          # el que a la teva li faltava
        if cap:
            etiquetes.aplica(conserva, nova_caratula=cap)
        genere = vella.get("g") if biblioteca.genere_teu(vella) else ""
        posa_al_lloc(conserva, treu)
        desti = treu
        biblioteca.oblida(conserva)
        biblioteca.oblida(desti, so_nou=True)
        biblioteca.desa_sid(desti, sid)
        biblioteca.desa_genere_teu(desti, genere)
        if khz is not None:
            biblioteca.desa_khz(desti, khz)
        f.say("   %s: la nova al lloc de la que tenies (la vella, a la paperera)" % os.path.basename(desti))
    else:
        _hereta(conserva, treu)
        sistema.a_la_paperera(treu)
        biblioteca.oblida(treu)
        biblioteca.segueix(treu, conserva)           # si era a un set, ara hi va la que es queda
        f.say("   %s: es queda. A la paperera: %s" % (os.path.basename(conserva), os.path.basename(treu)))
    biblioteca.desa_cau()
    _posa_al_dia(f, [treu] if a_col else [])
    return {"path": desti, "tret": treu, "a_coleccio": os.path.normcase(desti).startswith(col)}


def _posa_al_dia(f, paths):
    """Si s'ha tret alguna copia de 2 Musica: el rekordbox.xml i les llistes DJ (hi quedaven les esborrades)."""
    from . import classifica
    if paths:
        classifica.posa_al_dia(f, paths)


def duplicats_proposa(f, quina):
    """'quina': una carpeta o una llista (p. ex. 2 Musica + 1 Noves, per trobar una
       canco nova que ja tenies a la col.leccio). Es compara el nom I el so."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    arrels = _arrels(cfg, quina)
    arrel = arrels[0]
    esp = _espectre()
    biblioteca.escaneja(arrels, f)
    fitxers = fitxers_de(arrels)
    f.say("== Buscant duplicats a %s (%d fitxers) ==" % (", ".join(arrels), len(fitxers)))
    col = os.path.normcase(k["coleccio"] or "\0")
    base = k["base"] or os.path.dirname(k["coleccio"] or arrel)

    def on(p):
        try:
            r = os.path.relpath(os.path.dirname(p), base)
            return os.path.dirname(p) if r.startswith("..") else r
        except ValueError:
            return os.path.dirname(p)

    if esp is None:
        f.say("   [!] Sense ffmpeg/numpy no puc escoltar-les: les comparo pel nom i la durada.")
    out = []
    f.parcial = {"arrel": arrel, "arrels": arrels, "grups": out}
    trobats = troba(f, fitxers)
    try:
        if esp is not None:          # els kHz de tots els repetits, uns quants alhora
            tots = sorted({fitxers[i] for g, _s, _m in trobats for i in g})
            for _ in mesura_khz(f, [p for p in tots if biblioteca.khz_de(p) is None], esp):
                pass
        for i, (g, segur, motiu) in enumerate(trobats, 1):
            f.comprova()
            paths = sorted((fitxers[x] for x in g), key=lambda p: _ordre(p, esp, col), reverse=True)
            f.progres(i - 1, len(trobats), os.path.basename(paths[0]))
            out.append({"segur": segur, "motiu": motiu, "fitxers": [
                {"path": p, "nom": os.path.basename(p), "carpeta": on(p), "khz": biblioteca.khz_de(p), "br": _bitrate(p),
                 "dur": (biblioteca.info(p) or {}).get("d") or 0, "mb": round(os.path.getsize(p) / 1048576, 1)} for p in paths]})
            f.say("   %s %s" % ("=" if segur else "?", "  |  ".join(os.path.basename(p) for p in paths)))
    finally:
        biblioteca.desa_cau()
    f.say("   Duplicats segurs: %d   Per mirar: %d" % (sum(g["segur"] for g in out), sum(not g["segur"] for g in out)))
    return {"arrel": arrel, "arrels": arrels, "grups": out}


def _hereta(conserva, treu):
    """El genere i l'energia que havies posat a la copia que se'n va passen a la que es queda, si no en te."""
    a, b = biblioteca.info(conserva) or {}, biblioteca.info(treu) or {}
    camps = {c: b[x] for c, x in (("genere", "g"), ("energia", "al")) if b.get(x) and not a.get(x)
             and (x == "g" or re.fullmatch(r"\+?\d", b[x].strip()))}
    from .noms import llarga_nova
    if camps:
        etiquetes.escriu_camps(conserva, camps)
    if (llarga_nova(conserva, treu) and etiquetes.marca_llarga(conserva)) or camps:
        biblioteca.oblida(conserva)
    if b.get("sid") and not a.get("sid"):
        biblioteca.desa_sid(conserva, b["sid"])
    if camps.get("genere") and biblioteca.genere_teu(b):
        biblioteca.desa_genere_teu(conserva, camps["genere"])


def duplicats_aplica(f, quina, decisions):
    """decisions: [{conserva: path, treu: [paths]}] -> les 'treu' van a la paperera de Windows."""
    moguts, trets = [], []
    f.parcial = lambda: {"moguts": len(moguts), "trets": list(trets)}
    for d in decisions:
        if not os.path.isfile(d.get("conserva") or ""):       # la que s'ha de quedar ja no hi es: no en trec cap
            f.say("   !! %s ja no hi es: no trec cap copia d'aquest grup" % os.path.basename(d.get("conserva") or "?"))
            continue
        for s in d.get("treu", []):
            if not os.path.exists(s) or s == d.get("conserva"):
                continue
            try:
                _hereta(d["conserva"], s)
                sistema.a_la_paperera(s)
                biblioteca.oblida(s)
                biblioteca.segueix(s, d["conserva"])
                trets.append(s)
                moguts.append((os.path.basename(s), os.path.basename(d.get("conserva", ""))))
                f.say("   %s  -> paperera" % os.path.basename(s))
            except Exception as e:
                f.say("   !! %s: %s" % (os.path.basename(s), e))
    biblioteca.desa_cau()
    _posa_al_dia(f, trets)
    escriu_report(f, "Netejar duplicats", [("Copies tretes", len(moguts))],
                  [("DUPLICATS TRETS  -> a la paperera de Windows (es poden recuperar)", "",
                    ["   %s\n        (es conserva: %s)" % m for m in moguts])])
    return {"moguts": len(moguts), "trets": trets}
