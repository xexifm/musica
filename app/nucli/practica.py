# -*- coding: utf-8 -*-
"""Punxar > Practicar (regla 75): com portes cada mescla, les tasques del pla de 4 setmanes i el diari.

Tot a practica.json, a la carpeta de dades: sobreviu a les actualitzacions. El contingut (quines mescles i quines
tasques hi ha) es a app/web/js/punxar_dades.js; aqui nomes es desa el que marques, pel seu id.
"""
import re
import time
import uuid

from . import config

GRAUS = 4                # 0 no l'he provat, 1 l'estic practicant, 2 em surt a casa, 3 l'he fet en directe


def _ruta():
    return config.ruta_dades("practica.json")


def _buit():
    return {"tec": {}, "pla": {}, "diari": []}


def _net(d):
    """El que hi ha al fitxer, encara que algu l'hagi tocat a ma: el que no s'enten, fora."""
    d = d if isinstance(d, dict) else {}
    tec = {str(k): int(v) for k, v in (d.get("tec") or {}).items() if v in range(1, GRAUS)}
    diari = [x for x in d.get("diari") or [] if isinstance(x, dict) and x.get("id") and re.match(r"\d{4}-\d\d-\d\d$", str(x.get("dia")))]
    return {"tec": tec, "pla": {str(k): True for k, v in (d.get("pla") or {}).items() if v},
            "diari": sorted(diari, key=lambda x: (x["dia"], x.get("quan") or 0), reverse=True)}


def tot():
    return _net(config.llegeix_json(_ruta(), _buit()))


def grau(tec, g):
    """Com portes una mescla (0 a 3)."""
    with config.canvia_json(_ruta(), _buit()) as d:
        d.setdefault("tec", {})[str(tec)] = max(0, min(GRAUS - 1, int(g)))
    return tot()


def tasca(id_, feta):
    with config.canvia_json(_ruta(), _buit()) as d:
        d.setdefault("pla", {})[str(id_)] = bool(feta)
    return tot()


def apunta(e):
    """Una entrada del diari {dia, min, tec, nota}. Amb id (desfer un esborrat) torna a ser la mateixa."""
    dia = str(e.get("dia") or "")
    try:
        time.strptime(dia, "%Y-%m-%d")
    except ValueError:
        raise RuntimeError("Tria el dia.")
    try:
        minuts = int(float(str(e.get("min")).replace(",", ".")))
    except (TypeError, ValueError):
        minuts = 0
    if not 1 <= minuts <= 1440:
        raise RuntimeError("Escriu quants minuts has practicat.")
    x = {"id": str(e.get("id") or uuid.uuid4().hex[:12]), "dia": dia, "min": minuts, "tec": str(e.get("tec") or ""),
         "nota": str(e.get("nota") or "").strip()[:2000], "quan": e.get("quan") or time.time()}
    with config.canvia_json(_ruta(), _buit()) as d:
        d["diari"] = [y for y in d.get("diari") or [] if y.get("id") != x["id"]] + [x]
        if x["tec"] and x["tec"] != "set" and not d.setdefault("tec", {}).get(x["tec"]):
            d["tec"][x["tec"]] = 1           # si l'has practicat, ja no es "no l'he provat"
    return tot()


def treu(id_):
    with config.canvia_json(_ruta(), _buit()) as d:
        d["diari"] = [y for y in d.get("diari") or [] if y.get("id") != id_]
    return tot()
