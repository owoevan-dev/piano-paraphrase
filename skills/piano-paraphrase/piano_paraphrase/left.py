"""The left hand's figures. Each works chord by chord: a new chord starts on its bass, the figure keeps its shape
through a row and turns in the row's last bar."""

import collections
import copy

from .chords import pitch
from .figures import approach, arch, clear, contour, cycle, grip, ladder, middle, near, stack, tones, twice
from . import cards, growing, hands, profile
from .song import EPS

MARGIN = 1.05
# token figures for a group of pulses: one token a step. B bass octave, b bass, F fifth octave, f fifth, C middle chord,
# c its upper two notes, A octave leading to the next bass, a the same single, a dot a rest
PATTERNS = {
    'bounce': {
        'simple2': ('b C', 'b . c . ', 'b . C .'),
        'simple3': ('b C C', 'b . C . C .', 'b C c'),
        'compound2': ('b . C f . C', 'b . C C . C'),
        'compound3': ('b . C C . C C . C',),
    },
    'bounce332': {'simple4': ('B c c F c c B c', 'B . c F . c B c')},
    'leap': {
        'simple2': ('B . C C', 'B . C A'),
        'simple3': ('B . C C C A', 'B . C . C C'),
        'compound2': ('B . C F . C', 'B . C C . A'),
        'compound3': ('B . C C . C F . A',),
    },
    'gallop': {
        'simple2': ('B C C F', 'B C C A'),
        'simple3': ('B C C C F C', 'B C C F C A'),
        'compound2': ('B C C F C C', 'B C C F C A'),
        'compound3': ('B C C F C C B C A',),
    },
    'habanera': {'simple2': ('b . . f b . f .',)},  # dotted eighth, sixteenth, two eighths
    'montuno': {'simple2': ('b . . C', '. C . C')},  # the chord off the beat, in turns over two groups
}


class Cell:
    """A stretch of one chord inside one bar."""

    def __init__(self, a, b, chord, bar, last_bar, nxt):
        self.a, self.b, self.chord, self.bar, self.last_bar, self.next = a, b, chord, bar, last_bar, nxt
        self.length = b - a


def cells(en, row):
    out = []
    bars = en.f.bars[row.first - 1 : row.last]
    for bar in bars:
        for a, b, c in en.f.chords_in(bar.start, bar.end):
            out.append(Cell(a, b, c, bar, bar is bars[-1] and len(bars) > 1, None))
    for x, y in zip(out, out[1:]):
        x.next = y
    if out and row.end < en.f.length - EPS:
        c = en.f.chord_at(row.end)
        out[-1].next = Cell(row.end, row.end + 1, c, None, False, None) if c else None
    return out


def low_of(en, row, default):
    v = row.left.get('low')
    return pitch(v) if v is not None else default


# each figure's own lowest bass where the plan names none (the figures below)
FIRST_LOW = {
    'hold': 36,
    'rock': 36,
    'wave': 33,
    'rush': 28,
    'bounce': 36,
    'leap': 28,
    'pulse': 31,
    'line': 28,
    'kit': 28,
    'pillar': 26,
    'tremolo': 26,
    'march': 28,
    'bells': 33,
    'alberti': 48,
    'nocturne': 33,
    'boogie': 36,
    'walking': 31,
    'shell': 33,
    'drone': 36,
    'hemiola': 36,
    'stride': 28,
    'habanera': 36,
    'montuno': 36,
    'motor': 33,
    'deep_dyads': 28,
    'pedal_line': 33,
}


def first_low(en, row):
    """The lowest bass a row's planned figure takes: where a bass walking into that row, or out of it, should be."""
    if row.left.get('fig') in growing.FIGURES:
        return growing.first_low(en.level, row)
    return low_of(en, row, FIRST_LOW.get(row.left.get('fig'), 36))


def ceiling(en, a, b, row, default):
    """The highest key the left hand may take in [a, b): the plan's, and under whatever the right hand plays there."""
    v = row.left.get('top')
    top = pitch(v) if v is not None else default
    right = [
        e['pitch'] for e in en.ev if e['hand'] == 'R' and e['on'] < b - EPS and e['on'] + min(e['dur'], 2) > a + EPS
    ]
    return min([top] + [min(right) - 1] if right else [top])


def tune_there(en, a, b):
    """The tune notes sounding in [a, b): what the middle chord must not rub against."""
    return tuple(
        {e['pitch'] for e in en.ev if e['voice'] == 'tune' and e['on'] < b - EPS and e['on'] + e['dur'] > a + EPS}
    )


def bass(chord, low):
    return near(chord.bass, low, low + 11)


def free(en, t):
    return not en._taken('L', t) and not en.f.protected(t, scope='all')


def again(en, c, key):
    """Whether a bar would strike a bass again that the hand struck too lately for a second time: its chord came in ahead
    of the bar, and the bass struck there, in whatever octave, is still the chord's (a row's edge cuts a chord in two)."""
    before = en.f.chord_at(c.a - 0.01) if c.a > 0.01 else None
    return (
        before is not None
        and before.symbol == c.chord.symbol
        and any(
            e['hand'] == 'L' and (e['pitch'] - key) % 12 == 0 and 0 < en.ms(e['on'], c.a) < en.limits[2] * MARGIN
            for e in en.ev
        )
    )


def strike(en, kind, on, dur, ps, off, own=False, **more):
    """A stroke of the left hand's, where the song lets it be. `own`: notes of the song's own bass, which stay what they
    are."""
    if ps and free(en, on):
        # the bar's bass under a chord that began before: it may give way
        if (
            kind == 'bass1'
            and abs(en.f.chord_at(on).start - on) > EPS
            and not any(abs(b - on) < EPS for a, b, s in en.f.keeps if s == 'all')
        ):
            kind = 'bass'
        en.chord('L', 'left', on, dur, sorted(ps if own else en.may_add(on, ps)), off, kind, **more)


# what a figure turns into when the hand cannot do it at this setting and tempo: the same idea, simpler
SIMPLER = {
    'bounce/plain': 'bounce/slow',
    'rush': 'wave',
    'pillar': 'wave',
    'wave': 'rock',
    'leap': 'bounce',
    'kit': 'bounce',
    'line': 'bounce',
    'tremolo': 'pulse',
    'march': 'bounce',
    'pulse': 'bounce',
    'rock': 'hold',
    'bounce': 'bounce/slow',
    'bounce/slow': 'hold',
    'bells': 'hold',
    'alberti': 'rock',
    'nocturne': 'wave',
    'boogie': 'bounce',
    'walking': 'bounce',
    'shell': 'hold',
    'drone': 'hold',
    'hemiola': 'hold',
    'stride': 'bounce',
    'habanera': 'bounce',
    'montuno': 'bounce',
    'motor': 'rock',
    'deep_dyads': 'bounce',
    'pedal_line': 'hold',
    'grouped': 'grow',
    'own_bass': 'grow',
    'grow': 'hold',
}
# the notes a second these figures ask for where the row names none
FASTEST = {'rush': 11.5, 'pillar': 11.5, 'wave': 6.5}
SLOW = {1: 'b', 2: 'b . C . | b . C .', 3: 'b . C', 4: 'b | C'}


def named(en, row):
    """New mode: whether the plan's `set` names a part of the song for the row's left hand."""
    rec = row.spec.get('parts') if hasattr(en.level, 'settings') else None
    return isinstance(rec, dict) and isinstance((rec.get('set') or {}).get('left'), dict)


def pace(en, row, cs):
    """(The steps a pulse of a wave, a rush or a pillar, the notes a second they make): the division nearest to the
    row's `rate`, under its `most`."""
    p, t = row.left, cs[0].a
    div = en.division(t, p.get('rate', FASTEST[p['fig']]), cap=p.get('most'), uneven=en.sec.bpm(t) < 120)
    a, length = en.pulse(t)
    return div, div / (en.sec(a + length) - en.sec(a))


def play(en, row):
    other = row.left.get('alternate')
    if not other:
        return play_one(en, row)
    bars = en.f.bars[row.first - 1 : row.last]  # two figures in turn, bar by bar
    main = {k: v for k, v in row.left.items() if k != 'alternate'}
    gave, new, took = [], hasattr(en.level, 'settings') and row.src is not None, []
    for k, bar in enumerate(bars):
        sub = copy.copy(row)
        sub.first, sub.last, sub.start, sub.end = bar.n, bar.n, bar.start, bar.end
        # the bar of the song it plays (the first bar's bass was played in all of them)
        if new:
            sub.src = row.src + k
        sub.left = (
            dict(main)
            if k % 2 == 0
            else {**{x: v for x, v in main.items() if x in ('low', 'top', 'off')}, 'fig': other}
        )
        want = sub.left['fig']
        play_one(en, sub)
        # a bar's figure that gave way: what it played, and why
        if sub.left['fig'] != want:
            gave.append(
                {
                    'bar': bar.n,
                    'asked': want,
                    'played': sub.left['fig'],
                    **({'why': sub.left['why']} if sub.left.get('why') else {}),
                }
            )
        if sub.left.get('variant'):
            took.append((sub.left['variant'], sub.left.get('part')))
    if gave:
        row.left = {**row.left, 'gave': gave}
    # the row's record: what most of its bars took, not what its last bar did
    if new and took and getattr(en, 'variants', True):
        from . import variants

        variants.record(row, *collections.Counter(took).most_common(1)[0][0], None)


