"""What one hand can do: the model of the hand.

One hand's attack groups in, what breaks at a setting out. A group is what one gesture strikes: a note, a chord (its
keys may be spread by some milliseconds), or a declared roll; every key has its own performed time, in ms.

The hand is a window of 13 keys (an octave); its position is its lowest key, a whole number. For every group the model
keeps each position that covers it and that some legal move reaches from a kept position of the group before. A move of
s keys is legal when
  - the time from the group before (its last key down) to this one (its first) is at least need(s), and
  - every key of the last 150 ms that the new window leaves out can be let go in time: down for at least its own least time, then FLY(s) ms free before this group.
The least time of a key is 35 ms; of a key struck at a pedal change, until the pedal has caught it (CATCH_MIN, the
earliest the pedal may go down after a change, and 10 ms more). A key inside the new window may stay down. So a path
that is kept is a path that can be played; nothing is left to be checked after it."""

import bisect

W = 12
WIDTH = W  # the octave hand; a profile may name a wider one
CATCH_MIN, KEY_MIN, CLEAR = 40.0, 35.0, 10.0
# attacks/s, next ms, same key, arm, base, per semitone, roll reach, roll step
LEVELS = {
    1: (5, 180, 250, 330, 250, 12.0, 16, 60),
    2: (7, 130, 200, 250, 190, 9.0, 17, 60),
    3: (9, 100, 150, 200, 140, 6.5, 19, 40),
    4: (12, 72, 110, 160, 75, 3.8, 24, 30),
    5: (14, 60, 90, 125, 60, 3.6, 24, 25),
}
ORN_NEXT = 35.0


def need(s, lv, limits=None):
    """Least time in ms for a move of s keys: base + per x s from eight keys up, in proportion below (`limits`: a row in
    place of `LEVELS[lv]`)."""
    base, per = (limits or LEVELS[lv])[4:6]
    return (base + per * 8) * s / 8 if s < 8 else base + per * s


def fly(s):
    """How long before the next attack the hand must have let go, for a move of s keys."""
    return 45 + 1.2 * s if s else 0.0


def can(prev, keys, t, lv, margin=1.0, position=None, limits=None):
    """Whether a hand that struck `prev` (a group) can strike `keys` at time t (`limits`: a row in place of
    `LEVELS[lv]`)."""
    return not any(b[0] == 'move' for b in judge([prev, group(t, keys)], lv, margin, limits=limits)[0])


def group(t, pitches, roll=False, orn=False, pedal_change=False, tune=False, spread=0.0, beat=None, times=None):
    """`pitches` and, bottom to top, the time each goes down: `times`, or else from `t` evenly over `spread`."""
    ks = sorted(pitches)
    at = list(times) if times is not None else [t + spread * i / max(1, len(ks) - 1) for i in range(len(ks))]
    if len(at) != len(ks):
        raise ValueError('one time for each key')
    return {
        't': min(at),
        'end': max(at),
        'keys': ks,
        'at': dict(zip(ks, at)),
        'roll': roll,
        'orn': orn,
        'change': pedal_change,
        'tune': tune,
        'beat': t if beat is None else beat,
    }


def least(g):
    """How long a key of this group stays down at least."""
    return max(KEY_MIN, CATCH_MIN + CLEAR) if g['change'] else KEY_MIN


