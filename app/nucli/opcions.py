# -*- coding: utf-8 -*-
"""
OPCIONS PER TRIAR (la manera estandard quan una cerca no es segura).

Quan no es pot saber del cert quin fitxer es el bo (una canco que no surt amb
el nom exacte d'Spotify, un remix...), es busca a Soulseek SENSE baixar, es
trien fins a 3 fitxers DIFERENTS (per nom) i es baixen a una carpeta amagada.
L'usuari les escolta i en tria una: aquella va al seu lloc (amb les etiquetes
que toquen) i les altres s'esborren. Tambe pot dir "cap d'aquestes".

Cada grup d'opcions te:
    grup      id ("b:<clau de la canco>" per a les baixades, "r:<clau>" per als remixos)
    tipus     "baixar" (la canco d'Spotify) o "remix"
    objectiu  el que es buscava (la canco d'Spotify, o la canco de la qual es vol el remix)
    opcions   [{path, nom_original, cerca, usuari, khz, durada, versio?, semblanca?}]
Es desa a <dades>/per_triar.json; els fitxers, a <base>/_per_confirmar (amagada).

NO TORNAR A PREGUNTAR EL MATEIX (report de l'usuari): una canco que ja te opcions
esperant no es torna a buscar (`grups_pendents`), i els fitxers que ja t'he ensenyat
d'un grup (els que has dit que no, "cap", i el que has triat) es recorden a
<dades>/opcions_vistes.json i no es tornen a oferir (`busca(..., grup=)`). Si surt un
fitxer NOU, si que el pregunta.
"""
import os
import re
import time

from . import biblioteca, config, sistema
from .comu import _bitrate, _carpetes, _durada, _tags_fitxer, posa_al_lloc
from .feines import Aturada
from .soulseek import SenseSoulseek, TEMPS_INTENT
from .text import art_tit_de_nom, clau_canco, es_de_la_canco, es_transicio, parts_titol, pla, remix_de, sa

N = 3     # quantes opcions per triar
MAX_BAIXADES = 9     # com a molt, fitxers baixats per canco (abans, sense limit: 18 per a una de sola)
FONTS = 2     # de cada opcio, quants usuaris es proven (si el primer no envia o el fitxer es fals)


def nom_net(nom):
    """Per no oferir dues vegades el mateix fitxer (amb un altre numero de pista...)."""
    t = sa(os.path.splitext(os.path.basename(nom or ""))[0])
    t = re.sub(r'^[\d\s._\-]+', '', t)                    # "01 - ", "2329. ", "03.-"
    t = re.sub(r'[^a-z0-9]+', ' ', t)
    return t.strip()


def dir_opcions(cfg=None):
    d = _carpetes(cfg or config.carrega()).get("confirmar")
    if d:
        os.makedirs(d, exist_ok=True)
        sistema.amaga(d)
    return d


def control(f, b, p, nom, guarda=False):
    """(passa, kbps, kHz) d'una opcio acabada de baixar: la que no arriba a la qualitat s'esborra (amb guarda, no:
       si no surt res de millor, l'usuari la pot voler igualment)."""
    if hasattr(b, "refresca"):
        b.refresca()                 # potser ha canviat el minim a mitja feina
    br, tall = _bitrate(p), None
    if br and br < b.min_br - 5:
        if guarda:
            return False, br, b.esp.talla_khz(p) if b.esp is not None else None
        _fora(p)
        return False, br, None
    if b.esp is not None:
        ok, tall = b.esp.es_bona(p, b.min_khz)
        if not ok:
            f.say("        (%s: %s)" % (nom, "tallada a %.1f kHz, per sota de %g" % (tall, b.min_khz) if tall
                                        else "el fitxer no es pot sentir"))
            if not guarda or not tall:
                _fora(p)
            return False, br, tall
    return True, br, tall


