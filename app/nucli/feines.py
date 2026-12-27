# -*- coding: utf-8 -*-
"""
Feines en segon pla.

Tot el que triga (llegir Spotify, baixar, mirar la qualitat...) corre en un
fil a part com a 'Feina'. La finestra pregunta cada mig segon com va
(registre, progres, resultat) i pot aturar-la. Nomes hi pot haver UNA feina
EXCLUSIVA alhora: Soulseek nomes admet una sessio per usuari i, a mes, dues
feines tocant les mateixes carpetes alhora es buscar-se problemes. Les que
arriben mentre n'hi ha una en marxa van a la CUA (estat "en_cua") i comencen
soles quan acaba l'anterior; les de la cua es poden cancel.lar.

Cada feina acaba escrivint un report a %LOCALAPPDATA%\\Musica\\reports.
"""
import os
import re
import subprocess
import threading
import sys
import time
import traceback

from . import config


class Aturada(Exception):
    """L'usuari ha premut Aturar."""


def missatge_error(e):
    """El text que veu l'usuari. Els nostres errors (RuntimeError, Spotify,
       fitxers) ja s'expliquen sols; la resta son errors del programa."""
    from .spotify import ErrorSpotify
    if isinstance(e, (RuntimeError, ErrorSpotify)):
        return str(e)
    if isinstance(e, PermissionError):
        return "No tinc permis per tocar %s. Potser el tens obert en un altre programa." % (e.filename or "un fitxer")
    if isinstance(e, FileNotFoundError):
        return "No trobo %s. Potser l'has mogut o esborrat." % (e.filename or "un fitxer")
    if isinstance(e, OSError):
        return "Problema amb un fitxer o la xarxa: %s" % e
    return "Error inesperat del programa (%s: %s). Tens el detall a Reports." % (type(e).__name__, e)


class Feina:
    def __init__(self, tipus, titol):
        self.id = "%s-%d" % (tipus, int(time.time() * 1000))
        self.tipus = tipus
        self.titol = titol
        self.estat = "corrent"          # en_cua | pausada | corrent | fet | error | aturada
        self.log = []
        self.hores = []                 # l'hora de cada linia del registre (per al report)
        self.fet = 0
        self.total = 0
        self.text_progres = ""
        self.resultat = None
        self.error = ""
        self.inici = time.time()
        self.fi = None
        self.report = ""
        self._aturar = threading.Event()
        self._processos = []
        self._bloq = threading.Lock()
        self.interna = {}               # dades que no viatgen a la finestra (bytes de caratules...)
        self.exclusiva = True
        # Resultat PARCIAL: el que la feina porta trobat/fet fins ara. Un dict (o una
        # funcio que en torna un) amb llistes que nomes creixen. La finestra el va
        # demanant per trossos (nomes el que es nou) i, si la feina s'atura o falla,
        # es converteix en el resultat: no es perd res del que ja s'havia fet.
        self.parcial = None

    # --- registre ---------------------------------------------------------
    def say(self, msg=""):
        ara = time.time()
        with self._bloq:
            for linia in str(msg).split("\n"):
                self.log.append(linia)
                self.hores.append(ara)
        if os.environ.get("MUSICA_ECO"):
            print(msg, flush=True)

    def progres(self, fet=None, total=None, text=None):
        if fet is not None:
            self.fet = fet
        if total is not None:
            self.total = total
        if text is not None:
            self.text_progres = text

    # --- aturar -------------------------------------------------------------
    def aturar(self):
        if self.estat in ("en_cua", "pausada") and (getattr(self, "gestor", None) or GESTOR).cancella(self):
            return
        self._aturar.set()
        for p in list(self._processos):
            try:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=0x08000000)
                else:
                    p.kill()
            except Exception:
                pass

    @property
    def aturant(self):
        return self._aturar.is_set()

    def comprova(self):
        if self._aturar.is_set():
            raise Aturada()

    def registra_proces(self, p):
        self._processos.append(p)
        if self._aturar.is_set():
            self.aturar()

    def oblida_proces(self, p):
        try:
            self._processos.remove(p)
        except ValueError:
            pass

    # --- resultat parcial -------------------------------------------------------
    def instantania(self):
        """Copia del resultat parcial (None si la feina no en te)."""
        p = self.parcial
        if p is None:
            return None
        try:
            p = p() if callable(p) else p
        except Exception:
            return None
        return {k: (list(v) if isinstance(v, list) else v) for k, v in p.items()}

    def _parcial_nou(self, ja):
        """Nomes el que la finestra encara no te: de cada llista, els elements
           a partir dels que ja te ('ja' = {clau: quants})."""
        p = self.instantania()
        if p is None:
            return None, None
        ja = ja or {}
        nou, n = {}, {}
        for k, v in p.items():
            if isinstance(v, list):
                nou[k] = v[ja.get(k, 0):]
                n[k] = len(v)
            else:
                nou[k] = v
        return nou, n

    # --- per a la finestra ----------------------------------------------------
    def estat_dict(self, desde=0, ja=None):
        with self._bloq:
            linies = self.log[desde:]
            n = len(self.log)
        parcial, parcial_n = self._parcial_nou(ja) if self.estat == "corrent" else (None, None)
        return {
            "parcial": parcial, "parcial_n": parcial_n,
            "id": self.id, "tipus": self.tipus, "titol": self.titol, "estat": self.estat,
            "fet": self.fet, "total": self.total, "text": self.text_progres,
            "log": linies, "log_n": n, "error": self.error,
            "resultat": self.resultat if self.estat != "corrent" else None,
            "segons": int((self.fi or time.time()) - self.inici),
            "report": self.report, "exclusiva": self.exclusiva,
            "cancellada": getattr(self, "cancellada", False),
            "pausada_com": getattr(self, "continua_a", None),     # si s'ha pausat: la feina que la continua
        }


