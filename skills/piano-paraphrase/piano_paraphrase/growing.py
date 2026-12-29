"""Three left hands that grow with the music. How full one plays is the row's `full`, from 0 to 1: a chord opened in three
strokes, then in four, in eighths, in sixteenths, at last from low octaves. How it divides the bar is the row's
`groups`, in eighths; a bar they do not fill, or a chord shorter than its bar, goes by its own pulses.

`grow` opens each chord from its bass, `grouped` strikes a bass where a group begins and chords between (in a quiet row
on the bar's pulses alone), `own_bass` plays the song's bass with the chord on the snare's places. A figure here reads the
row, the song's chords and bass, the tune over it and the hand's limits, and nothing else: no seed, no row number, no
other row, so that a row somebody keeps plays the same whatever changes beside it."""

import functools
import math

from . import hands, profile
from . import left as hand
from .check import needed
from .chords import pitch, scale_over
from .song import EPS

FIGURES = ('grow', 'grouped', 'own_bass')
# where a fuller stage begins, and the fullest of each stage: what a hand that cannot keep one plays instead
STAGES = (0.26, 0.4, 0.66, 0.92)
FULLEST = (0.25, 0.39, 0.65, 0.91)
PLAINER = {'grow': FULLEST[::-1], 'grouped': (0.65, 0.39), 'own_bass': (0.84, 0.74, 0.61)}  # the same, figure by figure
STILL = 0.2  # how full a bar is that comes to rest
LOW = (33, 33, 32, 28, 36)  # the lowest bass of each stage; from octaves, the upper note of the lowest
RUB = (-1, 1, 13, 25, 37)  # a tune note so far over a key rubs against it: a semitone, a minor ninth and its octaves
TOP = 75  # as high as the hand goes where no tune is over it
QUICK = 112  # quarters a minute up to which a quarter is four strokes
OFF = -10  # how far under the row's level the hand plays
MARK = {'!': 8, '>': 4, '': 0, '<': -5}  # the first stroke of a chord, of a group, any other, a soft one


def stage_of(full):
    return sum(full >= x for x in STAGES)


def full_of(level, row):
    """How full a row's left hand plays: its `full`, else its strength, no fuller than the floridness lets the hands
    be."""
    v = row.left.get('full')
    return float(v) if v is not None else min(row.energy, profile.between(level, profile.HANDS_FULL, 'floridness'))


def low_of(fig, full):
    """What a figure's `low` is where the row leaves it out."""
    return LOW[stage_of(full)] if fig == 'grow' else 36 if full >= 0.62 else 33


def first_low(level, row):
    """The lowest bass a row's figure takes, for a bass that walks into the row or out of it."""
    v, full = row.left.get('low'), full_of(level, row)
    low = pitch(v) if v is not None else low_of(row.left['fig'], full)
    return low - 12 if (stage_of(full) == 4 if row.left['fig'] == 'grow' else full >= 0.66) else low


def simpler(level, row, why):
    """The row's left hand one step plainer, for a hand that cannot keep it: the same figure less full while it has a
    plainer way of its own (`grow` a stage lower), then `grouped` as `grow` and `own_bass` as a `grow` that stands still,
    last of all a held chord."""
    x, full = dict(row.left), full_of(level, row)
    kept = {k: v for k, v in x.items() if k in ('low', 'top', 'off')}
    less = next((v for v in PLAINER[x['fig']] if v < full - EPS), None)
    if less is not None and (x['fig'] == 'grow' or why == 'hand'):
        return {**x, 'full': less, 'full asked': x.get('full asked', full), 'why': why}
    if x['fig'] == 'grow':
        return {**kept, 'fig': 'hold', 'why': why}
    more = {k: x[k] for k in ('groups', 'falls', 'rhythm') if k in x}
    return {**kept, **more, 'fig': 'grow', 'full': full if x['fig'] == 'grouped' else min(full, 0.39), 'why': why}


