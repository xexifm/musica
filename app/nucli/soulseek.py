# -*- coding: utf-8 -*-
"""
Soulseek a traves de sockseek.exe (https://github.com/fiso64/sockseek).

Soulseek es la XARXA; sockseek es el PROGRAMA que s'hi connecta. Soulseek
nomes deixa una connexio per usuari.

La contrasenya no es desa mai en clar al costat del sockseek: per a cada
execucio s'escriu un .conf temporal a la carpeta de dades i s'esborra en
acabar.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time

from . import config, sistema
from .text import unic

_SOROLL = re.compile(
    r'unobserved task exception'
    r'|^\s*at\s'
    r'|^\s*--->'
    r'|^\s*---\s*end of'
    r'|^\s*(system|soulseek|sockseek|microsoft)\.',
    re.I)


def es_soroll(line):
    return bool(_SOROLL.search(line))


_RE_FONT = re.compile(r"(?:Downloading:[^\n]*?|succeeded) from '([^']+)'", re.I)


def usuari_font(sortida):
    """L'usuari de Soulseek d'on ha vingut l'ultima baixada (per bandejar-lo)."""
    trobats = _RE_FONT.findall(sortida or "")
    if not trobats:
        trobats = re.findall(r"downloading:[^\n]*?:\s*([^\s\\][^\\\n]*)\\", sortida or "", re.I)
    return trobats[-1].split("\\")[0].strip() if trobats else None


def fitxers_mp3(carpeta):
    out = []
    for dp, _dn, fn in os.walk(carpeta):
        for f in fn:
            if f.lower().endswith(".mp3"):
                out.append(os.path.join(dp, f))
    return out


def link_slsk(usuari, ruta):
    from urllib.parse import quote
    parts = ruta.replace("\\", "/").strip("/").split("/")
    return "slsk://%s/%s" % (quote(usuari, safe=""), "/".join(quote(p, safe="") for p in parts))


def parseja_tots(text):
    """La sortida de moltes cerques alhora: (quantes llistes JSON hi ha, tots els resultats junts)."""
    n, out = 0, []
    for linia in (text or "").splitlines():
        l = linia.strip()
        if l.startswith("[") and l.endswith("]"):
            try:
                json.loads(l)
            except Exception:
                continue
            n += 1
            out += parseja_resultats(l)
    if not n:
        out = parseja_resultats(text)
        n = 1 if out else 0
    return n, out


def _es_de_la_cerca(q, r):
    """Un resultat porta (gairebe) totes les paraules de la cerca al nom o a les carpetes."""
    ruta = _net(r.get("fitxer") or r.get("nom") or "")
    ps = [x for x in (_net(w) for w in q.split()) if x]
    return bool(ps) and sum(x in ruta for x in ps) >= 0.75 * len(ps)


def parseja_resultats(text):
    """Llegeix la sortida de '--print json-all' (sockseek 3.x i 4.x).
       Torna [{usuari, fitxer, nom, mida, bitrate, durada, velocitat, lliure, link}]."""
    dades = None
    for linia in reversed((text or "").splitlines()):
        l = linia.strip()
        if l.startswith("[") and l.endswith("]"):
            try:
                dades = json.loads(l)
                break
            except Exception:
                continue
    if dades is None:
        m = re.search(r'(\[\s*\{.*\}\s*\])', text or "", re.S)
        if m:
            try:
                dades = json.loads(m.group(1))
            except Exception:
                dades = None
    if not isinstance(dades, list):
        return []
    plans = []
    for d in dades:
        if not isinstance(d, dict):
            continue
        if isinstance(d.get("Results"), list):          # format de grups
            plans += d["Results"]
        else:
            plans.append(d)
    out = []
    for r in plans:
        u = r.get("User") or r.get("user") or {}
        f = r.get("File") or r.get("file") or {}
        nom_u = u.get("Username") or u.get("username") or ""
        ruta = f.get("Filename") or f.get("filename") or ""
        if not nom_u or not ruta:
            continue
        out.append({
            "usuari": nom_u, "fitxer": ruta,
            "nom": ruta.replace("\\", "/").split("/")[-1],
            "mida": f.get("Size") or f.get("size") or 0,
            "bitrate": f.get("Bitrate") or f.get("bitrate") or 0,
            "durada": f.get("Length") or f.get("length") or 0,
            "velocitat": round(float(u.get("UploadSpeed") or u.get("uploadSpeed") or 0), 2),
            "lliure": bool(u.get("HasFreeUploadSlot") or u.get("hasFreeUploadSlot")),
            "link": link_slsk(nom_u, ruta),
        })
    return out


