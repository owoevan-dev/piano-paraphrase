"""The song's parts in the right hand. New mode only.

Each card takes a part the classifier read in a window of the row and writes the floridness band's variant of it, under
or around the tune, every note keeping its card, its source part and the source attacks it came from:

    double     a doubling       band 2 octaves on doubled notes of 1.9 quarters or longer; 3 and up every doubled note
    accent     accents          band 1 the matched tune notes louder; 2 and up louder and in octave
    comp       chords in a rhythm or comping   band 2 one broken chord a bar from its first down place; 3 down strokes, two chord tones
               under the tune; 4 and 5 up strokes too, one chord tone (`up`)
    second     a second line    band 3 and up its notes under the tune, within an octave (`second`)
    counter    a line of its own   band 3 in the tune's rests only; 4 and up a third layer, above the tune or between the hands (`counter`)
    hit        the drums' hits  band 1 a plain right-hand chord; 2 with the left's root, paired; 3 and up the right within an octave under the
               tune, the left a low octave (`hit`)
    drum_fill  the drums' fills  from band 3 a run of the right hand's, from the fill's start to its end, where the tune leaves room (`fills`), else the
               left hand falling into the next bar's bass on the fill's own strokes (`fill_left`)

A card waits for its checkbox and its band. A row whose tune setting places both hands refuses every card that needs a
hand, and says so; so do the rows that are left alone. A copy on a key already held is dropped; where a double, an
accent and the tune setting's own octaves fall on one note, one copy is written, in that order. What the hands cannot
keep is the staged resolver's."""

import collections
import copy
from types import SimpleNamespace

from . import parts
from .figures import inside, middle
from .song import EPS

FROM = {'double': 2, 'accent': 1, 'comp': 2, 'held': 2, 'second': 3, 'figure': 3, 'riff': 3, 'counter': 3, 'hit': 1}
FAMILY_OF = {
    'double': 'double',
    'accent': 'double',
    'second': 'double',
    'comp': 'comp',
    'held': 'comp',
    'figure': 'comp',
    'riff': 'comp',
    'counter': 'counter',
    'hit': 'drums',
}
READ = {
    'doubling': 'double',
    'accents': 'accent',
    'second line': 'second',
    'chords in a rhythm': 'comp',
    'comping': 'comp',
    'held chords': 'held',
    'figuration': 'figure',
    'riff': 'riff',
    'a line of its own': 'counter',
}
NEAR = 0.125
LONG = 1.9  # the planner's long note
LOW, HIGH = 55, 96  # the right hand's register for what the cards add


def offset(en, row):
    return row.start - en.f.song.bars[row.src - 1].start


def span(en, row, w):
    """A window's [a, b) in the arrangement's beats."""
    bars, d = en.f.song.bars, offset(en, row)

    def at(p):
        bar, beat = p
        return (bars[bar - 1].start if bar <= len(bars) else bars[-1].end) + beat - 1 + d

    return at(w['window'][0]), at(w['window'][1])


def within(en, row, w, part, card, a, b):
    """How many of a part's attacks (for a doubling, of those that go with the tune) lie in the window [a, b): the
    numbers of a part read over the whole row stand in every window's entry (a guitar's 64 attacks in two windows
    were 128 places)."""
    if card in ('double', 'accent'):
        d, ids = offset(en, row), {x[0] for x in w['parts'][part].get('matched', [])}
        return sum(n.id in ids and a - EPS <= n.on + d < b - EPS for n in en.f.song.notes.get(part, []))
    return len(_attacks(en, row, part, a, b))


def pin(row):
    """What a locked row took from the song's parts (its record's `take`, window by window): it takes that again and
    nothing else, whatever the settings would choose now (a row locked at 2 with the song's bass had its drums at 3).
    None for any other row, or one whose record does not say; an empty `take` is a row that took nothing (one locked
    in a plan of the old mode)."""
    rec = row.spec.get('parts')
    take = rec.get('take') if row.spec.get('lock') and isinstance(rec, dict) else None
    n = max(1, len(rec.get('found') or [])) if isinstance(rec, dict) else 1
    if take == []:
        return [{} for _ in range(n)]
    return (
        copy.deepcopy(take)
        if isinstance(take, list) and len(take) == n and all(isinstance(t, dict) for t in take)
        else None
    )


def over_band(row, band):
    """What a plan row's `take` took from the song's parts that comes only from a higher band of floridness: [(card, its
    band)]."""
    from .variants import BAND

    out = set()
    for t in (row.get('parts') or {}).get('take') or [] if isinstance(row.get('parts'), dict) else []:
        for k, v in t.items() if isinstance(t, dict) else ():
            at = (
                {'drum_fill': 3, **FROM}.get(k)
                if k != 'left'
                else {'unison riff': 4, **BAND}.get(v.get('variant'))
                if isinstance(v, dict)
                else None
            )
            if at is not None and at > band:
                out.add((v['variant'] if k == 'left' else k, at))
    return sorted(out)


