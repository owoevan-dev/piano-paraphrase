"""What is larger than a figure: settings that place both hands, joins between rows, set pieces for inserted bars,
motifs, and notes the plan writes out."""

import re

from .chords import name as spelled
from .chords import pitch, scale_over, TONICS
from .figures import arch, inside, middle, near, run_paths, stack, step_below, tones
from .song import EPS
from . import growing, hands, idea, left, profile

MARGIN = 1.05


def _list(x):
    return [] if x is None else x if isinstance(x, list) else [x]


# ---- places taken before anything is laid there
def reserve(en, row):
    j = row.join
    kind = j.get('kind', 'none')
    if kind != 'none' and row.n == len(en.f.rows) - 1:  # the song ends there: nothing to join into
        en.missing.append(f'bar {row.last}: the song ends there, so no {kind}')
        kind = j['kind'] = 'none'
        j['why'] = 'end'
    # the row slows by its own time already: the join adds nothing, and says so
    if kind == 'broaden' and 'rit' in row.time:
        en.missing.append(f'bar {row.last}: the row slows by its own time, so no broaden')
        kind = j['kind'] = 'none'
        j['why'] = 'slows'
    if (
        kind in ('rush_up', 'fall', 'closing', 'walk', 'swell', 'pickup_run', *WAYS_IN)
        and row.tune.get('set') == 'left'
    ):
        en.missing.append(f'bar {row.last}: the left hand has the tune there, so no {kind}')
        kind = j['kind'] = 'none'
        j['why'] = 'left tune'
    if kind in ('breath', 'rush_up', 'fall', 'closing', 'walk', 'swell', 'pickup_run', *WAYS_IN):
        _, d = en.pulse(row.end - 0.01)
        two = en.tail(row.end, 2)  # the last two pulses by their own lengths (2+2+3: 2.5 quarters, not 3)
        # a breath of an eighth where pulses of two and three eighths share the bar
        half = 0.5 if en.f.bar_at(row.end - 0.01).mixed else 0.5 * d
        j.setdefault(
            'beats',
            {
                'breath': half,
                'rush_up': two,
                'fall': two,
                'closing': two,
                'walk': two,
                'swell': en.f.bars[row.last - 1].length,
                'pickup_run': two,
                'stop': en.f.bars[row.last - 1].length,
                'push': growing.last_pulse(en.f.bars[row.last - 1]),
                'hush': en.f.bars[row.last - 1].length,
            }[kind],
        )
        j['beats'] = min(j['beats'], row.end - row.start)
        # a join begins in the row's last chord: the one before keeps its bass at its start (in 3/8 two pulses are two
        # bars, and a walk took a chord's bass)
        last = en.f.chord_at(row.end - 0.01)
        if kind not in ('breath', 'stop', 'hush') and last is not None and row.end - last.start >= 0.5 - EPS:
            j['beats'] = min(j['beats'], row.end - max(last.start, row.start))
        # the song keeps the breath's own span silent already, in one keep or several
        if kind == 'breath' and covered(
            row.end - j['beats'], row.end, [(s, e) for s, e, sc in en.f.keeps if sc == 'all']
        ):
            en.missing.append(f'bar {row.last}: the song keeps that silence already, so no breath')
            j['kind'], j['why'] = 'none', 'kept'
            j.pop('beats', None)
            return
        # a note the plan keeps ringing: no breath cuts it (the breath halved it, and H1 read the halved note)
        if kind == 'breath' and any(
            s == 'tune' and x < row.end - EPS and y > row.end - j['beats'] + EPS for x, y, s in en.f.keeps
        ):
            en.missing.append(f'bar {row.last}: a note rings on there as the plan keeps it, so no breath')
            j['kind'], j['why'] = 'none', 'tune'
            j.pop('beats', None)
            return
        # a tune note held over into the next row, kept there or not: no breath cuts it (six quarters cut to three and a
        # half)
        if kind == 'breath' and any(n.on < row.end - EPS and n.end > row.end + EPS for n in en.notes):
            en.missing.append(f'bar {row.last}: a tune note is held over into the next row, so no breath')
            j['kind'], j['why'] = 'none', 'tune'
            j.pop('beats', None)
            return
        a = row.end - j['beats']
        quiet = min(
            (x for x, y, s in en.f.keeps if s == 'all' and a - EPS <= x < row.end - EPS and y > x + EPS), default=None
        )
        if kind in WAYS_IN and any(s == 'all' and x < a - EPS and y > a + EPS for x, y, s in en.f.keeps):
            quiet = a  # nor does a way into the arrival begin in one
        if quiet is not None and kind != 'breath':  # the song keeps a silence there: the join ends where it begins
            if quiet - a < d - EPS:
                en.missing.append(f'bar {row.last}: the song keeps a silence there, so no {kind}')
                kind = j['kind'] = 'none'
                j['why'] = 'silence'
                return
            j['end'] = round(quiet, 6)
        b = j.get('end', row.end)
        # the tune goes on there: the run has no hand free, the bass walks
        if kind == 'pickup_run' and any(a - EPS <= n.on < b - EPS for n in en.notes):
            kind = j['kind'] = 'walk'
            j['why'] = 'tune'
        if kind == 'pickup_run' and len(_accelerating(en, a, b)) < 4:  # no room to speed up: the bass walks
            kind = j['kind'] = 'walk'
            j['why'] = 'steps'
        # the tune holds the right hand, and at settings 1 and 2 the left does not cross up to fall under it: the bass
        # walks instead
        if kind == 'fall' and en.level <= 2 and any(a - EPS <= n.on < b - EPS for n in en.notes):
            kind = j['kind'] = 'walk'
            j['why'] = 'tune'
        # too few steps at this setting and tempo for a run: the bass walks instead
        if kind in ('rush_up', 'fall', 'closing') and len(_join_grid(en, kind, a, b, 'end' in j)) < 5:
            kind = j['kind'] = 'walk'
            j['why'] = 'steps'
        ts = _join_grid(en, kind, a, b, 'end' in j) if kind == 'swell' else []
        if (
            kind == 'swell'
            and sum(1 for x, y in zip(ts, ts[1:]) if left.bass(en.f.chord_at(x), 26) == left.bass(en.f.chord_at(y), 26))
            < 3
        ):
            # too few strokes to swell a bass in octaves: the bass walks instead, over a walk's own two pulses
            kind = j['kind'] = 'walk'
            j['why'] = 'steps'
            j['beats'] = min(j['beats'], two)
            a = row.end - j['beats']
            if 'end' in j and j['end'] <= a + EPS:
                del j['end']
        # nor too few for a run up into the arrival
        if kind == 'push' and len(growing.climb(en, row, a, b)) < 4:
            kind = j['kind'] = 'walk'
            j['why'] = 'steps'
        # a silence leaves room for one step: no walk
        if kind == 'walk' and 'end' in j and len(_join_grid(en, kind, a, b, True)) < 2:
            en.missing.append(f'bar {row.last}: the song keeps a silence there, so no {kind}')
            kind = j['kind'] = 'none'
            j['why'] = 'silence'
            return
        # the tune goes on there: no breath
        if kind == 'breath' and any(a - EPS <= n.on < row.end - EPS for n in en.notes):
            j['kind'] = 'none'
            j['why'] = 'tune'
            return
        if kind == 'breath':
            en.f.keeps.append((a, row.end, 'all'))
        else:
            en.busy['L'].append((a, j.get('end', row.end)))
            if kind not in ('walk', *WAYS_IN) and not any(a - EPS <= n.on < row.end - EPS for n in en.notes):
                en.busy['R'].append((a, j.get('end', row.end)))
    for w in row.write:
        a, b, items = read_written(en, row, w)
        en.to_write += [(t, ps) for t, _, ps, _ in items]
        if w.get('over', True):
            en.busy[w.get('hand', 'R')] += (
                [(x, y) for x, y in en._open(a, b)] if w.get('hand', 'R') == 'R' else [(a, b)]
            )


# ---- settings for both hands
def lace_keys(en, t, above):
    c = en.f.chord_at(t)
    return tones(c.core, max(67, above), min(100, max(88, above + 21)))


def both_hands(en, row):
    how = row.tune['set']
    notes = [(i, n) for i, n in enumerate(en.notes) if n.row == row.n]
    if not notes:
        return left.play(en, row)
    {'tenor': tenor, 'layers': layers, 'left': tune_left, 'hammer': hammer, 'block': block, 'chorale': chorale}[how](
        en, row, notes
    )


def _bass_points(en, row, low, octave, off):
    """A bass under every chord of a pulse or longer and every bar, for settings that keep the left hand busy higher up."""
    out = []
    for c in left.cells(en, row):
        b = left.bass(c.chord, low)
        if left.free(en, c.a):
            left.strike(en, 'bass1', c.a, c.length, [b, b + 12] if octave else [b], off)
        out.append((c.a, c.b, b, c))
    return out


