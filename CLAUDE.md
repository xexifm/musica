# Notes per a Claude (mantenir entre sessions)

Programa d'escriptori (Windows) per baixar musica: Spotify -> Soulseek
(sockseek.exe) / SoundCloud -> etiquetes ID3. Python + pywebview (finestra
HTML). Ve del sistema antic `! MUSICA.bat` + `_sistema\musica.py`, que l'usuari
fa servir des de fa temps: la logica de comparar, filtrar per kHz, etiquetar i
duplicats ve d'alla i ja estava afinada amb la col.leccio real. **No la
"millorem" sense motiu.**

## Com provar-ho

```bash
python3 -m pytest -q proves                     # nucli + circuit de baixada (sockseek fals)
NODE_PATH=$(npm root -g) node proves/ui/captures.js /tmp/cap   # captures de cada pantalla
```

- `proves/fals_sockseek.py` fa de sockseek: llegeix el CSV i "baixa" copiant un
  mp3 bo o un de tallat (els titols amb `fake`). Aixi es prova el filtre de kHz,
  el reintent i l'etiquetatge sense Soulseek.
- `proves/ui/mock_api.js` simula `window.pywebview.api` per veure la finestra en
  un Chromium normal. Si afegeixes un metode a `api.py` que la finestra crida
  en obrir una pantalla, afegeix-lo tambe al mock.
- `python3 proves/ui/fes_demo.py sortida.html` fa una DEMO de la finestra en un
  sol .html amb les dades del mock (per ensenyar-la o passar-la a Claude Design).
- `proves/simulador/`: EL PROGRAMA DE DEBO amb internet i Soulseek falsos (`mon.py` contesta com Spotify, iTunes,
  Deezer...; `sockseek.py` fa de sockseek; `biblioteca_sim.py` = una biblioteca plena de fitxers estranys).
  `python3 proves/simulador/recorregut.py CARPETA` fa el cami sencer; `servidor.py CARPETA [port] [--buit] [--ple]`
  l'obre en un navegador amb el nucli real. `net.falles` = [[tros d'URL, 429|500|"tall"|"brossa"..., vegades]] per fer
  fallar el que vulguis. Fes-lo servir abans de dir que una cosa va be.
- `MUSICA_DADES` canvia la carpeta de dades (les proves la posen a un temporal).

## Arquitectura

| Fitxer | Que fa |
|---|---|
| `app/main.py` | Entrada. Instancia unica (port 47821), `--auto`, `--crea-acces`, AppUserModelID. |
| `app/api.py` | Metodes que crida la finestra. Taula `FEINES`: tipus -> (titol, funcio, exclusiva). |
| `app/nucli/feines.py` | Feines en segon pla (registre, progres, aturar) i reports. Nomes UNA exclusiva alhora. |
| `app/nucli/accions.py` | Porta d'entrada (nomes reexporta). Cada tasca te el seu modul: `comu` (utilitats), `llistes`, `baixar` (+ resultat a ma, baixada programada), `remixos`, `qualitat`, `etiquetar`, `duplicats`, `cerca`, `diagnostic`, `festa`. Les que eren "s/n per consola" son PROPOSAR -> finestra -> APLICAR. |
| `app/nucli/festa.py` | Mode festa (regla 59): bucle que mira una llista compartida, baixa les peticions (>=192, sense kHz) a `2 Musica\Festa\<data>` amb genere "Automatic", estat a `festa.json`. |
| `app/nucli/config.py` | `%LOCALAPPDATA%\Musica\config.json` (versio 3: `carpetes.base` + derivades). Secrets DPAPI. Migracions v1 i v2 i importacio del sistema antic. |
| `app/nucli/noms.py` | Amb quin nom es desa una canco (`on_va`) i arreglar els de les que ja tens (`pendents`, `aplica`): regla 64. |
| `app/nucli/organitza.py` | Reorganitzar carpetes (pla -> aplicar), Biblioteca (`per_moure`: 1 Noves + 2 Musica, editor d'etiquetes, MOURE a la col.leccio), `rekordbox.xml`. |
| `app/nucli/reproductor.py` | Servidor local (127.0.0.1, port aleatori, Range) que passa l'audio a l'`<audio>` de la finestra. Nomes fitxers registrats. |
| `app/nucli/estils.py` | El model que escolta (Essentia Discogs-EffNet, ONNX): 400 estils i un vector per canco (regla 53). |
| `app/nucli/catala.py` | Reconeix el catala pels titols (regla 58). |
| `eines/entrena_traductor.py` | Refa `families_so.npz` (no forma part del programa). |
| `app/nucli/classifica.py` | Genere i energia proposats: etiquetes d'internet (memoria per font) -> FAMILIES -> la llista de 8-10 generes de l'usuari (`agrupa`); com sona (`caracteristiques`, desat a la memoria "ft") + veins (`Veins`); `proposa`/`aplica`. |
| `app/nucli/noves.py` | Revisar les noves: propostes preparades en acabar la baixada (`precalcula`), `revisa` i `aplica` (etiquetes + moure). |
| `app/nucli/llistes_dj.py` | Llistes "DJ + Genere": `proposa` (NOMES 2 Musica, genere de l'etiqueta; + el que hi ha a ma a les llistes DJ; id d'Spotify per fitxer, `sid`), `actualitza` (sola despres de moure) i `crea` (llistes NOVES a Spotify, les del programa es reomplen: `llistes_dj.json`; despres el rekordbox.xml). |
| `app/nucli/a_spotify.py` | Quina canco d'Spotify es un fitxer teu (regla 60): `compara`, `troba`, `Cercador` (paciencia amb el 429). |
| `app/nucli/safata.py` | Icona de la safata (pystray) per al segon pla. |
| `app/nucli/text.py` | Normalitzacio (kt, keys_from, atoks, puntua). Copiat del musica.py antic. |
| `app/nucli/biblioteca.py` | Escaneig amb memoria cau (mtime+mida), index, tauler. Desa tambe els kHz. |
| `app/nucli/spotify.py` | Login, llistes, "m'agraden", cerca. Fallbacks per al febrer 2026 (vegeu sota). |
| `app/nucli/soulseek.py` | sockseek: .conf temporal, lot CSV, `--print json-all`, enllac `slsk://`, millor font. |
| `app/nucli/soundcloud.py` | Nomes descarregues obertes (`/tracks/{id}/download`). Mai streaming. |
| `app/nucli/espectre.py` | Tall de frequencies (copiat tal qual del sistema antic) + espectrograma (substitueix l'Spek): JPEG 1600x1024 NOMES amb les dades (mitjana per columna, FFT 4096, 4:4:4); els eixos, les linies del tall i el cursor els dibuixa la finestra (`mostraEspectre` a `base.js`) perque surtin nitids. |
| `app/nucli/empremta.py` | L'empremta d'una gravacio (Haitsma-Kalker, numpy): diu si dos fitxers son el mateix so. A disc a `empremtes.db`, l'id a la memoria ("fp"). |
| `app/nucli/sistema.py` | Windows: processos sense finestra, Mp3tag (opcional), tasca programada, toast, .lnk, identitat de la finestra a la barra, git. |
| `app/web/js/taula.js`, `punt.js`, `cerca.js` | La taula de cancons (Revisar i Biblioteca), la Posada a punt (regla 68) i el buscador de dalt (regla 69). |
| `app/nucli/sets.py`, `bpm_rekordbox.py`, `practica.py` | Punxar (regla 75): les cancons per als sets i els sets desats (`sets.json`); els BPM, el to i les estrelles de l'xml que exporta el rekordbox (`bpm_rekordbox.json`); progres i diari (`practica.json`). |
| `app/web/js/punxar_*.js` | `dades` (TOT el text i les automatitzacions), `tria` (logica pura de triar cancons), `motor` (simulador WebAudio), `sets`, `mescles`, `guia` (Triar cancons i Controls), `practica`. |
| `app/web/` | La finestra: `index.html`, `estil.css` i `js/` (vanilla, sense dependencies, un fitxer per pantalla; `base.js` primer i `arrencada.js` l'ultim, comparteixen l'ambit global). |

## Regles

1. **Cap ruta fixa.** Tot el que es de l'ordinador va a la configuracio. Les
   carpetes buides es deriven de la base (vegeu la regla 7).
2. **Tot proces fill amb `sistema.popen/run`** (CREATE_NO_WINDOW): el programa
   corre amb pythonw i, si no, cada ffmpeg/git/sockseek obre una consola.
3. **Els `.bat` en ASCII pur i CRLF** (`.gitattributes`). Amb accents es trenquen.
4. **Album (energia +1..+5) i Genere no els omple mai el programa sense que
   l'usuari ho accepti** (des de la ronda 12 els pot PROPOSAR); BPM i
   tonalitat tampoc es toquen. Es la manera de treballar de l'usuari.
   UNICA excepcio (demanada per l'usuari): el mode festa posa el genere
   configurat ("Automatic") perque una llista intel.ligent del rekordbox les reculli.
5. **La contrasenya de Soulseek no s'escriu mai en clar fora de la config
   xifrada**: `Sockseek.__enter__` fa un .conf temporal i l'esborra.
6. El CSS ha de tenir `[hidden] { display: none !important; }`: sense aixo el
   modal i el reproductor (que tenen `display: grid`) no s'amaguen mai.
7. **Carpetes** (decidit amb l'usuari, ronda 4): `<base>\1 Noves[\Remixos]` i
   `<base>\2 Musica` (totes juntes, sense subcarpetes per genere). "2 Per
   revisar" es va treure: les baixades rebutjades s'esborren, el que treu
   l'usuari (duplicats, la vella en substituir) va a la paperera de Windows
   (`sistema.a_la_paperera`), i les alternatives de "tornar-la a buscar" van a
   `<base>\_alternatives` (amagada, s'esborren als 14 dies). Noms a
   `config.NOMS`; claus internes `base, coleccio, noves, remixos, alternatives`.
   Qui tenia la ronda 2 (`3 Col.leccio`, `2 Per revisar`): `config._migra_v3` ho
   deixa explicit a la config i `organitza.pla()` proposa el canvi (cal Relocate
   al rekordbox; esta explicat a la finestra i al LLEGEIX-ME).
8. **Res extern obligatori**: reproductor, espectre i editor d'etiquetes son
   dins. Mp3tag es opcional. Nicotine+ i Spek es van treure a peticio de
   l'usuari (ronda 2): no els tornis a posar. (La icona de la safata va tornar a
   la ronda 12, demanada per l'usuari per al segon pla: regla 42.)
9. Quan es mou o es reescriu un fitxer: `biblioteca.mou_fitxer/reanomena_prefix`
   o `biblioteca.oblida`, perque la memoria (i els kHz mesurats) segueixin.
10. **Barra de tasques**: l'AppUserModelID del proces (`main.py`) + les
   propietats de la finestra (`sistema.identitat_finestra`: ID, RelaunchCommand,
   icona) + el mateix ID a l'acces directe del menu Inici (es refa a cada
   obertura, `sistema.actualitza_accessos`). Sense les propietats de la
   finestra, en ancorar-la s'ancora el Python.
11. **Res que es guardi fora del programa apunta a la carpeta del programa**:
   l'acces directe, el boto ancorat i la tasca programada criden
   `wscript.exe %LOCALAPPDATA%\Musica\Musica.vbs` amb la icona copiada a
   `%LOCALAPPDATA%\Musica\musica.ico`; el programa els reescriu cada cop que
   s'obre. (Ronda 2: l'usuari va moure la carpeta del programa i el boto ancorat
   va quedar en blanc i sense obrir res.)
12. Amb pythonw no hi ha consola: els errors van a
   `%LOCALAPPDATA%\Musica\errors.log` (`main._registre_errors`).
13. **Errors per a l'usuari**: les accions llancen `RuntimeError("frase que
   s'entengui")`; `feines.missatge_error` ho passa tal qual i converteix la resta
   (KeyError...) en "Error inesperat... detall a Reports". Una feina que peta
   sempre deixa report.
14. **En tancar la finestra** `GESTOR.atura_tot()` atura la feina (mata el
   sockseek) i espera que plegui; en obrir, `main._neteja_temporals` esborra
   .conf temporals que hagin quedat d'un tancament de cop.
15. **Configuracio**: es desa sola en canviar un camp (no hi ha boto Desar).
   La baixada programada te el seu boto perque registra una tasca de Windows.

18. **Resultats parcials** (tots els processos): l'accio posa a `f.parcial` un
   dict (o una funcio que el torna) amb llistes que NOMES CREIXEN; la finestra
   les demana per trossos (`api.feina(id, desde, ja)`, `ja` = quants en te de
   cada llista) i `feina(..., {enParcial})` a `base.js` les acumula. Si la feina
   s'atura o falla, `instantania()` passa a ser el resultat: no es perd res. Les
   vistes fan servir `teResultat(e)` (fet, aturada o error amb resultat), no
   `estat === "fet"`. Etiquetes: la cerca de propostes es lleugera (no
   exclusiva) perque es puguin aplicar les que ja han sortit mentre busca.
19. **Actualitzar.bat** es copia a %TEMP% i s'executa des d'alla (el git el
   reescriu a mig cami), obre el programa amb pythonw directament i acaba amb
   `exit`; l'app el llanca amb `cmd /c` en una consola nova. Aixi no queda cap
   finestra negra oberta.

20. **Botons** (estandard): a la DRETA de cada fila (tambe el de reproduir), nomes icones i sempre
   `botonsFitxer` (base.js) en aquest ordre: Escoltar, Spotify, Espectre, Tornar
   a buscar, Remixos, Mp3tag, Carpeta, No m'agrada (els dos nous, a Revisar i Biblioteca: `botonsFila`). Accio principal: `.btn.prim.gran` a la
   `barra-accio`; secundaries `.btn`; `.btn.fantasma` nomes Marca/Desmarca i
   tancar/descartar.
21. **Spotify**: el boto fa sonar el tros de 30 s al reproductor de la finestra
   (vegeu la regla 33; WebView2 no te el DRM per a la canco sencera) i "Sencera
   al meu Spotify" fa `PUT /me/player/play` (cal Premium i els scopes
   `SCOPES_SONAR`; si falten, es torna a connectar).
22. **Etiquetes descartades**: cada canvi proposat porta `descart` (canco + camp
   + valor); el que l'usuari desmarca en aplicar o descarta amb la X es desa a
   `etiquetes_descartades.json` i no es torna a proposar.
23. **Mp3tag** s'obre amb `/fn:"ruta sencera"` (nomes aquell fitxer; amb `/fp`
   carregava tota la carpeta).

24. **Memoria cau del WebView2**: despres d'actualitzar, la finestra pot seguir
   amb els .js vells i el Python nou (ronda 4: Inici penjat i la pantalla vella de
   Moure va moure cancons de la col.leccio sobre elles mateixes amb "(2)").
   `main._neteja_cau_web` buida la cau quan canvien els fitxers de `app/web`.
   `organitza.mou` no mou mai el que ja es a la col.leccio ni fa "(2)" (es queda
   la de mes qualitat), i `neteja_noms` (boto a Biblioteca) arregla els noms.

25. **Cua de feines** (ronda 5): `Gestor.comenca` posa les exclusives "en_cua"
   si ja n'hi ha una en marxa i `_seguent` les engega quan acaba; `Feina.aturar`
   d'una de la cua la cancel.la (`cancellada`). A la finestra cada feina principal
   es un registre `S.feines[id]` (`S.ordreFeines`, `S.actSel`); Activitat te la
   llista fixa a l'esquerra i el detall a la dreta; la finestreta del menu te
   Aturar i "N a la cua" amb cancel.lar.
26. **Actualitzacions en obrir** (`actualitzacions.en_obrir`, Configuracio >
   Programa): `miraActualitzacions` pregunta i ensenya els canvis. El git de fons
   va amb `GIT_TERMINAL_PROMPT=0` i `GCM_INTERACTIVE=never` (si el repositori es
   privat i no s'ha entrat a GitHub, falla en lloc de quedar penjat; el primer
   login es fa amb Actualitzar.bat, que te consola).
27. El menu no te barra de desplacament. (La targeta d'Spotify del lateral es va
   treure a la ronda 10: vegeu la regla 33.)

28. (Inici va canviar a la regla 67; els grafics i `grup_de` segueixen.) **Inici** (ronda 6) es un quadre de comandament: xifres (`.kpi2`) i grafics
   on cada barra crida `api.cancons_grup(on, camp, valor)`; els grups els fa
   `biblioteca.grup_de` (la mateixa funcio compta i filtra). "Etiquetes" es diu
   **Dades d'Spotify** (la vista segueix sent `etiquetes`). Duplicats accepta
   diverses carpetes (`quina` pot ser una llista).

29. **Selector de carpetes** (un de sol, ronda 6): `triaCarpetes(clau, defecte,
   comptes)` + `lligaTriaCarpetes` + `carpetesTriades` (base.js). Fitxes que es
   marquen (diverses) i "Una altra..." per afegir carpetes de l'ordinador; es
   recorda per pantalla (localStorage). El nucli rep llistes: `comu._arrels` i
   `comu.fitxers_de` (sense repetir Remixos dins de 1 Noves). Biblioteca hi suma
   les carpetes externes (`per_moure(altres=...)`, lloc "altra").

30. **OPCIONS PER TRIAR** (estandard, rondes 7-8; `nucli/opcions.py`): quan una
   cerca no es segura es busca a Soulseek SENSE baixar (per tandes), es trien fins
   a 3 fitxers DIFERENTS (`nom_net`), es baixen (amb el control de bitrate/kHz) a
   `<base>\_per_confirmar` (amagada) i es desen a `per_triar.json` per grups.
   L'usuari en tria una (`tria`: al seu lloc amb les etiquetes; les altres
   s'esborren) o "Cap". S'aplica a: les que el sockseek no troba amb el nom exacte
   d'Spotify (`baixar.cerca_simple`, `baixar.tandes`; es pot treure amb
   `fonts.cerca_simple`), a REMIXOS (ja no es baixa el primer remix: 3 per triar)
   i a TORNAR A BUSCAR (ronda 12, `qualitat.millors`: tipus "millor", grup
   "m:<path>"; opcions no pitjors que la teva en kHz i sense remixos/directes;
   `opcions._substitueix` la posa al lloc de la teva amb les teves etiquetes i la
   teva va a la paperera). Es pot tornar a buscar diverses alhora: Qualitat
   ("Marca les de menys de X kHz") i Biblioteca (les marcades).
   **No tornar a preguntar el mateix** (report de l'usuari): una canco amb opcions
   esperant (`opcions.grups_pendents`) no es torna a buscar (baixar, Tornar a buscar,
   Remixos; a Llistes surt "te opcions per triar" i no compta com a falta), i els
   fitxers ja ensenyats d'un grup (rebutjats, "Cap" i el triat) es desen a
   `opcions_vistes.json` i `busca(..., grup=)` no els torna a oferir.
   A la finestra: `pintaPerTriar` (Activitat, i Inici > "Per triar"). Cada opcio ensenya el titol, l'artista i la caratula DE LES ETIQUETES del fitxer (`api.per_triar` hi posa `tag_titol/tag_artista/tag_caratula`; demanat per l'usuari: abans nomes sortien en fer-la sonar) i es numeren A, B, C, D... (un grup pot tenir mes de 3 si es va buscar dues vegades abans del "no tornar a preguntar"). El nom de cada fitxer baixat es lliga a la seva
   canco amb la linia "succeeded:" del sockseek (`Baixada.mapa`).
