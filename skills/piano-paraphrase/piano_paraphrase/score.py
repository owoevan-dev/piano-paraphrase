"""The score a version delivers, as MusicXML 4.0: the page of `notation.py` with the marks of `marks.py` and the fingers
of `fingering.py`. One piano part on two staves, the right hand above and the left below."""

import re
import xml.etree.ElementTree as ET
from fractions import Fraction
from math import lcm
from xml.sax.saxutils import escape

from .swing import SEEN, TRIPLET

SHARP = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FLAT = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
PLAIN = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
CORE = ('1', 'b3', '3', '4', '2', '5', 'b5', '#5', 'b7', '7', 'bb7', '6')
DEGREES = {'b9': (9, -1), '9': (9, 0), '#9': (9, 1), '11': (11, 0), '#11': (11, 1), 'b13': (13, -1), '13': (13, 0)}


def _step(pc, written):
    """A pitch class as root-step and alter: as the symbol spells it where it was not moved, else by its accidental,
    else the plain names."""
    name = (FLAT if any(a in written[1:] for a in 'b♭') else SHARP if any(a in written[1:] for a in '#♯') else PLAIN)[
        pc % 12
    ]
    return name[0], {'#': 1, 'b': -1}.get(name[1:], 0)


def harmony_xml(symbol, transpose=0):
    """A chord symbol as MusicXML, read by the plug-in's own parser at concert pitch (its transposition applied): root
    and bass, the kind MusicXML has for the chord's tones, else the kind of its core with each tension as a degree,
    else "other"; the symbol's quality as the kind's text, so that it reads back as written (lower-case roots,
    transposed chords, 6/9 and 7b9)."""
    from .chords import Chord
    from .musicxml import KIND

    try:
        c = Chord(symbol, transpose=transpose)
    except ValueError:
        return ''
    text = symbol.strip().replace('Δ', 'maj')
    # as the parser reads it: 6/9 is a quality
    m = re.fullmatch(r'([A-Ga-g][#b♯♭]{0,2})(.*?)(?:/([A-Ga-g][#b♯♭]{0,2}))?', text)
    root_written, slash = m.group(1), m.group(3)
    tokens = [t for _, _, t in c.tones]
    kinds = {k: sorted(v.split()) for k, v in KIND.items()}
    kind = next((k for k, v in kinds.items() if v == sorted(tokens)), None)
    extra = []
    if kind is None:
        kind = next((k for k, v in kinds.items() if v == sorted(t for t in tokens if t in CORE)), None)
        extra = [t for t in tokens if t not in CORE]
        if kind is None or any(t not in DEGREES for t in extra):
            kind, extra = 'other', []
    step, alter = _step(c.root, root_written if not transpose else root_written[:1])
    out = (
        f'<harmony><root><root-step>{step}</root-step>'
        + (f'<root-alter>{alter}</root-alter>' if alter else '')
        + '</root>'
    )
    out += f'<kind text="{escape(c.quality, {chr(34): "&quot;"})}">{kind}</kind>'
    if slash:
        bstep, balter = _step(c.bass, slash if not transpose else slash[:1])
        out += (
            f'<bass><bass-step>{bstep}</bass-step>'
            + (f'<bass-alter>{balter}</bass-alter>' if balter else '')
            + '</bass>'
        )
    for t in extra:
        value, alt = DEGREES[t]
        out += f'<degree><degree-value>{value}</degree-value><degree-alter>{alt}</degree-alter><degree-type>add</degree-type></degree>'
    return out + '</harmony>'


# ---- writing
def musicxml(arr, fingering='key', tempi=()):
    """An arrangement's score as MusicXML text. A page that does not keep its promise (`notation.faults`) is an error
    here: `delivered` is what a version's files use."""
    from . import marks, notation
    from .fingering import put as fingers

    p = notation.page(arr)
    marks.put(arr, p, tempi)
    fingers(arr, p, fingering)
    bad = notation.faults(arr, p) + marks.faults(p)
    if bad:
        raise AssertionError('the page does not hold what the arrangement plays: ' + '; '.join(bad[:3]))
    return write(arr, p)