def _and_next(en, row, points):
    """The bass points of a row and the first one after it, which the left hand must reach too."""
    if row.n + 1 >= len(en.f.rows) or row.end >= en.f.length - EPS:
        return points
    c = en.f.chord_at(row.end)
    return points + [(row.end, row.end + 1, left.bass(c, left.low_of(en, en.f.rows[row.n + 1], 33)), None)]


def thumb(en, points, n, keys, last):
    """Which hand takes a tune note in the middle: the left when it can be there in time after its last stroke and be
    back for the next bass, else the right."""
    t = en.sec(n.on) * 1000
    before = [(a, b) for a, _, b, _ in points if a <= n.on + EPS]
    if before and abs(before[-1][0] - n.on) < 0.02:
        return 'R', last
    # it sounds on over the next bass: the left hand could not hold it
    if any(n.on + EPS < a < n.end - 0.25 for a, _, _, _ in points):
        return 'R', last
    if before and (last is None or before[-1][0] > last[0] - EPS):
        last = (before[-1][0], [before[-1][1]])
    ok = last is None or hands.can(
        hands.group(en.sec(last[0]) * 1000, last[1], pedal_change=True), keys, t, en.level, MARGIN, limits=en.limits
    )
    after = next(((a, b) for a, _, b, _ in points if a > n.on + EPS), None)
    if ok and after:
        ok = hands.can(hands.group(t, keys), [after[1]], en.sec(after[0]) * 1000, en.level, MARGIN, limits=en.limits)
    return ('L', (n.on, keys)) if ok else ('R', last)


def tenor(en, row, notes):
    """The tune in the middle, taken by both thumbs; a lace of chord tones over it, bass and open tones under it."""
    off, shift = row.tune.get('off', 0), en.shift[row.n]
    low = left.low_of(en, row, 28 if en.level >= 4 else 36 if en.level == 3 else 40)
    points = _bass_points(en, row, low, False, off - 6)
    by_right, last, held, all_points = [], None, [], _and_next(en, row, points)
    lifts = [a for a, _, _, _ in points]  # where the pedal goes up: a note that sounds on needs its finger there
    if row.join.get('kind') == 'walk':
        lifts += en.grid(row.end - row.join['beats'], row.end, 2)
    for i, n in notes:
        hand, last = thumb(en, all_points, n, [n.pitch + shift], last) if n.on >= row.start - EPS else ('R', last)
        en.put(hand, 'tune', n.on, n.dur, n.pitch + shift, off + 7, 'tune', tune=n.id)
        if hand == 'R':
            by_right.append(n.on)
            over = [x for x in lifts if n.on + EPS < x < n.end - 0.25]
            if over:
                held.append((n.on, max(over) + 0.3, n.pitch + shift))
    div = en.division(row.start, row.tune.get('rate', 10.5 if profile.difficulty(en.level) >= 4 else 7), uneven=False)
    shape = [0, 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 2, 1]
    line = [(n.on, n.on + en.gap(i), n.pitch + shift) for i, n in notes]
    for k, t in enumerate(en.grid(row.start, en._row_end(row), div)):
        if any(-0.01 < t - r < 0.27 for r in by_right) or en.f.protected(t) or en._taken('R', t):
            continue
        under = [p for a, b, p in line if a - EPS <= t < b]
        keys = lace_keys(en, t, (under[0] if under else 60) + 6)
        finger = next((p for a, b, p in held if a - EPS <= t < b), None)
        if finger is not None:  # the thumb stays down: the lace keeps within its octave
            keys = tones(en.f.chord_at(t).core, finger + 3, finger + 12)
        if len(keys) >= 3:
            m = len(keys) - 1
            j = shape[k % 16] % (2 * m)
            # few keys: the figure turns back at the top instead of standing still there
            j = j if j <= m else 2 * m - j
            q = keys[j]
            en.put('R', 'right', t, 0.5, q, off - 19 + 0.5 * j + (2 if en.weight(t) >= 1 else 0), 'again')
    for a, b, bass, c in points:  # where the tune holds, the left hand opens upward under it
        st = [q for q in stack(c.chord, bass, 57, 5)][1:]
        k = 0
        for t in en.grid(a + 0.01, b, 2):
            near_tune = [p for x, y, p in line if x - 0.3 < t < x + 0.3]
            now = [p for x, y, p in line if x - EPS <= t < y]
            if near_tune or not st or en._taken('L', t) or (k >= len(st) and len(st) < 3):
                continue
            q = st[min(k, len(st) - 1)] if k < len(st) else st[-1 - (k - len(st)) % max(1, len(st) - 1)]
            if not now or q < now[0] - 2:
                en.put('L', 'left', t, b - t, q, off - 18, 'again')
            k += 1


def layers(en, row, notes):
    """Bass octaves at the bottom, the tune in octaves in the middle passed between the hands, sweeps above between its
    notes."""
    off, shift = row.tune.get('off', 0), en.shift[row.n]
    low = left.low_of(en, row, 25 if en.level >= 4 else 33)
    points = _bass_points(en, row, low, en.level >= 3, off - 3)
    right, last, all_points = [], None, _and_next(en, row, points)
    for i, n in notes:
        p0 = n.pitch + shift
        hand, last = (
            thumb(en, all_points, n, [p0 - 12, p0] if en.full.get(i, False) else [p0], last)
            if n.on >= row.start - EPS
            else ('R', last)
        )
        g, p = en.gid(), n.pitch + shift
        full = en.full.get(i, False)
        en.put(hand, 'tune', n.on, n.dur, p, off, 'tune', g, tune=n.id)
        if full:
            en.put(hand, 'tune', n.on, n.dur, p - 12, off - 8, 'octave', g, tune=n.id)
            for q in inside(p, en.chord_for(n), 2):
                en.put(hand, hand == 'R' and 'right' or 'left', n.on, min(n.dur, 1.0), q, off - 20, 'inner', g)
        if hand == 'R':
            # it sounds on over a new bass: the hand stays until the pedal has caught it
            over = [x for x, _, _, _ in all_points if n.on + EPS < x < n.end - 0.25]
            right.append((n.on, p, (max(over) + 0.3) if over else n.on + 0.4))
    div = en.division(row.start, row.tune.get('rate', 11.5), uneven=False)
    marks = right + [(en._row_end(row), 72, 0)]
    for (_, p, a), (b, _, _) in zip(marks, marks[1:]):
        ts = [t for t in en.grid(a, b - 0.2, div, ref=row.start) if not en.f.protected(t) and not en._taken('R', t)]
        if len(ts) < 4:
            continue
        ts = [t for t in ts if en.ms(ts[0], t) < 2600]
        c = en.f.chord_at(ts[0])
        keys = tones(c.core, p + 3, 103)
        if len(keys) < 3:
            continue
        for k, (t, j) in enumerate(zip(ts, arch(len(keys), len(ts)))):
            q = keys[j]
            here = en.f.chord_at(t)
            if q % 12 not in here.core:
                q = min(tones(here.core, q - 4, q + 4) or [q], key=lambda x: abs(x - q))
            en.put(
                'R',
                'right',
                t,
                0.25,
                q,
                off - 20 + 7 * j / max(1, len(keys)) + (2 if en.weight(t) >= 1 else 0),
                'run',
                run=None,
            )


def tune_left(en, row, notes):
    """The tune in left-hand octaves; the right hand sweeps over it."""
    off, shift = row.tune.get('off', 0), en.shift[row.n]
    for i, n in notes:
        g, p = en.gid(), n.pitch + shift
        en.put('L', 'tune', n.on, n.dur, p, off + 2, 'tune', g, tune=n.id)
        if en.full.get(i, False) and p - 12 >= 31 and row.energy >= 0.6:
            en.put('L', 'tune', n.on, n.dur, p - 12, off, 'octave', g, tune=n.id)
    div = en.division(row.start, row.tune.get('rate', 11 if profile.difficulty(en.level) >= 4 else 6), uneven=False)
    for c in left.cells(en, row):
        ts = [t for t in en.grid(c.a, c.b, div, ref=row.start) if not en.f.protected(t) and not en._taken('R', t)]
        keys = tones(c.chord.core | c.chord.tensions, 66, 98)
        if len(ts) < 2 or len(keys) < 4:
            continue
        path = arch(min(len(keys), 9), len(ts))
        got = [keys[min(len(keys) - 1, j)] for j in path]
        # the few strokes of an easy or fast sweep carry the tones the chord needs that the tune does not give, its
        # tensions too
        from .check import chord_needs

        needs = chord_needs(c.chord.defining, c.chord.third, en.level) | c.chord.tensions
        sung = {n.pitch % 12 for _, n in notes if c.a - EPS <= n.on < c.b - EPS}
        for pc in sorted(needs - sung - {q % 12 for q in got}):
            options = [
                (abs(q - got[k]), k, q)
                for k in range(len(got))
                if got[k] % 12 not in needs
                for q in keys
                if q % 12 == pc
            ]
            if options:
                _, k, q = min(options)
                got[k] = q
        for k, (t, j) in enumerate(zip(ts, path)):
            en.put('R', 'right', t, 0.5, got[k], off - 17 + 5 * j / 8 + (3 if en.weight(t) >= 1 else 0), 'mid')


