# -*- coding: utf-8 -*-
"""Com sona cada canco: l'estil reconegut pel SO amb el model Discogs-EffNet d'Essentia
(Music Technology Group, Universitat Pompeu Fabra). Dona la probabilitat de 400 estils de
Discogs ("Electronic---Tech House", "Latin---Reggaeton"...) i un vector de 1280 numeros que
diu a que s'assembla (per buscar les cancons teves que sonen igual).

Llicencia del model: CC BY-NC-SA 4.0 (nomes us no comercial; l'usuari ho fa servir a casa).
Alonso-Jimenez, Serra i Bogdanov, "Music Representation Learning Based on Editorial
Metadata from Discogs", ISMIR 2022.

El model es baixa un cop (18 MB) a <dades>\\models. Corre amb onnxruntime; l'entrada
(espectrograma mel de 96 bandes a 16 kHz) es calcula aqui amb numpy exactament com
TensorflowInputMusiCNN d'Essentia (comprovat contra Essentia el 26/12/2026: la mateixa
sortida amb una diferencia de 6e-6).
"""
import base64
import hashlib
import json
import os
import subprocess
import threading
import urllib.request

from . import biblioteca, config, espectre

BASE_URL = "https://essentia.upf.edu/models/feature-extractors/discogs-effnet/"
MODEL = ("discogs-effnet-bsdynamic-1.onnx", "a280825b334797cf677939db8cd5762c0392aedd0ca6415dbc1cd083f045e43c")
ETIQUETES = ("discogs-effnet-bsdynamic-1.json", "a2e85b2e7372d5f8e0f35bdd6aeae1139f101087d183d0b2fb60b0ea0f01a0ff")
SR = 16000
SEGONS_MAX = 360          # com a molt 6 minuts del mig de la canco
PATCH, SALT = 128, 62     # com Essentia: 128 trames per inferencia, cada 62 trames
MINIM = 0.05              # els estils de menys d'aixo no es desen
VERSIO = 1                # si canvia el calcul, es torna a analitzar

_bloq = threading.Lock()
_ses = [None]
_classes = [None]
_fb = [None]
_tr = [None]


def carpeta():
    d = config.ruta_dades("models")
    os.makedirs(d, exist_ok=True)
    return d


def _ort():
    try:
        import onnxruntime
        return onnxruntime
    except Exception:          # noqa: BLE001
        return None


def disponible():
    """Hi ha el que cal per escoltar (onnxruntime, numpy i ffmpeg)."""
    return _ort() is not None and espectre.disponible()