class Gestor:
    def __init__(self):
        self.actual = None
        self.anteriors = {}
        self.cua = []                  # [(feina, funcio, args, kw)] que esperen torn (o en pausa)
        self._bloq = threading.RLock()
        self.en_acabar = []            # funcions(feina) a cridar quan acaba una feina
        # PAUSA = aturar la feina (es conserva el que ja s'ha fet) i deixar a la cua, en
        # pausa, una de nova que fa NOMES el que faltava. 'per_reprendre(feina, args, kw)'
        # torna (args, kw) del que falta, o None si no hi ha res a continuar.
        self.per_reprendre = lambda f, args, kw: (args, kw)

    def ocupat(self):
        return self.actual is not None and self.actual.estat == "corrent"

    def comenca(self, tipus, titol, funcio, *args, exclusiva=True, **kw):
        """Engega una feina. Les 'exclusives' (les que fan servir Soulseek o
           mouen fitxers) no poden coincidir: si ja n'hi ha una en marxa, la nova
           va a la cua i comenca sola quan toca. Les lleugeres (llegir, buscar a
           Spotify...) poden anar en paral.lel."""
        with self._bloq:
            f = Feina(tipus, titol)
            f.exclusiva = exclusiva
            f.gestor = self
            self.anteriors[f.id] = f
            # nomes en guardem unes quantes, i mai les de la cua ni cap que encara corri (tambe
            # les lleugeres: una de llarga s'oblidava si obries moltes pantalles i la finestra
            # la perdia, sense resultat ni manera d'aturar-la)
            vives = ({x[0].id for x in self.cua} | ({self.actual.id} if self.actual else set())
                     | {k for k, x in self.anteriors.items() if x.estat == "corrent"})
            for k in [k for k in list(self.anteriors)[:-16] if k not in vives]:
                self.anteriors.pop(k, None)
            f.funcio, f.args, f.kw = funcio, args, kw
            if exclusiva and (self.ocupat() or any(x[0].estat == "en_cua" for x in self.cua)):
                f.estat = "en_cua"
                f.say("A la cua: comencara quan acabi %s." % (self.actual.titol if self.actual else "l'anterior"))
                self.cua.append((f, funcio, args, kw))
                return f
            if exclusiva:
                self.actual = f
        self._engega(f, funcio, args, kw)
        return f

    def cancella(self, f):
        """Treu de la cua una feina que encara no ha comencat."""
        with self._bloq:
            for x in list(self.cua):
                if x[0] is f:
                    self.cua.remove(x)
                    f.cancellada = True
                    f.say("Cancel.lada abans de comencar.")
                    f.fi = time.time()
                    f.estat = "aturada"
                    return True
        return False

    def buida_cua(self):
        for x in list(self.cua):
            self.cancella(x[0])

    def en_cua(self):
        """La cua, en ordre (les en pausa tambe), per a la finestra."""
        with self._bloq:
            return [dict(x[0].estat_dict(10 ** 9), params=_params_visibles(x[3])) for x in self.cua]

    def pausa(self, f):
        """La que corre: s'atura i en queda una de nova, en pausa, amb el que faltava.
           Una de la cua: queda en pausa (no comencara sola)."""
        with self._bloq:
            if any(x[0] is f for x in self.cua):
                if f.estat == "en_cua":
                    f.estat = "pausada"
                    f.say("En pausa.")
                return True
        if f.estat == "corrent":
            f.pausar = True
            f.aturar()
            return True
        return False

    def reprendre(self, f):
        """Una de la cua (o en pausa) passa davant de tot; si no hi ha res en marxa, comenca ja."""
        with self._bloq:
            x = next((x for x in self.cua if x[0] is f), None)
            if x is None:
                return False
            self.cua.remove(x)
            self.cua.insert(0, x)
            if f.estat == "pausada":
                f.estat = "en_cua"
                f.say("Represa.")
        self._seguent()
        return True

    def _seguent(self):
        """Quan acaba l'exclusiva en marxa, comenca la primera de la cua (les en pausa, no)."""
        with self._bloq:
            if self.ocupat():
                return
            x = next((x for x in self.cua if x[0].estat == "en_cua"), None)
            if x is None:
                return
            self.cua.remove(x)
            f, funcio, args, kw = x
            f.estat = "corrent"
            f.inici = time.time()
            f.say("Comenca.")
            self.actual = f
        self._engega(f, funcio, args, kw)

    def _engega(self, f, funcio, args, kw):
        tipus = f.tipus

        def corre():
            try:
                f.resultat = funcio(f, *args, **kw)
                f.estat = "aturada" if f.aturant else "fet"
            except Aturada:
                f.resultat = f.instantania()
                f.say("")
                if getattr(f, "pausar", False):
                    try:
                        self._deixa_en_pausa(f)
                    except Exception as e:      # noqa: BLE001
                        f.say("   (no he pogut deixar-la en pausa: %s)" % e)
                f.say("   Aturat a peticio teva." + (" Es conserva el que ja s'havia fet." if f.resultat else ""))
                if not f.report:
                    try:
                        escriu_report(f, f.titol + " (aturat)", [("Estat", "aturat a peticio teva")], [])
                    except Exception as e:      # noqa: BLE001
                        _registra_error("report de '%s': %s" % (f.titol, e))
                f.estat = "aturada"
            except Exception as e:
                f.error = missatge_error(e)
                f.resultat = f.instantania()
                f.say("")
                f.say("   !! " + f.error)
                f.say(traceback.format_exc())
                if not f.report:
                    try:
                        escriu_report(f, f.titol + " (error)", [("Error", f.error)], [])
                    except Exception as e2:      # noqa: BLE001
                        _registra_error("report de '%s': %s" % (f.titol, e2))
                f.estat = "error"        # l'ultim: la finestra ja hi trobara el report
            finally:
                f.fi = time.time()
                for cb in list(self.en_acabar):
                    try:
                        cb(f)
                    except Exception:
                        pass
                if f.exclusiva:
                    self._seguent()

        threading.Thread(target=corre, daemon=True, name="feina-" + tipus).start()

    def _deixa_en_pausa(self, f):
        """Despres de pausar: una feina nova, en pausa a la cua, amb el que faltava."""
        try:
            resta = self.per_reprendre(f, f.args, f.kw)
        except Exception as e:
            f.say("   (no he pogut preparar la continuacio: %s)" % e)
            resta = None
        if not resta:
            f.say("   En pausa: no quedava res per fer.")
            return
        args, kw = resta
        with self._bloq:
            nf = Feina(f.tipus, re.sub(r'\s*\(continua\)$', '', f.titol) + " (continua)")
            nf.exclusiva, nf.gestor, nf.estat = True, self, "pausada"
            nf.funcio, nf.args, nf.kw = f.funcio, args, kw
            nf.continua_de = f.id
            nf.say("En pausa: continua \"%s\" (el que ja s'havia fet no es repeteix)." % f.titol)
            self.anteriors[nf.id] = nf
            self.cua.insert(0, (nf, f.funcio, args, kw))
        f.continua_a = nf.id
        f.say("   En pausa: el que falta queda a la cua (\"%s\")." % nf.titol)

    def corre_aqui(self, tipus, titol, funcio, *args, **kw):
        """Igual que comenca(), pero al fil actual (mode automatic, sense finestra)."""
        f = Feina(tipus, titol)
        self.actual = f
        try:
            f.resultat = funcio(f, *args, **kw)
            f.estat = "fet"
        except Aturada:
            f.estat = "aturada"
        except Exception as e:
            f.estat = "error"
            f.error = missatge_error(e)
            f.say("!! " + f.error)
            f.say(traceback.format_exc())
        f.fi = time.time()
        return f

    def troba(self, fid):
        return self.anteriors.get(fid)

    def atura_tot(self, espera=8.0):
        """En tancar la finestra: atura la feina en marxa i espera que plegui
           (aixi el sockseek no es queda baixant amagat i el .conf temporal
           amb la contrasenya s'esborra)."""
        self.buida_cua()
        f = self.actual
        if f is None or f.estat != "corrent":
            return
        f.aturar()
        fi = time.time() + espera
        while f.estat == "corrent" and time.time() < fi:
            time.sleep(0.2)


