"""piano-paraphrase: a song in, a solo-piano version out, plain to florid (setting 1 to 5).

    python <skill folder>/scripts/piano.py auto   <song> [<setting 1-5>] <out folder> [--seed=N] [--tune=<part>] [--chords=<track:kind>]
                                                  [--idea=returning|first|rhythm] [--left=grow|sections|bass] [--shape=rise|full|two|thin]
                                                  [--arrival=stop|push|hush] [--design=on|off]
                                                  [--wishes=<wishes.json>] [--plan=<earlier plan.json>] [--parts=none|<double,comp,drums,bass,counter>]
                                                  [--difficulty=<1.0-5.0>] [--floridness=<1.0-5.0>] [--freedom=<1.0-5.0>] [--arc=<1.0-5.0>]
                                                  [--hand=octave|ninth|tenth] [--form=own] [--colour=on|off] [--preset=<1-5>]
                                                  [--fingering=key|all|none]
    python <skill folder>/scripts/piano.py build  <song> <plan.json> <out folder> [--tune=<part>] [--chords=<track:kind>] [--fingering=key|all|none]
    python <skill folder>/scripts/piano.py check  <out folder>
    python <skill folder>/scripts/piano.py bars   <out folder> <first bar> <last bar> [--as=write]
    python <skill folder>/scripts/piano.py doctor
    python <skill folder>/scripts/piano.py render <out folder> --studio=<music-production studio.py> --config=<its config.json> [--draft]

Run it from your own folder: the song, the plan and the out folder are read from there.  <song>: a music-production project (song.json), a lead
sheet (.txt), MusicXML (.musicxml, .xml, .mxl) or a standard MIDI file (.mid, .midi).  An out folder that already holds a version is never written
over: give a new one.  Errors go to stderr as "ERROR: ..." with exit code 2; a version with a hard fault is written and reported, with exit code 1, and
doctor exits with 1 when the package is not as built.  --help after any command prints this."""

import difflib
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
OPTIONS = {
    'auto': (
        'idea',
        'left',
        'shape',
        'arrival',
        'design',
        'seed',
        'tune',
        'chords',
        'wishes',
        'plan',
        'parts',
        'difficulty',
        'floridness',
        'freedom',
        'arc',
        'hand',
        'form',
        'colour',
        'preset',
        'fingering',
    ),
    'build': ('tune', 'chords', 'fingering'),
    'check': (),
    'bars': ('as',),
    'doctor': (),
    'render': ('studio', 'config', 'draft'),
}
BARE = ('draft',)  # options that take no value
# given twice is refused
ONCE = (
    'idea',
    'left',
    'shape',
    'arrival',
    'design',
    'parts',
    'difficulty',
    'floridness',
    'freedom',
    'arc',
    'hand',
    'form',
    'colour',
    'preset',
    'fingering',
)


def fail(msg):
    print(f'ERROR: {msg}', file=sys.stderr)
    sys.exit(2)


def flags(argv, command):
    """The options and the other words of a command line; an option the command does not know, or one without its value,
    is refused by name."""
    out, words = {}, []
    for a in argv:
        if not a.startswith('--'):
            words.append(a)
            continue
        k, eq, v = a[2:].partition('=')
        if k not in OPTIONS[command]:
            near = difflib.get_close_matches(k, OPTIONS[command], n=1)
            fail(
                f'{command} has no option --{k}'
                + (f'; did you mean --{near[0]}?' if near else '')
                + (
                    f' (its options: {", ".join("--" + o for o in OPTIONS[command])})'
                    if OPTIONS[command]
                    else ' (it takes none)'
                )
            )
        if k not in BARE and not v:
            fail(f'--{k} needs its value after "=", as --{k}=<...>')
        if k in ONCE and k in out:
            fail(f'--{k} is given twice ({out[k]} and {v}): give it once')
        out[k] = v
    return out, words


def read_json(path, what):
    p = Path(path)
    if not p.is_file():
        fail(f'no such file: {path} ({what})')
    try:
        return json.loads(p.read_text(encoding='utf-8-sig'))  # a plan saved with a byte-order mark reads too
    except json.JSONDecodeError as e:
        fail(f'{path} is not valid JSON ({what}): line {e.lineno}, column {e.colno}: {e.msg}')
    except UnicodeDecodeError:
        fail(f'{path} is not a UTF-8 text file ({what})')