def play_one(en, row):
    fig = row.left['fig']
    if fig == 'none' and not named(en, row):
        return
    cs = cells(en, row)
    if not cs or cards.idle(fig, row, en.f.keeps):
        return
    en.mid = None if row.n == 0 else en.mid
    asked, mid = fig, en.mid
    first = len(en.ev)
    if hasattr(en.level, 'settings'):  # new mode: the song's own part in the row's family
        from . import borrow, variants

        if borrow.unison(en, row):  # the riff in the tune in unison (4.2): the left plays the tune
            row.left = {**row.left, 'fig': 'unison riff', 'asked': asked, 'variant': 'unison riff'}
            if getattr(en, 'variants', True):
                variants.record(row, 'unison riff', None, None)
            en.tag(first, 'left:unison riff')
            return
        card, part, why = variants.choose(en, row)
        if card and card != 'under':
            variants.play(en, row, cs, card, part)
            if en.ev[first:] and not en._stripped(en.ev[first:]):
                row.left = {**row.left, 'fig': card, 'asked': asked, 'variant': card, 'part': part}
                variants.record(row, card, part, None)
                en.tag(first, f'left:{card}')
                return
            del en.ev[first:]
            card, part, why = 'under', variants.low_part(en, row), 'the hand cannot keep it'
        if fig == 'none':  # a part named for a hand without a figure: that or nothing
            if getattr(en, 'variants', True):
                variants.record(
                    row,
                    None,
                    None,
                    'no figure there to lay over the bass'
                    if card == 'under' and why in (None, 'the bass strikes nowhere with the figure')
                    else why,
                )
            return
        under, why_left = (part, why) if card == 'under' else (None, None)
        if getattr(en, 'variants', True):  # the comparison with today's figure records nothing
            variants.record(row, None, None, why)
    crowd, slowed = len(cs) / (row.last - row.first + 1) >= 1.5, 0
    while True:
        mark = len(en.ev)
        if fig == 'bounce/plain':
            row.left = {k: v for k, v in row.left.items() if k != 'pattern'}
        if fig == 'bounce/slow':
            row.left = {
                **row.left,
                'fig': 'bounce',
                'pattern': SLOW.get(len(cs[0].bar.pulses), 'b . C'),
                'fifths': False,
            }
        why = {
            'hold': hold,
            'rock': rock,
            'wave': wave,
            'rush': wave,
            'bounce': tokens,
            'leap': tokens,
            'pulse': pulse,
            'line': line,
            'kit': kit,
            'pillar': pillar,
            'tremolo': tremolo,
            'march': march,
            'bells': bells,
            'alberti': alberti,
            'nocturne': nocturne,
            'boogie': boogie,
            'walking': walking,
            'shell': shell,
            'drone': drone,
            'hemiola': hemiola,
            'stride': stride,
            'habanera': tokens,
            'montuno': tokens,
            'motor': motor,
            'deep_dyads': deep_dyads,
            'pedal_line': pedal_line,
            'grow': growing.play,
            'grouped': growing.play,
            'own_bass': growing.play,
        }[row.left['fig']](en, row, cs)
        if isinstance(why, str):  # no pattern for a bar's pulses: the row gives way to hold
            del en.ev[mark:]
            en.missing.append(f'{why}, so hold')
            fig, en.mid = 'hold', mid
            row.left = {
                **{k: v for k, v in row.left.items() if k in ('low', 'top', 'off')},
                'fig': 'hold',
                'why': 'pulses',
            }
            continue
        on_time(en, row, cs, mark)
        together(en, row, mark)
        formed = _formed(en, row, mark)
        # nor a figure cleanup's relieve would empty (rock in 9/8 aksak)
        if (
            fig == 'hold'
            or fig not in SIMPLER
            or (formed and not too_much(en, en.ev[mark:]) and not en._stripped(en.ev[mark:]))
        ):
            break
        del en.ev[mark:]
        if row.left['fig'] in growing.FIGURES:  # the same hand, one step plainer
            row.left = growing.simpler(en.level, row, 'hand' if formed else 'steps')
            fig, en.mid = row.left['fig'], mid
            continue
        # new mode: the same figure at the next slower division before a simpler one (a quicker hand chose eight to the
        # pulse, could not keep them, and played a wave half as fast as a slower hand's six)
        if formed and slowed < 2 and fig in FASTEST and hasattr(en.level, 'settings'):
            div, fast = pace(en, row, cs)
            if div > 3:
                slowed, en.mid = slowed + 1, mid
                row.left = {**row.left, 'most': fast * 0.99, 'why': 'hand'}
                continue
        fig, en.mid = 'bounce/plain' if fig == 'bounce' and row.left.get('pattern') else SIMPLER[fig], mid
        if fig == 'bounce/slow' and crowd:  # one stroke a chord would leave only basses
            fig = 'hold'
        row.left = {k: v for k, v in row.left.items() if k in ('low', 'top', 'off')}
        row.left['fig'] = fig.split('/')[0]
        # the hand cannot keep it, or its own shape cannot form at this setting and tempo
        row.left['why'] = 'hand' if formed else 'steps'
    if 'most' in row.left:  # what it runs at, in place of the bound it was found by
        row.left['rate'] = round(pace(en, row, cs)[1], 1)
        del row.left['most']
        row.left['asked'] = asked
    if row.left['fig'] != asked:  # also where the figure itself gave way (kit without drums, line without a bass)
        row.left['asked'] = asked
    # new mode: the planner's figure over the song's bass
    if hasattr(en.level, 'settings') and under and variants.under(en, row, first, under):
        row.left = {**row.left, 'variant': 'under', 'part': under}
        if getattr(en, 'variants', True):
            variants.record(row, 'under', under, why_left)
    en.tag(first, f'left:{row.left["fig"]}')


def _formed(en, row, mark):
    """Whether the figure just laid shows its own defining pattern (the registry's, `cards.json`): a wave that has no
    room to come back, a pulse with no chord to repeat, are not themselves at this tempo."""
    fig = row.left['fig']
    # the figures whose shape wants steps: an arch, a chord again, a broken chord
    if fig not in ('wave', 'rush', 'pulse', 'rock') + BATCH1 + growing.FIGURES or cards.card('left', fig) is None:
        return True
    # the row's bars, as the report's check has them (walking reads their pulses)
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
        'left until': cards.left_until(row),
    }
    return bool(cards.check('left', fig, en.ev[mark:], ctx))


def cut_in(places):
    """How strokes inside a pulse, each at its share of it, divide it: by three (3), by two (2), or by neither alone (0)."""
    third, half = (any(abs(x - y) < 0.03 for x in places for y in ys) for ys in ((1 / 3, 2 / 3), (1 / 4, 1 / 2, 3 / 4)))
    return 0 if third == half else 3 if third else 2


def together(en, row, mark=0):
    """At difficulty 1 and 2 no pulse goes in threes in one hand and in twos in the other: there the left hand keeps the
    pulse's first stroke alone, held to its end. Not in a trial, by which the older planner compares techniques at every
    setting: it chooses as it did."""
    if profile.difficulty(en.level) > 2 or getattr(en, 'trial', False):
        return
    for bar in en.f.bars[row.first - 1 : row.last]:
        for o, d in bar.pulses:
            a, b = bar.start + o, bar.start + o + d
            if en.swung(a):
                continue
            inside = [
                e for e in en.ev if a + EPS < e['on'] < b - EPS and not e.get('roll')
            ]  # (a rolled chord is one stroke)
            laid = {id(e) for e in en.ev[mark:]}
            mine = [e for e in inside if e['hand'] == 'L' and id(e) in laid]
            over = [e for e in inside if e['hand'] == 'R']
            if {cut_in([(e['on'] - a) / d for e in es]) for es in (mine, over)} == {2, 3}:
                gone = {id(e) for e in mine}
                en.ev[mark:] = [e for e in en.ev[mark:] if id(e) not in gone]
                for e in en.ev[mark:]:
                    if e['hand'] == 'L' and abs(e['on'] - a) < EPS:
                        e['dur'] = max(e['dur'], round(d, 6))


def on_time(en, row, cs, mark):
    """A chord that begins where the figure has no stroke still gets its bass there, and what the figure holds from the
    chord before ends. After a stop of the band both come in again with it."""
    mine = en.ev[mark:]
    struck = {round(e['on'], 3) for e in mine if e['hand'] == 'L'}
    low = low_of(
        en,
        row,
        28
        if row.left.get('octave') or row.left['fig'] in ('leap', 'pillar', 'march', 'tremolo', 'kit', 'line')
        else 36,
    )
    for c in cs:
        if abs(c.chord.start - c.a) > EPS or c.length < 0.45 or round(c.a, 3) in struck or not free(en, c.a):
            continue
        if not getattr(en, 'trial', False) and again(en, c, bass(c.chord, low)):
            continue
        for e in mine:
            if e['hand'] == 'L' and e['on'] < c.a - EPS < e['on'] + e['dur']:
                e['dur'] = round(c.a - e['on'], 6)
        strike(en, 'bass1', c.a, min(c.length, 1.0), [bass(c.chord, low)], row.left.get('off', 0) - 6)
    for a, b, s in en.f.keeps:
        if s != 'all' or not row.start - EPS <= b < row.end - EPS or round(b, 3) in struck or not free(en, b):
            continue
        c = en.f.chord_at(b)
        stop = min([c.end] + [x for x, _, k in en.f.keeps if k == 'all' and x > b + EPS])
        if any(abs(x.a - b) < EPS and x.length >= 0.45 for x in cs):
            continue
        strike(en, 'bass1', b, min(stop - b, 1.0), [bass(c, low)], row.left.get('off', 0) - 5)


def too_much(en, ev):
    """Whether the hand would have to leave out more than one stroke in twelve."""
    by = {}
    for e in ev:
        if e['hand'] == 'L':
            by.setdefault(e['group'], []).append(e)
    gs = []
    for g in by.values():
        ks = sorted({e['pitch'] for e in g})
        at = {e['pitch']: en.sec(e['on']) * 1000 for e in g}
        gs.append(hands.group(0, ks, roll=any(e.get('roll') for e in g), beat=g[0]['on'], times=[at[k] for k in ks]))
    gs.sort(key=lambda g: g['t'])
    if len(gs) < 4:
        return False
    return (
        len({b[1] for b in hands.judge(gs, en.level, MARGIN, limits=en.limits)[0] if b[0] != 'own move'}) > len(gs) / 12
    )


