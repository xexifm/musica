# -*- coding: utf-8 -*-
"""
El pont entre la finestra (HTML/JS) i el programa (Python).

Cada metode public d'aquesta classe es pot cridar des de JavaScript com
`pywebview.api.nom(...)` i torna un Promise. Tot el que triga es fa com a
Feina (nucli/feines.py): el metode torna l'id i la finestra en va
preguntant l'estat.
"""
import os
import threading
import time

from nucli import accions, biblioteca, bpm_rekordbox, classifica, config, energia, espectre, etiquetes, llistes_dj, noms, noves, organitza, practica, reproductor, sets, sistema, spotify
from nucli.feines import GESTOR, escriu_report, llista_reports, report_ara

_IDS = {}       # artista|titol|fitxer -> (id d'Spotify, dubte), per no buscar-la cada cop. Nomes les trobades.
_TROSSOS = {}   # id d'Spotify -> (quan, el tros de 30 s): per comparar-la diverses vegades sense esperar


def _tros(track_id):
    quan, t = _TROSSOS.get(track_id) or (0, None)
    if t and time.time() - quan < 3600:
        return t
    try:
        t = spotify.tros_embed(track_id)
    except Exception as e:
        return {"error": "No he pogut llegir-la d'Spotify: %s" % e}
    if t.get("url"):
        _TROSSOS[track_id] = (time.time(), t)
    return t

# tipus de feina -> (titol, funcio, exclusiva)
FEINES = {
    "llistes": ("Llegint les teves llistes", accions.llistes_disponibles, False),
    "compara": ("Mirant que et falta", accions.compara, False),
    "al_dia": ("Posant-me al dia", accions.automatic, True),
    "baixar": ("Baixant", accions.baixar, True),
    "tria_opcio": ("Posant al seu lloc l'opcio triada", accions.tria_opcio, False),
    "candidates_remix": ("Preparant la col.leccio", accions.candidates_remix, False),
    "remixos": ("Buscant remixos", accions.remixos, True),
    "qualitat": ("Comprovant la qualitat", accions.qualitat, True),
    "qualitat_fitxers": ("Comprovant la qualitat", accions.qualitat_fitxers, True),
    "millors": ("Buscant alternatives", accions.millors, True),
    "substitueix": ("Substituint", accions.substitueix, False),
    "etiquetar": ("Buscant dades a Spotify", accions.etiquetar_proposa, False),   # es pot aplicar mentre busca
    "duplicats": ("Buscant duplicats", accions.duplicats_proposa, True),
    "duplicats_aplica": ("Netejant duplicats", accions.duplicats_aplica, True),
    "cerca_spotify": ("Buscant a Spotify", accions.cerca_spotify, False),
    "cerca_soulseek": ("Buscant a Soulseek", accions.cerca_soulseek, True),
    "baixa_resultat": ("Baixant un resultat", accions.baixa_resultat, True),
    "per_moure": ("Mirant que es pot moure", organitza.per_moure, False),
    "noves": ("Revisant les noves", noves.revisa, False),
    "noves_dup": ("Quedant-me amb una de les dues", noves.resol_dup, False),
    "noves_aplica": ("Aplicant i movent les noves", noves.aplica, True),
    "moure": ("Movent a la col.leccio", organitza.mou, True),
    "neteja_noms": ("Traient els (2) dels noms", organitza.neteja_noms, True),
    "noms_aplica": ("Arreglant els noms", noms.aplica, True),
    "no_magrada": ("Eliminant les que no t'agraden", accions.no_magrada, False),
    "reorganitza": ("Reorganitzant les carpetes", organitza.reorganitza, True),
    "sets_pistes": ("Llegint la musica per als sets", sets.pistes, False),
    "bpm_rekordbox": ("Llegint els BPM del rekordbox", bpm_rekordbox.importa, False),
    "rekordbox": ("Escrivint el rekordbox.xml", organitza.exporta_rekordbox, False),
    "tauler": ("Llegint la col.leccio", lambda f: dict(biblioteca.estadistiques(f), rekordbox=organitza.estat_rekordbox()), False),
    "diagnostic": ("Diagnostic", accions.diagnostic, False),
    "festa": ("Mode festa", accions.festa, True),
    "festa_fitxers": ("Mirant les de la festa", accions.festa_fitxers, False),
    "festa_passa": ("Passant les de la festa a la col.leccio", accions.festa_passa, True),
    "desfes": ("Desfent l'ultim etiquetatge", etiquetes.desfes, True),
    "generes_proposa": ("Proposant la teva llista de generes", classifica.proposa_generes, False),
    "classifica": ("Proposant genere i energia", classifica.proposa, False),   # es pot aplicar mentre busca
    "classifica_aplica": ("Escrivint genere i energia", classifica.aplica, False),
    "generes_reanomena": ("Canviant el nom d'un genere", classifica.reanomena, False),
    "generes_al_dia": ("Posant al dia el rekordbox i les llistes DJ", classifica.posa_al_dia, False),
    "llistes_dj": ("Preparant les llistes DJ", llistes_dj.proposa, False),
    "llistes_dj_crea": ("Fent les llistes DJ a Spotify", llistes_dj.crea, False),
    "dj_continua": ("Buscant a Spotify les que faltaven", llistes_dj.continua, False),
    "migra_energia": ("Passant l'energia a +1..+5", energia.migra_escala, True),
}


