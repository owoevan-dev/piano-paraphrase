"""How the notes are played: tempo, loudness, small timing, the pedal, and how long each key stays down."""

import bisect
import collections
import hashlib
import math

from . import hands, settle
from .cards import meter_name, techniques
from .song import EPS, Seconds

CATCH, CATCH_SOON, CLEAR = 65.0, 40.0, 12.0
# what the arrangement keeps of each event; card, source part and the source attacks matched say where a note came from
EVENT_KEYS = (
    'on',
    'dur',
    'pitch',
    'hand',
    'voice',
    'kind',
    'group',
    'roll',
    'orn',
    'vel',
    'ms',
    'hold',
    'tune',
    'row',
    'piece',
    'motif',
    'card',
    'src',
    'match',
    'accent',
)


def division(bar):
    """A bar's division as the arrangement and its score write it, in quarters or eighths as it is named: every one not
    its meter's own, and its own too wherever the meter has another (6/8 as 3+3, so that a stated default comes back
    from the score as stated); none where the meter has one division only (4/4, 3/4)."""
    from .meter import compositions, default, unit_and_count

    # its groups are quarters, and a score counts x/2 in halves: none written there (3/2 came back as 6/2)
    if bar.den < 4:
        return None
    name = meter_name(bar)
    if ' = ' in name:
        return name.split(' = ')[1]
    try:
        _, n = unit_and_count(bar.num, bar.den)
        return '+'.join(map(str, default(bar.num, bar.den))) if len(compositions(n)) >= 2 else None
    except (ValueError, ZeroDivisionError):
        return None


# ---- tempo, before any note is laid
def shape_tempo(f):
    """The song's tempo map with the plan's freedom in it: arcs over the phrases of free rows, broadening where the plan
    asks."""
    base = f.laid = Seconds(f.tempo)  # as the plan lays it, which a figure goes by (`growing`)
    marks = sorted({b for b, _ in f.tempo})
    # and the same map without a broadening join's own rit, against which the join's pattern reads what it adds
    out, unjoined = [], []
    for row in f.rows:
        free = row.time.get('feel') == 'free'
        # as pieces.reserve plays it: not at the song's end
        broaden = row.join.get('kind') == 'broaden' and row.n < len(f.rows) - 1
        rit, accel = row.time.get('rit', 0.12 if broaden else 0), row.time.get('accel', 0)
        last = f.bars[row.last - 1]
        tail = min(row.end - row.start, max(last.length, 4 if rit > 0.2 else 0))
        bars = f.bars[row.first - 1 : row.last]
        phrase = [
            bars[k : k + (4 if len(bars) > 2 else len(bars))]
            for k in range(0, len(bars), 4 if len(bars) > 2 else max(1, len(bars)))
        ]
        steps = {row.start} | {m for m in marks if row.start - EPS <= m < row.end - EPS}
        if free:
            t = row.start
            while t < row.end - EPS:
                steps.add(round(t, 6))
                t += 0.5
        if rit or accel:
            t = max(row.start, row.end - tail) if rit else row.start
            while t < row.end - EPS:
                steps.add(round(t, 6))
                t += 0.5
        for t in sorted(steps):
            v = base.bpm(t)
            u = None
            if free:
                ph = next(p for p in phrase if p[0].start - EPS <= t < p[-1].end - EPS)
                x = (t - ph[0].start) / (ph[-1].end - ph[0].start)
                v *= 1 + 0.055 * math.sin(math.pi * min(1, x * 1.15)) - 0.03
                if x > 0.86:
                    v *= 1 - 0.5 * (x - 0.86)
            if broaden and 'rit' not in row.time:
                u = v * (1 + accel * ((t - row.start) / (row.end - row.start)) ** 1.3 if accel else 1)
            if rit and t >= row.end - tail - EPS:
                x = (t - (row.end - tail) + 0.25) / tail
                v *= 1 - rit * min(1, x) ** 1.6
            if accel:
                v *= 1 + accel * ((t - row.start) / (row.end - row.start)) ** 1.3
            out.append((round(t, 6), round(v, 2)))
            unjoined.append((round(t, 6), round(v if u is None else u, 2)))

    def tidy(steps):
        clean = []
        for t, v in steps:
            if clean and abs(clean[-1][0] - t) < EPS:
                clean[-1] = (t, v)
            elif not clean or abs(clean[-1][1] - v) > 1e-6:
                clean.append((t, max(30.0, min(300.0, v))))
        return clean

    clean = tidy(out)
    f.tempo, f.seconds, f.unjoined = clean, Seconds(clean, f.swing), Seconds(tidy(unjoined), f.swing)