def block(en, row, notes):
    """Locked hands (the literature of jazz piano): the right hand plays the tune on top of three of the chord's tones
    close under it, the left the tune an octave lower under them; where a chord begins the left gives its bass
    instead, so that the chord stands on it (H7)."""
    off, shift = row.tune.get('off', 0), en.shift[row.n]
    low = left.low_of(en, row, 36)
    last_l = None
    for i, n in notes:
        g, p = en.gid(), n.pitch + shift
        c = en.chord_for(n)
        en.put('R', 'tune', n.on, n.dur, p, off, 'tune', g, tune=n.id)
        under = sorted(
            (q for q in tones(c.core, p - 11, p - 1) if not any(abs(q - x) == 1 for x in (p,))), reverse=True
        )
        chosen = []
        for q in under:
            if all(abs(q - x) > 1 for x in chosen):
                chosen.append(q)
            if len(chosen) == (3 if en.level >= 3 else 2):
                break
        for q in chosen:
            en.put('R', 'right', n.on, n.dur, q, off - 16, 'inner', g)
        first = abs(en.f.chord_at(n.on).start - n.on) < EPS or i == notes[0][0]
        if first:
            left.strike(
                en,
                'bass1',
                n.on,
                min(n.dur * 2, en.f.chord_at(n.on).end - n.on),
                [left.bass(en.f.chord_at(n.on), low)],
                off - 6,
            )
            last_l = (n.on, left.bass(en.f.chord_at(n.on), low))
        elif p - 12 >= 48:
            # the hand must reach the octave from its last key, and the next bass from it
            nxt = next((c for c in en.f.chords if c.start > n.on + EPS), None)
            ok = all(
                en.ms(a, b) >= hands.need(abs(x - y), en.level, en.limits) * MARGIN
                for a, b, x, y in ([(last_l[0], n.on, last_l[1], p - 12)] if last_l else [])
                + ([(n.on, nxt.start, p - 12, left.bass(nxt, low))] if nxt and nxt.start < row.end + EPS else [])
            )
            if ok:
                en.put('L', 'tune', n.on, n.dur, p - 12, off - 8, 'octave', en.gid(), tune=n.id)
                last_l = (n.on, p - 12)


def chorale(en, row, notes):
    """A chorale (common practice of four-part writing): every tune note on top of two of the chord's tones close under
    it in the right hand, and the bass with a tenor over it in the left, all struck together; a tune note shorter
    than a pulse is sung alone."""
    off, shift = row.tune.get('off', 0), en.shift[row.n]
    low = left.low_of(en, row, 36)
    for i, n in notes:
        g, p = en.gid(), n.pitch + shift
        c = en.chord_for(n)
        en.put('R', 'tune', n.on, n.dur, p, off, 'tune', g, tune=n.id)
        _, d = en.pulse(n.on)
        # a note shorter than a quarter (or the pulse) is sung alone
        if n.dur < 0.95 * min(d, 1.0) and abs(c.start - n.on) > EPS:
            continue
        for q in inside(p, c, 2, floor=max(55, p - 12), octave=False):
            en.put('R', 'right', n.on, n.dur, q, off - 14, 'inner', g)
        b = left.bass(c, low)
        from .check import LOW_LIMIT

        # within the hand's octave over the bass, clear of the low limits
        tenor = (
            next(
                (
                    q
                    for q in range(b + 12, b + 6, -1)
                    if q % 12 in c.core and q % 12 != b % 12 and b >= LOW_LIMIT.get(q - b, 0)
                ),
                None,
            )
            if abs(c.start - n.on) < EPS or n.dur >= 0.95 * d
            else None
        )
        left.strike(
            en,
            'bass1' if abs(c.start - n.on) < EPS else 'bass',
            n.on,
            n.dur,
            [b] + ([tenor] if tenor and tenor < p - 12 else []),
            off - 8,
        )


def hammer(en, row, notes):
    """Right-hand chords on the tune's notes, left-hand octaves struck between them."""
    off, shift = row.tune.get('off', 0), en.shift[row.n]
    low = left.low_of(en, row, 28)
    arm = en.limits[3] * MARGIN
    hits = []
    for i, n in notes:
        g, p = en.gid(), n.pitch + shift
        en.put('R', 'tune', n.on, n.dur, p, off, 'tune', g, tune=n.id, gate=0.6)
        if en.full.get(i, False):
            en.put('R', 'tune', n.on, n.dur, p - 12, off - 9, 'octave', g, tune=n.id, gate=0.6)
            for q in inside(p, en.chord_for(n), int(row.tune.get('inner', 2))):
                en.put('R', 'right', n.on, n.dur, q, off - 16, 'inner', g, gate=0.6)
        hits.append(n.on)
        _, d = en.pulse(n.on)
        # a long note is struck on, unless it should ring alone
        for t in en.grid(n.on + 0.05, min(n.on + en.gap(i), en._row_end(row)) - 0.05, 2):
            if en.ms(hits[-1], t) >= arm and not en.f.protected(t, scope='tune') and en.ms(t, n.on + en.gap(i)) >= arm:
                ps = inside(p, en.f.chord_at(t), 2) + [p - 12]
                en.chord('R', 'right', t, 0.3, sorted(ps), off - 17, 'again', gate=0.6)
                hits.append(t)
    starts = {round(c.a, 3): c for c in left.cells(en, row)}
    firsts = sorted(c.a for c in starts.values())
    last = None
    for t in en.grid(row.start, en._row_end(row), 4):
        c = starts.get(round(t, 3))
        on_right = any(abs(t - h) < 0.02 for h in hits)
        if (on_right and c is None) or en.f.protected(t) or en._taken('L', t):
            continue
        # the next chord's bass comes first
        if c is None and any(0 < x - t < 1 and en.ms(t, x) < arm for x in firsts):
            continue
        if last is not None and en.ms(last, t) < arm:
            continue
        b = left.bass(en.f.chord_at(t), low)
        left.strike(en, 'bass1' if c else 'bass', t, 0.3, [b, b + 12], off - (4 if c else 11), gate=0.7)
        last = t


