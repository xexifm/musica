# -*- coding: utf-8 -*-
"""
El nom de les cancons (regla 64): "Artista - Titol.mp3" i "Artista - Titol (REMIX de qui).mp3", igual al fitxer i a les
etiquetes. on_va() diu amb quin nom es desa una de nova; proposta() i aplica() arreglen les que ja tens.
"""
import os
import re

from . import biblioteca, config, etiquetes
from .comu import _durada, mou_amb_paciencia
from .feines import escriu_report
from .text import (art_tit_de_nom, artista_canco, atoks, brut, es_llarga, nom_canco, parts_titol, remix_de, sa, sense_prefix, titols_canco,
                   unic, versio_de)

_COPIA = re.compile(r"\s\(\d\)$")


def mateixa(path, artista, titol, dur=0):
    """Aquest fitxer es la mateixa versio d'aquesta canco? (Els noms ja no ho diuen: "Levels" pot ser la curta o la llarga.)"""
    a, t = biblioteca.art_tit(path)
    if sa(t).strip() == sa(titol).strip() and not dur:
        return True
    if versio_de(t) != versio_de(titol) or brut(parts_titol(t, a)[0]) != brut(parts_titol(titol, artista)[0]):
        return False
    meva = _durada(path)
    return not dur or not meva or abs(meva - dur) <= max(20, 0.08 * max(meva, dur))


def on_va(carpeta, artista, titol, ext=".mp3", dur=0, remix=False, propi=None):
    """(ruta, titol per a l'etiqueta, hi_es). hi_es: alla ja hi ha la mateixa canco. Si el que hi ha es una altra versio, el
       nom porta quina es ("Levels (Extended Mix).mp3"): mai es trepitja ni es dona per repetida."""
    for t in titols_canco(artista, titol, remix):
        p = os.path.join(carpeta, nom_canco(artista, t) + ext)
        if not os.path.exists(p) or (propi and os.path.normcase(p) == os.path.normcase(propi)):
            return p, t, False
        if mateixa(p, artista, titol, dur):
            return p, t, True
    return unic(p), t, False


def llarga_nova(nou, vell="", nom=""):
    """El fitxer 'nou' es una versio llarga? Ho diu el seu nom original o la seva etiqueta; si no diu res, la que
       substitueix, si dura el mateix. (S'ha de mirar ABANS de copiar-hi les etiquetes de l'altra.)"""
    d = _durada(nou)
    if es_llarga(nom or os.path.basename(nou), d) or etiquetes.es_marcada(etiquetes.comentari(nou)):
        return True
    dv = _durada(vell) if vell else 0
    return bool(d and dv and abs(d - dv) <= 15 and etiquetes.es_marcada(etiquetes.comentari(vell)))


def falta_marca(p, e):
    """Una versio llarga (pel nom, l'etiqueta o el nom que tenia a Soulseek) que encara no porta la marca al Comentari."""
    if not etiquetes.es_mp3(p):
        return False
    origen = re.split(r"[\\/]", (e.get("og") or {}).get("r") or "")[-1]
    return any(es_llarga(x, e.get("d") or 0) for x in (os.path.splitext(os.path.basename(p))[0], e.get("t") or "", origen)) \
        and not etiquetes.es_marcada(biblioteca.comentari_de(p))


# ---------------------------------------------------------------------------
#  Les que ja tens
# ---------------------------------------------------------------------------
def _paraules(s):
    return set(brut(s).split())


