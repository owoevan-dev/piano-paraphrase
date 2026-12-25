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
  <strong>Deutsch</strong> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>Ihr Lied für Klavier solo, von schlicht bis reich verziert.</strong></p>

Kurz gesagt: piano-paraphrase ist ein [Agent Skill](https://agentskills.io), der Ihr Lied für Klavier solo arrangiert. Geben Sie ihm eine Melodie mit ihren Akkorden und eine Stufe, von 1, der leichtesten, bis 5, für die Hände eines Konzertpianisten. Er arrangiert das ganze Lied für zwei Hände und schreibt Noten, eine MIDI-Datei und einen Bericht in einfachen Worten.

Jede Note entsteht aus lesbaren Regeln: kein Audiomodell, kein neuronales Netz, und dasselbe Lied ergibt mit denselben Einstellungen und demselben Seed dieselben Noten. Hinter den Noten steht ein Plan, eine Zeile je Phrase. Eine Stelle gefällt Ihnen nicht? Ändern Sie ihre Zeile und lassen Sie sie neu spielen.

Er funktioniert allein oder als Plugin von [music-skill](https://github.com/owoevan-dev/music-skill); music-skill brauchen Sie nur, um eine Fassung in Klang zu verwandeln. Er arrangiert nicht so gut wie Claude Opus, wenn es die Noten selbst schreibt, aber er ist schnell: Jedes Lied auf dieser Seite war in weniger als einer Minute fertig.

> **Bis 1.0 experimentell.** Die Optionen, das Format des Plans und die Noten, die eine Stufe ergibt, können sich noch ändern; heben Sie die Dateien einer Fassung auf, die Ihnen gefällt. Die Prüfungen richten sich nach gemessenen Grenzen der Hand, ersetzen aber keinen Pianisten: Spielen Sie eine Partitur am Klavier durch, bevor Sie sie im Unterricht verwenden, aufführen oder drucken.

https://github.com/user-attachments/assets/5cadb875-a290-4b72-96e5-8a15ac5b5638

<p align="center">Das ganze Lied Noon Comes Down the Canyon, Indie-Rock und Folk-Pop für eine Band, auf Stufe 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">das Original</a></sub></p>

## Eine Stufe oder vier Einstellungen

Eine Stufe von 1 bis 5 ist der schnelle Weg. Dieselben vier Takte dieses Liedes auf den Stufen 1, 3 und 5:

https://github.com/user-attachments/assets/0655cb86-ad98-4aaf-8183-e696b66f4a27

<p align="center"><sub>Ganze Fassungen (MP3): <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Noten: <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

Hinter der Stufe stehen vier Einstellungen, und jede lässt sich auch einzeln wählen, von 1 bis 5:

- **Schwierigkeit**: wie viel die Hände zu tun haben, wie weit sie greifen und wie schnell sie laufen.
- **Verzierung**: wie voll und wie verziert der Satz ist.
- **Freiheit**: was zum Lied hinzukommt: ein Vorspiel, ein Lauf oder eine Kadenz zum Höhepunkt, ein Schluss.
- **Dynamik**: wie weit leise und laut auseinanderliegen.

## Anhören

Jedes Bild führt zu einem Video der ganzen Fassung, in dem die Noten mit der Musik mitlaufen.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/db0d086f-8393-4c84-a139-24ae590b57ad"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/db0d086f-8393-4c84-a139-24ae590b57ad">While the Ink Is Still Wet</a></b><br>der letzte Refrain eines Liedes im chinesischen Stil, aus Melodie und Akkorden, auf Stufe 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">das Original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/82c4d1d9-7b34-42c8-8780-0f5d18b38373"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/82c4d1d9-7b34-42c8-8780-0f5d18b38373">Neon Cloverleaf</a></b><br>Synthwave, auf Stufe 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">das Original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6b540c83-4a01-4bd3-8038-69837fc79e97"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/6b540c83-4a01-4bd3-8038-69837fc79e97">A Braid of Three Roads</a></b><br>ein Fantasy-Thema mit keltischer Farbe, auf Stufe 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">das Original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/caabe207-1e23-4c37-abf7-d0d0dc9a369a"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/caabe207-1e23-4c37-abf7-d0d0dc9a369a">The Haystack Beacons</a></b><br>Trailermusik für großes Orchester, auf Stufe 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">das Original</a></sub></td>
</tr>
</table>

Jede Fassung ist so, wie ein einziger Befehl sie geschrieben hat: Keine Zeile des Plans und keine Note wurde von Hand geändert. music-skill spielt sie auf dem [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) von Alexander Holm. Die fünf Lieder sind Beispiele von [music-skill](https://github.com/owoevan-dev/music-skill). Die Lieder, alle Klavierfassungen und die Aufnahmen stehen unter [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Noten, MIDI-Dateien, Pläne und Berichte liegen in [examples](examples).

## Was es kann

- **Liest** Leadsheets, MusicXML, MIDI und [music-skill](https://github.com/owoevan-dev/music-skill)-Projekte: Noten, keine Aufnahmen.
- **Schreibt** Noten mit Dynamik, Pedal, Bögen, Akkordsymbolen und Fingersatz, für MuseScore oder ein anderes Notenprogramm, und eine MIDI-Datei der beiden Hände.
- **Richtet sich nach den Spielenden**: Was auf der gewählten Stufe nicht in die Hände passt, fällt weg, die unwichtigste Note zuerst; die Melodie und der Bass eines Akkords bleiben.
- **Nimmt die Band mit**: Schlagzeug, Bass, Akkorde im Rhythmus und zweite Stimmen des Lieds kommen mit ins Klavier, umso mehr, je höher die Stufe.
- **Folgt Ihren Wünschen**: die zweite Strophe leiser, Oktaven am Höhepunkt, eine rockige linke Hand im Refrain. Eine Phrase, die Ihnen gefällt, lässt sich sperren.
- **Prüft die eigene Arbeit**: die Melodie erhalten und vorn, die Spannweite, ein klares tiefes Register, keine Reibung mit der Melodie, ein sauberes Pedal. Ein Fehler wird mit seinen Takten und dem, was zu ändern ist, gezeigt.
- **Läuft** als Skill eines Agenten, von Hand oder als Plugin von music-skill.

## Schnellstart

1. **Installieren.** In Claude Code:

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   In der Codex CLI: `codex plugin marketplace add owoevan-dev/piano-paraphrase`, dann `codex plugin add piano-paraphrase@piano-paraphrase`. Andere Agenten: `npx skills add owoevan-dev/piano-paraphrase`. Es braucht nur Python 3.10 oder neuer. [Weitere Wege](#install).
2. **Eine Fassung verlangen**, in einfachen Worten und mit der Datei Ihres Lieds:

   > Arrangiere song.mid für Klavier solo, für jemanden mit mittlerem Können.

   > Mach die zweite Strophe leiser und lass den letzten Refrain, wie er ist.
3. **Die Noten öffnen**: `arrangement.musicxml` in MuseScore oder einem anderen Notenprogramm, oder die MIDI-Datei in einer DAW.

## Wie es arbeitet

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.de-dark.svg">
    <img src="docs/images/pipeline.de.svg" alt="Lesen, Planen, Spielen, Prüfen, Schreiben" width="900">
  </picture>
</p>

<details>
<summary><b>Die Schritte im Einzelnen</b></summary>

- **Zuerst ein Plan.** Eine Zeile je Phrase: wie die Melodie gesetzt wird (Einzeltöne, Sexten, Oktaven, Akkorde, Locked Hands...), was die linke Hand
  tut (ein gehaltener Akkord, ein Alberti-Bass, ein Walking Bass, Stride...), die Läufe zwischen den Noten, wie die Zeile in die nächste führt,
  Dynamik, Tempogestaltung und Pedal, dazu in Worten der Grund jeder Wahl.
- **Noten, die ein Pianist spielen kann.** Ein Modell der Hand (Spannweite, Geschwindigkeit, wie lange eine Taste gehalten werden muss) entscheidet,
  was auf der gewählten Stufe passt; was nicht passt, fällt weg, die unwichtigste Note zuerst. Die Melodie und der Bass eines Akkords fallen nie weg; auch ein Sprung der
  Melodie, der für die Hand dieser Stufe zu schnell ist, bleibt, und der Bericht zählt ihn.
- **Prüfungen.** Die Melodie erhalten und hörbar, die Spannweite, eine Taste eine Note, keine ungewollte Stille, ein klares tiefes Register, keine
  Reibung mit der Melodie, die bestimmenden Töne jedes Akkords (und bei Jazzakkorden jede notierte Tension), die Melodie vorn, ein sauberes Pedal. Ein
  Fehler wird mit seinen Takten und dem, was zu ändern ist, gezeigt.
- **70 Techniken**, jede mit ihrer eigenen Karte: die Taktarten, Stufen und Tempi, für die sie gemacht ist, woher sie stammt, und das Muster, das in
  den fertigen Noten stehen muss, damit sie zählt.

</details>

## Mehr

<a id="install"></a>

<details>
<summary><b>Installation</b></summary>

Es läuft überall, wo Ihr Agent Python 3.10 oder neuer ausführen kann, und braucht sonst nichts.

**Claude Code** (empfohlen):

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

**Andere Agenten**: `npx skills add owoevan-dev/piano-paraphrase`, oder kopieren Sie den Ordner `skills/piano-paraphrase` in den Skills-Ordner Ihres Agenten (bei Claude Code `~/.claude/skills/`, bei Codex `~/.codex/skills/`).

**Als Plugin von music-skill** (0.18 oder neuer), um es auf ein music-skill-Projekt anzuwenden. Ein solches Plugin läuft mit Ihren eigenen Rechten, deshalb schaltet music-skill es nur mit `--code` ein:

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

Die Fassung steht danach in `out1/version`. `arrange` nimmt die Optionen von `auto` (unten) und, wo es kein Projekt gibt, `--song=`; `build` nimmt `--plan=`, einen geänderten Plan. Ein Plugin läuft in seinem eigenen Ordner: Geben Sie jede Datei mit ihrem vollständigen Pfad an.

**Von Hand**: Der Befehl ist `python <Skill-Ordner>/scripts/piano.py` (`python3` auf den meisten macOS- und Linux-Systemen); führen Sie ihn in Ihrem eigenen Ordner aus, wo Ihre Lieder und Ausgabeordner liegen. Prüfen Sie die Installation mit `python <Skill-Ordner>/scripts/piano.py doctor`: Es zeigt die Python-Version, prüft jede Datei gegen `MANIFEST.sha256` und arrangiert das Beispiel.

Es liest die Dateien, die Sie nennen, schreibt nur in den Ordner, den Sie nennen (`doctor` in einen temporären, den es wieder löscht), überschreibt dort keine Datei und enthält keinen Netzwerkcode: [PRIVACY.md](PRIVACY.md).

</details>

<details>
<summary><b>Verwendung</b></summary>

Der übliche Weg ist **erst automatisch, dann anpassen**. Mit dem Beispiel, das im Paket liegt:

```text
python <Skill-Ordner>/scripts/piano.py auto  <Skill-Ordner>/examples/ink.lead.txt 3 out1
        ein Plan, seine Noten, die Dateien und der Bericht (lesen Sie out1/report.txt, dann out1/plan.json)
python <Skill-Ordner>/scripts/piano.py build <Lied> out1/plan.json out2
        der Plan, wie Sie ihn geändert haben, neu gespielt, jede Zeile wie geschrieben (eine Technik, die die Hände dort nicht halten können, weicht einer einfacheren, und der Bericht sagt es)
python <Skill-Ordner>/scripts/piano.py auto  <Lied> 3 out3 --plan=out1/plan.json --seed=2
        ein neuer automatischer Plan, der die mit "lock": true markierten Zeilen behält
```

Eine Zeile darf nur verlangen, was die Karte ihrer Technik auf der Stufe des Plans (`floridness`, 1 bis 5, oben in plan.json), in der Taktart der
Zeile und in ihrem Tempo erlaubt; alles andere wird abgelehnt, bevor ein Ton gespielt wird, zusammen mit dem, was die Zeile stattdessen erlaubt. Für
eine Technik einer höheren Stufe erhöhen Sie `floridness`. Hat der Plan auch `settings` (ein Lied mit anderen Stimmen oder eine der vier Einstellungen unten), erhöhen Sie
`settings.floridness` mit; was die Hände können, bestimmt dann `settings.difficulty`, und für ein Stück, das Takte hinzufügt (Vorspiel, Kadenz, Schluss), gilt `settings.freedom`.

Der automatische Plan wählt auch die Form: Eine Melodie, die allein kommt (eine Stimme) und kürzer als 75 Sekunden ist, wird zwei- oder dreimal
gespielt, zuerst schlicht und zuletzt am stärksten, und ein Plan kann eine Eröffnung, einen Lauf oder eine Kadenz zum Höhepunkt und einen Schluss
hinzufügen; die Zeile `form:` im Bericht nennt die Takte des Lieds in der gespielten Reihenfolge. In plan.json können Sie eine Zeile entfernen (ihre
Takte werden dort dann nicht gespielt; Takte, die keine Zeile mehr spielt, nennt der Bericht) oder eine hinzufügen.

Jede Fassung kommt in einen neuen Ordner: Ein Ordner, der schon eine Fassung enthält, wird nie überschrieben. `lock` ist für `auto --plan` da; eine
gesperrte Zeile wird an ihren Takten wiedergefunden und daran, zum wievielten Mal diese Takte kommen (ein Lied, das zweimal gespielt wird, hat zwei
Zeilen mit denselben Takten). Eine gesperrte Zeile, für die der neue Plan keinen Platz hat, wird abgelehnt, und die Zeile wird genannt.
Hat das Lied andere Stimmen, behält eine gesperrte Zeile die, die sie genommen hat, auch bei `build`.

Sie können vor dem automatischen Plan sagen, was Sie wollen, in einer kleinen Datei (`--wishes=wishes.json`):

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`: `all`, `peak` (jede Zeile des Höhepunkts), `section:<Name>` (jeder Abschnitt dieses Namens, jedes Mal, wenn er gespielt wird, mit oder ohne Nummer dahinter: `section:chorus` meint chorus1 und chorus2 zugleich; ein zweiter Abschnitt gleichen Namens im Lied ist `<Name> 2`, ein dritter `<Name> 3`, und ein Name mit seiner Nummer meint nur diesen einen) oder `bars:<erster>-<letzter>` (die Takte des Lieds, gezählt, wie sie gespielt werden: Ein Auftakt ist Takt 1, und die Wiederholungen einer MusicXML-Partitur zählen jedes Mal; der Bericht zeigt sie neben jeder Zeile und nennt die gedruckten Taktnummern, wo sie abweichen).
- Was ein Wunsch verlangt: `tune` (eine Satzweise der Melodie), `left` (eine Figur der linken Hand), `quiet` (true), `strong` (true: stärker als geplant, die Zeilen in der Rangfolge, die sie hatten) oder `energy` (0 bis 1). Von zwei Wünschen für dieselbe Zeile gilt der spätere.
- Ein Wunsch, der keine Zeile trifft, ein unbekannter Schlüssel oder Name oder eine `energy` außerhalb von 0 bis 1 wird abgelehnt, mit dem, was es
  gibt. Ein Wunsch, den eine Zeile nicht erfüllen kann, wird im Bericht Zeile für Zeile mit dem Grund genannt.

Der Ausgabeordner enthält:
- `report.txt`: der Bericht in einfachem Englisch (was gelesen wurde, die Prüfungen mit dem, was zu ändern ist, die Wünsche und Sperren, die
  Reparaturen unterwegs, die Form, die Zeilen); `report.json` enthält dasselbe und mehr.
- `plan.json`: der Plan, eine Zeile je Phrase.
- `arrangement.mid`: die beiden Hände als MIDI.
- `arrangement.musicxml`: die Partitur, für MuseScore oder ein anderes Notensatzprogramm: zwei Notensysteme mit Tonartvorzeichen, Pausen und höchstens zwei
  Stimmen je Hand; Dynamik, Pedal, Bögen, die Akkordsymbole und die Abschnittsnamen des Lieds; und Fingersätze, wo eine Hand einen braucht
  (`--fingering=all` druckt jeden außer bei Verzierungen, `--fingering=none` keinen, in `auto` und `build`). Jede Note der Fassung steht darin an der Stelle, an der man sie
  beim Lesen erwartet, höchstens ein Achtel eines Schlags von dort entfernt, wo sie gespielt wird (ein Arpeggio steht als Akkord unter seinem
  Zeichen, Verzierungen stehen vor ihrer Note, und geswingte Achtel sind gerade notiert, ab 0.58 unter dem Wort Swing).
- `arrangement.json`: jede Note als Daten (ihre Felder `row` zählen ab 0; plan.json und der Bericht ab 1).
- `song.json`: ein music-production-Projekt der Klavierfassung.

Zum Anhören, wenn [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 oder neuer installiert ist (sein Skill und sein Projektformat heißen music-production):

```text
python <Skill-Ordner>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<ihre config.json> [--draft]
```

Das Audio landet in `out1/render/preview.mp3`, mit `master.wav` und `master.flac` daneben (mit `--draft` ohne FLAC); die Musik-Skill kann auch einen Ordner `cache` in `out1`
anlegen.

</details>

<details>
<summary><b>Leadsheets</b></summary>

Eine Textdatei: ein paar Kopfzeilen, dann eine Zeile je Takt, mit seinen Akkorden und seinen Noten. Wie in `examples/ink.lead.txt`:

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

- `meter:` etwa `4/4`, `6/8` oder `7/8 = 2+2+3` (die Gruppierung der Schläge); `tempo:` Viertelnoten pro Minute. Beide dürfen auch zwischen
  Takten stehen: Sie gelten ab dem nächsten Takt.
- `swing: 0.67` spielt die Achtel lang und kurz: Die erste jedes Paars nimmt 0,67 davon (0.5 ist gerade, 0.8 das Höchste). Die Noten werden gerade
  geschrieben. `swing: 0.6 16ths` swingt die Sechzehntel, in 6/8 und 12/8 die einzigen, die swingen können. Die Zeile darf auch zwischen Takten stehen: Nach `swing: 0.5` sind die Noten wieder gerade, und die erste Zeile noch einmal lässt sie wieder swingen (ein Lied hat nur einen Swing).
- `section: <Name> <Takte>` benennt die folgenden Takte.
- Ein Takt: seine Akkorde, dann `|`, dann seine Noten. Ein Akkord mitten im Takt bekommt seinen Schlag, von 1 an in Vierteln gezählt: `C G7@3` (in 6/8 ist `@2.5` das vierte Achtel). Eine Note ist
  ihre Tonhöhe und ihre Dauer in Vierteln (`C5/1.5`, ein Drittel `C5/1/3`); `r/1` ist eine Pause. Ein Takt darf weniger Schläge haben als seine Taktart (er endet mit
  einer Pause). Seine letzte Note darf über den Taktstrich hinaus klingen, während der nächste Takt pausiert; eine Note oder Pause, die erst nach dem
  Ende des Takts begänne, wird abgelehnt, mit ihrer Zeile.

</details>

<details>
<summary><b>MusicXML und MIDI</b></summary>

- Die Melodie: die Partie, die Sie mit `--tune=<Stimme>` nennen (in MusicXML nennt `--tune=P1:2` eine einzelne Stimme davon); sonst in MusicXML die Stimme mit Gesangstext; sonst die Partie, deren Noten Takt für Takt am ehesten
  wie eine Melodie aussehen (Namen wie Melody, Vocal oder Lead zählen mit), sodass sie von einer Partie zur anderen und zurück wandern kann. Bei einem Lied mit wenigen Partien stimmt das meist; in einem großen Arrangement, dessen Melodie durch viele Instrumente wandert, kommen einige Stellen aus einer falschen Partie. Der Bericht sagt, welche Partie sie von wo bis wo hat. Spielt eine Partie auch Akkorde, etwa ein Klavier auf einer einzigen Spur, werden die obersten Töne genommen, die nicht zur Begleitung gehören. Von einer Partitur mit einer oder zwei Partien ohne Gesangstext ist es die Stimme der ersten, die in den meisten Takten oben liegt, und eine andere, wo diese pausiert. Eine Datei, die nur Akkorde enthält, wird meist abgelehnt, mit den Namen ihrer Partien; doch können die obersten Töne der Akkorde oder eine Partie, die sich bewegt, während sie klingen (etwa ein Bass), als Melodie genommen werden, und der Bericht nennt die Partie.
- Die Akkorde: die Akkordsymbole von MusicXML (`<harmony>`); in MIDI die Textereignisse des Datenstroms, den Sie mit `--chords=<Spur:Art>` nennen (Art:
  `markers`, `lyrics`, `text` oder `cues`, die Cue-Points), sonst die einer Spur namens `chords` oder `harmony`, sonst die des einzigen Stroms mit Akkorden. Ohne einen
  werden sie aus den Noten erkannt. Eine Datei, deren Akkorde aus zwei Strömen kommen könnten, wird abgelehnt, und die Ströme werden genannt. Ein Strom, der ebenso Akkorde wie Abschnittsnamen enthalten könnte (kurze Namen wie C F G7 C), wird nicht von selbst genommen: Enthält kein anderer Strom Akkorde, wird die Datei abgelehnt und dieser Strom genannt, und Sie bestätigen ihn, etwa mit `--chords=0:cues`.
- Ein music-production-Projekt (`song.json`) gibt seine Melodie und seine Akkorde; `--tune` nennt eine andere Stimme.
- Swing: Eine Partitur sagt es mit dem Wort Swing oder Shuffle (von dort bis zum Wort Straight), ein Projekt mit dem `performance.swing` seiner Stimmen, eine MIDI-Datei mit durchweg
  späten Off-Beats (mindestens zwölf). Die Fassung swingt dann in beiden Händen mit.

</details>

<details>
<summary><b>Einstellungen</b></summary>

- **1, am leichtesten**: ein, zwei Töne auf einmal, langsame Wege, stellenweise drei Noten gegen zwei. Die Melodie allein oder mit Terzen, Sexten oder Oktaven, darunter ein gehaltener oder sanft gebrochener Akkord.
- **2, zu Beginn der Mittelstufe**: Terzen und Sexten, einfache gebrochene Akkorde, ein paar kurze Läufe.
- **3, gute Amateure**: Oktaven und Akkorde in der Melodie, Alberti-, Nocturne- und Walking-Bässe, Läufe und Übergänge.
- **4, Fortgeschrittene**: Locked Hands, Oktavläufe, Hände im Wechsel über die Tastatur, eine Kadenz.
- **5, Konzertpianisten**: mehrschichtiger Klaviersatz und gehämmerte Akkorde, die Melodie in einer Mittelstimme, große virtuose Einschübe.

Die Karte jeder Technik sagt, ab welcher Stufe sie gespielt wird; manche beginnen tiefer als die Zeile, in der sie hier stehen (gehämmerte Akkorde ab
4, die Melodie in der Mitte ab 2, Locked Hands ab 3).

**Die anderen Stimmen des Lieds, und vier Einstellungen statt einer**

Ein Lied mit anderen Stimmen als der Melodie (ein music-production-Projekt, MusicXML oder MIDI mit Band) wird standardmäßig mit ihnen arrangiert. Es liest jede Stimme in jedem Abschnitt und jeder Zeile (eine Verdopplung der Melodie, eine zweite Stimme, Akkorde im Rhythmus, gehaltene Akkorde, eine Figuration, ein Riff, eine eigene Linie, den Bass, Bassdrum, Snare, Fills und Hits des Schlagzeugs) und das Klavier nimmt sie auf, jede ab ihrer eigenen Stufe: Die linke Hand behält die Figur, die der Plan gewählt hat, und füllt sie mit dem Schlagzeug, dem Bass, der Figuration oder den gehaltenen Akkorden des Lieds; die rechte Hand verdoppelt die Melodie in Oktaven, wo eine Stimme sie verdoppelt, schlägt unter der Melodie im Rhythmus der Gitarre an, spielt die zweite Stimme oder die Gegenmelodie und die Hits und Fills des Schlagzeugs. Jeder Ton, der aus einer Stimme kommt, nennt sie in arrangement.json (das ganze Schlagzeug als `drums`) und, wo er für einen ihrer Töne steht, auch diesen. `--parts=none` nimmt keine dieser Stimmen auf; Bass und Schlagzeug des Lieds leiten dann nur die linke Hand (die Basstöne der Akkorde und die Figuren `line` und `kit`); `--parts=double,comp,drums,bass,counter` (beliebige davon) nimmt nur diese. Eine eingespielte oder humanisierte MIDI-Datei wird so arrangiert, wie sie gemeint war: Töne nahe an einem Sechzehntel oder einer Achteltriole stehen genau dort, freier gespielte behalten ihren Zeitpunkt.

```text
python <Skill-Ordner>/scripts/piano.py auto  <Lied> out4                        jede Einstellung aus dem Lied geschätzt, mit ihrem Grund
python <Skill-Ordner>/scripts/piano.py auto  <Lied> 3 out5 --difficulty=2       alles auf 3, nur die Schwierigkeit auf 2, leichter für die Hände
python <Skill-Ordner>/scripts/piano.py auto  <Lied> out6 --preset=5 --form=own  am vollsten, in der eigenen Form des Lieds (nichts hinzugefügt)
```

Jede der vier geht von 1.0 bis 5.0:

- `--difficulty`: die Arbeit der Hände: Tempo und Reichweite des Handmodells, das Tempo der Läufe.
- `--floridness`: die Textur: welche Karten und Texturen, wie glänzend.
- `--freedom`: was hinzukommt: ein Vorspiel, ein Lauf oder eine Kadenz zum Höhepunkt, eine Wiederholung der letzten Phrase, ein Schluss, das Motiv der Melodie noch einmal.
- `--arc`: die Dynamik: wie weit die Lautstärke reicht, und die ruhige Stelle.

`--preset=3` setzt alle vier, ebenso eine bloße `3` bei einem Lied mit anderen Stimmen. Eine Melodie allein (oder ein Lied mit `--parts=none`) wird mit einer bloßen `3` nach dieser einen Stufe arrangiert, außer es steht eine Option dieses Abschnitts dabei; bei einer Melodie allein gilt das auch für einen früheren Plan mit `settings`. Ein einzeln genannter Regler gewinnt; ohne Stufe und ohne `--preset` wird ein nicht genannter aus dem Lied geschätzt. Dazu `--hand=octave|ninth|tenth` (der weiteste Akkord, den eine Hand anschlägt), `--form=own` (die eigene Form des Lieds einmal: nichts hinzugefügt, eine kurze Melodie nicht wiederholt) und `--colour=on` (wo der Abschnitt mit den meisten Zeilen wiederkehrt, höchstens zwei seiner Kadenzen mit einer Tritonussubstitution oder der Mollsubdominante (iv), wo die Melodie passt; standardmäßig aus). Der Bericht nennt jede Einstellung und ihren Grund, eine Zeile je Abschnitt und eine je Zeile, was jede Stimme dort tut, und jede Stelle, die für eine Hand noch zu viel ist. Zwischen zwei Akkorden einer Hand bleibt die Zeit, die der Arm bei der gewählten Schwierigkeit braucht. Verlangt `--floridness` mehr, als Hände bei dieser `--difficulty` in diesem Lied halten können, oder gibt ihnen ein niedrigerer Wert mehr Töne, gibt der Regler in halben Schritten nach, höchstens bis zum Wert der Schwierigkeit (liegt er unter der Schwierigkeit, höchstens um einen halben Schritt). Der Bericht sagt, mit welchem Wert gespielt wurde und warum.

</details>

<details>
<summary><b>Grenzen</b></summary>

- Es behält die Melodie Note für Note; es komponiert keine neue. (Töne unter 60 ms, zu kurz, um gemeint zu sein, können wegfallen, höchstens einer auf hundert Töne der Melodie; der Bericht zählt sie.)
- Es kann nicht sagen, ob eine Fassung schön ist. Die Prüfungen finden, was ein Pianist nicht spielen könnte oder ein Hörer als Fehler hören würde;
  den Rest entscheidet das Hören.
- Eine Datei braucht eine Melodie und etwas, woraus sich Akkorde nehmen lassen (Akkordsymbole, eine Akkordspur oder Noten, in denen sie sich erkennen
  lassen); sonst wird sie abgelehnt, und der Grund wird genannt.
- Wo es die Melodie aus den Noten sucht, kann es stellenweise eine falsche Stimme nehmen, vor allem in einem großen Arrangement, manchmal ohne dass der Bericht es sagt: Sehen Sie sich die Stimme an,
  die der Bericht für die Melodie nennt, und nennen Sie, wo sie falsch ist, die richtige mit `--tune`. Bekannt sind diese Fälle, die eine spätere Version beheben soll:
  - Melodie und Begleitung auf einer Spur, die Begleitung fast so laut oder so lang wie die Melodie: Ein Teil der Begleitung kann in die Melodie geraten.
  - Wandert die Melodie innerhalb eines Takts mehr als einmal von einem Instrument zum anderen, kann dort ein Ton fehlen.
  - Ein paar Schläge, die ganz am Anfang oder am Ende eine andere Person singt, oder eine Stimme, die allein singt, bevor eine andere den Text übernimmt, können fehlen.
  - Ein Tempowechsel, der etwa einen Schlag dauert, oder ein kurzer Wechsel samt Rückkehr steht vielleicht nicht in den Noten, und eine Phrase, die durchgehend
    langsamer oder schneller wird, steht vielleicht in einem einzigen Tempo; die MIDI-Datei spielt sie so, wie das Lied es tut.
- Ein Wunsch oder eine gesperrte Zeile, die die Hände nicht spielen können, wird abgelehnt oder mit dem Grund berichtet; nichts Verlangtes geht
  stillschweigend verloren.
- In einer MusicXML-Partitur werden Wiederholungen mit ihren Klammern (erstes Mal, zweites Mal) ausgespielt; den Sprüngen eines D.C., eines D.S. oder einer Coda folgt das
  Programm nicht: Die Partitur wird so, wie sie dasteht, bis zum Ende gelesen, und der Bericht sagt es.
- In einer MusicXML-Partitur, wenn der Plan mit einem `--tune` gemacht wurde, das eine einzelne Stimme einer Partie nennt (wie `P1:2`), oder `--tune` jetzt eine nennt, und der alte Plan mit dem neuen `--tune` behalten wird (`build` oder `auto --plan`): Eine gesperrte Zeile oder eine Zeile, deren `tune` eine Partie nennt, kann statt ihrer bisherigen Noten die Noten spielen, die diese Partie nach der neuen Lesart hat, und ein nach einem solchen Wechsel gespeicherter Plan kann abgelehnt werden, wenn `--tune` erneut wechselt. Das wird in einer späteren Version behoben; bis dahin erstellen Sie diese Version mit `auto` und dem neuen `--tune` neu, ohne den alten Plan.
- Die Partitur hat höchstens zwei Stimmen je Hand, und die Töne eines Akkords teilen sich einen Notenwert: Wo die MIDI-Datei eine Taste länger hält
  (ein gehaltener gebrochener Akkord, ein Bass unter der eigenen Figur der Hand, ein Ton, den das Pedal noch einmal auffängt), schreibt die Partitur den Ton
  kürzer; wo sie einen Ton eines Akkords innerhalb eines Takts früher loslässt, kann die Partitur ihn so lang schreiben wie die anderen; und jeden
  Ton kann sie bis zu einem halben Schlag länger schreiben, als er klingt.
- Es macht selbst keinen Ton: music-skill rendert seine Fassungen.
- Eine Melodie allein braucht ein paar Sekunden. Ein Lied von vier oder fünf Minuten mit Band braucht eine halbe Minute bis mehrere Minuten, gelegentlich zehn oder mehr.
- Taktarten: Die Techniken sind in 58 Taktarten geprüft (jede Gruppierung von fünf bis zwölf Achteln in Zweiern und Dreiern, 5/4 und 7/4 in jeder
  Gruppierung sowie 2/4, 3/4, 4/4, 6/4, 2/2 und 3/8); in einer anderen Taktart, etwa 13/8, wird die Melodie allein über gehaltenen Akkorden gespielt.
- Fehler erscheinen als `ERROR: ...` mit dem Exit-Code 2; eine Fassung, die eine Pflichtprüfung nicht besteht, wird trotzdem geschrieben und berichtet, mit Code 1.
  `doctor` endet mit 1, wenn das Paket nicht so ist, wie es gebaut wurde: Kopieren Sie den Ordner noch einmal. `--help` nach jedem Befehl zeigt,
  wie er benutzt wird.

</details>

## Mitwirken

Fehlerberichte und Höreindrücke sind als [Issues](https://github.com/owoevan-dev/piano-paraphrase/issues) willkommen, in jeder Sprache; [CONTRIBUTING.md](CONTRIBUTING.md) sagt, wie.

## Lizenz

Der Code steht unter [MIT](LICENSE). Die Techniken stammen aus unseren eigenen Klavierstücken und aus der Literatur (auf jeder Karte zitiert). Einige Grenzen der Prüfungen (wie lange die Melodie an einem Übergang warten darf, wie lange eine Reibung klingen darf, wie ähnlich sich zwei Arrangements sein dürfen) und was in einer Klavierstimme die Melodie von ihrer Begleitung unterscheidet, wurden an gemeinfreien Partituren gemessen (CC-BY-4.0-Ausgaben, genannt in [CREDITS.md](skills/piano-paraphrase/CREDITS.md)); keine Note und keine Figur daraus wird in einem Arrangement verwendet. piano-paraphrase knüpft an die Musik, die Sie damit machen, weder eine Pflicht zur Namensnennung noch eine Lizenzbedingung. Für ein Stück von jemand anderem gelten dessen Bedingungen auch im Arrangement.