NO_ENVIA = 3  # un usuari que no ha enviat 3 fitxers seguits: no es gasten mes 30 s amb ell
GRUP = 10     # quantes cancons alhora: les seves cerques i baixades van juntes, en una sola connexio


def en_grup(f, ss, cancons, fes, mida=GRUP):
    """fes(i, canco) es un generador que demana el que li cal de Soulseek ("cerca", consulta) o ("baixa", links)
       amb `yield from passos(...)`. Aqui se'n fan avancar unes quantes alhora i el que demanen es fa junt: abans
       cada cerca i cada fitxer era una entrada a Soulseek, i amb unes 50 en 20 min bloqueja (reports del 27/12)."""
    desti = dir_opcions(ss.c)
    cancons = list(enumerate(cancons, 1))
    for k in range(0, len(cancons), mida):
        f.comprova()
        f.progres(k, len(cancons))
        vius, resposta = [fes(i, c) for i, c in cancons[k:k + mida]], {}
        try:
            while vius:
                demanen = []
                for g in list(vius):
                    try:
                        demanen.append((g, g.send(resposta.get(g))))
                    except StopIteration:
                        vius.remove(g)
                f.comprova()
                cerques = [q for _g, (que, q) in demanen if que == "cerca"]
                links = [x for _g, (que, xs) in demanen if que == "baixa" for x in xs]
                trobat = baixat = {}
                if cerques:
                    f.progres(text="Buscant: " + (cerques[0] if len(cerques) == 1 else "%d cancons alhora" % len(cerques)))
                    trobat = ss.cerca_moltes(cerques) if len(cerques) > 1 else {cerques[0]: _cerca(f, ss, cerques[0])}
                if links:
                    f.progres(text="Baixant %d %s" % (len(links), "opcio" if len(links) == 1 else "opcions"))
                    baixat = ss.baixa_links(links, desti, timeout=min(TEMPS_INTENT + 30 * (len(links) - 1), 600))
                resposta = {g: trobat.get(x) if que == "cerca" else {y: baixat[y] for y in x if y in baixat}
                            for g, (que, x) in demanen}
        finally:
            for g in vius:
                g.close()


def _cerca(f, ss, q):
    try:
        return ss.cerca(q)
    except (SenseSoulseek, Aturada):
        raise                      # sense connexio no cal provar les altres
    except Exception as e:         # noqa: BLE001
        f.say("   !! cerca '%s': %s" % (q, e))
        return []


def busca(f, ss, consultes, b, **k):
    """`passos` per a una sola canco."""
    out = []

    def fes(_i, _c):
        out.extend((yield from passos(f, consultes, b, **k)))
    en_grup(f, ss, [None], fes)
    return out


