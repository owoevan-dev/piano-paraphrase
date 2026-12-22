"""How a bar is grouped: the division of each section's bars into twos and threes, found from the song's own parts.

A bar of more than three units (eighths in x/8, quarters in x/4 and x/2) is divided into twos and threes of its unit.
The division is, in order: what the input states (a lead sheet's `meter: 7/8 = 2+2+3`, MusicXML's
`<beats>2+2+3</beats>`); else the one the song's own parts favour, by a lead of at least .15 over the default, first for
the meter over the whole song, then for each section of four bars or more of it; else the default of `song.pulses`. Two
quarter-groups of two become a four in the uneven quarter meters only (7/4, 9/4,...), where the start between them has
under a quarter of the downbeat's evidence (from the kick and the chord changes where the section has them). Tried
before it was set on 45 songs: 33 of the 33 groupings they state were found."""

import collections

EPS = 1e-6
WEIGHTS = {'bass': 1.0, 'kick': 1.0, 'snare': 0.0, 'chord': 0.8, 'tune': 0.5}
# what marks a group's start without a bass walking inside it
STRONG = {'bass': 0.0, 'kick': 1.0, 'snare': 0.0, 'chord': 0.8, 'tune': 0.0}
MARGIN, LEAST_BARS, GRID, WEAK = 0.15, 4, 0.05, 0.25
TABLE = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [2, 2, 3], 8: [2, 2, 2, 2]}


def unit_and_count(num, den):
    """(the unit in quarter beats, how many units a bar holds)."""
    if den >= 8:
        return 4 / den, num
    return 1.0, round(num * 4 / den)


def compositions(n, parts=(2, 3)):
    out = []

    def rec(left, acc):
        if left == 0:
            out.append(tuple(acc))
        for p in parts:
            if p <= left:
                rec(left - p, acc + [p])

    rec(n, [])
    return out


def starts(sizes):
    out, at = [], 0
    for s in sizes:
        out.append(at)
        at += s
    return out


def default(num, den):
    """The division `song.pulses` has always given, in units."""
    from .song import pulses

    ps, groups = pulses(num, den)
    unit, _ = unit_and_count(num, den)
    if den >= 8:
        return tuple(round(d / unit) for _, d in ps)
    return tuple(len(g) for g in groups)


