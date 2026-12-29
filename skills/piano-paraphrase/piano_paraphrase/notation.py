"""What stands on the page: the arrangement as a score a pianist reads.

`page(arr)` makes a model of the page from an arrangement (`arrangement.json`'s object) and changes nothing in it: bars,
two staves, at most two voices a staff, notes and rests in values that can be written, ties, tuplets, beams, names of
the notes, key signatures, clefs and octave lines. The marks are `marks.py`'s, the fingers `fingering.py`'s, the
MusicXML `score.py`'s. Times are exact fractions of a quarter note."""

import bisect
import collections
from fractions import Fraction as F

from .swing import of

TOL = 0.02  # beats: as near as this is on the grid
SHORT = 0.14  # beats: an ornament's notes are shorter
# beats: what the plug-in lays as an ornament is one on the page up to this, else it is played in sixteenths or eighths
# and written so
SMALL = 0.19
LEADS = 0.3  # beats: short notes that end so near before a note lead to it
FULL = 0.55  # of the way to the next stroke: a note that sounds so long is written up to it
TYPES = [
    (F(4), 'whole'),
    (F(2), 'half'),
    (F(1), 'quarter'),
    (F(1, 2), 'eighth'),
    (F(1, 4), '16th'),
    (F(1, 8), '32nd'),
    (F(1, 16), '64th'),
]
VALUES = {}  # a length that one note can be written as: (type, dots)
for _v, _t in TYPES:
    VALUES[_v] = (_t, 0)
    if _v > F(1, 16):
        VALUES[_v * 3 / 2] = (_t, 1)
PLAIN = sorted((v for v in VALUES if v >= F(1, 8)), reverse=True)
# what it costs a reader where a note stops before the next: on a pulse, half a one, finer
STOPS = (0, 0, 0, 0.1, 0.35, 0.6)

THREES = (F(3, 2), F(3, 4), F(3, 8))  # the pulses of three: three eighths, three sixteenths, three thirty-seconds

# a pulse cut into a number of equal parts that no plain value writes: (parts, pulse in quarters) -> (so many, in the
# time of, of these)
TUPLETS = {
    (3, F(1)): (3, 2, F(1, 2)),
    (6, F(1)): (6, 4, F(1, 4)),
    (12, F(1)): (12, 8, F(1, 8)),
    (5, F(1)): (5, 4, F(1, 4)),
    (7, F(1)): (7, 4, F(1, 4)),
    (10, F(1)): (10, 8, F(1, 8)),
    (9, F(1)): (9, 8, F(1, 8)),
    (4, F(3, 2)): (4, 3, F(1, 2)),
    (8, F(3, 2)): (8, 6, F(1, 4)),
    (5, F(3, 2)): (5, 3, F(1, 2)),
    (7, F(3, 2)): (7, 6, F(1, 4)),
    (9, F(3, 2)): (9, 6, F(1, 4)),
    (3, F(1, 2)): (3, 2, F(1, 4)),
    (6, F(1, 2)): (6, 4, F(1, 8)),
    (5, F(1, 2)): (5, 4, F(1, 8)),
    (3, F(2)): (3, 2, F(1)),
    (6, F(2)): (6, 4, F(1, 2)),
    (4, F(3, 4)): (4, 3, F(1, 4)),
    (8, F(3, 4)): (8, 6, F(1, 8)),
    (5, F(3, 4)): (5, 3, F(1, 4)),
    (7, F(3, 4)): (7, 6, F(1, 8)),
    (9, F(3, 4)): (9, 6, F(1, 8)),
    (3, F(1, 4)): (3, 2, F(1, 8)),
}
# what a division of the pulse costs a reader, in beats of misplacement: a tune note the song puts .09 of a beat early is
# an eighth, not a twelfth of something. What costs .3 is in sixty-fourths: a sweep over the keyboard
DIVISIONS = {
    F(1): {1: 0, 2: 0, 4: 0.012, 3: 0.02, 6: 0.03, 8: 0.045, 5: 0.06, 7: 0.09, 9: 0.12, 10: 0.13, 12: 0.15, 16: 0.3},
    F(3, 2): {1: 0, 3: 0, 6: 0.012, 2: 0.02, 4: 0.03, 12: 0.045, 9: 0.08, 8: 0.12, 5: 0.12, 7: 0.15, 24: 0.3},
    F(1, 2): {1: 0, 2: 0.005, 4: 0.03, 3: 0.04, 5: 0.1, 6: 0.08, 8: 0.3},
    F(2): {1: 0, 2: 0, 4: 0, 8: 0.012, 3: 0.03, 6: 0.04, 16: 0.06, 32: 0.3},
    F(3, 4): {1: 0, 3: 0, 6: 0.012, 2: 0.02, 4: 0.03, 12: 0.045, 9: 0.08, 8: 0.12, 5: 0.12, 7: 0.15},
    F(3, 8): {1: 0, 3: 0, 6: 0.02, 2: 0.03},
    F(1, 4): {1: 0, 2: 0.005, 4: 0.03, 3: 0.04},
    F(1, 8): {1: 0, 2: 0.005},
}
LONE = {
    (8, F(1)): 0.1,
    (12, F(1)): 0.1,
    (6, F(1)): 0.07,
    (12, F(3, 2)): 0.1,
    (9, F(3, 2)): 0.1,
    (8, F(3, 2)): 0.1,
    (4, F(1, 2)): 0.1,
    (6, F(1, 2)): 0.1,
    (16, F(2)): 0.1,
    (6, F(2)): 0.07,
}  # and more, where there is no row of such notes


# a beat of two halves cut differently: a triplet of sixteenths in one, two or four plain notes in the other
HALVES = {(3, 2): 0.05, (2, 3): 0.05, (3, 4): 0.06, (4, 3): 0.06}


def exact(x):
    """A time of the arrangement as a fraction, as the plug-in means it (its own grid is made of halves, thirds and
    fifths of a beat)."""
    return F(x).limit_denominator(240)