def passos(f, consultes, b, n=N, filtre=None, ordre=None, grup=None, certa=None, clau=None, sense=(),
           populars=False, fluixes=None, mides=()):
    """(Generador: vegeu en_grup.) Busca (per tandes) sense baixar, tria fins a 'n' fitxers diferents que passin
       'filtre(resultat)' i els baixa a la carpeta d'opcions, amb el control de
       qualitat de la baixada 'b' (bitrate i kHz). Torna la llista d'opcions.
       Amb 'grup', no ofereix els fitxers que ja t'havia ensenyat d'aquell grup.
       certa(path): si una opcio es la canco sense cap dubte no en busca mes i torna nomes
       aquella, amb "certa": True.
       clau(resultat): que vol dir "diferents" (per defecte, el nom; als remixos, de qui es el
       remix: el mateix amb tres noms sortia com a tres opcions). sense: claus que no es volen.
       populars: primer les que comparteix mes gent (les mes conegudes), no les del mes rapid.
       fluixes(khz): si no hi ha prou opcions bones, quines de les que no arriben a la qualitat es donen igualment, al
       final i amb "fluixa": True (demanat per l'usuari: "potser m'agrada molt i la vull"). mides: la d'uns fitxers
       que ja s'han baixat i no passen: no es tornen a baixar (report del 27/12: el mateix, 4 vegades)."""
    desti = dir_opcions(b.cfg)
    if not desti:
        return []
    ja_vistes = vistes(grup) if grup else set()
    if ja_vistes:
        f.say("        (%d fitxers que ja t'havia ensenyat no te'ls torno a oferir)" % len(ja_vistes))
    clau = clau or (lambda r: nom_net(r.get("nom")))
    mal = f.interna.setdefault("no_envien", {})        # usuari -> quants fitxers seguits no ha enviat en aquesta feina
    cands, gent = {}, {}               # opcio -> d'on es pot baixar, i quanta gent la te
    for q in consultes:
        res = list((yield "cerca", q) or [])
        res.sort(key=ordre or (lambda r: (not r.get("lliure"), -(r.get("velocitat") or 0))))
        for r in res:
            net = nom_net(r.get("nom"))
            if not net or net in ja_vistes or r.get("mida") in mides or (filtre and not filtre(r)):
                continue
            k = clau(r)
            if not k or k in ja_vistes or k in sense:
                continue
            gent.setdefault(k, set()).add(r.get("usuari"))
            fonts = cands.setdefault(k, [])
            if len(fonts) < FONTS and mal.get(r.get("usuari"), 0) < NO_ENVIA and r.get("usuari") not in [x.get("usuari") for x in fonts]:
                fonts.append(dict(r, cerca=q))
        if len(cands) >= n * 2:
            break
    # per rondes: les millors candidates alhora, en una sola connexio (abans, una entrada a Soulseek per
    # fitxer: al report del 27/12 van ser 24 en 2 min i mig i el servidor el va bloquejar)
    ordenades = sorted(cands.items(), key=(lambda x: -len(gent[x[0]])) if populars else (lambda x: 0))
    cua = [(i, k, list(fonts)) for i, (k, fonts) in enumerate(ordenades)]
    b.vist = {"trobades": len(gent), "no_enviades": 0, "tall": None}       # per dir per que no n'hi ha cap
    out, reserva, dolents, talls, baixades = [], {}, {}, [], 0      # dolents: la mida dels que no han passat (el mateix fitxer)
    while cua and len(out) < n and baixades < MAX_BAIXADES:
        ronda, despres = [], []
        for i, k, fonts in cua:
            while fonts and (fonts[0].get("mida") and fonts[0]["mida"] in dolents.get(k, ())
                             or mal.get(fonts[0].get("usuari"), 0) >= NO_ENVIA):
                fonts.pop(0)
            if fonts and len(ronda) < min(n - len(out), MAX_BAIXADES - baixades):
                ronda.append((i, k, fonts, fonts.pop(0)))
            elif fonts:
                despres.append((i, k, fonts))
        if not ronda:
            break
        try:
            baixats = yield "baixa", [r["link"] for _i, _k, _f, r in ronda]
        except GeneratorExit:              # aturada: el que encara no s'ha desat no es queda pel mig
            for o in out + list(reserva.values()):
                _fora(o["path"])
            raise
        for i, k, fonts, r in ronda:
            p, tall, ok = baixats.get(r["link"]), None, False
            mal[r.get("usuari")] = 0 if p else mal.get(r.get("usuari"), 0) + 1
            b.vist["no_enviades"] += not p
            if p:
                baixades += 1
                ok, br, tall = control(f, b, p, r["nom"], guarda=bool(fluixes))
            if not ok:
                if p and fluixes and os.path.isfile(p):
                    vell = reserva.get(k)
                    if fluixes(tall or 0) and (vell is None or (tall or 0) > (vell["khz"] or 0)):
                        reserva[k] = {"path": p, "nom_original": r["nom"], "cerca": r["cerca"], "usuari": r.get("usuari", ""),
                                      "khz": tall, "durada": _durada(p), "br": br, "versio": k, "fluixa": True}
                        p_fora = vell and vell["path"]
                    else:
                        p_fora = p
                    if p_fora:
                        _fora(p_fora)
                if p:
                    dolents.setdefault(k, set()).add(r.get("mida"))
                    if tall:
                        talls.append(tall)
                        b.vist["tall"] = max(talls)
                if fonts:
                    despres.append((i, k, fonts))
                continue
            out.append({"path": p, "nom_original": r["nom"], "cerca": r["cerca"], "usuari": r.get("usuari", ""),
                        "khz": tall, "durada": _durada(p), "br": br, "versio": k, "_i": i})
        out.sort(key=lambda o: o["_i"])
        for o in out if certa else ():
            if certa(o["path"]):
                for x in out + list(reserva.values()):
                    if x is not o:
                        _fora(x["path"])
                o.pop("_i")
                return [dict(o, certa=True)]
        millors = sorted(talls, reverse=True)[:4]
        if not out and len(millors) == 4 and millors[0] - millors[3] <= 0.4:
            b.sostre = millors[0]        # quatre copies de quatre llocs iguals: la canco es aixi
            f.say("        (quatre copies diferents arriben totes a uns %.1f kHz: aquesta canco es aixi, no en busco mes)"
                  % millors[0])
            break
        cua = sorted(despres, key=lambda x: x[0])
    for o in out:
        o.pop("_i", None)
        if o["versio"] in reserva:
            _fora(reserva.pop(o["versio"])["path"])
    for o in sorted(reserva.values(), key=lambda o: (-(o["khz"] or 0), -(o["br"] or 0))):
        if len(out) < n:
            out.append(o)
        else:
            _fora(o["path"])
    return out