def _params_visibles(kw):
    """Els parametres d'una feina de la cua que la finestra pot ensenyar (sense res pesat)."""
    out = {}
    for k, v in (kw or {}).items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v
        elif isinstance(v, list) and len(v) <= 2000:
            out[k] = v
        elif isinstance(v, dict):
            out[k] = v
    return out


GESTOR = Gestor()


# ---------------------------------------------------------------------------
#  Reports
# ---------------------------------------------------------------------------
def carpeta_reports():
    d = os.path.join(config.carpeta_dades(), "reports")
    os.makedirs(d, exist_ok=True)
    return d


PAUSA_LLARGA = 60          # segons sense cap linia nova: es marca al registre


def _durada_txt(seg):
    seg = int(round(seg))
    if seg < 60:
        return "%d s" % seg
    if seg < 3600:
        return "%d min %02d s" % (seg // 60, seg % 60)
    return "%d h %02d min" % (seg // 3600, (seg % 3600) // 60)


def _temps_report(feina):
    """El registre amb l'hora de cada linia, el temps de cada fase (les linies "== ... ==")
       i les estones llargues sense novetats: per veure on es perd el temps."""
    log = list(feina.log)
    hores = list(getattr(feina, "hores", []))
    hores += [hores[-1] if hores else feina.inici] * (len(log) - len(hores))
    fi = feina.fi or time.time()
    L = ["", "=" * 74, "TEMPS", "=" * 74,
         "   Comencada ............. %s" % time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(feina.inici)),
         "   Acabada ............... %s" % time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(fi)),
         "   Durada ................ %s" % _durada_txt(fi - feina.inici)]
    # fases: de cada titol "== ... ==" al seguent
    fases = [(i, l.strip(" =")) for i, l in enumerate(log) if l.startswith("==")]
    if fases:
        L += ["", "   Per fases:"]
        for k, (i, nom) in enumerate(fases):
            t_fi = hores[fases[k + 1][0]] if k + 1 < len(fases) else fi
            L.append("   %10s  %s  %s" % (_durada_txt(t_fi - hores[i]),
                                         time.strftime("%H:%M:%S", time.localtime(hores[i])), nom[:60]))
    # les esperes mes llargues
    esperes = []
    for i in range(1, len(log)):
        d = hores[i] - hores[i - 1]
        if d >= PAUSA_LLARGA:
            esperes.append((d, i))
    if esperes:
        L += ["", "   Esperes mes llargues (sense cap novetat; al registre surten marcades amb >>>):"]
        for d, i in sorted(esperes, reverse=True)[:8]:
            L.append("   %10s  fins a les %s  abans de: %s" % (
                _durada_txt(d), time.strftime("%H:%M:%S", time.localtime(hores[i])), log[i].strip()[:70]))
    L += ["", "=" * 74, "REGISTRE COMPLET DE L'EXECUCIO  (hora de cada linia)", "=" * 74]
    for i, l in enumerate(log):
        if i and hores[i] - hores[i - 1] >= PAUSA_LLARGA:
            L.append("         >>> %s sense novetats" % _durada_txt(hores[i] - hores[i - 1]))
        L.append("%s  %s" % (time.strftime("%H:%M:%S", time.localtime(hores[i])), l))
    return L


