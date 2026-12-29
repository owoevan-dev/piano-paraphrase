"""A song's idea: four to six notes of its own tune, or its commonest rhythm, which come back wherever the tune leaves
room.

An idea is `{"kind", "from", "to", "notes": [[place, length, key]...]}`, the places in beats from its first note, or for
a rhythm `{"kind": "rhythm", "at": [1, 2.5, 3, 4], "meter": "4/4"}`, the beats of a unit it strikes. A unit is the
fewest whole bars that hold three quarters: a bar of 4/4, 3/4 or 6/8, two of 2/4."""

import collections
import copy
import math
from dataclasses import dataclass, replace

from . import growing, left
from .check import needed
from .chords import name as spelled
from .chords import pitch, scale_over
from .growing import clock, stride
from .left import MARGIN
from .song import EPS

RETURNING, FIRST, RHYTHM = KINDS = ('returning', 'first', 'rhythm')
MOST = 6  # notes of an idea
PLAIN = 7  # strokes of a rhythm from which it is only a stream
# the ways it goes in a gap: as it is, turned over, from its second note, run together; and the lines a rhythm goes on
WAYS = ('plain', 'turned', 'second', 'run', 'up', 'down', 'arch', 'dip', 'wide up', 'wide down')


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def noted_wrong(notes, least, most):
    """Whether notes written into a plan are not so many [beats from the first, length, key], one after another."""
    if not isinstance(notes, list) or not least <= len(notes) <= most:
        return True
    for n in notes:
        if not (isinstance(n, list) and len(n) == 3 and _number(n[0]) and _number(n[1]) and n[0] >= 0 < n[1]):
            return True
        try:
            pitch(n[2])
        except ValueError:
            return True
    return [n[0] for n in notes] != sorted(n[0] for n in notes)


def problems(x, song=None):
    """What is wrong with an idea in a plan, as sentences; one that names a place of the song is read there."""
    if not isinstance(x, dict) or not isinstance(x.get('kind'), str) or x['kind'] not in KINDS:
        return [f'an idea is an object whose kind is one of {", ".join(KINDS)} (not {x!r})']
    bad = [
        f'an idea has no field {k!r}'
        for k in sorted(set(x) - {'kind', 'from', 'to', 'notes', 'at', 'meter', 'by', 'why', 'comment'})
    ]
    if x['kind'] == RHYTHM:
        at = x.get('at')
        if not (
            isinstance(at, list) and len(at) >= 2 and all(_number(a) and a >= 1 for a in at) and at == sorted(set(at))
        ):
            bad.append(f'a rhythm says where it strikes, in beats from 1, such as [1, 2.5, 3, 4] (not {at!r})')
        if not isinstance(x.get('meter'), str):
            bad.append(f'a rhythm says the meter it is of, such as "4/4" (not {x.get("meter")!r})')
        return bad
    if 'notes' not in x:
        if not all(isinstance(x.get(k), list) and len(x[k]) == 2 and all(map(_number, x[k])) for k in ('from', 'to')):
            bad.append('an idea has its notes, or "from" and "to", each [bar, beat] of the song, to read them there')
        elif song is not None:
            here = [x[k][0] == int(x[k][0]) and 1 <= x[k][0] <= len(song.bars) for k in ('from', 'to')]
            n = len(sung(song, x)) if all(here) else 0
            if not 2 <= n <= 8:
                bad.append(f'an idea is two to eight notes, and the tune has {n} from {x["from"]} to {x["to"]}')
        return bad
    if noted_wrong(x['notes'], 2, 8) or len({n[0] for n in x['notes']}) < len(x['notes']):
        bad.append(
            f'the notes of an idea are two to eight [beats from its first note, length, key], such as [0, 0.5, "C#5"] (not {x["notes"]!r})'
        )
    return bad


def how_problems(how, at):
    """What is wrong with the ways a row's fill names for its places, as sentences."""
    if not isinstance(how, list) or not isinstance(at, list) or len(how) > len(at):
        return [f'fill.how is a list, one for each place of fill.at (not {how!r})']
    bad = []
    for x in how:
        if x is None:
            continue
        ok = isinstance(x, dict) and set(x) - {'even'} == {'as', 'from', 'step'} and x['as'] in WAYS
        ok = ok and _number(x['step']) and x.get('even', True) is True
        try:
            pitch(x['from'] if ok and x['step'] > 0 else None)
        except ValueError:
            bad.append(
                f'a place of fill.how is {{"as": one of {", ".join(WAYS)}, "from": a key, "step": beats}} (not {x!r})'
            )
    return bad


def sung(song, x):
    """The tune's notes between the two places an idea names."""
    a, b = (song._where(int(bar), beat - 1) for bar, beat in (x['from'], x['to']))
    return [n for n in song.tune if a - 0.01 <= n.on < b - 0.01]


def unit(bars, k):
    """How many bars from the k-th on make a unit."""
    n, long = 0, 0.0
    while long < 3 - EPS and k + n < len(bars):
        long += bars[k + n].length
        n += 1
    return n


def tail(bars, n):
    """The last n units of some bars, over and over where there are fewer."""
    back, out, k = bars[::-1], [], 0
    for _ in range(n):
        k = 0 if k >= len(back) else k
        step = unit(back, k)
        out, k = back[k : k + step][::-1] + out, k + step
    return out


def units(song, ps):
    """The tune's units as [(their bars, the places of its strokes in them)], once through the song, each phrase's from
    its first bar on; none where the meter changes inside one."""
    out = []
    for p in ps:
        if p.group[0]:
            continue
        k = p.first - 1
        while k < p.last:
            n = unit(song.bars, k)
            bars = song.bars[k : min(k + n, p.last)]
            k += n
            if len(bars) < n or len({(b.num, b.den) for b in bars}) > 1:
                continue
            a, b = bars[0].start, bars[-1].end
            out.append((bars, [m.on - a for m in p.notes if a - 0.01 <= m.on < b - 0.01]))
    return out


def place(song, t, end=False):
    """A beat of the song as [bar, beat]; as an end, in the bar it closes."""
    bar = song.bar_at(t - (0.01 if end else 0))
    return [bar.n, round(t - bar.start + 1, 4)]


def three(notes):
    """Whether notes are of three pitches or more, whatever their octave."""
    return len({n.pitch % 12 for n in notes}) >= 3


def taken(notes, least, room=math.inf):
    """The first notes of a tune that make an idea: `least` of them, or as many more, to six, as it takes to hear three
    pitches, all of them struck within `room` beats; None where they do not."""
    for k in range(min(least, len(notes)), min(MOST, len(notes)) + 1):
        if notes[k - 1].on - notes[0].on <= room + EPS and three(notes[:k]):
            return notes[:k]
    return None


