# -*- coding: utf-8 -*-
"""
L'empremta d'una gravacio: per saber si dos fitxers son EL MATEIX so, es diguin com es diguin.

Es el metode de Haitsma i Kalker (el que hi ha darrere de molts "quina canco es aquesta"): cada 46 ms
un numero de 32 bits que diu si l'energia puja o baixa entre bandes veines. No canvia si el fitxer es
un mp3 de 128, un flac, mes fluix, o comenca uns segons mes tard. Es comparen trossos de 12 s lliscant
l'un sobre l'altre: el mateix so dona menys d'un 30% de bits diferents; dues cancons diferents, 40-50%.
"""
import os
import sqlite3
import subprocess
import uuid

from . import config, espectre

HZ, FIN, PAS = 5512, 2048, 256
BLOC = 256                 # trames (12 s)
# Mesurat (27/12/2026) amb 93 fragments: la mateixa gravacio recodificada (128, 96 mono, VBR 9, retallada, mes
# fluixa) o d'un altre disc, fins a 0,12; dues cancons, un remix, un directe o un karaoke, mes de 0,36
IGUAL = 0.20               # part de bits diferents


def disponible():
    return espectre.disponible()


def _bits(np, x):
    """Quants bits a 1 (numpy 2 ho porta; amb un de mes vell, una taula)."""
    if hasattr(np, "bitwise_count"):
        return np.bitwise_count(x)
    global _taula
    if _taula is None:
        _taula = np.array([bin(i).count("1") for i in range(65536)], dtype=np.uint8)
    return _taula[x & 0xFFFF] + _taula[x >> 16]


_taula = None


