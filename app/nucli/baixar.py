# -*- coding: utf-8 -*-
"""
Baixar: de Soulseek (i SoundCloud) a "1 Noves", amb el control de qualitat.
Tambe la baixada d'un resultat triat a ma i la baixada programada.
"""
import os
import re
import shutil
import threading
import time

from . import biblioteca, config, dades, etiquetes, opcions
from . import opcions as opcions_mod      # dins de baixar(), 'opcions' es el parametre
from .feines import escriu_report
from .soulseek import Sockseek, fitxers_mp3
from .text import art_tit_de_nom, atoks, clau_canco, keys_from, netexja, sa, titol_net
from .comu import (_bitrate, _carpetes, _durada, _espectre, _ffmpeg, _spotify_si_pot,
                   _tags_fitxer, mou, qualitat_tupla, track_publica)
from .llistes import compara


# ---------------------------------------------------------------------------
#  BAIXAR
# ---------------------------------------------------------------------------
class Baixada:
    """Tot el que cal per passar una canco baixada a _NOU ben etiquetada."""

    def __init__(self, f, cfg):
        self.f = f
        self.cfg = cfg
        self.k = _carpetes(cfg)
        self.esp = _espectre()
        self.sp = _spotify_si_pot(f, cfg)
        q = cfg["qualitat"]
        self.min_br = int(q["kbps_minim"])
        self.min_khz = float(q["khz_minim"])
        self.fets, self.rebutjats, self.reintentar, self.gates = [], [], [], []
        self.mapa = {}          # nom del fitxer -> canco (el que diu el sockseek en baixar-la)
        self.rutes = {}         # nom del fitxer -> d'on ve a Soulseek ("usuari\\...\\Afro House\\x.mp3")

    def rebutja(self, fitxer, motiu, t=None):
        """Una baixada que no passa el control: s'esborra (nomes en queda el motiu). Si se sap
           de quina canco es, es torna a provar d'altres fonts (i, si cap no arriba, amb noms mes
           simples): `despres` diu com ha acabat (es veu a Activitat)."""
        try:
            os.remove(fitxer)
        except Exception:
            pass
        x = {"nom": os.path.basename(fitxer), "motiu": motiu}
        if t is not None:
            x["canco"] = "%s - %s" % (", ".join(t["artists"]), t["title"])
            x["_t"] = t
            ruta = self.rutes.get(os.path.basename(fitxer).lower(), "")
            u = ruta.replace("/", "\\").split("\\")[0].strip() if ruta else ""
            if u:
                t.setdefault("_bandejats", []).append(u)
            self.reintentar.append(t)
        self.rebutjats.append(x)
        self.f.say("   xx  %s  (%s)" % (os.path.basename(fitxer), motiu))

    def com_ha_acabat(self, per_triar=()):
        """Per a cada descartada: que n'ha passat despres (baixada d'una altra font, per triar...)."""
        triar = set()
        for g in per_triar or []:
            o = g.get("objectiu") or {}
            if o.get("clau"):
                triar.add(o["clau"])
        for x in self.rebutjats:
            t = x.pop("_t", None)
            if t is None:
                continue
            if t.get("_ok"):
                x["despres"] = "baixada d'una altra font" + (" (%.1f kHz)" % t["_khz"] if t.get("_khz") else "")
                x["ok"] = True
            elif t["clau"] in triar or t.get("_confirmar"):
                x["despres"] = "trobada amb un nom mes simple: la tens a Per triar"
                x["ok"] = True
            elif t.get("_millor_tall"):
                x["despres"] = "cap font arriba a %.0f kHz (la millor: %.1f kHz)" % (self.min_khz, t["_millor_tall"])
            else:
                x["despres"] = "no s'ha trobat en cap altra font"

    def coincideix(self, path, tracks):
        stem = os.path.splitext(os.path.basename(path))[0]
        art, tit = _tags_fitxer(path)
        fk = keys_from(tit or stem) | keys_from(stem)
        fa = atoks(art) | atoks(stem)
        millor, punts = None, 0
        for t in tracks:
            if t.get("_ok"):
                continue
            p = (2 if fk & keys_from(t["title"]) else 0) + (1 if fa & atoks(" ".join(t["artists"])) else 0)
            if p > punts:
                millor, punts = t, p
        return millor if punts >= 2 else None

    def processa(self, fitxer, pendents, final=True):
        """Un fitxer acabat de baixar: filtres, a quina canco correspon, etiquetes, a _NOU.
           Torna False si encara no se sap de quina canco es (i no es final): es torna a mirar."""
        br = _bitrate(fitxer)
        # el sockseek diu per a quina canco ha baixat cada fitxer; si no, pel nom i les etiquetes
        t = self.mapa.get(os.path.basename(fitxer).lower())
        if t is None or t.get("_ok"):
            t = self.coincideix(fitxer, pendents) or t
        if t is None and not final:
            return False
        if br and br < self.min_br - 5:
            return self.rebutja(fitxer, "%d kbps, per sota de %d" % (br, self.min_br), t)
        tall = None
        if self.esp is not None:
            ok, tall = self.esp.es_bona(fitxer, self.min_khz)
            if not ok:
                self.rebutja(fitxer, "tallada a %.1f kHz (per sota de %.0f): possible fake" % (tall, self.min_khz), t)
                return
        if t is None:
            return self.rebutja(fitxer, "no se a quina canco de la llista correspon")
        self.a_nou(fitxer, t, khz=tall)

    def a_nou(self, fitxer, t, carpeta=None, prefix="", khz=None):
        """(Abans d'etiquetar-la es guarda el genere que portava i d'on ve: pista de genere.)"""
        carpeta = carpeta or self.k["noves"]
        artist = ", ".join(t["artists"])
        if not t.get("year") or not t.get("cover"):
            a2, c2, font = dades.busca_dades(self.sp, artist, t["title"], not t.get("year"),
                                             not t.get("cover"), t.get("dur") or 0,
                                             self.cfg["etiquetes"]["llindar_dades"])
            if a2:
                t["year"] = a2
            if c2:
                t["_coverbytes"] = c2
            if font:
                self.f.say("   ..  %s - %s  (%s)" % (artist, t["title"], font))
        nom = netexja("%s%s - %s" % (prefix + " " if prefix else "", artist, t["title"])) + ".mp3"
        desti = os.path.join(carpeta, nom)
        os.makedirs(carpeta, exist_ok=True)
        if os.path.exists(desti):
            if qualitat_tupla(fitxer, self.esp) > qualitat_tupla(desti, self.esp):
                try:
                    os.remove(desti)
                except Exception:
                    pass
                self.f.say("   ~~  %s  (substitueixo la copia anterior, de menys qualitat)" % nom)
            else:
                t["_ja_hi_era"] = desti       # (Per triar: no es un error, ja la tens)
                return self.rebutja(fitxer, "duplicat: ja hi ha una copia igual o millor")
        orig_gen, ruta = _genere_original(fitxer), self.rutes.get(os.path.basename(fitxer).lower(), "")
        try:
            mou_amb_paciencia(fitxer, desti)
        except Exception as e:
            self.rebutjats.append({"nom": os.path.basename(fitxer), "motiu": "no he pogut moure-la: %s" % e,
                                   "path": fitxer})
            return
        try:
            cover = t.get("_coverbytes") or dades.baixa_caratula(t.get("cover", ""))
            etiquetes.escriu_nova(desti, artist, t["title"], t.get("year"), cover, prefix_remix=prefix)
            self.f.say("   OK  %s" % nom)
        except Exception as e:
            self.f.say("   ??  %s  (baixada be, pero no he pogut etiquetar-la: %s)" % (nom, e))
        t["_ok"] = True
        t["_path"] = desti
        self.fets.append(t)
        if orig_gen or ruta:
            biblioteca.desa_origen(desti, orig_gen, ruta)
        if t.get("id") and not prefix:          # un remix ja no es aquella canco d'Spotify
            biblioteca.desa_sid(desti, t["id"])   # per fitxer: segueix encara que li canviis el titol
            try:
                from .llistes_dj import recorda_id
                recorda_id(artist, t["title"], t["id"])
            except Exception:                     # noqa: BLE001 - nomes es una memoria
                pass
        # els kHz: els que ja s'han mesurat en passar el control (abans es tornaven a mesurar
        # i, si fallava, sortia "sense mirar" encara que la canco s'hagues mirat)
        if khz is None and self.esp is not None:
            try:
                khz = self.esp.talla_khz(desti)
            except Exception:
                khz = None
        if khz is not None:
            t["_khz"] = khz
            biblioteca.desa_khz(desti, khz)
        return desti


