"""The left hand filled from the song. New mode only.

Today's planner still chooses each row's left figure, and so its family (`parts.FAMILY`: broken, bass and chord, beat,
line, still). Where the family's checkbox is on, the floridness reaches the card's band, and the song's part qualifies
in the row, the family's song-following variant takes the figure's place:

    bass and chord   `drums`   the kick as the bass, the snare as the chord       today's kit gate: two kick or snare strokes a bar
    beat             `drums`   chords struck on the kick and snare places         the same
    line             `bass`    the nominated bass's own line                      the bass at 1.2 attacks a bar
    broken           `figure`  the figuration part's shape on each chord           a figuration reading in the row (band 3)
    still            `held`    the chords held                                     a held-chords reading in the row (band 2)
    quiet rows (energy under .3): a broken figure with a figuration part becomes `quiet` (broken chords on its rhythm, band 2), a still
    figure `held` (band 2); the drums are not used.
    any family whose own part is not there: `under`, the planner's figure over the song's bass (band 2)

None plays at band 1. Every note a variant writes keeps its card, its source part and the source attacks it was written
from (`match`); generated anchors keep none. Some rows keep their figure: set pieces, written rows, a row whose tune is
in the left hand, the rows whose tune setting places both hands, and a row whose figure a wish or the plan's writer
names (`parts.record` marks it)."""

import bisect
import collections

from . import hands, parts
from .song import EPS

# none at band 1: the bass's chord roots alone made every song's left hand the same (the gate's sameness 0.56 over its
# 0.47); the drums from 3: at band 2 today's `kit` plays the song's kicks and its snares, where the variant had only
# kicks
BAND = {'drums': 3, 'bass': 2, 'figure': 3, 'held': 2, 'quiet': 2, 'under': 2}
FAMILY_OF = {'drums': 'drums', 'bass': 'bass', 'figure': 'comp', 'held': 'comp', 'quiet': 'comp', 'under': 'bass'}
QUIET = 0.3  # the planner's quiet row
OWN = ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale')  # tune settings that place both hands (rules.OWN)
NEAR = 0.125


def offset(en, row):
    """Output beats minus song beats in a row of the song's bars."""
    return row.start - en.f.song.bars[row.src - 1].start


def source(en, row, part):
    """The part's sounding notes in the row, in the arrangement's beats: [(onset, note)]."""
    d = offset(en, row)
    return sorted(
        (
            (round(n.on + d, 6), n)
            for n in en.f.song.notes.get(part, [])
            if n.dur > 0 and row.start - EPS <= n.on + d < row.end - EPS
        ),
        key=lambda x: (x[0], x[1].pitch),
    )


def bass_notes(en, row, part):
    """The bass's notes in the row, as `source` gives a part's: in each window its own bass's (`low_parts`)."""
    rec, names = row.spec.get('parts') or {}, low_parts(row, part)
    if set(names) == {part}:
        return source(en, row, part)
    from .borrow import span

    out = []
    for w, p in zip(rec['found'], names):
        a, b = span(en, row, w)
        out += [x for x in source(en, row, p) if a - EPS <= x[0] < b - EPS] if p else []
    return sorted(out, key=lambda x: (x[0], x[1].pitch))


def low_parts(row, part):
    """The bass of each window of the row: the part the plan's `left` names, over the whole row, else what each window
    reads as its bass, or None (a bass named for the first window alone played in the second too)."""
    rec = row.spec.get('parts') or {}
    told, found = (rec.get('set') or {}).get('left'), rec.get('found') or []
    if isinstance(told, dict) and told.get('part') or not found:
        return [part] * max(1, len(found))
    return [w.get('bass') for w in found]


def drum_strokes(en, row):
    """The song's kick and snare attacks in the row: ([(onset, note)], [(onset, note)]) in the arrangement's beats, one
    note an onset."""
    d, kicks, snares = offset(en, row), {}, {}
    for t in en.f.song.project['tracks']:
        if not t.get('drums'):
            continue
        for n in en.f.song.notes.get(t['id'], []):
            at = round(n.on + d, 4)
            if not row.start - EPS <= at < row.end - EPS:
                continue
            if n.pitch in parts.KICK:
                kicks.setdefault(at, n)
            elif n.pitch in parts.SNARE:
                snares.setdefault(at, n)
    return sorted(kicks.items()), sorted(snares.items())