def proposta(p, e, pref="REMIX", es_remix=False):
    """{"nou": nom del fitxer, "titol", "artista": els de l'etiqueta que canvien} o None si ja esta be. Si l'etiqueta i el nom
       parlen de cancons diferents, el nom surt del nom i l'etiqueta no es toca."""
    stem, ext = os.path.splitext(os.path.basename(p))
    if _COPIA.search(stem):                       # "X (2)": te el seu propi boto (organitza.neteja_noms)
        return None
    at, tt = (e.get("a") or "").strip(), (e.get("t") or "").strip()
    an, tn = art_tit_de_nom(p)
    es_remix = es_remix or sense_prefix(at, pref) != at or sense_prefix(an, pref) != an
    at_net, an_net = artista_canco(at, tt, pref), artista_canco(an, tn, pref)
    d_acord = bool(at and tt) and _paraules(parts_titol(tt, at)[0]) <= _paraules(stem)
    if d_acord or (at and tt and not an):
        # l'artista del nom, si nomes n'hi falten ("Sade" / "Sade, Dimola"): com menys es canvii, millor
        art = an_net if an and atoks(an_net) <= atoks(at_net) and d_acord else at_net
        font = tn if an and d_acord and remix_de(tn) and not remix_de(tt) else tt
        toca = True
    elif an and tn:
        art, font, toca = an_net, tn, not (at and tt)
    else:
        return None
    tit = titols_canco(art, font, es_remix)[0]
    nou = nom_canco(art, tit)
    out = {"nou": nou + ext, "alternatiu": nom_canco(art, titols_canco(art, font, es_remix)[-1]) + ext, "titol": None, "artista": None}
    if toca and etiquetes.es_mp3(p):
        ta = at_net or an_net
        tt2 = titols_canco(ta, font, es_remix)[0]
        if tt2 != tt and (brut(tt2) != brut(tt) or not tt):
            out["titol"] = tt2
        if ta != at and (brut(ta) != brut(at) or not at):
            out["artista"] = ta
    out["nom_igual"] = brut(nou) == brut(stem)
    return None if out["nom_igual"] and not out["titol"] and not out["artista"] else out


def _proposta(p, e, pref, es_remix):
    """proposta() + la marca de les versions llargues ("llarga"), que s'ha de posar abans que el nom deixi de dir-ho."""
    x, llarga = proposta(p, e, pref, es_remix), falta_marca(p, e)
    if llarga and not x:
        nom = os.path.basename(p)
        x = {"nou": nom, "alternatiu": nom, "titol": None, "artista": None, "nom_igual": True}
    return dict(x, llarga=llarga) if x else None


def _fora(cfg, k):
    """Els que no es toquen: les copies de la festa (festa.json en te la ruta) i els que esperen una versio millor a Per triar."""
    from . import festa, opcions
    festes = os.path.normcase(festa._arrel_festes(cfg, k) or "\0") + os.sep
    esperen = {os.path.normcase((g["objectiu"] or {}).get("path") or "") for g in opcions.per_triar() if g["tipus"] == "millor"}
    return lambda p: os.path.normcase(p).startswith(festes) or os.path.normcase(p) in esperen


def pendents(items, cfg=None):
    """Les cancons amb informacio de mes: [{path, nom, nou, titol, artista, abans_titol, abans_artista}]. items: [(path, info)]."""
    cfg = cfg or config.carrega()
    k = config.carpetes(cfg)
    fora = _fora(cfg, k)
    rem = os.path.normcase(k.get("remixos") or "\0") + os.sep
    pref = cfg["etiquetes"].get("prefix_remix") or "REMIX"
    out = []
    for p, e in items:
        if fora(p):
            continue
        x = _proposta(p, e, pref, os.path.normcase(p).startswith(rem))
        if x:
            x.pop("alternatiu")
            out.append(dict(x, path=p, nom=os.path.basename(p), abans_titol=e.get("t", ""), abans_artista=e.get("a", "")))
    return out


