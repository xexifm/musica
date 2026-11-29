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


def _registre_errors():
    """Amb pythonw no hi ha consola: els errors van a errors.log (carpeta de dades)."""
    if sys.stderr is not None and getattr(sys.stderr, "isatty", lambda: False)():
        return
    try:
        p = config.ruta_dades("errors.log")
        if os.path.exists(p) and os.path.getsize(p) > 512 * 1024:
            os.replace(p, p + ".vell")
        fh = open(p, "a", encoding="utf-8", buffering=1)
        import time
        fh.write("\n==== %s  %s\n" % (time.strftime("%d/%m/%Y %H:%M:%S"), " ".join(sys.argv)))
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
        from api import mode_automatic
        f = mode_automatic()
        return 0 if f.estat != "error" else 1

    if instancia.envia({"accio": "mostra"}):
        return 0
    return obre_finestra(debug="--debug" in args)


def obre_finestra(debug=False):
    try:
        import webview
    except ImportError:
        _missatge_error("Musica", "Falta la llibreria pywebview.\nObre el programa amb Musica.bat perque "
                                  "s'instal.li sola.")
        return 1
    from api import Api
    api = Api()
    servidor = instancia.Servidor(api.rep_missatge)
    if not servidor.comenca():
        # algu se'ns ha avancat: li passem el missatge
        instancia.envia({"accio": "mostra"})
        return 0
    _desa_pid()
    index = os.path.join(AQUI, "web", "index.html")
    finestra = webview.create_window(
        "Musica", index, js_api=api, width=1320, height=860, min_size=(1000, 660),
        background_color="#0e0b16", text_select=True)
    api.posa_finestra(finestra)
    from nucli import sistema
    import threading
    try:
        finestra.events.shown += lambda: threading.Thread(target=sistema.prepara_finestra, daemon=True).start()
    except Exception:
        pass
    try:
        finestra.events.closing += _en_tancar
    except Exception:
        pass
    _neteja_temporals()
    try:
        webview.start(debug=debug, http_server=True, private_mode=False,
                      storage_path=config.ruta_dades("webview", "x").rsplit(os.sep, 1)[0])
    finally:
        from nucli.feines import GESTOR
        GESTOR.atura_tot()
        _esborra_pid()
    return 0


def _en_tancar():
    """Abans de tancar: si hi ha una feina en marxa, pregunta. Tornar False atura el tancament."""
    from nucli import sistema
    from nucli.feines import GESTOR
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