def _fora(p):
    try:
        os.remove(p)
    except Exception:
        pass


# ---------------------------------------------------------------------------
#  Les que esperen que triis
# ---------------------------------------------------------------------------
def _ruta():
    return config.ruta_dades("per_triar.json")


def _llegeix():
    d = config.llegeix_json(_ruta(), None)
    if d is None:                       # les "per confirmar" de la versio d'abans (una opcio cadascuna)
        vell = config.llegeix_json(config.ruta_dades("per_confirmar.json"), []) or []
        d = [{"grup": "b:" + (x.get("track") or {}).get("clau", x.get("path", "")), "tipus": "baixar",
              "objectiu": x.get("track") or {}, "opcio": {k: v for k, v in x.items() if k != "track"},
              "quan": x.get("quan", time.time())} for x in vell]
        config.escriu_json(_ruta(), d)
    return d


def _completa(tipus, objectiu, opcions):
    """El que cal veure per triar (regla 72): durada, kbps, mida i format, de cada opcio i de la teva. I si a "Tornar a
       buscar" una es un remix i la teva no (tambe les que es van desar abans de reconeixer-ho), que ho digui."""
    o = objectiu or {}
    for x in list(opcions) + ([o] if o.get("path") else []):
        p = x.get("path", "")
        try:
            x["mb"] = round(os.path.getsize(p) / 1048576, 1)
        except OSError:
            continue
        x["format"] = os.path.splitext(p)[1].lstrip(".").lower()
        x["br"] = x.get("br") or _bitrate(p)
        dur = "dur" if x is o else "durada"
        x[dur] = x.get(dur) or _durada(p)
    if tipus == "millor" and not remix_de(o.get("nom") or "", o.get("titol") or ""):
        for x in opcions:
            if not x.get("altra") and remix_de(x.get("nom_original") or "", o.get("titol") or ""):
                x["altra"], x["millor"] = "és un remix", False
            elif not x.get("altra") and es_transicio(x.get("nom_original")) and not es_transicio(o.get("nom")):
                x["altra"], x["millor"] = "canvia de velocitat a mitja cançó", False


