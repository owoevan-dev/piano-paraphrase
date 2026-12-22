"""Which finger plays which key.

`fingers(strokes, hand)` gives every note of one hand a finger by the cheapest way through its strokes. The spans
between two fingers and the rules that price them are those of Parncutt, Sloboda, Clarke, Raekallio and Desain (1997,
Music Perception 14, 341-382); their extension to chords, a cost inside each chord and one from chord to chord with
dynamic programming over both, is Al Kasimi, Nichols and Raphael's (2007, ISMIR). The program is the plug-in's own. The
left hand is the right one's mirror. `put(arr, p, how)` writes on the page what a teacher would, or all, or nothing."""

import bisect
import itertools

BLACK = {1, 3, 6, 8, 10}
# semitones from the lower finger to the higher one, a thumb passed under counted below nought: practical, comfortable
# and relaxed least, relaxed, comfortable and practical most
SPANS = {
    (1, 2): (-5, -3, 1, 5, 8, 10),
    (1, 3): (-4, -2, 3, 7, 10, 12),
    (1, 4): (-3, -1, 5, 9, 12, 14),
    (1, 5): (-1, 1, 7, 10, 13, 15),
    (2, 3): (1, 1, 1, 2, 3, 5),
    (2, 4): (1, 1, 3, 4, 5, 7),
    (2, 5): (2, 2, 5, 6, 8, 10),
    (3, 4): (1, 1, 1, 2, 2, 4),
    (3, 5): (1, 1, 3, 4, 5, 7),
    (4, 5): (1, 1, 1, 2, 3, 5),
}
# where the fingers lie over the keys of a hand at rest, in white keys
REST = {1: 0.0, 2: 1.0, 3: 2.0, 4: 3.0, 5: 4.0}
# the weak fingers; the thumb on a black key, and beside a white one; how far a hand at rest gives without moving, in
# white keys. These and the prices below: the ones that give the method books' arpeggios and chords, and their scales
# best
WEAK, THUMB, SEAT = {4: 0.2, 5: 0.0}, (2.0, 4.0), 1.6
# Where the thumbs fall in each key's scale, as every method book has it: the key note -> (right hand, left hand), as
# steps of the scale from it. A scale is not worked out, it is known.
MAJOR = {
    **dict.fromkeys((0, 2, 4, 7, 9), ((0, 3), (0, 4))),
    5: ((0, 4), (0, 4)),
    11: ((0, 3), (0, 3)),
    10: ((1, 4), (2, 6)),
    3: ((1, 5), (2, 6)),
    8: ((2, 5), (2, 6)),
    1: ((2, 6), (2, 6)),
    6: ((3, 6), (3, 6)),
}
MINOR = {
    **dict.fromkeys((0, 2, 4, 7, 9), ((0, 3), (0, 4))),
    5: ((0, 4), (0, 4)),
    11: ((0, 3), (0, 3)),
    10: ((1, 4), (1, 4)),
    3: ((1, 5), (1, 5)),
    6: ((2, 5), (3, 6)),
    1: ((2, 5), (2, 6)),
    8: ((2, 5), (2, 6)),
}
# the key note above the signature's major one: major, and natural, harmonic, melodic minor
FORMS = [
    (MAJOR, 0, (0, 2, 4, 5, 7, 9, 11)),
    (MINOR, 9, (0, 2, 3, 5, 7, 8, 10)),
    (MINOR, 9, (0, 2, 3, 5, 7, 8, 11)),
    (MINOR, 9, (0, 2, 3, 5, 7, 9, 11)),
]
KNOWN = 3.0  # what a finger the hand knows from the scale is worth
SLIDE = 1.5  # a finger that goes on to the next key in thirds
LIE = 0.15  # what a white key between where a chord wants a finger and where it lies costs
OFTEN = 8  # fingerings kept of one stroke
MOVE, JUMP = 0.55, 11.0  # what a white key of the hand's way costs at speed; what letting go of the keys does
AGAIN = 1.5  # another finger on the same key, slow or fast
CALM = 0.3  # what is left of a price where there is all the time there is
HOP = 8.0  # and more, at speed, for one finger on two keys or a finger over another
LOOSE, FREE = 2.0, 0.1  # the same where the keys are up anyway, so many seconds before the next stroke
# a thumb passed under a finger, or the finger over it: every pass is a new position of the hand, whose number is what
# counts (Parncutt's fourth and fifth rules), not its length; then the semitones it reaches, the dear ones past what is
# comfortable. finger: (comfortable, possible)
PASS, REACH, FAR, UNDER = 7.0, 0.4, 0.6, {2: (3, 5), 3: (3, 5), 4: (0, 5)}
QUICK = 0.25  # seconds from key to key in which one finger cannot take two
HELD = 0.08  # seconds a key is still down after the next stroke to hold its finger
# notes to a printed finger, at the most: a teacher's edition of easy studies prints one to four or five strokes
SPARSE = 4


