# -*- coding: utf-8 -*-
"""
Analisi de l'espectre d'un fitxer d'audio per detectar cancons "fake":
les que diuen 320 kbps pero en realitat venen d'un 128/160/192 recodificat
i tenen l'espectre tallat (brick-wall lowpass) a 15-17 kHz.

Com ho mesura (be, aixo es important):
  Un codificador mp3 de baixa qualitat talla en sec totes les frequencies per
  sobre d'un punt: per sobre nomes hi queda el soroll de fons. La feina es
  trobar aquesta "paret". NO serveix mirar on cau l'energia respecte del pic
  (el pic sol ser un greu fortissim, i una gravacio antiga te els aguts fluixos
  pero REALS fins a 20 kHz). El que fem es:
    1) mitjana de l'espectre en tot un troc de la canco,
    2) agrupar en bandes amples (per no fer cas de pics aillats),
    3) mesurar el soroll de fons (la banda de 21-22 kHz, per sobre de
       qualsevol tall real),
    4) el tall = la frequencia mes alta que encara sobresurt clarament del
       soroll (marge fix). Aixi un greu fort no enganya i un agut fluix pero
       real (com el de Volare) es compta.

Fa servir ffmpeg (per descodificar) i numpy (per la FFT). Si no hi son,
'disponible()' torna False i la resta del programa se salta la comprovacio.

Ve tal qual del sistema antic (on ja s'havia afinat amb la col.leccio real).
Es pot cridar sol:   python espectre.py --khz "<fitxer>"
"""
import os, sys, shutil, subprocess

# --- Parametres de mesura -------------------------------------------------
MIN_TALL_KHZ_DEFECTE = 19.0   # llindar per a la CLI --check (l'app en pot passar un altre)
SEGONS   = 60     # quants segons del centre analitzem
FINESTRA = 8192   # mida de la FFT
BANDA_HZ = 250.0  # amplada de les bandes (suavitza pics i soroll)
MARGE_DB = 13.0   # quant ha de sobresortir del soroll perque compti com a senyal
SOROLL_HZ = 21000 # per sobre d'aixo hi ha nomes soroll (cap mp3 no hi arriba)
RUN_BANDES = 4    # bandes contigues que han d'estar amunt (evita pics aillats)

_np = None
def _numpy():
    global _np
    if _np is None:
        try:
            import numpy
            _np = numpy
        except Exception:
            _np = False
    return _np or None

_ffmpeg = None
def ffmpeg_exe():
    """Ruta a l'ffmpeg: primer el del sistema, si no el que porta imageio-ffmpeg."""
    global _ffmpeg
    if _ffmpeg is not None:
        return _ffmpeg or None
    exe = shutil.which("ffmpeg")
    if not exe:
        try:
            import imageio_ffmpeg
            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            exe = None
    _ffmpeg = exe or False
    return exe

def disponible():
    """True nomes si tenim ffmpeg i numpy; si no, la deteccio se salta."""
    return bool(ffmpeg_exe()) and _numpy() is not None

# --- Durada (per triar el troc del centre) --------------------------------
def _durada(path):
    try:
        from mutagen import File as MFile
        a = MFile(path)
        return float(getattr(a.info, "length", 0) or 0)
    except Exception:
        return 0.0

