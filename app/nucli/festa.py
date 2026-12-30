# -*- coding: utf-8 -*-
"""
Mode festa: una llista d'Spotify compartida on la gent hi afegeix cancons
durant la sessio, i el programa les baixa soles i les posa al rekordbox.xml.

  - Cada 'interval' segons es llegeix la llista (tambe mentre es baixa). Cada
    canco nova es una "peticio"; si la treuen de la llista, ja no es baixa.
  - Si ja la tens a la col.leccio (o a 1 Noves), no es baixa: nomes surt a la
    llista de la festa del rekordbox.xml, apuntant al teu fitxer.
  - Si no, es busca a Soulseek, unes quantes alhora (prefereix 320, accepta des
    de 'kbps_minim', SENSE mirar els kHz: a la festa mana la rapidesa; pero si que
    es mira que sigui la canco demanada, i no un karaoke o un remix) i va a
        2 Musica\\Festa\\AAAA-MM-DD\\Artista - Titol.mp3
    amb titol, artista, any, caratula i el genere 'Automatic' (configurable),
    perque al rekordbox una llista intel.ligent (Genere = Automatic) les reculli.
  - Les que no surten es tornen a buscar de seguida amb un nom mes simple i, si
    tampoc, cada 5 minuts (fins a 'reintents' cops).

L'estat es desa a %LOCALAPPDATA%\\Musica\\festa.json: si tanques i tornes a
obrir el programa (encara que hagi passat la mitjanit), la festa continua on era.

Despres de la festa (passa): les que triis passen a 1 Noves, com qualsevol altra
de nova. Les que no tenen prou qualitat es tornen a buscar com una baixada normal.
"""
import os
import re
import shutil
import time

from . import biblioteca, config, dades, etiquetes, noms, sistema
from .baixar import (Baixada, _genere_original, _lot, _semblanca, baixar, consulta_csv, consulta_simple,
                     mou_amb_paciencia, revisa_versio)
from .comu import _bitrate, _durada, _espectre, _spotify_si_pot, mesura_khz
from .feines import escriu_report
from .soulseek import SenseSoulseek, Sockseek
from .spotify import Spotify
from .text import artista_canco, clau_canco, sa, unic

PENDENT, BAIXANT, LLESTA, JA, NO_TROBADA, TRETA = "pendent", "baixant", "llesta", "ja_la_tens", "no_trobada", "treta"
ESPERA_REINTENT = 300          # segons entre intents d'una que no surt
CONTINUA = 12 * 3600           # una festa aturada fa menys d'aixo es pot continuar (tambe passada la mitjanit)
LOT = 10                       # peticions que es baixen alhora
SILENCI_FESTA = 150            # s sense novetats del sockseek (l'espera normal del limit de cerques es de 140)
ENTRE_XML = 15                 # s: el rekordbox.xml no es reescriu mes sovint
LENTA = 90                     # s sense que arribi res: si hi ha peticions noves esperant, no s'espera mes
_CONTRASENYA = re.compile(r'invalidpass|login failed|wrong password|kicked', re.I)
_ordres = []                   # el que demanes des de la finestra mentre corre: (clau, que)
_corre = [False]


def ruta_estat():
    return config.ruta_dades("festa.json")


def estat():
    """L'estat de la festa (el que ensenya la finestra). None si no n'hi ha cap."""
    return config.llegeix_json(ruta_estat(), None)


def _desa(e):
    e["actualitzat"] = time.time()
    config.escriu_json(ruta_estat(), e)


def reanomena_prefix(de, a):
    """La col.leccio ha canviat de lloc: les rutes de festa.json la segueixen."""
    e = estat()
    if not e:
        return
    canvia = lambda p: (a + p[len(de):]) if p and os.path.normcase(p).startswith(os.path.normcase(de)) else p   # noqa: E731
    e["carpeta"] = canvia(e.get("carpeta", ""))
    for pet in (e.get("peticions") or {}).values():
        if pet.get("path"):
            pet["path"] = canvia(pet["path"])
    config.escriu_json(ruta_estat(), e)