def aplica(f, canvis):
    """canvis: [{path, fitxer: bool (canviar tambe el nom del fitxer)}]. Es torna a calcular aqui; es pot desfer sencer."""
    from .classifica import posa_al_dia
    cfg = config.carrega()
    k = config.carpetes(cfg)
    fora = _fora(cfg, k)
    rem = os.path.normcase(k.get("remixos") or "\0") + os.sep
    pref = cfg["etiquetes"].get("prefix_remix") or "REMIX"
    fets, no, copia = [], [], []
    f.parcial = {"fets": fets, "no": no}
    f.say("== Arreglant els noms de %d cancons ==" % len(canvis))
    try:
        for i, c in enumerate(canvis, 1):
            if f.aturant:
                break
            p = c.get("path") or ""
            f.progres(i - 1, len(canvis), os.path.basename(p))
            if not os.path.isfile(p) or fora(p):
                continue
            x = _proposta(p, biblioteca.info(p) or {}, pref, os.path.normcase(p).startswith(rem))
            if not x:
                continue
            try:
                _una(f, p, x, bool(c.get("fitxer")), fets, no, copia)
            except Exception as ex:      # noqa: BLE001 - la resta s'han de poder arreglar
                f.say("   !! %s: %s" % (os.path.basename(p), ex))
                no.append({"nom": os.path.basename(p), "motiu": str(ex)})
    finally:                             # aturada o no: el que s'ha canviat s'ha de poder desfer
        if copia:
            etiquetes.desa_backup(copia)
        biblioteca.desa_cau()
    if copia:
        posa_al_dia(f, [x["path"] for x in copia])
    escriu_report(f, "Arreglar els noms", [("Arreglades", len(fets)), ("No s'han pogut", len(no))],
                  [("ARREGLADES  (es pot desfer des de Dades d'Spotify)", "", ["   %s\n        -> %s" % (x["abans"], x["nom"]) for x in fets]),
                   ("NO S'HAN POGUT", "", ["   %s: %s" % (x["nom"], x["motiu"]) for x in no])])
    return {"fets": fets, "no": no}


def _una(f, p, x, fitxer, fets, no, copia):
    camps = {c: x[c] for c in ("titol", "artista") if x[c]}
    desti = p
    if fitxer and not x["nom_igual"]:
        for nom in dict.fromkeys((x["nou"], x["alternatiu"])):
            d = os.path.join(os.path.dirname(p), nom)
            if not os.path.exists(d) or os.path.normcase(d) == os.path.normcase(p):
                desti = d
                break
            a, t = biblioteca.art_tit(p)
            if mateixa(d, a, t, _durada(p)):
                no.append({"nom": os.path.basename(p), "motiu": "ja hi ha «%s» i sembla la mateixa: mira-ho a Duplicats" % nom})
                f.say("   ??  %s: ja hi ha un \"%s\"" % (os.path.basename(p), nom))
                return
            if camps.get("titol") and nom == x["nou"]:       # una altra versio: l'etiqueta tambe ha de dir quina es
                camps["titol"] = art_tit_de_nom(x["alternatiu"])[1] or camps["titol"]
        else:
            no.append({"nom": os.path.basename(p), "motiu": "ja hi ha «%s»" % x["nou"]})
            return
    llarga = x.get("llarga")
    if not camps and not llarga and desti == p:
        return
    it = {"path": p, "abans": p, "canvis": (["titol"] if camps else []) + (["comentari"] if llarga else []),
          "tag": etiquetes.copia_tag(p) if camps or llarga else b""}
    if desti != p:
        mou_amb_paciencia(p, desti)
        biblioteca.mou_fitxer(p, desti)
        it["path"] = desti
    copia.append(it)
    if camps:
        etiquetes.escriu_camps(desti, camps)
    if llarga:
        etiquetes.marca_llarga(desti)
    if camps or llarga:
        biblioteca.oblida(desti)
    fets.append({"path": desti, "abans": os.path.basename(p), "nom": os.path.basename(desti), "titol": camps.get("titol") or ""})
    que = os.path.basename(desti) if desti != p else ("(etiqueta) " + (camps.get("titol") or camps.get("artista"))) if camps else ""
    f.say("   %s  ->  %s%s" % (os.path.basename(p), que, "  [Comentari: %s]" % etiquetes.LLARGA if llarga else ""))