31. Reports es dins d'Activitat (llista amb cercador, tambe dins el text:
   `api.cerca_reports`). "Seleccionar" (Anteriors) -> `api.reports_zip`: els
   triats + `errors.log` en un .zip a Baixades, per enviar-los a Claude. (L'iframe d'Spotify es va treure a la ronda 10: regla 33.)
   La canco que sona: boto `.actual/.sona` amb ones i `tr:has(...)` ressaltada.
   Biblioteca s'ordena clicant les capcaleres (`S.moureOrdre`).
32. **Pausar / reprendre** (ronda 9): PAUSAR la que corre = aturar-la (es
   conserva el fet) + `Gestor._deixa_en_pausa` crea una feina "(continua)" en
   estat `pausada` al cap de la cua amb NOMES el que faltava
   (`api._per_reprendre`). Reprendre (play) una de la cua la passa davant; si no
   corre res, comenca. `_seguent` salta les pausades. A la finestra:
   `segueixFeina`, `sincronitzaCua` (adopta les continuacions), `botonsFeina`;
   Activitat: grups Ara / En cua / Anteriors plegables (`S.plegats`). Les
   opcions d'una pantalla es llegeixen ABANS de `mostra("activitat")` (si no,
   l'element ja no hi es i la feina no es crea: bug de Remixos).