def readings(row):
    """{reading: [parts]} over the row's windows (a part's own reading in each window it plays)."""
    out = {}
    for w in (row.spec.get('parts') or {}).get('found') or []:
        for p, e in w['parts'].items():
            out.setdefault(e['reading'], [])
            if p not in out[e['reading']]:
                out[e['reading']].append(p)
    return out


def choose(en, row):
    """The row's left variant: (card, its source part, why) or (None, None, why). Where the family's own part is not
    there, `under`: the planner's figure over the song's bass, with why the family's did not come."""
    card, part, why = _choose(en, row)
    if card or why in NEVER or why.startswith('the tune setting'):
        return card, part, why
    low = low_part(en, row)
    return ('under', low, why) if low else (None, None, why)


# no part of the song in this row's left hand
NEVER = (
    'legacy',
    'not a row of the song',
    "the gate's label would change",
    'set off in the plan',
    'the locked row took none',
)


def low_part(en, row):
    """The part `under` takes its bass from: the one the plan names, else the row's bass; None where the checkbox, the
    band or the row has none."""
    rec = row.spec.get('parts') or {}
    if 'bass' not in en.level.parts or int(en.level) < BAND['under']:
        return None
    told = (rec.get('set') or {}).get('left')
    named = told.get('part') if isinstance(told, dict) and told.get('variant') == 'under' else None
    return named or next((w['bass'] for w in rec.get('found', []) if w.get('bass')), None)


def _choose(en, row):
    level = en.level
    if not hasattr(level, 'settings') or not getattr(en, 'variants', True):
        return None, None, 'legacy'
    spec = row.spec
    rec = spec.get('parts')
    if not rec or 'insert' in spec or spec.get('piece') or spec.get('write'):
        return None, None, 'not a row of the song'
    how = row.tune.get('set') if isinstance(row.tune, dict) else row.tune
    if how in OWN:
        return None, None, f'the tune setting {how} places both hands'
    if row.n in getattr(en, 'withheld', ()):
        return None, None, "the gate's label would change"
    told = (rec.get('set') or {}).get('left')
    if told is False:  # before any other reason: nothing of the song there
        return None, None, 'set off in the plan'
    fig = row.left.get('fig')
    family = parts.FAMILY.get(fig, 'still')
    want = {'drums': 'drums', 'bass': 'bass', 'figuration': 'figure', 'held chords': 'held'}[parts.VARIANT[family]]
    # named by the plan's writer: tried first, the density the planner asks of its own choice not asked of it
    named = told.get('variant') if isinstance(told, dict) else None
    kept = getattr(row, 'pin', None)
    if kept is not None and told is None:  # a locked row: what it took, and from the same part (`borrow.pin`)
        kept = kept[0].get('left') or {}
        named, told = kept.get('variant'), {'part': kept.get('part')}
        if named in (None, 'unison riff'):
            return None, None, 'the locked row took none'
        if named == 'under':
            return None, None, kept.get('why') or 'the locked row took the bass under its figure'
    elif isinstance(told, dict) and told.get('part') and not named:
        # a part named alone is taken as what it plays (a bass named beside a beat's figure gave the drums)
        mine = {e['reading'] for w in rec.get('found') or [] for p, e in w['parts'].items() if p == told['part']}
        named = 'bass' if 'bass' in mine or want == 'bass' else 'held' if 'held chords' in mine else 'figure'
    if named:
        want = named
    elif row.energy < QUIET:
        want = 'quiet' if family == 'broken' else 'held' if family == 'still' else None
        if want is None:
            return None, None, 'a quiet row keeps its quiet figure'
    if FAMILY_OF.get(want) not in level.parts:
        return None, None, f'the {FAMILY_OF.get(want)} checkbox is off'
    if int(level) < BAND[want]:
        return None, None, f'{want} comes from band {BAND[want]}'
    bars = row.last - row.first + 1
    found = readings(row)
    if want == 'under':
        # the words where it comes to nothing (`left.play_one`)
        return None, None, 'the bass strikes nowhere with the figure'
    if not named and rec.get('thin'):
        return None, None, 'thinner than the setting asks'  # the planner's repair, kept in the plan
    if want == 'drums':
        kicks, snares = drum_strokes(en, row)
        return (
            ('drums', 'drums', None)
            if len(kicks) + len(snares) >= (1 if named else 2 * bars)
            else (None, None, 'too few drum strokes')
        )
    if want == 'bass':
        names = [w['bass'] for w in rec.get('found', []) if w.get('bass')]
        part = told.get('part') if isinstance(told, dict) and told.get('part') else names[0] if names else None
        if part is None:
            return None, None, 'no bass in the row'
        attacks = len(parts.cluster(en.f.song, [n for _, n in bass_notes(en, row, part)]))
        return (
            ('bass', part, None)
            if attacks >= (1 if named else 1.2 * bars)
            else (None, None, 'the bass plays under 1.2 attacks a bar')
        )
    reading = 'held chords' if want == 'held' else 'figuration'
    have = found.get(reading, [])
    part = told.get('part') if isinstance(told, dict) and told.get('part') else have[0] if have else None
    return (want, part, None) if part else (None, None, f'no {reading} in the row')


