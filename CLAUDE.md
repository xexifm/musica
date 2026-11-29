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
- `MUSICA_DADES` canvia la carpeta de dades (les proves la posen a un temporal).

## Arquitectura

| Fitxer | Que fa |
|---|---|
| `app/main.py` | Entrada. Instancia unica (port 47821), `--auto`, `--crea-acces`, AppUserModelID. |
| `app/api.py` | Metodes que crida la finestra. Taula `FEINES`: tipus -> (titol, funcio, exclusiva). |
| `app/nucli/feines.py` | Feines en segon pla (registre, progres, aturar) i reports. Nomes UNA exclusiva alhora. |
| `app/nucli/accions.py` | Porta d'entrada (nomes reexporta). Cada tasca te el seu modul: `comu` (utilitats), `llistes`, `baixar` (+ resultat a ma, baixada programada), `remixos`, `qualitat`, `etiquetar`, `duplicats`, `cerca`, `diagnostic`, `festa`. Les que eren "s/n per consola" son PROPOSAR -> finestra -> APLICAR. |
| `app/nucli/festa.py` | Mode festa: bucle que mira una llista compartida, baixa les peticions (>=192, sense kHz) a `2 Musica\Festa\<data>` amb genere "Automatic", estat a `festa.json`. |
| `app/nucli/config.py` | `%LOCALAPPDATA%\Musica\config.json` (versio 3: `carpetes.base` + derivades). Secrets DPAPI. Migracions v1 i v2 i importacio del sistema antic. |
| `app/nucli/organitza.py` | Reorganitzar carpetes (pla -> aplicar), Biblioteca (`per_moure`: 1 Noves + 2 Musica, editor d'etiquetes, MOURE a la col.leccio), `rekordbox.xml`. |
| `app/nucli/reproductor.py` | Servidor local (127.0.0.1, port aleatori, Range) que passa l'audio a l'`<audio>` de la finestra. Nomes fitxers registrats. |
| `app/nucli/text.py` | Normalitzacio (kt, keys_from, atoks, puntua). Copiat del musica.py antic. |
| `app/nucli/biblioteca.py` | Escaneig amb memoria cau (mtime+mida), index, tauler. Desa tambe els kHz. |
| `app/nucli/spotify.py` | Login, llistes, "m'agraden", cerca. Fallbacks per al febrer 2026 (vegeu sota). |
| `app/nucli/soulseek.py` | sockseek: .conf temporal, lot CSV, `--print json-all`, enllac `slsk://`, millor font. |
| `app/nucli/soundcloud.py` | Nomes descarregues obertes (`/tracks/{id}/download`). Mai streaming. |
| `app/nucli/espectre.py` | Tall de frequencies (copiat tal qual del sistema antic) + espectrograma (substitueix l'Spek): JPEG 1600x1024 NOMES amb les dades (mitjana per columna, FFT 4096, 4:4:4); els eixos, les linies del tall i el cursor els dibuixa la finestra (`mostraEspectre` a `base.js`) perque surtin nitids. |
| `app/nucli/sistema.py` | Windows: processos sense finestra, Mp3tag (opcional), tasca programada, toast, .lnk, identitat de la finestra a la barra, git. |
| `app/web/` | La finestra: `index.html`, `estil.css` i `js/` (vanilla, sense dependencies, un fitxer per pantalla; `base.js` primer i `arrencada.js` l'ultim, comparteixen l'ambit global). |

## Regles

1. **Cap ruta fixa.** Tot el que es de l'ordinador va a la configuracio. Les
   carpetes buides es deriven de la base (vegeu la regla 7).
2. **Tot proces fill amb `sistema.popen/run`** (CREATE_NO_WINDOW): el programa
   corre amb pythonw i, si no, cada ffmpeg/git/sockseek obre una consola.
3. **Els `.bat` en ASCII pur i CRLF** (`.gitattributes`). Amb accents es trenquen.
4. **Album (energia +0..+4) i Genere no els omple mai el programa**; BPM i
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
   dins. Mp3tag es opcional. Nicotine+, Spek i la "Safata" es van treure a
   peticio de l'usuari (ronda 2): no els tornis a posar.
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

20. **Botons** (estandard, ronda 4): a cada fila nomes icones i sempre
   `botonsFitxer` (base.js) en aquest ordre: Escoltar, Spotify, Espectre, Tornar
   a buscar, Mp3tag, Carpeta. Accio principal: `.btn.prim.gran` a la
   `barra-accio`; secundaries `.btn`; `.btn.fantasma` nomes Marca/Desmarca
   (`botonsMarca(id, curt)`, petits) i tancar/descartar; `.btn.perill`
   aturar/esborrar; la configuracio de cada eina, `.ico.vora` a la capcalera.
21. **Spotify**: el boto obre `#sp-panell` amb l'embed d'Spotify (30 s sense
   login; WebView2 no te el DRM per a la canco sencera) i "Sencera al meu
   Spotify" fa `PUT /me/player/play` (cal Premium i els scopes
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
27. El reproductor d'Spotify es una targeta al lateral, damunt de la finestreta
   d'Activitat (`#sp-panell`, embed compacte de 80 px); el menu no te barra de
   desplacament.

28. **Inici** (ronda 6, redissenyat a la 7) es un quadre de comandament: el cami
   en 3 targetes (`.cami`/`.pas`; la del primer pas pendent porta "Ara toca"),
   les carpetes (`.carp`) i grafics (`.cols` energia i decades, `.bars` la resta)
   on cada barra crida `api.cancons_grup(on, camp, valor)`. `pendentsCami()`
   (inici.js) decideix que toca i el fan servir Inici i els xips del menu
   (`actualitzaXips`, arrencada.js); els grups els fa
   `biblioteca.grup_de` (la mateixa funcio compta i filtra). "Etiquetes" es diu
   **Dades d'Spotify** (la vista segueix sent `etiquetes`). Duplicats accepta
   diverses carpetes (`quina` pot ser una llista).

29. **Selector de carpetes** (un de sol, ronda 6): `triaCarpetes(clau, defecte,
   comptes)` + `lligaTriaCarpetes` + `carpetesTriades` (base.js). Fitxes que es
   marquen (diverses) i "Una altra..." per afegir carpetes de l'ordinador; es
   recorda per pantalla (localStorage). El nucli rep llistes: `comu._arrels` i
   `comu.fitxers_de` (sense repetir Remixos dins de 1 Noves). Biblioteca hi suma
   les carpetes externes (`per_moure(altres=...)`, lloc "altra").

30. **Disseny "Cabina"** (ronda 7, proposat i aprovat a Claude Design): tokens a
   `:root` d'`estil.css` (superficies `--fons/--sup*`, text, un sol accent
   `--grad`, estats amb fons `--ok-f`..., energia `--e0..--e4`, espais `--s*`,
   radis `--r*`). Pensat per a **1056x688 px CSS** (1320x860 al 125%) i
   funciona fins a 800x528 (el minim al 125%: menu nomes d'icones). Peces comunes
   a base.js: `capEina` (capcalera d'una linia), `estatXip(estat, text)` (en marxa,
   a la cua, fet, error, aturat: color + icona), `khzBarra` (un color i la ratlla
   del minim). La `barra-accio` es enganxada a baix (`sticky`) i, si es l'ultim
   bloc, baixa fins a baix de tot. Llistes i Activitat son vistes "plenes"
   (`vista().classList.add("plena")`, `mostra()` ho treu): panells que desplacen
   per separat. El reproductor es una franja fixa a sota (`body.amb-rp` escurca
   `#app`). Toasts a baix a la dreta, com a molt 3. A Biblioteca l'energia es
   posa amb 5 botons (un clic; clicar l'actiu el treu): es un input de l'usuari,
   no una proposta. Les captures (`proves/ui/captures.js`) fan tambe `-125` i
   `-minim`.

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
17. **Tancar la finestra** amb una feina en marxa: `main._en_tancar` pregunta
   (MessageBox) i torna False per no tancar. **Notificacio de Windows** en acabar
   una feina de mes d'un minut si no mires el programa (`api._avis_fi`) i per a
   cada peticio de la festa que arriba.

## Pendent / idees

- No s'ha pogut provar a Windows des de la sessio on es va escriure (Linux):
  la identitat de la finestra a la barra (ronda 2), la tasca programada, el
  toast, la pregunta en tancar (`events.closing` retornant False) i el mode
  festa amb sockseek i Spotify de debo estan escrits pero no executats. La ronda 1 l'usuari la va provar: la
  finestra funcionava pero a la barra sortia el Python.
