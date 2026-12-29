"""After the figures are laid: one key struck once, nothing in a protected silence, no rub against the tune, and each
hand relieved of what it cannot do, the least important note first. The tune and a chord's first bass stay."""

import bisect
import collections

from . import hands
from .song import EPS

MARGIN = 1.05


def tidy(en):
    f = en.f
    keeps = [(a, b) for a, b, s in f.keeps if s == 'all']
    out = []
    for e in en.ev:
        if any(a - EPS <= e['on'] < b - EPS for a, b in keeps) and e['voice'] != 'tune':
            continue
        for a, b in keeps:
            if e['on'] < a - EPS < e['on'] + e['dur'] - EPS:
                e['dur'] = round(a - e['on'], 6)
        if (
            e['voice'] != 'tune'
            and e['dur'] < 0.3
            and any(abs(e['on'] + e['dur'] - a) < EPS for a, _ in keeps)
            and e['kind'] not in ('bass1', 'written', 'hit')
            and not e.get('pair')
            and not _only_needed(en, e)
        ):
            continue  # no stroke that the stop swallows at once (a hit's pair stays, and a chord's only needed tone)
        if e['on'] >= f.length - EPS:
            continue
        e['dur'] = min(e['dur'], f.length - e['on'])
        if e['voice'] not in ('tune', 'motif') and e['kind'] != 'written':  # nothing of one chord rings into the next
            c = f.chord_at(e['on'])
            _, d = en.pulse(e['on'])
            # a pickup's notes belong to the chord they lead to; a note of neither ends with its own (H9: a third under
            # the tune's pickup rang on into the next chord)
            if c.end - e['on'] <= 0.55 * d and e['pitch'] % 12 not in c.all:
                nxt = f.chord_at(c.end + EPS)
                if e['pitch'] % 12 in nxt.all:
                    c = nxt
            if e['on'] + e['dur'] > c.end + EPS:
                e['dur'] = round(max(0.05, c.end - e['on']), 6)
        out.append(e)
    # one gesture a hand and place: what starts together is one group (a roll keeps its own)
    first = {}
    for e in out:
        if not e.get('roll'):
            k = (e['hand'], round(e['on'], 4))
            e['group'] = first.setdefault(k, e['group'])
    out.sort(key=lambda e: (e['on'], -e['prio'], e['pitch']))
    at, kept = {}, []
    for e in out:
        k = (round(e['on'], 4), e['pitch'])
        if k in at:
            twin = at[k]
            twin['dur'] = max(twin['dur'], e['dur'])
            continue
        at[k] = e
        kept.append(e)
    # against the tune struck with it, or sounding: a minor second or ninth goes
    tune = [e for e in kept if e['voice'] == 'tune' and e['kind'] == 'tune']
    starts = [e['on'] for e in tune]
    clean = []
    for e in kept:
        if e['voice'] in ('right', 'left') and e['kind'] != 'written':
            i = bisect.bisect_right(starts, e['on'] + EPS) - 1
            now = [t for t in tune[max(0, i - 1) : i + 1] if t['on'] - EPS <= e['on'] < t['on'] + t['dur'] - EPS]
            if e['kind'] in ('mid', 'inner', 'again', 'approach', 'up', 'second', 'counter') and any(
                abs(t['pitch'] - e['pitch']) in (1, 13) for t in now
            ):
                continue
            if e['kind'] != 'bass1' and any(
                abs(t['pitch'] - e['pitch']) in (1, 13, 25) and abs(t['on'] - e['on']) < 1e-3 for t in now
            ):
                partner = any(
                    x is not e
                    and x['hand'] == e['hand']
                    and abs(x['on'] - e['on']) < 1e-3
                    and abs(x['pitch'] - e['pitch']) in (12, 24)
                    for x in kept
                )
                if partner:  # one of an octave: the doubling is left out, the other stays as it is
                    continue
                # a step of the bass takes a chord tone there instead, one its hand does not strike there already
                c = en.f.chord_at(e['on'])
                taken = {
                    x['pitch'] for x in kept if x is not e and x['hand'] == e['hand'] and abs(x['on'] - e['on']) < 1e-3
                }
                p = (
                    min(
                        (
                            q
                            for q in range(e['pitch'] - 4, e['pitch'] + 5)
                            if q % 12 in c.core
                            and q not in taken
                            and not any(abs(t['pitch'] - q) in (1, 13, 25) for t in now)
                        ),
                        key=lambda q: (abs(q - e['pitch']), q),
                        default=None,
                    )
                    if e['kind'] == 'bass'
                    else None
                )
                if p is None:
                    continue
                e['pitch'] = p
        clean.append(e)
    en.ev[:] = clean
    cut_repeats(en.ev)