def noted(song, kind, notes, key, why):
    """An idea of these notes as a plan holds it, each no longer than to the next."""
    from .rules import spell

    first = notes[0].on
    ends = [min(n.end, m.on) if m.on > n.on + EPS else n.end for n, m in zip(notes, notes[1:])] + [notes[-1].end]
    return {
        'kind': kind,
        'from': place(song, first),
        'to': place(song, ends[-1], True),
        'notes': [
            [round(n.on - first, 4), round(e - n.on, 4), f'{spell(n.pitch, key)}{n.pitch // 12 - 1}']
            for n, e in zip(notes, ends)
        ],
        'why': why,
    }


def returning(song, ps):
    """The head of the phrase the song comes back to most at its strongest, of those it plays twice or more; None where
    it has none, or one of fewer than three pitches."""
    from .rules import call_of

    count = collections.Counter(p.theme for p in ps if p.theme is not None and not p.part)
    mine = [p for p in ps if count[p.theme] > 1 and not p.part]
    weight = collections.Counter()
    for p in mine:
        weight[p.theme] += p.sec * p.energy**2
    if not weight:
        return None
    best = weight.most_common(1)[0][0]
    p = next(p for p in mine if p.theme == best)
    call = call_of(song, mine)  # to its first breath, at most a bar
    head = []
    if call:
        a, b = (song.bars[bar - 1].start + beat - 1 for bar, beat in (call['from'], call['to']))
        head = [n for n in p.notes if a - 0.01 <= n.on < b][:4]
    notes = head if three(head) else taken(p.notes, 4)
    if not notes:
        return None
    return noted(song, RETURNING, notes, p.key, f'the phrase it comes back to most, {count[best]} times')


def first(song, ps):
    """The tune's first notes, as many as make three pitches; where it begins on fewer, its first place that has them,
    else its first notes as they are."""
    p = next((p for p in ps if p.notes and not p.part), None) or next(p for p in ps if p.notes)
    tune = [n for q in ps if q.group[0] == p.group[0] for n in q.notes]
    k = p.first - 1
    room = max(4.0, sum(b.length for b in song.bars[k : k + unit(song.bars, k)]))
    got = taken(tune, 4, room)
    if got:
        return noted(song, FIRST, got, p.key, 'the first notes of its tune')
    for k in range(1, len(tune)):
        got = taken(tune[k:], 4, room)
        if got:
            return noted(song, FIRST, got, p.key, 'the first place where its tune moves over three pitches')
    return noted(song, FIRST, tune[:4], p.key, 'the first notes of its tune, which moves over fewer than three pitches')


def rhythm(song, ps):
    """The tune's commonest unit of three strokes or more, as (the idea, the share of such units it fills, whether it is
    plain: all of it on the pulses, or a stream); None where no unit has three."""
    count, seen = collections.Counter(), {}
    for bars, ons in units(song, ps):
        if len(ons) >= 3:
            key = (bars[0].num, bars[0].den, len(bars), tuple(round(x, 2) for x in ons))
            count[key] += 1
            seen.setdefault(key, (bars, ons))
    if not count:
        return None
    key, n = count.most_common(1)[0]
    bars, ons = seen[key]
    share = n / sum(count.values())
    beats = [b.start - bars[0].start + o for b in bars for o, _ in b.pulses]
    plain = len(ons) >= PLAIN or all(any(abs(x - y) < 0.01 for y in beats) for x in ons)
    got = {
        'kind': RHYTHM,
        'at': [round(x + 1, 4) for x in ons],
        'meter': f'{bars[0].num}/{bars[0].den}',
        'from': place(song, bars[0].start),
        'to': place(song, bars[-1].end, True),
        'why': f'its commonest rhythm, {share:.0%} of its bars'
        if len(bars) == 1
        else f'its commonest rhythm, {share:.0%} of its pairs of bars',
    }
    return got, share, plain


def of_song(song, ps):
    """The ideas a song can give, its own first, each as a plan holds it."""
    beat, back, head = rhythm(song, ps), returning(song, ps), first(song, ps)
    got = {RETURNING: back, FIRST: head, RHYTHM: beat and beat[0]}
    if beat and beat[1] >= 0.4 and not beat[2]:
        own = RHYTHM
    else:
        own = RETURNING if back and three_of(back) else FIRST
    return {k: got[k] for k in (own, *KINDS) if got[k]}


def three_of(x):
    """Whether the first four notes of an idea are of three pitches."""
    return len({pitch(k) % 12 for _, _, k in x['notes'][:4]}) >= 3


def falls(x):
    """Whether an idea of notes goes down at its second one: the hand that opens its chords from the top then."""
    keys = [pitch(k) for _, _, k in x['notes']]
    return len(keys) > 1 and keys[1] < keys[0]


def strokes(x, bars):
    """A rhythm of one bar as the groups of that bar, in eighths, from its beginning on; None where it is longer, of
    another meter, or not on the eighths."""
    if not bars or x.get('meter') != f'{bars[0].num}/{bars[0].den}':
        return None
    ons = [2 * (a - 1) for a in x['at']]
    long = 2 * bars[0].length
    if any(abs(a - round(a)) > 0.02 for a in ons) or ons[-1] >= long - EPS:
        return None
    marks = sorted({0, *(round(a) for a in ons)}) + [round(long)]
    return [b - a for a, b in zip(marks, marks[1:])]


# ---- the idea at the keyboard
PACES = (1.0, 2 / 3, 0.5, 1 / 3, 0.25)  # as in the tune, and how much quicker it may come back
QUICKEST = 0.13  # seconds from one of its notes to the next, at least
OFF, SOFT = -8, -5  # how far under the tune it answers, and how much softer still where the music is not loud
RUNS = 0.62  # how strong a row is whose way into the arrival, or out of it, is a run
BOTH = ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale')  # settings of the tune that take both hands
KEPT = ('idea', 'answer')  # fillings laid once the left hand is there


def contour(keys):
    """Each key in steps of a scale from the first one; a half step is a step, never the same key again."""
    out = [0]
    for a, b in zip(keys, keys[1:]):
        k = round((b - keys[0]) * 7 / 12)
        out.append(k + (b > a) - (b < a) if k == out[-1] and a != b else k)
    return out


