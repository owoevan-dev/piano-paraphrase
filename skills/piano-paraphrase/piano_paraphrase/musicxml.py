"""MusicXML 4.0 in: a score as a project of the music skill's format, read in this order.

1. events and parts at concert pitch (a part's <transpose> applied), a pickup placed at the end of a full first bar,
   simple repeats and first and second endings written out;
2. the parts' roles: tune, bass, drums, others;
3. the chord symbols the file states (<harmony>), validated;
4. the project. The groupings and, for a file without symbols, the chords recognised from its notes are the Song's and
   `recognise`'s work.

A file that carries this program's own metadata (<miscellaneous-field name="piano-paraphrase">) gives more than a score
can hold: the parts' roles, every note's id and labels, the exact times its grid could not hold, the sections' intents,
the plan's inputs and the tune's own notes. Standard library only.

    project, report = read(path, tune=None)          tune: the part (its name or id) and voice ('P2', 'flute', 'flute:2') a user names
"""

import bisect
import collections
import io
import itertools
import json
import math
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.parsers import expat

from . import swing
from .chords import Chord, QUALITY

CONVENTION = 'piano-paraphrase/lossless-1'
EPS = 1e-9

# a MusicXML kind and its degrees, as semitones over the root, against the plug-in's qualities by the same tones
DEGREE = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9, 7: 11, 9: 2, 11: 5, 13: 9}
KIND = {
    'major': '1 3 5',
    'minor': '1 b3 5',
    'augmented': '1 3 #5',
    'diminished': '1 b3 b5',
    'dominant': '1 3 5 b7',
    'major-seventh': '1 3 5 7',
    'minor-seventh': '1 b3 5 b7',
    'diminished-seventh': '1 b3 b5 bb7',
    'augmented-seventh': '1 3 #5 b7',
    'half-diminished': '1 b3 b5 b7',
    'major-minor': '1 b3 5 7',
    'major-sixth': '1 3 5 6',
    'minor-sixth': '1 b3 5 6',
    'dominant-ninth': '1 3 5 b7 9',
    'major-ninth': '1 3 5 7 9',
    'minor-ninth': '1 b3 5 b7 9',
    'dominant-11th': '1 3 5 b7 9 11',
    'major-11th': '1 3 5 7 9 11',
    'minor-11th': '1 b3 5 b7 9 11',
    'dominant-13th': '1 3 5 b7 9 13',
    'major-13th': '1 3 5 7 9 13',
    'minor-13th': '1 b3 5 b7 9 13',
    'suspended-second': '1 2 5',
    'suspended-fourth': '1 4 5',
    'power': '1 5',
}
TOKEN = {
    '1': 0,
    'b9': 1,
    '9': 2,
    '2': 2,
    '#9': 3,
    'b3': 3,
    '3': 4,
    '4': 5,
    '11': 5,
    '#11': 6,
    'b5': 6,
    '5': 7,
    '#5': 8,
    'b13': 8,
    '6': 9,
    '13': 9,
    'bb7': 9,
    'b7': 10,
    '7': 11,
}
STEP = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
SPELL = {-2: 'bb', -1: 'b', 0: '', 1: '#', 2: '##'}


def _tones(spec):
    """(semitones, degrees) of a quality spec: the degrees tell a ninth from a second when the semitones agree."""
    toks = spec.split()
    return frozenset(TOKEN[t] for t in toks), tuple(sorted(int(re.sub(r'[#b]', '', t)) for t in toks))


BY_TONES = {}
# the shortest name of a set of tones wins (m7 before min7 before -7)
for _q in sorted(QUALITY, key=lambda q: (len(q), q)):
    BY_TONES.setdefault(frozenset(TOKEN[t] for t in QUALITY[_q]), _q)


def _line(text):
    """A name or a word on one line: a score may break it over two."""
    return ' '.join((text or '').split())


def _x(el, path, default=None):
    got = el.find(path)
    return _line(got.text) if got is not None and got.text is not None else default


LARGEST = 64 << 20  # bytes of a file inside an .mxl file
MOST = 10_000  # measures a score's repeats may make


def _unpacked(z, name):
    if z.getinfo(name).file_size > LARGEST:
        raise ValueError(f'the score in it is larger than {LARGEST >> 20} MB')
    return z.read(name)


def _entity(*_):
    raise ValueError('the MusicXML defines entities of its own, which no score needs')


def _tree(data):
    """The root element of an XML file that defines no entities of its own."""
    first = expat.ParserCreate()  # it knows an entity in every encoding a score may be written in
    first.EntityDeclHandler = _entity
    first.Parse(data, True)
    return ET.fromstring(data)


def parse(source):
    """The score's root element, from a path, bytes or text (.musicxml, .xml, or compressed .mxl)."""
    data = Path(source).read_bytes() if isinstance(source, (str, Path)) and Path(str(source)).exists() else source
    if isinstance(data, str):
        data = data.encode('utf-8')
    if data[:2] == b'PK':
        try:  # a damaged or cut-short .mxl is an input error
            z = zipfile.ZipFile(io.BytesIO(data))
            names = z.namelist()
            root_file = None
            if 'META-INF/container.xml' in names:
                c = _tree(_unpacked(z, 'META-INF/container.xml'))
                rf = c.find('.//{*}rootfile') if c.find('.//{*}rootfile') is not None else c.find('.//rootfile')
                root_file = rf.get('full-path') if rf is not None else None
            root_file = root_file or next(
                n for n in names if n.endswith(('.musicxml', '.xml')) and not n.startswith('META-INF')
            )
            data = _unpacked(z, root_file)
        except (
            zipfile.BadZipFile,
            zipfile.LargeZipFile,
            KeyError,
            StopIteration,
            expat.ExpatError,
            ET.ParseError,
            EOFError,
        ) as e:
            raise ValueError(
                f'the compressed MusicXML (.mxl) cannot be read ({type(e).__name__}{": " + str(e) if str(e) else ""})'
            ) from None
    try:
        return _tree(data)
    except (expat.ExpatError, ET.ParseError) as e:  # a broken file is an input error
        raise ValueError(f'the MusicXML is not well-formed XML ({e})') from None


LETTERS = 'CDEFGAB'