def cut_repeats(ev):
    """A key struck again ends the note that held it."""
    by = collections.defaultdict(list)
    for e in ev:
        by[e['pitch']].append(e)
    for g in by.values():
        g.sort(key=lambda e: e['on'])
        for a, b in zip(g, g[1:]):
            if a['on'] + a['dur'] > b['on'] - EPS:
                a['dur'] = round(max(0.02, b['on'] - a['on']), 6)


def one_key_a_roll(ev):
    """A rolled chord strikes each of its keys once. A step that moves a clashing note to the nearest tone of its chord
    can put it on a key its roll has already: they are one note then, the tune's where one of them is, to the end of the
    longest."""
    rolls, gone = collections.defaultdict(list), set()
    for e in ev:
        if e.get('roll'):
            rolls[e['hand'], e['group'], e['pitch']].append(e)
    for es in rolls.values():
        if len(es) > 1:
            keep = next((e for e in es if e['kind'] == 'tune'), min(es, key=lambda e: e['on']))
            keep['dur'] = round(max(e['on'] + e['dur'] for e in es) - keep['on'], 6)
            gone |= {id(e) for e in es if e is not keep}
    if gone:
        ev[:] = [e for e in ev if id(e) not in gone]


def build(en, hand, changes, events=None, ms=False):
    """The hand's groups for the model, in order, each with the events it came from; `events` in place of `en.ev` (the
    resolver's trials), `ms` adding each event's timing offset (after performance timing)."""
    by = collections.OrderedDict()
    for e in sorted(
        (e for e in (en.ev if events is None else events) if e['hand'] == hand), key=lambda e: (e['on'], e['pitch'])
    ):
        by.setdefault(e['group'], []).append(e)
    out = []
    for g in by.values():
        keys = {}
        for e in g:
            t = en.sec(e['on']) * 1000 + (e['ms'] if ms else 0)
            keys[e['pitch']] = min(keys.get(e['pitch'], t), t) if ms else t
        ks = sorted(keys)
        on = min(e['on'] for e in g)
        i = bisect.bisect_left(changes, on - 1e-4)
        change = i < len(changes) and abs(changes[i] - on) < 1e-3
        out.append(
            (
                hands.group(
                    0,
                    ks,
                    roll=any(e.get('roll') for e in g),
                    orn=any(e.get('orn') for e in g),
                    pedal_change=change,
                    tune=own(g, en.f.tune_pitch),
                    beat=on,
                    times=[keys[k] for k in ks],
                ),
                g,
            )
        )
    out.sort(key=lambda x: x[0]['t'])
    return out


def own(g, written):
    """A group of the tune's own notes only: ('own', how far the plan moved them), so that two such groups in a row with
    the same move are the song's own interval (hands.judge); False for any group with something the arrangement
    added."""
    if not all(e['kind'] == 'tune' for e in g):
        return False
    moves = {e['pitch'] - written[e['tune']] for e in g if e.get('tune') in written}
    return ('own', moves.pop()) if len(moves) == 1 and all(e.get('tune') in written for e in g) else True


def top(g):
    return max(e['prio'] for e in g)


def lighten(g, en=None):
    """Take the least important note out of a chord; None when only the tune or the first bass is left. A chord's only
    note of a tone H7 needs goes last (a rolled G7 at 1 lost its third, the top key, before its seventh)."""
    order = sorted(
        g,
        key=lambda e: (
            en is not None and _only_needed(en, e),
            e['prio'],
            -abs(e['pitch'] - max(g, key=lambda x: x['prio'])['pitch']),
        ),
    )
    return order[0] if len(g) > 1 and order[0]['prio'] < 90 else None