# les que no toquen la carpeta de musica (la resta no comencen si ha desaparegut: biblioteca.comprova_carpetes)
SENSE_CARPETA = {"llistes", "cerca_spotify", "cerca_soulseek", "diagnostic"}


def _amb_carpeta(fn):
    def corre(f, *a, **kw):
        biblioteca.comprova_carpetes()        # en comencar de debo: a la cua pot passar una estona
        return fn(f, *a, **kw)
    return corre


class Api:
    def __init__(self):
        self._finestra = None
        self._safata = None
        self._missatges = []
        self._bloq = threading.Lock()
        GESTOR.en_acabar.append(self._avis_fi)

    # pywebview no ha de veure la finestra com a part de l'API
    def posa_finestra(self, w):
        object.__setattr__(self, "_finestra", w)

    def posa_safata(self, s):
        object.__setattr__(self, "_safata", s)

    # ------------------------------------------------------------------ inici
    def estat_inicial(self):
        c = config.carrega()
        return {
            "versio": sistema.versio(),
            "config": config.per_a_pantalla(c),
            "carpetes": config.carpetes(c),
            "falta": config.falta_per_comencar(c),
            "sockseek": config.ruta_sockseek(c),
            "sockseek_hi_es": os.path.isfile(config.ruta_sockseek(c)),
            "redirect": spotify.redirect_uri(c),
            "windows": sistema.ES_WIN,
            "feina": GESTOR.actual.estat_dict(10 ** 9) if GESTOR.actual else None,
            "programes": {"mp3tag": sistema.troba_programa("mp3tag", c)},
            "dades": config.carpeta_dades(),
            "importat": c.get("importat_de", ""),
            "backup": etiquetes.info_backup(),
            "estructura_antiga": c.get("estructura_antiga", False),
            "noms": config.NOMS,
            "rekordbox": organitza.estat_rekordbox(),
            "safata": bool(self._safata and self._safata.activa),
        }

    def desa_generes(self, generes):
        return classifica.desa_generes(generes)

    def estat_generes(self):
        """Quantes cancons ja tenen genere de la llista i energia (i quantes en falten)."""
        return classifica.estat()

    def quantes_amb_genere(self, noms):
        return len(classifica.amb_genere(noms))

    def families_generes(self):
        """Les families d'estil (per ajuntar-les o separar-les a l'editor de generes)."""
        return [{"clau": k, "nom": n, "macro": m} for k, n, m, _e in classifica.FAMILIES]

    def descarta_classifica(self, claus):
        return classifica.descarta(claus)

    def llistes_dj_fetes(self):
        """Les llistes DJ que ja ha fet el programa a Spotify (per ensenyar-les)."""
        return {"fetes": llistes_dj.llistes_fetes(), "prefix": llistes_dj.prefix()}

    def dj_toca(self):
        """Van quedar cancons sense buscar a Spotify i ja es pot continuar?"""
        return llistes_dj.toca_continuar()

    def dj_confirma(self, path, sid, clau="", si=True):
        """A les llistes DJ: "Es aquesta" (si) o "No" per a una canco d'Spotify que s'hi assembla."""
        return llistes_dj.confirma(path, sid, clau, si)

    def busca_antic(self):
        return config.busca_sistema_antic()

    def importa_antic(self, base):
        try:
            return {"ok": True, "resum": config.importa_sistema_antic(base)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ---------------------------------------------------------- configuracio
    def desa_config(self, canvis):
        canvis = dict(canvis or {})
        # els secrets buits vol dir "no els canviis"
        for sec, clau in config.SECRETS:
            if sec in canvis and isinstance(canvis[sec], dict) and not canvis[sec].get(clau):
                canvis[sec].pop(clau, None)
        for sec in list(canvis):
            if isinstance(canvis[sec], dict):
                for k in [k for k in canvis[sec] if k.endswith("_posat")]:
                    canvis[sec].pop(k)
        abans = bool(config.carrega()["segon_pla"].get("amb_windows"))
        c = config.actualitza(canvis)
        avis = ""
        if bool(c["segon_pla"].get("amb_windows")) != abans:
            ok, err = sistema.inici_amb_windows(bool(c["segon_pla"]["amb_windows"]))
            if not ok and sistema.ES_WIN:
                avis = "No he pogut canviar l'inici de Windows: " + err
        return {"avis": avis, "config": config.per_a_pantalla(c), "carpetes": config.carpetes(c),
                "falta": config.falta_per_comencar(c), "sockseek_hi_es": os.path.isfile(config.ruta_sockseek(c)),
                "programes": {"mp3tag": sistema.troba_programa("mp3tag", c)},
                "redirect": spotify.redirect_uri(c), "estructura_antiga": c.get("estructura_antiga", False),
                "rekordbox": organitza.estat_rekordbox()}

    def oblida_secret(self, sec, clau):
        with config.canvia() as c:
            c[sec][clau] = ""
        return True

    def tria_carpeta(self, actual=""):
        import webview
        w = self._finestra or webview.windows[0]
        r = w.create_file_dialog(webview.FileDialog.FOLDER, directory=actual or "")
        return (r[0] if isinstance(r, (list, tuple)) else r) if r else ""

    def tria_fitxer(self, actual="", filtre="Programes (*.exe)"):
        import webview
        w = self._finestra or webview.windows[0]
        d = os.path.dirname(actual) if actual else ""
        r = w.create_file_dialog(webview.FileDialog.OPEN, directory=d, file_types=(filtre, "Tots (*.*)"))
        return (r[0] if isinstance(r, (list, tuple)) else r) if r else ""

    # ------------------------------------------------------------ punxar (regla 75)
    def sets(self):
        """Els sets desats i el que hi ha a mig fer, amb els fitxers on son ara."""
        return sets.tots()

    def set_desa(self, s):
        return sets.desa(s)

    def set_esborra(self, sid):
        return sets.esborra(sid)

    def set_esborrany(self, s):
        return sets.desa_esborrany(s)

    def set_m3u8(self, nom, llista):
        """Pregunta on i desa la llista. Torna {ruta, n, falten}, {error} o None si s'ha cancel.lat."""
        ruta = self._on_desar(sets.nom_fitxer(nom) + ".m3u8")
        if not ruta:
            return None
        try:
            return sets.m3u8(ruta, llista)
        except (RuntimeError, OSError) as e:
            return {"error": str(e)}

    def _on_desar(self, nom):
        import webview
        w = self._finestra or webview.windows[0]
        r = w.create_file_dialog(webview.FileDialog.SAVE, directory=config.carpetes()["base"] or "", save_filename=nom,
                                 file_types=("Llista (*.m3u8)", "Tots (*.*)"))
        return (r[0] if isinstance(r, (list, tuple)) else r) if r else ""

    def practica(self):
        return practica.tot()

    def practica_grau(self, tec, g):
        return practica.grau(tec, g)

    def practica_tasca(self, id_, feta):
        return practica.tasca(id_, feta)

    def practica_apunta(self, e):
        return practica.apunta(e)

    def practica_treu(self, id_):
        return practica.treu(id_)

    def spotify_desconnecta(self):
        spotify.Spotify().desconnecta()
        return True

    # ------------------------------------------------------------------ feines
    def comenca(self, tipus, params=None):
        params = params or {}
        if tipus == "etiquetar_aplica":
            prop = GESTOR.troba(params.get("feina_id"))
            if prop is None:
                return {"error": "La proposta ja no hi es. Torna a preparar els canvis."}
            f = GESTOR.comenca("etiquetar_aplica", "Aplicant etiquetes", accions.etiquetar_aplica,
                               prop, params.get("decisions", []))
            return {"id": f.id}
        if tipus == "connecta_spotify":
            f = GESTOR.comenca("connecta_spotify", "Connectant Spotify", _connecta_spotify, exclusiva=False)
            return {"id": f.id}
        if tipus == "baixa_sockseek":
            from nucli.soulseek import baixa_sockseek
            f = GESTOR.comenca("baixa_sockseek", "Baixant sockseek", baixa_sockseek, exclusiva=False)
            return {"id": f.id}
        if tipus not in FEINES:
            return {"error": "Feina desconeguda: %s" % tipus}
        titol, fn, excl = FEINES[tipus]
        if tipus not in SENSE_CARPETA:
            fn = _amb_carpeta(fn)
        try:
            f = GESTOR.comenca(tipus, params.pop("_titol", titol), fn, exclusiva=excl, **params)
        except RuntimeError as e:
            return {"error": str(e)}
        return {"id": f.id, "en_cua": f.estat == "en_cua",
                "davant": GESTOR.actual.titol if f.estat == "en_cua" and GESTOR.actual else ""}

    def cua(self):
        """Les feines que esperen torn o estan en pausa, en ordre (amb els parametres
           que la finestra pot ensenyar, perque les pugui seguir encara que no les
           hagi comencat ella: les continuacions de les pausades)."""
        return GESTOR.en_cua()

    def pausa(self, fid):
        f = GESTOR.troba(fid)
        return bool(f and GESTOR.pausa(f))

    def reprendre(self, fid):
        f = GESTOR.troba(fid)
        return bool(f and GESTOR.reprendre(f))

    def elimina(self, fid):
        """La de la cua (o en pausa) se'n va; la que corre s'atura (sense continuacio)."""
        f = GESTOR.troba(fid)
        if f:
            f.aturar()
        return True

    def buida_cua(self):
        """Cancel.la totes les feines que esperen torn."""
        n = len(GESTOR.cua)
        GESTOR.buida_cua()
        return n

    def duplicats_descarta(self, paths):
        """"No es un duplicat": aquest grup no torna a sortir."""
        from nucli import duplicats
        duplicats.descarta(list(paths or []))
        return True

    def feina(self, fid, desde=0, ja=None):
        """Estat d'una feina: el registre a partir de 'desde' i, del resultat
           parcial, nomes el que la finestra encara no te ('ja')."""
        f = GESTOR.troba(fid)
        return f.estat_dict(desde, ja) if f else None

    def feina_actual(self):
        f = GESTOR.actual
        return f.estat_dict(10 ** 9) if f else None

    def atura(self, fid=None):
        f = GESTOR.troba(fid) if fid else GESTOR.actual
        if f:
            f.aturar()
        return True

    # --------------------------------------------------------- llistes/ignorar
    def desa_seleccio(self, ids):
        c = config.actualitza({"llistes": {"seleccionades": list(ids or [])}})
        return c["llistes"]["seleccionades"]

    def afegeix_llista(self, enllac, nom=""):
        pid = spotify.id_de_llista(enllac)
        if not pid:
            return {"error": "No reconec l'enllac. Ha de ser del tipus open.spotify.com/playlist/..."}
        c = config.carrega()
        manuals = [m for m in c["llistes"]["manuals"] if m["id"] != pid]
        manuals.append({"id": pid, "nom": nom or pid})
        sel = c["llistes"]["seleccionades"]
        if pid not in sel:
            sel.append(pid)
        noms = dict(c["llistes"]["noms"])
        noms[pid] = nom or noms.get(pid) or pid
        config.actualitza({"llistes": {"manuals": manuals, "seleccionades": sel, "noms": noms}})
        return {"id": pid}

    def treu_llista_manual(self, pid):
        with config.canvia() as c:
            c["llistes"]["manuals"] = [m for m in c["llistes"]["manuals"] if m["id"] != pid]
            c["llistes"]["seleccionades"] = [x for x in c["llistes"]["seleccionades"] if x != pid]
        return True

    def ignora(self, tracks, si=True):
        accions.ignora(tracks or [], si)
        return True

    def ignorades(self):
        d = accions.ignorades()
        return [{"clau": k, **v} for k, v in sorted(d.items(), key=lambda x: x[1].get("quan", ""), reverse=True)]

    def designora(self, claus):
        with config.canvia_json(config.ruta_dades("ignorades.json"), {}) as d:
            for k in claus or []:
                d.pop(k, None)
        return True

    def ultima_comparacio(self):
        from nucli import llistes
        return llistes.ultima_comparacio()

    def tretes(self):
        """Les que has tret de les llistes d'Spotify i encara tens (regla 74)."""
        from nucli import tretes
        return tretes.pendents()

    def tretes_queda(self, claus):
        from nucli import tretes
        return tretes.queda(claus)

    # ------------------------------------------------------------ fitxers
    def obre(self, path):
        return sistema.obre(path)

    def mostra(self, path):
        return sistema.mostra_a_explorador(path)

    def obre_carpeta(self, quina):
        k = config.carpetes()
        p = k.get(quina) or quina
        if p and not os.path.exists(p):
            try:
                os.makedirs(p, exist_ok=True)
            except Exception:
                pass
        return sistema.obre(p)

    def mp3tag(self, fitxers=None, carpeta=None):
        if carpeta in ("coleccio", "noves", "remixos"):
            carpeta = config.carpetes().get(carpeta)
        ok, msg = sistema.obre_mp3tag(fitxers or [], carpeta)
        return {"ok": ok, "error": msg}

    # ------------------------------------------------------------ reproductor i espectre
    def audio(self, path):
        e = biblioteca.info(path) or {}
        a, t = biblioteca.art_tit(path)
        return {"url": reproductor.url_de(path), "artista": a, "titol": t, "durada": e.get("d", 0),
                "khz": e.get("khz"), "caratula": self.caratula(path)}

    def espectre(self, path):
        import base64
        minim = config.carrega()["qualitat"]["khz_minim"]
        img, tall, durada = espectre.espectrograma(path, min_khz=minim)
        if not img:
            return {"error": "No he pogut llegir aquest fitxer (cal ffmpeg i numpy)."}
        if tall is not None:
            biblioteca.desa_khz(path, tall)
        a, t = biblioteca.art_tit(path)
        e = biblioteca.info(path) or {}
        return {"src": "data:image/jpeg;base64," + base64.b64encode(img).decode("ascii"), "khz": tall,
                "minim": minim, "durada": durada, "nyquist": 22.05, "br": e.get("br", 0),
                "artista": a, "titol": t, "nom": os.path.basename(path)}

    def _avis_fi(self, f):
        """Notificacio de Windows quan acaba una feina llarga i no mires el programa."""
        if not f.exclusiva or f.tipus == "festa" or (f.fi or 0) - f.inici < 60 or sistema.finestra_al_davant():
            return
        r = f.resultat or {}
        if f.estat == "error":
            text = f.error[:180]
        elif f.tipus in ("baixar", "remixos", "al_dia", "festa_passa"):
            text = "%d baixades, %d no trobades." % (len(r.get("fets", [])), len(r.get("fallats", r.get("sense", []))))
        elif f.tipus == "millors":
            text = "%d cancons amb opcions per triar." % len(r.get("per_triar", []))
        else:
            text = {"fet": "Fet.", "aturada": "Aturat."}.get(f.estat, f.estat)
        sistema.notifica_fons("Musica: " + f.titol, text)

    # ------------------------------------------------------------ mode festa
    def festa_estat(self):
        from nucli import festa
        cua = next((x for x in GESTOR.en_cua() if x["tipus"] == "festa"), None)
        e = festa.estat()
        if not e and not cua:
            return None
        e = dict(e or {"data": "", "peticions": {}})
        f = GESTOR.actual
        # a la cua: la pantalla ho diu i deixa passar-la davant (abans semblava que no feia res)
        e["cua"] = {"id": cua["id"], "davant": f.titol if f and f.estat == "corrent" else "",
                    "davant_id": f.id if f and f.estat == "corrent" else None} if cua else None
        e["continuable"] = festa.pot_continuar(e)
        e["en_marxa"] = bool(f and f.tipus == "festa" and f.estat == "corrent")
        e["feina_id"] = f.id if e["en_marxa"] else None
        e["peticions"] = [dict(e["peticions"][c], clau=c) for c in reversed(e.get("ordre", []))
                          if c in e["peticions"]]
        return e

    def festa_ordre(self, clau, que):
        """Una peticio: "torna" a buscar-la o "treu"-la (no la vols a la festa)."""
        from nucli import festa
        return festa.ordena(clau, que)

    # ------------------------------------------------------------ alternatives i etiquetes
    def cancons_grup(self, on, camp, valor):
        """Inici: el llistat d'una barra dels grafics (un genere, una energia...)."""
        return biblioteca.cancons_grup(on, camp, valor)[:2000]

    def cerca_meva(self, text, maxim=60):
        """El buscador de dalt: les teves cancons, al moment."""
        return accions.cerca_meva(text, maxim)

    def n_per_triar(self):
        """Quantes esperen que en triis una (el numero del menu i d'Inici)."""
        return len(accions.per_triar())

    def per_triar(self):
        """Les opcions (fins a 3 per canco o remix) que esperen que en triis una, amb
           el titol, l'artista i la caratula de les etiquetes de cada fitxer (per poder
           triar sense haver-les de fer sonar una a una)."""
        grups = accions.per_triar(dades=True)
        for g in grups:
            for o in g["opcions"]:
                e = biblioteca.info(o.get("path", "")) or {}
                o["tag_titol"], o["tag_artista"] = e.get("t", ""), e.get("a", "")
                o["tag_caratula"] = self.caratula_petita(o.get("path", ""))
        return grups

    def caratula_petita(self, path):
        try:
            c = etiquetes.caratula_de(path, 96)
            return c.get("src") if isinstance(c, dict) else c
        except Exception:
            return None

    def descarta_opcions(self, paths):
        return accions.descarta_opcions(paths or [])

    def descarta_alternatives(self, paths):
        return accions.descarta(paths or [])

    def descarta_etiquetes(self, claus):
        return accions.descarta_etiquetes(claus or [])

    # ------------------------------------------------------------ Spotify
    def spotify_id(self, artista="", titol="", path="", busca=False):
        """{"id", "dubte"} d'una canco. Si el programa ja sap quina es (`sid`: l'ha baixat d'una llista o l'ha
           trobat per a les llistes DJ), aquella; si no, la busca. busca=True: pel nom encara que ho sapiga."""
        sid = biblioteca.sid_de(path) if path and not busca and os.path.isfile(path) else ""
        if sid:
            return {"id": sid, "dubte": ""}
        if path and not (artista and titol):
            artista, titol = biblioteca.art_tit(path)
        nom = os.path.basename(path) if path else ""
        clau = "|".join((artista or "", titol or "", nom)).lower()
        if clau not in _IDS:
            mes = {"id": None, "artista": artista, "titol": titol}
            try:
                sp = spotify.Spotify()
                sp.connecta(permet_login=False)
                d = (biblioteca.info(path) or {}).get("d", 0) if path else 0
                trobada = sp.troba_id(artista, titol, d, nom)
            except Exception as e:
                return dict(mes, error="No he pogut buscar-la a Spotify: %s" % e)
            if not trobada[0]:
                return dict(mes, error="No l'he trobada a Spotify.")      # no es recorda: potser corregeix el titol
            _IDS[clau] = trobada
        return {"id": _IDS[clau][0], "dubte": _IDS[clau][1]}

    def khz(self, path):
        """Mesura (i desa) on es talla el so d'un fitxer. None si no es pot."""
        if not path or not os.path.isfile(path):
            return None
        e = biblioteca.info(path) or {}
        if e.get("khz") is not None:
            return e["khz"]
        try:
            k = espectre.talla_khz(path)
        except Exception:
            k = None
        if k is not None:
            biblioteca.desa_khz(path, k)
        return k

    def spotify_tros(self, track_id="", artista="", titol="", path=""):
        """El tros de 30 s d'Spotify per sonar-lo al reproductor de la finestra."""
        r = {"id": track_id, "dubte": ""} if track_id else self.spotify_id(artista, titol, path)
        if not r.get("id"):
            return r
        t = _tros(r["id"])
        if not t.get("url") and not track_id:         # aquella no en dona: potser una altra edicio de la mateixa canco si
            r2 = self.spotify_id(artista, titol, path, busca=True)
            if r2.get("id") and r2["id"] != r["id"] and not r2.get("dubte"):
                t2 = _tros(r2["id"])
                if t2.get("url"):
                    r, t = r2, t2
        return dict(t, id=r["id"], dubte=r.get("dubte") or "")

    def spotify_sona(self, track_id="", artista="", titol="", path=""):
        """La fa sonar sencera al teu Spotify obert (PC o mobil). Si no pot, diu per que."""
        if not track_id:
            track_id = self.spotify_id(artista, titol, path).get("id")
            if not track_id:
                return {"ok": False, "motiu": "no_trobada"}
        try:
            sp = spotify.Spotify()
            sp.connecta(permet_login=False)
            motiu = sp.sona(track_id)
        except Exception as e:
            motiu = "error: %s" % e
        if motiu == "cap":                 # cap Spotify obert: obre l'app amb la canco
            self.obre_spotify(track_id)
        return {"ok": not motiu, "motiu": motiu, "id": track_id}

    def obre_spotify(self, track_id="", artista="", titol=""):
        """Obre la canco a l'app d'Spotify (si hi es) o al navegador."""
        import urllib.parse
        import webbrowser
        if track_id:
            if sistema.ES_WIN:
                try:
                    os.startfile("spotify:track:" + track_id)
                    return True
                except Exception:
                    pass
            webbrowser.open("https://open.spotify.com/track/" + track_id)
            return True
        q = ("%s %s" % (artista, titol)).strip()
        if q:
            webbrowser.open("https://open.spotify.com/search/" + urllib.parse.quote(q))
            return True
        return False

    # ------------------------------------------------------------ ordenar
    def pla_carpetes(self):
        return organitza.pla()

    def crea_estructura(self):
        organitza.crea_estructura()
        return config.carpetes()

    def desa_etiquetes(self, canvis):
        return organitza.desa_etiquetes(canvis or [])

    def obre_url(self, url):
        import webbrowser
        if url and url.startswith(("http://", "https://")):
            webbrowser.open(url)
            return True
        return False

    def caratula(self, path):
        try:
            return etiquetes.caratula_de(path, 240)
        except Exception:
            return None

    def info_fitxer(self, path):
        e = biblioteca.info(path) or {}
        return {"artista": e.get("a"), "titol": e.get("t"), "album": e.get("al"), "genere": e.get("g"),
                "any": e.get("y"), "br": e.get("br"), "durada": e.get("d"), "khz": e.get("khz"),
                "caratula": self.caratula(path)}

    # ------------------------------------------------------------ reports
    def reports(self):
        return llista_reports()

    def report_ara(self, fid):
        """El report d'una feina que encara corre (sense aturar-la): torna el path."""
        f = GESTOR.troba(fid)
        if not f:
            return {"error": "Aquesta feina ja no hi es."}
        return {"path": report_ara(f)}

    def cerca_reports(self, text):
        """Els reports que contenen 'text' (Activitat > cercador)."""
        text = (text or "").strip().lower()
        if len(text) < 3:
            return []
        out = []
        for r in llista_reports():
            try:
                with open(r["path"], encoding="utf-8", errors="replace") as fh:
                    if text in fh.read().lower():
                        out.append(r["path"])
            except Exception:
                pass
        return out

    def reports_zip(self, paths):
        """Els reports triats (i l'errors.log, si n'hi ha) en un .zip a Baixades,
           per enviar-los a Claude d'un sol cop. Torna {path, n}."""
        import zipfile
        d = os.path.normcase(os.path.abspath(os.path.join(config.carpeta_dades(), "reports")))
        bons = [p for p in paths or [] if os.path.isfile(p)
                and os.path.normcase(os.path.abspath(p)).startswith(d + os.sep)]
        if not bons:
            return {"error": "No has triat cap report."}
        desti = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(desti):
            desti = os.path.expanduser("~")
        nom = "Reports Musica %s.zip" % time.strftime("%Y-%m-%d %H%M")
        zp = os.path.join(desti, nom)
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
            for p in bons:
                z.write(p, os.path.basename(p))
            err = config.ruta_dades("errors.log")
            if os.path.isfile(err) and os.path.getsize(err):
                z.write(err, "errors.log")
        return {"path": zp, "n": len(bons)}

    def llegeix_report(self, path):
        d = os.path.join(config.carpeta_dades(), "reports")
        if not os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(d)):
            return ""
        try:
            with open(path, encoding="utf-8") as fh:
                return fh.read()
        except Exception:
            return ""

    # ------------------------------------------------------------ programada
    def programada(self, params):
        c = config.actualitza({"programada": params})
        p = c["programada"]
        if p.get("activa"):
            ok, err = sistema.programa_tasca(p.get("hora", "03:30"), p.get("dies") or config.DIES)
        else:
            ok, err = sistema.esborra_tasca()
        return {"ok": ok, "error": err, "estat": sistema.estat_tasca(), "config": p}

    def estat_programada(self):
        return sistema.estat_tasca()

    # ------------------------------------------------------------ programa
    def acces_directe(self):
        ok, err = sistema.crea_acces_directe()
        return {"ok": ok, "error": err}

    def comprova_actualitzacio(self):
        return {"pendents": sistema.hi_ha_actualitzacio(), "versio": sistema.versio()}

    def novetats_versio(self):
        """Els titols dels canvis nous (per ensenyar-los abans d'actualitzar)."""
        return sistema.canvis_nous()

    def actualitza(self, atura=False):
        """Tanca i actualitza. Si hi ha una feina en marxa, primer pregunta (torna
           'ocupat' amb el titol); amb atura=True l'atura (es conserva el que ja
           s'ha fet), buida la cua i actualitza."""
        if GESTOR.ocupat() or GESTOR.cua:
            if not atura:
                f = GESTOR.actual
                return {"ok": False, "ocupat": f.titol if f and f.estat == "corrent" else "la cua de feines",
                        "error": "Hi ha una feina en marxa."}
            GESTOR.atura_tot()
            if GESTOR.ocupat():
                return {"ok": False, "error": "La feina no s'ha aturat a temps. Torna-ho a provar d'aqui a uns segons."}
        if not sistema.llanca_actualitzador():
            return {"ok": False, "error": "No trobo l'Actualitzar.bat (nomes funciona a Windows)."}
        threading.Timer(0.8, self._tanca).start()
        return {"ok": True}

    def _tanca(self):
        try:
            if self._finestra:
                self._finestra.destroy()
        except Exception:
            os._exit(0)

    # ------------------------------------------------------------ altres instancies
    def rep_missatge(self, msg):
        """Missatges d'altres instancies (acces directe, tasca programada)."""
        acc = msg.get("accio")
        if acc == "res":                 # un altre "--amagat" (inici de Windows): ja hi som
            return
        with self._bloq:
            if acc == "auto":
                self._missatges.append({"tipus": "auto"})
            else:
                self._missatges.append({"tipus": "mostra"})
        if acc == "auto" and self._safata is not None and self._safata.activa:
            return                       # la baixada programada no fa saltar la finestra: avisa en acabar
        self._porta_al_davant()

    def _porta_al_davant(self):
        w = self._finestra
        if not w:
            return
        try:
            w.restore()
            w.show()
            w.on_top = True
            w.on_top = False
        except Exception:
            pass

    def novetats(self):
        with self._bloq:
            m, self._missatges = self._missatges, []
            return {"missatges": m}


