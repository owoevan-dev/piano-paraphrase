"""The checks, read from an arrangement (the plug-in's own event list).

`check(arr)` gives {'hard': {name: {'ok', 'what', 'share', 'places'}}, 'soft': {...}, 'ok': bool}. They find faults;
none of them says that a piece sounds good."""

import bisect
import collections
import json
import re

from . import hands, joins
from .song import EPS, SHORTEST, clock_of

# the lowest place of the lower note of an interval before it turns to mud (the chart the music skill cites, voicing.py)
LOW_LIMIT = {
    1: 52,
    2: 51,
    3: 48,
    4: 46,
    5: 46,
    6: 47,
    7: 34,
    8: 43,
    9: 41,
    10: 41,
    11: 41,
    13: 40,
    14: 39,
    15: 36,
    16: 34,
}
TOGETHER = 1e-3
CLASH = (1, 13, 25, 37)  # a semitone, or a minor ninth and its octaves
# The share of a row's tune notes clashed by a note still sounding: in the 100 old scores 19 rows in 20 stay under .077,
# 99 in 100 under .143 (by written lengths)
HELD_P95, HELD_P99 = 0.077, 0.143
# under 25 ms a key cannot be let go before the next attack; the release pass shortens such notes to the least it can
WITH = 0.025


PC_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']


def chord_members(events, start, end):
    """The notes H7 counts as a chord's: struck from its start (or up to 0.13 beat before it when rolled) to its end.
    `settle` asks the same."""
    return [e for e in events if start - 0.13 <= e['on'] < end - EPS and (e['on'] >= start - EPS or e.get('roll'))]


def playable(start, end, keeps):
    """The span of a chord that can be played: a chord that begins inside a stop the song keeps for everything is played
    from the moment the stop ends, and one that ends inside such a stop until the stop begins; one wholly inside
    stops has none (None). A stop inside the chord with playing after it ends nothing: the chord sounds on between
    the song's short stops (a stop-time chorus), and nothing is struck inside a stop anyway (`settle.tidy`). H7,
    chord completion, the pedal and the repairs share it."""
    stops = sorted((s, e) for s, e, scope in keeps or [] if scope == 'all')
    a, z = start, end
    for s, e in stops:  # stops that hold the chord's start, one after another
        if s - EPS <= a < e - EPS:
            a = e
    for s, e in reversed(stops):  # and those that hold its end
        if s < z - EPS <= e - EPS:
            z = s
    return (a, z) if a < z - EPS else None


def chord_needs(defining, third, level):
    """The pitch classes H7 asks of a chord: its defining tones at settings 3 to 5; at 1 and 2, whose few notes may
    leave a seventh out, the third and the altered tones."""
    return set(defining) if level >= 3 else set(third or defining)


def needed(defining, third, tensions, level):
    """What a chord must sound by H7 and its tension check: `chord_needs`, and in a chord with tensions every written
    one (no allowance there). Cleanup keeps these and completion gives them."""
    return chord_needs(defining, third, level) | set(tensions or ())


def bass_holds(members, start, end, bass, song_bass):
    """H7's bass: the lowest note struck in the chord's first half is its bass, or the song's own bass note there when
    that is one pitch class."""
    half = start + (end - start) / 2
    first = [e for e in members if e['on'] < half - EPS]
    own = {p % 12 for on, p in song_bass if start - EPS <= on < half - EPS}
    return bool(first) and min(first, key=lambda e: e['pitch'])['pitch'] % 12 in {bass} | (
        own if len(own) == 1 else set()
    )


def _place(arr, beat):
    starts = [b['start'] for b in arr['bars']]
    b = arr['bars'][max(0, bisect.bisect_right(starts, beat + EPS) - 1)]
    return [b['n'], round(beat - b['start'] + 1, 3)]


class Reader:
    def __init__(self, arr):
        self.arr = arr
        self.sec = clock_of(arr)
        self.ev = sorted(arr['events'], key=lambda e: (e['on'], e['pitch']))
        for e in self.ev:
            e['_t'] = self.sec(e['on']) + e.get('ms', 0) / 1000
            e['_up'] = e['_t'] + max(0.02, e['hold'])
        ped = sorted(arr.get('pedal') or [], key=lambda p: (p[0], p[1]))
        self.down, start = [], None
        for beat, v in ped:
            t = self.sec(beat)
            if v >= 64 and start is None:
                start = t
            elif v < 64 and start is not None:
                self.down.append((start, t))
                start = None
        if start is not None:
            self.down.append((start, self.sec(arr['length'])))
        self._starts = [a for a, _ in self.down]

    def pedal_at(self, t):
        i = bisect.bisect_right(self._starts, t) - 1
        return self.down[i] if i >= 0 and self.down[i][1] > t else None

    def rings(self, e):
        """When the note stops sounding: its key goes up, or the pedal that holds it then does; a string fades in a few
        seconds anyway."""
        up = e['_up']
        held = self.pedal_at(up)
        return min(held[1] if held else up + 0.05, e['_t'] + max(fade_of(e['pitch']), e['hold']))

    def _own(self, g):
        """settle.own on the arrangement's written tune."""
        from .settle import own

        written = getattr(self, '_written', None)
        if written is None:
            written = self._written = {t['id']: t['pitch'] for t in self.arr.get('tune', [])}
        return own(g, written)

    def groups(self, hand):
        by = collections.OrderedDict()
        for e in self.ev:
            if e['hand'] == hand:
                by.setdefault(e['group'], []).append(e)
        out = []
        for g in by.values():
            keys = {}
            for e in g:
                keys[e['pitch']] = min(keys.get(e['pitch'], 1e9), e['_t'] * 1000)
            ks = sorted(keys)
            t0 = min(keys.values())
            # struck while the pedal is up (or lifting), just before it goes down again
            now = self.pedal_at(t0 / 1000)
            lift = (now is None or now[1] * 1000 < t0 + 30) and any(
                -1 <= a * 1000 - t0 < 100 for a, _ in self._near(t0 / 1000)
            )
            out.append(
                hands.group(
                    t0,
                    ks,
                    roll=any(e.get('roll') for e in g),
                    orn=any(e.get('orn') for e in g),
                    pedal_change=lift,
                    tune=self._own(g),
                    beat=g[0]['on'],
                    times=[keys[k] for k in ks],
                )
            )
            out[-1]['piece'] = any(e.get('piece') for e in g)
        out.sort(key=lambda g: g['t'])
        return out

    def _near(self, t):
        i = bisect.bisect_left(self._starts, t - 0.002)
        return self.down[i : i + 1]


def _res(ok, what, share=None, places=(), worst=None):
    """One check's result. Every place is kept (the repair needs them all); `show` and the round print only the first
    few."""
    places = list(places)
    return {
        'ok': bool(ok),
        'what': what,
        'share': None if share is None else round(share, 4),
        'places': places,
        'count': len(places),
        'worst': worst,
    }