def black(p):
    return p % 12 in BLACK


def along(p):
    """A key's place along the keyboard, in white keys."""
    return p // 12 * 7 + (0, 0.5, 1, 1.5, 2, 3, 3.5, 4, 4.5, 5, 5.5, 6)[p % 12]


def stretch(a, b, d, wide=0):
    """What it costs to have finger a and finger b (a < b) d semitones apart, as Parncutt's stretch, small-span and
    large-span rules price it; None where no hand does. `wide`: semitones a wider hand adds."""
    least, low, near, far, high, most = SPANS[a, b]
    grow = wide * (b - a) / 4
    if d < least or d > most + grow:
        return None
    cost = 2.0 * max(0, low - d, d - high - grow)
    thumb = 1 if a == 1 else 2
    return cost + thumb * max(0, near - d, d - far - grow)


class Hand:
    """One hand's prices; pitches are the right hand's way round (the left hand's keys are counted from the top)."""

    def __init__(self, hand, width=12):
        self.sign, self.wide = (1 if hand == 'R' else -1), max(0, width - 12)
        self.grips, self.ways = {}, {}

    def grip(self, keys):
        """[(price, fingers)] of the keys struck or held together, low to high in the hand's own direction; the cheapest
        first."""
        got = self.grips.get(keys)
        if got is not None:
            return got
        ks = [self.sign * k for k in keys]
        out = []
        n = len(ks)
        choices = itertools.combinations(range(1, 6), n) if n <= 5 else []
        extra = []
        # the thumb on two neighbouring white keys
        if 2 <= n <= 6 and ks[1] - ks[0] <= 2 and not black(keys[0]) and not black(keys[1]):
            extra = [(1,) + c for c in itertools.combinations(range(1, 6), n - 1) if c[0] == 1]
        for fs in itertools.chain(choices, extra):
            cost, ok = 0.0, True
            for (x, a), (y, b) in zip(zip(ks, fs), zip(ks[1:], fs[1:])):
                if a == b:
                    cost += 1.5
                    continue
                c = stretch(a, b, y - x, self.wide)
                if c is None:
                    ok = False
                    break
                cost += 0.5 * c + LIE * abs(abs(along(self.sign * y) - along(self.sign * x)) - (REST[b] - REST[a]))
            if ok and n > 2:
                a, b = fs[0], fs[-1]
                c = stretch(a, b, ks[-1] - ks[0], self.wide) if a != b else 0
                if c is None:
                    ok = False
                else:
                    cost += 0.25 * c
            if not ok:
                continue
            for k, f in zip(keys, fs):
                if black(k) and f == 1:
                    cost += 0.8 if n > 1 else THUMB[0]
                if black(k) and f == 5 and n > 1:
                    cost += 0.6
            if n >= 2:
                cost += (
                    0.4 * (fs[0] != 1)
                    + 0.4 * (fs[-1] != 5 and ks[-1] - ks[0] > 7)
                    + (0.3 * (fs[-1] != 5) if n >= 3 else 0)
                )
            else:
                cost += WEAK.get(fs[0], 0)
            out.append((cost, fs))
        if not out:  # wider than the hand, or more keys than fingers: the outer ones by the outer fingers
            fs = [1] * n
            for k in range(n):
                fs[k] = 1 + round(4 * k / max(1, n - 1))
            out = [(20.0, tuple(fs))]
        out.sort()
        self.grips[keys] = out[:OFTEN]
        return self.grips[keys]

    def seat(self, keys, fs):
        """Where the hand is: the mean of where each key would put the hand at rest."""
        return sum(self.sign * along(k) - REST[f] for k, f in zip(keys, fs)) / len(fs)

    def way(self, a, fa, b, fb, slow, free=False):
        """The price from one grip to the next. `slow`: 1 at speed, less where there is time; `free`: the keys are up
        before it."""
        key = (a, fa, b, fb, slow, free)
        got = self.ways.get(key)
        if got is not None:
            return got
        move = abs(self.seat(b, fb) - self.seat(a, fa))
        jump = (LOOSE if free else JUMP) + MOVE * min(move, 14)
        hop = HOP if slow == 1 and not free else 0
        if len(a) == 1 and len(b) == 1:
            x, y, f, g = self.sign * a[0], self.sign * b[0], fa[0], fb[0]
            if x == y:
                cost = 0 if f == g else AGAIN / slow
            elif f == g:
                cost = jump + hop
            else:
                lo, hi = (f, g) if f < g else (g, f)
                d = (y - x) if f < g else (x - y)
                crossed = d < 0
                c = stretch(lo, hi, d, self.wide) if not crossed else None
                # the thumb under a finger, or a finger over the thumb
                if crossed and lo == 1 and hi in UNDER and -d <= UNDER[hi][1]:
                    under, over = (b[0], a[0]) if g == 1 else (a[0], b[0])
                    cost = (
                        PASS
                        + REACH * -d
                        + FAR * max(0, -d - UNDER[hi][0])
                        + (3 if black(under) and not black(over) else 0 if black(over) and not black(under) else 1)
                    )
                    cost = min(cost, jump) if free else cost
                elif c is None:
                    cost = jump + (hop if crossed else 0)
                else:
                    cost = c + MOVE * max(0, move - SEAT)
                    if {f, g} in ({3, 4}, {4, 5}):
                        cost += 0.5
                    if f == 3 and g == 4:
                        cost += 0.5
                    three, four = (
                        (a[0], b[0]) if f == 3 and g == 4 else (b[0], a[0]) if f == 4 and g == 3 else (None, None)
                    )
                    if three is not None and not black(three) and black(four):
                        cost += 1
                    cost = min(cost, jump + 2)
            if x != y:
                for k, other, finger in ((a[0], b[0], f), (b[0], a[0], g)):
                    if black(k) and not black(other) and finger in (1, 5):
                        cost += THUMB[1]
        else:
            cost = MOVE * 1.6 * max(0, move - 0.5)
            # thirds and fourths go by pairs of fingers, not by one pair
            if len(a) == len(b) == 2 and abs(a[1] - a[0]) <= 5 and abs(b[1] - b[0]) <= 5 and a != b:
                cost += SLIDE * sum(f == g and k != m for (k, f), (m, g) in zip(zip(a, fa), zip(b, fb)))
            for k, f in zip(a, fa):  # a key kept or struck again by another finger
                if k in b and fb[b.index(k)] != f:
                    cost += 1.2
            # between a chord and a note: a finger that has to let go of one key for another near it
            if len(a) == 1 or len(b) == 1:
                for k, f in zip(a, fa):
                    for m, g in zip(b, fb):
                        if f == g and k != m and abs(k - m) < 12:
                            cost += 1.0
                one, f, many, gs = (a[0], fa[0], b, fb) if len(a) == 1 else (b[0], fb[0], a, fa)
                near = min(range(len(many)), key=lambda q: abs(many[q] - one))
                if many[near] != one and gs[near] != f:
                    lo, hi = sorted((f, gs[near]))
                    d = self.sign * (many[near] - one) * (1 if gs[near] > f else -1)
                    c = stretch(lo, hi, d, self.wide)
                    cost += min(4.0, c if c is not None else 4.0) * 0.5
        cost *= slow
        self.ways[key] = cost
        return cost