def grips(en):
    """Chords no hand can take lose notes until it can."""
    gone = set()
    by = collections.defaultdict(list)
    for e in en.ev:
        by[(e['hand'], e['group'])].append(e)
    reach = en.limits[6]
    for g in by.values():
        roll = any(e.get('roll') for e in g)
        while True:
            ps = [e['pitch'] for e in g]
            # a profile's hand
            if len(g) <= 5 and max(ps) - min(ps) <= (reach if roll else getattr(en.limits, 'width', 12)):
                break
            x = lighten(g)
            if x is None:
                break
            g.remove(x)
            gone.add(id(x))
    en.ev[:] = [e for e in en.ev if id(e) not in gone]
    return len(gone)


def relieve(en, hand, changes):
    """Run the hand model with the planning margin and take away, round by round, what breaks it."""
    total = collections.Counter()
    for _ in range(60):
        gs = build(en, hand, changes)
        breaks, _dem = hands.judge([g for g, _ in gs], en.level, MARGIN, limits=en.limits)
        # the song's own leap: nothing of the arrangement's to take away
        breaks = [b for b in breaks if b[0] != 'own move']
        if not breaks:
            break
        where = {}
        for i, (g, _) in enumerate(gs):
            where.setdefault(g['beat'], i)
        gone, touched = set(), set()
        for kind, beat, ratio in sorted(breaks, key=lambda b: -b[2]):
            i = where[beat]
            if i in touched or i - 1 in touched or i + 1 in touched:
                continue
            victim = victims(en, gs, i, kind, touched)
            if victim:
                for e in victim:
                    gone.add(id(e))
                total[kind] += 1
                touched.add(i)
        if not gone:
            break
        en.ev[:] = [e for e in en.ev if id(e) not in gone]
    return total


def victims(en, gs, i, kind, touched=None):
    """Today's relief for one break at group i of `gs` (the hand's [(group, events)]): what it takes away, or None;
    `touched` gets the groups a rate break takes in. The staged resolver's last stage asks it too, its protected
    events kept."""
    touched = set() if touched is None else touched
    here = gs[i][1]
    before = gs[i - 1][1] if i else None
    victim = None
    if kind in ('keys', 'span', 'roll reach', 'roll step', 'roll hold'):
        x = lighten(here, en)
        victim = [x] if x is not None else None
    elif kind == 'rate':
        t0 = gs[i][0]['t']
        window = [k for k in range(i, len(gs)) if gs[k][0]['t'] < t0 + 1015]
        k = min(window, key=lambda k: (top(gs[k][1]), en.weight(gs[k][0]['beat']), k))
        if top(gs[k][1]) < 85:
            victim = list(gs[k][1])
            touched.add(k)
        else:  # only the tune and first basses are left: the tune goes through this stretch alone
            victim = [
                e for k in window for e in gs[k][1] if e['kind'] not in ('tune', 'bass1', 'written') and e['prio'] < 90
            ]
            touched |= set(window)
    else:  # a chord's only stroke of a tone H7 needs weighs more
        worth = lambda g: top(g) + (40 if any(_only_needed(en, e) for e in g) else 0)
        a, b = (before, here) if before and worth(before) < worth(here) else (here, before)
        # a is the less important of the two
        if a is not None and top(a) < 60:
            victim = list(a)
            runs = {e.get('run') for e in a if e['kind'] == 'run' and e.get('run')}
            if runs:
                whole = sorted((e for e in en.ev if e.get('run') in runs), key=lambda e: e['on'])
                if whole and a[0] is not whole[0] and a[0] is not whole[-1]:
                    victim = whole
        elif a is not None:
            x = lighten(a, en) or (lighten(b, en) if b else None)
            victim = [x] if x is not None else None
            if kind == 'arm' and x is not None:
                victim = [e for e in (a if x in a else b) if e['prio'] < 90]
    return victim


CHORD_TONES = ('mid', 'inner', 'again', 'approach', 'up')  # up: the up strokes of a strummed part
CLASH = (1, 13, 25, 37)