# --- Mesura principal -----------------------------------------------------
def talla_khz(path):
    """Frequencia (en kHz) on s'acaba l'energia real del fitxer: la "paret".
       Torna None si no es pot mesurar (sense ffmpeg/numpy, silenci, error)."""
    np = _numpy()
    exe = ffmpeg_exe()
    if np is None or not exe:
        return None

    dur = _durada(path)
    inici = max(0.0, dur / 2.0 - SEGONS / 2.0) if dur else 0.0

    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    cmd = [exe, "-v", "error", "-ss", "%.2f" % inici, "-t", str(SEGONS),
           "-i", path, "-ac", "1", "-ar", "44100", "-f", "f32le", "-"]
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=120, **kw)
    except Exception:
        return None
    raw = p.stdout or b""
    if len(raw) < 44100 * 4 * 3:          # menys de ~3 s d'audio: no fiable
        return None

    data = np.frombuffer(raw, dtype=np.float32)
    if data.size < FINESTRA * 2:
        return None
    if float(np.sqrt(np.mean(data.astype(np.float64) ** 2))) < 1e-4:
        return None                        # practicament silenci

    N = FINESTRA
    win = np.hanning(N)
    freqs = np.fft.rfftfreq(N, 1.0 / 44100.0)     # fins a 22050 Hz

    # Bandes amples (ofeguen pics aillats de soroll a prop de 22 kHz)
    centres, masks = [], []
    lo = 0.0
    while lo < 22050.0:
        m = (freqs >= lo) & (freqs < lo + BANDA_HZ)
        if m.any():
            centres.append(lo + BANDA_HZ / 2.0)
            masks.append(m)
        lo += BANDA_HZ
    centres = np.array(centres)

    # Potencia de cada banda A CADA FINESTRA (una fila per finestra). Despres en
    # fem la MEDIANA en el temps: aixi un tros curt sencer (o un pic aillat) no
    # ens enganya, perque reflectim el que fa la canco la major part del temps.
    n_fin = len(range(0, data.size - N, N))
    if not n_fin:
        return None
    # (totes les finestres de cop: el mateix resultat que una per una, molt mes rapid)
    talls = np.array([int(np.flatnonzero(m)[0]) for m in masks])
    amples = np.array([int(m.sum()) for m in masks])
    files = []
    for j in range(0, n_fin, 64):
        tros = data[j * N:min(j + 64, n_fin) * N].astype(np.float64).reshape(-1, N)
        sp = np.fft.rfft(tros * win, axis=1)
        pot = sp.real ** 2 + sp.imag ** 2
        files.append(np.add.reduceat(pot, talls, axis=1) / amples)
    med = np.median(np.concatenate(files), axis=0)
    bandes_db = 10.0 * np.log10(med + 1e-12)

    dalt_soroll = bandes_db[centres >= SOROLL_HZ]
    if dalt_soroll.size == 0:
        return None
    soroll = float(np.median(dalt_soroll))
    amunt = bandes_db > soroll + MARGE_DB

    # Tall = la banda mes alta que, amb les RUN_BANDES de sota, formen un "plato"
    # continu per sobre del soroll (no un pic solt ni un to estret persistent).
    tall = None
    for i in range(RUN_BANDES, len(centres)):
        if amunt[i - RUN_BANDES:i + 1].all():
            tall = centres[i]
    if tall is None:
        return None
    return round(float(tall) / 1000.0, 1)