# ---- broken chords
def lacking(chord, ps, tune=()):
    """The defining tones of a chord that neither these keys nor the tune sound."""
    have = {p % 12 for p in ps} | {p % 12 for p in tune}
    return chord.defining - have


def hold(en, row, cs):
    """A bass and its chord rolled through it, or placed after it."""
    p = row.left
    low = low_of(en, row, 36)
    off = p.get('off', 0)
    reach, step = en.limits[6], max(en.limits[7] + 6, 62)  # ms a key
    trial = getattr(en, 'trial', False)  # there the older planner compares techniques, and chooses as it did
    for c in cs:
        top = ceiling(en, c.a, c.b, row, 64)
        b = bass(c.chord, low)
        st = stack(c.chord, b, top, 6)
        _, d = en.pulse(c.a)
        tune = tune_there(en, c.a, c.b)
        long = c.length >= 1.9 * d
        a0, length = c.a, c.length
        # a chord with tensions that begins in a stop the song keeps: its bass and grip from where it can be played
        if c.chord.tensions:
            from .check import playable

            span = playable(c.a, c.b, en.f.keeps)
            if span is None:
                continue
            a0, length = span[0], span[1] - span[0]
            # the pulse it is played in, not the one before the stop (in 5/8 as 2+3 a grip a sixteenth early)
            _, d = en.pulse(a0)
        if c.chord.tensions and length >= 0.9 * d:  # jazz harmony: the bass first, then the grip over it
            g = grip(
                c.chord,
                en.mid,
                max(48, b + 7),
                min(67, top),
                3 if en.level <= 2 else 4,
                seventh_first=en.level >= 3,
                sung=frozenset(p % 12 for p in tune),
            )
            if g:
                # a chord of one pulse: the grip after the bass as the figures place it, a pulse of three eighths on its
                # last
                if length < 1.4 * d:
                    t = a0 + (1.0 if en.f.bar_at(a0).mixed and abs(d - 1.5) < EPS else 0.5 * d)
                else:
                    t = a0 + min(d, length / 2)
                    # unequal pulses (5/8 as 3+2): the pulse start nearest, as the held figure's own
                    if en.f.bar_at(t).mixed:
                        t = min(
                            en.grid(a0 + 0.01, c.b - 0.01, 1) or [t],
                            key=lambda x: (round(abs(x - t), 6), -en.weight(x)),
                        )
                strike(en, 'bass1', a0, length, [b], off - 7)
                strike(en, 'mid', t, c.b - t, g, off - 15)
                en.mid = g
                continue
        # a short jazz chord: the bass and its grip in one stroke, where one hand takes them struck together (an octave,
        # four keys: `settle.grips`; G2 with F3 to D4 is no hand's chord); else the bass, and completion gives its tones
        # where a hand has room
        if c.chord.tensions and length < 0.9 * d:
            g = grip(
                c.chord,
                en.mid,
                max(48, b + 7),
                min(67, top),
                3 if en.level <= 2 else 4,
                seventh_first=en.level >= 3,
                sung=frozenset(p % 12 for p in tune),
            )
            if g and g[-1] - b <= 12 and len(g) <= 3:
                strike(en, 'bass1', a0, length, [b] + g, off - 9)
                en.mid = g
                continue
            strike(en, 'bass1', a0, length, [b], off - 8)
            continue
        if c.length < 0.9 * d or len(st) < 3:
            strike(en, 'bass1', c.a, c.length, [b] + ([b + 12] if p.get('octave') and b + 12 <= top else []), off - 8)
            continue
        keys = [st[0]]
        for q in st[1:]:
            if q - keys[0] <= reach and len(keys) < 4:
                keys.append(q)
        lately = not trial and again(en, c, b)
        roll = (
            p.get('roll', True)
            and len(keys) >= 3
            and free(en, c.a)
            and not (lacking(c.chord, keys, tune) and not long)
            and not lately
        )
        if roll:
            beat = step / (en.ms(c.a, c.a + 1))
            g = en.gid()
            for i, q in enumerate(keys):
                en.put(
                    'L',
                    'left',
                    c.a + i * beat,
                    c.length - i * beat,
                    q,
                    off - 10 + (0 if i == 0 else -3 + i),
                    'bass1' if i == 0 else 'mid',
                    g,
                    roll=True,
                )
        else:
            if not lately:
                strike(
                    en, 'bass1', c.a, c.length, [b] + ([b + 12] if p.get('octave') and b + 12 <= top else []), off - 7
                )
            keys = [b]
        # a plain band, or a hand of band 1-2 (new mode: no time for the grip's own stroke)
        if not long and (roll or c.length < 1.4 * d and (en.level < 3 or profile.difficulty(en.level) < 3)):
            continue
        t = c.a + (c.length / 2 if c.length < 3.5 * d or abs(d - 1.5) < EPS else 2 * d)
        if en.f.bar_at(t).mixed:  # unequal pulses (5/8 as 2+3): the pulse start nearest, a group's on a tie
            t = min(en.grid(c.a + 0.01, c.b - 0.01, 1) or [t], key=lambda x: (round(abs(x - t), 6), -en.weight(x)))
        more = [q for q in st if q > keys[-1]][:2] if roll else []
        need = lacking(c.chord, keys, tune)
        if len(more) < 2 or need - {q % 12 for q in more}:
            lo = max(48, b + 10)
            more = middle(c.chord, lo, max(lo + 5, top), 2 if roll else 3, en.mid, tune_there(en, t, c.b))
        if len(more) == 1 and roll and not need:  # one lonely note says nothing
            more = []
        if more and (p.get('second', True) or not roll):
            en.mid = more
            strike(en, 'mid', t, c.b - t, more, off - 17)


def with_colour(chord, st, tune, top):
    """A stack that lacks a third, seventh or altered tone (and the tune has none) gets it for its least telling upper
    note."""
    for pc in sorted(lacking(chord, st, tune)):
        if len(st) < 3:
            break
        plain = [i for i in range(2, len(st)) if st[i] % 12 not in chord.defining]
        i = plain[-1] if plain else None
        q = None if i is None else near(pc, st[i - 1] + 3, min(top, (st[i + 1] - 2) if i + 1 < len(st) else top), st[i])
        if q is not None and clear(st[i - 1], q):
            st = st[:i] + [q] + st[i + 1 :]
        else:
            q = near(pc, st[-1] + 2, top)
            if q is not None:
                st = st + [q]
    return st


def roomy(en, c, b, top, most, ceiling_):
    """A stack of at least four notes: where the tune lies too low for it, from the bass an octave down."""
    tune = tune_there(en, c.a, c.b)
    st = with_colour(c.chord, stack(c.chord, b, top, most), tune, ceiling_)
    while len(st) < 4 and b - 12 >= 26:
        b -= 12
        st = with_colour(c.chord, stack(c.chord, b, min(top, ceiling_), most), tune, ceiling_)
    return st, b


def plain(en, c, b, st, off):
    """Too little room or time for a figure: the bass, and what there is of the chord once over it."""
    _, d = en.pulse(c.a)
    strike(en, 'bass1', c.a, c.length, [b], off)
    over = [q for q in st[1:] if q - b <= 24][-2:]
    if c.length >= 1.9 * d and over:
        t = c.a + (2 * d if c.length >= 3.5 * d else d)
        if en.f.bar_at(t).mixed:  # unequal pulses: the pulse start nearest, a group's on a tie
            t = min(en.grid(c.a + 0.01, c.b - 0.01, 1) or [t], key=lambda x: (round(abs(x - t), 6), -en.weight(x)))
        strike(en, 'mid', t, c.b - t, [q for q in over if over[-1] - q <= 12], off - 9)


def rock(en, row, cs):
    """A chord broken over an octave and a half, in eighths or thereabouts."""
    p = row.left
    low, off = low_of(en, row, 36), p.get('off', 0)
    seed = en.f.seed + row.n
    div = en.division(cs[0].a, p.get('rate', 4.6), uneven=False) if cs else 2
    for k, c in enumerate(cs):
        top = ceiling(en, c.a, c.b, row, 64)
        b = bass(c.chord, low)
        st, b = roomy(en, c, b, min(top, b + 24), 5, top)
        ts = en.grid(c.a, c.b, div, ref=cs[0].a)
        if len(st) < 3 or len(ts) < 3:
            plain(en, c, b, st, off - 9)
            continue
        shape = p.get('contour') or contour(len(st), seed % 4 + (1 if c.last_bar or k % 4 == 3 else 0))
        for i, (t, j) in enumerate(zip(ts, cycle(shape, len(ts), len(st)))):
            if i == 0:
                strike(en, 'bass1', t, c.length, [st[0]], off - 9)
            else:
                strike(
                    en,
                    'mid',
                    t,
                    min(c.b - t, 2.0),
                    [st[j]],
                    off - 18 + (2 if st[j] == st[-1] else 0) + (1 if en.weight(t) >= 1 else 0),
                )