TEMPS_INTENT = 180      # s: un intent de "provar una altra font" (abans 7 min)
TEMPS_CANCO = 420        # s: com a molt per canco, sumant tots els intents
# Report del 22/12: l'ultima canco del lot ("Overwhelmed with requests") no va acabar mai
# i el sockseek va estar 59 min sense dir res fins que l'usuari ho va aturar. Les esperes
# normals (limit de cerques de Soulseek) son de 2-3 min.
SILENCI_LOT = 8 * 60     # s sense cap linia del sockseek en un lot: encallat, el paro
SENSE_ARRIBAR = 90        # s: baixant fitxers concrets, si no en creix cap (son a la cua d'algu), prou
SILENCI_REINTENT = 4 * 60     # en els lots curts de despres (reintents, noms simples)

# Report del 27/12: el servidor no responia a l'entrada i el sockseek ho anava reintentant cada
# 8 s, sense fi. Com que sempre deia alguna cosa, el control de silenci no saltava. Un tall
# curt a mitja baixada es recupera sol: nomes es para si passa aquesta estona sense poder entrar.
SENSE_ENTRAR = 60        # s (si ja havia baixat alguna cosa; si no, SENSE_ENTRAR_INICI)
SENSE_ENTRAR_INICI = 15

# Report del 27/12 a la tarda: "Tornar a buscar" engegava un sockseek per a cada cerca i per a cada fitxer:
# 24 entrades a Soulseek en 2 min i mig, i el servidor va deixar de contestar (sembla que bloqueja qui
# entra i surt massa de pressa; un dels cops va durar menys de 2 h 25 min i un altre mes d'1 h 38 min). Ara: 1) les opcions es baixen totes en una sola connexio (baixa_links);
# 2) es porta el compte de les entrades (tambe si tanques i obres el programa): unes quantes de seguides i
# despres una cada tants segons; 3) si tot i aixi bloqueja, les feines llargues s'esperen i continuen soles.
# Mesurat als reports de l'usuari (13-27/12): bloqueig amb 56 i 69 entrades en 20 min i amb 27 en 3; cap amb 41 en
# 20 min o 13 en 2,5. Amb 5 de seguides i una cada 45 s en son 31 en 20 min.
ENTRADES_SEGUIDES = 5
ENTRADA_CADA = 45        # s
ESPERES_PORTA = (45 * 60, 60 * 60, 60 * 60)      # s entre intents mentre dura: cada cop mes, i UNA sola entrada per intent
MEMORIA_MUT = 12 * 3600  # s: durant quant es recorda que l'ultim cop no contestava
SERVIDORS = (("vps.slsknet.org", 2271), ("server.slsknet.org", 2242))
_DINS = re.compile(r'logged in|searching|downloading|succeeded', re.I)
_ENTRANT = re.compile(r'logging in as', re.I)
_NO_ENTRA = re.compile(r'failed to ensure soulseek connection|soulseek login failed', re.I)
_CONTRASENYA = re.compile(r'invalidpass|invalid (?:user(?:name)?|pass(?:word)?)|(?:login|server) (?:was )?rejected|'
                          r'rejected (?:the )?login|login failed: (?!.*tim(?:ed )?e?out)', re.I)
_TREBALLA = re.compile(r'searching|downloading|succeeded|logged in', re.I)


class SenseSoulseek(RuntimeError):
    """No s'ha pogut entrar a Soulseek (el servidor no respon): no te sentit provar la resta."""


class SenseResposta(SenseSoulseek):
    """El servidor no contesta quan es vol entrar (sembla un bloqueig temporal)."""


def _ruta_entrades():
    return config.ruta_dades("soulseek_entrades.json")