def baixar(f, tracks, opcions=None):
    """Baixa les cancons 'tracks' (de compara() o de la cerca a ma)."""
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    pendents = [dict(t) for t in tracks]
    for t in pendents:
        t.setdefault("clau", clau_canco(t["artists"], t["title"]))
        t["_ca"], t["_ct"] = consulta_csv(t)
    # les que ja tenen opcions esperant que en triis una: no es tornen a buscar ni a preguntar
    espera = opcions_mod.grups_pendents()
    ja = [t for t in pendents if "b:" + t["clau"] in espera]
    if ja:
        f.say("   %d ja tenen opcions esperant que en triis una (Per triar): no les torno a buscar." % len(ja))
        for t in ja:
            f.say("      %s - %s" % (", ".join(t["artists"]), t["title"]))
        pendents = [t for t in pendents if "b:" + t["clau"] not in espera]
    if not pendents:
        f.say("   No hi ha res a baixar.")
        return {"fets": [], "fallats": [], "rebutjats": [], "gates": [], "per_triar": []}
    usar_sc = opcions.get("soundcloud", cfg["fonts"].get("soundcloud", True))
    # el que ja s'ha baixat es veu a mesura; si s'atura, les que falten son "no baixades"
    f.parcial = lambda: {
        "fets": [track_publica(t) | {"path": t.get("_path"), "khz": t.get("_khz")} for t in b.fets],
        "fallats": [track_publica(t) for t in pendents if not t.get("_ok")] if f.aturant else [],
        "rebutjats": [{k: v for k, v in x.items() if k != "_t"} for x in b.rebutjats],
        "gates": b.gates, "per_triar": per_triar,
        "pendents": sum(1 for t in pendents if not t.get("_ok"))}
    per_triar = []
    tmp = os.path.join(k["noves"], "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Baixant %d cancons de Soulseek (nomes mp3 %d kbps) ==" % (len(pendents), b.min_br))
            f.say("   Cada canco s'etiqueta i va a _NOU tan bon punt acaba de baixar-se.")
            if b.esp is not None:
                f.say("   Filtre de qualitat actiu: si una surt tallada per sota de %.0f kHz," % b.min_khz)
                f.say("   la rebutjo i despres en provo una altra font.")
            f.say("")
            f.progres(0, len(pendents), "Buscant a Soulseek")
            vistos = set()

            def passa_les_llestes(final=False):
                for fitxer in fitxers_mp3(tmp):
                    if fitxer in vistos:
                        continue
                    if not final:
                        try:
                            if time.time() - os.path.getmtime(fitxer) < 4:
                                continue
                        except OSError:
                            continue
                    vistos.add(fitxer)
                    try:
                        if b.processa(fitxer, pendents, final=final or _vell(fitxer)) is False:
                            vistos.discard(fitxer)      # encara no se de quina canco es: despres
                            continue
                    except Exception as e:
                        f.say("   !! %s: %s" % (os.path.basename(fitxer), e))
                    f.progres(len(b.fets) + len(b.rebutjats), len(pendents))

            etiquetes_csv = {"%s - %s" % (t["_ca"], t["_ct"]): t for t in pendents}

            def en_linia(line):
                f.say("   | " + line)
                l = line.strip()
                if l and len(l) < 160:
                    f.progres(text=l)
                # "SongJob: succeeded: <Artista - Titol>: <usuari\...\fitxer.mp3>"
                if "succeeded: " in l:
                    resta = l.split("succeeded: ", 1)[1]
                    for etiq, t in etiquetes_csv.items():
                        if resta.startswith(etiq + ": "):
                            nom = resta[len(etiq) + 2:].replace("\\", "/").split("/")[-1].strip()
                            b.mapa[nom.lower()] = t
                            b.rutes[nom.lower()] = resta[len(etiq) + 2:].strip()
                            break

            res = {}
            fil = threading.Thread(target=lambda: res.setdefault("r", ss.baixa_llista(pendents, tmp, en_linia)),
                                   daemon=True)
            fil.start()
            while fil.is_alive():
                passa_les_llestes()
                fil.join(2)
            passa_les_llestes(final=True)
            f.comprova()
            codi, sortida = res.get("r") or (None, "")
            if codi not in (0, None) and not b.fets and not b.rebutjats:
                ultimes = [l for l in (sortida or "").splitlines() if l.strip()][-3:]
                raise RuntimeError(
                    "El sockseek s'ha aturat sense baixar res (codi %s). Normalment es l'usuari o la "
                    "contrasenya de Soulseek, o un altre programa connectat amb el mateix usuari.%s"
                    % (codi, ("\nEl que ha dit: " + " | ".join(ultimes)) if ultimes else ""))

            # --- les descartades: provar altres fonts (sense la que ja ha fallat) ---
            if b.reintentar:
                feina = []
                vist = set()
                for t in b.reintentar:
                    if t.get("_ok") or t["clau"] in vist:
                        continue
                    vist.add(t["clau"])
                    feina.append(t)
                if feina:
                    f.say("")
                    f.say("== Reintentant %d cancons descartades pel control de qualitat, amb altres fonts ==" % len(feina))
                    for i, t in enumerate(feina, 1):
                        f.comprova()
                        primer = re.split(r'[,&]', t["artists"][0])[0].strip()
                        query = "%s %s" % (primer, titol_net(t["title"]))
                        f.say("   [%d/%d] %s - %s" % (i, len(feina), primer, t["title"]))
                        f.progres(text="Reintent: %s" % query)
                        nou, tall = ss.baixa_millor_font(query, tmp, b.min_khz,
                                                         int(cfg["qualitat"]["reintents_maxims"]), b.esp,
                                                         bandejats=t.get("_bandejats") or ())
                        if nou:
                            b.a_nou(nou, t, khz=tall)
                        else:
                            if tall:
                                t["_millor_tall"] = max(tall, t.get("_millor_tall") or 0)
                            f.say("        cap altra font arriba a %.0f kHz%s: la busco amb un nom mes simple" % (
                                b.min_khz, (" (la millor: %.1f kHz)" % tall) if tall else ""))

            # --- les que no han sortit (tambe les descartades que cap font ha salvat): noms mes
            #     simples = altres fitxers, i que les confirmi l'usuari ---
            if cfg["fonts"].get("cerca_simple", True):
                falten = [t for t in pendents if not t.get("_ok")]
                if falten:
                    cerca_simple(f, b, ss, falten, per_triar)

        # --- SoundCloud per a les que no han sortit ---
        if usar_sc:
            falten = [t for t in pendents if not t.get("_ok")]
            if falten:
                f.say("")
                f.say("== Buscant a SoundCloud les %d que no han sortit (nomes descarregues obertes) ==" % len(falten))
                _soundcloud(f, b, falten, tmp, remix=False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        biblioteca.desa_cau()

    b.com_ha_acabat(per_triar)
    fallats = [t for t in pendents if not t.get("_ok") and not t.get("_confirmar")]
    f.say("")
    f.say("   Baixades i etiquetades: %d" % len(b.fets))
    if per_triar:
        f.say("   Per triar:              %d  (trobades amb un nom mes simple)" % len(per_triar))
    f.say("   No trobades:            %d" % len(fallats))
    f.say("   Rebutjades:             %d" % len(b.rebutjats))
    if b.fets and not (opcions or {}).get("festa"):
        from . import noves      # per a Revisar les noves: que les propostes ja hi siguin
        noves.precalcula(f)
    escriu_report(
        f, "Baixar",
        [("Es buscaven", len(pendents)), ("Baixades i OK", len(b.fets)), ("NO trobades", len(fallats)),
         ("Rebutjades", len(b.rebutjats))],
        [("NO S'HAN POGUT BAIXAR",
          "Ningu les comparteix ara mateix en mp3 %d kbps. Torna-ho a provar mes tard\n"
          "(al vespre i el cap de setmana hi ha mes gent connectada), o busca-les a ma." % b.min_br,
          ["   [%-14s] %s - %s" % ((t.get("llista") or "")[:14], ", ".join(t["artists"]), t["title"])
           for t in fallats]),
         ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)",
          "Aquestes es poden baixar gratis pero l'artista demana seguir-lo abans:",
          ["   %s - %s\n        %s" % (", ".join(g["artists"]), g["title"], g["gate"]) for g in b.gates] or None),
         ("PER TRIAR  (trobades amb un nom mes simple: tria la bona a Activitat)", "",
          ["   %s - %s\n%s" % (", ".join(g["objectiu"]["artists"]), g["objectiu"]["title"],
                            "\n".join("        - %s  (cerca: %s)" % (o["nom_original"], o["cerca"]) for o in g["opcions"]))
           for g in per_triar] or None),
         ("REBUTJADES  (esborrades)", "",
          ["   %s\n        motiu: %s%s" % (r["nom"], r["motiu"], ("\n        despres: " + r["despres"]) if r.get("despres") else "")
           for r in b.rebutjats]),
         ("BAIXADES CORRECTAMENT", "Recorda posar-hi l'energia (+1..+5) a l'Album i el genere.",
          ["   %s - %s" % (", ".join(t["artists"]), t["title"]) for t in b.fets])])
    return {"fets": [track_publica(t) | {"path": t.get("_path"), "khz": t.get("_khz")} for t in b.fets],
            "fallats": [track_publica(t) for t in fallats],
            "rebutjats": b.rebutjats, "gates": b.gates, "per_triar": per_triar}


