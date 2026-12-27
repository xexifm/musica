# -*- coding: utf-8 -*-
"""
Diagnostic: prova totes les connexions i programes d'un cop.
"""
import os
import time

from . import config, dades, sistema
from .feines import GESTOR, escriu_report
from .spotify import LIKED, Spotify
from .comu import _espectre


# ---------------------------------------------------------------------------
#  DIAGNOSTIC
# ---------------------------------------------------------------------------
def diagnostic(f):
    cfg = config.carrega()
    k = config.carpetes(cfg)
    files = []
    f.parcial = {"proves": files}

    def prova(nom, fn):
        try:
            r = fn()
            files.append({"nom": nom, "ok": True, "detall": str(r or "")})
            f.say("   %-30s OK    %s" % (nom, r or ""))
        except Exception as e:
            files.append({"nom": nom, "ok": False, "detall": "%s: %s" % (type(e).__name__, str(e)[:160])})
            f.say("   %-30s FALLA %s" % (nom, e))

    f.say("== Diagnostic ==")

    def cal(valor, msg):
        if not valor:
            raise RuntimeError(msg)
        return valor

    def carpeta(c):
        def fn():
            if not k[c]:
                raise RuntimeError("no configurada")
            if not os.path.isdir(k[c]):
                raise RuntimeError("no existeix: %s" % k[c])
            return k[c]
        return fn
    prova("Carpeta de la col.leccio", carpeta("coleccio"))
    prova("Carpeta de les noves", lambda: k["noves"] + ("" if os.path.isdir(k["noves"]) else "  (es creara)"))

    def ss():
        p = config.ruta_sockseek(cfg)
        if not os.path.isfile(p):
            raise RuntimeError("no hi es: %s" % p)
        r = sistema.run([p, "--version"], timeout=30)
        return (r.stdout or "").strip().splitlines()[-1][:60] if r.stdout else p
    prova("sockseek", ss)
    prova("Usuari de Soulseek", lambda: cal(cfg["soulseek"]["usuari"], "buit"))
    prova("Contrasenya de Soulseek", lambda: cal(cfg["soulseek"]["contrasenya"] and "posada", "buida"))

    def servidor():
        from . import soulseek
        cal(soulseek.servidor_hi_es(), "no hi arribo: el servidor esta aturat o la xarxa no hi deixa passar")
        mut = soulseek.mut_des()
        cal(not mut, "el servidor hi es, pero no em deixa entrar des de les %s (sembla un bloqueig)"
            % time.strftime("%H:%M", time.localtime(mut)))
        return "hi arribo"
    prova("Soulseek: el servidor", servidor)

    def oberts():
        nom = os.path.basename(config.ruta_sockseek(cfg)).lower()
        n = sum(1 for _p, _pare, x in sistema.processos() if x.lower() == nom)
        cal(not n or GESTOR.ocupat(), "n'hi ha %d d'oberts sense cap baixada en marxa" % n)
        return "cap de sobrer"
    prova("Sockseek oberts", oberts)
    sp = Spotify(f, cfg)

    def spme():
        sp.connecta(permet_login=False)
        j = sp.jo()
        return "%s (%s)" % (j.get("display_name") or j.get("id"), j.get("product", "?"))
    prova("Spotify: connexio", spme)
    prova("Spotify: les teves llistes", lambda: "%d llistes" % len(sp.les_meves_llistes()))
    if cfg["llistes"]["seleccionades"]:
        pid = [x for x in cfg["llistes"]["seleccionades"] if x != LIKED][:1]
        if pid:
            prova("Spotify: llegir una llista", lambda: "%d cancons" % len(sp.cancons_llista(pid[0])[0]))
    from .spotify import playlist_embed
    prova("Pagina publica d'Spotify", lambda: "%d cancons" % len(playlist_embed("37i9dQZF1DXcBWIGoYBM5M")))
    prova("iTunes", lambda: (dades.cerca_itunes("a-ha", "Take on Me", 225) or {}).get("title"))
    prova("MusicBrainz", lambda: (dades.cerca_musicbrainz("a-ha", "Take on Me") or {}).get("year"))

    def scl():
        from . import soundcloud
        return "%d resultats" % len(soundcloud.cerca("bootleg", 3))
    prova("SoundCloud", scl)
    prova("ffmpeg + numpy (qualitat)", lambda: cal(_espectre() and "OK",
                                                  "no disponibles: el filtre de kHz queda desactivat"))
    prova("Mp3tag (opcional)", lambda: sistema.troba_programa("mp3tag", cfg) or "no instal.lat (no cal)")
    escriu_report(f, "Diagnostic", [("Proves", len(files)), ("Fallen", sum(1 for x in files if not x["ok"]))],
                  [("RESULTAT", "", ["   %-30s %s  %s" % (x["nom"], "OK   " if x["ok"] else "FALLA", x["detall"])
                                     for x in files])])
    return {"proves": files}