def tune_kept(r):
    """H1: every tune note in its place with one octave shift a row, its doublings true octaves, nothing else in the
    tune's voice, and long notes heard for their length."""
    arr, out = r.arr, {}
    heard = {(e['row'], e.get('motif')) for e in r.ev if e.get('kind') == 'motif' or e.get('voice') == 'motif'}
    wrote = {e['row'] for e in r.ev if e.get('kind') == 'written'}
    # a row's tune given way to the motif it names, which sounds there, or to notes it writes out: they stand in; what
    # sounds nowhere waives nothing, and another motif neither
    instead = {
        x['n']
        for x in arr['rows']
        if x.get('instead') == 'write'
        and x['n'] in wrote
        or x.get('instead') not in (None, 'write')
        and (x['n'], x['instead']) in heard
    }
    by = collections.defaultdict(list)
    for e in r.ev:
        if e['voice'] == 'tune':
            by[(e.get('tune'), round(e['on'], 3))].append(e)
    again = collections.defaultdict(list)
    for e in r.ev:
        again[e['pitch']].append(e)
    used, lost, quick, wrong, cut, long_ = set(), [], [], [], [], 0
    shifts = collections.defaultdict(collections.Counter)
    need = [n for n in arr['tune'] if n['row'] not in instead]
    last = {}
    for a, b in zip(need, need[1:] + [None]):
        last[id(a)] = r.sec(b['on']) if b is not None and b['on'] < a['on'] + a['dur'] + 1 else 1e9
    for n in need:
        key = next((k for k in ((n['id'], round(n['on'] + d, 3)) for d in (0, 0.001, -0.001)) if k in by), None)
        got = by.get(key, [])
        # a breath of the plan may end a note
        stop = min([n['on'] + n['dur']] + [a for a, b, s in arr.get('keeps', []) if s == 'all' and a > n['on'] + EPS])
        length = r.sec(stop) - r.sec(n['on'])
        if not got:
            (quick if length < SHORTEST else lost).append(n)
            continue
        used.add(key)
        top = max(e['pitch'] for e in got)
        if (top - n['pitch']) % 12 or any((top - e['pitch']) not in (0, 12) for e in got):
            wrong.append(n)
        shifts[n['row']][top - n['pitch']] += 1
        if length >= 0.4:
            long_ += 1
            e = max(got, key=lambda e: e['pitch'])
            end = r.rings(e)
            for x in again.get(e['pitch'], []):  # struck again (a run passing over it), it sounds on
                if e['_t'] < x['_t'] <= end + 0.06:
                    end = max(end, r.rings(x))
            by_pedal = r.pedal_at(e['_up'])
            # the pedal holds it through its own end: it sings as long as a string can, as a held key would (the damper
            # is off either way)
            if by_pedal is not None and by_pedal[1] >= r.sec(stop) - 0.06:
                end = max(end, r.sec(stop))
            heard = end - e['_t']
            if heard < min(length * 0.75, length - 0.12) and heard < 0.9 * (last[id(n)] - e['_t']):
                cut.append(n)
    extra = [e for k, g in by.items() for e in g if k not in used]
    mixed = [(row, dict(c)) for row, c in shifts.items() if len(c) > 1]
    places = [_place(arr, n['on']) for n in lost + quick]
    given = [x for x in arr['rows'] if x['n'] in instead]  # and the report names each passage given to a motif
    # of the notes too short to play, those the reading cut short (the song's note was longer: the tune's next note
    # begins under 60 ms after it), and the input's own
    shortened = [n for n in quick if n.get('whole') and r.sec(n['on'] + n['whole']) - r.sec(n['on']) >= SHORTEST]
    out['H1 tune kept'] = _res(
        not lost and len(quick) <= 0.01 * len(need) + 1e-9,
        f'{len(need) - len(lost) - len(quick)} of {len(need)} notes of the tune as read'
        + (
            f' ({len(quick)} under 60 ms left out'
            + (f', {len(shortened)} of them cut short where the next note of the tune begins' if shortened else '')
            + ')'
            if quick
            else ''
        )
        + ''.join(
            f'; bars {x["first"]}-{x["last"]} given to '
            + ('the notes written out' if x['instead'] == 'write' else f'the motif {x["instead"]!r}')
            for x in given
        ),
        (len(lost) + len(quick)) / max(1, len(need)),
        places,
    )
    if quick:
        out['H1 tune kept']['short'] = {'cut': len(shortened), 'input': len(quick) - len(shortened)}
    out['H1 tune right'] = _res(
        not wrong,
        f'{len(wrong)} tune notes with another pitch, or doubled at another interval than the octave',
        None,
        [_place(arr, n['on']) for n in wrong],
    )
    out['H1 nothing added to the tune'] = _res(
        not extra,
        f"{len(extra)} notes in the tune's voice that are none of its notes",
        None,
        [_place(arr, e['on']) for e in extra],
    )
    out['H1 one octave a row'] = _res(
        not mixed,
        f'rows with more than one octave shift: {mixed[:6]}' if mixed else 'one shift a row',
        None,
        [m[0] for m in mixed],
    )
    out['H1 the tune sings'] = _res(
        len(cut) <= 0.02 * max(1, long_),
        f'{len(cut)} of {long_} long tune notes stop before three quarters of their length',
        len(cut) / max(1, long_),
        [_place(arr, n['on']) for n in cut],
    )
    return out


def held_keys(r, width=None):
    """H2 once more on the keys as they are held: at every stroke, what is down in one hand lies in an octave and needs
    no sixth finger."""
    out = {}
    for hand in 'RL':
        ev = sorted((e for e in r.ev if e['hand'] == hand), key=lambda e: e['_t'])
        bad, down = [], []
        for e in ev:
            down = [x for x in down if x['_up'] > e['_t'] + 0.012] + [e]
            ps = {x['pitch'] for x in down}
            if max(ps) - min(ps) > (width or hands.W) or len(ps) > 5:
                bad.append(e)
        if ev:
            out[f'H2 {"right" if hand == "R" else "left"} hand, keys held'] = _res(
                len(bad) <= 0.005 * len(ev),
                f'{len(bad)} of {len(ev)} strokes while the hand holds what it cannot',
                len(bad) / len(ev),
                [_place(r.arr, e['on']) for e in bad],
            )
    return out


def reach(r, level, limits=None):
    """H2: the hand model on performed times (`limits`: new mode's row at the profile's difficulty)."""
    out, demanding = {}, 0
    for hand in 'RL':
        gs = r.groups(hand)
        if not gs:
            continue
        breaks, dem = hands.judge(gs, level, limits=limits)
        demanding += dem
        # the song's own leaps, faster than this setting's hand: told, not counted
        own = sorted({b[1] for b in breaks if b[0] == 'own move'})
        quick = hands.own_speed(gs, level, limits)
        breaks = [b for b in breaks if b[0] != 'own move']
        piece = {g['beat'] for g in gs if g['piece']}
        grips = [b for b in breaks if b[0] in ('keys', 'span', 'roll reach')]
        for name, beats, limit in (
            ('', [g['beat'] for g in gs if not g['piece']], 0.005),
            (' in set pieces', [g['beat'] for g in gs if g['piece']], 0.02),
        ):
            if not beats:
                continue
            inside = set(beats)
            mine = [b for b in breaks if b[1] in inside and b not in grips and ((b[1] in piece) == bool(name))]
            n = len({b[1] for b in mine})
            worst = max((b[2] for b in mine), default=0)
            kinds = dict(collections.Counter(b[0] for b in mine))
            ok = n / len(beats) <= limit + 1e-9 and worst <= (1.2 if not name else 1.6) + 1e-9
            told = (
                f"; the tune itself leaps faster than this setting's hand at {len(own)} place{'s' if len(own) > 1 else ''} (the song's own, not counted)"
                if own and not name
                else ''
            )
            if quick and not name:
                b = min(quick)
                where = _place(r.arr, b)
                told += (
                    f"; the tune itself strikes faster than this setting's hand at {len(quick)} place{'s' if len(quick) > 1 else ''}, "
                    f"the first in bar {where[0]} (the song's own, not counted)"
                )
            out[f'H2 {"right" if hand == "R" else "left"} hand{name}'] = _res(
                ok,
                f'{n} of {len(beats)} attacks break a limit {kinds or ""}'.strip() + told,
                n / len(beats),
                [_place(r.arr, b[1]) + [b[0], round(b[2], 2)] for b in sorted(mine, key=lambda b: -b[2])],
                round(worst, 2),
            )
        out[f'H2 {"right" if hand == "R" else "left"} hand, grips'] = _res(
            not grips, f'{len(grips)} chords no hand can take', None, [_place(r.arr, b[1]) + [b[0]] for b in grips]
        )
    return out, demanding


def arm_pairs(gs, arm):
    """H2a's pairs: each chord stroke (two keys or more, no ornament) that comes less than `arm` ms after the chord
    stroke before it in the same hand, from that one's last key to its own first; a roll coming in is exempt, as in
    the hand model. Single keys between them do not part them. [(its beat, the gap in ms)]."""
    chords = [g for g in gs if len(g['keys']) > 1 and not g['orn']]
    return [
        (b['beat'], b['t'] - a['end'])
        for a, b in zip(chords, chords[1:])
        if not b['roll'] and b['t'] - a['end'] < arm - 1e-6
    ]