def wave(en, row, cs):
    """The whole stack up and back; `rush` is the same at full speed from a deeper bass, its last step left free for the
    leap to the next one."""
    p, fast = row.left, row.left['fig'] == 'rush'
    low, off = low_of(en, row, 28 if fast else 33), p.get('off', 0)
    div = (
        en.division(
            cs[0].a,
            p.get('rate', 11.5 if fast else 6.5),
            cap=p.get('most'),
            uneven=en.sec.bpm(cs[0].a) < 120,
        )
        if cs
        else 2
    )
    for c in cs:
        top = ceiling(en, c.a, c.b, row, 67 if fast else 65)
        st, b = roomy(en, c, bass(c.chord, low), top, 10, top)
        ts = en.grid(c.a, c.b, div, ref=cs[0].a)
        if len(st) < 3 or len(ts) < 3:
            plain(en, c, b, st, off - 7)
            continue
        turn = p.get('contour') or ('twice' if fast and (c.bar.n - row.first) % 2 == 1 and len(ts) >= 12 else 'arch')
        path = (
            cycle(turn, len(ts), len(st))
            if turn[0].isdigit()
            else (twice if turn == 'twice' else arch)(len(st), len(ts))
        )
        crest = max(path)
        leave = len(ts) >= 6 and c.next is not None and (fast or abs(bass(c.next.chord, low) - st[path[-1]]) > 9)
        for i, (t, j) in enumerate(zip(ts, path)):
            if i == 0:
                g = en.gid()
                if free(en, t):
                    en.put('L', 'left', t, c.length, st[0], off - (4 if fast else 7), 'bass1', g)
                    if p.get('octave') and st[0] - 12 >= 23 and len(ts) >= 4:
                        en.put('L', 'left', t, c.length, st[0] - 12, off - 6, 'bass1', g)
                continue
            if leave and i == len(ts) - 1:
                continue
            rise = 5 * j / max(1, crest)
            strike(
                en,
                'mid',
                t,
                min(c.b - t, 2.0),
                [st[j]],
                off - (23 if fast else 19) + rise + (2 if j == crest else 0) + (2 if en.weight(t) >= 1 else 0),
            )


def pillar(en, row, cs):
    """A bass octave, then a fast arch from the middle of the keyboard."""
    p = row.left
    low, off = low_of(en, row, 26), p.get('off', 0)
    div = en.division(cs[0].a, p.get('rate', 11.5), cap=p.get('most'), uneven=en.sec.bpm(cs[0].a) < 120) if cs else 2
    for c in cs:
        b = bass(c.chord, low)
        _, d = en.pulse(c.a)
        strike(en, 'bass1', c.a, min(c.length, d), [b, b + 12], off - 3)
        top = ceiling(en, c.a, c.b, row, 67)
        start = pitch(p['from']) if p.get('from') else b + 12
        root = near(c.chord.bass, max(36, start - 5), max(47, start + 6), start)
        st = ladder(c.chord, root if root is not None else b + 12, top)
        if len(st) < 4:  # little room under the tune: the arch begins at the bass
            st = with_colour(c.chord, stack(c.chord, b, top, 8), tune_there(en, c.a, c.b), top)
        ts = [t for t in en.grid(c.a, c.b, div, ref=cs[0].a) if t >= c.a + 0.5 * d - EPS]
        if len(st) < 3 or len(ts) < 3:
            continue
        if c.next is not None:
            ts = ts[:-1]
        turn = p.get('contour') or ('twice' if (c.bar.n - row.first) % 2 == 1 and len(ts) >= 10 else 'arch')
        path = [min(1 + j, len(st) - 1) for j in (twice if turn == 'twice' else arch)(len(st) - 1, len(ts))]
        crest = max(path)
        for t, j in zip(ts, path):
            strike(
                en,
                'mid',
                t,
                min(c.b - t, 2.0),
                [st[j]],
                off - 23 + 6 * j / max(1, crest) + (2 if en.weight(t) >= 1 else 0),
            )


# ---- chords
def chord_span(en, row, default=(52, 67)):
    v = row.left.get('mid')
    lo = pitch(v) if v is not None else default[0]
    return lo, max(lo + 12, default[1])


def reach_up(en, t, bass_key, step):
    """The highest key a chord may have for the hand to get there from this bass, and back, in the time between two
    strokes."""
    base, per = en.limits[4:6]
    ms = min(en.ms(t - step, t), en.ms(t, t + step)) / MARGIN - 4
    return bass_key + 12 + (int((ms - base) / per) if ms >= base + 8 * per else 7)


def mid_chord(en, row, t, stop, n=None, under=None):
    """The middle chord at a place: the chord there, moved as little as possible, under the right hand, clear of the
    tune, and near enough to the bass struck before it (`under`)."""
    lo, hi = chord_span(en, row)
    if under is not None:
        hi = min(hi, max(under, lo - 4))
    top = min(hi, ceiling(en, t, stop, row, hi))
    while top - lo < 7 and lo > 45:
        lo -= 2
    c = en.f.chord_at(t)
    got = middle(c, lo, top, int(n or row.left.get('thick', 3)), en.mid, tune_there(en, t, stop)) if top > lo else []
    en.mid = got or en.mid
    return got


def family(bar, group):
    """Which pattern table a group of pulses takes."""
    n, d = len(group), bar.pulses[group[0]][1]
    return ('compound' if abs(d - 1.5) < EPS else 'simple') + str(min(3, max(2, n)))


def sequence(bar, group):
    """A group's pulses as lengths in eighths: (2, 2, 3) for 7/8 as 2+2+3; 0 for a length that is no whole number of
    eighths."""
    return tuple(
        int(round(2 * bar.pulses[x][1])) if abs(2 * bar.pulses[x][1] - round(2 * bar.pulses[x][1])) < 1e-6 else 0
        for x in group
    )


def odd(bar, group):
    """A group the tables do not hold: pulses of two lengths (7/8 as 2+2+3), or more than three pulses (7/4 as 4+3)."""
    return len(set(sequence(bar, group))) > 1 or len(group) > 3


def made(name, lens):
    """The patterns of a group the tables do not hold, built pulse by pulse from the tables' own steps: `bounce` its
    bass, then a chord on each later pulse, or the same an eighth at a time with a three-eighth pulse taking a chord
    on its last eighth as 6/8 does; `leap` its bass octave, two chords on a two-eighth pulse, a three-eighth one as
    in 6/8 (the last one from its fifth), the lead-in to the next bass in place of the last chord where the tables
    have one; `gallop` an eighth at a time, its fifth on the last pulse. Every sounding token falls on an eighth, on
    its pulse's own start where the pattern goes by pulses. None for a pulse of any other length: refused."""
    if not lens or any(e not in (2, 3) for e in lens):
        return None
    n = len(lens)
    if name == 'bounce':
        eighths = []
        for i, e in enumerate(lens):
            eighths += ['b' if i == 0 else 'C', '.'] + (['C'] if e == 3 else [])
        return (' '.join(['b'] + ['C'] * (n - 1)), ' '.join(eighths))
    if name not in ('leap', 'gallop'):
        return None
    out = []
    for i, e in enumerate(lens):
        if name == 'gallop':
            out += ['B' if i == 0 else 'F' if i == n - 1 else 'C'] + ['C'] * (e - 1)
        elif i == 0:
            out += ['B', '.'] + (['C'] if e == 3 else [])
        elif i == n - 1 and e == 3:
            # in two pulses the fifth would fall in the chord's first half and be its bass: a chord
            out += ['C', '.', 'C'] if n == 2 else ['F', '.', 'C']
        else:
            out += ['C', 'C'] if e == 2 else ['C', '.', 'C']
    return (' '.join(out), ' '.join(out[:-1] + ['A']))


def on_eighths(bar, places, toks):
    """Where a group's tokens fall: one an eighth when there are as many as its eighths (in a group of unequal pulses),
    else shared among its pulses, each pulse cut evenly by its own length (7/8: two, two and three eighths)."""
    lens = [2 * d for _, d in places]
    by_eighth = len(set(round(x, 6) for x in lens)) > 1 and len(toks) == round(sum(lens)) and len(toks) != len(places)

    def when(i):
        if by_eighth:
            return places[0][0] + 0.5 * i
        x = i * len(places) / len(toks)
        n = min(int(x + 1e-9), len(places) - 1)
        return places[n][0] + (x - n) * places[n][1]

    return when


BATCH1 = (
    'alberti',
    'nocturne',
    'boogie',
    'walking',
    'shell',
    'drone',
    'hemiola',
    'stride',
    'habanera',
    'montuno',
    'motor',
    'deep_dyads',
    'pedal_line',
)
# the bars these figures are made for (their cards' meters)
METERED = {
    'alberti': 'quarters',
    'stride': 'duple',
    'habanera': 'duple',
    'montuno': 'duple',
    'hemiola': 'three',
    'walking': 'equal',
    'boogie': 'equal',
    'nocturne': 'equal',
    'motor': 'equal',
}


def metered(name, bar):
    """Why a bar's pulses do not suit a figure of `METERED`, or None."""
    rule = METERED.get(name)
    quarters = not bar.compound and not bar.mixed and all(abs(d - bar.pulses[0][1]) < EPS for _, d in bar.pulses)
    if rule == 'quarters' and not quarters:
        return 'its pulses are not quarters'
    if rule == 'duple' and not (quarters and len(bar.pulses) % 2 == 0):
        return 'it has no even count of equal pulses'
    if rule == 'three' and not (quarters and len(bar.pulses) == 3):
        return 'it has not three equal beats'
    if rule == 'equal' and (bar.mixed or any(abs(d - bar.pulses[0][1]) > EPS for _, d in bar.pulses)):
        return 'its pulses are not equal'
    return None


def fits(name, bars, pattern=None):
    """Why a token figure cannot follow these bars' pulses, or None (a sequence with no pattern is refused)."""
    if name in METERED:
        for bar in bars:
            why = metered(name, bar)
            if why:
                return f'bar {bar.n}: {name} has no pattern there ({why})'
        return None
    if name not in ('bounce', 'leap', 'leap:gallop', 'gallop'):
        return None
    key = pattern if pattern in PATTERNS else 'gallop' if name == 'leap:gallop' else name.split(':')[0]
    for bar in bars:
        if pattern == '332' and len(bar.pulses) == 4 and not bar.compound:
            continue
        for gi, g in enumerate(bar.groups):
            places = [(bar.start + bar.pulses[x][0], bar.pulses[x][1]) for x in g]
            if pattern and pattern not in PATTERNS and pattern != '332':
                text = pattern.split('|')[gi % len(pattern.split('|'))]
                if odd(bar, g) or any(abs(2 * d - round(2 * d)) > 1e-6 for _, d in places):
                    toks = text.split()
                    when = on_eighths(bar, places, toks)
                    if any(
                        t != '.' and abs(2 * (when(i) - bar.start) - round(2 * (when(i) - bar.start))) > 1e-6
                        for i, t in enumerate(toks)
                    ):
                        return f'bar {bar.n}: the pattern {text.strip()!r} does not fall on the eighths of {"+".join(map(str, sequence(bar, g)))}'
            elif odd(bar, g) and made(key, sequence(bar, g)) is None:
                return f'bar {bar.n}: {name.split(":")[-1]} has no pattern for pulses of {"+".join(map(str, sequence(bar, g)))} eighths'
    return None


