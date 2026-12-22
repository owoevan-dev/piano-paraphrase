"""piano-paraphrase as a plugin of music-skill (its plugin interface 1): what `studio.py run piano-paraphrase ...` starts.

The job file names the command, its options and a new folder. The version goes into `version/` in that folder, made by
the same program the skill uses (`skills/piano-paraphrase/scripts/piano.py`), here in this process, and `result.json`
names its files."""

import json
import sys
import traceback
from pathlib import Path

PIANO = Path(__file__).resolve().parent / 'skills' / 'piano-paraphrase' / 'scripts' / 'piano.py'
FILES = (
    'arrangement.musicxml',
    'arrangement.mid',
    'song.json',
    'plan.json',
    'report.txt',
    'report.json',
    'arrangement.json',
)
PATHS = ('--song', '--plan', '--wishes')  # options that name a file


def finish(out, status, message, files=()):
    """The result the skill reads, and the exit code it expects with it."""
    result = {'result': 1, 'status': status, 'files': list(files), 'message': message}
    (out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    if hasattr(sys.stdout, 'reconfigure'):  # a name the console cannot show is shown by its codes
        sys.stdout.reconfigure(errors='backslashreplace')
    print(message, flush=True)
    return 0 if status == 'ok' else 1


def number(value):
    """A number as the command line takes it: 3.0 is 3, 3.5 stays."""
    return str(int(value)) if float(value) == int(value) else str(value)


def command(job, out):
    """The words of the call to `piano.py`; a ValueError says what is missing or cannot be found."""
    values = dict((name, value) for name, value in job['values'])
    for name in PATHS:
        if name in values and not Path(values[name]).is_absolute():
            raise ValueError(f'{name} needs the full path of the file: a plugin runs in its own folder')
        if name in values and not Path(values[name]).is_file():
            raise ValueError(f'no such file: {values[name]} ({name})')
    song = job.get('project') or values.pop('--song', None)
    values.pop('--song', None)
    if not song:
        raise ValueError(
            'give the song: --project <song.json>, or --song <the full path of a lead sheet, a MusicXML or a MIDI file>'
        )
    if job['command'] == 'build':
        plan = values.pop('--plan', None)
        if not plan:
            raise ValueError(
                "build needs the plan: --plan <the full path of an earlier version's plan.json, as changed>"
            )
        words = ['build', song, plan, str(out / 'version')]
    else:
        setting = values.pop('--setting', None)
        words = ['auto', song] + ([number(setting)] if setting is not None else []) + [str(out / 'version')]
    return words + [f'{k}={number(v) if isinstance(v, (int, float)) else v}' for k, v in values.items()]


def run(words):
    """The skill's own command with these words: its exit code."""
    sys.path.insert(0, str(PIANO.parent))
    import piano

    sys.argv = [str(PIANO), *words]
    try:
        return piano.main()
    except SystemExit as e:  # a refusal, said on the way
        return e.code if isinstance(e.code, int) else 2
    except Exception:
        traceback.print_exc()
        return 2


def main(argv):
    job = json.loads(Path(argv[1]).read_text(encoding='utf-8'))
    out = Path(job['output'])
    try:
        words = command(job, out)
    except ValueError as e:
        return finish(out, 'failed', str(e))
    code = run(words)
    files = [f'version/{name}' for name in FILES if (out / 'version' / name).is_file()]
    if code == 2 or not files:
        return finish(out, 'failed', 'no version was written; the lines above say why')
    said = 'the version is in version/' if code == 0 else 'written, with a fault version/report.txt names'
    return finish(out, 'ok', said, files)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