def delivered(arr, fingering='key', tempi=()):
    """(A version's score or None, what its report says of it or None). The notes and the sound of a version do not hang
    on its page: where the page fails its own checks, it is written without marks and fingers and the report says
    what is wrong with it, and where it cannot be written at all, the report says that."""
    from . import notation

    try:
        return musicxml(arr, fingering, tempi), None
    except Exception as e:  # whatever it is, the version itself stands
        why = f'{type(e).__name__}: {e}' if not isinstance(e, AssertionError) else str(e)
    try:
        p = notation.page(arr)
        bad = notation.faults(arr, p)
        return write(arr, p), (
            f'arrangement.musicxml is written without its marks and fingers ({why})'
            + ('; its notes are all there' if not bad else f'; what else is wrong with it: {"; ".join(bad[:3])}')
        )
    except Exception as e:
        return (
            None,
            f'arrangement.musicxml could not be written ({type(e).__name__}: {e}); the version itself, its MIDI file and its project are whole',
        )


def _swing(arr, bars):
    """The words a pianist reads the even eighths by, with what a player program needs to play them so: [(bar, text)],
    Swing where it begins and Straight where it ends."""
    said = arr.get('swing')
    if not said or said['ratio'] < SEEN:
        return []
    first = round(said['ratio'] * 100)
    long, short = (2, 1) if said['ratio'] == TRIPLET else (first, 100 - first)
    word, unit = {0.25: ('Swing 16ths', '16th'), 0.5: ('Swing', 'eighth')}.get(said['unit'], ('Swing quarters', None))
    ratio = f'<first>{long}</first><second>{short}</second><swing-type>{unit}</swing-type>'
    out, now = [], True  # a score is even until it says otherwise
    for i, bar in enumerate(bars):
        if bar.straight != now:
            now = bar.straight
            sound = '<straight/>' if now else ratio if unit else ''
            out.append(
                (
                    i,
                    f'<direction placement="above"><direction-type><words font-weight="bold">{"Straight" if now else word}</words></direction-type>'
                    f'<staff>1</staff>{f"<sound><swing>{sound}</swing></sound>" if sound else ""}</direction>',
                )
            )
    return out