def _meter(t, where):
    """(beats, beat-type) of a <time>, its beats possibly '2+2+3'; a time signature that cannot be a bar is an input
    error. One of several beat types (2/4 + 3/8) is the bar they make together in the shortest of them, 7/8, grouped as
    they stand, 2+2+3."""
    said = [(_x(t, 'beats', '4'), _x(t, 'beat-type', '4'))]
    both = [x for x in t if x.tag in ('beats', 'beat-type')]
    if len(both) > 2:
        said = [((a.text or '').strip(), (b.text or '').strip()) for a, b in zip(both[::2], both[1::2])]
    read = []
    for beats, kind in said:
        try:
            parts, den = [int(x) for x in beats.split('+')], int(kind)
        except ValueError:
            parts, den = [], 0
        if not parts or min(parts) < 1 or den not in (1, 2, 4, 8, 16, 32, 64):
            raise ValueError(f'{where}: a time signature of {" + ".join("/".join(x) for x in said)} cannot be read')
        read.append((parts, den))
    if len(read) == 1:
        return said[0][0], (sum(read[0][0]), read[0][1])
    from .meter import default

    unit, sizes = max(den for _, den in read), []
    for parts, den in read:
        for n in parts if den == unit else [unit // den] * sum(parts):  # (a beat of a longer kind is so many units)
            more = list(default(n, unit)) if n > 3 else [n]
            if more == [1] and sizes:  # a beat left over goes with the one before it
                last = sizes.pop()
                more = [3] if last == 2 else [2, 2] if last == 3 else [last, 1]
            sizes += more
    return '+'.join(map(str, sizes)), (sum(sizes), unit)


def moved(step, alter, by):
    """A note name moved by (diatonic steps, chromatic semitones), spelled by its letter: D up -1, -2 is C; F# is E."""
    if not by or by == (0, 0):
        return step, alter
    d, c = by
    letter = LETTERS[(LETTERS.index(step) + d) % 7]
    want = (STEP[step] + alter + c) % 12
    a = (want - STEP[letter] + 6) % 12 - 6
    return letter, a


def symbol(h, report, by=None):
    """A <harmony> as the plug-in's chord symbol, or None (an unknown kind is reported, not guessed). `by`: the part's
    transposition, (diatonic, chromatic), so that a chord written for a transposing part is read at concert pitch."""
    root = h.find('root')
    if root is None:
        return None
    if (
        (_x(root, 'root-step') or '').upper() not in tuple('ABCDEFG')
        or h.find('bass') is not None
        and (_x(h.find('bass'), 'bass-step') or '').upper() not in tuple('ABCDEFG')
    ):  # a root without its step crashed the reader
        raise ValueError('a chord symbol (<harmony>) without the step of its root or bass, A to G')
    try:
        int(float(_x(root, 'root-alter', '0')))
        int(float(_x(h.find('bass'), 'bass-alter', '0'))) if h.find('bass') is not None else 0
    except ValueError:
        raise ValueError('a chord symbol (<harmony>) whose root or bass alteration is no number') from None
    step, alter = moved(_x(root, 'root-step'), int(float(_x(root, 'root-alter', '0'))), by)
    kind_el = h.find('kind')
    kind = kind_el.text.strip() if kind_el is not None and kind_el.text else 'major'
    text = kind_el.get('text') if kind_el is not None else None
    bass = h.find('bass')
    over = ''
    if bass is not None:
        bs, ba = moved(_x(bass, 'bass-step'), int(float(_x(bass, 'bass-alter', '0'))), by)
        over = '/' + bs + SPELL.get(ba, '')
    name = step + SPELL.get(alter, '')
    try:
        # an inversion without a written bass: its chord tone in the bass (MusicXML 4.0, <inversion>)
        inversion = int(_x(h, 'inversion', '0'))
    except ValueError:
        inversion = 0
    # the quality as a program wrote it, when the plug-in reads it as the same tones
    if text is not None and text in QUALITY:
        written = text
    else:
        written = None
    # "other" with a quality the plug-in knows by its text (our own score writes 6/9 or 7#9 so)
    if kind not in KIND and not (kind == 'other' and written is not None):
        report.setdefault('unknown chord kinds', []).append(kind)
        return None
    tones = set(TOKEN[t] for t in (KIND[kind].split() if kind in KIND else QUALITY[written]))
    for d in h.findall('degree'):
        value, alter_d, typ = (
            int(_x(d, 'degree-value')),
            int(float(_x(d, 'degree-alter', '0'))),
            _x(d, 'degree-type', 'add'),
        )
        semis = (DEGREE.get(value, 0) + alter_d) % 12
        if typ == 'add':
            tones.add(semis)
        elif typ == 'subtract':
            tones.discard(DEGREE.get(value, 0) % 12)
            if value == 3:
                tones.discard(3)
        else:  # alter: the plain degree becomes the altered one
            tones.discard(DEGREE.get(value, 0) % 12)
            tones.add(semis)
    if kind == 'suspended-fourth' or kind == 'suspended-second':
        tones.discard(4)
    if written is not None and frozenset(TOKEN[t] for t in QUALITY[written]) == frozenset(tones):
        quality = written
    else:
        quality = BY_TONES.get(frozenset(tones))
    if quality is None:
        report.setdefault('unknown chord kinds', []).append(f'{kind} {sorted(tones)}')
        return None
    # the third (or the suspension), the fifth, the seventh (or the sixth), spelled from the root's letter
    if not over and 1 <= inversion <= 3:
        pc = next((x for x in ((3, 4, 2, 5), (7, 6, 8), (10, 11, 9))[inversion - 1] if x in tones), None)
        if pc is not None:
            letter = LETTERS[(LETTERS.index(step) + 2 * inversion) % 7]
            if pc in (2, 5) and inversion == 1:
                letter = LETTERS[(LETTERS.index(step) + (1 if pc == 2 else 3)) % 7]
            over = '/' + letter + SPELL.get(((STEP[step] + alter + pc) - STEP[letter] + 6) % 12 - 6, '')
    sym = name + quality + over
    try:
        Chord(sym)
    except ValueError:
        report.setdefault('unknown chord kinds', []).append(sym)
        return None
    return sym


def _divisions(el, m):
    """A measure's divisions of a quarter: a number above 0 (0 crashed the reader)."""
    try:
        d = float(_x(el, 'divisions'))
    except (TypeError, ValueError):
        d = 0.0
    if not 0 < d < 1e6:
        raise ValueError(
            f'measure {m.get("number", "?")}: its divisions are a number above 0 (here {_x(el, "divisions")!r})'
        )
    return d


def _swing(measure):
    """What a measure states of swing: the ratio of its <swing>, else its words; False for even, None for nothing."""
    for el in measure.iter('swing'):
        if el.find('straight') is not None:
            return False
        try:
            first, second = float(_x(el, 'first', '2')), float(_x(el, 'second', '1'))
            unit = 0.25 if _x(el, 'swing-type') == '16th' else 0.5
            return swing.checked(min(swing.MOST, max(swing.LEAST, first / (first + second))), unit)
        except (ValueError, ZeroDivisionError):
            continue
    said = (swing.words(el.text or '') for el in measure.iter('words'))
    return next((x for x in said if x is not None), None)


def _swings(rows, order, pickup, report):
    """The swing of a score for its clock (`swing.over`), each measure under what was last said in any part, a pickup
    under what the first whole bar says; `order`: the measures the bars played begin with."""
    now, states = None, []
    for k in range(len(rows[0])):
        new = next((x for x in (_swing(ms[k]) for ms in rows) if x is not None), None)
        now = now if new is None else new
        states.append(now)
    if pickup and len(states) > 1 and states[0] is None:
        states[0] = states[1]
    played = [states[k] for k in order]
    got = swing.over(played)
    other = [
        str(k + 1) for k, x in enumerate(played) if x and got and (x['ratio'], x['unit']) != (got['ratio'], got['unit'])
    ]
    if other:
        report.setdefault('notes', []).append(
            f'bars {", ".join(other)} state another swing than most: the bars that swing all swing alike, as most of them say'
        )
    return got


def _marked(rows):
    """The measures with the repeats and endings of every part: a repeat that one part alone shows, as in a scan, is
    played by all."""
    out = []
    for same in zip(*rows):
        m = ET.Element('measure', same[0].attrib)
        m.extend(b for one in same for b in one.findall('barline'))
        m.extend(s for one in same for s in one.iter('sound') if s.get('forward-repeat'))
        out.append(m)
    return out


def _signs(measures):
    """Of each measure: does a repeat begin with it, how often what it ends is played (0: it ends none), the passes of
    the ending it is in, and the pass of the repeat before whose ending begins with it (0: none) where the next repeat
    begins there too."""
    out, passes = [], set()
    for m in measures:
        lines = m.findall('barline')
        forward = any(r.get('direction') == 'forward' for r in m.iter('repeat'))
        forward |= any(s.get('forward-repeat') == 'yes' for s in m.iter('sound'))  # (a repeat that has no sign here)
        back = [r for b in lines for r in b.findall('repeat') if r.get('direction') == 'backward']
        endings = [e for b in lines for e in b.findall('ending')]
        passes, before = set() if forward else passes, 0
        for e in endings:
            if e.get('type') == 'start':  # (a bracket without a number follows the one before it)
                said = {int(x) for x in re.findall(r'\d+', e.get('number', ''))}
                passes = said or {max(out[-1][2] if out else (), default=0) + 1}
                if forward and min(passes) > 1:  # a second ending that is repeated with what follows it
                    passes, before = set(), min(passes)
        # (`times` is how often it is played in all: once is no repeat)
        out.append((forward, max(1, int(back[0].get('times', '2'))) if back else 0, passes, before))
        if back or any(e.get('type') in ('stop', 'discontinue') for e in endings):
            passes = set()
    return out


def _order(measures, report):
    """The measures as they are played, repeats and endings written out. A repeat goes back to its forward sign; one
    without goes back to the beginning, or to where the repeat before it ended, as the second half of a two-part form
    does, and the report says so. Every measure is played. A repeat inside another is refused: programs go back to
    different places in it, so the file alone does not say how the tune goes."""
    signs, order, start = _signs(measures), [], 0
    waiting, unsigned = [], []  # the forward signs that another came after, and the repeats that have none

    def printed(a, b):
        a, b = (measures[k].get('number') or str(k + 1) for k in (a, b))
        return f'measure {a}' if a == b else f'measures {a}-{b}'

    def play(end, passes):
        nonlocal start
        if len(passes) > 1:
            if len(order) + (end - start) * len(passes) > MOST:
                raise ValueError(f'the repeats of the score make more than {MOST:,} measures')
            if not signs[start][0] and waiting:
                raise ValueError(
                    f'the score has a repeat inside another, in {printed(waiting[-1], end - 1)}. Programs play this in '
                    'different ways: write the repeats out in the score (MuseScore has "Unroll repeats") and export it '
                    'again, or export a MIDI file, which holds them as that program plays them'
                )
            if not signs[start][0] and start:
                unsigned.append(printed(start, end - 1))
        for n in passes:
            order.extend(k for k in range(start, end) if not signs[k][2] or n in signs[k][2])
        start = end

    def named(a, b):
        return set().union(*(x[2] for x in signs[a:b]))

    i = 0
    while i < len(signs):
        forward, back, passes, _ = signs[i]
        if forward:
            if start < i and signs[start][0]:
                waiting.append(start)
            play(i, [1])
        end = i + 1
        if passes:  # one ending after another
            while end < len(signs) and signs[end][2] and not signs[end][0]:
                end += 1
            begin = next((k for k in range(end, len(signs)) if signs[k][0]), len(signs))
            again = any(x[1] for x in signs[i:end])
            if again or not any(x[1] for x in signs[end:begin]):  # else they go with the repeat that ends after them
                last = {signs[end][3]} - {0} if end < len(signs) else set()  # the ending the next repeat begins with
                said = sorted(named(i, end) | last)
                alone = again and not last and all(x[2] == passes for x in signs[i:end])  # the other has no bracket
                play(end, said + [said[-1] + 1] * alone)
        elif back:
            play(end, sorted(named(start, end) | set(range(1, min(back, MOST + 1) + 1))))
        i = end
    play(len(signs), [1])
    if unsigned:
        report.setdefault('notes', []).append(
            f'repeats without a start sign, each played from where the one before it ended: {", ".join(unsigned)}'
        )
    return order


def _left_out(ms):
    """The measures of a part whose notes its program may not have written, as some do where the score shows a repeated
    bar by its sign (%): those without even a rest, and those under that sign without a note."""
    out, under = [], False
    for k, m in enumerate(ms):
        for sign in m.iter('measure-repeat'):
            under = sign.get('type') == 'start'
        notes = m.findall('note')
        if not notes or under and all(n.find('rest') is not None for n in notes):
            out.append(m.get('number') or str(k + 1))
    return out if len(out) < len(ms) else []


def _goes_on_elsewhere(m):
    """Whether a measure has a segno, a coda, a D.C. or a D.S., as a sign, in the <sound> or in words."""
    return (
        any(m.find(f'.//{sign}') is not None for sign in ('segno', 'coda'))
        or any(s.get(sign) for s in m.iter('sound') for sign in ('dacapo', 'dalsegno', 'tocoda', 'coda', 'segno'))
        or any(
            re.search(r'\b([Dd]\. ?[CcSs]|(?i:d[cs] al|da capo|dal segno|to coda))\b|^\W*D[CS]\b', w.text or '')
            for w in m.iter('words')
        )
    )


def _filled(m, divisions, full):
    """How many quarters of a measure its notes and rests fill, and whether it goes on past the `full` ones of its meter: a
    note begins there, or is tied on from there. (One that only rings on over the barline moves no bar.)"""
    at = on = most = 0.0
    on_past = False
    for el in m:
        if el.tag == 'attributes' and el.find('divisions') is not None:
            divisions = _divisions(el, m)
        elif el.tag in ('backup', 'forward'):
            at += float(_x(el, 'duration')) / divisions * (1 if el.tag == 'forward' else -1)
        elif el.tag == 'note' and el.find('grace') is None:
            lasts = float(_x(el, 'duration', '0')) / divisions
            if el.find('chord') is None:
                on, at = at, at + lasts
            most = max(most, on + lasts)
            if el.find('rest') is None and el.find('cue') is None:
                tied = any(t.get('type') == 'start' for t in el.findall('tie'))
                on_past = on_past or on > full - 0.01 or tied and on + lasts > full + 0.01
        most = max(most, at)
    return most, on_past


def _fitted(length, num, den):
    """The bars, each (its beats as written, (beats, beat type)), of a measure with more in it than its meter has room
    for, as a cadenza written in one measure: bars of that meter, and a last one that holds what is left as well."""
    bar = 4 * num / den
    whole = int(length / bar + 0.01) - 1
    left = length - whole * bar
    size = 3 if den == 8 and num % 3 == 0 else 2  # its beats in eighths
    if left < bar + 0.01:
        last = str(num), (num, den)
    elif size == 2 and abs(left - round(left)) < 0.01:
        last = str(round(left)), (round(left), 4)
    else:  # in eighths, with a rest at its end where even they do not fit
        n = math.ceil(2 * left - 0.01)
        over = n % size
        sizes = [size] * (n // size - (over == 1)) + (
            [] if not over else [over] if over == 2 else [size + 1] if size == 2 else [2, 2]
        )
        last = '+'.join(map(str, sizes)), (n, 8)
    return [(str(num), (num, den))] * whole + [last]


def _halves(measures, order, full, filled):
    """The played measures that end a bar the one before them began: a repeat, an ending, a double bar or the end of a
    line cuts it in two, as before the pickup of a second strain (MusicXML 4.0, <measure>: `implicit` is for "pickup
    measures and the last half of mid-measure repeats"). The first measure begins none: it is the piece's own pickup."""

    def cut(a, b):
        sides = ((measures[a], 'right'), (measures[b], 'left'))
        return (
            b != a + 1
            or any(m.get('implicit') == 'yes' for m, _ in sides)
            or any(x.get('location', 'right') == side for m, side in sides for x in m.findall('barline'))
        )

    out = set()
    for k in range(2, len(order)):
        a, b = order[k - 1], order[k]
        short = EPS < filled[a] and EPS < filled[b] < full[b] - EPS
        if short and abs(filled[a] + filled[b] - full[a]) < 1e-6 and k - 1 not in out and cut(a, b):
            out.add(k)
    return out


def _printed(numbers):
    """Which printed measure every bar is, where the two are not numbered alike: a pickup printed as 0, a repeat played
    out, a score that begins at measure 25. None where they are."""
    runs = []
    for bar, m in enumerate(numbers, 1):
        last = runs[-1][3] if runs else ''
        if m.isdecimal() and last.isdecimal() and int(m) == int(last) + 1:
            runs[-1][1::2] = [bar, m]
        else:
            runs.append([bar, bar, m, m])
    if len(runs) == 1 and runs[0][2] == '1':
        return None
    said = [f'bar {a} is measure {c}' if a == b else f'bars {a}-{b} are measures {c}-{d}' for a, b, c, d in runs]
    return 'the bars are counted as played, not as printed: ' + '; '.join(said[:24] + ['...'] * (len(said) > 24))


def read(source, tune=None, name=None):
    """(project, report) of a MusicXML score. `name` is the file's name, the title's last resort."""
    root = parse(source)
    report = {}
    if root.tag.endswith('score-timewise'):
        raise ValueError('a timewise score: write it partwise (the programs that export MusicXML do by default)')
    title = (
        _x(root, 'work/work-title')
        or _x(root, 'movement-title')
        or (Path(str(source)).stem if isinstance(source, (str, Path)) else name or 'Untitled')
    )
    meta, plain = None, {}  # plain: the groups of a meter printed plain, as a score of ours says them
    for f in root.iter('miscellaneous-field'):
        if f.get('name') == 'piano-paraphrase meters':
            for said in re.findall(r'(\d+)/(\d+) = (\d+(?:\+\d+)+)', f.text or ''):
                if sum(map(int, said[2].split('+'))) == int(said[0]):
                    plain[int(said[0]), int(said[1])] = said[2]
        if f.get('name') == 'piano-paraphrase':
            try:
                meta = json.loads(f.text or '')
            except ValueError:
                report.setdefault('notes', []).append('the piano-paraphrase metadata does not read as JSON: left out')
            if meta and meta.get('convention') != CONVENTION:
                report.setdefault('notes', []).append(
                    f'metadata of another convention ({meta.get("convention")}): left out'
                )
                meta = None
    names = {}
    unpitched = {}
    for sp in root.iter('score-part'):
        names[sp.get('id')] = _x(sp, 'part-name') or sp.get('id')
        for mi in sp.findall('midi-instrument'):
            if mi.find('midi-unpitched') is not None:
                unpitched[(sp.get('id'), mi.get('id'))] = int(_x(mi, 'midi-unpitched')) - 1
    parts = root.findall('part')
    if not parts:
        raise ValueError('no parts')

    # ---- the measures' order (repeats and endings written out), read from the first part
    rows = [p.findall('measure') for p in parts]
    measures = rows[0]
    if not measures:  # nothing to read the bars from
        raise ValueError(f'the part {parts[0].get("id", "?")} has no measures')
    for pi, ms in enumerate(rows):  # (a longer part would lose its last measures without a word)
        if len(ms) != len(measures):
            raise ValueError(
                f'the part {parts[pi].get("id") or pi + 1} has {len(ms)} measures where the first part has {len(measures)}'
            )
    marked = _marked(rows)
    order = _order(marked, report)
    if any(_goes_on_elsewhere(m) for ms in rows for m in ms):
        report.setdefault('notes', []).append(
            'D.C., D.S., segno and coda are not written out: the score is read as it stands'
        )

    # ---- the attributes in force at each measure's start, and after the last, read in score order: a repeat goes back to
    # a measure that inherits its meter from before it
    def states(ms):
        out, st = [], {'divisions': 1.0, 'meter': (4, 4), 'beats': '4', 'transpose': 0, 'by': None}
        for m in ms:
            out.append(dict(st))
            for el in m.findall('attributes'):
                if el.find('divisions') is not None:
                    st['divisions'] = _divisions(el, m)
                t = el.find('time')
                if t is not None:
                    st['beats'], st['meter'] = _meter(t, f'measure {m.get("number", "?")}')
                tr = el.find('transpose')
                if tr is not None:
                    chromatic = int(float(_x(tr, 'chromatic', '0')))
                    st['transpose'] = chromatic + 12 * int(float(_x(tr, 'octave-change', '0')))
                    st['by'] = (int(float(_x(tr, 'diatonic', str(round(chromatic * 7 / 12))))), chromatic)
        return out + [st]

    state = [states(ms) for ms in rows]

    # ---- the bars, one grid for every part: a measure is as long as its meter says, but for a first one that is a pickup,
    # for the two halves of a bar cut in two, and for one with notes that begin after its meter's end
    meters = [st['meter'] for st in state[0][1:]]
    full = [4 * num / den for num, den in meters]
    held = [[_filled(ms[k], st[k]['divisions'], full[k]) for ms, st in zip(rows, state)] for k in range(len(measures))]
    filled = [max(most for most, _ in x) for x in held]
    longer = {
        mi: _fitted(filled[mi], *meters[mi])
        for mi, x in enumerate(held)
        if filled[mi] > full[mi] + 0.01 and any(on_past for _, on_past in x)
    }
    if longer:
        said = [
            f'{measures[mi].get("number") or mi + 1} ({filled[mi]:g} quarters in {meters[mi][0]}/{meters[mi][1]})'
            for mi in longer
        ]
        report.setdefault('notes', []).append(
            f'measures with more in them than their meter has room for, each read as the bars it fills: {", ".join(said)}'
        )
    for mi, own in longer.items():
        full[mi] = filled[mi] = sum(4 * num / den for _, (num, den) in own)
    halves = _halves(marked, order, full, filled)
    lengths = [filled[mi] if k in halves or k + 1 in halves else full[mi] for k, mi in enumerate(order)]
    first = order[0]
    if filled[first] > EPS and (measures[first].get('implicit') == 'yes' or filled[first] < full[first] - EPS):
        lengths[0] = filled[first]
    pickup = full[first] - lengths[0]
    begins = [0.0]
    for length in lengths:
        begins.append(begins[-1] + length)
    # (played again after a bar that is full, a pickup has a bar to itself, and stands at its end as it did in the first)
    late = {k for k, mi in enumerate(order) if k and mi == first and pickup > EPS and not {k, k + 1} & halves}
    bar_meters, bar_groups, bar_of = [], {}, []  # `bar_of`: the measure each bar is, or begins with
    for k, mi in enumerate(order):
        if k not in halves:
            beats = state[0][mi + 1]['beats']
            beats = beats if '+' in beats else plain.get(meters[mi], beats)
            for beats, meter in longer.get(mi, [(beats, meters[mi])]):
                bar_meters.append(meter)
                bar_of.append(mi)
                if '+' in beats:  # a written grouping, measure by measure
                    bar_groups[len(bar_meters)] = beats
    numbers = [(measures[mi].get('number') or str(mi + 1))[:8] for mi in bar_of]
    if _printed(numbers):
        report.setdefault('notes', []).append(_printed(numbers))

    UNIT = {'whole': 4.0, 'half': 2.0, 'quarter': 1.0, 'eighth': 0.5, '16th': 0.25, '32nd': 0.125}

    # ---- every part's events, measure by measure in that order
    groups_said = {}
    tempo, sections, chords = [], [], []
    tracks = []
    # where each measure first begins, and where a repeat goes back to one; the measures marked N.C.
    first_at, jumps = {}, []
    no_chord = []
    for pi, part in enumerate(parts):
        pid = part.get('id')
        notes, open_ties = [], {}
        drums = False
        lyric_count = 0
        for k, mi in enumerate(order):
            m, at, st = rows[pi][mi], begins[k] + pickup * (k in late), state[pi][mi]
            cursor = prev_on = 0.0
            divisions, transpose, by = st['divisions'], st['transpose'], st['by']
            if pi == 0:
                # a repeat goes back: the measure begins again with the chord and the tempo it began with
                if k and mi <= order[k - 1] and mi in first_at:
                    jumps.append((at, first_at[mi]))
                first_at.setdefault(mi, at)
            for el in m:
                tag = el.tag
                if tag == 'attributes':
                    if el.find('divisions') is not None:
                        divisions = _divisions(el, m)
                    tr = el.find('transpose')
                    if tr is not None:
                        chromatic = int(float(_x(tr, 'chromatic', '0')))
                        transpose = chromatic + 12 * int(float(_x(tr, 'octave-change', '0')))
                        diatonic = int(float(_x(tr, 'diatonic', str(round(chromatic * 7 / 12)))))
                        by = (diatonic, chromatic)
                    clef = el.find('clef/sign')
                    if clef is not None and clef.text == 'percussion':
                        drums = True
                elif tag == 'backup':
                    cursor -= float(_x(el, 'duration')) / divisions
                elif tag == 'forward':
                    cursor += float(_x(el, 'duration')) / divisions
                elif tag == 'direction':
                    # a tempo mark in any part (one in the second part was lost); the sections from the first
                    off = float(_x(el, 'offset', '0')) / divisions
                    for r in el.iter('rehearsal') if pi == 0 else ():
                        sections.append((at + cursor + off, _line(r.text)))
                    # a tempo takes effect where it is played: the direction's offset only where it says sound="yes",
                    # and the sound's own offset in its place (MusicXML 4.0, <sound>)
                    o = el.find('offset')
                    play = off if o is not None and o.get('sound') == 'yes' else 0.0
                    s = el.find('sound')
                    if s is not None and s.find('offset') is not None:
                        play = float(_x(s, 'offset', '0')) / divisions
                    if s is not None and s.get('tempo'):
                        tempo.append((at + cursor + play, float(s.get('tempo')), pi))
                    else:  # a metronome mark alone: its beat unit in quarters
                        for mm in el.iter('metronome'):
                            unit, per = _x(mm, 'beat-unit', 'quarter'), mm.find('per-minute')
                            try:
                                bpm = (
                                    float(per.text)
                                    * UNIT.get(unit, 1.0)
                                    * (1.5 if mm.find('beat-unit-dot') is not None else 1.0)
                                )
                            except (AttributeError, TypeError, ValueError):
                                continue
                            tempo.append((at + cursor + play, bpm, pi))
                elif tag == 'sound' and el.get('tempo'):
                    tempo.append((at + cursor + float(_x(el, 'offset', '0')) / divisions, float(el.get('tempo')), pi))
                elif tag == 'harmony':
                    # every part's chord symbols, each read in its own transposition
                    off = float(_x(el, 'offset', '0')) / divisions
                    # N.C.: the plug-in has no bars without a chord yet, and says so (it was called an unknown kind)
                    if _x(el, 'kind') == 'none':
                        no_chord.append(m.get('number', str(mi + 1)))
                        continue
                    sym = symbol(el, report, by)
                    if sym:
                        chords.append((at + cursor + off, sym, pi))
                elif tag == 'note':
                    if el.find('grace') is not None:
                        report['grace notes left out'] = report.get('grace notes left out', 0) + 1
                        continue
                    dur = float(_x(el, 'duration', '0')) / divisions
                    on = prev_on if el.find('chord') is not None else cursor
                    if el.find('chord') is None:
                        prev_on = cursor
                        cursor += dur
                    if el.find('rest') is not None:
                        continue
                    # another part's notes, shown to the player, are silent in MusicXML; slashes are a rhythm to play the
                    # chords in, their pitch only a place on the staff
                    silent = 'cue notes' if el.find('cue') is not None else 'slashes'
                    if silent == 'cue notes' or _x(el, 'notehead') == 'slash':
                        report[f'{silent} left out'] = report.get(f'{silent} left out', 0) + 1
                        continue
                    words = len(el.findall('lyric'))
                    lyric_count += words
                    if el.find('unpitched') is not None:
                        drums = True
                        inst = el.find('instrument')
                        p = unpitched.get((pid, inst.get('id'))) if inst is not None else None
                        if p is None:
                            step, octave = (
                                _x(el, 'unpitched/display-step', 'C'),
                                int(_x(el, 'unpitched/display-octave', '4')),
                            )
                            p = STEP[step] + 12 * (octave + 1)
                    else:
                        step, octave = _x(el, 'pitch/step'), int(_x(el, 'pitch/octave'))
                        p = STEP[step] + int(round(float(_x(el, 'pitch/alter', '0')))) + 12 * (octave + 1) + transpose
                    voice = _x(el, 'voice', '1')
                    dyn = el.get('dynamics')
                    vel = int(round(float(dyn) * 90 / 100)) if dyn else 80
                    ties = {t.get('type') for t in el.findall('tie')}
                    start = at + on
                    held = open_ties.get(p, [])
                    ends = [x for x in held if abs(x['on'] + x['duration'] - start) < 1e-6] if 'stop' in ties else []
                    # in its own voice first a tie carries on the note it began, whatever voice holds it now
                    n = next((x for x in ends if x['voice'] == voice), ends[0] if ends else None)
                    if n is not None:
                        held.remove(n)
                        n['duration'] = start + dur - n['on']
                        if 'start' in ties:
                            held.append(n)
                        continue
                    n = {'on': start, 'duration': dur, 'pitch': p, 'velocity': vel, 'voice': voice, 'sung': words > 0}
                    notes.append(n)
                    if 'start' in ties:
                        open_ties.setdefault(p, []).append(n)
            if pi == 0:  # a double bar starts a section, on either side of its measure
                for b in m.findall('barline'):
                    if _x(b, 'bar-style') == 'light-light':
                        sections.append((at if b.get('location', 'right') == 'left' else begins[k + 1], ''))
        tracks.append({'pid': pid, 'name': names.get(pid, pid), 'notes': notes, 'drums': drums, 'lyrics': lyric_count})

    first_said = {}  # one chord at a time: the first part's where two parts state one
    for t, sym, pi in sorted(chords, key=lambda c: (round(c[0], 6), c[2])):
        first_said.setdefault(round(t, 6), (t, sym))
    chords = sorted(first_said.values(), key=lambda c: c[0])
    # a section that begins with the second half of a cut bar, its pickup, is counted from the bar after it
    cuts = [(begins[k], begins[k + 1]) for k in sorted(halves)]
    sections = [(next((end for cut, end in cuts if cut - EPS <= a < end - EPS), a), s) for a, s in sections]
    # a grouping the same in every bar of its meter is the meter's
    for meter_name in dict.fromkeys(f'{m[0]}/{m[1]}' for m in bar_meters):  # in the song's order, the same every time
        said = {bar_groups.get(k + 1) for k, m in enumerate(bar_meters) if f'{m[0]}/{m[1]}' == meter_name}
        if len(said) == 1 and None not in said:
            groups_said[meter_name] = said.pop()

    # ---- one tempo a place: the parts' marks there are one mark, where they differ the first part's, and the report
    # says so
    by_place = {}
    for t, v, pi in sorted(tempo, key=lambda x: (round(x[0], 6), x[2])):
        by_place.setdefault(round(t, 6), []).append((t, v, pi))
    tempo, differ = [], []
    for marks in by_place.values():
        tempo.append(marks[0][:2])
        if len({v for _, v, _ in marks}) > 1:
            differ.append(f'{marks[0][0]:g}: {", ".join(f"{v:g} in part {pi + 1}" for _, v, pi in marks)}')
    if differ:
        report["tempo marks that differ between parts (the first part's taken)"] = differ
    if no_chord:
        said = list(dict.fromkeys(no_chord))
        report.setdefault('notes', []).append(
            f'no chord (N.C.) in measure{"s" if len(said) > 1 else ""} {", ".join(said)}: the chord before it goes on '
            'there, as the plug-in has no bars without a chord yet'
        )
    # a repeated measure without its own chord or tempo at its start takes those in force where it first began, not
    # those the repeat ended with (the return played G at 72 for C at 100); an ending's own marks, read where they are
    # played, stand
    for back, began in jumps:
        if chords and not any(abs(t - back) < 1e-6 for t, _ in chords):
            was = [s for t, s in chords if t <= began + 1e-6]
            if was:
                chords.append((back, was[-1]))
        # (before the first mark the first mark's, as the clock reads it)
        if tempo and not any(abs(t - back) < 1e-6 for t, _ in tempo):
            first = min(tempo, key=lambda x: x[0])[1]
            was, now = [v for t, v in tempo if t <= began + 1e-6] or [first], [v for t, v in tempo if t < back - 1e-6]
            if now and was[-1] != now[-1]:
                tempo.append((back, was[-1]))
    chords.sort(key=lambda c: c[0])
    tempo.sort(key=lambda c: c[0])

    # ---- a pickup goes to the end of a full first bar: everything moves with it, the first tempo stays at zero
    if pickup > EPS:
        report.setdefault('notes', []).append(
            f'a pickup of {lengths[0]:g} quarters, placed at the end of a full first bar'
        )
        for t in tracks:
            for n in t['notes']:
                n['on'] += pickup
        sections = [(max(0.0, a + pickup) if a > EPS else 0.0, s) for a, s in sections]
        tempo = [(0.0 if a < EPS else a + pickup, v) for a, v in tempo]
        chords = [(0.0 if a < EPS and k == 0 else a + pickup, s) for k, (a, s) in enumerate(chords)]
    starts = [0.0]
    for num, den in bar_meters[:-1]:
        starts.append(starts[-1] + 4 * num / den)
    bars = len(bar_meters)

    # ---- the project
    def bar_beat(t):
        i = max(0, min(bars - 1, next((k for k in range(bars) if k == bars - 1 or starts[k + 1] > t + 1e-9), 0)))
        return i + 1, round(t - starts[i], 9)

    clock = {
        'bars': bars,
        'meter': list(bar_meters[0]),
        'tempo': [[round(a, 9), v] for a, v in (tempo or [(0.0, 100.0)])],
    }
    if clock['tempo'][0][0] > EPS:
        clock['tempo'].insert(0, [0.0, clock['tempo'][0][1]])
    swings = _swings(rows, bar_of, pickup, report)
    if swings is not None:
        clock['swing'] = swings
    changes = [[k + 1, list(m)] for k, m in enumerate(bar_meters) if k and m != bar_meters[k - 1]]
    if changes:
        clock['meters'] = [[1, list(bar_meters[0])]] + changes
    if groups_said:
        clock['groups'] = groups_said
    if bar_groups and any(f'{bar_meters[b - 1][0]}/{bar_meters[b - 1][1]}' not in groups_said for b in bar_groups):
        # where a meter's bars are grouped two ways
        clock['bar_groups'] = {str(b): g for b, g in sorted(bar_groups.items())}
    harmony = []
    for t, sym in sorted(chords, key=lambda c: c[0]):
        b, beat = bar_beat(t)
        harmony.append({'bar': b, 'symbol': sym, **({'beat': beat} if beat > 1e-9 else {})})
    secs = []
    named = {}
    score_end = starts[-1] + 4 * bar_meters[-1][0] / bar_meters[-1][1] if bar_meters else 0.0
    # a rehearsal mark names the section a double bar began; a double bar at the end of the score ends it
    for a, s in sections:
        if a >= score_end - EPS and not s:
            continue
        b = bar_beat(a)[0]
        if b <= bars and (s or b not in named):
            named[b] = s
    marks = sorted(named.items())
    if not marks or marks[0][0] != 1:
        marks = [(1, 'A' if not marks else 'intro')] + marks
    for k, (b, s) in enumerate(marks):
        end = marks[k + 1][0] if k + 1 < len(marks) else bars + 1
        secs.append({'id': s or f'section{k + 1}', 'start_bar': b - 1, 'bars': end - b, 'intent': ''})
    out_tracks = []
    used = set()
    for t in tracks:
        tid = re.sub(r'[^A-Za-z0-9_]+', '_', t['name']).strip('_') or t['pid']
        while tid in used:
            tid += '_'
        used.add(tid)
        ns = sorted(t['notes'], key=lambda n: (round(n['on'], 9), n['pitch'], round(n['duration'], 9)))
        out_tracks.append(
            {
                'id': tid,
                'role': None,
                'drums': t['drums'],
                'notes': [
                    {
                        'id': f'{tid}_{k}',
                        'on': round(n['on'], 9),
                        'duration': round(n['duration'], 9),
                        'pitch': n['pitch'],
                        '_voice': n['voice'],
                        '_velocity': n['velocity'],
                        '_sung': n['sung'],
                    }
                    for k, n in enumerate(ns)
                ],
                '_lyrics': t['lyrics'],
                '_pid': t['pid'],
                '_name': t['name'],
            }
        )
    project = {
        'schema': 'music-production/v1',
        'title': title,
        'version': '1',
        'clock': clock,
        'sections': secs,
        'tracks': out_tracks,
        'harmony': harmony,
    }
    if meta:
        from .sources import apply_meta

        by = {t['_name']: t for t in project['tracks']}
        apply_meta(project, meta, [(p, by.get(p['id'])) for p in meta['parts']], report)
        # what the user names comes after what metadata restores, resolved as without it
        if tune:
            from .sources import user_tune

            named = tune_part(project, tune)
            user_tune(project, tune, lambda t: t is named, report)
    else:
        roles(project, tune, report)
    for t, ms in zip(project['tracks'], rows):
        bare = _left_out(ms) if t['role'] == 'melody' else []
        if bare:
            report.setdefault('notes', []).append(
                f'nothing is written in measure{"s" if len(bare) > 1 else ""} {", ".join(bare[:12])}'
                f'{", ..." if len(bare) > 12 else ""} of {t["_name"]}, which has the tune: if the score shows repeated bars '
                'there (%), write their notes out and export it again'
            )
    # whose word a role is: our writers' metadata, or this reader's guess
    for t in project['tracks']:
        t['role_source'] = 'file' if meta else 'inferred'
    finish(project)
    if not project['harmony']:  # metadata or not: no chords, recognised
        from . import recognise

        recognise.fill(project, report)
    elif project['harmony']:
        from .sources import evidence

        project['harmony_evidence'] = evidence(project, 'symbol')
    return swing.settled(project), report


def in_order(voices):
    """A part's voices, as a score numbers them: 1, 2, ... 10, then any others."""
    return sorted(voices, key=lambda v: (not v.isdigit(), int(v) if v.isdigit() else 0, v))


def offered(pid, voices):
    """How the report names a part's voices for --tune: '--tune=P1:1 or --tune=P1:3'."""
    names = [f'--tune={pid}:{v}' for v in in_order(voices)]
    return ', '.join(names[:-1]) + ' or ' + names[-1] if len(names) > 1 else names[0]


def tune_part(project, tune):
    """The part `--tune` names, as `part` or `part:voice`, one way with a writer's metadata or without: a part by its
    id, its MusicXML id or its name, else refused with the parts; a voice it has, else refused with its voices; the
    voice named is the part, the others a part of their own."""
    tracks = [t for t in project['tracks'] if t['notes']]
    part, _, voice = str(tune).partition(':')
    named = next((t for t in tracks if part in (t['id'], t.get('_pid'), t.get('_name'))), None)
    if named is None:
        raise ValueError(f'no part {part!r} (the parts: {", ".join(t.get("_name") or t["id"] for t in tracks)})')
    if voice:
        voices = in_order({str(n.get('_voice')) for n in named['notes'] if n.get('_voice') is not None})
        if voice not in voices:
            raise ValueError(f'the part {part!r} has no voice {voice!r} (its voices: {", ".join(voices) or "none"})')
        keep = [n for n in named['notes'] if str(n.get('_voice')) == voice]
        rest = [n for n in named['notes'] if str(n.get('_voice')) != voice]
        if rest:  # the voice named is the tune; the others stay as a part of their own
            project['tracks'].append(
                {
                    **named,
                    'id': named['id'] + '_other',
                    'notes': rest,
                    '_name': (named.get('_name') or named['id']) + ' (other voices)',
                    '_voices_of': named.get('_pid'),
                }
            )
            named['notes'] = keep
    return named


def sung(project, report):
    """The parts with words, each cut down to the voice that sings them, bar by bar: a choir's staff may hold the tune with
    its words under a descant without any. Before the first words it is the voice that sings them first; where it rests,
    another voice that sings there by turns with it (`melody.fills`). The other voices stay, as a part of their own."""
    from .song import bars_of

    out = []
    bars = [(b.start, b.start + b.length) for b in bars_of(project['clock'])]
    for t in [t for t in project['tracks'] if t['notes'] and not t['drums'] and t['_lyrics']]:
        out.append(t)
        voices = {n['_voice'] for n in t['notes']}
        if len(voices) < 2:
            continue
        inside = [[n for n in t['notes'] if start - EPS <= n['on'] < end - EPS] for start, end in bars]
        chosen = []
        for here in inside:
            words = collections.Counter(n['_voice'] for n in here if n['_sung'])
            height = {v: max(n['pitch'] for n in here if n['_voice'] == v) for v in words}
            chosen.append(max(words, key=lambda v: (words[v], height[v])) if words else None)
        voice = next((v for v in chosen if v is not None), None)
        for k, v in enumerate(chosen):  # a bar without words: the voice that sang last, or that sings first
            voice = chosen[k] = v if v is not None else voice
        told = cut_down(t, chosen, {n['_voice'] for n in t['notes'] if n['_sung']}, project)
        if told:
            report.setdefault('notes', []).append(
                f'of {t["_name"]} the voice with the words ({told}; {offered(t["_pid"], voices)} names one throughout)'
            )
    return out


def cut_down(t, chosen, among, project):
    """The part `t` cut down to the voice `chosen` names in each bar, and where that one rests to one of `among` that
    plays there by turns with it (`melody.fills`). Its other voices stay, as a part of their own. Which voice it is, in
    words for the report; nothing where the part has no other notes, or none of those voices."""
    from .melody import fills
    from .song import bars_of

    starts = [b.start for b in bars_of(project['clock'])]
    bar = {n['id']: max(0, bisect.bisect_right(starts, n['on'] + EPS) - 1) for n in t['notes']}
    sings = {n['id'] for n in t['notes'] if n['_voice'] == chosen[bar[n['id']]]}
    line = [(n['on'], n['duration'], n['pitch'], n['id']) for n in t['notes'] if n['id'] in sings]
    others = {
        v: [
            (n['on'], n['duration'], n['pitch'], n['id'])
            for n in t['notes']
            if n['_voice'] == v and n['id'] not in sings
        ]
        for v in among
    }
    turns = fills(line, others)
    sings |= {n[3] for *_, run in turns for n in run}
    rest = [n for n in t['notes'] if n['id'] not in sings]
    if not sings or not rest:
        return ''
    project['tracks'].append(
        {
            **t,
            'id': t['id'] + '_other',
            'notes': rest,
            '_name': t['_name'] + ' (other voices)',
            '_lyrics': 0,
            '_voices_of': t['_pid'],
        }
    )
    t['notes'] = [n for n in t['notes'] if n['id'] in sings]
    alone = {bar[n['id']] + 1 for n in rest} - {bar[n['id']] + 1 for n in t['notes']}
    alone = {k for k in alone if chosen[k - 1] is None}
    return _voices_told(chosen, turns, alone, starts)


def _voices_told(chosen, turns, alone, starts):
    """'voice 1', 'voice 1, voice 2 in bar 3', where another sings by turns with it 'voice 2 where it rests in bars 3-4',
    and of the bars `alone`, in which the part plays on without it, 'none in bars 7-8, where only a lower voice plays'."""
    counts = collections.Counter(v for v in chosen if v is not None)
    main = max(counts, key=lambda v: (counts[v], -chosen.index(v)))
    said = [f'voice {main}'] + [
        f'voice {v} in {_bars(k + 1 for k, x in enumerate(chosen) if x == v)}' for v in counts if v != main
    ]
    rests = collections.defaultdict(set)
    for _, _, v, run in turns:
        rests[v] |= {bisect.bisect_right(starts, n[0] + EPS) for n in run}
    said += [f'voice {v} where it rests in {_bars(ks)}' for v, ks in rests.items()]
    if alone:
        said.append(f'none in {_bars(alone)}, where only a lower voice plays')
    return ', '.join(said)


def _under_told(chosen, top):
    """', but under voice 2 in bars 17-24': the passages, of four bars or more, in which the voice taken is not on top."""
    over = collections.defaultdict(set)
    for (v, t), run in itertools.groupby(range(len(top)), key=lambda k: (chosen[k], top[k])):
        ks = {k + 1 for k in run}
        if v is not None and t != v and len(ks) >= 4:
            over[t] |= ks
    return ''.join(f', but under voice {t} in {_bars(ks)}' for t, ks in over.items())


def _bars(ks):
    """'bar 3', 'bars 1-4, 9'."""
    spans = []
    for k in sorted(ks):
        if spans and k <= spans[-1][1] + 1:
            spans[-1][1] = k
        else:
            spans.append([k, k])
    one = len(spans) == 1 and spans[0][0] == spans[0][1]
    return ('bar ' if one else 'bars ') + ', '.join(f'{a}-{b}' if a != b else str(a) for a, b in spans)


def roles(project, tune, report):
    """Without metadata: the tune is the part (and voice) the user names, else the voice with words, bar by bar where
    several parts have them, else, of three parts or more, the ones whose notes read as a tune (a full score begins with
    the flutes), else the first part's top voice (`melody.leading`); where the singers or the first of two parts rest,
    another player may have it (`led_by_turns`). The drums are the percussion parts; the bass the lowest part that is
    mostly single notes; the rest harmony."""
    tracks = [t for t in project['tracks'] if t['notes']]
    named = tune_part(project, tune) if tune else None
    pitched = [t for t in tracks if not t['drums']]
    if named is None:
        from .midifile import found

        singers = sung(project, report)
        if len(singers) > 1:
            named = found(project, report, [t['id'] for t in singers])
        if singers:
            own = singers if named else [max(singers, key=lambda t: t['_lyrics'])]
            told = led_by_turns(project, own, sung=True)
            if len(own) == 1:
                named = own[0]
                report.setdefault('notes', []).append(f'the tune: {named["_name"]}, the part with lyrics{told}')
            elif told:  # into what `found` has told of the singers
                how, others = report['notes'][-1].split(';', 1)
                report['notes'][-1] = f'{how}{told};{others}'
        elif len(pitched) > 2:  # none: refused, with the parts to name, as a MIDI file is
            named = found(project, report)
        elif pitched:
            from .melody import chords_alone, leading
            from .song import bars_of

            named = pitched[0]
            bars = [(b.start, b.start + b.length) for b in bars_of(project['clock'])]
            voices = {
                v: [(n['on'], n['duration'], n['pitch'], n['_velocity']) for n in named['notes'] if n['_voice'] == v]
                for v in in_order({n['_voice'] for n in named['notes']})
            }
            chosen, top = leading(voices, bars)
            line = [
                n for (a, b), v in zip(bars, chosen) if v is not None for n in voices[v] if a - EPS <= n[0] < b - EPS
            ]
            if chords_alone(line, bars):
                named = None  # chords alone, held or struck again, are no tune here either, as in a MIDI file: refused
            else:
                first = named is project['tracks'][0]
                whose = "the first part's top voice" if first else 'the top voice of the first part that has pitches'
                told = cut_down(named, chosen, voices, project)
                told += told and _under_told(chosen, top)
                each = f'; {offered(named["_pid"], voices)} names one voice throughout' if told else ''
                turns = led_by_turns(project, [named]) if len(pitched) > 1 else ''
                report.setdefault('notes', []).append(
                    f'the tune: {named["_name"]}, {whose}{told and ": " + told}{turns} (name another with --tune={each})'
                )
    low = lowest(project['tracks'], named)
    for t in project['tracks']:
        t['role'] = 'drums' if t['drums'] else 'melody' if t is named else 'bass' if t is low else 'harmony'


HAND = re.compile(
    r'(?:^|[\s,(_-]+)(?:r\.?h\.?|l\.?h\.?|right|left)(?![a-z]).*$', re.I
)  # as in 'Piano, rh', 'Left Hand'


def led_by_turns(project, own, sung=False):
    """Where the tune is in none of its parts, `own` (one, or the singers among whom `midifile.found` has shared it out),
    but in another (`melody.by_turns`), written into the project (`tune_found`). In words for the report: who has it in
    which bars. Of two parts also the bars in which only the other plays and has no tune, and the passages of four bars or
    more in which it reads more like the tune than what a first part without words plays (not of two parts with one name,
    or with a hand's: a pianist's left hand is the accompaniment there)."""
    from .melody import by_turns, carriers
    from .song import bars_of

    bars = [(b.start, b.start + b.length) for b in bars_of(project['clock'])]
    ids, first = {t['id'] for t in own}, own[0]['id']
    others = [t for t in project['tracks'] if t['notes'] and not t['drums'] and t['id'] not in ids]
    # (of a part without words `melody.leading` has asked the other voices before: they are its accompaniment)
    may = [t['id'] for t in others if sung or not t.get('_voices_of')]
    if not may:
        return ''
    played = lambda ts: sorted((n['on'], n['duration'], n['pitch'], n['_velocity']) for t in ts for n in t['notes'])
    parts = {first: played(own), **{t['id']: played([t]) for t in others}}
    led, alone = by_turns(parts, bars, sung, may)
    bare = lambda t: HAND.sub('', t['_name'])
    called = collections.Counter(bare(t) for t in [*own, *others])
    name = {t['id']: f'{t["_name"]} ({t["_pid"]})' if called[bare(t)] > 1 else t['_name'] for t in others}
    starts = [a for a, _ in bars]
    bar = lambda on: bisect.bisect_right(starts, on + EPS)
    turns = collections.defaultdict(set)
    for x, y, p in led:
        if p != first:
            turns[p] |= {bar(n[0]) for n in parts[p] if x - EPS < n[0] < y - EPS}
    turns, told = {p: ks for p, ks in turns.items() if ks}, ''
    if turns:
        if len(own) > 1:  # where they sing, the one of them who has it there
            theirs = [[max(a, x), min(b, y), p] for a, b, q in led if q == first for x, y, p in project['tune_found']]
            led = sorted([s for s in theirs if s[0] < s[1] - EPS] + [s for s in led if s[2] != first])
        project['tune_found'] = led
        rests = 'they rest' if len(own) > 1 else 'it rests' if sung else 'it rests or only holds'
        told = f', and where {rests}, ' + ', '.join(f'{name[p]} in {_bars(ks)}' for p, ks in turns.items())
    if len(may) > 1:
        return told
    other, its = may[0], turns.get(may[0], set())
    alone = {k + 1 for k in alone} - its
    if alone and len(parts) == 2:
        told += f', none in {_bars(alone)}, where only {name[other]} plays'
    if not sung and max(called.values()) == 1:
        mine, two = {bar(n[0]) for n in parts[first]} - its, {p: parts[p] for p in (first, other)}
        like = [k + 1 in mine and p == other for k, p in enumerate(carriers(two, bars, {other: name[other]}))]
        runs = [[k + 1 for k in run] for yes, run in itertools.groupby(range(len(bars)), key=like.__getitem__) if yes]
        more = [k for run in runs if len(run) >= 4 for k in run]
        told += f', but {name[other]} reads more like it in {_bars(more)}' if more else ''
    return told


def lowest(tracks, named):
    """The part that is called the bass: of those beside the tune's that are mostly single notes, the lowest; or None."""
    singles = [t for t in tracks if t is not named and not t['drums'] and t['notes'] and _single(t['notes'])]
    return min(singles, key=lambda t: sorted(n['pitch'] for n in t['notes'])[len(t['notes']) // 2], default=None)


def _single(notes):
    """Mostly single notes: under one in five of its onsets struck together with another."""
    ons = [round(n['on'], 6) for n in notes]
    return sum(ons.count(o) > 1 for o in set(ons)) < 0.2 * len(set(ons))


def finish(project):
    """The private fields out; velocities as the music skill keeps them (a part's performance)."""
    for t in project['tracks']:
        vel = {}
        for n in t['notes']:
            v = n.pop('_velocity', 80)
            n.pop('_voice', None)
            n.pop('_sung', None)
            if v != 80:
                vel[n['id']] = {'velocity': v}
        t['performance'] = {'notes': vel}
        if not t.get('drums'):
            t.pop('drums', None)
        for k in [k for k in t if k.startswith('_')]:
            t.pop(k)