def registra(grup, tipus, objectiu, opcions):
    _completa(tipus, objectiu, opcions)
    _llegeix()                              # (si encara hi ha les de la versio d'abans, les passa)
    nous = {o["path"] for o in opcions}
    with config.canvia_json(_ruta(), []) as d:
        d[:] = [x for x in d if (x.get("opcio") or {}).get("path") not in nous]
        for o in opcions:
            d.append({"grup": grup, "tipus": tipus, "objectiu": objectiu, "opcio": o, "quan": time.time()})


def per_triar(dades=False):
    """Els grups d'opcions que esperen que en triis una. dades: amb tot el que es veu a la finestra."""
    grups = {}
    for x in _llegeix():
        o = x.get("opcio") or {}
        if not os.path.isfile(o.get("path", "")):
            continue
        g = grups.setdefault(x["grup"], {"grup": x["grup"], "tipus": x["tipus"], "objectiu": x["objectiu"],
                                         "quan": x.get("quan", 0), "opcions": []})
        g["opcions"].append(o)
    for g in grups.values() if dades else ():
        _completa(g["tipus"], g["objectiu"], g["opcions"])
        g["opcions"].sort(key=lambda o: bool(o.get("altra")))       # la que no es la mateixa versio, mai la primera
    return sorted(grups.values(), key=lambda g: -g["quan"])


def grups_pendents():
    """Els grups que tenen opcions esperant que en triis una (no es tornen a buscar). Tambe amb la
       clau d'ara, per a les que es van desar amb la d'abans (un remix tenia la de l'original, i els
       grups de Remixos anaven per la ruta del fitxer: en moure'l, es tornaven a buscar)."""
    out = set()
    for g in per_triar():
        o = g["objectiu"] or {}
        out.add(g["grup"])
        if g["tipus"] == "remix" and o.get("titol"):
            out.add(grup_remix(o["artista"], o["titol"]))
        elif g["tipus"] == "baixar" and o.get("title"):
            out.add("b:" + clau_canco(o.get("artists") or [], o["title"]))
    return out


def grup_remix(artista, titol):
    return "r:" + clau_canco(artista, titol)


def _ruta_vistes():
    return config.ruta_dades("opcions_vistes.json")


def vistes(grup):
    """grup: un, o diversos (el d'ara i el d'abans)."""
    d = config.llegeix_json(_ruta_vistes(), {}) or {}
    return {x for g in ([grup] if isinstance(grup, str) else grup) for x in d.get(g, [])}


def _recorda_vistes(paths):
    """Els fitxers d'aquestes opcions (per nom) ja t'han sortit: no es tornen a oferir."""
    paths = set(paths)
    with config.canvia_json(_ruta_vistes(), {}) as d:
        for x in _llegeix():
            o = x.get("opcio") or {}
            if o.get("path") in paths and x.get("grup"):
                ja = d.setdefault(x["grup"], [])
                ja += [k for k in dict.fromkeys((nom_net(o.get("nom_original") or o.get("path")), o.get("versio")))
                       if k and k not in ja]


def _treu(paths):
    paths = set(paths)
    _llegeix()
    with config.canvia_json(_ruta(), []) as d:
        d[:] = [x for x in d if (x.get("opcio") or {}).get("path") not in paths]


def descarta(paths):
    """Aquestes opcions no: s'esborren (nomes de la carpeta d'opcions) i es recorden
       perque no es tornin a oferir ("cap d'aquestes" = descartar-les totes)."""
    _recorda_vistes(paths or [])
    dir_c = os.path.normcase(config.carpetes().get("confirmar") or "\0")
    n = 0
    for p in paths or []:
        if os.path.normcase(os.path.abspath(p)).startswith(dir_c) and os.path.isfile(p):
            _fora(p)
            n += 1
    _treu(paths or [])
    return n