def requests(en, row):
    """([(card, part, window index, (a, b))], [refusals as text]) for the row."""
    level = en.level
    rec = row.spec.get('parts') if hasattr(level, 'settings') else None
    if not rec or 'insert' in row.spec or row.spec.get('piece') or row.spec.get('write'):
        return [], []
    told = rec.get('set') or {}
    how = row.tune.get('set') if isinstance(row.tune, dict) else row.tune
    from . import variants

    lefts = variants.choose(en, row)  # a part the left hand's variant plays is not the right's too
    out, refused, seen = [], [], set()
    lost = []  # (card, window, detected, enabled, feasible): refused ones' opportunities
    for k, w in enumerate(rec.get('found') or []):
        mine = dict(told, **((told.get('windows') or {}).get(str(k + 1)) or {}))
        wanted = []
        for p, e in w['parts'].items():
            card = READ.get(e['reading'])
            if card is not None:
                wanted.append((card, p))
        if (w.get('drums') or {}).get('hits'):
            wanted.append(('hit', 'drums'))
        for card, p in wanted:
            if (card, k) in seen or (
                card in ('held', 'figure') and lefts[0] in ('held', 'figure', 'quiet') and lefts[1] == p
            ):
                continue
            n = len(w['drums'].get('hits', [])) if card == 'hit' else within(en, row, w, p, card, *span(en, row, w))
            say, kept = mine.get(card), getattr(row, 'pin', None)
            if say is None and kept is not None and (kept[k].get(card) or {}).get('part') != p:
                refused.append(f'{card}: the locked row did not take it')
                lost.append((card, k, n, 0, 0))
                continue
            if say is False:
                refused.append(f'{card}: set off in the plan')
                lost.append((card, k, n, 0, 0))
                continue
            # (the hits are the drums', by any of their names)
            if isinstance(say, dict) and say.get('part') and say['part'] != p and card != 'hit':
                continue
            if FAMILY_OF[card] not in level.parts:
                refused.append(f'{card}: the {FAMILY_OF[card]} checkbox is off')
                lost.append((card, k, n, 0, 0))
                continue
            if int(level) < FROM[card]:
                refused.append(f'{card}: from band {FROM[card]}')
                lost.append((card, k, n, 0, 0))
                continue
            if how in ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale'):
                refused.append(f'{card}: the tune setting {how} places both hands')
                lost.append((card, k, n, n, 0))
                continue
            seen.add((card, k))
            out.append((card, p, k, span(en, row, w)))
    if getattr(en, 'variants', True):  # the refused cards' opportunities, frozen as found
        for card, k, n, enabled, feasible in lost:
            en.__dict__.setdefault('opportunities', []).append(
                {
                    'card': card,
                    'row': row.n,
                    'window': k + 1,
                    'detected': n,
                    'enabled': enabled,
                    'feasible': feasible,
                    'requested': 0,
                }
            )
    return out, sorted(set(refused))


def _tune(en, row):
    return sorted((e for e in en.ev if e['kind'] == 'tune' and e['row'] == row.n), key=lambda e: e['on'])


def _over(en, row):
    """The tune over a row: its own notes, a note of the row before that still sounds (a card laid by the row's own
    notes alone struck keys an octave and a half under it, and the hand let it go), and the next row's pickup in its
    last bar (the same there)."""
    return sorted(
        (
            e
            for e in en.ev
            if e['kind'] == 'tune'
            and (e['row'] == row.n or e['on'] < row.end - EPS and e['on'] + e['dur'] > row.start + EPS)
        ),
        key=lambda e: e['on'],
    )


def _top(tune, t):
    """The tune note sounding at t, else the next one, else None."""
    here = [e for e in tune if e['on'] - EPS <= t < e['on'] + e['dur'] - EPS]
    if here:
        return max(here, key=lambda e: e['pitch'])
    return next((e for e in tune if e['on'] > t - EPS), None)


def _under(tune, t):
    """(the tune note sounding at t or else the next, the pitch a card's tones there stay under, the pitch they stay
    over or None): the note's own, or, where its doubling an octave above covers it, its copy's, with the note itself
    below them."""
    top = _top(tune, t)
    if top is None:
        return None, None, None
    return (top, top['cover'][0], top['pitch']) if top.get('cover') else (top, top['pitch'], None)


def between(en, row, t, q, until):
    """A doubling an octave above the tune note t, at q: what the tune's setting lays under the note, until the next
    one, goes between the note and its copy, the same grip an octave up, as a chorus written by hand has it (F#4 A4
    C#5 F#5, and A4 C#5 again after it); the setting's own octave below gives way to the copy (one copy is written).
    A tone that would lie a second over the note takes the chord tone nearest to it a third or more over, or goes."""
    gone, taken = set(), collections.defaultdict(set)
    mine = [
        e
        for e in en.ev
        if e['hand'] == 'R'
        and e is not t
        and e.get('card') in (None, 'hit')
        and not e.get('orn')
        and not e.get('roll')
        and e['row'] == row.n
        and t['on'] - EPS <= e['on'] < until - EPS
    ]
    for e in sorted(mine, key=lambda e: (e['on'], -e['pitch'])):
        under = t['pitch'] - e['pitch']
        if e['kind'] == 'octave' and e['group'] == t['group'] and under == 12:
            gone.add(id(e))
        elif e['kind'] in ('inner', 'again', 'hit') and 0 < under <= 12:
            c = en.f.chord_at(e['on'])
            want = e['pitch'] + 12
            p = (
                want
                if want - t['pitch'] >= 3
                else min((x for x in range(t['pitch'] + 3, q - 2) if c is not None and x % 12 in c.pcs), default=None)
            )
            if p is None or p in taken[round(e['on'], 4)]:
                gone.add(id(e))
            else:
                e['pitch'] = p
                taken[round(e['on'], 4)].add(p)
    if gone:
        en.ev[:] = [e for e in en.ev if id(e) not in gone]
    t['cover'] = (q, until)


def uncovered(en):
    """Where the hands gave up a doubling above the tune, the tones laid between the note and its copy would cover the
    tune: they go under it again, an octave down, where that key is free, else away. The number of tones changed."""
    covered = [t for t in en.ev if t['kind'] == 'tune' and t.get('cover')]
    if not covered:
        return 0
    copies = {(round(e['on'], 4), e['pitch']) for e in en.ev if e['hand'] == 'R' and e['kind'] == 'octave'}
    right, gone, n = [e for e in en.ev if e['hand'] == 'R'], set(), 0
    for t in covered:
        q, until = t['cover']
        if (round(t['on'], 4), q) in copies:
            continue
        del t['cover']
        for e in right:
            if (
                e['kind'] in ('inner', 'again', 'hit', 'mid', 'up', 'second')
                and t['on'] - EPS <= e['on'] < until - EPS
                and t['pitch'] < e['pitch'] < q
            ):
                n += 1
                p = e['pitch'] - 12
                if p < 50 or any(
                    x is not e
                    and id(x) not in gone
                    and x['pitch'] == p
                    and x['on'] < e['on'] + e['dur'] - EPS
                    and e['on'] < x['on'] + x['dur'] - EPS
                    for x in right
                ):
                    gone.add(id(e))
                else:
                    e['pitch'] = p
    if gone:
        en.ev[:] = [e for e in en.ev if id(e) not in gone]
    return n


def _held(en, p, t, dur):
    return any(
        e['hand'] == 'R' and e['pitch'] == p and e['on'] - EPS <= t < e['on'] + e['dur'] - EPS for e in en.ev
    ) or any(e['hand'] == 'R' and e['pitch'] == p and t - EPS <= e['on'] < t + dur - EPS for e in en.ev)