def torn_entrada(ara=None):
    """Segons que falten per poder tornar a entrar (0 = ja, i l'entrada queda apuntada)."""
    ara = time.time() if ara is None else ara
    with config.canvia_json(_ruta_entrades(), {}) as d:
        tat = float(d.get("tat") or 0)
        if tat > ara + 2 * ENTRADES_SEGUIDES * ENTRADA_CADA:      # han canviat l'hora de l'ordinador
            tat = ara
        espera = tat - ara - (ENTRADES_SEGUIDES - 1) * ENTRADA_CADA
        if espera > 0:
            return espera
        d["tat"] = max(tat, ara) + ENTRADA_CADA
    return 0


def mut_des(ara=None):
    """Des de quan no contesta Soulseek (0 si l'ultim cop hi vam poder entrar)."""
    ara = time.time() if ara is None else ara
    d = config.llegeix_json(_ruta_entrades(), {})
    return float(d.get("mut") or 0) if 0 <= ara - float(d.get("mut_ultim") or 0) < MEMORIA_MUT else 0


def _apunta_mut(mut):
    with config.canvia_json(_ruta_entrades(), {}) as d:
        ara = time.time()
        if mut:
            if not d.get("mut") or ara - float(d.get("mut_ultim") or 0) >= MEMORIA_MUT:
                d["mut"] = ara
            d["mut_ultim"] = ara
        else:
            d.pop("mut", None)
            d.pop("mut_ultim", None)


def servidor_hi_es():
    """Es pot arribar al servidor? (sense entrar-hi amb l'usuari: no compta com una entrada)"""
    return any(sistema.connecta(s, p) is not None for s, p in SERVIDORS)


def refusat(sortida):
    """L'error que toca si Soulseek no accepta l'usuari o la contrasenya (None si no es aixo). Abans la
       cerca, Remixos i Tornar a buscar deien "0 resultats"."""
    linia = next((l.strip() for l in (sortida or "").split("\n") if _CONTRASENYA.search(l)), "")
    if not linia or _TREBALLA.search(sortida or ""):
        return None
    return SenseSoulseek("Soulseek no accepta l'usuari o la contrasenya: revisa'ls a Configuració > Soulseek. Si el nom "
                         "ja el fa servir algú altre, inventa'n un de nou (el compte es crea en entrar). Ha dit: %s" % linia[:160])


