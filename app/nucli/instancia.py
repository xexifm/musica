# -*- coding: utf-8 -*-
"""
Una sola finestra del programa.

La primera que s'obre escolta en un port local (nomes 127.0.0.1). Si n'obres
una altra (doble clic, Mp3tag, la baixada programada...) no s'obre res de nou:
li passa el missatge a la que ja hi ha i plega. Aixi:
  - l'acces directe et porta a la finestra oberta en comptes d'obrir-ne dues;
  - si la baixada programada arriba amb el programa obert, la fa la finestra.
"""
import json
import socket
import threading

PORT = 47821


def envia(missatge, port=PORT, timeout=3.0):
    """Envia un missatge a la finestra oberta. True si n'hi havia una."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
            s.sendall((json.dumps(missatge) + "\n").encode("utf-8"))
            s.settimeout(timeout)
            return s.recv(16).startswith(b"OK")
    except OSError:
        return False


class Servidor:
    def __init__(self, en_missatge, port=PORT):
        self.en_missatge = en_missatge
        self.port = port
        self.sock = None

    def comenca(self):
        """True si som la primera instancia (i ara escoltem)."""
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:                    # Linux (proves): tornar a obrir de seguida despres de tancar
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", self.port))
        except OSError:
            s.close()
            return False
        s.listen(8)
        self.sock = s
        threading.Thread(target=self._bucle, daemon=True, name="instancia").start()
        return True

    def _bucle(self):
        while True:
            try:
                c, addr = self.sock.accept()
            except OSError:
                return
            if addr[0] != "127.0.0.1":
                c.close()
                continue
            threading.Thread(target=self._atendre, args=(c,), daemon=True).start()

    def _atendre(self, c):
        with c:
            c.settimeout(5)
            buf = b""
            try:
                while not buf.endswith(b"\n") and len(buf) < 1 << 20:
                    b = c.recv(65536)
                    if not b:
                        break
                    buf += b
                msg = json.loads(buf.decode("utf-8"))
                c.sendall(b"OK\n")
            except Exception:
                return
        try:
            self.en_missatge(msg)
        except Exception:
            pass