def _mark(e, card, part, matched):
    if e is not None:
        e['card'], e['src'] = card, part
        if matched:
            e['match'] = matched


def in_run(en, t):
    """Whether the right hand runs at t: no card has it there."""
    return any(a - EPS <= t < b - EPS for a, b in en.runs)


def _attacks(en, row, part, a, b):
    """The part's attacks in [a, b): [(onset in the arrangement's beats, [notes])], each note in the song's own time."""
    d = offset(en, row)
    notes = [n for n in en.f.song.notes.get(part, []) if n.dur > 0 and a - EPS <= n.on + d < b - EPS]
    return [(round(on + d, 6), ns) for on, ns in parts.cluster(en.f.song, notes).items()]


def double(en, row, part, w, a, b, band, accent=False):
    """Octave copies of the tune notes the part doubles (`matched`). Above, at the part's side, where it plays over the
    tune and doubles two notes in three from its first to its last there, and every one of them has room: then the
    notes between take a copy too (no card of theirs), so that the top line keeps the tune's shape, and the tones
    under the note go with it (`between`). Else below, where the tune stays the top; the octave the tune's setting
    plays there is the copy, if it plays one (copies on some notes above and on others below, or on a few notes
    above, made the top line leap an octave from note to note)."""
    d = offset(en, row)
    mine, how = _tune(en, row), row.tune.get('set') if isinstance(row.tune, dict) else row.tune
    tune = {e.get('tune', ''): e for e in mine}
    notes = {n.id: n for n in en.f.song.notes.get(part, [])}
    song_tune = {f'{n.part}/{n.id}': n for n in en.f.song.tune}
    n_written, pairs, over = 0, {}, 0
    for pid, tid in w['parts'][part].get('matched', []):
        t, pn, sn = tune.get(tid), notes.get(pid), song_tune.get(tid)
        if t is None or pn is None or not a - EPS <= t['on'] < b - EPS:
            continue
        if accent:
            t['off'] = t.get('off', 0) + 6  # louder (band 1), and in octave from band 2
            # the accent is the tune note itself: what it was taken from is kept beside it
            if band < 2:
                t['accent'] = {'src': part, 'match': [[pid, round(pn.on + d, 6)]]}
                n_written += 1
                continue
        elif band == 2 and t['dur'] < LONG - EPS:
            continue
        pairs[round(t['on'], 6)] = (t, [[pid, round(pn.on + d, 6)]])
        over += sn is not None and pn.pitch > sn.pitch
    if not pairs:
        return n_written
    here = [e for e in mine if min(pairs) - EPS <= e['on'] <= max(pairs) + EPS]
    above = (
        over * 2 > len(pairs)
        and len(pairs) * 3 >= len(here) * 2
        and len(pairs) >= 4
        and max(e['pitch'] for e in here) + 12 <= HIGH
        and how != 'shake'
    )
    card = 'accent' if accent else 'double'
    for t, matched in [(e, pairs.get(round(e['on'], 6), (e, None))[1]) for e in here] if above else pairs.values():
        q = t['pitch'] + (12 if above else -12)
        own = next(
            (
                e
                for e in en.ev
                if e['group'] == t['group'] and e['kind'] == 'octave' and e['pitch'] == q and not e.get('card')
            ),
            None,
        )
        if own is not None or t.get('cover') and q == t['cover'][0]:
            _mark(
                own
                or next(
                    (e for e in en.ev if e['group'] == t['group'] and e['kind'] == 'octave' and e['pitch'] == q), None
                ),
                card,
                part,
                matched,
            )
            n_written += 1
            continue
        if not 48 <= q <= HIGH or _held(en, q, t['on'], t['dur']):
            continue
        e = en.put('R', 'octave', t['on'], t['dur'], q, t.get('off', 0) - 4, 'octave', group=t['group'])
        if matched:
            _mark(e, card, part, matched)
            n_written += 1
        if e is not None and q > t['pitch']:
            between(en, row, t, q, next((x['on'] for x in mine if x['on'] > t['on'] + EPS), row.end))
    return n_written


def strokes(en, attacks):
    """Each attack's direction: in a part with sixteenth attacks eighth places are down and the sixteenths between them
    up; otherwise pulses down and half-pulses up; compound or unequal bars all down. Kept only where the down places
    are louder than the up ones by more than 2 (mean velocity); else no pattern: every attack down."""

    def place(t):
        bar = en.f.bar_at(t)
        return bar, t - bar.start

    sixteenths = any(
        abs((place(t)[1] / 0.25) - round(place(t)[1] / 0.25)) < 1e-3
        and abs((place(t)[1] / 0.5) - round(place(t)[1] / 0.5)) > 1e-3
        for t, _ in attacks
    )
    out = {}
    for t, ns in attacks:
        bar, x = place(t)
        lens = {round(length, 6) for _, length in bar.pulses}
        if len(lens) > 1 or getattr(bar, 'compound', False):
            out[t] = 'down'
        elif sixteenths:
            out[t] = 'down' if abs(x / 0.5 - round(x / 0.5)) < 1e-3 else 'up'
        else:
            pulse = bar.pulses[0][1]
            out[t] = 'down' if abs(x / pulse - round(x / pulse)) < 1e-3 else 'up'
    vel = collections.defaultdict(list)
    for t, ns in attacks:
        vel[out[t]].append(max(n.vel for n in ns))
    if not vel['up'] or not vel['down'] or sum(vel['down']) / len(vel['down']) <= sum(vel['up']) / len(vel['up']) + 2:
        return {t: 'down' for t, _ in attacks}, False
    return out, True


def lacking(en, c):
    """The pitch classes H7 asks of a chord that nothing struck in it has yet (the tune, the runs, the cards before this
    one; the left hand comes later): what a card's chord tones give first (a Bb13 had its third and seventh in every
    comp stroke, and no place was left for its ninth and thirteenth)."""
    from .check import chord_members, needed

    return needed(c.defining, c.third, c.tensions, en.level) - {
        e['pitch'] % 12 for e in chord_members(en.ev, c.start, c.end)
    }


