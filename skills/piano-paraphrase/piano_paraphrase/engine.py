"""From the frame (the song laid out by the plan) to events: what each hand strikes, when and for how long. Loudness is
only an offset here; `perform` plays it.

Order: the tune and its setting, motifs, fills, the notes repeated under the tune, the left hand, set pieces, joins,
what the plan writes out, tidying, the hands."""

import bisect
import collections
import copy
import math
import random
import statistics

from . import idea, left, pieces, profile, settle
from .chords import nearest, pitch, scale_over
from .figures import inside, run_paths, step_above, step_below, tones
from .song import EPS

CEILING = {1: 0.2, 2: 0.4, 3: 0.6, 4: 0.8, 5: 1.0}
MARGIN = 1.05
# left-hand figures whose bass steps, so that the pedal clears at each step
STEPPING = ('walking', 'boogie', 'march', 'line', 'habanera')
# a texture's own notes, its hand, and what stands in
TEXTURE = {
    'ripple': (('again',), 'R', 'single'),
    'thirds': (('inner',), 'R', 'single'),
    'restruck': (('again',), 'R', 'single'),
    'moving_inner': (('again',), 'R', 'octaves'),
    'block': (('octave',), 'L', 'chords'),
    'rolled': (('inner',), 'R', 'single'),
}
# the lowest goes first when a hand has too much to do (the tune and a chord's first bass never go); second, counter,
# up: what the song's own parts give the right hand
PRIO = {
    'tune': 100,
    'bass1': 90,
    'written': 85,
    'motif': 80,
    'octave': 60,
    'bass': 55,
    'piece': 50,
    'hit': 50,
    'run': 40,
    'second': 38,
    'counter': 36,
    'mid': 35,
    'inner': 30,
    'up': 27,
    'approach': 25,
    'again': 15,
}
NEAR = 8  # beats either side of a figure that are tried with it