def carpeta_festa(cfg, data):
    k = config.carpetes(cfg)
    return os.path.join(k["coleccio"], cfg["festa"].get("subcarpeta") or "Festa", data)


def pot_continuar(e, llista=None):
    """Si aquesta festa es pot continuar: te peticions, es de la mateixa llista i es recent. Abans anava
       per la data: si obries el programa passada la mitjanit, en comencava una de nova i buida."""
    return bool(e and (e.get("peticions") or llista) and (llista is None or e.get("llista") == llista)
                and time.time() - (e.get("actualitzat") or e.get("inici") or 0) < CONTINUA)


def nova_o_continua(cfg, llista_id, nom_llista, nova=False):
    """La festa que ja anava amb aquesta llista (la continua) o una de nova."""
    avui = time.strftime("%Y-%m-%d")
    e = estat()
    if not nova and pot_continuar(e, llista_id):
        e["nom"] = nom_llista or e.get("nom")
        return e
    data = avui
    if e and e.get("data", "").startswith(avui) and e.get("peticions"):
        data = "%s %s" % (avui, time.strftime("%Hh%M"))      # segona festa del mateix dia
    return {"data": data, "llista": llista_id, "nom": nom_llista, "inici": time.time(),
            "carpeta": carpeta_festa(cfg, data), "peticions": {}, "ordre": []}


def _ordre(e, clau, que):
    if que.startswith("ara:"):              # clau = la ruta d'abans: el fitxer ha passat a 1 Noves
        seves = [p for p in e["peticions"].values() if p.get("path") == clau]
        for p in seves:
            p.update(path=que[4:], passada=True)
        return bool(seves)
    p = e["peticions"].get(clau)
    if not p:
        return False
    if que == "torna" and p["estat"] in (NO_TROBADA, TRETA):
        p.update(estat=PENDENT, intents=0, motiu="", teva=False)
    elif que == "treu" and p["estat"] in (PENDENT, NO_TROBADA):
        p.update(estat=TRETA, teva=True)
    else:
        return False
    return True


def ordena(clau, que):
    """Des de la finestra: "torna" a buscar una peticio, o "treu"-la (no la vols)."""
    if _corre[0]:
        _ordres.append((clau, que))         # l'estat el te la feina: ho fa ella (si no, ho trepitjaria)
        return True
    e = estat()
    if not e or not _ordre(e, clau, que):
        return False
    config.escriu_json(ruta_estat(), e)
    return True


def paths_festa(e=None):
    """Els fitxers de la festa (baixats i els que ja tenies), per al rekordbox.xml."""
    e = e or estat()
    if not e:
        return None, []
    out = []
    for clau in e.get("ordre", []):
        p = e["peticions"].get(clau, {})
        if p.get("estat") in (LLESTA, JA) and p.get("path") and os.path.isfile(p["path"]):
            out.append(p["path"])
    return "Festa %s" % e.get("data", ""), out


class _BaixadaFesta(Baixada):
    """Com una baixada normal, pero les cancons van a la carpeta de la festa i no es miren els kHz."""

    def __init__(self, f, cfg, festa_):
        super().__init__(f, cfg)
        self.esp, self.festa = None, festa_
        self.min_br = festa_.minim
        self.viu = False           # el minim de la festa es un altre

    def processa(self, fitxer, pendents, final=True, simple=False):
        nom = os.path.basename(fitxer).lower()
        t = self.mapa.get(nom)
        if t is None or t.get("_ok"):
            t = self.coincideix(fitxer, pendents) or t
        if t is None and not final:
            return False
        if t is None or t.get("_ok"):
            return self.rebutja(fitxer, "no se a quina peticio correspon")
        motiu, avis = revisa_versio(fitxer, t, self.rutes.get(nom, ""))
        if not motiu and t["_simple"] and _semblanca(fitxer, t) != "alta":
            motiu = "no es clar que sigui aquesta canco"
        if motiu:
            t["_motiu"] = motiu
            return self.rebutja(fitxer, motiu, t)
        t["_ok"] = self.festa.llesta(t, fitxer, avis, self.rutes.get(nom, ""))
        return None


