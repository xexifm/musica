# Musica

Programa per punxar amb la col·lecció sempre al dia. Segueix el camí de cada
cançó:

1. **Descarregar** — de les teves llistes d'Spotify (o a mà) des de Soulseek, i
   de SoundCloud si l'artista hi deixa la descàrrega oberta. Només **mp3 320
   kbps**, i comprovant la **qualitat real** de cada cançó en baixar-la.
2. **Comprovar** — la qualitat de les que ja tenies (els «fakes» recodificats),
   amb l'espectre dins del programa i la possibilitat de buscar-ne una millor.
3. **Ordenar** — completar les etiquetes (energia, gènere, any...), moure a la
   col·lecció les que ja estan perfectes i deixar-les preparades per al
   **rekordbox**.

És el successor del `! MUSICA.bat`: fa el mateix i més, però amb finestra.
No cal instal·lar res més: el reproductor, l'espectre (el que feia l'Spek) i
l'editor d'etiquetes van dins. El Mp3tag és opcional.

> **Per començar:** descomprimeix el programa en una carpeta fixa (per exemple
> `Documents\Programes\Musica`, **no** dins de la carpeta de música) i fes doble
> clic a **`suport\Instalar.bat`**. Després, obre'l amb l'accés directe o amb
> **`Musica.bat`**.

---

## 1. Les carpetes

Només cal triar **la carpeta de música**. A dins, el programa fa servir:

```
MUSICA\
├─ 1 Noves\                 ← el que es baixa (aquí es revisa)
│   └─ Remixos\
├─ 2 Música\                ← la bona, per punxar (totes juntes)
├─ _alternatives\           ← amagada: les de «tornar-la a buscar», per comparar
└─ rekordbox.xml
```

Les baixades que no passen el control de qualitat s'esborren (al report hi ha
quines i per què). Les que treus tu (duplicats, la teva quan la substitueixes
per una alternativa) van a la **paperera de Windows**: es poden recuperar.

Si venies del `! MUSICA.bat` (MUSICA, _NOU, _MILLORS...) o de l'estructura
d'abans (`2 Per revisar`, `3 Col·lecció`), el programa t'ensenya què mouria per
passar a aquesta i ho fa quan li dius. La memòria del programa (etiquetes
llegides, kHz mesurats) segueix els fitxers. Els fitxers del sistema antic van a
`Antic sistema (es pot esborrar)`.

**rekordbox, si la col·lecció canvia de nom** (`3 Col·lecció` → `2 Música`): el
rekordbox dirà que no troba les cançons. Un sol cop: *File › Display All Missing
Files › Relocate* (o *Auto Relocate*) i tria la carpeta `2 Música`. No es perd
res (cues, beatgrids, llistes).

El programa (aquesta carpeta) no ha d'estar dins de la carpeta de música.

### On es desa cada cosa

