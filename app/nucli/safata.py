# -*- coding: utf-8 -*-
"""
Icona a la safata de Windows (al costat del rellotge), ronda 12.

En tancar la finestra el programa continua en segon pla: les feines segueixen,
la baixada programada i el mode festa tambe. Des de la icona: obrir la finestra
(doble clic) o sortir del tot. Fa servir pystray; si no hi es (una instal.lacio
d'abans de la ronda 12 sense Actualitzar.bat), no hi ha safata i tancar la
finestra tanca el programa, com abans.
"""
import threading
import time

from . import sistema


class Safata:
    def __init__(self, en_obrir, en_sortir, text_estat):
        self.en_obrir = en_obrir          # () -> None
        self.en_sortir = en_sortir        # () -> None
        self.text_estat = text_estat      # () -> "Baixant 7 cancons · 40%" o ""
        self.icona = None
        self._viu = False

    def comenca(self):
        try:
            import pystray
            from PIL import Image
        except Exception:
            return False
        try:
            img = Image.open(sistema.icona())
            estat = lambda _i: self.text_estat() or "Res en marxa"   # noqa: E731
            menu = pystray.Menu(
                pystray.MenuItem("Obrir Musica", lambda _i, _m: self.en_obrir(), default=True),
                pystray.MenuItem(estat, None, enabled=False),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Sortir del tot", lambda _i, _m: self.en_sortir()))
            self.icona = pystray.Icon("Musica", img, "Musica", menu)
            threading.Thread(target=self.icona.run, daemon=True, name="safata").start()
            self._viu = True
            threading.Thread(target=self._bucle, daemon=True, name="safata-estat").start()
            return True
        except Exception:
            self.icona = None
            return False

    @property
    def activa(self):
        return self._viu and self.icona is not None

    def _bucle(self):
        abans = None
        while self._viu:
            t = self.text_estat()
            if t != abans:
                abans = t
                try:
                    self.icona.title = ("Musica · " + t if t else "Musica")[:120]
                    self.icona.update_menu()
                except Exception:
                    pass
            time.sleep(3)

    def avisa(self, titol, text):
        """Un globus de la safata (si no es pot, la notificacio de Windows de sempre)."""
        try:
            self.icona.notify(text, titol)
        except Exception:
            sistema.notifica_fons(titol, text)

    def atura(self):
        self._viu = False
        try:
            if self.icona:
                self.icona.stop()
        except Exception:
            pass