def write(arr, p):
    """The page's model as MusicXML."""
    bars = p['bars']
    div = 1
    for made in p['staves'].values():
        for _, vs in made:
            for v in vs:
                div = lcm(div, v.at.denominator, v.end.denominator)
    for d in p.get('directions', []):
        div = lcm(div, d[1].denominator)
    ticks = lambda q: int(q * div)
    # a meter in threes is printed as everybody writes it (12/8, not 3+3+3+3/8); what its bars are made of is kept for
    # the plug-in's own reader
    plain = {
        f'{b.num}/{b.den}': '+'.join(map(str, b.groups))
        for b in bars
        if b.groups and len(b.groups) > 1 and set(b.groups) == {3}
    }
    x = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">',
        '<score-partwise version="4.0">',
        f'<work><work-title>{escape(arr.get("title", ""))}</work-title></work>',
        '<identification><encoding><software>piano-paraphrase</software><supports element="accidental" type="no"/><supports element="beam" type="yes"/>'
        '<supports element="stem" type="yes"/></encoding>'
        + (
            '<miscellaneous><miscellaneous-field name="piano-paraphrase meters">'
            + '; '.join(f'{k} = {v}' for k, v in sorted(plain.items()))
            + '</miscellaneous-field></miscellaneous>'
            if plain
            else ''
        )
        + '</identification>',
        '<part-list><score-part id="P1"><part-name>Piano</part-name><score-instrument id="P1-I1"><instrument-name>Piano</instrument-name></score-instrument>'
        '<midi-instrument id="P1-I1"><midi-channel>1</midi-channel><midi-program>1</midi-program></midi-instrument></score-part></part-list>',
        '<part id="P1">',
    ]
    changes = {}  # (bar, offset) -> what stands between notes there
    for staff, way in p['clefs'].items():
        shift = 0
        clef = None
        for i, a, c, up in way:
            if c != clef and (i, a) != (0, 0):
                changes.setdefault((i, a), []).append(
                    (0, f'<attributes><clef number="{staff}">{_clef(c)}</clef></attributes>')
                )
            if up != shift:
                if shift:
                    changes.setdefault((i, a), []).append(
                        (
                            1,
                            _direction(
                                f'<octave-shift type="stop" size="8" number="{staff}"/>',
                                staff,
                                'above' if shift > 0 else 'below',
                            ),
                        )
                    )
                if up:
                    changes.setdefault((i, a), []).append(
                        (
                            3,
                            _direction(
                                f'<octave-shift type="{"down" if up > 0 else "up"}" size="8" number="{staff}"/>',
                                staff,
                                'above' if up > 0 else 'below',
                            ),
                        )
                    )
            clef, shift = c, up
        if shift:
            changes.setdefault((len(bars) - 1, bars[-1].length), []).append(
                (1, _direction(f'<octave-shift type="stop" size="8" number="{staff}"/>', staff))
            )
    for k, c in enumerate(arr.get('chords', [])):
        i, a = _at(bars, c['start'])
        changes.setdefault((i, a), []).append((5, harmony_xml(c['symbol'], c.get('transpose', 0))))
        div = lcm(div, a.denominator)
    for i, a, order, text in p.get('directions', []):
        changes.setdefault((i, a), []).append((order, text))
    for i, text in _swing(arr, bars):
        changes.setdefault((i, Fraction(0)), []).append((3, text))
    meter = None
    for i, bar in enumerate(bars):
        x.append(f'<measure number="{i + 1}">')
        f = p['signatures'][i]
        new_key, new_time = i == 0 or p['signatures'][i - 1] != f, (bar.num, bar.den, bar.groups) != meter
        if new_key or new_time:
            beats = '+'.join(map(str, bar.groups)) if bar.groups and set(bar.groups) != {3} else str(bar.num)
            x.append(
                '<attributes>'
                + (f'<divisions>{div}</divisions>' if i == 0 else '')
                + (f'<key><fifths>{f}</fifths></key>' if new_key else '')
                + (f'<time><beats>{beats}</beats><beat-type>{bar.den}</beat-type></time>' if new_time else '')
                + (
                    f'<staves>2</staves><clef number="1">{_clef(p["clefs"][1][0][2])}</clef><clef number="2">{_clef(p["clefs"][2][0][2])}</clef>'
                    if i == 0
                    else ''
                )
                + '</attributes>'
            )
            meter = (bar.num, bar.den, bar.groups)
        cursor = Fraction(0)
        for at in sorted(a for j, a in changes if j == i):
            if at > cursor:
                x.append(f'<forward><duration>{ticks(at - cursor)}</duration></forward>')
            cursor = at
            x += [t for _, t in sorted(changes[i, at], key=lambda c: c[0]) if t]
        if cursor:
            x.append(f'<backup><duration>{ticks(cursor)}</duration></backup>')
        for staff in (1, 2):
            made = p['staves'][i, staff]
            swapped = len(made) > 1 and any(v.stem == 'down' for v in made[0][1])
            for number, vs in made:
                if staff == 2 or number > 1:
                    x.append(f'<backup><duration>{ticks(bar.length)}</duration></backup>')
                voice = number if staff == 1 else number + 4
                for v in vs:
                    x += _value(v, voice, staff, ticks, bar, swapped)
        if i == len(bars) - 1:
            x.append('<barline location="right"><bar-style>light-heavy</bar-style></barline>')
        elif i + 1 in p.get('doubles', ()):
            x.append('<barline location="right"><bar-style>light-light</bar-style></barline>')
        x.append('</measure>')
    x += ['</part>', '</score-partwise>']
    return '\n'.join(x) + '\n'


def _clef(c):
    return '<sign>G</sign><line>2</line>' if c == 'G' else '<sign>F</sign><line>4</line>'


def _at(bars, t):
    """The (bar, offset) of a place of the arrangement, on the grid of 32nds and of triplet sixteenths."""
    from .notation import TOL, bar_index, exact

    i = bar_index(bars, exact(t + TOL))
    x = exact(t) - bars[i].start
    near = min((Fraction(round(x * 8), 8), Fraction(round(x * 6), 6)), key=lambda q: abs(q - x))
    return i, max(Fraction(0), min(near, bars[i].length))


