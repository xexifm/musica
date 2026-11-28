# -*- coding: utf-8 -*-
"""
Tot el que toca Windows: obrir fitxers i programes (Mp3tag, Spek,
Nicotine+), la baixada programada, les notificacions, l'acces directe i
l'actualitzacio amb git.

Com que el programa corre amb pythonw (sense consola), TOTS els processos
fills s'han d'engegar amb CREATE_NO_WINDOW: si no, cada ffmpeg, git o
sockseek faria aparèixer una finestra negra.
"""
import glob
import os
import shutil
import subprocess
import sys

from . import config

ES_WIN = os.name == "nt"
SENSE_FINESTRA = 0x08000000 if ES_WIN else 0
DESLLIGAT = 0x00000008 | 0x00000200 if ES_WIN else 0   # DETACHED_PROCESS | NEW_PROCESS_GROUP


def popen(cmd, **kw):
    if ES_WIN:
        kw.setdefault("creationflags", SENSE_FINESTRA)
    return subprocess.Popen(cmd, **kw)


def run(cmd, timeout=60, **kw):
    if ES_WIN:
        kw.setdefault("creationflags", SENSE_FINESTRA)
    kw.setdefault("stdout", subprocess.PIPE)
    kw.setdefault("stderr", subprocess.STDOUT)
    return subprocess.run(cmd, timeout=timeout, text=True, encoding="utf-8", errors="replace", **kw)


def obre(path):
    """Obre un fitxer o carpeta amb el programa per defecte."""
    if not path:
        return False
    try:
        if ES_WIN:
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return True
    except Exception:
        return False


def mostra_a_explorador(path):
    if ES_WIN and os.path.exists(path):
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        return True
    return obre(os.path.dirname(path))


# ---------------------------------------------------------------------------
#  Programes externs
# ---------------------------------------------------------------------------
def _pf():
    out = []
    for v in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "LOCALAPPDATA"):
        d = os.environ.get(v)
        if d and d not in out:
            out.append(d)
    return out


CANDIDATS = {
    "mp3tag": [r"Mp3tag\Mp3tag.exe"],
    "spek": [r"Spek\spek.exe", r"Programs\Spek\spek.exe", r"spek\spek.exe"],
    "nicotine": [r"Nicotine+\Nicotine+.exe", r"Programs\Nicotine+\Nicotine+.exe",
                 r"Nicotine+\nicotine.exe", r"Programs\Nicotine+\nicotine.exe"],
}
NOMS_EXE = {"mp3tag": ("mp3tag.exe",), "spek": ("spek.exe", "spek"),
            "nicotine": ("nicotine+.exe", "nicotine.exe", "nicotine")}


def troba_programa(nom, c=None):
    """Ruta del programa: la de la configuracio o, si esta buida, la busca."""
    c = c or config.carrega()
    p = (c["programes"].get(nom) or "").strip().strip('"')
    if p and os.path.isfile(p):
        return p
    if ES_WIN:
        for base in _pf():
            for rel in CANDIDATS.get(nom, []):
                q = os.path.join(base, rel)
                if os.path.isfile(q):
                    return q
            for q in glob.glob(os.path.join(base, "*", NOMS_EXE[nom][0])):
                return q
    for n in NOMS_EXE.get(nom, ()):
        q = shutil.which(n)
        if q:
            return q
    return ""


def obre_amb(nom, fitxers, carpeta=None):
    """Obre fitxers amb Mp3tag o Spek. Torna (ok, missatge)."""
    exe = troba_programa(nom)
    if not exe:
        return False, ("No trobo el %s. Posa'n la ruta a Configuracio > Programes." %
                       {"mp3tag": "Mp3tag", "spek": "Spek", "nicotine": "Nicotine+"}.get(nom, nom))
    fitxers = [f for f in (fitxers or []) if f]
    try:
        if nom == "mp3tag":
            # Mp3tag vol les cometes DESPRES dels dos punts (/fp:"carpeta"), aixi
            # que la linia d'ordres es munta a ma i no amb la llista de subprocess.
            if carpeta:
                popen('"%s" /fp:"%s"' % (exe, carpeta) if ES_WIN else [exe, carpeta])
            elif fitxers:
                d = os.path.dirname(fitxers[0])
                popen('"%s" /fp:"%s" /fn:"%s"' % (exe, d, os.path.basename(fitxers[0])) if ES_WIN
                      else [exe, fitxers[0]])
            else:
                popen([exe])
        elif nom == "spek":
            for f in fitxers[:4]:          # Spek obre un fitxer per finestra
                popen([exe, f])
        else:
            popen([exe] + fitxers)
        return True, ""
    except Exception as e:
        return False, "No he pogut obrir-lo: %s" % e


