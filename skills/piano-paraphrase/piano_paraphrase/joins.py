"""Joins: what changes where one row meets the next, measured as 100 old piano scores were measured for it.

A soft check. The report counts the joins of an arrangement that pass the old scores' 99 in 100 in any measure; the old
scores themselves pass one at 3.1 % of their joins (nine pieces in ten at two or fewer). Set pieces and the prelude are
left out, and so is a wait that lies in a protected silence (the song's own rest is meant).

The measures, after against before, from the last bar of one row to the first bar of the next:
  notes  notes a beat (log2, with a quarter note added to both)      left  the left hand's mean pitch       top   the highest note
  tune   the tune's mean pitch       step  from the tune's last note to its first       wait  nothing struck, against the usual gap there
"""

import bisect
import math
import statistics

# the old scores' 99 in 100, inside a section and into a new section
LIMITS = {
    False: {'notes': 1.74, 'left': 20.2, 'top': 27, 'tune': 21, 'step': 27, 'wait': 6.0},
    True: {'notes': 1.86, 'left': 24, 'top': 27, 'tune': 28, 'step': 32, 'wait': 6.0},
}
SET_PIECES = ('flourish', 'cadenza', 'plunge', 'last_chords', 'idea_opening', 'idea_passage', 'idea_ending')


def _bars(arr):
    starts = [b['start'] for b in arr['bars']]
    notes = [[] for _ in arr['bars']]
    tune = [[] for _ in arr['bars']]
    # a rolled chord is one chord, as the old scores write it (one onset under an arpeggio sign): its keys take the
    # roll's first onset, and its quick steps are no usual gap (a sixth of a beat)
    first = {}
    for e in arr['events']:
        if e.get('roll'):
            first[(e['hand'], e.get('group'))] = min(first.get((e['hand'], e.get('group')), e['on']), e['on'])
    for e in arr['events']:
        on = first[(e['hand'], e.get('group'))] if e.get('roll') else e['on']
        k = max(0, bisect.bisect_right(starts, on + 1e-6) - 1)
        t = on - arr['bars'][k]['start']
        notes[k].append((t, e['pitch'], e['hand']))
        if e['kind'] == 'tune':
            tune[k].append((t, e['pitch']))
    return notes, tune


def _gaps(times):
    t = sorted({round(x, 4) for x in times})
    return [b - a for a, b in zip(t, t[1:])]


def _edge(melody, last):
    if not melody:
        return None
    at = (max if last else min)(t for t, _ in melody)
    return max(p for t, p in melody if abs(t - at) < 1e-6)


def measure(arr, notes, tune, r, s):
    """The six measures of the join from row r to row s (arrangement rows)."""
    ia, ib = r['last'] - 1, s['first'] - 1
    a_len, b_len = arr['bars'][ia]['length'], arr['bars'][ib]['length']
    A, B, ta, tb = notes[ia], notes[ib], tune[ia], tune[ib]
    m = {'notes': math.log2((len(B) / b_len + 0.25) / (len(A) / a_len + 0.25))}
    la, lb = [p for _, p, h in A if h == 'L'], [p for _, p, h in B if h == 'L']
    m['left'] = statistics.mean(lb) - statistics.mean(la) if la and lb else None
    m['top'] = max(p for _, p, _ in B) - max(p for _, p, _ in A) if A and B else None
    m['tune'] = statistics.mean(p for _, p in tb) - statistics.mean(p for _, p in ta) if ta and tb else None
    x, y = _edge(ta, True), _edge(tb, False)
    m['step'] = y - x if x is not None and y is not None else None
    oa, ob = [t for t, _, _ in A], [t for t, _, _ in B]
    usual = _gaps(oa) + _gaps(ob)
    m['wait'] = (
        ((a_len - max(oa)) + min(ob)) / statistics.median(usual)
        if oa and ob and usual and statistics.median(usual) > 0
        else None
    )
    gap = (arr['bars'][ia]['start'] + max(oa), arr['bars'][ib]['start'] + min(ob)) if oa and ob else None
    return m, gap


def beyond(arr):
    """(joins looked at, [{'rows', 'from', 'to', 'over', 'measures'}]) for the joins past the old scores' 99 in 100:
    both rows by number and first bar, the measures passed and their values."""
    notes, tune = _bars(arr)
    keeps = [(a, b) for a, b, sc in arr.get('keeps', []) if sc == 'all']
    seen, out = 0, []
    for r, s in zip(arr['rows'], arr['rows'][1:]):
        if r.get('piece') in SET_PIECES or s.get('piece') in SET_PIECES or 'Prelude' in (r['section'], s['section']):
            continue
        seen += 1
        m, gap = measure(arr, notes, tune, r, s)
        lim = LIMITS[s['section'] != r['section']]
        over = [k for k in lim if m[k] is not None and abs(m[k]) > lim[k]]
        if 'wait' in over and gap and any(a < gap[1] and b > gap[0] for a, b in keeps):
            over.remove('wait')
        if over:
            out.append(
                {
                    'rows': [r['n'], s['n']],
                    'from': r['first'],
                    'to': s['first'],
                    'over': over,
                    'measures': {k: round(m[k], 2) for k in over},
                }
            )
    return seen, out


def soft(arr):
    """J1: the joins looked at, how many pass the old scores' 99 in 100, and where."""
    seen, out = beyond(arr)
    return {'joins': seen, "past the old scores' 99 in 100": len(out), 'places': out}