def opportunities(en, row, card, part, riff=None):
    """The left hand's opportunities in a row, window by window, frozen before anything is written: the drums' kick and
    snare places and the bass's attacks in every row of the song that has them, enabled by the checkbox and the band,
    requested where the row's variant (`choose`) takes them; a figuration or held chords only where the left hand
    takes them (elsewhere the right hand's card counts them), and the tune notes a part doubles where the left hand
    plays them in unison (`riff`, what `borrow.doubled` gives)."""
    from .borrow import _tune, span

    rec = row.spec.get('parts') or {}
    kicks, snares = drum_strokes(en, row)
    strokes = sorted({t for t, _ in kicks} | {t for t, _ in snares})
    names = [w['bass'] for w in rec.get('found', []) if w.get('bass')]
    low = part if card in ('bass', 'under') else names[0] if names else None
    lows = bass_notes(en, row, low) if low else []
    own = source(en, row, part) if card in ('figure', 'held', 'quiet') else []
    for k, w in enumerate(rec.get('found') or []):
        a, b = span(en, row, w)

        def attacks(notes):
            return len(parts.cluster(en.f.song, [n for t, n in notes if a - EPS <= t < b - EPS]))

        found = {'drums': sum(a - EPS <= t < b - EPS for t in strokes), 'bass': attacks(lows)}
        if own:
            found[card] = attacks(own)
        for name, n in found.items():
            if n:
                on = n if FAMILY_OF[name] in en.level.parts and int(en.level) >= BAND[name] else 0
                mine = on if name == card or card == 'under' and name == 'bass' else 0
                en.__dict__.setdefault('opportunities', []).append(
                    {
                        'card': name,
                        'row': row.n,
                        'window': k + 1,
                        'detected': n,
                        'enabled': on,
                        'feasible': mine,
                        'requested': mine,
                    }
                )
        n = sum(t.get('tune') in riff[0] and a - EPS <= t['on'] < b - EPS for t in _tune(en, row)) if riff else 0
        if n:
            en.__dict__.setdefault('opportunities', []).append(
                {
                    'card': 'riff',
                    'row': row.n,
                    'window': k + 1,
                    'detected': n,
                    'enabled': n,
                    'feasible': n,
                    'requested': n,
                }
            )


def _evidence(e, card, src, matched):
    e['card'], e['src'] = card, src
    if matched:
        e['match'] = matched


def _root(chord, low):
    from .left import bass

    return bass(chord, low)


def _bass_line(en, row, part):
    """The bass's attacks in the row: [(onset, its lowest note)], in time order."""
    d = offset(en, row)
    return [
        (round(on + d, 6), min(ns, key=lambda n: n.pitch))
        for on, ns in parts.cluster(en.f.song, [n for _, n in bass_notes(en, row, part)]).items()
    ]


def _may_lie(en, c, t, q, root, base):
    """q as a bass note at t of chord c, by H7's own words (`check.bass_holds`: lowest in a chord's first half lies its
    bass, or the song's where it has one pitch there): q, or an octave higher over what the chord began on (`base`),
    or None at the chord's start."""
    half = c.start + (c.end - c.start) / 2
    own = {m.pitch % 12 for m in en.f.bass if c.start - EPS <= m.on < half - EPS}
    if t >= half - EPS or q % 12 in {root % 12} | (own if len(own) == 1 else set()):
        return q
    if t - c.start < NEAR:
        return None
    return q + 12 if base is not None and q < base else q


