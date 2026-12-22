"""A tune and its chords as plain text, turned into a small project in the music skill's format (one melody part,
harmony, sections).

    title: Greensleeves
    meter: 6/8
    tempo: 88                      quarter notes a minute
    section: verse 8               a name and its bars
    Am7 D@2.5 | A4/1 r/.5 C5/1.5   one line a bar: chords (the beat after @, from 1, in quarters), then notes as pitch/length in quarters (1/3 a third); r rests

A meter, tempo or swing line between bars holds from the next bar on (a second meter line changed the whole song)."""

import re
from fractions import Fraction

from . import swing
from .chords import Chord, pitch


def _on(number, read, word):
    """What `read` makes of a word of the sheet, its refusal told with the word's line."""
    try:
        return read(word)
    except ValueError as e:
        raise ValueError(f'line {number}: {e}') from None


def project(text):
    title, sections, bars = 'Lead sheet', [], []
    meter, said, tempo = (4, 4), None, 100.0  # in force for the bars that follow
    late, swings = None, None  # in force for the bars that follow; the song's one swing and its line
    for number, line in enumerate(text.splitlines(), 1):
        line = line.split('#!')[0].strip()
        if not line:
            continue
        m = re.match(r'(title|meter|tempo|swing|section):\s*(.+)', line)
        if m:
            key, value = m.groups()
            if key == 'title':
                title = value.strip()
            elif key == 'meter':  # "7/8" or, with its grouping stated, "7/8 = 2+2+3"
                written, _, grouping = value.partition('=')
                m = re.fullmatch(r'\s*(\d+)\s*/\s*(\d+)\s*', written)
                if not m or int(m[1]) < 1 or int(m[2]) not in (1, 2, 4, 8, 16, 32):  # "meter: 4" is no meter
                    raise ValueError(
                        f'line {number}: a meter is written like 4/4, 7/8 or 7/8 = 2+2+3 (here {value.strip()!r})'
                    )
                meter, said = (int(m[1]), int(m[2])), grouping.strip() or None
            elif key == 'swing':  # "0.67", of sixteenths "0.6 16ths"
                m = re.fullmatch(r'\s*(\d*\.?\d+)(\s+(?:16|sixteenth)\w*)?\s*', value)
                try:
                    late = swing.checked(float(m[1]), 0.25 if m[2] else 0.5)
                except (TypeError, ValueError) as e:
                    raise ValueError(
                        f'line {number}: '
                        + (
                            str(e)
                            if m
                            else f'a swing is a number from 0.5 (even) to 0.8, such as 0.67 (here {value.strip()!r})'
                        )
                    ) from None
                if late and swings and late != swings[0]:
                    raise ValueError(
                        f'line {number}: the bars of a song that swing all swing alike, as line {swings[1]} says'
                    )
                swings = swings or late and (late, number)
            elif key == 'tempo':
                try:
                    tempo = float(value)
                except ValueError:
                    tempo = 0.0
                if not 0 < tempo < 1e4:  # a tempo of 0 crashed the reader
                    raise ValueError(
                        f'line {number}: a tempo is a number of beats a minute above 0 (here {value.strip()!r})'
                    )
            else:
                m = re.fullmatch(r'(.*\S)\s+(\d+)', value.strip())
                if not m or not int(m[2]):
                    raise ValueError(
                        f'line {number}: a section is its name and how many bars it has, as "section: verse 8" '
                        f'(here {value.strip()!r})'
                    )
                sections.append((m[1], int(m[2])))
            continue
        if '|' not in line:
            raise ValueError(f'line {number}: a bar is "chords | notes"')
        bars.append((number, *[x.strip() for x in line.split('|', 1)], meter, said, tempo, late))
    if not bars:  # an empty sheet crashed the reader
        raise ValueError('the lead sheet has no bars: one line a bar, "chords | notes"')
    if not sections:
        sections = [('song', len(bars))]
    if sum(n for _, n in sections) != len(bars):
        raise ValueError(f'the sections hold {sum(n for _, n in sections)} bars, the sheet {len(bars)}')
    harmony, notes, starts, start = [], [], [], 0.0
    for i, (number, chords, tune, (num, den), *_) in enumerate(bars):
        length = 4 * num / den
        starts.append(start)
        for c in chords.split():
            symbol, _, beat = c.partition('@')
            try:
                b = float(beat) if beat else 1.0
            except ValueError:
                raise ValueError(f'line {number}: the chord {c!r} has no beat after its "@"') from None
            if not 1 <= b < length + 1 - 1e-3:  # G7@6 in 4/4 was lost without a word
                raise ValueError(
                    f"line {number}: the chord {symbol} at beat {b:g} lies outside the bar's {length:g} beats (beats from 1)"
                )
            _on(number, Chord, symbol)
            harmony.append({'bar': i + 1, 'beat': b - 1, 'symbol': symbol})
        at = 0.0
        for item in tune.split():
            what, _, beats = item.partition('/')
            try:
                d = float(Fraction(beats or 1))  # 1.5, or a third as 1/3
            except (ValueError, ZeroDivisionError):
                d = 0
            if d <= 0:
                raise ValueError(
                    f'line {number}: {item!r} has no length that can be read: in quarter notes, as C5/1.5, or C5/1/3 for a third of one'
                )
            if at > length - 1e-3:  # a note may ring on past its bar line, but it begins inside its bar
                raise ValueError(
                    f"line {number}: a {'rest' if what == 'r' else 'note'} begins at beat {at + 1:g}, after the bar's {length:g} beats "
                    '(a note may ring on past its bar line, the next bar resting meanwhile)'
                )
            if what != 'r':
                notes.append(
                    {
                        'id': f'tune_b{i + 1:03d}_n{len(notes):03d}',
                        'on': round(start + at, 6),
                        'duration': d,
                        'pitch': _on(number, pitch, what),
                    }
                )
            at += d
        if at > length + 1e-3 and i == len(bars) - 1:  # the last bar rings on past no bar line
            raise ValueError(f'line {number}: {at:g} beats in a bar of {length:g}')
        start += length
    tempi = []
    for i, b in enumerate(bars):  # a tempo from the bar after its line
        if not tempi or b[5] != tempi[-1][1]:
            tempi.append([round(starts[i], 6) if tempi else 0, b[5]])
    meters = [[i + 1, list(b[3])] for i, b in enumerate(bars) if i and b[3] != bars[i - 1][3]]
    by_meter = {}
    for b in bars:
        by_meter.setdefault(b[3], set()).add(b[4])
    if all(len(v) == 1 for v in by_meter.values()):  # a grouping for each meter, as one meter line states it
        groups, bar_groups = {f'{n}/{d}': g for (n, d), v in by_meter.items() for g in v if g}, {}
    else:  # one meter grouped two ways: each bar its own
        groups, bar_groups = {}, {str(i + 1): b[4] for i, b in enumerate(bars) if b[4]}
    ids, at, rows = set(), 0, []
    for name, n in sections:
        sid, k = name, 2
        while sid in ids:
            sid, k = f'{name} {k}', k + 1
        ids.add(sid)
        # `label`: the name it shares with an earlier one
        rows.append({'id': sid, 'start_bar': at, 'bars': n, **({'label': name} if sid != name else {})})
        at += n
    ps = [n['pitch'] for n in notes] or [60]
    clock = {
        'bars': len(bars),
        'meter': list(bars[0][3] if bars else meter),
        'tempo': tempi or [[0, tempo]],
        'tail_seconds': 3,
        **({'meters': meters} if meters else {}),
        **({'groups': groups} if groups else {}),
        **({'bar_groups': bar_groups} if bar_groups else {}),
        **({} if all(b[6] is None for b in bars) else {'swing': swing.over([b[6] for b in bars])}),
    }
    made = swing.settled(
        {
            'schema': 'music-production/v1',
            'title': title,
            'version': '1',
            'clock': clock,
            'sections': rows,
            'harmony': harmony,
            'tracks': [
                {
                    'id': 'tune',
                    'name': 'Tune',
                    'role': 'melody',
                    'engine': 'soundfont',
                    'program': 0,
                    'bank': 0,
                    'drums': False,
                    'range': [min(ps), max(ps)],
                    'notes': notes,
                    'performance': {'notes': {n['id']: {'velocity': 80} for n in notes}},
                    'mix': {'level_dbfs': -20},
                }
            ],
            'mix': {'chain': 'bus', 'rules': 2, 'target_lufs': -16},
        }
    )
    if swings and 'swing' not in clock:
        (late, late_line), meter = swings, '/'.join(map(str, clock['meter']))
        eighths = late['unit'] == 0.5
        raise ValueError(
            f'line {late_line}: in {meter} no beat holds a pair of {"eighths" if eighths else "sixteenths"} that could swing: '
            'write its long and short notes out, as C5/1 D5/0.5'
            + (', or swing the sixteenths (swing: 0.6 16ths)' if eighths else '')
        )
    return made
