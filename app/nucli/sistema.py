# -*- coding: utf-8 -*-
"""
Tot el que toca Windows: obrir fitxers i el Mp3tag (opcional), la baixada
programada, les notificacions, l'acces directe, la identitat de la finestra a
la barra de tasques i l'actualitzacio amb git.

Com que el programa corre amb pythonw (sense consola), TOTS els processos
fills s'han d'engegar amb CREATE_NO_WINDOW: si no, cada ffmpeg, git o
sockseek faria aparèixer una finestra negra.
"""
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


_FEINA_WIN = []            # el "job" de Windows: tot el que hi ha dins es tanca quan es tanca el programa


def lliga_al_programa(p):
    """Que Windows tanqui aquest proces fill quan es tanqui el programa, encara que sigui de cop
       (Actualitzar.bat, l'Administrador de tasques...). Un sockseek que es queda sol segueix entrant a
       Soulseek cada pocs segons sense que ningu el vegi."""
    if not ES_WIN:
        return False
    try:
        import ctypes
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype, k.CreateJobObjectW.argtypes = w.HANDLE, [ctypes.c_void_p, w.LPCWSTR]
        k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        if not _FEINA_WIN:
            class Basic(ctypes.Structure):
                _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", w.DWORD), ("c", ctypes.c_size_t),
                            ("d", ctypes.c_size_t), ("e", w.DWORD), ("f", ctypes.c_size_t), ("g", w.DWORD), ("h", w.DWORD)]

            class Limits(ctypes.Structure):
                _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("mem", ctypes.c_size_t * 4)]
            job = k.CreateJobObjectW(None, None)
            lim = Limits()
            lim.basic.LimitFlags = 0x2000                 # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not job or not k.SetInformationJobObject(job, 9, ctypes.byref(lim), ctypes.sizeof(lim)):
                return False
            _FEINA_WIN.append(job)
        return bool(k.AssignProcessToJobObject(_FEINA_WIN[0], int(p._handle)))
    except Exception:
        return False


def processos():
    """[(pid, pid del pare, nom)] de tot el que corre a Windows."""
    if not ES_WIN:
        return []
    r = run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Get-CimInstance Win32_Process | ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId,$_.ParentProcessId,$_.Name }"],
            timeout=30)
    out = []
    for l in (r.stdout or "").splitlines():
        t = l.strip().split("|", 2)
        if len(t) == 3 and t[0].isdigit() and t[1].isdigit():
            out.append((int(t[0]), int(t[1]), t[2]))
    return out


def tanca_orfes(exe):
    """Tanca els sockseek que van quedar oberts d'un tancament de cop (el programa que els va engegar ja no hi
       es). Torna (tancats, altres): 'altres' son els que te oberts un altre programa, que no es toquen."""
    nom = os.path.basename((exe or "").replace("\\", "/")).lower()
    try:
        tots = processos()
    except Exception:
        return 0, 0
    vius = {pid for pid, _pare, _n in tots}
    tancats = altres = 0
    for pid, pare, n in tots:
        if not nom or n.lower() != nom or pare == os.getpid():
            continue
        if pare in vius:
            altres += 1
            continue
        try:
            if run(["taskkill", "/PID", str(pid), "/F"], timeout=15).returncode == 0:
                tancats += 1
        except Exception:
            pass
    return tancats, altres


def connecta(servidor, port, segons=6):
    """Segons que triga a obrir-se una connexio, o None si no s'obre."""
    import socket
    import time
    t0 = time.time()
    try:
        socket.create_connection((servidor, port), segons).close()
        return time.time() - t0
    except OSError:
        return None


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


CANDIDATS = {"mp3tag": [r"Mp3tag\Mp3tag.exe"]}
NOMS_EXE = {"mp3tag": ("mp3tag.exe",)}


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
    for n in NOMS_EXE.get(nom, ()):
        q = shutil.which(n)
        if q:
            return q
    return ""