# ---- pedal
def jazz_changes(f, en):
    """The changes a jazz harmony asks for (a change at every chord, and at every beat in jazz rows): the start of every
    chord with tensions, however short, and in a row whose chords mostly carry tensions every beat where the left
    hand strikes something new to take the sound's place (a lift where nothing is struck opens a silence H4 counts).
    `spared` keeps them all."""
    out = {round(c.start, 4) for c in f.chords if c.tensions}
    if en is None:
        return out
    lh = {round(e['on'], 4) for e in en.ev if e['hand'] == 'L'}
    for row in f.rows:
        if row.pedal == 'held':
            continue
        cs = f.chords_in(row.start, row.end)
        total = sum(b - a for a, b, _ in cs)
        if not total or sum(b - a for a, b, c in cs if c.tensions) < 0.5 * total:
            continue
        for bar in f.bars[row.first - 1 : row.last]:
            out |= {round(bar.start + o, 4) for o, _ in bar.pulses if round(bar.start + o, 4) in lh}
    return out


def pedal_changes(f, en=None):
    """The beats at which the pedal is changed (lifted and caught again)."""
    out = set()
    for row in f.rows:
        how = row.pedal or 'harmony'
        if how == 'dry':
            continue
        for bar in f.bars[row.first - 1 : row.last]:
            if how in ('half', 'strokes'):
                out |= {round(bar.start + bar.pulses[g[0]][0], 4) for g in bar.groups}
            if how == 'pulse':
                out |= {round(bar.start + o, 4) for o, _ in bar.pulses}
            if how in ('bar', 'held'):
                out.add(round(bar.start, 4))
        out.add(round(row.start, 4))
        for a, b, c in f.chords_in(row.start, row.end):
            if b - a >= 0.7 and abs(c.start - a) < EPS:
                out.add(round(a, 4))
        if how != 'dry':
            out |= {t for t in jazz_changes(f, en) if row.start - EPS <= t < row.end - EPS}
    for a, b, s in f.keeps:
        if s == 'all':
            out = {t for t in out if not a - EPS <= t < b - EPS}
            out.add(round(b, 4))
    return sorted(t for t in out if t < f.length - EPS)


def spared(en, changes):
    """The changes that stay: one that only freshens the sound inside a chord is left out where nothing is struck to
    take the sound's place, and where a tune note sounds on over it and its hand has gone to a run."""
    # a jazz harmony's changes all stay
    starts = {round(c.start, 3) for c in en.f.chords} | {round(t, 3) for t in jazz_changes(en.f, en)}
    ends = {round(b, 3) for a, b, s in en.f.keeps if s == 'all'}
    runs = sorted(e['on'] for e in en.ev if e['kind'] in ('run', 'again') and e['hand'] == 'R')
    tune = [e for e in en.ev if e['kind'] == 'tune' and e['dur'] >= 0.75]
    struck = {round(e['on'], 2) for e in en.ev}
    out = []
    for t in changes:
        if round(t, 3) not in starts and round(t, 3) not in ends:
            if round(t, 2) not in struck:
                continue
            held = [e for e in tune if e['on'] < t - 0.05 and e['on'] + e['dur'] > t + 0.3]
            if any(r < e['on'] + e['dur'] for e in held for r in runs[bisect.bisect_left(runs, t - 0.3) :][:1]):
                continue
        out.append(t)
    return out


def ninth_clear(en, changes):
    """More changes where a voice of a jazz chord's accompaniment is struck a minor ninth from one that only the pedal
    still holds (its key up, no change since): the foot lets the other go, as a pianist's does (no minor ninth in the
    voicing). A written b9 over a dominant's root stays."""
    from .check import _root

    out = set(changes)
    acc = sorted(
        (e for e in en.ev if e['voice'] not in ('tune', 'motif') and e['kind'] != 'tune'), key=lambda e: e['on']
    )
    for c in en.f.chords:
        if not c.tensions:
            continue
        root = _root(c.symbol, c.transposed or 0)
        b9 = (root + 4) % 12 in c.pcs and (root + 10) % 12 in c.pcs and (root + 1) % 12 in c.tensions
        for e in (e for e in acc if c.start - 0.13 - EPS <= e['on'] < c.end - EPS):
            for x in acc:
                if x['on'] >= e['on'] - EPS:
                    break
                up = x['on'] + x['dur']
                if (
                    up > e['on'] + EPS
                    or abs(x['pitch'] - e['pitch']) != 13
                    or b9
                    and min(x['pitch'], e['pitch']) % 12 == root
                ):
                    continue
                if (
                    any(up - EPS <= t <= e['on'] + EPS for t in out)
                    or en.f.row_at(e['on']).pedal == 'dry'
                    or en.f.protected(e['on'])
                ):
                    continue
                out.add(round(e['on'], 4))
    return sorted(out)


