# Musica — Spotify + Soulseek

Programa per tenir al dia la col·lecció de música: llegeix les teves llistes
d'Spotify, et diu què et falta, ho baixa de Soulseek (i de SoundCloud, si hi
ha descàrrega oberta) en **mp3 320 kbps comprovant la qualitat real**, i ho
deixa a `_NOU` ben etiquetat. A més: remixos, qualitat, etiquetes, duplicats,
un tauler de la col·lecció i baixada programada.

És el successor del `! MUSICA.bat`: fa el mateix i més, però amb finestra.

> **Per començar:** doble clic a **`Musica.bat`**. El primer cop prepara el
> Python sol i t'ofereix importar la configuració del `! MUSICA.bat` antic.

---

## 1. Què hi ha a la carpeta

```
musica/
├── Musica.bat            ← DOBLE CLIC: el programa
├── Actualitzar.bat       ← DOBLE CLIC: baixa l'última versió de GitHub
├── LLEGEIX-ME.md         ← això
├── app/                  ← el programa (Python + la finestra en HTML)
│   ├── main.py
│   ├── api.py            ← el pont entre la finestra i el programa
│   ├── nucli/            ← tota la lògica (Spotify, Soulseek, etiquetes...)
│   └── web/              ← la finestra
├── suport/
│   ├── Instalar.bat           ← per a un ordinador nou
│   ├── Crear-acces-directe.bat← l'accés directe per ancorar-lo a la barra
│   ├── Preparar.bat           ← prepara el Python (el criden els altres)
│   ├── requirements.txt
│   └── musica.ico
└── proves/               ← proves automàtiques (no cal tocar-les)
```