def _direction(kind, staff, where='below', sound=''):
    return f'<direction placement="{where}"><direction-type>{kind}</direction-type><staff>{staff}</staff>{sound}</direction>'


def _pitch(name):
    step, alter, octave = name
    return (
        f'<pitch><step>{step}</step>'
        + (f'<alter>{alter}</alter>' if alter else '')
        + f'<octave>{octave}</octave></pitch>'
    )


def _value(v, voice, staff, ticks, bar, swapped):
    """One value's <note> elements."""
    long = ticks(v.end - v.at)
    place = f'<voice>{voice}</voice>'
    if v.hidden:
        return [f'<forward><duration>{long}</duration>{place}<staff>{staff}</staff></forward>']
    if v.rest and v.at == 0 and v.end == bar.length:
        return [f'<note><rest measure="yes"/><duration>{long}</duration>{place}<staff>{staff}</staff></note>']
    out = []
    flat = [g for g in v.graces]
    # the grace notes before it, slashed, a group too: they are played before it, quickly (and a program that plays the
    # score back leaves out a group without the slash: MuseScore 4.7 left out every note of one in its MIDI file)
    for k, g in enumerate(flat):
        for j, n in enumerate(sorted(g, key=lambda n: n[0])):
            beams = (
                ''
                if len(flat) == 1 or j
                else ''.join(
                    f'<beam number="{b}">{"begin" if k == 0 else "end" if k == len(flat) - 1 else "continue"}</beam>'
                    for b in (1, 2)
                )
            )
            out.append(
                '<note><grace slash="yes"/>'
                + ('<chord/>' if j else '')
                + _pitch(v.names[n[0]])
                + place
                + f'<type>{"eighth" if len(flat) == 1 else "16th"}</type><staff>{staff}</staff>{beams}</note>'
            )
    kind = f'<type>{v.type}</type>' + '<dot/>' * v.dots
    if v.tuplet:
        actual, normal, unit, _ = v.tuplet
        kind += f'<time-modification><actual-notes>{actual}</actual-notes><normal-notes>{normal}</normal-notes><normal-type>{unit}</normal-type></time-modification>'
    bracket = ''.join(
        f'<tuplet type="{t}" number="1"' + (' bracket="yes"' if t == 'start' else '') + '/>'
        for t in ({'both': ('start', 'stop')}.get(v.bracket) or (v.bracket,))
        if t
    )
    if v.rest:
        shown = ''
        if v.stem:
            high = v.stem == 'up'
            if swapped:
                shown = f'<display-step>{"E" if staff == 1 else "G"}</display-step><display-octave>{(5 if high else 4) if staff == 1 else (3 if high else 2)}</display-octave>'
        out.append(
            f'<note><rest>{shown}</rest><duration>{long}</duration>{place}{kind}<staff>{staff}</staff>'
            + (f'<notations>{bracket}</notations>' if bracket else '')
            + '</note>'
        )
        return out
    beams = ''.join(f'<beam number="{k + 1}">{b}</beam>' for k, b in enumerate(v.beams))
    stem = f'<stem>{v.stem}</stem>' if v.stem and v.type != 'whole' else ''
    for j, n in enumerate(sorted(v.notes, key=lambda n: n[0])):
        ties = ('<tie type="stop"/>' if v.tie_in else '') + ('<tie type="start"/>' if v.tie_out else '')
        tied = ('<tied type="stop"/>' if v.tie_in else '') + ('<tied type="start"/>' if v.tie_out else '')
        first = j == 0
        marks = (
            tied
            + (bracket if first else '')
            + (''.join(f'<slur type="{t}" number="{k}"/>' for t, k in v.slurs) if first else '')
        )
        if (
            v.sign and first and not v.tie_in
        ):  # (a mordent with no step stated is a whole tone to a program that plays it)
            main = v.turn[0][0][0]
            step = 'half' if abs(v.turn[1][0][0] - main) == 1 else 'whole'
            marks += f'<ornaments><{v.sign} trill-step="{step}"/></ornaments>'
        marks += (
            f'<technical><fingering>{v.fingers[n[0]]}</fingering></technical>'
            if n[0] in v.fingers and not v.tie_in
            else ''
        )
        marks += (
            f'<articulations>{"".join(f"<{m}/>" for m in v.marks)}</articulations>'
            if v.marks and first and not v.tie_in
            else ''
        )
        marks += '<arpeggiate/>' if v.arp and not v.tie_in else ''
        out.append(
            '<note>'
            + ('' if first else '<chord/>')
            + _pitch(v.names[n[0]])
            + f'<duration>{long}</duration>{ties}{place}{kind}{stem}<staff>{staff}</staff>'
            + (beams if first else '')
            + (f'<notations>{marks}</notations>' if marks else '')
            + '</note>'
        )
    return out