# ---------------------------------------------------------------------------
#  CERCA MES SIMPLE (per tandes) -> PER CONFIRMAR
# ---------------------------------------------------------------------------
# Sovint el sockseek no troba una canco perque la busca amb el nom exacte d'Spotify
# ("Kase.O, SFDK - Ringui Dingui - con SFDK"), i a Soulseek el fitxer es diu d'una
# altra manera. Aqui es torna a buscar amb noms cada cop mes simples. Com que pot
# sortir una altra canco, el que es troba no va a 1 Noves: va a una carpeta amagada
# i l'usuari l'escolta i l'accepta (o la descarta) a Activitat.
_COLETES = re.compile(r'\s+-\s+(radio|original|extended|club|single|album|clean|explicit|edit|version|'
                      r'remaster|remastered|mono|stereo|\d{4}).*$', re.I)


def titol_simple(titol):
    t = re.sub(r'\.(mp3|wav|flac)$', '', titol or "", flags=re.I)
    t = _COLETES.sub("", t)
    t = re.sub(r'\s+-\s+(con|with|feat\.?|ft\.?)\s+.*$', '', t, flags=re.I)
    if not t.lstrip().startswith(("(", "[")):
        t = re.sub(r'\s*[\(\[].*$', '', t)               # "(with ...)", "[Remix]" al final, fora
    t = re.sub(r'[\(\)\[\]:;,.!?¡¿"_|/]+', ' ', t)
    t = re.sub(r'\s+-\s+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def consulta_csv(t):
    """Com es busca a la primera passada (artista, titol). Amb el nom exacte d'Spotify
       ("Tom Hall, Youan - Trust In Me - Radio Edit") Soulseek sovint no torna RES: a
       la cerca hi han de ser totes les paraules. Aqui: nomes el primer artista i el
       titol sense coletes (Radio Edit, Remastered, "with ...", "con ..."). El remix es
       mante ("Pasilda - Inpetto Remix" -> "Pasilda (Inpetto Remix)"). La durada d'Spotify
       segueix anant al CSV, i el sockseek prefereix la versio que dura el mateix."""
    tit = t["title"] or ""
    tit = re.sub(r'\s*[\(\[](?:with|feat\.?|ft\.?|con)\s[^\)\]]*[\)\]]', '', tit, flags=re.I)
    tit = re.sub(r'\s+-\s+(?:con|with|feat\.?|ft\.?)\s+.*$', '', tit, flags=re.I)
    tit = _COLETES.sub("", tit)
    tit = re.sub(r'\s+-\s+([^-]*\b(?:remix|mix|rework|bootleg|dub|edit|vip|version)\b[^-]*)$', r' (\1)', tit,
                 flags=re.I)
    tit = re.sub(r'\s+', ' ', tit).strip() or t["title"]
    return primer_artista(t["artists"]) or ", ".join(t["artists"]), tit


def mou_amb_paciencia(src, desti, intents=12):
    """shutil.move, pero a Windows un fitxer que acaba de sonar o de mesurar-se pot
       estar agafat uns moments: es torna a provar durant uns segons."""
    for k in range(intents):
        try:
            return shutil.move(src, desti)
        except PermissionError:
            if k == intents - 1:
                raise RuntimeError("el fitxer l'esta fent servir un altre programa (tanca'l i torna-ho a provar)")
            time.sleep(0.5)


def _vell(fitxer, segons=40):
    """Un fitxer que fa estona que hi es: si el sockseek encara no ha dit de quina canco es, ja no ho dira."""
    try:
        return time.time() - os.path.getmtime(fitxer) > segons
    except OSError:
        return True


def primer_artista(artistes, curt=False):
    """El primer artista (Spotify ja els dona separats: "Earth, Wind & Fire" es un de sol).
       curt=True: nomes fins a la primera coma o & (com feia el reintent de sempre)."""
    a = re.split(r'\s+(?:feat\.?|ft\.?)\s+', (artistes or [""])[0], flags=re.I)[0].strip()
    return re.split(r'\s*[,&]\s*', a)[0].strip() if curt else a


def tandes(t):
    """Les cerques, de mes concreta a mes simple. Sense repetir."""
    tit = titol_simple(t["title"])
    out = []
    for art in (primer_artista(t["artists"]), primer_artista(t["artists"], curt=True)):
        q = tit if sa(tit).startswith(sa(art)) else "%s %s" % (art, tit)   # "Stars On 45 - Stars On 45..."
        out += [q, sa(q)]
    if len(tit.split()) >= 2 and len(tit) >= 8:          # nomes el titol: el mes arriscat, l'ultim
        out.append(tit)
    vist, net = set(), []
    for q in out:
        q = re.sub(r'\s+', ' ', q).strip()
        if q and q.lower() not in vist:
            vist.add(q.lower())
            net.append(q)
    return net


def _semblanca(fitxer, t):
    """Com de segur es que el fitxer es la canco: 'alta', 'mitjana' o 'baixa'."""
    stem = os.path.splitext(os.path.basename(fitxer))[0]
    art, tit = _tags_fitxer(fitxer)
    fk = keys_from(tit or stem) | keys_from(stem) | {sa(titol_simple(tit or stem))}
    fa = atoks(art) | atoks(stem)
    punts = (2 if fk & (keys_from(t["title"]) | {sa(titol_simple(t["title"]))}) else 0) + \
            (1 if fa & atoks(" ".join(t["artists"])) else 0)
    dur, dt = _durada(fitxer), t.get("dur") or 0
    durada_ok = bool(dur and dt and abs(dur - dt) <= 8)
    if punts >= 3 and (durada_ok or not dt):
        return "alta"
    return "mitjana" if punts >= 2 or durada_ok else "baixa"


def cerca_simple(f, b, ss, falten, per_triar):
    """Les que no han sortit amb el nom exacte: per tandes amb noms mes simples, fins a
       3 opcions diferents de cadascuna perque l'usuari tri la bona (opcions.py)."""
    f.say("")
    f.say("== Buscant amb noms mes simples les %d que no han sortit ==" % len(falten))
    f.say("   El que surti pot no ser la canco exacta: et dono fins a %d opcions per triar." % opcions.N)
    for i, t in enumerate(falten, 1):
        f.comprova()
        f.progres(i - 1, len(falten), "Cerca simple: %s - %s" % (primer_artista(t["artists"]), t["title"]))
        claus = keys_from(t["title"]) | {sa(titol_simple(t["title"]))}

        def sembla(r, t=t, claus=claus):
            nom = os.path.splitext(r.get("nom") or "")[0]
            if not (claus & (keys_from(nom) | {sa(titol_simple(nom))}) or sa(titol_simple(t["title"])) in sa(nom)):
                return False
            dur, dt = r.get("durada") or 0, t.get("dur") or 0
            if dur and dt and abs(dur - dt) > 45:                 # una altra versio molt diferent, no
                return False
            # l'artista ha de sortir al nom o a les carpetes ("Oques Grasses\\Fruit del Deliri\\03 - Gossejar");
            # si no hi es (cerca nomes pel titol: "La jungla" de qualsevol), nomes si dura el mateix
            if atoks(" ".join(t["artists"])) & atoks(r.get("fitxer") or r.get("nom") or ""):
                return True
            return bool(dur and dt and abs(dur - dt) <= 3)
        trobades = opcions.busca(f, ss, tandes(t), b, filtre=sembla, grup="b:" + t["clau"])
        if not trobades:
            continue
        for o in trobades:
            o["semblanca"] = _semblanca(o["path"], t)
        ordre = {"alta": 0, "mitjana": 1, "baixa": 2}
        trobades.sort(key=lambda o: ordre.get(o["semblanca"], 3))
        g = {"grup": "b:" + t["clau"], "tipus": "baixar", "objectiu": track_publica(t), "opcions": trobades}
        opcions.registra(g["grup"], "baixar", g["objectiu"], trobades)
        per_triar.append(g)
        t["_confirmar"] = True
        f.say("   ??  %s - %s: %d opcions (%s)" % (", ".join(t["artists"]), t["title"], len(trobades),
                                                 ", ".join(o["nom_original"] for o in trobades)))
    f.progres(len(falten), len(falten), "")


def _soundcloud(f, b, tracks, tmp, remix=False, carpeta=None, prefix=""):
    from . import soundcloud
    ff = _ffmpeg()
    for i, t in enumerate(tracks, 1):
        f.comprova()
        art = ", ".join(t["artists"])
        q = "%s %s%s" % (re.split(r'[,&]', art)[0].strip(), titol_net(t["title"]), " remix" if remix else "")
        f.progres(text="SoundCloud: " + q)
        try:
            res = soundcloud.cerca(q, 20)
        except Exception as e:
            f.say("   SoundCloud no respon (%s). Ho deixo correr." % e)
            return
        desc, gates = soundcloud.tria(res, t["artists"], t["title"], t.get("dur") or 0, remix=remix)
        if desc:
            f.say("   [%d/%d] %s -> %s" % (i, len(tracks), q, desc["titol_sc"]))
            try:
                path = soundcloud.baixa(desc, tmp, ff, b.min_br)
            except Exception as e:
                f.say("        no s'ha pogut baixar: %s" % e)
                continue
            if b.esp is not None:
                ok, tall = b.esp.es_bona(path, b.min_khz)
                if not ok:
                    b.rebutja(path, "SoundCloud: tallada a %.1f kHz" % tall)
                    continue
            if remix:
                tr = {"artists": desc["artists"], "title": desc["title"], "year": "", "cover": desc["caratula"],
                      "dur": desc["dur"], "clau": clau_canco(desc["artists"], desc["title"])}
                b.a_nou(path, tr, carpeta, prefix)
                t["_ok"] = True
                t["_remix"] = tr
            else:
                b.a_nou(path, t)
        else:
            for g in gates:
                b.gates.append({"artists": g["artists"], "title": g["title"], "gate": g["gate"],
                                "url": g["url"], "per": "%s - %s" % (art, t["title"])})
            if gates:
                f.say("   [%d/%d] %s -> nomes amb descarrega 'gate' (a ma)" % (i, len(tracks), q))


def baixa_resultat(f, link, track=None, opcions=None):
    """Baixa un resultat concret de Soulseek i el deixa a _NOU etiquetat."""
    opcions = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    tmp = os.path.join(b.k["noves"], "_tmp")
    os.makedirs(tmp, exist_ok=True)
    try:
        with Sockseek(f, cfg) as ss:
            f.say("== Baixant %s ==" % link)
            path = ss.baixa_link(link, tmp)
        if not path:
            raise RuntimeError("No s'ha pogut baixar (l'usuari s'ha desconnectat o te la cua plena). "
                               "Prova un altre resultat.")
        if not track:
            a, t = _tags_fitxer(path)
            if not t:
                a, t = art_tit_de_nom(path)
            track = {"artists": [a] if a else ["?"], "title": t, "year": "", "cover": "", "dur": _durada(path)}
        track = dict(track)
        if not path.lower().endswith(".mp3"):
            f.say("   Atencio: no es mp3 (%s). El deixo a _NOU sense etiquetar." % os.path.splitext(path)[1])
            desti = mou(path, b.k["noves"])
            return {"path": desti}
        desti = b.a_nou(path, track)
        if b.esp is not None and desti:
            t = b.esp.talla_khz(desti)
            f.say("   Tall de frequencies: %s" % (("%.1f kHz" % t) if t else "no mesurable"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"path": desti, "rebutjats": b.rebutjats}


# ---------------------------------------------------------------------------
#  MODE AUTOMATIC (baixada programada)
# ---------------------------------------------------------------------------
def automatic(f):
    cfg = config.carrega()
    prog = cfg["programada"]
    ids = cfg["llistes"]["seleccionades"]
    if not ids:
        f.say("No hi ha cap llista marcada. Res a fer.")
        return {"fets": 0, "fallats": 0}
    r = compara(f, ids)
    pend = [t for l in r["llistes"] for t in l["falten"] if not t["ignorada"] and not t.get("repetida")]
    if not pend:
        return {"fets": 0, "fallats": 0}
    res = baixar(f, pend, {"soundcloud": prog.get("inclou_soundcloud", True)})
    return {"fets": len(res["fets"]), "fallats": len(res["fallats"])}


def _genere_original(path):
    """El genere que portava el fitxer tal com l'ha compartit l'altre usuari (sovint d'una
       botiga per a DJs: "Afro House", "Melodic House & Techno"). Es llegeix abans d'etiquetar."""
    try:
        from mutagen import File as MFile
        a = MFile(path, easy=True)
        return "; ".join(a.get("genre") or []) if a is not None else ""
    except Exception:          # noqa: BLE001
        return ""
