"""The left hand's family, bar by bar, as the project's comparison of versions with old piano scores reads it, so that a
row filled from the song's parts can be held to the family it was planned in. Five motions: still, broken, bass and
chord, beat, line; a bar that cannot be told takes the one before."""

import bisect
import collections
from fractions import Fraction as F

FAMILIES = ('still', 'broken', 'bass and chord', 'beat', 'line')


def onsets(notes):
    g = collections.defaultdict(list)
    for t, p, d, h in notes:
        if str(d) != '0':
            g[F(t)].append((p, F(d)))
    return [(t, sorted(v)) for t, v in sorted(g.items())]


def family(notes, length):
    """What the left hand does in one bar: one of the five motions; None where it cannot be told."""
    o = onsets([n for n in notes if n[3] == 2])
    if not o:
        return 'still'
    n, size, low = len(o), [len(v) for _, v in o], [v[0][0] for _, v in o]
    if n <= 2:
        return 'still'
    octaves = (
        sum(len(v) >= 2 and (v[-1][0] - v[0][0]) in (12, 24) and len({p % 12 for p, _ in v}) == 1 for _, v in o) / n
    )
    if n >= 4 and octaves >= 0.6:
        return 'line'
    many = sum(s >= 2 for s in size) / n
    steps = [abs(b - a) for a, b in zip(low, low[1:])]
    if many < 0.35:
        if sum(0 < i <= 2 for i in steps) / max(1, len(steps)) >= 0.6:
            return 'line'
        return 'broken' if n / float(length) >= 1 else 'still'
    first, rest = o[0][1][0][0], [sum(p for p, _ in v) / len(v) for _, v in o[1:]]
    if sum(r - first >= 7 for r in rest) / len(rest) >= 0.5:
        return 'bass and chord'
    return 'beat' if many >= 0.7 else None


def smooth(labels):
    """An unknown bar takes the one before; one bar between two alike is no change."""
    out = list(labels)
    for i, x in enumerate(out):
        if x is None:
            out[i] = out[i - 1] if i else next((y for y in out if y), 'still')
    for i in range(1, len(out) - 1):
        if out[i - 1] == out[i + 1] != out[i]:
            out[i] = out[i - 1]
    return out


def bar_labels(bars, events):
    """Each bar's family from an arrangement's bars and events (dicts with on, dur, pitch, hand, group, roll), smoothed;
    a rolled chord is one chord at its first onset, as the old scores write it."""
    starts = [b['start'] for b in bars]
    raw = [[] for _ in bars]
    first = {}
    for e in events:
        if e.get('roll'):
            first[(e['hand'], e.get('group'))] = min(first.get((e['hand'], e.get('group')), e['on']), e['on'])
    for e in events:
        on = first.get((e['hand'], e.get('group')), e['on']) if e.get('roll') else e['on']
        k = bisect.bisect_right(starts, on + 1e-6) - 1
        raw[k].append(
            (
                str(F(on - bars[k]['start']).limit_denominator(96)),
                e['pitch'],
                str(F(e['dur']).limit_denominator(96)),
                2 if e['hand'] == 'L' else 1,
            )
        )
    return smooth([family(raw[k], F(b['length']).limit_denominator(96)) for k, b in enumerate(bars)])


def row_label(labels, first, last):
    """A row's family: the commonest of its bars' labels (bars numbered from 1)."""
    return collections.Counter(labels[first - 1 : last]).most_common(1)[0][0]
