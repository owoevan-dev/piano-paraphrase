<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <strong>Español</strong> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>Tu canción para piano solo, de sencilla a florida.</strong></p>

Dale a piano-paraphrase una melodía con sus acordes y un nivel, del 1 para las manos de un principiante al 5 para las de un concertista. Arregla la canción entera para dos manos y escribe una partitura con dinámicas, pedal, ligaduras, cifrado de acordes y digitación, un archivo MIDI, un informe en palabras sencillas y el plan que hay detrás de las notas: una fila por frase, que puedes cambiar y volver a tocar por tu cuenta o con tu agente.

Lee lead sheets, MusicXML, MIDI y proyectos de [music-skill](https://github.com/owoevan-dev/music-skill): notas, no grabaciones. Cada nota que escribe sale de reglas que se pueden leer. No lleva ningún modelo de audio ni red neuronal, y la misma canción con los mismos ajustes y la misma semilla da las mismas notas.

Es una [Agent Skill](https://agentskills.io), así que puedes pedirlo todo con palabras sencillas. También funciona a mano y como plugin de music-skill.

**Experimental hasta la 1.0.** Las opciones, el formato del plan y las notas que da un nivel aún pueden cambiar, así que guarda los archivos de una versión que te guste. Las comprobaciones se basan en límites medidos de la mano, pero no sustituyen a un pianista: prueba la partitura al piano antes de enseñarla, tocarla en público o imprimirla.

<p align="center">
  <img src="docs/images/plain-to-florid.png" alt="Cuatro compases de Greensleeves en partitura de piano, tres veces: en los niveles 1, 3 y 5" width="900">
</p>
<p align="center"><sub>Los mismos cuatro compases de Greensleeves en los niveles 1, 3 y 5, tomados de las partituras que escribió.</sub></p>

## Escuchar

Cada versión es lo que escribió una sola orden `auto`: no se cambió a mano ninguna fila del plan ni ninguna nota. Sus partituras, archivos MIDI, planes e informes están en [examples](examples).

| Canción | El original | Para piano solo |
|---|---|---|
| **Greensleeves**, una melodía tradicional con sus acordes | [lead sheet](skills/piano-paraphrase/examples/greensleeves.lead.txt) | nivel 1: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/greensleeves-1.mp3) · [partitura](examples/greensleeves/setting-1/arrangement.pdf)<br>nivel 3: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/greensleeves-3.mp3) · [partitura](examples/greensleeves/setting-3/arrangement.pdf)<br>nivel 5: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/greensleeves-5.mp3) · [partitura](examples/greensleeves/setting-5/arrangement.pdf) |
| **Noon Comes Down the Canyon**, indie rock y folk-pop para banda | [MP3](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3) | nivel 3: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-3.mp3) · [partitura](examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf)<br>nivel 5: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3) · [partitura](examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf) |
| **Neon Cloverleaf**, synthwave | [MP3](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3) | nivel 3: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/neon-cloverleaf-3.mp3) · [partitura](examples/neon-cloverleaf/setting-3/arrangement.pdf) |
| **A Braid of Three Roads**, un tema de fantasía de color celta | [MP3](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3) | nivel 4: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/a-braid-of-three-roads-4.mp3) · [partitura](examples/a-braid-of-three-roads/setting-4/arrangement.pdf) |
| **The Haystack Beacons**, música de tráiler para gran orquesta | [MP3](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3) | nivel 5: [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/the-haystack-beacons-5.mp3) · [partitura](examples/the-haystack-beacons/setting-5/arrangement.pdf) |