def _ringing_heap(pitches, q):
    """Whether q would make five neighbouring semitones among those that ring together (H6's heap rule)."""
    near = {p for p in pitches if abs(p - q) <= 5} | {q}
    return any(len({p for p in near if lo <= p <= lo + 5}) >= 5 for lo in range(q - 5, q + 1))


def sounding_end(en, changes):
    """When a note stops sounding, as far as the writing can tell, read from the pedal the performance will make of
    these changes (`perform.pedal`: its lifts at the changes, the strokes' early lifts, dry rows and places,
    protected silences): the note's written end where the pedal is up then, else the first lift after it. A key held
    over a change is caught again by the next pedal, as at the piano. Returns a function of an event."""
    from .perform import pedal

    ped = pedal(en, changes, {})
    beats, values = [b for b, _ in ped], [v for _, v in ped]
    lifts = [b for b, v in ped if v < 64]
    length = en.f.length

    def end(e):
        k = e['on'] + e['dur']
        i = bisect.bisect_right(beats, k + EPS) - 1
        if i < 0 or values[i] < 64:
            return k
        j = bisect.bisect_left(lifts, k - EPS)
        return lifts[j] if j < len(lifts) else length

    return end


def clear_clashes(en, changes):
    """After hand relief: a chord tone that a tune note struck while it still sounds would rub, a semitone or a minor
    ninth (and octaves) away, for half of that note or more, takes the nearest tone of the chord's core within four
    semitones that fits every limit the other rules keep; with none, it goes, unless it gives a pitch class H7 needs
    that nothing else in the chord gives, or the chord's bass. A tune note's lower octave that a later tune note
    would rub against in the same way goes, unless it is the chord's bass. How long a note sounds is read from the
    pedal the performance will make of `changes` (those it keeps; `sounding_end`). Bars in `en.stand_down` are left
    alone (make.arranged). Returns the undo log."""
    from .check import bass_holds, chord_members, needed, LOW_LIMIT
    from .growing import room

    f = en.f
    level = en.level
    reach = en.limits[6]
    song_bass = [(n.on, n.pitch) for n in f.bass]
    down = getattr(en, 'stand_down', set())
    end = sounding_end(en, changes)
    sounds = {id(x): end(x) for x in en.ev}
    tune = sorted((e for e in en.ev if e['kind'] == 'tune'), key=lambda e: e['on'])
    starts = [t['on'] for t in tune]
    log = []  # (event, old pitch or None when it went)
    gone = set()

    def live():
        return [x for x in en.ev if id(x) not in gone]

    def rubs(e, p):
        """A tune note struck while e sounds, a clash away from pitch p, for half its own sounding or more."""
        end = sounds[id(e)]
        for t in tune[bisect.bisect_right(starts, e['on'] + EPS) :]:
            if t['on'] >= end - EPS:
                break
            if e.get('open') and t['dur'] < 0.5 - EPS:  # a note that only passes over a chord opened from its bass
                continue
            if (
                abs(t['pitch'] - p) in CLASH
                and min(end, sounds[id(t)]) - t['on'] >= 0.5 * (sounds[id(t)] - t['on']) - EPS
            ):
                return True
        return False

    def bass_without(e, c):
        """Whether the chord keeps its bass in its first half when e goes (true also where it had none to keep)."""
        members = chord_members(live(), c.start, c.end)
        return not bass_holds(members, c.start, c.end, c.bass, song_bass) or bass_holds(
            [x for x in members if x is not e], c.start, c.end, c.bass, song_bass
        )

    for e in sorted(en.ev, key=lambda e: (e['on'], e['pitch'])):
        if id(e) in gone or (down and f.bar_at(e['on']).n in down):
            continue
        c = f.chord_at(e['on'])
        # the lower octave of the tune: no later tune note may rub against it
        if e['kind'] == 'octave' and e['voice'] == 'tune':
            if rubs(e, e['pitch']) and bass_without(e, c):
                gone.add(id(e))
                log.append((e, None))
            continue
        if e['kind'] not in CHORD_TONES or e['voice'] == 'tune' or not rubs(e, e['pitch']):
            continue
        now = live()
        members = chord_members([x for x in now if x is not e], c.start, c.end)
        if e['pitch'] % 12 in needed(c.defining, c.third, c.tensions, level) and not any(
            x['pitch'] % 12 == e['pitch'] % 12 for x in members
        ):
            continue  # the only note of a tone H7 needs stays
        sounding = [t for t in tune if t['on'] <= e['on'] + EPS < sounds[id(t)] - EPS]
        here = [x for x in now if abs(x['on'] - e['on']) < EPS and x is not e]
        group = [x for x in now if x['hand'] == e['hand'] and x['group'] == e['group'] and x is not e]
        roll = e.get('roll') or any(x.get('roll') for x in group)
        a, b = e['on'], sounds[id(e)]
        ring = [x['pitch'] for x in now if x is not e and x['on'] < b - EPS and sounds[id(x)] > a + EPS]
        bass_ok = bass_holds(chord_members(now, c.start, c.end), c.start, c.end, c.bass, song_bass)
        # a note that rings into the next chord holds a tone of it too (H9)
        later = [
            set(c2.pcs) | {c2.bass}
            for c2 in f.chords
            if c.start + EPS < c2.start < b - EPS and en.sec(b) > en.sec(c2.start) + 0.25
        ]
        best = None
        for q in sorted(range(e['pitch'] - 4, e['pitch'] + 5), key=lambda q: (abs(q - e['pitch']), q)):
            if (
                q == e['pitch']
                or q % 12 not in c.core
                or any(x['pitch'] == q for x in here)
                or any(q % 12 not in s for s in later)
            ):
                continue
            if rubs(e, q) or any(abs(t['pitch'] - q) in CLASH for t in sounding):
                continue
            ps = sorted([x['pitch'] for x in group] + [q])
            if (
                len(ps) > 5
                or ps[-1] - ps[0] > (reach if roll else 12)
                or (group and q < min(x['pitch'] for x in group))
            ):
                continue
            if e['hand'] == 'L':  # the low limits at the onset and in the whole chord, rolled or not
                onset = sorted({x['pitch'] for x in here if x['hand'] == 'L'} | {q})
                whole = sorted({x['pitch'] for x in group} | {q})
                if any(
                    lo < LOW_LIMIT.get(hi - lo, 0) or (hi - lo < 7 and lo < 40)
                    for ps2 in (onset, whole)
                    for lo, hi in zip(ps2, ps2[1:])
                ):
                    continue
            if _ringing_heap(ring, q) or e.get('open') and any(abs(q - x) < room(min(q, x)) for x in ring):
                continue
            old = e['pitch']
            e['pitch'] = q
            keeps_bass = bass_holds(chord_members(live(), c.start, c.end), c.start, c.end, c.bass, song_bass)
            e['pitch'] = old
            if bass_ok and not keeps_bass:
                continue
            best = q
            break
        if best is not None:
            log.append((e, e['pitch']))
            e['pitch'] = best
        elif bass_without(e, c):
            gone.add(id(e))
            log.append((e, None))
    if gone:
        en.ev[:] = [x for x in en.ev if id(x) not in gone]
    return log