def _connecta_spotify(f):
    sp = spotify.Spotify(f)
    sp.connecta(permet_login=True, scopes_necessaris=spotify.SCOPES + " " + spotify.SCOPES_SONAR)
    j = sp.jo()
    f.say("   Connectat com a %s" % (j.get("display_name") or j.get("id")))
    return {"nom": j.get("display_name") or j.get("id"), "compte": j.get("product", "")}


def _per_reprendre(f, args, kw):
    """Quan es pausa una feina: el que li faltava per fer (None si no faltava res).
       Baixar, Remixos i Tornar-la a buscar continuen nomes amb el que no s'havia fet;
       la resta torna a comencar (Qualitat ja no torna a mirar les que ja ha mirat)."""
    r = f.instantania() or {}
    kw = dict(kw)
    if f.tipus == "baixar" and "tracks" in kw:
        fetes = {t.get("clau") for t in r.get("fets", [])} | {(g.get("objectiu") or {}).get("clau") for g in r.get("per_triar", [])}
        falten = [t for t in kw["tracks"] if t.get("clau") not in fetes]
        if not falten:
            return None
        kw["tracks"] = falten
    elif f.tipus == "remixos" and "cancons" in kw:
        fetes = {(g.get("objectiu") or {}).get("path") for g in r.get("per_triar", [])} | {c.get("path") for c in r.get("sense", [])}
        fetes |= {x.get("de") for x in r.get("fets", [])}
        falten = [c for c in kw["cancons"] if c.get("path") not in fetes and "%s - %s" % (c.get("artista"), c.get("titol")) not in fetes]
        if not falten:
            return None
        kw["cancons"] = falten
    elif f.tipus == "millors" and "paths" in kw:
        falten = [p for p in kw["paths"] if p not in set(r.get("mirades", []))]
        if not falten:
            return None
        kw["paths"] = falten
    elif f.tipus == "festa_passa" and "paths" in kw:
        falten = [p for p in kw["paths"] if os.path.isfile(p)]       # les passades ja no son a la festa
        if not falten:
            return None
        kw["paths"] = falten
    elif f.tipus in ("etiquetar_aplica", "tria_opcio", "substitueix", "moure", "noves_aplica", "duplicats_aplica", "noves_dup", "neteja_noms", "noms_aplica"):
        return None          # son rapides i les ha demanat l'usuari un cop: no es continuen soles
    return args, kw


GESTOR.per_reprendre = _per_reprendre


def avisa_automatica(f):
    """La notificacio de la baixada programada quan s'ha fet sense finestra."""
    r = f.resultat or {}
    fets, fallats, triar = (len(r.get(c) or []) for c in ("fets", "fallats", "per_triar"))
    if f.estat == "error":
        sistema.notifica("Musica: la baixada programada ha fallat", f.error[:200])
    elif fets or fallats or triar:
        sistema.notifica("Musica: baixada programada", "%d cancons noves a %s, %d per triar, %d no trobades." % (
            fets, config.NOMS["noves"], triar, fallats))
    elif r.get("no_llegides"):
        sistema.notifica("Musica: baixada programada", "No he pogut llegir %d llistes d'Spotify." % len(r["no_llegides"]))