def a_la_paperera(path):
    """Envia un fitxer (o carpeta) a la paperera de Windows: es pot recuperar.
       Fora de Windows (proves), el mou a <dades>/paperera."""
    if not os.path.exists(path):
        return
    if ES_WIN:
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                        ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                        ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
        FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 3, 4, 0x10, 0x40, 0x400
        op = SHFILEOPSTRUCTW(None, FO_DELETE, os.path.abspath(path) + "\0", None,
                             FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI, False, None, None)
        r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if r != 0 and os.path.exists(path):
            raise OSError("no he pogut enviar %s a la paperera (codi %s)" % (os.path.basename(path), r))
        return
    from .text import unic
    desti = unic(os.path.join(config.ruta_dades("paperera", "x").rsplit(os.sep, 1)[0], os.path.basename(path)))
    os.makedirs(os.path.dirname(desti), exist_ok=True)
    shutil.move(path, desti)


def amaga(path):
    """Marca una carpeta com a amagada (Windows)."""
    if ES_WIN and os.path.exists(path):
        try:
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(path, 0x2)
        except Exception:
            pass


def obre_mp3tag(fitxers=None, carpeta=None):
    """Obre el Mp3tag (opcional) amb una carpeta o un fitxer. Torna (ok, missatge)."""
    exe = troba_programa("mp3tag")
    if not exe:
        return False, "No trobo el Mp3tag. No cal: pots editar les etiquetes a Ordenar > Moure."
    fitxers = [os.path.abspath(f) for f in (fitxers or []) if f]
    try:
        # Mp3tag vol les cometes despres dels dos punts (/fp:"carpeta") i el
        # fitxer de /fn: amb la ruta SENCERA (si no, el busca a la carpeta del
        # programa que l'obre: "cannot be accessed").
        # /fn:"ruta sencera" obre NOMES aquell fitxer (amb /fp carregava tota la carpeta).
        if carpeta:
            popen('"%s" /fp:"%s"' % (exe, carpeta) if ES_WIN else [exe, carpeta])
        elif fitxers:
            popen('"%s" /fn:%s' % (exe, " ".join('"%s"' % x for x in fitxers)) if ES_WIN
                  else [exe] + fitxers)
        else:
            popen([exe])
        return True, ""
    except Exception as e:
        return False, "No he pogut obrir el Mp3tag: %s" % e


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


# ---------------------------------------------------------------------------
#  Llancador estable (no depen d'on sigui la carpeta del programa)
#
#  L'acces directe, el boto ancorat a la barra i la tasca programada no
#  apunten mai al programa directament (si mous la carpeta del programa es
#  trencarien: icona en blanc i no s'obre res). Apunten a:
#      %LOCALAPPDATA%\Musica\Musica.vbs   <- obre el programa
#      %LOCALAPPDATA%\Musica\musica.ico   <- la icona del vinil
#  que el programa torna a escriure CADA COP que s'obre, amb la ruta d'on es ara.
# ---------------------------------------------------------------------------
def wscript():
    return os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wscript.exe")


def ruta_llancador():
    return os.path.join(config.carpeta_dades(), "Musica.vbs")


def ruta_icona_estable():
    return os.path.join(config.carpeta_dades(), "musica.ico")


def text_llancador(pyw, main):
    """El .vbs que obre el programa (i passa els arguments, p. ex. --auto)."""
    cmd = '"""%s"" ""%s"""' % (pyw.replace('"', ""), main.replace('"', ""))
    return "\r\n".join([
        "' Musica: obre el programa. Aquest fitxer el torna a escriure el programa",
        "' cada cop que s'obre, aixi funciona encara que moguis la seva carpeta.",
        "Dim sh, fs, args, i",
        'Set sh = CreateObject("WScript.Shell")',
        'Set fs = CreateObject("Scripting.FileSystemObject")',
        'If Not fs.FileExists("%s") Or Not fs.FileExists("%s") Then' % (main.replace('"', ""), pyw.replace('"', "")),
        '  MsgBox "No trobo el programa Musica on era:" & vbCrLf & "%s" & vbCrLf & vbCrLf & '
        '"Si has mogut la carpeta del programa, obre-lo un cop amb Musica.bat de la carpeta nova '
        'i tot tornara a funcionar.", 48, "Musica"' % main.replace('"', ""),
        "  WScript.Quit 1",
        "End If",
        'args = ""',
        "For i = 0 To WScript.Arguments.Count - 1",
        '  args = args & " """ & WScript.Arguments(i) & """"',
        "Next",
        "sh.Run %s & args, 1, False" % cmd,
        "",
    ])