def judge(gs, lv, margin=1.0, path=False, groups=False, limits=None):
    """[(what, beat, how many times the limit)], the demanding moves, and (path=True) a position per group. margin 1.05
    for planning. groups=True adds to each break the indices in `gs` of the groups that make it: the group itself;
    the one before for next, arm and a move; the earlier group holding the key for the same key; those whose keys are
    still down for keys held; the window for a rate. `limits` is a row of `LEVELS` to judge by in place of
    `LEVELS[lv]` (a difficulty between two bands, `profile.limits`)."""
    rate, nxt, same, arm, base, per, reach, step = limits or LEVELS[lv]
    W = getattr(limits, 'width', None) or WIDTH  # a profile's hand, else the octave
    out, demanding, kept, back = [], 0, None, []
    who = []  # the groups of each break, beside `out`
    last, busy = {}, None
    ts = [g['t'] for g in gs]
    for i, g in enumerate(gs):
        ks = g['keys']
        lo, hi = ks[0], ks[-1]
        if len(ks) > 5:
            out.append(('keys', g['beat'], len(ks) / 5))
            who.append([i])
        if g['roll'] and len(ks) > 1:
            order = [g['at'][k] for k in ks]
            if hi - lo > reach:
                out.append(('roll reach', g['beat'], (hi - lo) / reach))
                who.append([i])
            each = min(b - a for a, b in zip(order, order[1:]))
            if each < step - 1e-6:
                out.append(('roll step', g['beat'], step / max(0.1, each)))
                who.append([i])
            for a, k in enumerate(ks):  # a key the hand leaves behind has been down long enough
                far = next((m for m in ks[a + 1 :] if m - k > W), None)
                if far is not None and g['at'][far] - g['at'][k] < least(g) - 1e-6:
                    out.append(('roll hold', g['beat'], least(g) / max(0.1, g['at'][far] - g['at'][k])))
                    who.append([i])
        elif hi - lo > W:
            out.append(('span', g['beat'], (hi - lo) / W))
            who.append([i])
        # a roll begins with the hand at its lowest key
        cover = range(hi - W, lo + 1) if hi - lo <= W else range(lo, lo + 1)
        if kept is None:
            new, frm = set(cover), {w: None for w in cover}
        else:
            p = gs[i - 1]
            dt = g['t'] - p['end']
            floor = (ORN_NEXT if g['orn'] else nxt) * (1 if g['orn'] else margin)
            own_speed = g['tune'] and p['tune']  # the song's own speed is the song's
            # and so is its own leap: two tune notes in a row, at the octave the plan gave both
            own_move = own_speed and g['tune'] is not True and g['tune'] == p['tune']
            if dt < floor - 1e-6 and not (own_speed and dt >= ORN_NEXT):
                out.append(('next', g['beat'], floor / max(0.1, dt)))
                who.append([i - 1, i])
            if len(ks) > 1 and len(p['keys']) > 1 and not g['roll'] and dt < arm * margin - 1e-6:
                out.append(('arm', g['beat'], arm * margin / max(0.1, dt)))
                who.append([i - 1, i])
            recent = [
                (q['at'][k], k, least(q)) for q in gs[max(0, i - 4) : i] if g['t'] - q['end'] < 150 for k in q['keys']
            ]
            # keys that cannot have gone up yet keep their fingers
            down = {k for a, k, h in recent if a + h > g['t'] + 1e-6}
            if len(down | set(ks)) > 5 and len(ks) <= 5:
                out.append(('keys', g['beat'], len(down | set(ks)) / 5))
                who.append(
                    [
                        j
                        for j in range(max(0, i - 4), i)
                        if g['t'] - gs[j]['end'] < 150
                        and any(gs[j]['at'][k] + least(gs[j]) > g['t'] + 1e-6 for k in gs[j]['keys'])
                    ]
                    + [i]
                )
            new, frm, best = set(), {}, None
            first, final = min(kept), max(kept)
            # what a move costs only grows with its length, so a place is reached from the nearest one kept, or from
            # none (two thirds of an arrangement's time went into asking all of them)
            for w in cover:
                v = (
                    w
                    if w in kept
                    else first
                    if w < first
                    else final
                    if w > final
                    else min(kept, key=lambda v, w=w: abs(w - v))
                )
                s = abs(w - v)
                over = ((base + per * 8) * s / 8 if s < 8 else base + per * s) * margin / max(0.1, dt)  # need(s)
                left = [a + h for a, k, h in recent if not w <= k <= w + W]
                if left:
                    x = max(left) + (45 + 1.2 * s if s else 0.0) - g['t']  # fly(s)
                    if x > 0:
                        over = max(over, 1 + x / max(1.0, dt))
                if over <= 1 + 1e-9:
                    new.add(w)
                    frm[w] = v
                if best is None or over < best[0]:
                    best = (over, w, v, s)
            if not new:
                # an own move is reported, never taken away or counted as a break
                out.append(('own move' if own_move else 'move', g['beat'], best[0]))
                who.append([i - 1, i])
                new, frm = {best[1]}, {best[1]: best[2]}
            far = min(abs(w - frm[w]) for w in new)
            if far >= 8 and dt < 140 + 9.3 * far:
                demanding += 1
        for k in ks:
            if k in last:
                gap, was_tune = g['at'][k] - last[k][0], last[k][1]
                if gap < same * margin - 1e-6 and not g['orn'] and not (g['tune'] and was_tune):
                    out.append(('same key', g['beat'], same * margin / max(0.1, gap)))
                    who.append([last[k][2], i])
            last[k] = (g['at'][k], g['tune'], i)
        if hi - lo > W:  # and leaves it at its top
            new, frm = {hi - W}, {hi - W: frm.get(lo)}
        kept = new
        back.append(frm)
        n = bisect.bisect_left(ts, g['t'] + (1000 if margin <= 1 else 1015) - 1e-3) - i
        if n > rate and not all(x['tune'] for x in gs[i : i + n]):  # a busy stretch is one break, kept at its worst
            if busy is not None and busy[1] == i - 1:
                busy[1] = i
                who[busy[0]] = sorted(set(who[busy[0]]) | set(range(i, i + n)))
                if n / rate > out[busy[0]][2]:
                    out[busy[0]] = ('rate', g['beat'], n / rate)
            else:
                out.append(('rate', g['beat'], n / rate))
                who.append(list(range(i, i + n)))
                busy = [len(out) - 1, i]
    if groups:
        out = [(*b, tuple(sorted(set(w)))) for b, w in zip(out, who)]
    if not path:
        return out, demanding
    pos, w = [], min(kept) if kept else None
    for frm in reversed(back):
        pos.append(w)
        w = frm.get(w)
        if w is None:
            break
    return out, demanding, pos[::-1]