def _too_many(gs, i, rate):
    """New mode: whether some second that holds the stroke `i` has more strokes of the hand than its model allows, as
    `hands.judge` counts them with the planning margin: four strokes either side do not show it all (a first player's
    hand has five in a second: the sixth must not slip through)."""
    ts = [g['t'] for g, _ in gs]
    return any(
        bisect.bisect_left(ts, ts[k] + 1015 - 1e-3) - k > rate
        for k in range(bisect.bisect_right(ts, ts[i] - 1015 + 1e-3), i + 1)
    )


def _of_its_own(en, c, pc):
    """New mode: a tone no stroke can take back is one of the left hand's own, at the first beat of the chord that hand
    has time for, else at the first half beat, under the right hand and the tune (a third under the tune's sixth
    stroke in a second, where a first player's hand has five, and in a chord of the left hand too near the next bass;
    alone, a beat before that chord, it can be played)."""
    over = [
        e['pitch']
        for e in en.ev
        if (e['hand'] == 'R' or e['voice'] == 'tune') and e['on'] < c.end - EPS and e['on'] + e['dur'] > c.start + EPS
    ]
    q = next((q for q in range(min(62, min(over or [72]) - 2), 47, -1) if q % 12 == pc), None)
    if q is None:
        return False
    _, d = en.pulse(c.start)
    left, was = [e for e in en.ev if e['hand'] == 'L'], en.row
    beats = list(en.grid(c.start + 0.3 * d, c.end, 1))
    en.row = en.f.row_at(c.start)
    try:
        for t in beats + [t for t in en.grid(c.start + 0.3 * d, c.end, 2) if all(abs(t - b) > EPS for b in beats)]:
            if (
                en._taken('L', t)
                or en.f.protected(t, scope='all')
                or any(
                    abs(e['on'] - t) < 2 and en.ms(min(e['on'], t), max(e['on'], t)) < en.limits[3] * 1.015
                    for e in left
                )
            ):
                continue
            before = en._near('L', t)
            end = min([c.end, *(a for a, _, s in en.f.keeps if s == 'all' and a > t + EPS)])  # not into a stop
            if end - t < 0.3:
                continue
            added = en.put('L', 'left', t, end - t, q, en.row.left.get('off', 0) - 19, 'mid')
            if added is not None and not en._worse('L', t, before):
                added['tech'] = 'complete'
                return True
            if added is not None:
                en._drop(added)
    finally:
        en.row = was
    return False


