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
    files = []
    for i in range(0, data.size - N, N):
        sp = np.fft.rfft(data[i:i + N].astype(np.float64) * win)
        pot = sp.real ** 2 + sp.imag ** 2
        files.append([float(pot[m].mean()) for m in masks])
    if not files:
        return None
    med = np.median(np.array(files), axis=0)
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

def es_bona(path, min_khz=MIN_TALL_KHZ_DEFECTE):
    """(ok, tall_khz). ok=True si el tall es >= min_khz o si no es pot mesurar
       (davant del dubte, no la rebutgem)."""
    t = talla_khz(path)
    if t is None:
        return True, None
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


def espectrograma(path, amplada=1100, alcada=440, min_khz=None):
    """JPEG (bytes) de l'espectrograma sencer, amb l'eix de kHz i la linia del tall.
       Torna (png, tall_khz) o (None, None) si no es pot."""
    import io
    np = _numpy()
    exe = ffmpeg_exe()
    if np is None or not exe:
        return None, None
    from PIL import Image, ImageDraw
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
    try:
        p = subprocess.run([exe, "-v", "error", "-t", "900", "-i", path, "-ac", "1", "-ar", "44100",
                            "-f", "f32le", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=180, **kw)
    except Exception:
        return None, None
    data = np.frombuffer(p.stdout or b"", dtype=np.float32)
    N = 2048
    if data.size < N * 4:
        return None, None
    marge_e, marge_b, marge_d, marge_s = 52, 26, 12, 10
    w, h = amplada - marge_e - marge_d, alcada - marge_b - marge_s
    inicis = np.linspace(0, data.size - N, w).astype(np.int64)
    win = np.hanning(N)
    cols = np.empty((N // 2 + 1, w), dtype=np.float64)
    for i, s in enumerate(inicis):
        sp = np.fft.rfft(data[s:s + N].astype(np.float64) * win)
        cols[:, i] = sp.real ** 2 + sp.imag ** 2
    db = 10 * np.log10(cols + 1e-14)
    top = np.percentile(db, 99.7)
    norm = np.clip((db - (top - 110)) / 110, 0, 1)
    img = _paleta()[(norm * 255).astype(np.uint8)][::-1]          # aguts a dalt
    espec = Image.fromarray(img, "RGB").resize((w, h), Image.BILINEAR)
    lienzo = Image.new("RGB", (amplada, alcada), (14, 11, 22))
    lienzo.paste(espec, (marge_e, marge_s))
    d = ImageDraw.Draw(lienzo)
    nyq = 22.05
    y_de = lambda khz: marge_s + int((1 - khz / nyq) * h)   # noqa: E731
    for khz in (2, 5, 8, 11, 14, 16, 18, 20, 22):
        y = y_de(khz)
        d.line([(marge_e - 5, y), (marge_e, y)], fill=(170, 160, 190))
        d.text((6, y - 6), "%d kHz" % khz, fill=(170, 160, 190))
    durada = data.size / 44100.0
    for i in range(0, 6):
        x = marge_e + int(i * (w - 1) / 5)
        t = durada * i / 5
        d.text((x - 12, alcada - marge_b + 8), "%d:%02d" % (t // 60, t % 60), fill=(170, 160, 190))
    tall = talla_khz(path)
    if min_khz:
        y = y_de(min_khz)
        for x in range(marge_e, marge_e + w, 12):
            d.line([(x, y), (x + 6, y)], fill=(94, 231, 255), width=1)
    if tall:
        y = y_de(tall)
        d.line([(marge_e, y), (marge_e + w, y)], fill=(74, 222, 128) if not min_khz or tall >= min_khz
               else (251, 113, 133), width=2)
    out = io.BytesIO()
    lienzo.save(out, "JPEG", quality=88)
    return out.getvalue(), tall