class Idea:
    """An idea ready to be laid: where its strokes fall, in beats after its first (a rhythm's in its unit), its keys, how
    long the last one is, and the lines it can take, each as steps of a scale from where it begins."""

    def __init__(self, x):
        self.beaten = x['kind'] == RHYTHM
        if self.beaten:
            self.at, self.keys, self.last = [round(a - 1, 4) for a in x['at']], [], 0.5
            up = list(range(len(self.at)))
            arch = [min(k, up[-1] - k) for k in up]
            ways = {'up': (up, 1), 'down': (up, -1), 'arch': (arch, 1), 'dip': (arch, -1)}
            ways |= {'wide up': (up, 2), 'wide down': (up, -2)}
            self.lines = {name: [n * k for k in ks] for name, (ks, n) in ways.items()}
        else:
            self.at, self.last = [n[0] for n in x['notes']], x['notes'][-1][1]
            self.keys = [pitch(n[2]) for n in x['notes']]
            own = contour(self.keys)
            self.lines = {'plain': own, 'turned': [-k for k in own], 'second': [k - own[1] for k in (*own[1:], own[0])]}
        self.small = min(b - a for a, b in zip(self.at, self.at[1:]))
        self.thirds = any(abs(4 * t - round(4 * t)) > 0.04 for t in self.at)
        self.even = max(b - a for a, b in zip(self.at, self.at[1:])) < self.small + EPS

    def evenly(self, step):
        """The same notes, one every `step` beats."""
        out = copy.copy(self)
        out.at, out.small, out.thirds, out.even = [step * k for k in range(len(self.at))], step, False, True
        return out


def whole(song, x):
    """An idea with its notes: one that names only a place of the song has them read from the tune there."""
    if x['kind'] == RHYTHM or 'notes' in x:
        return x
    notes = sung(song, x)
    return {**noted(song, x['kind'], notes, song.section_at(notes[0].on).key, x.get('why')), **x}


def of_row(en, row):
    """The idea a row plays, its own or the plan's; None where neither names one."""
    x = row.spec.get('idea') or (en.f.plan.get('design') or {}).get('idea')
    return Idea(whole(en.f.song, x)) if x else None


class Steps:
    """The keys an added line may take in a row. Its steps are counted on the whole scale over each chord; one the song
    never sounds, or a semitone from a tone of the chord, gives way to the nearest key that fits."""

    def __init__(self, en, row):
        self.en, self.row, self.known = en, row, {}

    def over(self, t):
        """(The chord at a beat, its scale over the keyboard, the pitch classes that fit there)."""
        c = self.en.f.chord_at(min(max(t, self.row.start), self.row.end - 0.01))
        if id(c) not in self.known:
            steps, mine = scale_over(c, self.row.key), scale_over(c, self.row.key, self.row.scale)
            fit = c.all | {p for p in mine if not {(p + 1) % 12, (p - 1) % 12} & c.all}
            self.known[id(c)] = c, [q for q in range(21, 109) if q % 12 in steps], fit
        return self.known[id(c)]

    def step(self, s, k, t):
        """The key k steps from s at a beat; None beyond the keyboard."""
        c, steps, fit = self.over(t)
        i = min(range(len(steps)), key=lambda j: abs(steps[j] - s)) + k
        if not 0 <= i < len(steps):
            return None
        q = steps[i]
        if q % 12 in fit:
            return q
        return min((z for z in steps if z % 12 in fit), key=lambda z: (abs(z - q), z % 12 not in c.all), default=None)


# ---- where a row has room for it
@dataclass
class Room:
    """Where the tune leaves the idea room in a row."""

    a: float  # the tune's last stroke before it, or where the row begins or a silence ends
    b: float  # the tune's next stroke, the row's end, or where a join takes the left hand
    note: object  # the tune's note before it, if there is one in the row
    first: float  # where the hand is free
    on: float  # where the idea begins
    pace: float
    even: bool  # in even eighths, not in its own rhythm
    joined: bool  # the tune's own note is a rhythm's first stroke
    ends: bool  # the tune does not go on within two beats of the row's end
    word: bool  # nor ever again


@dataclass
class Place:
    """One place a row names for its idea, or for another part's answer."""

    k: int  # which of the row's places
    name: str
    own: Idea = None
    room: Room = None
    told: Room = None  # the same, begun as the plan's `how` says
    how: dict = None
    whole: Room = None  # the room as the tune leaves it, whether the idea fits or not


def eighth(en, t, up):
    """The eighth of its bar at a beat, or the next one up or down."""
    bar = en.f.bar_at(t)
    x = 2 * (t - bar.start)
    return bar.start + (math.ceil(x - 1e-6) if up else math.floor(x + 1e-6)) / 2


def least(en):
    """The seconds the hand takes from one note of a line to the next, at least."""
    return max(QUICKEST, en.limits[1] * MARGIN / 1000, 1 / en.limits[0])


