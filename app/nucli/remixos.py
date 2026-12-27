# -*- coding: utf-8 -*-
"""
Remixos de cancons de la col.leccio.
"""
import os
import re

from . import biblioteca, config
from . import opcions as op
from .feines import Aturada, escriu_report
from .soulseek import Sockseek
from .text import artista_canco, atoks_de, atoks_tot, clau_canco, es_de_la_canco, keys_from, keys_titol, parts_titol, remix_de, sa, sense_prefix
from .baixar import Baixada, tandes, titol_simple
from .comu import _carpetes, _durada, _ffmpeg


# ---------------------------------------------------------------------------
#  REMIXOS
# ---------------------------------------------------------------------------
def _pref(cfg):
    return (cfg["etiquetes"].get("prefix_remix") or "").strip()


class Tinc:
    """Els remixos que ja tens, siguin on siguin (1 Noves, Remixos o 2 Musica). Abans nomes es mirava la
       carpeta Remixos: quan en movies un a la col.leccio, la canco tornava a sortir "sense remix"."""

    def __init__(self, items, k, pref):
        self.per_titol, self.per_clau = {}, {}
        rem = os.path.normcase(k.get("remixos") or "\0") + os.sep
        for p, e in items:
            stem = os.path.splitext(os.path.basename(p))[0]
            tit = e.get("t") or ""
            qui = remix_de(tit) or remix_de(stem)
            if not qui and (os.path.normcase(p).startswith(rem) or sense_prefix(e.get("a"), pref) != (e.get("a") or "")):
                qui = frozenset({"remix"})
            if not qui:
                continue
            self.per_clau.setdefault(e.get("rd") or "", []).append(qui)
            arts = atoks_tot(e.get("a", "")) | atoks_tot(stem)
            for x in keys_from(tit) | keys_from(stem):
                self.per_titol.setdefault(x, []).append((arts, qui))

    def de(self, artista, titol):
        """De qui son els remixos que tens d'aquesta canco (clau_remix)."""
        out = {clau_remix(q) for q in self.per_clau.get(clau_canco(artista, titol), [])}
        at = atoks_de(artista)
        for x in keys_titol(titol):
            out |= {clau_remix(q) for arts, q in self.per_titol.get(x, []) if arts & at}
        return out


def clau_remix(qui, nom=""):
    """"chris lake". Si no se sap de qui es, el nom del fitxer (dos de desconeguts no son el mateix)."""
    return " ".join(sorted(qui)) if qui != {"remix"} else (op.nom_net(nom) or "remix")


def candidates_remix(f):
    """Cancons de la col.leccio que poden tenir remix (per triar-ne)."""
    cfg = config.carrega()
    k = _carpetes(cfg)
    pref = _pref(cfg)
    items = biblioteca.escaneja([k["coleccio"], k["noves"]], f)
    tinc, espera = Tinc(items, k, pref), op.grups_pendents()
    rem = os.path.normcase(k["remixos"]) + os.sep
    out = []
    for p, e in items:
        if os.path.normcase(p).startswith(rem):
            continue
        art, tit = e.get("a", ""), e.get("t", "")
        # una que ja es un remix no; pero una "Radio Edit" o "Extended Mix" si (abans no sortien)
        if not art or not tit or sense_prefix(art, pref) != art or remix_de(tit):
            continue
        out.append({"path": p, "artista": art, "titol": tit, "genere": e.get("g", ""),
                    "energia": biblioteca.energia(e.get("al")), "any": e.get("y", ""),
                    "te_remix": bool(tinc.de(art, tit)),
                    "per_triar": op.grup_remix(art, tit) in espera or "r:" + p in espera})
    out.sort(key=lambda x: (sa(x["artista"]), sa(x["titol"])))
    return {"cancons": out}