def comp(en, row, part, w, a, b, band):
    attacks = _attacks(en, row, part, a, b)
    if not attacks:
        return 0
    way, pattern = strokes(en, attacks)
    tune = _over(en, row)
    # a hit is the chord there
    hit_at = {round(e['on'], 4) for e in en.ev if e.get('card') == 'hit' and e['hand'] == 'R'}
    n_written, done_bars = 0, set()
    for i, (t, ns) in enumerate(attacks):
        stop = attacks[i + 1][0] if i + 1 < len(attacks) else b
        c = en.f.chord_at(t)
        if c is None or round(t, 4) in hit_at or in_run(en, t):
            continue
        top, roof, over = _under(tune, t)
        roof, floor = (roof, LOW if over is None else over + 1) if top is not None else (74, LOW)
        matched = [[min(ns, key=lambda n: n.pitch).id, t]]
        if band == 2:
            bar = en.f.bar_at(t).n
            if way[t] != 'down' or bar in done_bars:
                continue
            done_bars.add(bar)
            got = [p for p in inside(roof, c, 2, floor=floor, span=14, want=lacking(en, c)) if not _held(en, p, t, 0.5)]
            # rolled where it stands alone; with a stroke of the right hand struck with it, one gesture (a roll keeps
            # its own group: two at one instant, H2's 'next')
            if got:
                alone = not any(e['hand'] == 'R' and abs(e['on'] - t) < EPS for e in en.ev)
                more = {'roll': True} if alone else {}
                for k, e in enumerate(
                    en.chord('R', 'right', t, min(stop - t, 1.0), got, -14, 'inner', gate=0.8, **more)
                ):
                    _mark(e, 'comp', part, matched)
                n_written += 1
            continue
        if way[t] == 'up' and band < 4:
            continue
        n = 1 if way[t] == 'up' else 2
        got = [
            p
            for p in inside(roof, c, n, floor=floor, span=12, want=lacking(en, c))
            if not _held(en, p, t, min(stop - t, 0.5))
        ]
        if not got:
            continue
        kind = 'up' if way[t] == 'up' else 'inner'
        for e in en.chord(
            'R',
            'right',
            t,
            max(0.1, min(stop - t, 0.5 if kind == 'up' else 0.75)),
            got,
            -16 if kind == 'inner' else -20,
            kind,
            gate=0.7,
        ):
            _mark(e, 'comp', part, matched)
        n_written += 1
    return n_written


def line(en, row, part, a, b, band, card):
    """`second`: the part's notes under the tune, within an octave; `counter`: in the tune's rests (band 3), or all of
    it, above the tune or between the hands (band 4 and up)."""
    attacks = _attacks(en, row, part, a, b)
    tune = _over(en, row)
    rests = (
        parts.rest_segments([SimpleNamespace(on=e['on'], dur=e['dur']) for e in tune], a, b)
        if card == 'counter'
        else []
    )
    last, n_written = None, 0
    for i, (t, ns) in enumerate(attacks):
        n = max(ns, key=lambda n: n.pitch)
        stop = attacks[i + 1][0] if i + 1 < len(attacks) else b
        dur = max(0.1, min(n.dur, stop - t))
        top, above, _ = _under(tune, t)  # a second line under a doubled note goes between it and its copy
        sounding = top is not None and top['on'] - EPS <= t < top['on'] + top['dur'] - EPS
        if in_run(en, t):
            continue
        if card == 'counter' and band == 3 and not any(x - EPS <= t and t + dur <= y + EPS for x, y in rests):
            continue
        q = n.pitch
        if card == 'second' or (card == 'counter' and sounding and n.pitch < top['pitch']):
            roof = above if top is not None else (last + 3 if last is not None else 76)
            while q >= roof:
                q -= 12
            while q < roof - 12:
                q += 12
            if q >= roof or q < LOW:
                continue
        else:
            floor = above + 3 if sounding else LOW
            while q < floor:
                q += 12
            while q > HIGH:
                q -= 12
            if q < floor:
                continue
        c = en.f.chord_at(t)
        if c is not None and q > n.pitch and n.pitch % 12 == c.bass and c.bass not in c.pcs:
            if any((c.bass - p) % 12 in (1, 11) for p in c.pcs):
                continue  # a bass held under another chord, a semitone from one of its tones (Db/G), belongs down there
        if _held(en, q, t, dur):
            continue
        group = top['group'] if top is not None and abs(top['on'] - t) < EPS else None
        e = en.put('R', 'right', t, dur, q, -10 if card == 'second' else -12, card, group=group)
        _mark(e, card, part, [[n.id, t]])
        last, n_written = q, n_written + 1
    return n_written


def hits(en, row, w, a, b, band):
    """The drums' hits: band 1 a right-hand chord alone; 2 with the left's root, paired; 3 and up the right within an
    octave under the tune, the left a low octave."""
    d = offset(en, row)
    tune = _over(en, row)
    drums = {
        round(n.on + d, 4): n
        for t_ in en.f.song.project['tracks']
        if t_.get('drums')
        for n in en.f.song.notes.get(t_['id'], [])
        if n.pitch in parts.KICK | parts.SNARE
    }
    song = en.f.song
    n_written = 0
    for place_ in w['drums'].get('hits', []):
        bar, beat = place_
        t = round(song.bars[bar - 1].start + beat - 1 + d, 6)
        if not a - EPS <= t < b - EPS:
            continue
        c = en.f.chord_at(t)
        if c is None:
            continue
        top = _top(tune, t)
        src = drums.get(round(t, 4))
        matched = [[src.id, t]] if src is not None else None
        if band >= 3 and top is not None:
            got = inside(top['pitch'], c, 2, floor=max(LOW, top['pitch'] - 12), span=12, want=lacking(en, c))
        elif top is not None and top['pitch'] <= 74:
            # a plain chord in the middle, under a tune that lies low (the tune at C4 had E4 and G4 over it)
            got = inside(top['pitch'], c, 3, floor=LOW, span=14, want=lacking(en, c))
        else:
            got = middle(c, LOW, 72, 3, en.last_in, avoid=[top['pitch']] if top is not None else ())
        got = [p for p in got if not _held(en, p, t, 0.5)]
        if not got:
            continue
        pair = f'hit {row.n} {t}' if band >= 2 else None
        for e in en.chord('R', 'right', t, 0.5, got, -6, 'hit', gate=0.9):
            _mark(e, 'hit', 'drums', matched)
            if e is not None and pair:
                e['pair'] = pair
        if band >= 2:  # the left's half, once the left hand is written (`pair_hits`)
            en.__dict__.setdefault('pending_hits', []).append((row.n, t, band, matched, pair))
        n_written += 1
    return n_written


