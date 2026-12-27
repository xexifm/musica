#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Un sockseek de mentida per a les proves (fa el paper de sockseek.exe).
  - entrada CSV:      "baixa" cada canco copiant FALS_BO (o FALS_TALLAT si el
                      titol porta 'fake') a la carpeta -o, com 'Artista - Titol.mp3'.
                      Les que porten 'notrobada' no es baixen.
  - --print json-all: escriu resultats en JSON.
  - consulta de text: baixa FALS_BO (per al reintent de les tallades).
"""
import csv
import json
import os
import shutil
import sys

a = sys.argv[1:]
entrada = a[0]
out = a[a.index("-o") + 1] if "-o" in a else "."
conf = a[a.index("-c") + 1] if "-c" in a else ""
assert conf and "password = secret" in open(conf, encoding="utf-8").read(), "el .conf temporal no porta la contrasenya"
bo, tallat = os.environ["FALS_BO"], os.environ["FALS_TALLAT"]
if os.environ.get("FALS_FALLA"):
    print("Login failed: INVALIDPASS")
    sys.exit(3)

compte = os.environ.get("FALS_ENTRADES")     # cada execucio = una entrada a Soulseek
if compte:
    with open(compte, "a", encoding="utf-8") as fh:
        fh.write(" ".join(a[:2]) + "\n")
    print("[soulseek] Logging in as jo..", flush=True)
    bloqueig = os.environ.get("FALS_BLOQUEIG")            # "2,3": les entrades 2 i 3 no tenen resposta
    if bloqueig and str(len(open(compte, encoding="utf-8").readlines())) in bloqueig.split(","):
        import time
        while True:
            print("[error] [soulseek] Failed to ensure Soulseek connection and login: System.TimeoutException: "
                  "The wait timed out after 5000 milliseconds", flush=True)
            time.sleep(0.1)

if os.environ.get("FALS_SENSE"):            # el servidor no respon a l'entrada (report 27/12): ho prova sempre
    import time
    while True:
        print("[soulseek] Logging in as jo..", flush=True)
        print("[error] [soulseek] Failed to ensure Soulseek connection and login: System.TimeoutException: "
              "The wait timed out after 5000 milliseconds", flush=True)
        print("[warn] [soulseek] Connection lost. Retrying in 8s...", flush=True)
        time.sleep(0.1)

if "--print" in a:
    # uns quants resultats: tres de diferents i un de repetit (amb numero de pista)
    print("log que no es json")
    cerques = [entrada]
    if "--input-type=list" in a:            # unes quantes cerques alhora: una llista JSON per cadascuna
        if os.environ.get("FALS_SENSE_LLISTES"):
            print("[]" if os.environ["FALS_SENSE_LLISTES"] == "buit" else "Unknown input type: list")
            sys.exit(0)
        cerques = [l.strip().strip('"') for l in open(entrada, encoding="utf-8")]
    for entrada in cerques:
        noms = [entrada, entrada + " (Extended Mix)", entrada + " (Pep Remix)", "01 - " + entrada]
        print(json.dumps([{"User": {"Username": u, "UploadSpeed": 1.5, "HasFreeUploadSlot": True},
                           "File": {"Filename": "Music\\%s\\%s.mp3" % (u, n), "Size": 9000000, "Bitrate": 320, "Length": 0}}
                          for u, n in zip(["pep", "anna", "joan", "marta"], noms)]))
    sys.exit(0)

if "--input-type=list" in a:                # uns quants resultats concrets, en una sola connexio
    from urllib.parse import unquote
    if os.environ.get("FALS_SENSE_LLISTES"):
        print("Unknown input type: list")
        sys.exit(1)
    cua = False
    for l in open(entrada, encoding="utf-8"):
        assert l.startswith('"slsk://') and l.rstrip().endswith('"'), l
        nom = unquote(l.strip().strip('"').split("/")[-1])
        print("[002] SongJob: downloading: " + nom)
        if "cuaplena" in l:                     # a la cua d'algu: ni arriba ni falla
            cua = True
            continue
        if "noarriba" in l:
            print("[002] SongJob: failed [All downloads failed]: " + nom)
            continue
        shutil.copy(tallat if "tallada" in nom.lower() else bo, os.path.join(out, nom))
        print("[002] SongJob: succeeded: " + nom)
    if cua:
        import time
        sys.stdout.flush()
        time.sleep(3600)
    sys.exit(0)

if entrada.startswith("slsk://"):           # un resultat concret: el fitxer amb el seu nom
    from urllib.parse import unquote
    os.makedirs(out, exist_ok=True)
    nom = unquote(entrada.rstrip("/").split("/")[-1])
    if "noarriba" in entrada:
        print("[002] SongJob: failed [All downloads failed]: " + nom)
        sys.exit(1)
    shutil.copy(bo, os.path.join(out, nom))
    print("Succeeded")
    sys.exit(0)

os.makedirs(out, exist_ok=True)
if entrada.lower().endswith(".csv"):
    with open(entrada, encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if "notrobada" in r["Title"].lower():
                print("Not found: %s - %s" % (r["Artist"], r["Title"]))
                continue
            if "penja" in r["Title"].lower():          # una baixada que no acaba mai (report 22/12)
                print("[058] SongJob: downloading: %s - %s: usuari_lent\\x.mp3" % (r["Artist"], r["Title"]), flush=True)
                import time
                time.sleep(3600)
            bandejats = a[a.index("--banned-users") + 1].split(",") if "--banned-users" in a else []
            orig = tallat if "fake" in r["Title"].lower() and "usuari_dolent" not in bandejats else bo
            if "tallada" in r["Title"].lower():            # tothom la te tallada
                orig = tallat
            print("Downloading: %s - %s from 'usuari_%s'" % (r["Artist"], r["Title"], "dolent" if orig == tallat else "bo"))
            # 'nomestrany': el fitxer es diu d'una altra manera (com "03.-Amante bandido.mp3");
            # nomes el "succeeded" del sockseek diu de quina canco es
            nom = "03.-pista rara.mp3" if "nomestrany" in r["Title"].lower() else "%s - %s.mp3" % (r["Artist"], r["Title"])
            shutil.copy(orig, os.path.join(out, nom))
            print("[009] SongJob: succeeded: %s - %s: usuari_%s\\Musica\\%s"
                  % (r["Artist"], r["Title"], "dolent" if orig == tallat else "bo", nom))
else:
    # reintent d'una canco: la font dolenta (la del lot) torna a donar la tallada si no
    # l'han bandejada (--banned-users)
    bandejats = a[a.index("--banned-users") + 1].split(",") if "--banned-users" in a else []
    if "fake" in entrada.lower() and "usuari_dolent" not in bandejats:
        print("Downloading: %s from 'usuari_dolent'" % entrada)
        shutil.copy(tallat, os.path.join(out, "%s.mp3" % entrada))
    else:
        print("Downloading: %s from 'usuari_bo'" % entrada)
        shutil.copy(bo, os.path.join(out, "%s.mp3" % entrada))