def own_speed(gs, lv, limits=None):
    """The beats at which the song's own tune asks this hand for one key again, or for a next stroke, sooner than its
    setting allows. (Its own speed is the song's: `judge` counts no break, and a first player has to know.)"""
    nxt, same = (limits or LEVELS[lv])[1:3]
    out, last = set(), {}
    for p, g in zip([None, *gs], gs):
        if p is not None and g['tune'] and p['tune'] and not g['orn'] and g['t'] - p['end'] < nxt - 1e-6:
            out.add(g['beat'])
        for k in g['keys']:
            if g['tune'] and not g['orn'] and k in last and last[k][1] and g['at'][k] - last[k][0] < same - 1e-6:
                out.add(g['beat'])
            last[k] = (g['at'][k], g['tune'])
    return sorted(out)


def keeping_path(gs, lv, want, limits=None):
    """A position for every group, by legal moves, that leaves out as little as possible of what should still be down:
    `want[i]` is {key: weight} at group i."""
    W = getattr(limits, 'width', None) or WIDTH
    trace, states = [], None
    for i, g in enumerate(gs):
        lo, hi = g['keys'][0], g['keys'][-1]
        cover = range(hi - W, lo + 1) if hi - lo <= W else range(lo, lo + 1)
        new = {}
        if states is None:
            new = {w: (sum(v for k, v in want[i].items() if not w <= k <= w + W), None) for w in cover}
        else:
            dt = g['t'] - gs[i - 1]['end']
            recent = [
                (q['at'][k], k, least(q)) for q in gs[max(0, i - 4) : i] if g['t'] - q['end'] < 150 for k in q['keys']
            ]
            for w in cover:
                left = sum(v for k, v in want[i].items() if not w <= k <= w + W)
                for v, (cost, _) in states.items():
                    s = abs(w - v)
                    over = max(
                        [need(s, lv, limits) / max(0.1, dt)]
                        + [1 + (a + h + fly(s) - g['t']) / max(1.0, dt) for a, k, h in recent if not w <= k <= w + W]
                    )
                    c = cost + left + 0.01 * s + (0 if over <= 1 + 1e-9 else 50 * over)
                    if w not in new or c < new[w][0]:
                        new[w] = (c, v)
        if hi - lo > W:
            new = {hi - W: next(iter(new.values()))}
        trace.append(new)
        states = new
    out, w = [], min(states, key=lambda k: states[k][0]) if states else None
    for k in range(len(gs) - 1, -1, -1):
        out.append(w)
        back = trace[k][w][1]
        w = back
    return out[::-1]