def per_que_no():
    if _ort() is None:
        return ("falta la llibreria onnxruntime: fes Actualitzar (o suport\\Preparar.bat) "
                "i s'instal.lara sola")
    if not espectre.disponible():
        return "falta ffmpeg o numpy"
    return ""


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _baixa(nom, sha, f=None):
    desti = os.path.join(carpeta(), nom)
    if os.path.isfile(desti) and _sha(desti) == sha:
        return desti
    if f is not None:
        f.say("   Baixo el model que reconeix l'estil pel so (%s, un sol cop)..." % nom)
    tmp = desti + ".part"
    req = urllib.request.Request(BASE_URL + nom, headers={"User-Agent": "MusicaApp/2.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as fh:
        while True:
            b = r.read(1 << 16)
            if not b:
                break
            fh.write(b)
            if f is not None:
                f.comprova()
    if _sha(tmp) != sha:
        os.remove(tmp)
        raise RuntimeError("El model baixat no es el que toca (s'ha tallat la baixada?). Torna-ho a provar.")
    os.replace(tmp, desti)
    return desti


def prepara(f=None):
    """Baixa el model si cal i el carrega. Torna True si es pot fer servir."""
    if _ses[0] is not None:
        return True
    ort = _ort()
    if ort is None or not espectre.disponible():
        return False
    with _bloq:
        if _ses[0] is None:
            m = _baixa(*MODEL, f=f)
            e = _baixa(*ETIQUETES, f=f)
            with open(e, encoding="utf-8") as fh:
                _classes[0] = json.load(fh)["classes"]
            op = ort.SessionOptions()
            op.intra_op_num_threads = max(1, min(4, (os.cpu_count() or 2) - 1))
            _ses[0] = ort.InferenceSession(m, sess_options=op, providers=["CPUExecutionProvider"])
    return True


# ---------------------------------------------------------------------------
#  Entrada del model (igual que TensorflowInputMusiCNN d'Essentia)
# ---------------------------------------------------------------------------
def _banc_mel(np):
    """96 bandes mel (formula de Slaney) de 0 a 8000 Hz, triangles d'area 1 ("unit_tri")."""
    if _fb[0] is not None:
        return _fb[0]
    ls = np.log(6.4) / 27.0
    lm = 1000.0 / (200.0 / 3)

    def hz2mel(f):
        f = np.asarray(f, dtype=float)
        return np.where(f >= 1000, lm + np.log(np.maximum(f, 1e-9) / 1000.0) / ls, f / (200.0 / 3))

    def mel2hz(m):
        m = np.asarray(m, dtype=float)
        return np.where(m >= lm, 1000.0 * np.exp(ls * (m - lm)), m * (200.0 / 3))
    vores = mel2hz(np.linspace(hz2mel(0.0), hz2mel(8000.0), 98))
    freqs = np.arange(257) * SR / 512.0
    F = np.zeros((96, 257))
    for b in range(96):
        l, c, r = vores[b], vores[b + 1], vores[b + 2]
        F[b] = np.maximum(0, np.minimum((freqs - l) / (c - l), (r - freqs) / (r - c))) / ((r - l) / 2.0)
    _fb[0] = F.T.astype(np.float32)          # (257, 96)
    return _fb[0]


def mel(y):
    """Senyal a 16 kHz -> (trames, 96). Trames de 512 cada 256 (la primera centrada al 0),
       finestra de Hann simetrica, espectre de potencia, banc mel i log10(1 + 10000 x)."""
    np = espectre._numpy()
    y = np.asarray(y, dtype=np.float32)
    n = (len(y) + 255) // 256
    pad = np.concatenate([np.zeros(256, np.float32), y, np.zeros(512, np.float32)])
    idx = np.arange(512)[None, :] + 256 * np.arange(n)[:, None]
    fin = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(512) / 511)).astype(np.float32)
    P = np.abs(np.fft.rfft(pad[idx] * fin, axis=1)) ** 2
    return np.log10(1 + 10000 * (P.astype(np.float32) @ _banc_mel(np))).astype(np.float32)