# ---- the meter
class Bar:
    """One bar: where it starts, its pulses [(offset, length)], and how strong each place in it is."""

    def __init__(self, b):
        self.n, self.num, self.den = b['n'], int(b['num']), int(b['den'])
        self.start, self.length = exact(b['start']), exact(b['length'])
        self.straight = bool(b.get('straight'))  # even in a version that swings
        groups = b.get('groups')
        self.groups = (
            [int(g) for g in (str(groups).split('+') if isinstance(groups, str) else groups)] if groups else None
        )
        unit = F(4, self.den)
        if self.den >= 8:
            parts = self.groups or (
                [3] * (self.num // 3)
                if self.num % 3 == 0
                else [2] * ((self.num - 3) // 2) + [3]
                if self.num % 2
                else [2] * (self.num // 2)
            )
            cut = []
            for g in parts:  # a group of four or more eighths is read as twos and threes
                while g > 3:
                    cut.append(2)
                    g -= 2
                cut.append(g)
            self.pulses, at = [], F(0)
            for g in cut:
                self.pulses.append((at, g * unit))
                at += g * unit
        else:
            count = self.num * (4 // self.den) if self.den <= 4 else self.num
            self.pulses = [(F(k), F(1)) for k in range(count)]
        # a bar the song cut short
        self.pulses = [(a, min(n, self.length - a)) for a, n in self.pulses if a < self.length]
        end = self.pulses[-1][0] + self.pulses[-1][1] if self.pulses else F(0)
        while end < self.length:
            self.pulses.append((end, min(F(1), self.length - end)))
            end += self.pulses[-1][1]
        starts = [a for a, _ in self.pulses]
        self.middle = set()  # the places a long value should not hide
        if self.groups and self.den < 8:
            at = F(0)
            for g in self.groups[:-1]:
                at += g * unit
                self.middle.add(at)
        elif len(starts) in (4, 6) or self.den < 8 and len(starts) == 6:
            self.middle.add(starts[len(starts) // 2])
        self.compound = any(n in THREES for _, n in self.pulses)

    def strength(self, x):
        """0 the bar line, 1 its middle, 2 a pulse, 3 half a pulse (an eighth of a compound one), 4 and more finer."""
        if x == 0 or x == self.length:
            return 0
        if x in self.middle:
            return 1
        for a, n in self.pulses:
            if x == a:
                return 2
            if a < x < a + n:
                parts = 3 if n in THREES else 2
                d = (x - a) / (n / parts)
                if d.denominator == 1:
                    return 3
                return 4 if d.denominator == 2 else 5
        return 5

    def pulse_at(self, x):
        for a, n in self.pulses:
            if a <= x < a + n:
                return a, n
        return self.pulses[-1]


def bar_index(bars, t):
    return max(0, min(len(bars) - 1, bisect.bisect_right([b.start for b in bars], t) - 1))


# ---- strokes
class Stroke:
    """What one hand strikes at one place: its notes as (pitch, how long it sounds in beats, kind, the arrangement's
    event numbers)."""

    def __init__(self, on):
        self.raw, self.on = on, None
        self.notes, self.arp, self.graces, self.sign, self.turn = [], False, [], None, None
        self.first = set()  # the pitches of the hand's first line
        self.apart = set()  # those of the accompaniment under a tune in the left hand
        self.handed = None  # where the other hand goes on with the run this stroke is in
        self.played = False  # its place is the one it is played at, beside eighths that swing


def strokes(arr, hand, plain=None):
    """A hand's strokes in time, a roll at its first key, an ornament's short notes taken to the note they lead to; where
    they lead to none, as the close of a piece's last note, they are strokes of their own (a program that read them as
    grace notes after it hung them on another note). `plain` says whether a mordent's bare sign tells its neighbour."""
    rolls, at = {}, {}
    events = [(i, e) for i, e in enumerate(arr['events']) if e['hand'] == hand]
    for i, e in events:
        if e.get('roll'):
            k = e.get('group')
            a, b = rolls.get(k, (e['on'], e['on'] + e['dur']))
            rolls[k] = min(a, e['on']), max(b, e['on'] + e['dur'])
    graces = []
    for i, e in events:
        if e.get('orn') and e['dur'] < SMALL:
            graces.append((i, e))
            continue
        on, dur = (
            (rolls[e['group']][0], rolls[e['group']][1] - rolls[e['group']][0])
            if e.get('roll')
            else (e['on'], e['dur'])
        )
        key = next((k for k in (round(on, 3), round(on - 0.001, 3), round(on + 0.001, 3)) if k in at), round(on, 3))
        s = at.setdefault(key, Stroke(on))
        s.arp |= bool(e.get('roll'))
        same = next((n for n in s.notes if n[0] == e['pitch']), None)
        if same is not None:  # one key struck twice at one place is one note
            same[3].append(i)
            same[1] = max(same[1], dur)
            continue
        s.notes.append([e['pitch'], dur, e['kind'], [i], e.get('voice')])
    out = sorted(at.values(), key=lambda s: s.raw)
    for s in out:
        s.notes.sort(key=lambda n: n[0])
    runs = []  # short notes one after another, as one
    for i, e in sorted(graces, key=lambda x: x[1]['on']):
        if not runs or e['on'] - runs[-1][-1][1]['on'] - runs[-1][-1][1]['dur'] > 0.05:
            runs.append([])
        runs[-1].append((i, e))
    for run in runs:
        begins, ends = run[0][1]['on'], run[-1][1]['on'] + run[-1][1]['dur']
        nxt = next((s for s in out if s.raw >= begins - 1e-6), None)
        before = next((s for s in reversed(out) if s.raw < begins - 1e-6), None)
        to = nxt is not None and (before is None or nxt.raw - ends <= LEADS)
        for i, e in run:
            if to:
                nxt.graces.append([[e['pitch'], 0, e['kind'], [i], e.get('voice')]])
            elif before is not None:
                out.append(Stroke(e['on']))
                out[-1].notes.append([e['pitch'], e['dur'], e['kind'], [i], e.get('voice')])
        if not to and before is not None:
            for n in before.notes:  # the note they close ends where they begin
                if any(abs(n[0] - e['pitch']) <= 2 for _, e in run):
                    n[1] = min(n[1], begins - before.raw)
            out.sort(key=lambda s: s.raw)
    return ornaments(out, plain)


def off_grid(x):
    """How far a place in a beat is from the grid of 32nds and of triplet sixteenths."""
    x = x % 1
    return min(min(abs(x - k / 8) for k in range(9)), min(abs(x - k / 6) for k in range(7)))


def ornaments(out, plain=None):
    """One to three strokes of one key each, shorter than SHORT and off the grid, before a longer one: its grace notes,
    or the sign of a mordent where they are the note, its neighbour and the note again. A mordent whose sign would need
    an accidental (programs that play a score pass it over and turn to the key's own step), or whose note is struck
    with others when it comes again, stays as it is played, in short notes."""
    got, k = [], 0
    while k < len(out):
        run = [k]
        while (
            run[-1] + 1 < len(out)
            and len(run) < 4
            and out[run[-1] + 1].raw - out[run[-1]].raw < SHORT
            and all(n[2] != 'run' for n in out[run[-1]].notes)
            and max(n[1] for n in out[run[-1]].notes) < SHORT + 0.02
        ):
            run.append(run[-1] + 1)
        shorts, main = [out[i] for i in run[:-1]], out[run[-1]]
        after = out[run[-1] + 1].raw - main.raw if run[-1] + 1 < len(out) else 9
        long = max(n[1] for n in main.notes) >= SHORT + 0.02 or after >= SHORT * 1.5
        lone = all(len(s.notes) == 1 and not s.arp for s in shorts)
        turn = (
            len(shorts) == 2
            and lone
            and shorts[0].notes[0][0] in [n[0] for n in main.notes]
            and 1 <= abs(shorts[1].notes[0][0] - shorts[0].notes[0][0]) <= 2
        )
        if turn and (
            len(main.notes) > 1 or plain and not plain(shorts[0].raw, shorts[0].notes[0][0], shorts[1].notes[0][0])
        ):
            got += [out[k], out[k + 1]]
            k += 2
            continue
        loose = any(off_grid(s.raw) > 0.012 for s in shorts + [main])
        if (
            shorts
            and long
            and main.notes
            and all(n[2] != 'run' for n in main.notes)
            and (turn or loose and all(len(s.notes) <= 2 for s in shorts))
        ):
            first = shorts[0]
            # played on the beat: the note stands where its ornament begins
            if off_grid(first.raw) <= 0.012 and off_grid(main.raw) > 0.012 or turn:
                for n in main.notes:
                    n[1] += main.raw - first.raw
                main.raw = first.raw
            if turn and not main.graces:
                main.sign = 'inverted-mordent' if shorts[1].notes[0][0] > shorts[0].notes[0][0] else 'mordent'
                note = next(n for n in main.notes if n[0] == shorts[0].notes[0][0])
                note[3] += shorts[0].notes[0][3] + shorts[1].notes[0][3]
                main.turn = [s.notes for s in shorts]  # the note again, and its neighbour
            else:
                main.graces = [g for s in shorts for g in (*s.graces, s.notes)] + main.graces
                for s in shorts:  # what the short stroke held besides its one key stays with the note
                    main.arp |= s.arp
            got.append(main)
            k = run[-1] + 1
            continue
        got.append(out[k])
        k += 1
    merged = []
    for s in sorted(got, key=lambda s: s.raw):  # an ornament brought to its beat may meet what is struck there
        if merged and abs(merged[-1].raw - s.raw) < 1e-3:
            a = merged[-1]
            for n in s.notes:
                same = next((m for m in a.notes if m[0] == n[0]), None)
                if same is None:
                    a.notes.append(n)
                else:
                    same[3] += n[3]
                    same[1] = max(same[1], n[1])
            a.notes.sort(key=lambda n: n[0])
            a.graces += s.graces
            a.arp, a.sign, a.turn = a.arp or s.arp, a.sign or s.sign, a.turn or s.turn
        else:
            merged.append(s)
    return merged


# ---- the grid
def spots(xs, parts, length, closed, begun):
    """The places (parts of the pulse) on a grid of so many parts, and the largest distance from it in beats; None where
    two meet. `closed`: the next pulse's first place is taken, `begun`: this one's is."""
    at = [min(round(x * parts), parts - 1 if closed else parts) for x in xs]
    if len(set(at)) < len(at) or begun and 0 in at:
        return None, 0
    return at, max((abs(x - q / parts) * float(length) for x, q in zip(xs, at)), default=0)


def halved(xs, parts, closed, begun):
    """`spots` for a beat whose halves are cut into `parts` each: the places as shares of the beat, and the largest
    distance from them. Only where the triplet has both its inner notes, and the other half is a row of its own: a lone
    note a little off its place asks for no such reading."""
    grid = [F(q, 2 * p) + F(h, 2) for h, p in enumerate(parts) for q in range(p)] + ([] if closed else [F(1)])
    at = [min(grid, key=lambda g: abs(x - g)) for x in xs]
    inner = [{(g - F(h, 2)) * 2 * p for g in at if F(h, 2) <= g < F(h + 1, 2)} - {0} for h, p in enumerate(parts)]
    if len(set(at)) < len(at) or begun and 0 in at:
        return None, 0
    if any(got != {1, 2} if p == 3 else not got & {1, 3} or len(got) < p // 2 for p, got in zip(parts, inner)):
        return None, 0
    return at, max((abs(x - float(g)) for x, g in zip(xs, at)), default=0)


def needless(parts, xs, length, closed):
    """What a fine division costs more where no row of quick notes asks for it: a lone note a little off its place is
    the player's freedom, not a rhythm to read."""
    if parts == 3 and length == 1:
        return 0.03 if sum(x > TOL for x in xs) < 2 else 0
    extra = LONE.get((parts, length))
    if extra is None:
        return 0
    row = [x * float(length) for x in xs] + ([float(length)] if closed else [])
    quick = sum(y - x <= 1.2 * float(length) / parts for x, y in zip(row, row[1:]))
    return 0 if quick >= 2 else extra


def place(bars, hands, swing=None):
    """Give every stroke its written place: pulse by pulse on the simplest division that holds a hand's strokes; what
    both hands strike together stands together."""
    todo = {}
    for h, out in hands.items():
        for s in out:
            i = bar_index(bars, exact(s.raw + TOL))
            x = exact(s.raw) - bars[i].start
            k = next(
                (k for k, (a, n) in enumerate(bars[i].pulses) if x < a + n - F(TOL).limit_denominator(1000)),
                len(bars[i].pulses) - 1,
            )
            todo.setdefault((i, k), {'R': [], 'L': []})[h].append(s)
    last = {}  # hand -> the place its latest stroke was given
    for i, k in sorted(todo):
        a, n = bars[i].pulses[k]
        base, mine = bars[i].start + a, todo[i, k]
        after = todo.get((i, k + 1) if k + 1 < len(bars[i].pulses) else (i + 1, 0), {})
        xs = {h: [max(0.0, float((exact(s.raw) - base) / n)) for s in mine[h]] for h in mine}
        # the next pulse's first place is taken: by this hand, or by the other where this one plays apart from it
        closed = {
            h: i == len(bars) - 1
            and k == len(bars[i].pulses) - 1
            or any(exact(s.raw) - base - n < F(13, 100) for s in after.get('R', []) + after.get('L', []))
            for h in mine
        }

        def meet(hs, places):
            """Whether two strokes the hands play apart (a sixteenth of a beat or more) would stand at one place."""
            if len(hs) < 2:
                return False
            (xr, pr), (xl, pl) = ((xs[h], places[j]) for j, h in enumerate(hs))
            return any(a == b and abs(x - y) * float(n) >= 1 / 16 for x, a in zip(xr, pr) for y, b in zip(xl, pl))

        def division(hs):
            """The division of the pulse that places these hands' strokes."""
            best = None
            for parts, hard in DIVISIONS.get(n, {1: 0, 2: 0, 4: 0.012, 3: 0.02, 8: 0.045}).items():
                # two notes are no quintuplet
                if parts in (5, 7, 9, 10) and max(len(xs[h]) for h in hs) < parts // 2 + 1:
                    continue
                got = [spots(xs[h], parts, n, closed[h], last.get(h) == base) for h in hs]
                if any(at is None for at, _ in got) or max(far for _, far in got) > 0.1251:
                    continue
                if meet(hs, [[F(q, parts) for q in at] for at, _ in got]):
                    continue
                cost = max(far for _, far in got) + hard + max(needless(parts, xs[h], n, closed[h]) for h in hs)
                if best is None or cost < best[0] - 1e-9:
                    best = cost, parts
            for parts, hard in HALVES.items() if n == 1 else ():
                got = [halved(xs[h], parts, closed[h], last.get(h) == base) for h in hs]
                if all(at is not None for at, _ in got) and not meet(hs, [at for at, _ in got]):
                    cost = max(far for _, far in got) + hard
                    if best is None or cost < best[0] - 1e-9:
                        best = cost, parts
            return best[1] if best else max(1, int(n * 16))

        def spread(h, parts):
            """The places of a hand's strokes, as shares of the pulse, on a division."""
            if isinstance(parts, tuple):
                return halved(xs[h], parts, closed[h], last.get(h) == base)[0] or []
            return [F(q, parts) for q in spots(xs[h], parts, n, closed[h], last.get(h) == base)[0] or []]

        own = {h: division((h,)) for h in mine}
        where = {h: dict(zip((round(x, 4) for x in xs[h]), spread(h, own[h]))) for h in mine}
        if any(where['L'].get(x, q) != q for x, q in where['R'].items()):  # struck together, and written apart
            own = dict.fromkeys(mine, division(('R', 'L')))
        elif mine['R'] and mine['L'] and meet(('R', 'L'), [spread(h, own[h]) for h in ('R', 'L')]):
            own = dict.fromkeys(mine, division(('R', 'L')))  # played apart, and written together: a finer division
        for h, parts in own.items():
            if isinstance(parts, tuple):
                for s, q in zip(mine[h], spread(h, parts)):
                    s.on = last[h] = base + n * q
                continue
            taken = {0} if last.get(h) == base else set()
            for s, x in zip(mine[h], xs[h]):
                q = min(round(x * parts), parts - 1) if closed[h] else round(x * parts)
                while q in taken:
                    q += 1
                taken.add(q)
                s.on = last[h] = base + n * F(q, parts)
    if swing is not None:
        for out in hands.values():
            swung(out, swing)
    for out in hands.values():
        out.sort(key=lambda s: s.on)


def as_played(hands, swing, thirds):
    """The pairs of an arrangement written even whose notes stand on no quarter of the pair: their strokes where they are
    played, to be read there. A run in sixes beside swung eighths, written on eighths of the pair, is played (and read)
    as the sixths of a swing of two to one (`thirds`, None where no triplet leans), any other row where `swing` plays
    it: four in the time of three, triplets beside a light swing."""
    step = swing.unit / 2
    off = lambda x, unit: abs(x / unit - round(x / unit))
    for out in hands.values():
        pairs = collections.defaultdict(list)
        for s in out:
            pairs[swing.pair(s.raw + TOL)].append(s)
        for a, mine in pairs.items():
            if a is not None and any(off(s.raw - a, step) > 0.1 for s in mine):
                by = thirds if thirds and all(off(s.raw - a, step / 2) < 0.05 for s in mine) else swing
                for s in mine:
                    s.raw, s.played = by(s.raw), True


def swung(out, swing):
    """The triplets of a hand under the word Swing, pair by pair. An arrangement that swings is written even, its late
    off-beats plain eighths (or sixteenths), and a triplet in it stands where the swing plays it right: a quarter and a
    half of the pair are read as its thirds, and a half with a quarter alone in the next pair as a triplet over both."""
    pair = exact(2 * swing.unit)
    pairs = collections.defaultdict(list)
    for s in out:
        a = None if s.played else swing.pair(float(s.on) + 1e-6)
        if a is not None:
            pairs[exact(a)].append((s, (s.on - exact(a)) / pair))
    half, quarter = F(1, 2), F(1, 4)
    third = {quarter: F(1, 3), half: F(2, 3)}
    for a, mine in pairs.items():
        at = {x for _, x in mine} - {F(0)}
        after = {x for _, x in pairs.get(a + pair, [])} - {F(0)}
        read = third if at in ({quarter, half}, {quarter}) or at == {half} and after == {quarter} else {}
        for s, x in mine:
            s.on += (read.get(x, x) - x) * pair


def passed(hands):
    """Mark the strokes of a run that goes from hand to hand (an arpeggio over the keyboard, its notes of a run, a motif
    or a set piece, a third of a beat apart at most): each ends where the other hand goes on."""
    line = sorted(
        (
            (s.on, h, s)
            for h, out in hands.items()
            for s in out
            if all(n[2] in ('run', 'motif', 'piece') for n in s.notes) and len(s.notes) == 1
        ),
        key=lambda x: x[0],
    )
    for (t, h, s), (u, g, _) in zip(line, line[1:]):
        if h != g and 0 < u - t <= F(1, 3):
            s.handed = u


# ---- voices and lengths
class Item:
    """One value of one voice: where it stands and ends (absolute), its stroke, and its own notes of it. `bare`: the
    stroke's other notes, in the other voice, have its ornaments."""

    def __init__(self, on, end, stroke, notes, bare=False):
        self.on, self.end, self.stroke, self.notes, self.bare = on, end, stroke, notes, bare


def first_line(s, hand, tune_here):
    """The pitches of a stroke that belong to the hand's first line: the tune and its octave, or in the left hand the
    bass and its octave."""
    if tune_here:
        tune = [n[0] for n in s.notes if n[2] == 'tune']
        return set(tune) | {n[0] for n in s.notes if n[2] == 'octave' and any(abs(n[0] - t) == 12 for t in tune)}
    if hand == 'L' and s.notes and s.notes[0][2] in ('bass1', 'bass'):
        low = s.notes[0][0]
        return {low} | {n[0] for n in s.notes if n[0] == low + 12 and n[2] in ('bass1', 'bass')}
    return set()


def snap(bars, t):
    """A place where a value may end: the nearest sixteenth (a triplet's third where that is clearly nearer)."""
    i = bar_index(bars, t)
    x = t - bars[i].start
    a, n = bars[i].pulse_at(x)
    parts = 6 if n in THREES else 4
    return bars[i].start + a + n * F(round(float((x - a) / n) * parts), parts)


def written_end(bars, on, sounds, nxt, ties):
    """Where the note struck at `on` ends on the page: at the voice's next stroke where it sounds most of the way there,
    else at the next plain value that holds it. Without `ties` (what accompanies) never past its bar, and else at the
    next pulse, or half pulse inside one: the pedal holds it, and nobody counts a dotted sixteenth of a bass note."""
    i = bar_index(bars, on)
    bar_end = bars[i].start + bars[i].length
    stop = nxt if nxt is not None else bars[-1].start + bars[-1].length
    if not ties or on + exact(sounds) <= bar_end + F(1, 8):
        stop = min(stop, bar_end)
    gap = stop - on
    a, n = bars[i].pulse_at(on - bars[i].start)
    between = (
        not ties
        and n == F(1)
        and bars[i].strength(on - bars[i].start) == 4
        and on + gap > bars[i].start + a + F(1, 2) * (int((on - bars[i].start - a) * 2) + 1)
    )
    if (
        not between
        and sounds >= (FULL if ties else 0.3) * float(gap)
        and (ties or gap <= 2 or sounds >= 0.8 * float(gap))
    ):
        return stop
    if not ties:
        x = on - bars[i].start
        # between the eighths: to the next of them (hands that strike in turn)
        if bars[i].strength(x) == 4 and n == F(1):
            stop = min(stop, bars[i].start + a + F(1, 2) * (int((x - a) * 2) + 1))
            return stop
        ends = [p for p, _ in bars[i].pulses if p > x] + [bars[i].length]
        # a short stroke on the beat: an eighth
        if n == F(1) and (x - a).denominator == 1 and sounds <= 0.3 and gap > F(1, 2):
            ends.insert(0, x + F(1, 2))
        end = next((e for e in ends if float(e - x) >= 0.8 * sounds), ends[-1])
        return min(stop, bars[i].start + end)
    x = on - bars[i].start - a
    # inside a tuplet: in its own parts, the pulse's end at most
    if (x / n * (12 if n in THREES else 8)).denominator != 1:
        parts = next((p for p in (3, 6, 12, 5, 7, 10, 9, 4, 8) if (x / n * p).denominator == 1), 12)
        k = next((k for k in range(1, 13) if float(n * F(k, parts)) >= 0.8 * sounds), 1)
        return min(stop, on + n * F(k, parts), bars[i].start + a + n)
    best = None  # the place to stop at: near where the note ends, and one a reader sees
    e = bars[i].start + a + F(int(x * 4) + 1, 4)
    while e < stop and float(e - on) <= 1.5 * sounds + 1:
        j = bar_index(bars, e)
        cost = abs(float(e - on) - sounds) / max(sounds, 0.5) + STOPS[bars[j].strength(e - bars[j].start)]
        if best is None or cost <= best[0]:
            best = cost, e
        e += F(1, 4)
    return best[1] if best else stop


def voices(bars, out, hand, tune_rows, silent=(), pedal=(), ends=None):
    """A hand's strokes as one or two voices of items in absolute time: (first, second). No item sounds into a span
    `silent` names (the arrangement's silences for both hands); a note of the first line much shorter than its longest
    one (an octave let go under a held tune note), a note that would be tied over a bar line though it sounds no longer
    there (its key up, and the `pedal` [(beat, value)] up, before the line), and one the page would hold more than half a
    beat past its sound while others of its stroke go on, are values of their own in the second voice."""
    ups = sorted((exact(x), v) for x, v in pedal)
    lines = []  # where the page's pedal line holds the pedal down, in beats
    if ends is not None and pedal:
        from .marks import held

        lines = [(bars[a].start + x, bars[b].start + y) for (a, x), (b, y) in held(bars, pedal)]

    def sounding(on, n):
        """Where a note struck at `on` stops sounding: as the MIDI file plays its events (`ends`), else its key let go
        at its length, or the pedal after it."""
        if ends is not None:
            return max(ends[i] for i in n[3])
        end, down = on + exact(n[1]), False
        for x, v in ups:
            if x > end:
                return x if down else end
            down = v >= 64
        return end

    def over_line(s, notes, end):
        """A value tied over its bar line: no further than its notes sound, and a note let go before the others (not
        the tune) a value of its own in the second voice: (notes, end)."""
        line = bars[bar_index(bars, s.on)].start + bars[bar_index(bars, s.on)].length
        if end <= line:
            return notes, end
        heard = {n[0]: sounding(s.on, n) for n in notes}
        # as far as the tune sounds, where the value has it: a note held on past it is written to its end, shorter
        top = max(heard[n[0]] for n in [n for n in notes if n[2] == 'tune'] or notes)
        if end > top + F(1, 8):
            end = max(snap(bars, top), s.on + F(1, 16))
        go = [n for n in notes if n[2] != 'tune' and heard[n[0]] < top and heard[n[0]] <= max(line, end - F(1, 4))]
        if end > line and go and len(go) < len(notes):
            notes = without(s, notes, go)
        return notes, end

    def without(s, notes, go):
        """The notes left in the first voice where `go` get a value of their own in the second. Two voices a staff: where
        the stroke's other notes stand in the second already, these join them if they stop where those stop, else all
        stay with the first."""
        there = next((x for x in two if x[0] is s), None)
        if there is None:
            two.append([s, go, None, None])
        elif all(abs(sounding(s.on, n) - max(sounding(s.on, m) for m in there[1])) <= F(1, 4) for n in go):
            there[1].extend(go)
        else:
            return notes
        return [n for n in notes if n not in go]

    def let_go(s, notes, end):
        """The notes of a value that ends at `end`, without those that stop sounding (the chord changes, and the pedal
        with it) more than half a beat before the page would let them go, by their value or by its own pedal line, up to
        where their key is struck again. The tune stays, and so does a value whose notes all stop."""
        if ends is None or len(notes) < 2:
            return notes
        to = next((b for a, b in lines if a < end < b), end)

        def late(n):
            again = next((on for on in keys[n[0]] if on > s.on), to)
            return min(to, again) - sounding(s.on, n) > F(1, 2)

        go = [n for n in notes if n[2] != 'tune' and late(n)]
        return without(s, notes, go) if 0 < len(go) < len(notes) else notes

    def as_heard(s, notes, end):
        """A value no more than half a beat past where its notes stop sounding (the tune's, where it has one), as the MIDI
        file plays them: a key let go early with the pedal changing is written as long as it sounds. Nor does the page's
        own pedal line hold it on further: a key still down where that pedal goes down again is let go as far as its
        notes sound, or where the pedal goes down."""
        if ends is None or not notes:
            return end
        top = max(sounding(s.on, n) for n in [n for n in notes if n[2] == 'tune'] or notes)
        if end > top + F(1, 2):
            end = max(snap(bars, top), s.on + F(1, 16))

        def caught(w):  # where the page's pedal goes down that would hold a key let go at w past half a beat more
            return next((a for a, b in lines if a < w < b and b > top + F(1, 2) and a >= s.on + F(1, 16)), None)

        if caught(end) is not None:
            end = min(end, max(snap(bars, top), s.on + F(1, 16)))
            down = caught(end)
            if down is not None and down >= top - F(1, 4):
                end = down
        return end

    for s in out:
        i = bar_index(bars, s.on)
        s.first = first_line(s, hand, tune_rows[i])
    ons = [s.on for s in out]
    keys = collections.defaultdict(list)  # where each key is struck
    for s in out:
        for n in s.notes:
            keys[n[0]].append(s.on)
    firsts = [s for s in out if s.first]
    one, two, busy = [], [], None  # busy: until when a held note of the first line sounds
    for k, s in enumerate(out):
        nxt = ons[k + 1] if k + 1 < len(ons) else None
        own = [n for n in s.notes if n[0] in s.first]
        if busy is not None and s.on >= busy:
            busy = None
        if not own:
            # the left hand that has the tune keeps its bass a voice of its own
            apart = hand == 'L' and tune_rows[bar_index(bars, s.on)]
            (two if busy is not None or apart else one).append([s, s.notes, nxt, busy if not apart else None])
            continue
        if hand == 'L' and tune_rows[bar_index(bars, s.on)] and len(own) < len(s.notes):
            low = [n for n in s.notes if n not in own]
            if low and max(n[0] for n in low) < min(n[0] for n in own):
                two.append([s, low, nxt, None])
                s.apart = {n[0] for n in low}
        busy = None
        longest = max(n[1] for n in own)
        short = {n[0] for n in own if n[2] != 'tune' and n[1] < 0.75 * longest and longest - n[1] >= 0.25}
        if short:  # let go before the line's longest note: not held with it
            s.first = s.first - short
            own = [n for n in own if n[0] not in short]
        following = next((f.on for f in firsts if f.on > s.on), None)
        sounds = max(n[1] for n in own)
        held = None
        if nxt is not None and (following is None or nxt < following):  # others strike before the line goes on
            over = float(s.on + exact(sounds) - nxt)
            covered = [
                t
                for t in ons[k + 1 : k + 40]
                if t < s.on + exact(sounds) - F(1, 16) and (following is None or t < following)
            ]
            is_tune = any(n[2] == 'tune' for n in own)
            j = bar_index(bars, s.on)
            span = (
                min(
                    following if following is not None else bars[j].start + bars[j].length,
                    bars[j].start + bars[j].length,
                )
                - s.on
            )
            under = [f for f in out[k + 1 : k + 40] if f.on in covered]
            # a bass under chords, or a whole bar's under eighths; under a running figure it is the figure's first note,
            # held by the pedal
            chords = sum(len(f.notes) > 1 for f in under) * 2 >= len(under)
            slow = sounds >= 0.9 * float(bars[j].length) and all(
                g.on - f.on >= F(1, 2) for f, g in zip(under, under[1:])
            )
            if (
                covered
                and over > max(0.06, 0.12 * float(nxt - s.on))
                and (
                    is_tune
                    and over >= 0.2
                    or not is_tune
                    and sounds >= 1.4
                    and sounds >= 0.6 * float(span)
                    and len(covered) >= 2
                    and (chords or slow)
                )
            ):
                limit = following if following is not None else bars[-1].start + bars[-1].length
                held = min(limit, max(nxt, snap(bars, s.on + exact(sounds)))) if is_tune else s.on + span
                if is_tune and following is not None and float(following - s.on) * 0.8 <= sounds:
                    held = following
        mine = [n for n in s.notes if n[0] not in s.apart]
        if held is None or held <= nxt:
            if short:
                two.append([s, [n for n in mine if n[0] in short], nxt, None])
                mine = [n for n in mine if n[0] not in short]
            one.append(
                [
                    s,
                    mine,
                    nxt if not s.apart and not (hand == 'L' and tune_rows[bar_index(bars, s.on)]) else following,
                    None,
                ]
            )
            continue
        struck = {n[0] for f in out[k + 1 : k + 40] if f.on < held for n in f.notes}
        stay = [n for n in mine if n[0] in s.first or float(held - s.on) * 0.75 <= n[1] and n[0] not in struck]
        rest = [n for n in mine if n not in stay]
        one.append([s, stay, held, 'held'])
        if rest:
            two.append([s, rest, nxt, held])
        busy = held
    made = []
    for mine, second in ((one, False), (two, True)):
        items = []
        if second:  # values given over from the first voice stand among its own, in time
            mine.sort(key=lambda x: x[0].on)
        for k, (s, notes, nxt, how) in enumerate(mine):
            if how == 'held':
                notes, nxt = over_line(s, notes, nxt)
                end = as_heard(s, notes, nxt)
                items.append(Item(s.on, end, s, let_go(s, notes, end)))
                continue
            stop, bare = mine[k + 1][0].on if k + 1 < len(mine) else None, second and len(notes) < len(s.notes)
            if nxt is not None and (stop is None or nxt < stop) and not second:
                stop = nxt
            if second and how is None:  # the bass under the left hand's tune
                end = written_end(bars, s.on, max(n[1] for n in notes), stop, False)
                items.append(Item(s.on, as_heard(s, notes, end), s, notes, bare))
                continue
            if second and how is not None:  # under a held note, until it ends at most
                stop = min(x for x in (stop, how) if x is not None)
            lead = [n for n in notes if n[0] in s.first] or notes
            ties = any(n[2] == 'tune' for n in lead)
            end = written_end(bars, s.on, max(n[1] for n in lead), stop, ties)
            # a run that passes from hand to hand: each key its own place, no more
            if s.handed is not None and s.handed < end:
                end = s.handed
            if not second:
                notes, end = over_line(s, notes, end)
            end = as_heard(s, notes, end)
            items.append(Item(s.on, end, s, notes if second else let_go(s, notes, end), bare))
        for it in items:  # the arrangement's silences: nothing written into them
            it.end = min([it.end] + [a for a, _ in silent if it.on + F(1, 64) < a < it.end])
        made.append(items)
    return made


# ---- values
def one_value(bar, a, b):
    """Whether one plain or dotted value may stand from a to b in the bar without hiding where the beat is."""
    n = b - a
    if n not in VALUES:
        return False
    inside = [p for p, _ in bar.pulses if a < p < b]
    sa, sb = bar.strength(a), bar.strength(b)
    if not inside:
        # finer than sixteenths: from its own place only to the next stronger one
        if sa >= 5 or sb >= 5 or n < F(1, 4):
            step = n
            while VALUES.get(step, ('', 0))[1]:
                step = step * 2 / 3
            return ((a - bar.pulse_at(a)[0]) / step).denominator == 1 or (b - bar.pulse_at(a)[0]).denominator <= 2
        return True
    if bar.compound:
        return sa <= 2 and sb <= 2 and (len(inside) < 2 or sa == 0 or len(bar.pulses) == 3)
    middle = [m for m in bar.middle if a < m < b]
    if sa <= 2 and sb <= 2:
        return not middle or sa == 0 or sb == 0 or n == 2
    if sa <= 3 and sb <= 3 and not middle:
        return n in (F(1), F(3, 2)) and len(inside) == 1 or sa <= 2 and n == F(3, 2)
    return sa == 0 and n == F(3, 2) and not middle


def cut(bar, a, b):
    """From a to b in the bar as values that can be written, the beat visible: [(a, b)], each tied to the next."""
    if one_value(bar, a, b):
        return [(a, b)]
    places = sorted({p for p, _ in bar.pulses} | bar.middle)
    inner = [p for p in places if a < p < b]
    if inner:
        at = min(inner, key=lambda p: (bar.strength(p), p if bar.strength(a) <= 2 else p))
        if bar.strength(a) <= 2:  # from a pulse: as far as one value goes
            good = [p for p in inner if one_value(bar, a, p)]
            at = max(good, key=lambda p: (bar.strength(p) <= 1, p)) if good else at
        return cut(bar, a, at) + cut(bar, at, b)
    base, n = bar.pulse_at(a)  # inside one pulse: at its strongest place between them
    for parts in (3, 6, 12, 24) if n in THREES else (2, 4, 8, 16):
        inner = [base + n * F(k, parts) for k in range(1, parts) if a < base + n * F(k, parts) < b]
        if inner:
            at = min(inner, key=lambda p: abs(p - (a + b) / 2))
            return cut(bar, a, at) + cut(bar, at, b)
    return [(a, b)]


def rests(bar, a, b):
    """From a to b in silence: rests, each from its own place to one no stronger than where it begins."""
    out = []
    while a < b:
        sa = bar.strength(a)
        best = None
        for v in PLAIN + [F(1, 16)]:
            if a + v > b:
                continue
            dotted = VALUES[v][1] if v in VALUES else 0
            if dotted and not (bar.compound and sa <= 2):
                continue
            crossed = [p for p, _ in bar.pulses if a < p < a + v] + [m for m in bar.middle if a < m < a + v]
            if (
                crossed
                and (sa > 1 or any(bar.strength(p) <= sa for p in crossed))
                and not (bar.compound and sa <= 2 and a + v in [p for p, _ in bar.pulses] + [bar.length])
            ):
                continue
            if not crossed and sa > 2:
                base, n = bar.pulse_at(a)
                if ((a - base) / v).denominator != 1 and not (bar.compound and sa == 3 and v <= F(1, 2)):
                    continue
            best = v
            break
        if best is None:
            best = b - a
        out.append((a, a + best))
        a += best
    return out


# ---- the page
class Value:
    """One note, chord or rest as it stands on the page."""

    def __init__(self, at, end, item=None, notes=None, tie_in=False, tie_out=False):
        self.at, self.end, self.item = at, end, item  # offsets in the bar
        self.notes = notes or []  # [pitch, sounds, kind, [event numbers], voice]
        self.tie_in, self.tie_out = tie_in, tie_out
        self.hidden = False
        self.type, self.dots, self.tuplet, self.bracket = None, 0, None, None  # bracket: 'start', 'stop' or both
        self.beams, self.stem = [], None
        self.graces, self.arp, self.sign, self.turn = [], False, None, None
        self.marks, self.slurs, self.fingers = [], [], {}
        self.names = {}  # pitch -> (step, alter, octave)

    @property
    def rest(self):
        return not self.notes


def eighths(bar, pulse, places):
    """The pulse, or its eighths where a triplet of sixteenths stands in one and plain notes in another: two of a quarter,
    three of a dotted one (swung sixteenths in 6/8)."""
    a, n = pulse
    whole = tuplet_parts(bar, pulse, places)
    plain = all(((p - a) * 8).denominator == 1 for p in places if a <= p < a + n)
    if n not in (1, F(3, 2)) or plain or whole and (n != 1 or whole[3] != 12):
        return [pulse]
    cut = [(a + F(k, 2), F(1, 2)) for k in range(int(2 * n))]
    kinds = [tuplet_parts(bar, p, {x for x in places if p[0] <= x < p[0] + p[1]}) for p in cut]
    return cut if not all(kinds) and {k[3] for k in kinds if k} == {3} else [pulse]


def tuplet_parts(bar, pulse, places):
    """(so many, in the time of, the unit they are, parts) where a voice's places in a pulse need a tuplet, else None."""
    a, n = pulse
    xs = [(p - a) / n for p in places if a <= p <= a + n]
    on = lambda parts: all((x * parts).denominator == 1 for x in xs)
    if n in THREES:  # three eighths: four in their time are a quadruplet, not dotted thirty-seconds
        if on(6) or on(2) or on(12) and not on(4):
            return None
    elif on(16 if n == F(2) else 8):
        return None
    for parts in (3, 6, 4, 8, 5, 7, 12, 10, 9):
        if (parts, n) in TUPLETS and all((x * parts).denominator == 1 for x in xs):
            return (*TUPLETS[parts, n], parts)
    return None


UNITS = {1: 0, 2: 0, 3: 1, 4: 0, 6: 1, 8: 0}  # so many units of a tuplet are one value, dotted or not


def bar_voice(bar, items, whole):
    """A voice's items in one bar as values: the notes cut where the beat shows, tuplets over their pulses, rests
    between (everywhere if `whole`, else only in the pulses where the voice plays, and none after its last note)."""
    segs = []
    for it in items:
        a, b = max(it.on, bar.start) - bar.start, min(it.end, bar.start + bar.length) - bar.start
        if b > a:
            segs.append((a, b, it, it.on < bar.start, it.end > bar.start + bar.length))
    segs.sort(key=lambda s: s[0])
    out = in_values(bar, segs, whole)
    if any(v.type is None and not v.hidden and v.end - v.at != bar.length for v in out):
        out = in_values(bar, in_reach(bar, segs), whole)
    return out


def in_reach(bar, segs):
    """The same segments, each place moved to the nearest one that plain values reach, a sixty-fourth's, and none of them
    empty: a length without a name makes a score that programs refuse."""
    unit = F(1, 16)
    out, at = [], F(0)
    for k, (a, b, *more) in enumerate(segs):
        last = bar.length - unit * (len(segs) - k)  # room for those after it
        a = min(max(round(a / unit) * unit, at), last)
        at = min(max(round(b / unit) * unit, a + unit), last + unit)
        out.append((a, at, *more))
    return out


def in_values(bar, segs, whole):
    """The segments of a voice in one bar, (from, to, item, tied from the bar before, tied to the next), as values."""
    segs = list(segs)
    starts = {s[0] for s in segs}
    over = {}
    # the strokes say how a pulse is cut; a note that ends inside it ends on that grid
    for pulse in [p for beat in bar.pulses for p in eighths(bar, beat, starts)]:
        a, n = pulse
        got = tuplet_parts(bar, pulse, starts)
        parts = got[3] if got else {F(3, 2): 12, F(2): 16, F(3, 4): 12, F(3, 8): 6, F(1, 4): 4, F(1, 8): 2}.get(n, 8)
        for k, (x, y, *rest_) in enumerate(segs):
            if a < y < a + n and y not in starts and ((y - a) / n * parts).denominator != 1:
                nxt = min([s for s in starts if s > x] + [a + n])
                y = min(nxt, max(x + n / parts, a + n * F(round((y - a) / n * parts), parts)))
                segs[k] = (x, y, *rest_)
        if got:
            over[pulse] = got
    out, at = [], F(0)

    def add(a, b, it, tie_in, tie_out):
        """One segment (a rest if `it` is None), tuplet pulses written in their own parts."""
        pieces = []
        while a < b:
            pulse = next(((p, n) for p, n in over if p <= a < p + n), None)
            if pulse is None:
                stop = min([p for p, _ in over if a < p < b] + [b])
                pieces += [(x, y, None) for x, y in (cut(bar, a, stop) if it is not None else rests(bar, a, stop))]
                a = stop
                continue
            p, n = pulse
            unit = n / over[pulse][3]
            stop = min(b, p + n)
            if a == p and stop == p + n:
                pieces.append((a, stop, None) if n in VALUES else (a, stop, pulse))
                a = stop
                continue
            k = (stop - a) / unit
            while k > 0:
                take = next(u for u in (8, 6, 4, 3, 2, 1) if u <= k and (it is not None or not UNITS[u]))
                pieces.append((a, a + take * unit, pulse))
                a += take * unit
                k -= take
        for k, (x, y, pulse) in enumerate(pieces):
            v = Value(
                x,
                y,
                it,
                it.notes if it is not None else None,
                it is not None and (tie_in or k > 0),
                it is not None and (tie_out or k < len(pieces) - 1),
            )
            if pulse is None:
                v.type, v.dots = VALUES.get(y - x, (None, 0))
            else:
                actual, normal, kind, parts = over[pulse]
                u = int((y - x) / (pulse[1] / parts))
                v.type, v.dots = VALUES[kind * u]
                v.tuplet = (actual, normal, VALUES[kind][0], pulse)
            out.append(v)

    for a, b, it, tie_in, tie_out in segs:
        if a < at:  # cannot be: a voice's items follow each other
            a = at
            if a >= b:
                continue
        if a > at:
            add(at, a, None, False, False)
        add(a, b, it, tie_in, tie_out)
        at = b
    if at < bar.length:
        add(at, bar.length, None, False, False)
    for pulse in over:  # the brackets
        mine = [v for v in out if v.tuplet and v.tuplet[3] == pulse]
        if mine:
            mine[0].bracket = 'start'
            mine[-1].bracket = 'stop' if len(mine) > 1 else 'both'
    if not whole:
        live = [(a, a + n) for a, n in bar.pulses if any(s[0] < a + n and s[1] > a for s in segs)]
        for v in out:
            if v.rest and not any(a <= v.at < b for a, b in live):
                v.hidden = True
        for v in reversed(out):  # a voice that only joins in for a while has said what it has to say
            if not v.rest or v.tuplet:
                break
            v.hidden = True
    for v in out:
        if v.item is not None and not v.tie_in:
            v.arp = v.item.stroke.arp
            if not v.item.bare:
                v.graces, v.sign, v.turn = v.item.stroke.graces, v.item.stroke.sign, v.item.stroke.turn
    return out


def beam(bar, values):
    """The beams of a voice in a bar: by pulses, plain eighths of a 2/4 or a half 4/4 bar together."""
    groups = [(a, a + n) for a, n in bar.pulses]
    if not bar.compound and bar.den == 4 and bar.num in (2, 4):
        for k in range(0, len(groups) - 1, 2):
            a, b = groups[k][0], groups[k + 1][1]
            mine = [v for v in values if a <= v.at < b]
            if mine and all(v.type == 'eighth' and not v.tuplet and not v.dots and not v.rest for v in mine):
                groups[k], groups[k + 1] = (a, b), None
        groups = [g for g in groups if g]
    level = {'eighth': 1, '16th': 2, '32nd': 3, '64th': 4}
    for a, b in groups:
        run = []
        for v in [v for v in values if a <= v.at < b] + [None]:
            if v is not None and not v.rest and v.type in level:
                run.append(v)
                continue
            if len(run) > 1:
                for k, w in enumerate(run):
                    n = level[w.type]
                    before, after = (
                        level[run[k - 1].type] if k else 0,
                        level[run[k + 1].type] if k + 1 < len(run) else 0,
                    )
                    for lv in range(1, n + 1):
                        l_, r_ = before >= lv, after >= lv
                        w.beams.append(
                            'continue'
                            if l_ and r_
                            else 'end'
                            if l_
                            else 'begin'
                            if r_
                            else 'backward hook'
                            if k and (k == len(run) - 1 or before >= after)
                            else 'forward hook'
                        )
            run = []


def rung(arr):
    """Where each event stops sounding as the MIDI file plays it, in beats: its key up (its own hold, after its time's
    shift), or the pedal that holds it then up (`check.Reader`; a string's fade aside, as the file has none)."""
    from .check import Reader

    mine = {**arr, 'events': [dict(e) for e in arr['events']]}
    if 'length' not in mine:
        mine['length'] = arr['bars'][-1]['start'] + arr['bars'][-1]['length']
    if any('hold' not in e for e in mine['events']):
        return [exact(e['on']) + exact(e['dur']) for e in arr['events']]
    r = Reader(mine)

    def beat(t):
        lo, hi = 0.0, float(mine['length']) + 16
        for _ in range(40):
            lo, hi = ((lo + hi) / 2, hi) if r.sec((lo + hi) / 2) < t else (lo, (lo + hi) / 2)
        return hi

    out = []
    for e in mine['events']:
        held = r.pedal_at(e['_up'])
        out.append(exact(beat(held[1] if held else e['_up'])))
    return out


def quiet(arr, ends=None):
    """[(from, to)] where nothing of the arrangement sounds, a quarter of a beat or more: no key down in either hand, and
    the pedal up (`rung`)."""
    ends = rung(arr) if ends is None else ends
    held = sorted((exact(e['on']), end) for e, end in zip(arr['events'], ends) if e.get('dur'))
    out, edge = [], None
    for a, b in sorted(held):
        if edge is not None and a - edge >= F(1, 4):
            out.append((edge, a))
        edge = b if edge is None else max(edge, b)
    return out


def page(arr):
    """The page's model: {'bars': [Bar], 'staves': {(bar index, staff): [(voice number, [Value])]}, 'swing': what moves its
    written beats to played ones or None,
    'strokes': {hand: [Stroke]}}."""
    bars = [Bar(b) for b in arr['bars']]
    keys = signatures(arr, bars)

    def plain(on, main, near):
        """Whether the key has the note and its neighbour side by side, and the bar has had no other note of that letter."""
        i = bar_index(bars, exact(on + TOL))
        key = scale_of(keys[i])
        return (
            main % 12 in key
            and near % 12 in key
            and not any(p % 12 in key for p in range(min(main, near) + 1, max(main, near)))
            and not any(
                float(bars[i].start) - TOL <= e['on'] < on - TOL
                and e['pitch'] % 12 not in key
                and abs(e['pitch'] - near) == 1
                for e in arr['events']
            )
        )

    hands = {h: strokes(arr, h, plain) for h in 'RL'}
    played = of(arr.get('swing'), arr['bars'])  # an arrangement that swings is written even
    swing = (
        of({**arr['swing'], 'ratio': 2 / 3}, arr['bars']) if played and played.leans and played.unit <= 0.5 else None
    )
    if played and played.unit <= 0.5:
        as_played(hands, played, swing)
    staves = {}
    rows = arr['rows']
    # nothing written into a silence: one the arrangement keeps, or where nothing of it sounds
    ends = rung(arr)  # where each note stops sounding, as the MIDI file plays it
    silent = sorted({(exact(a), exact(b)) for a, b, k in arr.get('keeps') or [] if k == 'all'} | set(quiet(arr, ends)))
    place(bars, hands, swing)
    passed(hands)
    for staff, h in ((1, 'R'), (2, 'L')):
        out = hands[h]
        tune_bars = {bar_index(bars, s.on) for s in out if any(n[2] == 'tune' for n in s.notes)}
        here = []  # whether the hand has the tune in the bar's phrase
        for i in range(len(bars)):
            row = next((r for r in rows if r['first'] <= i + 1 <= r['last']), None)
            here.append(any(j in tune_bars for j in range(row['first'] - 1, row['last'])) if row else i in tune_bars)
        if h == 'R':
            here = [True] * len(bars)
        one, two = voices(bars, out, h, here, silent, arr.get('pedal') or (), ends)
        drafts = []
        for i, bar in enumerate(bars):
            end = bar.start + bar.length
            mine = [it for it in one if it.on < end and it.end > bar.start]
            more = [it for it in two if it.on < end and it.end > bar.start]
            made = [bar_voice(bar, mine if mine else more, True)] + (
                [bar_voice(bar, more, False)] if more and mine else []
            )
            votes = 0
            if len(made) > 1:  # which is above, where both sound
                for v in made[0]:
                    for w in made[1]:
                        if v.notes and w.notes and v.at < w.end and w.at < v.end:
                            a, b = max(n[0] for n in v.notes), max(n[0] for n in w.notes)
                            votes += (a > b) - (a < b)
                if not votes:
                    tops = [[max(n[0] for n in v.notes) for v in vs if v.notes] for vs in made]
                    votes = (
                        1
                        if not tops[0] or not tops[1] or sum(tops[0]) / len(tops[0]) >= sum(tops[1]) / len(tops[1])
                        else -1
                    )
                for w in made[1]:  # where both are silent one of them says so
                    if w.rest and not w.tuplet and all(v.rest for v in made[0] if v.at < w.end and w.at < v.end):
                        w.hidden = True
                for v in made[0]:
                    v.stem = 'up' if votes > 0 else 'down'
                for v in made[1]:
                    v.stem = 'down' if votes > 0 else 'up'
            drafts.append((made, votes, bool(mine) and any(it.on < bar.start for it in mine)))
        i = 0
        # the voice above is the first one; a note tied over a bar line keeps its voice's number
        while i < len(drafts):
            j = i + 1
            while j < len(drafts) and drafts[j][2]:
                j += 1
            chain = drafts[i:j]
            first = any(len(made) == 1 for made, _, _ in chain) if len(chain) > 1 else len(chain[0][0]) == 1
            first = first or sum(v for _, v, _ in chain) > 0
            for k, (made, _, _) in enumerate(chain):
                staves[i + k, staff] = (
                    [(1, made[0])] + ([(2, made[1])] if len(made) > 1 else [])
                    if first
                    else [(1, made[1]), (2, made[0])]
                )
                for vs in made:
                    beam(bars[i + k], vs)
            i = j
    p = {'bars': bars, 'staves': staves, 'swing': played, 'strokes': hands}
    names(arr, p)
    clefs(p)
    return p


# ---- names, keys, clefs
STEPS = 'CDEFGAB'
FIFTHS = {'F': -1, 'C': 0, 'G': 1, 'D': 2, 'A': 3, 'E': 4, 'B': 5}
NATURAL = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
SIGNATURE, CHANGE = range(-6, 7), 8.0  # six flats to six sharps; what a change of signature costs in accidentals


def scale_of(fifths):
    """The pitch classes of a signature."""
    return {(7 * k) % 12 for k in range(fifths - 1, fifths + 6)}


def signatures(arr, bars):
    """Each bar's signature, in fifths: the cheapest way through the phrases, an accidental one, a change CHANGE. Where
    two cost the same, the one that leaves the song the fewest signatures (one chorus is not printed under two), then the
    nearer to the one most of the song stands under. It is read from the tune and the chords, which every version of a
    song has: from all that the hands strike, eight songs of 36 had one signature at a plain setting and another at a
    florid one. Bars that are not the song's have no say."""
    rows = arr['rows']
    used = [set() for _ in rows]
    where = [None] * len(bars)
    for k, r in enumerate(rows):
        for i in range(r['first'] - 1, r['last']):
            where[i] = k
    at = lambda beat: bar_index(bars, exact(beat))
    heard = [(at(e['on'] + TOL), 'tune', e['pitch'] % 12) for e in arr['events'] if e['kind'] == 'tune']
    for c in arr['chords']:
        spans = range(at(c['start'] + TOL), at(c['end'] - TOL) + 1)
        heard += [(i, 'chord', pc) for i in spans for pc in {*c['pcs'], c['bass']}]
    for i, what, pc in heard:
        if where[i] is not None and not rows[where[i]].get('insert'):
            used[where[i]].add((i, what, pc))
    outside = [{f: sum(pc not in scale_of(f) for _, _, pc in notes) for f in SIGNATURE} for notes in used]

    def through(near):
        """The cheapest way, a signature a row, ties to the nearer to `near`."""
        best = {f: (0.05 * abs(f - near), [f]) for f in SIGNATURE}
        for k, count in enumerate(outside):
            if k:
                low = min(best, key=lambda f: best[f][0])
                best = {
                    f: min((best[f][0], best[f][1]), (best[low][0] + CHANGE, best[low][1]), key=lambda x: x[0])
                    for f in SIGNATURE
                }
                best = {f: (c, way + [f]) for f, (c, way) in best.items()}
            best = {f: (c + count[f] + 0.01 * abs(f - near), way) for f, (c, way) in best.items()}
        return min(best.values(), key=lambda x: x[0])[1]

    way = through(0) if rows else [0]
    songs = [k for k in where if k is not None and not rows[k].get('insert')]
    if songs:
        ways = [through(f) for f, _ in collections.Counter(way[k] for k in songs).most_common()]
        way = min(ways, key=lambda w: len({w[k] for k in songs}))
    out, last = [], way[0]
    for i in range(len(bars)):
        last = way[where[i]] if where[i] is not None else last
        out.append(last)
    return out


def spell(p, fifths, chord, before=None, after=None):
    """A pitch's (step, alter, octave): the key's own name, else the chord's, else up to the note after it and down to
    it."""
    pc = p % 12
    home = (7 * pc) % 12
    ways = [k for k in range(home - 24, home + 25, 12) if -8 <= k <= 12]
    own = [k for k in ways if fifths - 1 <= k <= fifths + 5]
    if own:
        k = own[0]
    else:
        of_chord = []
        for letter, q in (chord.spelled() if chord is not None else {}).items():
            if q == pc:
                alter = (pc - NATURAL[letter] + 6) % 12 - 6
                if abs(alter) <= 1:
                    of_chord.append(FIFTHS[letter] + 7 * alter)
        near = [k for k in of_chord if fifths - 7 <= k <= fifths + 11]
        if near:
            k = near[0]
        else:
            raised, lowered = (
                [k for k in ways if fifths + 5 < k <= fifths + 10],
                [k for k in ways if fifths - 6 <= k < fifths - 1],
            )
            if raised and lowered:
                k = (
                    raised[0]
                    if after is not None and after - p == 1
                    else lowered[-1]
                    if after is not None and p - after == 1
                    else raised[0]
                    if raised[0] - fifths <= 7
                    else lowered[-1]
                )
            else:
                k = (raised or lowered or ways)[0]
    alter = (k + 1) // 7
    step = {v: s for s, v in FIFTHS.items()}[k - 7 * alter]
    return step, alter, (p - alter - NATURAL[step]) // 12 - 1


def height(name):
    """A written note's place on the staff: middle C is 28, a step one."""
    return 7 * name[2] + STEPS.index(name[0])


LINES = {'G': (30, 38), 'F': (18, 26)}  # the lowest and the highest line
# leger lines above and below that a pianist reads without a second look: a bass in octaves is read down to C1, and no
# score writes an 8 under it
EASY = {'G': (3, 2), 'F': (3, 5)}


def legers(h, clef, shift):
    lo, hi = LINES[clef]
    h -= 7 * shift
    return max(0, (h - hi) // 2, (lo - h) // 2)


def clefs(p):
    """Each staff's clef and octave line, pulse by pulse: the cheapest way, a leger line having its price and a change
    its own. `p['clefs'][staff]`: [(bar, offset, clef, octaves up)] where it changes, the first at the beginning."""
    p['clefs'] = {}
    for staff in (1, 2):
        spots = []  # (bar, offset, the heights struck, whether a note is held into it)
        for i, bar in enumerate(p['bars']):
            for a, n in bar.pulses:
                hs, held = [], False
                for _, vs in p['staves'][i, staff]:
                    for v in vs:
                        if v.notes and a <= v.at < a + n:
                            own = [height(v.names[x[0]]) for x in v.notes]
                            hs.append((min(own), max(own)))
                        if v.notes and (v.at < a < v.end or v.at == a and v.tie_in):
                            held = True
                spots.append((i, a, hs, held))
        home = 'G' if staff == 1 else 'F'
        states = [('G', 0), ('F', 0), ('G', 1)] + ([('F', -1)] if staff == 2 else [])

        def price(s, hs):
            clef, up = s
            away = sum(
                sum(
                    0.15 * legers(h, clef, up)
                    + max(0, legers(h, clef, up) - EASY[clef][h - 7 * up < LINES[clef][0]]) ** 1.6
                    for h in set(x)
                )
                for x in hs
            )
            return away + (0.25 if clef != home else 0) + (0.6 if up else 0)

        def move(x, y):
            return 0 if x == y else (5.0 if x[0] != y[0] else 0) + (5.0 if x[1] != y[1] else 0)

        best = {s: (0.0 if s == (home, 0) else 3.0, [s]) for s in states}
        for k, (i, a, hs, held) in enumerate(spots):
            if k:
                new = {}
                for s in states:
                    ways = [(best[r][0] + move(r, s) + (2.0 if held and r != s else 0), best[r][1]) for r in states]
                    c, way = min(ways, key=lambda x: x[0])
                    new[s] = c, way + [s]
                best = new
            best = {s: (c + price(s, hs), way) for s, (c, way) in best.items()}
        way = min(best.values(), key=lambda x: x[0])[1]
        out = []
        for (i, a, hs, held), s in zip(spots, way):
            if not out or out[-1][2:] != s:
                out.append((i, a, *s))
        p['clefs'][staff] = out


def in_key(step, fifths):
    """The alteration a signature gives a letter."""
    return (fifths - FIFTHS[step] + 5) // 7


def turned_to(name, sign, fifths):
    """The pitch a mordent's sign tells a reader: the next letter up or down, as the signature has it."""
    step, _, octave = name
    k = STEPS.index(step) + (1 if sign == 'inverted-mordent' else -1)
    step, octave = STEPS[k % 7], octave + k // 7
    return 12 * (octave + 1) + NATURAL[step] + in_key(step, fifths)


def told(v, note, fifths):
    """A mordent's sign kept where it says the note it turns to (`ornaments` asks the key before it gives one); its notes
    written before it where the note is spelled so that it does not."""
    if turned_to(v.names[note[0]], v.sign, fifths) != v.turn[1][0][0]:
        before = [e for g in v.turn for n in g for e in n[3]]
        note[3] = [e for e in note[3] if e not in before]
        v.graces, v.sign = v.turn + v.graces, None


def names(arr, p):
    """Every written note's name, by the signature, the chord under it and the note after it in its voice."""
    from .chords import Chord

    p['signatures'] = signatures(arr, p['bars'])
    chords = []
    for c in arr.get('chords', []):
        try:
            chords.append((c['start'], Chord(c['symbol'], c['start'], c['end'], c.get('transpose', 0))))
        except ValueError:
            pass
    starts = [c[0] for c in chords]
    for staff in (1, 2):
        line = []  # the staff's strokes in order, for the note after
        for i, bar in enumerate(p['bars']):
            for _, vs in p['staves'][i, staff]:
                line += [(bar.start + v.at, v, i) for v in vs if v.notes]
        line.sort(key=lambda x: x[0])
        tied = {}  # a note tied on keeps its name, whatever the key or the chord is by then
        for k, (t, v, i) in enumerate(line):
            if v.tie_in and id(v.item) in tied:
                v.names = tied[id(v.item)]
                continue
            tied[id(v.item)] = v.names
            j = bisect.bisect_right(starts, float(t) + TOL) - 1
            chord = chords[j][1] if j >= 0 else None
            nxt = next((w for u, w, _ in line[k + 1 : k + 6] if u > t and not w.tie_in), None)
            for n in v.notes:
                near = min((x[0] for x in nxt.notes), key=lambda q: abs(q - n[0]), default=None) if nxt else None
                v.names[n[0]] = spell(n[0], p['signatures'][i], chord, after=near)
            if v.sign and v.turn:
                told(v, next(n for n in v.notes if n[0] == v.turn[0][0][0]), p['signatures'][i])
            flat = [x for g in v.graces for x in g]
            for a, g in enumerate(flat):
                v.names[g[0]] = v.names.get(g[0]) or spell(
                    g[0], p['signatures'][i], chord, after=flat[a + 1][0] if a + 1 < len(flat) else v.notes[-1][0]
                )


# ---- the promise
def faults(arr, p):
    """What the page gets wrong about the arrangement or about itself: a list of sentences, empty for a page that keeps
    the promise."""
    bad, seen = [], collections.Counter()
    bars = p['bars']
    rolled = {}  # a rolled note stands where its chord begins
    for e in arr['events']:
        if e.get('roll'):
            rolled[e['hand'], e.get('group')] = min(rolled.get((e['hand'], e.get('group')), e['on']), e['on'])
    for (i, staff), made in sorted(p['staves'].items()):
        bar, hand = bars[i], 'R' if staff == 1 else 'L'
        for number, vs in made:
            at = F(0)
            for v in vs:
                if v.at != at:
                    bad.append(f'bar {i + 1}, staff {staff}, voice {number}: a gap at {float(at):g}')
                at = v.end
                if v.type is None and not (v.rest and v.at == 0 and v.end == bar.length) and not v.hidden:
                    bad.append(
                        f'bar {i + 1}, staff {staff}, voice {number}: no value writes {float(v.end - v.at):g} beats'
                    )
                if v.rest or v.tie_in:
                    continue
                for n in v.notes:
                    for e in n[3]:
                        seen[e] += 1
                        ev = arr['events'][e]
                        on = rolled[hand, ev.get('group')] if ev.get('roll') and ev['hand'] == hand else ev['on']
                        # a swung note stands where it is written even, a triplet beside it where it is played
                        far = min(abs(float(bar.start + v.at) - x) for x in (on, p['swing'](on) if p['swing'] else on))
                        turned = turned_to(v.names[n[0]], v.sign, p['signatures'][i]) if v.sign else None
                        if (
                            ev['pitch'] not in (n[0], turned)
                            or ev['hand'] != hand
                            or far > 0.126 + (SHORT * 3 if v.sign or v.graces else 0)
                        ):
                            bad.append(
                                f'bar {i + 1}, staff {staff}: the note {ev["pitch"]} of beat {ev["on"]:g} stands {far:g} beats away'
                            )
                begins = min(arr['events'][e]['on'] for n in v.notes for e in n[3])
                for g in v.graces:
                    for n in g:
                        for e in n[3]:
                            seen[e] += 1
                            if arr['events'][e]['on'] > begins + 0.126:
                                bad.append(
                                    f'bar {i + 1}, staff {staff}: a short note played after its note stands before it'
                                )
            if at != bar.length:
                bad.append(f'bar {i + 1}, staff {staff}, voice {number}: {float(at):g} of {float(bar.length):g} beats')
    lost = [i for i in range(len(arr['events'])) if not seen[i]]
    twice = [i for i, k in seen.items() if k > 1]
    if lost:
        bad.append(
            f'{len(lost)} notes are not on the page, the first {arr["events"][lost[0]]["pitch"]} at beat {arr["events"][lost[0]]["on"]:g}'
        )
    if twice:
        bad.append(f'{len(twice)} notes stand twice on the page')
    return bad
