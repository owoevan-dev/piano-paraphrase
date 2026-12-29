# Examples

Nine versions of five songs. One command wrote each of them with the first seed, and nobody changed a row of its plan or a note by hand.

| Version | Song | Recording |
|---|---|---|
| [while-the-ink-is-still-wet/setting-1](while-the-ink-is-still-wet/setting-1) | While the Ink Is Still Wet, the last chorus: a tune with its chords, from a Chinese-style song for erhu ([lead sheet](../skills/piano-paraphrase/examples/ink.lead.txt), [the whole song](https://github.com/owoevan-dev/music-skill/blob/v0.18.0/examples/while-the-ink-is-still-wet/song.json)) | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-1.mp3) |
| [while-the-ink-is-still-wet/setting-3](while-the-ink-is-still-wet/setting-3) | the same | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3) |
| [while-the-ink-is-still-wet/setting-5](while-the-ink-is-still-wet/setting-5) | the same | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-5.mp3) |
| [noon-comes-down-the-canyon/setting-1](noon-comes-down-the-canyon/setting-1) | Noon Comes Down the Canyon, indie rock and folk-pop for a band ([project](https://github.com/owoevan-dev/music-skill/blob/v0.17.0/examples/noon-comes-down-the-canyon/song.json)) | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3) |
| [noon-comes-down-the-canyon/setting-3](noon-comes-down-the-canyon/setting-3) | the same | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3) |
| [noon-comes-down-the-canyon/setting-5](noon-comes-down-the-canyon/setting-5) | the same | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3) |
| [neon-cloverleaf/setting-3](neon-cloverleaf/setting-3) | Neon Cloverleaf, synthwave ([project](neon-cloverleaf/song.json)) | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3) |
| [a-braid-of-three-roads/setting-4](a-braid-of-three-roads/setting-4) | A Braid of Three Roads, a fantasy theme, Celtic in colour ([project](https://github.com/owoevan-dev/music-skill/blob/v0.17.0/examples/a-braid-of-three-roads/song.json)) | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3) |
| [the-haystack-beacons/setting-5](the-haystack-beacons/setting-5) | The Haystack Beacons, a trailer cue for full orchestra ([project](https://github.com/owoevan-dev/music-skill/blob/v0.17.0/examples/the-haystack-beacons/song.json)) | [MP3](https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3) |

Each folder holds:

- `arrangement.pdf`: the score, engraved by MuseScore Studio from `arrangement.musicxml`.
- `arrangement.musicxml` and `arrangement.mid`: the score and the two hands as the command wrote them.
- `plan.json`: the answers to the four questions about the song, then the plan, one row a phrase, each with its reason.
- `report.txt`: the answers with their reasons, what was read, what was checked, and the rows.

The command writes three more files, left out here for their size: `arrangement.json`, `report.json` and `song.json`.

## Make them yourself

From the folder of this repository:

```text
python skills/piano-paraphrase/scripts/piano.py auto skills/piano-paraphrase/examples/ink.lead.txt 5 my-chorus
python skills/piano-paraphrase/scripts/piano.py auto examples/neon-cloverleaf/song.json 3 my-cloverleaf
```

The other songs are arranged the same way from their projects, linked above.

## Rights

The songs are examples of [music-skill](https://github.com/owoevan-dev/music-skill). The songs, all the piano versions and the recordings are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The project file of Neon Cloverleaf is music-skill's own, with its [MIT licence](neon-cloverleaf/LICENSE) beside it. The recordings were rendered with music-skill from each version's own project. Their piano is the [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) V3 by Alexander Holm, which its author has placed in the public domain; music-skill trims, levels and repairs its takes.
