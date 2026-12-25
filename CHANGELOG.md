# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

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
