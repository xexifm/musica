#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""El sockseek fals del simulador: busca al que comparteixen els usuaris de mon.json amb les normes de
Soulseek (hi han de ser totes les paraules), respecta --banned-users i --min-bitrate, i nomes deixa UNA
connexio per usuari (si n'hi ha dues alhora, ho escriu a dobles.txt: es un error del programa)."""
import csv
import json
import os
import re
import shutil
import sys
import time
import unicodedata

D = os.environ["SIM_DIR"]
a = sys.argv[1:]
mon = json.load(open(os.path.join(D, "mon.json"), encoding="utf-8"))
mode = open(os.path.join(D, "mode.txt")).read().strip() if os.path.exists(os.path.join(D, "mode.txt")) else ""
lent = float(open(os.path.join(D, "lent.txt")).read()) if os.path.exists(os.path.join(D, "lent.txt")) else 0
val = lambda o, d="": a[a.index(o) + 1] if o in a else d      # noqa: E731
conf = open(val("-c"), encoding="utf-8").read()
assert "password = secret" in conf, "el .conf no porta la contrasenya"
di = lambda *x: print(*x, flush=True)      # noqa: E731
pany = os.path.join(D, "connectat")
try:
    os.close(os.open(pany, os.O_CREAT | os.O_EXCL))
except FileExistsError:
    try:
        viu = int(open(pany).read() or 0)
        os.kill(viu, 0)
        open(os.path.join(D, "dobles.txt"), "a").write("%s\n" % " ".join(a[:3]))
    except (OSError, ValueError):
        pass
open(pany, "w").write(str(os.getpid()))


def surt(codi=0):
    try:
        os.remove(pany)
    except OSError:
        pass
    sys.exit(codi)


# com el servidor de debo: qui hi entra massa cops seguits es queda una estona sense resposta (bloqueig.txt: "20 160")
if os.path.exists(os.path.join(D, "bloqueig.txt")):
    n, seg = map(float, open(os.path.join(D, "bloqueig.txt")).read().split())
    ent_f = os.path.join(D, "entrades.txt")
    abans = [float(x) for x in open(ent_f)] if os.path.exists(ent_f) else []
    open(ent_f, "a").write("%s\n" % time.time())
    if len([x for x in abans if time.time() - x < seg]) >= n:
        mode = "servidor"
if mode == "contrasenya":
    di("[error] Login failed: INVALIDPASS")
    surt(3)
if mode == "servidor":
    for _ in range(400):
        di("[error] [soulseek] Failed to ensure Soulseek connection and login: System.TimeoutException")
        time.sleep(0.2)
    surt(1)
di("[soulseek] Logged in as jo")


def par(s):
    s = unicodedata.normalize("NFC", s).lower()
    return [w for w in re.sub(r"[\W_]+", " ", s).split() if w]


bandejats = set(val("--banned-users").split(",")) if "--banned-users" in a else set()
minim = int(val("--min-bitrate", "0"))
out = val("-o", ".")


def busca(q, dur=0, estricte=False):
    """Soulseek: totes les paraules a la ruta. (Els accents compten: "titi" no troba "Tití".)"""
    vol = par(q)
    res = [f for f in mon if vol and all(w in par(f["ruta"]) for w in vol) and f["u"] not in bandejats and f["br"] >= minim]
    if estricte and dur:
        res = [f for f in res if abs(f["dur"] - dur) <= 3] or [f for f in res if abs(f["dur"] - dur) <= 15]
    return sorted(res, key=lambda f: abs(f["dur"] - dur) if dur else 0)


def baixa(f, etiq):
    os.makedirs(out, exist_ok=True)
    nom = f["ruta"].split("\\")[-1]
    desti = os.path.join(out, nom)
    k = 1
    while os.path.exists(desti):
        k += 1
        desti = os.path.join(out, "%s (%d).mp3" % (nom[:-4], k))
    di("[001] SongJob: downloading: %s: %s\\%s" % (etiq, f["u"], f["ruta"]))
    time.sleep(lent)
    shutil.copy(f["base"], desti + ".incomplete")
    if f["art"] or f["tit"]:
        try:
            from mutagen.id3 import ID3, TIT2, TPE1, TCON, COMM, TALB
            t = ID3()
            t.add(TIT2(encoding=3, text=f["tit"])); t.add(TPE1(encoding=3, text=f["art"])); t.add(TCON(encoding=3, text="Baixat"))
            t.add(TALB(encoding=3, text="www.webdemusica.com")); t.add(COMM(encoding=3, lang="eng", desc="", text="spam"))
            if "trencat" not in f["base"]:
                t.save(desti + ".incomplete", v2_version=3)
        except Exception as e:      # noqa: BLE001
            di("tags?", e)
    os.replace(desti + ".incomplete", desti)
    di("[001] SongJob: succeeded: %s: %s\\%s" % (etiq, f["u"], f["ruta"]))


ent = a[0]
if "--print" in a:
    time.sleep(lent / 4)
    di("Results:")
    for q in [x.strip().strip('"') for x in open(ent, encoding="utf-8")] if "--input-type=list" in a else [ent]:
        res = busca(q)
        di(json.dumps([{"User": {"Username": f["u"], "UploadSpeed": 1.5, "HasFreeUploadSlot": f["lliure"]},
                        "File": {"Filename": f["ruta"], "Size": 40000 * f["dur"], "Bitrate": f["br"], "Length": f["dur"]}} for f in res]))
elif ent.startswith("slsk://") or "--input-type=list" in a:
    from urllib.parse import unquote
    for l in [ent] if ent.startswith("slsk://") else [x.strip().strip('"') for x in open(ent, encoding="utf-8")]:
        parts = [unquote(p) for p in l[7:].split("/")]
        f = next((f for f in mon if f["u"] == parts[0] and f["ruta"].split("\\") == parts[1:]), None)
        if f:
            baixa(f, l)
        else:
            di("Not found")
elif ent.endswith(".csv"):
    for r in csv.DictReader(open(ent, encoding="utf-8-sig")):
        etiq = "%s - %s" % (r["Artist"], r["Title"])
        di("Searching: %s" % etiq)
        res = busca("%s %s" % (r["Artist"], r["Title"]), int(r["Length"] or 0), True)
        if res:
            baixa(res[0], etiq)
        else:
            di("No search results: %s" % etiq)
else:
    res = busca(ent)
    if res:
        baixa(res[0], ent)
    else:
        di("No search results")
surt()