def low_clear(en, changes):
    """More changes where the bass walks: a low note that comes within four semitones of another one still ringing
    clears the pedal, or the two would turn to mud."""
    out, low = (
        set(changes),
        sorted(
            (
                e
                for e in en.ev
                if e['pitch'] < 48
                and (
                    e['kind'] in ('bass', 'bass1', 'approach', 'motif', 'tune', 'octave')
                    or e['voice'] in ('motif', 'tune')
                )
            ),
            key=lambda e: e['on'],
        ),
    )
    changes = sorted(out)
    ringing, k = [], 0
    for e in low:
        while k < len(changes) and changes[k] <= e['on'] + 1e-4:
            ringing = [q for q in ringing if q[1] > changes[k] + 0.05]
            k += 1
        if (
            any(0 < abs(p - e['pitch']) < 5 for p, _ in ringing)
            and not any(abs(c - e['on']) < 1e-3 for c in changes)
            and not en.f.protected(e['on'])
        ):
            row = en.f.row_at(e['on'])
            if row.pedal != 'dry':
                out.add(round(e['on'], 4))
            ringing = []
        ringing.append((e['pitch'], e['on'] + e['dur']))
    return sorted(out)


def pedal(en, changes, catches):
    """[[beat, 0 or 127]]: up at each change, down again once the new sound is there; up in dry rows and places, in
    protected silences and in the second part of a stroke."""
    f, sec = en.f, en.f.seconds
    ons = sorted({round(e['on'], 4) for e in en.ev})
    off = sorted(
        [(a, b) for a, b, s in f.keeps if s == 'all']
        + [(r.start, r.end) for r in f.rows if r.pedal == 'dry']
        + [tuple(x) for x in en.dry]
    )
    out = []
    for i, t in enumerate(changes):
        if any(a - EPS <= t < b - EPS for a, b in off):
            out.append([t, 0])
            continue
        row = f.row_at(t)
        stop = changes[i + 1] if i + 1 < len(changes) else f.length
        ends = [a for a, b in off if t + EPS < a < stop - EPS]
        if row.pedal == 'strokes':
            lift = t + 0.72 * (stop - t)
            # dry between the strokes, but no hole where none follows soon
            after = [x for x in ons if lift + EPS < x < stop - EPS] + [stop]
            if sec(after[0]) - sec(lift) < 0.3 and all(sec(y) - sec(x) < 0.42 for x, y in zip(after, after[1:])):
                ends.append(lift)
        up = min(ends) if ends else None
        out.append([t, 0])
        down = sec.beat(sec(t) + catches.get(t, CATCH) / 1000)
        if down < (up if up is not None else stop) - 0.01:
            out.append([down, 127])
            if up is not None and up < stop - EPS:
                out.append([up, 0])
    out.append([f.length - 0.02, 0])
    out.sort(key=lambda x: (x[0], x[1]))
    clean = []
    for t, v in out:
        if clean and clean[-1][1] == v == 0:
            continue
        clean.append([round(t, 4), v])
    if clean and clean[-1][1]:  # (a bar of one 32nd ended with the pedal down)
        clean.append([round(max(f.length, clean[-1][0] + 0.01), 4), 0])
    return clean


# ---- loudness
def level(f, beat):
    row = f.row_at(min(beat, f.length - 0.01))
    x = max(0.0, min(1.0, (beat - row.start) / max(0.01, row.end - row.start)))
    d = row.dyn
    a, b, shape = d['from'], d['to'], d.get('shape', 'level')
    v = a + (b - a) * (x**1.4 if shape == 'grow' else x**0.8 if shape == 'fade' else x)
    depth = d.get('depth', 6 if shape in ('arch', 'dip') else 0)
    if depth:
        n = row.last - row.first + 1
        size = 4 if n % 4 == 0 or n > 5 else n
        bar = f.bar_at(beat)
        into = (bar.n - row.first) % size
        y = (into + (beat - bar.start) / bar.length) / size
        v += (1 if shape != 'dip' else -1) * depth * (math.sin(math.pi * y) - 0.55)
    return v


def unit(seed, *what):
    """A number near 0 (normal, at most 2.2 away) that belongs to one note."""
    h = hashlib.sha256((str(seed) + ':' + ':'.join(str(w) for w in what)).encode()).digest()
    u, w = (int.from_bytes(h[k : k + 6], 'big') / 2**48 for k in (0, 6))
    return max(-2.2, min(2.2, math.sqrt(-2 * math.log(max(u, 1e-12))) * math.cos(2 * math.pi * w)))


def drift(f):
    """One player's wandering around the beat, the same for both hands (ms a sixteenth)."""
    out, x = [], 0.0
    n = int(f.length * 4) + 2
    for i in range(n):
        row = f.row_at(min(i / 4, f.length - 0.01))
        sd = 5.5 if row.time.get('feel') == 'free' else 2.4
        x = 0.72 * x + sd * 0.69 * unit(f.seed, 'drift', i)
        out.append(max(-14.0, min(14.0, x)))
    return out