def habits(line, hand, signatures):
    """{stroke number: finger} for the scales in a hand's line: an octave or more in one direction by the steps of the
    key or of its relative minor (`signatures`: one a stroke), begun or ended on the key note; a run that begins
    elsewhere begins with whatever finger suits it."""
    out, k = {}, 0
    while k < len(line):
        j = k
        while (
            j + 1 < len(line)
            and len(line[j]) == len(line[j + 1]) == 1
            and 1 <= abs(line[j + 1][0] - line[j][0]) <= 3
            and (j == k or (line[j + 1][0] - line[j][0]) * (line[j][0] - line[j - 1][0]) > 0)
            and signatures[j + 1] == signatures[k]
        ):
            j += 1
        keys = [x[0] for x in line[k : j + 1]] if len(line[k]) == 1 else []
        if len(keys) >= 8:
            for table, above, steps in FORMS:
                tonic = (7 * signatures[k] + above) % 12
                place = {(tonic + s) % 12: n for n, s in enumerate(steps)}  # a key's step in the scale
                if (
                    tonic in (keys[0] % 12, keys[-1] % 12)
                    and all(p % 12 in place for p in keys)
                    and all((place[q % 12] - place[p % 12]) % 7 == (1 if q > p else 6) for p, q in zip(keys, keys[1:]))
                ):
                    thumbs = table[tonic][hand == 'L']
                    # towards the thumb's side: a finger is as far from its thumb as it has steps
                    back = -1 if hand == 'R' else 1
                    for n, p in enumerate(keys):
                        out[k + n] = next(f for f in range(1, 6) if (place[p % 12] + back * (f - 1)) % 7 in thumbs)
                    ends = [0, len(keys) - 1]
                    # at the far end the last group may go on to the little finger
                    top = max(ends, key=lambda n: keys[n] if hand == 'R' else -keys[n])
                    near = top - 1 if top else 1
                    if out[k + top] == 1 and out[k + near] in (3, 4):
                        out[k + top] = out[k + near] + 1
                    break
        k = max(j, k + 1)
    return out


