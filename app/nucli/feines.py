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
import subprocess
import threading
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
        self.estat = "corrent"          # en_cua | corrent | fet | error | aturada
        self.log = []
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
        with self._bloq:
            for linia in str(msg).split("\n"):
                self.log.append(linia)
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
        if self.estat == "en_cua" and (getattr(self, "gestor", None) or GESTOR).cancella(self):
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
        }


class Gestor:
    def __init__(self):
        self.actual = None
        self.anteriors = {}
        self.cua = []                  # [(feina, funcio, args, kw)] que esperen torn
        self._bloq = threading.RLock()
        self.en_acabar = []            # funcions(feina) a cridar quan acaba una feina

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
            # nomes en guardem unes quantes (mai les de la cua ni la que corre)
            vives = {x[0].id for x in self.cua} | ({self.actual.id} if self.actual else set())
            for k in [k for k in list(self.anteriors)[:-16] if k not in vives]:
                self.anteriors.pop(k, None)
            if exclusiva and (self.ocupat() or self.cua):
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

    def _seguent(self):
        """Quan acaba l'exclusiva en marxa, comenca la primera de la cua."""
        with self._bloq:
            if self.ocupat() or not self.cua:
                return
            f, funcio, args, kw = self.cua.pop(0)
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
                f.say("   Aturat a peticio teva." + (" Es conserva el que ja s'havia fet." if f.resultat else ""))
                if not f.report:
                    try:
                        escriu_report(f, f.titol + " (aturat)", [("Estat", "aturat a peticio teva")], [])
                    except Exception:
                        pass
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
                    except Exception:
                        pass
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


GESTOR = Gestor()


# ---------------------------------------------------------------------------
#  Reports
# ---------------------------------------------------------------------------
def carpeta_reports():
    d = os.path.join(config.carpeta_dades(), "reports")
    os.makedirs(d, exist_ok=True)
    return d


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
    L.append("")
    L.append("=" * 74)
    L.append("REGISTRE COMPLET DE L'EXECUCIO")
    L.append("=" * 74)
    L.extend(feina.log)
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


def llista_reports():
    d = carpeta_reports()
    out = []
    for f in sorted(os.listdir(d), reverse=True):
        if f.endswith(".txt"):
            p = os.path.join(d, f)
            out.append({"nom": f[:-4], "path": p, "mida": os.path.getsize(p)})
    return out