Greensleeves es tradicional. Las otras cuatro canciones son [ejemplos de music-skill](https://github.com/owoevan-dev/music-skill/tree/main/examples), que también tocó aquí el piano. Esas canciones, todas las versiones para piano y las grabaciones son [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

## Inicio rápido

1. **Instálalo.** En Claude Code:

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   En Codex CLI: `codex plugin marketplace add owoevan-dev/piano-paraphrase` y luego `codex plugin add piano-paraphrase@piano-paraphrase`. Otros agentes: `npx skills add owoevan-dev/piano-paraphrase`. Solo necesita Python 3.10 o posterior. [Otras formas](#instalación).
2. **Pide una versión** con palabras sencillas y el archivo de tu canción:

   > Arregla song.mid para piano solo, para alguien de nivel intermedio.

   > Haz más suave la segunda estrofa y deja el último estribillo como está.
3. **Abre la partitura**, `arrangement.musicxml`, en MuseScore u otro programa de notación, o el archivo MIDI en un DAW.

## Qué hace

- **Primero un plan.** Una fila por frase: cómo se trata la melodía (notas sueltas, sextas, octavas, acordes, locked hands...), qué hace la mano
  izquierda (un acorde tenido, un bajo de Alberti, un walking bass, stride...), los pasajes rápidos que enlazan las notas, cómo la fila lleva a la siguiente, volumen,
  tiempo y pedal, y el motivo de cada elección en palabras.
- **Notas que un pianista puede tocar.** Un modelo de la mano (alcance, velocidad, cuánto debe quedar pulsada una tecla) decide qué cabe en el nivel
  elegido; lo que no cabe se quita, primero la nota menos importante. La melodía y el bajo de un acorde nunca se quitan; un
  salto de la melodía demasiado rápido para la mano de ese nivel también se queda, y el informe lo cuenta.
- **Comprobaciones.** La melodía completa y audible, el alcance, una tecla una nota, ningún silencio no deseado, un registro grave claro, nada que
  choque con la melodía, las notas que definen cada acorde (y, en los acordes de jazz, cada tensión escrita), la melodía delante, un pedal limpio.
  Un fallo se muestra con sus compases y lo que hay que cambiar.
- **70 técnicas**, cada una con su ficha: los compases, niveles y tempos para los que está hecha, de dónde viene y el patrón que debe estar en las
  notas finales para que cuente.

## Instalación

Funciona donde tu agente pueda ejecutar Python 3.10 o posterior, y no necesita nada más.

**Claude Code** (recomendado):

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

**Otros agentes**: `npx skills add owoevan-dev/piano-paraphrase`, o copia la carpeta `skills/piano-paraphrase` en la carpeta de skills de tu agente (la de Claude Code es `~/.claude/skills/`, la de Codex `~/.codex/skills/`).

**Como plugin de music-skill** (0.14 o posterior), para usarlo sobre un proyecto de music-skill. Un plugin de este tipo se ejecuta con tus propios permisos, por eso music-skill solo lo activa con `--code`:

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

La versión queda en `out1/version`. `arrange` acepta las opciones de `auto` (abajo) y, cuando no hay proyecto, `--song=`; `build` acepta `--plan=`, un plan que hayas cambiado. Un plugin se ejecuta en su propia carpeta: da cada archivo con su ruta completa.

**A mano**: la orden es `python <carpeta de la skill>/scripts/piano.py` (`python3` en la mayoría de los sistemas macOS y Linux); ejecútala desde tu propia carpeta, donde están tus canciones y carpetas de salida. Comprueba la instalación con `python <carpeta de la skill>/scripts/piano.py doctor`: muestra la versión de Python, compara cada archivo con `MANIFEST.sha256` y hace el arreglo de una canción de ejemplo.

Lee los archivos que nombras, escribe solo en la carpeta que nombras (`doctor`, en una temporal que luego borra), nunca encima de un archivo que ya esté, y no tiene código de red: [PRIVACY.md](PRIVACY.md).

## Uso

Lo habitual es **primero automático, luego ajustar**. Con el ejemplo que trae el paquete:

```text
python <carpeta de la skill>/scripts/piano.py auto  <carpeta de la skill>/examples/greensleeves.lead.txt 3 out1
        un plan, sus notas, los archivos y el informe (lee out1/report.txt y luego out1/plan.json)
python <carpeta de la skill>/scripts/piano.py build <canción> out1/plan.json out2
        el plan tal como lo cambiaste, tocado de nuevo, cada fila como está escrita (una técnica que las manos no pueden sostener ahí cede su lugar, y el informe lo dice)
python <carpeta de la skill>/scripts/piano.py auto  <canción> 3 out3 --plan=out1/plan.json --seed=2
        un plan automático nuevo que conserva las filas marcadas con "lock": true
```

Una fila solo puede pedir lo que la ficha de su técnica permite en el nivel del plan (`floridness`, de 1 a 5, al principio de plan.json), en el
compás de la fila y a su tempo; cualquier otra cosa se rechaza antes de tocar una nota, mostrando lo que la fila permite en su lugar. Para una
técnica de un nivel más alto, sube `floridness`. Si el plan tiene además `settings` (una canción con otras partes, o alguno de los cuatro ajustes de abajo), sube con él `settings.floridness`;
lo que las manos pueden hacer lo decide entonces `settings.difficulty`, y una pieza que añade compases (una introducción, una cadencia, un final) se rige por `settings.freedom`.

El plan automático elige también la forma: una melodía que llega sola (una parte) y dura menos de 75 segundos se toca dos o tres veces, sencilla
la primera y más fuerte la última, y un plan puede añadir una apertura, un pasaje o una cadencia hacia el punto culminante, y un final; la línea
`form:` del informe da los compases de la canción en el orden en que se tocan. En plan.json puedes quitar una fila (sus compases ya no se tocan ahí; el
informe nombra los que ninguna fila toca) o añadir una.

Cada versión va a una carpeta nueva: una carpeta que ya tiene una versión nunca se sobrescribe. `lock` es para `auto --plan`; una fila
bloqueada se vuelve a encontrar por sus compases y por cuántas veces han aparecido ya (una canción tocada dos veces tiene dos filas con los
mismos compases). Una fila bloqueada para la que el plan nuevo no tiene sitio se rechaza, nombrando la fila. En una canción con otras
partes, una fila bloqueada conserva las que tomó, también con `build`.

Puedes decir lo que quieres antes del plan automático, en un archivo pequeño (`--wishes=wishes.json`):

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`: `all`, `peak` (cada fila del punto culminante), `section:<nombre>` (todas las secciones con ese nombre, cada vez que se tocan, lleven o no un número detrás: `section:chorus` abarca chorus1 y chorus2 a la vez; una segunda sección con el mismo nombre en la canción es `<nombre> 2`, una tercera `<nombre> 3`, y un nombre con su número señala solo esa) o `bars:<primero>-<último>` (los compases de la canción, contados como se tocan: una anacrusa es el compás 1, y las repeticiones de una partitura MusicXML cuentan cada vez; el informe los muestra junto a cada fila, y da los números impresos donde difieren).
- Lo que un deseo pide: `tune` (un tratamiento de la melodía), `left` (una figura de la mano izquierda), `quiet` (true), `strong` (true: más fuerte de lo previsto, con las filas en el orden de fuerza que tenían) o `energy` (de 0 a 1). De dos deseos para la misma fila vale el último.
- Un deseo que no nombra ninguna fila, una clave o un nombre desconocidos, o una `energy` fuera de 0 a 1 se rechazan, mostrando lo que hay. Los deseos
  que no se pueden cumplir aparecen en el informe, fila por fila, con el motivo.

La carpeta de salida contiene:
- `report.txt`: el informe, en inglés sencillo (qué se leyó, las comprobaciones con lo que hay que cambiar, los deseos y bloqueos, las reparaciones
  hechas por el camino, la forma, las filas); `report.json` tiene lo mismo y más.
- `plan.json`: el plan, una fila por frase.
- `arrangement.mid`: las dos manos en MIDI.
- `arrangement.musicxml`: la partitura, para MuseScore u otro programa de notación: dos pentagramas con armadura, silencios y como mucho dos voces
  por mano; dinámicas, el pedal, ligaduras, los cifrados y los nombres de las secciones de la canción; y digitación donde un pianista la necesita
  (`--fingering=all` imprime la de cada nota salvo en los adornos, `--fingering=none` ninguna, en `auto` y `build`). Todas las notas de la versión están en ella, en el
  lugar que espera quien lee, como mucho a un octavo de pulso de donde se tocan (un acorde arpegiado va junto bajo su signo, los adornos antes de su nota, y las
  corcheas con swing se escriben iguales, desde 0.58 bajo la palabra Swing).
- `arrangement.json`: cada nota, como datos (sus campos `row` cuentan desde 0; plan.json y el informe, desde 1).
- `song.json`: un proyecto de music-production de la versión para piano.

Para oírla, con [music-skill](https://github.com/owoevan-dev/music-skill) instalado (su skill y su formato de proyecto se llaman music-production):

```text
python <carpeta de la skill>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<su config.json> [--draft]
```

El audio queda en `out1/render/preview.mp3`, con `master.wav` y `master.flac` al lado (con `--draft`, sin FLAC); la skill de música puede dejar también una carpeta `cache` en
`out1`.

## Un lead sheet

Un archivo de texto: unas líneas de cabecera y luego una línea por compás, con sus acordes y sus notas. Como en `examples/greensleeves.lead.txt`:

```text
title: Greensleeves (traditional, 16th century)
meter: 6/8
tempo: 88
section: pickup 1
Am     | r/2.5 A4/.5
section: verse 2
Am     | C5/1 D5/.5 E5/.75 F#5/.25 E5/.5
G      | D5/1 B4/.5 G4/.75 A4/.25 B4/.5
```

- `meter:` como `4/4`, `6/8` o `7/8 = 2+2+3` (la agrupación de los pulsos); `tempo:` negras por minuto. Ambas pueden ir también entre compases:
  rigen desde el compás siguiente.
- `swing: 0.67` alterna una corchea larga y otra corta: la primera de cada par ocupa 0,67 de su duración (0.5 es igual, 0.8 lo máximo). Las notas se escriben iguales.
  `swing: 0.6 16ths` da swing a las semicorcheas, las únicas que pueden llevarlo en 6/8 y 12/8. También puede ir entre compases: tras `swing: 0.5` las notas vuelven a ser iguales, y la primera línea repetida les devuelve el swing (una canción tiene un solo swing).
- `section: <nombre> <compases>` da nombre a los compases que siguen.
- Un compás: sus acordes, luego `|`, luego sus notas. Un acorde dentro del compás lleva su pulso, contado desde 1 en negras: `C G7@3` (en 6/8, `@2.5` es la cuarta corchea). Una nota es su altura y
  su duración en negras (`C5/1.5`, un tercio `C5/1/3`); `r/1` es un silencio. Un compás puede tener menos negras de las que indica `meter:` (termina en silencio).
  Su última nota puede seguir sonando tras la barra de compás, mientras el compás siguiente calla; una nota o un silencio que empezaría después del
  final del compás se rechaza, nombrando su línea.

## MusicXML y MIDI

- La melodía: la parte que nombres con `--tune=<parte>` (en MusicXML, `--tune=P1:2` nombra una sola de sus voces); si no, en MusicXML la voz con letra; si no, la parte cuyas notas más se parecen a una melodía, compás a compás
  (cuentan nombres como Melody, Vocal o Lead), de modo que puede pasar de una parte a otra y volver. En una canción de pocas partes suele acertar; en un arreglo grande cuya melodía pasa por muchos instrumentos, algunos pasajes saldrán de una parte equivocada. El informe dice qué parte la lleva y de dónde a dónde. De una parte que
  también toca acordes, como un piano en una sola pista, se toman las notas más altas que no son del acompañamiento. De una partitura de una o dos partes sin letra se toma la voz de la primera que queda arriba en la mayoría de los compases, y otra donde esa calla. Un archivo que solo
  tiene acordes suele rechazarse, nombrando sus partes; pero las notas más altas de los acordes, o una parte que se mueve mientras suenan (un bajo, por ejemplo), pueden tomarse como melodía, y el informe dice qué parte tomó.
- Los acordes: el cifrado de MusicXML (`<harmony>`); en MIDI, los eventos de texto del flujo que nombres con `--chords=<pista:tipo>` (tipo:
  `markers`, `lyrics`, `text` o `cues`, los cue points), si no los de una pista llamada `chords` o `harmony`, y si no los del único flujo que tenga acordes. Sin ninguno,
  se reconocen a partir de las notas. Un archivo cuyos acordes podrían venir de dos flujos se rechaza, nombrando los flujos. Un flujo que podría contener tanto acordes como nombres de sección (nombres cortos como C F G7 C) no se toma por sí solo: si ningún otro flujo contiene acordes, el archivo se rechaza nombrando ese flujo, y tú lo confirmas, por ejemplo con `--chords=0:cues`.
- Un proyecto de music-production (`song.json`) da su melodía y sus acordes; `--tune` nombra otra parte.
- Swing: una partitura lo dice con la palabra Swing o Shuffle (desde ahí hasta la palabra Straight), un proyecto con el `performance.swing` de sus partes, y un archivo MIDI con
  contratiempos (doce como mínimo) que llegan tarde de principio a fin. La versión lleva swing en las dos manos.

## Los niveles

| nivel | las manos | lo que se oye |
| --- | --- | --- |
| 1 | de principiante: una o dos notas a la vez, movimientos lentos | la melodía sola o con terceras, sextas u octavas, un acorde tenido o suavemente arpegiado debajo |
| 2 | de nivel intermedio inicial | terceras y sextas, acordes arpegiados sencillos, algunos pasajes cortos |
| 3 | de buen aficionado | octavas y acordes en la melodía, bajos de Alberti, de nocturno y walking bass, pasajes y enlaces |
| 4 | de intérprete avanzado | locked hands, pasajes en octavas, manos alternándose por el teclado, una cadencia |
| 5 | de concertista | texturas en capas y acordes martilleados, la melodía en una voz interior, grandes pasajes de lucimiento |

La ficha de cada técnica dice desde qué nivel se toca; algunas empiezan más abajo que la fila donde se nombran aquí (acordes martilleados en 4, la
melodía en el medio desde 2, locked hands desde 3).

## Las otras partes de la canción, y cuatro ajustes en vez de uno

Una canción con otras partes además de la melodía (un proyecto de music-production, un MusicXML o un MIDI con banda) se arregla con ellas por defecto. Lee cada parte en cada sección y en cada fila (una duplicación de la melodía, una segunda voz, acordes en un ritmo, acordes tenidos, una figuración, un riff, una línea propia, el bajo, los golpes de bombo y caja, los redobles y los acentos de la batería) y el piano los incorpora, cada uno desde su propio nivel: la mano izquierda conserva la figura que eligió el plan y la llena con la batería, el bajo, la figuración o los acordes tenidos de la canción; la mano derecha dobla la melodía en octavas donde una parte la dobla, rasguea al ritmo de la guitarra bajo la melodía, toca la segunda voz o la contramelodía, y los acentos y redobles de la batería. Cada nota tomada de una parte la nombra en arrangement.json (la batería entera como `drums`) y, cuando equivale a una de sus notas, también esa nota. `--parts=none` no incorpora ninguna de estas partes: el bajo y la batería de la canción solo guían entonces a la mano izquierda (los bajos de los acordes y las figuras `line` y `kit`); `--parts=double,comp,drums,bass,counter` (cualquiera de ellas) toma solo esas. Un archivo MIDI tocado en vivo o humanizado se arregla como se pensó: cada nota en la semicorchea o el tresillo de corcheas cercano, y una más libre en su propio momento.

```text
python <carpeta de la skill>/scripts/piano.py auto  <canción> out4                        cada ajuste estimado a partir de la canción, con su razón
python <carpeta de la skill>/scripts/piano.py auto  <canción> 3 out5 --difficulty=2       todo en 3, solo la dificultad en 2, más fácil para las manos
python <carpeta de la skill>/scripts/piano.py auto  <canción> out6 --preset=5 --form=own  lo más lleno, en la forma propia de la canción (nada añadido)
```

| ajuste | de 1.0 a 5.0 | qué decide |
| --- | --- | --- |
| `--difficulty` | el trabajo de las manos | la velocidad y el alcance del modelo de la mano, la velocidad de los pasajes |
| `--floridness` | la textura | qué fichas y texturas, cuán brillante |
| `--freedom` | qué se añade | una introducción, un pasaje o una cadencia hacia el clímax, una repetición de la última frase, un final, el motivo de la melodía de nuevo |
| `--arc` | la dinámica | la amplitud de la dinámica, y el pasaje tranquilo |

`--preset=3` fija los cuatro, y también un simple `3` en una canción con otras partes. Una melodía sola (o una canción con `--parts=none`) se arregla con un simple `3` como un único nivel, salvo que lo acompañe una opción de esta sección; con una melodía sola, también un plan anterior con `settings`. Un control nombrado por sí solo tiene prioridad; sin nivel y sin `--preset`, uno no nombrado se estima a partir de la canción. Además, `--hand=octave|ninth|tenth` (el acorde más amplio que toca una mano), `--form=own` (la forma propia de la canción una vez: nada añadido, una melodía corta no se repite) y `--colour=on` (cuando vuelve la sección con más filas, como mucho dos de sus cadencias con una sustitución tritonal o la subdominante menor (iv), donde la melodía encaja; desactivado por defecto). El informe dice cada ajuste y su razón, una línea por sección y una por fila de lo que hace cada parte allí, y cualquier lugar que siga siendo demasiado para una mano. Entre dos acordes de una misma mano queda el tiempo que el brazo necesita en la dificultad elegida. Si `--floridness` pide más de lo que unas manos con esa `--difficulty` pueden sostener en esta canción, o si un valor más bajo da más notas a esas manos, cede de medio en medio punto, como mucho hasta el valor de la dificultad (si está por debajo de la dificultad, medio punto como mucho). El informe dice con qué valor se tocó y por qué.

## Límites

- Conserva la melodía nota por nota; no compone una nueva. (Las notas de menos de 60 ms, demasiado cortas para ser intencionadas, pueden omitirse, como mucho una por cada cien notas de la melodía; el informe las cuenta.)
- No puede saber si una versión es bonita. Las comprobaciones encuentran lo que un pianista no podría tocar o un oyente oiría como un error; el resto
  lo decide la escucha.
- Un archivo necesita una melodía y algo de donde tomar los acordes (cifrado, una pista de acordes o notas en las que reconocerlos); si no, se
  rechaza y se da el motivo.
- Cuando busca la melodía en las notas, puede tomar en algunos lugares una parte equivocada, sobre todo en un arreglo grande, a veces sin que el informe lo diga: mira la parte que el informe
  da para la melodía y, donde esté mal, nombra la correcta con `--tune`. Estos casos son conocidos y se corregirán en una versión posterior:
  - melodía y acompañamiento en una sola pista, con el acompañamiento casi tan fuerte o tan largo como la melodía: parte del acompañamiento puede entrar en la melodía;
  - si la melodía pasa de un instrumento a otro más de una vez dentro de un compás, puede perderse una nota allí;
  - unos pocos tiempos cantados por otra persona al principio o al final, o una voz que canta sola antes de que otra tome la letra, pueden quedar fuera;
  - un cambio de tempo que dura alrededor de un tiempo, o un cambio breve y su vuelta, puede no marcarse en la partitura, y una frase que se ralentiza o se acelera
    de principio a fin puede marcarse con un solo tempo; el archivo MIDI los toca como la canción.
- Un deseo o una fila bloqueada que las manos no pueden tocar se rechaza o se informa con el motivo; nada de lo que se pide se pierde en silencio.
- En una partitura MusicXML se tocan las repeticiones con sus casillas (primera vez, segunda vez); los saltos de un D.C., un D.S. o una coda no se siguen: la partitura
  se lee hasta el final tal como está escrita, y el informe lo dice.
- En una partitura MusicXML, si el plan se hizo con un `--tune` que nombraba una sola voz de una parte (como `P1:2`), o `--tune` nombra ahora una, y se conserva el plan anterior con el nuevo `--tune` (`build` o `auto --plan`): una fila bloqueada o una fila cuyo `tune` nombra una parte puede tocar las notas que esa parte tiene según la nueva lectura en lugar de las que tenía, y un plan guardado después de ese cambio puede rechazarse cuando `--tune` vuelve a cambiar. Se corregirá en una versión posterior; mientras tanto, vuelve a hacer esa versión con `auto` y el nuevo `--tune`, sin el plan anterior.
- La partitura tiene como mucho dos voces por mano, y las notas de un acorde comparten una misma figura: donde el archivo MIDI mantiene una tecla más
  tiempo (un acorde quebrado que se mantiene, un bajo sostenido bajo la figura de la misma mano, una nota que el pedal vuelve a recoger), la partitura escribe
  la nota más corta; donde suelta antes una nota de un acorde dentro de un compás, la partitura puede escribirla tan larga como las demás; y cualquier
  nota puede estar escrita hasta medio tiempo más larga de lo que suena.
- No suena por sí mismo: music-skill renderiza sus versiones.
- Una melodía sola tarda unos segundos. Una canción de cuatro o cinco minutos con banda tarda de medio minuto a varios minutos, y alguna vez diez o más.
- Compases: sus técnicas están verificadas en 58 tipos de compás (cada agrupación de cinco a doce corcheas en grupos de dos y tres, 5/4 y 7/4 en cada
  agrupación, y 2/4, 3/4, 4/4, 6/4, 2/2 y 3/8); en otro compás, como 13/8, la melodía se toca sola sobre acordes sostenidos.
- Los errores aparecen como `ERROR: ...` con código de salida 2; una versión que no pasa una comprobación obligatoria se escribe e informa igualmente, con código 1.
  `doctor` sale con 1 cuando el paquete no está como se construyó: vuelve a copiar la carpeta. `--help` después de cualquier orden muestra cómo
  usarla.

## Créditos

El código es [MIT](LICENSE). Las técnicas vienen de nuestras propias piezas para piano y de la bibliografía (citada en cada ficha). Algunos de los límites de las comprobaciones (cuánto puede esperar la melodía en un enlace, cuánto puede sonar un choque, cuánto pueden parecerse dos arreglos) y lo que distingue la melodía de su acompañamiento en una parte de piano se midieron en partituras de dominio público (ediciones CC BY 4.0, acreditadas en [CREDITS.md](skills/piano-paraphrase/CREDITS.md)); en un arreglo no se usa ninguna nota ni figura de ellas. La música que hagas con él no lleva ninguna condición de crédito ni de licencia.

Los informes de errores y las impresiones de escucha son bienvenidos como [issues](https://github.com/owoevan-dev/piano-paraphrase/issues), en cualquier idioma; [CONTRIBUTING.md](CONTRIBUTING.md) explica cómo.
