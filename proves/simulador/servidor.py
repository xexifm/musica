# -*- coding: utf-8 -*-
"""
El programa de debo dins d'un navegador: serveix app/web i passa cada pywebview.api.X(...) al nucli real
(api.Api), amb el mon simulat (mon.py) en lloc d'internet i de Soulseek.
    python3 proves/simulador/servidor.py CARPETA [port] [--buit]
"""
import inspect
import json
import mimetypes
import os
import sys
import threading
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

AQUI = os.path.dirname(os.path.abspath(__file__))
ARREL = os.path.dirname(os.path.dirname(AQUI))
PONT = """<script>
window.__errors = [];
window.pywebview = { api: new Proxy({}, { get: (_, nom) => (...args) => fetch("/api/" + nom, { method: "POST", body: JSON.stringify(args) })
  .then((r) => r.json()).then((r) => { if (r.err) { const e = new Error(nom + ": " + r.err); throw e; } return r.ok; }) }) };
</script>"""


def prepara(sim, buit=False, cataleg=None, audio=None):
    """Carpetes, configuracio i internet fals. Torna (api, internet)."""
    os.environ["SIM_DIR"] = sim
    os.environ["MUSICA_DADES"] = os.path.join(sim, "dades")
    sys.path[:0] = [os.path.join(ARREL, "app"), AQUI]
    os.makedirs(os.path.join(sim, "dades"), exist_ok=True)
    import mon
    d = mon.fes_audio(audio or os.path.join(sim, "audio"))
    net = mon.Internet(d, cataleg)
    with open(os.path.join(sim, "mon.json"), "w", encoding="utf-8") as fh:
        json.dump(mon.comparteix(net.cat, d), fh)
    net.posa()
    from nucli import classifica, config, dades, soulseek
    soulseek.servidor_hi_es = lambda: True
    soulseek.ENTRADA_CADA = float(os.environ.get("SIM_ENTRADA") or 0)       # (sense esperar entre entrades a Soulseek)
    dades.RITME_ITUNES = 0.0
    torn = classifica._torn
    classifica._torn = lambda u, seg: torn(u, 0.0)          # (sense esperar entre consultes)
    if not buit:
        exe = os.path.join(sim, "sockseek")
        with open(exe, "w") as fh:
            fh.write('#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, os.path.join(AQUI, "sockseek.py")))
        os.chmod(exe, 0o755)
        base = os.path.join(sim, "MUSICA")
        os.makedirs(base, exist_ok=True)
        if not os.path.exists(os.path.join(sim, "dades", "config.json")):
            config.actualitza({"carpetes": {"base": base}, "soulseek": {"usuari": "jo", "contrasenya": "secret", "sockseek": exe},
                               "spotify": {"client_id": "cid", "client_secret": "sec", "refresh_token": "ref", "scopes": net.scopes},
                               "actualitzacions": {"en_obrir": False}, "fonts": {"soundcloud": False}})
    import api
    API = api.Api()

    def tria_fitxer(*a):                    # les finestres de Windows de triar i desar: el fitxer "tria" diu quin
        p = os.path.join(sim, "tria")
        return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else ""
    API.tria_fitxer = tria_fitxer
    API._on_desar = lambda nom: os.path.join(sim, nom)
    return API, net


def serveix(API, net, port=0):
    registre = []

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _envia(self, cos, tipus="application/json", codi=200):
            self.send_response(codi)
            self.send_header("Content-Type", tipus)
            self.send_header("Content-Length", str(len(cos)))
            self.end_headers()
            self.wfile.write(cos)

        def do_GET(self):
            p = os.path.normpath(os.path.join(ARREL, "app", "web", urllib.parse.unquote(self.path.split("?")[0]).lstrip("/") or "index.html"))
            if not os.path.isfile(p):
                return self._envia(b"", codi=404)
            with open(p, "rb") as fh:
                cos = fh.read()
            if p.endswith("index.html"):
                cos = cos.replace(b"<head>", b"<head>" + PONT.encode(), 1)
            self._envia(cos, (mimetypes.guess_type(p)[0] or "application/octet-stream") + "; charset=utf-8")

        def do_POST(self):
            nom = self.path.split("/")[-1]
            args = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"[]")
            try:
                if self.path.startswith("/sim/"):
                    r = SIM[nom](*args)
                else:
                    m = getattr(API, nom, None)
                    if nom.startswith("_") or not callable(m):
                        raise AttributeError("la finestra crida '%s', que no existeix" % nom)
                    r = m(*args)
                cos = json.dumps({"ok": r}, allow_nan=False).encode()     # el pywebview tambe ho passa per JSON
            except Exception as e:      # noqa: BLE001
                registre.append("%s%r\n%s" % (nom, tuple(args), traceback.format_exc()))
                cos = json.dumps({"err": "%s: %s" % (type(e).__name__, e)}).encode()
            self._envia(cos)

        def log_message(self, *a):
            pass

    def falla(tros, que, n=1):
        net.falles.append([tros, tuple(que) if isinstance(que, list) else que, n])

    def neteja():
        net.falles.clear()

    def posa(nom, text):
        p = os.path.join(os.environ["SIM_DIR"], nom)
        if text == "":
            if os.path.exists(p):
                os.remove(p)
        else:
            with open(p, "w") as fh:
                fh.write(str(text))
    SIM = {"falla": falla, "neteja": neteja, "posa": posa, "errors": lambda: registre, "crides": lambda: len(net.crides),
           "llistes": lambda: net.llistes, "canvia_llista": lambda pid, t: net.llistes[pid].update(t=t)}
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    sim = os.path.abspath(sys.argv[1])
    os.makedirs(sim, exist_ok=True)
    ple = "--ple" in sys.argv and not os.path.exists(os.path.join(sim, "MUSICA"))
    API, net = prepara(sim, "--buit" in sys.argv, audio=os.environ.get("SIM_AUDIO"))
    if ple:
        import biblioteca_sim
        from nucli import config
        biblioteca_sim.omple(os.path.join(sim, "MUSICA"), net.dir)
        config.actualitza({"classificacio": {"generes": biblioteca_sim.LLISTA}})
    port = int(next((x for x in sys.argv[2:] if x.isdigit()), 0))
    s = serveix(API, net, port)
    print("http://127.0.0.1:%d/" % s.server_address[1], flush=True)
    threading.Event().wait()
