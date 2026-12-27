# -*- coding: utf-8 -*-
"""
Un mon de mentida per provar el programa SENCER (sense internet, ni Spotify, ni Soulseek):
  - CATALEG: les cancons que existeixen, amb els casos que a la vida real donen problemes;
  - Internet: fa de Spotify, iTunes, Deezer, MusicBrainz i SoundCloud (substitueix urllib.urlopen), i
    tambe falla com ells (FALLES: 429, 403, 500, talls, respostes que no son JSON);
  - Soulseek: escriu mon.json i els mp3 per al sockseek fals (sockseek.py).
"""
import io
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from email.message import Message

# (artistes, titol, durada, any, genere, que passa a Soulseek)
CATALEG = [
    (["FISHER"], "Losing It", 27, 2018, "house", "be"),
    (["Avicii"], "Levels - Radio Edit", 21, 2011, "edm", "be"),
    (["Avicii", "Skrillex"], "Levels - Skrillex Remix", 33, 2011, "edm", "be"),
    (["The Beatles"], "Come Together - Remastered 2009", 27, 2009, "rock", "be"),
    (["The Beatles"], "Yesterday - Remastered 2009", 21, 2009, "rock", "tallada_primer"),
    (["Rosalía"], "MALAMENTE - Cap.1: Augurio", 33, 2018, "pop", "be"),
    (["Txarango"], "Músic de carrer", 27, 2012, "catala", "be"),
    (["Oques Grasses"], "Sta guai", 21, 2019, "catala", "nom_rar"),
    (["Manel"], "La jungla", 40, 2013, "catala", "altres_artistes"),
    (["Bad Bunny"], "Tití Me Preguntó", 27, 2022, "reggaeton", "be"),
    (["Kase.O", "SFDK"], "Ringui Dingui - con SFDK", 33, 2016, "hiphop", "be"),
    (["Daft Punk", "Pharrell Williams", "Nile Rodgers"], "Get Lucky (feat. Pharrell Williams & Nile Rodgers) - Radio Edit", 21, 2013, "disco", "be"),
    (["Chris Lake", "NPC"], "A Drug From God", 40, 2023, "house", "tallada_sempre"),
    (["Purple Disco Machine", "Sophie and the Giants"], "Hypnotized", 27, 2020, "disco", "karaoke_primer"),
    (["U2"], "One", 33, 1991, "rock", "be"),
    (["AC/DC"], "T.N.T.", 21, 1975, "rock", "be"),
    (["Dua Lipa"], "Don't Start Now", 27, 2019, "pop", "be"),
    (["M83"], "Midnight City", 40, 2011, "pop", "directe"),
    (["Кино"], "Группа крови", 33, 1988, "rock", "be"),
    (["Mau P"], "Drugs From Amsterdam", 27, 2022, "house", "incompleta"),
    (["Anyma", "Chris Avantgarde"], "Eternity", 33, 2022, "techno", "notrobada"),
    (["Peggy Gou"], "(It Goes Like) Nanana - Edit", 21, 2023, "house", "be"),
    (["Marc Anthony"], "Vivir Mi Vida", 27, 2013, "latin", "trencada"),
    (["Oasis"], "Wonderwall - Remastered", 33, 1995, "rock", "nomes_directe"),
    (["Pep & Sons"], "What? <b>Why</b> / \"Quotes\": 100%", 27, 2020, "pop", "be"),
    (["Artista Molt Llarg " * 6], "Un titol que no s'acaba mai " * 6, 21, 2020, "pop", "be"),
]