def play(en):
    """Velocity, small timing, the pedal and key-down times of every event; the arrangement as one JSON-able object."""
    f, ev, sec = en.f, en.ev, en.sec
    wander = drift(f)
    silent_ends = sorted(round(b, 4) for a, b, s in f.keeps if s == 'all')
    med = {}
    for r in f.rows:
        ps = sorted(e['pitch'] for e in ev if e['row'] == r.n and e['kind'] == 'tune')
        med[r.n] = ps[len(ps) // 2] if ps else 72
    together = collections.defaultdict(list)
    for e in ev:
        together[round(e['on'], 4)].append(e)
    new, left = hasattr(en.level, 'settings'), collections.defaultdict(float)
    for e in sorted(ev, key=lambda e: (e['on'], e['pitch'])) if new else ev:
        base = level(f, e['on'])
        w = en.weight(e['on'])
        v = base + e['off']
        if e['kind'] == 'tune':
            v += {3: 3, 2: 1.5, 1: 0, 0: 0, -1: -1.5}[w] + max(-4, min(5, 0.28 * (e['pitch'] - med.get(e['row'], 72))))
        elif e['voice'] != 'tune':
            v += {3: 2, 2: 1, 1: 0, 0: -0.5, -1: -1.5}[w]
        v += unit(f.seed, 'touch', e['hand'], round(e['on'], 3), e['pitch']) * (1.0 if e['voice'] == 'tune' else 1.9)
        # what rounding takes from a tune note the row's next one has, so that the row is as loud as its plan says (of
        # two phrases a fiftieth apart the softer rounded up, and more arc was less)
        if new and e['kind'] == 'tune':
            v += left[e['row']]
            left[e['row']] = v - round(v)
        e['vel'] = int(max(16, min(124, round(v))))
    for g in together.values():  # the tune stays in front of what is struck with it
        tune = [e for e in g if e['kind'] == 'tune']
        if not tune:
            continue
        front = max(e['vel'] for e in tune)
        for e in g:
            if e['voice'] != 'tune' and not (e['hand'] == 'L' and (e['kind'] in ('bass', 'bass1') or e['pitch'] < 48)):
                e['vel'] = max(16, min(e['vel'], front - 7))
            elif e['voice'] != 'tune':
                e['vel'] = max(16, min(e['vel'], front + 4))
            elif e['kind'] == 'octave':
                e['vel'] = max(16, min(e['vel'], front - 5))
        # a doubling above is the top of its octave: it sings, the note below as an octave's lower note does
        for t in tune:
            over = t.get('cover') and next(
                (e for e in g if e['hand'] == t['hand'] and e['voice'] == 'octave' and e['pitch'] == t['cover'][0]),
                None,
            )
            if over:
                over['vel'], t['vel'] = t['vel'], max(16, t['vel'] - 9)
    before, last = {}, {}  # how long ago the same hand struck: no early tune in a run
    for e in sorted(ev, key=lambda e: e['on']):
        k = (e['hand'], round(e['on'], 4))
        if k not in before:
            before[k] = (sec(e['on']) - last.get(e['hand'], -9)) * 1000
            last[e['hand']] = sec(e['on'])
    for e in ev:
        ms = wander[min(len(wander) - 1, int(round(e['on'] * 4)))]
        g = together[round(e['on'], 4)]
        if e['voice'] == 'tune':
            ms -= min(6 if e['vel'] > 80 else 10, 0.02 * before.get((e['hand'], round(e['on'], 4)), 500))
        elif not e.get('roll'):
            same = sorted(x['pitch'] for x in g if x['hand'] == e['hand'])
            if len(same) >= 3:
                ms += 1.8 * same.index(e['pitch'])
            if len(g) >= 5 and e['hand'] == 'L' and e['pitch'] < 45:
                ms -= 5
        ms += 0.9 * unit(f.seed, 'time', e['hand'], round(e['on'], 3), e['pitch'])
        if e['on'] < 0.05 or any(0 <= e['on'] - b < 0.02 for b in silent_ends):
            ms = max(0.0, ms)
        e['ms'] = round(max(-40.0, min(40.0, ms)), 2)
    # with the notes, for the jazz rows' beats
    changes = ninth_clear(en, low_clear(en, spared(en, pedal_changes(f, en))))
    ease(en, changes)
    settle.one_key_a_roll(en.ev)
    pairs(en)
    catches = keys_down(en, changes)
    let_go(en)
    ped = pedal(en, changes, catches)
    ped = catch_after_runs(en, changes, catches, ped)
    if hasattr(en.level, 'settings'):
        from .borrow import uncovered

        uncovered(en)
    return arrangement(en, ped)


# ---- clashes with the tune, after the keys have their times
# the kinds of note that give way there; the last three come from the song's own parts
LET_GO = ('mid', 'inner', 'again', 'approach', 'run', 'octave', 'up', 'second', 'counter')
CLASH = (1, 13, 25, 37)


def pairs(en):
    """A stop-time hit and its left-hand stroke (`pieces.vamp`) sound together: where relief or the hands' timing took
    one side away, the other goes too, except a left-hand stroke that is its chord's first bass (`bass1`), which
    stays alone rather than leave a hole."""
    sides = collections.defaultdict(set)
    for e in en.ev:
        if e.get('pair'):
            sides[e['pair']].add(e['hand'])
    alone = {k for k, v in sides.items() if len(v) < 2}
    keep = {e['pair'] for e in en.ev if e.get('pair') in alone and e['hand'] == 'L' and e['kind'] == 'bass1'}
    if alone:
        en.ev[:] = [e for e in en.ev if e.get('pair') not in alone or e.get('pair') in keep]


def let_go(en):
    """A chord tone, run or octave note whose key is still down when a tune note a semitone (or a minor ninth) away is
    struck lets go 5 ms before it. A key may always go up earlier; the bass and the tune are never touched. A note
    written at the tune note's own onset is struck with it (H6's first part judges it); one struck less than 25 ms
    before goes up as soon as a key can (20 ms). The tune notes of bars in `en.stand_down` are left alone
    (make.arranged)."""
    sec, down = en.sec, getattr(en, 'stand_down', set())
    if down == 'all':
        return
    att = {id(e): sec(e['on']) + e.get('ms', 0) / 1000 for e in en.ev}
    others = sorted((e for e in en.ev if e['kind'] in LET_GO), key=lambda e: att[id(e)])
    times = [att[id(e)] for e in others]
    longest = max((o['hold'] for o in others), default=0.0)
    for t in sorted((e for e in en.ev if e['kind'] == 'tune'), key=lambda e: att[id(e)]):
        if down and en.f.bar_at(t['on']).n in down:
            continue
        ta = att[id(t)]
        for o in others[bisect.bisect_left(times, ta - longest - 1e-4) : bisect.bisect_left(times, ta)]:
            if round(o['on'], 3) == round(t['on'], 3):
                continue  # written with it: H6's first part judges that
            if abs(o['pitch'] - t['pitch']) in CLASH and att[id(o)] + o['hold'] > ta - 0.005:
                o['hold'] = round(max(0.02, ta - 0.005 - att[id(o)]), 4)


def catch_after_runs(en, changes, catches, ped):
    """A run or octave note that only the pedal holds into a tune note a semitone (or a minor ninth) away, for half of
    that note or more, gets a pedal change at the tune note's beat: unless the pedal with that change would end a
    note of the left hand's bass (`bass`, `bass1`, or the lowest left-hand note sounding at the change) sooner than
    the pedal without it, anywhere (a change also moves the early lifts of `strokes`), or the place is a protected
    silence, a dry row or a tune-scope keep. The basses are the events found on the pedal as it stands, compared by
    identity on the pedal with the change. Where a change is refused for a bass, and the notes that rub are doublings
    of the tune an octave down (`octave`), those doublings go instead, if their chord keeps its bass without them.
    Judged in time order on the pedal as it then stands: a clash an earlier change or omission has already ended asks
    for nothing. Bars in `en.stand_down` are left alone (make.arranged)."""
    from .check import Reader, bass_holds, chord_members

    f, sec, down = en.f, en.sec, getattr(en, 'stand_down', set())
    song_bass = [(n.on, n.pitch) for n in f.bass]
    if down == 'all':
        return ped
    off = [(a, b) for a, b, s in f.keeps] + [(r.start, r.end) for r in f.rows if r.pedal == 'dry']
    # a tune doubled above is one line in octaves: a copy that rubs gets its change of pedal, and is not taken out of
    # the line
    over = {(round(e['on'], 4), e['cover'][0]) for e in en.ev if e.get('cover')}
    doubled = {on for on, _ in over}

    def rubbing(r, t):
        t0, t1 = t['_t'], max(t['_t'] + 0.02, r.rings(t))
        return [
            o
            for o in r.ev
            if o['kind'] in ('run', 'octave')
            and o['_t'] < t0
            and round(o['on'], 3) != round(t['on'], 3)
            and o['_up'] <= t0
            and abs(o['pitch'] - t['pitch']) in CLASH
            and min(t1, r.rings(o)) - t0 >= 0.5 * (t1 - t0)
        ]

    def clashed(r, t):
        return bool(rubbing(r, t))

    def key(e):
        return round(e['on'], 4), e['pitch'], e['kind']

    r = Reader(arrangement(en, ped))
    wanted = sorted(
        {
            round(t['on'], 4)
            for t in r.ev
            if t['kind'] == 'tune'
            and not any(a - EPS <= t['on'] < b - EPS for a, b in off)
            and t['on'] not in changes
            and not (down and f.bar_at(t['on']).n in down)
            and clashed(r, t)
        }
    )

    def guarded(r, lift):
        """The basses to keep, found on the pedal as it stands: every `bass` and `bass1`, and the lowest left-hand note
        sounding at the change."""
        low = [e for e in r.ev if e['hand'] == 'L' and e['_t'] < lift and r.rings(e) > lift]
        lowest = min(low, key=lambda e: e['pitch']) if low else None
        return {key(e) for e in r.ev if e['hand'] == 'L' and (e['kind'] in ('bass', 'bass1') or e is lowest)}

    accepted, now = [], r
    for beat in wanted:
        tunes = [t for t in now.ev if t['kind'] == 'tune' and abs(t['on'] - beat) < 1e-4 and clashed(now, t)]
        if not tunes:
            continue  # an earlier change or omission has already ended the clash
        trial = pedal(en, sorted(set(changes) | set(accepted) | {beat}), catches)
        then = Reader(arrangement(en, trial))
        keep = guarded(now, sec(beat))
        before = {key(e): now.rings(e) for e in now.ev if key(e) in keep}
        after = {key(e): then.rings(e) for e in then.ev if key(e) in keep}
        if not any(k in after and after[k] < v - 0.001 for k, v in before.items()):
            accepted.append(beat)
            ped, now = trial, then
            continue
        # the change would cut a bass: the doublings that rub go instead
        doubles = {
            key(o)
            for t in tunes
            for o in rubbing(now, t)
            if o['kind'] == 'octave' and not (round(t['on'], 4) in doubled and (round(o['on'], 4), o['pitch']) in over)
        }
        gone = set()
        for e in en.ev:
            if key(e) in doubles:
                c = f.chord_at(e['on'])
                members = chord_members([x for x in en.ev if id(x) not in gone], c.start, c.end)
                if not bass_holds(members, c.start, c.end, c.bass, song_bass) or bass_holds(
                    [x for x in members if x is not e], c.start, c.end, c.bass, song_bass
                ):
                    gone.add(id(e))
        if gone:
            en.ev[:] = [e for e in en.ev if id(e) not in gone]
            now = Reader(arrangement(en, ped))
    return ped


def ease(en, changes):
    """The hands once more at the times as performed: an attack that comes a few ms too soon after the last waits for
    the hand; what still cannot be done loses its least note. In new mode what a wait cannot mend goes to the staged
    resolver, at the times as performed, H2a's arm limit with it."""
    new = hasattr(en.level, 'settings')
    for hand in 'RL':
        for _ in range(25):
            gs = []
            for g, evs in settle.build(en, hand, changes):
                times = {}
                for e in evs:
                    times[e['pitch']] = min(times.get(e['pitch'], 1e12), en.sec(e['on']) * 1000 + e['ms'])
                ks = sorted(times)
                gs.append(
                    (
                        hands.group(
                            0,
                            ks,
                            roll=g['roll'],
                            orn=g['orn'],
                            pedal_change=g['change'],
                            tune=g['tune'],
                            beat=g['beat'],
                            times=[times[k] for k in ks],
                        ),
                        evs,
                    )
                )
            gs.sort(key=lambda x: x[0]['t'])
            breaks, _ = hands.judge([g for g, _ in gs], en.level, 1.0, limits=en.limits)
            breaks = [b for b in breaks if b[0] != 'own move']
            where = {}
            for i, (g, _) in enumerate(gs):
                where.setdefault(g['beat'], i)
            gone, waited = set(), False
            for kind, beat, ratio in breaks:
                i = where[beat]
                evs = gs[i][1]
                if kind in ('move', 'next', 'arm', 'same key') and ratio < 1.25 and i:
                    dt = gs[i][0]['t'] - gs[i - 1][0]['end']
                    wait = min(8.0, (ratio - 1) * max(dt, 20) + 0.6)
                    if max(e['ms'] for e in evs) + wait <= 24:
                        for e in evs:
                            e['ms'] = round(e['ms'] + wait, 2)
                        waited = True
                        continue
                if new:
                    continue
                a = min((gs[i][1], gs[i - 1][1] if i else gs[i][1]), key=settle.top)
                x = a[0] if len(a) == 1 and a[0]['prio'] < 60 else settle.lighten(a)
                if x is not None:
                    gone.add(id(x))
            if gone:
                en.ev[:] = [e for e in en.ev if id(e) not in gone]
            if not breaks or new and not waited:
                break
    if new:
        from . import borrow, resolve

        # again where a doubling above the tune went and left its tones over the tune
        for _ in range(3):
            for h, got in resolve.run(en, changes, ms=True, margin=1.0).items():
                for k, v in got.items():
                    en.relieved.setdefault(h, {})[k] = en.relieved.get(h, {}).get(k, 0) + v
            if not borrow.uncovered(en):
                break


# ---- keys
def keys_down(en, changes):
    """How long every key stays down: as written, but a hand that must leave lets go in time, and a key needed again is
    free by then. The hand's path is chosen so that a note which should sound over a change of pedal, the tune's
    first of all, is still down when the pedal catches it. Returns when the pedal must catch sooner than usual:
    {change: ms}."""
    f, sec, catches = en.f, en.sec, {}
    ups, start = [], None  # when the pedal is up: a note that sounds on needs its key there
    for b, v in [[0.0, 0]] + pedal(en, changes, {}):
        t = sec(b) * 1000
        if v < 64 and start is None:
            start = t
        elif v >= 64 and start is not None:
            ups.append((start, t))
            start = None
    ups.append((start if start is not None else sec(f.length) * 1000, sec(f.length) * 1000 + 1000))
    starts = [a for a, _ in ups]
    weight = {'tune': 8.0, 'motif': 6.0, 'octave': 2.5, 'bass1': 1.0}
    width = getattr(en.limits, 'width', None) or hands.W  # the profile's hand, as the path below has it
    for e in en.ev:
        t = sec(e['on']) * 1000 + e['ms']
        e['_t'] = t
        e['hold'] = max(
            35.0,
            (sec(e['on'] + e['dur']) * 1000 - sec(e['on']) * 1000) * e.get('gate', 1.0) - (0 if e.get('gate') else 8),
        )
        # the last time the pedal is up while the note should sound
        k = bisect.bisect_left(starts, t + e['hold'] - 150) - 1
        e['_need'] = min(ups[k][1] + CLEAR, t + e['hold']) if k >= 0 and ups[k][1] > t + 30 else 0.0
    again = collections.defaultdict(list)
    for e in en.ev:
        again[e['pitch']].append(e)
    for g in again.values():
        g.sort(key=lambda e: e['_t'])
        for a, b in zip(g, g[1:]):
            a['hold'] = max(30.0, min(a['hold'], b['_t'] - a['_t'] - 28))
    for hand in 'RL':
        gs = []
        for g, evs in settle.build(en, hand, changes):
            times = {}
            for e in evs:
                times[e['pitch']] = min(times.get(e['pitch'], 1e12), e['_t'])
            ks = sorted(times)
            gs.append(
                (
                    hands.group(
                        0,
                        ks,
                        roll=g['roll'],
                        orn=g['orn'],
                        pedal_change=g['change'],
                        tune=g['tune'],
                        beat=g['beat'],
                        times=[times[k] for k in ks],
                    ),
                    evs,
                )
            )
        gs.sort(key=lambda x: x[0]['t'])
        if not gs:
            continue
        ts = [g['t'] for g, _ in gs]
        want = [{} for _ in gs]
        for i, (g, evs) in enumerate(gs):
            for e in evs:
                for j in range(i + 1, min(len(gs), i + 40)):
                    if ts[j] >= e['_t'] + e['hold'] - 20:
                        break
                    w = weight.get(e['kind'], 0.4) if ts[j] < e['_need'] else 0.02
                    want[j][e['pitch']] = max(want[j].get(e['pitch'], 0), w)
        pos = hands.keeping_path([g for g, _ in gs], en.level, want, en.limits)
        taken = [len(g['keys']) for g, _ in gs]
        order = sorted(((i, e) for i, (g, evs) in enumerate(gs) for e in evs), key=lambda x: (-x[1]['prio'], x[0]))
        for i, e in order:
            g = gs[i][0]
            end = e['_t'] + e['hold']
            if g['roll']:  # a roll wider than the hand lets its lowest keys go as the hand climbs
                beyond = [g['at'][k] for k in g['keys'] if k - e['pitch'] > width]
                if beyond:
                    end = min(end, min(beyond) - 4)
            for j in range(i + 1, len(gs)):
                n = gs[j][0]
                if n['t'] >= end:
                    break
                if not pos[j] <= e['pitch'] <= pos[j] + width:
                    end = n['t'] - max(hands.fly(abs(pos[j] - pos[j - 1])), 22)
                    break
                if taken[j] + 1 > 5:
                    end = n['t'] - 22
                    break
                taken[j] += 1
            e['hold'] = max(30.0, min(e['hold'], end - e['_t']))
        for g, evs in gs:
            if g['change']:
                c = min(changes, key=lambda c: abs(c - g['beat']))
                first = min((e['_t'] + e['hold'] for e in evs), default=0) - sec(c) * 1000
                if first < CATCH + CLEAR:
                    catches[c] = max(CATCH_SOON, min(catches.get(c, CATCH), first - CLEAR))
    for e in en.ev:
        e['hold'] = round(e['hold'] / 1000, 4)
        e.pop('_t')
        e.pop('_need')
    return catches


def goes_on(c, n):
    """Whether a frame's chord and the next are two pieces of one chord of the song, cut by a row's edge (rows are
    phrases: a chord pushed into a phrase's first bar begins in the row before)."""
    a, b = getattr(c, 'of', None), getattr(n, 'of', None)
    return bool(a and b) and a[:2] == b[:2] and abs(a[3] - b[2]) < 1e-6 and abs(c.end - n.start) < 1e-6


def arrangement(en, ped):
    from .borrow import heard

    f = en.f
    rows = []
    for r in f.rows:
        # new mode's record, as this arrangement played it (1.3)
        rows.append(
            {
                'n': r.n,
                'section': r.section,
                'first': r.first,
                'last': r.last,
                'start': r.start,
                'end': r.end,
                'src': r.src,
                'does': r.does,
                'energy': r.energy,
                'key': r.key,
                'tune': r.tune,
                'left': r.left,
                'fill': r.fill,
                'join': r.join,
                'dyn': r.dyn,
                'time': r.time,
                'pedal': r.pedal,
                'piece': r.piece,
                'instead': r.tune.get('instead') if r.tune.get('set') == 'none' else None,
                'why': r.spec.get('why'),
                'insert': r.spec.get('insert'),
                **({'parts': heard(en, r)} if isinstance(r.spec.get('parts'), dict) else {}),
            }
        )
    keys = EVENT_KEYS
    # new mode's profile
    settings = {'settings': f.floridness.settings()} if hasattr(f.floridness, 'settings') else {}
    if 'parts_sections' in f.plan:  # and the song's parts, read (evidence for check)
        settings['parts_sections'] = f.plan['parts_sections']
    if getattr(f, 'colour', None):  # the harmony colour's cadences, made or refused
        settings['colour'] = f.colour
    # what the staged resolver could not part, and the cards' opportunities, frozen as they were written
    if settings:
        settings['unresolved'] = getattr(en, 'unresolved', [])
        settings['opportunities'] = getattr(en, 'opportunities', [])
    # each note of the song as read, by its id as the tune keeps it: how long it was
    whole = {f'{n.part}/{n.id}': n.dur for v in f.song.notes.values() for n in v}
    # a refused fill has no run: a join's runs are not its notes
    return {
        'schema': 'piano-paraphrase/arrangement-1',
        'title': f.song.title,
        'floridness': f.floridness,
        **settings,
        **({'design': f.plan['design']} if 'design' in f.plan else {}),  # the plan's four answers
        'seed': f.seed,
        'length': f.length,
        'tempo': [[b, v] for b, v in f.tempo],
        **({'swing': f.swing.said()} if f.swing else {}),
        'bars': [
            {
                'n': b.n,
                'start': b.start,
                'length': b.length,
                'num': b.num,
                'den': b.den,
                'src': b.src,
                **({'groups': division(b)} if division(b) else {}),
                **({'straight': True} if f.swing and b.straight else {}),
            }
            for b in f.bars
        ],
        'rows': rows,
        'chords': [
            {
                'symbol': c.symbol,
                'start': c.start,
                'end': c.end,
                'bass': c.bass,
                'defining': sorted(c.defining),
                'third': sorted(c.third),
                'pcs': sorted(c.pcs),
                'transpose': c.transposed,
                **({'tensions': sorted(c.tensions)} if c.tensions else {}),
                **({'original': c.original} if getattr(c, 'original', None) else {}),
                **({'into_next': True} if settings and goes_on(c, n) else {}),
            }
            for c, n in zip(f.chords, f.chords[1:] + [None])
        ],
        # a tune note shorter than the song's note it was read from keeps that length: cut where the tune's next note
        # begins, or at its row's end, it was not so short in the song
        'tune': [
            {'id': n.id, 'on': n.on, 'dur': n.dur, 'pitch': n.pitch, 'row': n.row}
            | ({'whole': whole[n.id]} if whole.get(n.id, 0) > n.dur + 1e-6 else {})
            for n in f.tune
        ],
        'keeps': [[a, b, s] for a, b, s in f.keeps],
        'song_bass': [[n.on, n.pitch] for n in f.bass],
        'events': [{k: e[k] for k in keys if e.get(k) is not None and e.get(k) is not False} for e in en.ev],
        'pedal': ped,
        'relieved': getattr(en, 'relieved', {}),
        'missing': en.missing,
        'dry': [list(x) for x in en.dry],
        'fills': [
            dict(
                x,
                notes=sum(1 for e in en.ev if e['kind'] == 'run' and e.get('run') == x['run'])
                if x['run'] is not None
                else 0,
            )
            for x in getattr(en, 'fills', [])
        ],
        'asked': [
            {
                'row': r.n,
                'plan row': r.n + 1,
                'left': r.left['asked'],
                'played': r.left['fig'] + (' (slower)' if r.left['fig'] == r.left['asked'] else ''),
                **({'why': r.left['why']} if r.left.get('why') else {}),
            }
            for r in f.rows
            if r.left.get('asked')
        ]
        + [
            {
                'row': r.n,
                'plan row': r.n + 1,
                'left': f'{r.left["fig"]} {r.left["full asked"]:g} full',
                'played': f'{r.left["fig"]} {r.left["full"]:g} full',
                **({'why': r.left['why']} if r.left.get('why') else {}),
            }
            for r in f.rows
            if 'full asked' in r.left and not r.left.get('asked')
        ],
        'techniques': techniques(en, f),
        **({'hand_over_hand': en.hoh} if getattr(en, 'hoh', None) else {}),
        **(
            {'harmony_evidence': {'beats': "the song's", 'spans': f.song.project['harmony_evidence']}}
            if f.song.project.get('harmony_evidence')
            else {}
        ),
    }