def give_back(en, changes, held):
    """A chord whose needed tone (H7) the hand gave up gets it back where the hand can take it: into a stroke of the
    left hand in the chord, within its octave and clear of the low limits, else under a tune note in the right hand;
    each place tried by the hand model on the strokes around it, and kept only if they hold. Nothing is moved, and a
    tone with no such place stays out; in new mode it is a stroke of the left hand's own first, where that hand has
    time for one (`_of_its_own`)."""
    from .check import CLASH, chord_members, clear_low

    now = coverage(en)
    MARGIN = 1.05
    for c in en.f.chords:
        lost = sorted(held.get(round(c.start, 4), frozenset()) - now.get(round(c.start, 4), frozenset()))
        for pc in lost:
            here = [e for e in en.ev if c.start - EPS <= e['on'] < c.end - EPS]
            if pc in {e['pitch'] % 12 for e in chord_members(en.ev, c.start, c.end)}:
                continue
            tune = [
                e
                for e in en.ev
                if e['voice'] == 'tune' and e['on'] < c.end - EPS and e['on'] + e['dur'] > c.start + EPS
            ]
            tries = []
            for hand in ('L', 'R'):
                groups = collections.OrderedDict()
                for e in here:
                    if e['hand'] == hand and (hand == 'L' or e['kind'] == 'tune'):
                        groups.setdefault(e['group'], []).append(e)
                for g in groups.values():
                    ps = sorted(e['pitch'] for e in g)
                    if hand == 'L':
                        options = [
                            q
                            for q in range(ps[0] + 1, ps[0] + 13)
                            if q % 12 == pc and q not in ps and clear_low(ps + [q])
                        ]
                    else:
                        top = max(ps)
                        options = [q for q in range(top - 9, top - 2) if q % 12 == pc and q >= 52]
                    for q in options:
                        sounding = [t['pitch'] for t in tune if t['on'] <= g[0]['on'] + EPS < t['on'] + t['dur']]
                        if any(abs(q - m) in CLASH for m in sounding) or (
                            hand == 'L' and sounding and q >= min(sounding) - 1
                        ):
                            continue
                        tries.append((hand, g, q))
            for hand, g, q in tries:
                base = g[0]
                kind = 'mid' if hand == 'L' else 'inner'
                e = {
                    **{k: v for k, v in base.items() if k not in ('pitch', 'kind', 'prio', 'tune', 'roll', 'orn')},
                    'pitch': q,
                    'kind': kind,
                    'prio': 35 if hand == 'L' else 30,
                    'voice': 'left' if hand == 'L' else 'right',
                    'tech': 'complete',
                    'off': base.get('off', 0) - 12,
                }
                en.ev.append(e)
                gs = build(en, hand, changes)
                i = next((k for k, (gg, evs) in enumerate(gs) if any(x is e for x in evs)), None)
                window = [gg for gg, _ in gs[max(0, i - 4) : i + 5]] if i is not None else []
                if (
                    window
                    and not any(
                        c.start - 2 <= beat <= c.end + EPS
                        for k2, beat, _ in hands.judge(window, en.level, MARGIN, limits=en.limits)[0]
                        if k2 != 'own move'
                    )
                    and not (hasattr(en.level, 'settings') and _too_many(gs, i, en.limits[0]))
                ):
                    break
                en.ev.remove(e)
            else:
                if hasattr(en.level, 'settings'):
                    _of_its_own(en, c, pc)