# ---- the bar and its groups
def covered(bar, a, b):
    """The pulses of a bar that [a, b) covers, as [(beats after a, eighths)], two of two eighths joined to one of four."""
    out = []
    for o, d in bar.pulses:
        x, y = max(a, bar.start + o), min(b, bar.start + o + d)
        n = int(2 * (y - x) + 0.5 + EPS)
        if y > x + EPS and n:
            if n == 2 and out and out[-1][1] == 2 and abs(out[-1][0] + 1 - (x - a)) < EPS and not out[-1][2]:
                out[-1] = (out[-1][0], 4, True)
            else:
                out.append((x - a, n, n != 2))
    return [(t, n) for t, n, _ in out] or [(0.0, 1)]


def own(bar):
    """A bar's own groups: its pulses where they are two and three eighths, else its groups of quarters."""
    if bar.den >= 8:
        return [round(2 * d) for _, d in bar.pulses]
    return [round(2 * sum(bar.pulses[i][1] for i in g)) for g in bar.groups]


def groups_of(row, c):
    """How a chord's stretch of a bar divides, as [(beats after its start, eighths)]: a whole bar by the row's `groups`
    where they fill it, else by its own, a shorter one by the pulses it covers."""
    bar = c.bar
    if abs(c.a - bar.start) > EPS or abs(c.b - bar.end) > EPS:
        return covered(bar, c.a, c.b)
    mine = row.left.get('groups') or ()
    out, t = [], 0.0
    for g in mine if sum(mine) == round(2 * bar.length) else own(bar):
        out.append((t, g))
        t += 0.5 * g
    return out