# ---------------------------------------------------------------------------
#  Nicotine+ (comparteix el compte de Soulseek: no poden estar connectats alhora)
# ---------------------------------------------------------------------------
def nicotine_obert():
    if not ES_WIN:
        try:
            r = run(["pgrep", "-fi", "nicotine"], timeout=5)
            return bool(r.stdout.strip())
        except Exception:
            return False
    try:
        r = run(["tasklist", "/FO", "CSV", "/NH"], timeout=15)
        return any(n in r.stdout.lower() for n in ('"nicotine+.exe"', '"nicotine.exe"'))
    except Exception:
        return False


def tanca_nicotine():
    if ES_WIN:
        for n in ("Nicotine+.exe", "nicotine.exe"):
            run(["taskkill", "/IM", n, "/F"], timeout=15)
    else:
        run(["pkill", "-fi", "nicotine"], timeout=5)
    import time
    for _ in range(20):
        if not nicotine_obert():
            return True
        time.sleep(0.5)
    return not nicotine_obert()


def obre_nicotine():
    exe = troba_programa("nicotine")
    if exe:
        try:
            popen([exe], creationflags=DESLLIGAT) if ES_WIN else popen([exe])
            return True
        except Exception:
            return False
    return False


# ---------------------------------------------------------------------------
#  Python que fa corre el programa (per a l'acces directe i la tasca programada)
# ---------------------------------------------------------------------------
def pythonw():
    exe = sys.executable
    if ES_WIN:
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.isfile(w):
            return w
    return exe


def main_py():
    return os.path.join(config.ARREL_PROGRAMA, "app", "main.py")


def icona():
    return os.path.join(config.ARREL_PROGRAMA, "suport", "musica.ico")


def _ps(script, timeout=60):
    return run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                "-Command", script], timeout=timeout)


def _q(s):
    return "'" + str(s).replace("'", "''") + "'"


# ---------------------------------------------------------------------------
#  Baixada programada (Programador de tasques de Windows)
# ---------------------------------------------------------------------------
NOM_TASCA = "Musica - baixada programada"
DIES_PS = {"DL": "Monday", "DT": "Tuesday", "DC": "Wednesday", "DJ": "Thursday",
           "DV": "Friday", "DS": "Saturday", "DG": "Sunday"}


def programa_tasca(hora, dies):
    if not ES_WIN:
        return False, "Nomes funciona a Windows."
    dies = [d for d in dies if d in DIES_PS] or list(DIES_PS)
    if len(dies) == 7:
        disparador = "New-ScheduledTaskTrigger -Daily -At %s" % _q(hora)
    else:
        disparador = "New-ScheduledTaskTrigger -Weekly -DaysOfWeek %s -At %s" % (
            ",".join(DIES_PS[d] for d in dies), _q(hora))
    script = (
        "$a = New-ScheduledTaskAction -Execute %s -Argument %s -WorkingDirectory %s;"
        "$t = %s;"
        "$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries "
        "-AllowStartIfOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6);"
        "Register-ScheduledTask -TaskName %s -Action $a -Trigger $t -Settings $s "
        "-Description 'Baixa el que et falta de les llistes marcades (programa Musica)' -Force | Out-Null;"
        "'OK'"
    ) % (_q(pythonw()), _q('"%s" --auto' % main_py()), _q(config.ARREL_PROGRAMA), disparador, _q(NOM_TASCA))
    r = _ps(script)
    ok = "OK" in (r.stdout or "")
    return ok, "" if ok else (r.stdout or "").strip()[-400:]


def esborra_tasca():
    if not ES_WIN:
        return True, ""
    r = _ps("Unregister-ScheduledTask -TaskName %s -Confirm:$false -ErrorAction SilentlyContinue; 'OK'"
            % _q(NOM_TASCA))
    return "OK" in (r.stdout or ""), ""


def estat_tasca():
    if not ES_WIN:
        return None
    r = _ps("$t = Get-ScheduledTask -TaskName %s -ErrorAction SilentlyContinue;"
            "if ($t) { $i = $t | Get-ScheduledTaskInfo; "
            "'{0}|{1}|{2}' -f $t.State, $i.LastRunTime, $i.NextRunTime } else { 'NO' }" % _q(NOM_TASCA), 30)
    s = (r.stdout or "").strip()
    if not s or s == "NO":
        return None
    parts = (s.split("|") + ["", "", ""])[:3]
    return {"estat": parts[0], "ultima": parts[1], "propera": parts[2]}