# ---- motifs
def motifs(en, row):
    for m in row.motifs:
        a, b, line, home = en.f.motif(row, m['use'])
        if not line:
            continue
        here = en.f._place(row, m['at']) if m.get('at') else row.start
        stretch = {'slow': 2.0, 'fast': 0.5}.get(m.get('as'), 1.0)
        tr = m.get('transpose')
        if tr is None:
            tr = (TONICS[row.key] - TONICS[home] + 6) % 12 - 6
        how = m.get('as', 'low')
        hand = 'L' if how == 'low' else 'R'
        med = sorted(n.pitch for n in line)[len(line) // 2] + tr
        want = {'low': 43, 'high': 91, 'slow': 79, 'fast': 84, 'sequence': 79}[how]
        up = 12 * m['octave'] if 'octave' in m else 12 * round((want - med) / 12)
        span = (line[-1].end - a) * stretch
        for k in range(int(m.get('times', 2 if how == 'sequence' else 1))):
            start = here + k * ((b - a) * stretch)
            if start >= row.end - EPS:
                break
            en.busy[hand].append((start, min(row.end, start + span)))
            step = 0
            if how == 'sequence' and k:
                c0, c1 = en.f.chord_at(here), en.f.chord_at(start)
                step = (c1.root - c0.root + 6) % 12 - 6
            arm, last = en.limits[3] * MARGIN, None
            for n in line:
                t = start + (n.on - a) * stretch
                if t >= row.end - EPS or en.f.protected(t):
                    continue
                p, dur = n.pitch + tr + up + step, n.dur * stretch
                if step:
                    pcs = scale_over(en.f.chord_at(t), row.key, row.scale)
                    p = p if p % 12 in pcs else step_below(p, pcs)
                off = m.get('off', -2 if how == 'low' else -8)
                g = en.gid()
                # its name kept: H1 asks for the motif the tune was given to, not for any
                me = en.put(hand, 'motif', t, dur, p, off, 'motif', g, motif=m['use'])
                room = last is None or en.ms(last, t) >= arm
                # over the chord's own bass, or its own octave where it is that bass (its own name: as `b` it became the
                # source's end, and the motif's next time through began at a pitch)
                if how == 'low' and room:
                    lo = near(en.f.chord_at(t).bass, p - 12, p - 1, p - 12)
                    first = any(abs(c.start - t) < EPS for c in en.f.chords)
                    if lo is not None and lo >= 22 and p - lo >= 7:
                        en.put(hand, 'left', t, dur, lo, off - 2, 'bass1' if first else 'bass', g)
                        last = t
                    elif first and p - 13 >= 24 and en.limits[6] >= 19:
                        # too close to stand together: the bass an octave lower, rolled into the motif's note
                        lo = near(en.f.chord_at(t).bass, p - 19, p - 8, p - 12)
                        # the roll's delay in ms, apart from the sequence's step in semitones (the delay was added to
                        # the next pitches)
                        delay = en.limits[7] + 12
                        beat = delay / en.ms(t, t + 1)
                        if me is not None:  # the motif's own note, not whatever came last
                            me.update(roll=True, on=round(t + beat, 6), dur=round(dur - beat, 6))
                        en.put(hand, 'left', t, dur, lo, off - 2, 'bass1', g, roll=True)
                        last = t
                elif how in ('fast', 'sequence') and p - 12 >= 22 and room:
                    en.put(hand, 'motif', t, dur, p - 12, off - 3, 'motif', g, motif=m['use'])
                    last = t


# ---- joins
def _next_tune(en, row):
    n = next((n for n in en.notes if n.on >= row.end - EPS), None)
    return (n.pitch + en.shift[n.row]) if n else None


def _clear(en, hand, a, b):
    """Take away what a hand plays from a on that is not the tune, and let nothing ring on by its key."""
    en.ev[:] = [
        e
        for e in en.ev
        if not (e['hand'] == hand and a - EPS <= e['on'] < b - EPS and e['voice'] not in ('tune', 'motif'))
    ]


def join(en, row):
    """The join at a row's end; a run or a swell the hand model breaks there gives way to the bass walking, and says so."""
    j = row.join
    kind = j.get('kind', 'none')
    if kind in ('none', 'breath', 'broaden'):
        return
    cleared = [e for e in en.ev]
    _join(en, row)
    own = [e for e in en.ev if not any(e is x for x in cleared)]
    if kind in ('rush_up', 'fall', 'closing', 'swell', 'pickup_run', 'push') and own and _breaks(en, own):
        # what the run took away stays away; its own notes go
        en.ev[:] = [e for e in cleared if any(x is e for x in en.ev)]
        j['kind'], j['why'] = 'walk', 'hand'
        _join(en, row)


def _breaks(en, own):
    """Whether cleanup's relieve would take away more than a third of these notes (`Engine._stripped`): then the figure
    itself would not be left."""
    return en._stripped(own)


def covered(a, b, spans):
    """Whether the spans together cover [a, b): keeps may come in pieces, one after another or overlapping."""
    pos = a
    for s, e in sorted(spans):
        if s > pos + EPS:
            break
        pos = max(pos, e)
    return pos >= b - EPS


def _accelerating(en, a, b):
    """Strokes in [a, b) that come faster and faster: each gap a sixth shorter than the one before, from half a pulse or
    less (six strokes in the span), never closer than the hand's own next-stroke time (hands.LEVELS)."""
    _, d = en.pulse(a)
    floor = en.limits[1] * MARGIN / 1000
    out, t, gap = [], a, min(0.5 * d, (b - a - 0.12) / sum((5 / 6) ** k for k in range(5)))
    while t < b - 0.12:
        out.append(round(t, 6))
        sec = en.sec(t + gap) - en.sec(t)
        if sec < floor:
            gap = gap * floor / max(1e-6, sec)
        t += gap
        gap = max(gap * 5 / 6, 0.125)
    return out


def _join_grid(en, kind, a, b, cut=False):
    """A join's strokes in [a, b); before a silence (cut) none so close to it that the stop would swallow it
    (settle.tidy's .3)."""
    if kind == 'walk':
        div = en.division(a, 5.6, cap=1000 / (en.limits[3] * MARGIN), uneven=False)
    elif kind == 'swell':
        div = en.division(a, 11.5, uneven=False)
    else:
        div = en.division(a, 11.5 if profile.difficulty(en.level) >= 4 else 8, uneven=en.sec.bpm(a) < 110)
    ts = en.grid(a, b, div)
    return [t for t in ts if b - t >= 0.3 - EPS] if cut else ts


def _join(en, row):
    j = row.join
    kind = j.get('kind', 'none')
    a, b, off = row.end - j['beats'], j.get('end', row.end), j.get('off', 0)
    _clear(en, 'L', a, b)
    if kind in WAYS_IN:  # the right hand keeps what it has there
        return WAYS_IN[kind](en, row, a, b)
    tune_here = any(a - EPS <= n.on < b - EPS for n in en.notes) or en.f.protected(a, b, 'tune')
    if not tune_here:
        _clear(en, 'R', a, b)
    nxt = en.f.chord_at(b + 0.01) if row.n + 1 < len(en.f.rows) else en.f.chord_at(a)
    low_next = left.low_of(en, en.f.rows[row.n + 1], 28) if row.n + 1 < len(en.f.rows) else 28
    to = left.bass(nxt, low_next)
    c = en.f.chord_at(a)
    pcs = scale_over(c, row.key, row.scale)
    if kind == 'walk':  # from the bass of this row's figure to the bass of the next one's
        ts = _join_grid(en, kind, a, b, 'end' in j)
        to = left.bass(nxt, left.first_low(en, en.f.rows[row.n + 1])) if row.n + 1 < len(en.f.rows) else to
        ps = left.walk_path(
            left.bass(c, left.first_low(en, row)),
            to,
            len(ts),
            pcs,
            c,
            early=sum(1 for t in ts if t < c.start + (c.end - c.start) / 2 - EPS),
        )
        for i, (t, q) in enumerate(zip(ts, ps)):  # in octaves from setting 3; single basses for the easier hands
            left_strike(
                en,
                t,
                (ts[i + 1] if i + 1 < len(ts) else b) - t,
                [q, q + 12] if en.level >= 3 else [q],
                off - 8 + 5 * i / max(1, len(ts) - 1),
                'bass1' if i == 0 else 'bass',
            )
        return
    if kind == 'pickup_run':  # faster and faster into the next row (ours, `bridge_pickup`)
        ts = _accelerating(en, a, b)
        top = _next_tune(en, row) or 79
        path = run_paths(pcs, top, len(ts), 55, min(103, top + 2), start=max(55, top - 2 * len(ts))).get('up') or []
        hand = 'L' if tune_here else 'R'
        for i, (t, q) in enumerate(zip(ts, path)):
            stop = ts[i + 1] if i + 1 < len(ts) else b
            if hand == 'R':
                en.put('R', 'right', t, stop - t, q, off - 14 + 12 * i / max(1, len(ts) - 1), 'run', run=None)
            else:
                left_strike(en, t, stop - t, [q - 12], off - 14 + 12 * i / max(1, len(ts) - 1), 'run')
        return
    if kind == 'swell':
        ts = _join_grid(en, kind, a, b, 'end' in j)
        q = left.bass(c, 26)
        for i, t in enumerate(ts):
            q = left.bass(en.f.chord_at(t), 26)
            left_strike(
                en,
                t,
                0.25,
                [q if i % 2 == 0 else q + 12],
                off - 20 + 16 * i / max(1, len(ts) - 1) + (4 if en.weight(t) >= 1 else 0),
                'bass1' if i == 0 else 'mid',
            )
        return
    ts = _join_grid(en, kind, a, b, 'end' in j)
    if len(ts) < 3:
        return
    top = _next_tune(en, row) or 84
    both = j.get('both', en.level >= 4) and not tune_here
    # a held tune note needs its finger where there is no pedal
    if any(n.on < b - EPS and n.on + n.dur > a + 0.3 for n in en.notes) and (
        kind == 'closing' or j.get('to') == 'scale'
    ):
        tune_here = True
    if kind == 'rush_up':
        here = left.bass(c, max(28, to))
        left_strike(en, ts[0], 0.5, [here], off - 6, 'bass1')
        goal = min(64, max(55, top - 24)) if both else min(66, top - 7)
        path = run_paths(pcs, goal, len(ts) - 1, here + 2, 70).get('up') or run_paths(
            pcs, goal, len(ts) - 1, here + 2, 76, start=here + 7
        ).get('over')
        for i, (t, q) in enumerate(zip(ts[1:], path or [])):
            left_strike(en, t, 0.25, [q], off - 18 + 14 * i / len(ts), 'run')
        if both:
            path = run_paths(pcs, top, len(ts) - 1, 60, 103).get('up')
            for i, (t, q) in enumerate(zip(ts[1:], path or [])):
                en.put('R', 'right', t, 0.25, q, off - 15 + 14 * i / len(ts), 'run', run=None)
    elif kind == 'fall':
        if j.get('to') == 'scale':
            en.dry.append((ts[min(2, len(ts) - 1)], b))
        left_strike(en, ts[0], 0.5, [left.bass(c, 28), left.bass(c, 28) + 12], off - 4, 'bass1')
        keys = tones(pcs if j.get('to') == 'scale' else c.core, 36, 100)[::-1]
        high = min(100, max(84, top + 12))
        if tune_here:  # the tune holds the right hand: the left falls from under it
            high = min(
                [67]
                + [
                    e['pitch'] - 3
                    for e in en.ev
                    if e['voice'] == 'tune' and e['on'] < b - EPS and e['on'] + e['dur'] > a + EPS
                ]
            )
        start = next((i for i, q in enumerate(keys) if q <= high), 0)
        keys = keys[start:]
        if len(ts) - 1 > len(keys):  # more steps than keys: the fall starts later and ends on its last key
            ts = ts[:1] + ts[len(ts) - len(keys) :]
        half = len(ts) // 2
        for i, t in enumerate(ts[1:]):
            q = keys[min(i, len(keys) - 1)]
            if (i < half or q >= 62) and not tune_here:
                en.put(
                    'R',
                    'right',
                    t,
                    0.25,
                    q,
                    off - 6 - 10 * i / len(ts) + (3 if en.weight(t) >= 1 else 0),
                    'run',
                    run=None,
                )
            else:
                left_strike(en, t, 0.25, [q], off - 8 - 10 * i / len(ts) + (3 if en.weight(t) >= 1 else 0), 'run')
    elif kind == 'closing':
        if tune_here:  # the climb from the bass's octave stays two semitones under the tune
            under = (
                min(
                    [
                        e['pitch']
                        for e in en.ev
                        if e['voice'] == 'tune' and e['on'] < b - EPS and e['on'] + e['dur'] > a + EPS
                    ]
                    or [99]
                )
                - 2
            )
            room = max(0, under - (left.bass(c, 28) + 12) + 1)  # it starts later when it has more steps than room
            if len(ts) - 1 > room:
                ts = ts[:1] + (ts[len(ts) - room :] if room else [])
        en.dry.append((ts[min(1, len(ts) - 1)], b))
        n = len(ts)
        hi = min(100, (top or 84) + n)
        for i, t in enumerate(ts):
            if not tune_here:
                en.put('R', 'right', t, 0.25, hi - i, off - 10 + 8 * i / n, 'run', run=None)
            b0 = left.bass(c, 28)
            left_strike(
                en, t, 0.25, [b0] if i == 0 else [b0 + 11 + i], off - 14 + 8 * i / n, 'bass1' if i == 0 else 'run'
            )


WAYS_IN = {
    'stop': growing.stop,
    'push': growing.push,
    'hush': growing.hush,
}  # the left hand's last bar before the arrival


def left_strike(en, on, dur, ps, off, kind, **more):
    if not en.f.protected(on, scope='all'):
        en.chord('L', 'left', on, dur, sorted(en.may_add(on, ps)), off, kind, **more)


# ---- set pieces for inserted bars
def play(en, row):
    {
        'flourish': flourish,
        'cadenza': cadenza,
        'plunge': plunge,
        'last_chords': last_chords,
        'vamp': vamp,
        'tag_ending': tag_ending,
        'bells_intro': bells_intro,
        'final_arpeggio': final_arpeggio,
        **idea.PIECES,
    }[row.piece](en, row)
    for e in en.ev:
        if e['row'] == row.n and row.piece == 'cadenza':
            e['piece'] = True


def bells_intro(en, row):
    """A bell opening (ours, from the inventory of our pieces): open fifths, low in the left hand and high in the right,
    struck on the bar's strong pulses, each softer than the one before."""
    c = en.f.chord_at(row.start)
    b = left.bass(c, 36)  # a fifth stands clear from here (check.LOW_LIMIT)
    hi = next((q for q in range(79, 92) if q % 12 == c.root), 84)
    ts = [t for t in en.grid(row.start, row.end, 1) if en.weight(t) >= 1]
    if len(ts) < 2:  # a bar with one strong pulse: every pulse
        ts = en.grid(row.start, row.end, 1) or [row.start]
    # inside the high fifth
    third = next((q for q in range(hi + 1, hi + 7) if q % 12 in c.third), None) if c.third else None
    inner = [third] if third else []
    # a chord with tensions: every tone the tension check names, once, inside the octave over the high root, clear of
    # minor seconds and ninths (an opening Eb6/9 had no ninth)
    if c.tensions:
        from .check import chord_needs

        for pc in sorted(
            (chord_needs(c.defining, c.third, en.level) | set(c.tensions))
            - {hi % 12, (hi + 7) % 12}
            - {q % 12 for q in inner},
            key=lambda p: (p - hi) % 12,
        ):
            q = next(
                (
                    q
                    for q in range(hi + 1, hi + 12)
                    if q % 12 == pc and all(abs(q - x) not in (1, 13) for x in [hi, hi + 7] + inner)
                ),
                None,
            )
            if q is not None:
                inner.append(q)
    for i, t in enumerate(ts):
        stop = ts[i + 1] if i + 1 < len(ts) else row.end
        en.chord('L', 'left', t, stop - t, [b, b + 7], -6 - 3 * i, 'bass1' if i == 0 else 'piece')
        # the chord's third once, inside the first stroke (H7)
        en.chord('R', 'right', t, stop - t, [hi, hi + 7] + (inner if i == 0 else []), -10 - 3 * i, 'piece')


def final_arpeggio(en, row):
    """A last arpeggio (ours, from the inventory of our pieces): the final chord broken from its bass to the top of the
    keyboard, the hands in turn, and held there."""
    c = en.f.chord_at(row.start)
    _, d = en.pulse(row.start)
    span = max(d, (row.end - row.start) * 0.6)
    # a chord with tensions broken with them (the tension check)
    keys = tones(set(c.core) | set(c.tensions), left.bass(c, 33), 96)
    keys = [k for i, k in enumerate(keys) if i == 0 or k - keys[0] >= 7]
    n = len(keys)
    if n < 4:
        en.chord('L', 'left', row.start, row.end - row.start, [left.bass(c, 33)], -6, 'bass1')
        return
    floor = en.limits[1] * 1.05 / 1000  # never closer than the hand's own next-stroke time
    while n > 4 and en.sec(row.start + span) - en.sec(row.start) < n * floor:
        keys = keys[::2] if len(keys) > 8 else keys[:-1]
        n = len(keys)
    step = span / n
    for i, q in enumerate(keys):
        t = row.start + i * step
        hand = 'L' if q < 60 else 'R'
        en.put(
            hand,
            'right' if hand == 'R' else 'left',
            t,
            row.end - t,
            q,
            -14 + 10 * i / n,
            'bass1' if i == 0 else 'piece',
        )


def tag_ending(en, row):
    """The last phrase again, softly and an octave higher (ours, the elegant endings): a copy of the song's own
    bars through the plan (`from`, `to`), its tune laid by its own setting, and here the left hand's figure under it."""
    mark = len(en.ev)
    left.play(en, row)
    for e in en.ev[mark:]:  # under the tune, softer still (H8)
        e['tech'], e['off'] = 'piece:tag_ending', e.get('off', 0) - 6


def hand_over_hand(en, ts, chord, lo, hi, v0, v1, up=True, size=4):
    """One arpeggio across the keyboard, four keys a hand in turn."""
    keys = tones(chord.core, lo, hi)
    keys = [k for i, k in enumerate(keys) if i == 0 or k >= 45 or k - keys[0] >= 7 and i % 2 == 0]
    if not keys or not ts:
        return
    if not up:
        keys = keys[::-1]
    n = min(len(ts), len(keys))
    if n < len(ts):  # more time than keys: go up and come back a little
        order = list(range(len(keys))) + list(range(len(keys) - 2, -1, -1))
    else:
        order = list(range(len(keys)))[-len(ts) :] if up else list(range(len(ts)))
    for i, t in enumerate(ts[: len(order)]):
        hand = ('L' if (i // size) % 2 == 0 else 'R') if up else ('R' if (i // size) % 2 == 0 else 'L')
        q = keys[order[i]]
        if q >= 84:
            hand = 'R'
        if q <= 48:
            hand = 'L'
        en.put(
            hand,
            'right' if hand == 'R' else 'left',
            t,
            min(0.5, chord.end - t),
            q,
            v0 + (v1 - v0) * i / max(1, len(ts) - 1) + (2 if i % size == 0 else 0),
            'piece',
        )


def flourish(en, row):
    from .parts import by_step

    new = hasattr(en.level, 'settings')
    step = new and by_step(en.f.song)
    for bar in en.f.bars[row.first - 1 : row.last]:
        for a, b, c in en.f.chords_in(bar.start, bar.end):
            tones = scale_over(c, row.key, row.scale) if step else set(c.core) | set(c.tensions)
            if new and run_up(en, row, a, b, c, tones):
                continue
            div = en.division(a, 11.5 if profile.difficulty(en.level) >= 4 else 7.5)
            hand_over_hand(en, en.grid(a, b, div), c, left.bass(c, 28), 98, -14, -4)


def run_up(en, row, a, b, c, pcs):
    """New mode: the run up the keyboard over the chord's bass, four keys a hand in turn, to the tone under the tune
    note it leads to (or under that note's octave): the chord's scale where the tune goes by step, else the chord
    broken, its tensions with it; as fast as the hand keeps it to the end (the row gathers speed), and where it
    begins a beat or more into the chord, the chord is struck first. Every song's added run had been one broken chord
    from the bottom of the keyboard to the top. False where the place is too short for it."""
    goal = _next_tune(en, row) or 88
    while goal < 81:
        goal += 12
    while goal > 98:
        goal -= 12
    for rate in (11.5, 9, 7, 5.5) if profile.difficulty(en.level) >= 4 else (7.5, 6, 4.5):
        ts = en.grid(a, b, en.division(a, rate))
        if len(ts) > 1 and min(en.ms(x, y) for x, y in zip(ts, ts[1:])) >= en.limits[1] * MARGIN:
            break
    else:
        return False
    keys = [q for q in range(40, goal) if q % 12 in pcs][-(len(ts) - 1) :]
    if len(keys) < 8:
        return False
    ts, low = ts[-len(keys) :], left.bass(c, 24)
    if ts[0] - a >= en.pulse(a)[1] - EPS:
        en.chord('L', 'left', a, ts[0] - a, [low, low + 12], -8, 'bass1')
        en.chord('R', 'right', a, ts[0] - a, middle(c, 60, 76, 4 if c.tensions else 3), -12, 'piece')
    else:
        en.put('L', 'left', a, b - a, low, -10, 'bass1')
    for i, (t, q) in enumerate(zip(ts, keys)):
        back = len(keys) - 1 - i  # the last four are the right hand's, next to the tune
        hand = 'R' if q >= 84 or back // 4 % 2 == 0 and q > 48 else 'L'
        en.put(
            hand,
            'right' if hand == 'R' else 'left',
            t,
            min(0.5, b - t),
            q,
            -16 + 12 * i / len(keys) + (2 if back % 4 == 3 else 0),
            'piece',
        )
    return True


def cadenza(en, row):
    """Low octave and chord; the chord hand over hand, gathering speed; a closing run by semitone; hands in alternation,
    growing into the next row."""
    bars = en.f.bars[row.first - 1 : row.last]
    c = en.f.chord_at(row.start)
    b = left.bass(c, 24)
    en.chord('L', 'left', row.start, 1.5, [b, b + 12], 2, 'piece')
    en.chord('R', 'right', row.start, 1.5, middle(c, 64, 78, 4) or [64, 67], -6, 'piece')
    first = bars[0]
    ts = en.grid(row.start + first.pulses[min(1, len(first.pulses) - 1)][0], first.end, 4)
    hand_over_hand(en, ts, c, b + 12, 98, -18, -6)
    for k, bar in enumerate(bars[1:], 1):
        c = en.f.chord_at(bar.start)
        last = k == len(bars) - 1
        half = bar.start + bar.pulses[len(bar.pulses) // 2][0]
        if not last or len(bars) == 2:
            stop = half if last else bar.end
            ts = en.grid(bar.start, stop, 4)
            en.dry.append((bar.start, stop))
            for i, t in enumerate(ts):
                en.put('R', 'right', t, 0.25, 93 - i, -12 + 10 * i / len(ts), 'piece')
                en.put('L', 'left', t, 0.25, b + 12 + i, -16 + 10 * i / len(ts), 'piece')
        if last:
            a = half if len(bars) == 2 else bar.start
            goal = _next_tune(en, row) or 84
            ts = en.grid(a, bar.end, 4)
            keys = [p for p in tones(c.core, min(84, goal - 26), max(goal, 84)) if p >= 60]
            n = len(ts)
            for i, t in enumerate(ts):
                if i % 2 == 0:
                    p = keys[min(len(keys) - 1, (i // 2) * len(keys) // max(1, n // 2))]
                    en.chord(
                        'R', 'right', t, 0.25, [p - 12] + inside(p, c, 1) + [p], -9 + 11 * i / n, 'piece', gate=0.8
                    )
                else:
                    q = left.bass(c, 24)
                    en.chord('L', 'left', t, 0.25, [q, q + 12], -10 + 11 * i / n, 'piece', gate=0.8)
                c = en.f.chord_at(ts[min(i + 1, n - 1)])


def plunge(en, row):
    """The chord from the top of the keyboard to the bottom, both hands."""
    c = en.f.chord_at(row.start)
    ts = en.grid(row.start, row.end, 4)
    keys = tones(c.core if len(c.core) < 4 else frozenset(list(c.core)), 26, 98)[::-1]
    n = min(len(ts), len(keys))
    for i in range(n):
        q = keys[i]
        if q >= 60:
            en.put('R', 'right', ts[i], 0.5, q, -4 + (3 if i % 4 == 0 else 0), 'piece')
            low = keys[min(len(keys) - 1, i + 6)]
            if i >= 4 and low < q - 12:
                en.put('L', 'left', ts[i], 0.5, low, -8 + (3 if i % 4 == 0 else 0), 'piece')
        elif i + 6 < len(keys):
            en.put('L', 'left', ts[i], 0.5, keys[min(len(keys) - 1, i + 6)], -6 + (3 if i % 4 == 0 else 0), 'piece')


def last_chords(en, row):
    """The close, in the row's last bar: in a loud row a deep octave, the full chord high, both together, each on the
    chord of its own place; in a quiet one a single rolled chord."""
    bar = en.f.bars[row.last - 1]
    for x in en.f.bars[row.first - 1 : row.last - 1]:  # bars before the last: each of their chords once
        for a, b, c in en.f.chords_in(x.start, x.end):
            low = left.bass(c, 24 if row.energy >= 0.5 else 31)
            en.chord('L', 'left', a, b - a, [low, low + 12] if row.energy >= 0.5 else [low], 0, 'bass1')
            en.chord('R', 'right', a, b - a, middle(c, 64, 78, 4 if row.energy >= 0.5 else 3), -6, 'piece')
    place = [bar.start + o for o, _ in bar.pulses]
    if row.energy < 0.5:
        c = en.f.chord_at(bar.start)
        st = stack(c, left.bass(c, 31), 67, 5)
        beat = 80 / en.ms(bar.start, bar.start + 1)
        g, g2 = en.gid(), en.gid()
        for i, q in enumerate(st[:4]):
            low = q < 60
            en.put(
                'L' if low else 'R',
                'left' if low else 'right',
                bar.start + i * beat,
                c.end - bar.start - i * beat,
                q,
                -8 + i,
                'bass1' if i == 0 else 'piece',
                g if low else g2,
                roll=True,
            )
        t = place[len(place) // 2] if len(place) > 1 else bar.start + bar.length / 2
        c = en.f.chord_at(t)
        # a chord with tensions: the high chord gives every tone it names, its third among them (a last A9 had none)
        from .check import chord_needs

        n = 2 if not c.tensions else max(2, min(4, len(chord_needs(c.defining, c.third, en.level) | set(c.tensions))))
        en.chord('R', 'right', t, row.end - t, middle(c, 74, 88, n), -10, 'piece')
        return
    if hasattr(en.level, 'settings') and own_close(en, row, bar):  # new mode: in the song's own rhythm
        return
    hits = [place[0]] + [place[k] for k in (1, 2) if k < len(place)]
    # two equal pulses: the close's half-beat strokes (2/4); uneven ones (5/8) strike on their own pulses
    if len(hits) == 2 and bar.length >= 2 and len({round(d, 6) for _, d in bar.pulses}) == 1:
        hits = [bar.start, bar.start + bar.length / 4, bar.start + bar.length / 2]
    for k, t in enumerate(hits):
        c = en.f.chord_at(t)
        last = k == len(hits) - 1
        stop = row.end if last else hits[k + 1]
        dur = min(stop - t, c.end - t)
        b, r = left.bass(c, 24), near(c.root, 72, 83) if k == 1 and not last else near(c.root, 60, 71)
        gate = None if last else 0.8
        more = {} if gate is None else {'gate': gate}
        # within the octave a seventh can be one of the two (H7)
        en.chord(
            'R', 'right', t, dur, [r] + middle(c, r + 3, r + 11, 2) + [r + 12], 4 if last else 2 * k, 'piece', **more
        )
        if k == 1 and not last:
            en.chord('L', 'left', t, dur, middle(c, 50, 64, 3), -4, 'piece', **more)
        else:
            en.chord('L', 'left', t, dur, [b, b + 12], 6 if last else 4, 'piece', **more)


def own_close(en, row, bar):
    """New mode: a loud close in the rhythm the song's band last strikes together in (`parts.last_rhythm`), its chords
    going where the tune's last notes go: climbing to the keynote high, falling to it, or up and back; no two strokes
    closer than the arm moves, and the last with two fifths of the bar to ring. Every song's loud close had been the
    same three chords on the first three beats. False where the song gives no rhythm (a tune alone): the old close."""
    from . import parts
    from .engine import MARGIN

    rhythm = parts.last_rhythm(en.f.song)
    if rhythm is None:
        return False
    arm, hits = en.limits[3] * MARGIN, [bar.start]
    for x in rhythm[1:]:
        t = bar.start + x
        if x <= 0.6 * bar.length + EPS and en.ms(hits[-1], t) >= arm:
            hits.append(t)
    line, n = parts.last_line(en.f.song), len(hits)
    chords = [en.f.chord_at(t) for t in hits]
    # the right hand's lowest keys, from the last stroke back
    lows = [near(chords[-1].root, 72, 83) if line == 'up' else near(chords[-1].root, 60, 71)]
    for k in range(n - 2, -1, -1):
        c = chords[k]
        keys = [
            q
            for q in range(55, 84)
            if q % 12 in (c.core if len(c.core) >= 3 else c.pcs) and (q < lows[-1] if line == 'up' else q > lows[-1])
        ]
        step = (max(keys) if line == 'up' else min(keys)) if keys else lows[-1]
        if (
            line == 'level'
            and k == n - 2
            and en.ms(hits[k], hits[k + 1]) >= hands.need(12, en.level, en.limits) * MARGIN
        ):
            step = near(c.root, 72, 83)  # up and back, by an octave where the hand has the time for it
        lows.append(near(c.root, 60, 71) if line == 'level' and k == 0 and n > 2 else step)

    def grip(c, r):  # an octave with two tones inside; of a chord with tensions, the four that say it
        return middle(c, r, r + 12, 4) if c.tensions else [r] + middle(c, r + 3, r + 11, 2) + [r + 12]

    # the left hand's way from its low octave to the middle and back
    far = hands.need(22, en.level, en.limits) * MARGIN
    for k, (t, c, r) in enumerate(zip(hits, chords, reversed(lows))):
        last = k == n - 1
        stop = row.end if last else hits[k + 1]
        dur, more = min(stop - t, c.end - t), {} if last else {'gate': 0.8}
        en.chord('R', 'right', t, dur, grip(c, r), 4 if last else 2 * k, 'piece', **more)
        b = left.bass(c, 24)
        if 0 < k < n - 1 and en.ms(hits[k - 1], t) >= far and en.ms(t, stop) >= far:
            en.chord('L', 'left', t, dur, middle(c, 50, 64, 3), -4, 'piece', **more)
        else:
            en.chord('L', 'left', t, dur, [b, b + 12], 6 if last else 4, 'piece', **more)
    return True


def vamp(en, row):
    """No tune: the left hand's figure, and the chord answering it high in the right hand. Where the song stops in this
    row (protected silences), the hands strike together before a silence, in the bar of that silence and the bar
    before it: the left hand keeps its strokes on the pulses there (the band's hits fall on the beat), and the right
    hand strikes with each of them, in the register of the bar before the row, until the next hit or the silence.
    Each hit and its left-hand stroke are a pair (`pair`): the stop does not swallow either, and the performance
    keeps both or neither (`perform.pairs`)."""
    left.play(en, row)
    strokes = {
        round(e['on'], 3) for e in en.ev if e['hand'] == 'L' and e['row'] == row.n and e['kind'].startswith('bass')
    }
    stops = sorted(a for a, b, s in en.f.keeps if s == 'all' and row.start - EPS <= a < row.end - EPS)
    if stops:
        prev = en.f.bars[row.first - 2] if row.first >= 2 else None
        before = [
            e['pitch']
            for e in en.ev
            if prev is not None and e['hand'] == 'R' and prev.start - EPS <= e['on'] < prev.end - EPS
        ]
        lo = max(67, (max(before) if before else 80) - 14)
        hi = min(96, lo + 15)
        kept = sorted(
            {round(e['on'], 3) for e in en.ev if e['hand'] == 'L' and e['row'] == row.n and not en.f.protected(e['on'])}
        )
        firsts = {round(e['on'], 3) for e in en.ev if e['hand'] == 'L' and e['row'] == row.n and e['kind'] == 'bass1'}
        after_stop = {min((t for t in kept if t >= b - EPS), default=None) for a, b, s in en.f.keeps if s == 'all'}
        times, off_beat = [], set()
        for t in kept:
            nxt = next((a for a in stops if a > t + EPS), None)
            if nxt is None:
                continue
            k = en.f.bar_at(nxt).n
            if t >= en.f.bars[max(0, k - 2)].start - EPS:
                bar = en.f.bar_at(t)
                if any(abs(t - bar.start - o) < EPS for o, _ in bar.pulses) or t in firsts or t in after_stop:
                    times.append((t, nxt))  # on a pulse, a chord's first bass, or the first stroke after a stop
                else:
                    off_beat.add(t)
        if off_beat:  # in the bars of a stop the left hand strikes on the pulses only
            en.ev[:] = [
                e for e in en.ev if not (e['hand'] == 'L' and e['row'] == row.n and round(e['on'], 3) in off_beat)
            ]
        for i, (t, nxt) in enumerate(times):
            end = min(nxt, times[i + 1][0]) if i + 1 < len(times) else nxt
            over = (
                [n.pitch + en.shift[n.row] for n in en.notes if n.on - EPS <= t < n.end - EPS]
                if hasattr(en.level, 'settings')
                else []
            )
            if over:  # new mode: under a tune note that sounds there
                got = inside(max(over), en.f.chord_at(t), 3, floor=55, span=14)
            else:
                got = middle(en.f.chord_at(t), lo, hi, 3, en.last_in)
            if not got:
                continue
            if not over:
                en.last_in = got
            pair = f'hit {row.n} {t}'
            for e in en.chord('R', 'right', t, end - t, got, -6, 'hit', gate=0.9):
                if e is not None:
                    e['pair'] = pair
            for e in en.ev:
                if e['hand'] == 'L' and e['row'] == row.n and abs(e['on'] - t) < EPS:
                    e['pair'] = pair
        strokes |= {round(t, 3) for t, _ in times}
    last = None
    tune = [
        (n.on - 0.3, n.end)
        for n in en.notes
        if n.row == row.n or hasattr(en.level, 'settings') and n.on < row.end - EPS and n.end > row.start + EPS
    ]
    way = ('. x . x', '. . x x', '. x x .')[en.f.seed % 3].split()  # where in every two beats the answer falls
    slots = en.grid(row.start, row.end, 3 if en.f.bars[row.first - 1].compound else 2)
    first_of_bar = {}
    for t in slots:
        first_of_bar.setdefault(en.f.bar_at(t).n, slots.index(t))
    for t in slots:
        o, d = en.pulse(t)
        bar = en.f.bar_at(t)
        compound = bar.compound  # each bar's own pulses
        # the slot's place among its bar's steps: in even meters the half pulses
        k = (slots.index(t) - first_of_bar[bar.n]) % 4
        if bar.mixed:  # pulses of two and three eighths: on the eighths after each pulse's start
            if abs(t - o) < EPS:
                continue
        elif not compound and len(bar.pulses) % 2 == 1:
            # three beats: on the second and the third, the waltz's answer
            if abs(t - o) > EPS or abs(t - bar.start) < EPS:
                continue
        elif not compound and way[k] == '.' or compound and abs(t - o) < EPS:
            continue
        if (
            round(t, 3) in strokes
            or en.f.protected(t)
            or en._taken('R', t)
            or any(a < t < b for a, b in tune)
            or (last is not None and en.ms(last, t) < en.limits[3] * MARGIN * 1.2)
        ):
            continue
        got = middle(en.f.chord_at(t), 67, 82, 3, en.last_in)
        en.last_in = got or en.last_in
        en.chord('R', 'right', t, 0.5, got, -12, 'mid', gate=0.6)
        last = t


# ---- notes the plan writes out
_TOKEN = re.compile(r'^([A-Ga-g][#b]{0,2}-?\d(?:,[A-Ga-g][#b]{0,2}-?\d)*|_)(?:\*(\d+(?:\.\d+)?|\.\d+))?([!><~]*)$')
WRITES = ('hand', 'at', 'step', 'notes', 'off', 'over', 'as', 'why', 'comment')  # an entry's fields


def misread(w):
    """What is wrong with an entry of notes written out, but for its fields' names and its place."""
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    bad, notes = [], w.get('notes')
    if w.get('hand', 'R') not in ('R', 'L'):
        bad.append(f'hand is "R" or "L" (not {w["hand"]!r})')
    if not number(w.get('step', 0.5)) or w.get('step', 0.5) <= 0:
        bad.append(f'step is a number of quarters above 0 (not {w["step"]!r})')
    if not number(w.get('off', 0)) or not -60 <= w.get('off', 0) <= 60:
        bad.append(f'off is a loudness offset from -60 to 60 (not {w["off"]!r})')
    if not isinstance(w.get('over', True), bool):
        bad.append(f'over is true or false (not {w["over"]!r})')
    if not isinstance(notes, str) or not notes.split():
        return [*bad, f'notes is text such as "F#5,A5 _ C6!*2" (not {notes!r})']
    return bad + [f'notes: cannot read {x!r}' for x in notes.split() if x != '|' and not _TOKEN.match(x)]


def read_written(en, row, w):
    """{"hand": "R", "at": [bar, beat], "step": 0.25, "notes": "F#6,A5 _ C7!*2..."} -> (from, to, [(on, beats, pitches,
    marks)]). A `|` between notes is a bar line for the reader, and nothing else."""
    at = en.f._place(row, w['at'])
    step = w.get('step', 0.5)
    t, out = at, []
    for tok in w['notes'].split():
        if tok == '|':
            continue
        m = _TOKEN.match(tok)
        if not m:
            raise ValueError(f'write: cannot read {tok!r}')
        d = step * float(m.group(2) or 1)
        on = round(t * 96) / 96  # (a third written to a few decimals begins where the beat's third does)
        on = on if abs(on - t) < 1e-3 else t
        if m.group(1) != '_':
            out.append((on, d, sorted(pitch(x) for x in m.group(1).split(',')), m.group(3)))
        t += d
    return at, t, out


def in_short(arr, first, last):
    """A version's bars as a plan's `write` takes them, row by row: [(the row, the first and the last bar as the plan
    counts them, [(hand, its tune as text)], [an entry, ...])]. A hand has a line of what it strikes in turn, and a second
    one for what begins while the first still holds a key; a key held past the next stroke of its line ends there, as a
    broken chord is written."""
    out = []
    for r in arr['rows']:
        bars = [b for b in arr['bars'][max(first, r['first']) - 1 : min(last, r['last'])]]
        if not bars:
            continue
        a, b = bars[0]['start'], bars[-1]['start'] + bars[-1]['length']
        number = lambda x: x['src'] or x['n'] - r['first'] + 1  # (an added row counts its own)
        here = [e for e in arr['events'] if e['row'] == r['n'] and a - EPS <= e['on'] < b - EPS]
        tune, entries = [], []
        for hand in 'RL':
            mine = [e for e in here if e['hand'] == hand]
            sung = _in_turn([e for e in mine if e['voice'] == 'tune'], b)[0]
            if sung:
                step, text = _text(sung, bars, a, b)
                tune.append((hand, f'{text} (step {step:g})'))
            lines = _in_turn([e for e in mine if e['voice'] != 'tune'], b)
            for k, line in enumerate(x for x in lines if x):
                start = a if k == 0 else max(x['start'] for x in bars if x['start'] <= line[0][0] + EPS)
                bar = next(x for x in bars if abs(x['start'] - start) < EPS)
                off = round(sum(x[3] - _loud(r, x[0]) for x in line) / len(line))
                line = [[*x[:3], _mark(x[3] - _loud(r, x[0]) - off) + '~' * x[4]] for x in line]
                step, text = _text(line, bars, start, b if k == 0 else line[-1][1])
                entry = {'hand': hand, 'at': [number(bar), 1], 'step': step, 'off': max(-60, min(60, off))}
                entries.append({**entry, **({} if k == 0 else {'over': False}), 'notes': text})
        out.append((r, number(bars[0]), number(bars[-1]), tune, entries))
    return out


def _loud(r, beat):
    """How loud a row is at a beat by its plan, as far as a straight line says it."""
    x = max(0.0, min(1.0, (beat - r['start']) / max(0.01, r['end'] - r['start'])))
    return r['dyn']['from'] + (r['dyn']['to'] - r['dyn']['from']) * x


def _mark(louder):
    return '!' if louder > 6 else '<' if louder < -5 else ''


def _in_turn(events, b):
    """Two lines of a hand's strokes, each [[on, end, keys, loudness, rolled]], none of a line beginning before the one
    before it has ended."""
    strokes = {}
    for e in events:
        k = ('rolled', e['group']) if e.get('roll') else (round(e['on'], 3), round(e['on'] + e['dur'], 3))
        strokes.setdefault(k, []).append(e)
    found = [
        [
            min(e['on'] for e in g),
            min(b, max(e['on'] + e['dur'] for e in g)),
            sorted(e['pitch'] for e in g),
            sum(e['vel'] for e in g) / len(g),
            len(g) > 1 and bool(g[0].get('roll')),
        ]
        for g in strokes.values()
    ]
    lines = [], []
    for x in sorted(found, key=lambda x: (x[0], -x[1])):
        line = lines[0] if not lines[0] or lines[0][-1][1] <= x[0] + 0.02 else lines[1]
        if line and line[-1][1] > x[0] + 0.02:
            if x[0] - line[-1][0] < 0.02:  # struck with the last one, and held for less
                line[-1][2] = sorted({*line[-1][2], *x[2]})
                continue
            line[-1][1] = x[0]
        line.append(x)
    return lines


def _text(line, bars, a, b):
    """(the step, the notes) of a line from beat `a` to `b`: a note that ends shortly before the next lasts to it."""
    spans, t = [], a
    for (on, end, keys, mark, *_), after in zip(line, [*line[1:], None]):
        stop = after[0] if after else b
        spans += [(t, on, '_', '')] if on > t + 0.02 else []
        t = stop if stop - end < 0.13 else end
        spans.append((max(on, a), t, ','.join(map(spelled, keys)), mark if isinstance(mark, str) else ''))
    spans += [(t, b, '_', '')] if b > t + 0.02 else []
    lengths = [round(y - x, 6) for x, y, _, _ in spans]
    step = max(sorted(set(lengths)), key=lengths.count)
    step = int(step) if step == int(step) else step
    out, at, starts = [], a, [x['start'] for x in bars if x['start'] > a + EPS]
    for x, y, keys, mark in spans:
        cuts = [s for s in starts if x + EPS < s < y - EPS] if keys == '_' else []  # a rest is written bar by bar
        for stop in [*cuts, y]:
            while starts and starts[0] <= at + 0.02:
                out.append('|')
                starts.pop(0)
            times = round((stop - at) / step, 4)
            out.append(keys + (f'*{times:g}' if abs(times - 1) > 1e-4 else '') + mark)
            at += times * step
    return step, ' '.join(out)


def unplayed(en):
    """What a plan writes out and the version does not play, by its place and keys: a silence or a tune note is kept there,
    or no hand can hold it."""
    for row in en.f.rows:
        for w in row.write:
            for t, _, ps, marks in read_written(en, row, w)[2]:
                late = len(ps) * 60 / en.ms(t, t + 1) if '~' in marks else 0  # (a rolled chord's last key)
                have = {e['pitch'] for e in en.ev if t - 0.01 < e['on'] < t + late + 0.01}
                gone = ', '.join(spelled(p) for p in ps if p not in have)
                if gone:
                    bar = en.f.bar_at(t)
                    en.missing.append(f'bar {bar.n} beat {t - bar.start + 1:g}: {gone}, written out in the plan')


def written(en, row):
    for w in row.write:
        a, b, items = read_written(en, row, w)
        hand = w.get('hand', 'R')
        voice = w.get('as', 'right' if hand == 'R' else 'left')
        if w.get('over', True):
            en.ev[:] = [
                e
                for e in en.ev
                if not (
                    e['hand'] == hand
                    and a - EPS <= e['on'] < b - EPS
                    and e['voice'] != 'tune'
                    and e['kind'] != 'written'
                )
            ]
        for t, d, ps, marks in items:
            if en.f.protected(t, scope='tune' if hand == 'R' else 'all'):
                continue  # what is protected stays, also from written notes
            off = w.get('off', -10) + 8 * marks.count('!') + 4 * marks.count('>') - 5 * marks.count('<')
            g = en.gid()
            roll = '~' in marks and len(ps) > 1
            beat = 60 / en.ms(t, t + 1) if roll else 0
            for i, p in enumerate(ps):
                en.put(
                    hand, voice, t + i * beat, d - i * beat, p, off, 'written', g, **({'roll': True} if roll else {})
                )