def sung(en, row, c, t, root, base):
    """The key of a kick's stroke at t: the song's own bass note struck with it, in the register of `root`, where the
    chord's bass allows it; else the root."""
    if not hasattr(row, 'low_line'):
        low = low_part(en, row)
        row.low_line = _bass_line(en, row, low) if low else []
    n = next((n for on, n in row.low_line if abs(on - t) <= NEAR / 2 + 1e-9), None)
    if n is None:
        return root
    q = min((x for x in range(root - 6, root + 7) if x % 12 == n.pitch % 12), key=lambda x: (abs(x - root), x))
    q = _may_lie(en, c, t, q, root, base)
    return root if q is None or q < 23 else q


BASSES = ('bass1', 'bass')


def under(en, row, mark, part):
    """The planner's figure over the song's bass: where the bass strikes with the figure, the figure's own bass note
    there, or a single note of it, takes the bass's pitch, in the figure's low register, if the hand reaches it in
    time, the figure keeps the pattern of its card, and the chord its bass. Every family without its own part in the
    song had none of the song in the left hand: the drums and the bass of five of seventeen new songs were not in the
    piano at any setting. The number of the bass's attacks written."""
    from . import cards, settle
    from .check import CLASH, clear_low
    from .engine import MARGIN
    from .left import tune_there

    at = collections.defaultdict(list)
    for e in en.ev[mark:]:
        if e['hand'] == 'L' and not e.get('roll') and not e.get('orn'):
            at[round(e['on'], 4)].append(e)
    if not at:
        return 0
    places, fig = sorted(at), row.left['fig']
    lows = [min(e['pitch'] for e in g) for g in at.values() if any(e['kind'] in BASSES for e in g)]
    floor = min(lows or [min(e['pitch'] for e in g) for g in at.values()])
    lefts = sorted((e for e in en.ev if e['hand'] == 'L'), key=lambda e: e['on'])
    ons = [e['on'] for e in lefts]
    ctx = {
        'start': row.start,
        'end': row.end,
        'chords': en.f.chords,
        'events': en.ev,
        'keeps': en.f.keeps,
        'sec': en.sec,
        'song_bass': [n.on for n in en.f.bass],
        'kick': en.f.kick,
        'bars': en.f.bars[row.first - 1 : row.last],
    }

    def shaped():
        return cards.card('left', fig) is None or bool(cards.check('left', fig, en.ev[mark:], ctx))

    def breaks(t):
        near = lefts[bisect.bisect_left(ons, t - 2.5) : bisect.bisect_right(ons, t + 2.5)]
        return {
            (k, b): r
            for k, b, r in hands.judge(
                [g for g, _ in settle.build(en, 'L', [], events=near)], en.level, MARGIN, limits=en.limits
            )[0]
            if k != 'own move'
        }

    whole, base, n_written = shaped(), (None, None), 0
    for t, n in _bass_line(en, row, part):
        i = bisect.bisect_left(places, t - NEAR / 2 - 1e-9)
        if i == len(places) or places[i] > t + NEAR / 2 + 1e-9:
            continue
        g, c = at[places[i]], en.f.chord_at(places[i])
        low = min(g, key=lambda e: e['pitch'])
        if c is None or low['kind'] not in BASSES and len(g) > 1:
            continue
        # the figure's bass in its register, a note between in the bass's own
        ref, root = low['pitch'] if low['kind'] in BASSES else n.pitch, _root(c, floor)
        q = min(
            (x for x in range(max(23, floor - 5), floor + 17) if x % 12 == n.pitch % 12),
            key=lambda x: (abs(x - ref), x),
            default=None,
        )
        q = None if q is None else _may_lie(en, c, places[i], q, root, base[1] if base[0] == c.start else None)
        pair = next((e for e in g if e['pitch'] == low['pitch'] + 12 and len(g) > 1), None)
        others = [e['pitch'] for e in g if e is not low and e is not pair]
        if (
            q is not None
            and q % 12 != root % 12
            and any(abs(p - q) in CLASH for p in tune_there(en, places[i], places[i] + max(1.0, low['dur'])))
        ):
            q = None  # a passing note that would ring a semitone (and octaves) from the tune
        new = [] if q is None else [q, q + 12] if pair else [q]
        if not new or others and (max(new) >= min(others) or not clear_low(new + others)):
            continue
        if q != low['pitch']:
            was, before = (low['pitch'], low['kind'], low['off'], low['prio']), breaks(places[i])
            low['pitch'] = q
            if pair:
                pair['pitch'] = q + 12
            if low['kind'] not in BASSES:
                low['kind'], low['prio'], low['off'] = 'bass', 55, low['off'] + 4
            after = breaks(places[i])
            if (
                any(k not in before or r > before[k] + 1e-9 for k, r in after.items())
                or any(abs(b - places[i]) < 1e-6 for _, b in after)
                or whole
                and not shaped()
            ):
                low['pitch'], low['kind'], low['off'], low['prio'] = was
                if pair:
                    pair['pitch'] = was[0] + 12
                continue
        for e in (low, pair) if pair else (low,):
            _evidence(e, 'bass', n.part, [[n.id, t]])
        if places[i] - c.start < NEAR and base[0] != c.start:
            base = (c.start, q)
        n_written += 1
    return n_written