def with_plan(song, path, what, f):
    """The song, and the plan of an earlier version of it: of the right shape and of this song. The song is read as it was
    for that version, by the `--tune` and `--chords` the plan keeps, unless they are given again."""
    from piano_paraphrase.plan import shape

    plan = read_json(path, what)
    bad = shape(plan)
    if bad:
        fail(f'{path} ({what}) has mistakes: ' + '; '.join(bad))
    for k, v in plan.get('read', {}).items():
        f.setdefault(k, v)
    song = load_song(song, f)
    if plan.get('title') and plan['title'] != song.title:
        fail(
            f"{what} was made for '{plan['title']}', not for '{song.title}': give the song it was made for (or, for the same song "
            'under another name, change the title in the plan)'
        )
    return song, plan


def as_it_was(song_path, plan, f, asked, song):
    """The song as it was read for an earlier plan: by the plan's own `read` where `--tune` is given anew; else the song."""
    if asked is None or asked == (plan.get('read') or {}).get('tune'):
        return song
    return load_song(song_path, {**{k: v for k, v in f.items() if k == 'chords'}, **(plan.get('read') or {})})


def read_anew(before, plan, song, earlier=False):
    """The plan for the song read by a new `--tune` (`song`, as read now; `before`, as it was read for the plan): its
    locked rows and rows that name their tune's phrases or notes get the part their tune came from then, as that part is
    named now, so that they keep it; (the plan, what the report says of such rows whose tune came from more than one
    part, or None, and their bars). The plan as it is where `--tune` is not given anew. Such rows are named with their
    bars, and as the earlier plan's where a new plan numbers its rows anew (`auto --plan`)."""
    if before is song:
        return plan, None, set()
    from piano_paraphrase.rules import pinned

    plan, mixed, unnamed = pinned(before, plan, song)
    plain = [k for k in mixed if k not in unnamed]
    spans = {(plan['rows'][k - 1]['from'], plan['rows'][k - 1]['to']) for k in mixed}

    def rows(ks):
        def bars(a, b):
            return f'bar {a}' if a == b else f'bars {a}-{b}'

        word = ("the earlier plan's " if earlier else '') + ('rows' if len(ks) > 1 else 'row')
        return f'{word} ' + ', '.join(
            f'{k} ({bars(plan["rows"][k - 1]["from"], plan["rows"][k - 1]["to"])})' for k in ks
        )

    said = '; '.join(
        s
        for s in (
            plain and f'{rows(plain)}: the tune read anew (it came from more than one part)',
            unnamed
            and f'{rows(unnamed)}: the phrases or notes named there left out and the tune read anew (it came from more '
            'than one part)',
        )
        if s
    )
    return plan, said or None, spans


def kept(plan, f):
    """The plan with the options its song was read by, for the next call to read it so."""
    told = {k: f[k] for k in ('tune', 'chords') if k in f}
    out = {}
    for k, v in plan.items():
        if k == 'rows' and told:
            out['read'] = told
        if k != 'read':
            out[k] = v
    return out


def load_song(path, f):
    """The song of a file; one that was played in, as it was meant."""
    from piano_paraphrase.parts import meant
    from piano_paraphrase.song import load, NoPlan

    p = Path(path)
    if not p.is_file():
        fail(f'no such file: {path}')
    try:
        return meant(load(p, tune=f.get('tune'), chords=f.get('chords')))
    except NoPlan as e:
        fail(str(e))
    except KeyError as e:
        what = 'a music-production song.json' if p.suffix.lower() == '.json' else 'a song this program reads'
        fail(f'{path} is not {what}: its field {e.args[0]!r} is missing')
    except (ValueError, json.JSONDecodeError) as e:
        fail(f'the song cannot be read: {e}')


OUTPUTS = (
    'song.json',
    'plan.json',
    'report.json',
    'report.txt',
    'arrangement.json',
    'arrangement.mid',
    'arrangement.musicxml',
)