def arm_floor(r, level):
    """H2a in new mode, after all timing, across rows and set pieces, the tune's own strokes included: the profile's arm
    limit, never exceeded."""
    from .profile import limits

    arm, out = limits(level)[3], {}
    for hand in 'RL':
        bad = arm_pairs(r.groups(hand), arm)
        out[f'H2a {"right" if hand == "R" else "left"} hand, arm'] = _res(
            not bad,
            f'{len(bad)} chord strokes less than {arm:g} ms after the chord before in this hand',
            None,
            [_place(r.arr, beat) + [round(gap, 1)] for beat, gap in bad],
        )
    return out


def collisions(r):
    """H3: no key struck or held by two notes at once."""
    by, bad = collections.defaultdict(list), []
    for e in r.ev:
        by[e['pitch']].append(e)
    for g in by.values():
        g.sort(key=lambda e: e['_t'])
        for a, b in zip(g, g[1:]):
            if b['_t'] < a['_up'] - 0.004 or b['_t'] - a['_t'] < 0.03:
                bad.append(b)
    return _res(not bad, f'{len(bad)} keys struck while they are down', None, [_place(r.arr, e['on']) for e in bad])


def silence(r):
    """H4: no hole where none is meant, from the first bar to the last, and the protected silences silent: no key, no
    pedal, nothing ringing on."""
    arr, spans = r.arr, sorted((e['_t'], r.rings(e)) for e in r.ev)
    keeps = [(r.sec(a), r.sec(b), a) for a, b, s in arr.get('keeps', []) if s == 'all']
    holes, end = [], 0.0

    def meant(a, b):
        return sum(max(0, min(b, y + 0.12) - max(a, x - 0.12)) for x, y, _ in keeps) >= 0.6 * (b - a)

    for a, b in spans + [(r.sec(arr['length']), 1e9)]:
        if a > end + 0.35 and not meant(end, a) and (end > 0 or a > 0.6):
            holes.append(end)
        end = max(end, b)
    broken = []
    for x, y, beat in keeps:
        if (
            any(x + 0.02 < e['_t'] < y - 0.02 for e in r.ev)
            or any(e['_t'] <= x + 0.02 and r.rings(e) > x + 0.15 for e in r.ev)
            or any(a < y - 0.02 and b > x + 0.12 for a, b in r.down)
        ):
            broken.append(beat)
    return {
        'H4 no hole': _res(
            not holes,
            f'{len(holes)} silences over 0.35 s that nothing asks for',
            None,
            [_place(arr, r.sec.beat(t)) for t in holes],
        ),
        'H4 protected silences': _res(
            not broken, f'{len(keeps) - len(broken)} of {len(keeps)} kept', None, [_place(arr, b) for b in broken]
        ),
    }


def clear_low(ps):
    """Whether struck together these keys stand clear low down: every neighbouring interval at or over its low limit,
    none closer than a fifth below E2 (H5)."""
    ps = sorted(set(ps))
    return not any(a < LOW_LIMIT.get(b - a, 0) or (b - a < 7 and a < 40) for a, b in zip(ps, ps[1:]))


def fade_of(p):
    """How long a string sounds once its key is up and the pedal holds it, in seconds: the treble dies sooner."""
    return 3.0 if p >= 72 else 5.0


def mud(r):
    """H5: close intervals low down, in the left hand's struck groups."""
    by = collections.defaultdict(list)
    for e in r.ev:
        if e['hand'] == 'L':
            by[round(e['on'], 3)].append(e['pitch'])
    low, deep = [], []
    for on, ps in by.items():
        ps = sorted(set(ps))
        if any(a < LOW_LIMIT.get(b - a, 0) for a, b in zip(ps, ps[1:])):
            low.append(on)
        if any(b - a < 7 and a < 40 for a, b in zip(ps, ps[1:])):
            deep.append(on)
    share = len(low) / max(1, len(by))
    return _res(
        share <= 0.01 + 1e-9 and not deep,
        f'{len(low)} of {len(by)} left-hand attacks under their low interval limit, {len(deep)} closer than a fifth below E2',
        share,
        [_place(r.arr, b) for b in sorted(low)],
    )


def clashes(r):
    """H6: a minor second or minor ninth struck with a tune note; and no heap of neighbouring semitones under one pedal."""
    at = collections.defaultdict(list)
    for e in r.ev:
        at[round(e['on'], 3)].append(e)
    n, bad = 0, []
    for on, g in at.items():
        tune = {e['pitch'] for e in g if e['voice'] == 'tune'}
        if not tune:
            continue
        n += 1
        top = max(tune)
        if any(abs(top - e['pitch']) in (1, 13, 25) for e in g if e['voice'] != 'tune'):
            bad.append(on)
    heaps, ringing = [], []
    for e in sorted(r.ev, key=lambda e: e['_t']):
        ringing = [x for x in ringing if x[1] > e['_t'] + 0.2] + [(e['pitch'], r.rings(e))]
        near = {p for p, _ in ringing if abs(p - e['pitch']) <= 5}
        if any(len({p for p in near if lo <= p <= lo + 5}) >= 5 for lo in range(e['pitch'] - 5, e['pitch'] + 1)):
            heaps.append(e['on'])
    return {
        'H6 no semitone against the tune': _res(
            len(bad) / max(1, n) <= 0.01 + 1e-9,
            f'{len(bad)} of {n} tune notes',
            len(bad) / max(1, n),
            [_place(r.arr, b) for b in sorted(bad)],
        ),
        'H6 no heap of semitones': _res(
            not heaps,
            f'{len(heaps)} strokes into five neighbouring semitones that ring together',
            None,
            [_place(r.arr, b) for b in heaps],
        ),
    }


def held(r):
    """H6, second part: a tune note is clashed when, for half its sounding span or more, notes struck before it and
    still sounding (key, then pedal, then fade, as `rings` reads them) lie a semitone or a minor ninth (and octaves)
    away. Per row of four tune notes or more, the share clashed; rows over the old scores' 99 in 100 at most 1 % of
    the rows, plus one. Rows over their 19 in 20 are counted for the soft part."""
    others = sorted((e for e in r.ev if e['kind'] != 'tune'), key=lambda e: e['_t'])
    starts = [e['_t'] for e in others]
    ring = {id(e): r.rings(e) for e in r.ev}
    # how far back a note still sounding may have been struck
    longest = max((ring[id(e)] - e['_t'] for e in others), default=0.0)
    clashed, by_key, by_pedal = set(), set(), set()
    for t in (e for e in r.ev if e['kind'] == 'tune'):
        t0, t1 = t['_t'], max(t['_t'] + 0.02, ring[id(t)])
        spans, key, held_by_pedal = [], False, False
        # struck before it, not with it
        for o in others[bisect.bisect_left(starts, t0 - longest - 1e-6) : bisect.bisect_left(starts, t0)]:
            if round(o['on'], 3) == round(t['on'], 3):
                continue  # written with it: H6's first part judges that
            if abs(t['pitch'] - o['pitch']) in CLASH and ring[id(o)] > t0:
                spans.append((t0, min(t1, ring[id(o)])))
                key = key or o['_up'] > t0  # its key still down when the tune note is struck
                down = r.pedal_at(o['_up'])
                # else it only fades
                held_by_pedal = held_by_pedal or (o['_up'] <= t0 and down is not None and down[1] > t0)
        got, end = 0.0, None
        for a, b in sorted(spans):
            if end is None or a > end:
                got, end = got + b - a, b
            elif b > end:
                got, end = got + b - end, b
        if got >= 0.5 * (t1 - t0) - 1e-9:
            clashed.add(id(t))
            if key:
                by_key.add(id(t))
            elif held_by_pedal:
                by_pedal.add(id(t))
    rows, over95, over99, shares, counted = 0, [], [], [], []
    for x in r.arr['rows']:
        a, b = r.sec(x['start']), r.sec(x['end'])
        mine = [e for e in r.ev if e['kind'] == 'tune' and a - 1e-9 <= e['_t'] < b - 1e-9]
        if len(mine) < 4:
            continue
        rows += 1
        counted += [id(e) for e in mine if id(e) in clashed]
        share = sum(id(e) in clashed for e in mine) / len(mine)
        shares.append([x['first'], round(share, 4)])
        if share > HELD_P95:
            over95.append(x)
        if share > HELD_P99:
            over99.append(x)
    allowed = int(0.01 * rows) + 1
    return (
        _res(
            len(over99) <= allowed,
            f"{len(over99)} of {rows} rows over the old scores' 99 in 100 (at most {allowed})",
            len(over99) / max(1, rows),
            [[x['first'], 1] for x in over99],
        ),
        {
            'rows': rows,
            'over 19 in 20': len(over95),
            'over 99 in 100': len(over99),
            'shares': shares,
            'tune notes clashed': len(counted),
            'by a key held': sum(x in by_key for x in counted),
            'by the pedal only': sum(x in by_pedal for x in counted),
            'by the fade only': sum(x not in by_key and x not in by_pedal for x in counted),
        },
    )