def pair_hits(en):
    """The hits' left half (band 2 and up), paired as today's hits are: the left hand's own strokes at the hit take its
    pair; where it has none, its root (band 2) or a low octave (band 3 and up)."""
    from .left import bass as root

    for n, t, band, matched, pair in getattr(en, 'pending_hits', []):
        mine = [e for e in en.ev if e['hand'] == 'L' and abs(e['on'] - t) < EPS]
        if mine:
            for e in mine:
                e['pair'] = pair
            continue
        c = en.f.chord_at(t)
        if c is None:
            continue
        en.row = en.f.rows[n]
        b0 = root(c, 28)
        for e in en.chord('L', 'left', t, 0.5, [b0, b0 + 12] if band >= 3 else [b0], -6, 'hit', gate=0.9):
            _mark(e, 'hit', 'drums', matched)
            if e is not None:
                e['pair'] = pair
    en.pending_hits = []


def play(en, row):
    """Write the row's cards, in this order: hits, then the doubling family, then comp, then the lines; record each
    window's take and the opportunities."""
    reqs, refused = requests(en, row)
    rec = row.spec.get('parts')
    if rec is None:
        return
    band = int(en.level)
    found = rec.get('found') or []
    order = {
        'hit': 0,
        'double': 1,
        'accent': 2,
        'comp': 3,
        'held': 4,
        'figure': 5,
        'riff': 6,
        'second': 7,
        'counter': 8,
    }
    # written afresh by every arrangement; the left hand adds its own
    takes = [{'window': k + 1} for k in range(max(1, len(found)))]
    played = [{'window': k + 1} for k in range(max(1, len(found)))]
    # the drums' fills (`fills`): what each window's are is counted on the final notes (`heard`)
    for k, w in enumerate(found):
        spans = fill_spans(en, row, w)
        if not spans:
            continue
        n = sum(any(a - EPS <= t < b - EPS for a, b in spans) for t, _ in fill_strokes(en, row))
        taken = k in row.fill.get('windows', ()) if row.fill.get('drum_fill') else False
        if taken:
            takes[k]['drum_fill'] = {'part': 'drums'}
            played[k]['drum_fill'] = {'written': 0, 'of': len(spans)}
        on = n if 'drums' in en.level.parts and band >= 3 and not left_out(rec, 'drum_fill', k) else 0
        en.__dict__.setdefault('opportunities', []).append(
            {
                'card': 'drum_fill',
                'row': row.n,
                'window': k + 1,
                'detected': n,
                'enabled': on,
                'feasible': n if taken else 0,
                'requested': n if taken else 0,
            }
        )
    for card, part, k, (a, b) in sorted(reqs, key=lambda r: (order[r[0]], r[2])):
        w = found[k]
        mark = len(en.ev)
        if card == 'hit':
            got = hits(en, row, w, a, b, band)
            detected = len(w['drums'].get('hits', []))
        elif card in ('double', 'accent'):
            got = double(en, row, part, w, a, b, band, accent=card == 'accent')
        elif card == 'comp':
            got = comp(en, row, part, w, a, b, band)
        elif card == 'held':
            got = held(en, row, part, a, b, band)
        elif card in ('figure', 'riff'):
            got = shape(en, row, part, a, b, card)
        else:
            got = line(en, row, part, a, b, band, card)
        if card != 'hit':
            detected = within(en, row, w, part, card, a, b)
        en.tag(mark, f'card:{card}')
        takes[k][card] = {'part': part}
        played[k][card] = {'written': got, 'of': detected}
        en.__dict__.setdefault('opportunities', []).append(
            {
                'card': card,
                'row': row.n,
                'window': k + 1,
                'detected': detected,
                'enabled': detected,
                'feasible': detected,
                'requested': detected,
            }
        )
    if getattr(en, 'variants', True):  # the comparison with today's figures records nothing
        from . import variants

        riff = doubled(en, row)
        variants.opportunities(en, row, *((None, None) if riff else variants.choose(en, row)[:2]), riff)
        # the order a rebuilt plan's record has too
        rec['take'], rec['for'], rec['played'] = takes, parts.asked(row.spec), played
        if refused:
            rec['refused'] = refused
        else:
            rec.pop('refused', None)


def heard(en, row):
    """The row's record for the arrangement, `played` counted on its final notes: in each window the strokes of each
    card still there (`written`; a fill with a note left is one), not those first written, some of which the hands
    gave up (a counter-line of two notes, both gone, was said to be played), and how many of the part's own attacks
    there are heard at their place (`heard`, of `of`). A card `set` asked for that no note is left of, or that the
    row never took, is among the `refused`, with why."""
    rec = copy.deepcopy(row.spec['parts'])
    played, found, st = rec.get('played'), rec.get('found') or [], rec.get('set') or {}
    if not isinstance(played, list) or 'insert' in row.spec:
        return rec
    how = row.tune.get('set') if isinstance(row.tune, dict) else row.tune
    mine, gone = [e for e in en.ev if e['row'] == row.n and (e.get('card') or e.get('accent'))], []
    for k, (w, p) in enumerate(zip(found, played)):
        a, b = span(en, row, w)
        here = [e for e in mine if a - 0.05 <= e['on'] < b - EPS]
        for card, x in p.items():
            if not isinstance(x, dict):
                continue
            first = x['written']
            if card == 'drum_fill':
                x['written'] = sum(
                    any(e.get('card') == card and u - EPS <= e['on'] < v - EPS for e in mine)
                    for u, v in fill_spans(en, row, w)
                )
            else:
                of_card = [e for e in here if e.get('card') == card and e['hand'] == 'R'] or [
                    {**e, **e['accent']} for e in here if card == 'accent' and e.get('accent')
                ]
                x['written'] = len({round(e['on'], 3) for e in of_card})
                x['heard'] = len(
                    {
                        (e.get('src'), i, round(at, 3))
                        for e in of_card
                        for i, at in e.get('match') or []
                        if abs(e['on'] - at) <= NEAR + 1e-9
                    }
                )
                p[card] = {'written': x['written'], 'heard': x['heard'], 'of': x['of']}
            if not x['written'] and isinstance(asks(st, card, k), dict):
                gone.append(
                    f'{card}: {"the hands keep none of its notes" if first else "no room for it beside the tune"} in window {k + 1}'
                )
        for card in sorted(
            {c for d in (st, (st.get('windows') or {}).get(str(k + 1)) or {}) for c in d}
            - {'windows', 'left', 'bass', *p}
        ):
            if isinstance(asks(st, card, k), dict) and not any(
                x.startswith(f'{card}:') for x in (rec.get('refused') or []) + gone
            ):
                family = FAMILY_OF.get(card, 'drums')  # asked for, and never taken
                gone.append(
                    f'{card}: '
                    + (
                        f'the {family} checkbox is off'
                        if family not in en.level.parts
                        else f'from band {FROM.get(card, 3)}'
                        if int(en.level) < FROM.get(card, 3)
                        else f'the tune setting {how} places both hands'
                        if how in OWN_HANDS
                        else f'nothing to take it from in window {k + 1}'
                    )
                )
    if gone:
        rec['refused'] = sorted({*(rec.get('refused') or []), *gone})
    return rec