def drums(en, row, cs, part, beat_family=False):
    """The drums variant: from band 3 the kick and snare on eighth places, the kick a low octave, the snare the root and
    fifth (the beat family: the chord); 4 the snare within W of the kick; 5 beyond it, where the hand can move. Chord
    starts the drums leave keep their root (an anchor, not credited)."""
    from .left import MARGIN, ceiling, low_of, mid_chord, reach_up, strike

    band, p = int(en.level), row.left
    low, off = low_of(en, row, 28), p.get('off', 0)
    kicks, snares = drum_strokes(en, row)
    starts = {round(c.a, 3): c for c in cs if c.length >= 0.9}
    hits = {}  # place: ('B' kick or 'C' snare, the source note or None)
    for t, n in snares:
        hits.setdefault(round(t * 2) / 2, ('C', n, t))
    for t, n in kicks:
        hits[round(t * 2) / 2] = ('B', n, t)
    runs = [e['on'] for e in en.ev if e.get('card') == 'drum_fill' and e['hand'] == 'R' and e['row'] == row.n]
    # nothing in a fill the right hand plays (the same strokes were played in both hands), but a chord's own bass, below
    if runs:
        from .borrow import fill_spans

        full = [
            (a, b)
            for w in (row.spec.get('parts') or {}).get('found') or []
            for a, b in fill_spans(en, row, w)
            if any(a - EPS <= t < b - EPS for t in runs)
        ]
        hits = {t: x for t, x in hits.items() if not any(a - EPS <= t < b - EPS for a, b in full)}
    for t in starts:  # a chord begins on its bass, a snare's stroke there too
        hits[t] = ('B', *hits.get(t, ('B', None, None))[1:])
    arm, kept = en.limits[3] * MARGIN, []
    for t in sorted(hits, key=lambda t: (-(6 if t in starts else 2 if hits[t][0] == 'C' else 0) - en.weight(t), t)):
        if all(en.ms(min(t, m), max(t, m)) >= arm for m in kept):
            kept.append(t)
    kept.sort()
    prev = None
    for i, t in enumerate(kept):
        stop = kept[i + 1] if i + 1 < len(kept) else row.end
        c = en.f.chord_at(t)
        kind, n, at = hits[t]
        matched = [[n.id, at]] if n is not None and abs(at - t) <= NEAR + 1e-9 else None
        mark = len(en.ev)
        if kind == 'B':
            b = sung(en, row, c, t, _root(c, low), prev)
            strike(
                en,
                'bass1' if t in starts else 'bass',
                t,
                min(stop - t, 1.0),
                [b, b + 12],
                off - (4 if t in starts else 8),
                gate=0.9,
            )
            prev = b
        elif beat_family:
            got = mid_chord(en, row, t, min(stop, t + 0.75), None, reach_up(en, t, _root(c, low), min(stop - t, 1.0)))
            if got:
                strike(en, 'mid', t, min(stop - t, 0.75), got, off - 17, gate=0.5)
        else:
            b = prev if prev is not None else _root(c, low)
            fifth = (c.root + 7) % 12
            # band 4 within W (12) of the kick, band 5 beyond it
            base = b + 12 if band <= 3 else b + (7 if band == 4 else 12)
            if row.n in getattr(en, 'lifted', ()):  # the gate's label kept: the snare's chord an octave higher
                base += 12
            r = next(q for q in range(base, base + 12) if q % 12 == c.root)
            f = next(q for q in range(r + 1, r + 13) if q % 12 == fifth)
            # under whatever the right hand plays there; the far leap where the hand has the time for it, else within W
            top = ceiling(en, t, min(stop, t + 0.75), row, f + 12)
            if (
                band == 5
                and r - b <= 12
                and f + 12 <= top
                and not (i and en.ms(kept[i - 1], t) < hands.need(r + 12 - b, en.level, en.limits) * MARGIN)
            ):
                r, f = r + 12, f + 12
            while f > top and r - 12 >= b:
                r, f = r - 12, f - 12
            strike(en, 'mid', t, min(stop - t, 0.75), [r, f], off - 17, gate=0.5)
        for e in en.ev[mark:]:
            _evidence(e, 'drums', part, matched)


