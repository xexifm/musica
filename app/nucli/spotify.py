# -*- coding: utf-8 -*-
"""
Spotify: llegir les teves llistes, les "Cancons que m'agraden" i buscar.

Login d'usuari (Authorization Code): el primer cop s'obre el navegador, li
dones a "Agree" i el permis queda desat (xifrat) a la configuracio. Despres
es renova sol.

Spotify ha anat tancant portes a les apps en mode desenvolupament (la
darrera, el febrer del 2026: /playlists/{id}/tracks passa a /items i les
llistes que no son teves ja no deixen llegir les cancons). Per aixo, per
llegir una llista es proven, per ordre:
    1) /playlists/{id}/items     (l'endpoint nou)
    2) /playlists/{id}/tracks    (el de sempre)
    3) les cancons que venen dins la fitxa de la llista
    4) la pagina publica d'Spotify (sense API; maxim 100 cancons)
"""
import base64
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config

SCOPES = "playlist-read-private playlist-read-collaborative user-library-read"
# Per fer sonar una canco al teu Spotify (PC o mobil) des del programa (cal Premium)
SCOPES_SONAR = "user-modify-playback-state user-read-playback-state"
# Per fer les llistes "DJ + Genere" (llistes_dj.py)
SCOPES_LLISTES = "playlist-modify-private playlist-modify-public"
LIKED = "__liked__"
NO_ES_SPOTIFY = "La resposta no és d'Spotify: potser el wifi et demana entrar en una pàgina abans de deixar-te navegar"
UA_WEB = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


class ErrorSpotify(Exception):
    def __init__(self, codi, missatge=""):
        self.codi = codi
        self.missatge = missatge or ""
        self.espera = 0            # els segons que demana Spotify en un 429
        Exception.__init__(self, codi, self.missatge)

    def __str__(self):
        return self.frase()

    def frase(self):
        """El que llegeix l'usuari."""
        m = self.missatge
        if self.codi == 0:
            return m or "Spotify no respon"
        if self.codi == 429 and self.espera > 60:
            return "Spotify no em deixa fer més cerques fins %s, perquè n'hi he fet massa" % hora_de(time.time() + self.espera)
        if self.codi == 429:
            return "Spotify diu que li he fet massa consultes seguides. Espera una estona i torna-ho a provar"
        if self.codi >= 500:
            return "Spotify té problemes ara mateix (error %s). Torna-ho a provar d'aquí a una estona" % self.codi
        if self.codi == 401:
            return "Spotify no accepta la connexió. Torna a connectar-lo a Configuració > Spotify" + (" (%s)" % m if m else "")
        if self.codi == 403 and "scope" in m.lower():
            return "falta un permís d'Spotify. Torna a connectar-lo a Configuració > Spotify"
        return "Spotify ha dit que no (error %s%s)" % (self.codi, ": " + m if m else "")


def hora_de(quan):
    """"a les 3:10" (o "a les 3:10 de demà", o el dia)."""
    t, ara = time.localtime(quan), time.localtime()
    dies = (time.mktime(t[:3] + (12, 0, 0, 0, 0, -1)) - time.mktime(ara[:3] + (12, 0, 0, 0, 0, -1))) / 86400
    una = "a la" if t.tm_hour in (1, 13) else "a les"
    return "%s %d:%02d%s" % (una, t.tm_hour, t.tm_min, "" if round(dies) == 0 else " de demà" if round(dies) == 1
                             else " del %d/%d" % (t.tm_mday, t.tm_mon))


# --- la cerca d'Spotify te un limit: si se'n fan massa la tanca hores (report del 27/12/2026: 95 cancons sense buscar, i el
# programa ho provava una i altra vegada sense dir fins quan). Es recorda fins quan i no s'hi torna abans.
CERCA_CADA = 0.4         # segons entre cerques, a tot el programa
_TORN, _ultima = threading.Lock(), [0.0]


def _ruta_pausa():
    return config.ruta_dades("spotify_pausa.json")


