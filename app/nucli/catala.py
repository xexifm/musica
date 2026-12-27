# -*- coding: utf-8 -*-
"""Aquest artista canta en catala? Cap font d'estils ho diu be (Discogs no te la llengua, Apple en diu
"Iberia") i el model nomes sent pop o rock. Es mira als titols dels discos i de les cancons.

Mesurat el 27/12/2026 amb els titols de Deezer: 53 de 66 artistes catalans (els que falten gairebe tots
barregen llengues) i cap error en 190 artistes d'altres llengues; titol a titol, 1 error per cada 5.000.
"""
import re

# paraules que gairebe nomes son catalanes
SEGURES = set("""amb els dels als pels aquest aquesta aquests aquestes això allò perquè nit nits cançó cançons
meva meus teva teus seva vull vols puc sóc soc ets estic estàs estimo estimar món cors molts massa avui demà ahir
tots totes fins què només també tambe carrer lluny llum lluna nens xic xica noia nois amics germà pluja foc dones
vaixell viure ballar ballem anem vine digue digues estrelles gener febrer març juliol agost desembre dissabte
diumenge diumenges dilluns dimarts dimecres dijous divendres estiu hivern cavall ocell gos peus ull ulls llavis
petó petons altres hem vaig vam vau seràs serà serem tornaré tornarem adéu adeu gràcies sisplau corrandes bressol
senyor senyora camí camins poble""".split())
# tambe son d'altres llengues (o semblen angles): nomes sumen una mica
DUBTOSES = set("""vida casa cada tres dos mil va han has he van cor com on tot tota bona bon festa gent barcelona
jaume primavera pot tardor cop cops fer ser res molt boca vas mai jo qui dona altre altra estrella feliç anar tornar
quan cel mans som gracies queda seu meu teu mal petit petita setembre peu nen nena noi sempre dies jamai""".split())


def titol(t):
    """0-1: com de catala es un titol (>= 0.8, segur)."""
    t = (t or "").lower().replace("’", "'")
    t = re.sub(r'\s+-\s+.*$', '', re.sub(r'\s*[\(\[].*$', '', t))
    if "l·l" in t:
        return 1.0
    n = 0.0
    for w in re.findall(r"[a-zàèéíïòóúüç']+", t):
        trossos = (w,) + tuple(w.split("'"))
        if any(x in SEGURES for x in trossos):
            n += 1
        elif any(x in DUBTOSES for x in trossos):
            n += 0.25
        if re.search(r"(?:ny|nys|tx|tj)$|^l'[aeiouhàèéíòóú]", w):
            n += 0.4
    if re.search(r"ñ|¿|¡|\by\b|\blos\b|\blas\b", t):
        n -= 1
    return max(0.0, min(1.0, n))


def artista(titols):
    """True si pels titols (dels discos i de les cancons mes escoltades) canta en catala."""
    v = [titol(t) for t in titols or []]
    return len(v) >= 4 and sum(v) / len(v) >= 0.09
