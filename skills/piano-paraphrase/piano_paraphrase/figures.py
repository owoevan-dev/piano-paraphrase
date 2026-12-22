"""Pitch material: which keys a figure may use. Nothing here knows about time, hands or loudness."""

import itertools

from .check import LOW_LIMIT


def clear(lower, upper):
    """Whether two notes stand above the low interval limit of their interval."""
    return lower >= LOW_LIMIT.get(upper - lower, 0)


def near(pc, lo, hi, target=None):
    """The key of a pitch class in [lo, hi] nearest to `target` (the lowest one when none is given)."""
    keys = [p for p in range(lo, hi + 1) if p % 12 == pc % 12]
    if not keys:
        return None
    return keys[0] if target is None else min(keys, key=lambda p: (abs(p - target), p))


def stack(chord, bass, top, most=12):
    """Chord tones from the bass up, open at the bottom and closer above: fifth or octave, the tenth, then thirds and
    more, each pair clear of the mud."""
    pcs, out = set(chord.core) | ({chord.bass} if chord.bass in chord.core else set()), [bass]
    if len(chord.core) < 3:
        pcs = set(chord.pcs)
    pcs |= set(getattr(chord, 'tensions', ()))  # the written tensions above the tenth
    fifth = bass + (chord.fifth - bass) % 12
    if chord.bass == chord.root and fifth - bass in (6, 7, 8) and fifth <= top and clear(bass, fifth):
        out.append(fifth)
    elif bass + 12 <= top:
        out.append(bass + 12)
    if len(out) == 2 and out[-1] + 3 <= top and chord.bass == chord.root:
        third = next((p for p, d, t in chord.tones if t in ('b3', '3', '4')), None)
        tenth = None if third is None else near(third, max(out[-1] + 3, bass + 13), top)
        if tenth is not None and tenth - out[-1] <= 12 and clear(out[-1], tenth):
            out.append(tenth)
    seventh = [p for p, d, t in chord.tones if t in ('b7', '7', 'bb7', '6')]
    # little room: root, seventh, tenth say more than root, fifth, tenth
    if seventh and len(out) == 3 and bass >= 41 and top - out[-1] < 8 and chord.bass == chord.root:
        s = near(seventh[0], bass + 8, out[2] - 3)
        if s is not None and clear(bass, s) and clear(s, out[2]):
            out[1] = s
    while len(out) < most:
        low = out[-1]
        gap = 5 if low < 46 else 3
        nxt = next((p for p in range(low + gap, top + 1) if p % 12 in pcs and clear(low, p)), None)
        if nxt is None:
            break
        out.append(nxt)
    return out


def tones(pcs, lo, hi):
    return [p for p in range(lo, hi + 1) if p % 12 in pcs]


def rubs(p, others):
    """A minor second or minor ninth against any of the given notes."""
    return any(abs(p - q) in (1, 13) for q in others)


def grip(chord, last=None, lo=48, hi=67, n=4, seventh_first=True, sung=frozenset()):
    """The jazz grip (Levine 1989): the third and seventh (the sixth in 6 and 6/9 chords, the fourth for the third in
    sus chords), every written tension, the fifth only where a slot is left and no #11 or b13 takes its place; close
    within an octave in two forms, A from the third up and B from the seventh up (a dominant thirteenth is 3-13-b7-9
    or b7-9-3-13), whichever moves least from the last grip, its intervals clear of the low limits. None where it
    does not fit. `seventh_first` False (settings 1 and 2, where H7 asks no seventh): the tensions before the
    seventh."""
    from .check import LOW_LIMIT

    names = {t: p for p, _, t in chord.tones}
    third = next((names[t] for t in ('3', 'b3', '4', '2') if t in names), None)
    seventh = next((names[t] for t in ('b7', '7', 'bb7', '6') if t in names), None)
    tens = [names[t] for t in ('9', 'b9', '#9', '11', '#11', '13', 'b13') if t in names]
    slots = (
        [x for x in (third, seventh) if x is not None] + tens
        if seventh_first
        else [x for x in [third] + tens + [seventh] if x is not None]
    )
    # what the tune sounds there comes last (it counts already)
    slots = [x for x in slots if x not in sung] + [x for x in slots if x in sung]
    if len(slots) < n and '5' in names and not any(t in names for t in ('#11', 'b13')):
        slots.append(names['5'])
    slots = list(dict.fromkeys(slots))[:n]
    if len(slots) < 2:
        return None
    best = None
    # a bottom the slots left out would come back as one key more (G13 in three slots gave four keys)
    for bottom in [x for x in (third, seventh) if x is not None and x in slots] or slots[:1]:
        for start in range(lo, hi + 1):
            if start % 12 != bottom:
                continue
            keys = [start]
            for pc in sorted((p for p in slots if p != bottom), key=lambda p: (p - bottom) % 12):
                keys.append(next(q for q in range(keys[-1] + 1, keys[-1] + 13) if q % 12 == pc))
            if (
                keys[-1] > hi
                or keys[-1] - keys[0] > 12
                or any(a < LOW_LIMIT.get(b - a, 0) for a, b in zip(keys, keys[1:]))
            ):
                continue
            assert len(keys) == len(slots), (chord.symbol, slots, keys)
            cost = (
                sum(abs(a - b) for a, b in zip(keys, sorted(last)))
                if last and len(last) == len(keys)
                else abs(sum(keys) / len(keys) - 57)
            )
            if best is None or cost < best[0]:
                best = (cost, keys)
    return best[1] if best else None