def prepara_llancador():
    """Escriu el .vbs i copia la icona a la carpeta de dades. Torna (vbs, ico)."""
    vbs, ico = ruta_llancador(), ruta_icona_estable()
    text = text_llancador(pythonw(), main_py())
    try:
        actual = open(vbs, encoding="utf-16").read() if os.path.exists(vbs) else ""
    except Exception:
        actual = ""
    if actual.replace("\r\n", "\n") != text.replace("\r\n", "\n"):
        with open(vbs, "w", encoding="utf-16", newline="") as fh:     # UTF-16: rutes amb accents
            fh.write(text)
    try:
        if not os.path.exists(ico) or os.path.getsize(ico) != os.path.getsize(icona()):
            shutil.copyfile(icona(), ico)
    except Exception:
        pass
    return vbs, ico


def ordre_llancador(args=""):
    return '"%s" "%s"%s' % (wscript(), ruta_llancador(), (" " + args) if args else "")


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
    ) % (_q(wscript()), _q('"%s" --auto' % prepara_llancador()[0]), _q(config.carpeta_dades()),
         disparador, _q(NOM_TASCA))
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


def notifica_fons(titol, text):
    """Com notifica(), pero sense fer esperar qui la crida."""
    import threading
    threading.Thread(target=notifica, args=(titol, text), daemon=True).start()


def finestra_al_davant():
    """True si la finestra del programa es la que l'usuari te davant."""
    if not ES_WIN:
        return True
    try:
        import ctypes
        return ctypes.windll.user32.GetForegroundWindow() in finestres_meves()
    except Exception:
        return True


def pregunta_si_no(titol, text):
    """Pregunta Si/No amb un quadre de Windows (sincron, des de qualsevol fil)."""
    if not ES_WIN:
        return True
    import ctypes
    hwnds = finestres_meves()
    r = ctypes.windll.user32.MessageBoxW(hwnds[0] if hwnds else None, text, titol, 0x4 | 0x30 | 0x100)
    return r == 6       # IDYES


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


def crea_acces_directe(llocs=("escriptori", "inici")):
    """Crea l'acces directe a l'escriptori i al menu Inici, amb la icona i el
       mateix AppUserModelID que la finestra: aixi, un cop ancorat, la finestra
       oberta i la icona ancorada son el MATEIX boto de la barra."""
    if not ES_WIN:
        return False, "Nomes a Windows."
    prepara_llancador()
    fets, errors = [], []
    for on in llocs:
        lnk = ruta_acces(on)
        try:
            _crea_lnk(lnk)
            fets.append(lnk)
        except Exception as e:
            errors.append("%s: %s" % (on, e))
    return bool(fets), "; ".join(errors)


# ---------------------------------------------------------------------------
#  Obrir en engegar Windows (ronda 12): HKCU\...\Run -> Musica.vbs --amagat
#  (nomes la icona de la safata; la finestra s'obre clicant-la)
# ---------------------------------------------------------------------------
_CLAU_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def inici_amb_windows(activa):
    """Posa o treu el programa de l'arrencada de Windows. Torna (ok, error)."""
    if not ES_WIN:
        return False, "Nomes a Windows."
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLAU_RUN, 0, winreg.KEY_SET_VALUE) as k:
            if activa:
                prepara_llancador()
                winreg.SetValueEx(k, "Musica", 0, winreg.REG_SZ, ordre_llancador("--amagat"))
            else:
                try:
                    winreg.DeleteValue(k, "Musica")
                except FileNotFoundError:
                    pass
        return True, ""
    except Exception as e:
        return False, str(e)