def escriu_report(feina, titol, resum=None, seccions=None):
    """resum: [(etiqueta, valor)]   seccions: [(titol, explicacio, [linies])]"""
    L = []
    ara = time.strftime("%d/%m/%Y %H:%M")
    L.append("=" * 74)
    L.append("REPORT  -  %s  -  %s" % (titol, ara))
    L.append("=" * 74)
    if resum:
        L.append("")
        L.append("RESUM")
        for etiq, val in resum:
            L.append("   %s %s %s" % (etiq, "." * max(2, 22 - len(etiq)), val))
    for tit, expl, linies in seccions or []:
        if linies is None:
            continue
        L.append("")
        L.append("-" * 74)
        L.append("%s  (%d)" % (tit, len(linies)))
        L.append("-" * 74)
        if expl:
            L.append(expl)
            L.append("")
        L.extend(linies)
    L.extend(_temps_report(feina))
    nom = "%s - %s.txt" % (time.strftime("%Y-%m-%d %H%M%S"), titol)
    nom = "".join(c for c in nom if c not in '\\/:*?"<>|')
    path = os.path.join(carpeta_reports(), nom)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    # en guardem els 60 ultims
    tots = sorted(f for f in os.listdir(carpeta_reports()) if f.endswith(".txt"))
    for vell in tots[:-60]:
        try:
            os.remove(os.path.join(carpeta_reports(), vell))
        except Exception:
            pass
    feina.report = path
    return path