def nom_remix(path, nom_original, objectiu):
    """(artista, titol) amb que es desa un remix: els de l'original, perque quedi al seu costat, i de qui es.
       De qui es, primer ho diuen les etiquetes del fitxer, pero nomes si parlen
       d'aquesta canco i diuen quin remix es (moltes porten "Track 01", la web d'on ve, o el titol
       sol i es perdia de qui era); si no, el nom del fitxer; i si tampoc, ho munto jo."""
    art, tit = objectiu.get("artista", ""), objectiu.get("titol", "")
    principal = re.split(r'[,&]', art)[0].strip()
    neteja = lambda x: re.sub(r'\s+', ' ', re.sub(          # noqa: E731
        r'[\[\(][^\]\)]*(?:www\.|\.com|\.net|\.ru|free ?(?:dl|download)|\d{3} ?k(?:bps)?|hq)[^\]\)]*[\]\)]', ' ',
        (x or "").replace("_", " "), flags=re.I)).strip(" -")
    ta, tt = _tags_fitxer(path)
    na, nt = art_tit_de_nom(nom_original.replace("\\", "/"))
    for a, t in ((neteja(ta), neteja(tt)), (neteja(na), neteja(nt))):
        if t and remix_de(t, tit) and es_de_la_canco(t, art + " " + t, art, tit):
            de = parts_titol(t, a)[1]
            if de and not set(pla(de).split()) <= set(pla("%s %s" % (art, tit)).split()):
                return art or principal, "%s (%s Remix)" % (parts_titol(tit, art)[0], de)
    qui = remix_de(nom_original, tit) or ()
    paraules = [w for w in re.split(r'[^\w&+.]+', neteja(nom_original)) if pla(w) in qui and pla(w) != "remix"]
    return art or principal, "%s (%s)" % (parts_titol(tit, art)[0],
                                  " ".join(list(dict.fromkeys(paraules)) + ["Remix"]))


def _canvia_remix(f, g, desti):
    """Has demanat un altre remix en lloc d'un que tens: el d'abans, a la paperera, i no es torna a baixar ni a oferir."""
    from . import llistes
    from .classifica import posa_al_dia
    from .remixos import clau_remix
    vell = g["objectiu"].get("canvia") or ""
    if not os.path.isfile(vell) or os.path.normcase(vell) == os.path.normcase(desti):
        return False
    art, tit = biblioteca.art_tit(vell)
    qui = remix_de(tit) or remix_de(os.path.basename(vell))
    llistes.elimina(vell)
    with config.canvia_json(_ruta_vistes(), {}) as d:
        ja = d.setdefault(g["grup"], [])
        ja += [k for k in (nom_net(vell), clau_remix(qui, vell) if qui else "") if k and k not in ja]
    f.say("   %s  -> paperera (era el que canviaves)" % os.path.basename(vell))
    posa_al_dia(f, [vell])
    return True


