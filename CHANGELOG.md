# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-30

Every version is now designed from its song. With the same song, setting and seed, 0.2.0 gives different notes from 0.1.0; `--design=off` plans as 0.1.0 did, with the repairs below.

### Added

- **A design for every version**, from four questions that the song answers by itself: its idea, how the left hand goes on, how the strength runs, and the way into the high point. `--idea`, `--left`, `--shape` and `--arrival` settle one, `--seed` asks for the song's next set of answers, and the report gives each answer with its reason.
- **An idea of the song's own**: a few notes of its tune, or its commonest rhythm, come back where the tune rests, about once in sixteen bars, softer than the tune and never twice alike.
- **A left hand that grows** with the music from opened chords to sixteenths over low octaves, changes from section to section, or follows the song's own bass. Where a pattern is too hard for the chosen setting, the hands first play less of the same pattern, and the report says where.
- **An ending, an opening and passages made from the idea**, and three ways into the strongest place: a stop, a run up, or a bar that comes to rest.
- **What another part plays while the tune rests** is played by the piano, from a floridness of 3.
- **11 more techniques**, 81 in all: 3 left-hand figures, 2 runs, 3 joins and 3 set pieces, verified in the same 58 meters.
- **`bars --as=write`** prints a phrase in the short form that a row's `write` takes, to be rewritten and played again; `SKILL.md` shows one.
- A row's pedal may be `held`: down until the chord or the bar changes.

### Changed

- **What the settings play.** 1: the tune in single notes, each chord opened in three strokes; 2: in four, now and then with a note under the tune; 3: octaves where the tune is strong, over running eighths; 4: sixteenths at the fullest, eighths in a quick song; 5: the right hand plays on between the tune's notes but in the quiet places, up to sixteenths, with chords at the strongest and octaves in the bass. All other techniques are there for a wish or a row of the plan.
- **`--floridness`** is how full both hands are, and **`--freedom`** which bars are added: an ending from 3 and, for a tune alone, an opening from 4 and passages at 5.
- **From a band**, the piano takes the bass line, the parts that double the tune and what a part plays in the tune's rests. The others are left out and named in the report. A row's `parts.set` still asks for any of them.
- **A song with a band** takes seconds instead of minutes.
- **An instrument's own ornaments no longer count as notes of its part.** In a MIDI file or a project, up to three strokes of a blown, bowed or sung part that each sound under 60 ms, straight before a longer note, are left out and counted in the report, as a score's grace notes are. A piano's own are kept, and so are notes written out in a lead sheet or a score.
- **At a difficulty of 1 or 2** no beat is divided in three by one hand and in two by the other.
- **Plans that 0.1.0 made** are built as before but for the two points above and the repairs below: of the nine it was published with, seven play the same to the note. 0.1.0 refuses a plan of 0.2.0.

### Fixed

- In a designed version no figure or run strikes a step of the scale that the song never sounds.
- Notes written out in a row (`write`) keep their keys and count when a chord is completed, and one that the hand cannot hold is named in the report. A mistake in them is named before anything is played.
- A chord that comes in ahead of the bar is not struck again at the bar line sooner than an easy hand can.
- Chord names that stand slightly off the beat in a MIDI file are read as if on it.
- Where two key signatures suit a passage alike, the score takes the one that the rest of the song has.
- A song's key signature is the same at every setting. It used to be read from all that the hands strike, so a florid version could get a different signature from a plain one.
- A MusicXML score with a repeat inside another is refused, with its measures named; before, a phrase of the tune was left out without a word. Where a later repeat has no start sign, the report says where it was taken to begin.
- In MusicXML, a measure with more notes than its meter has room for, such as a cadenza written as one, keeps them all; the extra ones used to fall onto the next bar. A repeat that only one part shows is played, and a pickup played again stands right before its phrase.
- In a MusicXML score of two players who lead by turns, or of singers with one or more instruments between their phrases, the program now follows whoever takes over the tune while the others rest; those phrases used to be left out. The report names the bars.
- In a MIDI file, a phrase of the tune in octaves or chords with rests around it is kept; before, it was taken for an accompaniment and left out.
- The report lists any two or more consecutive bars in which a part plays but no tune sounds.
- The report names the measures of the tune in which nothing is written, as some programs leave them where the page shows a repeated bar (%).
- In a MIDI file, a note without an end no longer takes the end of the next note on the same key. That used to make one long note, which hid the tune under it. Of two tempi or meters at the same moment, the later one holds.
- A piano on one track whose keys ring on, as in a recording turned into MIDI, keeps its tune; about half of it used to be taken for the accompaniment. The report says when this makes its reading of a part less certain.
- The report says where a MIDI file's notes lie off its beats as if by chance, as in a recording turned into MIDI at a set tempo: the bars of such a file are not the music's.
- Under a tune in threes the right hand's broken chord goes in threes at every tempo.
- `chords` in a row of the song's own bars is refused; before, it was accepted and did nothing.
- In a plan written by hand, a row whose `time` names no `feel` is played freely where it is soft or slow, as the planner's rows are.

## [0.1.0] - 2026-12-26

The first public version. It is experimental until 1.0: the options, the plan's format and the notes a setting gives may still change, and this file says where they do.

### Added

- **`auto`**: a song in (a lead sheet, MusicXML, MIDI or a music-skill project), a solo-piano version out, at a setting from 1 to 5, or with four sliders (`--difficulty`, `--floridness`, `--freedom`, `--arc`). It writes a plan of the whole piece, plays it into notes two hands can reach, checks them, and repairs what it can.
- **`build`**: the plan as you changed it, played again, every row as written. Rows marked `"lock": true` are kept by a later `auto --plan`.
- **Wishes** (`--wishes`): what you want before the plan is made, by section, by bars or for the high point.
- **The song's own parts**: drums, bass, comping, doublings and counter-lines of a band are taken into the piano, each note with the part it came from.
- **The tune found** in a MIDI file or a score that does not say which part has it, bar by bar, from the notes, the words under them and the names of the parts, as it passes from one part to another, and out of a piano whose two hands lie on one track; `--tune` names a part or a voice, and the plan keeps it.
- **70 techniques**: 26 left-hand figures, 18 settings of the tune, 10 runs, 8 joins and 8 set pieces, verified in 58 meters.
- **Swing**, stated by a lead sheet, a score or a music-skill project, or found in a MIDI file: both hands swing with the tune, from bar to bar as it says, and the score is written even, under the word Swing from 0.58 up.
- **A score** in MusicXML with dynamics, hairpins, pedal, slurs, chord symbols, section names and fingering (`--fingering=key|all|none`), checked against the notes before it is delivered.
- **`check`**, **`bars`**, **`doctor`** and **`render`** (the last through music-skill), and a plugin of music-skill with the commands `arrange` and `build`; both need music-skill 0.18 or newer.
- Documents in nine languages, and nine example versions of five songs.