def least_pulse(arr, t):
    """The shortest chord H7 and H9 read at beat t: a quarter, or the pulse t lies in where the bar's pulses are shorter
    (in 6/16, pulses of three sixteenths, every chord of one pulse escaped both checks); a bar's pulses by its meter
    and the division it is written with."""
    from .meter import layout, stated
    from .song import pulses

    starts = [b['start'] for b in arr['bars']]  # the arrangement itself is left as it is
    k = bisect.bisect_right(starts, t + EPS) - 1
    if not arr['bars'] or k < 0:
        return 1.0
    b = arr['bars'][k]
    # a bar without its meter: a quarter, as before
    if not isinstance(b.get('num'), int) or not isinstance(b.get('den'), int):
        return 1.0
    try:
        ps, _ = layout(b['num'], b['den'], stated(b['groups'])) if b.get('groups') else pulses(b['num'], b['den'])
    except ValueError:
        ps, _ = pulses(b['num'], b['den'])
    x = t - b['start']
    return min(1.0, next((d for o, d in ps if o - EPS <= x < o + d - EPS), ps[-1][1]))


def whole_chords(arr):
    """The chords H7 judges. New mode: a piece a row's edge leaves shorter than a pulse is one chord with the rest of it
    in the neighbouring row (`into_next`): a thirteenth pushed half a beat into a phrase's first bar is not asked for
    every tone within that half beat. In legacy mode no chord carries the mark."""
    out = []
    for c in arr['chords']:
        p = out[-1] if out else None
        if (
            p is not None
            and p.get('into_next')
            and min(p['end'] - p['start'], c['end'] - c['start']) < least_pulse(arr, c['start']) - EPS
        ):
            out[-1] = {**p, 'end': c['end'], 'into_next': c.get('into_next', False)}
        else:
            out.append(c)
    return out


def harmony(r):
    """H7: the chord's bass at the bottom in its first half, and its defining tones somewhere: third, seventh or sixth,
    altered tones; at settings 1 and 2, whose few notes may leave a seventh out, the third and the altered tones."""
    arr = r.arr
    free = [(x['start'], x['end']) for x in arr['rows'] if (x.get('tune') or {}).get('set') == 'left' or x.get('piece')]
    song = arr.get('song_bass') or []
    n = bad = m = miss = 0
    places, lost = [], []
    ons = [e['on'] for e in r.ev]
    t_n, t_lost, t_excused, t_bass, t_def = 0, [], [], [], []
    for c in whole_chords(arr):
        pulse = least_pulse(arr, c['start'])
        # a chord whose symbol carries tensions: every one checked, however short, over the span that can be played
        tens = bool(c.get('tensions'))
        span = playable(c['start'], c['end'], arr.get('keeps', []))
        if span is None:
            if tens:  # wholly inside a stop the song keeps: H4's silence stands, named
                t_n += 1
                t_excused.append(
                    _place(arr, c['start'])
                    + [
                        c['symbol'],
                        sorted(set(c['tensions']) | chord_needs(c['defining'], c.get('third'), arr['floridness'])),
                        'inside a stop the song keeps',
                    ]
                )
            continue
        a, z = span
        if not tens and c['end'] - c['start'] < pulse - EPS:
            continue
        # the tune in the left hand, a set piece: its own bass, but every chord still says what it is
        special = any(x - EPS <= c['start'] < y - EPS for x, y in free)
        lo, hi = bisect.bisect_left(ons, a - 0.13), bisect.bisect_left(ons, z - EPS)
        inside = chord_members(r.ev[lo:hi], a, z)
        need = chord_needs(c['defining'], c.get('third'), arr['floridness'])
        if not inside:
            # nothing struck in a tension chord's span: its bass and every tone missing, its defining tones among them,
            # in a row of any kind
            if tens:
                t_n += 1
                t_lost.append(_place(arr, a) + [c['symbol'], sorted(need | set(c['tensions']))])
                t_bass.append(_place(arr, a))
                if need:
                    t_def.append(_place(arr, a))
            else:
                # and in an ordinary chord: its bass (where the row owes one) and its defining tones lacking, counted
                # (such a chord was left out of both counts, and H7 passed it)
                if not special:
                    n += 1
                    bad += 1
                    places.append(_place(arr, a))
                m += 1
                if need:
                    miss += 1
                    lost.append(_place(arr, a) + [c['symbol']])
            continue
        n += 0 if special else 1
        if special and not tens:
            pass
        elif not bass_holds(inside, a, z, c['bass'], song):
            if not special:
                bad += 1
                places.append(_place(arr, a))
            # with no allowance in a tension chord, in a row with the tune in the left hand or a set piece too
            if tens:
                t_bass.append(_place(arr, a))
        m += 1
        # attacks inside the span, the tune's included; a note held over from before the chord is no attack of it
        have = {e['pitch'] % 12 for e in inside}
        if not need <= have:
            miss += 1
            lost.append(_place(arr, a) + [c['symbol']])
        if tens:
            t_n += 1
            over = [e for e in r.ev if e['kind'] == 'tune' and e['on'] < z - EPS and e['on'] + e['dur'] > a + EPS]
            gone = (need | set(c['tensions'])) - have
            low = min([e['pitch'] for e in inside if e['hand'] == 'L' and e['on'] < a + EPS + 0.13] or [36])
            floor = min([e['pitch'] for e in over] or [127])
            # a tension a semitone under a tune note sounding in the chord (H6 stays in force), or no room under a low
            # tune:
            excused = {
                p
                for p in gone - need
                if any((p + 1) % 12 == e['pitch'] % 12 for e in over)
                or not any(q % 12 == p for q in range(max(48, low + 7), floor - 1))
            }
            # the two exemptions are for tensions only, never a defining tone; each named in the report
            if gone - excused:
                t_lost.append(_place(arr, a) + [c['symbol'], sorted(gone - excused)])
                # a defining tone lacking: the repairs give the left hand another figure first
                if (gone - excused) & need:
                    t_def.append(_place(arr, a))
            if excused:
                t_excused.append(_place(arr, a) + [c['symbol'], sorted(excused)])
    off = []
    by = collections.defaultdict(list)
    for e in r.ev:
        if (
            (e.get('piece') or any(x.get('piece') and x['n'] == e['row'] for x in arr['rows']))
            and e['voice'] != 'tune'
            and e.get('kind') not in ('bass', 'run', 'approach')
        ):
            by[(e['hand'], e['group'])].append(e)
    starts = [c['start'] for c in arr['chords']]
    for g in by.values():
        if len({e['pitch'] % 12 for e in g}) < 2:
            continue
        c = arr['chords'][max(0, bisect.bisect_right(starts, g[0]['on'] + EPS) - 1)]
        if any(e['pitch'] % 12 not in set(c.get('pcs') or range(12)) | {c['bass']} for e in g):
            off.append(g[0]['on'])
    out = (
        {}
        if not by
        else {
            'H7 set pieces on their chords': _res(
                not off,
                f'{len(off)} chords of set pieces with notes of another chord',
                None,
                [_place(arr, b) for b in off],
            )
        }
    )
    # the chord and what it lacks, by name
    tens = (
        {}
        if not t_n
        else {
            'H7 tensions': {
                **_res(
                    not t_lost,
                    f'{t_n - len(t_lost)} of {t_n} chords with tensions sound every tone they name'
                    + (
                        f' ({len(t_excused)} excused and named: a tension a semitone under the tune, no room under it, or the '
                        'chord inside a stop the song keeps)'
                        if t_excused
                        else ''
                    ),
                    None,
                    [p[:2] + [p[2], 'lacks ' + ' '.join(PC_NAMES[x] for x in p[3])] for p in t_lost],
                ),
                'excused': t_excused,
                'defining missing': t_def,
            }
        }
    )
    return {
        **out,
        **tens,
        'H7 bass on the chord': _res(
            bad / max(1, n) <= 0.05 + 1e-9 and not t_bass,
            f'{n - bad} of {n} chords'
            + (f'; {len(t_bass)} chords with tensions without their bass (no allowance)' if t_bass else ''),
            bad / max(1, n),
            t_bass + [p for p in places if p not in t_bass],
        ),
        'H7 defining tones': _res(miss / max(1, m) <= 0.10 + 1e-9, f'{m - miss} of {m} chords', miss / max(1, m), lost),
    }