def fresh(out):
    """An out folder that already holds a version is not written over (a new folder for every version)."""
    o = Path(out)
    if o.exists() and any((o / n).exists() for n in OUTPUTS):  # all seven
        fail(f'{out} already holds a version; give a new out folder (outputs are never written over)')


def save(song, plan, arr, report, out, fingering='key'):
    from piano_paraphrase import write
    from piano_paraphrase.check import text

    try:
        folder = write.save(arr, out, song.project, plan, report, exclusive=True, fingering=fingering)
    except FileExistsError as e:
        fail(f'{e.filename} exists already; give a new out folder (outputs are never written over)')
    except OSError as e:
        fail(f'{out} cannot be written ({e.strerror or e}); give an out folder in a place you may write to')
    print(text(report, arr), end='')
    print(f'written to {Path(folder).resolve()} (report.txt holds this report)')
    return 0 if report['ok'] else 1


def printed(f):
    """Which fingers the score prints."""
    how = f.get('fingering', 'key')
    if how not in ('key', 'all', 'none'):
        fail(f'--fingering is key (where a pianist needs one), all or none (not {how!r})')
    return how


def setting(word):
    try:
        level = int(word)
    except ValueError:
        fail(f'the setting is a whole number from 1 to 5 (not {word!r}; the order is <song> <setting> <out folder>)')
    if not 1 <= level <= 5:
        fail(f'the setting is a whole number from 1 to 5 (not {level})')
    return level


def auto(argv):
    f, a = flags(argv, 'auto')
    if len(a) not in (2, 3):
        fail(
            'auto <song> [<setting 1-5>] <out folder> [--idea=...] [--left=...] [--shape=...] [--arrival=...] [--design=on|off] [--seed=N] '
            '[--wishes=<wishes.json>] [--plan=<earlier plan.json>] [--parts=...] '
            '[--difficulty=1.0-5.0] [--floridness=...] [--freedom=...] [--arc=...] [--hand=octave|ninth|tenth] [--form=own] [--colour=on|off] [--preset=1-5] '
            '[--fingering=key|all|none]'
        )
    if len(a) == 2 and a[1].replace('.', '', 1).isdigit():  # a setting without an out folder is not a folder's name
        fail(f'give the out folder too: auto {a[0]} {a[1]} <out folder> (a folder named {a[1]}: ./{a[1]})')
    from piano_paraphrase import design, profile, rules

    how = printed(f)
    try:
        designed, ticked = design.asked(f)
    except ValueError as e:
        fail(str(e))
    anew, spans, before = None, set(), None
    if f.get('plan'):
        asked = f.get('tune')  # given now, not the plan's own
        song, base = with_plan(a[0], f['plan'], 'the earlier plan', f)
        before = as_it_was(a[0], base, f, asked, song)
        base, anew, spans = read_anew(before, base, song, earlier=True)
    else:
        song, base = load_song(a[0], f), None
    level = setting(a[1]) if len(a) == 3 else None
    if designed or not profile.legacy(level, f, song, base):  # new mode: refused before anything is written
        if base is not None:  # (a row of the old mode has no field for what is written into it here)
            base = rules.completed(before, design.replaced(before, base))
        try:
            level = profile.resolve(song, level, f)
        except ValueError as e:
            fail(str(e))
    fresh(a[-1])
    try:
        seed = int(f['seed']) if 'seed' in f else None
    except ValueError:
        fail(f'--seed is a whole number (not {f["seed"]!r})')
    wishes = read_json(f['wishes'], 'the wishes') if f.get('wishes') else None
    if isinstance(wishes, dict):
        if set(wishes) - {'wishes'}:
            fail(f'a wishes file is {{"wishes": [...]}} (it has {", ".join(sorted(set(wishes) - {"wishes"}))})')
        wishes = wishes.get('wishes', [])

    def told(k, most, faults):  # each version that needs a repair, as it is tried
        if faults:
            print(
                f'version {k} (of at most {most}): {len(faults)} hard fault{"s" if len(faults) > 1 else ""} ({", ".join(sorted(faults))}); '
                'trying a repair',
                file=sys.stderr,
                flush=True,
            )

    try:
        if designed:
            other = before is not None and before is not song
            plan, arr, report, log = design.make_plan(song, level, seed, ticked, wishes, base, told, other)
        else:
            seed = 1 if seed is None else seed
            plan, arr, report, log = rules.make_plan(song, level, seed, wishes=wishes, base=base, progress=told)
    except ValueError as e:
        fail(str(e))
    if anew:
        report = {**report, 'read': {**report['read'], "the plan's rows": anew}}
        locked = (report.get('asked') or {}).get('locked rows')
        if locked:  # a locked row whose tune was read anew is not kept as it was: the line above says so
            rows = plan.get('rows') or []
            still = [n for n in locked if (rows[n - 1].get('from'), rows[n - 1].get('to')) not in spans]
            report = {**report, 'asked': {**report['asked'], 'locked rows': still}}
    return save(song, kept(plan, f), arr, report, a[-1], how)