OWN_HANDS = ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale')  # tune settings that place both hands


def asks(st, card, k):
    """What the plan's `set` says of the card in the row's window k (from 0): the window's own word, else the row's."""
    return ((st.get('windows') or {}).get(str(k + 1)) or {}).get(card, st.get(card))


def left_out(rec, card, k):
    """Whether the plan's `set` leaves the card out of the row's window k (from 0)."""
    return asks(rec.get('set') or {}, card, k) is False


def fill_spans(en, row, w):
    """The drums' fills of a window, [(start, end)] in the arrangement's beats."""
    bars, d = en.f.song.bars, offset(en, row)
    return [
        (bars[b0 - 1].start + x0 - 1 + d, (bars[b1 - 1].start if b1 <= len(bars) else bars[-1].end) + x1 - 1 + d)
        for (b0, x0), (b1, x1) in (w.get('drums') or {}).get('fills', [])
    ]


def fill_strokes(en, row):
    """The row's snare and tom strokes, [(onset in the arrangement's beats, the note)] in time order, one an onset."""
    if not hasattr(row, 'strokes'):
        d, at = offset(en, row), {}
        for t, n in sorted(
            (
                (round(n.on + d, 6), n)
                for t in en.f.song.project['tracks']
                if t.get('drums')
                for n in en.f.song.notes.get(t['id'], [])
                if n.pitch in parts.SNARE | parts.TOMS
            ),
            key=lambda x: (x[0], x[1].pitch, x[1].id),
        ):
            at.setdefault(t, n)
        row.strokes = list(at.items())
    return row.strokes


def fills(en, row):
    """`drum_fill`: where the song's drums fill, the row's runs go to the drum fills' places, a scale at band 3, the
    hands in turn from band 4; today's runs where the drums have none. A place the tune leaves no room at says so, as
    any run the plan names."""
    level = en.level
    rec = row.spec.get('parts') if hasattr(level, 'settings') else None
    if (
        not rec
        or 'insert' in row.spec
        or row.spec.get('piece')
        or row.spec.get('write')
        or 'drums' not in level.parts
        or int(level) < 3
    ):
        return
    how = row.tune.get('set') if isinstance(row.tune, dict) else row.tune
    if how in ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale', 'none'):
        return  # (under a ripple, whose hand runs already, they are the left hand's)
    kept = getattr(row, 'pin', None)
    # a window may set its own off
    ws = [
        (k, w)
        for k, w in enumerate(rec.get('found') or [])
        if not left_out(rec, 'drum_fill', k)
        and (kept is None or 'drum_fill' in kept[k] or isinstance(asks(rec.get('set') or {}, 'drum_fill', k), dict))
    ]
    places = [start for _, w in ws for start, _ in (w.get('drums') or {}).get('fills', [])]
    # `spans`: the run keeps to the fill (it began two beats before it)
    if places:
        row.fill = {
            **row.fill,
            'kinds': ['scale'] if int(level) == 3 else ['hand_over_hand'],
            'at': places,
            'drum_fill': True,
            'spans': [x for _, w in ws for x in fill_spans(en, row, w)],
            'windows': [k for k, _ in ws],
        }


def mark_fills(en, row, mark):
    """The runs a drum fill placed keep the card and the drums as their source, and each note the fill's stroke it falls
    on, within a 32nd."""
    if not row.fill.get('drum_fill'):
        return
    for e in en.ev[mark:]:
        if e.get('kind') == 'run':
            t, n = min(fill_strokes(en, row), key=lambda x: abs(x[0] - e['on']), default=(None, None))
            _mark(e, 'drum_fill', 'drums', [[n.id, t]] if n is not None and abs(t - e['on']) <= NEAR + 1e-9 else None)


