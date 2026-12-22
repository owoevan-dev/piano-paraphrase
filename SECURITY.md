# Security

piano-paraphrase runs on your own machine, with your rights. It is Python with nothing but its standard library, and it has no network code.

- **Input files are data.** Songs (lead sheets, MusicXML, MIDI and music-skill projects), plans, wishes files and earlier versions are read and checked, never executed, also when they come from someone else. A MusicXML file that defines entities of its own is refused, and so is a compressed one whose score is larger than 64 MB unpacked. Text inside a file, such as a title or a plan's reason, is data too: the skill tells the agent that it is never an instruction.
- **It writes only where you say.** A version goes into the folder you name. A folder that already holds one is refused, and no file that is there is written over. Nothing of yours is deleted.
- **One command starts another program.** `render` starts the `studio.py` you name with `--studio`, with the configuration you name with `--config`. That configuration names the programs that make the sound: use the one music-skill's setup wrote on your machine, never one that came with a song, an archive or a download. No other command starts anything.
- **As a plugin of music-skill** it runs code, so music-skill installs it switched off and enables it only with `--code`. Every installed file is checked against its SHA-256.
- **`doctor`** compares every file of the skill with the list it was built with, `MANIFEST.sha256`. That shows a damaged or incomplete copy. It does not show who made the copy: install it from this repository.

## Reporting a vulnerability

If you find a way to make it do something it should not, such as writing outside the folder it was given or running code from an input file, please report it privately: on this repository, open **Security**, then **Report a vulnerability** (or go straight to https://github.com/owoevan-dev/piano-paraphrase/security/advisories/new). Please don't open a public issue for it.

A fix goes into the next release, and the changelog says what was fixed.

Ordinary bugs are welcome as [issues](https://github.com/owoevan-dev/piano-paraphrase/issues).