def fingers(strokes, hand, width=12, known=None):
    """[{pitch: finger}] for the strokes of one hand: [(seconds, [(pitch, seconds its key is down)])], by the cheapest
    way through them all. `known`: {stroke number: the finger the hand knows for its one key} (`habits`). A key that
    is held while others are struck keeps its finger, until that would make one finger run from key to key under it:
    there the hand lets it go, as a pianist does, and leaves it to the pedal."""
    h, loose = Hand(hand, width), set()
    for _ in range(6):
        got, held = through(h, strokes, width, known or {}, loose)
        hops = set()
        for k in range(1, len(got)):
            if (
                len(got[k]) == len(got[k - 1]) == 1
                and strokes[k][0] - strokes[k - 1][0] < QUICK
                and (held[k] or held[k - 1])
            ):
                (x, f), (y, g) = *got[k - 1].items(), *got[k].items()
                if f == g and x != y:
                    hops.add(k - 1 if held[k - 1] else k)
        if hops <= loose:
            break
        loose |= hops
    return got


def through(h, strokes, width, known, loose):
    """One way through the strokes, as `fingers` says: (the fingers, for each stroke whether keys were held under it);
    at the strokes `loose` nothing is held."""
    hand = 'R' if h.sign > 0 else 'L'
    order = (lambda ks: tuple(sorted(ks))) if hand == 'R' else (lambda ks: tuple(sorted(ks, reverse=True)))
    best, back, under = None, [], []
    down = {}  # keys still held: pitch -> until when
    last = up = struck = None
    for number, (t, notes) in enumerate(strokes):
        down = {p: u for p, u in down.items() if u - t > HELD and p not in [q for q, _ in notes]}
        new = [p for p, _ in notes]
        held = dict(down)
        if (
            number in loose
            or len(set(new)) + len(held) > 5
            or (new and held and max(new + list(held)) - min(new + list(held)) > width + 2)
        ):
            held = {}  # the pedal has it: the fingers are free
            down = {}
        under.append(bool(held))
        keys = order(set(new) | set(held))
        options = h.grip(keys)
        if number in known and len(new) == 1:
            options = [(c + (0 if fs[keys.index(new[0])] == known[number] else KNOWN), fs) for c, fs in options]
        if best is None:
            best = {fs: c for c, fs in options}
            back.append((keys, {fs: None for _, fs in options}))
        else:
            before, _ = back[-1]
            gap, free = t - last, t - up > FREE
            slow = 1.0 if gap <= 0.3 else round(max(CALM, 1 - 0.8 * (gap - 0.3)), 1)
            now, came = {}, {}
            line = len(set(new)) == len(set(struck)) == 1  # one note to one note, whatever is held besides
            for c, fs in options:
                mine = dict(zip(keys, fs))
                low = None
                for gs, total in best.items():
                    kept = dict(zip(before, gs))
                    wrong = sum(kept.get(p) not in (None, mine[p]) for p in held)  # a held key keeps its finger
                    step = (
                        h.way((struck[0],), (kept[struck[0]],), (new[0],), (mine[new[0]],), slow, free)
                        if line
                        else h.way(before, gs, keys, fs, slow, free)
                    )
                    price = total + step + 12 * wrong
                    if low is None or price < low[0]:
                        low = price, gs
                now[fs], came[fs] = low[0] + c, low[1]
            best = now
            back.append((keys, came))
        for p, until in notes:
            down[p] = t + until
        last, up, struck = t, max([t + until for _, until in notes] + [u for p, u in down.items()]), new
    if best is None:
        return [], []
    fs = min(best, key=lambda f: (best[f], f))
    out = []
    for (keys, came), (_, notes) in zip(reversed(back), reversed(strokes)):
        mine = dict(zip(keys, fs))
        out.append({p: mine[p] for p, _ in notes})
        fs = came[fs]
    return out[::-1], under


