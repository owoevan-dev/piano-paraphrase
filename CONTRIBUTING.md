# Contributing

Thanks for wanting to help. piano-paraphrase is maintained by one person, so here is how help works best. Everyone who takes part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

## Issues are welcome

- **A version that went wrong.** Paste the command and the error, or the report's line that is not `ok`, and say what you expected. Attach the song if you have the right to share it.
- **Music that sounds wrong, or cannot be played.** Say where (the bar, as the report or the score numbers it) and what you hear or what your hand meets: a clash, a stiff place, a jump, a finger no pianist would use. Notes like these are the most useful feedback the project gets.
- **A technique you miss.** Describe it, and name a teaching book, a paper or a public-domain piece where it is shown.
- **Questions** go to issues too.

Write in any language you like.

## Pull requests

Small pull requests to the text are welcome, and so are new translations. For every change in the code, open an issue first, so that no time goes into something that cannot be taken.

**Open for now:**

- The README and its translations. A new translation is a `README.<language>.md`. Add its link to the line of languages at the top of every README. The picture under How it works is text as well: copy `docs/images/pipeline.svg` and `pipeline-dark.svg` under the new language's name and translate their words.
- Corrections to `SKILL.md` below its frontmatter.

**An issue first:** every change in the code, the cards or the tests, however small. One changed number can change every arrangement, so a change is tried on many songs and at every setting before it is taken.

**How a pull request goes:**

- Keep it to one topic. Say what it changes, why, and how you checked it.
- Give the source of every figure, rule or style fact, with its licence where it has one.
- `SKILL.md` is a set of instructions an AI agent carries out on someone's computer, so it is read as carefully as code. Every new link, command and instruction needs a reason.
- The maintainer reads each pull request before its CI runs, so the checks may take a while to start.
- You are credited in the changelog. By opening a pull request or posting a patch you agree that it may be used under the project's MIT licence.

## What the project will not take

- An audio or music model inside the skill. The notes come from rules.
- Notes, figures or whole passages copied from music under copyright, and data under NC, ND, share-alike or unclear terms.
- A package to install. The code needs Python and nothing else.

## Where things are

The skill is in `skills/piano-paraphrase/`: `scripts/piano.py` holds the commands, and the work is done in the modules of `piano_paraphrase/`. The plugin of music-skill starts at `plugin_entry.py`, which runs the same commands.

| What | Where its work is done, in `piano_paraphrase/` | Checked in `tests/` |
|---|---|---|
| Reading a song | `song.py`, `leadsheet.py`, `musicxml.py`, `midifile.py`, `melody.py` (which part has the tune), `recognise.py`, `sources.py`, `chords.py`, `meter.py` | `test_reading.py` |
| Swing, from reading to the files | `swing.py` | `test_swing.py` |
| The plan: one row a phrase | `plan.py`, `design.py` (the four answers and what they make of the rows), `rules.py`, `profile.py` | `test_design.py`, `test_versions.py` |
| The song's own parts | `parts.py`, `variants.py`, `borrow.py`, `colour.py`, `resolve.py`, `measures.py` | `test_versions.py` |
| The techniques and their cards | `cards.py`, `cards.json`, `families.py`, `left.py`, `growing.py`, `idea.py`, `figures.py`, `pieces.py` | `test_cards.py`, `test_design.py` |
| The notes, the hands and the playing | `engine.py`, `settle.py`, `hands.py`, `perform.py`, `make.py` | `test_versions.py` |
| The checks and the report | `check.py`, `joins.py` | `test_versions.py` |
| The score | `notation.py`, `marks.py`, `fingering.py`, `score.py` | `test_score.py` |
| The files of a version | `write.py` | `test_files.py`, `test_commands.py` |
| The commands | `scripts/piano.py`; `plugin_entry.py` for music-skill | `test_commands.py`, `test_plugin.py` |

`tests/test_examples.py` arranges the last chorus of While the Ink Is Still Wet and Neon Cloverleaf again (four of the nine examples, whose songs are here), compares every note, and holds the score of every example to its MIDI file. `tests/test_repository.py` holds the documents, the manifests and the links to the code.

## Running the tests

Nothing needs installing:

```bash
python -m unittest discover -s tests
```

`git add` a new file first: the tests that read every file of the repository read the ones git lists.

After a change to any file of the skill, write its lists of files again, or the tests (and the `doctor` of every user) find it changed:

```bash
python tools/manifest.py
```

CI also reads the code with [Ruff](https://docs.astral.sh/ruff/) and holds it to the one layout its formatter gives. `ruff.toml` has the settings. Install the version CI has:

```bash
python -m pip install ruff==0.17.7
ruff check --no-cache .
ruff format --no-cache .        # lays the code out; CI runs it with --check, which changes nothing
```
