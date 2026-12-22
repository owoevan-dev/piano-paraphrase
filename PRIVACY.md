# Privacy

piano-paraphrase is a skill: instructions and Python scripts that your agent runs. It has no server, no account and no telemetry.

- **What it reads**: the song, the plan, the wishes file or the earlier version you name, and its own files. Nothing else on your disk is looked for.
- **What it writes**: each version into the folder you name; it never writes over a file that is there. `doctor` arranges the example into the system's temporary folder and removes it. Python keeps its bytecode cache next to the scripts. Nothing is written anywhere else.
- **What it sends**: nothing. There is no network code in it.
- **What it starts**: nothing, except for `render`, which starts the music-production skill's `studio.py` where you name it (`--studio`), with the configuration you name. What that program does is told in [music-skill's own privacy page](https://github.com/owoevan-dev/music-skill/blob/main/PRIVACY.md).
- **What it keeps**: nothing. There is no service to keep anything.

A version holds the title of your song (for a MusicXML or MIDI file without one, the file's name), the names of its parts and sections, its notes, and what you wrote into its plan, because it is an arrangement of it. It holds no path of your computer and no user name of its own accord. If a title, a name or a remark says who you are, so do the version's files: look at them before you share them.

Where the scripts run depends on your agent: on your computer in Claude Code or Codex, or in the agent's own sandbox in a chat. What you send to the agent is covered by that agent's privacy policy.

Questions: open an issue at https://github.com/owoevan-dev/piano-paraphrase/issues.