# ---- on the page
def put(arr, p, how='key'):
    """Finger both hands of the page; print what `how` says: 'key' (where a teacher would), 'all' or 'none'.
    `p['fingers'][hand]` keeps them all."""
    from .notation import bar_index
    from .song import clock_of

    sec = clock_of(arr) if arr.get('tempo') else (lambda b: b * 0.5)
    width = {'octave': 12, 'ninth': 14, 'tenth': 16}.get(str((arr.get('settings') or {}).get('hand')), 12)
    p['fingers'] = {}
    if how == 'none':
        return
    for staff, hand in ((1, 'R'), (2, 'L')):
        out = p['strokes'][hand]
        line = [
            (sec(s.raw), [(n[0], max((arr['events'][e].get('hold') or 0) for e in n[3])) for n in s.notes]) for s in out
        ]
        own = [p['signatures'][bar_index(p['bars'], s.on)] for s in out]
        got = fingers(line, hand, width, habits([[n[0] for n in s.notes] for s in out], hand, own))
        p['fingers'][hand] = got
        shown = {}
        rows = [min(arr['events'][e]['row'] for n in s.notes for e in n[3]) for s in out]
        for s, fs in zip(out, choose(out, got, hand, p, rows) if how == 'key' else got):
            shown[id(s)] = fs
        for (i, st), made in p['staves'].items():
            if st == staff:
                for _, vs in made:
                    for v in vs:
                        if v.item is not None and v.notes and not v.tie_in:
                            fs = shown.get(id(v.item.stroke), {})
                            v.fingers = {n[0]: fs[n[0]] for n in v.notes if n[0] in fs}