class _Festa:
    """Una festa en marxa: la llista, les peticions i el que falta baixar."""

    def __init__(self, f, cfg, e, sp, ss):
        fc = cfg["festa"]
        self.f, self.cfg, self.e, self.sp, self.ss = f, cfg, e, sp, ss
        self.interval = max(15, int(fc.get("interval") or 30))
        self.minim = int(fc.get("kbps_minim") or 192)
        self.genere = (fc.get("genere") or "").strip()
        self.max_intents = max(1, int(fc.get("reintents") or 3))
        self.mirada = self.exportat = 0.0
        self.canvis = False                 # hi ha cancons que encara no son al rekordbox.xml
        self.ultima = time.time()           # quan ha arribat l'ultima (o ha comencat el lot)

    def avisa(self, text, quin="avis"):
        """El que no va (es veu a la pantalla). Al registre, nomes quan canvia."""
        if text and text != self.e.get(quin):
            self.f.say("   [!] " + text)
        if text != self.e.get(quin, ""):
            self.e[quin] = text
            _desa(self.e)

    # --- la llista ---------------------------------------------------------------
    def mira(self):
        """Llegeix la llista: apunta les noves i treu les que ja no hi son."""
        e, f = self.e, self.f
        self.mirada = time.time()
        try:
            tr, avis = self.sp.cancons_llista(e["llista"])
        except Exception as ex:      # noqa: BLE001 - la festa no s'atura mai per aixo
            return self.avisa("No puc llegir la llista d'Spotify ara (%s). Ho torno a provar cada %d s." % (ex, self.interval))
        self.avisa(("Spotify nomes m'ensenya part de la llista (%s): les noves poden no sortir." % avis) if avis else "")
        per_id = {p["id"]: c for c, p in e["peticions"].items() if p.get("id")}
        ara, noves = set(), []
        for t in tr:
            clau = clau_canco(t["artists"], t["title"])
            c = clau if clau in e["peticions"] else per_id.get(t.get("id"), clau)
            if c not in e["peticions"] and c not in ara:
                noves.append((c, t))
            ara.add(c)
        idx = biblioteca.index_actual(None) if noves else None
        per_sid = {it["sid"]: it["path"] for it in idx.items if it.get("sid")} if idx else {}
        for clau, t in noves:
            p = {"title": t["title"], "artists": t["artists"], "year": t.get("year", ""), "cover": t.get("cover", ""),
                 "cover_petita": t.get("cover_petita") or t.get("cover", ""), "id": t.get("id", ""), "album": t.get("album", ""),
                 "dur": t.get("dur", 0), "estat": PENDENT, "intents": 0, "quan": time.time(), "path": ""}
            ja, mateixa = per_sid.get(t.get("id")), True
            if not ja:
                ja, mateixa = idx.busca(t["artists"], t["title"])
            if ja and mateixa:             # si demanen el remix i tens l'original, es baixa
                p["estat"], p["path"] = JA, ja
                self.canvis = True
            f.say("   %s  %s: %s" % ("==" if p["path"] else "++", "Ja la tens" if p["path"] else "Nova peticio", _nom(p)))
            e["peticions"][clau] = p
            e["ordre"].append(clau)
        for c, p in e["peticions"].items():
            if p["estat"] in (PENDENT, NO_TROBADA) and c not in ara and not avis:
                p["estat"] = TRETA
                f.say("   --  L'han tret de la llista: %s" % _nom(p))
            elif p["estat"] == TRETA and c in ara and not p.get("teva"):
                p.update(estat=PENDENT, intents=0)
        _desa(e)
        return None

    # --- baixar ------------------------------------------------------------------
    def _toca(self, p):
        if p["estat"] == PENDENT:
            return True
        if p["estat"] != NO_TROBADA or p["intents"] >= self.max_intents:
            return False
        # el segon intent, de seguida si es pot buscar d'una altra manera; els altres, al cap d'una estona
        altra = p["intents"] == 1 and (p.get("bandejats") or tuple(map(sa, consulta_csv(p))) != tuple(map(sa, consulta_simple(p))))
        return bool(altra) or time.time() - p.get("ultim", 0) > ESPERA_REINTENT

    def baixa(self, tmp):
        """Un lot amb les que toquen. Mentre baixa, segueix mirant la llista."""
        e, f = self.e, self.f
        claus = [c for c in e["ordre"] if self._toca(e["peticions"][c])]
        claus = sorted(claus, key=lambda c: e["peticions"][c]["estat"] != PENDENT)[:LOT]
        if not claus:
            return False
        b = _BaixadaFesta(f, self.cfg, self)
        lot = []
        for c in claus:
            p = e["peticions"][c]
            p["estat"], p["intents"], p["ultim"] = BAIXANT, p["intents"] + 1, time.time()
            simple = p["intents"] % 2 == 0
            ca, ct = consulta_simple(p) if simple else consulta_csv(p)
            lot.append(dict(p, clau=c, _ca=ca, _ct=ct, _simple=simple, _bandejats=list(p.get("bandejats") or [])))
        _desa(e)
        f.say("")
        f.say("== Baixant %d peticions ==" % len(lot))
        self.ultima = time.time()
        problema = ""
        try:
            codi, sortida = _lot(f, b, self.ss, lot, tmp, len(e["peticions"]), quiet=SILENCI_FESTA, cada=self.mentre,
                                 bandejats={u for t in lot for u in t["_bandejats"]})
            m = _CONTRASENYA.search(sortida or "") if codi not in (0, None) and not any(t.get("_ok") for t in lot) else None
            if m:
                problema = ("El Soulseek no em deixa entrar (%s): repassa l'usuari i la contrasenya a Configuracio, i que "
                            "no hi hagi cap altre programa connectat amb el mateix usuari." % m.group(0))
        except SenseSoulseek as ex:
            problema = str(ex)
        finally:
            for t in lot:
                p = e["peticions"][t["clau"]]
                p["bandejats"] = sorted(set(t["_bandejats"]))
                if p["estat"] == BAIXANT:
                    if problema or f.aturant:      # no es culpa de la canco: no gasta cap intent
                        p["estat"], p["intents"] = PENDENT, p["intents"] - 1
                    else:
                        p["estat"], p["motiu"] = NO_TROBADA, t.get("_motiu") or ""
                        f.say("   ..  No surt (intent %d de %d): %s%s" % (p["intents"], self.max_intents, _nom(p),
                                                                         "  (%s)" % p["motiu"] if p["motiu"] else ""))
            _desa(e)
        self.avisa(problema, "avis_ss")
        return not problema

    def mentre(self):
        """Cada 2 s mentre baixa un lot: ordres, la llista, el rekordbox.xml i no quedar-se encallat."""
        self.ordres()
        if time.time() - self.mirada >= self.interval:
            self.mira()
        self.exporta()
        self.progres()
        if (time.time() - self.ultima > LENTA
                and any(p["estat"] == PENDENT for p in self.e["peticions"].values())):
            self.f.say("   ..  Les que falten van molt lentes: passo a les peticions noves i despres hi torno.")
            self.ultima = time.time()
            self.ss.talla()

    def llesta(self, t, fitxer, avis, ruta):
        """Una peticio que ja es baixada i es la canco: al seu lloc, amb les etiquetes."""
        e, f, p = self.e, self.f, self.e["peticions"][t["clau"]]
        os.makedirs(e["carpeta"], exist_ok=True)
        artista = artista_canco(", ".join(p["artists"]), p["title"])
        desti, titol, hi_es = noms.on_va(e["carpeta"], artista, p["title"], dur=_durada(fitxer))
        desti = unic(desti) if hi_es else desti
        orig = _genere_original(fitxer)
        shutil.move(fitxer, desti)
        try:
            etiquetes.escriu_nova(desti, artista, titol, p.get("year"),
                                  dades.baixa_caratula(p.get("cover") or ""))
            if self.genere:
                etiquetes.escriu_camps(desti, {"genere": self.genere})
        except Exception as ex:      # noqa: BLE001 - la canco hi es igualment
            f.say("   !! %s: %s" % (os.path.basename(desti), ex))
        biblioteca.desa_sid(desti, p.get("id"))
        biblioteca.desa_origen(desti, orig, ruta)
        p.update(estat=LLESTA, path=desti, llesta=time.time(), avis=avis, motiu="")
        self.canvis, self.ultima = True, time.time()
        f.say("   OK  %s%s" % (os.path.basename(desti), "  (%s)" % avis if avis else ""))
        _desa(e)
        if not sistema.finestra_al_davant():
            sistema.notifica_fons("Ja tens: " + p["title"], ", ".join(p["artists"]) + "  (Festa)")
        return True

    # --- la resta ----------------------------------------------------------------
    def ordres(self):
        fetes = False
        while _ordres:
            fetes = _ordre(self.e, *_ordres.pop(0)) or fetes
        if fetes:
            _desa(self.e)
        return fetes

    def exporta(self, ja=False):
        """Les noves, al rekordbox.xml (abans s'esperava que acabessin totes)."""
        if not self.canvis or (not ja and time.time() - self.exportat < ENTRE_XML):
            return
        self.canvis, self.exportat = False, time.time()
        _posa_al_rekordbox(self.f)

    def progres(self):
        n = _comptes(self.e)
        self.f.progres(n[LLESTA] + n[JA], n["total"], "Baixant peticions" if n[BAIXANT] else "Mirant la llista")