class Sockseek:
    def __init__(self, feina, c=None):
        self.feina = feina
        self.c = c or config.carrega()
        self.exe = config.ruta_sockseek(self.c)
        q = self.c["qualitat"]
        self.min_bitrate = int(q.get("kbps_minim") or 320)
        self._conf = None
        self._proc = None
        self.extra = []                 # opcions de mes en els lots (mode festa)
        self._bloq = threading.Lock()
        self.paciencia = False          # si Soulseek no contesta: True = esperar i continuar (feines llargues)
        self._esperes = 0               # quantes vegades seguides s'ha esperat perque no contesta
        self._avisat = False

    def disponible(self):
        return os.path.isfile(self.exe)

    def comprova(self):
        if not self.disponible():
            raise RuntimeError("No trobo el sockseek (%s). A Configuracio > Soulseek el pots baixar "
                               "amb un clic o indicar on el tens." % self.exe)
        s = self.c["soulseek"]
        if not s.get("usuari") or not s.get("contrasenya"):
            raise RuntimeError("Falten l'usuari i la contrasenya de Soulseek (Configuracio > Soulseek).")

    # --- el .conf temporal ------------------------------------------------------
    def __enter__(self):
        self.comprova()
        s = self.c["soulseek"]
        d = config.ruta_dades("tmp", "x")
        fd, path = tempfile.mkstemp(prefix="sockseek_", suffix=".conf", dir=os.path.dirname(d))
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("# temporal: s'esborra en acabar\n")
            fh.write("username = %s\n" % s["usuari"])
            fh.write("password = %s\n" % s["contrasenya"])
            if s.get("cerca_rapida", True):
                fh.write("fast-search = true\n")
            fh.write("pref-format = mp3\n")
        self._conf = path
        return self

    def __exit__(self, *a):
        if self._conf:
            try:
                os.remove(self._conf)
            except Exception:
                pass
            self._conf = None

    def _base(self):
        extra = (self.c["soulseek"].get("opcions_extra") or "").split()
        return self.exe, ["-c", self._conf] + extra

    # --- executar -----------------------------------------------------------------
    _mirats = False

    def _orfes(self):
        """Un cop per sessio del programa: fora els sockseek que van quedar oberts d'un tancament de cop."""
        if Sockseek._mirats:
            return
        Sockseek._mirats = True
        tancats, altres = sistema.tanca_orfes(self.exe)
        if self.feina and tancats:
            self.feina.say("   (Hi havia %d sockseek oberts d'una altra vegada, que seguien entrant a Soulseek: els he tancat)" % tancats)
        if self.feina and altres:
            self.feina.say("   [!] Hi ha un altre sockseek obert (el del sistema antic?). Soulseek nomes deixa una connexio per "
                           "usuari: tanca'l.")

    def _dorm(self, segons, text):
        fi = time.time() + segons
        while time.time() < fi:
            if self.feina:
                self.feina.comprova()
                self.feina.progres(text=text(fi - time.time()))
            time.sleep(min(0.5, max(0.0, fi - time.time())))

    def _torn(self):
        """No entrar massa cops seguits a Soulseek."""
        while True:
            espera = torn_entrada()
            if espera <= 0:
                return
            if self.feina and not self._avisat:
                self._avisat = True
                self.feina.say("   (Deixo passar uns segons entre cerca i cerca: si s'entra massa cops seguits, Soulseek "
                               "bloqueja una estona)")
            self._dorm(espera, lambda q: "Espero %d s per no carregar Soulseek" % (q + 1))

    def espera_porta(self, ex):
        """Soulseek no contesta: amb paciencia, espera per tornar-ho a provar; si no (o ja fa massa), l'error."""
        if not self.paciencia or self._esperes >= len(ESPERES_PORTA):
            raise ex
        espera = ESPERES_PORTA[self._esperes]
        self._esperes += 1
        quan = time.strftime("%H:%M", time.localtime(time.time() + espera))
        if self.feina:
            self.feina.say("   [!] Soulseek no em deixa entrar. Espero i ho torno a provar, un sol cop, a les %s. "
                           "No cal que facis res." % quan)
        self._dorm(espera, lambda q: "Soulseek no contesta: ho torno a provar sol a les %s" % quan)

    def corre(self, args, en_linia=None, silenci=False, timeout=None, quiet_max=None, repeteix=True, arriba=None):
        """Executa sockseek amb 'args'. Torna (codi, sortida_sencera). repeteix: si el servidor no contesta i
           hi ha paciencia, espera i ho torna a fer (un lot no: hi ha cancons que ja s'han baixat)."""
        while True:
            self._orfes()
            self._torn()
            try:
                return self._corre(args, en_linia, silenci, timeout, quiet_max, arriba)
            except SenseResposta as ex:
                if not repeteix:
                    raise
                self.espera_porta(ex)

    def _corre(self, args, en_linia=None, silenci=False, timeout=None, quiet_max=None, arriba=None):
        """Executa sockseek amb 'args'. Torna (codi, sortida_sencera).
           quiet_max: si en tants segons no diu res, s'ha encallat: el paro.
           arriba: la carpeta on van els fitxers. Si callat i SENSE no hi ha arribat res (reports del 27/12: 4 min
           perduts cada cop per un que era a la cua d'algu), no cal esperar tant."""
        exe, base = self._base()
        cmd = [exe] + args + base
        try:
            p = sistema.popen(cmd, cwd=os.path.dirname(self.exe) or None, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                              text=True, encoding="utf-8", errors="replace", bufsize=1)
        except Exception as e:
            if self.feina:
                self.feina.say("   !! no he pogut engegar el sockseek: %s" % e)
            return 1, str(e)
        self._proc = p
        sistema.lliga_al_programa(p)
        mut = mut_des()                    # l'ultim cop no contestava: un sol intent, sense insistir
        if self.feina:
            self.feina.registra_proces(p)
        linies = []
        temporitzador = None
        if timeout:
            temporitzador = threading.Timer(timeout, lambda: p.kill())
            temporitzador.start()
        darrera = [time.time()]
        encallat = []
        no_entra = []                      # hores dels intents d'entrar fallits seguits
        fora, entrades, baixat, dins = False, 0, False, False
        if quiet_max:
            def vigila():
                mides, canvi = None, time.time()
                while p.poll() is None:
                    prou = False
                    if arriba:
                        ara = _mides(arriba)
                        if ara != mides:
                            mides, canvi = ara, time.time()
                        # (un .incomplete amb dades que no canvia de mida: potser hi reserva el lloc sencer; el limit de sempre)
                        prou = time.time() - max(canvi, darrera[0]) > SENSE_ARRIBAR and not any(
                            n for x, n in ara.items() if x.endswith(".incomplete"))
                    if prou or time.time() - darrera[0] > quiet_max:
                        encallat.append(time.time() - darrera[0])
                        p.kill()
                        return
                    time.sleep(min(5, quiet_max / 4))
            threading.Thread(target=vigila, daemon=True).start()
        try:
            for line in p.stdout:
                darrera[0] = time.time()
                line = line.rstrip()
                linies.append(line)
                baixat = baixat or "succeeded" in line
                if not dins and _DINS.search(line) and not _NO_ENTRA.search(line):
                    dins, self._esperes = True, 0
                    if mut:
                        _apunta_mut(False)
                        mut = 0
                if _ENTRANT.search(line):
                    entrades += 1
                    if entrades > 1:       # el sockseek hi torna sol: tambe compta
                        torn_entrada()
                if _NO_ENTRA.search(line):
                    no_entra.append(time.time())
                    if not fora and (mut or len(no_entra) >= 3 and no_entra[-1] - no_entra[0] >= (
                            SENSE_ENTRAR if baixat else min(SENSE_ENTRAR, SENSE_ENTRAR_INICI))):
                        fora = True
                        p.kill()
                elif _TREBALLA.search(line):
                    no_entra = []
                if line and not es_soroll(line):
                    if en_linia:
                        en_linia(line)
                    elif self.feina and not silenci:
                        self.feina.say("   | " + line)
        finally:
            p.wait()
            if temporitzador:
                temporitzador.cancel()
            if self.feina:
                self.feina.oblida_proces(p)
        if fora:
            _apunta_mut(True)
            raise SenseResposta(self._per_que(mut))
        if p.returncode == 0 and not no_entra:      # (una cerca no diu "logged in": nomes el resultat)
            self._esperes = 0
            if mut:
                _apunta_mut(False)
        mal = refusat("\n".join(linies)) if p.returncode else None
        if mal:
            raise mal
        if encallat and self.feina:
            self.feina.say("   !! El sockseek s'ha quedat encallat %s sense dir res (una baixada que no "
                           "acaba mai): l'he parat i continuo amb les que falten." % (
                               "%d min" % round(encallat[0] / 60) if encallat[0] >= 120 else "%d s" % encallat[0]))
        return p.returncode, "\n".join(linies)

    def _per_que(self, mut):
        """La frase quan no s'hi pot entrar, segons si el servidor hi es i des de quan passa."""
        if not servidor_hi_es():
            return ("No he pogut entrar a Soulseek: no puc arribar al servidor. O està aturat, o la teva xarxa, l'antivirus "
                    "o una VPN no hi deixen passar. Prova-ho més tard o amb la connexió del mòbil.")
        t = ("No he pogut entrar a Soulseek: el servidor hi és, però no em contesta quan hi vull entrar. Sol voler dir que "
             "et té bloquejat per haver-hi entrat massa cops seguits, i sembla que dura unes dues hores.")
        if mut and time.time() - mut > 3 * 3600:
            t += (" Passa des de les %s: prova-ho amb la connexió del mòbil o amb una VPN. Si així hi entra, el "
                  "bloqueig és a la connexió de casa." % time.strftime("%H:%M", time.localtime(mut)))
        return t + " No hi insisteixis: torna-ho a provar d'aquí a dues hores o més."

    def talla(self):
        """Para el lot que corre (mode festa: una de lenta no fa esperar les peticions noves)."""
        if self._proc is not None and self._proc.poll() is None:
            self._proc.kill()

    def args_qualitat(self, minim=None):
        return ["--format", "mp3", "--min-bitrate", str(minim or self.min_bitrate)]

    def baixa_llista(self, tracks, outdir, en_linia=None, bandejats=(), quiet_max=None):
        """Baixa una tanda de cancons (CSV). Torna (codi, sortida). bandejats: usuaris d'on ja
           han vingut fitxers dolents (no s'hi torna)."""
        os.makedirs(outdir, exist_ok=True)
        fd, tmpcsv = tempfile.mkstemp(suffix=".csv", prefix="musica_", dir=os.path.dirname(self._conf))
        os.close(fd)
        with open(tmpcsv, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["Artist", "Title", "Album", "Length"])
            for t in tracks:
                # '_ca'/'_ct': com s'ha de buscar (baixar.consulta_csv); si no, el nom d'Spotify tal qual
                w.writerow([t.get("_ca") or ", ".join(t["artists"]), t.get("_ct") or t["title"], "",
                            t.get("dur") or ""])
        try:
            args = [tmpcsv, "-o", outdir] + self.args_qualitat() + self.extra
            if bandejats:
                args += ["--banned-users", ",".join(sorted(bandejats))]
            return self.corre(args, en_linia=en_linia, quiet_max=quiet_max or SILENCI_LOT, repeteix=False)
        finally:
            try:
                os.remove(tmpcsv)
            except Exception:
                pass

    def cerca(self, query, tots_formats=False):
        """Resultats d'una cerca (sense baixar res)."""
        args = [query, "-s", "--print", "json-all", "--no-progress"]
        if not tots_formats:
            args += self.args_qualitat()
        _codi, sortida = self.corre(args, silenci=True, timeout=180)
        return parseja_resultats(sortida)

    _cerques = None            # el sockseek fa moltes cerques alhora? None = encara no se sap

    def cerca_moltes(self, consultes):
        """Moltes cerques (sense baixar res) en UNA sola connexio. Torna {consulta: resultats}."""
        qs = list(dict.fromkeys(consultes))
        out = {}
        if len(qs) > 1 and Sockseek._cerques is not False:
            t0, limit = time.time(), 180 + 20 * len(qs)
            fd, llista = tempfile.mkstemp(suffix=".txt", prefix="musica_", dir=os.path.dirname(self._conf))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write("".join('"%s"\n' % q.replace('"', " ") for q in qs))
                _codi, sortida = self.corre([llista, "--input-type=list", "-s", "--print", "json-all", "--no-progress"]
                                            + self.args_qualitat(), silenci=True, timeout=limit)
            finally:
                try:
                    os.remove(llista)
                except OSError:
                    pass
            n, tots = parseja_tots(sortida)
            out = {q: [r for r in tots if _es_de_la_cerca(q, r)] for q in qs}
            plenes = sum(1 for q in qs if out[q])
            if plenes > 1:
                Sockseek._cerques = True
            elif Sockseek._cerques is None and time.time() - t0 < limit - 1:
                # no se sap si es que no hi ha res o que aquest sockseek no ho sap fer: se'n mira una sola
                q = next(q for q in qs if not out[q])
                out[q] = self.cerca(q)
                if out[q] or not n:
                    Sockseek._cerques = False
                    out = {k: v for k, v in out.items() if v}
                    if self.feina:
                        self.feina.say("   (Aquest sockseek no fa moltes cerques alhora: les faig d'una en una, mes a poc a poc)")
        for q in qs:
            if q not in out:
                out[q] = self.cerca(q)
        return out

    def baixa_link(self, link, outdir, timeout=None):
        """Baixa un fitxer concret (un resultat triat a ma). Torna el path o None."""
        tmp = tempfile.mkdtemp(prefix="ss_", dir=outdir)
        try:
            self.corre([link, "-o", tmp], timeout=timeout)
            trobats = [f for f in _tots_audio(tmp)]
            if not trobats:
                return None
            f = trobats[0]
            desti = unic(os.path.join(outdir, os.path.basename(f)))
            shutil.move(f, desti)
            return desti
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    _llistes = True             # el sockseek enten --input-type=list (si no, es baixen d'un en un)

    def baixa_links(self, links, outdir, timeout=None):
        """Baixa uns quants fitxers concrets en UNA sola connexio. Torna {link: path} dels que han arribat."""
        out, falten = {}, list(dict.fromkeys(links))
        while falten:
            if len(falten) == 1 or not Sockseek._llistes:
                for link in falten:
                    p = self.baixa_link(link, outdir, timeout=min(timeout or TEMPS_INTENT, TEMPS_INTENT))
                    if p:
                        out[link] = p
                return out
            noms, lot, despres = set(), [], []
            for link in falten:               # dos amb el mateix nom es trepitjarien
                (despres if _nom_link(link) in noms else lot).append(link)
                noms.add(_nom_link(link))
            tmp = tempfile.mkdtemp(prefix="ss_", dir=outdir)
            fd, llista = tempfile.mkstemp(suffix=".txt", prefix="musica_", dir=os.path.dirname(self._conf))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write("".join('"%s"\n' % x for x in lot))
                _codi, sortida = self.corre([llista, "--input-type=list", "-o", tmp], timeout=timeout,
                                           quiet_max=SILENCI_REINTENT, arriba=tmp)
                trobats = {_net(os.path.basename(p)): p for p in _tots_audio(tmp)}
                if not trobats and not re.search(r'downloading|download failed|downloads failed', sortida, re.I):
                    Sockseek._llistes = False              # aquest sockseek no enten les llistes
                    continue
                for link in lot:
                    p = trobats.pop(_nom_link(link), None)
                    if p:
                        out[link] = unic(os.path.join(outdir, os.path.basename(p)))
                        shutil.move(p, out[link])
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
                try:
                    os.remove(llista)
                except OSError:
                    pass
            falten = despres
        return out

    def baixa_cerca(self, query, outdir, banned=None, minim=None, extra=None, timeout=420, silenci=True):
        """Baixa el primer resultat bo d'una cerca en mode canco.
           Torna (path_o_None, sortida)."""
        tmp = tempfile.mkdtemp(prefix="ss_", dir=outdir)
        args = [query, "-o", tmp, "-s", "-n", "1", "-v"] + self.args_qualitat(minim) + list(extra or [])
        if banned:
            args += ["--banned-users", ",".join(banned)]
        try:
            _c, sortida = self.corre(args, silenci=silenci, timeout=timeout)
            trobats = fitxers_mp3(tmp)
            if not trobats:
                return None, sortida
            f = max(trobats, key=lambda x: os.path.getsize(x))
            desti = unic(os.path.join(outdir, os.path.basename(f)))
            shutil.move(f, desti)
            return desti, sortida
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def baixa_millor_font(self, query, outdir, min_khz, intents, espectre=None,
                          temps_intent=TEMPS_INTENT, temps_total=TEMPS_CANCO, bandejats=()):
        """Prova fins a 'intents' fonts: si la que ve surt tallada (< min_khz),
           bandeja aquell usuari i en prova una altra. (path, tall) o (None, millor_tall).
           Report de l'usuari: una sola canco hi va estar 7 min sense dir res (una font
           que no envia). Ara cada intent te 'temps_intent' s, la canco 'temps_total' s,
           i el que diu el sockseek surt al registre."""
        banned, millor_tall = [u for u in bandejats if u], -1.0     # les que ja han fallat al lot
        t0 = time.time()
        for _k in range(intents + 1):
            if self.feina:
                self.feina.comprova()
            queda = temps_total - (time.time() - t0)
            if queda < 30:
                if self.feina:
                    self.feina.say("        (ja porto %d min amb aquesta: la deixo)" % ((time.time() - t0) // 60))
                break
            ti = time.time()
            f, sortida = self.baixa_cerca(query, outdir, banned, timeout=min(temps_intent, queda), silenci=False)
            if not f:
                u = usuari_font(sortida)
                if time.time() - ti >= min(temps_intent, queda) - 2 and u and u not in banned:
                    if self.feina:     # una font que no envia: se'n prova una altra
                        self.feina.say("        (%d s i %s no acaba d'enviar-la: provo una altra font)"
                                       % (time.time() - ti, u))
                    banned.append(u)
                    continue
                break
            ok, t = espectre.es_bona(f, min_khz) if espectre is not None else (True, None)
            if ok:
                return f, t
            millor_tall = max(millor_tall, t or -1.0)
            try:
                os.remove(f)
            except Exception:
                pass
            u = usuari_font(sortida)
            if not u or u in banned:
                break
            banned.append(u)
        return None, (millor_tall if millor_tall >= 0 else None)

    def baixa_alternatives(self, query, outdir, intents, en_trobada=None, bones=2, es_bona=None):
        """Baixa versions de fonts DIFERENTS (bandeja cada usuari d'on ja n'ha vingut una)
           per poder-les comparar. Para quan n'hi ha 'bones' que passen 'es_bona(path)'
           o s'han fet 'intents' baixades. 'en_trobada(path, usuari)' pot moure el
           fitxer i tornar on l'ha deixat. Torna [(path, usuari)]."""
        banned, out, n_bones = [], [], 0
        for _k in range(intents):
            if self.feina:
                self.feina.comprova()
            f, sortida = self.baixa_cerca(query, outdir, banned)
            if not f:
                break
            u = usuari_font(sortida) or ""
            if en_trobada:
                f = en_trobada(f, u) or f
            out.append((f, u))
            if es_bona and es_bona(f):
                n_bones += 1
                if n_bones >= bones:
                    break
            if not u or u in banned:
                break
            banned.append(u)
        return out


def _mides(carpeta):
    """{fitxer: mida} del que hi ha ara mateix (amb getsize: el llistat de Windows no la posa al dia mentre s'escriu)."""
    out = {}
    for dp, _dn, fn in os.walk(carpeta):
        for f in fn:
            try:
                out[os.path.join(dp, f)] = os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return out


def _net(nom):
    """El nom d'un fitxer sense signes (el sockseek en canvia els que Windows no deixa posar)."""
    base, ext = os.path.splitext(nom)
    return re.sub(r'[\W_]+', '', base.lower()) + ext.lower()


def _nom_link(link):
    from urllib.parse import unquote
    return _net(unquote(link.rstrip("/").split("/")[-1]))


def _tots_audio(carpeta):
    from .text import EXT_AUDIO
    out = []
    for dp, _dn, fn in os.walk(carpeta):
        for f in fn:
            if f.lower().endswith(EXT_AUDIO):
                out.append(os.path.join(dp, f))
    return out


# ---------------------------------------------------------------------------
#  Baixar el sockseek de GitHub (un clic a la configuracio)
# ---------------------------------------------------------------------------
def baixa_sockseek(feina):
    import io
    import urllib.request
    import zipfile
    feina.say("   Mirant l'ultima versio de sockseek a GitHub...")
    req = urllib.request.Request("https://api.github.com/repos/fiso64/sockseek/releases?per_page=10",
                                 headers={"User-Agent": "musica-app", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rels = json.load(r)
    plataforma = "win-x64" if os.name == "nt" else "linux-x64"
    triat = None
    for rel in rels:                  # la primera estable; si no n'hi ha, la mes nova
        for a in rel.get("assets", []):
            if plataforma in a.get("name", "") and a["name"].endswith(".zip"):
                if not rel.get("prerelease"):
                    triat = (rel, a)
                    break
                triat = triat or (rel, a)
        if triat and not triat[0].get("prerelease"):
            break
    if not triat:
        raise RuntimeError("No trobo cap fitxer %s a les versions de sockseek." % plataforma)
    rel, a = triat
    feina.say("   Baixant %s (%s)..." % (a["name"], rel.get("tag_name")))
    req = urllib.request.Request(a["browser_download_url"], headers={"User-Agent": "musica-app"})
    with urllib.request.urlopen(req, timeout=300) as r:
        dades = r.read()
    desti = os.path.join(config.carpeta_dades(), "eines")
    os.makedirs(desti, exist_ok=True)
    nom_exe = "sockseek.exe" if os.name == "nt" else "sockseek"
    with zipfile.ZipFile(io.BytesIO(dades)) as z:
        for n in z.namelist():
            if os.path.basename(n).lower() == nom_exe:
                with z.open(n) as src, open(os.path.join(desti, nom_exe), "wb") as dst:
                    shutil.copyfileobj(src, dst)
                break
        else:
            raise RuntimeError("El zip no porta %s." % nom_exe)
    if os.name != "nt":
        os.chmod(os.path.join(desti, nom_exe), 0o755)
    config.actualitza({"soulseek": {"sockseek": ""}})
    feina.say("   Fet: %s" % os.path.join(desti, nom_exe))
    return {"ruta": os.path.join(desti, nom_exe), "versio": rel.get("tag_name")}