def choose(out, got, hand, p, rows):
    """The fingers worth printing, as an edition for learners chooses them: first a thumb that passes and a finger that
    crosses, then where a line takes up a new place of the hand or a phrase begins (`rows`: the phrase of each
    stroke), then a chord that is not held the way it falls into the hand, then a chord of a new shape. Never what
    everybody plays so (an octave, the lone bass by the little finger after a leap), never the same move or the same
    chord with the same fingers again within eight bars, and in a bar no more than one finger to SPARSE notes, the
    needed ones first."""
    from .notation import bar_index

    sign = 1 if hand == 'R' else -1
    bars = p['bars']
    h = Hand(hand)
    order = (lambda ks: tuple(sorted(ks))) if hand == 'R' else (lambda ks: tuple(sorted(ks, reverse=True)))
    where = [bar_index(bars, s.on) for s in out]
    need, seen = {}, {}  # stroke -> how much it is needed; a move or a shape -> the bar that last showed it
    shapes = set()
    for k, (s, fs) in enumerate(zip(out, got)):
        keys = order(fs)
        mine = tuple(fs[x] for x in keys)
        before = got[k - 1] if k else None
        after = got[k + 1] if k + 1 < len(out) else None
        fresh = before is None or s.on - out[k - 1].on >= 4 or rows[k] != rows[k - 1]
        told = lambda o: tuple((sign * (x - keys[0]), black(x), o[x]) for x in order(o)) if o else None
        move = (told(before), told(fs), told(after)) if len(fs) == 1 else told(fs)
        if len(fs) == 1:
            key, f = keys[0], mine[0]
            if fresh:
                weight = 3
            elif len(before) == 1:
                ((was, g),) = before.items()
                way = sign * (key - was)
                far = abs(h.seat(keys, mine) - h.seat((was,), (g,)))
                weight = 4 if way * (f - g) < 0 else 3 if f == g and way or far >= 3 else 2 if not way and f != g else 0
            else:
                weight = (
                    2
                    if abs(h.seat(keys, mine) - h.seat(order(before), tuple(before[x] for x in order(before)))) >= 3
                    else 0
                )
            if (
                hand == 'L'
                and f == 5
                and (before is None or key < min(before) - 4)
                and (after is None or max(after) > key + 4)
            ):
                weight = 0  # a lone bass
        else:
            shape = tuple(sign * (x - keys[0]) for x in keys), tuple(black(x) for x in keys), mine
            odd = mine != h.grip(keys)[0][1] or len(set(mine)) < len(mine)
            octave = len(fs) == 2 and abs(keys[-1] - keys[0]) == 12 and set(mine) == {1, 5}
            weight = 0 if octave else 2 if odd else 1 if shape not in shapes else 0
            shapes.add(shape)
        if weight and where[k] - seen.get(move, -99) > 8:
            need[k] = weight
            seen[move] = where[k]
    shown = [{} for _ in out]
    for i in sorted(set(where)):
        here = range(bisect.bisect_left(where, i), bisect.bisect_right(where, i))
        most = room = max(1, round(sum(len(got[k]) for k in here) / SPARSE))
        for k in sorted((k for k in here if k in need), key=lambda k: (-need[k], k)):
            # a chord that needs its fingers has them, where nothing else in the bar has
            if len(got[k]) <= room or room == most and need[k] > 1:
                shown[k] = dict(got[k])
                room -= len(got[k])
            if room <= 0:
                break
    return shown