def middle(chord, lo, hi, n=3, last=None, avoid=()):
    """A chord of n notes between lo and hi, within an octave, moved as little as possible from the last one; third and
    seventh first, no rub with `avoid`."""
    tens = set(getattr(chord, 'tensions', ()))
    pcs = (chord.core if len(chord.core) >= 3 else chord.pcs) | tens  # a jazz chord's tensions too
    # and of those, first what the tune sounding there does not give
    need = (chord.defining | tens) - ({a % 12 for a in avoid} if tens else set())
    keys = [p for p in tones(pcs, lo, hi) if not rubs(p, avoid)]
    best, cost = None, None
    for k in range(min(n, len(keys)), 0, -1):
        for combo in itertools.combinations(keys, k):
            if (
                combo[-1] - combo[0] > 12
                or any(
                    b - a < 3 and not (b - a == 2 and a >= 55) and not (tens and b - a == 1 and a >= 52)
                    for a, b in zip(combo, combo[1:])
                )
                or not all(clear(a, b) for a, b in zip(combo, combo[1:]))
            ):
                continue
            have = {p % 12 for p in combo}
            c = 5 * len(need - have) + 3 * (k - len(have)) + 1.5 * sum(b - a == 2 for a, b in zip(combo, combo[1:]))
            if chord.fifth in have and chord.root not in have and len(chord.core) == 3:
                c += 0.5
            if last:
                c += (
                    sum(min(abs(p - q) for q in last) for p in combo)
                    + 0.6 * abs(sum(combo) / k - sum(last) / len(last))
                    + abs(combo[-1] - last[-1]) * 0.4
                )
            else:
                c += 0.8 * abs(sum(combo) / k - (lo + hi) / 2)
            if cost is None or c < cost:
                best, cost = list(combo), c
        if best:
            return best
    return []


def inside(top, chord, n=2, floor=0, span=12, last=None, octave=True, want=()):
    """One or two chord tones for the middle fingers under a tune note: a third or more from each other, from the top
    and (with the octave played) from the thumb. `want`: pitch classes the chord still lacks, counted once more than
    its other defining tones."""
    lo = max(floor, top - span + (3 if octave else 0))
    tens = set(getattr(chord, 'tensions', ()))
    keys = [
        p
        for p in tones((chord.core if len(chord.core) >= 3 else chord.pcs) | tens, lo, top - 3)
        if (top - p) % 12 not in (0, 1, 11) or (top - p) % 12 == 11 and top - p == 11
    ]
    close = 2 if tens else 3  # a jazz chord's tones a whole step apart in the right hand
    keys = [p for p in keys if not rubs(p, (top,) + ((top - 12,) if octave else ()))]
    best, score = [], None
    for k in range(min(n, len(keys)), 0, -1):
        for combo in itertools.combinations(keys, k):
            if any(b - a < close or b - a == 2 and a < 55 for a, b in zip(combo, combo[1:])):
                continue
            s = (
                2.0 * k
                + 1.4 * sum(1 for p in combo if p % 12 in chord.defining | tens)
                - 0.12 * abs(sum(combo) / k - (top - span * 0.45))
            )
            if want:
                s += 1.4 * len({p % 12 for p in combo} & set(want))
            if last:
                s -= 0.18 * sum(min(abs(p - q) for q in last) for p in combo) / k
            if score is None or s > score:
                best, score = list(combo), s
        if best:
            return best
    return []


