# -*- coding: utf-8 -*-
"""
Musica - Spotify + Soulseek.   Punt d'entrada.

    pythonw main.py                       obre la finestra (o porta al davant la que hi ha)
    pythonw main.py --auto                baixada programada (sense finestra)
    pythonw main.py --eina qualitat F...  envia fitxers a la Safata (des de Mp3tag)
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


def _posa_icona(finestra):
    ico = os.path.join(config.ARREL_PROGRAMA, "suport", "musica.ico")
    if os.name != "nt" or not os.path.isfile(ico):
        return
    try:                                    # WinForms (el que fa servir pywebview a Windows)
        import clr  # noqa: F401
        from System.Drawing import Icon
        finestra.native.Icon = Icon(ico)
        return
    except Exception:
        pass
    try:                                    # pla B: API de Windows
        import ctypes
        hwnd = ctypes.windll.user32.FindWindowW(None, finestra.title)
        if hwnd:
            for mida, tipus in ((16, 0), (32, 1)):
                h = ctypes.windll.user32.LoadImageW(None, ico, 1, mida, mida, 0x10)
                ctypes.windll.user32.SendMessageW(hwnd, 0x80, tipus, h)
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


def main(argv):
    _identitat_windows()
    args = list(argv)

    if "--crea-acces" in args:
        from nucli import sistema
        ok, err = sistema.crea_acces_directe()
        if not ok:
            _missatge_error("Musica", "No he pogut crear l'acces directe:\n" + err)
        return 0 if ok else 1

    if "--eina" in args:
        i = args.index("--eina")
        eina = args[i + 1] if i + 1 < len(args) else "safata"
        fitxers = [os.path.abspath(a) for a in args[i + 2:] if not a.startswith("--")]
        msg = {"accio": "safata", "eina": eina, "fitxers": fitxers}
        if instancia.envia(msg):
            return 0
        # no hi ha finestra oberta: l'obrim i li passem els fitxers
        return obre_finestra(primer_missatge=msg, debug="--debug" in args)

    if "--auto" in args:
        if instancia.envia({"accio": "auto"}):
            return 0
        from api import mode_automatic
        f = mode_automatic()
        return 0 if f.estat != "error" else 1

    if instancia.envia({"accio": "mostra"}):
        return 0
    return obre_finestra(debug="--debug" in args)


def obre_finestra(primer_missatge=None, debug=False):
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
        instancia.envia(primer_missatge or {"accio": "mostra"})
        return 0
    if primer_missatge:
        api.rep_missatge(primer_missatge)
    _desa_pid()
    index = os.path.join(AQUI, "web", "index.html")
    finestra = webview.create_window(
        "Musica", index, js_api=api, width=1320, height=860, min_size=(1000, 660),
        background_color="#0e0b16", text_select=True)
    api.posa_finestra(finestra)
    try:
        finestra.events.shown += lambda: _posa_icona(finestra)
    except Exception:
        pass
    try:
        webview.start(debug=debug, http_server=True, private_mode=False,
                      storage_path=config.ruta_dades("webview", "x").rsplit(os.sep, 1)[0])
    finally:
        _esborra_pid()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