# ---------------------------------------------------------------------------
#  Notificacio de Windows
# ---------------------------------------------------------------------------
def notifica(titol, text):
    if not ES_WIN:
        return
    app = config.APP_ID if os.path.exists(ruta_acces("inici")) else \
        "{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe"
    from xml.sax.saxutils import escape
    xml = ("<toast><visual><binding template='ToastGeneric'><text>%s</text><text>%s</text>"
           "</binding></visual></toast>") % (escape(titol), escape(text))
    script = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null;"
        "$x = New-Object Windows.Data.Xml.Dom.XmlDocument; $x.LoadXml(%s);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier(%s).Show("
        "[Windows.UI.Notifications.ToastNotification]::new($x))" % (_q(xml), _q(app)))
    try:
        _ps(script, 30)
    except Exception:
        pass


# ---------------------------------------------------------------------------
#  Acces directe (per ancorar-lo a la barra de tasques)
# ---------------------------------------------------------------------------
def ruta_acces(on):
    if on == "inici":
        base = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")
    else:
        base = os.path.join(os.path.expanduser("~"), "Desktop")
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)   # CSIDL_DESKTOPDIRECTORY
            if buf.value:
                base = buf.value
        except Exception:
            pass
    return os.path.join(base, "Musica.lnk")


def crea_acces_directe():
    """Crea l'acces directe a l'escriptori i al menu Inici, amb la icona i el
       mateix AppUserModelID que la finestra: aixi, un cop ancorat, la finestra
       oberta i la icona ancorada son el MATEIX boto de la barra."""
    if not ES_WIN:
        return False, "Nomes a Windows."
    fets, errors = [], []
    for on in ("escriptori", "inici"):
        lnk = ruta_acces(on)
        try:
            _crea_lnk(lnk)
            fets.append(lnk)
        except Exception as e:
            errors.append("%s: %s" % (on, e))
    return bool(fets), "; ".join(errors)


def _crea_lnk(lnk):
    import pythoncom
    from win32com.propsys import propsys, pscon
    from win32com.shell import shell
    os.makedirs(os.path.dirname(lnk), exist_ok=True)
    sl = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER,
                                    shell.IID_IShellLink)
    sl.SetPath(pythonw())
    sl.SetArguments('"%s"' % main_py())
    sl.SetWorkingDirectory(config.ARREL_PROGRAMA)
    sl.SetIconLocation(icona(), 0)
    sl.SetDescription("Musica - Spotify + Soulseek")
    store = sl.QueryInterface(propsys.IID_IPropertyStore)
    store.SetValue(pscon.PKEY_AppUserModel_ID, propsys.PROPVARIANTType(config.APP_ID))
    store.Commit()
    sl.QueryInterface(pythoncom.IID_IPersistFile).Save(lnk, 0)


# ---------------------------------------------------------------------------
#  Versio i actualitzacio (git, com el programa de Cornella)
# ---------------------------------------------------------------------------
def _git(*args, timeout=60):
    return run(["git", "-C", config.ARREL_PROGRAMA] + list(args), timeout=timeout)


def versio():
    try:
        r = _git("log", "-1", "--format=%h|%cd|%s", "--date=format:%d/%m/%Y %H:%M", timeout=15)
        if r.returncode != 0:
            raise RuntimeError(r.stdout)
        h, d, s = (r.stdout.strip().split("|", 2) + ["", "", ""])[:3]
        b = _git("rev-parse", "--abbrev-ref", "HEAD", timeout=15).stdout.strip()
        return {"commit": h, "data": d, "missatge": s, "branca": b, "git": bool(h)}
    except Exception:
        return {"commit": "", "data": "", "missatge": "", "branca": "", "git": False}


def hi_ha_actualitzacio():
    """Quants canvis nous hi ha a GitHub (0 si cap, None si no ho se)."""
    try:
        if _git("fetch", "--quiet", timeout=60).returncode != 0:
            return None
        r = _git("rev-list", "--count", "HEAD..@{u}", timeout=15)
        return int(r.stdout.strip()) if r.returncode == 0 else None
    except Exception:
        return None


def llanca_actualitzador():
    bat = os.path.join(config.ARREL_PROGRAMA, "Actualitzar.bat")
    if not (ES_WIN and os.path.isfile(bat)):
        return False
    subprocess.Popen(["cmd", "/c", "start", "", bat], cwd=config.ARREL_PROGRAMA,
                     creationflags=DESLLIGAT)
    return True