**No hi ha cap ruta fixa al codi.** Tot el que és d'aquest ordinador viu a
**`%LOCALAPPDATA%\Musica\`**, fora del programa, i les actualitzacions no ho
toquen:

| Fitxer o carpeta | Què és |
|---|---|
| `config.json` | Carpetes, usuari de Soulseek, Spotify, llistes marcades... Les contrasenyes i el permís d'Spotify van **xifrats** (només el teu usuari de Windows els pot llegir). |
| `entorn\` | El Python del programa i les seves llibreries. |
| `eines\sockseek.exe` | El client de Soulseek (es baixa amb un clic). |
| `biblioteca.json` | La memòria de la col·lecció (per no tornar a llegir els fitxers que no han canviat, ni tornar a mesurar els kHz). |
| `reports\` | Un report per feina (els 60 últims). |
| `ignorades.json` | Les cançons que has dit que no et torni a proposar. |
| `backup_etiquetes.json` | Per desfer l'últim etiquetatge. |

La carpeta del programa la pots posar on vulguis. Si la mous, torna a crear
l'accés directe.

---

## 2. Instal·lar-lo

**En aquest ordinador (ja tens la carpeta):** doble clic a `Musica.bat`.
El primer cop:

1. Busca el Python (si no n'hi ha, l'instal·la amb winget) i prepara l'entorn
   a `%LOCALAPPDATA%\Musica\entorn`. Un parell de minuts.
2. S'obre la finestra i et pregunta si vols **importar el sistema antic**:
   tria la carpeta on hi havia el `! MUSICA.bat` (normalment la troba sola) i
   s'emporta les carpetes, l'usuari i la contrasenya de Soulseek, les
   credencials i el **permís d'Spotify** (no caldrà tornar a fer login), les
   7 llistes i el `sockseek.exe`.

**En un ordinador nou:** doble clic a `suport\Instalar.bat` (també funciona si
només tens aquest fitxer). Instal·la el Git si cal, baixa el programa,
prepara el Python, crea l'accés directe i l'obre.

### Tenir-lo a la barra de tasques

Windows no deixa ancorar un `.bat`. A **Configuració › Programa › Crear l'accés
directe** (o doble clic a `suport\Crear-acces-directe.bat`) se'n crea un a
l'escriptori i al menú Inici, amb la icona del vinil. Després: **clic dret
damunt de l'accés directe › Ancora a la barra de tasques** (al Windows 11,
primer «Mostra més opcions»).

L'accés directe i la finestra comparteixen identitat: un cop ancorat, la
finestra oberta i la icona ancorada són el **mateix botó**. Si el tornes a
obrir amb el programa ja obert, et porta a la finestra que hi ha.

### Actualitzar

**Configuració › Programa › Buscar actualitzacions › Actualitzar ara**, o doble
clic a `Actualitzar.bat`. Tanca el programa, baixa l'última versió, reinstal·la
les llibreries si han canviat i el torna a obrir. La configuració no es toca.

---

## 3. Les pantalles

### Inici — el tauler
- Cançons a MUSICA i a _NOU, quantes en falten per etiquetar, quantes tenen
  la qualitat dubtosa i quantes llistes tens completes.
- **Energia** (el camp Àlbum, +0 a +4) en forma d'equalitzador, **gèneres** i
  **dècades**.
- **Per etiquetar a _NOU**: les que no tenen energia o gènere, amb el botó
  **Obrir a Mp3tag** (obre _NOU directament).
- **Llestes per moure a MUSICA**: les que ja tenen energia i gènere, i un botó
  per moure-les totes d'un cop.
- Últimes baixades, amb el tall de freqüències de cadascuna.

### Llistes
Totes les teves llistes d'Spotify (les teves i les que segueixes) i
**«Cançons que m'agraden»**, amb portada. Marques les que vols (es recorda) i
**Mirar què em falta**: per a cada llista veus quantes en tens i les que
falten, amb caràtula. Pots desmarcar-ne o **Ignorar** (no te la tornarà a
proposar mai; es recupera a Configuració). Després, **Baixar les triades**.

També pots **afegir una llista per enllaç** (per a llistes que no són a la teva
biblioteca).

> Des del febrer del 2026 Spotify no deixa llegir per l'API les cançons de les
> llistes que **no són teves**. Per a aquestes, el programa llegeix la pàgina
> pública, que en dona com a molt **100**. Si una llista és més llarga, fes-ne
> una còpia teva a Spotify.

### Cerca a mà
- **A Spotify**: una línia per cançó (`Artista - Títol`) o enllaços de cançó,
  àlbum o llista. Tries el resultat exacte i les baixes etiquetades amb les
  dades d'Spotify.
- **Directament a Soulseek**: veus tots els fitxers (usuari, kbps, mida,
  durada, velocitat, si té cua) i tries quin baixar. El botó **Soulseek** d'un
  resultat d'Spotify el busca aquí i l'etiqueta amb les dades d'Spotify. Ideal
  per a les «No trobades».

### Activitat
El que està fent el programa (registre en directe) i el resultat: baixades,
no trobades (amb **Buscar a mà**), descàrregues gratuïtes de SoundCloud que
s'han de fer a mà, i rebutjades. A baix de tot hi ha sempre el «reproductor»
amb el progrés i el botó **Aturar**.

### Remixos
Tria cançons de la col·lecció (filtra per text, gènere i energia; amaga les
que ja tenen remix) i en busca un a Soulseek; si no n'hi ha, a SoundCloud.
Van a `REMIXOS` amb **REMIX** davant de l'artista.

### Qualitat
Un mp3 pot dir «320 kbps» i venir d'un 128 recodificat: llavors l'espectre
queda tallat a 15-17 kHz. Mesura on talla cada cançó (a partir d'un minut del
centre), et marca les sospitoses (per sota de 19 kHz) i en pots **buscar
versions millors**: van a `_MILLORS` amb el mateix nom i etiquetes, i amb
**Substituir** la nova es posa al lloc de la teva (la teva va a `_rebutjats`).
Les cançons ja mesurades no es tornen a mesurar.

### Etiquetes
Tries la carpeta i què vols repassar (títol i artista —només a _NOU—, any,
caràtula, treure brossa). Et proposa els canvis, **amb les dues caràtules de
costat**, i tu marques quins s'apliquen. **Àlbum (energia), gènere, BPM i
tonalitat no es toquen mai.** Hi ha **Desfer l'últim**.

### Duplicats
Agrupa les còpies de la mateixa cançó (un remix *no* és un duplicat de
l'original) i proposa quedar-se la de més qualitat (tall d'espectre, després
bitrate, després mida). Tu tries; les altres van a `_rebutjats`.

### Safata Mp3tag
Les cançons que envies des de Mp3tag arriben aquí (vegeu el punt 4).

### Reports i Configuració
Cada feina deixa un report amb el resum, què no s'ha trobat i per què, i el
registre sencer. A Configuració hi ha totes les carpetes, Soulseek, Spotify
(amb els passos per crear l'app), qualitat, etiquetes, programes, la baixada
programada, les ignorades i el **Diagnòstic** (prova-ho tot d'un cop).

---

## 4. Els altres programes

### Soulseek, Nicotine+ i sockseek
**Soulseek és la xarxa**; el **Nicotine+** i el **sockseek** són dos programes
per connectar-s'hi, com l'Outlook i el Thunderbird per al correu. El Nicotine+
és per buscar i baixar a mà amb finestra; el sockseek és el que fa servir
aquest programa per baixar sol.

Amb el **mateix usuari** només n'hi pot haver un de connectat. Per això, abans
de baixar, si el Nicotine+ és obert el programa et pregunta si el tanca (i el
torna a obrir quan acaba). A Configuració › Soulseek pots dir que ho faci sense
preguntar, o que no el tanqui mai. Si vols tenir-los tots dos oberts alhora,
fes-te un segon usuari de Soulseek i posa'l aquí.

### Spek
A cada cançó hi ha el botó de l'**ona** (〰): l'obre amb l'Spek per veure
l'espectre. A Qualitat pots obrir les marcades de cop (4 com a molt).

### Mp3tag
- El botó de l'**etiqueta** obre la cançó amb Mp3tag, i al tauler **Obrir a
  Mp3tag** obre tot _NOU.
- **De Mp3tag cap al programa**: a Mp3tag, *Eines › Opcions › Eines*, crea les
  eines que surten a la **Safata** (nom, ruta i paràmetre, es copien amb un
  clic) i marca «Per a tots els fitxers seleccionats». Després, clic dret a
  les cançons › *Eines* › «Musica: comprovar qualitat / buscar millor versió /
  buscar remix / enviar a la safata». Si el programa és tancat, s'obre sol.

El programa busca sol el Mp3tag, l'Spek i el Nicotine+ a les carpetes
habituals; si no els troba, posa'n la ruta a Configuració › Programes.

---

## 5. Baixada programada
A Configuració › Baixada programada: hora i dies. El programa crea una tasca
al Programador de tasques de Windows que, a l'hora triada, mira què falta de
les llistes marcades (menys les ignorades), ho baixa a `_NOU` i t'avisa amb una
notificació. Si el programa és obert en aquell moment, ho fa la finestra. Pot
tancar el Nicotine+ i tornar-lo a obrir.

---

## 6. Com funciona per dins (el mateix de sempre)

- **Què tens**: llegeix les etiquetes (artista i títol) de MUSICA i _NOU, i les
  normalitza (sense accents, sense parèntesis, sense *feat.*, *Original Mix*,
  *Radio Edit*, BPM ni articles) i comprova que coincideixi algun artista.
- **Baixar**: Soulseek amb sockseek, **només mp3 320 kbps**. Cada cançó es
  comprova (bitrate i tall de freqüències), s'identifica, s'etiqueta i va a
  _NOU tan bon punt acaba. Les tallades es rebutgen i es prova una altra font
  (fins a 3). Les que no surten, es busquen a SoundCloud (només descàrregues
  obertes de l'artista, mai l'streaming).
- **Etiquetes noves**: títol, artistes, any i caràtula (Spotify; si no,
  iTunes, MusicBrainz i Cover Art Archive). **Àlbum i gènere en blanc**, a
  posta: són teus. El fitxer es diu `Artista - Títol.mp3`.
- **La contrasenya de Soulseek** no es desa mai en clar al costat del
  sockseek: per a cada baixada s'escriu un fitxer temporal que s'esborra en
  acabar.

---

## 7. Quan alguna cosa no va

| Què veus | Què passa |
|---|---|
| Error en preparar el programa | Sense Internet, o un Python molt nou. Instal·la el 3.12 (`winget install -e --id Python.Python.3.12`), esborra `%LOCALAPPDATA%\Musica\entorn` i torna a obrir `Musica.bat`. |
| La finestra surt en blanc | Falta el WebView2 de Microsoft (ve amb el Windows 10/11 actualitzat). Instal·la «Microsoft Edge WebView2 Runtime». |
| INVALID_CLIENT | El Client ID d'Spotify no és correcte. |
| redirect_uri_mismatch | A l'app d'Spotify la Redirect URI ha de ser exactament la de Configuració (`http://127.0.0.1:48721/callback`). |
| 403 en una llista | No és teva: es llegeix la pàgina pública (100 cançons com a molt). |
| No puc obrir el port 48721 | Una altra finestra esperant el login d'Spotify. Tanca-la i torna-hi. |
| No baixa absolutament res | Contrasenya de Soulseek incorrecta, o el Nicotine+ obert amb el mateix usuari. Mira el final del report. |
| Baixa poquíssimes cançons | El filtre de 320 kbps és estricte. Prova-ho al vespre o el cap de setmana. |

Si no és res d'això: **Configuració › Programa › Diagnòstic**, i el report de
la feina (Reports), que guarda tot el que ha passat.