def front(r):
    """H8: the tune louder than everything struck with it but the bass."""
    at = collections.defaultdict(list)
    for e in r.ev:
        at[round(e['on'], 3)].append(e)
    n, under, below = 0, [], []
    for on, g in at.items():
        tune = [e for e in g if e['voice'] == 'tune']
        if not tune:
            continue
        tune += [e for e in g if e['voice'] == 'octave']  # and its doublings (new mode's): one line with it
        rest = [
            e['vel']
            for e in g
            if e['voice'] not in ('tune', 'octave')
            and not (e['voice'] == 'left' and (e.get('kind') in ('bass1', 'bass') or e['pitch'] < 48))
            and e['voice'] != 'motif'
        ]
        if not rest:
            continue
        n += 1
        d = max(e['vel'] for e in tune) - max(rest)
        if d < 6:
            under.append(on)
        if d < 0:
            below.append(on)
    return _res(
        len(under) / max(1, n) <= 0.05 + 1e-9 and not below,
        f'{len(under)} of {n} tune notes less than 6 steps in front, {len(below)} behind',
        len(under) / max(1, n),
        [_place(r.arr, b) for b in sorted(below or under)],
    )


def pedalling(r):
    """H9: no pedal held over two chords of a pulse or longer."""
    arr, bad = r.arr, []
    cs = [c for c in arr['chords'] if c['end'] - c['start'] >= least_pulse(arr, c['start']) - EPS]
    rings = [(r.sec(a), r.sec(b)) for a, b, s in arr.get('keeps', []) if s == 'tune']
    for a, b in zip(cs, cs[1:]):
        if b['start'] > a['end'] + EPS or a['symbol'] == b['symbol']:
            continue
        t = r.sec(b['start'])
        p = r.pedal_at(t - 0.03)
        if p and p[1] > t + 0.12 and not any(x - 0.05 <= t <= y + 0.05 for x, y in rings):
            bad.append(b['start'])
    # what was struck before the change and is caught by the new pedal, though the new chord does not hold it
    old = []
    for a, b in zip(cs, cs[1:]):
        if b['start'] > a['end'] + EPS or a['symbol'] == b['symbol']:
            continue
        t, pcs = r.sec(b['start']), set(b.get('pcs') or range(12)) | {b['bass']}
        for e in r.ev:
            if (
                e['voice'] not in ('tune', 'motif')
                and t - 4 < e['_t'] < t - 0.04
                and e['pitch'] % 12 not in pcs
                and r.rings(e) > t + 0.25
            ):
                old.append(b['start'])
    return {
        'H9 pedal clean': _res(
            not bad, f'{len(bad)} chord changes under one pedal', None, [_place(arr, b) for b in bad]
        ),
        'H9 nothing of the old chord': _res(
            not old,
            f'{len(old)} notes of one chord caught by the pedal of the next',
            None,
            [_place(arr, b) for b in old],
        ),
    }


def outcome(t):
    """What a technique became, by name: with (incomplete) too where what it gave way to was cut down (a hold no note of
    which was left read as played)."""
    cut = t.get('pattern') is False and t['played'] != 'none' and '(' not in t['played']
    return t['played'] + ' (incomplete)' * cut


# the set pieces that play their row's own figure; the others are notes of their own
PLAY_THE_ROW = ('vamp', 'tag_ending')


def gave_way(x, played):
    """{'tune' or 'left': [asked, played, why]} where a row's setting or figure gave way, or where cleanup left too
    little of it for its pattern (played '<name> (incomplete)'); a row with a set piece that plays a figure (vamp)
    included, its figure read from the row itself. Where a row has more than one outcome of a kind (two figures in
    turn, bar by bar), every one that gave way, each with its bars: [[asked, played, why, [bars]],...] (only the
    row's last outcome was read, and a figure that gave way in every bar it asked read as played)."""
    out = {}
    for k in ('tune', 'left'):
        ts = [t for t in played.get((x['n'], k), []) if t['asked'] != t['played']]
        if len(ts) == 1 and 'bars' not in ts[0]:
            out[k] = [ts[0]['asked'], outcome(ts[0])] + ([ts[0]['why']] if ts[0].get('why') else [])
        elif ts:
            out[k] = [[t['asked'], outcome(t), t.get('why'), t.get('bars')] for t in ts]
    left = x.get('left') or {}
    if 'left' not in out and left.get('asked') and left['asked'] != left.get('fig'):
        out['left'] = [left['asked'], left.get('fig')] + ([left['why']] if left.get('why') else [])
    if 'left' not in out and 'full asked' in left:  # the same figure, less full
        out['left'] = [f'{left["fig"]} {left["full asked"]:g}', f'{left["full"]:g}', left['why']]
    return out


def _gave(g):
    """A give-way as a row line shows it: asked>played (why), or what was asked with its mark alone where cleanup broke it
    or no tune sounds; several, each with its bars."""
    if g and isinstance(g[0], list):
        return '; '.join(
            _gave([a, p] + ([w] if w else []))
            + (f' bar{"s" if len(bs) > 1 else ""} {",".join(map(str, bs))}' if bs else '')
            for a, p, w, bs in g
        )
    if g[1] in (f'{g[0]} (incomplete)', f'{g[0]} (no tune here)'):
        return g[1]
    return f'{g[0]}>{g[1]}' + (f' ({g[2]})' if len(g) > 2 else '')


def figures(r):
    """What the soft checks report: by row, attacks a second, octaves, thickness, level; what is hardest; how much the
    parts repeat."""
    arr, rows = r.arr, []
    played = collections.defaultdict(list)  # every outcome of a row's kind, not its last alone
    for t in arr.get('techniques', []):
        played[(t['row'], t['kind'])].append(t)
    heard = set()  # the song's bars that the rows before have played
    for x in arr['rows']:
        ev = [e for e in r.ev if x['start'] - EPS <= e['on'] < x['end'] - EPS]
        sec = max(0.1, r.sec(x['end']) - r.sec(x['start']))
        rh = collections.defaultdict(list)
        for e in ev:
            if e['hand'] == 'R':
                rh[e['group']].append(e['pitch'])
        # a set piece of its own notes plays neither the setting nor the figure its row is filled in with (closing
        # chords read as a setting over a bounce)
        own = x.get('piece') not in (None, *PLAY_THE_ROW)
        left = x.get('left') or {}
        other = left.get('alternate') if not own and x['last'] > x['first'] else None  # (one bar holds one figure)
        gave = {} if own else gave_way(x, played)
        # an ending that plays bars of the song again; bars not played before are the song's own
        bars = range(x['src'], x['src'] + x['last'] - x['first'] + 1) if x.get('src') else ()
        again = x.get('piece') == 'tag_ending' and heard.issuperset(bars)
        heard.update(bars)
        rows.append(
            {
                'row': x['n'] + 1,
                'section': x['section'],
                'bars': [x['first'], x['last']],
                'energy': x['energy'],
                'notes_per_s': round(len(ev) / sec, 1),
                'right_octaves': round(sum(max(g) - min(g) >= 12 for g in rh.values()) / max(1, len(rh)), 2),
                'keys_per_attack': round(len(ev) / max(1, len({(e['hand'], e['group']) for e in ev})), 2),
                'velocity': round(sum(e['vel'] for e in ev) / max(1, len(ev))),
                'low': min((e['pitch'] for e in ev), default=None),
                'high': max((e['pitch'] for e in ev), default=None),
                'tune': 'none' if own else (x.get('tune') or {}).get('set'),
                'left': 'none' if own else left.get('fig'),
                **({'alternate': other} if other not in (None, left.get('fig')) else {}),
                'seconds': round(sec, 1),
                'song_bars': [x['src'], x['src'] + x['last'] - x['first']] if x.get('src') else None,
                'piece': x.get('piece'),
                'added': bool(x.get('insert')) or again,
                'gave way': gave,
            }
        )
    total = max(0.1, r.sec(arr['length']))
    # every run, join and set piece that gave way, named (fall>walk was hidden)
    others = [
        {
            'row': t['row'] + 1,
            'kind': t['kind'],
            'asked': t['asked'],
            'played': outcome(t),
            **({'why': t['why']} if t.get('why') else {}),
        }
        for t in arr.get('techniques', [])
        if t['kind'] in ('fill', 'join', 'piece') and t['asked'] != t['played']
    ]
    return {
        'notes': len(r.ev),
        'seconds': round(total, 1),
        'notes_per_s': round(len(r.ev) / total, 2),
        'rows': rows,
        **({'others': others} if others else {}),
    }