def bass(en, row, cs, part):
    """The bass variant: the song's own bass line, as today's `line` plays one: in octaves where the planner's
    brilliance asks for them (its own .42), no closer than today's `march` steps in them there (the division of the
    pulse nearest to 2.4 + 3.4 times the brilliance a second), the strong places first, and, in the place of `line`,
    the middle chord it puts on a pulse the line leaves free (the other figures of the family are bare lines, and
    stay so: with chords 31 rows of 808 at preset 5 read as bass and chord). Band 2 roots on the bass's own places; 3
    its own pitches, passing notes and signed steps kept; 4 and 5 its octave leaps too. A chord start the bass leaves
    keeps its root. In a chord's first half no note goes under its bass (H7: whole verses lost their bass to it)."""
    from .left import MARGIN, low_of, mid_chord, reach_up, strike

    band, p = int(en.level), row.left
    low, off = low_of(en, row, 28), p.get('off', 0)
    bright = en.brilliance(row)
    octave = p.get('octave', bright >= 0.42)
    roof = low + 12 + (3 if octave else 7)  # today's line's register
    far = low + (15 if octave else 24)  # and how high an octave leap may go
    starts = {round(c.a, 3): c for c in cs}
    attacks = parts.cluster(en.f.song, [n for _, n in bass_notes(en, row, part)])
    d = offset(en, row)
    line = [(round(on + d, 6), min(ns, key=lambda n: n.pitch)) for on, ns in attacks.items()]
    step, arm, kept = en.limits[1] * MARGIN, en.limits[3] * MARGIN, []
    for t, n in sorted(line, key=lambda x: (-(5 if round(x[0], 3) in starts else 0) - en.weight(x[0]), x[0])):
        if all(en.ms(min(t, m[0]), max(t, m[0])) >= step for m in kept):
            kept.append((t, n))
    have = {round(t, 3) for t, _ in kept}
    places = sorted(kept + [(c.a, None) for t, c in starts.items() if t not in have], key=lambda x: x[0])
    ts, wide = [t for t, _ in places] + [row.end], []  # the places in octaves: the strong ones first
    _, beat = en.pulse(row.start)
    apart = beat / en.division(row.start, p.get('rate', 2.4 + 3.4 * bright), cap=1000 / arm, uneven=False)
    for i in (
        sorted(range(len(places)), key=lambda i: (-(5 if round(ts[i], 3) in starts else 0) - en.weight(ts[i]), ts[i]))
        if octave
        else ()
    ):
        if (
            (i == 0 or en.ms(ts[i - 1], ts[i]) >= arm)
            and (i + 1 == len(places) or en.ms(ts[i], ts[i + 1]) >= arm)
            and all(
                abs(ts[i] - ts[k]) >= apart - 1e-3 and en.ms(min(ts[i], ts[k]), max(ts[i], ts[k])) >= arm for k in wide
            )
        ):
            wide.append(i)
    last, before, base = None, None, (None, None)  # the last key, the song's own pitch there, a chord's own bass key
    for i, (t, n) in enumerate(places):
        stop = places[i + 1][0] if i + 1 < len(places) else row.end
        c, first = en.f.chord_at(t), round(t, 3) in starts
        root = q = _root(c, low)
        if n is not None:
            q = n.pitch
            while q >= roof:
                q -= 12
            while q < low - 4:
                q += 12
            if band == 2:
                q = min((x for x in range(q - 6, q + 7) if x % 12 == c.root), key=lambda x: (abs(x - q), x))
            elif band == 3 and last is not None and abs(q - last) == 12:
                q = last  # band 3 keeps steps, not the octave leaps
            elif band >= 4 and last is not None and before is not None and abs(n.pitch - before) == 12:
                q = last + n.pitch - before  # its own octave leap
                if not low - 4 <= q <= far:
                    q = last
            # H7's own words (`check.bass_holds`): lowest in a chord's first half lies its bass, or the song's where it
            # has one pitch there
            half = c.start + (c.end - c.start) / 2
            own = {m.pitch % 12 for m in en.f.bass if c.start - EPS <= m.on < half - EPS}
            if t < half - EPS and q % 12 not in {root % 12} | (own if len(own) == 1 else set()):
                # so the chord's bass is struck at its start, and the line's other notes there lie over it
                if t - c.start < NEAR:
                    q = root
                elif base[0] == c.start and q < base[1]:
                    q += 12
        if t - c.start < NEAR and base[0] != c.start:
            base = (c.start, q)
        mark = len(en.ev)
        strike(
            en,
            'bass1' if first else 'bass',
            t,
            min(stop - t, 1.0 if n is None else max(n.dur, 0.5)),
            [q, q + 12] if i in wide else [q],
            off - (5 if n is None else 4 if first else 8),
            gate=0.95,
        )
        for e in en.ev[mark:]:
            _evidence(
                e, 'bass', n.part if n is not None else part, [[n.id, round(n.on + d, 6)]] if n is not None else None
            )
        last, before = q, n.pitch if n is not None else None
        if not p.get('chords', p.get('fig') == 'line'):
            continue
        _, beat = en.pulse(t)  # a middle chord where the line leaves a pulse free (`left.line`)
        for x in en.grid(t + 0.01, stop - 0.01, 2):
            whole = en.weight(x) >= 1 if en.f.bar_at(x).mixed else abs((x - t) / beat - round((x - t) / beat)) < 0.02
            if x - t >= beat - EPS and stop - x >= 0.5 * beat - EPS and en.weight(x) >= 0 and whole:
                mark = len(en.ev)
                got = mid_chord(en, row, x, min(stop, x + beat), None, reach_up(en, x, q, min(x - t, stop - x)))
                strike(en, 'mid', x, min(0.5 * beat, stop - x), got, off - 21, gate=0.8)
                for e in en.ev[mark:]:
                    _evidence(e, 'bass', part, None)