def parts_of(groups, step):
    """The groups cut into as many equal parts as leave none more than eight strokes, as [(beats, strokes, eighths of the
    group)]."""
    out = []
    for t, g in groups:
        n = round(0.5 * g / step)
        k = max(1, math.ceil(n / 8))
        out += [(t + i * n // k * step, (i + 1) * n // k - i * n // k, g) for i in range(k)]
    return out


# ---- the chord opened from its bass
def room(p):
    """How far the next key up stays from one: a fifth at the bottom, less higher up, as the overtones lie."""
    return 7 if p < 43 else 5 if p < 48 else 4 if p < 53 else 3 if p < 60 else 2


def ladder(chord, low, before, tune, cap):
    """The chord open at the bottom, five steps up from its bass: it names the chord but for what the tune sings, rubs
    against no long note of the tune, stays under `cap` and near the steps the hand had `before`."""
    first = low + (chord.bass - low) % 12
    sung = {p % 12 for _, _, p in tune}
    return _ladder(
        first,
        chord.pcs,
        chord.core,
        chord.third,
        frozenset(q for q in chord.defining | chord.tensions if q != chord.bass and q not in sung),
        tuple(before[1:]) if before else None,
        frozenset(p for _, d, p in tune if d >= 0.5),
        cap,
    )


@functools.lru_cache(maxsize=8192)
def _ladder(first, pcs, core, third, want, before, held, cap):
    bass = first % 12
    ok = [
        q
        for q in range(first + 7, min(first + 31, cap + 1))
        if q % 12 in pcs and q - first != 13 and not any(p - q in RUB for p in held)
    ]
    best = None
    for x in ok:
        if x > first + 12 or x % 12 not in pcs | {bass}:
            continue
        for y in ok:
            if not x + room(x) <= y < first + 20:
                continue
            for z in ok:
                if not y + room(y) <= z < first + 26:
                    continue
                for w in ok:
                    if w < z + room(z):
                        continue
                    have = {q % 12 for q in (x, y, z, w)}
                    cost = 5 * len(want - have) + 1.5 * (4 - len(have)) + (1 if bass in have else 0)
                    cost += 0 if {y % 12, z % 12} & third else 2.5
                    cost += 0 if (x - first) % 12 == 7 else 1 if x % 12 in core else 2
                    cost += 0.4 * abs(y - first - 16) + 0.3 * abs(z - first - 21) + 0.2 * abs(w - first - 25)
                    if before:
                        cost += 0.12 * sum(abs(i - j) for i, j in zip((x, y, z, w), before))
                    if best is None or cost < best[0]:
                        best = (cost, (first, x, y, z, w))
    if best:
        return best[1]
    got = [first]  # little room under a low tune: what there is, the top step again where it runs out
    for q in ok or [first + 12]:
        if q >= got[-1] + room(got[-1]) and len(got) < 5:
            got.append(q)
    return tuple(got + [got[-1]] * (5 - len(got)))


def _third(steps, c):
    return steps[2] if steps[2] % 12 in c.third or steps[3] % 12 not in c.third else steps[3]


def _wave(n, falls, second):
    """The steps of one group of n strokes: up to the top and back, or up in a leap and falling."""
    if n <= 2:
        return ([0, 2] if falls else [0, 3])[:n]
    if n <= 4:
        return ([0, 3, 2, 1] if falls else [0, 1, 3, 2])[:n]
    if n <= 6:
        way = [[0, 1, 2, 3, 2, 1], [0, 1, 2, 4, 3, 2], [0, 2, 4, 3, 2, 1], [0, 2, 3, 2, 1, 2]][2 * falls + second]
        return way[:n]
    return ([0, 2, 4, 3, 2, 3, 2, 1] if falls else [0, 1, 2, 3, 4, 3, 2, 1])[:n]


def _climb(k, of):
    """The step the k-th of a bar's groups sets out from, in eighths: the bass first, the top last."""
    ways = {1: (0,), 2: (0, 4), 3: (0, 1, 4), 4: (0, 1, 2, 4)}
    return ways[of][k] if of in ways else 0 if not k else 4 if k == of - 1 else 1 + (k + 1) % 2


def opened(stage, length, groups, falls, fine, rhythm, slow=0.5):
    """One chord opened from its bass over `length` beats: [(beat, step, beats, mark)]. Three strokes, four (`slow`: the
    beats from one to the next), eighths, sixteenths (`fine`; else eighths over the wider span), the same from octaves. A step is a number, 't' the chord's
    third, 'o' the bass's octave, 'f' the fifth's; a mark with 'g' is where the inner line sings."""
    if stage <= 1:
        at = [t for t, _ in groups][:4] if rhythm else [i * slow for i in range(4)]
        steps = (0, 1, 't') if stage == 0 else (0, 1, 2, 3)
        out = [(t, s, length - t, '' if t else '>') for t, s in zip(at, steps)]
        return [x for x in out if x[2] > 0.2]
    step, out = 0.25 if stage >= 3 and fine else 0.5, []
    parts = parts_of(groups, step)
    for k, (t, n, g) in enumerate(parts):
        if step == 0.25 or n > 4:
            steps = _wave(n, falls, k == 1)
        elif falls:
            steps = ([1, 3, 2, 1] if k else [0, 3, 2, 1])[:n]
        else:
            up = _climb(k, len(parts))
            steps = [up - i if up == 4 else min(4, up + i) for i in range(n)]
        sings = None
        if g >= 3 and stage in (2, 3):
            sings = next((i for s in (3, 2) for i, x in enumerate(steps) if x == s and i), None)
        for i, s in enumerate(steps):
            mark = '' if i else '>' if k else '!'
            if not i and (stage == 4 or stage == 3 and step == 0.5):
                s = 'f' if k == 1 and n >= 4 else 'o'
            out.append((t + i * step, s, step, mark + ('g' if i == sings else '')))
    return [x for x in out if x[0] < length - EPS]


def struck(full, length, groups):
    """The groups as bass and chords: a bass where each begins, chords between, as `opened` gives them ('cc' and 'ccc'
    two and three tones of the chord)."""
    out = []
    for k, (t, g) in enumerate(groups):
        for i in range(g):
            if t + 0.5 * i > length - EPS:
                break
            if i:
                many, long = 'ccc' if full >= 0.66 else 'cc', 0.5 if full >= 0.5 else 0.25
                out.append((t + 0.5 * i, many, long, '' if full >= 0.5 else '<'))
            else:
                out.append((t, 'o' if full >= 0.66 else 0, 0.5, '>' if k else '!'))
    return out


def paced(c):
    """The same in a quiet row, a stroke a pulse: the bass where one of the bar's own groups begins, two tones of the chord
    on the others; in a bar of one pulse on the eighths after the bass. Elsewhere the hand has a quarter to go up."""
    bar, out = c.bar, [(0.0, 0, 1.0, '!')]
    begins, step = {g[0] for g in bar.groups}, 1.0
    at = [(bar.start + o, i in begins) for i, (o, _) in enumerate(bar.pulses)]
    if len(at) == 1:
        at, step = [(bar.start + 0.5 * i, False) for i in range(round(2 * bar.length))], 0.5
    for t, low in at:
        if step - EPS <= t - c.a < c.length - EPS:
            out.append((t - c.a, 0, 1.0, '>') if low else (t - c.a, 'cc', 0.5, ''))
    return out


# ---- the song's own bass
class Band:
    """The song's bass and snare in a row, on its eighths (a sixteenth between two goes to the quarter beside it): one bass
    note at a time, an octave up where the row's goes under what a piano says clearly."""

    def __init__(self, en, row):
        def eighth(t):
            return row.start + round(2 * (t - row.start)) / 2

        def inside(t):
            return row.start - 0.01 <= t < row.end - 0.2

        self.notes = {eighth(n.on): n for n in reversed(en.f.bass) if inside(n.on)}  # the song's note of a place
        here = sorted({(eighth(n.on), n.pitch) for n in en.f.bass if inside(n.on)})
        up = 12 if here and min(p for _, p in here) < 28 else 0
        self.bass = [(t, p + up) for i, (t, p) in enumerate(here) if not i or t > here[i - 1][0] + EPS]
        self.snare = sorted({eighth(t) for t in en.f.snare if inside(t) and abs(t - eighth(t)) < 0.05})


def backbeats(c, band):
    """Where the chord answers the bass in a stretch of one chord, in beats after its start: on the song's snare, else on
    the pulses inside a group, else, in a bar of one pulse, on that pulse's later eighths."""
    inside = [t - c.a for t in band.snare if c.a + EPS < t < c.b - EPS]
    if inside:
        return inside
    bar = c.bar
    weak = [bar.start + bar.pulses[i][0] for g in bar.groups for i in g[1:]]
    if len(bar.pulses) == 1:
        weak = [bar.start + 0.5 * i for i in range(1, round(2 * bar.length))]
    return [x - c.a for x in weak if c.a + EPS < x < c.b - EPS]


def walked(en, row, c, band, full):
    """The song's bass under one chord with the chord on the backbeats, as `opened` gives them, a bass as its keys: its
    first note, its pick-up and one soft chord; its moves; all of it, from a low octave; all in octaves."""
    d = c.length
    mine = [(t - c.a, p) for t, p in band.bass if c.a - EPS <= t < c.b - EPS]
    if not mine or mine[0][0] > EPS or mine[0][1] % 12 != c.chord.bass:
        mine = [(0.0, 31 + (c.chord.bass - 31) % 12), *(x for x in mine if x[0] > EPS)]
    first = mine[0][1]
    mine = [(t, p if p >= first else p + 12 * -((p - first) // 12)) for t, p in mine]
    back = backbeats(c, band)
    if full < 0.3:
        kept = [mine[0], *[x for x in mine[1:] if x[0] >= d - 1 - EPS and x[1] % 12 in c.chord.pcs][-1:]]
        ends = [t for t, _ in kept[1:]] + [d]
        out = [(t, [p], e - t, '' if t else '>') for (t, p), e in zip(kept, ends)]
        return out + [(b, 'cc', max(0.5, ends[0] - b), '<') for b in back[:1]]
    if full < 0.62:  # its moves, a note struck again only where a group of pulses begins
        mine = [x for i, x in enumerate(mine) if not i or x[1] != mine[i - 1][1] or en.weight(c.a + x[0]) >= 2]
    if en.f.laid.bpm(row.start) > 120:  # quick: the hand has the eighth before a chord to get there
        mine = [x for x in mine if x[0] < EPS or not any(EPS < b - x[0] < 0.6 for b in back)]
    mine = [x for x in mine if not any(abs(b - x[0]) < EPS for b in back)]
    marks = sorted([*mine, *((b, None) for b in back)], key=lambda x: x[0])
    out = []
    for i, (t, p) in enumerate(marks):
        long = min((marks[i + 1][0] if i + 1 < len(marks) else d) - t, 1.0)
        if p is None:
            out.append((t, 'ccc' if full >= 0.75 else 'cc', min(0.5, long), '>' if full >= 0.5 else ''))
        else:
            low = p - 12 if first - 12 >= 24 else p
            strong = full >= 0.85 or full >= 0.62 and t < EPS
            out.append((t, [low, low + 12] if strong else [p], long, '' if t else '!'))
    return out


# ---- the inner line
def guide(cs, tune, cap):
    """One inner note a chord, or for each half of a longer one, by step where it can, a tone that tells the chord where
    it can, never a semitone from the tune: [(beat, key)]."""
    cells = [(c.a + t, 0.5 * n, c.chord) for c in cs for t, n in covered(c.bar, c.a, c.b)]
    costs = []
    for t, d, c in cells:
        here = {}
        for p in range(52, min(66, cap + 1)):
            if p % 12 in c.pcs:
                rub = sum(
                    6 for a, b, q in tune if a < t + d and t < a + b and (abs(q - p) % 12 in (1, 11) or q - p < 4)
                )
                here[p] = (0 if p % 12 in c.colour else 1.0) + rub
        if not here:
            return None
        way = {}
        for p, cost in here.items():
            if not costs:
                way[p] = (cost + abs(p - 58) * 0.2, None)
            else:
                move = {0: 2.5, 1: 0, 2: 0, 3: 1.2, 4: 1.6}
                way[p] = min((costs[-1][q][0] + cost + move.get(abs(p - q), 3.5), q) for q in costs[-1])
        costs.append(way)
    if not costs:
        return None
    p, out = min(costs[-1], key=lambda k: costs[-1][k][0]), []
    for i in range(len(cells) - 1, -1, -1):
        out.append((cells[i][0], p))
        p = costs[i][p][1]
    return out[::-1]


# ---- laying them
class Over:
    """The tune over a stretch of the left hand: [(on, beats, key)], its own line without the octave under it."""

    def __init__(self, en, a, b):
        self.notes = sorted(
            (e['on'], e['dur'], e['pitch'])
            for e in en.ev
            if e['kind'] == 'tune' and e['on'] < b - 0.01 and e['on'] + e['dur'] > a + 0.01
        )

    def at(self, a, b):
        return [x for x in self.notes if x[0] < b - 0.01 and x[0] + x[1] > a + 0.01]

    def sounding(self, t):
        """The keys the tune holds, or strikes at once, where the hand strikes at t."""
        return [p for x, d, p in self.notes if x < t + 0.2 and x + d > t + 0.02]

    def clear(self, q, t):
        return not any(p - q in RUB for p in self.sounding(t))


def _named(notes, steps, c, here, d, slow, back):
    """A chord that stands still names what it has to: a tone that neither it nor the tune sounds yet follows, or goes
    with the last stroke where there is no room after it or the hand would not be `back` for the next bass."""
    said = {p % 12 for _, _, p in here} | {(_third(steps, c) if s == 't' else steps[s]) % 12 for _, s, _, _ in notes}
    for q in steps[2:]:
        if q % 12 not in (c.defining | c.tensions) - said:
            continue
        at = notes[-1][0] + slow
        if at < d - 0.2 and back(at, q):
            notes.append((at, [q], d - at, ''))
            said.add(q % 12)
            continue
        t, s, long, mark = notes[-1]
        if not isinstance(s, list):
            p = _third(steps, c) if s == 't' else steps[s]
            if 3 <= abs(q - p) <= 12:
                notes[-1] = (t, sorted([q, p]), long, mark)
                said.add(q % 12)
    return notes


def _keys(s, steps, c, cap):
    """The keys of one stroke, from its step."""
    if isinstance(s, list):
        return s
    if s == 't':
        return [_third(steps, c)]
    if s in ('o', 'f'):  # in octaves as far as the keyboard goes, the fifth's never under the bass
        q = steps[0 if s == 'o' else 1]
        return [q - 12, q] if q - 12 >= 21 and (s == 'o' or steps[0] - 12 >= 21) else [q]
    if s in ('cc', 'ccc'):
        top = [q for q in steps[2:5] if q <= cap]
        ps = sorted({*(steps[1:2] + tuple(top) if len(top) < len(s) else top)[: len(s)]})
        while len(ps) > 1 and ps[-1] - ps[0] > 12:
            ps.pop(0)
        return ps
    return [steps[s]]


def _moved(out, steps, stage, over):
    """No key twice running: another step of the chord in its place, or none where the hand stands still."""
    for j in range(1, len(out)):
        if len(out[j][2]) != 1 or out[j][2] != out[j - 1][2]:
            continue
        beside = {out[j - 1][2][0], out[j + 1][2][0] if j + 1 < len(out) and out[j + 1][2] else 0}
        k = j if not out[j][3] else j - 1 if j > 1 and not out[j - 1][3] else j
        beside |= {x[2][0] for x in out[max(0, k - 1) : k + 2] if x[2]}
        free = [q for q in steps[1:] if q not in beside and over.clear(q, out[k][0])]
        if free:
            was = out[k][2][0]
            out[k] = (*out[k][:2], [min(free, key=lambda q: abs(q - was))], out[k][3], False)
        elif stage <= 1:
            out[j] = (*out[j][:2], [], '', False)
    return [x for x in out if x[2]]


def whole(notes, c, over, a, d, cap):
    """A chord with written tensions sounds every tone it names: one that neither the hand nor the tune sounds goes into
    a stroke of the chord, in the place of a tone heard elsewhere, or takes the place of a single key whose tone is."""
    if not c.tensions:
        return notes
    # struck under this chord, not hanging over from the one before
    sung = {p % 12 for x, _, p in over.notes if a - 0.05 < x < a + d - 0.01}
    said = sung | {p % 12 for x in notes for p in x[2]}
    for pc in sorted(c.all - said):
        got = []
        for j, (t, _, ps, *_) in enumerate(notes):
            one = len(ps) == 1
            if one and j == 0 or len(ps) == 2 and ps[1] - ps[0] == 12:
                continue
            others = {p % 12 for i, x in enumerate(notes) if i != j for p in x[2]}
            for z in range(45, cap + 1):
                if z % 12 != pc or z - min(notes[0][2]) == 13 or not over.clear(z, t):
                    continue
                for out in ps if one else [None, *ps]:
                    new = sorted({*ps, z} - {out})
                    lost = {p % 12 for p in ps} - {p % 12 for p in new}
                    if (
                        new[-1] - new[0] > 12
                        or any(y - x < (3 if x < 52 else 2) for x, y in zip(new, new[1:]))
                        or lost - others - (sung if one else set())
                    ):
                        continue
                    far = abs(sum(new) / len(new) - sum(ps) / len(ps))
                    got.append((one, far if one else 0, j, len(new) != len(ps), far, new))
        if got:
            _, _, j, _, _, new = min(got)
            notes[j] = (*notes[j][:2], new, notes[j][3], notes[j][4] and new[0] == notes[j][2][0])
            said.add(pc)
    return notes


def under(en, row, c, over, before, line, fig, full, band=None):
    """What a figure strikes under one chord, as ([(beat, beats, keys, mark, whether it is the bass)], the five steps it
    stands on)."""
    chord, d, here = c.chord, c.length, over.at(c.a, c.b)
    cap = min([p for _, _, p in here], default=TOP + 3) - 3
    if row.left.get('top') is not None:
        cap = min(cap, pitch(row.left['top']))
    stage = stage_of(full)
    low = row.left.get('low')
    if low is not None:
        low = pitch(low)
    else:
        low = low_of(fig, full)
        if any(abs(t - c.a) < 0.02 and p - low - (chord.bass - low) % 12 in RUB for t, _, p in here):
            low = 24
    steps = ladder(chord, low, before, here, cap)
    groups = groups_of(row, c)
    if fig == 'grouped':
        notes = struck(full, d, groups) if full >= STAGES[1] else paced(c)
    elif fig == 'own_bass':
        notes = walked(en, row, c, band, full)
    else:
        whole_bar = abs(c.a - c.bar.start) < EPS and abs(c.b - c.bar.end) < EPS
        notes = opened(
            stage,
            d,
            groups,
            row.left.get('falls', False),
            fine(en, row),
            row.left.get('rhythm') and whole_bar,
            stride(en, c.a),
        )
        if stage <= 1 and notes:  # none where the chord is too short to strike
            notes = _named(notes, steps, chord, here, d, stride(en, c.a), lambda t, q: back(en, c, t, q, steps[0]))
    out = []
    for t, s, long, mark in notes:
        ps, accent = _keys(s, steps, chord, cap), mark.replace('g', '')
        if 'g' in mark and line:
            sings = [q for x, q in line if x <= c.a + t + EPS][-1]
            if sings > steps[0] + 7:
                ps, accent, long = [sings], '!', max(long, 0.5)
        kept = []
        for q in ps:
            if q > steps[0] + 12 and not over.clear(q, c.a + t):
                near = [
                    z
                    for z in range(q - 5, min(q + 5, cap) + 1)
                    if z % 12 in chord.pcs and z not in ps and over.clear(z, c.a + t)
                ]
                if not near:
                    continue
                q = min(near, key=lambda z: abs(z - q))
            kept.append(q)
        if kept:
            low_one = s in (0, 'o', 'f') if not isinstance(s, list) else fig == 'own_bass'
            out.append((c.a + t, min(long, row.end - c.a - t), sorted(set(kept)), accent, low_one))
    if fig == 'grow':
        out = _moved(out, steps, stage, over)
    return whole(out, chord, over, c.a, d, cap), steps


def clock(en, t):
    """A beat in seconds, as the plan lays the tempo and the song's swing moves it."""
    return en.f.laid(en.f.swing(t) if en.f.swing else t)


def stride(en, t):
    """The beats from one stroke of an opened chord to the next: an eighth, or a quarter where the hand needs it."""
    return 0.5 if clock(en, t + 0.5) - clock(en, t) >= max(en.limits[1] * hand.MARGIN / 1000, 1 / en.limits[0]) else 1.0


def back(en, c, t, q, low):
    """Whether a hand that strikes the key q, t beats into a chord, is over a bass as low as this one when the next chord
    begins."""
    ms = 1000 * (clock(en, c.b) - clock(en, c.a + t))
    return ms >= hands.need(max(0, q - hands.W - low), en.level, en.limits) * hand.MARGIN


def after(en, t, keys, long, to):
    """The beats after a stroke at which the hand can strike other keys, in eighths; None where the chord has under half a
    beat left by then."""
    was = hands.group(clock(en, t) * 1000, keys, pedal_change=True)
    for g in (0.5, 1.0, 1.5, 2.0):
        now = hands.group(clock(en, t + g) * 1000, to)
        if g <= long - 0.5 + EPS and not hands.judge([was, now], en.level, hand.MARGIN, limits=en.limits)[0]:
            return g
    return None


def fine(en, row):
    """Whether a quarter is four strokes in this row: up to 112 a minute, where the hand can keep them, in a song that
    does not swing."""
    bpm = en.f.laid.bpm(row.start)
    long = 15 / bpm  # seconds a sixteenth
    able = long * 1000 >= en.limits[1] * hand.MARGIN and 1 / long <= en.limits[0]
    return en.f.swing is None and bpm <= QUICK + EPS and able


def lay(en, row, cs, fig, full, still=None):
    """A figure under the chords `cs` of a row, struck. `still`: the bar that comes to rest, where there is one."""
    over = Over(en, cs[0].a, cs[-1].b)
    # the inner line: where the chord flows and the tune is over it
    line = guide(cs, over.notes, 64) if fig == 'grow' and 0.4 <= full < 0.92 and over.notes else None
    band, before, off = Band(en, row) if fig == 'own_bass' else None, None, row.left.get('off', 0) + OFF
    for c in cs:
        rests = still is not None and c.bar is still
        got, before = under(
            en, row, c, over, before, None if rests else line, 'grow' if rests else fig, STILL if rests else full, band
        )
        for t, d, ps, mark, low in got:
            if abs(t - c.a) < EPS:
                ps = [q for q in ps if not hand.again(en, c, q)]
                if not ps:
                    continue
            kind = 'bass1' if abs(t - c.a) < EPS else 'bass' if low else 'mid'
            n = band.notes.get(t) if band and low and not rests else None
            own = n is not None and ps[0] % 12 == n.pitch % 12
            source = {'card': 'bass', 'src': n.part, 'match': [[n.id, n.on]]} if own else {}
            hand.strike(en, kind, t, d, ps, off + MARK[mark], own=own, open=True, **source)


def play(en, row, cs):
    """One of the three figures in a row; the last bar of a version stands still under each. Where the song's bass rests
    through the row, its chords stand still in its place."""
    if row.left['fig'] == 'own_bass' and not Band(en, row).bass:
        row.left = simpler(en.level, row, 'bass')
    lay(en, row, cs, row.left['fig'], full_of(en.level, row), en.f.bars[-1] if row.end > en.f.length - EPS else None)


# ---- the last bar before the arrival
def last_pulse(bar):
    """The beats from the last pulse of a bar that leaves a beat and a half before its end."""
    return next((bar.length - o for o, _ in reversed(bar.pulses) if bar.length - o >= 1.5 - EPS), bar.length)


def cells_in(en, row, a, b):
    """A row's chords, bar by bar, from a on, none beyond b."""
    out = []
    for c in hand.cells(en, row):
        if a - EPS <= c.a < b - EPS:
            c.b = min(c.b, b)
            c.length = c.b - c.a
            out.append(c)
    return out


def lacking(en, c, low):
    """What a chord needs that neither the tune, another line nor a bass so low sounds there: keys over that bass."""
    heard = {e['pitch'] % 12 for e in en.ev if c.a - EPS <= e['on'] < c.b - EPS} | {low % 12}
    foot = max(low + 7, 47)
    need = needed(c.chord.defining, c.chord.third, c.chord.tensions, en.level) - heard
    return sorted(foot + (p - foot) % 12 for p in need)


def stop(en, row, a, b):
    """The left hand stops: each chord of the bar once, in the lowest octaves, and after it, left to ring, its fifth, or
    what the chord needs that nothing else sounds."""
    before, off = None, row.join.get('off', 0) + OFF
    over = Over(en, a, b)
    for c in cells_in(en, row, a, b):
        before = steps = ladder(c.chord, 33, before, over.at(c.a, c.b), 60)
        low, then = [steps[0] - 12, steps[0]] if steps[0] >= 36 else [steps[0]], lacking(en, c, steps[0])
        g = after(en, c.a, low, c.length, then or steps[1:2])
        if g is None and then:  # from the bass alone it is nearer
            low = steps[:1]
            g = after(en, c.a, low, c.length, then)
        _strike(en, c.a, c.length, low, off + MARK['>'], 'bass1')
        if g:
            _strike(en, c.a + g, c.length - g, then or steps[1:2], off, 'mid')


def climb(en, row, a, b):
    """The strokes of a run up into the arrival, as [(beat, beats, key)]: the bass of the chord there, then the steps the
    row may take, to a third under the tune or as far as an accompaniment goes; sixteenths, or eighths where the hand
    or the tempo wants them."""
    c = en.f.chord_at(a)
    over = Over(en, a, b).at(a, b)
    top = min([70, *(p - 3 for _, _, p in over)])
    steps = scale_over(c, row.key, row.scale)
    fit = c.all | {p for p in steps if not {(p + 1) % 12, (p - 1) % 12} & c.all}
    keys = [q for q in range(33, top + 1) if q % 12 in fit]
    for step in (0.25, 0.5):
        n = int((b - a) / step + EPS)
        if step == 0.25 and (not fine(en, row) or len(keys) < 8) or len(keys) < 2 or n < 2:
            continue
        mine = keys[-n:]
        low = c.bass + 12 * ((mine[0] - c.bass) // 12)
        mine[0] = low if low >= 24 else low + 12
        begin = b - step * len(mine)
        return [(begin + step * i, step, q) for i, q in enumerate(mine)] if mine[0] < mine[1] else []
    return []


def push(en, row, a, b):
    """A run up through the chord's scale from its bass into the arrival."""
    off = row.join.get('off', 0) + OFF
    for i, (t, d, q) in enumerate(climb(en, row, a, b)):
        _strike(en, t, d, [q], off + (0 if i % 4 else MARK['>']), 'run' if i else 'bass1')


def hush(en, row, a, b):
    """The last bar comes to rest: three soft strokes a chord."""
    mine = [x for x in en.busy['L'] if abs(x[0] - a) > EPS]  # its own bar is free to it
    en.busy['L'], kept = mine, en.busy['L']
    cs = cells_in(en, row, a, b)
    if cs:
        lay(en, row, cs, 'grow', STILL)
    en.busy['L'] = kept


def _strike(en, on, dur, keys, off, kind):
    if not en.f.protected(on, scope='all'):
        en.chord('L', 'left', on, dur, sorted(keys), off, kind, open=True)