def tokens(en, row, cs):
    """Bass and chords by token strings: `bounce`, `leap`, and at the top setting the same on every eighth."""
    p, fig = row.left, row.left['fig']
    name = fig
    if fig == 'leap' and not p.get('pattern') and en.level == 5 and row.energy >= 0.92:
        name = 'gallop'
    low, off = low_of(en, row, 28 if fig == 'leap' else 36), p.get('off', 0)
    short = p.get('short', fig == 'bounce' and en.brilliance(row) > 0.25)
    bars = en.f.bars[row.first - 1 : row.last]
    for k, bar in enumerate(bars):
        groups = bar.groups
        if p.get('pattern') == '332' and len(bar.pulses) == 4 and not bar.compound:
            spans = [([(bar.start + o, d) for o, d in bar.pulses], PATTERNS['bounce332']['simple4'][k % 2].split())]
        else:
            spans = []
            for gi, g in enumerate(groups):
                key = p.get('pattern') if p.get('pattern') in PATTERNS else name
                table = PATTERNS.get(key)
                text = (
                    p['pattern'].split('|')[gi % len(p['pattern'].split('|'))]
                    if p.get('pattern') and p['pattern'] not in PATTERNS and p['pattern'] != '332'
                    else None
                )
                if odd(bar, g):  # pulses of two lengths, or a four: the group's own patterns
                    options = made(key if key in ('bounce', 'leap', 'gallop') else name, sequence(bar, g))
                    if options is None and text is None:
                        return f'bar {bar.n}: {name} has no pattern for pulses of {"+".join(map(str, sequence(bar, g)))} eighths'
                    options = options or (text,)
                else:
                    options = (table or PATTERNS[name]).get(family(bar, g)) or (table or PATTERNS[name])['simple2']
                if text is None and fig == 'montuno':  # the montuno's two halves in turns
                    text = options[(k * len(groups) + gi) % len(options)]
                if text is None:
                    last = gi == len(groups) - 1
                    text = (
                        options[-1]
                        if last and k == len(bars) - 1 and len(options) > 1 and 'A' in options[-1]
                        else options[1]
                        if last and fig == 'leap' and len(options) > 1
                        else options[0]
                    )
                    if fig == 'bounce' and len(groups) > 1 and gi % 2 == 1 and p.get('fifths', True):
                        text = text.replace('b', 'f', 1)
                    if fig == 'leap' and gi % 2 == 1 and name == 'leap':
                        text = text.replace('B', 'F', 1)
                toks = text.split()
                # in a bar of its own groups only an even group doubles: its second half begins on a pulse
                halves = len(g) % 2 == 0 or not (
                    bar.mixed or len({len(x) for x in groups}) > 1 or any(len(x) > 3 for x in groups)
                )
                # a slow beat holds the figure twice
                if (
                    fig == 'leap'
                    and len(set(sequence(bar, g))) == 1
                    and halves
                    and en.level >= 4
                    and en.ms(bar.start, bar.start + bar.pulses[g[0]][1]) > 680
                    and len(toks) <= 2 * len(g) + 2
                ):
                    toks = (
                        toks + options[-1].replace('B', 'F', 1).split()
                        if not p.get('pattern') or p['pattern'] in PATTERNS
                        else toks + toks
                    )
                spans.append(([(bar.start + bar.pulses[x][0], bar.pulses[x][1]) for x in g], toks))
        for places, toks in spans:
            when = on_eighths(bar, places, toks)
            if bar.mixed and any(
                tok != '.' and abs(2 * (when(i) - bar.start) - round(2 * (when(i) - bar.start))) > 1e-6
                for i, tok in enumerate(toks)
            ):
                return f'bar {bar.n}: the pattern {" ".join(toks)!r} does not fall on the eighths of {"+".join(str(round(2 * d)) for _, d in places)}'
            for i, tok in enumerate(toks):
                j = i + 1
                while j < len(toks) and toks[j] == '.':
                    j += 1
                before = next((k for k in range(i - 1, -1, -1) if toks[k] != '.'), None)
                lay_token(
                    en,
                    row,
                    tok,
                    when(i),
                    when(j) if j < len(toks) else places[-1][0] + places[-1][1],
                    low,
                    off,
                    short,
                    bar,
                    when(i) - when(before) if before is not None else None,
                )


def lay_token(en, row, tok, t, stop, low, off, short, bar, gap=None):
    c = en.f.chord_at(t)
    new = abs(c.start - t) < EPS or abs(t - bar.start) < EPS
    d = en.pulse(t)[1]
    b = bass(c, low)
    if tok == '.':
        # a chord that begins on a rest still gets its bass
        if new and c.end - c.start >= 0.9 * d and abs(c.start - t) < EPS:
            tok = 'B' if row.left['fig'] == 'leap' else 'b'
        else:
            return
    # the other bass only in the second half of its chord
    if tok in 'Ff' and t < c.start + (c.end - c.start) / 2 - EPS:
        tok = 'B' if tok == 'F' else 'b'
    if new and tok in 'CcFfAa' and c.end - c.start >= 0.9 * d:  # every new chord starts on its bass
        tok = 'B' if tok in 'FA' or row.left['fig'] == 'leap' else 'b'
    octave = row.left.get('octave', row.left['fig'] == 'leap')
    if tok in 'Bb':
        two = tok == 'B' or octave
        ps = [b, b + 12] if two else [b]
        strike(en, 'bass1' if new else 'bass', t, max(stop - t, 0.25), ps, off - (4 if two else 7), gate=0.95)
        # a chord of one pulse: its tones after the bass; in a bar of unequal pulses a pulse of three eighths takes them
        # on its last eighth, as 6/8's patterns do
        after = 1.0 if bar.mixed and abs(d - 1.5) < EPS else d / 2
        if new and c.end - c.start <= 1.05 * d and stop - t >= 0.9 * d and en.ms(t, t + after) >= en.limits[3] * MARGIN:
            strike(en, 'mid', t + after, d - after, mid_chord(en, row, t + after, t + d), off - 21, gate=0.8)
    elif tok in 'Ff':
        f = near(c.fifth, max(26, b - 6), b + 7, b)
        if f is None or not en._ok_low(f):
            f = b
        two = tok == 'F' or octave
        strike(en, 'bass', t, max(stop - t, 0.25), [f, f + 12] if two else [f], off - (8 if two else 10), gate=0.95)
    elif (
        tok in 'Aa'
        and en.f.chord_at(stop + 0.01) is c
        and (abs(stop - bar.end) > EPS or t < c.start + (c.end - c.start) / 2 - EPS)
    ):
        # nothing to lead into: the figure goes round once more; so too at a bar line in the first half of a chord that
        # goes on, where a step under its own bass would be the lowest note of that half (chords of two bars; H7, bass
        # on the chord)
        strike(
            en,
            'mid',
            t,
            stop - t,
            mid_chord(en, row, t, stop, None, reach_up(en, t, b, min(1.0, gap or 1.0))),
            off - 23,
            gate=0.55 if short else 0.85,
        )
    elif tok in 'Aa':
        nx = en.f.chord_at(stop + 0.01)
        to = bass(nx, low) if nx else b
        q = approach(to, en.scale(t), b)
        strike(en, 'approach', t, stop - t, [q, q + 12] if tok == 'A' else [q], off - 12, gate=0.9)
    else:
        got = mid_chord(en, row, t, stop, None, reach_up(en, t, b, min(1.0, gap or 1.0)))
        if tok == 'c':
            got = got[-2:]
        strike(en, 'mid', t, (stop - t), got, off - 21 - (3 if en.weight(t) < 1 else 0), gate=0.55 if short else 0.85)


