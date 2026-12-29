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

piano-paraphrase arrangiert Ihr Lied für Klavier solo. Es ist ein Plugin von [music-skill](https://github.com/owoevan-dev/music-skill) und funktioniert auch allein, als [Agent Skill](https://agentskills.io); music-skill brauchen Sie nur, um eine Fassung in Klang zu verwandeln.

Geben Sie ihm eine Melodie mit ihren Akkorden und eine Stufe, von 1, der leichtesten, bis 5, der schwersten. Es arrangiert das ganze Lied für zwei Hände und schreibt Noten, eine MIDI-Datei und einen Bericht in einfachen Worten. Es ist schnell: Jedes Lied auf dieser Seite war auf unserem Rechner in weniger als zehn Sekunden fertig.

Jede Note entsteht aus Regeln, die Sie nachlesen können; ein Audiomodell oder ein neuronales Netz ist nicht beteiligt. Dasselbe Lied ergibt mit denselben Einstellungen und demselben Seed dieselben Noten. Zuerst schreibt es einen Plan mit einer Zeile je Phrase und spielt dann nach diesem Plan. Wenn Ihnen eine Stelle nicht gefällt, ändern Sie ihre Zeile und lassen Sie sie neu spielen.

> **Bis 1.0 experimentell.** Die Optionen, das Format des Plans und die Noten, die eine Stufe ergibt, können sich noch ändern; heben Sie die Dateien einer Fassung auf, die Ihnen gefällt. Die Prüfungen richten sich nach gemessenen Grenzen der Hand, ersetzen aber keinen Pianisten: Spielen Sie eine Partitur am Klavier durch, bevor Sie sie im Unterricht verwenden, aufführen oder drucken.

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">Das ganze Lied Noon Comes Down the Canyon, Indie-Rock und Folk-Pop für eine Band, auf Stufe 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">das Original</a></sub></p>

## Eine Stufe oder vier Einstellungen

Eine Stufe von 1 bis 5 ist der schnelle Weg. Dieselben vier Takte dieses Liedes auf den Stufen 1, 3 und 5:

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>Ganze Fassungen (MP3): <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Noten: <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

Hinter der Stufe stehen vier Einstellungen, und jede lässt sich auch einzeln wählen, von 1 bis 5:

- **Schwierigkeit**: wie viel die Hände zu tun haben, wie weit sie greifen und wie schnell sie laufen.
- **Verzierung**: wie viel beide Hände spielen. Sie bestimmt, wie reich die Begleitung der linken Hand wird, ob die Melodie an ihrer stärksten Stelle in Einzeltönen, Oktaven oder Akkorden kommt und, über 4, wie viel die rechte Hand zwischen ihren Tönen spielt.
- **Freiheit**: wie viele neue Takte hinzukommen. Ab 3 ist ein Schluss möglich, bei einer Melodie allein ab 4 auch ein Vorspiel und bei 5 eine Passage dazwischen.
- **Dynamik**: wie weit leise und laut auseinanderliegen.

## Ein Entwurf für jedes Lied

Bevor es arrangiert, beantwortet es vier Fragen zu Ihrem Lied und bleibt von Anfang bis Ende bei den Antworten; der Bericht nennt sie mit ihren Gründen. Möchten Sie etwas anderes, sagen Sie es, oder legen Sie eine Antwort selbst fest:

- **Die Idee**: ein paar Töne der Melodie, die hin und wieder zurückkehren. Das kann der Anfang der Phrase sein, die am häufigsten wiederkommt, die ersten Töne der Melodie oder ein Rhythmus, den das ganze Lied teilt.
- **Die linke Hand**: eine Figur, die immer voller wird, eine für jede Art von Abschnitt oder der eigene Bass des Lieds.
- **Die Stärke**: immer mehr bis zum Ende, von Anfang an stark, ein früher Höhepunkt vor dem höchsten oder ab der Mitte immer weniger.
- **Der Weg zur stärksten Stelle**: ein Innehalten, ein Lauf hinauf oder plötzlich ganz leise.

## Anhören

Jedes Bild führt zu einem Video der ganzen Fassung, in dem die Noten mit der Musik mitlaufen.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">While the Ink Is Still Wet</a></b><br>der letzte Refrain eines Liedes im chinesischen Stil, aus Melodie und Akkorden, auf Stufe 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">das Original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>Synthwave, auf Stufe 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">das Original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>ein Fantasy-Thema mit keltischer Farbe, auf Stufe 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">das Original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons: ein Takt der Noten, markiert, während er gespielt wird"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>Trailermusik für großes Orchester, auf Stufe 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">Noten</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">das Original</a></sub></td>
</tr>
</table>

Jede Fassung entstand mit einem einzigen Befehl; weder am Plan noch an den Noten wurde von Hand etwas geändert. music-skill spielt sie auf dem [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) von Alexander Holm. Die fünf Lieder sind Beispiele von [music-skill](https://github.com/owoevan-dev/music-skill). Die Lieder, alle Klavierfassungen und die Aufnahmen stehen unter [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Noten, MIDI-Dateien, Pläne und Berichte liegen in [examples](examples).

## Was es kann

- **Liest** Leadsheets, MusicXML, MIDI und [music-skill](https://github.com/owoevan-dev/music-skill)-Projekte. Tonaufnahmen kann es nicht lesen, denn es braucht die einzelnen Noten.
- **Schreibt** Noten mit Dynamik, Pedal, Bögen, Akkordsymbolen und Fingersatz, für MuseScore oder ein anderes Notenprogramm, und eine MIDI-Datei der beiden Hände.
- **Richtet sich nach den Spielenden**: Was auf der gewählten Stufe nicht in die Hände passt, fällt weg, die unwichtigste Note zuerst; die Melodie und der Bass eines Akkords bleiben.
- **Nimmt die Band mit**: Die Basslinie des Lieds, die Stimmen, die mit der Melodie singen, und was ein anderes Instrument spielt, während die Melodie pausiert, kommen mit ins Klavier, umso mehr, je höher die Stufe. Die übrigen bleiben weg, und der Bericht sagt es.
- **Folgt Ihren Wünschen**: die zweite Strophe leiser, ein Innehalten vor dem Höhepunkt, Oktaven am Höhepunkt, eine rockige linke Hand im Refrain. Eine Phrase, die Ihnen gefällt, lässt sich sperren.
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

   > Halte vor dem Höhepunkt inne und lass die linke Hand in jeder Art von Abschnitt etwas anderes spielen.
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

- **Ein Entwurf, dann ein Plan.** Es beantwortet die vier Fragen oben und schreibt dann den Plan, eine Zeile je Phrase: wie die Melodie gesetzt wird (Einzeltöne, Oktaven, Akkorde),
  was die linke Hand tut, wo die Idee zurückkehrt, wie die Zeile in die nächste führt, Dynamik, Tempogestaltung und Pedal, dazu in Worten der Grund jeder Wahl.
- **Noten, die ein Pianist spielen kann.** Ein Modell der Hand (Spannweite, Geschwindigkeit, wie lange eine Taste gehalten werden muss) entscheidet,
  was auf der gewählten Stufe passt; was nicht passt, fällt weg, die unwichtigste Note zuerst. Die Melodie und der Bass eines Akkords fallen nie weg; auch ein Sprung der
  Melodie, der für die Hand dieser Stufe zu schnell ist, bleibt, und der Bericht zählt ihn.
- **Prüfungen.** Die Melodie erhalten und hörbar, die Spannweite, eine Taste eine Note, keine ungewollte Stille, ein klares tiefes Register, keine
  Reibung mit der Melodie, die bestimmenden Töne jedes Akkords (und bei Jazzakkorden jede notierte Tension), die Melodie vorn, ein sauberes Pedal. Ein
  Fehler wird mit seinen Takten und dem, was zu ändern ist, gezeigt.
- **81 Techniken**, jede mit ihrer eigenen Karte: die Taktarten, Stufen und Tempi, für die sie gemacht ist, woher sie stammt, und das Muster, das in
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

Zum Aktualisieren: in `/plugin` auf dem Tab Installed öffnen und **Update now** wählen, oder in einer Shell `claude plugin update piano-paraphrase@piano-paraphrase` ausführen.

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

Zum Aktualisieren: `codex plugin marketplace upgrade piano-paraphrase`, danach noch einmal `codex plugin add piano-paraphrase@piano-paraphrase`.

**Andere Agenten**: `npx skills add owoevan-dev/piano-paraphrase` (zum Aktualisieren `npx skills update`), oder kopieren Sie den Ordner `skills/piano-paraphrase` in den Skills-Ordner Ihres Agenten (bei Claude Code `~/.claude/skills/`, bei Codex `~/.codex/skills/`).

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
        ein Entwurf, ein Plan, seine Noten, die Dateien und der Bericht (lesen Sie out1/report.txt, dann out1/plan.json)
python <Skill-Ordner>/scripts/piano.py auto  <Lied> 3 out2 --arrival=stop --left=sections
        was Sie festlegen, gilt; den Rest beantwortet das Lied
python <Skill-Ordner>/scripts/piano.py build <Lied> out1/plan.json out3
        der Plan, wie Sie ihn geändert haben, neu gespielt, jede Zeile wie geschrieben (eine Technik, die die Hände dort nicht halten können, weicht einer einfacheren, und der Bericht sagt es)
python <Skill-Ordner>/scripts/piano.py auto  <Lied> 3 out4 --plan=out1/plan.json
        ein neuer automatischer Plan, der die mit "lock": true markierten Zeilen behält
```

Die vier Fragen haben diese Antworten:

- `--idea=` (die Idee): `returning`, der Anfang der Phrase, die am häufigsten wiederkommt, oft der Refrain; `first`, die ersten Töne der Melodie; `rhythm`, der Rhythmus, den viele ihrer Takte teilen.
- `--left=` (die linke Hand): `grow`, eine Figur, die immer voller wird; `sections`, eine für jede Art von Abschnitt; `bass`, der eigene Bass des Lieds, mit Akkorden auf dem Backbeat.
- `--shape=` (die Stärke): `rise`, immer mehr bis zum Ende; `full`, von Anfang an stark; `two`, ein früher Höhepunkt, eine ruhige Strecke, dann der höchste; `thin`, ab der Mitte immer weniger.
- `--arrival=` (der Weg zur stärksten Stelle): `stop`, die Musik steht einen Moment still; `push`, sie läuft hinauf; `hush`, sie wird davor fast unhörbar.

Eine Antwort, die zu Ihrem Lied nicht passt, wird abgelehnt, und die passenden werden genannt. Um das Lied anders arrangiert zu hören, fügen Sie `--seed=2`, `--seed=3` und so weiter hinzu: Damit kommt jeweils die nächste Reihe von Antworten des Lieds.

Eine Zeile darf nur verlangen, was die Karte ihrer Technik auf der Stufe des Plans (`floridness`, 1 bis 5, oben in plan.json), in der Taktart der
Zeile und in ihrem Tempo erlaubt; alles andere wird abgelehnt, bevor ein Ton gespielt wird, zusammen mit dem, was die Zeile stattdessen erlaubt. Für
eine Technik einer höheren Stufe erhöhen Sie `floridness` und `settings.floridness` zusammen; was die Hände können, bestimmt `settings.difficulty`, und für ein Stück, das Takte hinzufügt
(Vorspiel, Passage, Schluss), gilt `settings.freedom`.

Der automatische Plan wählt auch die Form: Eine Melodie, die allein kommt (eine Stimme) und kürzer als 75 Sekunden ist, wird zwei- oder dreimal gespielt, ihre Stärke nach der Antwort oben.
Ein Lied, das an seiner stärksten Stelle aufhört, bekommt ab 3 einen Schluss; eine Melodie allein bekommt ab 4 auch ein Vorspiel und ab 5 eine Passage vor jeder Wiederholung der Melodie. Alle diese neuen Takte
sind aus der Idee des Lieds gemacht. Die Zeile `form:` im Bericht nennt die Takte des Lieds in der gespielten Reihenfolge. In plan.json können Sie eine Zeile entfernen (ihre
Takte werden dort dann nicht gespielt; Takte, die keine Zeile mehr spielt, nennt der Bericht) oder eine hinzufügen.

Um ein paar Takte selbst zu schreiben: `piano.py bars out1 5 6 --as=write` zeigt die Takte 5 und 6 in einer kurzen Form, die Sie ändern können; setzen Sie sie bei `write` in diese Zeile des Plans und spielen Sie ihn mit `build`.

Jede Fassung kommt in einen neuen Ordner: Ein Ordner, der schon eine Fassung enthält, wird nie überschrieben. `auto --plan` geht vom früheren Plan aus: Seine vier Antworten und die Stärke jeder Zeile bleiben, außer Sie legen eine Antwort neu fest oder fügen `--seed` hinzu (dann kommt für die Antworten, die niemand festgelegt hatte, die nächste Reihe). `lock` ist für `auto --plan` da; eine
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

- **1, am leichtesten**: die Melodie in Einzeltönen; die linke Hand zerlegt jeden Akkord in drei Anschläge. Sie bewegt sich trotzdem über mehr als eine Dezime, für Anfänger ist das also nicht leicht.
- **2, zu Beginn der Mittelstufe**: die Melodie in Einzeltönen, stellenweise mit einem weiteren Ton darunter; die linke Hand zerlegt jeden Akkord in vier Anschläge.
- **3, gute Amateure**: Oktaven, wo die Melodie stark ist, durchlaufende Achtel in der linken Hand.
- **4, Fortgeschrittene**: Sechzehntel in der linken Hand, wo sie am vollsten ist (in einem schnellen Lied Achtel), über etwa drei Oktaven.
- **5, am schwersten**: außer an ruhigen Stellen spielt die rechte Hand auch zwischen den Melodietönen weiter, bis hin zu Sechzehnteln; die Melodie an der stärksten Stelle in Akkorden, und Oktaven im Bass.

So arrangiert es von selbst. Die anderen Techniken kommen durch einen Wunsch oder durch eine geänderte Zeile des Plans: 18 Arten, die Melodie zu setzen, 29 Figuren der linken Hand, 12 Läufe, 11 Übergänge und 11 eigenständige
Einlagen, vom einfachen gehaltenen Akkord bis zu Locked Hands, Stride und einer Kadenz. Die Karte jeder Technik sagt, ab welcher Stufe sie gespielt wird.

**Die anderen Stimmen des Lieds, und vier Einstellungen statt einer**

Ein Lied mit anderen Stimmen als der Melodie (ein music-production-Projekt, MusicXML oder MIDI mit Band) wird standardmäßig mit ihnen arrangiert. Es liest jede Stimme in jedem Abschnitt und jeder Zeile (eine Verdopplung der Melodie, eine zweite Stimme, Akkorde im Rhythmus, gehaltene Akkorde, eine Figuration, ein Riff, eine eigene Linie, den Bass, Bassdrum, Snare, Fills und Hits des Schlagzeugs) und nimmt auf, wofür die beiden Hände Platz haben: Wo die linke Hand dem Bass folgt, spielt sie die Basslinie des Lieds, ihre Akkorde dort, wo die Snare fällt; ab 2 kommen Oktaven dazu, wo eine Stimme die Melodie verdoppelt; ab 3 steht, was ein anderes Instrument spielt, während die Melodie pausiert, an der Stelle der Idee. Die übrigen bleiben weg, und der Bericht sagt es; mit `parts.set` in einer Zeile des Plans lässt sich jede davon verlangen. Jeder Ton, der aus einer Stimme kommt, nennt sie in arrangement.json (das ganze Schlagzeug als `drums`) und, wo er für einen ihrer Töne steht, auch diesen. `--parts=none` nimmt keine dieser Stimmen auf; Bass und Schlagzeug des Lieds leiten dann nur die linke Hand; `--parts=double,comp,drums,bass,counter` (beliebige davon) nimmt nur diese. Eine eingespielte oder humanisierte MIDI-Datei wird so arrangiert, wie sie gemeint war: Töne nahe an einem Sechzehntel oder einer Achteltriole stehen genau dort, freier gespielte behalten ihren Zeitpunkt.

```text
python <Skill-Ordner>/scripts/piano.py auto  <Lied> out5                        jede Einstellung aus dem Lied geschätzt, mit ihrem Grund
python <Skill-Ordner>/scripts/piano.py auto  <Lied> 3 out6 --difficulty=2       alles auf 3, nur die Schwierigkeit auf 2, leichter für die Hände
python <Skill-Ordner>/scripts/piano.py auto  <Lied> out7 --preset=5 --form=own  am vollsten, in der eigenen Form des Lieds (nichts hinzugefügt)
```

Jede der vier geht von 1.0 bis 5.0:

- `--difficulty`: wie schnell sich das Handmodell bewegen und wie weit es greifen kann.
- `--floridness`: wie viel beide Hände spielen. Die Option bestimmt, wie reich die Begleitung der linken Hand wird, ob die Melodie in Einzeltönen, Oktaven oder Akkorden kommt und, über 4, wie viel die rechte Hand zwischen ihren Tönen spielt.
- `--freedom`: wie viele neue Takte hinzukommen. Ab 3 ist ein Schluss möglich, bei einer Melodie allein ab 4 auch ein Vorspiel und ab 5 eine Passage vor jeder Wiederholung der Melodie.
- `--arc`: wie weit die Lautstärke reicht.

`--preset=3` setzt alle vier auf 3, ebenso eine bloße `3`. Was Sie einzeln einstellen, hat Vorrang; ohne Stufe und ohne `--preset` wird alles Übrige aus dem Lied geschätzt. Dazu `--hand=octave|ninth|tenth` (der weiteste Akkord, den eine Hand anschlägt), `--form=own` (die eigene Form des Lieds einmal: nichts hinzugefügt, eine kurze Melodie nicht wiederholt) und `--colour=on` (wo der Abschnitt mit den meisten Zeilen wiederkehrt, höchstens zwei seiner Kadenzen mit einer Tritonussubstitution oder der Mollsubdominante (iv), wo die Melodie passt; standardmäßig aus). Der Bericht nennt jede Einstellung und ihren Grund, eine Zeile je Abschnitt und eine je Zeile, was jede Stimme dort tut, und jede Stelle, die für eine Hand noch zu viel ist. Zwischen zwei Akkorden einer Hand bleibt die Zeit, die der Arm bei der gewählten Schwierigkeit braucht. Was Hände dieser Schwierigkeit in einer Zeile nicht spielen können, weicht etwas Einfacherem, und der Bericht sagt es bei dieser Zeile.

**Der Weg von 0.1**: `--design=off` stellt keine Fragen und wählt die Techniken jeder Zeile aus allen, die es gibt; ein Lied mit Band braucht dann eine halbe Minute bis mehrere Minuten, gelegentlich zehn oder mehr. Ein Plan aus 0.1 lässt sich weiterhin mit `build` spielen.

</details>

<details>
<summary><b>Grenzen</b></summary>

- Es behält die Melodie Note für Note; es komponiert keine neue. Die eigenen Verzierungen eines Instruments gelten nicht als Töne der Melodie und fallen weg: die Vorschlagsnoten einer Partitur und, in einer MIDI-Datei oder einem music-skill-Projekt, Töne unter 60 ms, die eine geblasene, gestrichene oder gesungene Stimme (eine Whistle, eine Fiddle) unmittelbar vor einem anderen anschlägt; die schnellen Töne eines Klaviers bleiben. Von anderen, ebenso kurzen Tönen fällt höchstens einer auf hundert weg. Der Bericht zählt beide.
- Es kann nicht sagen, ob eine Fassung schön ist. Die Prüfungen finden, was ein Pianist nicht spielen könnte oder ein Hörer als Fehler hören würde;
  den Rest müssen Sie beim Hören selbst beurteilen.
- Eine Datei braucht eine Melodie und etwas, woraus sich Akkorde nehmen lassen (Akkordsymbole, eine Akkordspur oder Noten, in denen sie sich erkennen
  lassen); sonst wird sie abgelehnt, und der Grund wird genannt.
- Wo es die Melodie aus den Noten sucht, kann es stellenweise eine falsche Stimme nehmen, vor allem in einem großen Arrangement, manchmal ohne dass der Bericht es sagt: Sehen Sie sich die Stimme an,
  die der Bericht für die Melodie nennt, und nennen Sie, wo sie falsch ist, die richtige mit `--tune`. Bekannt sind diese Fälle, die eine spätere Version beheben soll:
  - Melodie und Begleitung auf einer Spur, die Begleitung fast so laut oder so lang wie die Melodie: Ein Teil der Begleitung kann in die Melodie geraten.
  - Spielt am Klavier die linke Hand eine Phrase der Melodie unter Akkorden der rechten, werden die obersten Töne dieser Akkorde für die Melodie gehalten.
  - Wandert die Melodie innerhalb eines Takts mehr als einmal von einem Instrument zum anderen, kann dort ein Ton fehlen.
  - Ein paar Schläge, die ganz am Anfang oder am Ende eine andere Person singt, oder eine Stimme, die allein singt, bevor eine andere den Text übernimmt, können fehlen.
  - Ein Tempowechsel, der etwa einen Schlag dauert, oder ein kurzer Wechsel samt Rückkehr steht vielleicht nicht in den Noten, und eine Phrase, die durchgehend
    langsamer oder schneller wird, steht vielleicht in einem einzigen Tempo; die MIDI-Datei spielt sie so, wie das Lied es tut.
- Ein Wunsch oder eine gesperrte Zeile, die die Hände nicht spielen können, wird abgelehnt oder mit dem Grund berichtet; nichts Verlangtes geht
  stillschweigend verloren.
- In einer MusicXML-Partitur werden Wiederholungen mit ihren Klammern (erstes Mal, zweites Mal) ausgespielt; den Sprüngen eines D.C., eines D.S. oder einer Coda folgt das
  Programm nicht: Die Partitur wird so, wie sie dasteht, bis zum Ende gelesen, und der Bericht sagt es. Eine Wiederholung in einer anderen wird abgelehnt, weil jedes Programm sie anders spielt:
  Schreiben Sie die Wiederholungen in der Partitur aus, oder nehmen Sie eine daraus exportierte MIDI-Datei.
- In einer MusicXML-Partitur, wenn der Plan mit einem `--tune` gemacht wurde, das eine einzelne Stimme einer Partie nennt (wie `P1:2`), oder `--tune` jetzt eine nennt, und der alte Plan mit dem neuen `--tune` behalten wird (`build` oder `auto --plan`): Eine gesperrte Zeile oder eine Zeile, deren `tune` eine Partie nennt, kann statt ihrer bisherigen Noten die Noten spielen, die diese Partie nach der neuen Lesart hat, und ein nach einem solchen Wechsel gespeicherter Plan kann abgelehnt werden, wenn `--tune` erneut wechselt. Das wird in einer späteren Version behoben; bis dahin erstellen Sie diese Version mit `auto` und dem neuen `--tune` neu, ohne den alten Plan.
- Die Partitur hat höchstens zwei Stimmen je Hand, und die Töne eines Akkords teilen sich einen Notenwert: Wo die MIDI-Datei eine Taste länger hält
  (ein gehaltener gebrochener Akkord, ein Bass unter der eigenen Figur der Hand, ein Ton, den das Pedal noch einmal auffängt), schreibt die Partitur den Ton
  kürzer; wo sie einen Ton eines Akkords innerhalb eines Takts früher loslässt, kann die Partitur ihn so lang schreiben wie die anderen; und jeden
  Ton kann sie bis zu einem halben Schlag länger schreiben, als er klingt.
- Es macht selbst keinen Ton: music-skill rendert seine Fassungen.
- Eine Melodie allein braucht ein, zwei Sekunden; ein Lied von vier oder fünf Minuten mit Band braucht ein paar Sekunden bis eine halbe Minute, auf einem langsamen Rechner länger.
- Taktarten: Die Techniken sind in 58 Taktarten geprüft (jede Gruppierung von fünf bis zwölf Achteln in Zweiern und Dreiern, 5/4 und 7/4 in jeder
  Gruppierung sowie 2/4, 3/4, 4/4, 6/4, 2/2 und 3/8); in einer anderen Taktart, etwa 13/8, wird die Melodie allein über gehaltenen Akkorden gespielt.
- Fehler erscheinen als `ERROR: ...` mit dem Exit-Code 2; eine Fassung, die eine Pflichtprüfung nicht besteht, wird trotzdem geschrieben und berichtet, mit Code 1.
  `doctor` endet mit 1, wenn das Paket nicht so ist, wie es gebaut wurde: Kopieren Sie den Ordner noch einmal. `--help` nach jedem Befehl zeigt,
  wie er benutzt wird.

</details>

## Mitwirken

Fehlerberichte und Höreindrücke sind als [Issues](https://github.com/owoevan-dev/piano-paraphrase/issues) willkommen, in jeder Sprache; [CONTRIBUTING.md](CONTRIBUTING.md) sagt, wie.

## Lizenz

Der Code steht unter [MIT](LICENSE). Die Techniken stammen aus unseren eigenen Klavierstücken und aus der Literatur (auf jeder Karte zitiert). Einige Grenzen der Prüfungen (wie lange die Melodie an einem Übergang warten darf, wie lange eine Reibung klingen darf, wie ähnlich sich zwei Arrangements sein dürfen), wie oft die Idee eines Lieds zurückkehrt, und was in einer Klavierstimme die Melodie von ihrer Begleitung unterscheidet, wurden an gemeinfreien Partituren gemessen (CC-BY-4.0-Ausgaben, genannt in [CREDITS.md](skills/piano-paraphrase/CREDITS.md)); keine Note und keine Figur daraus wird in einem Arrangement verwendet. piano-paraphrase knüpft an die Musik, die Sie damit machen, weder eine Pflicht zur Namensnennung noch eine Lizenzbedingung. Für ein Stück von jemand anderem gelten dessen Bedingungen auch im Arrangement.
