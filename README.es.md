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

piano-paraphrase arregla tu canción para piano solo. Es un plugin de [music-skill](https://github.com/owoevan-dev/music-skill) y también funciona por sí solo, como [agent skill](https://agentskills.io); music-skill solo hace falta para convertir una versión en sonido.

Dale una melodía con sus acordes y un nivel, del 1, el más fácil, al 5, el más difícil. Arregla la canción entera para dos manos y escribe una partitura, un archivo MIDI y un informe en palabras sencillas. Es rápido: cada canción de esta página tardó menos de diez segundos en nuestro ordenador.

Cada nota sale de reglas que se pueden leer, sin ningún modelo de audio ni red neuronal. La misma canción con los mismos ajustes y la misma semilla da las mismas notas. Primero escribe un plan, una fila por frase, y toca a partir de él. Si no te gusta un pasaje, cambia su fila y vuelve a tocarlo.

> **Experimental hasta la 1.0.** Las opciones, el formato del plan y las notas que da un nivel aún pueden cambiar, así que guarda los archivos de una versión que te guste. Las comprobaciones se basan en límites medidos de la mano, pero no sustituyen a un pianista: prueba la partitura al piano antes de enseñarla, tocarla en público o imprimirla.

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">Noon Comes Down the Canyon entera, indie rock y folk-pop para banda, en el nivel 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">el original</a></sub></p>

## Un nivel o cuatro ajustes

Un nivel del 1 al 5 es el camino rápido. Los mismos cuatro compases de esa canción en los niveles 1, 3 y 5:

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>Versiones completas (MP3): <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Partituras: <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

Detrás del nivel hay cuatro ajustes, y cada uno se puede fijar por separado, del 1 al 5:

- **Dificultad**: cuánto trabajo tienen las manos, hasta dónde llegan y a qué velocidad corren.
- **Ornamentación**: cuánto toca cada mano. Determina hasta qué punto se enriquece el acompañamiento de la mano izquierda, si la melodía, en su punto más fuerte, suena en notas sueltas, en octavas o en acordes y, por encima de 4, cuánto toca la mano derecha entre sus notas.
- **Libertad**: cuántos compases nuevos se añaden. Desde 3 puede haber un final; con una melodía sola, desde 4 también una introducción y en 5 un pasaje intermedio.
- **Dinámica**: cuánta distancia hay entre lo suave y lo fuerte.

## Un diseño para cada canción

Antes de arreglar, responde a cuatro preguntas sobre tu canción y se atiene a las respuestas de principio a fin; el informe las da con sus motivos. Si quieres otra cosa, dilo, o decide tú alguna de ellas:

- **La idea**: unas pocas notas de la melodía que vuelven de vez en cuando. Pueden ser el comienzo de la frase que más se repite, las primeras notas de la melodía o un ritmo que comparte toda la canción.
- **La mano izquierda**: una figura que se va llenando, una para cada tipo de sección o el propio bajo de la canción.
- **La fuerza**: cada vez más hasta el final, fuerte desde el principio, un punto alto temprano antes del más alto o cada vez menos desde la mitad.
- **La entrada en el lugar más fuerte**: una parada, un pasaje que sube corriendo hasta él o, de pronto, casi nada de sonido.

## Escuchar

Cada imagen lleva a un vídeo de la versión completa, con la partitura avanzando al compás de la música.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: un compás de su partitura, marcado mientras suena"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">While the Ink Is Still Wet</a></b><br>el último estribillo de una canción de estilo chino, a partir de su melodía y sus acordes, en el nivel 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">el original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf: un compás de su partitura, marcado mientras suena"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>synthwave, en el nivel 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">el original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads: un compás de su partitura, marcado mientras suena"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>un tema de fantasía de color celta, en el nivel 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">el original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons: un compás de su partitura, marcado mientras suena"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>música de tráiler para gran orquesta, en el nivel 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">el original</a></sub></td>
</tr>
</table>

Cada versión se generó con una sola orden, y nadie cambió a mano ninguna fila del plan ni ninguna nota. music-skill las toca en el [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) de Alexander Holm. Las cinco canciones son ejemplos de [music-skill](https://github.com/owoevan-dev/music-skill). Las canciones, todas las versiones para piano y las grabaciones son [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Las partituras, los archivos MIDI, los planes y los informes están en [examples](examples).

## Qué puede hacer

- **Lee** lead sheets, MusicXML, MIDI y proyectos de [music-skill](https://github.com/owoevan-dev/music-skill). Necesita notas, así que no puede leer una grabación de audio.
- **Escribe** una partitura con dinámicas, pedal, ligaduras, cifrado de acordes y digitación, para MuseScore u otro programa de notación, y un archivo MIDI de las dos manos.
- **Se adapta a quien toca**: lo que no cabe en las manos del nivel elegido se quita, primero la nota menos importante; la melodía y el bajo de un acorde se quedan.
- **Incluye a la banda**: la línea del bajo de la canción, las partes que cantan con la melodía y lo que toca otro instrumento mientras la melodía descansa también pasan al piano, más cuanto más alto es el nivel. Las demás se dejan fuera, y el informe lo dice.
- **Sigue tus deseos**: la segunda estrofa más suave, una parada antes del clímax, octavas en el clímax, una mano izquierda de rock en el estribillo. Una frase que te guste se puede bloquear.
- **Comprueba su trabajo**: la melodía completa y delante, el alcance, un registro grave claro, nada que choque con la melodía, un pedal limpio. Un fallo se muestra con sus compases y lo que hay que cambiar.
- **Funciona** como skill de un agente, a mano o como plugin de music-skill.

## Inicio rápido

1. **Instálalo.** En Claude Code:

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   En Codex CLI: `codex plugin marketplace add owoevan-dev/piano-paraphrase` y luego `codex plugin add piano-paraphrase@piano-paraphrase`. Otros agentes: `npx skills add owoevan-dev/piano-paraphrase`. Solo necesita Python 3.10 o posterior. [Otras formas](#install).
2. **Pide una versión** con palabras sencillas y el archivo de tu canción:

   > Arregla song.mid para piano solo, para alguien de nivel intermedio.

   > Haz más suave la segunda estrofa y deja el último estribillo como está.

   > Haz una parada antes del clímax y usa un acompañamiento distinto en la mano izquierda para cada tipo de sección.
3. **Abre la partitura**, `arrangement.musicxml`, en MuseScore u otro programa de notación, o el archivo MIDI en un DAW.

## Cómo funciona

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.es-dark.svg">
    <img src="docs/images/pipeline.es.svg" alt="Leer, Planificar, Tocar, Comprobar, Escribir" width="900">
  </picture>
</p>

<details>
<summary><b>Los pasos en detalle</b></summary>

- **Un diseño y luego un plan.** Responde a las cuatro preguntas de arriba y después escribe el plan, una fila por frase: cómo se trata la melodía (notas sueltas, octavas, acordes),
  qué hace la mano izquierda, dónde vuelve la idea, cómo la fila lleva a la siguiente, volumen, tiempo y pedal, y el motivo de cada elección en palabras.
- **Notas que un pianista puede tocar.** Un modelo de la mano (alcance, velocidad, cuánto debe quedar pulsada una tecla) decide qué cabe en el nivel
  elegido; lo que no cabe se quita, primero la nota menos importante. La melodía y el bajo de un acorde nunca se quitan; un
  salto de la melodía demasiado rápido para la mano de ese nivel también se queda, y el informe lo cuenta.
- **Comprobaciones.** La melodía completa y audible, el alcance, una tecla una nota, ningún silencio no deseado, un registro grave claro, nada que
  choque con la melodía, las notas que definen cada acorde (y, en los acordes de jazz, cada tensión escrita), la melodía delante, un pedal limpio.
  Un fallo se muestra con sus compases y lo que hay que cambiar.
- **81 técnicas**, cada una con su ficha: los compases, niveles y tempos para los que está hecha, de dónde viene y el patrón que debe estar en las
  notas finales para que cuente.

</details>

## Más

<a id="install"></a>

<details>
<summary><b>Instalación</b></summary>

Funciona donde tu agente pueda ejecutar Python 3.10 o posterior, y no necesita nada más.

**Claude Code** (recomendado):

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

Para actualizar: en `/plugin`, ábrelo en la pestaña Installed y elige **Update now**, o ejecuta `claude plugin update piano-paraphrase@piano-paraphrase` en una terminal.

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

Para actualizar: `codex plugin marketplace upgrade piano-paraphrase` y luego otra vez `codex plugin add piano-paraphrase@piano-paraphrase`.

**Otros agentes**: `npx skills add owoevan-dev/piano-paraphrase` (para actualizar, `npx skills update`), o copia la carpeta `skills/piano-paraphrase` en la carpeta de skills de tu agente (la de Claude Code es `~/.claude/skills/`, la de Codex `~/.codex/skills/`).

**Como plugin de music-skill** (0.18 o posterior), para usarlo sobre un proyecto de music-skill. Un plugin de este tipo se ejecuta con tus propios permisos, por eso music-skill solo lo activa con `--code`:

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

La versión queda en `out1/version`. `arrange` acepta las opciones de `auto` (abajo) y, cuando no hay proyecto, `--song=`; `build` acepta `--plan=`, un plan que hayas cambiado. Un plugin se ejecuta en su propia carpeta: da cada archivo con su ruta completa.

**A mano**: la orden es `python <carpeta de la skill>/scripts/piano.py` (`python3` en la mayoría de los sistemas macOS y Linux); ejecútala desde tu propia carpeta, donde están tus canciones y carpetas de salida. Comprueba la instalación con `python <carpeta de la skill>/scripts/piano.py doctor`: muestra la versión de Python, compara cada archivo con `MANIFEST.sha256` y hace el arreglo de una canción de ejemplo.

Lee los archivos que nombras, escribe solo en la carpeta que nombras (`doctor`, en una temporal que luego borra), nunca encima de un archivo que ya esté, y no tiene código de red: [PRIVACY.md](PRIVACY.md).

</details>

<details>
<summary><b>Uso</b></summary>

Lo habitual es **primero automático, luego ajustar**. Con el ejemplo que trae el paquete:

```text
python <carpeta de la skill>/scripts/piano.py auto  <carpeta de la skill>/examples/ink.lead.txt 3 out1
        un diseño, un plan, sus notas, los archivos y el informe (lee out1/report.txt y luego out1/plan.json)
python <carpeta de la skill>/scripts/piano.py auto  <canción> 3 out2 --arrival=stop --left=sections
        lo que decides tú se respeta; al resto responde la canción
python <carpeta de la skill>/scripts/piano.py build <canción> out1/plan.json out3
        el plan tal como lo cambiaste, tocado de nuevo, cada fila como está escrita (una técnica que las manos no pueden sostener ahí cede su lugar, y el informe lo dice)
python <carpeta de la skill>/scripts/piano.py auto  <canción> 3 out4 --plan=out1/plan.json
        un plan automático nuevo que conserva las filas marcadas con "lock": true
```

Las cuatro preguntas tienen estas respuestas:

- `--idea=` (la idea): `returning`, el comienzo de la frase que más se repite, a menudo el estribillo; `first`, las primeras notas de la melodía; `rhythm`, el ritmo que comparten muchos de sus compases.
- `--left=` (la mano izquierda): `grow`, una figura que se va llenando; `sections`, una para cada tipo de sección; `bass`, el propio bajo de la canción, con acordes en los tiempos débiles.
- `--shape=` (la fuerza): `rise`, cada vez más hasta el final; `full`, fuerte desde el principio; `two`, un punto alto temprano, un tramo tranquilo y luego el más alto; `thin`, cada vez menos desde la mitad.
- `--arrival=` (la entrada en el lugar más fuerte): `stop`, la música se detiene un momento; `push`, sube corriendo hasta él; `hush`, antes baja casi hasta la nada.

Una respuesta que no sirve para tu canción se rechaza, y se muestran las que sí sirven. Para oír la canción arreglada de otra manera, añade `--seed=2`, `--seed=3`, etc.: cada vez se toma el siguiente conjunto de respuestas de la canción.

Una fila solo puede pedir lo que la ficha de su técnica permite en el nivel del plan (`floridness`, de 1 a 5, al principio de plan.json), en el
compás de la fila y a su tempo; cualquier otra cosa se rechaza antes de tocar una nota, mostrando lo que la fila permite en su lugar. Para una
técnica de un nivel más alto, sube juntos `floridness` y `settings.floridness`; lo que las manos pueden hacer lo decide `settings.difficulty`, y una pieza que añade compases
(una introducción, un pasaje, un final) se rige por `settings.freedom`.

El plan automático elige también la forma: una melodía que llega sola (una parte) y dura menos de 75 segundos se toca dos o tres veces, con la fuerza según la respuesta de arriba.
Una canción que termina en su punto más fuerte recibe un final desde 3; una melodía sola recibe además una introducción desde 4 y, desde 5, un pasaje antes de cada repetición de la melodía. Todos estos compases nuevos
salen de la idea de la canción. La línea `form:` del informe da los compases de la canción en el orden en que se tocan. En plan.json puedes quitar una fila (sus compases ya no se tocan ahí; el
informe nombra los que ninguna fila toca) o añadir una.

Para escribir tú unos compases: `piano.py bars out1 5 6 --as=write` muestra los compases 5 y 6 en una forma corta que puedes cambiar; ponla en `write`, en esa fila del plan, y tócalo con `build`.

Cada versión va a una carpeta nueva: una carpeta que ya tiene una versión nunca se sobrescribe. `auto --plan` parte del plan anterior: sus cuatro respuestas y la fuerza de cada fila se mantienen, salvo que decidas de nuevo una respuesta o añadas `--seed` (entonces, las que nadie había decidido pasan al siguiente conjunto). `lock` es para `auto --plan`; una fila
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

Para oírla, con [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 o posterior instalado (su skill y su formato de proyecto se llaman music-production):

```text
python <carpeta de la skill>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<su config.json> [--draft]
```

El audio queda en `out1/render/preview.mp3`, con `master.wav` y `master.flac` al lado (con `--draft`, sin FLAC); la skill de música puede dejar también una carpeta `cache` en
`out1`.

</details>

<details>
<summary><b>Lead sheets</b></summary>

Un archivo de texto: unas líneas de cabecera y luego una línea por compás, con sus acordes y sus notas. Como en `examples/ink.lead.txt`:

```text
title: While the Ink Is Still Wet (the last chorus)
meter: 4/4
tempo: 85
section: chorus 4
Dmaj13          | B4/1.5 F#5/1.5 A5/2
A/C#            | r/1 F#5/.5 E5/.5 C#5/1.5
Bm11            | A4/1 B4/.5 E5/1.5 F#5/1.5
E9sus4 E7@3     | r/.5 A5/.5 F#5/.5 E5/.5 C#5/.5 B4/1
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

</details>

<details>
<summary><b>MusicXML y MIDI</b></summary>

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

</details>

<details>
<summary><b>Ajustes</b></summary>

- **1, el más fácil**: la melodía en notas sueltas; la mano izquierda reparte cada acorde en tres golpes. Aun así se mueve más de una décima, así que no es fácil para un principiante.
- **2, intermedio inicial**: la melodía en notas sueltas, en algunos lugares con otra nota debajo; la mano izquierda reparte cada acorde en cuatro golpes.
- **3, buen aficionado**: octavas donde la melodía es fuerte, corcheas seguidas en la mano izquierda.
- **4, avanzado**: semicorcheas en la mano izquierda donde está más llena (corcheas en una canción rápida), a lo largo de unas tres octavas.
- **5, el más difícil**: salvo en los pasajes tranquilos, la mano derecha sigue tocando también entre las notas de la melodía, hasta en semicorcheas; la melodía en acordes en el lugar más fuerte, y octavas en el bajo.

Así arregla por sí solo. Las demás técnicas llegan con un deseo o cambiando una fila del plan: 18 maneras de tratar la melodía, 29 figuras de la mano izquierda, 12 pasajes rápidos, 11 enlaces y 11 pasajes de lucimiento, desde un simple
acorde tenido hasta locked hands, stride y una cadencia. La ficha de cada técnica dice desde qué nivel se toca.

**Las otras partes de la canción, y cuatro ajustes en vez de uno**

Una canción con otras partes además de la melodía (un proyecto de music-production, un MusicXML o un MIDI con banda) se arregla con ellas por defecto. Lee cada parte en cada sección y en cada fila (una duplicación de la melodía, una segunda voz, acordes en un ritmo, acordes tenidos, una figuración, un riff, una línea propia, el bajo, los golpes de bombo y caja, los redobles y los acentos de la batería) e incorpora lo que cabe en las dos manos: cuando la mano izquierda sigue al bajo, toca la línea de bajo de la canción, con sus acordes donde cae la caja; desde 2, octavas donde una parte dobla la melodía; desde 3, lo que toca otro instrumento mientras la melodía descansa, en lugar de la idea. Las demás se dejan fuera, y el informe lo dice; con `parts.set`, en una fila del plan, puedes pedir cualquiera de ellas. Cada nota tomada de una parte la nombra en arrangement.json (la batería entera como `drums`) y, cuando equivale a una de sus notas, también esa nota. `--parts=none` no incorpora ninguna de estas partes: el bajo y la batería de la canción solo guían entonces a la mano izquierda; `--parts=double,comp,drums,bass,counter` (cualquiera de ellas) toma solo esas. Un archivo MIDI tocado en vivo o humanizado se arregla como se pensó: cada nota en la semicorchea o el tresillo de corcheas cercano, y una más libre en su propio momento.

```text
python <carpeta de la skill>/scripts/piano.py auto  <canción> out5                        cada ajuste estimado a partir de la canción, con su razón
python <carpeta de la skill>/scripts/piano.py auto  <canción> 3 out6 --difficulty=2       todo en 3, solo la dificultad en 2, más fácil para las manos
python <carpeta de la skill>/scripts/piano.py auto  <canción> out7 --preset=5 --form=own  lo más lleno, en la forma propia de la canción (nada añadido)
```

Cada uno de los cuatro va de 1.0 a 5.0:

- `--difficulty`: a qué velocidad puede moverse el modelo de la mano y hasta dónde llega.
- `--floridness`: cuánto toca cada mano. Determina hasta qué punto se enriquece el acompañamiento de la mano izquierda, si la melodía suena en notas sueltas, en octavas o en acordes y, por encima de 4, cuánto toca la mano derecha entre sus notas.
- `--freedom`: cuántos compases nuevos se añaden. Desde 3 puede haber un final; con una melodía sola, también una introducción desde 4 y, desde 5, un pasaje antes de cada repetición de la melodía.
- `--arc`: la amplitud de la dinámica.

`--preset=3` pone los cuatro en 3, igual que un simple `3`. Los que fijas tú tienen prioridad; sin nivel y sin `--preset`, los que no fijas se estiman a partir de la canción. Además, `--hand=octave|ninth|tenth` (el acorde más amplio que toca una mano), `--form=own` (la forma propia de la canción una vez: nada añadido, una melodía corta no se repite) y `--colour=on` (cuando vuelve la sección con más filas, como mucho dos de sus cadencias con una sustitución tritonal o la subdominante menor (iv), donde la melodía encaja; desactivado por defecto). El informe dice cada ajuste y su razón, una línea por sección y una por fila de lo que hace cada parte allí, y cualquier lugar que siga siendo demasiado para una mano. Entre dos acordes de una misma mano queda el tiempo que el brazo necesita en la dificultad elegida. Lo que unas manos de esa dificultad no pueden tocar en una fila cede su lugar a algo más sencillo, y el informe lo dice en la línea de esa fila.

**La manera de 0.1**: `--design=off` no hace preguntas y elige las técnicas de cada fila entre todas las que hay; una canción con banda tarda entonces de medio minuto a varios minutos, y alguna vez diez o más. Un plan hecho con 0.1 se puede seguir tocando con `build`.

</details>

<details>
<summary><b>Límites</b></summary>

- Conserva la melodía nota por nota; no compone una nueva. Los adornos propios de un instrumento no cuentan como notas de la melodía y se omiten: las notas de adorno de una partitura y, en un archivo MIDI o un proyecto de music-skill, las notas de menos de 60 ms que una parte de viento, de arco o cantada (un whistle, un fiddle) toca justo antes de otra; las notas rápidas propias de un piano se quedan. De otras notas igual de cortas se omite como mucho una de cada cien. El informe cuenta ambas.
- No puede saber si una versión es bonita. Las comprobaciones encuentran lo que un pianista no podría tocar o un oyente oiría como un error; el resto
  tienes que juzgarlo escuchando.
- Un archivo necesita una melodía y algo de donde tomar los acordes (cifrado, una pista de acordes o notas en las que reconocerlos); si no, se
  rechaza y se da el motivo.
- Cuando busca la melodía en las notas, puede tomar en algunos lugares una parte equivocada, sobre todo en un arreglo grande, a veces sin que el informe lo diga: mira la parte que el informe
  da para la melodía y, donde esté mal, nombra la correcta con `--tune`. Estos casos son conocidos y se corregirán en una versión posterior:
  - melodía y acompañamiento en una sola pista, con el acompañamiento casi tan fuerte o tan largo como la melodía: parte del acompañamiento puede entrar en la melodía;
  - una frase de la melodía que la mano izquierda de un piano toca bajo los acordes de la derecha: las notas más altas de esos acordes se toman por la melodía;
  - si la melodía pasa de un instrumento a otro más de una vez dentro de un compás, puede perderse una nota allí;
  - unos pocos tiempos cantados por otra persona al principio o al final, o una voz que canta sola antes de que otra tome la letra, pueden quedar fuera;
  - un cambio de tempo que dura alrededor de un tiempo, o un cambio breve y su vuelta, puede no marcarse en la partitura, y una frase que se ralentiza o se acelera
    de principio a fin puede marcarse con un solo tempo; el archivo MIDI los toca como la canción.
- Un deseo o una fila bloqueada que las manos no pueden tocar se rechaza o se informa con el motivo; nada de lo que se pide se pierde en silencio.
- En una partitura MusicXML se tocan las repeticiones con sus casillas (primera vez, segunda vez); los saltos de un D.C., un D.S. o una coda no se siguen: la partitura
  se lee hasta el final tal como está escrita, y el informe lo dice. Una repetición dentro de otra se rechaza, porque cada programa la toca a su manera: escribe las
  repeticiones desarrolladas en la partitura o usa un archivo MIDI exportado de ella.
- En una partitura MusicXML, si el plan se hizo con un `--tune` que nombraba una sola voz de una parte (como `P1:2`), o `--tune` nombra ahora una, y se conserva el plan anterior con el nuevo `--tune` (`build` o `auto --plan`): una fila bloqueada o una fila cuyo `tune` nombra una parte puede tocar las notas que esa parte tiene según la nueva lectura en lugar de las que tenía, y un plan guardado después de ese cambio puede rechazarse cuando `--tune` vuelve a cambiar. Se corregirá en una versión posterior; mientras tanto, vuelve a hacer esa versión con `auto` y el nuevo `--tune`, sin el plan anterior.
- La partitura tiene como mucho dos voces por mano, y las notas de un acorde comparten una misma figura: donde el archivo MIDI mantiene una tecla más
  tiempo (un acorde quebrado que se mantiene, un bajo sostenido bajo la figura de la misma mano, una nota que el pedal vuelve a recoger), la partitura escribe
  la nota más corta; donde suelta antes una nota de un acorde dentro de un compás, la partitura puede escribirla tan larga como las demás; y cualquier
  nota puede estar escrita hasta medio tiempo más larga de lo que suena.
- No suena por sí mismo: music-skill renderiza sus versiones.
- Una melodía sola tarda uno o dos segundos; una canción de cuatro o cinco minutos con banda tarda de unos segundos a medio minuto, más en un ordenador lento.
- Compases: sus técnicas están verificadas en 58 tipos de compás (cada agrupación de cinco a doce corcheas en grupos de dos y tres, 5/4 y 7/4 en cada
  agrupación, y 2/4, 3/4, 4/4, 6/4, 2/2 y 3/8); en otro compás, como 13/8, la melodía se toca sola sobre acordes sostenidos.
- Los errores aparecen como `ERROR: ...` con código de salida 2; una versión que no pasa una comprobación obligatoria se escribe e informa igualmente, con código 1.
  `doctor` sale con 1 cuando el paquete no está como se construyó: vuelve a copiar la carpeta. `--help` después de cualquier orden muestra cómo
  usarla.

</details>

## Contribuir

Los informes de errores y las impresiones de escucha son bienvenidos como [issues](https://github.com/owoevan-dev/piano-paraphrase/issues), en cualquier idioma; [CONTRIBUTING.md](CONTRIBUTING.md) explica cómo.

## Licencia

El código es [MIT](LICENSE). Las técnicas vienen de nuestras propias piezas para piano y de la bibliografía (citada en cada ficha). Algunos de los límites de las comprobaciones (cuánto puede esperar la melodía en un enlace, cuánto puede sonar un choque, cuánto pueden parecerse dos arreglos), cada cuánto vuelve la idea de una canción y lo que distingue la melodía de su acompañamiento en una parte de piano se midieron en partituras de dominio público (ediciones CC BY 4.0, acreditadas en [CREDITS.md](skills/piano-paraphrase/CREDITS.md)); en un arreglo no se usa ninguna nota ni figura de ellas. piano-paraphrase no añade ninguna condición de crédito ni de licencia a la música que hagas con él. Una canción de otra persona conserva sus propias condiciones, también en el arreglo.