def tria(f, path, conserva=False):
    """Aquesta es la bona: al seu lloc amb les etiquetes que toquen; les altres del grup, fora.
       conserva: si era un altre remix en lloc d'un que tens, et quedes tots dos."""
    from .baixar import Baixada
    cfg = config.carrega()
    grups = {o["path"]: g for g in per_triar() for o in g["opcions"]}
    g = grups.get(path)
    if g is None:
        raise RuntimeError("Aquesta opcio ja no hi es (potser ja l'havies triada o descartada).")
    f.parcial = {"fets": []}
    if g["tipus"] == "millor":
        return _substitueix(f, g, path)
    b = Baixada(f, cfg)
    if g["tipus"] == "remix":
        op = next(o for o in g["opcions"] if o["path"] == path)
        ra, rt = nom_remix(path, op.get("nom_original") or path, g["objectiu"])
        t = {"artists": [ra], "title": rt, "year": "", "cover": op.get("cover") or "", "dur": _durada(path), "_nom_original": op.get("nom_original")}
        desti = b.a_nou(path, t, b.k["remixos"], remix=True, khz=op.get("khz"))
        if desti:
            biblioteca.desa_remix_de(desti, clau_canco(g["objectiu"].get("artista", ""), g["objectiu"].get("titol", "")))
    else:
        t = dict(g["objectiu"], _nom_original=next((o.get("nom_original") for o in g["opcions"] if o["path"] == path), None))
        b.a_nou(path, t, khz=next((o.get("khz") for o in g["opcions"] if o["path"] == path), None))
        desti = t.get("_path")
    altres = [o["path"] for o in g["opcions"] if o["path"] != path]
    _recorda_vistes([path])
    descarta(altres)
    _treu([path])
    biblioteca.desa_cau()
    ja = False
    if not desti and t.get("_ja_hi_era") and os.path.isfile(t["_ja_hi_era"]):
        # report de l'usuari: sortia com a error. Ja la tens a 1 Noves (igual o millor):
        # la triada sobra i les opcions ja s'han esborrat
        desti, ja = t["_ja_hi_era"], True
        f.say("   Ja la tenies, igual o millor: %s (aquesta l'he esborrada)" % os.path.basename(desti))
    if not desti:
        motiu = "; ".join(r["motiu"] for r in b.rebutjats) or "no se per que"
        raise RuntimeError("No l'he pogut posar al seu lloc: %s" % motiu)
    if not ja:
        f.say("   %s" % os.path.basename(desti))
    o = next((o for o in g["opcions"] if o["path"] == path), {})
    fet = {"path": desti, "nom": os.path.basename(desti), "khz": o.get("khz"), "grup": g["grup"], "ja_hi_era": ja}
    if g["tipus"] == "remix" and g["objectiu"].get("canvia") and not conserva:
        fet["de"], fet["canviat"] = g["objectiu"]["canvia"], _canvia_remix(f, g, desti)
    if g["tipus"] != "remix":
        fet.update({k: v for k, v in g["objectiu"].items() if k in ("title", "artists", "cover", "cover_petita", "clau", "dur", "id")})
    return {"fets": [fet], "descartades": len(altres)}


def _substitueix(f, g, path):
    """Tornar a buscar: l'opcio triada va al lloc de la teva (mateix nom i les teves
       etiquetes); la teva, a la paperera de Windows; les altres opcions, fora."""
    from . import etiquetes
    orig = g["objectiu"].get("path", "")
    o = next((o for o in g["opcions"] if o["path"] == path), {})
    if not os.path.isfile(orig):
        raise RuntimeError("La teva canco ja no hi es (%s): potser l'has moguda." % os.path.basename(orig))
    from .noms import llarga_nova
    llarga = llarga_nova(path, orig, o.get("nom_original") or "")
    try:
        etiquetes.copia_etiquetes(orig, path)
        etiquetes.marca_llarga(path, llarga)          # la nova pot ser una altra versio
    except Exception as e:
        f.say("   (no he pogut copiar totes les etiquetes: %s)" % e)
    desti = os.path.splitext(orig)[0] + os.path.splitext(path)[1].lower()
    sid = biblioteca.sid_de(orig)
    posa_al_lloc(path, desti, vell=orig)
    biblioteca.oblida(orig)
    biblioteca.oblida(desti, so_nou=True)
    biblioteca.segueix(orig, desti)
    biblioteca.desa_sid(desti, sid)              # segueix sent la mateixa canco d'Spotify
    if o.get("khz") is not None:
        biblioteca.desa_khz(desti, o["khz"])
    altres = [x["path"] for x in g["opcions"] if x["path"] != path]
    descarta(altres)
    _treu([path])
    biblioteca.desa_cau()
    f.say("   %s  (la vella, a la paperera)" % os.path.basename(desti))
    fet = {"path": desti, "nom": os.path.basename(desti), "khz": o.get("khz"), "grup": g["grup"],
           "de": orig, "substituida": True}
    return {"fets": [fet], "descartades": len(altres)}