def pausa_cerca(cid=None):
    """Els segons que falten perque Spotify deixi tornar a buscar (0 = ja es pot). El limit es de cada app."""
    d = config.llegeix_json(_ruta_pausa(), {}) or {}
    if cid is not None and d.get("app") != cid:
        return 0
    return max(0, int(d.get("fins", 0) - time.time() + 0.999))


def _torn_cerca():
    with _TORN:
        falta = _ultima[0] + CERCA_CADA - time.time()
        if 0 < falta <= CERCA_CADA:
            time.sleep(falta)
        _ultima[0] = time.time()


def _massa(espera):
    e = ErrorSpotify(429, "Too Many Requests")
    e.espera = espera
    return e


def _say(feina, msg):
    if feina is not None:
        feina.say(msg)


def redirect_uri(c=None):
    c = c or config.carrega()
    return "http://127.0.0.1:%d/callback" % int(c["spotify"].get("port") or 48721)


def _http(url, capceleres=None, timeout=30):
    h = {"User-Agent": UA_WEB, "Accept-Language": "ca,es;q=0.9,en;q=0.8"}
    h.update(capceleres or {})
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _token_request(camps, cid, secret):
    data = urllib.parse.urlencode(camps).encode()
    auth = base64.b64encode(("%s:%s" % (cid, secret)).encode()).decode()
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token", data=data,
        headers={"Authorization": "Basic " + auth,
                 "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=30) as r:
        try:
            return json.load(r)
        except ValueError:
            raise ErrorSpotify(0, NO_ES_SPOTIFY)


PAGINA_OK = """<!doctype html><html lang="ca"><head><meta charset="utf-8"><title>Musica</title>
<style>
body{margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
font-family:'Segoe UI',system-ui,sans-serif;background:radial-gradient(circle at 30%% 20%%,#3b1d6e,#0d0b14 70%%);color:#f3eefc}
.c{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);padding:40px 48px;
border-radius:20px;text-align:center;max-width:460px;backdrop-filter:blur(8px)}
.d{width:84px;height:84px;margin:0 auto 18px;border-radius:50%%;
background:repeating-radial-gradient(#111 0 2px,#1d1d1d 2px 4px);position:relative;animation:g 3s linear infinite}
.d:after{content:'';position:absolute;inset:30px;border-radius:50%%;background:linear-gradient(135deg,#ff4fd8,#5ee7ff)}
@keyframes g{to{transform:rotate(360deg)}}
h2{margin:0 0 8px}p{color:#c9bfe0;line-height:1.5}</style></head>
<body><div class="c"><div class="d"></div><h2>%s</h2><p>%s</p></div></body></html>"""


class Spotify:
    def __init__(self, feina=None, c=None):
        self.feina = feina
        self.c = c or config.carrega()
        self.cid = self.c["spotify"].get("client_id", "").strip()
        self.secret = self.c["spotify"].get("client_secret", "").strip()
        self.token = ""
        self.token_fins = 0

    # --- credencials ----------------------------------------------------------
    def te_credencials(self):
        return bool(self.cid and self.secret)

    def _desa_refresh(self, tok, scopes=None):
        canvi = {"spotify": {"refresh_token": tok}}
        if scopes is not None:
            canvi["spotify"]["scopes"] = scopes
        self.c = config.actualitza(canvi)

    def connecta(self, permet_login=True, scopes_necessaris=""):
        """Torna un token valid. Si cal, obre el navegador per fer login."""
        refresh = self.c["spotify"].get("refresh_token", "")
        tinc = set((self.c["spotify"].get("scopes") or "").split())
        falten = set(scopes_necessaris.split()) - tinc if refresh else set()
        # (amb falten: abans, si ja estava connectat, no demanava mai el permis nou: "Insufficient client scope")
        if self.token and time.time() < self.token_fins - 60 and not falten:
            return self.token
        if not self.te_credencials():
            raise ErrorSpotify(0, "Falten el Client ID i el secret d'Spotify (Configuracio).")
        if refresh and not falten:
            try:
                d = _token_request({"grant_type": "refresh_token", "refresh_token": refresh},
                                   self.cid, self.secret)
                if d.get("refresh_token") or d.get("scope"):
                    self._desa_refresh(d.get("refresh_token") or refresh, d.get("scope"))
                self.token = d["access_token"]
                self.token_fins = time.time() + int(d.get("expires_in", 3600))
                return self.token
            except urllib.error.HTTPError as e:
                # nomes 400/401 vol dir que el permis ja no val. Un 429 o un 5xx es que Spotify
                # no respon be ara: abans tambe s'obria el navegador per tornar a fer login
                if e.code not in (400, 401, 403):
                    raise ErrorSpotify(e.code, "Spotify no respon be ara mateix: torna-ho a provar d'aqui una estona.")
                _say(self.feina, "   El permis d'Spotify ha caducat (HTTP %s). Cal tornar a fer login." % e.code)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                raise ErrorSpotify(0, "No tinc connexió amb Spotify: mira la connexió a Internet (%s)" % getattr(e, "reason", e))
        elif falten:
            _say(self.feina, "   Cal tornar a fer login a Spotify per donar un permis nou (%s)."
                 % ", ".join(sorted(falten)))
        if not permet_login or getattr(self.feina, "sense_finestra", False):
            raise ErrorSpotify(401, "Cal connectar Spotify (Configuracio > Connectar).")
        return self.login_navegador()

    def login_navegador(self):
        import http.server
        import secrets as _s
        import webbrowser
        estat = _s.token_urlsafe(12)
        red = redirect_uri(self.c)
        port = int(self.c["spotify"].get("port") or 48721)
        url = "https://accounts.spotify.com/authorize?" + urllib.parse.urlencode({
            "client_id": self.cid, "response_type": "code", "redirect_uri": red,
            "scope": " ".join((SCOPES, SCOPES_SONAR, SCOPES_LLISTES)), "state": estat, "show_dialog": "false"})
        resp = {}

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if not q:
                    self.send_response(404)
                    self.end_headers()
                    return
                resp["code"] = (q.get("code") or [None])[0]
                resp["error"] = (q.get("error") or [None])[0]
                resp["state"] = (q.get("state") or [None])[0]
                ok = bool(resp["code"]) and resp["state"] == estat
                cos = (PAGINA_OK % (("Spotify connectat", "Tot correcte. Ja pots tancar aquesta pestanya "
                                     "i tornar al programa.") if ok else
                                    ("Alguna cosa no ha anat be", "Torna-ho a provar des del programa.")
                                    )).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(cos)))
                self.end_headers()
                self.wfile.write(cos)

            def log_message(self, *a):
                pass

        try:
            srv = http.server.HTTPServer(("127.0.0.1", port), H)
        except OSError as e:
            raise ErrorSpotify(0, "No puc obrir el port %d (%s). Potser hi ha una altra finestra "
                                  "del programa esperant el login: tanca-la i torna-hi." % (port, e))
        srv.timeout = 1
        _say(self.feina, "")
        _say(self.feina, "   Cal que t'identifiquis a Spotify (nomes aquest cop).")
        _say(self.feina, "   T'he obert el navegador: dona-li a 'Agree' i torna aqui.")
        _say(self.feina, "   Si no s'obre sol, enganxa aquesta adreca al navegador:")
        _say(self.feina, "   " + url)
        try:
            webbrowser.open(url)
        except Exception:
            pass
        limit = time.time() + 240
        try:
            while not resp and time.time() < limit:
                if self.feina is not None and self.feina.aturant:
                    break
                srv.handle_request()
        finally:
            srv.server_close()
        if self.feina is not None:
            self.feina.comprova()
        if resp.get("error"):
            raise ErrorSpotify(0, "Spotify ha respost '%s'. Si diu INVALID_CLIENT, revisa el Client ID. "
                                  "Si diu redirect_uri_mismatch, a l'app d'Spotify hi ha d'haver "
                                  "exactament aquesta Redirect URI: %s" % (resp["error"], red))
        if not resp.get("code"):
            raise ErrorSpotify(0, "No he rebut resposta d'Spotify en 4 minuts. Torna-ho a provar.")
        if resp.get("state") != estat:
            raise ErrorSpotify(0, "La resposta d'Spotify no quadra. Torna-ho a provar.")
        try:
            d = _token_request({"grant_type": "authorization_code", "code": resp["code"],
                                "redirect_uri": red}, self.cid, self.secret)
        except urllib.error.HTTPError as e:
            raise ErrorSpotify(e.code, "Spotify no accepta el codi. Revisa el secret i que la "
                                       "Redirect URI sigui exactament %s" % red)
        if d.get("refresh_token"):
            self._desa_refresh(d["refresh_token"], d.get("scope") or " ".join((SCOPES, SCOPES_SONAR, SCOPES_LLISTES)))
        _say(self.feina, "   Spotify connectat. No et tornare a demanar el login.")
        self.token = d["access_token"]
        self.token_fins = time.time() + int(d.get("expires_in", 3600))
        return self.token

    def desconnecta(self):
        self.c = config.actualitza({"spotify": {"refresh_token": "", "scopes": ""}})
        self.token = ""

    # --- API --------------------------------------------------------------------
    def api(self, url, timeout=20, metode="GET", cos=None):
        if not url.startswith("http"):
            url = "https://api.spotify.com/v1" + url
        cerca = "/v1/search?" in url
        if cerca and pausa_cerca(self.cid):
            raise _massa(pausa_cerca(self.cid))
        tok = self.connecta()
        if cerca:
            _torn_cerca()
        dades = json.dumps(cos).encode() if cos is not None else (b"" if metode != "GET" else None)
        req = urllib.request.Request(url, data=dades, method=metode,
                                     headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        for intent in range(3):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    cru = r.read()
                    try:
                        return json.loads(cru) if cru.strip() else {}
                    except ValueError:         # el wifi d'un hotel, un proxy...: no es Spotify qui contesta
                        raise ErrorSpotify(0, NO_ES_SPOTIFY)
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    try:
                        espera = int(e.headers.get("Retry-After", "3"))
                    except Exception:
                        espera = 3
                    if intent >= 1 or espera > 6:         # tornar-hi abans d'hora no serveix de res
                        if cerca and espera > 6:
                            config.escriu_json(_ruta_pausa(), {"app": self.cid, "fins": time.time() + espera})
                        raise _massa(espera)
                    time.sleep(espera + 1)
                    continue
                if e.code >= 500 and intent < 2 and metode in ("GET", "PUT"):   # un ensopec d'Spotify
                    time.sleep(2 * (intent + 1))
                    continue
                cos = ""
                try:
                    cos = (json.loads(e.read().decode("utf-8", "replace"))
                           .get("error", {}).get("message", ""))
                except Exception:
                    pass
                raise ErrorSpotify(e.code, cos)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if intent >= 2:
                    raise ErrorSpotify(0, "No tinc connexió amb Spotify: mira la connexió a Internet (%s)" % getattr(e, "reason", e))
                time.sleep(2)
        raise ErrorSpotify(0, "Spotify no respon")

    def jo(self):
        return self.api("/me")

    # --- llistes ------------------------------------------------------------------
    def les_meves_llistes(self):
        """Totes les llistes que tens a la biblioteca (teves i seguides)."""
        out, url = [], "/me/playlists?limit=50"
        jo = {}
        try:
            jo = self.jo()
        except ErrorSpotify:
            pass
        while url:
            d = self.api(url)
            for p in d.get("items") or []:
                if not p or not p.get("id"):
                    continue
                tr = p.get("tracks") or p.get("items") or {}
                imgs = p.get("images") or []
                owner = p.get("owner") or {}
                out.append({
                    "id": p["id"], "nom": p.get("name") or "?",
                    "propietari": owner.get("display_name") or owner.get("id") or "",
                    "meva": bool(jo.get("id")) and owner.get("id") == jo.get("id"),
                    "total": (tr.get("total") if isinstance(tr, dict) else None),
                    "imatge": _imatge(imgs, petita=True),
                })
            url = d.get("next")
        return out

    def cancons_llista(self, pid):
        """(cancons, avis)."""
        if pid == LIKED:
            return self.cancons_que_magraden(), ""
        if not self.te_credencials():
            # sense compte de desenvolupador (p. ex. sense Premium): la pagina publica
            out = playlist_embed(pid)
            return out, ("sense connectar Spotify nomes es llegeixen les 100 primeres"
                         if len(out) >= 100 else "")
        base = "/playlists/" + pid
        intents, ultim = [], None
        for etiqueta, ruta in (("items", base + "/items?limit=50&additional_types=track"),
                               ("tracks", base + "/tracks?limit=100&additional_types=track")):
            try:
                out, url = [], ruta
                d = {}
                while url:
                    d = self.api(url)
                    out += extreu_items(d.get("items"))
                    url = d.get("next")
                if out or d.get("total") == 0:          # (una llista buida no es un error)
                    return out, ""
                intents.append("%s: 0 cancons" % etiqueta)
            except ErrorSpotify as e:
                intents.append("%s: HTTP %s" % (etiqueta, e.codi))
                ultim = e
                if e.codi not in (400, 403, 404):
                    raise
        try:
            d = self.api(base)
            tr = d.get("tracks") or d.get("items") or {}
            out = extreu_items(tr.get("items") if isinstance(tr, dict) else None)
            if out:
                total = tr.get("total") or len(out)
                return out, ("nomes les %d primeres de %d" % (len(out), total)
                             if total > len(out) else "")
            intents.append("fitxa: 0 cancons")
        except ErrorSpotify as e:
            intents.append("fitxa: HTTP %s" % e.codi)
            ultim = e
        try:
            out = playlist_embed(pid)
            if out:
                avis = ("llegida de la pagina publica: com a molt hi surten les 100 primeres"
                        if len(out) >= 100 else "")
                return out, avis
            intents.append("pagina publica: 0 cancons")
        except Exception as e:
            intents.append("pagina publica: %s" % type(e).__name__)
        _say(self.feina, "       (" + "; ".join(intents) + ")")
        if ultim:
            raise ultim
        raise ErrorSpotify(0, "cap via m'ha donat cancons")

    def cancons_que_magraden(self):
        self.connecta(scopes_necessaris="user-library-read")
        out, url = [], "/me/tracks?limit=50"
        while url:
            d = self.api(url)
            out += extreu_items(d.get("items"))
            url = d.get("next")
            if self.feina is not None:
                self.feina.comprova()
        return out

    # --- cerca ---------------------------------------------------------------------
    # --- fer sonar ------------------------------------------------------------------
    def sona(self, track_id):
        """Fa sonar la canco sencera al teu Spotify obert (PC, mobil...). Cal Premium.
           Torna "" si ha anat be, o el motiu si no."""
        tinc = set((self.c["spotify"].get("scopes") or "").split())
        if set(SCOPES_SONAR.split()) - tinc:
            return "permis"
        uri = {"uris": ["spotify:track:" + track_id]}
        try:
            self.api("/me/player/play", metode="PUT", cos=uri)
            return ""
        except ErrorSpotify as e:
            if e.codi == 403:
                return "premium" if "premium" in e.missatge.lower() else "permis"
            if e.codi != 404:
                return "error: %s" % e.missatge
        # cap aparell actiu: el primer que hi hagi (l'Spotify obert pero aturat)
        try:
            aparells = self.api("/me/player/devices").get("devices") or []
        except ErrorSpotify:
            aparells = []
        if not aparells:
            return "cap"
        try:
            self.api("/me/player/play?device_id=%s" % aparells[0]["id"], metode="PUT", cos=uri)
            return ""
        except ErrorSpotify as e:
            return "error: %s" % e.missatge

    def troba_id(self, artista, titol, durada=0, nom=""):
        """(id, dubte) d'una canco que tens en local, per escoltar-la a Spotify. dubte: per que pot no
           ser la teva ("a Spotify hi ha un remix..."), o "" si es segura. nom: el del fitxer."""
        from . import a_spotify
        if not artista:
            r = self.cerca(titol, 10)
            return (r[0].get("id"), "la teva no diu l'artista") if r else (None, "")
        prefix = (config.carrega().get("etiquetes") or {}).get("prefix_remix", "")
        t, _grau, motiu = a_spotify.troba(lambda q: self.cerca(q, 10), artista, titol, durada or 0, nom=nom, prefix=prefix)
        return (t["id"], motiu) if t else (None, "")

    def cerca(self, q, limit=10):
        d = self.api("/search?type=track&limit=%d&q=%s" % (min(limit, 10), urllib.parse.quote(q)))
        return [_track(it) for it in (d.get("tracks") or {}).get("items", []) if it]

    def canco(self, id_):
        """Una canco pel seu id (la que ja se sap quina es)."""
        return _track(self.api("/tracks/" + urllib.parse.quote(id_)))

    def de_enllac(self, url):
        """Cancons d'un enllac d'Spotify (canco, album o llista). (nom, cancons)."""
        m = re.search(r'(track|album|playlist)[/:]([A-Za-z0-9]{10,})', url or "")
        if not m:
            return None, []
        tipus, sid = m.group(1), m.group(2)
        if tipus == "track":
            t = _track(self.api("/tracks/" + sid))
            return "%s - %s" % (", ".join(t["artists"]), t["title"]), [t]
        if tipus == "album":
            a = self.api("/albums/" + sid)
            out = []
            img = _imatge(a.get("images") or [])
            for it in (a.get("tracks") or {}).get("items", []):
                t = _track(it)
                t["cover"] = t["cover"] or img
                t["year"] = t["year"] or (a.get("release_date") or "")[:4]
                out.append(t)
            return a.get("name", "Album"), out
        tr, _avis = self.cancons_llista(sid)
        nom = sid
        try:
            nom = self.api("/playlists/%s?fields=name" % sid).get("name") or sid
        except ErrorSpotify:
            pass
        return nom, tr


def _imatge(imgs, petita=False):
    if not imgs:
        return ""
    if petita:
        ordenades = sorted([i for i in imgs if i.get("url")], key=lambda i: i.get("width") or 9999)
        for i in ordenades:
            if (i.get("width") or 0) >= 150:
                return i["url"]
        return ordenades[-1]["url"] if ordenades else ""
    return imgs[0].get("url", "")


def _track(t):
    alb = t.get("album") or {}
    return {
        "id": t.get("id") or "",
        "title": t.get("name") or "",
        "artists": [a.get("name", "") for a in t.get("artists", []) if a],
        "album": alb.get("name", ""),
        "year": (alb.get("release_date") or "")[:4],
        "cover": _imatge(alb.get("images") or []),
        "cover_petita": _imatge(alb.get("images") or [], petita=True),
        "dur": round((t.get("duration_ms") or 0) / 1000),
    }


def extreu_items(items):
    """Els items d'una llista (format vell 'track' o nou 'item')."""
    out = []
    for it in items or []:
        t = (it or {}).get("item") or (it or {}).get("track") or {}
        if not t.get("name") or (t.get("type") and t.get("type") != "track"):
            continue
        out.append(_track(t))
    return out


# ---------------------------------------------------------------------------
#  Pagina publica (sense API)
# ---------------------------------------------------------------------------
def _item_track(x):
    if not isinstance(x, dict):
        return None
    tit = x.get("title") or x.get("name")
    if not isinstance(tit, str) or not tit.strip():
        return None
    arts = []
    sub = x.get("subtitle")
    if isinstance(sub, str) and sub.strip():
        arts = [a.strip() for a in re.split(r'\s*,\s*', sub) if a.strip()]
    for k in ("artists", "artist"):
        v = x.get(k)
        if isinstance(v, list) and v:
            nous = [(a.get("name") if isinstance(a, dict) else a) for a in v]
            nous = [n for n in nous if isinstance(n, str) and n.strip()]
            if nous:
                arts = nous
        elif isinstance(v, str) and v.strip():
            arts = [v.strip()]
    if not arts:
        return None
    dur = x.get("duration") or x.get("duration_ms") or 0
    try:
        dur = round(int(dur) / 1000)
    except Exception:
        dur = 0
    cover = ""
    ca = x.get("coverArt") or x.get("album") or {}
    if isinstance(ca, dict):
        for src in (ca.get("sources") or (ca.get("images") if isinstance(ca.get("images"), list) else []) or []):
            if isinstance(src, dict) and src.get("url"):
                cover = src["url"]
                break
    uri = x.get("uri") or ""
    return {"id": uri.split(":")[-1] if uri.startswith("spotify:track:") else "",
            "title": tit.strip(), "artists": arts, "album": "",
            "year": "", "cover": cover, "cover_petita": cover, "dur": dur}


def _troba_tracklist(node):
    millor, pila = [], [node]
    while pila:
        n = pila.pop()
        if isinstance(n, dict):
            pila.extend(n.values())
        elif isinstance(n, list):
            if len(n) >= 3 and len(n) > len(millor):
                bons = [c for c in (_item_track(x) for x in n) if c]
                if len(bons) >= 3 and len(bons) >= 0.7 * len(n) and len(bons) > len(millor):
                    millor = bons
            pila.extend(n)
    return millor


def playlist_embed(pid):
    html = _http("https://open.spotify.com/embed/playlist/" + pid).decode("utf-8", "replace")
    for patro in (r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>',
                  r'<script[^>]*type="application/json"[^>]*>(.*?)</script>'):
        for m in re.finditer(patro, html, re.S):
            try:
                trobat = _troba_tracklist(json.loads(m.group(1)))
            except Exception:
                continue
            if trobat:
                return trobat
    return []


def tros_embed(track_id):
    """El tros de 30 s d'una canco (i el titol, artistes i caratula), llegit de la pagina
       publica del reproductor d'Spotify (open.spotify.com/embed/track/ID). L'API ja no el
       dona a les apps noves (preview_url = null des del 2024). Torna {} si no n'hi ha."""
    html = _http("https://open.spotify.com/embed/track/" + track_id).decode("utf-8", "replace")
    out = {}
    m = re.search(r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if m:
        try:
            pila = [json.loads(m.group(1))]
        except Exception:
            pila = []
        while pila:
            n = pila.pop()
            if isinstance(n, dict):
                ap = n.get("audioPreview")
                if isinstance(ap, dict) and ap.get("url") and not out.get("url"):
                    out["url"] = ap["url"]
                    out["titol"] = n.get("name") or n.get("title") or ""
                    arts = n.get("artists") or []
                    out["artistes"] = [a.get("name", "") for a in arts if isinstance(a, dict)]
                    imgs = ((n.get("visualIdentity") or {}).get("image") or n.get("images")
                            or (n.get("coverArt") or {}).get("sources") or [])
                    if imgs and isinstance(imgs[0], dict):
                        out["caratula"] = imgs[0].get("url", "")
                pila.extend(n.values())
            elif isinstance(n, list):
                pila.extend(n)
    if not out.get("url"):
        m = re.search(r'"audioPreview"\s*:\s*\{\s*"url"\s*:\s*"([^"]+)"', html)
        if m:
            out["url"] = m.group(1).replace("\\u002F", "/")
    return out


def id_de_llista(text):
    """L'ID d'una llista a partir d'un enllac o del mateix ID."""
    text = (text or "").strip()
    m = re.search(r'playlist[/:]([A-Za-z0-9]{10,})', text)
    if m:
        return m.group(1)
    return text if re.fullmatch(r'[A-Za-z0-9]{10,}', text) else ""