def esta_a_l_inici():
    if not ES_WIN:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CLAU_RUN) as k:
            return bool(winreg.QueryValueEx(k, "Musica")[0])
    except Exception:
        return False


def actualitza_accessos():
    """En obrir el programa: refa el llancador i l'acces directe del menu Inici
       (i el de l'escriptori, si ja hi era), perque apuntin al lloc d'ara.
       Windows fa servir el del menu Inici (mateix AppUserModelID) quan ancores
       la finestra a la barra."""
    if not ES_WIN:
        return
    prepara_llancador()
    llocs = ["inici"] + (["escriptori"] if os.path.exists(ruta_acces("escriptori")) else [])
    crea_acces_directe(llocs)
    try:
        if (config.carrega().get("segon_pla") or {}).get("amb_windows"):
            inici_amb_windows(True)          # que apunti al llancador d'ara (regla 11)
    except Exception:
        pass


def _crea_lnk(lnk):
    import pythoncom
    from win32com.propsys import propsys, pscon
    from win32com.shell import shell
    os.makedirs(os.path.dirname(lnk), exist_ok=True)
    sl = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER,
                                    shell.IID_IShellLink)
    sl.SetPath(wscript())
    sl.SetArguments('"%s"' % ruta_llancador())
    sl.SetWorkingDirectory(config.carpeta_dades())
    sl.SetIconLocation(ruta_icona_estable(), 0)
    sl.SetDescription("Musica")
    store = sl.QueryInterface(propsys.IID_IPropertyStore)
    store.SetValue(pscon.PKEY_AppUserModel_ID, propsys.PROPVARIANTType(config.APP_ID))
    store.Commit()
    sl.QueryInterface(pythoncom.IID_IPersistFile).Save(lnk, 0)


# ---------------------------------------------------------------------------
#  Versio i actualitzacio (git, com el programa de Cornella)
# ---------------------------------------------------------------------------
def _git(*args, timeout=60):
    # Sense finestra no es pot preguntar res: si el repositori es privat i encara no
    # has entrat a GitHub en aquest ordinador, que falli de seguida en lloc de quedar
    # penjat (l'Actualitzar.bat, amb consola, si que et deixa entrar-hi).
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    return run(["git", "-C", config.ARREL_PROGRAMA] + list(args), timeout=timeout, env=env)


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


BRANCA_VELLA = "refs/heads/claude/wonderful-rubin-rrzc53"      # com es deia la principal fins al 27/12/2026


def passa_a_main():
    """La branca principal ara es diu main. Les instal.lacions d'abans segueixen el nom vell i es quedarien sense
       actualitzacions: se'ls canvia la branca (els fitxers no es toquen). Actualitzar.bat fa el mateix."""
    b = _git("symbolic-ref", "--short", "HEAD", timeout=15).stdout.strip()
    if not b or _git("config", "--get", "branch.%s.merge" % b, timeout=15).stdout.strip() != BRANCA_VELLA:
        return False
    if _git("rev-parse", "-q", "--verify", "origin/main", timeout=15).returncode != 0:
        return False
    if _git("branch", "-q", "--set-upstream-to=origin/main", timeout=15).returncode != 0:
        return False
    _git("branch", "-m", "main", timeout=15)          # (si ja n'hi havia una, es queda amb el nom vell: no hi fa res)
    return True


def hi_ha_actualitzacio():
    """Quants canvis nous hi ha a GitHub (0 si cap, None si no ho se)."""
    try:
        if _git("fetch", "--quiet", "origin", timeout=60).returncode != 0:
            return None
        passa_a_main()
        r = _git("rev-list", "--count", "HEAD..@{u}", timeout=15)
        return int(r.stdout.strip()) if r.returncode == 0 else None
    except Exception:
        return None