def _nom(p):
    return "%s - %s" % (", ".join(p["artists"]), p["title"])


# ---------------------------------------------------------------------------
#  DESPRES DE LA FESTA: PASSAR-LES A LA COL.LECCIO
# ---------------------------------------------------------------------------
def _arrel_festes(cfg, k):
    return os.path.join(k["coleccio"], cfg["festa"].get("subcarpeta") or "Festa") if k["coleccio"] else ""


def _a_les_festes(p, arrel):
    return bool(arrel) and os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(os.path.abspath(arrel)) + os.sep)


def _index_sense_festes(k, arrel):
    """El que tens de debo: una copia de la festa (sense control de qualitat) no compta."""
    return biblioteca.Index([(p, e) for p, e in biblioteca.escaneja([k["coleccio"], k["noves"]], None)
                             if not _a_les_festes(p, arrel)])


def per_passar(f=None):
    """Les cancons que encara son a les carpetes de les festes (totes, no nomes l'ultima)."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    arrel = _arrel_festes(cfg, k)
    out = []
    if os.path.isdir(arrel):
        idx = _index_sense_festes(k, arrel)
        for p in biblioteca.fitxers_audio(arrel, nomes_mp3=True):
            e = biblioteca.info(p) or {}
            art, tit = biblioteca.art_tit(p)
            ja, mateixa = idx.busca(art, tit)
            out.append({"path": p, "artista": art, "titol": tit, "br": _bitrate(p), "khz": biblioteca.khz_de(p),
                        "festa": os.path.relpath(p, arrel).split(os.sep)[0], "sid": e.get("sid") or "",
                        "tens": ja if ja and mateixa else ""})
        out.sort(key=lambda x: (sa(x["artista"]), sa(x["titol"])))
        out.sort(key=lambda x: x["festa"], reverse=True)
    return {"cancons": out, "minim": float(cfg["qualitat"]["khz_minim"]), "kbps": int(cfg["qualitat"]["kbps_minim"])}


def _canvia_path(vell, nou):
    """La peticio segueix el fitxer (si no, l'ultima festa sortiria sense les que ja has passat)."""
    if _corre[0]:
        _ordres.append((vell, "ara:" + nou))
        return
    e = estat()
    if e and _ordre(e, vell, "ara:" + nou):
        config.escriu_json(ruta_estat(), e)


def _genere_auto(cfg):
    return (cfg["festa"].get("genere") or "").strip().lower()


def _carpeta_fora(p):
    try:
        os.rmdir(os.path.dirname(p))          # nomes si ha quedat buida
    except OSError:
        pass


def rellevada(f, vella, nova):
    """Ja tens la versio bona d'una de la festa (baixar.a_nou): hereta el genere i l'energia que hi haguessis
       posat tu (no l'"Automatic") i la de la festa va a la paperera."""
    cfg = config.carrega()
    e = biblioteca.info(vella) or {}
    g = (e.get("g") or "").strip()
    teu = {"energia": e.get("al") or "", "genere": g if g.lower() != _genere_auto(cfg) else ""}
    teu = {x: v for x, v in teu.items() if v}
    try:
        if teu:
            etiquetes.escriu_camps(nova, teu)
            biblioteca.oblida(nova)
            if "genere" in teu and biblioteca.genere_teu(e):
                biblioteca.desa_genere_teu(nova, g)
        sistema.a_la_paperera(vella)
    except Exception as ex:      # noqa: BLE001 - la bona ja hi es: com a molt, en queden dues
        f.say("   !! La de la festa s'ha quedat on era (%s): %s" % (os.path.basename(vella), ex))
        return
    biblioteca.oblida(vella)
    biblioteca.segueix(vella, nova)
    _canvia_path(vella, nova)
    _carpeta_fora(vella)


def _passa_bona(f, cfg, p, noves):
    """Una que ja te prou qualitat: a 1 Noves tal com es, sense el genere "Automatic" i amb l'any de la canco
       (a la festa, per anar de pressa, es queda el de l'album). None si alla ja n'hi ha una amb aquell nom."""
    desti = os.path.join(noves, os.path.basename(p))
    if os.path.exists(desti):
        return None
    e = dict(biblioteca.info(p) or {})
    art, tit = biblioteca.art_tit(p)
    os.makedirs(noves, exist_ok=True)
    mou_amb_paciencia(p, desti)
    biblioteca.mou_fitxer(p, desti)
    camps = {}
    if (e.get("g") or "").strip() and e["g"].strip().lower() == _genere_auto(cfg):
        camps["genere"] = ""
    any_ = dades.any_de_debo(art, tit, e["y"], _durada(desti)) if e.get("y") else ""
    if any_ and any_ != e["y"]:
        camps["any"] = any_
    if camps:
        try:
            etiquetes.escriu_camps(desti, camps)
            biblioteca.oblida(desti)
        except Exception as ex:      # noqa: BLE001 - ja es al seu lloc
            f.say("   !! %s: %s" % (os.path.basename(desti), ex))
    _canvia_path(p, desti)
    _carpeta_fora(p)
    return desti


def _track_de(p, peticions, sp):
    """La canco d'Spotify d'un fitxer de la festa, per tornar-la a buscar."""
    t = next((dict(x) for x in peticions if x.get("path") == p), None)
    sid = biblioteca.sid_de(p)
    if t is None and sid and sp is not None:          # d'una festa d'abans
        try:
            t = sp.canco(sid)
        except Exception:      # noqa: BLE001 - amb les etiquetes tambe es pot
            t = None
    if t is None:
        art, tit = biblioteca.art_tit(p)
        t = {"id": sid, "title": tit, "artists": [a.strip() for a in art.split(", ") if a.strip()] or [art],
             "year": (biblioteca.info(p) or {}).get("y", ""), "dur": _durada(p)}
    t = {x: t.get(x) for x in ("id", "title", "artists", "album", "year", "cover", "cover_petita", "dur")}
    return dict(t, clau=clau_canco(t["artists"], t["title"]), llista="Festa", festa=p)


def passa(f, paths):
    """Les de la festa que et vols quedar, a 1 Noves. A la festa mana la rapidesa (des de 192 kbps i sense mirar
       els kHz), i despres constaven com a tingudes: la versio bona no es baixava mai."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    arrel, esp = _arrel_festes(cfg, k), _espectre()
    if esp is None:
        raise RuntimeError("Per mirar la qualitat cal ffmpeg i numpy. Torna a obrir el programa amb Musica.bat "
                           "perque els instal.li.")
    min_br, min_khz = int(cfg["qualitat"]["kbps_minim"]), float(cfg["qualitat"]["khz_minim"])
    paths = [p for p in paths if os.path.isfile(p) and _a_les_festes(p, arrel)]
    passades, ja_hi_son, buscar = [], [], []
    res = {"passades": passades, "ja_hi_son": ja_hi_son, "fets": [], "per_triar": [], "rebutjats": [], "gates": [],
           "demanades": []}
    f.parcial = res
    f.say("== Passant %d cancons de la festa a %s ==" % (len(paths), config.NOMS["noves"]))
    f.say("   Les que tenen prou qualitat (%d kbps i %g kHz) hi van tal com son; les altres les torno a buscar." % (
        min_br, min_khz))
    idx = _index_sense_festes(k, arrel)
    mirar = []
    for p in paths:
        ja, mateixa = idx.busca(*biblioteca.art_tit(p))
        if ja and mateixa:
            ja_hi_son.append({"nom": os.path.basename(p), "path": ja})
            f.say("   ==  %s: ja la tens fora de la festa (%s)" % (os.path.basename(p), ja))
        elif 0 < (_bitrate(p) or 0) < min_br - 5:
            buscar.append(p)                          # no cal ni escoltar-la
        else:
            mirar.append(p)
    khz = {p: biblioteca.khz_de(p) for p in mirar}
    khz.update(mesura_khz(f, [p for p in mirar if khz[p] is None], esp))
    # (si no es pot mesurar pero sona be, es dona per bona: com a espectre.es_bona)
    bona = {p: khz[p] >= min_khz if khz[p] is not None else not esp.trencada(p) for p in mirar}
    f.comprova()
    for i, p in enumerate(mirar, 1):
        f.comprova()
        f.progres(i - 1, len(mirar), "Passant: " + os.path.basename(p))
        desti = _passa_bona(f, cfg, p, k["noves"]) if bona[p] else None
        if desti:
            art, tit = biblioteca.art_tit(desti)
            passades.append({"path": desti, "nom": os.path.basename(desti), "artista": art, "titol": tit, "khz": khz[p]})
            f.say("   OK  %s%s" % (os.path.basename(desti), "  (%.1f kHz)" % khz[p] if khz[p] else ""))
        elif bona[p]:
            ja_hi_son.append({"nom": os.path.basename(p), "path": os.path.join(k["noves"], os.path.basename(p))})
            f.say("   ==  %s: a %s ja n'hi ha una amb aquest nom" % (os.path.basename(p), config.NOMS["noves"]))
        else:
            buscar.append(p)
    biblioteca.desa_cau()
    seccions = [("PASSADES A %s  (ja tenien prou qualitat)" % config.NOMS["noves"].upper(), "", ["   " + x["nom"] for x in passades]),
                ("JA LES TENIES FORA DE LA FESTA  (no les he tocat)", "", ["   " + x["nom"] for x in ja_hi_son] or None)]
    if passades:
        _posa_al_rekordbox(f)                # ja: si despres la cerca falla, que no hi quedin rutes velles
    if buscar:
        sp = _spotify_si_pot(f, cfg)
        peticions = list(((estat() or {}).get("peticions") or {}).values())
        f.say("")
        f.say("   %d no arriben a la qualitat minima: en busco una de bona. La de la festa es queda fins que la tingui." % len(buscar))
        tracks = [_track_de(p, peticions, sp) for p in buscar]
        r = baixar(f, tracks, {"mes": {"passades": passades, "ja_hi_son": ja_hi_son}, "seccions": seccions})
        res = dict(r, passades=passades, ja_hi_son=ja_hi_son)
    else:
        escriu_report(f, "Passar les de la festa", [("Passades", len(passades)), ("Ja les tenies", len(ja_hi_son))], seccions)
    if passades and not res["fets"]:
        from . import noves                  # (si se n'ha baixat alguna, ja ho ha fet baixar)
        noves.precalcula(f)
    if res["fets"]:
        _posa_al_rekordbox(f)
    return res


def _posa_al_rekordbox(f):
    try:
        from . import organitza
        organitza.exporta_rekordbox(f)
    except Exception as ex:      # noqa: BLE001 - les cancons ja son al seu lloc
        f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % ex)


def festa(f, llista, nom="", nova=False):
    """El bucle de la festa. Corre fins que l'atures."""
    cfg = config.carrega()
    k = config.carpetes(cfg)
    if not k["coleccio"]:
        raise RuntimeError("Encara no has triat la carpeta de la teva musica (Configuracio > Carpetes).")
    if not llista:
        raise RuntimeError("Tria la llista d'Spotify de la festa.")
    sp = Spotify(f, cfg)
    if sp.te_credencials():
        sp.connecta()
    e = nova_o_continua(cfg, llista, nom, nova)
    os.makedirs(e["carpeta"], exist_ok=True)
    config.actualitza({"festa": {"llista": llista}})
    tmp = os.path.join(k["noves"] or e["carpeta"], "_tmp_festa")
    os.makedirs(tmp, exist_ok=True)
    del _ordres[:]
    e["en_marxa"], e["avis"], e["avis_ss"], _corre[0] = True, "", "", True
    try:
        with Sockseek(f, cfg) as ss:
            t = _Festa(f, cfg, e, sp, ss)
            ss.min_bitrate, ss.extra = t.minim, ["--pref-min-bitrate", "320"]
            _desa(e)
            f.say("== Mode festa: %s ==" % (nom or llista))
            f.say("   Les noves van a %s (genere '%s'), des de %d kbps." % (e["carpeta"], t.genere, t.minim))
            f.say("   Miro la llista cada %d segons. Atura-ho quan acabi la festa." % t.interval)
            while not f.aturant:
                t.ordres()
                t.mira()
                t.exporta(ja=True)
                while not f.aturant and t.baixa(tmp):
                    t.exporta(ja=True)
                t.exporta(ja=True)
                t.progres()
                fi = time.time() + (300 if e["avis_ss"] else t.interval)      # sense Soulseek, deixo passar una estona
                e["propera"] = fi
                _desa(e)
                while time.time() < fi and not f.aturant and not t.ordres():
                    time.sleep(0.5)
                e.pop("propera", None)
    finally:
        e["en_marxa"], _corre[0] = False, False
        for x in ("propera", "avis", "avis_ss"):
            e.pop(x, None)
        for p in e["peticions"].values():
            if p.get("estat") == BAIXANT:
                p["estat"] = PENDENT
        _desa(e)
        shutil.rmtree(tmp, ignore_errors=True)
        biblioteca.desa_cau()
        n = _comptes(e)
        ps = lambda *estats: [p for p in e["peticions"].values() if p["estat"] in estats]      # noqa: E731
        escriu_report(f, "Mode festa %s" % e["data"],
                      [("Peticions", n["total"]), ("Baixades", n[LLESTA]), ("Ja les tenies", n[JA]),
                       ("No trobades", n[NO_TROBADA] + n[PENDENT]), ("Tretes", n[TRETA])],
                      [("BAIXADES  -> " + e["carpeta"], "",
                        ["   %s%s" % (_nom(p), "  (%s)" % p["avis"] if p.get("avis") else "") for p in ps(LLESTA)]),
                       ("NO TROBADES", "", ["   %s%s" % (_nom(p), "  (%s)" % p["motiu"] if p.get("motiu") else "")
                                            for p in ps(NO_TROBADA, PENDENT)]),
                       ("TRETES DE LA LLISTA", "", ["   " + _nom(p) for p in ps(TRETA)] or None)])
    return {"festa": e["data"], "comptes": _comptes(e)}


def _comptes(e):
    n = dict.fromkeys((PENDENT, BAIXANT, LLESTA, JA, NO_TROBADA, TRETA), 0)
    for p in e["peticions"].values():
        n[p["estat"]] = n.get(p["estat"], 0) + 1
    n["total"] = len(e["peticions"]) - n[TRETA]
    return n