def trencada(path):
    """True nomes si l'ffmpeg ha obert el fitxer i no n'ha pogut treure ni 3 segons de so: no es
       audio, o es una baixada a mitges. Si no hi ha ffmpeg o falla per una altra cosa, False."""
    exe = ffmpeg_exe()
    if not exe or not os.path.isfile(path):
        return False
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    try:
        p = subprocess.run([exe, "-v", "error", "-t", "10", "-i", path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, **kw)
    except Exception:
        return False
    return len(p.stdout or b"") < 8000 * 2 * 3


def es_bona(path, min_khz=MIN_TALL_KHZ_DEFECTE):
    """(ok, tall_khz). ok=True si el tall es >= min_khz o si no es pot mesurar
       (davant del dubte, no la rebutgem). (False, None) si el fitxer no es pot sentir: abans
       un fitxer trencat passava el control com si fos bo."""
    t = talla_khz(path)
    if t is None:
        return not trencada(path), None
    return (t >= min_khz), t

# --- CLI per a --on-complete del sockseek ---------------------------------
def _cli():
    args = sys.argv[1:]
    if not args or args[0] not in ("--check", "--khz"):
        print("Us: espectre.py --check <fitxer> [min_khz]  |  --khz <fitxer>")
        return 2
    if len(args) < 2:
        print("failed"); return 0
    path = args[1]
    if args[0] == "--khz":
        print(talla_khz(path))
        return 0
    min_khz = MIN_TALL_KHZ_DEFECTE
    if len(args) >= 3:
        try: min_khz = float(args[2])
        except Exception: pass
    ok, _t = es_bona(path, min_khz)
    # Si no es pot mesurar (ok=True, t=None) la donem per bona: no volem que la
    # falta d'ffmpeg/numpy faci rebutjar tot el que es baixa.
    print(("success;%s" % path) if ok else "failed")
    return 0

if __name__ == "__main__":
    sys.exit(_cli())


# ---------------------------------------------------------------------------
#  Espectrograma (el que fa l'Spek, pero dins del programa)
# ---------------------------------------------------------------------------
def _paleta():
    """Negre -> lila -> vermell -> taronja -> groc -> blanc (com l'Spek)."""
    np = _numpy()
    punts = [(0.0, (0, 0, 0)), (0.18, (40, 0, 80)), (0.38, (140, 0, 140)), (0.58, (230, 30, 60)),
             (0.75, (255, 140, 0)), (0.9, (255, 230, 40)), (1.0, (255, 255, 255))]
    lut = np.zeros((256, 3), dtype=np.uint8)
    for i in range(256):
        x = i / 255.0
        for (x0, c0), (x1, c1) in zip(punts, punts[1:]):
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                lut[i] = [int(c0[j] + (c1[j] - c0[j]) * t) for j in range(3)]
                break
    return lut


def espectrograma(path, amplada=1600, alcada=1024, min_khz=None):
    """L'espectrograma sencer com a imatge JPEG, NOMES les dades (els eixos, les
       etiquetes i les linies del tall els dibuixa la finestra, perque surtin
       nitides a qualsevol mida de pantalla).

       - Cada columna es la MITJANA de tot el tros de canco que li toca (no una
         sola mostra): surt net, sense gra.
       - FFT de 4096 punts (2049 frequencies) -> 'alcada' files agafant el maxim
         de cada grup, perque un tall estret no desaparegui en reduir.
       - JPEG sense subsampling de color (4:4:4): les vores de colors queden netes.

       Torna (jpeg, tall_khz, durada_segons) o (None, None, 0)."""
    import io
    np = _numpy()
    exe = ffmpeg_exe()
    if np is None or not exe:
        return None, None, 0
    from PIL import Image
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    try:
        p = subprocess.run([exe, "-v", "error", "-t", "900", "-i", path, "-ac", "1", "-ar", "44100",
                            "-f", "f32le", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=180, **kw)
    except Exception:
        return None, None, 0
    data = np.frombuffer(p.stdout or b"", dtype=np.float32)
    N = 4096
    if data.size < N * 8:
        return None, None, 0
    durada = data.size / 44100.0
    win = np.hanning(N).astype(np.float32)
    limits = np.linspace(0, data.size - N, amplada + 1).astype(np.int64)
    cols = np.empty((N // 2 + 1, amplada), dtype=np.float32)
    for i in range(amplada):
        ini, fi = limits[i], max(limits[i + 1], limits[i] + 1)
        hop = max(N // 2, (fi - ini) // 6)          # com a molt ~6 finestres per columna (rapid)
        starts = np.arange(ini, max(fi, ini + 1), hop)[:8]
        trams = np.stack([data[s:s + N] for s in starts]) * win
        pot = np.abs(np.fft.rfft(trams, axis=1)) ** 2
        cols[:, i] = pot.mean(axis=0)
    files = cols[:N // 2]                              # 2048 frequencies (0 - 22 kHz)
    grup = max(1, files.shape[0] // alcada)
    files = files[:grup * (files.shape[0] // grup)].reshape(-1, grup, amplada).max(axis=1)
    db = 10 * np.log10(files + 1e-14)
    top = float(np.percentile(db, 99.8))
    norm = np.clip((db - (top - 120.0)) / 120.0, 0, 1)
    img = _paleta()[(norm * 255).astype(np.uint8)][::-1]          # aguts a dalt
    out = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(img), "RGB").save(out, "JPEG", quality=92, subsampling=0)
    return out.getvalue(), talla_khz(path), durada
