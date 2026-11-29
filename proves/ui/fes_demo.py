# -*- coding: utf-8 -*-
"""
Fa una DEMO de la finestra en un sol fitxer .html, amb dades d'exemple
(proves/ui/mock_api.js en lloc del Python). S'obre amb qualsevol navegador i
serveix per ensenyar-la o passar-la a una eina de disseny (Claude Design...).

    python3 proves/ui/fes_demo.py [sortida.html]

No porta cap dada de l'usuari: les llistes, cancons i carpetes son inventades.
"""
import base64
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(AQUI, "..", "..", "app", "web")


def llegeix(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


def script(codi):
    # un "</script" dins del codi tancaria l'etiqueta abans d'hora
    return "<script>\n" + codi.replace("</script", "<\\/script") + "\n</script>"


def demo():
    html = llegeix(WEB, "index.html")
    html = html.replace('<link rel="stylesheet" href="estil.css">', "<style>\n" + llegeix(WEB, "estil.css") + "\n</style>")
    logo = os.path.join(WEB, "logo.svg")
    if os.path.isfile(logo):
        b64 = base64.b64encode(open(logo, "rb").read()).decode("ascii")
        html = html.replace('href="logo.svg"', 'href="data:image/svg+xml;base64,%s"' % b64)
    html = html.replace("<title>Musica</title>", "<title>Musica (demo)</title>")
    noms = re.findall(r'<script src="(js/[^"]+)"></script>', html)
    assert noms, "no trobo els <script> de la finestra"
    primer = True
    for n in noms:
        codi = script(llegeix(WEB, n))
        if primer:                       # l'API simulada, abans de la finestra
            codi = script(llegeix(AQUI, "mock_api.js")) + "\n" + codi
            primer = False
        html = html.replace('<script src="%s"></script>' % n, codi, 1)
    return html


if __name__ == "__main__":
    sortida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "Musica-demo.html")
    with open(sortida, "w", encoding="utf-8") as fh:
        fh.write(demo())
    print(sortida)