def build(argv):
    f, a = flags(argv, 'build')
    if len(a) != 3:
        fail('build <song> <plan.json> <out folder> [--fingering=key|all|none]')
    how = printed(f)
    from piano_paraphrase.make import arranged
    from piano_paraphrase.plan import PlanError

    asked = f.get('tune')  # given now, not the plan's own
    song, plan = with_plan(a[0], a[1], 'the plan', f)
    before = as_it_was(a[0], plan, f, asked, song)
    plan, anew, _ = read_anew(before, plan, song)
    if before is not song:
        from piano_paraphrase.rules import completed, rebased, stays

        # the tune read another way: the rows' parts found again, but those named by hand, which keep what they play from
        if 'settings' in plan:  # (an old plan's rows have no fields for it)
            plan = completed(before, plan, lambda r: 'insert' not in r and stays(r))
        plan = rebased(song, plan)
    fresh(a[2])
    try:
        # the song's parts read again, every row's left hand and runs as the plan names them
        if 'settings' in plan:
            from piano_paraphrase import design, parts, profile

            plan = design.replaced(song, plan)  # (a row whose bars were changed is another occurrence)
            if isinstance(plan['settings'], dict):
                plan = {**plan, 'settings': profile.restated(plan['settings'])}
            plan = parts.record(
                song, plan, written=range(len(plan['rows'])) if isinstance(plan.get('rows'), list) else ()
            )
            # a copy, as auto gives: the plan gets its record back below
            arr, report = arranged(song, json.loads(json.dumps(plan)))
            parts.takes_back(plan, arr)
        else:
            arr, report = arranged(song, plan)
    except PlanError as e:
        fail(f'the plan has mistakes:\n{e}')
    except ValueError as e:
        fail(f'the plan has mistakes:\n{e}')
    report = {**report, 'read': {**song.described(arr), **({"the plan's rows": anew} if anew else {})}}
    from piano_paraphrase.rules import reading

    found = reading(song)  # what the reader left out, said by build as by auto
    if found is not None:
        report = {**report, 'reading': found}
    return save(song, kept(plan, f), arr, report, a[2], how)


def check(argv):
    f, a = flags(argv, 'check')
    if len(a) != 1:
        fail('check <out folder>')
    from piano_paraphrase.check import check as run, show

    p = Path(a[0]) / 'arrangement.json'
    if not p.exists():
        fail(f'no arrangement in {a[0]}')
    report = run(read_json(p, 'the arrangement'))
    print(show(report))
    return 0 if report['ok'] else 1