def _root(symbol, transpose=0):
    """The root's pitch class of a chord symbol, read by the plug-in's own parser at concert pitch (any spelling it
    reads, its transposition applied)."""
    from .chords import Chord

    try:
        return Chord(symbol, transpose=transpose).root
    except ValueError:
        s = symbol.strip()
        pc = 'C D EF G A B'.index(s[0].upper()) if s and s[0].upper() in 'CDEFGAB' else 0
        return (pc + (1 if s[1:2] in ('#', '♯') else -1 if s[1:2] in ('b', '♭') else 0) + transpose) % 12


# seconds: two notes that sound together for less are the hand's legato from one key to the next, not a voicing
TOGETHER = 0.08


def grip_ninths(arr, r=None):
    """A soft check: minor ninths between two voices of the accompaniment sounding together in a chord with tensions, on
    the final events as they are played, at every attack inside the chord (a roll's anticipation included), whatever
    group, hand or roll they come from, a note the pedal still holds included (by the written lengths a pedalled note
    had stopped); but a written b9 over a dominant's root, the root taken from the symbol, not from a slash bass."""
    r = r or Reader(arr)
    notes = [e for e in r.ev if e['voice'] not in ('tune', 'motif') and e['kind'] != 'tune']
    rings = {id(e): r.rings(e) for e in notes}
    bad = set()
    for c in arr['chords']:
        if not c.get('tensions'):
            continue
        root = _root(c['symbol'], c.get('transpose', 0))
        pcs = set(c.get('pcs') or [])
        dominant = (root + 4) % 12 in pcs and (root + 10) % 12 in pcs
        b9 = dominant and (root + 1) % 12 in set(c['tensions'])
        a, z = r.sec(c['start'] - 0.13), r.sec(c['end'])
        here = [e for e in notes if e['_t'] < z - EPS and rings[id(e)] > a + EPS]
        for e in here:
            t = e['_t']
            if not (e['on'] >= c['start'] - 0.13 - EPS and e['on'] < c['end'] - EPS):
                continue
            for x in here:
                if (
                    x is e
                    or x['_t'] > t + 1e-4
                    or abs(x['pitch'] - e['pitch']) != 13
                    or b9
                    and min(x['pitch'], e['pitch']) % 12 == root
                ):
                    continue
                if min(rings[id(x)], rings[id(e)]) - t >= TOGETHER:
                    bad.add((tuple(_place(arr, e['on'])), min(x['pitch'], e['pitch']), max(x['pitch'], e['pitch'])))
    return {'strokes': len(bad), 'places': [list(p) for p, _, _ in sorted(bad)][:12]}


def check(arr):
    r = Reader(arr)
    level = arr['floridness']
    hard = dict(tune_kept(r))
    profile_ = None
    if 'settings' in arr:  # new mode: the hand at the profile's difficulty
        from .profile import from_settings, limits

        profile_ = from_settings(arr['settings'])
    h2, demanding = reach(r, level, limits(profile_) if profile_ is not None else None)
    hard.update(h2)
    if profile_ is not None:
        hard.update(arm_floor(r, profile_))  # H2a
    hard.update(held_keys(r, getattr(limits(profile_), 'width', None) if profile_ is not None else None))
    hard['H3 one key, one note'] = collisions(r)
    hard.update(silence(r))
    hard['H5 clear low down'] = mud(r)
    hard.update(clashes(r))
    hard['H6 no clash held against the tune'], held_soft = held(r)
    hard.update(harmony(r))
    hard['H8 the tune in front'] = front(r)
    hard.update(pedalling(r))
    for e in r.ev:
        for k in ('_t', '_up'):
            e.pop(k, None)
    soft = {
        'demanding moves': demanding,
        'held clashes': held_soft,
        'joins': joins.soft(arr),
        'grip ninths': grip_ninths(arr),
    }
    if profile_ is not None:
        soft['resolver'] = [
            _place(arr, x['beat']) + [x['hand'], x['kind'], x['outcome']] for x in arr.get('unresolved', [])
        ]
        from .measures import count, taken, unplayed  # the cards' measures

        soft['card measures'] = count(arr)
        soft['taken'], soft['set refused'] = taken(arr, soft['card measures']), unplayed(arr)
        from .parts import summary  # the song's parts, a line a section and a row

        soft['parts'] = summary(arr)
        soft['colour'] = [{**x, 'place': _place(arr, x['start'])} for x in arr.get('colour', [])]
    r2 = Reader(arr)
    soft.update(figures(r2))
    for e in r2.ev:
        for k in ('_t', '_up'):
            e.pop(k, None)
    from .design import said  # its four answers, and where they are heard

    return {
        'ok': all(v['ok'] for v in hard.values()),
        'hard': hard,
        'soft': soft,
        **({'settings': arr['settings']} if 'settings' in arr else {}),
        **({'design': said(arr)} if 'design' in arr else {}),
    }


ADVICE = {  # each hard check's fault in plain words, and what to change
    'H2a right hand, arm': 'two right-hand chords come closer than the arm moves at this difficulty; give the row fewer inner notes ("inner": 1), '
    'a plainer setting, or a higher difficulty',
    'H2a left hand, arm': 'two left-hand chords come closer than the arm moves at this difficulty; give the row a plainer left hand, or a higher '
    'difficulty',
    'H1 tune kept': 'a tune note is missing; change nothing that writes over the tune there (a fill, a join), or give the row a simpler setting',
    'H1 tune right': 'a tune note has another pitch or a doubling that is not its octave; give the row a setting without doublings (single)',
    'H1 nothing added to the tune': "a note sits in the tune's voice that is not the tune; this is the program's fault, please report it",
    'H1 one octave a row': 'the tune changes octave inside a row; give the row one "octave"',
    'H1 the tune sings': 'a long tune note is cut short; take the run or join away there, or choose a left-hand figure that does not step',
    'H2 right hand': 'the right hand cannot play this at this setting; choose a simpler tune setting, a lower setting, or take the runs away',
    'H2 left hand': 'the left hand cannot play this at this setting; choose a simpler figure (hold, rock, bounce) or a lower setting',
    'H2 right hand in set pieces': 'a set piece (an opening, a cadenza, an ending) is faster than the right hand; take the piece away, or a higher setting',
    'H2 left hand in set pieces': 'a set piece (an opening, a cadenza, an ending) is faster than the left hand; take the piece away, or a higher setting',
    'H2 right hand, grips': 'a right-hand chord is wider than a hand; give the row fewer inner notes ("inner": 1) or a plainer setting',
    'H2 left hand, grips': 'a left-hand chord is wider than a hand; choose a figure with fewer notes, or raise its "low"',
    'H2 right hand, keys held': 'the right hand holds keys it cannot while it plays on; a plainer setting, or no runs there',
    'H2 left hand, keys held': 'the left hand holds keys it cannot while it plays on; a figure with shorter notes',
    'H3 one key, one note': "a key is struck while it is still down; this is the program's fault, please report it",
    'H4 no hole': 'there is a silence nobody asked for; choose a figure that keeps moving there, or take away the fill or join that left it',
    'H4 protected silences': 'a silence the song keeps has notes in it; take away what plays there',
    'H5 clear low down': 'two low notes are too close together and will sound muddy; raise the left hand\'s "low", or choose a figure without close low notes',
    'H6 no semitone against the tune': 'a note rubs a semitone against the tune; the tune an octave higher, the left hand lower, or another figure',
    'H6 no heap of semitones': 'too many neighbouring notes ring together under one pedal; "pedal": "pulse" for the row, or "dry", or no runs there',
    'H6 no clash held against the tune': 'a held note rubs against the tune; "pedal": "pulse", the tune an octave higher, or a figure with shorter notes',
    'H7 bass on the chord': 'a chord does not have its bass at the bottom; choose a figure that strikes the bass on each chord (hold, bounce, rock)',
    'H7 defining tones': 'a chord lacks its third or seventh; choose a figure with fuller chords, or a tune setting with inner notes',
    'H7 tensions': 'a chord with tensions (9, 11, 13) does not sound one; the held figure (hold) gives jazz grips, or the tune an octave higher leaves room',
    'H7 set pieces on their chords': 'an inserted piece plays notes of another chord; give it its chord ("chords")',
    'H8 the tune in front': 'the tune is not louder than what goes with it; lower the row\'s "dyn" for the accompaniment, or a plainer setting',
    'H9 pedal clean': 'one pedal holds two chords; "pedal": "harmony" or "pulse" for the row',
    'H9 nothing of the old chord': 'a note of the chord before rings into the next; "pedal": "pulse", or shorter notes there',
}