def _registra_error(text):
    """Un report que no s'ha pogut escriure va a errors.log (abans es perdia sense dir res)."""
    try:
        sys.stderr.write("%s  %s\n" % (time.strftime("%H:%M:%S"), text))
    except Exception:
        pass


def report_ara(feina):
    """El report d'una feina que encara corre (boto d'Activitat): el registre fins ara,
       sense tocar la feina. Si ja ha acabat, el seu report de sempre."""
    if feina.report and feina.estat != "corrent":
        return feina.report
    guarda = feina.report
    try:
        fet = (" - %d de %d" % (feina.fet, feina.total)) if feina.total else ""
        return escriu_report(feina, "%s (en marxa)" % feina.titol,
                             [("Estat", "en marxa%s: %s" % (fet, feina.text_progres or "..."))], [])
    finally:
        feina.report = guarda          # no es el report final: aquell es fara en acabar


def llista_reports():
    d = carpeta_reports()
    out = []
    for f in sorted(os.listdir(d), reverse=True):
        if f.endswith(".txt"):
            p = os.path.join(d, f)
            try:
                out.append({"nom": f[:-4], "path": p, "mida": os.path.getsize(p)})
            except OSError:          # s'ha esborrat mentre els llegia (errors.log del 27/12)
                pass
    return out