def _relieve_again(en, changes):
    for h, got in _relief(en, changes).items():
        for k, v in got.items():
            en.relieved[h][k] = en.relieved[h].get(k, 0) + v
    cut_repeats(en.ev)


def _relief(en, changes):
    """{hand: {what: how many times}}: today's relief, or in new mode the staged resolver."""
    if hasattr(en.level, 'settings'):
        from . import resolve

        return resolve.run(en, changes)
    return {h: dict(relieve(en, h, changes)) for h in 'RL'}


def coverage(en):
    """{chord start: the pitch classes H7 needs of it that are struck in it, a chord's written tensions among them} for
    the chords H7 looks at."""
    from .check import chord_members, needed

    out = {}
    for c in en.f.chords:
        members = chord_members(en.ev, c.start, c.end)
        if members:
            out[round(c.start, 4)] = needed(c.defining, c.third, c.tensions, en.level) & {
                x['pitch'] % 12 for x in members
            }
    return out


def settle(en):
    from .perform import pedal_changes, spared

    tidy(en)
    grips(en)
    changes = pedal_changes(en.f, en)
    held = coverage(en)
    en.relieved = _relief(en, changes)
    if hasattr(en.level, 'settings'):  # new mode: no tone left over a tune note whose copy above went
        from .borrow import uncovered

        uncovered(en)
    cut_repeats(en.ev)
    give_back(en, changes, held)
    before = coverage(en)
    snap = [(e, e['pitch'], e['dur']) for e in en.ev]
    if (
        not getattr(en, 'trial', False)
        and getattr(en, 'stand_down', None) != 'all'
        and clear_clashes(en, spared(en, changes))
    ):
        _relieve_again(en, changes)
        after = coverage(en)
        lost = [
            c
            for c in en.f.chords
            if before.get(round(c.start, 4), frozenset()) - after.get(round(c.start, 4), frozenset())
        ]
        if lost:  # a chord that lost a tone H7 needs that it had is put back as it was before the pass
            spans = [(c.start - 0.13, c.end) for c in lost]
            ids = {id(x) for x in en.ev}
            for e, p, d in snap:
                if any(a - EPS <= e['on'] < b - EPS for a, b in spans):
                    e['pitch'], e['dur'] = p, d
                    if id(e) not in ids:
                        en.ev.append(e)
            _relieve_again(en, changes)
    clear_ninths(en)
    breaths_keep_the_bass(en)
    one_key_a_roll(en.ev)
    en.ev.sort(key=lambda e: (e['on'], e['pitch']))
    return en.ev


