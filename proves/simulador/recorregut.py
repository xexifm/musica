# -*- coding: utf-8 -*-
"""
El cami sencer amb el programa de debo i el mon simulat: Posa'm al dia -> Per triar -> Revisar les noves
-> 2 Musica -> rekordbox.xml -> llistes DJ -> Duplicats. Acaba amb codi 1 si algun pas falla.
    python3 proves/simulador/recorregut.py CARPETA_BUIDA
"""
import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import servidor                      # noqa: E402

sim = os.path.abspath(sys.argv[1])
api, net = servidor.prepara(sim, audio=os.environ.get("SIM_AUDIO"))
from nucli import config             # noqa: E402

malament = []


def ok(nom, cond, x=""):
    print("%s %s %s" % ("OK " if cond else "MAL", nom, x), flush=True)
    if not cond:
        malament.append(nom)


def fes(tipus, params=None, maxim=60):
    r = api.comenca(tipus, params or {})
    t0 = time.time()
    while time.time() - t0 < maxim:
        e = api.feina(r["id"])
        json.dumps(e, allow_nan=False)           # el que viatja a la finestra ha de ser JSON de debo
        if e["estat"] not in ("corrent", "en_cua", "pausada"):
            break
        time.sleep(0.05)
    ok(tipus, e["estat"] == "fet", e["error"])
    return e["resultat"] or {}


config.actualitza({"classificacio": {"generes": [
    {"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]}], "families": ["house"]},
    {"nom": "Pop", "subgeneres": [], "families": ["pop"]}]}})
api.desa_seleccio(["plMEVA0000000000000001", "plMEVA0000000000000002"])
r = fes("al_dia")
ok("n'ha baixat la majoria", len(r["fets"]) >= 6, len(r["fets"]))
for g in api.per_triar():
    fes("tria_opcio", {"path": g["opcions"][0]["path"]})
r = fes("noves")
fes("noves_aplica", {"decisions": [{"path": x["path"], "genere": "Tech House", "energia": "+3", "moure": True} for x in r["files"]]})
col = glob.glob(os.path.join(sim, "MUSICA", "2 M*", "*.mp3"))
ok("son a 2 Musica", len(col) >= 6, len(col))
xml = open(glob.glob(os.path.join(sim, "MUSICA", "*.xml"))[0], encoding="utf-8").read()
ok("i al rekordbox.xml", xml.count("<TRACK ") >= len(col))
r = fes("compara", {"ids": ["plMEVA0000000000000001"]})
fetes = {os.path.basename(p) for p in col}
ok("i ja no falten", len(r["llistes"][0]["falten"]) <= 2, [t["title"] for t in r["llistes"][0]["falten"]])
d = fes("llistes_dj")
ok("llistes DJ", len(d["cancons"]) == len(col), len(d["cancons"]))
fes("llistes_dj_crea", {"llistes": [{"genere": "House", "ids": [c["id"] for c in d["cancons"] if c.get("id")]}]})
ok("la llista es a Spotify", any(v["name"] == "DJ House" and len(v["t"]) >= 5 for v in net.llistes.values()))
fes("tauler")
fes("duplicats", {"quina": ["coleccio", "noves"]})
ok("una sola connexio a Soulseek", not os.path.exists(os.path.join(sim, "dobles.txt")))
sys.exit(1 if malament else 0)