def middle_pace(en):
    """The tune's middle step, in beats."""
    if en.tune_pace is None:
        ons = [n.on for n in en.f.song.tune]
        steps = sorted(b - a for a, b in zip(ons, ons[1:]) if 0 < b - a < 4)
        en.tune_pace = steps[len(steps) // 2] if steps else 1.0
    return en.tune_pace


def lies(en, at, thirds):
    """Whether strokes lie where the song has places: on its sixteenths, on thirds of a beat where the idea itself does,
    beside swung eighths on these and the triplet that leans with them; and far enough apart for the hand."""
    for t in at:
        bar = en.f.bar_at(t)
        swing = None if bar.straight else en.f.swing
        if swing is not None and swing.unit > 0.25:
            places = (0, 0.25, 0.5, 1) if swing.leans else (0, 0.5, 1)
        else:
            places = (0, 0.25, 0.5, 0.75, 1, *((1 / 3, 2 / 3, 1 / 6, 5 / 6) if thirds else ()))
        if not any(abs((t - bar.start) % 1 - y) < 0.01 for y in places):
            return False
    return all(clock(en, b) - clock(en, a) >= least(en) - 1e-6 for a, b in zip(at, at[1:]))


def free(en, row, a, b, note):
    """The first eighth the right hand has for it: half a beat after the tune's note; once half of the note is over where
    the pedal goes with every pulse, all of it where there is none; else half a beat after the pedal has changed under
    it, with a chord or a bar, and caught it again."""
    t = a + 0.5
    if note is not None:
        held = min(note.end, b) - note.on
        if row.pedal in ('pulse', 'strokes', 'dry'):
            t = max(t, note.on + (0.5 if row.pedal == 'pulse' else 1) * held)
        else:
            late = note.on + 0.75 * held
            new = [c.start for c in en.f.chords] + [x.start for x in en.f.bars if row.pedal == 'held']
            t = max([t, *(x + 0.5 for x in new if note.on + EPS < x < late - EPS)])
    return eighth(en, t, True)


def starts(en, own, at, long, pace):
    """Where the idea may begin in a room, the best first, as [(beat, whether the tune's own note is its first stroke)]:
    as late as it fits, at once where the tune ends; a rhythm in its own place of the bar, on the tune's long note where
    that stands there."""
    if not own.beaten:
        if at.first + long > at.b + EPS:
            return []
        if at.ends:
            return [(at.first, False)]
        last = max(at.first, eighth(en, at.b - long, False))
        return [(last - 0.5 * k, False) for k in range(int(2 * (last - at.first) + 1 + EPS))]
    if (
        at.note is not None
        and abs(at.note.on - at.a) < EPS
        and own.at[0] < EPS
        and len(own.at) > 2
        and en.weight(at.a) >= 2
        and at.a + own.at[1] * pace >= at.first - EPS
        and at.a + long <= at.b + EPS
    ):
        return [(at.a, True)]
    beats = [bar.start + o for bar in en.f.bars for o, _ in bar.pulses]
    beats = [t for t in beats if at.first - EPS <= t <= at.b - long + EPS]
    return [(t, False) for t in sorted(beats, key=lambda t: (en.weight(t) < 2, -t))]


def fitted(en, own, at):
    """A room with the first pace and place at which the idea fits, no slower than the tune goes in the middle; notes too
    quick for it, or off the song's places at every pace, come in even eighths. None where nothing fits."""
    ways = [(own, pace, False) for pace in PACES]
    ways += [(own.evenly(0.5), 1.0, True)] if own.keys and not (own.even and own.small > 0.5 - EPS) else []
    for x, pace, even in ways:
        small = x.small * pace
        if small > middle_pace(en) + EPS:
            continue
        for on, joined in starts(en, x, at, x.at[-1] * pace + max(0.25, small), pace):
            places = [on + t * pace for t in x.at][joined:]
            if lies(en, places, x.thirds) and not any(en._taken('R', t) for t in places):
                return replace(at, on=on, pace=pace, even=even, joined=joined)
    return None


def rooms(en, row, own=None):
    """Where a row has room for the idea, the longest first and of two alike the later: a beat and a half or more from one
    stroke of the tune to the next, or to the row's end; none where the row's tune rests or takes both hands. Without an
    idea, all the room the tune leaves."""
    if row.piece or row.tune.get('set') in ('none', *BOTH):
        return []
    top = {}
    for n in en.notes:
        if row.start - EPS <= n.on < row.end - EPS:
            t = round(n.on, 4)
            top[t] = max(top.get(t, n), n, key=lambda x: x.pitch)
    tune = [top[t] for t in sorted(top)]
    if not tune:
        return []
    after = next((n.on for n in en.notes if n.on >= row.end - EPS), None)
    ends = after is None or after - row.end >= 2 - EPS
    stop = row.end - row.join.get('beats', 0) if row.join.get('kind') in ('stop', 'push') else row.end
    out = []
    for a, b, note in (
        (row.start, tune[0].on, None),
        *zip([n.on for n in tune], [n.on for n in tune[1:]] + [row.end], tune),
    ):
        if b - a < 1.5 - EPS:
            continue
        for x, y in en._open(a, min(b, stop)):
            if y - x < 1 - EPS:
                continue
            last = ends and y > row.end - EPS
            at = Room(x, y, note, free(en, row, x, y, note), x, 1.0, False, False, last, last and after is None)
            out += filter(None, [fitted(en, own, at) if own else at])
    return sorted(out, key=lambda r: (-round(r.b - r.a, 4), -r.a))


def line_of(en, row, part, a, b):
    """What a part strikes from one beat to another, as [(beat, note)], where that is a line of its own: three strokes or
    more, one key each and none quicker than a sixteenth, on two keys or more; else nothing."""
    from .borrow import _attacks

    got = _attacks(en, row, part, a, b)
    apart = min((y - x for (x, _), (y, _) in zip(got, got[1:])), default=0)
    if len(got) < 3 or apart < 0.23 or any(len(ns) > 1 for _, ns in got) or len({ns[0].pitch for _, ns in got}) < 2:
        return []
    return [(t, ns[0]) for t, ns in got]


def answering(en, row, at):
    """The part of the band that answers the tune in a room: a line of its own there that the hand has time for, at least
    twice as dense as the part plays beside the tune in the rest of the row; the one with the most keys. None where no
    part does, and never the song's bass, its drums or a part the row's tune is read from."""
    from .borrow import _attacks

    waits = rooms(en, row)
    tune = {n.part for n in en.notes if row.start - EPS <= n.on < row.end - EPS} | {n.part for n in en.f.bass}
    beside, found = max(1.0, row.end - row.start - sum(r.b - r.a for r in waits)), []
    for t in en.f.song.project['tracks']:
        mine = [] if t.get('drums') or t['id'] in tune else line_of(en, row, t['id'], at.a, at.b)
        if not mine or any(clock(en, y) - clock(en, x) < least(en) for (x, _), (y, _) in zip(mine, mine[1:])):
            continue
        every = [x for x, _ in _attacks(en, row, t['id'], row.start, row.end)]
        there = sum(not any(r.a - EPS <= x < r.b - EPS for r in waits) for x in every)
        if len(mine) / (at.b - at.a) >= 2 * there / beside:
            found.append((len({n.pitch for _, n in mine}), len(mine), t['id']))
    return max(found, key=lambda x: x[:2])[2] if found else None


# ---- which keys it takes there
def rubs(tune, t, q, same=True):
    """Whether a key struck at a beat lies a semitone from the tune's own key there, in any octave, or is that key."""
    return any(x < t + 0.3 and t < x + d and (same and p == q or abs(p - q) % 12 in (1, 11)) for x, d, p in tune)


def strokes_of(en, row):
    """What the left hand strikes in a row, as [(on, end, its events)]."""
    by = collections.defaultdict(list)
    for e in en.ev:
        if e['hand'] == 'L' and row.start - EPS <= e['on'] < row.end - EPS:
            by[e['group']].append(e)
    return [(es[0]['on'], max(e['on'] + e['dur'] for e in es), es) for es in by.values()]


def crossed(low, t, q):
    """The left hand's strokes that a right-hand key at a beat would have to reach past."""
    return [es for on, end, es in low if on < t + 0.3 and t < end - EPS and max(e['pitch'] for e in es) >= q - 2]


def down(low, t, end):
    """The keys the left hand has down, or strikes, from one beat to another."""
    return {e['pitch'] for on, off, es in low if on < end - EPS and t < off - EPS for e in es}


def beside(en, row, at):
    """The tune around a room: (its key before it, or where it begins; its next key, within two beats of the row's end;
    what of it sounds in the room, as [(on, beats, key)])."""

    def key(n):
        return n.pitch + en.shift[n.row]

    after = next((n for n in en.notes if n.on >= at.b - EPS), None)
    last = key(at.note) if at.note is not None else key(after) if after is not None else 72
    aim = key(after) if after is not None and after.on < row.end + 2 - EPS else None
    return last, aim, [(n.on, n.dur, key(n)) for n in en.notes if n.on < at.b and n.end > at.a]


def answered(en, row, own, at, steps, heard, how=None):
    """The idea in its room, once: ([(beat, beats, key, louder by)], how, its first three pitch classes), the cheapest way
    there is of those not `heard` yet; None where there is none. Near the tune's last note and towards its next one,
    on tones of the chord where a pulse falls and at the end, neither across the left hand nor a semitone from the
    tune. `how`: the way a plan names, taken as it is while it can be played."""
    own = own.evenly(0.5) if at.even else own
    last, aim, tune = beside(en, row, at)
    low, places, small = strokes_of(en, row), [at.on + x * at.pace for x in own.at], own.small * at.pace
    ends = [*places[1:], min(at.b, places[-1] + max(1.0, small))]
    best = None
    for kind, line in own.lines.items():
        if how is not None and how['as'] != kind:
            continue
        near = [last] if at.joined else range(max(last - 12, 57), min(last + 12, 94) + 1)
        for s in near if how is None or at.joined else [pitch(how['from'])]:
            keys = [steps.step(s, k, t) for k, t in zip(line, places)]
            if None in keys or not at.joined and keys[0] != s:
                continue
            if any(x == y and i != j for x, y, i, j in zip(keys, keys[1:], line, line[1:])):
                continue
            said = tuple(q % 12 for q in keys[:3])
            if said in heard or any(q in down(low, t, e) for t, e, q in zip(places, ends, keys)):
                continue
            chords = [steps.over(t)[0] for t in places]
            cost = 0.8 * (kind in ('turned', 'second')) + 0.3 * max(0, abs(s - last) - 5) + 0.6 * (s == last)
            cost += 0.15 * max(0, max(keys) - last - 4) + 1.5 * (keys[-1] % 12 not in chords[-1].pcs)
            cost += 0.5 * sum(en.weight(t) >= 1 and q % 12 not in c.all for t, q, c in zip(places, keys, chords))
            if at.ends:  # nothing after it: rather its own notes
                cost += 0.7 * sum(q % 12 != p % 12 for q, p in zip(keys, own.keys))
            if aim is not None:
                cost += 0.15 * max(0, abs(keys[-1] - aim) - 4)
            mine = {q % 12 for q in keys}
            for t, q in list(zip(places, keys))[at.joined :]:
                over = crossed(low, t, q)
                cost += 3 * any(not at.word or {e['pitch'] % 12 for e in es} - mine for es in over)
                cost += 4 * rubs(tune, t, q)
            if best is None or cost < best[0]:
                best = cost, kind, keys, said
    if best is None:
        return None
    _, kind, keys, said = best
    n = len(keys)
    notes = [
        (t, e - t, q, SOFT if row.energy < 0.8 and i < n - 2 else 0)
        for i, (t, e, q) in enumerate(zip(places, ends, keys))
    ]
    how = {'as': kind, 'from': spelled(keys[0]), 'step': round(small, 4), **({'even': True} if at.even else {})}
    return notes[at.joined :], how, said


def run_in(en, row, own, at, steps, up, heard, how=None):
    """A run made of the idea's first three notes (both, where it has two), over and over and every time some steps on:
    up over the tune into the arrival, or down out of it from above, to its top or its foot. As `answered` gives it;
    None where the hand has no room for five notes."""
    step = 0.25 if growing.fine(en, row) else 0.5
    bar = en.f.bar_at(at.b - 0.01).start
    end = bar + math.ceil((at.b - bar) / step - 0.01) * step  # (an ornament of the tune comes a little before its beat)
    if clock(en, at.b) - clock(en, end - step) < least(en) - 1e-6:
        return None
    line, found, low = own.lines['plain'][:3], [], strokes_of(en, row)
    last, _, tune = beside(en, row, at)
    for n in range(int((end - at.first) / step + EPS), 4, -1):
        begin = end - step * n
        if how is not None and abs(begin - at.on) > 0.02:
            continue
        s = max([last - 9, *(q + 1 for q in down(low, begin, begin + step))]) if up else min(last + 12, 98)
        near = [pitch(how['from'])] if how is not None else range(s, s + 12) if up else range(s, s - 12, -1)
        s = next((z for z in near if steps.step(z, 0, begin) == z), None)
        if s is None:
            continue
        move, notes = (1 if up else -1) * (2 if n >= 12 else 3), []
        for j in range(n):
            t = begin + step * j
            q = steps.step(s, line[j % len(line)] + move * (j // len(line)), t)
            if q is None or q > 100 or q < last - 14 or q in down(low, t, t + step):
                break
            if rubs(tune, t, q, False):
                c = steps.over(t)[0]
                near = [z for z in range(q - 4, q + 5) if z % 12 in c.pcs and not rubs(tune, t, z, False)]
                q = min(near, key=lambda z: abs(z - q), default=None)
            if q is not None:
                notes.append((t, min(step, at.b - t), q, 0))
        if len(notes) < 5 or notes[0][0] > begin + EPS or notes[0][2] != s:
            continue
        keys = [q for _, _, q, _ in notes]
        said = tuple(q % 12 for q in keys[:3])
        if said not in heard:
            found.append((keys[-1] != (max(keys) if up else min(keys)), notes, said))
    if not found:
        return None
    _, notes, said = min(found, key=lambda x: x[0])
    return notes, {'as': 'run', 'from': spelled(notes[0][2]), 'step': step}, said


# ---- playing it where a row names it
def asked(row, field, key):
    """What a plan's row says there, a name or an object."""
    x = row.spec.get(field)
    return x if isinstance(x, str) else (x or {}).get(key)


def way_in(row):
    """Whether a row strong enough goes up into the arrival (True), or down from it (False); None for any other."""
    if row.energy < RUNS:
        return None
    if asked(row, 'join', 'kind') in ('stop', 'push', 'hush'):
        return True
    return False if row.does == 'peak' else None


def as_told(en, own, at, t, how):
    """The room begun where a plan's `how` begins, at its own pace; None where its gap, its place or the hand has changed
    so that it no longer fits."""
    if how['as'] == 'run':
        return replace(at, on=t) if own.keys and t >= at.first - EPS else None
    if how['as'] not in own.lines:
        return None
    even = bool(how.get('even')) and bool(own.keys)
    own = own.evenly(0.5) if even else own
    pace = min(PACES, key=lambda x: abs(x * own.small - how['step']))
    pace = pace if abs(pace * own.small - how['step']) < 0.002 else how['step'] / own.small
    joined = own.beaten and at.note is not None and abs(t - at.a) < 0.02
    on = at.a if joined else t
    places = [on + x * pace for x in own.at][joined:]
    fits = places[0] >= at.first - EPS and on + own.at[-1] * pace + max(0.25, how['step']) <= at.b + 0.01
    if not fits or any(clock(en, b) - clock(en, a) < least(en) - 1e-6 for a, b in zip(places, places[1:])):
        return None
    return replace(at, on=on, pace=pace, even=even, joined=joined)


def reserve(en, row):
    """The places a row names for its idea, each with its room, which the right hand is kept out of from here on. (Where
    the tune rests or takes both hands `Engine.fill` says so.)"""
    kinds = [k for k in row.fill.get('kinds') or [] if k != 'none']
    mine = [k for k in dict.fromkeys(kinds) if k in KEPT]
    if not mine or row.tune.get('set') in ('none', *BOTH):
        return
    named = row.fill.get('at') or []
    if not named:  # nowhere named: nowhere played
        en.places[row.n] = [Place(None, name) for name in mine]
        return
    own = of_row(en, row)
    found, told = rooms(en, row), row.fill.get('how') or []
    en.places[row.n] = out = []
    for k, x in enumerate(named):
        name = kinds[k % len(kinds)]
        if name not in KEPT:
            continue
        t, p = en.f._place(row, x), Place(k, name, own)
        p.whole = next((r for r in found if r.a - EPS <= t < r.b - EPS), None)
        if p.whole is not None:
            found.remove(p.whole)
            p.room = fitted(en, own, p.whole) if own else None
        line = line_of(en, row, row.fill.get('part'), p.whole.a, p.whole.b) if p.whole and name == 'answer' else []
        if line:
            en.busy['R'].append((line[0][0], p.whole.b))
        elif p.room is not None:
            how = told[k] if k < len(told) else None
            if how:
                p.told, p.how = as_told(en, own, p.room, t, how), how
            at = p.told or p.room
            en.busy['R'].append((at.first if own.keys and way_in(row) is not None else at.on, at.b))
        out.append(p)


def laid_out(en, row, own, at, how, heard):
    """The idea in one room: a run into the arrival or out of it where the row is strong and the room two beats long,
    else its cheapest way."""
    steps, up = Steps(en, row), way_in(row)
    if own.keys and up is not None and (how is None or how['as'] == 'run') and at.b - at.first >= 2 - EPS:
        got = run_in(en, row, own, at, steps, up, heard, how)
        if got:
            return got
    return answered(en, row, own, at, steps, heard, how)


def hear(en):
    """What the places whose `how` a plan names will say, before any other is chosen; and the idea in its own notes, which
    are the song's last word, or what the bars beside the song are made of: no other place takes them."""
    en.heard, en.last_word = set(), None
    for row in en.f.rows:
        own = of_row(en, row) if row.piece in PIECES else None
        if own is not None and own.keys:
            en.last_word = tuple(q % 12 for q in own.keys[:3])
    for n, places in en.places.items():
        for p in places:
            got = laid_out(en, en.f.rows[n], p.own, p.told, p.how, set()) if p.told else None
            if got:
                en.heard.add(got[2])
            if p.room is not None and p.room.word and p.own.keys:
                en.last_word = tuple(q % 12 for q in p.own.keys[:3])


def play(en, row):
    """The idea in the places a row names for it, over the left hand that is there now; each with its outcome. Another part
    in those named for its answer; where it cannot be played the idea comes in its place."""
    if row.n not in en.places:
        return
    if en.heard is None:
        hear(en)
    for p in en.places[row.n]:
        out = {'run': None, 'row': row.n, 'asked': p.name, 'played': 'none', 'why': 'room'}
        en.fills.append(out)
        gave = None
        if p.name == 'answer' and p.whole is not None:
            gave = answer(en, row, p.whole, row.fill.get('part'), out)
            if gave is None:
                continue
            out['why'] = gave
        got, at = (laid_out(en, row, p.own, p.told, p.how, set()) if p.told else None), p.told
        if got is None and p.room is not None:
            kept = set() if p.room.word or en.last_word is None else {en.last_word}
            got, at = laid_out(en, row, p.own, p.room, None, en.heard | kept), p.room
            out['why'] = gave or 'heard'
        if got is not None and not _laid(en, row, at, got):
            got, out['why'] = None, gave or 'hand'
        if got is None:
            where = 'the plan names no place' if p.k is None else WHY[out['why']]
            en.missing.append(f'bars {row.first}-{row.last}: no {p.name}: {where}')
            continue
        notes, how, said = got
        en.heard.add(said)
        begin = notes[0][0] if how['as'] == 'run' else at.on
        if row.src is not None:
            first = en.f.song.bars[row.src - 1].start
            out.update(place=p.k, at=place(en.f.song, begin - row.start + first))
        out.update(run=len(en.runs), played='idea', laid=len(notes), bar=en.f.bar_at(notes[0][0]).n, how=how)
        if not gave:
            del out['why']


WHY = {
    'room': 'the tune leaves it no room there',
    'heard': 'every way it could go there was heard before',
    'hand': 'the hand cannot keep it there',
    'line': 'the part it names has no line of its own there',
}


def answer(en, row, at, part, out):
    """Another part's own notes where the tune waits, all in the one octave nearest to the tune where neither the left hand
    nor a key the right hand holds is in their way (a note on such a key goes, where three are left). Its outcome is
    written into `out`; what is returned is the reason it is not played, or None."""
    from .borrow import HIGH, _mark

    line, last, low = line_of(en, row, part, at.a, at.b), beside(en, row, at)[0], strokes_of(en, row)
    if not line:
        return 'line'
    ends = [min(t + n.dur, stop) for (t, n), stop in zip(line, [*(t for t, _ in line[1:]), at.b])]
    held = [(e['on'], e['on'] + e['dur'], e['pitch']) for e in en.ev if e['hand'] == 'R']
    ways = []
    for up in range(-36, 37, 12):
        notes = [
            (t, max(0.1, end - t), n.pitch + up, n)
            for (t, n), end in zip(line, ends)
            if not any(x < end - EPS and t < y - EPS and q == n.pitch + up for x, y, q in held)
        ]
        keys = [q for _, _, q, _ in notes]
        if (
            len(keys) >= 3
            and min(keys) >= 57
            and max(keys) <= HIGH
            and not any(crossed(low, t, q) for t, _, q, _ in notes)
        ):
            ways.append((4 * (len(line) - len(notes)) + abs(sum(keys) / len(keys) - last), up, notes))
    for _, _, notes in sorted(ways, key=lambda x: x[:2]):
        mark = len(en.ev)
        en.runs.append((notes[0][0], notes[-1][0] + notes[-1][1]))
        for t, d, q, n in notes:
            _mark(en.put('R', 'right', t, d, q, OFF, 'run', run=len(en.runs)), 'counter', part, [[n.id, t]])
        if not en._stripped(en.ev[mark:]):
            en.tag(mark, 'fill:answer')
            out.update(run=len(en.runs), played='answer', part=part, bar=en.f.bar_at(notes[0][0]).n)
            del out['why']
            return None
        del en.ev[mark:]
        en.runs.pop()
    return 'hand'


def _laid(en, row, at, got):
    """The idea's notes put down; False, and nothing of it, where the hand would keep too little of them. Under the song's
    last word the left hand gives way where the two would cross, but for a stroke with a tone the idea has not."""
    notes, _, _ = got
    mine, gone = {q % 12 for _, _, q, _ in notes}, set()
    if at.word:
        low = strokes_of(en, row)
        for t, _, q, _ in notes:
            for es in crossed(low, t, q):
                if not {e['pitch'] % 12 for e in es} - mine and not any(e['kind'] == 'bass1' for e in es):
                    gone |= {id(e) for e in es}
    before = list(en.ev)
    en.ev[:] = [e for e in en.ev if id(e) not in gone]
    mark = len(en.ev)
    en.runs.append((notes[0][0], notes[-1][0] + notes[-1][1]))
    for t, d, q, more in notes:
        en.put('R', 'right', t, d, q, OFF + more, 'run', run=len(en.runs))
    if en._stripped(en.ev[mark:]):
        en.ev[:] = before
        en.runs.pop()
        return False
    en.tag(mark, 'fill:idea')
    return True


# ---- the bars that are not the song's
def units_in(en, row):
    """A row's bars as units: [(from, to)], a shorter one at its end where the bars run out."""
    bars, out, k = en.f.bars[row.first - 1 : row.last], [], 0
    while k < len(bars):
        n = max(1, unit(bars, k))
        out.append((bars[k].start, bars[min(k + n, len(bars)) - 1].end))
        k += n
    return out


def cell(own, long, spare, most=8):
    """The idea's notes that begin inside a unit, the last of them `spare` beats before its end at the latest: [(beat,
    beats, key)]."""
    out = []
    for t, e, k in zip(own.at, [*own.at[1:], own.at[-1] + own.last], own.keys):
        t = min(t, long - spare) if t < long - EPS else long
        if t < long - EPS and len(out) < most and (not out or t > out[-1][0] + EPS):
            out.append((t, e - t, k))
    return out


def along(steps, notes, at, pace, lo, hi, near):
    """An idea's notes from a beat on between two keys, in its own keys where these fit, near where it began before:
    [(beat, beats, key)]."""
    line, best = contour([k for _, _, k in notes]), None
    for s in range(lo, hi + 1):
        if s % 12 not in steps.over(at)[2]:
            continue
        keys, cost = [], 0.0
        for i, (t, _, own) in enumerate(notes):
            q = steps.step(s, line[i], at + t * pace)
            if q is None or not lo - 3 <= q <= hi:
                break
            cost += 0.9 * (q % 12 != own % 12) + 3 * (i > 0 and q == keys[-1] and line[i] != line[i - 1])
            keys.append(q)
        if len(keys) < len(notes):
            continue
        cost += 1.5 * (keys[-1] % 12 not in steps.over(at + notes[-1][0] * pace)[0].pcs)
        cost += 0.7 * (keys[0] % 12 not in steps.over(at)[0].pcs)
        cost += 0.06 * abs(sum(keys) / len(keys) - lo - 9) + 0.05 * abs(keys[0] - near)
        if best is None or cost < best[0]:
            best = cost, keys
    if best is None:
        return []
    ends = [t for t, _, _ in notes[1:]] + [notes[-1][0] + notes[-1][1]]
    return [(at + t * pace, max(0.25, (e - t) * pace), q) for (t, _, _), e, q in zip(notes, ends, best[1])]


def naming(en, row, right, low):
    """The left hand of an added row, each chord named: a tone it needs that nothing sounds there rises out of its last
    low notes, softly."""
    for c in left.cells(en, row):
        mine = [x for x in low if c.a - EPS <= x[0] < c.b - EPS]
        above = [q for t, _, keys, _ in right if c.a - EPS <= t < c.b - EPS for q in keys]
        need = needed(c.chord.defining, c.chord.third, c.chord.tensions, en.level)
        need = need - {q % 12 for x in mine for q in x[2]} - {q % 12 for q in above}
        if not need or not mine:
            continue
        t, high, top = max(x[0] for x in mine), max(q for x in mine for q in x[2]), min(above, default=76) - 2
        for pc in sorted(need, key=lambda p, h=high: (p - h) % 12):
            q = next((q for q in (*range(max(high, 47) + 2, top), *range(47, min(high, top))) if q % 12 == pc), None)
            t = max(c.a, min(t + stride(en, t), c.b - 0.5))  # a chord may be shorter than that
            if q is not None:
                low.append((t, c.b - t, [q], SOFT))
                high = q
    return low


def struck(en, row, right, low):
    """Both hands of an added row, laid; no note rings into a harmony it does not belong to."""
    begins = {round(c.a, 4) for c in left.cells(en, row)}

    def ends(t, d, keys):
        for c in en.f.chords:
            if t + EPS < c.start < t + d - EPS and any(q % 12 not in c.all for q in keys):
                return c.start - t
        return d

    for t, d, keys, more in sorted(right, key=lambda x: x[0]):
        en.chord('R', 'right', t, ends(t, d, keys), sorted(keys), more, 'piece')
    for t, d, keys, more in sorted(naming(en, row, right, low), key=lambda x: x[0]):
        kind = 'bass1' if round(t, 4) in begins and min(keys) < 48 else 'mid'
        left.strike(en, kind, t, ends(t, d, keys), keys, OFF + more, open=True)


def opening(en, row):
    """The idea alone, high and soft, over one low note a chord; from the middle on the chords open under it; the last
    time it falls an octave, in half its time. A rhythm sounds on one key, then on two, then on the whole chord."""
    own, us, steps = of_row(en, row), units_in(en, row), Steps(en, row)
    near, right, low = 88, [], []
    for i, (a, b) in enumerate(us):
        last = i == len(us) - 1
        if own.beaten:
            for t in (a + x for x in own.at if a + x < b - EPS):
                keys = [q for q in range(67, 91) if q % 12 in steps.over(t)[0].pcs][2 : 3 + i][: 1 + min(i, 3)]
                right.append((t, 0.5 if last else 0.25, keys, 0 if t > a else 4))
            continue
        notes, spans, paces = cell(own, b - a, 0.5), [(a, b)], PACES[:1]
        if last:
            inside = [bar.start + o for bar in en.f.bars for o, _ in bar.pulses if a + EPS < bar.start + o < b - EPS]
            half = min(inside, key=lambda t: (round(abs(t - (a + b) / 2), 4), -t), default=(a + b) / 2)
            spans, paces = [(a, half), (half, b)], PACES[2:]
        for k, (x, y) in enumerate(spans):
            pace = next((f for f in paces if lies(en, [x + t * f for t, _, _ in notes], own.thirds)), 1.0)
            got = along(steps, notes, x, pace, 76 - 12 * k, (94 if last else 96) - 12 * k, near - 12 * k)
            near = got[0][2] if got and not last else near
            right += [(t, min(d, y - t), [q], 0) for t, d, q in got if t < y - EPS]
    half = us[len(us) // 2][0]
    for c in left.cells(en, row):
        s, g = growing.ladder(c.chord, 33, None, [], 66), stride(en, c.a)
        low.append((c.a, c.length, [s[0]], 0 if c.a < half - EPS else 4))
        if c.a >= half - EPS:
            low += [(c.a + g * k, c.length - g * k, [q], 0) for k, q in enumerate(s[1:4], 1) if c.length > g * k + 0.2]
    struck(en, row, right, low)


def passage(en, row):
    """The idea's first three notes run together, tumbling through three octaves in every group of the bar, or from one group
    to the next where these are short, and a step higher every unit, over low octaves and one line that rises between
    them; where the hand cannot, in eighths over single basses."""
    own, us, steps = of_row(en, row), units_in(en, row), Steps(en, row)
    keys = own.keys[:3] if own.keys else [88, 85, 81]  # a rhythm has no line of its own: down through the chord
    mark = len(en.ev)
    for step, wide, line in ((0.25, True, True), (0.5, False, True), (0.5, False, False)):
        if step == 0.25 and not growing.fine(en, row):
            continue
        right, low, near, under = [], [], 84, 52
        notes = [(step * k, step, q) for k, q in enumerate(keys)]
        for a, b in us:
            for bar in en.f.bars[row.first - 1 : row.last]:
                groups, t = row.left.get('groups') or (), bar.start
                if not a - EPS <= t < b - EPS:
                    continue
                for i, g in enumerate(groups if sum(groups) == round(2 * bar.length) else growing.own(bar)):
                    got = [
                        q
                        for k in range(3)
                        for _, _, q in along(steps, notes, t, 1.0, 74 - 12 * k, 98 - 12 * k, near - 12 * k)
                    ]
                    size = round(0.5 * g / step)
                    low8 = 0 if size > 3 else 3 * (i % 3)
                    right += [
                        (t + step * j, step, [got[(low8 + j) % len(got)]], 0 if j else 4) for j in range(size) if got
                    ]
                    t += step * size
            near += 2
        for c in left.cells(en, row):
            s = growing.ladder(c.chord, 36, None, [], 68)
            low.append((c.a, c.length, [s[0] - 12, s[0]] if wide else [s[0]], 8))
            said = {q % 12 for t, _, keys, _ in right if c.a - EPS <= t < c.b - EPS for q in keys} | {s[0] % 12}
            lack = needed(c.chord.defining, c.chord.third, c.chord.tensions, en.level) - said
            for o, _ in c.bar.pulses if line else ():
                t = c.bar.start + o + 0.5
                if c.a + EPS < t < c.b - EPS:
                    near = [q for q in (*range(under, 72), *range(52, under)) if q % 12 in lack]
                    near += [q for q in range(under, under + 8) if q % 12 in c.chord.pcs] + [under]
                    q = near[0]
                    lack.discard(q % 12)
                    low.append((t, 0.5, [q], 0))
                    under = q + 1 if q < 66 else 57
        struck(en, row, right, low)
        if not line or not en._stripped(en.ev[mark:]):
            break
        del en.ev[mark:]


def ending(en, row):
    """The idea over the last harmony, once a unit and farther away each time; the last time an octave lower and home, on
    the chord's third, fifth or root."""
    own, us, steps = of_row(en, row), units_in(en, row), Steps(en, row)
    near, high, right, low, was = 88, 90, [], [], None
    for i, (a, b) in enumerate(us):
        last, c = i == len(us) - 1, steps.over(a)[0]
        if own.beaten:
            high = max((q for q in range(60, high) if q % 12 in c.pcs), default=high)
            at = [t for t in own.at if a + t < b - EPS]
            at = at if not i else at[:1] if last else [*at[:1], *at[1:][-2:]]
            right += [(a + t, e - t, [high], 0) for t, e in zip(at, [*at[1:], b - a])]
            continue
        down = 12 * last
        got = along(steps, cell(own, b - a, 1.0, 4), a, 1.0, 76 - down, 96 - down, near - down)
        near = got[0][2] if got and not last else near
        if last and got:
            t, _, q = got[-1]
            c = steps.over(t)[0]
            home = [z for z in range(q - 4, q + 5) if z % 12 in c.third | {c.fifth, c.root}]
            got[-1] = (t, b - t, min(home, key=lambda z: abs(z - q), default=q))
        right += [(t, min(d, b - t), [q], 0) for t, d, q in got]
    cs = left.cells(en, row)
    for c in cs:
        end = c is cs[-1]
        s, g = growing.ladder(c.chord, 24 if end else 33, None, [], 66), stride(en, c.a)
        low.append((c.a, c.length, [s[0]], 4))
        if end or c is cs[0] or c.chord.symbol != was:
            low += [(c.a + g * k, c.length - g * k, [s[k]], 0) for k in (1, 2) if c.length > g * k + 0.2]
        if end and low[-1][0] + EPS < c.a + 2 < c.b - 0.2:
            low.append((c.a + 2, c.length - 2, [s[3]], SOFT))
        was = c.chord.symbol
    struck(en, row, right, low)


PIECES = {'idea_opening': opening, 'idea_passage': passage, 'idea_ending': ending}