def _de_soundcloud(f, b, c, ja, ffmpeg, sense, quants):
    """Descarregues obertes de SoundCloud, com a opcions per triar (abans el primer que sortia anava
       directe a Remixos). Els bootlegs sovint nomes hi son."""
    from . import soundcloud
    art, tit = c["artista"], c["titol"]
    out = []
    for r in soundcloud.cerca("%s %s remix" % (re.split(r'[,&]', art)[0].strip(), titol_simple(tit)), 20):
        qui = remix_de(r["titol_sc"], tit)
        if not qui or not es_de_la_canco(r["titol_sc"], "%s %s" % (r["usuari"], r["titol_sc"]), art, tit):
            continue
        k = clau_remix(qui, r["titol_sc"])
        if k in sense or k in {o["versio"] for o in ja + out}:
            continue
        if not r["descarregable"]:
            if r["gate"] and len([g for g in b.gates if g["per"] == "%s - %s" % (art, tit)]) < 3:
                b.gates.append({"artists": r["artists"], "title": r["title"], "gate": r["gate"], "url": r["url"],
                                "per": "%s - %s" % (art, tit)})
            continue
        if len(out) >= quants:
            continue
        f.comprova()
        f.progres(text="SoundCloud: " + r["titol_sc"])
        try:
            p = soundcloud.baixa(r, op.dir_opcions(b.cfg), ffmpeg, b.min_br)
        except Exception as e:      # noqa: BLE001
            f.say("        SoundCloud, %s: no s'ha pogut baixar (%s)" % (r["titol_sc"], e))
            continue
        ok, br, tall = op.control(f, b, p, r["titol_sc"])
        if ok:
            out.append({"path": p, "nom_original": r["titol_sc"], "cerca": "SoundCloud", "usuari": r["usuari"],
                        "khz": tall, "durada": _durada(p), "br": br, "versio": k, "cover": r["caratula"]})
    return out


def es_remix(p, k, pref):
    """(artista, titol de l'original, de qui es) si aquest fitxer es un remix; None si no."""
    art, tit = biblioteca.art_tit(p)
    stem = os.path.splitext(os.path.basename(p))[0]
    tit = tit or stem
    qui = remix_de(tit) or remix_de(stem)
    if not qui and (os.path.normcase(p).startswith(os.path.normcase(k.get("remixos") or "\0") + os.sep) or
                    sense_prefix(art, pref) != (art or "") or biblioteca.info(p) and biblioteca.info(p).get("rd")):
        qui = frozenset({"remix"})
    if not qui:
        return None
    a = artista_canco(art, tit, pref)
    return a, parts_titol(tit, a)[0], qui


def busca_remixos(f, b, art, tit, grups, ja, sc):
    """(Generador: vegeu opcions.en_grup.) Fins a 3 remixos d'aquesta canco, de remixadors diferents i que no siguin
       els de 'ja'. sc: {"ffmpeg", "si"}: SoundCloud, si en falten (si no respon, es deixa estar)."""
    net = titol_simple(tit)
    consultes = [q + " remix" for q in tandes({"artists": [art], "title": tit}) if q.lower() != net.lower()]
    if len(net.split()) >= 2 or len(net) >= 6:
        consultes.append(net + " remix")

    def es_un_remix(r):
        nom = r.get("nom") or ""
        return bool(remix_de(nom, tit) and es_de_la_canco(nom, r.get("fitxer") or nom, art, tit))
    trobades = yield from op.passos(f, consultes, b, filtre=es_un_remix, grup=grups, sense=ja, populars=True,
                                    clau=lambda r: clau_remix(remix_de(r.get("nom"), tit), r.get("nom")),
                                    fluixes=lambda khz: True)
    if sc["si"] and len(trobades) < op.N:
        try:
            trobades += _de_soundcloud(f, b, {"artista": art, "titol": tit}, trobades, sc["ffmpeg"],
                                       ja | op.vistes(grups), op.N - len(trobades))
        except Aturada:
            raise
        except Exception as e:      # noqa: BLE001
            f.say("        SoundCloud no respon (%s): segueixo nomes amb Soulseek." % e)
            sc["si"] = False
    return trobades


