# -*- coding: utf-8 -*-
"""
Torna a entrenar el TRADUCTOR del so als estils de DJ (app/nucli/families_so.npz, regla 58).
No forma part del programa: nomes cal si es canvien les FAMILIES de classifica.py o els artistes
d'artistes_per_estil.json. Demana scikit-learn (pip install scikit-learn).

    python3 eines/entrena_traductor.py <carpeta de treball> [--prova N] [--sortida fitxer.npz]

1. De cada artista (Deezer, API publica) es baixen fins a 4 fragments de 30 s, s'escolten amb el model
   d'Essentia i s'esborren: nomes en queda el vector (fragments.json; si es talla, continua on era).
2. Validacio creuada PER ARTISTA (un artista mai es a l'entrenament i a la prova alhora: si no, el
   model "encerta" perque reconeix la veu, no l'estil).
3. Regressio logistica (PCA 200, C = 0.003, families equilibrades) i es desa el .npz.
El catala no s'hi entrena: es una llengua i no un so (nucli/catala.py).
--prova N: nomes N artistes de cada estil (per comprovar que funciona).
"""
import argparse
import base64
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "app"))
_torn, _ultim = threading.Lock(), [0.0]


def deezer(cami):
    for _ in range(4):
        with _torn:                     # 50 consultes cada 5 segons com a molt
            time.sleep(max(0, 0.12 - (time.time() - _ultim[0])))
            _ultim[0] = time.time()
        with urllib.request.urlopen("https://api.deezer.com" + cami, timeout=20) as r:
            d = json.load(r)
        if not d.get("error"):
            return d.get("data") or []
        time.sleep(3)
    return []


def fragments(artista, carpeta, quants=4):
    """[(titol, ones a 16 kHz)] de les cancons mes escoltades de l'artista."""
    from nucli import estils
    from nucli.text import sa
    trobats = [x for x in deezer("/search/artist?limit=10&q=" + urllib.parse.quote(artista)) if sa(x["name"]) == sa(artista)]
    if not trobats:
        return []
    jo, out, vistos = max(trobats, key=lambda x: x["nb_fan"]), [], set()
    for x in deezer("/artist/%d/top?limit=15" % jo["id"]):
        titol = sa(x["title"].split("(")[0]).strip()
        if len(out) >= quants or not x.get("preview") or x["artist"]["id"] != jo["id"] or titol in vistos:
            continue
        vistos.add(titol)
        p = os.path.join(carpeta, "%d.mp3" % x["id"])
        try:
            urllib.request.urlretrieve(x["preview"], p)
            y = estils._audio(p)
        finally:
            if os.path.exists(p):
                os.remove(p)
        if y is not None:
            out.append((x["title"], y))
    return out


def recull(carpeta, artistes):
    import numpy as np
    from nucli import estils
    if not estils.prepara():
        sys.exit("No s'ha pogut preparar el model que escolta (onnxruntime, ffmpeg o internet).")
    ruta = os.path.join(carpeta, "fragments.json")
    fets = {}
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as fh:
            fets = json.load(fh)

    def desa():
        with open(ruta, "w", encoding="utf-8") as fh:
            json.dump(fets, fh, ensure_ascii=False)

    falten = [(k, a) for k, v in artistes.items() for a in v if k + "|" + a not in fets]
    with ThreadPoolExecutor(3) as ex:
        feines = [(k, a, ex.submit(fragments, a, carpeta)) for k, a in falten]
        for i, (k, a, fu) in enumerate(feines, 1):
            try:
                sons = fu.result()
            except Exception as e:      # noqa: BLE001
                print("   ", a, "-", e)
                continue
            fets[k + "|" + a] = [[t, base64.b64encode(estils.prediu(y)[1].astype(np.float16).tobytes()).decode("ascii")]
                                 for t, y in sons]
            if i % 25 == 0 or i == len(feines):
                desa()
                print("   %d de %d artistes" % (i, len(feines)), flush=True)
    desa()
    return fets


def entrena(X, G, noms):
    """(W, b): nota de cada estil = W @ vector + b."""
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = (X - mu) / sd
    P = np.linalg.svd(Z, full_matrices=False)[2][:200].T
    m = LogisticRegression(C=.003, max_iter=400, class_weight="balanced").fit(Z @ P, G)
    ordre = [list(m.classes_).index(k) for k in noms]
    W = (m.coef_[ordre] @ P.T) / sd
    return W, m.intercept_[ordre] - W @ mu


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--prova", type=int, default=0)
    ap.add_argument("--sortida", default=os.path.join(AQUI, "..", "app", "nucli", "families_so.npz"))
    o = ap.parse_args()
    os.makedirs(o.carpeta, exist_ok=True)
    os.environ.setdefault("MUSICA_DADES", os.path.join(os.path.abspath(o.carpeta), "dades"))
    import numpy as np
    from sklearn.model_selection import GroupKFold
    from nucli import classifica
    with open(os.path.join(AQUI, "artistes_per_estil.json"), encoding="utf-8") as fh:
        artistes = json.load(fh)
    artistes = {k: v[:o.prova] if o.prova else v for k, v in artistes.items() if k != "catala"}
    noms = [k for k, _n, _m, _e in classifica.FAMILIES if k in artistes]
    fets = recull(o.carpeta, artistes)
    files = [(k.split("|", 1)[0], k.split("|", 1)[1], v) for k, sons in fets.items() for _t, v in sons]
    X = np.stack([np.frombuffer(base64.b64decode(v), dtype=np.float16) for _g, _a, v in files]).astype(np.float64)
    G, A = np.array([g for g, _a, _v in files]), np.array([a for _g, a, _v in files])
    print("%d fragments de %d artistes" % (len(G), len(set(A))))
    be = 0
    for tr, te in GroupKFold(5).split(X, G, A):
        W, b = entrena(X[tr], G[tr], noms)
        be += (np.array(noms)[(X[te] @ W.T + b).argmax(1)] == G[te]).sum()
    print("Subgenere encertat amb artistes que no havia sentit mai: %.1f%%" % (100.0 * be / len(G)))
    W, b = entrena(X, G, noms)
    np.savez_compressed(o.sortida, W=W.astype(np.float16), b=b.astype(np.float32), families=np.array(noms))
    print("Desat:", o.sortida, os.path.getsize(o.sortida) // 1024, "KB")


if __name__ == "__main__":
    main()