def _tones(chord, lo, hi):
    pcs = sorted(set(chord.pcs) if hasattr(chord, 'pcs') else {chord.root})
    return [q for q in range(lo, hi + 1) if q % 12 in pcs]


def figure(en, row, cs, part, card='figure'):
    """The figuration part's shape re-voiced on each chord (`figure` from band 3; `quiet`, broken chords on its rhythm,
    from 2): each attack keeps its place, and its rank among its bar's pitches picks the chord tone of the same rank
    over the root. A chord begins on its bass, the part's attack there or a stroke of its own (Herringbone at 3 had
    31 chords without one)."""
    from .left import low_of, strike

    p = row.left
    low, off = low_of(en, row, 36), p.get('off', 0)
    notes = source(en, row, part)
    if not notes:
        return
    attacks = parts.cluster(en.f.song, [n for _, n in notes])
    d = offset(en, row)
    by_bar = {}
    for on, ns in attacks.items():
        by_bar.setdefault(en.f.bar_at(on + d).n, []).append((round(on + d, 6), max(ns, key=lambda n: n.pitch)))
    starts, places = [c.a for c in cs], sorted(round(on + d, 6) for on in attacks)
    for c in cs:
        if not any(abs(t - c.a) < NEAR for t in places):  # no attack at the chord's start: its bass alone there
            nxt, mark = next((t for t in places if t > c.a), c.b), len(en.ev)
            strike(en, 'bass1', c.a, max(0.1, min(c.b, nxt) - c.a), [_root(c.chord, low)], off - 8, gate=0.95)
            for e in en.ev[mark:]:
                _evidence(e, card, part, None)
    for bar_n, line in sorted(by_bar.items()):
        pitches = sorted({n.pitch for _, n in line})
        for i, (t, n) in enumerate(line):
            stop = line[i + 1][0] if i + 1 < len(line) else min(row.end, en.f.bars[bar_n - 1].end)
            c = en.f.chord_at(t)
            tones = _tones(c, _root(c, low), _root(c, low) + 19)
            rank = pitches.index(n.pitch) if card == 'figure' else i % max(1, min(len(tones), 4))
            first = any(abs(t - s) < NEAR for s in starts)
            q = tones[min(rank, len(tones) - 1)] if tones and not first else _root(c, low)
            mark = len(en.ev)
            strike(
                en,
                'bass1' if first else 'mid',
                t,
                max(0.1, min(stop - t, n.dur)),
                [q],
                off - (8 if first else 14),
                gate=0.9,
            )
            for e in en.ev[mark:]:
                _evidence(e, card, part, [[n.id, t]])