def remixos(f, cancons, opcions=None):
    """De cada canco, fins a 3 remixos DIFERENTS per triar (opcions.py): no es busca amb
       el nom exacte sino per tandes, i el que tries va a 1 Noves/Remixos amb el prefix."""
    opcs = opcions or {}
    cfg = config.carrega()
    b = Baixada(f, cfg)
    k = b.k
    sc = {"si": opcs.get("soundcloud", cfg["fonts"].get("soundcloud", True))}
    sc["ffmpeg"] = _ffmpeg() if sc["si"] else None
    sense, per_triar, esperant = [], [], []
    f.parcial = lambda: {"fets": [], "per_triar": per_triar, "sense": list(sense) if f.aturant else [],
                         "gates": b.gates, "rebutjats": b.rebutjats}
    with Sockseek(f, cfg) as ss:
        ss.paciencia = True
        f.say("== Buscant remixos de %d cancons (fins a %d opcions de cadascuna) ==" % (len(cancons), op.N))
        espera = op.grups_pendents()
        tinc = Tinc(biblioteca.escaneja([k["coleccio"], k["noves"]], None), k, _pref(cfg))

        def una(i, c):
            art, tit = c["artista"], c["titol"]
            grup, vell = op.grup_remix(art, tit), "r:" + c["path"]
            if grup in espera or vell in espera:
                f.say("   [%d/%d] %s - %s: ja te remixos esperant que en triis un (Per triar)" % (i, len(cancons), art, tit))
                esperant.append(c)
                return
            espera.add(grup)                # la mateixa canco en dos fitxers: un sol cop
            ja = tinc.de(art, tit)
            f.say("   [%d/%d] %s - %s%s" % (i, len(cancons), art, tit, "  (ja tens: %s)" % ", ".join(sorted(ja)) if ja else ""))
            trobades = yield from busca_remixos(f, b, art, tit, (grup, vell), ja, sc)
            if trobades:
                g = {"grup": grup, "tipus": "remix",
                     "objectiu": {"de": "%s - %s" % (art, tit), "artista": art, "titol": tit, "path": c["path"]},
                     "opcions": trobades}
                op.registra(g["grup"], "remix", g["objectiu"], trobades)
                per_triar.append(g)
                f.say("        %s - %s: %d opcions: %s" % (art, tit, len(trobades), ", ".join(o["nom_original"] for o in trobades)))
            else:
                f.say("        %s - %s: cap remix" % (art, tit) + (" que no tinguis" if ja else ""))
                sense.append(c)
        op.en_grup(f, ss, cancons, una)
    f.progres(len(cancons), len(cancons), "")
    f.say("")
    f.say("   Amb remixos per triar: %d   sense remix: %d   ja en tenien per triar: %d" % (len(per_triar), len(sense), len(esperant)))
    noms = lambda xs: ["   %s - %s" % (c["artista"], c["titol"]) for c in xs]     # noqa: E731
    escriu_report(f, "Remixos", [("Cancons", len(cancons)), ("Amb remixos per triar", len(per_triar)),
                                 ("Sense remix", len(sense)), ("Ja en tenien per triar", len(esperant))],
                  [("REMIXOS PER TRIAR  (a Activitat: escolta'ls i tria el que t'agradi; els altres s'esborren)", "",
                    ["   %s\n%s" % (g["objectiu"]["de"], "\n".join("        - %s" % o["nom_original"] for o in g["opcions"]))
                     for g in per_triar]),
                   ("SENSE REMIX", "", noms(sense)),
                   ("JA EN TENIEN PER TRIAR (no s'han tornat a buscar)", "", noms(esperant) or None),
                   ("DESCARREGA GRATUITA A SOUNDCLOUD (a ma)", "",
                    ["   %s\n        %s" % (g["per"], g["gate"]) for g in b.gates] or None)])
    return {"fets": [], "per_triar": per_triar, "sense": sense, "esperant": esperant, "gates": b.gates,
            "rebutjats": b.rebutjats}