SHORT_TUNE = 'the input has tune notes under 60 ms, too short to play: quantise or clean the tune in the file'
CUT_TUNE = (
    'tune notes were cut under 60 ms where the next note of the tune begins (a part whose notes come nearly together, '
    'as a chord spread a little, read as a line): name the part that holds the tune with --tune, or quantise those notes in the file'
)
# why a row's tune setting or left figure gives way, as the row shows it (asked>played (why)): one list for the report
# and SKILL.md
GAVE_WAY = {
    'hand': 'the hand model cannot keep it at this setting and tempo',
    'steps': 'its shape cannot form here',
    'pulses': "no pattern for these bars' pulses",
    'hands': 'the setting of the tune takes both hands, so no figure or run beside it',
    'room': 'the tune leaves it no room, so the tune goes alone',
    'bass': 'the song has no bass line there for it to follow',
    'drums': 'the song has too few drum strokes there for it',
    'join': 'the way into the next row takes its only bar',
    'silence': "the song keeps a silence there, or the band's stop ends the row",
}
MARKS = {
    '(incomplete)': 'cleanup or a join left too little of its pattern, or nothing of it',
    '(no tune here)': 'no tune note sounds in the row (the tune rests there, or the row takes none)',
    '(added)': 'a row the song does not have',
    '(added a-b)': "the song's bars a-b again, as an added ending",
    'set piece <name>': 'the row plays that piece, no setting of the tune and no left-hand figure',
    '<figure> <a>><b>': 'the same figure less full, as its row has "full": b for a',
}
# why a run, a join or a set piece gave way, beyond the rows' reasons
MORE = {
    'end': 'the song ends there, so nothing to join into',
    'slows': 'the row slows by its own time already',
    'left tune': 'the left hand has the tune there',
    'kept': 'the song keeps that silence already',
    'heard': 'every way the idea could go there was heard before',
    'line': 'the part it names has no line of its own there',
    'tune': 'the tune goes on there and holds the hand',
    'pedal': 'semitones want no pedal where a held note wants one',
    'altered': 'over an altered chord the steps lie too close for the pedal',
    'second': 'the song has no second line there to echo',
    'motif': 'the plan names no motif there, or the call has no room for its head',
}
READING = {
    'origins': 'taken from',
    'recognised': 'recognised from the notes, each chord with its margin over the likeliest of another root or kind (under 0.5 is unsure)',
    'unsure': 'unsure',
    'gaps': "gaps where no pitched note is held (the song's pedal not counted)",
    'silent': 'segments with no pitched note (no chord read there)',
}
# the number after a place and what is there: a length in beats, but a recognised chord's margin (recognise.best)
UNITS = {'recognised': 'margin {:g}', 'unsure': 'margin {:g}'}


def _words(v, key=None):
    """What a reader found, in words: lists joined, a place as bar and beat, nothing in Python's own notation."""
    if isinstance(v, dict):
        return '; '.join(f'{READING.get(k, k)}: {_words(x, k)}' for k, x in v.items()) or 'none'
    if isinstance(v, (list, tuple)):
        # a place: bar, beat, what is there
        if len(v) >= 2 and isinstance(v[0], int) and not isinstance(v[0], bool) and isinstance(v[1], (int, float)):
            unit = UNITS.get(key, '{:g} beats')
            return ' '.join(
                [f'bar {v[0]} beat {v[1]:g}']
                + [f'({unit.format(x)})' if isinstance(x, float) else str(x) for x in v[2:]]
            )
        return ', '.join(_words(x, key) for x in v) or 'none'
    return str(v)


def form(rows):
    """The version's form in one line: the song's bars as written, in the order played, and what was added."""
    spans = []
    for x in rows:
        if x.get('added') and x.get('song_bars'):  # an added ending that plays the song's last phrase again
            spans.append(
                f"the {x.get('piece') or 'insert'} (added: the song's bars {x['song_bars'][0]}-{x['song_bars'][1]} again)"
            )
        elif not x.get('song_bars'):
            spans.append(f'the {x.get("piece") or "insert"} (added)')
        elif spans and isinstance(spans[-1], list) and x['song_bars'][0] == spans[-1][1] + 1:
            spans[-1][1] = x['song_bars'][1]
        else:
            spans.append(list(x['song_bars']))
    said, seen = [], []
    for s in spans:
        if isinstance(s, list):
            said.append(f"the song's bars {s[0]}-{s[1]}" + (' again' if s in seen else ''))
            seen.append(s)
        else:
            said.append(s)
    return f'form: {rows[-1]["bars"][1] if rows else 0} bars: ' + ', '.join(said)


STOPS = (
    'versions tried: no further repair',
    'the same plan and faults again',
    'every choice tried',
    'no repair left for',
)


def _wrong(x):
    """What a repair was for, in plain words: the fault of an earlier try, not the name of the check that found it (a
    reader of "H1 the tune sings 7" took it for seven stretches too wide for a hand)."""
    name = re.sub(r'^not kept: ', '', x).split(':')[0]
    if name in ADVICE:
        return ADVICE[name].split(';')[0]
    if re.fullmatch(r'row \d+', name):
        return "the song's own left hand was thinner than the setting asks"
    if name.startswith('floridness'):
        return 'more floridness than the hands can keep'
    return name


def repairs(log, clean=True):
    """The repairs made on the way, counted by what was wrong, with the rows (numbers in plan.json), and how the search
    stopped where it stopped before a version passed."""
    stops = [re.sub(r'^not kept: ', '', x) for x in log if any(s in x for s in STOPS)]
    done = [x for x in log if not any(s in x for s in STOPS)]
    kinds = collections.Counter(map(_wrong, done))
    rows = sorted({int(m) for x in done for m in re.findall(r'\brows? (\d+)', x)})
    return (
        f'repairs on the way: {len(done)}'
        + (
            f', for what was wrong in earlier tries ({"; ".join(f"{k}: {n}" for k, n in kinds.most_common())})'
            if done
            else ''
        )
        + (f', in rows {", ".join(map(str, rows))}' if rows else '')
        + (f'; the search stopped: {stops[-1]}' if stops else '')
        + '; each is listed in report.json under "repairs"'
        + (' (nothing to do: the checks above are the result)' if clean else '')
    )


FROM_SONG = {  # the left hands a row takes from the song, which have no card
    'drums': "the drummer's kick as the bass and snare as a chord",
    'bass': "the song's own bass line",
    'figure': "a figuration of the song's",
    'held': "the song's held chords",
    'quiet': "a quiet figuration of the song's",
    'unison riff': "the song's riff in both hands",
}