# ---- reading a score back
def _elements(text):
    """Each <note> of a score in order: (index, measure number, staff, voice, pitch or None, absolute onset, duration,
    grace, its tie types, its tied types), times in quarters and absolute (backups and forwards counted; a measure
    ends where its furthest voice does)."""
    root, out = ET.fromstring(text), []
    for part in root.iter('part'):
        divisions, start = 1, Fraction(0)
        for m in part.iter('measure'):
            t = reach = start
            last = Fraction(0)
            for el in m:
                if el.tag == 'attributes' and el.find('divisions') is not None:
                    divisions = int(el.find('divisions').text)
                elif el.tag == 'backup':
                    t -= Fraction(int(el.find('duration').text), divisions)
                elif el.tag == 'forward':
                    t += Fraction(int(el.find('duration').text), divisions)
                elif el.tag == 'note':
                    dur = (
                        Fraction(int(el.find('duration').text), divisions)
                        if el.find('duration') is not None
                        else Fraction(0)
                    )
                    chord = el.find('chord') is not None
                    on = t - last if chord else t
                    pt = el.find('pitch')
                    pitch = (
                        None
                        if pt is None
                        else (pt.findtext('step'), int(pt.findtext('alter') or 0), int(pt.findtext('octave')))
                    )
                    out.append(
                        (
                            len(out),
                            m.get('number'),
                            el.findtext('staff') or '1',
                            el.findtext('voice') or '1',
                            pitch,
                            on,
                            dur,
                            el.find('grace') is not None,
                            frozenset(x.get('type') for x in el.findall('tie')),
                            frozenset(x.get('type') for x in el.findall('notations/tied')),
                        )
                    )
                    if not chord:
                        last = dur
                        t += dur
                reach = max(reach, t)
            start = reach
    return out


def tie_faults(text):
    """Every tie of a score that does not meet its other end: a start must find, at its own onset plus its duration, a
    note of the same pitch, staff and voice that stops a tie, and a stop must find one ending where it starts that
    starts a tie; chord members and middle links alike, for `<tie>` and for `<notations><tied>` each. [{'element',
    'measure', 'what'}]"""
    els = [e for e in _elements(text) if e[4] is not None and not e[7]]
    faults = []
    for which, k in (('tie', 8), ('tied', 9)):
        stops, starts = set(), set()  # (staff, voice, pitch, where the tie meets)
        for e in els:
            if 'stop' in e[k]:
                stops.add((e[2], e[3], e[4], e[5]))
            if 'start' in e[k]:
                starts.add((e[2], e[3], e[4], e[5] + e[6]))
        for e in els:
            if 'start' in e[k] and (e[2], e[3], e[4], e[5] + e[6]) not in stops:
                faults.append(
                    {
                        'element': e[0],
                        'measure': e[1],
                        'what': f'{which} start without its stop (staff {e[2]}, voice {e[3]})',
                    }
                )
            if 'stop' in e[k] and (e[2], e[3], e[4], e[5]) not in starts:
                faults.append(
                    {
                        'element': e[0],
                        'measure': e[1],
                        'what': f'{which} stop without its start (staff {e[2]}, voice {e[3]})',
                    }
                )
    return faults