def sa(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def paraules(s):
    return [w for w in re.sub(r"[^\w]+", " ", s.lower()).split() if w]


def track(i, c=None):
    a, t, d, y, _g, _s = c or CATALEG[i]
    alb = {"id": "alb%018d" % i, "name": t.split(" - ")[0], "release_date": "%d-05-01" % y,
           "images": [{"url": "https://i.scdn.co/image/%d-640" % i, "width": 640}, {"url": "https://i.scdn.co/image/%d-300" % i, "width": 300}]}
    return {"id": "trk%019d" % i, "type": "track", "name": t, "artists": [{"name": x, "id": "ar"} for x in a], "album": alb,
            "duration_ms": d * 1000 + 300, "uri": "spotify:track:trk%019d" % i}


class Resposta(io.BytesIO):
    def __init__(self, cos, codi=200, capceleres=None):
        super().__init__(cos)
        self.status = self.code = codi
        self.headers = Message()
        for k, v in (capceleres or {}).items():
            self.headers[k] = v

    def getcode(self):
        return self.status

    def info(self):
        return self.headers


class Internet:
    """falles: [(tros d'URL, que, vegades)]. que: 429, 403, 500, "tall", "brossa", "lent". vegades: -1 = sempre."""

    def __init__(self, dir_mp3, cataleg=None):
        self.cat = list(cataleg or CATALEG)
        self.dir = dir_mp3
        self.falles, self.crides = [], []
        self.seg = [time.time(), 0]
        n = len(self.cat)
        self.llistes = {"plMEVA0000000000000001": {"name": "House i més", "owner": "jo", "t": [0, 1, 2, 12, 13, 19, 21]},
                        "plMEVA0000000000000002": {"name": "Català", "owner": "jo", "t": [6, 7, 8]},
                        "plMEVA0000000000000003": {"name": "Barreja <de> tot & més", "owner": "jo", "t": [x for x in range(n) if x not in (6, 7, 8)]},
                        "plMEVA0000000000000004": {"name": "Buida", "owner": "jo", "t": []},
                        "plALIENA00000000000001": {"name": "D'un amic", "owner": "amic", "t": [0, 9, 11, 14]}}
        self.agraden = [3, 4, 9, 16]
        self._original = urllib.request.urlopen

    def posa(self):
        urllib.request.urlopen = self.obre

    # --- el que contesta cada web ---
    def obre(self, req, timeout=None, **k):
        r = req if isinstance(req, urllib.request.Request) else urllib.request.Request(req)
        url = r.full_url
        host = urllib.parse.urlparse(url).hostname or ""
        if host in ("127.0.0.1", "localhost"):
            return self._original(req, timeout=timeout or 30, **k)
        metode = r.get_method()
        self.crides.append((time.time(), metode, url))
        for f in list(self.falles):
            if f[0] in url and f[2] != 0:
                f[2] -= 1
                return self._falla(f[1], url)
        q = {a: b[0] for a, b in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()}
        ruta = urllib.parse.urlparse(url).path
        cos = json.loads(r.data) if r.data and r.data[:1] == b"{" else (r.data or b"").decode() if r.data else None
        out = self._respon(host, metode, ruta, q, cos, url)
        if out is None:
            raise urllib.error.HTTPError(url, 404, "Not Found", Message(), io.BytesIO(b'{"error":{"status":404,"message":"Not found"}}'))
        if isinstance(out, bytes):
            return Resposta(out)
        return Resposta(json.dumps(out).encode())

    def _falla(self, que, url):
        if que == "tall":
            raise urllib.error.URLError("[Errno 11001] getaddrinfo failed")
        if que == "temps":
            raise TimeoutError("timed out")
        if que == "brossa":
            return Resposta(b"<html>Un proxy de l'hotel: accepta les condicions</html>")
        h = Message()
        if isinstance(que, tuple):
            que, h["Retry-After"] = que[0], str(que[1])
        elif que == 429:
            h["Retry-After"] = "1"
        raise urllib.error.HTTPError(url, que, "Falla", h, io.BytesIO(json.dumps({"error": {"status": que, "message": "falla simulada"}}).encode()))

    def _pag(self, url, tot, q, clau="items", mida=50):
        o, l = int(q.get("offset", 0)), min(int(q.get("limit", mida)), 100)
        base = url.split("?")[0]
        seg = "%s?offset=%d&limit=%d" % (base, o + l, l) if o + l < len(tot) else None
        return {clau: tot[o:o + l], "next": seg, "total": len(tot), "offset": o, "limit": l}

    def cerca(self, q):
        q = re.sub(r"\b(track|artist):", " ", q)
        vol = set(paraules(sa(q)) or paraules(q))
        punts = []
        for i, c in enumerate(self.cat):
            te = set(paraules(sa(" ".join(c[0]) + " " + c[1]))) | set(paraules(" ".join(c[0]) + " " + c[1]))
            n = len(vol & te)
            if n:
                punts.append((-n / max(1, len(vol)), i))
        return [track(i, self.cat[i]) for _p, i in sorted(punts) if _p <= -0.34]

    def _respon(self, host, metode, ruta, q, cos, url):
        if host == "accounts.spotify.com":
            return {"access_token": "tok", "expires_in": 3600, "scope": self.scopes, "token_type": "Bearer"}
        if host == "api.spotify.com":
            return self._spotify(metode, ruta.replace("/v1", "", 1), q, cos, url)
        if host == "open.spotify.com":
            pid = ruta.split("/")[-1]
            if "/embed/playlist/" in ruta and pid in self.llistes:
                ll = [{"title": track(i, self.cat[i])["name"], "subtitle": ", ".join(self.cat[i][0]), "duration": self.cat[i][2] * 1000,
                       "uri": "spotify:track:trk%019d" % i} for i in self.llistes[pid]["t"][:100]]
                return ('<html><script id="__NEXT_DATA__" type="application/json">%s</script></html>' % json.dumps({"props": {"trackList": ll}})).encode()
            if "/embed/track/" in ruta:
                return ('<script id="__NEXT_DATA__" type="application/json">%s</script>' % json.dumps(
                    {"e": {"name": "x", "artists": [{"name": "y"}], "audioPreview": {"url": "https://p.scdn.co/mp3/x"}}})).encode()
            return None
        if host in ("i.scdn.co", "is1-ssl.mzstatic.com", "coverartarchive.org"):
            with open(os.path.join(self.dir, "caratula.jpg"), "rb") as fh:
                return fh.read()
        if host == "itunes.apple.com":
            vol = [w for w in paraules(sa(q.get("term", ""))) if len(w) > 1]
            res = [{"trackName": c[1].split(" - ")[0], "artistName": " & ".join(c[0]), "trackTimeMillis": c[2] * 1000,
                    "releaseDate": "%d-01-01T00:00:00Z" % c[3], "primaryGenreName": c[4].title(),
                    "artworkUrl100": "https://is1-ssl.mzstatic.com/%d/100x100bb.jpg" % i}
                   for i, c in enumerate(self.cat) if vol and all(w in sa(" ".join(c[0]) + " " + c[1]) for w in vol)]
            return {"resultCount": len(res), "results": res}
        if host == "api.deezer.com":
            return self._deezer(ruta, q)
        if host == "musicbrainz.org":
            return {"artists": [], "recordings": []}
        return None

    GEN_DZ = {"house": (106, "Electro"), "edm": (113, "Dance"), "rock": (152, "Rock"), "pop": (132, "Pop"), "catala": (132, "Pop"),
              "reggaeton": (122, "Reggaeton"), "hiphop": (116, "Rap/Hip Hop"), "disco": (113, "Dance"), "techno": (106, "Electro"), "latin": (197, "Latin Music")}

    def _deezer(self, ruta, q):
        if ruta == "/search/artist":
            vol = sa(q.get("q", "")).strip()
            noms = {a: i for i, c in enumerate(self.cat) for a in c[0]}
            return {"data": [{"id": 1000 + i, "name": a} for a, i in noms.items() if vol and (vol in sa(a) or sa(a) in vol)]}
        m = re.match(r"/artist/(\d+)/albums", ruta)
        if m:
            c = self.cat[int(m.group(1)) - 1000]
            return {"data": [{"id": int(m.group(1)), "title": c[1], "genre_id": self.GEN_DZ[c[4]][0]}] * 3}
        if ruta == "/genre":
            return {"data": [{"id": a, "name": b} for a, b in self.GEN_DZ.values()]}
        return {"data": []}

    scopes = ("playlist-read-private playlist-read-collaborative user-library-read user-modify-playback-state "
              "user-read-playback-state playlist-modify-private playlist-modify-public")

    def _spotify(self, metode, ruta, q, cos, url):
        if ruta == "/me":
            return {"id": "jo", "display_name": "Jo", "product": "premium"}
        if ruta == "/me/playlists" and metode == "GET":
            tot = [{"id": p, "name": v["name"], "owner": {"id": v["owner"], "display_name": v["owner"]}, "images": None if not v["t"] else [],
                    "items": {"total": len(v["t"])}} for p, v in self.llistes.items() if not v.get("esborrada")]
            return self._pag(url, tot + [None], q)
        if ruta == "/me/playlists" and metode == "POST":
            pid = "plNOVA%016d" % len(self.llistes)
            self.llistes[pid] = {"name": cos["name"], "owner": "jo", "t": []}
            return {"id": pid}
        if ruta == "/me/tracks":
            return self._pag(url, [{"track": track(i, self.cat[i])} for i in self.agraden], q)
        if ruta == "/search":
            return {"tracks": {"items": self.cerca(q.get("q", ""))[:int(q.get("limit", 10))]}}
        if ruta == "/me/player/devices":
            return {"devices": []}
        if ruta.startswith("/me/player"):
            return None
        if ruta.startswith("/tracks/"):
            i = int(ruta.split("trk")[-1])
            return track(i, self.cat[i])
        m = re.match(r"/playlists/([^/]+)(/items|/tracks)?$", ruta)
        if m and m.group(1) in self.llistes:
            v = self.llistes[m.group(1)]
            if not m.group(2):
                if metode == "PUT":
                    v["name"] = cos.get("name", v["name"])
                    return {}
                return {"id": m.group(1), "name": v["name"], "tracks": {"total": len(v["t"])}}
            if m.group(2) == "/tracks":
                return None                      # (tret el febrer del 2026)
            if v["owner"] != "jo":
                raise urllib.error.HTTPError(url, 403, "Forbidden", Message(), io.BytesIO(b'{"error":{"message":"Forbidden"}}'))
            if metode in ("PUT", "POST"):
                ids = [int(u.split("trk")[-1]) for u in cos["uris"]]
                v["t"] = ids if metode == "PUT" else v["t"] + ids
                return {"snapshot_id": "s"}
            return self._pag(url, [{"item": track(i, self.cat[i])} for i in v["t"]] , q)
        return None


# ---------------------------------------------------------------------------
#  Els mp3 i el que comparteix cada usuari de Soulseek
# ---------------------------------------------------------------------------
DURADES = (21, 27, 33, 40)


def fes_audio(d):
    """bo_21.mp3, tallat_21.mp3, baix_21.mp3... (i caratula.jpg, trencat.mp3)."""
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    os.makedirs(d, exist_ok=True)

    def corre(*a):
        subprocess.run([ff, "-v", "error", "-y"] + list(a), check=True)
    for s in DURADES + (12,):
        if os.path.exists(os.path.join(d, "baix_%d.mp3" % s)):
            continue
        font = ["-f", "lavfi", "-i", "anoisesrc=color=white:amplitude=0.3:duration=%d:sample_rate=44100" % s, "-ac", "2", "-codec:a", "libmp3lame"]
        corre(*font, "-b:a", "320k", os.path.join(d, "bo_%d.mp3" % s))
        corre(*font, "-b:a", "96k", os.path.join(d, "t.mp3"))
        corre("-i", os.path.join(d, "t.mp3"), "-codec:a", "libmp3lame", "-b:a", "320k", os.path.join(d, "tallat_%d.mp3" % s))
        corre(*font, "-b:a", "192k", os.path.join(d, "mitja_%d.mp3" % s))
        corre(*font, "-b:a", "128k", os.path.join(d, "baix_%d.mp3" % s))
    if not os.path.exists(os.path.join(d, "caratula.jpg")):
        corre("-f", "lavfi", "-i", "color=c=purple:s=300x300", "-frames:v", "1", os.path.join(d, "caratula.jpg"))
    with open(os.path.join(d, "trencat.mp3"), "wb") as fh:
        fh.write(b"\x00garbage" * 4000)
    return d


def comparteix(cat, d):
    """Els fitxers de Soulseek: [{u, ruta, base, dur, br, lliure, tags}]."""
    out = []

    def posa(u, ruta, base, dur, br=320, art="", tit=""):
        out.append({"u": u, "ruta": ruta, "base": os.path.join(d, base), "dur": dur, "br": br, "lliure": True, "art": art, "tit": tit})
    for i, (a, t, s, _y, g, cas) in enumerate(cat):
        art = a[0]
        net = re.sub(r"\s+-\s+(Radio Edit|Remastered.*|Edit|con .*|Cap.*)$", "", t)
        net = re.sub(r"\s*[\(\[](feat|with)[^\)\]]*[\)\]]", "", net)
        net = re.sub(r"\s+-\s+(.*Remix)$", r" (\1)", net)
        nom = re.sub(r'[\\/:*?"<>|]', "_", "%s - %s" % (art, net))[:180]
        bo = lambda u, n=nom: posa(u, "Music\\%s\\%s.mp3" % (g, n), "bo_%d.mp3" % s, s, art=art, tit=net)    # noqa: B023,E731
        if cas in ("be", "tallada_primer"):
            if cas == "tallada_primer":
                posa("dolent%d" % i, "mp3\\%s.mp3" % nom, "tallat_%d.mp3" % s, s, art=art, tit=net)
            bo("bo%d" % i)
            bo("altre%d" % i)
        elif cas == "nom_rar":
            posa("bo%d" % i, "%s\\Disc\\03.-%s.mp3" % (art, net.lower()), "bo_%d.mp3" % s, s)
        elif cas == "altres_artistes":
            posa("x", "Els Pets\\La jungla.mp3", "bo_27.mp3", 27, art="Els Pets", tit="La jungla")
            posa("y", "Varis\\La jungla.mp3", "bo_40.mp3", 40, art="", tit="La jungla")
        elif cas == "tallada_sempre":
            for u in ("t1", "t2", "t3", "t4", "t5"):
                posa(u, "mp3\\%s.mp3" % nom, "tallat_%d.mp3" % s, s, art=art, tit=net)
        elif cas == "karaoke_primer":
            posa("kar", "Karaoke\\%s (Karaoke Version).mp3" % nom, "bo_%d.mp3" % s, s, art=art, tit=net + " (Karaoke Version)")
            bo("bo%d" % i)
        elif cas in ("directe", "nomes_directe"):
            posa("live", "Live\\%s (Live at Wembley).mp3" % nom, "bo_33.mp3" if s != 33 else "bo_21.mp3", 33 if s != 33 else 21, art=art, tit=net + " (Live)")
            if cas == "directe":
                bo("bo%d" % i)
        elif cas == "incompleta":
            posa("curt", "mp3\\%s.mp3" % nom, "bo_12.mp3", s, art=art, tit=net)
            bo("bo%d" % i)
        elif cas == "trencada":
            posa("trencat", "mp3\\%s.mp3" % nom, "trencat.mp3", s, art=art, tit=net)
        if cas != "notrobada":       # remixos per a la pantalla Remixos
            for r in ("Chris Lake", "Pep"):
                posa("rmx" + r[:2], "Remixes\\%s (%s Remix).mp3" % (nom, r), "bo_40.mp3", 40, art=art, tit="%s (%s Remix)" % (net, r))
    return out