def bars(argv):
    f, a = flags(argv, 'bars')
    if len(a) != 3:
        fail('bars <out folder> <first bar> <last bar> [--as=write]')
    if f.get('as', 'write') != 'write':
        fail(f'--as is write (not {f["as"]!r}); without it the notes come one by one')
    p = Path(a[0]) / 'arrangement.json'
    if not p.exists():
        fail(f'no arrangement in {a[0]}')
    arr = read_json(p, 'the arrangement')
    try:
        first, last = int(a[1]), int(a[2])
    except ValueError:
        fail('the bars are whole numbers: bars <out folder> <first bar> <last bar>')
    n = len(arr['bars'])
    if not (1 <= first <= last <= n):
        fail(f'this version has bars 1-{n} (the bars of the version, as the report numbers them; not {first}-{last})')
    if 'as' in f:
        return as_write(arr, first, last)
    names = 'C C# D Eb E F F# G G# A Bb B'.split()
    for b in arr['bars']:
        if first <= b['n'] <= last:
            evs = sorted(
                (e for e in arr['events'] if b['start'] <= e['on'] < b['start'] + b['length']),
                key=lambda e: (e['on'], e['pitch']),
            )
            print(f'bar {b["n"]} ({b["num"]}/{b["den"]})' + (f", the song's bar {b['src']}" if b.get('src') else ''))
            for e in evs:
                print(
                    f'  {e["on"] - b["start"] + 1:6.3f}  {e["hand"]}  {names[e["pitch"] % 12]}{e["pitch"] // 12 - 1:<3} {e["dur"]:5.2f}  {e["kind"]}'
                )
    return 0


def as_write(arr, first, last):
    """The same bars hand by hand in the short form a row's `write` takes, to be changed and put there."""
    from piano_paraphrase.pieces import in_short

    for r, a, b, tune, entries in in_short(arr, first, last):
        whose = 'its own bars' if r['src'] is None else "the song's bars"
        print(f'row {r["n"] + 1} in plan.json, {whose} {a}-{b}')
        for hand, text in tune:
            print(f'  the tune, which stays ({"right" if hand == "R" else "left"} hand): {text}')
        for x in entries:
            print('  ' + json.dumps(x, ensure_ascii=False))
    print(
        'Change a line and put it into the list "write" of its row in plan.json, then build. A line takes the place of all its hand plays beside the '
        'tune from its first beat to its last; "over": false adds to it.'
    )
    return 0


KEPT = (
    'SKILL.md',
    'LICENSE',
    'CREDITS.md',
    'scripts/piano.py',
    'piano_paraphrase/cards.json',
    'examples/ink.lead.txt',
)  # what no list of the package's files may leave out


def doctor(argv):
    """The package as it was built (MANIFEST.sha256), Python 3.10 or later, and one song arranged at setting 3 as `auto`
    arranges it."""
    flags(argv, 'doctor')
    problems, said = [], []
    if sys.version_info < (3, 10):
        problems.append(f'Python 3.10 or later is needed (this is {sys.version.split()[0]})')
    else:
        said.append(f'Python {sys.version.split()[0]}: ok')
    man = HERE / 'MANIFEST.sha256'
    if not man.exists():
        problems.append('MANIFEST.sha256 is missing: the package is incomplete')
    else:
        lines = [x for x in man.read_text(encoding='utf-8').splitlines() if x.strip()]
        named = {x.partition('  ')[2] for x in lines}
        here = {f'piano_paraphrase/{p.name}' for p in (HERE / 'piano_paraphrase').glob('*.py')}
        for name in sorted({*KEPT, *here} - named):  # a list that was emptied, or cut short, named no fault
            problems.append(f'MANIFEST.sha256 does not name {name}: the list is incomplete')
        for line in lines:
            digest, _, name = line.partition('  ')
            if len(digest) != 64 or not name:
                problems.append(f'MANIFEST.sha256 has a line that is none of its own: {line[:60]}')
                continue
            p = HERE / name
            if not p.exists():
                problems.append(f'missing: {name}')
            elif digest not in (
                hashlib.sha256(p.read_bytes()).hexdigest(),
                # a checkout on Windows may have given a text its own line ends
                hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest(),
            ):
                problems.append(f'changed since it was built: {name}')
        if not problems:
            said.append(f'the package: {len(lines)} files as built (MANIFEST.sha256)')
    if not problems:
        try:
            from piano_paraphrase import design, profile
            from piano_paraphrase.song import load

            song = load(HERE / 'examples' / 'ink.lead.txt')
            plan, arr, report, _ = design.make_plan(song, profile.resolve(song, 3, {}))
            if not report['ok']:
                problems.append(
                    'the example arranges with a hard fault: '
                    + ', '.join(k for k, v in report['hard'].items() if not v['ok'])
                )
            else:
                # and its seven files written, as auto writes them, into a folder that goes away (a package without its
                # writer passed)
                import tempfile
                from piano_paraphrase import write

                with tempfile.TemporaryDirectory() as tmp:
                    folder = Path(write.save(arr, Path(tmp) / 'example', song.project, plan, report, exclusive=True))
                    lacking = [n for n in OUTPUTS if not (folder / n).is_file() or not (folder / n).stat().st_size]
                    for n in [x for x in OUTPUTS if x.endswith('.json') and x not in lacking]:
                        json.loads((folder / n).read_text(encoding='utf-8'))
                if lacking:
                    problems.append(f"the example's version lacks {', '.join(lacking)}")
                elif report.get('score'):
                    problems.append(f"the example's score: {report['score']}")
                else:
                    said.append(
                        f'the example (examples/ink.lead.txt) at setting 3: {len(arr["events"])} notes, every hard check ok, its seven files '
                        'written'
                    )
        except Exception as e:  # a doctor reports, it does not crash
            problems.append(f'the example could not be arranged: {type(e).__name__}: {e}')
    for s in said:
        print(s)
    for p in problems:
        print('PROBLEM:', p)
    if any(p.startswith(('missing:', 'changed since', 'MANIFEST')) for p in problems):  # what to do about it
        print(
            'what to do: copy the package folder again, whole, from where you got it, and run doctor again (the example is arranged once every '
            'file is as built)'
        )
    print('doctor: ' + ('ok' if not problems else f'{len(problems)} problem(s)'))
    return 0 if not problems else 1


