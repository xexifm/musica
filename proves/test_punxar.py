# -*- coding: utf-8 -*-
"""Punxar (regla 75): la part de la finestra que es pot provar sola (proves/prova_seleccio.js, amb node)."""
import os
import re
import shutil
import subprocess

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, "..", "app", "web")


@pytest.mark.skipif(not shutil.which("node"), reason="sense node")
def test_triar_cancons_i_mescles():
    r = subprocess.run(["node", os.path.join(AQUI, "prova_seleccio.js")], capture_output=True, text=True, timeout=100)
    assert r.returncode == 0 and "Tot be: 15 mescles, 10 formes de set." in r.stdout, r.stdout + r.stderr


def test_res_de_fora():
    """Ni la web del prototip, ni lletres o scripts d'internet, ni res desat al navegador."""
    for f in os.listdir(os.path.join(WEB, "js")):
        if f.startswith("punxar"):
            s = open(os.path.join(WEB, "js", f), encoding="utf-8").read()
            for x in ("http://", "https://", "iframe", "localStorage", "claude", "fonts.g"):
                assert x not in s.replace("http://www.w3.org/1999/xhtml", ""), "%s: %s" % (f, x)


def test_tot_sota_una_classe_arrel():
    """Els noms de Punxar no xoquen amb els de la resta: al css, tot porta px (o penja de .px)."""
    s = open(os.path.join(WEB, "estil.css"), encoding="utf-8").read().split("/* --- Punxar", 1)[1].split("*/", 1)[1]
    for regla in re.sub(r"/\*.*?\*/|@media[^{]*\{", "", s, flags=re.S).split("}"):
        for sel in regla.split("{")[0].split(","):
            sel = re.sub(r"\([^)]*\)?", "", sel).strip()
            assert not sel or ".px" in sel or sel.startswith("#p") or sel.endswith(")"), sel