def names(rows):
    """What the techniques named in the rows are, from their cards: whoever tells the user of a version has only its
    report."""
    from . import cards

    said = {}
    for x in rows:
        for kind in ('tune', 'left'):
            gave = (x.get('gave way') or {}).get(kind) or []
            gave = gave if gave and isinstance(gave[0], list) else [gave]
            both = [x.get(kind), x.get('alternate') if kind == 'left' else None]
            for how in [*both, *(h for g in gave for h in g[:2])]:
                name = str(how or '').split(':')[0].split(' ')[0]
                if (kind, name) in cards.CARDS:
                    said[kind, name] = cards.card(kind, name)['what']
                elif kind == 'left' and how in FROM_SONG:
                    said[kind, how] = FROM_SONG[how]
    return [
        f'{title}: ' + '; '.join(f'{name}, {what}' for (k, name), what in sorted(said.items()) if k == kind)
        for kind, title in (('tune', 'the tune settings named here'), ('left', 'the left hands named here'))
        if any(k == kind for k, _ in said)
    ]


def where(places, rows):
    """A fault's places in words: bar and beat of this version, and the row (its number in plan.json) they lie in."""
    out = []
    for p in places[:6]:
        if isinstance(p, (list, tuple)) and len(p) >= 2 and isinstance(p[0], int):
            x = next((r for r in rows if 'row' in r and r['bars'][0] <= p[0] <= r['bars'][1]), None)
            out.append(
                f'bar {p[0]} beat {p[1]:g}' + (f' (row {x["row"]})' if x else '') + ''.join(f' {q}' for q in p[2:])
            )
        else:
            out.append(str(p))
    return ', '.join(out) + (f' and {len(places) - 6} more' if len(places) > 6 else '')


def show(report):
    lines = []
    st = report.get('settings')
    if st:  # new mode: each setting, and where it came from
        # 4.999 is band 4
        lines.append(
            'settings: '
            + '; '.join(
                f'{k} {st[k]:{".1f" if abs(round(st[k], 1) - st[k]) < 1e-9 else "g"}} ({st["reasons"].get(k, "")})'
                for k in ('difficulty', 'floridness', 'freedom', 'arc')
            )
            + f'; parts {", ".join(st["parts"]) or "none"}; hand {st["hand"]}; harmony colour {"on" if st["colour"] else "off"}'
            + ("; the song's own form" if st.get('form') == 'own' else '')
        )
    if report.get('design'):
        from .design import lines as words

        lines += words(report['design'])
    for k, v in (report.get('read') or {}).items():  # what was read from the song
        lines.append(f'read: {k}: {_words(v)}')
    for k, v in (report.get('reading') or {}).items():  # and, from MusicXML or MIDI, what the reader found
        if v and k not in ('format', 'text streams'):  # ("notes: none" read as if the file had no notes)
            lines.append(f'read: {k}: {_words(v)}')
    rows = (report.get('soft') or {}).get('rows') or []
    for k, v in report['hard'].items():
        lines.append(
            f'{"ok    " if v["ok"] else "FAULT "} {k}: {v["what"]}'
            + ('' if v['ok'] else f'  at {where(v["places"], rows)}')
        )
        if not v['ok'] and k in ADVICE:
            # the input's own notes too short to play
            short = v.get('short') or {}
            # in plain words
            lines.append(
                '       what to change: '
                + ''.join(f'{x}; ' for x, n in ((CUT_TUNE, short.get('cut')), (SHORT_TUNE, short.get('input'))) if n)
                + ('for any other note missing, ' if short else '')
                + ADVICE[k]
            )
    for w in (report.get('asked') or {}).get('wishes', []):
        lines.append(
            f'asked: {json.dumps(w["wish"], ensure_ascii=False)} -> rows {", ".join(map(str, w["rows"])) or "none"}: {"; ".join(w["taken"]) or "nothing"}'
        )
    if (report.get('asked') or {}).get('locked rows'):
        lines.append(f'locked rows kept as they were: {", ".join(map(str, report["asked"]["locked rows"]))}')
    clean = all(v['ok'] for v in report['hard'].values())
    if report.get('repairs'):
        lines.append(repairs(report['repairs'], clean))
        if not clean:
            # a design's next answers meet the same chord with the same hands; hands a little quicker have time for it
            hard = st['difficulty'] if st else 5
            way = (
                f'A little more difficulty (--difficulty={hard + 0.5:g})'
                if report.get('design') and hard <= 4.5
                else ''
            )
            lines.append(
                'no version tried passed every check: the one with the fewest faults is written. '
                f'{way or "Another seed (--seed=2, 3, ...)"} may pass, '
                'or change the rows the faults name (what to change, above) and build it'
            )
    s = report['soft']
    lines += s.get('parts') or []
    lines += [x for x in (s.get('taken'), s.get('set refused')) if x]
    lines += [
        f'harmony colour, bar {x["place"][0]} beat {x["place"][1]:g}: '
        + (f'{x["original"]} -> {x["effective"]}' if x['made'] else f'{x["original"]} kept ({x["why"]})')
        for x in s.get('colour') or []
    ]
    if st and st['colour'] and not s.get('colour'):
        lines.append(
            'harmony colour: nothing to change: no cadence (V, V7 or IV to I) in the section played most, after the first time it is played'
        )
    lines += [
        f'still too much for one hand: bar {x[0]} beat {x[1]:g}, {"right" if x[2] == "R" else "left"} hand, {x[3]}: {x[4]}'
        for x in s.get('resolver') or []
    ]
    lines.append(
        f'{s["notes"]} notes, {s["seconds"]} s, {s["notes_per_s"]} a second; {s["demanding moves"]} hand jumps of eight semitones or more quicker than '
        'measured pianists make them (this setting allows them: a measure of difficulty, not a fault)'
    )
    if s['rows'] and 'row' in s['rows'][0]:
        lines.append(form(s['rows']))
    lines.append(
        "rows: number in plan.json | bars of this version (the song's own bars in brackets) | section | strength 0-1 | tune setting | left hand | "
        'notes a second | share of right-hand octaves | keys a stroke | mean velocity | lowest-highest note (MIDI). asked>played (why): what the plan '
        'asked gave way: '
        + '; '.join(f'{k}, {v}' for k, v in GAVE_WAY.items())
        + '. Marks: '
        + '; '.join(f'{k} {v}' for k, v in MARKS.items())
    )
    for x in s['rows']:
        gave = x.get('gave way') or {}
        tune = _gave(gave['tune']) if 'tune' in gave else str(x['tune'])
        left = _gave(gave['left']) if 'left' in gave else str(x['left'])
        if x.get('alternate'):
            left = f'{x["left"]}, {x["alternate"]} in turn' + (f': {left}' if 'left' in gave else '')
        if x.get('piece') and x['piece'] not in PLAY_THE_ROW:
            tune, left = 'set piece', x['piece']
        own = (
            (
                f'(added {x["song_bars"][0]}-{x["song_bars"][1]})'
                if x.get('added')
                else f'({x["song_bars"][0]}-{x["song_bars"][1]})'
            )
            if x.get('song_bars')
            else '(added)'
        )
        lines.append(
            f'  row {x.get("row", ""):>3} bars {x["bars"][0]:3d}-{x["bars"][1]:3d} {own:9s} {str(x["section"])[:14]:14s} E{x["energy"]:.2f} {tune:8s} {left:8s} '
            f'{x["notes_per_s"]:5.1f}/s octaves {x["right_octaves"]:.2f} keys {x["keys_per_attack"]:.2f} vel {x["velocity"]:3d} {x["low"]}-{x["high"]}'
        )
    lines += names(s['rows'])
    if s.get('others'):
        lines.append(
            'runs, joins and set pieces that gave way: '
            + '; '.join(
                f'row {o["row"]} {o["kind"]} {_gave([o["asked"], o["played"]] + ([o["why"]] if o.get("why") else []))}'
                for o in s['others']
            )
            + ". Beyond the rows' reasons: "
            + '; '.join(f'{k}, {v}' for k, v in MORE.items())
        )
    return '\n'.join(lines)


def text(report, arr):
    """The report in plain words, as report.txt holds it and the command prints it: the checks, what to change, what was
    asked, the rows, and what was asked for but not given."""
    return (
        show(report)
        + (f'\nscore: {report["score"]}' if report.get('score') else '')
        + ''.join(f'\nasked for, not given: {x}' for x in arr.get('missing', []))
        + '\n'
    )
