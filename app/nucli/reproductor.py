# -*- coding: utf-8 -*-
"""
Reproductor integrat: un servidor local (nomes 127.0.0.1) que passa els
fitxers d'audio a la finestra perque els pugui sonar l'etiqueta <audio>.

No serveix qualsevol fitxer: la finestra demana un enllac per a un fitxer
concret (url_de) i rep una adreca amb un codi aleatori. Accepta peticions
"Range" perque es pugui saltar a qualsevol punt de la canco.
"""
import mimetypes
import os
import re
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_srv = None
_fitxers = {}
_bloq = threading.Lock()

MIME = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".flac": "audio/flac",
        ".wav": "audio/wav", ".ogg": "audio/ogg", ".opus": "audio/ogg", ".aiff": "audio/aiff", ".aif": "audio/aiff"}


class _H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _fitxer(self):
        m = re.match(r"^/a/([A-Za-z0-9_\-]+)/", self.path)
        return _fitxers.get(m.group(1)) if m else None

    def do_HEAD(self):
        self.do_GET(cos=False)

    def do_GET(self, cos=True):
        p = self._fitxer()
        if not p or not os.path.isfile(p):
            self.send_response(404)
            self.end_headers()
            return
        mida = os.path.getsize(p)
        ini, fi = 0, mida - 1
        rang = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rang or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                ini = int(m.group(1))
                if m.group(2):
                    fi = min(int(m.group(2)), mida - 1)
            else:
                ini = max(0, mida - int(m.group(2)))
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (ini, fi, mida))
        else:
            self.send_response(200)
        tipus = MIME.get(os.path.splitext(p)[1].lower()) or mimetypes.guess_type(p)[0] or "application/octet-stream"
        self.send_header("Content-Type", tipus)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fi - ini + 1))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not cos:
            return
        # Un tros cada cop, i el fitxer es tanca abans d'enviar-lo: si el reproductor
        # queda en pausa (la connexio s'espera), el fitxer NO queda obert i es pot
        # moure o esborrar (triar una opcio mentre sona: "l'esta fent servir un altre programa").
        pos, queda = ini, fi - ini + 1
        try:
            while queda > 0:
                try:
                    with open(p, "rb") as fh:
                        fh.seek(pos)
                        b = fh.read(min(1 << 16, queda))
                except OSError:
                    break                       # l'han mogut o esborrat
                if not b:
                    break
                self.wfile.write(b)
                pos += len(b)
                queda -= len(b)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass


def _servidor():
    global _srv
    with _bloq:
        if _srv is None:
            _srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
            _srv.daemon_threads = True
            threading.Thread(target=_srv.serve_forever, daemon=True, name="audio").start()
        return _srv


def url_de(path):
    """L'adreca per sonar 'path' a la finestra."""
    if not path or not os.path.isfile(path):
        return ""
    s = _servidor()
    with _bloq:
        for tok, p in _fitxers.items():
            if p == path:
                break
        else:
            tok = secrets.token_urlsafe(12)
            _fitxers[tok] = path
            if len(_fitxers) > 2000:
                _fitxers.pop(next(iter(_fitxers)))
    return "http://127.0.0.1:%d/a/%s/%s" % (s.server_address[1], tok,
                                            urllib.parse.quote(os.path.basename(path)))
