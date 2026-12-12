# -*- coding: utf-8 -*-
"""Segon pla: la icona de la safata i que tancar la finestra no tanqui el programa."""
import sys
import time
import types

import main
from nucli import config, safata


class _Icona:
    def __init__(self, nom, img, titol, menu):
        self.title, self.menu, self.parat, self.avisos = titol, menu, False, []

    def run(self):
        while not self.parat:
            time.sleep(0.01)

    def stop(self):
        self.parat = True

    def update_menu(self):
        pass

    def notify(self, text, titol):
        self.avisos.append((titol, text))


def _pystray_fals(monkeypatch):
    m = types.ModuleType("pystray")

    class MenuItem:
        def __init__(self, text, accio, default=False, enabled=True):
            self.text, self.accio, self.default, self.enabled = text, accio, default, enabled

    class Menu:
        SEPARATOR = object()

        def __init__(self, *items):
            self.items = items
    m.Icon, m.Menu, m.MenuItem = _Icona, Menu, MenuItem
    monkeypatch.setitem(sys.modules, "pystray", m)


class _Finestra:
    def __init__(self):
        self.amagada = False

    def hide(self):
        self.amagada = True


def test_safata_menu_i_estat(monkeypatch):
    _pystray_fals(monkeypatch)
    fets = []
    s = safata.Safata(lambda: fets.append("obre"), lambda: fets.append("surt"), lambda: "Baixant · 40%")
    assert s.comenca() and s.activa
    obre, estat, _sep, surt = s.icona.menu.items
    assert obre.default and not estat.enabled and estat.text(None) == "Baixant · 40%"
    obre.accio(None, None)
    surt.accio(None, None)
    assert fets == ["obre", "surt"]
    time.sleep(0.1)
    assert s.icona.title == "Musica · Baixant · 40%"
    s.atura()
    assert s.icona.parat


def test_sense_pystray_no_hi_ha_safata(monkeypatch):
    monkeypatch.setitem(sys.modules, "pystray", None)
    assert safata.Safata(lambda: 0, lambda: 0, lambda: "").comenca() is False


def test_tancar_amaga_i_avisa_un_cop(monkeypatch):
    _pystray_fals(monkeypatch)
    s = safata.Safata(lambda: 0, lambda: 0, lambda: "")
    s.comenca()
    w = _Finestra()
    assert main._en_tancar(w, s) is False
    time.sleep(0.15)
    assert w.amagada and len(s.icona.avisos) == 1
    assert main._en_tancar(_Finestra(), s) is False and len(s.icona.avisos) == 1   # nomes el primer cop
    config.actualitza({"segon_pla": {"activa": False}})
    assert main._en_tancar(_Finestra(), s) is True                                 # desactivat: tanca
    config.actualitza({"segon_pla": {"activa": True}})
    main._SORTINT[0] = True
    try:
        assert main._en_tancar(_Finestra(), s) is True                             # "Sortir del tot"
    finally:
        main._SORTINT[0] = False
    s.atura()