33. **Spotify = tros de 30 s al NOSTRE reproductor** (ronda 10: la targeta amb
   l'iframe no sonava sola i sovint no sonava). `spotify.tros_embed(id)` llegeix
   `audioPreview.url` de `open.spotify.com/embed/track/ID` (l'API ja no dona
   `preview_url` a les apps noves); `api.spotify_tros` -> `obreSpotify` el posa a
   l'`<audio>` de baix en mode Spotify (`modeSpotify`, botons Sencera / Obrir).
34. **Cerca a Soulseek** (report de l'usuari: 61 de 81 "No search results"): la
   primera passada NO busca amb el nom exacte d'Spotify sino amb
   `baixar.consulta_csv` (primer artista + titol sense Radio Edit/Remastered/
   with/con; el remix es mante) i la durada al CSV. La cerca simple nomes accepta
   un fitxer si l'artista surt a la ruta (carpetes incloses) o dura el mateix
   (+-3 s): abans "Manel - La jungla" donava 3 cancons d'altres. Un fitxer que el
   sockseek encara no ha dit de quina canco es s'espera (`processa(final=False)`).
35. **Fitxers en us** (Windows): el reproductor llegeix a trossos i tanca el fitxer
   entre tros i tros (`reproductor._H.do_GET`); a la finestra `aturaReproductor`
   (fa `load()`) i `deixaAnar(paths)` abans de moure; `baixar.mou_amb_paciencia`
   reintenta uns segons.
36. **kHz**: els que es mesuren en passar el control van fins al resultat
   (`a_nou(..., khz=)`); `khzBarra(k, minim, path)` amb path i sense valor posa
   "mesurant..." i `mesuraPendents` (base.js) els mesura d'un en un (`api.khz`).
37. **Resultat d'una feina a Activitat**: `seccio()` (totes iguals i plegables, es
   recorda) en aquest ordre: Baixades, Per triar, Descartades pel control de
   qualitat (abans "Rebutjades i esborrades"), Per baixar / No trobades,
   SoundCloud. Les triades (`S.tgTriades`) passen a Baixades amb l'etiqueta
   "triada".
38. **Configuracio** (la primera pagina, curta: regla 69; aixo es el que hi ha darrere d'"Opcions avancades"): menu de seccions a l'esquerra, UNA seccio a la vegada
   (`cfg:sec` a localStorage; `ALIES` per a les adreces velles com "soulseek"),
   cada opcio amb `fila(nom, frase, control)` i el que no cal tocar a "Opcions
   avancades".
39. **Ordre**: 1 Noves sempre abans que 2 Musica (selector de carpetes, Inici...).
40. **Reports amb temps** (ronda 11): `Feina.say` desa l'hora de cada linia
   (`f.hores`, paral.lela a `f.log`); `escriu_report` hi afegeix la secció TEMPS
   (durada, temps de cada fase = de cada linia "== ... ==" a la seguent, i les
   esperes de mes de `PAUSA_LLARGA` s) i el registre amb l'hora davant i ">>>"
   on hi ha hagut una espera llarga. Quan l'usuari enviï un report, mira-ho per
   trobar el que es lent.

41. **Energia +1..+5** (ronda 12; abans +0..+4, com el sistema antic). Config v4:
   qui ve d'abans (o importa el sistema antic) te `energia_per_migrar` i en obrir
   la finestra corre una sola vegada la feina `migra_energia`
   (`energia.migra_escala`: +0->+1 ... +4->+5, nomes "+N" o "N" sol; diari a
   `energia_migrada.json` per no sumar dues vegades). Al rekordbox cal "Reload Tag".

42. **Segon pla i safata** (ronda 12): `nucli/safata.py` (pystray, a
   requirements; si no hi es, no hi ha safata i tancar tanca com abans). Tancar la
   finestra = `finestra.hide()` i tot continua (feines, cua, programada, festa,
   musica). Safata: Obrir (doble clic), l'estat de la feina, "Sortir del tot"
   (`main._surt_del_tot`: pregunta si hi ha feina; `_SORTINT`). `--amagat` (inici
   de Windows, `HKCU\...\Run` -> `Musica.vbs --amagat`, es reescriu en obrir:
   regla 11) arrenca nomes amb la safata. La baixada programada no fa saltar la
   finestra si hi ha safata. Config `segon_pla.{activa, amb_windows, avisat}`.

43. **Genere i energia** (ronda 12, pantalla `generes`, "Gènere i energia"): 1) la
   llista de generes de l'usuari (`classificacio.generes`: [{nom, subgeneres:
   [{nom, families}], families}]) la
   proposa `proposa_generes` (etiquetes per artista de Spotify/MusicBrainz/Last.fm,
   memoria `generes_cau.json`) i l'usuari l'edita; els generes d'abans no es fan
   servir. **Criteri de l'usuari: generes el MENYS SEMBLANTS possible entre ells,
   NO de mida semblant** (`agrupa` ajunta sempre la parella mes propera segons
   `distancia`; el nombre de cancons nomes desempata; xifres i excepcions: regla 58).
   **DOS NIVELLS** (decidit amb l'usuari): GENERE = la llista (rekordbox "House",
   Spotify "DJ House"); SUBGENERE (1-3 per genere, `subdivideix`: families de >=10%
   del genere) = el que va a l'ETIQUETA Genere (l'energia segueix a Album). El nom
   del subgenere CONTE el del genere (`nom_sub`: "Tech House",
   "Reggaeton Llati") perque una llista intel.ligent "Genere conte House" les reculli;
   `avisos_noms` avisa a l'editor si no (o si conte el d'un altre genere). El genere
   sol tambe val com a etiqueta (si cap subgenere encaixa: `tria_sub` < 0.4).
   `mapa_etiquetes` (etiqueta -> (genere, subgenere)) es el que fan servir les
   llistes; `estructura` converteix les llistes velles (sense subgeneres).
   2) `proposa`: genere = model i internet multiplicats + veins (regla 58); energia = veins entre les que ja tenen
   energia (per defecte nomes a les que no en tenen). El subgenere es tria igual dins
   del genere (`v_sub`, `punts_sub`). PUNTUACIO 0-10 = part dels
   vots; per sota de `classificacio.minim` (7.5) surt desmarcada (regla 46). Cada fila porta
   `botonsFitxer` (l'usuari HA de poder escoltar-la per decidir). Desmarcat a ma o
   X -> `classifica_descartades.json`. Les caracteristiques ("ft") no es perden en
   reescriure etiquetes (`biblioteca.oblida` les guarda si dura el mateix).

44. **Llistes "DJ + Genere"** (ronda 12, targeta a `generes`): els noms son
   `classificacio.prefix_llistes` ("DJ ") + cada genere de la llista de l'usuari a
   Spotify; al rekordbox.xml el genere SENSE prefix (carpeta "Llistes DJ" a
   `exporta_rekordbox`, per l'etiqueta Genere via `mapa_etiquetes`: hi van tots els
   subgeneres; sense llista de generes es queda "Per genere"). A Spotify
   es fan llistes NOVES i privades (les velles les esborra l'usuari: no les toquis);
   les que ja va fer el programa es reomplen (PUT/POST `/playlists/{id}/items`, de
   100 en 100; `/tracks` si `/items` dona 404). Cal el permis
   `spotify.SCOPES_LLISTES` (`connecta(scopes_necessaris=...)` torna a fer login).
   L'id d'una canco que nomes es en local es busca a Spotify i nomes si es segura
   (`a_spotify.troba`, regla 60; una llista amb cancons equivocades es pitjor que una que falti). Posar el genere a l'etiqueta nomes si l'usuari ho marca (regla 4).
   Les llistes DJ del programa TAMBE es llegeixen (`en_dj`): el que l'usuari hi posa a
   ma a Spotify es reparteix com la resta; si es d'un altre genere canvia de llista
   (`mou_de`, ho diu a la finestra i al registre).
   **Ronda 13 (decidit amb l'usuari): llista DJ = NOMES les de 2 Musica, per l'etiqueta**
   (`proposa` llegeix nomes `coleccio`; Spotify = rekordbox). El que hi posa a ma i encara
   no te baixat surt "esperant" (`de: "llista"`) i no es treu; el que no es de 2 Musica ni
   d'una llista DJ s'ignora. Canviar de llista = posar el genere a l'etiqueta (`de: "teu"`).
   `llistes_de` = ids de les que hi van. **Es posen al dia soles** (`actualitza`, despres de
   `organitza.mou`, sense login ni internet; `classificacio.dj_auto`, per defecte si) si ja
   s'havien fet. **Id d'Spotify per fitxer**: `biblioteca.desa_sid/sid_de` (clau `sid` de
   la memoria, sobreviu a reescriure etiquetes i a moure); el desa `baixar.a_nou` (no als
   remixos) i `proposa` quan el troba; `llistes.compara` tambe aparella per `sid`.
   `spotify_ids.json` (per artista+titol) queda com a reserva.

46. **Puntuacio estandard 0-10** (totes les propostes; base.js `colorPunts`,
   `passaMinim`, `etiquetaPunts`, `filtrePunts` + `lligaFiltrePunts`: minim que es
   desa, "Amaga les de menys de X" i "Que vol dir la puntuacio?" amb una explicacio
   propia de cada pantalla). Gènere i energia: part dels vots (`classificacio.minim`).
   Dades d'Spotify: `text.punts_10` = `puntua()` / maxim (14 estricte, 10 no) ->
   `dades.identifica` posa `punts10`, `busca_dades(info=)` el de l'any i la caratula
   (None = MusicBrainz/Cover Art, que no puntuen: es "—" i surt marcada); minim
   `etiquetes.minim`. Els `llindar_*` (avancades) son el terra per sota del qual ni es
   proposa (escala interna). Una pantalla nova amb propostes: fes servir el mateix.

45. **Primer cop = assistent pas a pas** (`assistent` a config.js, ronda 12, pensat
   per a un amic que no ho ha fet mai): sistema antic? -> carpeta -> Soulseek (si no
   en te, inventa usuari i contrasenya: el compte es crea en entrar) -> Spotify
   (Premium: passos de l'app; gratuit/no: `spotify.sense`) -> resum. Cada pas desa
   sol. **Sense app d'Spotify** (`spotify.sense` o sense credencials):
   `cancons_llista` llegeix la pagina publica (embed, max 100), `llistes_disponibles`
   nomes torna les manuals (`sense_spotify`), i no compta com a "falta configurar".

47. (Els passos numerats d'Inici ja no hi son: regla 67.) **Auditoria ronda 13** (cami Spotify -> rekordbox): Inici te els passos numerats en
   l'ordre del cami (Et falten, Per triar, Qualitat, Genere i energia `n_gen_en`, Per
   completar, Llestes per moure). Amb llista de generes, un Genere que no hi es NO esta
   llest (`biblioteca.generes_valids` -> falta `genere_llista`) i el desplegable de
   Biblioteca nomes ofereix els subgeneres/generes de la llista (no hi hauria disparitat
   amb les llistes DJ). `ultima_comparacio.json` es COMBINA amb l'anterior (les llistes
   marcades que no s'han mirat ara no desapareixen del rekordbox.xml). Moure i aplicar
   etiquetes fan `deixaAnar` i `mou_amb_paciencia` (regla 35).

48. (La pantalla es diu "Revisar" i es mes senzilla: regla 67.) **Revisar les noves** (ronda 13, pantalla `noves`, `nucli/noves.py`): el cami curt
   per a 1 Noves en una sola pantalla: a dalt Per triar (`pintaPerTriar`, sense els
   "millor"), a sota cada canco amb kHz, el que falta i el subgenere/energia PROPOSATS
   nomes si no en te (genere buit o fora de la llista; energia buida). "Aplicar i moure"
   (`noves_aplica`): `classifica.aplica` + `organitza.mou` de les que queden llestes (i
   aixo refa el rekordbox.xml i les llistes DJ). Res s'escriu sense marcar (regla 4).
   Les propostes es fan en acabar `baixar()` (`noves.precalcula`, nomes si hi ha menys
   de `MAX_PRECALCULA` cancons sense "ft"; mai fa fallar la baixada) i es desen a
   `propostes_noves.json` (per fitxer, valides si m i s no canvien). `classifica.proposa`
   accepta `paths=` (nomes aquests), `parcial=False` i `report=False`. Inici: passos 4 i 6
   porten aqui.

49. **Reports del 14/12/2026** (el que es va trobar i com es va arreglar):
   - Proposta de generes: MusicBrainz 503 des de la primera consulta i 10 min perduts
     (una consulta per segon que fallava) -> 608 de 828 cancons "sense etiquetes" i,
     pitjor, DESAT com a buit a `generes_cau.json`. Ara `Etiquetes._font` torna None
     si falla i aleshores NO es desa (`no_mirats`, avis a la finestra i al report); una
     font amb `SEGUITS_PER_PLEGAR` errors seguits es deixa estar; MusicBrainz reintenta
     un 503; Deezer (`deezer_artista`, generes dels albums, sense clau) fa de reserva;
     la memoria vella es neteja de buits (`cau["v"] = 2`). Spotify ja no dona `genres`
     a moltes apps noves: no t'hi refiïs. Les proves NO surten a internet (conftest
     posa `deezer*` a {}).
   - Reintent de les tallades: un intent podia durar 420 s sense dir res. Ara
     `soulseek.TEMPS_INTENT` (180 s) i `TEMPS_CANCO` (420 s per canco), la sortida del
     sockseek surt al registre i una font que no envia es bandeja i se'n prova una altra.
   - Per triar: triar una opcio de la qual ja tens una copia igual o millor a 1 Noves
     sortia com a error; ara es "ja la tenies" (`t["_ja_hi_era"]`, `fet.ja_hi_era`).
   - errors.log: la capcalera nomes s'escriu si arriba un error (`main._LogMandros`).
   - **Discogs** (demanat per l'usuari: Last.fm ara demana subscripcio per fer una app):
     `classificacio.discogs_token` (secret, opcional; token personal gratuit a
     discogs.com/settings/developers). `discogs` (per artista, a `Etiquetes.artista`) i
     `discogs_canco` (artista+track, a `canco`): `_estils_discogs` compta els ESTILS dels
     discos d'aquell artista (no d'un de nom semblant; "(3)" de Discogs fora) i els generes
     amplis nomes si no hi ha cap estil. Una consulta per segon; 429 -> espera i un reintent.
     Entrades de la memoria fetes abans del token: es completen UN cop amb Discogs
     (`cau["dg"]`, `_amb_discogs`; substituit a la regla 50).

50. **Report de la proposta de generes del 14/12 18:07** (l'usuari: "no esta funcionant"):
   - Artistes al genere equivocat per com es llegien els estils de Discogs: "Hardcore
     Hip-Hop" anava a Trance (SFDK a Techno), "Pop Rock" a Rock (Coldplay, Manel, Robbie
     Williams), "Euro House" a House (Vengaboys, Snap!), "Reggae" a Urba (Bob Marley).
     Ara `familia`: tal qual a `FAMILIES` o, si no, la paraula MES AL FINAL (el genere va al
     final en angles); excepcions tal qual ("Pop Rock" -> pop, "Euro House" -> EDM). Macros
     noves `trance` (Makina, Hard Trance...) i `reggae`. Distancies entre macros fines
     (`VEINES` amb valor: Catala~Pop 1.5 ... Llati~Urba 2.8): abans sortia "Hip Hop Llati".
   - Discogs agafava discos d'altres artistes ("Manel Fuentes" per a "Manel"):
     `es_el_mateix` (igual, o despres hi ve un separador: "KC & The Sunshine Band" si).
   - **Memoria per font** (`Etiquetes`, `generes_cau.json` v3: `fa`/`fc` = {font: {clau:
     etiquetes}}): una font que falla es torna a mirar sola; el que es va barrejar amb
     Discogs el 14/12 es va esborrar en migrar (`_migra`); el d'abans queda com a "antic"
     (= Spotify + MusicBrainz + Last.fm + Deezer). Les fonts d'un artista es pregunten
     ALHORA (`_consulta`, fils: cada font te el seu limit), uns 10 min per 600 artistes.
   - Spotify: 20 artistes sense estils -> no s'hi pregunta en 30 dies (`sp_buit`); un 429
     la deixa estar de seguida (el limit es de l'app i faria fallar la resta del programa).
   - El registre diu cada 50 artistes on es i, al final, quantes respostes ha donat cada font.
   - **Paciencia** (l'usuari, 19/12: "que surtin be encara que trigui mes"): els artistes amb
     alguna font que ha fallat (`et.fallats`) es tornen a provar al final de `proposa_generes`
     en passades amb espera (`ESPERES_REINTENT` 1, 3 i 10 min; les fonts plegades es
     reactiven, menys Spotify); MusicBrainz reintenta un 503 tres cops (3, 10, 30 s).
   - Els filtres de "Cancons que m'agraden" de l'app d'Spotify (Pop-rock, Club, Ska...) NO son
     a l'API publica: nomes a l'API interna del reproductor web (amb la sessio de l'usuari,
     contra les condicions d'Spotify). No es fa servir.

51. **Report de la baixada del 22/12** (63 cancons, aturada a ma): l'ultima canco pendent
   del lot ("Transfer rejected: Overwhelmed with requests") no va acabar mai i el sockseek
   va estar 59 min sense dir res. Ara `Sockseek.corre(quiet_max=)`: el lot (`baixa_llista`)
   es para si en `soulseek.SILENCI_LOT` (8 min) no diu cap linia, ho diu al registre i la
   baixada continua (reintents, cerca simple). Les esperes normals ("Search rate limit
   reached, resuming in 140s") son mes curtes. Prova: `fals_sockseek` amb "penja" al titol.

52. **Generes per CANCO** (26/12, l'usuari: "el tema dels generes es clau"; estudi de fonts):
   - Last.fm: des de l'1/12/2026 una clau nova demana Pro (de pagament). Beatport: l'API nomes per
     a socis (no). Spotify: res public. Essentia (Discogs-EffNet, 400 estils pel so): el millor,
     pero llicencia CC BY-NC-SA (no comercial) i sense roda de Windows; pendent de l'usuari.
   - **Apple Music** (NOMES DE RESERVA des del 27/12: regla 58) (`_tags_itunes`, cerca publica d'iTunes, sense clau, ~20/min: una cada 3,2 s;
     `classificacio.apple_music`): el genere de la discografica per canco. Nomes si artista i
     titol coincideixen. `GENERICS` (Dance, Electronic...) pesen menys.
   - **D'on ve el fitxer** (`biblioteca.desa_origen/origen_de`, clau `og` de la memoria, sobreviu
     com `sid`): `baixar.a_nou` desa el genere que portava el fitxer de Soulseek (abans
     d'`escriu_nova`, que l'esborra) i la ruta remota (`Baixada.rutes`, de la linia "succeeded:").
     `pistes_fitxer` en treu les que encaixen amb una familia ("Afro House 23 AUG").
   - `rep_canco`: el de la canco pesa el doble que el de l'artista (abans nomes es mirava la canco
     si l'artista era dubtos). El fan servir la proposta per canco i les llistes DJ.
   - Aturar la proposta de generes deixa report amb el trobat (`proposa_generes` -> "(aturada)");
     les esperes de les fonts van amb `_dorm` (s'aturen de seguida). Activitat: "Report fins ara"
     (`feines.report_ara`, `api.report_ara`).

53. **Model que escolta** (26/12, demanat per l'usuari; us NO comercial, CC BY-NC-SA 4.0):
   `nucli/estils.py`. Discogs-EffNet d'Essentia en ONNX (`discogs-effnet-bsdynamic-1.onnx`, 18 MB,
   sha256 a `MODEL`) + `.json` amb els 400 estils, baixats a `<dades>\models` la primera vegada
   (`prepara`). onnxruntime (requirements). L'entrada la fa `mel()` amb numpy IGUAL que
   TensorflowInputMusiCNN (Hann simetrica 512/256, potencia, 96 mel Slaney "unit_tri", log10(1+1e4x));
   comprovat contra Essentia (`proves/test_estils.py` te valors de referencia): NO ho toquis sense
   tornar-ho a comparar. Trossos de 128 trames cada 62, mitjana. Fins a 6 min del mig.
   Memoria de la biblioteca: `st` (estils >= 0.05), `em` (vector 1280 float16 base64), `stv`
   (versio); sobreviuen a reescriure etiquetes (`_GUARDA`). `estils.etiquetes` -> noms per a `familia`.
   **Pesos**: substituits per la regla 58. Veins: amb >= 30 cancons amb vector,
   `Veins(cosinus=True)` sobre els vectors del model (si no, les 9 mesures `ft`). L'energia segueix
   amb `ft`. La llista de generes (`proposa_generes`) es fa per CANCO (model + artista).
   `classificacio.model_so` (Configuracio > Soulseek i Spotify > Com sona). Les proves no el baixen
   (conftest posa `estils.prepara` a False; `test_estils` fa servir una sessio falsa).

54. **Fonts en paral.lel** (report del 26/12: 36 min i nomes 216 de 606 artistes; MusicBrainz amb 503
   a estones feia esperar 43 s a cada artista i Discogs l'esperava). `Etiquetes.precarrega` = UN FIL
   PER FONT (`Precarrega`, `MATEIX_RITME`: discogs i discogs_canco comparteixen limit) que fa tots els
   artistes/cancons al seu ritme; comenca en obrir la feina i va ALHORA que escoltar. `espera()` diu
   com va cada font cada minut; despres `artista()/canco()` ho troben a la memoria. El que falla va a
   `_fallat_ara` (no es torna a preguntar a la mateixa passada) i a `fallats` -> passades del final
   (tambe amb `precarrega`). Els limits (`_torn`, amb candau) son segurs entre fils. MusicBrainz: un
   sol reintent de 3 s (la paciencia es al final). `estils.escolta_moltes`: ffmpeg descodifica les
   seguents mentre el model escolta (2 fils; ~40% mes rapid).

55. **Descartades pel control de qualitat** (l'usuari, 27/12: "la descarta i no prova un altre
   fitxer"). Al report del 22/12 el reintent no va arribar a correr (el lot encallat, regla 51).
   Ara `Baixada.rebutja(fitxer, motiu, t)`: si se sap la canco, es reintenta SEMPRE (tallada o
   pocs kbps), bandejant l'usuari d'on venia (`t["_bandejats"]`, de `rutes`; abans el primer
   reintent podia tornar a la mateixa font); des de la regla 56, totes alhora en un lot. Si cap font
   arriba als kHz, la canco passa tambe per la cerca simple (altres noms = altres fitxers, a Per
   triar). `com_ha_acabat` posa a cada descartada `canco` i `despres` (+ `ok`): Activitat ho ensenya.
   Prova: `fals_sockseek` torna la tallada de "usuari_dolent" si no esta bandejat.

56. **Auditoria del 26/12/2026** (ronda 14; proves a `proves/test_auditoria.py`):
   - **Fitxers de dades**: tot JSON que es llegeix, es canvia i es desa va amb
     `config.canvia_json(ruta, defecte)` (o `config.canvia()` per a la configuracio): amb candau, perque
     una feina i la finestra no es trepitgin. `config.json` te copia (`.bak`); si es malmet s'hi torna
     sol, i mai s'escriuen els valors per defecte a sobre d'una que no es pot llegir.
   - **Etiquetes**: escriure-les SEMPRE amb `etiquetes.escriu_camps`/`escriu_nova`/`desa` (ID3 2.3 de debo:
     `update_to_v23`; m4a, flac, wav... amb el seu format). Mai `EasyID3`/`ID3().save` a ma.
   - **Substituir un fitxer**: `comu.posa_al_lloc(nou, desti, vell)`: primer arriba el nou al costat, despres
     la vella a la paperera; si falla, tot queda com estava. En substituir es conserven genere, energia i `sid`.
   - **"Ja la tens?"** (`text.py`): `keys_from` es per a FITXERS i `keys_titol` per a titols d'SPOTIFY (sense
     coletes: "Come Together - Remastered 2009" donava la clau "remastered 2009" i, amb UNA canco
     remasteritzada dels Beatles, totes les altres constaven com a tingudes i no es baixaven mai).
     `Index.busca` torna (path, mateixa_versio): si nomes en tens un remix (o l'original), surt a Llistes com a
     `altra_versio`, sense marcar ni comptar. Titols curts o no llatins: claus "=22", `atoks_tot`.
   - **Llistes que no es poden llegir**: porten `error`; no s'esborra el que se'n sabia
     (`ultima_comparacio.json`) i les llistes DJ (`no_tocar`) no es reomplen.
   - **Baixar** (`_lot`): 1) lot; 2) les descartades, TOTES alhora en un altre lot, sense les fonts dolentes, fins
     a `reintents_maxims` rondes; 3) segona passada en lot amb `consulta_simple` (nomes "alta" va a 1 Noves); 4)
     `cerca_simple` amb opcions per triar, pero si una quadra del tot (artista, titol, durada, versio i kHz)
     no es pregunta (`certa`). `revisa_versio`: karaoke, directe, un altre remix o incompleta = descartada i
     es reintenta; si dura diferent (>15 s) es queda amb `avis`.
   - **Posa'm al dia** (feina `al_dia` = `baixar.automatic`): el boto d'Inici i la baixada programada son la
     MATEIXA feina. En acabar porta a Revisar les noves. Sense finestra (`main.baixada_programada`) escolta el
     port: si obres el programa a mig fer, la finestra s'obre en aquell mateix proces (abans, dos sockseek amb
     el mateix usuari). `f.sense_finestra`: mai obre el login d'Spotify.
   - **Energia** (`classifica.VeinsEnergia`): prova tres maneres de comparar (mesures `ft`, model `em`, totes
     dues) amb les cancons de l'usuari, amagant-ne una cada cop, i fa servir la millor; `encert_energia` surt a
     la finestra i al registre. Si l'usuari diu que l'energia no encerta, demana-li aquesta xifra.
   - **kHz en paral.lel**: `comu.mesura_khz` (fins a 4 fils) a Qualitat, Biblioteca i Duplicats.
   - `propostes_noves.json` caduca si canvia la llista de generes, i les que van quedar sense proposta es
     tornen a mirar als 3 dies.
   - Mesurat amb soroll sintetic (no amb musica): un 192 inflat a 320 dona 19,1 kHz, un 320 de debo 20,4. El
     minim de 19 els deixa passar; pujar-lo a 19,5 es decisio de l'usuari (proposat, pendent).

57. **Soulseek que no respon** (report del 27/12: 3 min "Logging in... timed out after 5000 milliseconds" i no
   parava): `soulseek.corre` compta els intents d'entrar fallits seguits; si duren `SENSE_ENTRAR` (60 s) el para i
   llanca `SenseSoulseek` amb una frase clara. `_lot` torna a llancar l'error del fil; la festa no plega (la peticio
   queda pendent sense gastar intent). No era la contrasenya: el servidor no contestava. Les que faltaven surten a `demanades` del resultat.

58. **Estudi del genere i l'energia** (27/12/2026, ronda 15; proves a `test_generes.py`, `test_classifica.py`,
   `test_estils.py`). Mesurat amb 3.788 fragments (Deezer) de ~1.000 artistes que el model NO havia sentit, 14
   generes: abans 63,7% d'encert, 23% de les cancons >= 7,5 i 0% del catala; ara 81%, 67% (d'aquestes, 93%
   encertades) i 75%. Si canvies pesos o taules, torna-ho a mesurar aixi (per ARTISTA, mai per canco):
   - **Traductor** (`estils.families`, `families_so.npz`): regressio logistica del vector del model a les 20
     families (sense catala). Els noms de Discogs no son els dels DJ. Es refa amb
     `eines/entrena_traductor.py` (artistes a `eines/artistes_per_estil.json`) si canvien les FAMILIES.
   - **Les fonts es MULTIPLIQUEN** (`barreja`, `PES_FONTS` com a exponents; `EPS`), no se'n fa la mitjana. Una
     etiqueta ampla ("Dance", "Electronic", "Pop") reparteix segons `AMPLES` (mesurat), no va a una sola familia.
   - **Deezer** (`deezer_discos`): es busca l'ARTISTA (primer amb el nom sencer: "AC/DC", "Chase & Status") i es
     compten els generes dels seus discos; respon per a gairebe tots (abans, 1 de cada 7). 4 fils.
     **MusicBrainz** nomes si cap altra font no en sap res (503 molt sovint). **Apple Music** no hi aporta res si
     hi ha el model (152 cancons: igual o pitjor) i era la mes lenta: nomes de reserva.
   - **Catala** (`catala.py`): es una llengua, no un so; surt dels titols dels discos i va en un vot a part
     (`vota_genere(cat=)`). 53 de 66 artistes, 0 falsos de 190. Els que publiquen poc en catala no surten.
   - **`agrupa`**: una familia ha de tenir el 2,5% de les cancons (o 25) per fer genere; les petites van amb el
     genere que mes s'hi assembla. Catala i "Altres" van a part. `VEINES` = quant se les confon el model.
     "Melodic" es de la branca House (sona a deep/afro house, no a techno).
   - **Vocabulari**: el genere que l'usuari ha posat (`gu`, `biblioteca.desa_genere_teu`) compta per a l'artista
     (`PerArtista`, fins a la meitat dels vots); el del fitxer baixat, no.
   - **`proposa` va traient propostes** des del primer minut; `aplica` posa al dia rekordbox.xml i llistes DJ
     (`posa_al_dia`); canviar el nom d'un genere (`reanomena`) el canvia a les cancons si l'usuari vol; `estat()` =
     quantes en te classificades. `noves.py` refa les propostes si canvia `classifica.VERSIO`.
   - **Energia** (`decideix_energia`): es una escala; a la puntuacio, els vots del grau del costat compten la
     meitat (abans quasi cap arribava a 7,5). Provat i descartat: regressio en lloc de veins (pitjor), altres K.
     L'encert real nomes se sap amb les cancons de l'usuari (`encert_energia`).
   - REBUTJAT per l'usuari (27/12), no ho tornis a proposar: aprendre de les seves llistes d'Spotify, llistes que
     no son un estil ("80", "Italia") i acceptar soles les propostes de nota molt alta.

59. **Estudi de Remixos, Mode festa i Dades d'Spotify** (27/12/2026, ronda 16; proves a `test_eines.py` i
   `test_festa.py`):
   - **`clau_canco` distingeix el remix** ("avicii|levels skrillex"): abans era la de l'original i, amb tots dos a les
     llistes (o demanats a la festa), el segon es donava per repetit. `versio=False` = la clau d'abans, per reconeixer
     el que es va desar aixi (descarts, `ignorades()` es refa sola, `grups_pendents`).
   - **Quin remix es**: `text.remix_de(nom, titol)` (de qui; None si no ho es: Radio Edit, Extended, directe) i
     `text.es_de_la_canco(nom, ruta, artista, titol)` ("Stay With Me" no es "Stay"; l'artista ha de sortir al nom o a la
     ruta). Fes-los servir en lloc d'un regex nou.
   - **Remixos**: 3 opcions = 3 REMIXADORS (`busca(clau=)`), primer els que mes gent te (`populars`), sense els que ja
     tens (`remixos.Tinc`: a tota la biblioteca; `rd` a la memoria = de quina canco es, sobreviu a moure i etiquetar).
     Cada opcio es prova de `FONTS` usuaris. SoundCloud omple fins a 3 i tambe es tria. Grup "r:" + clau (no la ruta).
     `opcions.nom_remix`: amb quin nom es desa.
   - **Festa** (`_Festa`): lots de `LOT` amb `baixar._lot(cada=)`; mentre baixa segueix llegint la llista i escrivint el
     rekordbox.xml; `revisa_versio` si, kHz no; el 2n intent, de seguida amb `consulta_simple`; si res arriba en `LENTA` s
     i hi ha peticions noves, talla el lot. Sense Soulseek no es gasten intents. La finestra no toca `festa.json` mentre
     corre: `festa.ordena(clau, "torna"|"treu")` ho encua. Es pot continuar 12 h (no per la data). A la cua, la pantalla ho diu.
   - **Despres de la festa** (demanat per l'usuari, 27/12): `festa.passa` (feina `festa_passa`, pantalla Mode festa > "Quines
     et quedes?"). Les de la festa (>=192, sense kHz) constaven com a "ja la tens" i la versio bona no es baixava mai. Les
     bones van a 1 Noves tal com son (sense el genere "Automatic", amb l'any de la canco); les altres passen per `baixar()`
     amb `t["festa"]` = la ruta de la copia: `a_nou` crida `festa.rellevada` (hereda el genere i l'energia de l'usuari i la
     copia va a la paperera), tambe si surt a Per triar i la tria dies despres. Sense cap de millor, es queda on era.
     `opcions["mes"]`/`["seccions"]` de `baixar()`: per fer-lo servir dins d'una altra feina.
   - **L'any** (`dades.any_original`): Spotify dona el de l'ALBUM (sovint una reedicio). Mesurat amb 60 classics, +-1 any:
     iTunes 54, el de l'album 31, MusicBrainz 7 de 20. Es pren el mes antic dels que han trobat la canco, i nomes es
     proposa si no en tens o el teu es mes nou. Tambe en baixar (`any_de_debo` a `a_nou`; a la festa no, per rapidesa).
   - **Fonts**: `dades.candidats` pregunta UN cop i despres es puntua com calgui; `Memoria` (`dades_cau.json`, 60 dies);
     iTunes una cada 3 s amb reintents (dona 403 molt sovint). El que falla surt a `avisos`; `SENSE_XARXA` seguides -> error.
     Amb `sid` no es busca pel nom ni es proposa titol (si es diferent, l'ha canviat l'usuari).
   - **Desfer**: `etiquetes.copia_tag` (l'etiqueta sencera, a `etiquetes_abans/`), `MAX_LOTS` lots, i nomes torna els
     camps canviats: abans tornava TOTS els camps de text i es perdia el genere i l'energia posats despres.

60. **"No es a Spotify" quan si que hi es** (report de l'usuari, 27/12/2026; proves a `test_a_spotify.py`). Causes:
   - Les llistes DJ feien servir `dades._millor` + `punts_10 >= 7.5` (la MATEIXA GRAVACIO, per copiar-ne etiquetes):
     "Levels - Radio Edit", "- Remastered 2009", "(with ...)" o 12 s de diferencia quedaven fora. Ara `a_spotify.compara`:
     mateixa canco + mateix artista = SEGURA; un remix per l'original (o al reves), un directe, un titol o artista
     semblants = DUBTE amb motiu; karaoke o un altre artista = NO. Mesurat amb 406 cancons (cerca de Deezer fent
     d'Spotify; 138 amb els noms d'iTunes): de 69% a 98%; amb la bona treta dels resultats, 3 de 234 acceptades, i les 3 ho eren.
   - Un 429 d'Spotify deixava TOTES les que faltaven com a "no es a Spotify". Ara `Cercador` espera el `Retry-After`
     (`ErrorSpotify.espera`, fins a 90 s) i va mes a poc a poc; si no pot, surten com a "sense buscar" i res es desa.
   - El "no" es desava per sempre ("" a `spotify_ids.json`, que ara s'ignora). Ara `spotify_no_trobades.json`: 30 dies
     (`DIES_NO`, `VERSIO_CERCA`), amb el dubte i els ids rebutjats.
   - Cada canco porta `sp`: "" (te id), "dubte" (+ `dubte`), "no" o "pendent". A la finestra, "Per confirmar" amb "Es
     aquesta" / "No" (`api.dj_confirma`). `actualitza` (sola, despres de moure) no espera ni torna a buscar les velles.
   - La cerca a les llistes de l'usuari nomes agafa l'id si es la mateixa versio (`idx.busca`, no `idx.te`).

61. **Recorregut per tot el programa i duplicats** (27/12/2026; proves a `test_recorregut.py` i `test_duplicats.py`):
   - **Duplicats** (report de l'usuari: "Asi Me Gusta" i "Así Me Gusta A Mi" de Chimo Bayo no sortien): abans calia que el
     titol i l'artista fossin EXACTAMENT iguals, i nomes mp3. Ara s'escolten totes (`empremta`) i es miren tambe els noms
     (`_noms`: igual / semblant). Mesurat: la mateixa gravacio recodificada, <= 0,13 de bits diferents; un remix, un
     directe, un karaoke o una altra canco, > 0,28; `IGUAL` 0,20. SEGUR (marcat) = mateix so, nom compatible i
     mateixa durada; la resta va a "Per mirar", desmarcada i amb el motiu. "No és un duplicat" ->
     `duplicats_descartats.json`. En treure'n una, el genere, l'energia i el `sid` passen a la que es queda (`_hereta`), i si
     la que s'ha de quedar ja no hi es no se'n treu cap. El primer cop triga (uns 0,5-1 s per canco i fil).
   - **La carpeta de musica ha desaparegut** (disc desconnectat): `biblioteca.comprova_carpetes` a totes les feines menys
     `SENSE_CARPETA` (api.py). Abans la tornava a crear buida i ho baixava tot. `escaneja` no esborra la memoria d'una
     carpeta que no hi es, i segueix els fitxers moguts amb l'explorador (nom + mida).
   - **Contrasenya de Soulseek dolenta** (`soulseek.refusat`): la cerca, Remixos i Tornar a buscar deien "0 resultats".
   - **El mateix titol escrit diferent** (`text.iguala`, `_artista_junt`, `atoks_de`): Dont/Don't, &/and, TNT/T.N.T., P!nk...
     constava com a no tinguda i es baixava repetida.
   - Un remix d'un altre que dura igual ja no passa per l'original (`revisa_versio`); a Per triar, "una altra versió" l'ultima.
   - Errors d'Spotify en paraules (`ErrorSpotify.frase`); el wifi d'un hotel (`NO_ES_SPOTIFY`); la proposta de generes sense
     internet plega de seguida; una familia de genere que ja no existeix no atura les propostes.
   - A la finestra, `noLlegida(e)`: "no ho he pogut llegir" no es el mateix que "no n'hi ha"; les taules amples es desplacen.

62. **Revisar les noves: "ja la tens" i les dades que falten** (demanat per l'usuari, 27/12/2026; proves a
   `test_noves_dades.py`):
   - `duplicats.de_les_noves` (a `noves.revisa`): cada nova porta `dup` = [{path, segur, motiu, nova_millor...}]. NO escolta tota
     la col.leccio: nomes les noves i les que s'hi assemblen pel nom (de la resta es fa servir l'empremta si ja la te, p. ex. perque
     s'ha passat Duplicats). `empremta.parelles_de` nomes compara les noves (3.000 cancons: 2 s; sense el filtre `calaix`, 10).
     Les copies de les festes no compten (regla 59). Una "segura" surt sense marcar per moure.
   - `duplicats.resol` (feina `noves_dup`): si et quedes la nova i la vella era a 2 Musica, la nova va AL SEU LLOC (mateixa ruta: el
     rekordbox la segueix trobant) amb les teves etiquetes; de la nova nomes s'agafa el que a la teva li faltava.
     Netejar duplicats tambe posa al dia el rekordbox.xml i les llistes DJ.
   - `noves._dades`: el que falta (titol, artista, any, caratula) a `p_dades`, amb la mateixa cerca de Dades d'Spotify
     (`etiquetar_proposa(paths=)`), `MAX_DADES` per lectura, i `_MIRADES` perque les no trobades no tapin les seguents. S'aplica amb
     `etiquetar_aplica` (canvia el nom del fitxer i es pot desfer). Nomes surt el que falta: el que ja hi es es canvia a Biblioteca.
   - A la finestra, `N.dec[path].c` = {camp: {v, on, tocat}}; el que l'usuari ha tocat mentre es buscava es conserva.

63. **Bloqueig de Soulseek per entrar-hi massa** (report del 27/12/2026 a la tarda; proves a `test_entrades.py`): cada
   execucio del sockseek es una entrada, i "Tornar a buscar" en feia una per cerca i una per fitxer: 24 en 2 min i mig (17 fitxers
   d'una sola canco) i el servidor va deixar de contestar ("The wait timed out after 5000 milliseconds": sembla un bloqueig; no es
   la contrasenya). **No facis mai un bucle que cridi el sockseek per a cada cosa.** Ara:
   - `Sockseek.baixa_links`: uns quants `slsk://` en UNA entrada (`--input-type=list`, una linia `"slsk://..."` per fitxer; si el
     sockseek no ho enten, d'un en un). Escrit segons la documentacio: PENDENT de veure en un report de debo.
   - `torn_entrada` (`soulseek_entrades.json`): `ENTRADES_SEGUIDES` de cop i despres una cada `ENTRADA_CADA` s, a tot el programa.
   - `SenseResposta`: amb `ss.paciencia` (baixar, Remixos, Tornar a buscar) espera i continua sol; un lot nomes torna a demanar el que faltava. Una cerca a ma o la festa no esperen: ho diuen.
   - **Report de les 18:29 del mateix dia**: mes d'una hora i mitja despres de l'ultim intent conegut, seguia sense contestar.
     La "mitja hora" venia d'un cas d'un altre programa i no quadra. Mesurat als seus reports: tres bloqueigs (00:08, 14:09 i 16:37),
     sempre just despres d'una rafega: 56 i 69 entrades en 20 min, 27 en 3; cap amb 41 en 20 min (13/12). Un es va acabar en
     menys de 2 h 25 min; un altre durava mes d'1 h 38 min: unes 2 h (el servidor no ho diu mai: es el mes probable, no un fet).
     Ara: `mut_des` recorda (12 h) que no contestava i cada intent es UNA entrada; `ESPERES_PORTA` 45, 60 i 60 min;
   - **Per grups** (`opcions.en_grup` + `passos`, un generador que demana ("cerca", q) o ("baixa", links)): 10 cancons avancen alhora i
     el que demanen va en una sola entrada (`cerca_moltes`, `baixa_links`). Ho fan servir Tornar a buscar, Remixos i la cerca simple.
     Els resultats es reparteixen per les paraules de la cerca. Si el sockseek no sap fer moltes cerques alhora, es nota sol
     (`_cerques`) i va d'una en una. `ENTRADA_CADA` 45 s (15 encara permetia unes 80 en 20 min). El missatge
     `_per_que` distingeix "no arribo al servidor" (xarxa) de "hi es pero no contesta".
   - **Confirmat el 27/12 a les 18:44**: amb una VPN hi va entrar al primer intent (a les 18:29, sense, no): el bloqueig es per
     la IP de casa. I `--input-type=list` amb links funciona amb el seu sockseek (surt un "Job List" i els fitxers van a una
     subcarpeta amb el nom de la llista: `_tots_audio` ja hi entra).
   - Un usuari que no envia `NO_ENVIA` fitxers seguits es deixa estar la resta de la feina (`f.interna["no_envien"]`), i
     `_per_que_no` diu per que no hi ha opcions (abans sempre "no surt a Soulseek").
   - **Sockseek orfes**: el taskkill /F d'`Actualitzar.bat` deixava el sockseek obert, i aquest torna a entrar sol cada pocs segons.
     `sistema.lliga_al_programa` (job de Windows: es tanca amb el programa) i `tanca_orfes` (un cop per sessio; nomes els que ja no
     tenen pare). Escrit sense poder-ho executar a Windows. El Diagnostic ensenya totes dues coses.
   - `opcions.busca`: per rondes, com a molt `MAX_BAIXADES` fitxers per canco; quatre copies amb el mateix tall = la canco es aixi
     (`b.sostre`). "Tornar a buscar" ja no baixa mashups, tributs ni remixos d'altres.
   - **El minim de 19,5 kHz (proposat a la regla 56) es massa alt**: en aquell report, 7 copies diferents d'una mateixa canco
     (Promo Only, Beatport...) donaven 19,4 i 3 d'una altra, 19,1. Queda a 19; no ho tornis a proposar.

64. **Els noms** (demanat per l'usuari, 27/12/2026; proves a `test_noms.py`): "Artista - Titol.mp3" i, els remixos,
   "Artista - Titol (REMIX de qui).mp3", IGUAL al fitxer i a l'etiqueta (el que ensenya el rekordbox). Havia demanat
   "ARTISTA - REMIX TITOL", pero la idea es que el remix surti AL COSTAT DE L'ORIGINAL al PC i al rekordbox: per aixo el
   REMIX va darrere i l'artista i el titol son els de l'original (`opcions.nom_remix`, `artista_canco` en treu el remixador).
   - Un sol lloc que ho decideix: `text.parts_titol` / `titols_canco` / `artista_canco` / `nom_canco`. No facis noms a ma. Es treu
     remastered, radio/extended/original mix, clean, bpm, webs, "From ..." i els convidats que ja son a l'artista; es queda
     el que no es reconeix, els directes, acustics... i un convidat que no surt enlloc mes. Comprovat amb 1.221 noms dels seus reports.
   - Com que el nom ja no diu la versio, el mateix nom NO vol dir la mateixa canco: `noms.on_va` / `noms.mateixa` (titol, remix
     i durada) abans de substituir, i si no ho es porta la versio al nom ("Levels (Extended Mix)"). Tambe a `organitza.mou`.
   - `_remix_natural`: "(REMIX Chris Lake)" es llegeix com "(Chris Lake Remix)" a `versio_de` i `remix_de`.
     `etiquetes.prefix_remix` nomes serveix per reconeixer els noms d'abans ("REMIX Fisher").
   - Arreglar els que ja te: Biblioteca > "Arreglar els noms". A 2 Musica, per defecte NOMES l'etiqueta: en reanomenar el fitxer,
     el rekordbox el perd (Relocate). No toca les copies de la festa ni les que esperen a Per triar.

65. **Versions llargues, "No m'agrada", energia +1 i la branca main** (demanat per l'usuari, 27/12/2026; proves a `test_ronda17.py`):
   - **Extended**: el nom ja no ho diu (regla 64), i es marca al Comentari (COMM, "Extended" al davant; el que hi hagi es conserva):
     `etiquetes.marca_llarga`, `text.es_llarga` (ho ha de dir el nom o la ruta de Soulseek i durar 4 min o mes). Es posa en baixar, en
     arreglar els noms (`noms.falta_marca`) i, en substituir un fitxer, la marca es la del NOU (`noms.llarga_nova`, abans de copiar
     les etiquetes). No es brossa. Surt al rekordbox.xml (Comments) i a Biblioteca (cercar "extended"). `biblioteca.comentari_de` = memoria.
   - **No m'agrada** (`llistes.no_magrada`, paperera a Biblioteca i Revisar les noves; `noMagrada` a base.js): el fitxer a la paperera i la
     canco a `ignorades.json` amb `eliminada` i l'id. `llistes.Ignorades.te` la reconeix com es reconeix "ja la tens" (el nom del
     fitxer no es el d'Spotify). Esborrar-la amb l'explorador NO la ignora: es torna a baixar.
   - **Llistes DJ**: una canco eliminada no se n'anava mai d'Spotify (es prenia per "posada a ma, esperant"). `llistes_dj.json` desa
     `teves` = els ids que hi son perque la tens; si ja no hi es, fora. Les posades a ma es queden.
   - **Energia +1 = "per tancar el set"**, no diu com sona: `ENERGIES_SO` (+2..+5) es l'unic que s'apren i es proposa, i una de +1 no
     es discuteix mai. Les propostes de Revisar les noves es refan si n'ha classificat un 15% (i 10) mes (`noves._apres`).
   - **La branca principal es `main`** (abans `claude/wonderful-rubin-rrzc53`). Les instal.lacions velles segueixen aquell nom:
     `sistema.passa_a_main` i `Actualitzar.bat` les canvien. El nom vell s'ha de quedar a GitHub (amb aquest codi o un de mes nou)
     fins que tots els ordinadors, tambe el de l'amic, s'hagin actualitzat un cop: si no, es queden sense actualitzacions sense dir res.

66. **Triar entre les de menys qualitat, un altre remix i noms sencers** (demanat per l'usuari, 27/12/2026; proves a
   `test_ronda18.py`):
   - **"Tornar a buscar" un REMIX = un ALTRE remix** (`qualitat.millors` -> `remixos.es_remix` / `busca_remixos`, la mateixa
     cerca que Remixos): mai el mateix (ni pel nom ni pel so: `empremta`). Grup "r:" amb `objectiu.canvia` = el que tens.
     "Aquesta" el posa a Remixos i el d'abans va a la paperera i a `ignorades.json` (`llistes.elimina`); "Tots dos" el conserva.
   - **Les descartades per qualitat no es perden**: `Baixada.guarda_fluixa` (i `opcions.passos(fluixes=)`) guarda les 3
     millors (`t["_reserva"]`), i si al final no n'hi ha cap de bona surten a Per triar amb `fluixa` ("menys qualitat"), mai
     triades soles. Nomes per kHz o kbps: les trencades i les d'una altra versio s'esborren. A Tornar a buscar,
     nomes si milloren la teva. `mides`: un fitxer que ja no ha passat no es torna a baixar.
   - El minim es llegeix a cada fitxer (`refresca`): es pot canviar a mitja feina. Els minims s'escriuen amb `%g` (19,5 sortia "20").
   - Baixant fitxers concrets, si no n'arriba cap en `SENSE_ARRIBAR` s, prou (abans 4 min). `d_un_altre`: titol i
     durada iguals pero el nom diu un altre artista.
   - `versio_de`/`remix_de` llegien "Fisher - Losing It - Radio Edit" com la versio de "Losing It" (i un remix escrit aixi
     passava per l'original).
   - **Noms sencers**: un sol lloc (`esTallat`, base.js) posa el text sencer al `title` de tot el que surti tallat, tambe a
     les caselles. No cal fer-ho a cada pantalla.

67. **La finestra mes senzilla** (demanat per l'usuari, 27/12/2026; proposta acceptada, en tres fases, totes fetes). Cinc pantalles (Inici, Revisar, Biblioteca, Llistes, Festa) + Configuracio; el cami es
   "Posa'm al dia" -> Revisar -> "Passar a la col.leccio". No es perd cap funcio.
   - **Fase 1 (feta; proves a `test_ronda19.py`)**: menu nou (`index.html`), **barra de baix** (`#act`, `pintaWidget`: nomes surt si hi ha feina), **Inici** (`queToca`: UNA cosa per fer; `.tres`
     xifres; "Per millorar la col.leccio"; els grafics plegats a `.com-es`) i **Revisar** (`noves.js`: Per triar a dalt i una fila per
     canco; `campNova`: posat si es clar, groc amb un tic si es dubtos, buit si falta). `obrePerTriar` ja no existeix: `mostra("noves")`.
   - Qualitat amb paraules (`khzPunt`: Bona / Justa / Baixa; els kHz en passar-hi el ratoli). (Els botons de la fila i els kHz a la taula: regla 69.)
   - "La vull igualment" (`igualment` a `noves.aplica`): nomes perdona la falta "qualitat". Abans no hi havia manera de passar-la.
   - Nomes s'escriuen les cancons que es passen i els camps que l'usuari ha tocat (regla 4).
   - "Per baixar" d'Inici = `llistes.ultima_comparacio()["n_falten"]` (una canco a dues llistes compta un cop) i `ja_no_falten` les resta en
     baixar-les: abans deia 41 quan en faltaven 26, i ho seguia dient despres.
   - **Fase 2**: regla 68. **Fase 3**: regla 69.

68. **Fase 2: la taula i la Posada a punt** (27/12/2026; l'usuari: "No m'agrada Revisar. Vull que s'assembli mes a
   Biblioteca"; proves a `test_ronda20.py`):
   - **Una sola taula** (`taula.js`) per a Revisar i Biblioteca. Cada pantalla li passa un adaptador `T` (`val`, `est`, `posa`, `marcada`,
     `estat`, `detall`...); no en facis una altra. `est` d'una cel.la: `prop` (proposat i clar), `dubte` (taronja + tic), `cal` (falta),
     `canviat`. Les files de "Per triar" son les primeres de Revisar i s'obren a sota de la fila (`S.grupObert`, `pintaPerTriar` amb una sola).
   - `pintaTaula` / `escrivint` / `refrescaFila`: mai tornar a pintar la cel.la on l'usuari escriu (les feines van trobant coses).
   - **El panell de la dreta es va treure** (l'usuari: "no m'aporta res"): NO el tornis a proposar. Tots els botons, a la fila (regla 69).
   - **Posada a punt** (`punt.js`): nomes engega les feines que ja hi havia (`miraQualitat`, `miraDuplicats`, `proposaGeneres`,
     `miraDades`, `llegeixMoure`), l'una darrere l'altra, sobre 2 Musica, i cada linia obre la seva pantalla amb el resultat. Qualitat,
     Duplicats, Dades d'Spotify i Noms (`VISTES.noms`) ja no son al menu: `DINS_DE` (base.js) deia on tornaven amb "‹" (canviat a la regla 71).
   - `etiquetar_proposa(paths=, parcial=True)`: nomes aquestes, traient resultats. `duplicats_aplica` torna `trets`: els grups que queden
     "Per mirar" no es perden en netejar els segurs.

69. **Fase 3: botons a la fila, buscador, Llistes, Festa i Configuracio curta** (27/12/2026; proves a `test_ronda21.py`):
   - **Files de Revisar i Biblioteca** (`taula.js`): `botonsFila` = vuit botons fixos, alineats a la dreta (`remixa: null` = forat, perque
     no ballin). El que cal decidir d'una canco (ja la tens, qualitat baixa) surt en una linia a sota (`T.detall` -> `tr.det`), no en
     un calaix. La caratula proposada, a l'esquerra del titol (`T.davant`). Les amplades van per `@container` (>=1180: una fila de botons;
     per sota de 960, dues de quatre): si toques una columna, mira-ho a 1000, 1100, 1200, 1320, 1500 i 1800 px.
     Per amagar una columna, amplada 0 i no `display: none` (els `colspan` de les linies de sota no quadrarien).
   - **Buscador** (`#dalt`, `lligaBuscador` a `cerca.js`; Ctrl+F): primer la teva musica (`cerca.cerca_meva`, de la memoria: uns ms, sense
     llegir carpetes) i, amb Intro, Spotify per baixar-la. `VISTES.cerca` = resultats + buscar-ne moltes + Soulseek directe.
   - **Llistes** son les d'Spotify, i "DJ + genere" (`mostra("llistes", "dj")`; al menu, regla 71) es on hi ha tambe l'editor
     de la llista de generes. `VISTES.generes` = nomes les propostes, i penja de la Posada a punt.
   - **Configuracio**: `#cf-curta` (7 linies) i la resta a "Opcions avancades" per seccions. Cada `data-k` surt UN sol cop a tota la pantalla.
   - **El reproductor i la barra d'activitat son files de la graella de `#app`**: no tapen mai el boto gran ni l'ultima fila.
   - En acabar, una feina ho diu a la barra de baix ("veure'n el resultat"); la notificacio nomes surt si la barra n'ensenya una altra.

70. **El boto d'Spotify** (report de l'usuari, 27/12/2026: "no funciona be"; proves a `test_boto_spotify.py`):
   - Buscava sempre pel NOM, encara que el programa sabes quina canco es: ara primer el `sid` del fitxer (sense cap consulta a
     l'API); pel nom nomes si no en te, amb el nom del fitxer (`nom=`: de vegades es l'unic lloc on diu de qui es el remix).
   - Feia sonar els DUBTES (`a_spotify`: un remix per l'original...) com si fossin la teva: ara `dubte` surt en taronja al reproductor.
   - Un "no trobada" es recordava fins a tancar el programa. Ara `_IDS` nomes guarda les trobades; `_TROSSOS`, els trossos d'una hora.
   - Finestra: `S.spCarrega` (la que s'espera: rodeta al boto, un segon clic no fa res) es una cosa i `S.spClau` (la que sona) una
     altra. Abans el segon clic parava la teva canco i, si no la trobava, la que sonava es quedava sense marcar. `estatSp`
     diu l'estat d'un boto; `clauSp` l'identifica pel fitxer. Si no la troba, l'avis obre la cerca a Spotify.
   - `sona()` en lloc de `audio().play()`: canviar de canco de pressa (AbortError) no es cap error.
   - Des de la sessio no s'arriba a open.spotify.com: `tros_embed` no s'ha provat contra la pagina de debo.

71. **Navegar i comparar** (demanat per l'usuari, 27/12/2026; proves a `test_ronda22.py`): amagar pantalles per fer el menu curt
   (regles 67-69) ho feia mes complicat. Ara:
   - **Totes les pantalles son al menu** (`index.html`): les eines, sempre desplegades a sota de Biblioteca (`a.sub`), i "DJ + genere" a sota de
     Llistes (ja no son pestanyes). NO n'amaguis cap: la prova ho mira. El mateix nom a tot arreu: `LLOCS` (base.js).
   - **Barra de dalt fixa** (`#dalt`): Enrere, "Biblioteca › **Duplicats**" i el buscador. Es l'unic `<h1>`; les pantalles ja no porten titol, nomes
     l'explicacio (`capEina`). `anotaLloc` / `pintaLloc`; una seccio de Configuracio tambe hi surt (`S.lloc.nom`).
   - **Enrere** (`tornaEnrere`; Alt+esquerra, boto del ratoli): torna a la pantalla d'abans i a l'alcada on eres. Tornar a la Posada a punt no la torna a engegar.
   - El que troba la Posada a punt surt al costat de cada eina del menu (`xipsPunt`).
   - Tots els .js comparteixen l'ambit global: un `const` repetit en dos fitxers deixa el segon sense carregar (una prova ho mira).
   - **"En tens una altra versio"** (Llistes): `altra_path`/`altra_dur`; una linia a sota amb "La teva" i "La de la llista" per escoltar-les i
     "Ja em va be la meva" (= ignorar-la). `botoText` = boto amb text que fa sonar una canco.
   - **L'estrella de "Preferides" es va treure**: nomes filtrava la vista i es confonia amb marcar-les, que es el que fa baixar. Es diu "Les que baixo" (no "Segueixo").

72. **Per triar: les dades, a simple vista** (demanat per l'usuari, 27/12/2026; proves a `test_ronda23.py`): cada opcio, i la teva, porten en
   columna la durada (amb la diferencia), els kHz (amb la paraula), els kbps i la mida (`pintaPerTriar` > `dades`, `khzDada`); la d'Spotify, la durada.
   Els botons, tots a la fila (escoltar, espectre, carpeta), sense "···". Aqui NO valen nomes les paraules (regla 67): son per comparar.
   - `opcions._completa` hi posa el que falta (tambe a les que es van desar abans), en registrar-les i a `per_triar(dades=True)`.
   - Un **"Redrum"** es un remix (`remix_de`): sortia com a "millor que la teva". "21 Savage - redrum" (el titol) no ho es.
   - Una **"Transition 95-125"** (canvia de BPM a mitja canco, per enllacar-ne dues) no es la mateixa versio: `text.es_transicio` (ha de dir de quants a
     quants BPM; "Transition" sol pot ser el titol o una carpeta). Ho miren `revisa_versio`, Tornar a buscar i Per triar.

73. **Spotify tanca la cerca unes hores** (report del 27/12/2026, 22:31: 95 de 854 cancons "sense buscar"; proves a `test_pausa_spotify.py`):
   - Un 429 amb un `Retry-After` llarg es desa a `spotify_pausa.json` (per app): fins aquella hora `Spotify.api` no fa cap cerca (`/search`; la
     resta segueix anant), i el missatge diu fins quan (`hora_de`). Abans hi tornava a cada intent sense dir l'hora.
     Les cerques van separades `CERCA_CADA` s a tot el programa.
   - Les que queden pendents (`dj_pendents.json`) es busquen SOLES quan es pot (`continuaDJ` a la finestra -> `dj_toca` -> feina `dj_continua`)
     i van a les llistes DJ que ja estiguin fetes. No torna a fer login ni ho prova mes d'un cop cada `REPOSA` s.
   - `connecta(scopes_necessaris=)` no mirava els permisos si ja hi havia un token: "Cancons que m'agraden" donava 403 "Insufficient client
     scope" i no demanava mai el permis. Llegir-la estalvia cerques: dona l'id exacte.

74. **Les que treu d'Spotify i encara te** (demanat per l'usuari, 29/12/2026; `nucli/tretes.py`, proves a `test_tretes.py`): cada `compara()` mira el que hi
   havia l'ultima vegada (`ultima_comparacio.json`) i ara no es a CAP llista marcada; i el que el programa havia posat a una llista DJ (`teves`) i ja no hi es
   (abans l'hi tornava a posar sense dir res). S'avisa (Inici, xip de Llistes) i ell decideix a `pintaTretes`; res marcat, res s'esborra sol.
   - Es compara per FITXER: canviar de llista o d'edicio no es treure-la. Una llista que no s'ha llegit sencera, o que ha desmarcat, no compta.
   - Eliminar-la des d'aqui NO la posa a `ignorades.json` (si l'hi torna a posar es que la vol), menys si encara es a una llista que baixa (`cal_ignorar`).
   - `S.tretes` son aquestes; les llistes acabades de desmarcar son `S.desmarcades`.
   - L'usuari vol passar-ho tot a UNA llista d'entrada i que el programa reparteixi a les DJ. La d'entrada no s'ha de buidar mai (es la llista del que te).

75. **Punxar** (demanat per l'usuari, 30/12/2026: incloure-hi sencera la guia «Cabina FLX4», que abans era una pagina web i s'ha abandonat; proves a
   `test_sets.py`, `test_punxar.py` + `prova_seleccio.js`, `test_practica.py`). Res de webs, iframes ni sincronitzacions: el programa n'es l'unica versio.
   - **Sets**: `sets.pistes` = 2 Musica SENSE les copies de la festa, amb el genere i subgenere de la llista de l'usuari (`mapa_etiquetes`); com es mescla (llati, 4x4, pop) surt de
     les seves FAMILIES (`_tipus`), mai de les paraules del nom.
   - **+1 nomes a l'ultim lloc** (regla 65): ni el generador, ni les alternatives, ni el buscador, ni moure la poden posar enlloc mes. El generador tampoc no posa dues versions de
     la mateixa canco (`c` = `clau_canco(versio=False)`); a ma, si que es pot.
   - **BPM, to i estrelles**: NOMES de l'xml que exporta el rekordbox, a `bpm_rekordbox.json`, per ruta (`clau_ruta`: NFC, barres, minuscules) i, si no, pel nom del fitxer si es unic i
     dura el mateix. Mai a les etiquetes (regla 4). El `rekordbox.xml` del programa es rebutja (per la ruta i per PRODUCT Name="Musica"). Sense BPM tot ha de funcionar igual.
   - **Fitxers que canvien de lloc**: qui mou, reanomena o SUBSTITUEIX un fitxer ha de cridar `biblioteca.mou_fitxer`, `reanomena_prefix` o `segueix(vell, nou)`; `desa_cau` ho passa als sets i als
     BPM (`sets.segueix_moguts`). Si s'ha mogut per fora es troba pel `sid` o pel nom (`_Busca`, mateixa versio). Si no hi es, `falta: True`: es diu i no falla. Amb el disc desconnectat, no es marca res.
   - `rekordbox.xml`: carpeta "Sets", en l'ordre del set (`sets.per_rekordbox`). El rekordbox no el rellegeix sol: cal tornar a importar la llista (dit a la pantalla). Tambe `.m3u8`.
   - **Simulador**: tot sintetitzat. `PxMotor.alSonar` pausa el reproductor, l'event `play` de l'`<audio>` atura el simulador, i `obrePantalla` crida `pxAturaMotor`.
   - **Noms**: a js, tot es `px...`/`Px...`; a css, tot penja de `.px` (una prova ho mira). EXEMPLE nomes es per als dibuixos de Triar cancons. Els ids de `PLA` i `TECNIQUES` es desen: no els canviis.
   - `mostra("mescles", id)` i `mostra("triar", forma)`; un boto amb `data-mescla`/`data-forma` hi porta. «Punxar» al menu obre Sets.
   - El menu ja te 21 entrades: s'estreny sol per alcada (890 i 760 px). Si n'hi afegeixes una, comprova que a 700 px d'alcada hi caben totes.

## Coses externes que canvien

- **Spotify, febrer 2026**: `/playlists/{id}/tracks` -> `/items` (items sota
  `item`, no `track`); les llistes que no son teves no deixen llegir les
  cancons (403) -> es llegeix `open.spotify.com/embed/playlist/ID` (max 100).
  L'app de desenvolupament ha de tenir un propietari amb Premium.
- **sockseek** (fiso64): l'usuari tenia la 3.x; la 4.0 es beta. Les opcions
  que fem servir (`-c -o -s -n -v --format --min-bitrate --banned-users
  --print json-all`, entrada CSV i `slsk://`) existeixen a les dues. La 4.0 ja
  no prefereix mp3 per defecte: per aixo el .conf temporal porta
  `pref-format = mp3`. El JSON de `--print` es PascalCase (`User.Username`,
  `File.Filename`...).
- **pywebview 6.2.1** a Windows fa servir WinForms + WebView2 (pythonnet).
  pythonnet pot anar per darrere de les versions noves de Python: per aixo
  `Preparar.bat` prefereix 3.12/3.13.

16. **Mode festa** (decidit amb l'usuari): una carpeta per festa (data), minim
   192 kbps (prefereix 320), les que ja tens no es baixen pero surten a la llista
   de la festa del rekordbox.xml (node "Festes"). Mentre corre es una feina
   exclusiva: les altres baixades esperen. El rekordbox NO rellegeix el XML sol:
   l'usuari ha de fer Importar a la llista de la festa (esta explicat a la pantalla).
17. **Tancar la finestra** (regla 42: amb safata, s'amaga i tot continua). Sense
   safata o amb el segon pla desactivat, amb una feina en marxa `main._en_tancar` pregunta
   (MessageBox) i torna False per no tancar. **Notificacio de Windows** en acabar
   una feina de mes d'un minut si no mires el programa (`api._avis_fi`) i per a
   cada peticio de la festa que arriba.

## Pendent / idees

- No s'ha pogut provar a Windows des de la sessio on es va escriure (Linux):
  la identitat de la finestra a la barra (ronda 2), la tasca programada, el
  toast, la pregunta en tancar (`events.closing` retornant False) i el mode
  festa amb sockseek i Spotify de debo estan escrits pero no executats. La ronda 1 l'usuari la va provar: la
  finestra funcionava pero a la barra sortia el Python.
- Punxar (regla 75), sense provar a Windows ni amb el rekordbox de debo: les rutes de l'xml que exporta el rekordbox 7, importar la carpeta "Sets",
  la finestra de desar el `.m3u8` i el so del simulador dins del WebView2.
- **Base compartida amb Fotos** (xexifm/fotos): aparcada per l'usuari (13/12/2026).
  Comparat: `feines.py` gairebe igual (Fotos no te les hores als reports), `instancia.py`
  nomes canvia el port, mig `sistema.py` i la part comuna de la finestra (Activitat,
  reports, toasts, configuracio, estil). Quan es reprengui cal: un repo nou per a la base
  (el crea l'usuari), permis per fer commits a `fotos` i decidir privat/public (privat =
  l'amic no pot instal.lar sense invitacio).