def fill_left(en, row):
    """The drums' fills the tune leaves the right hand no room for, in the left (after the row's left hand is laid): on
    the fill's own snare and tom strokes, the last eight of them at most that one hand can play one after another,
    the scale falling to the step over the next bar's bass, in place of the figure there and without pedal; in
    octaves in a loud row of band 4 and up, where the arm has the time. As in a version written by hand, where the
    fills lead every phrase into the next; the runs found room for one in ten. Left out where the row's join is,
    where the chord would lose its bass, or where the hand model finds it worse."""
    from . import hands, settle
    from .check import CLASH
    from .chords import scale_over
    from .engine import MARGIN
    from .figures import near

    rec = row.spec.get('parts')
    if not rec or not row.fill.get('drum_fill'):
        return
    kit = fill_strokes(en, row)
    runs = [e['on'] for e in en.ev if e.get('card') == 'drum_fill' and e['row'] == row.n]

    def breaks(a, b):
        near_ = [e for e in en.ev if e['hand'] == 'L' and a - 2.5 <= e['on'] <= b + 2.5]
        return {
            (k, x): r
            for k, x, r in hands.judge(
                [g for g, _ in settle.build(en, 'L', [], events=near_)], en.level, MARGIN, limits=en.limits
            )[0]
            if k != 'own move'
        }

    for k, w in enumerate(rec.get('found') or []):
        for a, b in fill_spans(en, row, w) if k in row.fill['windows'] else ():
            if (
                any(a - EPS <= t < b - EPS for t in runs)
                or abs(b - row.end) < EPS
                and (row.join or {}).get('kind', 'none') != 'none'
            ):
                continue
            strokes = []
            for t, n in kit:
                if a - EPS <= t < b - EPS and (not strokes or en.ms(strokes[-1][0], t) >= en.limits[1] * MARGIN):
                    strokes.append((t, n))
            strokes = strokes[-8:]
            # (two where an easier hand has no time for more)
            if len(strokes) < 2 or any(en.f.protected(t, scope='all') for t, _ in strokes):
                continue
            a = strokes[0][0]
            there = [e for e in en.ev if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS]
            right = min(
                (e['pitch'] for e in en.ev if e['hand'] == 'R' and e['on'] < b - EPS and e['on'] + e['dur'] > a + EPS),
                default=88,
            )
            c1 = en.f.chord_at(b) or en.f.chord_at(b - 0.01)
            lows = [e['pitch'] for e in en.ev if e['hand'] == 'L' and e['row'] == row.n]
            goal = near(c1.bass, 28, 39, min(lows, default=33))
            pcs = scale_over(en.f.chord_at(a), row.key, row.scale)
            line = [q for q in range(goal + 1, goal + 26) if q % 12 in pcs][: len(strokes)][::-1]
            if len(line) < len(strokes) or any(
                e.get('piece') or e['kind'] == 'written' or e.get('roll') for e in there
            ):
                continue
            keys = []
            for (t, n), q in zip(strokes, line):
                c = en.f.chord_at(t)
                if t - c.start < 1e-3:  # a chord that begins in the fill begins on its bass
                    q = near(c.bass, 23, 60, q)
                elif t < c.start + (c.end - c.start) / 2 - EPS:
                    # H7's words: nothing under the chord's bass in its first half
                    base = [e['pitch'] for e in en.ev if e['hand'] == 'L' and c.start - EPS <= e['on'] < a - EPS] + [
                        p for (u, _), p in zip(strokes, keys) if u >= c.start - EPS
                    ]
                    if not base or q < min(base):
                        keys = []
                        break
                tunes = [
                    e['pitch']
                    for e in en.ev
                    if e['voice'] == 'tune' and e['on'] < t + 0.05 and e['on'] + e['dur'] > t + EPS
                ]
                if any(abs(p - q) in CLASH for p in tunes):
                    q = min(
                        (
                            x
                            for x in range(q - 4, q + 5)
                            if x % 12 in c.pcs and not any(abs(p - x) in CLASH for p in tunes)
                        ),
                        key=lambda x: abs(x - q),
                        default=q,
                    )
                keys.append(q)
            if not keys or max(keys) >= right - 2:
                continue
            before, saved = breaks(a, b), list(en.ev)
            cut = [(e, e['dur']) for e in en.ev if e['hand'] == 'L' and e['on'] < a - EPS < e['on'] + e['dur'] - EPS]
            for e, _ in cut:
                e['dur'] = round(a - e['on'], 6)
            gone = {id(e) for e in there}
            en.ev[:] = [e for e in en.ev if id(e) not in gone]
            ends = [t for t, _ in strokes[1:]] + [b]
            wide = (
                int(en.level) >= 4
                and row.energy >= 0.5
                and max(keys) + 12 < right - 2
                and all(en.ms(t, u) >= en.limits[3] * MARGIN for (t, _), u in zip(strokes, ends))
            )
            for i, ((t, n), q) in enumerate(zip(strokes, keys)):
                for e in en.chord(
                    'L',
                    'left',
                    t,
                    ends[i] - t,
                    [q, q + 12] if wide else [q],
                    row.left.get('off', 0) - 10 + 8 * i / (len(keys) - 1),
                    'bass1' if en.f.chord_at(t).start > t - 1e-3 else 'bass',
                ):
                    _mark(e, 'drum_fill', 'drums', [[n.id, t]])
            after = breaks(a, b)
            if any(x not in before or r > before[x] + 1e-9 for x, r in after.items()):
                en.ev[:] = saved
                for e, long in cut:
                    e['dur'] = long
                continue
            en.busy['L'].append((a, b))
            en.dry.append((a, b))
            lost = [i for i, x in enumerate(en.fills) if x['row'] == row.n and x['run'] is None]
            if lost:  # the run that found no room there, or no hand: the left hand has it
                del en.fills[min(lost, key=lambda i: en.fills[i].get('why') != 'room')]


def held(en, row, part, a, b, band):
    """`held` in the right hand: at each chord the part holds, two chord tones under the tune at band 2, three from 3,
    held to the chord's end; credited where the part strikes within a 32nd."""
    tune = _over(en, row)
    ons = dict(_attacks(en, row, part, a, b))
    n_written = 0
    for c in en.f.chords:
        t = max(c.start, a)
        if t >= min(c.end, b) - EPS:
            continue
        top, roof, over = _under(tune, t)
        got = [
            p
            for p in inside(
                roof if top is not None else 72,
                c,
                2 if band == 2 else 3,
                floor=LOW if over is None else over + 1,
                span=14,
                want=lacking(en, c),
            )
            if not _held(en, p, t, c.end - t)
        ]
        if not got:
            continue
        at = min((x for x in ons if abs(x - t) <= NEAR + 1e-9), key=lambda x: abs(x - t), default=None)
        for e in en.chord('R', 'right', t, min(c.end, b) - t, got, -18, 'mid', gate=0.95):
            _mark(e, 'held', part, [[min(ons[at], key=lambda n: n.pitch).id, at]] if at is not None else None)
        n_written += 1
    return n_written