**No hi ha cap ruta fixa al codi.** El que és d'aquest ordinador viu a
**`%LOCALAPPDATA%\Musica\`**, fora del programa, i les actualitzacions no ho toquen:

| Fitxer o carpeta | Què és |
|---|---|
| `config.json` | Carpetes, Soulseek, Spotify, llistes marcades i preferides... Les contrasenyes i el permís d'Spotify van **xifrats** (només el teu usuari de Windows els pot llegir). |
| `entorn\` | El Python del programa i les seves llibreries. |
| `eines\sockseek.exe` | El client de Soulseek (es baixa sol). |
| `biblioteca.json` | La memòria de la col·lecció (per no tornar a llegir els fitxers que no han canviat, ni tornar a mesurar els kHz). |
| `reports\` | Un report per feina (els 60 últims). |
| `ignorades.json` | Les cançons que has dit que no et torni a proposar. |
| `sets.json` | Els teus sets (*Punxar › Sets*). |
| `bpm_rekordbox.json` | Els BPM, la tonalitat i les estrelles llegits del rekordbox. |
| `practica.json` | El progrés, el pla i el diari de *Punxar › Practicar*. |

---

## 2. Instal·lar i actualitzar

- **Instal·lar:** doble clic a `suport\Instalar.bat`. Instal·la el Git i el
  Python si cal, connecta la carpeta amb GitHub (perquè «Actualitzar» funcioni),
  prepara les llibreries, crea l'accés directe i l'obre. El primer cop
  t'ofereix **importar el sistema antic** (carpetes, Soulseek, Spotify amb el
  permís ja donat, les llistes i el sockseek).
- **Barra de tasques:** amb el programa obert, clic dret a la seva icona de la
  barra › *Ancora a la barra de tasques* (o clic dret a l'accés directe ›
  *Ancora*). Surt el vinil i s'obre el programa, no el Python. L'accés directe
  i el botó ancorat no apunten a la carpeta del programa sinó a un llançador a
  `%LOCALAPPDATA%\Musica` que el programa refà cada cop que s'obre: si mous
  la carpeta del programa, obre'l un cop amb `Musica.bat` i tot torna a anar.
- **Actualitzar:** en obrir, el programa mira si hi ha una versió nova i et
  pregunta si l'instal·la (es pot treure a Configuració › Programa). També a
  Configuració › Programa › *Buscar actualitzacions*, o doble clic a
  `Actualitzar.bat`. La configuració no es toca.
- **Si el repositori de GitHub és privat:** a cada ordinador cal entrar a GitHub
  un cop. Fes doble clic a `Actualitzar.bat`: el Git et demanarà entrar (s'obre
  el navegador) i ho recordarà. Fins llavors, la comprovació en obrir no trobarà
  res. Qui no tingui accés al repositori no podrà actualitzar.

- **Per passar-lo a un amic:** només cal que es baixi `suport\Instalar.bat`
  (des de GitHub: *Raw* › desar) i hi faci doble clic: es baixa el programa, el
  Git i el Python sols. En obrir-lo, un **assistent pas a pas** li pregunta si
  ja tenia el sistema antic, on vol la música, si té compte de **Soulseek** (si
  no, se'l fa en el moment: n'hi ha prou d'inventar-se un usuari i una
  contrasenya) i si té **Spotify** Premium (crea l'app amb els passos),
  gratuït (algú amb Premium l'afegeix a la seva app, o fa servir llistes per
  enllaç) o no en té (llistes públiques per enllaç i el buscador). Funciona a Windows
  10 i 11.

---

## 3. Les pantalles

El dia a dia són tres clics: **Posa'm al dia** (a Inici) › **Revisar** › **Passar a la
col·lecció**.

**On ets**: a dalt de tot sempre hi ha el nom de la pantalla (p. ex. *Biblioteca › Duplicats*) i,
al menú, la mateixa ressaltada. **Totes les pantalles són al menú**, sense res amagat: les que treballen
amb la col·lecció, a sota de *Biblioteca*. **← Enrere** (o Alt + ←, o el botó del ratolí) et torna on eres.

- **Inici**: què toca fer ara. **Revisar**: les cançons noves, abans de passar-les a la col·lecció.
- **Biblioteca**: tota la teva música. A sota hi ha les eines: **Posada a punt** (ho mira tot
  d'un cop i posa al menú quantes coses ha trobat a cada eina), **Noms**, **Qualitat**, **Duplicats**, **Gènere i
  energia**, **Dades d'Spotify** i **Remixos**.
- **Llistes**: les d'Spotify d'on baixes. A sota, les teves **DJ + gènere**.
- **Punxar**: la guia per a la DDJ-FLX4. A sota: **Sets**, **Triar cançons**, **Mescles**, **Controls** i
  **Practicar** (vegeu el punt 6).
- **Cerca**, **Festa**, **Activitat** (què fa el programa i els reports) i **Configuració**.

**El buscador de dalt** hi és sempre (o Ctrl+F): escrius i surten les cançons que **ja
tens**; amb Intro, a més, la busca a Spotify per **baixar-la**. Vegeu *Buscar cançons*.

Mentre el programa treballa surt una **barra a baix**, amb el progrés i el botó
**Pausar**; si la cliques, t'obre **Activitat**. Només hi pot anar una feina de Soulseek alhora: si en comences
una altra, va a la **cua** i comença sola quan acaba l'anterior. A la pantalla
Activitat, a l'esquerra, hi ha **Ara**, **En cua** i **Anteriors** (es pleguen i
despleguen); a cada feina pots **pausar** (el que ja s'ha fet es queda i el que
falta espera a la cua, en pausa), **reprendre** (si és a la cua, passa davant)
o **eliminar**. A la dreta, en gran, la que tries: el registre i el resultat, en
seccions que es pleguen (Baixades, Per triar, Descartades pel control de
qualitat, Per baixar). A baix de la finestra apareix el **reproductor** quan
escoltes una cançó (espai = play/pausa).

Si tanques la finestra amb una feina en marxa, et pregunta abans. Si una
feina llarga acaba mentre fas una altra cosa, t'avisa amb una notificació.

A Qualitat, Dades d'Spotify, Duplicats i Biblioteca tries les **carpetes** de la
mateixa manera: marques les que vulguis (`2 Música`, `1 Noves`, `Remixos`) i, amb
*Una altra...*, n'afegeixes de l'ordinador. Cada pantalla recorda la seva tria.

Cada eina té a dalt a la dreta un botó ⚙ que porta a la seva part de la
configuració. A totes les llistes hi ha **Marca-les totes / Desmarca-les totes**.

**Revisar** i **Biblioteca** són la mateixa taula: corregeixes el títol, l'artista, l'energia
i el gènere allà mateix. Si marques unes quantes cançons, a dalt els pots posar el gènere,
l'energia o l'any de cop.

Els botons són sempre a la **dreta de cada fila** i en el mateix ordre:
▶ escoltar el teu fitxer (el reproductor té anterior/següent i passa sol a la
següent de la llista) · **Spotify** (el logo verd) · 〰 veure l'**espectre** ·
↻ **tornar-la a buscar** (si és dolenta) · ⤨ buscar-ne **remixos** · 🏷 obrir-la amb Mp3tag,
**només aquella** (si el tens) · 📁 mostrar-la a la carpeta · 🗑 **No m'agrada**. A les
altres pantalles surten només els que hi fan servei.

**Spotify dins del programa**: el botó d'Spotify fa sonar el **tros de 30 s**
d'Spotify al reproductor de baix, per comprovar que és la mateixa cançó que el
teu fitxer. Si a Spotify només en troba una de semblant (un remix, un directe...), t'ho diu
en taronja; si no la troba, clica l'avís i la busques tu a Spotify. *Sencera al meu Spotify*
la fa sonar sencera al teu Spotify obert (PC o mòbil, cal Premium); el primer
cop et demana un permís nou d'Spotify.

**Tornar-la a buscar**: baixa versions de fonts diferents (amb les mateixes
etiquetes) i te les ensenya al costat de la teva amb els kHz. Les escoltes, en
mires l'espectre i, si una és millor, *Substituir la meva*: la nova ocupa el seu
lloc amb el mateix nom i la teva va a la paperera de Windows.

### Inici
**Posa'm al dia** ho fa tot d'un clic: mira les llistes marcades, baixa el que hi
falta, descarta el que no és bo i et prepara les propostes de gènere i energia. En
acabar et porta a *Revisar*, on només has d'escoltar i acceptar. Si ja tens
cançons esperant, el botó gran és *Revisar-les*.

A sota, tres xifres (per baixar, per revisar i a la col·lecció) i, si n'hi ha, el que
es pot **millorar**: cançons de poca qualitat o sense gènere, energia o caràtula. A
**Com és la meva música** hi ha els gràfics d'**energia**,
**gèneres**, **dècades**, **qualitat** i **bitrate** de `2 Música` o de `1 Noves`.
Clica una barra per veure'n les cançons (escoltar-les, Spotify, espectre...).

### 1 · Descarregar
- **Llistes**: totes les teves llistes d'Spotify i «Cançons que m'agraden».
  **Marques les que vols baixar** (*Les que baixo*): *Posa'm al dia* en baixa sempre el que
  hi falta. *Mirar què em falta* et diu, per llista, què tens i
  què no. Pots desmarcar cançons, **ignorar-les** (no te les tornarà a
  proposar) i veure també **les que ja tens** per escoltar-les i comprovar que
  és la mateixa. Si només en tens **una altra versió** (l'original quan la llista
  porta un remix, o al revés), t'ho diu i surt sense marcar: a sota tens **La teva** i **La de la
  llista** per escoltar-les l'una rere l'altra, i *Ja em va bé la meva* si no la vols. Si desmarques una llista, les seves cançons surten del llistat.
- **Buscar cançons** (la caixa de dalt): primer et diu si **ja la tens**, amb els botons
  per escoltar-la; a sota, el que hi ha a Spotify, amb un botó per **baixar-la**. També hi
  pots enganxar un enllaç d'Spotify (cançó, àlbum o llista). A sota de tot hi ha com
  buscar **moltes cançons de cop** (una per línia) i com buscar **directament a
  Soulseek**, triant tu el fitxer. Amb el carretó veus **on la pots aconseguir**: Beatport,
  Traxsource, Bandcamp, Juno, Apple Music, SoundCloud i les de subscripció
  (DJcity, ZIPDJ, VOLUMO). Quines surten es tria a Configuració › Botigues.
- **Remixos**: tries cançons de la col·lecció i de cadascuna et baixa fins a
  **3 remixos diferents** (de tres persones diferents, els que més gent té) per
  triar (vegeu *Per triar*). Si a Soulseek n'hi ha menys de tres, mira les
  descàrregues obertes de SoundCloud. No t'ofereix els que ja tens, siguin a
  `Remixos` o a `2 Música`. El que tries va a `1 Noves\Remixos` com a
  «Artista - Títol (REMIX de qui)», al costat de l'original; els altres s'esborren.
- **Festa**: vegeu el punt 5.

En baixar, **cada cançó passa el control de qualitat** (bitrate, tall de
freqüències i que sigui la versió que demanaves: ni karaoke, ni un altre remix, ni
a mitges). Les que no el passen s'esborren i es busca una altra font (fins a 3
vegades). Si és bona però no dura el mateix que la d'Spotify, t'ho avisa en groc.
Es busquen amb el primer artista i el títol net (sense «Radio Edit»,
«Remastered», «with ...»), que és com surten a Soulseek. Les que no surten es
tornen a buscar amb noms encara més simples; només s'ofereixen fitxers on surt
l'artista (al nom o a les carpetes) o que duren el mateix.

**Descartades pel control de qualitat**: fitxers que s'havien baixat però no
eren bons (tallats, de menys kbps, trencats, una altra versió, duplicats o que no se sap de quina cançó
són). Si era per qualitat, es busca una altra font; i si cap font no hi arriba, les
millors còpies surten a *Per triar* amb l'etiqueta **menys qualitat**, per si la
vols igualment. Més endavant la pots millorar amb *Tornar a buscar*.

**Per triar** (la manera de fer quan el programa no pot estar segur): baixa fins
a **3 opcions diferents** de cada cançó (o de cada remix) i te les ensenya juntes
a dalt de *Revisar*, amb la **durada** (i quant més llarga o curta és), els **kHz**, els
**kbps** i la **mida** de cadascuna. Les escoltes, les compares amb Spotify i en tries una amb *Aquesta*: va al seu lloc amb les etiquetes que toquen
i les altres s'esborren. Si no n'hi ha cap de bona, *Cap d'aquestes*; i si ja en tens
una, *Em quedo la meva*.

### 2 · Comprovar
- **Qualitat**: mesura fins on arriba el so de cada cançó i et marca les
  sospitoses (per sota de 19 kHz). Pots mirar-ne l'espectre, escoltar-les, i
  **tornar-les a buscar** una a una o totes les marcades («Marca les de menys
  de 19 kHz» les marca totes de cop; a Biblioteca també pots tornar a buscar
  les marcades). Funciona com les baixades: cerques cada cop més simples i fins
  a 3 versions, no pitjors que la teva, per triar. La que tries va al lloc de la
  teva amb les teves etiquetes, i la teva va a la paperera de Windows.
  **Si és un remix**, busca *un altre* remix de la mateixa cançó, mai el mateix:
  amb *Aquesta* el canvies (el d'abans va a la paperera i no es torna a baixar) i
  amb *Tots dos* te'ls quedes.

### 3 · Ordenar
- **Revisar**: tot el que has de decidir de les cançons noves, en una sola taula. Les
  primeres files són les que tens **per triar**: amb *Triar entre 3* s'obren les versions
  allà mateix i en tries una. A sota, cada cançó de `1 Noves` amb la qualitat, el **subgènere** i l'**energia**.
  El que et proposo i és clar surt posat; el que és dubtós surt en taronja amb un ✓ per
  acceptar-lo, i el que falta, amb un requadre per omplir.
  **Passar a la col·lecció** ho escriu a les etiquetes i passa les marcades a
  `2 Música` (i al `rekordbox.xml` i a les llistes DJ). Les propostes es preparen
  en acabar cada baixada. Només s'escriuen les cançons que passes i els camps que
  has tocat tu.
  Si una cançó no arriba a la qualitat que demanes, en pots buscar una altra o dir
  **La vull igualment**: també passa.
  Si una cançó **ja la tens** (encara que es digui diferent), t'ho diu just a sota de la
  fila: les escoltes totes dues i et quedes la millor. Si et quedes la nova, va al lloc de la
  que tenies amb les teves etiquetes, i la vella va a la paperera de Windows. I si
  li falta el títol, l'artista, l'any o la caràtula, els acceptes o els escrius
  allà mateix.
- **Posada a punt** (el botó de Biblioteca): mira tota la `2 Música` i et diu què cal
  arreglar: **noms**, **qualitat**, **duplicats**, **gènere i energia** de les que no en
  tenen, i **any i caràtula** que falten. Cada línia t'obre la llista del que ha trobat, i no
  toca res fins que ho acceptes. Pots anar arreglant mentre mira la resta, aturar-ho i
  continuar després. El primer cop triga; després ja se'n recorda.
- **Biblioteca** (abans *Moure*): totes les cançons, de `2 Música` i, si les marques, de
  `1 Noves`, en una taula on pots **editar** títol, artista, energia (+1 a +5,
  camp Àlbum), gènere i any, una a una o a totes les marcades de cop, i buscar
  per text. Les de `1 Noves` que tenen tot el que cal (es tria a la
  configuració, i que la qualitat sigui bona) surten com a **llestes**, i amb un
  clic van a `2 Música` i s'actualitza el `rekordbox.xml`.
- **Els noms**: les cançons es diuen `Artista - Títol` i els remixos
  `Artista - Títol (REMIX de qui)`, igual al fitxer i a l'etiqueta: sense
  «Remastered», «Radio Edit», «Extended Mix», BPM, webs ni convidats que ja són a
  l'artista. Es conserva el que canvia la cançó (en directe, acústica...). Les que
  ja tens s'arreglen a la **Posada a punt**, a Biblioteca. A `2 Música`, si no
  dius el contrari, només es canvia l'etiqueta: si canviessis el nom del fitxer, el
  rekordbox no el trobaria i l'hauries de tornar a localitzar. Després, al
  rekordbox, fes *Reload Tag*. Es pot desfer des de Dades d'Spotify.
  Les **versions llargues** porten «Extended» al comentari: al rekordbox les veus a la
  columna *Comments* i, a Biblioteca, les trobes buscant `extended`.
- **No m'agrada** (la paperera de cada fila, a Biblioteca i a Revisar, o el
  botó per a les marcades): el fitxer va a la paperera de Windows i la cançó no es torna
  a baixar, encara que segueixi a les teves llistes d'Spotify. També surt de les llistes
  DJ. Si l'esborres amb l'explorador, en canvi, es tornarà a baixar. Per recuperar-la:
  Configuració › Ignorades.
- **Si treus una cançó d'Spotify** (d'una llista que baixes o d'una «DJ + gènere»), el programa
  t'avisa a *Inici* i a *Llistes*, i tries: **Eliminar-les del PC** o **Me les quedo**. No
  esborra mai res sol. Passar-la d'una llista marcada a una altra no compta com a treure-la. Es
  mira cada cop que fas *Posa'm al dia* o *Mirar què em falta*.
- **Gènere i energia** (la llista de gèneres és a *Llistes › Les meves «DJ + gènere»*; les
  propostes, a la *Posada a punt*): primer et proposa **la teva llista de gèneres** (uns 10,
  tan diferents entre ells com es pugui, escoltant la teva música i mirant què
  diu internet dels teus artistes). Cada gènere té **1 a 3 subgèneres**: per
  exemple *House* = *Tech House*, *Deep House* i *House*. El **gènere** és la
  llista (al rekordbox *House*, a Spotify *DJ House*) i el **subgènere** és el
  que va a l'**etiqueta Gènere** de la cançó. El nom del subgènere porta el del
  gènere (Tech **House**, Reggaeton **Llatí**): així una
  llista intel·ligent del rekordbox «Gènere conté House» les recull totes (si en
  poses un que no, l'editor t'avisa). Si una cançó no encaixa en cap subgènere,
  l'etiqueta és el gènere sol. La llista la reanomenes, ajuntes o treus i la
  deses. Després, per a cada cançó, et proposa el **subgènere** i l'**energia**
  (+2 a +5, aprenent de les teves cançons que ja en tenen: com sonen; el +1 és per a les de
  tancar el set i el poses tu: ni se n'aprèn ni es proposa). El programa es
  posa a prova amb les teves cançons i et diu **quantes n'encerta**.
  Escolta-les (▶, Spotify, espectre) i aplica les que vulguis. El que desmarques
  o descartes no te'l torna a proposar, i el que apliques li serveix per encertar
  més la propera vegada. A *Llistes* veus **quantes en tens de classificades**
  i el botó **Classificar les que falten**. Si canvies el nom d'un gènere, et pregunta
  si el vol canviar també a les cançons que ja el portaven.
  **D'on treu el gènere**: 1) **com sona**: escolta cada cançó amb el model
  Discogs-EffNet d'Essentia (es baixa un cop, 18 MB, i va sense internet) i el
  tradueix als estils de DJ; 2) **l'artista**: el gènere dels seus discos a Deezer i,
  si en tens clau, a Discogs (un **token gratis**, a Configuració › D'on surt el gènere) o
  Last.fm; 3) d'on vas baixar el fitxer (moltes carpetes de Soulseek porten el gènere). Es
  multipliquen: només surt una nota alta si estan d'acord. A més hi compten **les teves
  cançons que sonen igual** (una quarta part) i **el gènere que has posat a l'artista**.
  El **català** es reconeix pels títols dels discos, perquè és una llengua i no un so.
  Provat amb 3.788 fragments d'artistes que el model no havia sentit mai (14 gèneres):
  encerta el 81%, i 9 de cada 10 quan la nota passa de 7,5.
  *El model és del Music Technology Group (Universitat Pompeu Fabra), llicència
  CC BY-NC-SA 4.0: només per a ús no comercial. Alonso-Jiménez, Serra i Bogdanov,
  «Music Representation Learning Based on Editorial Metadata from Discogs», ISMIR 2022.*
- **Puntuació de 0 a 10** (la mateixa a Gènere i energia i a Dades d'Spotify):
  com de segur n'està el programa. Per sota del **mínim** (7.5, es canvia a la
  mateixa pantalla) la proposta surt desmarcada, i pots amagar-les. A *Què vol
  dir la puntuació?* hi ha l'explicació. A Gènere i energia,
  10 = totes les pistes diuen el mateix, 7.5 = gairebé segur, 5 = dubte; a Dades
  d'Spotify és com s'assembla el que ha trobat a la teva cançó (10 = la mateixa
  gravació segur; 7-9 = la mateixa cançó amb algun detall diferent; 5-7 =
  escolta-la).
- **Llistes «DJ + gènere»** (a la mateixa pantalla): una llista per gènere
  (*DJ House*, *DJ Català*...) amb **les cançons de `2 Música`**, pel gènere de
  l'**etiqueta**. A Spotify i al `rekordbox.xml` (carpeta *Llistes DJ*, amb el
  nom del gènere sol) hi ha **exactament les mateixes cançons**. Per canviar una
  cançó de llista, tria'n una altra: se li posa aquest gènere a l'etiqueta. Les
  noves hi entren quan les mous a `2 Música`, i llavors **les llistes d'Spotify es
  posen al dia soles** (no cal tornar a clicar). La primera vegada, **Fer les
  llistes a Spotify** crea llistes **noves** (privades; les velles les esborres tu
  quan vulguis). Si a Spotify poses **a mà** una cançó en una llista DJ, la
  propera vegada la llegeix: si ja la tens a `2 Música` i és d'un altre gènere, la
  passa a la llista bona (t'ho diu); si encara no l'has baixada, hi surt com a
  «esperant que arribi». Si Spotify no deixa fer més cerques, et diu fins a quina
  hora i, amb el programa obert, busca soles les que faltaven. El programa recorda **quina cançó d'Spotify és cada
  fitxer** (la que vas baixar, encara que després li canviïs el títol): així a la
  llista hi va la mateixa i no una altra versió. Si a Spotify només
  hi ha una cançó que **s'hi assembla** (un directe, un remix, un títol una mica
  diferent) surt a **Per confirmar**: escolta-la i clica *És aquesta* o *No*. Les
  que no hi són només van al rekordbox. Si Spotify talla per massa consultes, surten
  com a **Sense buscar**: torna a clicar *Preparar les llistes* més tard. La primera vegada Spotify et demana un
  permís nou (modificar llistes).
- **Dades d'Spotify** (abans *Etiquetes*): busca cada cançó a Spotify (o iTunes
  i MusicBrainz) i et proposa any, caràtula (les dues de costat), títol/artista i
  treure brossa, cada canvi amb la seva **puntuació**; tu tries quins
  s'apliquen. El que desmarques (o descartes amb la ✕) **no te'l torna a
  proposar**. L'**any** és el de la cançó, no el d'una reedició: només te'l
  proposa si no en tens o si és més antic que el teu. El que ja ha preguntat ho
  recorda dos mesos; si una font no contesta, t'ho diu. *Desfer l'últim* torna
  enrere cada *Aplicar* (fins als 5 últims), també la caràtula i el nom del
  fitxer, sense tocar el gènere ni l'energia.
- **Duplicats**: escolta les cançons i en compara els noms per trobar les repetides, encara que
  es diguin diferent («Asi Me Gusta» i «Así Me Gusta A Mi»). Les **segures** surten marcades i et
  proposa quedar-te la de més qualitat; les altres van a la paperera de Windows. Les dubtoses (una
  dura més, o es diuen igual però no sonen igual) surten a **Per mirar**, desmarcades i amb el motiu.
  Si no ho són, clica *No és un duplicat* i no tornaran a sortir. Un remix no és un duplicat de
  l'original. El gènere i l'energia de la que treus passen a la que es queda, si no en tenia. El
  primer cop triga uns minuts; després ja les recorda.

### Segon pla
Quan tanques la finestra, el programa **continua en segon pla**: les baixades
segueixen, i també la baixada programada i el mode festa. Queda una icona del
vinil a la safata, al costat del rellotge (si no la veus, mira a la fletxeta
^). Clica-la per tornar a obrir la finestra; amb el clic dret hi ha **Sortir
del tot**. A **Configuració › Programa** ho pots desactivar, i també fer que
s'obri sol (només amb la icona) quan engegues Windows.

### Reports i Configuració
Cada feina deixa un report: són a **Activitat**, amb un cercador (també busca
dins dels reports). Amb **Seleccionar** pots marcar-ne uns quants i **Desar
.zip**: queden en un sol fitxer a Baixades (amb el registre d'errors), a punt
per enviar-los a Claude. A **Configuració** hi ha a la vista el que fa falta per
començar: la carpeta, Soulseek, Spotify (amb els passos per crear l'app), la qualitat
mínima, la baixada de cada dia, el rekordbox i les actualitzacions. La resta (com es baixa,
biblioteca, gènere, festa, botigues, ignorades, **Diagnòstic**...) és a sota, a *Opcions
avançades*, per temes. Tot es desa sol en canviar-ho.

---

## 4. rekordbox

L'anàlisi (BPM, tonalitat, forma d'ona) només la pot fer el rekordbox. El que
fa el programa és deixar-li un **`rekordbox.xml`** amb tota la col·lecció i
llistes fetes **per gènere** (amb la teva llista de gèneres, la carpeta *Llistes
DJ*: una llista per gènere, *House*, amb tots els seus subgèneres), **per
energia** i **per llista d'Spotify**, i
l'actualitza cada cop que mous cançons. Un sol cop, al rekordbox:

1. *Preferències › Visualització › Disposició*: marca **rekordbox xml**.
2. *Preferències › Avançat › Base de dades › rekordbox xml › Biblioteca
   importada*: tria el `rekordbox.xml` de la carpeta de música.
3. *Preferències › Anàlisi*: activa l'anàlisi automàtica en importar.

Després, a l'arbre, **rekordbox xml › Musica**: clic dret › *Importar*. Les
noves s'analitzen soles i ja les trobes analitzades quan les busques en una
sessió. (Els noms dels menús poden variar una mica segons la versió.)

---

## 5. Festa

Per a les sessions: una llista d'Spotify **compartida** on la gent afegeix
cançons durant la festa, i el programa les baixa soles i les deixa preparades al
rekordbox.

1. **Abans**: a Spotify fes una llista **teva** i activa *Convida
   col·laboradors*. Passa l'enllaç (o el codi QR) a la gent; necessiten compte
   d'Spotify. Al rekordbox, crea un cop una **llista intel·ligent** amb la regla
   *Gènere és «Automatic»* i activa l'anàlisi automàtica en importar.
2. **Durant**: a *Festa*, tria la llista i *Començar la festa*. Cada 30
   segons mira si hi ha cançons noves (també mentre en baixa d'altres):
   - les que ja tens no es baixen, però surten a la llista de la festa;
   - les altres es busquen a Soulseek (prefereix 320 kbps, accepta des de 192,
     **sense** mirar els kHz: a la festa mana la rapidesa; però sí que sigui la
     cançó demanada i no un karaoke, un directe o un altre remix) i es desen a
     `2 Música\Festa\<data>` amb títol, artista, any, caràtula i el gènere
     **«Automatic»**. Se'n baixen fins a 10 alhora i cada una triga d'1 a 5
     minuts; les que no surten es tornen a buscar de seguida amb un nom més simple
     i, si cal, al cap de 5 minuts. Amb els botons de la fila les pots tornar a
     buscar o treure. Si algú treu una cançó de la llista abans que es baixi, ja
     no es baixa.
   - quan n'arriba una, t'avisa (també amb una notificació de Windows si no
     estàs mirant el programa).
3. Al rekordbox: **rekordbox xml › Musica › Festes › Festa <data>** › clic
   dret › **Importar**. S'analitzen soles i surten a la llista intel·ligent.
   El rekordbox no rellegeix el XML sol: fes-ho quan vegis que n'han arribat.
4. **Després**: *Aturar la festa*. A la mateixa pantalla, a **Quines et quedes?**,
   surten les cançons que encara són a les carpetes de les festes. Marca les que
   vulguis i clica **Passar a la col·lecció**:
   - les que tenen prou qualitat (320 kbps i el mínim de kHz) van a `1 Noves`, i
     d'allà segueixen el camí de sempre (*Revisar*);
   - de les altres, en busca una de bona. Quan la té, la de la festa va a la
     paperera; si no en troba cap, es queda on és i hi pots tornar més tard.

   Al rekordbox, les que has passat sortiran com a fitxers que falten a la llista
   de la festa: les en pots treure. La resta de cançons, les pots esborrar amb la
   carpeta.

Mentre la festa està en marxa, la resta de baixades esperen (Soulseek només
deixa una connexió per usuari) i el programa ha d'estar obert. Si en comences una
mentre hi ha una altra baixada, la pantalla et deixa **pausar-la i començar la
festa**. Si tanques el programa, la pots *Continuar* durant 12 hores, encara que
hagi passat la mitjanit.

---

## 6. Punxar

### Sets
1. Tria la **forma** (són a *Triar cançons*, amb el dibuix), la **durada**, quants minuts sona cada
   tema i, si vols, els **gèneres**. Clica **Fer el set**. Les cançons són les de `2 Música`,
   sense les de les festes.
2. Retoca'l amb els botons de cada fila: **escoltar**, **canviar-la** (surten les que hi queden millor, i un
   buscador), **fixar-la** (es queda encara que en facis un altre), **amunt**, **avall** i **treure-la**.
   *Desfer* torna enrere. Les de **+1** només van al final: són les de tancar.
3. Entre tema i tema surt **la mescla que toca** i per què. Clica-la per veure com es fa.
4. Posa-li nom i **Desar el set**.

**Per tenir-lo al rekordbox:** *rekordbox xml* › la fletxa rodona › *Musica › Sets* › clic dret a la llista ›
*Importar*. Si després el canvies, l'has de **tornar a importar**. L'altra manera és *Desar com a .m3u8* i, al
rekordbox, *File › Import › Import Playlist*.

Si el programa canvia el nom d'un fitxer, el set el segueix. Si l'has eliminat, surt ratllat en
vermell perquè en triïs un altre.

**Els BPM i la tonalitat** només els sap el rekordbox. Sense, el set es fa amb l'energia i el
gènere. Perquè els tingui en compte:
1. Al rekordbox: *File › Export Collection in xml format*. Desa'l com a `bpm.xml` (no a sobre de
   `rekordbox.xml`, que és el que escriu el programa).
2. A *Sets*: **Llegir els BPM del rekordbox** i tria'l. Diu quantes cançons ha trobat i quantes no.

No escriu res a les teves cançons. Torna-ho a fer quan tinguis música nova analitzada. Si al rekordbox poses
4 o 5 estrelles a les que coneix tothom, la forma *Dues conegudes, una nova* les farà servir.

### Triar cançons, Mescles i Controls
- **Triar cançons**: deu formes de fer un set, cada una amb el seu dibuix i un botó per **fer-ne un amb la
  teva música**. A sota, què preguntar-te abans de posar cada tema i si **dos temes lliguen**.
- **Mescles**: quinze, de fàcil a difícil. *Veure-la* mou els comandaments, *Amb so* la fa sonar i
  *Prova l'error* ensenya què passa si et deixes un pas. Pots clicar la línia de temps o un pas per anar-hi.
- **Controls**: clica qualsevol part del dibuix de la FLX4. A sota, què fer amb cada tema nou i què fer quan
  alguna cosa va malament.

### Practicar
A dalt, què **et toca practicar**. A sota apuntes el dia, els minuts, què i com ha anat; dius com
portes cada mescla i marques les tasques del pla de quatre setmanes.

---

## 7. Baixada programada
A Configuració › Baixada programada: hora i dies. Una tasca del Programador de
tasques de Windows mira què falta de les llistes marcades (menys les
ignorades), ho baixa a `1 Noves` i t'avisa amb una notificació. És el mateix que
*Posa'm al dia*; si obres el programa mentre baixa, veuràs la baixada en marxa.

Soulseek només deixa una connexió per usuari: si tens obert un altre programa de
Soulseek amb el mateix usuari, un dels dos queda fora.

**Si diu «Soulseek no em deixa entrar»:** sol ser un bloqueig temporal per haver-hi
entrat massa cops seguits. El programa espera (fins a unes 2 hores i mitja) i ho torna a
provar sol. Si dura més, prova-ho amb la connexió del mòbil o amb una
VPN: si així hi entra, el bloqueig és a la connexió de casa. Configuració › Diagnòstic diu si s'arriba al
servidor i si ha quedat algun `sockseek.exe` obert.

---

## 8. Quan alguna cosa no va

| Què veus | Què passa |
|---|---|
| Error en preparar el programa | Sense Internet, o un Python molt nou. Instal·la el 3.12 (`winget install -e --id Python.Python.3.12`), esborra `%LOCALAPPDATA%\Musica\entorn` i torna a obrir `Musica.bat`. |
| La finestra surt en blanc | Falta el WebView2 de Microsoft (ve amb el Windows 10/11 actualitzat). |
| A la barra surt el Python, o una icona en blanc que no obre res | Clic dret › Desancora. Obre el programa amb `Musica.bat` (un cop n'hi ha prou) i torna'l a ancorar. |
| He mogut la carpeta del programa | Obre'l un cop amb `Musica.bat` de la carpeta nova: l'accés directe i el botó ancorat s'actualitzen sols. |
| El programa no s'obre i no diu res | Mira `%LOCALAPPDATA%\Musica\errors.log`. |
| INVALID_CLIENT / redirect_uri_mismatch | El Client ID d'Spotify, o la Redirect URI de l'app (ha de ser la de Configuració). |
| 403 en una llista | No és teva: es llegeix la pàgina pública (100 cançons com a molt). |
| No baixa res | Usuari o contrasenya de Soulseek, o un altre programa connectat amb el mateix usuari. Mira el report. |
| Baixa poquíssimes cançons | El filtre de 320 kbps és estricte. Prova-ho al vespre o el cap de setmana. |

Si no és res d'això: **Configuració › Programa › Diagnòstic**, i el report de
la feina (Reports).
