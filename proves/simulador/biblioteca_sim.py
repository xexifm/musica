# -*- coding: utf-8 -*-
"""Una biblioteca amb els fitxers rars que hi ha de debo en una carpeta de musica."""
import os
import shutil
import subprocess

GEN = ["Tech House", "House", "Reggaeton Llatí", "Pop", "Rock", "EDM"]
LLISTA = [{"nom": "House", "subgeneres": [{"nom": "Tech House", "families": ["tech_house"]}, {"nom": "House", "families": ["house"]}]},
          {"nom": "Llatí", "subgeneres": [{"nom": "Reggaeton Llatí", "families": ["reggaeton"]}]},
          {"nom": "Pop", "subgeneres": [{"nom": "Pop", "families": ["pop"]}]}, {"nom": "Rock", "subgeneres": [{"nom": "Rock", "families": ["rock"]}]},
          {"nom": "EDM", "subgeneres": [{"nom": "EDM", "families": ["edm"]}]}]


def omple(base, audio, n=30):
    import imageio_ffmpeg
    from nucli import etiquetes
    col, nov = os.path.join(base, "2 Música"), os.path.join(base, "1 Noves")
    rem = os.path.join(nov, "Remixos")
    for d in (col, rem):
        os.makedirs(d, exist_ok=True)

    def posa(d, nom, base_mp3="bo_21.mp3", **camps):
        p = os.path.join(d, nom)
        shutil.copy(os.path.join(audio, base_mp3), p)
        if camps:
            etiquetes.escriu_camps(p, camps)
        return p
    for i in range(n):
        posa(col, "Artista %d - Tema %d.mp3" % (i % 9, i), ("bo_21.mp3", "bo_27.mp3", "tallat_33.mp3", "mitja_21.mp3")[0 if i % 7 else i // 7 % 4],
             titol="Tema %d" % i, artista="Artista %d" % (i % 9), genere=GEN[i % 6], energia="+%d" % (1 + i % 5), any=str(1985 + i))
    posa(col, "FISHER - Losing It.mp3", "bo_27.mp3", titol="Losing It", artista="FISHER", genere="Tech House", energia="+4", any="2018")
    posa(col, "Avicii - Levels.mp3", titol="Levels", artista="Avicii", genere="EDM", energia="+5", any="2011")
    posa(col, "Avicii - Levels (2).mp3", titol="Levels", artista="Avicii", genere="EDM", energia="+3", any="2011")
    posa(col, "Dua Lipa - Dont Start Now.mp3", "bo_27.mp3", titol="Dont Start Now", artista="Dua Lipa", genere="Un genere vell", energia="+3", any="2019")
    # 1 Noves: de tot
    posa(nov, "sense cap etiqueta.mp3")
    posa(nov, "U2 - One.mp3", "bo_33.mp3")
    posa(nov, "ACDC - TNT.mp3", titol="TNT", artista="ACDC")
    posa(nov, "Кино - Группа крови.mp3", "bo_33.mp3", titol="Группа крови", artista="Кино")
    posa(nov, "Emoji 🎧 & 'cometes' #1 100% [x] {y}.mp3", titol='Emoji 🎧 "cometes" <b>negreta</b>', artista="Pep & Fills")
    posa(nov, "Tallada - Dolenta.mp3", "tallat_21.mp3", titol="Dolenta", artista="Tallada")
    posa(nov, "Llesta - Per Moure.mp3", titol="Per Moure", artista="Llesta", genere="Tech House", energia="+2", any="2020")
    posa(nov, "trencat.mp3", "trencat.mp3")
    open(os.path.join(nov, "buit.mp3"), "wb").close()
    open(os.path.join(nov, "a mitges.mp3.incomplete"), "wb").close()
    open(os.path.join(nov, "llegeix.txt"), "w").close()
    posa(rem, "REMIX Avicii - Levels (Skrillex Remix).mp3", "bo_33.mp3", titol="Levels (Skrillex Remix)", artista="REMIX Avicii")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for ext, cod in (("m4a", ["-c:a", "aac", "-b:a", "256k"]), ("flac", []), ("wav", [])):
        p = os.path.join(nov, "Format - Prova %s.%s" % (ext, ext))
        subprocess.run([ff, "-v", "error", "-y", "-i", os.path.join(audio, "bo_21.mp3"), "-map", "0:a"] + cod + [p], check=True)
        etiquetes.escriu_camps(p, {"titol": "Prova " + ext, "artista": "Format"})