def held(en, row, cs, part):
    """The chords held (`held` from band 2): at each chord's start, two tones at band 2 and three from band 3, held to
    its end, in one stroke and inside the hand's span (the bass and the tones over it were two gestures at one
    instant, which no hand passes), from where the song's silences let it sound; credited where the held part strikes
    within a 32nd."""
    from itertools import combinations
    from .check import CLASH, clear_low, playable
    from .left import low_of, strike, tune_there

    band, p, span = int(en.level), row.left, getattr(en.limits, 'width', 12)
    low, off = low_of(en, row, 36), p.get('off', 0)
    ons = {}
    for t, n in source(en, row, part):
        ons.setdefault(t, n)
    for c in cs:
        room = playable(c.a, c.b, en.f.keeps)
        if room is None:
            continue
        # the lowest tones that stand clear of the bass, of each other and of the tune
        b, sung_ = _root(c.chord, low), tune_there(en, *room)
        over = [
            q
            for q in _tones(c.chord, b + 1, b + min(16, span))
            if q % 12 != b % 12 and not any(abs(p - q) in CLASH for p in sung_)
        ]
        tones = next(
            (list(x) for k in range(1 if band == 2 else 2, 0, -1) for x in combinations(over, k) if clear_low([b, *x])),
            [],
        )
        at, mark = (
            min((t for t in ons if abs(t - room[0]) <= NEAR + 1e-9), key=lambda t: abs(t - room[0]), default=None),
            len(en.ev),
        )
        strike(en, 'bass1', room[0], room[1] - room[0], [b] + tones, off - 5, gate=0.95)
        for e in en.ev[mark:]:
            if e['pitch'] != b:
                e['off'] -= 9
            _evidence(e, 'held', part, [[ons[at].id, at]] if at is not None else None)


def play(en, row, cs, card, part):
    """Write the variant; its figure name in the row's left becomes the card's."""
    fam = parts.FAMILY.get(row.left.get('fig'), 'still')
    if card == 'drums':
        drums(en, row, cs, part, beat_family=fam == 'beat')
    elif card == 'bass':
        bass(en, row, cs, part)
    elif card in ('figure', 'quiet'):
        figure(en, row, cs, part, card)
    elif card == 'held':
        held(en, row, cs, part)


def record(row, card, part, why):
    """The row's `take` for the left hand, one entry a window: the variant and its part, or why none; what the plan
    named and the row could not play is among its `refused`, with why."""
    rec = row.spec.get('parts')
    if not isinstance(rec, dict):
        return
    told = (rec.get('set') or {}).get('left')
    if isinstance(told, dict):
        want = told.get('variant') or told.get('part') or 'part'
        left_out = [x for x in rec.get('refused') or [] if not x.startswith('left ')] + (
            [f'left {want}: {why}'] if not card or told.get('variant') not in (None, card) else []
        )
        if left_out:
            rec['refused'] = sorted(left_out)
        else:
            rec.pop('refused', None)
    n = max(1, len(rec.get('found') or []))
    left = (
        {
            'variant': card,
            'part': part,
            **(
                {'why': why}
                if card == 'under' and not (isinstance(told, dict) and told.get('variant') == 'under')
                else {}
            ),
        }
        if card
        else {'variant': None, 'why': why}
    )
    takes = (
        rec.get('take')
        if isinstance(rec.get('take'), list) and len(rec['take']) == n
        else [{'window': k + 1} for k in range(n)]
    )
    names = low_parts(row, part) if card in ('bass', 'under') else [part] * n  # each window's own bass
    # beside the cards the right hand took
    rec['take'] = [{**t, 'left': {**left, 'part': p} if card else dict(left)} for t, p in zip(takes, names)]