def _audio(p):
    np = espectre._numpy()
    exe = espectre.ffmpeg_exe()
    dur = espectre._durada(p) or 0
    inici = max(0.0, dur / 2 - SEGONS_MAX / 2) if dur > SEGONS_MAX else 0.0
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    try:
        r = subprocess.run([exe, "-v", "error", "-ss", "%.1f" % inici, "-t", str(SEGONS_MAX), "-i", p,
                            "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=180, **kw)
    except Exception:          # noqa: BLE001
        return None
    y = np.frombuffer(r.stdout or b"", dtype=np.float32)
    return y if y.size >= SR * 5 else None


def prediu(y):
    """Senyal -> (probabilitats de 400 estils, vector de 1280): la mitjana de tots els trossos."""
    np = espectre._numpy()
    m = mel(y)
    if len(m) < PATCH:
        m = np.concatenate([m, np.repeat(m[-1:], PATCH - len(m), axis=0)])
    n = (len(m) - PATCH) // SALT + 1
    X = np.stack([m[i * SALT:i * SALT + PATCH] for i in range(n)])
    ses = _ses[0]
    act, emb = ses.run(None, {ses.get_inputs()[0].name: X})
    if act.shape[-1] != 400:
        act, emb = emb, act
    return act.mean(axis=0), emb.mean(axis=0)


def analitza(p):
    """Escolta la canco (si no s'havia fet) i ho desa a la memoria de la biblioteca:
       "st" = {estil: probabilitat} (els de mes de MINIM) i "em" = el vector (float16, base64)."""
    e = biblioteca.info(p)
    if e is None:
        return None
    if e.get("st") is not None and e.get("stv") == VERSIO:
        return e["st"]
    if _ses[0] is None:
        return None
    return _desa(e, _audio(p))


def _desa(e, y):
    np = espectre._numpy()
    if y is None:
        e["st"], e["stv"] = {}, VERSIO     # no es pot escoltar: no ho tornem a provar cada cop
        return {}
    act, emb = prediu(y)
    cl = _classes[0]
    e["st"] = {cl[i]: round(float(act[i]), 3) for i in np.argsort(-act)[:15] if act[i] >= MINIM}
    e["em"] = base64.b64encode(emb.astype(np.float16).tobytes()).decode("ascii")
    e["stv"] = VERSIO
    return e["st"]


def escolta_moltes(paths, comprova=None, cada=None, avis=None):
    """Escolta les que encara no s'han escoltat. Mentre el model n'escolta una, ffmpeg ja
       descodifica les seguents (cada cosa es la meitat del temps): gairebe el doble de rapid.
       comprova(): pot llancar Aturada. cada(fetes, total, path). avis(text) si una falla."""
    import collections
    import itertools
    from concurrent.futures import ThreadPoolExecutor
    if _ses[0] is None:
        return 0
    falten = []
    for p in paths:
        e = biblioteca.info(p)
        if e is not None and not (e.get("st") is not None and e.get("stv") == VERSIO):
            falten.append(p)
    it = iter(falten)
    ex = ThreadPoolExecutor(max_workers=2)
    pend = collections.deque((p, ex.submit(_audio, p)) for p in itertools.islice(it, 3))
    n = 0
    try:
        while pend:
            p, fu = pend.popleft()
            seg = next(it, None)
            if seg is not None:
                pend.append((seg, ex.submit(_audio, seg)))
            if comprova:
                comprova()
            try:
                e = biblioteca.info(p)
                if e is not None:
                    _desa(e, fu.result())
            except Exception as err:      # noqa: BLE001 - una canco que falla no atura res
                if avis:
                    avis("no he pogut escoltar %s: %s" % (os.path.basename(p), err))
            n += 1
            if cada:
                cada(n, len(falten), p)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    return n


def estils(p):
    """El que ja se'n sap (sense escoltar-la): {estil: probabilitat} o None."""
    e = biblioteca.info(p) or {}
    return e.get("st") if e.get("stv") == VERSIO else None


def vector(p):
    """El vector de 1280 (numpy) o None."""
    e = biblioteca.info(p) or {}
    if not e.get("em"):
        return None
    np = espectre._numpy()
    return np.frombuffer(base64.b64decode(e["em"]), dtype=np.float16).astype(np.float32)


def families(p):
    """{familia de classifica.FAMILIES: probabilitat} (suma 1) segons com sona la canco, o {}.
       El TRADUCTOR (families_so.npz) passa del vector del model als estils de DJ. Es una regressio
       logistica entrenada el 27/12/2026 amb 3.588 fragments de 940 artistes coneguts de cada estil
       (eines/entrena_traductor.py). Per que: els noms de Discogs no son els dels DJ (el tech house
       d'ara el model en diu "House", "Bassline" o "Electro House"). Amb artistes que no havia
       sentit mai: subgenere 66% (pels noms de Discogs, 52%), i les notes altes son de fiar."""
    v = vector(p)
    if v is None:
        return {}
    np = espectre._numpy()
    if _tr[0] is None:
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "families_so.npz")) as d:
            _tr[0] = (d["W"].astype(np.float32), d["b"], [str(x) for x in d["families"]])
    W, b, noms = _tr[0]
    if v.size != W.shape[1]:
        return {}
    z = W @ v + b
    z = np.exp(z - z.max())
    return {k: float(x) for k, x in zip(noms, z / z.sum()) if x > 1e-4}


# El mateix nom vol dir coses diferents segons el genere de Discogs que porta al davant
HOMONIMS = {"Rock---Hardcore": "Hardcore Punk", "Electronic---Industrial": "Electro Industrial",
            "Hip Hop---Electro": "Hip Hop", "Rock---Lo-Fi": "Indie Rock", "Hip Hop---Trip Hop": "Trip Hop",
            "Hip Hop---Bass Music": "Trap", "Funk / Soul---Afrobeat": "Funk", "Jazz---Afrobeat": "Funk",
            "Hip Hop---G-Funk": "Rap"}


def etiquetes(st):
    """{estil Discogs: prob} -> {nom de l'estil: pes} per a classifica.familia:
       "Electronic---Tech House" -> "Tech House"; si l'estil no diu res, el genere
       ("Latin", "Hip Hop", "Rock"), menys l'electronica en general (no diu quina)."""
    from .classifica import familia
    out = {}
    for k, v in (st or {}).items():
        gen, _, est = k.partition("---")
        est = HOMONIMS.get(k, est)
        if est and familia(est):
            out[est] = out.get(est, 0) + v
        elif gen and gen != "Electronic" and familia(gen):
            out[gen] = out.get(gen, 0) + v * 0.5
    return out