def canvis_nous(maxim=12):
    """Els missatges dels canvis que hi ha a GitHub i encara no tens."""
    try:
        r = _git("log", "--format=%s", "-n", str(maxim), "HEAD..@{u}", timeout=15)
        return [x for x in r.stdout.splitlines() if x.strip()] if r.returncode == 0 else []
    except Exception:
        return []


def llanca_actualitzador():
    bat = os.path.join(config.ARREL_PROGRAMA, "Actualitzar.bat")
    if not (ES_WIN and os.path.isfile(bat)):
        return False
    # Una consola nova amb "cmd /c": quan l'actualitzacio acaba, es tanca sola.
    # (Abans era "start", que obre els .bat amb /k i deixava la finestra oberta.)
    subprocess.Popen(["cmd", "/c", bat], cwd=config.ARREL_PROGRAMA,
                     creationflags=0x00000010 | 0x00000200)     # CREATE_NEW_CONSOLE | NEW_PROCESS_GROUP
    return True


# ---------------------------------------------------------------------------
#  Identitat de la finestra a la barra de tasques
#
#  Sense aixo, Windows veu "Python" (pythonw.exe): surt la seva icona i, si
#  l'ancores, ancora el Python. Es posen a la finestra les propietats que llegeix
#  la barra quan fas "Ancora a la barra de tasques":
#    - AppUserModel.ID: el mateix que l'acces directe -> un sol boto
#    - RelaunchCommand / DisplayName / Icon: que ha d'obrir el boto ancorat
#  i la icona del vinil (WM_SETICON).
# ---------------------------------------------------------------------------
def finestres_meves():
    """Els HWND de les finestres visibles d'aquest proces."""
    if not ES_WIN:
        return []
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    pid = os.getpid()
    trobades = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _l):
        p = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd) and not u32.GetWindow(hwnd, 4):  # sense propietari
            trobades.append(hwnd)
        return True
    u32.EnumWindows(cb, 0)
    return trobades


def posa_icona(hwnd, ico):
    import ctypes
    u32 = ctypes.windll.user32
    u32.LoadImageW.restype = ctypes.c_void_p
    for mida, tipus in ((16, 0), (32, 1), (48, 1)):
        h = u32.LoadImageW(None, ico, 1, mida, mida, 0x10)     # IMAGE_ICON, LR_LOADFROMFILE
        if h:
            u32.SendMessageW(ctypes.c_void_p(hwnd), 0x80, tipus, ctypes.c_void_p(h))   # WM_SETICON


def identitat_finestra(hwnd):
    import pythoncom
    from win32com.propsys import propsys
    store = propsys.SHGetPropertyStoreForWindow(hwnd, propsys.IID_IPropertyStore)
    valors = (("System.AppUserModel.ID", config.APP_ID),
              ("System.AppUserModel.RelaunchCommand", ordre_llancador()),
              ("System.AppUserModel.RelaunchDisplayNameResource", "Musica"),
              ("System.AppUserModel.RelaunchIconResource", ruta_icona_estable() + ",0"))
    for nom, v in valors:
        clau = propsys.PSGetPropertyKeyFromName(nom)
        store.SetValue(clau, propsys.PROPVARIANTType(v, pythoncom.VT_LPWSTR))
    store.Commit()


def prepara_finestra(intents=40):
    """Posa icona i identitat a la finestra del programa (quan ja existeix)."""
    if not ES_WIN:
        return False
    import time
    try:
        import pythoncom
        pythoncom.CoInitialize()        # som en un fil a part: el COM s'ha d'iniciar
    except Exception:
        pass
    try:
        actualitza_accessos()
    except Exception:
        pass
    for _ in range(intents):
        hwnds = finestres_meves()
        if hwnds:
            for hwnd in hwnds:
                try:
                    posa_icona(hwnd, ruta_icona_estable() if os.path.exists(ruta_icona_estable()) else icona())
                except Exception:
                    pass
                try:
                    identitat_finestra(hwnd)
                except Exception:
                    pass
            return True
        time.sleep(0.25)
    return False