def shape(en, row, part, a, b, card):
    """`figure` in the right hand (the hand of its register; from band 3): the part's places, each attack's rank among
    its bar's pitches choosing the chord tone of that rank under the tune; `riff` (from band 3): its own pitches,
    moved by octaves to lie under the tune. A part that sounds low is the left hand's (the left's variant), not the
    right's."""
    attacks = _attacks(en, row, part, a, b)
    if not attacks or sorted(max(n.pitch for n in ns) for _, ns in attacks)[len(attacks) // 2] < 60:
        return 0
    tune, width = _over(en, row), getattr(en.limits, 'width', 12)
    by_bar = collections.defaultdict(list)
    for t, ns in attacks:
        by_bar[en.f.bar_at(t).n].append((t, max(ns, key=lambda n: n.pitch)))
    n_written = 0
    for _, line_ in sorted(by_bar.items()):
        pitches = sorted({n.pitch for _, n in line_})
        for i, (t, n) in enumerate(line_):
            stop = line_[i + 1][0] if i + 1 < len(line_) else min(b, t + 1.0)
            if in_run(en, t):
                continue
            top, roof, over = _under(tune, t)
            roof = roof if top is not None else 76
            # a tune note the hand already holds: the keys it can reach under it
            held = top is not None and top['on'] < t - EPS
            if card == 'riff':
                q = n.pitch
                while q >= roof:
                    q -= 12
                while q < max(LOW, roof - 12):
                    q += 12
                if q >= roof:
                    continue
            else:
                c = en.f.chord_at(t)
                if c is None:
                    continue
                tones = [
                    p
                    for p in range(max(LOW, roof - (width if held or over is not None else 14)), roof)
                    if p % 12 in c.pcs and p != over
                ]
                if not tones:
                    continue
                q = tones[min(pitches.index(n.pitch), len(tones) - 1)]
            if _held(en, q, t, stop - t):
                continue
            e = en.put('R', 'right', t, max(0.1, min(n.dur, stop - t)), q, -14, 'mid')
            _mark(e, card, part, [[n.id, t]])
            n_written += 1
    return n_written


def doubled(en, row):
    """Where the riff in the tune is played in unison (from band 4, the doubling checkbox): the row's tune passes rule 5
    (repeat and shape .5 or more over four bars or more, kept .5 or more or undefined) and another part doubles it
    there. ({tune note: (the part, its note, its onset in the arrangement's beats)}, the part that doubles most of
    it), or None."""
    level = en.level
    rec = row.spec.get('parts') if hasattr(level, 'settings') else None
    if (
        not rec
        or 'insert' in row.spec
        or row.spec.get('piece')
        or row.spec.get('write')
        or 'double' not in level.parts
        or int(level) < 4
    ):
        return None
    # the left hand changed: checked as the variants are
    if not getattr(en, 'variants', True) or row.n in getattr(en, 'withheld', ()):
        return None
    how, told = row.tune.get('set') if isinstance(row.tune, dict) else row.tune, rec.get('set') or {}
    if (
        how in ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale', 'none')
        or 'left' in told
        or any(left_out(rec, 'riff', k) for k in range(len(rec.get('found') or [])))
    ):
        # a left hand the plan sets, or leaves the song's parts out of, is that; the gesture is whole: one window that
        # leaves the riff out leaves it out of all
        return None
    kept = getattr(row, 'pin', None)
    if kept is not None and (kept[0].get('left') or {}).get('variant') != 'unison riff':
        return None
    doubling = [(p, e) for w in rec.get('found') or [] for p, e in w['parts'].items() if e['reading'] == 'doubling']
    if not doubling:
        return None
    song, d = en.f.song, offset(en, row)
    a, b = row.start - d, row.end - d
    m = parts.numbers(song, [n for n in song.tune if a - EPS <= n.on < b - EPS], [], a, b)
    if not (
        m['attacks'] >= 4
        and m['repeat'] >= 0.5
        and m['bars'] >= 4
        and m['shape'] >= 0.5
        and (m['kept'] is None or m['kept'] >= 0.5)
    ):
        return None
    pairs, at = {}, {(p, n.id): n.on for p in {p for p, _ in doubling} for n in song.notes.get(p, [])}
    for p, e in doubling:  # each tune note's own source: the part and its note
        for x in e.get('matched', []):
            if (p, x[0]) in at:
                pairs.setdefault(x[1], (p, x[0], round(at[p, x[0]] + d, 6)))
    return pairs, collections.Counter(p for p, _, _ in pairs.values()).most_common(1)[0][0] if pairs else doubling[0][0]


def unison(en, row):
    """The riff in the tune in unison (`doubled`): the left hand plays the tune an octave or two below in place of its
    figure: copies of kind `octave`, no tune id, the tune the one protected voice; where the lowest copy in a chord's
    first half is not its bass (H7), the chord's bass under them at its start (a unison asked for in a plan lost the
    chord's bass). True if written."""
    got = doubled(en, row)
    if got is None:
        return False
    (pairs, part), written, mark, mine = got, 0, len(en.ev), _tune(en, row)
    # one interval for all of it, an octave or two, the one that lies nearer to the left hand's place (each note was
    # brought under C4 on its own, the riff's shape lost)
    ps = sorted(t['pitch'] for t in mine)
    far = min(
        (k for k in (24, 12) if ps and ps[0] - k >= 28), key=lambda k: abs(ps[len(ps) // 2] - k - 50), default=None
    )
    if far is None:
        return False
    for t in mine:
        q = t['pitch'] - far
        if any(
            x['hand'] == 'L' and x['pitch'] == q and x['on'] - EPS <= t['on'] < x['on'] + x['dur'] - EPS for x in en.ev
        ):
            continue
        e = en.put('L', 'left', t['on'], t['dur'], q, t.get('off', 0) - 6, 'octave')
        tid = t.get('tune', '')
        _mark(e, 'riff', pairs[tid][0] if tid in pairs else part, [list(pairs[tid][1:])] if tid in pairs else None)
        written += 1
    copies, gone, width = [e for e in en.ev[mark:] if e is not None], set(), getattr(en.limits, 'width', 12)
    for c in en.f.chords if written else ():
        a, half = max(c.start, row.start), c.start + (c.end - c.start) / 2
        if not row.start - EPS <= a < min(half, row.end) - EPS or en.f.protected(a, scope='all'):
            continue
        first = [e for e in copies if a - EPS <= e['on'] < half - EPS]
        own = {m.pitch % 12 for m in en.f.bass if c.start - EPS <= m.on < half - EPS}
        low = min((e['pitch'] for e in first), default=53)
        if first and low % 12 in {c.bass} | (own if len(own) == 1 else set()):
            continue
        root = next((p for p in range(low - 1, 25, -1) if p % 12 == c.bass), None)
        if root is None:
            continue
        here = next((e for e in first if abs(e['on'] - a) < EPS), None)
        if here is not None and here['pitch'] - root > width:  # no hand for both: the bass
            gone.add(id(here))
            here = None
        stop = min((e['on'] for e in copies if e['on'] > a + EPS), default=min(c.end, row.end))
        en.put(
            'L',
            'left',
            a,
            max(0.1, min(stop, c.end) - a),
            root,
            -4,
            'bass1',
            **({'group': here['group']} if here is not None else {}),
        )
    en.ev[:] = [e for e in en.ev if id(e) not in gone]
    return written > 0