def clear_ninths(en):
    """In a chord with tensions no minor ninth between two voices of the accompaniment that sound together, whatever
    hand, group or roll they come from (a written b9 over a dominant's root excepted). The right hand's notes are
    laid before the left's grips, so neither sees the other: here, on what cleanup left, the lighter of the two moves
    to the nearest tone of its chord within four semitones that makes no minor ninth and no clash with the tune, its
    hand's chord still within its reach; a chord's only needed tone stays and its partner moves; with no such tone
    the lighter goes, unless the chord needs it."""
    from .check import chord_needs

    reach = en.limits[6]
    for c in en.f.chords:
        if not c.tensions:
            continue
        dominant = (c.root + 4) % 12 in c.pcs and (c.root + 10) % 12 in c.pcs
        b9 = dominant and (c.root + 1) % 12 in c.tensions
        ok = lambda lo, hi: hi - lo != 13 or (b9 and lo % 12 == c.root)
        tones = set(c.core) | set(c.tensions)
        for t in sorted(
            {e['on'] for e in en.ev if c.start - 0.13 <= e['on'] < c.end - EPS and e['voice'] not in ('tune', 'motif')}
        ):
            ring = [
                e
                for e in en.ev
                if e['voice'] not in ('tune', 'motif')
                and e['kind'] != 'tune'
                and e['on'] <= t + EPS < e['on'] + e['dur']
            ]
            tune = [e['pitch'] for e in en.ev if e['voice'] == 'tune' and e['on'] <= t + EPS < e['on'] + e['dur']]
            for a in sorted(ring, key=lambda e: e['pitch']):
                for b in [x for x in ring if x['pitch'] - a['pitch'] == 13 and not ok(a['pitch'], x['pitch'])]:
                    if a not in en.ev or b not in en.ev:
                        continue
                    for v in sorted((a, b), key=lambda e: (_only_needed(en, e), e['prio'], e['pitch'] == b['pitch'])):
                        if v['prio'] >= 90 or v['kind'] in (
                            'bass1',
                            'written',
                        ):  # (what a plan writes out keeps its key)
                            continue
                        rest = [x for x in ring if x is not v and x in en.ev]
                        group = [
                            x['pitch']
                            for x in en.ev
                            if x is not v and x['hand'] == v['hand'] and abs(x['on'] - v['on']) < EPS
                        ]
                        nxt = (
                            en.f.chord_at(c.end + EPS)
                            if v['on'] + v['dur'] > c.end + EPS and c.end < en.f.length - EPS
                            else None
                        )
                        # a voice that rings on into the next chord (a pickup, which belongs to it) moves to a tone of
                        # both
                        also = set(nxt.pcs) | {nxt.bass} if nxt is not None else set(range(12))
                        q = next(
                            (
                                q
                                for q in sorted(
                                    range(v['pitch'] - 4, v['pitch'] + 5), key=lambda q: (abs(q - v['pitch']), q)
                                )
                                if q != v['pitch']
                                and q % 12 in tones
                                and q % 12 in also
                                and all(ok(min(q, x['pitch']), max(q, x['pitch'])) and q != x['pitch'] for x in rest)
                                and not any(abs(q - m) in CLASH for m in tune)
                                and (not tune or v['hand'] == 'L' or q < max(tune))
                                and max(group + [q]) - min(group + [q]) <= reach
                            ),
                            None,
                        )
                        if q is not None:
                            v['pitch'] = q
                            break
                        needed = chord_needs(c.defining, c.third, en.level) | set(c.tensions)
                        if not (
                            v['pitch'] % 12 in needed and not any(x['pitch'] % 12 == v['pitch'] % 12 for x in rest)
                        ):
                            en.ev[:] = [x for x in en.ev if x is not v]
                            break


def _only_needed(en, e):
    """Whether a note is its chord's only one of a tone H7 needs: a stop may shorten it, but not take it away."""
    from .check import needed

    c = en.f.chord_at(e['on'])
    if c is None or e['pitch'] % 12 not in needed(c.defining, c.third, c.tensions, en.level):
        return False
    return not any(
        x is not e and x['pitch'] % 12 == e['pitch'] % 12 and c.start - 0.13 <= x['on'] < c.end - EPS for x in en.ev
    )


def breaths_keep_the_bass(en):
    """A breath (`Engine.breaths`) that, after cleanup and relief, would leave its chord without the bass it has without
    it is taken away whole."""
    from .check import bass_holds, chord_members

    song_bass = [(n.on, n.pitch) for n in en.f.bass]
    groups = {}
    for e in en.ev:
        if e.get('breath'):
            groups.setdefault(e['group'], []).append(e)
    gone = set()
    for g in groups.values():
        c = en.f.chord_at(g[0]['on'])
        members = chord_members(en.ev, c.start, c.end)
        rest = [x for x in members if x not in g]
        if not bass_holds(members, c.start, c.end, c.bass, song_bass) and bass_holds(
            rest, c.start, c.end, c.bass, song_bass
        ):
            gone |= {id(x) for x in g}
    if gone:
        en.ev[:] = [x for x in en.ev if id(x) not in gone]
