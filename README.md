<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <strong>English</strong> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>Your song for solo piano, from plain to florid.</strong></p>

In short: piano-paraphrase is an [Agent Skill](https://agentskills.io) that arranges your song for solo piano. Give it a tune with its chords and a setting, from 1, the easiest, to 5, for a concert pianist's hands. It arranges the whole song for two hands and writes a score, a MIDI file and a report in plain words.

Every note comes from rules you can read: no audio model, no neural network, and the same song, settings and seed give the same notes. Behind the notes stands a plan, one row a phrase. Don't like a passage? Change its row and play it again.

It works on its own or as a plugin of [music-skill](https://github.com/owoevan-dev/music-skill); you need music-skill only to turn a version into sound. It does not arrange as well as Claude Opus writing the notes itself, but it is fast: each song on this page took under a minute.

> **Experimental until 1.0.** The options, the plan's format and the notes a setting gives may still change, so keep the files of a version you like. The checks hold a score to measured limits of the hand, but they do not replace a pianist: try it at the piano before you teach, perform or print it.

https://github.com/user-attachments/assets/5cadb875-a290-4b72-96e5-8a15ac5b5638

<p align="center">The whole of Noon Comes Down the Canyon, indie rock and folk-pop for a band, at setting 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">score</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">the original</a></sub></p>

## One setting, or four

A setting from 1 to 5 is the quick way. Here are four bars of the same song at 1, 3 and 5:

https://github.com/user-attachments/assets/0655cb86-ad98-4aaf-8183-e696b66f4a27

<p align="center"><sub>Whole versions (MP3): <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Scores: <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

That one number sets four things at once, and each can also be set by itself, from 1 to 5:

- **Difficulty**: how much the hands have to do, how far they reach and how fast they run.
- **Floridness**: how full and how decorated the texture is.
- **Freedom**: how much is added to the song: an opening, a run or cadenza into the high point, an ending.
- **Dynamics**: how far apart soft and loud are.

## Listen

Each picture leads to a video of the whole version, its score moving with the music.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/db0d086f-8393-4c84-a139-24ae590b57ad"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: a bar of its score, marked as it plays"></a><br><b><a href="https://github.com/user-attachments/assets/db0d086f-8393-4c84-a139-24ae590b57ad">While the Ink Is Still Wet</a></b><br>the last chorus of a Chinese-style song, from its tune and chords, at setting 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">score</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">the original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/82c4d1d9-7b34-42c8-8780-0f5d18b38373"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf: a bar of its score, marked as it plays"></a><br><b><a href="https://github.com/user-attachments/assets/82c4d1d9-7b34-42c8-8780-0f5d18b38373">Neon Cloverleaf</a></b><br>synthwave, at setting 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">score</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">the original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6b540c83-4a01-4bd3-8038-69837fc79e97"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads: a bar of its score, marked as it plays"></a><br><b><a href="https://github.com/user-attachments/assets/6b540c83-4a01-4bd3-8038-69837fc79e97">A Braid of Three Roads</a></b><br>a fantasy theme, Celtic in colour, at setting 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">score</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">the original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/caabe207-1e23-4c37-abf7-d0d0dc9a369a"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons: a bar of its score, marked as it plays"></a><br><b><a href="https://github.com/user-attachments/assets/caabe207-1e23-4c37-abf7-d0d0dc9a369a">The Haystack Beacons</a></b><br>a trailer cue for full orchestra, at setting 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">score</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">the original</a></sub></td>
</tr>
</table>

Each version is what one command wrote: no row of its plan and no note was changed by hand. music-skill plays them on the [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) by Alexander Holm. The five songs are examples of [music-skill](https://github.com/owoevan-dev/music-skill). The songs, all the piano versions and the recordings are [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The scores, MIDI files, plans and reports are in [examples](examples).

## What it can do

- **Reads** lead sheets, MusicXML, MIDI and [music-skill](https://github.com/owoevan-dev/music-skill) projects: notes, not recordings.
- **Writes** a score with dynamics, pedal, slurs, chord symbols and fingering, for MuseScore or another notation program, and a MIDI file of the two hands.
- **Fits the player**: what does not fit the chosen setting's hands is left out, the least important note first; the tune and a chord's bass stay.
- **Takes in the band**: the song's own drums, bass, rhythm chords and second lines go into the piano too, more of them the higher the setting.
- **Follows your wishes**: the second verse quieter, octaves at the high point, a rock left hand in the chorus. A phrase you like can be locked.
- **Checks its work**: the tune kept and in front, the reach, a clear low register, no clashes with the tune, a clean pedal. A fault is shown with its bars and what to change.
- **Runs** as an agent skill, by hand, or as a plugin of music-skill.

## Quick start

1. **Install it.** In Claude Code:

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   In the Codex CLI: `codex plugin marketplace add owoevan-dev/piano-paraphrase`, then `codex plugin add piano-paraphrase@piano-paraphrase`. Other agents: `npx skills add owoevan-dev/piano-paraphrase`. All it needs is Python 3.10 or newer. [More ways](#install).
2. **Ask for a version** in plain words, with your song's file:

   > Arrange song.mid for solo piano, for an intermediate player.

   > Make the second verse quieter, and keep the last chorus as it is.
3. **Open the score**, `arrangement.musicxml`, in MuseScore or another notation program, or the MIDI file in a DAW.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
    <img src="docs/images/pipeline.svg" alt="Read, Plan, Play, Check, Write" width="900">
  </picture>
</p>

<details>
<summary><b>The steps in detail</b></summary>

- **A plan first.** One row a phrase: how the tune is set (single notes, sixths, octaves, chords, locked hands...), what the left hand does (a held
  chord, an Alberti bass, a walking bass, stride...), the runs between notes, how the row leads into the next, loudness, time and pedal, and the
  reason for each choice in words.
- **Notes a pianist can play.** A model of the hand (reach, speed, how long a key must stay down) decides what fits at the chosen setting; what does
  not fit is left out, the least important note first. The tune and a chord's bass never go; a leap of the tune
  that is faster than the setting's hand stays too, and the report counts it.
- **Checks.** The tune kept and heard, reach, one key one note, no unwanted silence, a clear low register, no clashes with the tune, every chord's
  defining tones (and, for jazz chords, every written tension), the tune in front, a clean pedal. A fault is shown with its bars and what to change.
- **70 techniques**, each with its own card: the meters, settings and tempi it is made for, where it comes from, and the pattern that must be in the
  final notes for it to count.

</details>

## More

<a id="install"></a>

<details>
<summary><b>Install</b></summary>

It runs wherever your agent can run Python 3.10 or newer, and needs nothing else.

**Claude Code** (recommended):

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

**Other agents**: `npx skills add owoevan-dev/piano-paraphrase`, or copy the folder `skills/piano-paraphrase` into your agent's skills folder (Claude Code's is `~/.claude/skills/`, Codex's `~/.codex/skills/`).

**As a plugin of music-skill** (0.18 or newer), to run it on a music-skill project. A plugin of this kind runs with your own rights, so music-skill enables it only with `--code`:

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

The version is written to `out1/version`. `arrange` takes the options of `auto` below, and `--song=` where there is no project; `build` takes `--plan=`, a plan you changed. A plugin runs in its own folder, so give every file by its full path.

**By hand**: the command is `python <skill folder>/scripts/piano.py` (`python3` on most macOS and Linux systems); run it from your own folder, where your songs and output folders are. Check the install with `python <skill folder>/scripts/piano.py doctor`: it prints the Python version, checks every file against `MANIFEST.sha256`, and arranges the example.

It reads the files you name, writes only into the folder you name (`doctor` into a temporary one that it removes), never over a file that is there, and has no network code: [PRIVACY.md](PRIVACY.md).

</details>

<details>
<summary><b>Using it</b></summary>

The usual way is **automatic first, then adjust**. With the example that comes in the package:

```text
python <skill folder>/scripts/piano.py auto  <skill folder>/examples/ink.lead.txt 3 out1
        a plan, its notes, the files and the report (read out1/report.txt, then out1/plan.json)
python <skill folder>/scripts/piano.py build <song> out1/plan.json out2
        the plan as you changed it, played again, every row as written (a technique the hands cannot keep there gives way, and the report says so)
python <skill folder>/scripts/piano.py auto  <song> 3 out3 --plan=out1/plan.json --seed=2
        a new automatic plan that keeps the rows you marked "lock": true
```

A row may ask only for what its technique's card allows at the plan's setting (`floridness`, 1 to 5, at the top of plan.json), in the row's meter
and at its tempo; anything else is refused before a note is played, with what the row allows instead. For a technique of a higher setting, raise
`floridness`. Where the plan also has `settings` (a song with other parts than the tune, or any of the four settings below), raise `settings.floridness` with it; the hands are then
`settings.difficulty`'s, and a piece that adds bars (an opening, a cadenza, an ending) goes by `settings.freedom`.

The automatic plan chooses the form too: a tune that comes alone (one part) and lasts under 75 seconds is played two or three times, plainly first and
strongest last, and a plan may add an opening, a run or a cadenza into the high point, and an ending; the report's `form:` line gives the song's
bars in the order played. In plan.json you may remove a row (its bars are then not played there; the report names bars that no row plays any more) or add one.

Every version goes into a new folder: one that already holds a version is never written over. `lock` is for `auto --plan`; a locked row is
found again by its bars and by which time those bars come (a song played twice has two rows of the same bars). A locked row the new plan has no
place for is refused, with the row named. Where the song has other parts, a locked row keeps the ones it took, in `build` too.

You may say what you want before the automatic plan, in a small file (`--wishes=wishes.json`):

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`: `all`, `peak` (every row of the high point), `section:<name>` (every section of that name, each time it is played, with or without a number after it: `section:chorus` takes chorus1 and chorus2 alike; a second section of the same name is `<name> 2`, a third `<name> 3`, and a name with its number takes that one alone), or `bars:<first>-<last>` (the song's bars, counted as they are played: a pickup is bar 1, and a MusicXML score's repeats count each time; the report shows them beside each row, and the printed measure numbers where those differ).
- What a wish asks: `tune` (a setting of the tune), `left` (a left-hand figure), `quiet` (true), `strong` (true: stronger than planned, the rows in the order of strength they had) or `energy` (0 to 1). Of two wishes for one row the later is kept.
- A wish that names no row, an unknown key or an unknown name, or an energy outside 0 to 1 is refused, with what there is. A wish a row cannot keep
  is said so in the report, row by row, with the reason.

The output folder holds:
- `report.txt`: the report in plain English (what was read, the checks with what to change, the wishes and locks, the repairs on the way, the form, the
  rows); `report.json` holds the same and more.
- `plan.json`: the plan, one row a phrase.
- `arrangement.mid`: the two hands as MIDI.
- `arrangement.musicxml`: the score, for MuseScore or any notation program: two staves with key signatures, rests and at most two voices a hand;
  dynamics, the pedal, slurs, the chord symbols and the song's section names; and fingers where a pianist needs one (`--fingering=all` prints
  every note's but an ornament's, `--fingering=none` nobody's, in `auto` and `build`). Every note of the version stands in it at the place a reader expects, at most
  an eighth of a beat from where it is played (a rolled chord stands together under its sign, ornaments before their note, and swung eighths are written
  even, under the word Swing from 0.58 up).
- `arrangement.json`: every note, as data (its `row` fields count from 0; plan.json and the report count from 1).
- `song.json`: a music-production project of the piano version.

To hear it, with [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 or newer installed (its skill is called music-production, and so is its project format):

```text
python <skill folder>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<its config.json> [--draft]
```

The audio goes to `out1/render/preview.mp3`, with `master.wav` and `master.flac` beside it (no FLAC with `--draft`); the music skill may also keep a `cache` folder in `out1`.

</details>

<details>
<summary><b>Lead sheets</b></summary>

A text file: a few header lines, then one line a bar, its chords and its notes. As in `examples/ink.lead.txt`:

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

- `meter:` such as `4/4`, `6/8` or `7/8 = 2+2+3` (the grouping of the beats); `tempo:` quarter notes a minute. Either may also stand between bars:
  it holds from the next bar on.
- `swing: 0.67` plays the eighths long and short: the first of each pair takes 0.67 of it (0.5 is even, 0.8 the most). The notes are written even.
  `swing: 0.6 16ths` swings the sixteenths, the only ones that can in 6/8 and 12/8. It may stand between bars too: after `swing: 0.5` the notes are even again, and the first line
  repeated swings them again (a song has one swing).
- `section: <name> <bars>` names the bars that follow.
- A bar: its chords, then `|`, then its notes. A chord inside the bar takes its beat, counted from 1 in quarter notes: `C G7@3` (in 6/8, `@2.5` is the fourth eighth). A note is its pitch and its length in
  quarter notes (`C5/1.5`, a third of one `C5/1/3`); `r/1` is a rest. A bar may hold fewer beats than its meter (it rests at its end). Its last note may ring on past the bar
  line, the next bar resting meanwhile; a note or rest that would begin after the bar's end is refused, with its line.

</details>

<details>
<summary><b>MusicXML and MIDI</b></summary>

- The tune: the part you name with `--tune=<part>` (in MusicXML `--tune=P1:2` names one voice of it); else, in MusicXML, the voice with lyrics; else the part whose notes read most like a tune, bar
  by bar (names such as Melody, Vocal or Lead count), so that it may pass from one part to another and back. In a song of few parts this is mostly right; in a large arrangement whose lead passes between many instruments, expect some passages from a wrong part. The report says which part has it from where to where. Of a part that plays chords too, as a piano on one track, the top notes that are not the accompaniment's are taken. Of a score of one or two parts without lyrics it is the voice of the first part that is on top in the most bars, and another where that one rests. A file of chords alone is usually refused, with its parts named; but the chords' top notes, or a part that moves while they hold (a bass, say), may be taken for the tune instead, and the report names the part it took.
- The chords: MusicXML's chord symbols (`<harmony>`); in MIDI, the text events of the stream you name with `--chords=<track:kind>` (kind: `markers`,
  `lyrics`, `text` or `cues`, the cue points), else of a track named `chords` or `harmony`, else of the one stream that holds chords. With none, they are recognised from the
  notes. A file whose chords could come from two streams is refused with the streams named. A stream that could hold chords or section names alike (short names such as C F G7 C) is not taken on its own: where no other stream holds chords, the file is refused with that stream named, and you confirm it, as `--chords=0:cues`.
- A music-production project (`song.json`) gives its melody and its chords; `--tune` names another part.
- Swing: a score says it with the word Swing or Shuffle (from there to the word Straight), a project with its parts' `performance.swing`, and a MIDI file with off-beats (a dozen at least) that are late
  throughout. The version swings with it in both hands.

</details>

<details>
<summary><b>Settings</b></summary>

- **1, the easiest**: a note or two at a time, slow moves, in places three notes against two. The tune alone or with thirds, sixths or octaves, a held or gently broken chord under it.
- **2, an early intermediate's hands**: thirds and sixths, simple broken chords, a few short runs.
- **3, a good amateur's**: octaves and chords in the tune, Alberti, nocturne and walking basses, runs and joins.
- **4, an advanced player's**: locked hands, octave runs, hands in turn across the keyboard, a cadenza.
- **5, a concert pianist's**: layered and hammered textures, the tune in the middle, big set pieces.

A technique's card says from which setting it is played; some begin lower than the line where they are named here (hammered chords at 4, the tune in
the middle from 2, locked hands from 3).

**The song's own parts, and four settings instead of one**

A song with other parts than the tune (a music-production project, MusicXML or MIDI with a band) is arranged with them by default. It reads
every part in every section and row (a doubling of the tune, a second line, chords in a rhythm, held chords, a figuration, a riff, a line of
its own, the bass, the drums' kicks, snares, fills and hits) and the piano takes them in, each from its own setting: the left hand keeps the figure
the plan chose and fills it with the song's own drums, bass, figuration or held chords; the right hand doubles the tune in octaves where a part doubles it,
strums in the guitar's rhythm under the tune, plays the second line or the counter-line, and the drums' hits and fills. Every note taken from a
part names it in arrangement.json (the drum kit as `drums`), and, where it stands for one of that part's notes, the note. `--parts=none` takes none of these parts in: the song's bass line and drums only guide the left hand then (the chords' basses, and the figures `line` and `kit`);
`--parts=double,comp,drums,bass,counter` (any of them) takes only those. A MIDI file that was
played in or humanised is arranged as it was meant: every note at the sixteenth or eighth triplet near it, a freer one at its own time.

```text
python <skill folder>/scripts/piano.py auto  <song> out4                       every setting estimated from the song, each with its reason
python <skill folder>/scripts/piano.py auto  <song> 3 out5 --difficulty=2       setting 3, but easier on the hands
python <skill folder>/scripts/piano.py auto  <song> out6 --preset=5 --form=own  the fullest, in the song's own form (nothing added)
```

Each of the four goes from 1.0 to 5.0:

- `--difficulty`: the hands' work: the hand model's speed and reach, the runs' rates.
- `--floridness`: the texture: which cards and textures, how bright.
- `--freedom`: what is added: an opening, a run or cadenza into the high point, a tag, an ending, the tune's call heard again.
- `--arc`: the dynamics: how wide the loudness goes, and the quiet place.

`--preset=3` sets all four, and so does a plain `3` in a song with other parts. A tune alone (or a song with `--parts=none`) is arranged by a plain `3` as one setting, unless an option of this
section comes with it; for a tune alone, an earlier plan that has `settings` does the same. A slider named on its own wins; with no setting and no `--preset`, one not named is estimated from the song. Also
`--hand=octave|ninth|tenth` (the widest chord a hand strikes), `--form=own` (the song's own form once: nothing added, a short tune not played again)
and `--colour=on` (where the section with the most rows comes again, at most two of its cadences with a tritone substitute or the minor iv, if the tune fits; off by
default). The report says each setting and its reason, a line a section and a line a row of what each part does there, and any place
that is still too much for one hand. Two chord strokes of one hand are kept apart by the time the arm needs at the chosen difficulty. Where `--floridness` asks for more than
hands at that `--difficulty` can hold in this song, or where a lower value gives those hands more notes, it gives way by half steps, at most down to the difficulty's value (by half a step at most where it is under the difficulty). The report says which value
was played and why.

</details>

<details>
<summary><b>Limits</b></summary>

- It keeps the tune, note for note; it does not compose a new one. (Notes too short to be meant, under 60 ms, may be left out, at most one for every hundred notes of the tune; the report counts them.)
- It cannot tell whether a version is beautiful. The checks find what a pianist could not play or a listener would hear as a mistake; listening
  decides the rest.
- A file needs a tune and something to take chords from (chord symbols, a chord track, or notes to recognise chords in); otherwise it is refused, and
  the reason is given.
- Where it finds the tune from the notes, it can take a wrong part in places, above all in a large arrangement, at times without the report saying so: look at the part the report names
  for the tune, and where it is wrong, name the right one with `--tune`. The known cases, to be mended in a later version:
  - a tune and its accompaniment on one track, the accompaniment nearly as loud or as long as the tune: some of the accompaniment may be taken into the tune;
  - a tune passed between instruments more than once inside a bar may lose a note there;
  - a few beats sung by another singer at the very beginning or end, or a voice that sings alone before another takes up the words, may be left out;
  - a change of tempo that lasts about a beat, or a short change and its return, may go unmarked in the score, and a phrase that slows down or speeds up
    throughout may be marked at one tempo; the MIDI file plays them as the song does.
- A wish or a locked row the hands cannot play is refused or reported with the reason; nothing asked is dropped silently.
- In a MusicXML score, repeats and their endings are played out; the jumps of a D.C., a D.S. or a coda are not followed: the score is read to its end as it stands, and the report
  says so.
- In a MusicXML score, where the plan was made with `--tune` naming one voice of a part (as `P1:2`) or `--tune` now names one, and the old plan is kept with the new `--tune` (`build`, or `auto --plan`): a locked row, or a row whose `tune` names a part, may play the notes that part has as read now instead of the notes it had, and a plan saved after such a change may be refused when `--tune` changes again. To be mended in a later version; until then, make that version again with `auto` and the new `--tune`, without the old plan.
- The score has at most two voices a hand, and the notes of a chord share one value: where the MIDI file holds a key down longer (a broken
  chord held down, a bass held under the hand's own figure, a note the pedal catches again), the score writes the note shorter; where it lets one note of a
  chord go earlier inside a bar, the score may write it as long as the others; and any note may be
  written up to half a beat longer than it sounds.
- It makes no sound by itself: music-skill renders its versions.
- A tune alone takes a few seconds. A song of four or five minutes with a band takes from half a minute to several minutes, and now and then ten or more.
- Meters: its techniques are verified in 58 meters (every grouping of five to twelve eighths in twos and threes, 5/4 and 7/4 in every grouping,
  and 2/4, 3/4, 4/4, 6/4, 2/2 and 3/8); in another meter, such as 13/8, the tune is played alone over held chords.
- Errors go to the screen as `ERROR: ...` with exit code 2; a version with a hard fault is still written and reported, with exit code 1. `doctor`
  exits with 1 when the package is not as built: copy the folder again. `--help` after any command prints how to use it.

</details>

## Contributing

Bug reports and listening notes are welcome as [issues](https://github.com/owoevan-dev/piano-paraphrase/issues), in any language; [CONTRIBUTING.md](CONTRIBUTING.md) says how.

## Licence

The code is [MIT](LICENSE). The techniques come from our own piano pieces and from the literature (cited on each card). Some of the checks' limits (how long the tune may wait at a join, how long a clash may ring, how alike two arrangements may be) and what tells the tune of a piano part from its accompaniment were measured in public-domain scores (CC BY 4.0 editions, credited in [CREDITS.md](skills/piano-paraphrase/CREDITS.md)); no note or figure of them is used in an arrangement. piano-paraphrase adds no credit or licence condition to the music you make with it. A song by someone else keeps its own terms, in the arrangement too.