def render(argv):
    f, a = flags(argv, 'render')
    if len(a) != 1 or not f.get('studio') or not f.get('config'):
        fail(
            'render <out folder> --studio=<music-production scripts/studio.py> --config=<its config.json> [--draft]  (the music skill plays the piano version)'
        )
    song = Path(a[0]) / 'song.json'
    if not song.exists():
        fail(f'no song.json in {a[0]}: run auto or build first')
    for k in ('studio', 'config'):
        if not Path(f[k]).is_file():
            fail(f'no such file: {f[k]} (--{k})')
    out = Path(a[0]) / 'render'
    if out.exists():
        fail(f'{out} exists already: a version is rendered once (build it into a new out folder to render it again)')
    cmd = [sys.executable, f['studio'], 'render', str(song), '--config', f['config'], '--output', str(out)] + (
        ['--draft'] if 'draft' in f else []
    )
    print('running:', ' '.join(cmd), flush=True)
    code = subprocess.call(cmd)
    if code == 0:
        made = [n for n in ('preview.mp3', 'master.wav', 'master.flac') if (out / n).is_file()]  # a draft has no FLAC
        print(f'audio: {", ".join(made) or "none"} in {out}; the music skill may also keep a cache folder in {a[0]}')
    else:
        print(
            'the music skill stopped; what it says is above. Playing a version needs music-skill 0.18 or newer with its piano, piano_salamander: update an older one',
            file=sys.stderr,
        )
    return code


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):  # a name the console cannot show is shown by its codes, and stops nothing
            stream.reconfigure(errors='backslashreplace')
    if len(sys.argv) >= 2 and (
        sys.argv[1] in ('-h', '--help', 'help') or sys.argv[1] in OPTIONS and {'-h', '--help'} & set(sys.argv[2:])
    ):
        print(__doc__)  # after a command too
        return 0
    if len(sys.argv) < 2 or sys.argv[1] not in OPTIONS:
        print(__doc__)
        return 2
    commands = {'auto': auto, 'build': build, 'check': check, 'bars': bars, 'doctor': doctor, 'render': render}
    try:
        code = commands[sys.argv[1]](sys.argv[2:])
        sys.stdout.flush()
        return code
    except OSError as e:
        if e.filename is None:
            try:
                print(flush=True)
            except OSError:  # whoever read the output has stopped (`| head`): the rest goes nowhere
                os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
                return 141  # what a shell gives for any command that ends so
        fail(
            f'{e.filename or "a file"} cannot be read ({e.strerror or e}); close the program that holds it, or give a copy you may read'
        )


if __name__ == '__main__':
    sys.exit(main())