def implied_octave(tune, energy, notes):
    """The shift in semitones a row's tune is played at: its own `octave`, else the one that brings its middle note
    nearest the setting's place. The engine and the plan's tag read it alike (a phrase at an octave of its own
    choosing and its tag at one pitch)."""
    if 'octave' in tune:
        return int(tune['octave']) * 12
    if not notes:
        return 0
    med = sorted(n.pitch for n in notes)[len(notes) // 2]
    target = {'single': 73, 'sixths': 75, 'tenor': 60, 'left': 50, 'layers': 72}.get(tune['set'], 83) + (
        3 if energy > 0.7 else 0
    )
    return min(
        (-24, -12, 0, 12, 24),
        key=lambda k: (abs(med + k - target) + (50 if max(n.pitch for n in notes) + k > 102 else 0), abs(k)),
    )


def ripple_keys(p, c, doubled=False):
    """The chord's tones within the octave under a tune note, from the top down; `doubled`: with the tune's own lower
    octave as the last."""
    keys = [q for q in range(p - 3, p - 13, -1) if q % 12 in c.core and p - q != 11][:4]
    return [q for q in keys if q != p - 12][:3] + [p - 12] if doubled else keys


class Engine:
    def __init__(self, frame):
        self.f, self.level = frame, frame.floridness
        self.sec = frame.seconds
        self.limits = profile.limits(self.level)  # the hand at the profile's difficulty
        self.ev, self._gid = [], 0
        self.rng = random.Random(frame.seed * 7919 + 17)
        self.mid, self.last_in = None, None
        self.runs = []  # [(from, to)] where the right hand plays a run
        self.fills = []  # [{'run', 'row', 'asked', 'played'}]: each run laid, the kind the plan asked and what it became
        self.busy = {'R': [], 'L': []}  # places a join, a set piece or written notes take over
        self.to_write = []  # [(beat, keys)]: what a plan writes out, until it is laid
        self.ways = {}  # how each row's tune divides its pulses (`tune_goes_in`)
        self.places = {}  # {row: where it names its idea} (`idea.reserve`)
        self.heard = self.last_word = self.tune_pace = None  # what `idea` keeps from row to row
        self.full = {}
        self.notes = []
        self.log = []
        self.dry = []  # [(from, to)]: places without pedal (runs by semitone)
        # what the plan asked for by name and could not be given, as sentences
        self.missing = list(getattr(frame, 'dropped', []))

    # ---- small helpers
    def ms(self, a, b):
        return (self.sec(b) - self.sec(a)) * 1000

    def gid(self):
        self._gid += 1
        return self._gid

    def put(self, hand, voice, on, dur, p, off=0, kind='mid', group=None, **more):
        if dur <= 0.01 or not 21 <= p <= 108:
            return None
        e = {
            'on': round(on, 6),
            'dur': round(dur, 6),
            'pitch': int(p),
            'hand': hand,
            'voice': voice,
            'off': off,
            'kind': kind,
            'prio': PRIO[kind],
            'group': group if group is not None else self.gid(),
            'row': self.row.n if getattr(self, 'row', None) else 0,
            **more,
        }
        self.ev.append(e)
        return e

    def chord(self, hand, voice, on, dur, ps, off=0, kind='mid', **more):
        g = self.gid()
        return [
            self.put(hand, voice, on, dur, p, off if not isinstance(off, (list, tuple)) else off[i], kind, g, **more)
            for i, p in enumerate(ps)
        ]

    def scale(self, beat):
        row = self.f.row_at(beat)
        return scale_over(self.f.chord_at(beat), row.key, row.scale)

    def may_add(self, beat, keys):
        """The keys of a stroke beside the tune, as its row lets them be."""
        row = self.f.row_at(beat)
        return keys if row.scale is None else nearest(keys, self.f.chord_at(beat), row.scale)

    def grid(self, a, b, div, ref=None):
        """The places in [a, b) of a part that cuts the pulse into `div` steps. A bar of equal pulses is cut as it
        always was, `div` steps a pulse. A bar of unequal pulses (7/8 as 2+2+3) is cut by the eighths, each pulse by
        its own length, at the level `div` gives the pulse at `ref` (where the division was chosen; `a` if not
        given): two steps there make a two-eighth pulse two and a three-eighth one three, four make them four and
        six. A `div` written for a quarter (2 or 4 on a pulse of three eighths) is read so, and `div` 1 is one step a
        pulse. Beside swung eighths four to a pulse are three, the last of them the late eighth (`Swing.evenly`)."""
        level, swing = None, self.f.swing
        if div != 1 and self.f.bars:
            e = self.pulse(max(a if ref is None else ref, 0.0))[1] * 2
            for x in (div / e, div / 2):
                if x >= 1 - 1e-9 and abs(x - round(x)) < 1e-6:
                    level = int(round(x))
                    break
        out = []
        i = max(0, bisect.bisect_right(self.f.starts, a + EPS) - 1)
        for bar in self.f.bars[i:]:
            if bar.start >= b - EPS:
                break
            mixed = bar.mixed
            for o, d in bar.pulses:
                n = level * int(round(2 * d)) if mixed and level and abs(2 * d - round(2 * d)) < 1e-6 else div
                if swing is not None and n in (4, 8) and self.threes(bar.start + o):
                    n = n * 3 // 4
                for j in range(n):
                    t = bar.start + o + d * j / n
                    if swing is not None:
                        t = swing.evenly(t, d / n)
                    if a - EPS <= t < b - EPS:
                        out.append(round(t, 6))
        return out

    def tail(self, at, k):
        """The span of the last `k` pulses before `at`, by their own lengths."""
        from .song import tail

        return tail(self.f.bars, self.f.starts, at, k)

    def pulse(self, beat):
        """(start, length) of the pulse a beat lies in."""
        bar = self.f.bar_at(beat)
        o, d = [x for x in bar.pulses if bar.start + x[0] <= beat + EPS][-1]
        return bar.start + o, d

    def weight(self, beat):
        """How strong a place is: 3 the bar, 2 a group of pulses, 1 a pulse, 0 half a pulse, -1 anything smaller."""
        bar = self.f.bar_at(beat)
        x = beat - bar.start
        if x < 0.02:
            return 3
        for i, (o, d) in enumerate(bar.pulses):
            if abs(x - o) < 0.02:
                return 2 if any(g[0] == i for g in bar.groups) else 1
            if o < x < o + d:
                part = (x - o) / d
                return (
                    0
                    if abs(part - 0.5) < 0.02
                    or (abs(d - 1.5) < EPS and min(abs(part - 1 / 3), abs(part - 2 / 3)) < 0.02)
                    else -1
                )
        return -1

    def swung(self, beat):
        """Whether the pulse at a beat goes in eighths that swing as much as the page says."""
        swing = self.f.swing
        return (
            swing is not None
            and swing.strong
            and swing.unit == 0.5
            and abs(self.pulse(beat)[1] - 1) < EPS
            and not self.f.bar_at(beat).mixed
            and not self.f.bar_at(beat).straight
        )

    def threes(self, beat):
        """Whether the eighths there are two thirds of a triplet and one, so that a figure beside them goes in threes."""
        return self.swung(beat) and self.f.swing.leans

    def division(self, beat, rate, cap=None, uneven=True, way=0):
        """Steps a pulse for a wished number of notes a second, inside the hand's limits. `way` 3: only such as go with a
        tune in threes, however the tempo moves in its phrase."""
        start, length = self.pulse(beat)
        sec = self.sec(start + length) - self.sec(start)
        quickest = min(1000 / (self.limits[1] * MARGIN), cap or 99)
        most, swing = min(self.limits[0], quickest), self.f.swing
        # no triplets where pulses of two and three eighths share a bar
        uneven = uneven and not self.f.bar_at(beat).mixed
        options = (1, 3, 6, 12) if abs(length - 1.5) < EPS else (1, 2, 3, 4, 6, 8) if uneven else (1, 2, 4, 8)
        threes = self.threes(beat)
        if threes:  # a figure goes in the swung eighths or in threes: in fours it would run against them
            options = (1, 2, 3, 6)
        elif self.swung(beat):  # beside a dotted eighth and a sixteenth, in these alone
            options = (1, 2)
        elif way == 3 and uneven:
            options = tuple(d for d in options if d == 1 or d % 3 == 0)
        elif profile.difficulty(self.level) <= 2 and abs(length - 1.5) > EPS and not getattr(self, 'trial', False):
            # an easy hand goes with the tune, never in threes against twos
            way = self.tune_goes_in(self.f.row_at(beat))
            options = tuple(d for d in options if d == 1 or (d % 3 == 0) == (way == 3)) if way else options

        def fits(d):
            if swing is None:
                return d / sec <= most + 1e-6
            at = [self.sec(swing.evenly(start + length * k / d, length / d)) for k in range(d)]
            shortest = min(b - a for a, b in zip(at, at[1:] + [self.sec(start + length)]))
            return d / sec <= self.limits[0] + 1e-6 and 1 / shortest <= quickest + 1e-6

        ok = [d for d in options if fits(d)] or [1]
        return min(
            ok,
            key=lambda d: (
                abs(math.log(max(0.05, d / sec) / rate))
                + (0.28 if d in (3, 6) and abs(length - 1.5) > EPS and not threes else 0)
            ),
        )

    def tune_goes_in(self, row):
        """Whether a row's tune divides its pulses by three (3) or by two (2), whichever it does oftener; 0 where it divides
        none."""
        if row.n not in self.ways:
            count = {2: 0, 3: 0}
            ons = [n.on for n in self.notes if n.row == row.n]
            for bar in self.f.bars[row.first - 1 : row.last]:
                for o, d in bar.pulses:
                    a = bar.start + o
                    way = left.cut_in([(t - a) / d for t in ons if a < t < a + d - EPS])
                    if way:
                        count[way] += 1
            self.ways[row.n] = 0 if not any(count.values()) else 3 if count[3] > count[2] else 2
        return self.ways[row.n]

    @staticmethod
    def _ok_low(lower, upper=None):
        """A fifth stands clear down to B flat 1; a single bass is always clear."""
        return lower >= 34 if upper is not None else lower >= 24

    def brilliance(self, row):
        return profile.between(self.level, CEILING, 'floridness') * row.energy

    # ---- what a short plan leaves out
    def allowed(self, row, kind, names):
        """The first of `names` whose card allows it in this row: at the plan's setting, in the meters of its bars, at
        every tempo it is played at (as laid, then as the performance shapes it) and, a figure, with a pattern for
        its pulses; the plainest where none does (what a short plan left out was filled in after the check,
        unverified)."""
        from . import cards
        from .plan import shaped

        bars = self.f.bars[row.first - 1 : row.last]
        meters = {cards.meter_name(b) for b in bars}
        laid = [self.f.seconds.bpm(row.start)] + [v for x, v in self.f.tempo if row.start + EPS < x < row.end - EPS]
        ts = shaped(laid, row.time, row.join.get('kind'))
        for n in names:
            if not any(cards.refused(kind, n, self.level, t, meters) for t in ts) and not (
                kind == 'left' and left.fits(n, bars, None)
            ):
                return n
        return {'tune': 'single', 'left': 'hold'}.get(kind)

    def complete(self, row):
        b, e = self.brilliance(row), row.energy
        if not row.tune.get('set'):
            order = ['drive', 'chords', 'octaves', 'single']
            row.tune['set'] = self.allowed(
                row,
                'tune',
                order[
                    order.index('single' if b < 0.3 else 'octaves' if b < 0.45 else 'chords' if b < 0.62 else 'drive') :
                ],
            )
        if not row.left.get('fig'):
            order = ['pillar', 'leap', 'bounce', 'wave', 'rock', 'hold']
            want = (
                'hold'
                if b < 0.12
                else 'rock'
                if b < 0.35
                else 'wave'
                if b < 0.5
                else 'bounce'
                if b < 0.62
                else 'leap'
                if b < 0.8
                else 'pillar'
            )
            row.left['fig'] = self.allowed(row, 'left', order[order.index(want) :])
        if 'kinds' not in row.fill:
            row.fill['kinds'] = [
                k for k in (['scale', 'arpeggio'] if b >= 0.3 else []) if self.allowed(row, 'fill', [k])
            ]
        row.fill.setdefault('amount', round(min(1.0, 0.2 + 0.7 * b), 2) if row.fill['kinds'] else 0)
        row.join.setdefault('kind', 'none')
        if not row.dyn:
            v = 50 + 58 * e
            row.dyn = {'from': round(v - 3), 'to': round(v + 3), 'shape': 'arch'}
        row.dyn.setdefault('from', round(50 + 58 * e))
        row.dyn.setdefault('to', row.dyn['from'])
        row.dyn.setdefault('shape', 'arch' if abs(row.dyn['to'] - row.dyn['from']) < 5 else 'level')
        if 'feel' not in row.time:
            row.time['feel'] = 'free' if self.goes_freely(row) else 'steady'
        if row.pedal is None:
            row.pedal = {
                'leap': 'half',
                'kit': 'strokes',
                'bounce': 'half',
                'march': 'half',
                'grow': 'held',
                'grouped': 'held',
                'own_bass': 'pulse',
            }.get(row.left['fig'], 'harmony')

    def goes_freely(self, row):
        """Whether a row whose plan names no feel is played freely, as the planner's own rule has it: a quiet one, or a slow
        one without drums. A plan the older planner wrote leaves the feel out where it means a steady one."""
        if 'design' not in self.f.plan and self.f.plan.get('written_by') == 'rules':
            return False
        beats = self.f.seconds.bpm(row.start) / self.f.bars[row.first - 1].pulses[0][1]
        drums = any(row.start - EPS <= t < row.end - EPS for t in (*self.f.kick, *self.f.snare))
        return row.energy < 0.36 or beats < 92 and not drums

    # ---- the tune
    def octave(self, row, notes):
        return implied_octave(row.tune, row.energy, notes)

    def chord_for(self, n):
        """The chord under a tune note: a pickup takes the one it leads to when that holds it and the present one does
        not."""
        c = self.f.chord_at(n.on)
        _, d = self.pulse(n.on)
        nxt = self.f.chord_at(n.on + 0.55 * d)
        if nxt is not c and n.pitch % 12 in nxt.pcs and n.pitch % 12 not in c.pcs:
            return nxt
        return c

    def lay_tune(self):
        """Sort out, for the whole piece, which tune notes can be chords: the strong and long ones first, none nearer to
        another chord than the arm allows."""
        f = self.f
        self.notes = [n for n in f.tune if f.rows[n.row].tune.get('set') != 'none']
        by_row = collections.defaultdict(list)
        for n in self.notes:
            by_row[n.row].append(n)
        self.shift = {r.n: self.octave(r, by_row[r.n]) for r in f.rows}
        arm = self.limits[3] * MARGIN
        ons = [n.on for n in self.notes]
        taken = []
        order = sorted(range(len(ons)), key=lambda i: (-(self.weight(ons[i]) + 1.5 * min(3, self.gap(i))), ons[i]))
        for i in order:
            t = self.sec(ons[i]) * 1000
            k = bisect.bisect_left(taken, t)
            if (k > 0 and t - taken[k - 1] < arm) or (k < len(taken) and taken[k] - t < arm):
                continue
            taken.insert(k, t)
            self.full[i] = True

    def gap(self, i):
        """From a tune note to the next, in beats."""
        n = self.notes[i]
        nxt = self.notes[i + 1].on if i + 1 < len(self.notes) else self.f.length
        return nxt - n.on

    def play_tune(self):
        f = self.f
        for i, n in enumerate(self.notes):
            row = self.row = f.rows[n.row]
            how, p = row.tune['set'], n.pitch + self.shift[row.n]
            if how in ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale'):
                continue  # these place both hands themselves
            c = self.chord_for(n)
            full = self.full.get(i, False)
            g, off = self.gid(), row.tune.get('off', 0)
            lean = 2 if n.dur >= 1 and self.weight(n.on) == 0 else 0
            self.put('R', 'tune', n.on, n.dur, p, off + lean, 'tune', g, tune=n.id)
            _, d = self.pulse(n.on)
            inner = int(row.tune.get('inner', {'single': 0, 'chords': 2, 'drive': 2, 'shake': 2}.get(how, 0)))
            hold = min(n.dur, max(0.5, self._till_change(n)))
            if how == 'ripple':
                self._ripple(i, n, p, c, off, inner if full and 'inner' in row.tune else None, g)
            if how in ('octaves', 'chords', 'drive', 'shake', 'moving_inner') and full:
                self.put('R', 'tune', n.on, n.dur, p - 12, off + lean - 9, 'octave', g, tune=n.id)
                got = (
                    inside(p, c, inner, last=self.last_in)
                    if inner and n.dur >= 0.4 * d and how != 'moving_inner'
                    else []
                )
                for q in got:
                    self.put('R', 'right', n.on, hold, q, off - 21, 'inner', g)
                self.last_in = got or self.last_in
            elif how in ('sixths', 'thirds') and full:
                q = self._below(p, c, n, thirds=how == 'thirds')
                if q:
                    self.put('R', 'right', n.on, n.dur, q, off - 14, 'inner', g)
            elif how == 'restruck' and full:
                # the tune on top of a close chord, struck again on the steps between
                got = inside(p, c, 2, floor=max(52, p - 9), last=self.last_in, octave=False)
                for q in got:
                    self.put('R', 'right', n.on, hold, q, off - 18, 'inner', g)
                self.last_in = got or self.last_in
            elif how == 'ornament':
                self._ornament(i, n, p, c, off, d)
            elif how == 'rolled' and full and n.dur >= 0.95 * d and self.weight(n.on) >= 1 and n.on >= 0.25:
                # the tune on top of a quick roll from below
                got = inside(p, c, 3 if self.level >= 3 else 2, floor=max(55, p - 12), last=self.last_in, octave=False)
                # each key of the roll as far from the next as the hand's roll step asks, and the whole roll within the
                # anticipation H7 counts as the chord's
                step = max(0.05, self.limits[7] * MARGIN / self.ms(n.on, n.on + 1))
                while got and step * len(got) > 0.13 + EPS:
                    got = sorted(got)[1:]
                for k, q in enumerate(sorted(got)):  # one gesture with the tune note at its top, as a rolled chord is
                    self.put(
                        'R',
                        'right',
                        n.on - step * (len(got) - k),
                        hold + step * (len(got) - k),
                        q,
                        off - 16,
                        'inner',
                        g,
                        roll=True,
                    )
                if got:
                    next(e for e in reversed(self.ev) if e['group'] == g and e['kind'] == 'tune')['roll'] = True
                self.last_in = got or self.last_in
            elif (
                how == 'single'
                and inner
                and full
                and (n.dur >= 0.95 * d and self.weight(n.on) >= 1 or n.dur >= 1.9 * d)
            ):
                got = inside(p, c, inner, floor=max(52, p - 10), last=self.last_in, octave=False)
                for q in got:
                    self.put('R', 'right', n.on, hold, q, off - 17, 'inner', g)
                self.last_in = got or self.last_in
        # a ripple that found room for no broken chord in a row is none: the tune goes alone there, or doubled as it was, and
        # the arrangement says why
        for row in f.rows:
            if row.tune['set'] == 'ripple':
                mine = {id(e) for e in self.ev if e['row'] == row.n and e['kind'] == 'again' and e['hand'] == 'R'}
                if len(mine) < 4:
                    self.ev[:] = [e for e in self.ev if id(e) not in mine]
                    row.tune['set'], row.tune['why'] = self.under_it(row), 'room'
                    said = {'single': 'alone', 'octaves': 'in octaves', 'chords': 'in chords'}[row.tune['set']]
                    self.missing.append(
                        f'bars {row.first}-{row.last}: the tune leaves no room for a ripple, so it goes {said}'
                    )

    def _till_change(self, n):
        c = self.f.chord_at(n.on)
        return (c.end - n.on) if c and c.end > n.on + EPS else n.dur

    def _below(self, p, c, n, thirds=False):
        """A sixth, else a third, below: a chord tone on a strong place, a scale step elsewhere. `thirds`: the scale's
        third below, a chord tone on a strong place or else nothing there. Under a raised note, such as the leading tone
        of a minor key, the scale has two of them, and the chord's own is played: the other rubs against the chord."""
        pcs = c.pcs if self.weight(n.on) >= 1 else self.scale(n.on)
        for pair in ((3, 4),) if thirds else ((8, 9), (3, 4), (5,), (7,)):
            found = [p - k for k in pair if (p - k) % 12 in pcs and p - k >= 52]
            if found:
                return min(found, key=lambda q: q % 12 not in c.pcs)
        return None

    def _ornament(self, i, n, p, c, off, d):
        """Ours (`turn`, grace notes): a long note on a strong place is reached from the step above or below
        it, a grace note just before it; a note of two pulses or more turns round itself in its last quarter (the
        step above, the note, the step below, the note). No mordent and no trill: both would strike the tune's note
        again at once, and the tune must sing (H1)."""
        pcs = self.scale(n.on)
        prev = self.notes[i - 1] if i > 0 else None
        if (
            n.dur >= 0.95 * d
            and self.weight(n.on) >= 1
            and (prev is None or n.on - prev.on >= 0.5)
            and n.on - 0.125 > 0
            and not self.f.protected(n.on - 0.125, scope='tune')
        ):
            q = step_above(p, pcs) if prev is None or prev.pitch + self.shift[self.row.n] <= p else step_below(p, pcs)
            self.put('R', 'right', n.on - 0.125, 0.12, q, off - 12, 'inner', orn=True)
        span = min(n.dur, self.gap(i))
        if span >= 1.4 * d and not self.f.protected(n.on + 0.75 * span, scope='tune'):
            step = 0.25 * span / 4
            for k, q in enumerate((step_above(p, pcs), p, step_below(p, pcs), p)):
                t = n.on + 0.75 * span + k * step
                self.put(
                    'R',
                    'right',
                    t,
                    step if k < 3 else n.on + span - t,
                    q,
                    off - 10 - (2 if k % 2 else 0),
                    'inner',
                    orn=True,
                )

    @staticmethod
    def under_it(row):
        """What a ripple is without its broken chord."""
        return 'single' if 'inner' not in row.tune else 'chords' if row.tune['inner'] else 'octaves'

    def _ripple(self, i, n, p, c, off, inner, group):
        """The tune on top of a running broken chord in the same hand, down from under the tune and up again. `inner`: the
        tune is struck with its lower octave and so many tones between, and the chord goes up from there. It makes way for
        the idea where the row names a place for it."""
        way = 0 if getattr(self, 'trial', False) else self.tune_goes_in(self.row)
        div = self.division(n.on, self.row.tune.get('rate', 9.5), way=way)
        end = min(n.on + self.gap(i), self._row_end(self.row))
        doubled = inner is not None
        keys = ripple_keys(p, c, doubled)
        if doubled:
            self.put('R', 'tune', n.on, n.dur, p - 12, off - 9, 'octave', group, tune=n.id)
            for q in keys[: min(inner, len(keys) - 1)]:
                self.put('R', 'right', n.on, min(n.dur, 0.25), q, off - 21, 'inner', group)
        if len(keys) < 2:
            return
        if len(keys) == 2:  # two notes going to and fro: at most two a pulse, or three where the tune goes in threes
            div = min(div, 3 if abs(self.pulse(n.on)[1] - 1.5) < EPS or way == 3 and div % 3 == 0 else 2)
        k, away = 0, self.row.n in self.places
        for t in self.grid(n.on + 0.01, min(end, n.on + 4), div, ref=n.on):
            if t < n.on + 0.05 or t >= end - 0.02 or self.f.protected(t, scope='tune') or away and self._taken('R', t):
                continue
            ch = self.f.chord_at(t)
            if ch is not c:
                new = ripple_keys(p, ch, doubled)
                c, keys = ch, new if len(new) > 1 else keys
            m = len(keys) - 1
            x = (k + (m + 1 if doubled else 0)) % (2 * m)
            q = keys[x if x <= m else 2 * m - x]
            self.put('R', 'right', t, (end - t) if end - t < 0.6 else 0.5, q, off - 22 + (2 if x == 0 else 0), 'again')
            k += 1

    # ---- runs where the tune leaves room
    def gaps(self, row):
        """[(from, to, tune note before, tune note after, how good)] where the right hand may run: the tune rests or
        holds."""
        out = []
        for i, n in enumerate(self.notes):
            if n.row != row.n:
                continue
            nxt = self.notes[i + 1] if i + 1 < len(self.notes) else None
            b = min(nxt.on if nxt else row.end, self._row_end(row))
            _, d = self.pulse(n.on)
            held, rest = b - n.on, b - n.end
            if held < 1.5 * d - EPS and rest < 0.75 * d - EPS:
                continue
            a = n.on + max(0.5 * d, 0.5)
            # a held note is heard before anything moves; after a short one the run may follow at once
            while self.ms(n.on, a) < 230 and a < n.end - EPS:
                a += 0.5 * d
            from .check import fade_of

            sing = 0.75 * (self.sec(n.end) - self.sec(n.on))
            # a long note the hand lets go of would fade before it has sung (H1): the run waits
            if n.end > a + EPS and sing > fade_of(n.pitch + self.shift[row.n]):
                a = max(a, self.sec.beat(self.sec(n.on) + sing))
            c = self.f.chord_at(n.on)
            # a note held over a change of chord: the new pedal must catch it first
            if c.end < b - 0.3 and n.end > c.end + 0.2:
                a = max(a, c.end + 0.5 * d)
            # no pedal to hold the note meanwhile: only where the tune rests
            if row.left.get('fig') == 'march' or row.pedal in ('strokes', 'dry'):
                a = max(a, n.end)
            for x, y in self._open(a, b):
                if y - x >= 0.7 * d - EPS:
                    out.append(
                        (
                            round(x, 6),
                            round(y, 6),
                            n,
                            nxt,
                            (y - x) / d + (1 if rest > 0.4 * d else 0) + (0.5 if self.weight(y) == 3 else 0),
                        )
                    )
        return out

    def _open(self, a, b):
        """The parts of [a, b) that nothing protects (a silence, a note that rings)."""
        parts = [(a, b)]
        for x, y, s in self.f.keeps:
            parts = [p for u, v in parts for p in ((u, min(v, x)), (max(u, y), v)) if p[1] > p[0] + EPS]
        return parts

    def _row_end(self, row):
        j = row.join
        return row.end - (j.get('beats', 1.0) if j.get('kind') in ('breath', 'rush_up', 'fall', 'closing') else 0)

    def fill(self, row):
        kinds = [k for k in row.fill.get('kinds', []) if k != 'none']
        # new mode: the drums' fills under a hand that runs already (`fill_left`)
        if kinds and row.tune['set'] == 'ripple' and row.fill.get('drum_fill'):
            self.fills += [
                {'run': None, 'row': row.n, 'asked': kinds[0], 'played': 'none', 'why': 'hands'}
                for _ in row.fill['spans']
            ]
            return
        # both hands are the tune's: said, never dropped silently, each place the plan names on its own; a ripple makes way
        # for the idea alone
        if kinds and row.tune['set'] in (*idea.BOTH, *(['ripple'] if set(kinds) - set(idea.KEPT) else [])):
            at = row.fill.get('at') or []
            for kind in [kinds[k % len(kinds)] for k in range(len(at))] if at else dict.fromkeys(kinds):
                self.fills.append({'run': None, 'row': row.n, 'asked': kind, 'played': 'none', 'why': 'hands'})
            self.missing.append(
                f'bars {row.first}-{row.last}: the {row.tune["set"]} takes both hands, so no {", ".join(dict.fromkeys(kinds))}'
            )
            return
        if not kinds or row.tune['set'] == 'none':
            # each run asked in a row whose tune rests has its outcome too: no tune note there for a run to join
            if kinds:
                at = row.fill.get('at') or []
                for kind in [kinds[k % len(kinds)] for k in range(len(at))] if at else dict.fromkeys(kinds):
                    self.fills.append({'run': None, 'row': row.n, 'asked': kind, 'played': 'none', 'why': 'room'})
                self.missing.append(
                    f'bars {row.first}-{row.last}: the tune rests there, so no {", ".join(dict.fromkeys(kinds))}'
                )
            return
        late = [k for k in kinds if k in idea.KEPT]  # laid once the left hand is there (`idea.play`)
        if len(late) == len(kinds):
            return
        found = [
            g
            for g in self.gaps(row)
            if not late or not any(a < g[1] - EPS and b > g[0] + EPS for a, b in self.busy['R'])
        ]
        # each place the plan names: its own kind and its own outcome (two places in one gap were one run, and a refused
        # first place shifted the kinds of the rest)
        if row.fill.get('at'):
            chosen, used = [], set()
            for k, x in enumerate(row.fill['at']):
                p, kind = self.f._place(row, x), kinds[k % len(kinds)]
                if kind in idea.KEPT:
                    continue
                # new mode, a drum fill's run: in the fill, where the tune leaves room there
                if row.fill.get('drum_fill'):
                    a, b = row.fill['spans'][k]
                    g = max(
                        (g for g in ((max(g[0], a), min(g[1], b), *g[2:]) for g in found) if g[1] - g[0] > EPS),
                        key=lambda g: (g[1] - g[0], -g[0]),
                        default=None,
                    )
                    if g is None:
                        self.fills.append({'run': None, 'row': row.n, 'asked': kind, 'played': 'none', 'why': 'room'})
                    else:
                        chosen.append((g, kind))
                    continue
                g = next((g for g in found if g[0] - 1.01 <= p < g[1]), None)
                if g is None or id(g) in used:
                    self.missing.append(
                        f'bar {self.f.bar_at(p).n}: the tune leaves no room for the run the plan names there'
                        + (' (the run before it takes it)' if g is not None else '')
                    )
                    self.fills.append({'run': None, 'row': row.n, 'asked': kind, 'played': 'none', 'why': 'room'})
                    continue
                used.add(id(g))
                chosen.append((g, kind))
            chosen.sort(key=lambda c: c[0][0])
        else:
            jump = self._row_end(row) if row.join.get('kind') in ('rush_up', 'fall', 'closing') else None
            # the join's own run follows there: no second run into it
            found = [g for g in found if jump is None or g[1] < jump - 0.3]
            want = round(row.fill.get('amount', 0.5) * len(found) + 1e-6)
            order = sorted(found, key=lambda g: (-g[4], g[0]))
            # semitones want no pedal: first the places where the note before ends with three steps or more left
            if set(kinds) == {'chromatic'}:
                order.sort(key=lambda g: self._dry_steps(row, g) < 3)
            chosen = [(g, kinds[k % len(kinds)]) for k, g in enumerate(sorted(order[:want]))]
            if not chosen:  # no gap the tune leaves for a run: the arrangement says so
                for kind in dict.fromkeys(kinds):
                    self.fills.append({'run': None, 'row': row.n, 'asked': kind, 'played': 'none', 'why': 'room'})
        for k, (g, kind) in enumerate(chosen):
            if not self._run(row, g, kind, k) and row.fill.get('at') and not row.fill.get('drum_fill'):
                self.missing.append(f'bar {self.f.bar_at(g[0]).n}: no {kind} fits between the tune notes there')

    def _take_away(self, evs):
        """Take these notes away after cleanup, but for a tone H7 needs that nothing else strikes in its chord: that one
        stays, once, as a chord tone."""
        from .check import needed

        gone = {id(e) for e in evs}
        for e in sorted(evs, key=lambda e: e['on']):
            c = self.f.chord_at(e['on'])
            if c is None or e['pitch'] % 12 not in needed(c.defining, c.third, c.tensions, self.level):
                continue
            if not any(
                id(x) not in gone and x['pitch'] % 12 == e['pitch'] % 12 and c.start - 0.13 <= x['on'] < c.end - EPS
                for x in self.ev
            ):
                gone.discard(id(e))
                e['kind'], e['prio'] = 'inner', PRIO['inner']
                e.pop('run', None)
        self.ev[:] = [e for e in self.ev if id(e) not in gone]

    def _stripped(self, own):
        """Whether cleanup's relieve (the hand model with the planning margin), run on what is laid so far, would take
        away more than a third of these notes: then the figure they make would not be left. In a plan with a design, on
        what lies within `NEAR` beats of them: conflicts further off are settled apart from these, and settling a whole
        piece's again for every figure took most of a version's time."""
        if not own:
            return False
        saved, named = list(self.ev), list(getattr(self, 'unresolved', []))
        if 'design' in self.f.plan:
            a, b = min(e['on'] for e in own) - NEAR, max(e['on'] for e in own) + NEAR
            self.ev[:] = [e for e in saved if a <= e['on'] <= b]
        try:
            # new mode: the staged resolver first, before a figure gives way
            if hasattr(self.level, 'settings'):
                from . import resolve

                resolve.run(self, [], which=''.join(sorted({e['hand'] for e in own})))
            else:
                for hand in sorted({e['hand'] for e in own}):
                    settle.relieve(self, hand, [])
            kept = {id(e) for e in self.ev}
        finally:
            self.ev[:] = saved
            if hasattr(self.level, 'settings'):
                self.unresolved = named
        return sum(id(e) not in kept for e in own) * 3 > len(own)

    def _dry_steps(self, row, g):
        """The steps a run has in a gap after the note held there ends (what a chromatic run, which waits for it, can
        use)."""
        a, b, n, nxt, _ = g
        div = self.division(
            a, row.fill.get('rate', 11 if profile.difficulty(self.level) >= 4 else 8), uneven=self.sec.bpm(a) < 110
        )
        return sum(1 for t in self.grid(a, b, div) if t >= n.end - EPS)

    def _run(self, row, g, kind, k):
        asked, mark, runs, dry, busy, hoh = (
            kind,
            len(self.ev),
            len(self.runs),
            len(self.dry),
            len(self.busy['L']),
            len(getattr(self, 'hoh', [])),
        )
        # new mode: the same run at the next slower divisions before none (a quicker hand chose one it could not keep,
        # and lost it)
        self._run_most, tries, why = None, 3 if hasattr(self.level, 'settings') else 1, None
        while tries:
            self._why, tries = None, tries - 1  # a reason of an earlier run is not this one's
            laid = self._run_kind(row, g, kind, k) is True
            if laid and not self._stripped(self.ev[mark:]):
                self.fills.append(
                    {
                        'run': len(self.runs),
                        'row': row.n,
                        'asked': asked,
                        'played': self._played,
                        **({'why': self._why} if self._played != asked and self._why else {}),
                    }
                )
                self.tag(mark, f'fill:{self._played}')
                return True
            # the hand model would take most of it away, or no run there: said
            why = why or ('hand' if laid else self._why or 'room')
            if laid or tries:
                del self.ev[mark:]  # ; what it kept for itself is free again
                del self.runs[runs:]
                del self.dry[dry:]
                del self.busy['L'][busy:]
                self.hoh = getattr(self, 'hoh', [])[:hoh]
            start, length = self.pulse(g[0])
            if self._run_div <= 3:
                break
            self._run_most = 0.99 * self._run_div / (self.sec(start + length) - self.sec(start))
        self.fills.append({'run': None, 'row': row.n, 'asked': asked, 'played': 'none', 'why': why})
        return False

    def _run_kind(self, row, g, kind, k):
        a, b, n, nxt, _ = g
        self._played = kind
        div = self.division(
            a,
            row.fill.get('rate', 11 if profile.difficulty(self.level) >= 4 else 8),
            uneven=self.sec.bpm(a) < 110,
            # two keys at a stroke, one stroke after another: the hand's chord time
            cap=min(
                [1000 / (self.limits[3] * MARGIN)] * (kind in ('octave_run', 'ladder'))
                + [self._run_most] * (self._run_most is not None),
                default=None,
            ),
        )
        self._run_div = div
        ts = self.grid(a, b, div)
        _, d = self.pulse(a)
        most = int(round(div * (3 if kind in ('cascade', 'arpeggio') else 2.5)))
        ts = ts[-most:]
        if len(ts) < 3:
            return False
        shift = self.shift[nxt.row] if nxt else self.shift[row.n]
        target = (nxt.pitch + shift) if nxt else n.pitch + shift
        here = n.pitch + self.shift[row.n]
        self._why = None
        if kind == 'hand_over_hand':
            return self._hand_over_hand(row, ts, b, n, target)
        if kind == 'ladder':
            return self._ladder(row, ts, b, n, target)
        # a bass that steps clears the pedal at every step (perform.low_clear): a run that takes the hand off the held
        # tune note waits until it has sung three quarters of its length (H1)
        if row.left.get('fig') in STEPPING and n.end > ts[0] + 0.1 and ts[0] < n.on + 0.75 * n.dur - EPS:
            ts = [t for t in ts if t >= n.on + 0.75 * n.dur - EPS]
            if len(ts) < 3:
                return False
        # semitones want no pedal, and the note held there wants one: the run waits for it to end
        if kind == 'chromatic' and n.end > ts[0] + 0.2:
            later = [t for t in ts if t >= n.end - EPS]
            if len(later) >= 3:
                ts = later
            else:
                kind, self._why = 'scale', 'pedal'
        chord = self.f.chord_at(ts[len(ts) // 2])
        # over an altered chord the steps lie too close together for the pedal
        if kind == 'scale' and any(sum((x + k) % 12 in self.scale(ts[0]) for k in range(6)) >= 5 for x in range(12)):
            kind, self._why = 'arpeggio', self._why or 'altered'
        pcs = {
            'scale': self.scale(ts[0]),
            'arpeggio': chord.core,
            'cascade': chord.core,
            'chromatic': frozenset(range(12)),
            'turn': self.scale(ts[0]),
            'echo': self.scale(ts[0]),
            'call': self.scale(ts[0]),
            'octave_run': self.scale(ts[0]),
            'ladder': self.scale(ts[0]),
        }[kind]
        if kind == 'echo' and self._echo(row, a, b, n, shift) or kind == 'call' and self._call(row, ts, b, n, shift):
            self._played = kind
            return True
        # the echo found no second line there, the call no motif or no room for its head: a scale run stands in
        if kind in ('echo', 'call'):
            self._why = 'second' if kind == 'echo' else 'motif'
        self._played = 'scale' if kind in ('echo', 'call') else kind
        if kind == 'turn':
            pcs, ts = self.scale(ts[-1]), ts[-4:]
            keys = (
                [step_above(target, pcs), target, step_below(target, pcs), target]
                if len(ts) == 4
                else [step_above(target, pcs), target, step_below(target, pcs)]
            )
            self._lay(row, ts, keys, b, -9, -5, orn=True)
            return True
        floor = max(57, self._left_top(row) + 1)
        octave = row.tune['set'] in ('octaves', 'chords', 'drive', 'shake') and (
            not nxt or self.full.get(self.notes.index(nxt), False)
        )
        if kind == 'cascade':
            start = min(101, here + 12 if here < 84 else here + 7)
            paths = {
                name: p
                for name, p in run_paths(pcs, target, len(ts), floor, 103, start=start).items()
                if name in ('down', 'over')
            }
        else:
            paths = run_paths(
                pcs,
                target,
                len(ts),
                floor,
                min(103, max(target, here) + 13),
                start=here - 12 if octave and here - 12 >= floor else here,
            )
            if octave:
                for name, p in run_paths(
                    pcs, target - 12, len(ts), floor, min(103, max(target, here) + 5), start=here
                ).items():
                    if name in ('down', 'over'):
                        paths[name + ' to the thumb'] = p
        # the held tune note sings three quarters of its length (H1): no run strikes its key before
        sings = n.on + 0.76 * n.dur
        paths = {
            k: p
            for k, p in paths.items()
            if not any(q in (here, here - 12 if octave else here) and t < sings for t, q in zip(ts, p))
        }
        if not paths:
            return False
        room = self.ms(n.on, ts[0])

        def worth(item):
            name, p = item
            first = p[0]
            away = max(0, abs(first - min(max(first, here - 12), here)) - 2)
            width = max(p) - min(p)
            s = 0.9 * away * (200 / max(120, room)) + (6 if width < 7 and len(p) > 5 else 0) + (3 if max(p) > 98 else 0)
            s += 4 if name.split()[0] in [x for x, _ in self.log[-2:]] else 0
            if n.end > ts[0] + 0.1:  # the note held there is not struck again at once, better not at all
                s += (12 if here in p[:3] else 3 if here in p else 0) + (5 if octave and here - 12 in p[:3] else 0)
            return s + self.rng.random() * 1.5

        name, keys = min(sorted(paths.items()), key=worth)
        self.log.append((name.split()[0], kind))
        while len(keys) > 3 and n.end > ts[0] + 0.1 and keys[0] in (here, here - 12 if octave else here):
            ts, keys = ts[1:], keys[1:]
        if kind == 'chromatic':
            self.dry.append((ts[0], b))
        self._lay(row, ts, keys, b, -16, -5, octaves=kind == 'octave_run')
        return True

    def _hand_over_hand(self, row, ts, b, n, target):
        """Batch 1 (ours, `sweep`, `ho_events`): the chord's arpeggio across the keyboard, the hands taking it in turns,
        up to the next note; laid only where both hands are free for its whole span: once the note held there has
        ended, outside what a join keeps or a silence, and the left hand's figure then leaves that span to it. The
        spans go into the arrangement, so that a fault in a chord it displaced is the fill's to answer first."""
        rings = (self.row.pedal or 'harmony') in ('harmony', 'held') and not any(
            ts[0] < c.start < n.end - EPS for c in self.f.chords
        )
        # the note held there ends first, or the pedal holds it through its end
        ts = [t for t in ts if t >= (n.on + 0.5 if rings else n.end) - EPS]
        if len(ts) < 5 or any(self._taken('L', t) or self._taken('R', t) or self.f.protected(t) for t in ts):
            self._why = 'room'
            return False
        chord = self.f.chord_at(ts[len(ts) // 2])
        first = self.f.chord_at(ts[0])  # in a chord's first half, nothing under the bass its figure will strike (H7)
        floor = (
            left.bass(first, left.first_low(self, row)) + 1
            if ts[0] < first.start + (first.end - first.start) / 2
            else 40
        )
        keys = tones(chord.core, max(40, floor), min(100, max(target, 72) + 2))
        below = [i for i, k in enumerate(keys) if k <= target + 2]
        if not below:
            return False
        end = below[-1]
        path = keys[max(0, end - len(ts) + 1) : end + 1]
        if len(path) < 5:
            self._why = 'room'
            return False
        ts = ts[-len(path) :]
        # a chord with tensions that begins inside, or with the first step, keeps its bass, struck by the left hand
        if any(ts[0] - EPS <= c.start < b - EPS and c.tensions for c in self.f.chords):
            self._why = 'room'
            return False
        size = 3 if self.level >= 4 else 2
        off = row.fill.get('off', 0) + row.tune.get('off', 0)
        self.runs.append((ts[0], b))
        for i, (t, q) in enumerate(zip(ts, path)):
            hand = 'R' if q >= 76 else 'L' if q <= 50 else ('L' if (i // size) % 2 == 0 else 'R')
            # new mode: the right hand ends it, as the left has its next bass to reach (for that one leap the whole run
            # was lost)
            if hand == 'L' and hasattr(self.level, 'settings') and self.ms(t, b) < 300:
                hand = 'R'
            stop = ts[i + 1] if i + 1 < len(ts) else b
            self.put(
                hand,
                'right' if hand == 'R' else 'left',
                t,
                stop - t,
                q,
                off - 14 + 10 * i / max(1, len(ts) - 1) + (2 if i % size == 0 else 0),
                'run',
                run=len(self.runs),
            )
        self.busy['L'].append((ts[0], b))
        self.hoh = getattr(self, 'hoh', []) + [{'row': row.n, 'from': round(ts[0], 6), 'to': round(b, 6)}]
        return True

    def _ladder(self, row, ts, b, n, target):
        """The chord ladder (ours, from the inventory of our pieces): two or three of the scale's tones a third apart,
        stepping together through the scale to the next note, in the right hand."""
        pcs = self.scale(ts[0])
        floor = max(57, self._left_top(row) + 1)
        tops = [q for q in range(target - 1, floor + 6, -1) if q % 12 in pcs][: len(ts)][::-1]
        if len(tops) < 3:
            self._why = 'room'
            return False
        ts = ts[-len(tops) :]
        off = row.fill.get('off', 0) + row.tune.get('off', 0)
        self.runs.append((ts[0], b))
        for j, (t, q) in enumerate(zip(ts, tops)):
            stop = ts[j + 1] if j + 1 < len(ts) else b
            g = self.gid()
            low = next((x for x in range(q - 3, q - 5, -1) if x % 12 in pcs), None)
            for x in [q] + ([low] if low and low >= floor else []):
                self.put(
                    'R', 'right', t, stop - t, x, off - 16 + 8 * j / max(1, len(ts) - 1), 'run', g, run=len(self.runs)
                )
        return True

    def _lay(self, row, ts, keys, end, v0, v1, orn=False, octaves=False):
        self.row = row
        off = row.fill.get('off', 0) + row.tune.get('off', 0)
        self.runs.append((ts[0], end))
        for j, (t, p) in enumerate(zip(ts, keys)):
            stop = ts[j + 1] if j + 1 < len(ts) else end
            g = self.gid()
            self.put(
                'R',
                'right',
                t,
                stop - t,
                p,
                off + v0 + (v1 - v0) * j / max(1, len(ts) - 1) + (2 if self.weight(t) >= 1 else 0),
                'run',
                g,
                run=len(self.runs),
                **({'orn': True} if orn else {}),
            )
            # the octave run: every note doubled an octave under it in the same hand
            if octaves and p - 12 >= 48:
                self.put(
                    'R',
                    'right',
                    t,
                    stop - t,
                    p - 12,
                    off + v0 - 3 + (v1 - v0) * j / max(1, len(ts) - 1),
                    'run',
                    g,
                    run=len(self.runs),
                )

    def _echo(self, row, a, b, n, shift):
        """The song's own second line there, else the tune's last notes an octave higher, softer."""
        got = [m for m in self.f.second if a - 0.55 <= m.on < b - 0.2 and m.part != n.part]
        if got:
            part = collections.Counter(m.part for m in got).most_common(1)[0][0]
            got = [m for m in got if m.part == part]
        line = []
        for m in got:
            if line and m.on < line[-1].on + EPS:
                continue
            line.append(m)
        if not line:
            return False
        self.row = row
        med = sorted(m.pitch for m in line)[len(line) // 2]
        up = min((0, 12, 24), key=lambda k: abs(med + k - (n.pitch + shift + 7)))
        self.runs.append((line[0].on, b))
        # the band's chords hammered on one note: here too they are chords
        stabs = len(line) >= 3 and len({m.pitch for m in line}) <= 2
        for j, m in enumerate(line):
            stop = min(b, m.on + m.dur, line[j + 1].on if j + 1 < len(line) else b)
            g, p = self.gid(), m.pitch + up
            self.put(
                'R', 'right', m.on, max(0.25, stop - m.on), p, row.tune.get('off', 0) - 13, 'run', g, run=len(self.runs)
            )
            if stabs and self.level >= 3 and (j == 0 or self.ms(line[j - 1].on, m.on) >= self.limits[3] * MARGIN):
                for q in inside(p, self.f.chord_at(m.on), 2, floor=p - 10, octave=False):
                    self.put('R', 'right', m.on, max(0.25, stop - m.on), q, row.tune.get('off', 0) - 17, 'inner', g)
        return True

    def _call(self, row, ts, b, n, shift):
        """The head of the first motif the row has, quick and high, on the chord there: the same figure answers at every
        phrase end."""
        found = self.f.motif(row)
        if found is None:
            return False
        s, (x, _, line, home) = self.f.song, found
        head = [m.pitch for m in line][:4]
        if len(head) < 3 or len(ts) < len(head):
            return False
        chord = self.f.chord_at(ts[0])
        pcs = self.scale(ts[0])
        here = n.pitch + shift
        # the figure's shape in scale steps, put on the chord tone nearest to the tune's own place
        own = sorted(p for p in range(24, 108) if p % 12 in pcs)
        src = scale_over(s.chord_at(x), home)
        steps = [
            sum(1 for p in range(min(head[0], h) + 1, max(head[0], h) + 1) if p % 12 in src)
            * (1 if h >= head[0] else -1)
            for h in head
        ]
        starts = [i for i, p in enumerate(own) if p % 12 in chord.core and here - 3 <= p <= min(100, here + 12)]
        if not starts:
            return False
        i0 = min(starts, key=lambda i: abs(own[i] - (here + 5)))
        keys = [own[max(0, min(len(own) - 1, i0 + k))] for k in steps]
        ts = ts[-len(keys) * (len(ts) // len(keys)) :]
        line = []
        for r in range(len(ts) // len(keys)):  # repeated a third higher where there is time
            line += [own[min(len(own) - 1, own.index(k) + 2 * r)] for k in keys]
        self._lay(row, ts, line, b, -14, -6)
        return True

    def _left_top(self, row):
        top = row.left.get('top')
        return pitch(top) if top is not None else 59

    # ---- the notes repeated under the tune
    def drive(self):
        arm = self.limits[3] * MARGIN
        strokes = sorted({round(e['on'], 6) for e in self.ev if e['hand'] == 'R'})
        chords = sorted({e['on'] for e in self.ev if e['hand'] == 'R' and e['kind'] in ('octave', 'inner')})
        for i, n in enumerate(self.notes):
            row = self.row = self.f.rows[n.row]
            how = row.tune['set']
            if how not in ('drive', 'shake', 'chords', 'octaves', 'restruck', 'moving_inner') or self.f.protected(
                n.on + 0.1, scope='tune'
            ):
                continue
            p, end = n.pitch + self.shift[row.n], n.on + self.gap(i)
            end = min(end, self._row_end(row))
            _, d = self.pulse(n.on)
            off = row.tune.get('off', 0)
            inner = int(row.tune.get('inner', 2)) or 2
            changes = [c.start for c in self.f.chords if n.on + 0.3 < c.start < min(end, n.end) - 0.3]
            spots = (
                self.grid(n.on + 0.05, end - 0.05, 3 if abs(d - 1.5) < EPS else 2)
                if how in ('drive', 'shake', 'restruck', 'moving_inner')
                else [t for t in changes]
            )
            for t in spots:
                if (
                    any(a - 0.3 * d < t < b for a, b in self.runs)
                    or self.f.protected(t, scope='tune')
                    or self._taken('R', t)
                ):
                    continue
                k = bisect.bisect_left(chords, t - 1e-6)
                if (k > 0 and self.ms(chords[k - 1], t) < arm) or (k < len(chords) and self.ms(t, chords[k]) < arm):
                    continue
                j = bisect.bisect_left(strokes, t - 1e-6)
                if j < len(strokes) and abs(strokes[j] - t) < 1e-3:
                    continue
                if j < len(strokes) and self.ms(t, strokes[j]) < self.limits[1] * MARGIN:
                    continue
                if how == 'moving_inner':  # one voice inside the octave, moving by the chord's tones
                    ch = self.f.chord_at(t)
                    was = (
                        self._inner_last
                        if getattr(self, '_inner_last', None) and p - 12 < self._inner_last < p
                        else p - 5
                    )
                    options = [q for q in tones(ch.core, p - 10, p - 2) if q != was]
                    if not options:
                        continue
                    q = min(options, key=lambda q: (abs(q - was), q))
                    self._inner_last = q
                    self.put(
                        'R',
                        'right',
                        t,
                        min(0.45 * d, end - t),
                        q,
                        off - 20 + (2 if self.weight(t) >= 1 else 0),
                        'again',
                        gate=0.85,
                    )
                    continue
                got = inside(
                    p,
                    self.f.chord_at(t),
                    2 if how == 'restruck' else inner,
                    last=self.last_in,
                    **({'floor': max(52, p - 9), 'octave': False} if how == 'restruck' else {}),
                )
                if not got:
                    continue
                chords.insert(k, t)
                late = how not in ('drive', 'shake', 'restruck')
                self.chord(
                    'R',
                    'right',
                    t,
                    min(0.45 * d if not late else 1.5, end - t),
                    got,
                    off
                    + (-29 if not late else -20)
                    + (2 if self.weight(t) >= 1 else 0)
                    + (3 if self.level == 5 else 0),
                    'again' if not late else 'inner',
                    gate=0.85,
                )
            # under every note where a pace is named, else under the held ones
            paced = 'rate' in row.tune
            if how == 'shake' and (paced or end - n.on >= 1.5 * d) and self.full.get(i):
                div = self.division(n.on, row.tune.get('rate', 11))
                eighths = {round(t, 4) for t in spots} | {round(n.on, 4)}
                if div >= 4 or div == 3 and self.threes(n.on):
                    for t in self.grid(n.on + 0.05, min(end, n.on + 4 * d) - 0.05, div if paced else 4):
                        if (
                            round(t, 4) in eighths
                            or any(a - 0.3 * d < t < b for a, b in self.runs)
                            or self.f.protected(t, scope='tune')
                            or self._taken('R', t)
                        ):
                            continue
                        self.put('R', 'right', t, 0.25, p - 12, off - 27, 'again', gate=0.8)

    def complete_chords(self, after=False):
        """A chord whose third, seventh or altered tone nobody plays gets it: under a tune note that has room, else in
        the left hand's middle. `after`: once more after cleanup, for the chords with tensions only, on what cleanup
        left, a missing tone of any kind may join a left-hand stroke: what cleanup took or moved is given here, where
        nothing takes it away again."""
        from .check import chord_members, playable

        gone = self._relieved() if not after else set()  # what cleanup's relieve will take away is not had either
        for c0 in self.f.chords:
            if after and not c0.tensions:
                continue
            # the span that can be played: after a stop the song keeps
            span = playable(c0.start, c0.end, self.f.keeps)
            if span is None:
                continue
            c = copy.copy(c0)
            c.start, c.end = span
            _, d = self.pulse(c.start)
            if not c.tensions and c.end - c.start < 0.95 * d:  # a chord with tensions however short
                continue
            row = self.row = self.f.row_at(c.start)
            if (
                row.piece
                and not (row.piece == 'vamp' and hasattr(self.level, 'settings'))
                or not c.tensions
                and self.f.protected(c.start)
            ):
                continue  # (new mode: a resting tune's vamp is the song's own chords, H7's too)
            here = [
                e
                for e in self.ev
                if c.start - EPS <= e['on'] < c.end - EPS
                or (e['voice'] == 'tune' and e['on'] < c.start < e['on'] + e['dur'] - 0.2)
            ]
            # those a member can sound under
            tunes = [
                t
                for t in self.ev
                if t['kind'] == 'tune' and t['on'] - EPS < c.end and t['on'] + t['dur'] - EPS > c.start - 0.13
            ]
            # H7's own count: attacks inside the chord, not a note held over into it, nor what tidy or relieve will take
            # away
            counted = [
                e for e in chord_members(self.ev, c.start, c.end) if not self._doomed(e, tunes) and id(e) not in gone
            ]
            have = {e['pitch'] % 12 for e in counted}
            have |= {p % 12 for t, ps in self.to_write if c.start - EPS <= t < c.end - EPS for p in ps}
            lack = [p for p in sorted(c.defining if self.level >= 3 else c.third) if p not in have]
            lack += [p for p in sorted(c.tensions) if p not in have and p not in lack]  # every written tension sounds
            if not lack or not here:
                continue
            # a chord with tensions under a tune note held over its start too, struck at the chord (a short G9)
            tune = sorted(
                (
                    e
                    for e in here
                    if e['kind'] == 'tune'
                    and e['hand'] == 'R'
                    and (e['on'] >= c.start - EPS or c.tensions and e['on'] < c.start)
                ),
                key=lambda e: (-self.weight(max(e['on'], c.start)) - min(2, e['dur']), e['on']),
            )
            busy = sorted({round(self.sec(e['on']), 4) for e in self.ev if e['hand'] == 'R'})

            # a window of the hand model's 'rate' (a second from any stroke) holding this one is over the attacks the
            # setting allows: once a tone joins a tune note, that window counts
            def crowded(x):
                s0 = self.sec(x)
                for i in range(bisect.bisect_right(busy, s0 - 1.015 + 1e-6), bisect.bisect_right(busy, s0 + 1e-6)):
                    if bisect.bisect_left(busy, busy[i] + 1.015 - 1e-6) - i > self.limits[0]:
                        return True
                return False

            # a stroke of the right hand closer than the hand model's 'next' to it: the tune's own speed is the song's,
            # but not once a tone joins it (settle.own)
            def hurried(x):
                return any(
                    EPS < abs(e['on'] - x) < 1 and self.ms(min(e['on'], x), max(e['on'], x)) < self.limits[1] * MARGIN
                    for e in self.ev
                    if e['hand'] == 'R'
                )

            # a note added under such a tune note would be taken away again; for a jazz chord every tune note is tried,
            # the hand model judging
            tune = [t for t in tune if c.tensions or not crowded(t['on']) and not hurried(t['on'])]
            for pc in lack[: 2 + len(c.tensions)]:
                done = False
                for t in tune:
                    mates = [e['pitch'] for e in self.ev if e['group'] == t['group']]
                    # under the note, or between it and its doubling above
                    top = t['cover'][0] if t.get('cover') else t['pitch']
                    q = next(
                        (
                            q
                            for q in range(top - 3, top - 12, -1)
                            if q % 12 == pc
                            and q >= 50
                            and all(abs(q - m) > 2 for m in mates)
                            and not any(abs(q - m) in (1, 13) for m in mates)
                        ),
                        None,
                    )
                    at = max(t['on'], c.start)  # under a held note, a stroke of its own at the chord's start
                    own = (
                        t['group']
                        if at == t['on']
                        else next(
                            (
                                e['group']
                                for e in self.ev
                                if e['hand'] == 'R' and abs(e['on'] - at) < EPS and e['kind'] == 'inner'
                            ),
                            None,
                        )
                    )
                    others = [
                        e['on']
                        for e in self.ev
                        if e['hand'] == 'R'
                        and abs(e['on'] - at) > EPS
                        and abs(e['on'] - at) < 2
                        and e['kind'] in ('octave', 'inner', 'again')
                    ]
                    near_run = any(a - 0.3 < at < b for a, b in self.runs)
                    if (
                        q is None
                        or len(mates) >= 4
                        or near_run
                        or any(self.ms(min(o, at), max(o, at)) < self.limits[3] * MARGIN for o in others)
                    ):
                        continue
                    before = self._near('R', at)
                    added = self.put(
                        'R',
                        'right',
                        at,
                        min(t['on'] + t['dur'], c.end) - at,
                        q,
                        row.tune.get('off', 0) - 18,
                        'inner',
                        own,
                    )
                    if added is not None and self._worse('R', at, before):  # the hand model would take it away again
                        self._drop(added)
                        continue
                    done = added is not None
                    break
                if not done:
                    low = [e for e in here if e['hand'] == 'L']
                    # new mode: never in a stop the band makes
                    spots = [
                        t
                        for t in self.grid(c.start + 0.3 * d, c.end, 2)
                        if not self._taken('L', t)
                        and not (hasattr(self.level, 'settings') and self.f.protected(t, scope='all'))
                        and all(
                            self.ms(min(e['on'], t), max(e['on'], t)) >= self.limits[3] * MARGIN
                            for e in self.ev
                            if e['hand'] == 'L' and abs(e['on'] - t) < 2 and abs(e['on'] - t) > 1e-3
                        )
                    ]
                    top = min([e['pitch'] for e in here if e['hand'] == 'R'] or [72]) - 2
                    q = next((q for q in range(min(62, top), 47, -1) if q % 12 == pc), None)
                    if spots and q is not None:
                        t = spots[0]
                        mates = [e['pitch'] for e in low if abs(e['on'] - t) < 1e-3]
                        if all(abs(q - m) <= 12 and abs(q - m) > 2 for m in mates):
                            before = self._near('L', t)
                            added = self.put('L', 'left', t, c.end - t, q, row.left.get('off', 0) - 19, 'mid')
                            done = added is not None
                            if done and self._worse('L', t, before):  # the hand model would take it away again
                                self._drop(added)
                                done = False
                if not done:
                    done = self._in_the_figure(c, pc, here)
                if not done:
                    done = self._in_a_rest(c, pc, here, row)
                if not done and (pc in c.tensions or after):
                    done = self._into_a_stroke(c, pc, row)
                if not done and row.tune.get('set') in ('tenor', 'left'):
                    done = self._above_the_tune(c, pc, row)
                # no hand has time for one more stroke
                if not done and (self.level <= 2 or profile.difficulty(self.level) <= 2):
                    self._with_the_bass(c, pc, here, row)
                if (
                    not done
                    and hasattr(self.level, 'settings')
                    and all(e['pitch'] % 12 != pc for e in chord_members(self.ev, c.start, c.end))
                ):
                    # new mode, whose cards fill the right hand: the last places
                    self._in_an_inner(c, pc) or self._into_the_right_hand(c, pc, row)

    def _relieved(self):
        """The notes cleanup's relieve (the hand model with the planning margin) would take away from what is laid so
        far: a grip the hand cannot reach in time gives its chord nothing."""
        saved, named = list(self.ev), list(getattr(self, 'unresolved', []))
        try:
            # new mode: the staged resolver, as cleanup runs it (the same function everywhere)
            if hasattr(self.level, 'settings'):
                from . import resolve

                resolve.run(self, [])
            else:
                for hand in 'RL':
                    settle.relieve(self, hand, [])
            kept = {id(e) for e in self.ev}
        finally:
            self.ev[:] = saved
            if hasattr(self.level, 'settings'):
                self.unresolved = named
        return {id(e) for e in saved} - kept

    def _doomed(self, e, tunes=None):
        """Whether cleanup's tidy (settle.tidy) will take this note away: struck in a silence the song keeps, a short
        stroke a stop swallows at once, or a middle note a semitone or a ninth from the tune sounding where it is
        struck. `tunes`: the tune notes that can sound where `e` is struck (all of them if not given);
        complete_chords gives those overlapping the chord, the same answer for its members without reading every
        event again."""
        if e['voice'] == 'tune' or e['kind'] == 'written':
            return False
        keeps = [(a, b) for a, b, s in self.f.keeps if s == 'all']
        if any(a - EPS <= e['on'] < b - EPS for a, b in keeps):
            return True
        end = min([e['on'] + e['dur']] + [a for a, b in keeps if e['on'] < a - EPS < e['on'] + e['dur'] - EPS])
        if (
            end - e['on'] < 0.3
            and any(abs(end - a) < EPS for a, _ in keeps)
            and e['kind'] not in ('bass1', 'hit')
            and not e.get('pair')
        ):
            return True
        return (
            e['voice'] in ('right', 'left')
            and e['kind'] in ('mid', 'inner', 'again', 'approach', 'up', 'second', 'counter')
            and any(
                t['kind'] == 'tune'
                and t['on'] - EPS <= e['on'] < t['on'] + t['dur'] - EPS
                and abs(t['pitch'] - e['pitch']) in (1, 13)
                for t in (self.ev if tunes is None else tunes)
            )
        )

    def _in_the_figure(self, c, pc, here):
        """A tone the chord lacks takes the place of one the left hand's figure strikes twice in it, the later one,
        moved by a third at most: the figure keeps its shape and the chord its tone."""
        from .check import CLASH, clear_low
        from .check import needed

        low = [e for e in here if e['hand'] == 'L' and c.start - EPS <= e['on'] < c.end - EPS]
        # a tone struck twice, or one H7 does not need that is not the bass (the fifth; a written tension is needed)
        needs = needed(c.defining, c.third, c.tensions, self.level)
        twice = [
            e
            for e in low
            if e['kind'] in ('mid', 'again')
            and e['on'] > c.start + EPS
            and (sum(x['pitch'] % 12 == e['pitch'] % 12 for x in low) >= 2 or e['pitch'] % 12 not in needs | {c.bass})
        ]
        # the upper note of an open fifth struck with the bass (the drone's)
        first = [e for e in low if abs(e['on'] - c.start) < EPS and e['kind'] != 'written']
        if len(first) == 2 and first[1 if first[1]['pitch'] > first[0]['pitch'] else 0]['pitch'] % 12 not in needs | {
            c.bass
        }:
            twice.append(max(first, key=lambda e: e['pitch']))
        for e in sorted(twice, key=lambda e: -e['on']):
            near = sorted(
                (q for q in range(e['pitch'] - 4, e['pitch'] + 5) if q % 12 == pc), key=lambda q: abs(q - e['pitch'])
            )
            mates = [x['pitch'] for x in low if abs(x['on'] - e['on']) < EPS and x is not e]
            sounding = [
                x['pitch'] for x in self.ev if x['voice'] == 'tune' and x['on'] <= e['on'] + EPS < x['on'] + x['dur']
            ]
            for q in near:
                if (
                    any(abs(q - m) in CLASH for m in sounding)
                    or (sounding and q >= min(sounding) - 1)
                    or any(abs(q - m) < 3 for m in mates)
                ):
                    continue
                if not clear_low(mates + [q]):
                    continue
                before, was = self._breaks_near('L', e['on']), e['pitch']
                e['pitch'] = q
                if self._breaks_near('L', e['on']) - before:  # the hand model would break there: as it was
                    e['pitch'] = was
                    continue
                return True
        return False

    def _in_an_inner(self, c, pc):
        """New mode: a tone the chord lacks takes the place of an inner tone of the right hand's that the chord does not
        need, or strikes twice: the nearest such key inside its stroke, on its side of the tune, clear of it and of
        the stroke's other keys, kept only where the hand model finds nothing worse. A Bb13 of two beats before the
        band's stop had its root under the tune in both strokes and lacked its ninth and thirteenth, with no place
        left in either hand (a city-pop song none of the rules had met)."""
        from .check import CLASH, chord_members, needed

        needs = needed(c.defining, c.third, c.tensions, self.level)
        struck = collections.Counter(e['pitch'] % 12 for e in chord_members(self.ev, c.start, c.end))
        right = [e for e in self.ev if e['hand'] == 'R' and c.start - 4 <= e['on'] < c.end - EPS]
        spare = [
            e
            for e in right
            if e['on'] >= c.start - EPS
            and (e['kind'] in ('inner', 'again', 'up', 'mid') or e.get('card') == 'hit')
            and e.get('card') != 'riff'
            and not e.get('piece')
            and (e['pitch'] % 12 not in needs or struck[e['pitch'] % 12] >= 2)
        ]
        width = getattr(self.limits, 'width', 12)
        for e in sorted(spare, key=lambda e: (e['pitch'] % 12 in needs, -e['on'], e['pitch'])):
            was, t = e['pitch'], e['on']
            mates = [x['pitch'] for x in right if x is not e and abs(x['on'] - t) < EPS]
            held = {x['pitch'] for x in right if x is not e and x['on'] <= t + EPS < x['on'] + x['dur']}
            tune = [x['pitch'] for x in self.ev if x['voice'] == 'tune' and x['on'] <= t + EPS < x['on'] + x['dur']]
            lo, hi = max(mates or [was]) - width, min(mates or [was]) + width
            for q in sorted(
                (q for q in range(max(lo, was - 11, 50), min(hi, was + 11) + 1) if q % 12 == pc),
                key=lambda q: (abs(q - was), q),
            ):
                if (
                    any(abs(q - m) < 2 for m in mates)
                    or q in held
                    or any(abs(q - m) in CLASH or (q > m) != (was > m) for m in tune)
                ):
                    continue
                before = self._near('R', t)
                e['pitch'] = q
                if self._worse('R', t, before):
                    e['pitch'] = was
                    continue
                return True
        return False

    def _into_the_right_hand(self, c, pc, row):
        """New mode: a tone the chord lacks joins a stroke the right hand makes in the chord, the strongest place first:
        on the far side of the tune from where it sounds free (under a tune on top, over one below), a whole step or
        more from the stroke's other keys, within the hand, kept only where the hand model finds nothing worse. As
        `_into_a_stroke` does in the left hand."""
        from .check import CLASH

        strokes = collections.defaultdict(list)
        for e in self.ev:
            if (
                e['hand'] == 'R'
                and c.start - EPS <= e['on'] < c.end - EPS
                and e['kind'] != 'run'
                and not any(e.get(k) for k in ('piece', 'orn', 'roll'))
            ):
                strokes[round(e['on'], 4)].append(e)
        width = getattr(self.limits, 'width', 12)
        for t, g in sorted(strokes.items(), key=lambda x: (-self.weight(x[0]), x[0])):
            mates = [e['pitch'] for e in g]
            if len(mates) >= 5 or self.f.protected(t, scope='all'):
                continue
            held = {
                x['pitch'] for x in self.ev if x['hand'] == 'R' and x['on'] < t - EPS < x['on'] + x['dur'] - 2 * EPS
            }
            tune = [x['pitch'] for x in self.ev if x['voice'] == 'tune' and x['on'] <= t + EPS < x['on'] + x['dur']]
            top = max(mates)
            places = [
                q
                for q in range(max(top - width, 50), min(mates) + width + 1)
                if q % 12 == pc
                and q not in held
                and all(abs(q - m) >= 2 for m in mates)
                and not any(abs(q - m) in CLASH or (q > m) == (m >= top) for m in tune)
            ]
            for q in sorted(
                places, key=lambda q: (any(abs(q - m) < 3 for m in mates), abs(q - sum(mates) / len(mates)), q)
            ):
                before = self._near('R', t)
                added = self.put(
                    'R',
                    'right',
                    g[0]['on'],
                    max(0.1, min(min(e['dur'] for e in g), c.end - t)),
                    q,
                    row.tune.get('off', 0) - 18,
                    'inner',
                    g[0]['group'],
                )
                if added is not None and not self._worse('R', t, before):
                    return True
                if added is not None:
                    self._drop(added)
        return False

    def _into_a_stroke(self, c, pc, row):
        """A written tension nothing else gives joins a stroke the left hand already strikes in the chord, the latest
        first: within the stroke's octave, clear of the low limits and of the tune sounding with it, kept only where
        the hand model finds no new break."""
        from .check import CLASH, LOW_LIMIT

        groups = {}
        for e in self.ev:
            if e['hand'] == 'L' and c.start - EPS <= e['on'] < c.end - EPS:
                groups.setdefault(e['group'], []).append(e)
        for g in sorted(groups.values(), key=lambda g: -g[0]['on']):
            ps = sorted(e['pitch'] for e in g)
            t = g[0]['on']
            tune = [x['pitch'] for x in self.ev if x['voice'] == 'tune' and x['on'] <= t + EPS < x['on'] + x['dur']]
            for q in sorted((q for q in range(ps[0] + 3, ps[0] + 13) if q % 12 == pc), key=lambda q: abs(q - ps[-1])):
                near = sorted(ps + [q])
                if (
                    len(near) > 4
                    or any(abs(q - p) < 2 for p in ps)
                    or any(abs(q - m) in CLASH for m in tune)
                    or (tune and q >= min(tune) - 1)
                    or any(a < LOW_LIMIT.get(b - a, 0) for a, b in zip(near, near[1:]))
                ):
                    continue
                before = self._near('L', t)
                added = self.put(
                    'L',
                    'left',
                    t,
                    max(0.1, min(g[0]['dur'], c.end - t)),
                    q,
                    row.left.get('off', 0) - 16,
                    'mid',
                    g[0]['group'],
                )
                if added is not None and not self._worse('L', t, before):
                    return True
                if added is not None:
                    self._drop(added)
        return False

    def _above_the_tune(self, c, pc, row):
        """Where the tune lies in the middle (tenor) or the left hand has it, the right hand plays over it: a tone the
        chord lacks goes there, within an octave over the tune note struck at the chord's first attack, clear of
        clashes with it, kept only where the hand model finds no new break (Linen at 3, bar 60, its third with no
        room under a low tune before the song's silence)."""
        from .check import CLASH

        tune = sorted(
            (x for x in self.ev if x['voice'] == 'tune' and c.start - EPS <= x['on'] < c.end - EPS),
            key=lambda x: x['on'],
        )
        if not tune:
            return False
        t, top = tune[0]['on'], max(x['pitch'] for x in tune if abs(x['on'] - tune[0]['on']) < EPS)
        q = next(
            (
                q
                for q in range(top + 3, top + 13)
                if q % 12 == pc
                and not any(abs(q - x['pitch']) in CLASH for x in self.ev if x['on'] <= t + EPS < x['on'] + x['dur'])
            ),
            None,
        )
        if q is None or q > 96:
            return False
        before = self._breaks_near('R', t)
        added = self.put(
            'R',
            'right',
            t,
            max(0.1, min(c.end, tune[0]['on'] + tune[0]['dur']) - t),
            q,
            row.tune.get('off', 0) - 18,
            'inner',
        )
        if added is not None and self._breaks_near('R', t) - before:
            self._drop(added)
            return False
        return added is not None

    def _in_a_rest(self, c, pc, here, row):
        """Where the tune rests in the chord, the right hand gives the tone it lacks, softly, under where the tune goes
        next."""
        from .check import CLASH

        tune = sorted((x for x in self.ev if x['voice'] == 'tune'), key=lambda x: x['on'])
        _, d = self.pulse(c.start)
        for t in self.grid(c.start, c.end - 0.5 * d + EPS, 2):
            if (
                any(x['hand'] == 'R' and x['on'] <= t + EPS < x['on'] + x['dur'] - EPS for x in self.ev)
                or self.f.protected(t)
                or self._taken('R', t)
            ):
                continue
            nxt = next((x['pitch'] for x in tune if x['on'] > t), None) or 72
            q = next((q for q in range(nxt - 3, nxt - 13, -1) if q % 12 == pc and q >= 55), None)
            left_top = max(
                [x['pitch'] for x in here if x['hand'] == 'L' and x['on'] <= t + EPS < x['on'] + x['dur']] or [0]
            )
            if (
                q is None
                or q <= left_top + 2
                or any(abs(q - x['pitch']) in CLASH for x in self.ev if x['on'] <= t + EPS < x['on'] + x['dur'])
            ):
                continue
            before = self._breaks_near('R', t)
            added = self.put('R', 'right', t, min(c.end - t, 2 * d), q, row.tune.get('off', 0) - 19, 'inner')
            if added is not None and self._breaks_near('R', t) - before:  # the hand model would take it away again
                self._drop(added)
                continue
            return added is not None
        return False

    def _breaks_near(self, hand, t):
        """What the hand model (the planning margin) finds two beats and a half either side of t: what cleanup's relieve
        would take away there."""
        from . import hands

        gs = settle.build(self, hand, [])
        window = [g for g, _ in gs if t - 2.5 <= g['beat'] <= t + 2.5]
        return {
            (kind, beat)
            for kind, beat, _ in hands.judge(window, self.level, MARGIN, limits=self.limits)[0]
            if kind != 'own move'
        }

    def _near(self, hand, t):
        """What the hand model (the planning margin) finds two beats and a half either side of t: in legacy mode its
        breaks, as `_breaks_near`; in new mode each break with how many times the limit it is (chord completion's
        check)."""
        from . import hands

        gs = settle.build(self, hand, [])
        window = [g for g, _ in gs if t - 2.5 <= g['beat'] <= t + 2.5]
        found = [
            (k, b, r) for k, b, r in hands.judge(window, self.level, MARGIN, limits=self.limits)[0] if k != 'own move'
        ]
        return {(k, b): r for k, b, r in found} if hasattr(self.level, 'settings') else {(k, b) for k, b, _ in found}

    def _worse(self, hand, t, before):
        """Whether what was just laid at t makes the hand model's verdict worse (`before`, from `_near`): in legacy mode
        a break it did not have; in new mode also a break grown, or any break of the stroke at t itself, which is no
        place for a tone the resolver may not take away (a third under a sixteenth of the tune, beside an inner tone
        already breaking)."""
        after = self._near(hand, t)
        if not hasattr(self.level, 'settings'):
            return bool(after - before)
        return any(k not in before or r > before[k] + 1e-9 for k, r in after.items()) or any(
            abs(b - t) < 1e-6 for _, b in after
        )

    def _drop(self, e):
        del self.ev[next(k for k, x in enumerate(self.ev) if x is e)]

    def _with_the_bass(self, c, pc, here, row):
        """At settings 1 and 2, where neither hand has time for one more stroke, a chord's missing third goes with its
        bass, in the same stroke: the bass raised by octaves until the interval stands clear of the low limits
        (check.LOW_LIMIT) and stays a bass (at most A3), the tone above it within the octave, clear of the tune that
        sounds with it."""
        from .check import CLASH, LOW_LIMIT

        at = [e for e in here if e['hand'] == 'L' and abs(e['on'] - c.start) < EPS]
        if len(at) != 1 or at[0]['kind'] not in ('bass1', 'bass') or at[0]['pitch'] % 12 != c.bass:
            return
        e = at[0]
        iv = (pc - c.bass) % 12
        if iv < 3:
            return
        b = e['pitch']
        raised = b
        while raised < LOW_LIMIT.get(iv, 0):
            raised += 12
        # a tenth over the bass where it stands, else the bass raised (3/8 at 1, fast)
        ways = ([(b, b + iv + 12)] if b >= LOW_LIMIT.get(iv + 12, 0) else []) + [(raised, raised + iv)]
        tune = [x['pitch'] for x in self.ev if x['voice'] == 'tune' and x['on'] <= c.start + EPS < x['on'] + x['dur']]
        lowest_r = min(
            [x['pitch'] for x in self.ev if x['hand'] == 'R' and abs(x['on'] - c.start) < EPS] + tune + [128]
        )
        half = c.start + (c.end - c.start) / 2
        from . import hands  # the hand must manage it where it stands: else the next way, or as it was

        for b, q in ways:
            if b > 57 or q >= lowest_r - 1 or any(abs(q - m) in CLASH for m in tune):
                continue
            # raised, the bass is still the lowest note of the chord's first half (H7; a boogie line under it)
            if any(
                x['hand'] == 'L' and x is not e and c.start - EPS <= x['on'] < half - EPS and x['pitch'] < b
                for x in self.ev
            ):
                continue
            was = e['pitch']
            e['pitch'] = b
            added = self.put('L', 'left', c.start, e['dur'], q, e['off'] - 12, 'mid', e['group'])
            gs = settle.build(self, 'L', [])
            i = next((k for k, (g, evs) in enumerate(gs) if any(x is e for x in evs)), None)
            window = [g for g, _ in gs[max(0, i - 4) : i + 5]] if i is not None else []
            if window and not any(
                c.start - 2 <= beat <= c.end + EPS
                for kind, beat, _ in hands.judge(window, self.level, MARGIN, limits=self.limits)[0]
                if kind != 'own move'
            ):
                return
            e['pitch'] = was
            if added is not None:
                del self.ev[next(k for k, x in enumerate(self.ev) if x is added)]

    def _taken(self, hand, t):
        return any(a - EPS <= t < b - EPS for a, b in self.busy[hand])

    # ---- all of it
    def tag(self, mark, tech):
        """Every event laid since `mark` carries the technique that wrote it (what was asked and what was played); an
        inner technique that tagged its own first keeps its name."""
        for e in self.ev[mark:]:
            e.setdefault('tech', tech)

    def run(self):
        f = self.f
        new = hasattr(self.level, 'settings')
        if new:
            from . import borrow
        for row in f.rows:
            self.complete(row)
            # the song's drum fills place the row's runs; a locked row's parts are those it took
            if new:
                row.pin = borrow.pin(row)
                borrow.fills(self, row)
        self.lay_tune()
        for row in f.rows:  # what takes a place over says so before anything is laid there
            self.row = row
            pieces.reserve(self, row)
        for row in f.rows:
            idea.reserve(self, row)
        mark = len(self.ev)
        self.play_tune()
        for e in self.ev[mark:]:
            e.setdefault('tech', 'tune' if e['kind'] == 'tune' else f'tune:{f.rows[e["row"]].tune["set"]}')
        for row in f.rows:
            self.row = row
            mark = len(self.ev)
            pieces.motifs(self, row)
            self.tag(mark, 'motif')
            mark = len(self.ev)
            self.fill(row)
            if new:
                borrow.mark_fills(self, row, mark)
        mark = len(self.ev)
        self.drive()
        for e in self.ev[mark:]:
            e.setdefault('tech', f'tune:{f.rows[e["row"]].tune["set"]}')
        # new mode: the song's parts in the right hand, before the left hand and the joins (4.3)
        if hasattr(self.level, 'settings'):
            from . import borrow

            for row in f.rows:
                self.row = row
                borrow.play(self, row)
        for row in f.rows:
            self.row = row
            mark = len(self.ev)
            if row.piece:
                pieces.play(self, row)
                self.tag(mark, f'piece:{row.piece}')
            elif row.tune['set'] in ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale'):
                sung = any(n.row == row.n for n in self.notes)  # (where the tune rests the left hand plays its figure)
                if sung and row.left.get('fig', 'none') != 'none':  # a figure asked beside it: no hand for it, said
                    self.missing.append(
                        f'bars {row.first}-{row.last}: the {row.tune["set"]} takes both hands, so no {row.left["fig"]}'
                    )
                if new and getattr(self, 'variants', True):  # and a part of the song named for the left hand
                    from . import variants

                    variants.record(row, None, None, f'the tune setting {row.tune["set"]} places both hands')
                pieces.both_hands(self, row)
                for e in self.ev[mark:]:
                    e.setdefault('tech', 'tune' if e['kind'] == 'tune' else f'tune:{row.tune["set"]}')
            else:
                left.play(self, row)
                if hasattr(self.level, 'settings'):  # new mode: the drums' fills the right hand had no room for
                    mark = len(self.ev)
                    borrow.fill_left(self, row)
                    for e in self.ev:
                        if e.get('card') == 'drum_fill' and e['hand'] == 'L':
                            e.setdefault('tech', 'card:drum_fill')
                idea.play(self, row)
                left.together(self, row)
        if hasattr(self.level, 'settings'):  # the hits' left half, paired with what the left hand plays
            from . import borrow

            mark = len(self.ev)
            borrow.pair_hits(self)
            self.tag(mark, 'card:hit')
        mark = len(self.ev)
        self.complete_chords()
        self.tag(mark, 'complete')
        for row in f.rows:
            self.row = row
            mark = len(self.ev)
            pieces.join(self, row)
            self.tag(mark, f'join:{row.join.get("kind", "none")}')
        mark = len(self.ev)
        self.complete_chords()  # a join may have taken the only third away
        self.tag(mark, 'complete')
        for row in f.rows:
            self.row = row
            mark = len(self.ev)
            pieces.written(self, row)
            self.tag(mark, 'written')
        self.to_write = []
        if not getattr(self, 'trial', False):
            mark = len(self.ev)
            self.breaths()
            self.tag(mark, 'breath')
        out = settle.settle(self)
        self._drop_fragments()
        # a chord with tensions still lacking a tone: given on what cleanup left, judged by the hand model, and only
        # where it makes no minor ninth
        if not getattr(self, 'trial', False):
            mark, snap = len(self.ev), {id(e): e['pitch'] for e in self.ev}
            self.complete_chords(after=True)
            self._no_new_ninths(snap)
            self.tag(mark, 'complete')
            self.ev.sort(key=lambda e: (e['on'], e['pitch']))
            pieces.unplayed(self)
        return out

    def _no_new_ninths(self, snap):
        """What the pass after cleanup added or moved (against `snap`, {id: pitch} before it) that makes a minor ninth
        with another accompaniment voice sounding with it, in a chord with tensions, is undone
        (`settle.clear_ninths`' rule, a written b9 over a dominant's root excepted): cleanup's own pass has run, and
        a voice moved now would ring on into the next chord (H9)."""
        for e in [e for e in self.ev if snap.get(id(e)) != e['pitch']]:
            c = self.f.chord_at(e['on'])
            if c is None or not c.tensions or e['voice'] in ('tune', 'motif'):
                continue
            b9 = (c.root + 4) % 12 in c.pcs and (c.root + 10) % 12 in c.pcs and (c.root + 1) % 12 in c.tensions
            ring = [
                x
                for x in self.ev
                if x is not e
                and x['voice'] not in ('tune', 'motif')
                and x['kind'] != 'tune'
                and x['on'] < e['on'] + e['dur'] - EPS
                and x['on'] + x['dur'] > e['on'] + EPS
            ]
            if any(
                abs(x['pitch'] - e['pitch']) == 13 and not (b9 and min(x['pitch'], e['pitch']) % 12 == c.root)
                for x in ring
            ):
                if id(e) in snap:
                    e['pitch'] = snap[id(e)]
                else:
                    self._drop(e)

    def _drop_fragments(self):
        """A run that cleanup has cut until it is no longer its kind of run (its card's pattern, `cards.check`) is no
        run: what is left of it goes, and the arrangement says the hand could not keep it."""
        from .cards import check

        for x in self.fills:
            if x.get('run') is None or x['played'] not in (
                'scale',
                'arpeggio',
                'cascade',
                'chromatic',
                'octave_run',
                'hand_over_hand',
                'ladder',
                *idea.KEPT,
            ):
                continue
            mine = [e for e in self.ev if e.get('run') == x['run'] and e['kind'] == 'run']
            # (an idea with a note missing is another one)
            if len(mine) < x.get('laid', 0) or not check('fill', x['played'], mine, {}):
                self._take_away(mine)
                # its span stays on record: the left hand left it, and a fault there is the fill's to answer (the repair
                # takes the fill away first)
                if x['played'] == 'hand_over_hand':
                    for h in getattr(self, 'hoh', []):
                        if h['row'] == x['row']:
                            h['taken away'] = True
                x.update(played='none', why='hand', run=None)
        # so is a texture of the tune that cleanup left without its pattern: its own notes go (a tone H7 needs stays),
        # and the row says the hand could not keep it
        for row in self.f.rows:
            how = row.tune['set']
            if how not in TEXTURE or row.piece:
                continue
            # its own notes and the row's tune notes, as the arrangement's list reads them
            mine = [e for e in self.ev if e['row'] == row.n and e.get('tech') in (f'tune:{how}', 'tune')]
            if not check('tune', how, mine, self._ctx(row)):
                kinds, hand, instead = TEXTURE[how] if how != 'ripple' else (*TEXTURE[how][:2], self.under_it(row))
                self._take_away([e for e in mine if e['kind'] in kinds and e['hand'] == hand])
                for e in mine:  # what is left of it is of the setting it became (octaves read as cut down)
                    e['tech'] = 'tune' if e['tech'] == 'tune' else f'tune:{instead}'
                row.tune['set'], row.tune['why'] = instead, 'hand'
                self.missing.append(
                    f'bars {row.first}-{row.last}: the hand keeps too little of the {how}, so {instead}'
                )

    def _ctx(self, row):
        """What a card's pattern is read against in a row (as `cards.techniques` gives it)."""
        return {
            'start': row.start,
            'end': row.end,
            'chords': self.f.chords,
            'events': self.ev,
            'keeps': self.f.keeps,
            'sec': self.sec,
            'song_bass': [n.on for n in self.f.bass],
            'kick': self.f.kick,
            'bars': self.f.bars[row.first - 1 : row.last],
        }

    def breaths(self):
        """Where a join between song rows waits longer than the old scores' 99 in 100 (nothing struck for six times the
        usual gap there), outside protected silences, the left hand strikes the chord of that moment once, 8 under
        the row's level, where it is free: on the pulse nearest the gap's middle, else the half pulse, else the
        smallest written value of that point's own bar, counted from its downbeat; never in a place kept for
        everything or for the tune. The chord keeps the bass of the harmony it sounds in: a voicing that would put
        another tone at the bottom of the chord's first half is laid with the bass at its bottom, else that point is
        passed over. Where nothing fits, nothing is added; the soft join check reports the wait."""
        from . import joins
        from .check import bass_holds, chord_members
        from .figures import middle

        f = self.f
        rows = f.rows
        song_bass = [(n.on, n.pitch) for n in f.bass]

        def voicing(t, dur):
            """Three chord tones (fewer only where the chord has fewer) in the middle register that keep the chord's
            bass where it had one, and that cleanup will not thin: none a semitone or a minor ninth from a tune note
            sounding there (`settle.tidy` would take it away and leave another tone at the bottom). None where none
            does."""
            c = f.chord_at(t)
            got = middle(c, 48, 64, 3, None)
            if not got:
                return None
            members = chord_members(self.ev, c.start, c.end)
            had = bass_holds(members, c.start, c.end, c.bass, song_bass)
            tune = [
                e['pitch']
                for e in self.ev
                if e['voice'] == 'tune' and e['kind'] == 'tune' and e['on'] - EPS <= t < e['on'] + e['dur'] - EPS
            ]
            need = min(3, len(c.core))  # three tones, or all a chord has when it has fewer (a power chord's two)
            for ps in (got, self._bass_first(c)):
                if not ps or len(ps) != need or any(abs(u - p) in (1, 13) for u in tune for p in ps):
                    continue
                new = [{'on': t, 'dur': dur, 'pitch': p, 'kind': 'again', 'hand': 'L', 'voice': 'left'} for p in ps]
                if not had or bass_holds(members + new, c.start, c.end, c.bass, song_bass):
                    return ps
            return None

        for r, s in zip(rows, rows[1:]):
            if r.piece in joins.SET_PIECES or s.piece in joins.SET_PIECES or 'Prelude' in (r.section, s.section):
                continue
            a_bar, b_bar = f.bars[r.last - 1], f.bars[s.first - 1]
            oa = [e['on'] for e in self.ev if a_bar.start - EPS <= e['on'] < a_bar.end - EPS]
            ob = [e['on'] for e in self.ev if b_bar.start - EPS <= e['on'] < b_bar.end - EPS]
            if not oa or not ob:
                continue
            usual = joins._gaps([t - a_bar.start for t in oa]) + joins._gaps([t - b_bar.start for t in ob])
            if not usual or statistics.median(usual) <= 0:
                continue
            x, y = max(oa), min(ob)
            if (y - x) / statistics.median(usual) <= joins.LIMITS[s.section != r.section]['wait'] or f.protected(x, y):
                continue
            mid = (x + y) / 2
            grids = [[t for t in self.grid(x + EPS, y, div) if x + 0.05 < t < y - 0.05] for div in (1, 2)]
            smallest = []
            for bar in (a_bar, b_bar):  # each bar on its own grid of its own smallest written value
                small = min(
                    (e['dur'] for e in self.ev if bar.start - EPS <= e['on'] < bar.end - EPS and e['dur'] > 0.05),
                    default=0.5,
                )
                k = bar.start
                while k < bar.end - EPS:
                    if x + 0.05 < k < y - 0.05:
                        smallest.append(round(k, 6))
                    k += small
            # the pulses first, then the half pulses, then the smallest value
            for grid in grids + [sorted(set(smallest))]:
                done = False
                for t in sorted(grid, key=lambda t: (abs(t - mid), t)):
                    if (
                        f.protected(t)
                        or f.protected(t, scope='tune')
                        or any(e['hand'] == 'L' and abs(e['on'] - t) < 0.5 for e in self.ev)
                    ):
                        continue
                    got = voicing(t, y - t)
                    if got:
                        self.row = f.row_at(t)
                        for e in self.chord('L', 'left', t, y - t, got, -8, 'again'):
                            if e is not None:
                                e['breath'] = True  # settle checks the chord's bass again after cleanup
                        done = True
                        break
                if done:
                    break

    @staticmethod
    def _bass_first(c):
        """Three tones of the chord with its bass at the bottom, in the middle register: the bass, then the two most
        telling tones above it (third and seventh, or the other defining tones, then the fifth), within an octave and
        a half. None where they do not fit."""
        low = next((p for p in range(48, 60) if p % 12 == c.bass % 12), None)
        if low is None:
            return None
        order = [pc for pc in sorted(c.defining) if pc != c.bass % 12] + [
            pc for pc in (c.fifth, c.root) if pc != c.bass % 12 and pc not in c.defining
        ]
        above = []
        for pc in order:
            p = low + (pc - low) % 12 or low + 12
            if p <= 67 and p not in above:
                above.append(p)
            if len(above) == 2:
                break
        return [low] + sorted(above) if len(above) == 2 else None
