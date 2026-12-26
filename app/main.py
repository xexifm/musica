# -*- coding: utf-8 -*-
"""
Musica - Spotify + Soulseek.   Punt d'entrada.

    pythonw main.py                       obre la finestra (o porta al davant la que hi ha)
    pythonw main.py --auto                baixada programada (sense finestra)
    pythonw main.py --crea-acces          crea l'acces directe (escriptori i menu Inici)
    python  main.py --debug               amb les eines de desenvolupador de la finestra
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

from nucli import config, instancia  # noqa: E402


def _missatge_error(titol, text):
    """Un error abans que hi hagi finestra (pythonw no te consola)."""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, titol, 0x10)
            return
    except Exception:
        pass
    print("%s\n%s" % (titol, text), file=sys.stderr)


def _identitat_windows():
    """Que la barra de tasques ens tracti com a 'Musica' i no com a 'Python'."""
    if os.name != "nt":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(config.APP_ID)
    except Exception:
        pass


def _desa_pid():
    try:
        with open(config.ruta_dades("running.pid"), "w") as fh:
            fh.write(str(os.getpid()))
    except Exception:
        pass


def _esborra_pid():
    try:
        os.remove(config.ruta_dades("running.pid"))
    except Exception:
        pass


class _LogMandros:
    """errors.log: la capcalera (hora i ordre) nomes s'escriu si de debo hi arriba un
       error. Abans cada obertura del programa hi deixava una linia buida."""
    def __init__(self, path):
        self.path, self.fh = path, None

    def write(self, text):
        if not text:
            return 0
        if self.fh is None:
            import time
            self.fh = open(self.path, "a", encoding="utf-8", buffering=1)
            self.fh.write("\n==== %s  %s\n" % (time.strftime("%d/%m/%Y %H:%M:%S"), " ".join(sys.argv)))
        return self.fh.write(text)

    def flush(self):
        if self.fh is not None:
            self.fh.flush()

    def isatty(self):
        return False


def _registre_errors():
    """Amb pythonw no hi ha consola: els errors van a errors.log (carpeta de dades)."""
    if sys.stderr is not None and getattr(sys.stderr, "isatty", lambda: False)():
        return
    try:
        p = config.ruta_dades("errors.log")
        if os.path.exists(p) and os.path.getsize(p) > 512 * 1024:
            os.replace(p, p + ".vell")
        fh = _LogMandros(p)
        sys.stderr = fh
        if sys.stdout is None:
            sys.stdout = fh
    except Exception:
        pass


def main(argv):
    _registre_errors()
    _identitat_windows()
    args = list(argv)

    if "--crea-acces" in args:
        from nucli import sistema
        ok, err = sistema.crea_acces_directe()
        if not ok:
            _missatge_error("Musica", "No he pogut crear l'acces directe:\n" + err)
        return 0 if ok else 1

    if "--auto" in args:
        if instancia.envia({"accio": "auto"}):
            return 0
        return baixada_programada()

    amagat = "--amagat" in args          # en engegar Windows: nomes la icona de la safata
    if amagat and instancia.envia({"accio": "res"}):
        return 0
    if not amagat and instancia.envia({"accio": "mostra"}):
        return 0
    return obre_finestra(debug="--debug" in args, amagat=amagat)


_SORTINT = [False]     # True quan es surt del tot (des de la safata): no s'amaga, es tanca


def baixada_programada():
    """La baixada programada amb el programa tancat. Escolta com la finestra: si mentrestant obres
       el programa, la finestra s'obre aqui mateix i veus la baixada en marxa. Abans s'obria un
       segon programa a sobre: dues connexions amb el mateix usuari de Soulseek (s'expulsen l'una
       a l'altra) i la carpeta temporal compartida."""
    import threading
    from api import avisa_automatica
    from nucli import accions
    from nucli.feines import GESTOR
    obre, amagada = threading.Event(), []

    def rep(msg):
        if msg.get("accio") != "auto":
            if msg.get("accio") == "res":      # l'inici de Windows (--amagat): nomes la safata
                amagada.append(1)
            obre.set()
    servidor = instancia.Servidor(rep)
    # (si el port es ocupat pero ningu del programa no respon, es fa igualment: abans plegava sense dir res)
    if not servidor.comenca() and instancia.envia({"accio": "auto"}):
        return 0
    _desa_pid()
    f = GESTOR.comenca("al_dia", "Baixada programada", accions.automatic,
                       soundcloud=config.carrega()["programada"].get("inclou_soundcloud", True), sense_finestra=True)
    try:
        while f.estat == "corrent":
            if obre.wait(0.5):
                break
        else:
            avisa_automatica(f)
        if obre.is_set():                 # (tambe si l'has obert just quan acabava)
            return obre_finestra(amagat=bool(amagada), servidor=servidor)
        return 0 if f.estat != "error" else 1
    finally:
        _esborra_pid()


def obre_finestra(debug=False, amagat=False, servidor=None):
    # el reproductor d'Spotify de la finestra ha de poder comencar a sonar sol
    args = os.environ.get("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "")
    if "--autoplay-policy" not in args:
        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = (args + " --autoplay-policy=no-user-gesture-required").strip()
    try:
        import webview
    except ImportError:
        _missatge_error("Musica", "Falta la llibreria pywebview.\nObre el programa amb Musica.bat perque "
                                  "s'instal.li sola.")
        return 1
    from api import Api
    api = Api()
    if servidor is not None:              # la baixada programada ja escoltava: ara respon la finestra
        servidor.en_missatge = api.rep_missatge
    elif not instancia.Servidor(api.rep_missatge).comenca() and instancia.envia({"accio": "mostra"}):
        return 0                          # algu se'ns ha avancat: ja la ensenya ell
    _desa_pid()
    safata = _engega_safata(api)
    index = os.path.join(AQUI, "web", "index.html")
    finestra = webview.create_window(
        "Musica", index, js_api=api, width=1320, height=860, min_size=(1000, 660),
        background_color="#0e0b16", text_select=True, hidden=bool(amagat and safata))
    api.posa_finestra(finestra)
    from nucli import sistema
    import threading
    try:
        finestra.events.shown += lambda: threading.Thread(target=sistema.prepara_finestra, daemon=True).start()
    except Exception:
        pass
    try:
        finestra.events.closing += lambda: _en_tancar(finestra, safata)
    except Exception:
        pass
    from nucli.feines import GESTOR
    if not GESTOR.ocupat():               # (el .conf de la baixada que ja corre es seu)
        _neteja_temporals()
    magatzem = config.ruta_dades("webview", "x").rsplit(os.sep, 1)[0]
    _neteja_cau_web(magatzem)
    try:
        webview.start(debug=debug, http_server=True, private_mode=False, storage_path=magatzem)
    finally:
        if safata:
            safata.atura()
        GESTOR.atura_tot()
        _esborra_pid()
    return 0


def _text_estat():
    """El que fa el programa, per a la icona de la safata."""
    from nucli.feines import GESTOR
    f = GESTOR.actual
    if f is None or f.estat != "corrent":
        return ""
    pct = " · %d%%" % (100 * f.fet // f.total) if f.total else ""
    n = len([x for x in getattr(GESTOR, "cua", []) or []])
    return "%s%s%s" % (f.titol, pct, " (+%d a la cua)" % n if n else "")


def _engega_safata(api):
    """La icona de la safata (si hi ha pystray). Torna la Safata o None."""
    from nucli import safata as mod
    s = mod.Safata(en_obrir=api._porta_al_davant, en_sortir=lambda: _surt_del_tot(api), text_estat=_text_estat)
    if not s.comenca():
        return None
    api.posa_safata(s)
    return s


def _surt_del_tot(api):
    """Sortir des de la safata: si hi ha feina, pregunta; despres tanca de debo."""
    from nucli import sistema
    from nucli.feines import GESTOR
    f = GESTOR.actual
    if f is not None and f.estat == "corrent":
        if not sistema.pregunta_si_no("Musica", "Hi ha una feina en marxa: %s.\n\nSi surts, s'aturara (el que ja "
                                                "s'ha fet es queda).\n\nVols sortir igualment?" % f.titol):
            return
    _SORTINT[0] = True
    try:
        api._finestra.destroy()
    except Exception:
        os._exit(0)


def _en_tancar(finestra=None, safata=None):
    """Abans de tancar. Amb la safata: s'amaga i tot continua (ronda 12). Sense:
       si hi ha una feina en marxa, pregunta. Tornar False atura el tancament."""
    from nucli import sistema
    from nucli.feines import GESTOR
    if _SORTINT[0]:
        return True
    cfg = config.carrega()
    if safata is not None and safata.activa and cfg["segon_pla"].get("activa", True):
        import threading
        threading.Timer(0.05, finestra.hide).start()      # fora del fil de l'esdeveniment
        if not cfg["segon_pla"].get("avisat"):
            config.actualitza({"segon_pla": {"avisat": True}})
            safata.avisa("Musica continua en segon pla",
                         "Clica la icona del vinil (al costat del rellotge) per tornar-la a obrir. "
                         "Per tancar-lo del tot: clic dret > Sortir del tot.")
        return False
    f = GESTOR.actual
    if f is None or f.estat != "corrent":
        return True
    if f.tipus == "festa":
        text = ("El mode festa esta en marxa: si tanques, les noves peticions ja no es baixaran.\n\n"
                "Vols tancar igualment?")
    else:
        text = ("Hi ha una feina en marxa: %s.\n\nSi tanques, s'aturara (el que ja s'ha fet es queda).\n\n"
                "Vols tancar igualment?" % f.titol)
    return bool(sistema.pregunta_si_no("Musica", text))


def _empremta_web():
    """Una empremta dels fitxers de la finestra (canvia quan s'actualitza el programa)."""
    import hashlib
    h = hashlib.sha1()
    web = os.path.join(AQUI, "web")
    for dp, _dn, fn in sorted(os.walk(web)):
        for n in sorted(fn):
            q = os.path.join(dp, n)
            try:
                st = os.stat(q)
            except OSError:
                continue
            h.update(("%s|%d|%d\n" % (os.path.relpath(q, web), st.st_size, int(st.st_mtime))).encode("utf-8"))
    return h.hexdigest()


def _neteja_cau_web(magatzem):
    """El WebView2 guarda els .js i .css a la memoria cau i, despres d'actualitzar,
       pot seguir fent servir els vells amb el Python nou (ronda 4: Inici penjat i
       MOURE amb la pantalla d'abans). Si la finestra ha canviat, buida la cau."""
    import shutil
    marca = os.path.join(magatzem, "versio_web.txt")
    ara = _empremta_web()
    try:
        abans = open(marca, encoding="utf-8").read().strip()
    except Exception:
        abans = ""
    if abans == ara:
        return
    for dp, dn, _fn in os.walk(magatzem):
        for d in list(dn):
            if d in ("Cache", "Code Cache", "GPUCache", "Service Worker"):
                shutil.rmtree(os.path.join(dp, d), ignore_errors=True)
                dn.remove(d)
    try:
        os.makedirs(magatzem, exist_ok=True)
        with open(marca, "w", encoding="utf-8") as fh:
            fh.write(ara)
    except Exception:
        pass


def _neteja_temporals():
    """Si l'ultima vegada el programa es va tancar de cop, hi poden haver quedat
       .conf temporals del sockseek (amb la contrasenya): fora."""
    try:          # i les alternatives de Qualitat que fa dies que ningu ha triat
        from nucli.qualitat import neteja_alternatives
        neteja_alternatives()
    except Exception:
        pass
    d = os.path.join(config.carpeta_dades(), "tmp")
    if not os.path.isdir(d):
        return
    for n in os.listdir(d):
        if n.startswith(("sockseek_", "musica_")):
            try:
                os.remove(os.path.join(d, n))
            except Exception:
                pass


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:
        import traceback
        traceback.print_exc()
        _missatge_error("Musica", "El programa no s'ha pogut obrir:\n\n%s\n\nTens el detall a:\n%s"
                        % (traceback.format_exc(limit=3)[-600:], config.ruta_dades("errors.log")))
        sys.exit(1)