def cycle(contour, n, size):
    """`n` places in a stack of `size` notes by a contour such as '01234323': its first figure once, the rest round and
    round; places beyond the stack fold back."""
    idx = [int(c) for c in contour if c.isdigit()]

    def fold(i):
        m = size - 1
        if m <= 0:
            return 0
        i %= 2 * m
        return i if i <= m else 2 * m - i

    out = []
    for k in range(n):
        out.append(
            fold(
                idx[k] if k < len(idx) else idx[1 + (k - 1) % (len(idx) - 1)] if len(idx) > 1 else idx[0] if idx else k
            )
        )
    return out


def arch(size, n):
    """`n` places up a stack and back, coming home near the bottom: 0 1 2 3 4 3 2 1; what is left over makes a smaller
    wave after it."""
    if size <= 1:
        return [0] * n
    if size == 2:
        return [i % 2 for i in range(n)]
    top = min(size - 1, n // 2)
    path = list(range(top + 1)) + list(range(top - 1, 0, -1))
    while len(path) < n:
        left = n - len(path)
        h = min(size - 2, max(1, left // 2))
        path += (
            [1 + i for i in range(1, h + 1)] + [1 + h - i for i in range(1, h + 1)]
            if left > 1
            else [2 if size > 2 else 0]
        )
    return path[:n]


def twice(size, n):
    """Two climbs in the time of one wave: up the stack, down by skips, up again: 0 1 2 3 4 2 0 1 2 3 4 2."""
    if size < 4:
        return arch(size, n)
    one = list(range(size)) + list(range(size - 3, 0, -2))
    out = []
    while len(out) < n:
        out += one
    return out[:n]


def ladder(chord, low, top, most=9):
    """Chord tones close together, a third or more apart and clear of the mud: what a hand plays from the middle of the
    keyboard."""
    pcs, out = chord.core if len(chord.core) >= 3 else chord.pcs, [low]
    while len(out) < most:
        nxt = next((p for p in range(out[-1] + 3, top + 1) if p % 12 in pcs and clear(out[-1], p)), None)
        if nxt is None:
            break
        out.append(nxt)
    return out


CONTOURS = {
    3: ('0121', '0212', '01212121'),
    4: ('01232123', '01321232', '02123212'),
    5: ('01234323', '01243212', '02132312', '01324323'),
    6: ('01234543', '01353423', '02134532'),
}


def contour(size, k=0):
    """One of the rocking contours for a stack of this size."""
    c = CONTOURS[max(3, min(6, size))]
    return c[k % len(c)]


def step_below(p, pcs):
    return next(q for q in range(p - 1, p - 13, -1) if q % 12 in pcs)


def step_above(p, pcs):
    return next(q for q in range(p + 1, p + 13) if q % 12 in pcs)


def run_paths(pcs, target, n, lo, hi, start=None):
    """Runs of n keys from `pcs` inside [lo, hi] that arrive next to `target`: {name: keys}. Up and down straight; over
    (up, then down) and under (down, then up) when a start is given."""
    keys = tones(pcs, lo, hi)
    out = {}
    if len(keys) < 3 or n < 2:
        return out
    below = max((i for i, p in enumerate(keys) if p < target), default=None)
    above = min((i for i, p in enumerate(keys) if p > target), default=None)
    if below is not None and below - n + 1 >= 0:
        out['up'] = keys[below - n + 1 : below + 1]
    if above is not None and above + n - 1 < len(keys):
        out['down'] = keys[above : above + n][::-1]
    if start is not None:
        s = min(range(len(keys)), key=lambda i: (abs(keys[i] - start), i))
        for name, end, sign in (('over', above, 1), ('under', below, -1)):
            if end is None:
                continue
            # k steps away from the start, then back to the end: k - (n - 1 - k) = end - s (times the sign)
            k2 = n - 1 + sign * (end - s)
            if k2 % 2:
                s2 = s + sign if 0 <= s + sign < len(keys) else s - sign
                k2 = n - 1 + sign * (end - s2)
            else:
                s2 = s
            k = k2 // 2
            if 0 < k < n - 1 and 0 <= s2 + sign * k < len(keys):
                path = [s2 + sign * i for i in range(k + 1)] + [s2 + sign * k - sign * i for i in range(1, n - k)]
                if all(0 <= i < len(keys) for i in path):
                    out[name] = [keys[i] for i in path]
    return out


def approach(target, pcs, frm=None):
    """The key before a new bass: a semitone or a scale step from it, from the side the hand comes from."""
    up = step_below(target, pcs)
    down = step_above(target, pcs)
    if frm is None or frm <= target:
        return up if target - up <= 2 else target - 1
    return down if down - target <= 2 else target + 1