def layout(num, den, sizes):
    """(pulses [(offset, length)], groups [[pulse numbers]]) of a bar with this division. In x/8 the division is the
    pulses: two or three uneven ones make one group a bar, four or more are grouped by the table, compound bars by
    the table. In x/4 and x/2 the pulses stay quarters and the division is the groups (fours included). No group
    holds more than three pulses in x/8."""
    unit, n = unit_and_count(num, den)
    sizes = tuple(sizes)
    if sum(sizes) != n:  # 3+3 in 5/4 crashed the planner
        raise ValueError(
            f'the grouping {"+".join(map(str, sizes))} does not fill a bar of {num}/{den} ({n} {"eighths" if den == 8 else "units"})'
        )
    # in x/8 the pulses are the beats, of two or three eighths
    if den >= 8 and any(s not in (2, 3) for s in sizes):
        raise ValueError(
            f'in {num}/{den} a pulse is two or three eighths: the grouping {"+".join(map(str, sizes))} has one of '
            f'{next(s for s in sizes if s not in (2, 3))}'
        )
    # fours in the uneven quarter meters only (7/4, 9/4), not 4/4 = 4
    if den <= 4 and 4 in sizes and not fours_allowed(num, den):
        raise ValueError(
            f'in {num}/{den} a group of four quarters is not taken: fours are for the uneven quarter meters (7/4, 9/4, ...), and '
            f'{num}/{den} is grouped in twos and threes (here {"+".join(map(str, sizes))})'
        )
    if den >= 8:
        pulses = [(at * unit, s * unit) for at, s in zip(starts(sizes), sizes)]
        k = len(sizes)
        compound = all(s == 3 for s in sizes)
        table = TABLE.get(k) or [2] * (k // 2 - k % 2) + [3] * (k % 2)
        gsizes = table if (compound or k >= 4) else [k]
        groups, i = [], 0
        for g in gsizes:
            groups.append(list(range(i, i + g)))
            i += g
        return pulses, groups
    pulses = [(float(i), 1.0) for i in range(n)]
    groups = [list(range(at, at + s)) for at, s in zip(starts(sizes), sizes)]
    return pulses, groups


def fours_allowed(num, den):
    return den <= 4 and num % 2 == 1 and num >= 7


def evidence(song, weights):
    """(time, weight) of every onset that may start a group: the bass, the kick, the snare, the chord changes, the
    tune's notes by their length."""
    ev = [(t, weights['bass']) for t in sorted({round(n.on, 4) for n in song.bass})]
    ev += [(t, weights['kick']) for t in song.kick]
    ev += [(t, weights['snare']) for t in song.snare]
    ev += [(c.start, weights['chord']) for c in song.chords[1:]]
    if weights['tune']:
        for n in song.tune:
            bar = song.bar_at(n.on)
            unit, _ = unit_and_count(bar.num, bar.den)
            ev.append((n.on, weights['tune'] * min(1.0, n.dur / (2 * unit))))
    return sorted((t, w) for t, w in ev if w > 0)


def profiles(song, weights):
    """{(section, num, den): {position in units: weight}} over that section's bars of that meter."""
    ev = evidence(song, weights)
    times = [t for t, _ in ev]
    import bisect

    out = {}
    for bar in song.bars:
        unit, n = unit_and_count(bar.num, bar.den)
        if n <= 3:
            continue
        prof = out.setdefault((song.section_at(bar.start).id, bar.num, bar.den), {})
        for t, w in ev[bisect.bisect_left(times, bar.start - EPS) : bisect.bisect_left(times, bar.end - EPS)]:
            x = (t - bar.start) / unit
            if abs(x - round(x)) <= GRID:
                p = round(x) % n
                prof[p] = prof.get(p, 0) + w
    return out


def score(prof, sizes):
    """How well the evidence falls on a division's group starts: the harmonic mean of the share of the evidence on them
    and the share of them that have evidence (against the downbeat's)."""
    total = sum(prof.values())
    if not total:
        return 0.0
    s = starts(sizes)
    top = prof.get(0) or max(prof.values())
    precision = sum(prof.get(x, 0) for x in s) / total
    recall = sum(min(1.0, prof.get(x, 0) / top) for x in s) / len(s)
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def _best(prof, n, base):
    ranked = sorted(((score(prof, c), c) for c in compositions(n)), key=lambda x: (-x[0], x[1] != base, x[1]))
    return ranked[0]


def merge_fours(sizes, prof):
    if not prof or not any(prof.values()):
        return tuple(sizes)
    top = prof.get(0) or max(prof.values())
    out, at, i = [], 0, 0
    while i < len(sizes):
        if sizes[i] == 2 and i + 1 < len(sizes) and sizes[i + 1] == 2 and prof.get(at + 2, 0) < WEAK * top:
            out.append(4)
            at, i = at + 4, i + 2
        else:
            out.append(sizes[i])
            at, i = at + sizes[i], i + 1
    return tuple(out)


def find(song, weights=None):
    """({(section, num, den): sizes}, {(num, den): sizes}): for every section and meter with more than one possible
    division, the meter's choice over the whole song, then each section's of four bars or more against it, then the
    fours; and the whole song's choice per meter (for inserted rows)."""
    weights = weights or WEIGHTS
    secs = profiles(song, weights)
    strong = profiles(song, dict(STRONG, chord=STRONG['chord'] if weights.get('chord') else 0.0))
    bars = collections.Counter((song.section_at(b.start).id, b.num, b.den) for b in song.bars)
    whole = {}
    for (sec, num, den), prof in secs.items():
        w = whole.setdefault((num, den), {})
        for p, x in prof.items():
            w[p] = w.get(p, 0) + x
    at_song = {}
    for (num, den), prof in whole.items():
        _, n = unit_and_count(num, den)
        base = default(num, den)
        best_score, best = _best(prof, n, base)
        at_song[(num, den)] = best if best != base and best_score - score(prof, base) >= MARGIN else base
    out = {}
    for (sec, num, den), prof in secs.items():
        _, n = unit_and_count(num, den)
        if len(compositions(n)) < 2:
            continue
        base = at_song[(num, den)]
        best_score, best = _best(prof, n, base)
        pick = (
            best
            if best != base and best_score - score(prof, base) >= MARGIN and bars[(sec, num, den)] >= LEAST_BARS
            else base
        )
        if fours_allowed(num, den):
            p = strong.get((sec, num, den), {})
            pick = merge_fours(pick, p if sum(p.values()) > 0 else prof)
        out[(sec, num, den)] = tuple(pick)
    return out, {k: tuple(v) for k, v in at_song.items()}


def stated(text):
    """A grouping written with its meter ('2+2+3'), as sizes in units; None where none is written. One written wrong
    ('2+3+1', '2+X') is refused (ValueError), never taken for none."""
    if text is None or str(text).strip() == '':
        return None
    try:
        sizes = tuple(int(x) for x in str(text).replace(' ', '').split('+'))
    except ValueError:
        sizes = ()
    if not sizes or not all(x in (2, 3, 4) for x in sizes):
        raise ValueError(f'the grouping {text!r} is not pulses of 2, 3 or 4 units joined by "+"')
    return sizes
