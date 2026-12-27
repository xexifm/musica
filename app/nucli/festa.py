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
"""
import os
import re
import shutil
import time

from . import biblioteca, config, dades, etiquetes
from .baixar import Baixada, _genere_original, _lot, _semblanca, consulta_csv, consulta_simple, revisa_versio
from .feines import escriu_report
from .soulseek import SenseSoulseek, Sockseek
from .spotify import Spotify
from .text import clau_canco, netexja, sa, unic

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
        desti = unic(os.path.join(e["carpeta"], netexja(_nom(p)) + ".mp3"))
        orig = _genere_original(fitxer)
        shutil.move(fitxer, desti)
        try:
            etiquetes.escriu_nova(desti, ", ".join(p["artists"]), p["title"], p.get("year"),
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
        from . import sistema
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
        try:
            from . import organitza
            organitza.exporta_rekordbox(self.f)
        except Exception as ex:      # noqa: BLE001
            self.f.say("   !! No he pogut actualitzar el rekordbox.xml: %s" % ex)

    def progres(self):
        n = _comptes(self.e)
        self.f.progres(n[LLESTA] + n[JA], n["total"], "Baixant peticions" if n[BAIXANT] else "Mirant la llista")


def _nom(p):
    return "%s - %s" % (", ".join(p["artists"]), p["title"])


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
                fi = time.time() + (60 if e["avis_ss"] else t.interval)      # sense Soulseek, deixo passar una estona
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