def calcula(path, segons=600):
    """Les trames (uint32) de tota la canco, o None si no es pot sentir."""
    np, exe = espectre._numpy(), espectre.ffmpeg_exe()
    if np is None or not exe:
        return None
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    try:
        p = subprocess.run([exe, "-v", "error", "-t", str(segons), "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", str(HZ),
                            "-f", "s16le", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120, **kw)
    except Exception:          # noqa: BLE001
        return None
    x = np.frombuffer(p.stdout[:len(p.stdout) // 2 * 2], dtype=np.int16).astype(np.float32)
    n = (len(x) - FIN) // PAS + 1
    if n < 40:
        return None
    vora = np.geomspace(300, 2000, 34) * FIN / HZ
    talls = np.round(vora).astype(int)
    fin = np.hanning(FIN).astype(np.float32)
    ultim = int(talls[-1])
    out = np.empty((n, 33), dtype=np.float32)
    for i in range(0, n, 512):
        ids = np.arange(i, min(n, i + 512))[:, None] * PAS + np.arange(FIN)[None, :]
        e = np.abs(np.fft.rfft(x[ids] * fin, axis=1)[:, :ultim]) ** 2
        ac = np.concatenate([np.zeros((len(ids), 1)), np.cumsum(e, axis=1)], axis=1)
        out[i:i + len(ids)] = ac[:, talls[1:]] - ac[:, talls[:-1]]
    d = out[:, :-1] - out[:, 1:]
    bits = (d[1:] - d[:-1]) > 0
    return np.packbits(bits, axis=1).view(np.uint32).ravel()


def _diferents(np, tros, b):
    """La part de bits diferents de 'tros' posat a cada lloc de b (el minim)."""
    n = len(b) - len(tros) + 1
    if n < 1:
        return 1.0
    millor = 1.0
    # primer una de cada 4 trames (de pressa); despres, sencer on ha anat millor
    s4 = tros[::4]
    suma = np.zeros(n, dtype=np.uint32)
    for j, v in enumerate(s4):
        suma += _bits(np, b[j * 4:j * 4 + n] ^ v)
    for k in np.argsort(suma)[:4]:
        millor = min(millor, float(_bits(np, b[k:k + len(tros)] ^ tros).sum()) / (32 * len(tros)))
    return millor


def compara(a, b):
    """0 (el mateix so) .. 0,5 (res a veure): la mitjana dels millors trossos."""
    np = espectre._numpy()
    if a is None or b is None or np is None:
        return None
    if len(a) > len(b):
        a, b = b, a
    m = min(BLOC, len(a))
    llocs = [int((len(a) - m) * x) for x in ((0.5,) if len(a) < 2 * m else (0.2, 0.4, 0.6, 0.8))]
    v = sorted(_diferents(np, a[i:i + m], b) for i in llocs)
    return sum(v[:max(1, len(v) // 2 + 1)]) / max(1, len(v) // 2 + 1) if len(v) > 1 else v[0]


def parelles(empremtes):
    """Quines s'assemblen, sense comparar-les totes amb totes: [(i, j)] de les que comparteixen prou
       trames identiques (encara que es diguin de dues maneres ben diferents)."""
    np = espectre._numpy()
    amb = [(i, np.unique(e)) for i, e in enumerate(empremtes) if e is not None and len(e)]
    if len(amb) < 2:
        return []
    tot = np.concatenate([u for _i, u in amb])
    qui = np.concatenate([np.full(len(u), i, dtype=np.uint32) for i, u in amb])
    ordre = np.argsort(tot, kind="stable")
    tot, qui = tot[ordre], qui[ordre]
    claus = []
    for k in range(1, 9):                       # fins a 8 copies de la mateixa
        m = tot[k:] == tot[:-k]
        claus.append((qui[:-k][m].astype(np.uint64) << np.uint64(32)) | qui[k:][m])
    v, n = np.unique(np.concatenate(claus), return_counts=True)
    return [(int(x >> np.uint64(32)), int(x & np.uint64(0xFFFFFFFF))) for x in v[n >= 8]]


def parelles_de(empremtes, nomes):
    """Com parelles(), pero nomes les que tenen alguna de 'nomes' (indexs): molt mes rapid amb poques noves."""
    np = espectre._numpy()
    noves = [(i, np.unique(empremtes[i])) for i in sorted(nomes) if empremtes[i] is not None and len(empremtes[i])]
    if not noves:
        return []
    tot = np.concatenate([u for _i, u in noves])
    qui = np.concatenate([np.full(len(u), i, dtype=np.int64) for i, u in noves])
    ordre = np.argsort(tot, kind="stable")
    tot, qui = tot[ordre], qui[ordre]
    # filtre: gairebe cap trama de la col.leccio no es a les noves, i aixi no cal ni buscar-la
    def calaix(x):
        return (x.astype(np.uint32) * np.uint32(2654435761)) >> np.uint32(10)
    hi_son = np.zeros(1 << 22, dtype=bool)
    hi_son[calaix(tot)] = True
    out = set()
    for j, e in enumerate(empremtes):
        if e is None or not len(e):
            continue
        u = e[hi_son[calaix(e)]]
        if len(u) < 8:
            continue
        u = np.unique(u)
        a, b = np.searchsorted(tot, u, "left"), np.searchsorted(tot, u, "right")
        trobades = [qui[a[a + k < b] + k] for k in range(8)]
        trobades = np.concatenate(trobades)
        if not len(trobades):
            continue
        ids, n = np.unique(trobades, return_counts=True)
        out |= {(min(int(i), j), max(int(i), j)) for i, x in zip(ids, n) if x >= 8 and i != j}
    return sorted(out)


# ---------------------------------------------------------------------------
#  A disc (empremtes.db): nomes s'escolta cada canco una vegada
# ---------------------------------------------------------------------------
class Magatzem:
    """id -> empremta. L'id el guarda la memoria de la biblioteca ("fp"), que segueix el fitxer."""

    def __init__(self):
        ruta = config.ruta_dades("empremtes.db")
        try:
            self.db = self._obre(ruta)
        except sqlite3.DatabaseError:           # malmes: es torna a fer (nomes costa tornar-les a escoltar)
            os.remove(ruta)
            self.db = self._obre(ruta)

    @staticmethod
    def _obre(ruta):
        db = sqlite3.connect(ruta, timeout=30)
        try:
            db.execute("create table if not exists e (id text primary key, d blob)")
            db.execute("select count(*) from e").fetchone()
        except sqlite3.DatabaseError:
            db.close()
            raise
        return db

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.db.commit()
        self.db.close()

    def treu(self, ident):
        r = self.db.execute("select d from e where id=?", (ident,)).fetchone() if ident else None
        return espectre._numpy().frombuffer(r[0], dtype="uint32") if r else None

    def posa(self, emp):
        ident = uuid.uuid4().hex[:16]
        self.db.execute("insert into e values (?, ?)", (ident, emp.tobytes()))
        return ident

    def neteja(self, vius):
        self.db.executemany("delete from e where id=?", [(i,) for (i,) in self.db.execute("select id from e").fetchall()
                                                        if i not in vius])