def pulse(en, row, cs):
    """The middle chord repeated over a bass that comes back with every group of beats; three lines of accents, so that
    it goes somewhere: on the beat, three and three and two, or pushed."""
    p = row.left
    low, off, grow = low_of(en, row, 31), p.get('off', 0), p.get('grow', 0)
    div = en.division(cs[0].a, p.get('rate', 5.6), cap=1000 / (en.limits[3] * MARGIN), uneven=False) if cs else 2
    way = p.get('accent') or ('beat', '332', 'push')[(en.f.seed + row.n // 2) % 3]
    for c in cs:
        b = bass(c.chord, low)
        ps = [b, b + 12] if p.get('octave', True) else [b]
        strike(en, 'bass1', c.a, c.length, ps, off - 6)
        ts = en.grid(c.a, c.b, div, ref=cs[0].a)
        for k, t in enumerate(ts[1:], 1):
            up = grow * (t - row.start) / max(1, row.end - row.start)
            w = en.weight(t)
            if w >= 2 and len(ts) >= 4:  # the bass again where a group of beats begins
                strike(en, 'bass', t, c.b - t, ps, off - 10)
                continue
            n8 = int(round((t - c.bar.start) * 2)) % 8
            # three and three and two, or pushed, are lines of a bar of eighths in fours
            plain_bar = not c.bar.compound and not c.bar.mixed and len(c.bar.pulses) <= 4 and div % 3
            lean = {'beat': w >= 1, '332': n8 in (0, 3, 6), 'push': n8 in (3, 7)}[way] if plain_bar else w >= 1
            got = mid_chord(en, row, t, t + 0.5)
            strike(
                en,
                'mid',
                t,
                0.5,
                got if lean or len(got) < 3 else got[-2:] if way != 'beat' else got,
                off - 24 + up + (5 if lean else 0),
                gate=0.85 if lean else 0.6,
            )


def line(en, row, cs):
    """The song's own bass line; a middle chord where it leaves a pulse free."""
    p = row.left
    low, off, octave = low_of(en, row, 28), p.get('off', 0), p.get('octave', True)
    notes = [n for n in en.f.bass if row.start - EPS <= n.on < row.end - EPS]
    if not notes:
        row.left = {**p, 'fig': 'pulse', 'why': 'bass'}  # the song has no bass line there
        return pulse(en, row, cs)
    starts = {round(c.a, 3): c for c in cs}
    arm = (en.limits[3] if octave else en.limits[1]) * MARGIN
    kept = []
    for n in sorted(notes, key=lambda n: (-(5 if round(n.on, 3) in starts else 0) - en.weight(n.on), n.on)):
        if all(en.ms(min(n.on, m.on), max(n.on, m.on)) >= arm for m in kept):
            kept.append(n)
    kept.sort(key=lambda n: n.on)
    have = {round(n.on, 3) for n in kept}
    for t, c in starts.items():
        if t not in have:
            strike(
                en,
                'bass1',
                c.a,
                min(c.length, 1.0),
                [bass(c.chord, low)] + ([bass(c.chord, low) + 12] if octave else []),
                off - 5,
            )
    turned = False
    for i, n in enumerate(kept):
        q = n.pitch
        while q >= low + 12 + (3 if octave else 7):
            q -= 12
        while q < low - 4:
            q += 12
        stop = kept[i + 1].on if i + 1 < len(kept) else row.end
        first = round(n.on, 3) in starts
        _, d = en.pulse(n.on)
        if (
            i
            and not first
            and p.get('chords', True)
            and kept[i - 1].pitch % 12 == n.pitch % 12
            and en.weight(n.on) <= 1
            and n.on - kept[i - 1].on < 1.1 * d
            and not turned
        ):
            turned = True  # a bass that hammers one note: every other stroke is the chord over it
            b = bass(en.f.chord_at(n.on), low)
            got = mid_chord(
                en,
                row,
                n.on,
                min(stop, n.on + 0.5),
                None,
                reach_up(en, n.on, b, max(0.1, min(n.on - kept[i - 1].on, stop - n.on))),
            )
            if got:
                strike(en, 'mid', n.on, min(stop - n.on, 0.5), got, off - 20, gate=0.8)
                continue
        turned = False
        strike(
            en,
            'bass1' if first else 'bass',
            n.on,
            min(stop - n.on, max(n.dur, 0.5)),
            [q, q + 12] if octave else [q],
            off - (4 if first else 8),
            own=True,
            gate=0.95,
        )
        if p.get('chords', True):
            for t in en.grid(n.on + 0.01, stop - 0.01, 2):
                # unequal pulses: their own starts
                whole = (
                    en.weight(t) >= 1 if en.f.bar_at(t).mixed else abs((t - n.on) / d - round((t - n.on) / d)) < 0.02
                )
                if t - n.on >= d - EPS and stop - t >= 0.5 * d - EPS and en.weight(t) >= 0 and whole:
                    strike(
                        en,
                        'mid',
                        t,
                        min(0.5 * d, stop - t),
                        mid_chord(en, row, t, min(stop, t + d)),
                        off - 21,
                        gate=0.8,
                    )


def kit(en, row, cs):
    """The left hand as the drummer: bass octaves where the song's kick falls, middle chords on its snare."""
    p = row.left
    low, off, octave = low_of(en, row, 28), p.get('off', 0), p.get('octave', True)
    kick = [t for t in en.f.kick if row.start - EPS <= t < row.end - EPS]
    snare = [t for t in en.f.snare if row.start - EPS <= t < row.end - EPS]
    if len(kick) + len(snare) < (row.last - row.first + 1) * 2:
        row.left = {**p, 'fig': 'bounce', 'why': 'drums'}  # the song has too few drum strokes for it
        return tokens(en, row, cs)
    starts = {round(c.a, 3): c for c in cs if c.length >= 0.9}
    hits = {}
    for t in snare:
        hits[round(t * 4) / 4] = 'C'
    for t in kick:
        hits[round(t * 4) / 4] = 'B'
    for t in starts:
        hits[t] = 'B'
    arm, kept = en.limits[3] * MARGIN, []
    for t in sorted(hits, key=lambda t: (-(6 if t in starts else 2 if hits[t] == 'C' else 0) - en.weight(t), t)):
        if all(en.ms(min(t, m), max(t, m)) >= arm for m in kept):
            kept.append(t)
    kept.sort()
    for c in cs:  # a chord under which no snare falls: its weakest kick gives the chord
        mine = [t for t in kept if c.a - EPS <= t < c.b - EPS]
        if len(mine) >= 2 and all(hits[t] == 'B' for t in mine):
            for t in sorted((t for t in mine if t not in starts), key=lambda t: (en.weight(t), -t))[
                : max(1, len(mine) // 2)
            ]:
                hits[t] = 'C'
    for i, t in enumerate(kept):
        stop = kept[i + 1] if i + 1 < len(kept) else row.end
        c = en.f.chord_at(t)
        if hits[t] == 'B':
            b = bass(c, low)
            song = [n for n in en.f.bass if abs(n.on - t) < 0.13]
            if song and song[0].pitch % 12 != b % 12 and t not in starts and (song[0].pitch % 12) in c.all:
                b = near(song[0].pitch, b + 1, b + 11)
            strike(
                en,
                'bass1' if t in starts else 'bass',
                t,
                min(stop - t, 1.0),
                [b, b + 12] if octave else [b],
                off - (4 if t in starts else 8),
                gate=0.9,
            )
        else:
            near_by = min([t - x for x in kept[:i][-1:]] + [stop - t] + [1.0])
            strike(
                en,
                'mid',
                t,
                min(stop - t, 0.75),
                mid_chord(en, row, t, min(stop, t + 0.75), None, reach_up(en, t, bass(c, low), near_by)),
                off - 17,
                gate=0.5 if p.get('short', en.brilliance(row) < 0.6) else 0.85,
            )


# ---- octaves
def tremolo(en, row, cs):
    """The bass octave in alternation, its accents on the pulse, growing through the row."""
    p = row.left
    low, off, grow = low_of(en, row, 26), p.get('off', 0), p.get('grow', 10)
    for c in cs:
        div = en.division(c.a, p.get('rate', 11.5), uneven=False)
        b = bass(c.chord, low)
        ts = en.grid(c.a, c.b, div)
        if c.next is not None and len(ts) > 3:  # room to reach another bass
            away = abs(bass(c.next.chord, low) - b)
            if away and hands.need(away, en.level, en.limits) * MARGIN + 12 > en.ms(ts[-1], c.b):
                ts = ts[:-1]
        for i, t in enumerate(ts):
            up = grow * (t - row.start) / max(1, row.end - row.start)
            q = b if i % 2 == 0 else b + 12
            strike(
                en,
                'bass1' if i == 0 else 'again' if i % 2 else 'mid',
                t,
                (ts[i + 1] if i + 1 < len(ts) else c.b) - t,
                [q],
                off - 21 + up + (7 if en.weight(t) >= 1 else 0),
                gate=0.95,
            )


def march(en, row, cs):
    """Octaves that step from this bass to the next."""
    p = row.left
    low, off = low_of(en, row, 28), p.get('off', 0)
    for c in cs:
        div = en.division(c.a, p.get('rate', 2.9), cap=1000 / (en.limits[3] * MARGIN), uneven=False)
        ts = en.grid(c.a, c.b, div)
        b = bass(c.chord, low)
        to = bass(c.next.chord, low) if c.next is not None else b
        half = c.chord.start + (c.chord.end - c.chord.start) / 2
        ps = walk_path(b, to, len(ts), en.scale(c.a), c.chord, early=sum(1 for t in ts if t < half - EPS))
        for i, (t, q) in enumerate(zip(ts, ps)):
            stop = ts[i + 1] if i + 1 < len(ts) else c.b
            strike(
                en,
                'bass1' if i == 0 else 'bass',
                t,
                stop - t,
                [q, q + 12],
                off - (4 if i == 0 else 8 - min(4, i)),
                gate=0.93,
            )


# ---- more left-hand figures
def _tone(chord, names):
    """The pitch class of the chord's tone named by one of these tokens ('3', 'b3',...), or None."""
    return next((p for p, _, t in chord.tones if t in names), None)


def _two_above(chord, b, needs):
    """The two tones of a close chord over the bass b, within its octave: the third and the seventh where the chord
    needs a seventh, else the other two tones of its triad (an inversion's root among them)."""
    third, seventh = _tone(chord, ('3', 'b3', '4', '2')), _tone(chord, ('b7', '7', 'bb7', '6'))
    if seventh is not None and seventh in needs and third is not None and third != b % 12:
        pcs = [third, seventh]
    else:
        pcs = [
            p
            for p in sorted(chord.core, key=lambda p: (p - b) % 12)
            if p != b % 12 and (seventh is None or p != seventh)
        ][:2]
    keys = sorted(q for q in (near(pc, b + 1, b + 12) for pc in pcs) if q is not None)
    return keys if len(keys) == 2 else None


def alberti(en, row, cs):
    """Czerny's broken chord in close position (Op. 600): low, high, middle, high in eighths or thereabouts; in three
    beats low, high, middle, high, middle, high. The low note is the chord's bass, the other two the rest of its
    triad above it (its third and seventh where it has one)."""
    from .check import chord_needs

    p = row.left
    # from C3: every interval of a close triad stands clear there (check.LOW_LIMIT)
    low, off = low_of(en, row, 48), p.get('off', 0)
    div = en.division(cs[0].a, p.get('rate', 5.0), uneven=False) if cs else 2
    for c in cs:
        b = bass(c.chord, low)
        two = _two_above(c.chord, b, chord_needs(c.chord.defining, c.chord.third, en.level))
        top = ceiling(en, c.a, c.b, row, 67)
        ts = en.grid(c.a, c.b, div, ref=cs[0].a)
        if two is None or two[1] > top or len(ts) < 3:
            plain(en, c, b, [b] + [q for q in (two or []) if q <= top], off - 9)
            continue
        mid, high = two
        for i, t in enumerate(ts):
            q = b if i == 0 else high if i % 2 == 1 else mid
            strike(
                en,
                'bass1' if i == 0 else 'mid',
                t,
                (ts[i + 1] if i + 1 < len(ts) else c.b) - t,
                [q],
                off - (9 if i == 0 else 16 if q == high else 14),
            )


def nocturne(en, row, cs):
    """The Romantic left hand of six eighths (ours, `lh_roll`): the bass, its fifth, the tenth and a tone over it, and
    back down; an open chord over two octaves that the pedal holds."""
    p = row.left
    low, off = low_of(en, row, 33), p.get('off', 0)
    div = en.division(cs[0].a, p.get('rate', 3.6), uneven=False) if cs else 2
    for c in cs:
        b = bass(c.chord, low)
        top = ceiling(en, c.a, c.b, row, 69)
        fifth = next((q for q in range(b + 7, b + 4, -1) if q % 12 in c.chord.all and q % 12 != b % 12), None)
        defining = sorted(c.chord.defining or c.chord.core, key=lambda pc: (pc not in c.chord.third, pc))
        tenth = next((q for pc in defining for q in [near(pc, b + 13, b + 19)] if q is not None), None)
        over = (
            next((q for q in range((tenth or b) + 3, (tenth or b) + 9) if q % 12 in c.chord.core), None)
            if tenth
            else None
        )
        st = [q for q in (b, fifth, tenth, over) if q is not None and q <= top]
        ts = en.grid(c.a, c.b, div, ref=cs[0].a)
        if len(st) < 3 or len(ts) < 3:
            plain(en, c, b, st, off - 9)
            continue
        for i, (t, j) in enumerate(zip(ts, arch(len(st), len(ts)))):
            strike(
                en,
                'bass1' if i == 0 else 'mid',
                t,
                c.length if i == 0 else min(c.b - t, 2.0),
                [st[j]],
                off - (8 if i == 0 else 17 - (2 if j == len(st) - 1 else 0)),
            )


BOOGIE = {'major': (0, 4, 7, 9, 10, 9, 7, 4), 'minor': (0, 3, 7, 9, 10, 9, 7, 3), 'sus': (0, 5, 7, 9, 10, 9, 7, 5)}


def boogie(en, row, cs):
    """The boogie bass over the chord, a note a step: root, third, fifth, sixth, flat seventh, sixth, fifth, third
    (blues and boogie-woogie practice); in compound time on the first and third eighth of each pulse, the shuffle."""
    p = row.left
    low, off = low_of(en, row, 36), p.get('off', 0)  # from C2: the line's third stands clear of the mud (H5)
    for c in cs:
        b = bass(c.chord, low)
        bar = c.bar
        steps = [t for t in en.grid(c.a, c.b, 3 if bar.compound else 2, ref=bar.start)]
        if bar.compound:  # long, short: the first and the third eighth of each pulse
            steps = [t for t in steps if round((t - en.pulse(t)[0]) * 2) != 1]
        div_ok = len(steps) < 2 or en.ms(steps[0], steps[1]) >= en.limits[1] * MARGIN
        if c.chord.bass != c.chord.root or len(steps) < 3 or not div_ok:
            plain(en, c, b, [b, b + 7, b + 12], off - 9)
            continue
        seq = BOOGIE[
            'minor'
            if _tone(c.chord, ('b3',)) is not None
            else 'sus'
            if _tone(c.chord, ('3',)) is None and _tone(c.chord, ('4',)) is not None
            else 'major'
        ]  # a sus chord's line has its fourth, not a third it does not have
        for i, t in enumerate(steps):
            q = b + seq[i % len(seq)]
            strike(
                en,
                'bass1' if i == 0 else 'bass',
                t,
                (steps[i + 1] if i + 1 < len(steps) else c.b) - t,
                [q],
                off - (6 if i == 0 else 10 - (2 if en.weight(t) >= 1 else 0)),
            )


def _walking_path(b, to, n, chord, pcs, early=1, needs=frozenset()):
    """n basses from b that walk into `to` (Levine 1989's conventions): the root first, chord tones and scale steps
    between, the last a semitone from the target (the chromatic approach) or a step of the scale; no move wider than
    a fifth, and none of the first `early` (the chord's first half, where H7 wants its bass lowest) under the bass."""
    if n <= 1:
        return [b]
    side = 1 if to < b else -1
    last = to + side if abs(to + side - b) > 0 else to - side
    out = [b]
    for k in range(1, n - 1):
        aim = b + (last - b) * k / (n - 1)
        options = [
            q
            for q in range(int(aim) - 4, int(aim) + 5)
            if q % 12 in (chord.core if k % 2 == 1 else pcs)
            and q != out[-1]
            and abs(q - out[-1]) <= 7
            and (k >= early or q > b)
        ]
        wanted = [q for q in options if q % 12 in needs and not any(x % 12 == q % 12 for x in out)]
        if k == 1 and wanted:  # the line spells the chord: its third (or seventh) on the second pulse
            options = wanted
        if not options and k < early:
            options = [q for q in range(b + 1, b + 8) if q % 12 in chord.core and q != out[-1]]
        out.append(
            min(options, key=lambda q: (abs(q - aim), q)) if options else out[-1] + (1 if last > out[-1] else -1)
        )
    if abs(last - out[-1]) > 7 or last == out[-1]:
        last = next((q for q in (to - side, to + 7, to - 5) if 0 < abs(q - out[-1]) <= 7), last)
    missing = [pc for pc in sorted(needs) if not any(x % 12 == pc for x in out)]
    spell = sorted(
        (
            q
            for pc in missing
            for q in range(min(out[-1], to) - 7, max(out[-1], to) + 8)
            if q % 12 == pc and 0 < abs(q - out[-1]) <= 7 and 0 < abs(q - to) <= 7 and q >= 26
        ),
        key=lambda q: (abs(q - to), q),
    )
    if spell:  # the chord's needed tone not spelled yet leads into the next chord instead
        last = spell[0]
    return out + [last]


def walking(en, row, cs):
    """A walking bass, a note a pulse (Levine 1989): the chord's root on its first, chord tones and steps after it, the
    last leading into the next chord's root."""
    p = row.left
    low, off = low_of(en, row, 31), p.get('off', 0)
    for c in cs:
        b = bass(c.chord, low)
        to = bass(c.next.chord, low) if c.next is not None else b
        ts = en.grid(c.a, c.b, 1, ref=c.bar.start)
        half = c.chord.start + (c.chord.end - c.chord.start) / 2
        from .check import chord_needs

        ps = _walking_path(
            b,
            to,
            len(ts),
            c.chord,
            en.scale(c.a),
            early=sum(1 for t in ts if t < half - EPS),
            needs=chord_needs(c.chord.defining, c.chord.third, en.level),
        )
        for i, (t, q) in enumerate(zip(ts, ps)):
            strike(
                en,
                'bass1' if i == 0 else 'bass',
                t,
                (ts[i + 1] if i + 1 < len(ts) else c.b) - t,
                [q],
                off - (5 if i == 0 else 9 - (2 if en.weight(t) >= 1 else 0)),
                gate=0.9,
            )


def shell(en, row, cs):
    """The jazz shell (Levine 1989): the bass on the chord's first pulse, then its third and seventh over it (its sixth,
    or fifth, where it has no seventh), held to the chord's end."""
    p = row.left
    low, off = low_of(en, row, 33), p.get('off', 0)
    for c in cs:
        b = bass(c.chord, low)
        third = _tone(c.chord, ('3', 'b3', '4', '2'))
        other = _tone(c.chord, ('b7', '7', 'bb7', '6')) or c.chord.fifth
        top = ceiling(en, c.a, c.b, row, 62)
        options = (
            [
                sorted((x, y))
                for x in tones({third}, b + 8, 60)
                for y in tones({other}, b + 8, 60)
                if 3 <= abs(x - y) <= 9
            ]
            if third is not None
            else []
        )
        dyad = min(options, key=lambda d: (abs(d[0] - 50), d[0])) if options else None
        if c.chord.tensions:  # a jazz chord: the shell takes its first tension too, a grip of three
            dyad = grip(c.chord, dyad, max(48, b + 7), min(64, top), 3, seventh_first=en.level >= 3) or dyad
        ts = en.grid(c.a, c.b, 1, ref=c.bar.start)
        if dyad is None or dyad[1] > top:
            plain(en, c, b, [b] + (dyad or []), off - 9)
            continue
        if len(ts) < 2:  # one pulse: the bass and the dyad's lower tone together, a seventh at most
            strike(en, 'bass1', c.a, c.length, [b] + [q for q in dyad if q - b <= 12][:1], off - 8)
            continue
        strike(en, 'bass1', c.a, ts[1] - c.a, [b], off - 6)
        strike(en, 'mid', ts[1], c.b - ts[1], dyad, off - 14)


def drone(en, row, cs):
    """An open fifth over the chord's bass, held, and struck again softly on the bar's strong pulses (folk and Celtic
    practice); the chord's third is left to the right hand."""
    p = row.left
    low, off = low_of(en, row, 36), p.get('off', 0)
    for c in cs:
        b = bass(c.chord, low)
        from .check import LOW_LIMIT

        f = next((q for q in (b + 7, b + 8, b + 6) if q % 12 in c.chord.all), None)
        # an interval that would sound muddy there: the bass alone
        pair = [b] + ([f] if f is not None and b >= LOW_LIMIT.get(f - b, 0) else [])
        strike(en, 'bass1', c.a, c.length, pair, off - 7)
        for t in en.grid(c.a + 0.01, c.b - 0.01, 1, ref=c.bar.start):
            if en.weight(t) >= 1 and t - c.a >= 0.99:
                strike(en, 'again', t, c.b - t, pair, off - 14)


def hemiola(en, row, cs):
    """Two bars of three beats as three halves (ours, `lh_hemiola`; Baroque and Classical cadences): the bass and the
    chord on every second beat over each pair of bars, the bass of the chord sounding at each stroke."""
    p = row.left
    low, off = low_of(en, row, 36), p.get('off', 0)
    bars = en.f.bars[row.first - 1 : row.last]
    for k in range(0, len(bars), 2):
        pair = bars[k : k + 2]
        a, z = pair[0].start, pair[-1].end
        if len(pair) < 2:
            for c in cs:
                if a - EPS <= c.a < z - EPS:
                    plain(en, c, bass(c.chord, low), stack(c.chord, bass(c.chord, low), 64, 4), off - 9)
            continue
        for i, t in enumerate(x for x in (a, a + 2, a + 4) if x < z - EPS):
            ch = en.f.chord_at(t)
            b = bass(ch, low)
            # a close chord over the bass, within the hand's octave
            st = [q for q in stack(ch, b, b + 12, 3)[1:] if q - b <= 12][-2:]
            strike(
                en,
                'bass1' if i == 0 or abs(ch.start - t) < EPS else 'bass',
                t,
                min(2.0, z - t),
                [b] + st,
                off - (6 if i == 0 else 9),
            )
        for c in cs:  # a chord that begins between the strokes still gets its bass
            if a + EPS < c.a < z - EPS and all(abs(c.a - t) > EPS for t in (a + 2, a + 4)):
                strike(en, 'bass', c.a, min(2.0, z - c.a), [bass(c.chord, low)], off - 10)


def stride(en, row, cs):
    """Stride (the literature of stride piano): a deep bass on the strong pulses, the root and then the chord's fifth
    below or above, and the chord in the middle on the pulses between, the hand leaping; the bass in octaves from
    setting 3."""
    p = row.left
    low, off = low_of(en, row, 28), p.get('off', 0)
    for c in cs:
        b = bass(c.chord, low)
        f = next((q for q in (b + 7, b - 5) if q >= low - 2), b)
        ts = en.grid(c.a, c.b, 1, ref=c.bar.start)
        for i, t in enumerate(ts):
            k = round((t - c.bar.start) / max(EPS, c.bar.pulses[0][1]))
            stop = (ts[i + 1] if i + 1 < len(ts) else c.b) - t
            if k % 2 == 0:
                q = b if i == 0 or t < c.a + (c.b - c.a) / 2 - EPS else f
                strike(
                    en,
                    'bass1' if i == 0 else 'bass',
                    t,
                    stop,
                    [q, q + 12] if en.level >= 3 and q + 12 <= 52 else [q],
                    off - (4 if i == 0 else 7),
                )
            else:
                strike(en, 'mid', t, stop * 0.6, middle(c.chord, 50, 64, 3 if en.level >= 3 else 2, en.mid), off - 12)


def motor(en, row, cs):
    """The root-fifth-octave motor (ours, from the inventory of our pieces; rock and pop practice): the bass, its fifth,
    its octave and the fifth again, in even steps, the hand never leaving its octave."""
    p = row.left
    low, off = low_of(en, row, 33), p.get('off', 0)
    div = en.division(cs[0].a, p.get('rate', 5.0), uneven=False) if cs else 2
    if cs and en.threes(cs[0].a):
        div = min(div, 2)  # beside swung eighths its four steps are two pairs of them
    for c in cs:
        b = bass(c.chord, low)
        f = b + 7 if (b + 7) % 12 in c.chord.all else next((q for q in (b + 8, b + 5) if q % 12 in c.chord.all), None)
        ts = en.grid(c.a, c.b, div, ref=cs[0].a)
        if f is None or len(ts) < 3 or b + 12 > ceiling(en, c.a, c.b, row, 64):
            plain(en, c, b, stack(c.chord, b, 64, 4), off - 9)
            continue
        seq = (b, f, b + 12, f)
        for i, t in enumerate(ts):
            strike(
                en,
                'bass1' if i == 0 else 'mid',
                t,
                (ts[i + 1] if i + 1 < len(ts) else c.b) - t,
                [seq[i % 4]],
                off - (6 if i == 0 else 12 - (2 if en.weight(t) >= 1 else 0)),
            )


def deep_dyads(en, row, cs):
    """Deep octaves with light dyads (ours, from the inventory of our pieces): the bass in octave on the chord's first
    pulse, then two of the chord's tones softly in the middle on the pulses after it."""
    p = row.left
    low, off = low_of(en, row, 28), p.get('off', 0)
    for c in cs:
        b = bass(c.chord, low)
        top = ceiling(en, c.a, c.b, row, 66)
        ts = en.grid(c.a, c.b, 1, ref=c.bar.start)
        strike(
            en,
            'bass1',
            c.a,
            (ts[1] if len(ts) > 1 else c.b) - c.a,
            [b, b + 12] if en._ok_low(b, b + 12) else [b],
            off - 5,
        )
        for t in ts[1:]:
            d = middle(c.chord, max(b + 22, 55), min(top, 69), 2, en.mid, tune_there(en, t, c.b))
            if len(d) == 2:
                en.mid = d
                strike(en, 'mid', t, min(c.b - t, en.pulse(t)[1]) * 0.8, d, off - 16)


def pedal_line(en, row, cs):
    """A bass held through the chord, and over it one voice moving by the chord's tones a pulse at a time (Romantic and
    Baroque practice of a held bass under a moving inner part)."""
    p = row.left
    low, off = low_of(en, row, 33), p.get('off', 0)
    for c in cs:
        b = bass(c.chord, low)
        top = ceiling(en, c.a, c.b, row, 64)
        ts = en.grid(c.a, c.b, 1, ref=c.bar.start)
        line = [q for q in tones(c.chord.core, b + 7, min(top, b + 19)) if q % 12 != b % 12 or q - b > 12]
        if len(ts) < 2 or len(line) < 2:
            plain(en, c, b, stack(c.chord, b, top, 4), off - 9)
            continue
        strike(en, 'bass1', c.a, c.length, [b], off - 6)
        path = arch(len(line), len(ts) - 1)
        for i, t in enumerate(ts[1:]):
            strike(en, 'mid', t, (ts[i + 2] if i + 2 < len(ts) else c.b) - t, [line[path[i]]], off - 14)


def walk_path(b, to, n, pcs, chord, early=1):
    """n basses from b that lead into `to`: the bass, its fifth or itself again, then steps; none of the first `early`
    (those in the chord's first half, where H7 wants its bass at the bottom) is a step."""
    if n <= 1:
        return [b]
    steps = []
    side = 1 if b > to else -1  # come from the side the hand is on
    q = to
    # steps only in the second half: the chord's own bass is heard first
    for _ in range(max(0, min(n - max(1, early), 3, max(1, n // 2)))):
        q += side
        while q % 12 not in pcs:
            q += side
        steps.append(q)
    steps = steps[::-1]
    if steps and abs(steps[-1] - to) > 2:
        steps[-1] = to + side
    out = [b]
    fill = n - 1 - len(steps)
    fifth = near(chord.fifth, b + 1, b + 11)  # above the bass: under it, it would turn the chord over
    out += [fifth if fifth is not None and fifth <= 47 and i % 2 == 0 else b for i in range(fill)]
    out += steps
    out = out[:n]
    # a last step that stands still or leaps wider than a fifth: a neighbour of the target a semitone off (the chromatic
    # approach), or its fifth above, leads in instead
    if len(out) >= 2 and not 0 < abs(out[-1] - out[-2]) <= 7:
        for q in (to + side, to - side, to + 7):
            if 0 < abs(q - out[-2]) <= 7 and (abs(q - to) == 1 or q % 12 in pcs):
                out[-1] = q
                break
    return out


def bells(en, row, cs):
    """A deep fifth held; the hand crosses over for one soft chord high up, where the song's second line answers when it
    has one there."""
    p = row.left
    low, off = low_of(en, row, 33), p.get('off', 0)
    for k, c in enumerate(cs):
        b = bass(c.chord, low)
        f = near(c.chord.fifth, b + 5, b + 12)
        strike(en, 'bass1', c.a, c.length, [b] + ([f] if f and f - b >= 7 and en._ok_low(b, f) else []), off - 9)
        answer = next((n for n in en.f.second if c.a + 0.9 <= n.on < c.b - 0.4 and n.pitch % 12 in c.chord.pcs), None)
        if c.length < 1.9 or (answer is None and k % 2 == 0):
            continue
        t = answer.on if answer is not None else c.a + c.length - min(1.0, c.length / 4)
        # unequal pulses: the last pulse start, as 4/4 has its fourth beat
        if answer is None and en.f.bar_at(t).mixed:
            t = ([x for x in en.grid(c.a + 0.9, c.b - 0.4, 1)] or [t])[-1]
        hi = max([e['pitch'] for e in en.ev if e['voice'] == 'tune' and e['on'] <= t < e['on'] + e['dur'] + 1] or [72])
        if answer is not None:
            q = near(answer.pitch, hi + 3, hi + 15)
            got = [x for x in middle(c.chord, max(q - 9, hi + 1), q - 3, 1, None, (hi, q))] + [q] if q else []
        else:
            got = middle(c.chord, hi + 3, min(100, hi + 16), 2, None, (hi,))
        strike(en, 'mid', t, min(1.5, c.b - t), got, off - 18)
