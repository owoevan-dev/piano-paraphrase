"""The one registry of techniques: `cards.json` beside this file lists every technique with its kind, the meters,
settings and tempi it allows, its source, its refusals and its defining pattern in the final events. The cards, the
source check and the tests are all made from it.

A pattern is a named check over the events the technique itself wrote and that survive cleanup and repair (each event
carries, inside the engine, the technique that wrote it: `Engine.tag`), in one row. A technique that writes no notes
(`breath`, `broaden`) is checked by its own effect.

    techniques(arrangement events with 'tech', frame, engine)  -> the arrangement's list: for each row and technique, what was asked and what was played,
                                                                 how many of its events survive, and whether its pattern is there
"""

import collections
import json
from pathlib import Path

EPS = 1e-6
NEAR = 1e-3  # one stroke, where a time was kept to four decimals (a third of a beat is not exact there)
HERE = Path(__file__).resolve().parent
REGISTRY = json.loads((HERE / 'cards.json').read_text(encoding='utf-8'))
CARDS = {(c['kind'], c['name']): c for c in REGISTRY['cards']}


def card(kind, name):
    return CARDS.get((kind, name))


def band(bpm):
    """The registry's tempo band of a tempo in quarters a minute."""
    return 'slow' if bpm < 90 else 'middle' if bpm <= 150 else 'fast'


PLAINEST = {('tune', 'single'), ('left', 'hold')}  # the two with a pattern for every sequence of pulses


def meter_name(bar):
    """A bar's meter as the registry names it: the meter alone where the bar has its meter's own default division (4/4,
    6/8, 10/8 in twos), else with its division (5/8 = 2+3, 7/4 = 4+3, 9/8 = 2+2+2+3, and equal pulses too, 6/8 =
    2+2+2); the fives and sevens always."""
    from .meter import default, unit_and_count

    name = f'{bar.num}/{bar.den}'
    try:
        unit, _ = unit_and_count(bar.num, bar.den)
        sizes = tuple(round(d / unit) for _, d in bar.pulses) if bar.den >= 8 else tuple(len(g) for g in bar.groups)
        mine = default(bar.num, bar.den)
    except (ValueError, ZeroDivisionError):
        return name
    if bar.num in (5, 7) or bar.mixed or sizes != mine:
        name += ' = ' + '+'.join(map(str, sizes))
    return name


def refused(kind, name, setting, bpm=None, meters=(), old=False):
    """Why the card refuses a technique at this setting, tempo and in these meters, or None (a card's own combinations).
    `old`: in a plan of the old mode, whose settings the card may name apart (the tag: settings 4 and 5)."""
    c = card(kind, name)
    if c is None:
        return None
    a = c['allows']
    settings = a.get('settings of the old mode', a['settings']) if old else a['settings']
    if setting not in settings:
        return f'{name} is played at settings {", ".join(map(str, settings))}'
    unswept = sorted({m for m in meters if m not in REGISTRY['combinations']['meters']})
    # the cards hold where the registry has played them, and nowhere else
    if unswept and (kind, name) not in PLAINEST:
        return (
            f'{name} is not verified in {", ".join(unswept)}: the registry sweeps {len(REGISTRY["combinations"]["meters"])} meters, and in another the '
            'tune alone and a held chord stand in'
        )
    if bpm is not None and band(bpm) not in a['tempi']:
        return f'{name} is not played at a {band(bpm)} tempo ({REGISTRY["tempo bands"][band(bpm)]})'
    # a tempo limit of the card's own, inside the bands (the chorale to 112)
    lo, hi = a.get('bpm', [0, 999])
    if bpm is not None and not lo <= bpm <= hi:
        return f'{name} is played {"from" if bpm < lo else "up to"} {lo if bpm < lo else hi} BPM (here {bpm:.0f})'
    # a combination the card names apart, with its own reason; one without a setting, a tempo or meters holds in all
    for x in a.get('except', []):
        if (
            x.get('setting', setting) == setting
            and (x.get('tempo') is None or bpm is not None and band(bpm) == x['tempo'])
            and (not x.get('meters') or set(x['meters']) & set(meters))
        ):
            return (
                name
                + (f' at setting {setting}' if 'setting' in x else '')
                + (f' and a {x["tempo"]} tempo' if 'tempo' in x else '')
                + (f' in {", ".join(x["meters"])}' if x.get('meters') else '')
                + f': {x["why"]}'
            )
    if a['meters'] != 'all':
        bad = [m for m in meters if m not in a['meters']]
        if bad:
            return f'{name} is not played in {bad[0]}'
    return None


# ---- the shapes
def _onsets(evs):
    by = {}
    for e in sorted(evs, key=lambda e: (e['on'], e['pitch'])):
        by.setdefault(round(e['on'], 4), []).append(e)
    return sorted(by.items())


def _spans(ctx):
    """The row's chords, as (start, end), cut to the row."""
    a, b = ctx['start'], ctx['end']
    return [(max(a, c.start), min(b, c.end)) for c in ctx['chords'] if c.end > a + EPS and c.start < b - EPS]


def left_until(row):
    """The beat up to which a row's left hand plays its figure: where a join lays a bar of its own, or the row's end."""
    j = row.join or {}
    return row.end - j.get('beats', 0) if j.get('kind') in ('stop', 'push', 'hush') else row.end


def idle(fig, row, keeps):
    """Why a left-hand figure has nothing to play in a row, where its card can say so: a join lays the row's only bar, or
    the song is silent through it."""
    if not any(r['why'] == 'join' for r in (card('left', fig) or {}).get('refuses', ())):
        return None
    end = left_until(row)
    if end < row.start + EPS:
        return 'join'
    at = row.start
    for a, b in sorted((a, b) for a, b, scope in keeps if scope == 'all'):
        at = max(at, b) if a < at + EPS else at
    return 'silence' if at > end - EPS else None


def _figured(ctx):
    """The row's chords as `_spans` has them, those left out that a join lays."""
    return _spans({**ctx, 'end': ctx.get('left until', ctx['end'])})


def held_chord(evs, ctx):
    """A bass and two more tones over it in a chord: struck together, rolled, or as a second stroke."""
    good = 0
    for a, b in _spans(ctx):
        mine = [e for e in evs if a - EPS <= e['on'] < b - EPS]
        if any(e['kind'] in ('bass1', 'bass') for e in mine) and len({e['pitch'] for e in mine}) >= 3:
            good += 1
    return good >= 1


def deep_and_high(evs, ctx):
    """A deep bass held a beat or more, and a chord high up from the same hand."""
    return any(e['pitch'] <= 52 and e['dur'] >= 1 - EPS for e in evs) and any(
        e['pitch'] >= 60 and e['kind'] == 'mid' for e in evs
    )


def broken(evs, ctx, peak=False):
    """Single notes one after another over a chord, three tones or more after its bass, or two where the chord has only
    two strokes after it (a bar of three beats a note a beat); with `peak`, rising and then falling back."""
    for a, b in _spans(ctx):
        groups = [g for t, g in _onsets([e for e in evs if a - EPS <= e['on'] < b - EPS])]
        singles = [g[0]['pitch'] for g in groups[1:] if len(g) == 1]
        if len(set(singles)) >= (3 if peak or len(groups) > 3 else 2) and len(singles) == len(groups) - 1:
            if not peak:
                return True
            top = singles.index(max(singles))
            if 0 < top < len(singles) - 1:
                return True
    return False


def arch(evs, ctx):
    return broken(evs, ctx, peak=True)


def alternate(evs, ctx):
    """The bass, then a chord over it before the next bass, twice or more."""
    seq = []
    for t, g in _onsets(evs):
        if any(e['kind'] in ('bass1', 'bass', 'approach') for e in g) and len(g) <= 2:
            seq.append('b')
        elif len(g) >= 2 or g[0]['kind'] == 'mid':
            seq.append('c')
    pairs = sum(1 for x, y in zip(seq, seq[1:]) if x == 'b' and y == 'c')
    return pairs >= 2


def octave_bass(evs, ctx):
    """A bass struck with its octave, twice or more."""
    n = 0
    for t, g in _onsets(evs):
        ps = sorted(e['pitch'] for e in g)
        if len(ps) >= 2 and ps[1] - ps[0] == 12 and ps[0] < 55:
            n += 1
    return n >= 2


def repeated_chords(evs, ctx):
    """The same middle chord struck three times or more in a chord, on a grid."""
    for a, b in _spans(ctx):
        groups = [
            tuple(sorted(e['pitch'] for e in g if e['kind'] == 'mid'))
            for t, g in _onsets([e for e in evs if a - EPS <= e['on'] < b - EPS])
        ]
        groups = [g for g in groups if len(g) >= 2]
        if any(groups.count(g) >= 3 for g in set(groups)):
            return True
    return False


def opened_chords(evs, ctx):
    """A chord opened from its bass, one stroke after another: its lowest key first, three keys in all, or two in a chord
    too short for a third stroke as far on; in half the row's chords or more."""
    good, spans = 0, _figured(ctx)
    for a, b in spans:
        got = _onsets([e for e in evs if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS])
        keys = {e['pitch'] for _, g in got for e in g}
        step = min([y - x for (x, _), (y, _) in zip(got, got[1:])] + [1.0])
        want = 3 if b - a > 2 * step + EPS else 2
        good += len(got) >= want and len(keys) >= want and min(e['pitch'] for e in got[0][1]) == min(keys)
    return bool(spans) and 2 * good >= len(spans)


def bass_then_chords(evs, ctx):
    """A bass and, after it, chords of two keys or more over it in the same chord of the song, twice or more in a row."""
    n = 0
    for a, b in _figured(ctx):
        low = None
        for t, g in _onsets([e for e in evs if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS]):
            if any(e['kind'] in ('bass1', 'bass') for e in g):
                low = max(e['pitch'] for e in g)
            elif len(g) >= 2 and low is not None and min(e['pitch'] for e in g) > low:
                n, low = n + 1, None
    return n >= 2


def bass_where_it_plays(evs, ctx):
    """The song's own bass, and what the row's strength leaves of it: half the figure's bass strokes or more on a note of
    the song's bass, or on the eighth beside it."""
    song = sorted(t for t in ctx['song_bass'] if ctx['start'] - 0.5 <= t < ctx['end'])
    mine = {round(e['on'], 3) for e in evs if e['kind'] in ('bass1', 'bass')}
    return bool(mine) and 2 * sum(any(abs(t - x) <= 0.25 + EPS for x in song) for t in mine) >= len(mine)


def follows_bass(evs, ctx):
    """The song's own bass line: half its notes in the row or more struck where it plays them."""
    mine = [t for t in ctx['song_bass'] if ctx['start'] - EPS <= t < ctx['end'] - EPS]
    ons = {round(e['on'], 3) for e in evs if e['kind'] in ('bass1', 'bass')}
    return bool(mine) and sum(round(t, 3) in ons for t in mine) >= 0.5 * len(mine)


def kick_snare(evs, ctx):
    """Basses on the song's kick, chords on its snare: half the row's kicks have a bass."""
    kicks = [t for t in ctx['kick'] if ctx['start'] - EPS <= t < ctx['end'] - EPS]
    ons = {round(e['on'], 2) for e in evs if e['kind'] in ('bass1', 'bass')}
    chords = {round(e['on'], 2) for e in evs if e['kind'] == 'mid'}
    return bool(kicks) and sum(round(t, 2) in ons for t in kicks) >= 0.5 * len(kicks) and bool(chords)


def octave_tremolo(evs, ctx):
    """A bass and its octave in turn: four strokes or more in a row, on one bass and its octave (octave steps of
    unrelated pairs were counted together)."""
    ps = [g[0]['pitch'] for t, g in _onsets(evs) if len(g) == 1]
    best = run = 1 if ps else 0
    for i in range(1, len(ps)):
        if abs(ps[i] - ps[i - 1]) == 12:
            run = run + 1 if run == 1 or ps[i] == ps[i - 2] else 2
        else:
            run = 1
        best = max(best, run)
    return best >= 4


def octave_steps(evs, ctx):
    """Octaves, three or more in a row."""
    run = best = 0
    for t, g in _onsets(evs):
        ps = sorted(e['pitch'] for e in g)
        run = run + 1 if len(ps) == 2 and ps[1] - ps[0] == 12 else 0
        best = max(best, run)
    return best >= 3


def _tune_pairs(evs, ctx):
    """The row's own tune notes by onset: those its setting owns, not every tune note in its time."""
    return {round(e['on'], 4): e['pitch'] for e in _row_tune(evs, ctx)}


def tune_alone(evs, ctx):
    """The tune itself, in the row: the row's own tune notes, two of them or more (its one note, where the tune has one
    there)."""
    there = sum(1 for e in ctx['events'] if e['kind'] == 'tune' and ctx['start'] - EPS <= e['on'] < ctx['end'] - EPS)
    return len(_tune_pairs(evs, ctx)) >= max(1, min(2, there))


def below(evs, ctx, low=8, high=9):
    """A tone a sixth (or `low` to `high` semitones) under the tune notes it is struck with, at two of them or more (the
    hand decides how many it can take)."""
    tune = _tune_pairs(evs, ctx)
    hit = {t for t, p in tune.items() if any(abs(e['on'] - t) < NEAR and low <= p - e['pitch'] <= high for e in evs)}
    return bool(tune) and len(hit) >= min(2, len(tune))  # a row with no tune has no pattern


def octave_below(evs, ctx):
    return below(evs, ctx, 12, 12)


def chord_under(evs, ctx):
    """Two tones or more under the tune notes they are struck with, at two of them or more."""
    tune = _tune_pairs(evs, ctx)
    hit = {t for t, p in tune.items() if sum(1 for e in evs if abs(e['on'] - t) < NEAR and e['pitch'] < p) >= 2}
    return bool(tune) and len(hit) >= min(2, len(tune))


def restrike(evs, ctx):
    """Notes struck again under the tune between its own notes, at two times or more (two keys of one stroke were
    counted as two)."""
    tune = set(_tune_pairs(evs, ctx))
    return len({round(e['on'], 4) for e in evs if e['kind'] == 'again' and round(e['on'], 4) not in tune}) >= 2


def ripple(evs, ctx):
    """A broken chord in the tune's own hand, under it, four notes or more."""
    return sum(1 for e in evs if e['kind'] == 'again' and e['hand'] == 'R') >= 4


def tune_in_left(evs, ctx):
    """The tune in the left hand: most of its notes."""
    tune = _row_tune(evs, ctx)
    return bool(tune) and sum(e['hand'] == 'L' for e in tune) >= 0.6 * len(tune)


def tune_middle(evs, ctx):
    """The tune in the middle with a lace of chord tones over it: four lace notes or more above the tune."""
    tune = _row_tune(evs, ctx)
    lace = [e for e in evs if e['kind'] == 'again' and e['hand'] == 'R']
    return len(tune) >= 2 and len(lace) >= 4 and sum(e['pitch'] > min(t['pitch'] for t in tune) for e in lace) >= 4


def layered(evs, ctx):
    """The tune doubled an octave under it with tones between, in both hands."""
    return sum(1 for e in evs if e['kind'] == 'octave') >= 2 and any(e['kind'] == 'inner' for e in evs)


def hammered(evs, ctx):
    """Tune notes struck again, two or more."""
    return sum(1 for e in evs if e['kind'] == 'again') >= 2


def _runs(evs):
    by = {}
    for e in sorted(evs, key=lambda e: e['on']):
        if e['kind'] == 'run':
            by.setdefault(e.get('run'), []).append(e['pitch'])
    return [ps for ps in by.values() if len(ps) >= 3]


def run_steps(evs, ctx, low=1, high=2, share=0.7, way=0):
    """A run of three notes or more whose steps lie between `low` and `high` semitones, seven in ten or more (`way`:
    rising or falling overall)."""
    for ps in _runs(evs):
        steps = [abs(y - x) for x, y in zip(ps, ps[1:])]
        if sum(low <= s <= high for s in steps) >= share * len(steps) and (way == 0 or (ps[-1] - ps[0]) * way > 0):
            return True
    return False


def run_semitones(evs, ctx):
    return run_steps(evs, ctx, 1, 1)


def run_leaps(evs, ctx, way=0):
    """A run of three notes or more by a chord's tones: steps of a whole tone to a sixth, eight in ten or more, and half
    of them a third or wider (a seventh chord's seventh lies a whole tone under its root; a scale's steps are never a
    third)."""
    for ps in _runs(evs):
        steps = [abs(y - x) for x, y in zip(ps, ps[1:])]
        if (
            steps
            and sum(2 <= s <= 9 for s in steps) >= 0.8 * len(steps)
            and sum(3 <= s <= 9 for s in steps) >= 0.5 * len(steps)
            and (way == 0 or (ps[-1] - ps[0]) * way > 0)
        ):
            return True
    return False


def run_leaps_down(evs, ctx):
    return run_leaps(evs, ctx, -1)


def turned(evs, ctx):
    """A turn: the step above, the note, the step below, the note."""
    for ps in _runs(evs):
        for i in range(len(ps) - 2):
            a, b, c = ps[i : i + 3]
            if 0 < a - b <= 2 and 0 < b - c <= 2:
                return True
    return False


def some_notes(evs, ctx):
    """Notes of its own in the gap, one or more (an echo of a single note of the second line is an echo)."""
    return len(evs) >= 1


def walked(evs, ctx):
    """Basses stepping toward the next bass, two or more (moves of a fifth or less, nearly all of them moving), or the
    bass held or struck again and then two such moves or more leading out of it (left.walk_path: 'the bass, its fifth
    or itself again, then steps')."""
    ps = [min(e['pitch'] for e in g) for t, g in _onsets([e for e in evs if e['hand'] == 'L'])]
    moves = [0 < abs(y - x) <= 7 for x, y in zip(ps, ps[1:])]
    trailing = next((k for k, m in enumerate(reversed(moves)) if not m), len(moves))
    return len(ps) >= 2 and (sum(moves) >= len(ps) - 1 - len(ps) // 3 or trailing >= 2)


def _run_lines(evs):
    """The run as one line (a fall handed from the right hand to the left), and each hand's own line (a run in both
    hands at once)."""
    runs = sorted((e for e in evs if e['kind'] == 'run'), key=lambda e: e['on'])
    return [[e['pitch'] for e in runs]] + [[e['pitch'] for e in runs if e['hand'] == h] for h in 'LR']


def run_up(evs, ctx):
    return any(
        len(ps) >= 3 and ps[-1] > ps[0] and sum(y > x for x, y in zip(ps, ps[1:])) >= 0.6 * (len(ps) - 1)
        for ps in _run_lines(evs)
    )


def run_down(evs, ctx):
    return any(
        len(ps) >= 3 and ps[-1] < ps[0] and sum(y < x for x, y in zip(ps, ps[1:])) >= 0.6 * (len(ps) - 1)
        for ps in _run_lines(evs)
    )


def contrary(evs, ctx):
    """A chromatic line climbing in the left hand (a whole step where cleanup took away a semitone that rubbed against
    the tune), the right falling by semitones where the tune leaves room."""
    left = [g[0]['pitch'] for t, g in _onsets([e for e in evs if e['hand'] == 'L' and e['kind'] == 'run'])]
    moves = [y - x for x, y in zip(left, left[1:])]
    return len(left) >= 2 and all(m in (1, 2) for m in moves) and 3 * moves.count(1) >= 2 * len(moves)


def silence(evs, ctx):
    """The silence the breath keeps at the row's end: a protected span with nothing struck in it."""
    end = ctx['end']
    spans = [(a, b) for a, b, s in ctx['keeps'] if s == 'all' and abs(b - end) < 1e-3]
    return bool(spans) and not any(a + EPS < e['on'] < b - EPS for a, b in spans for e in ctx['events'])


def slower(evs, ctx):
    """The join's own slowing: the row's last beat as played at least three in a hundred longer than the same beat
    without the join, the song's tempo and the row's own time as they are (a slowing of the song's own was taken for
    the join's); where that map is not given, the last beat against the first."""
    sec, without = ctx['sec'], ctx.get('unjoined')
    a, b = ctx['start'], ctx['end']
    last = sec(b) - sec(b - 1)
    if without is not None:
        return last >= (without(b) - without(b - 1)) * 1.03
    return last >= (sec(a + 1) - sec(a)) * 1.03


def _blocks(evs):
    """The strokes of each hand in turn: [(hand, [pitches])], one block for each run of strokes by one hand."""
    out = []
    for t, g in _onsets(evs):
        hs = {e['hand'] for e in g}
        if len(hs) != 1:
            continue
        h = hs.pop()
        if out and out[-1][0] == h:
            out[-1][1].extend(e['pitch'] for e in g)
        else:
            out.append((h, [e['pitch'] for e in g]))
    return out


def hands_alternate(evs, ctx):
    """Hand over hand: one line handed from hand to hand, five notes or more over two turns or more, going on in one
    direction by a tenth or more."""
    bl = _blocks(evs)
    for i in range(len(bl) - 1):
        two = bl[i : i + 2]
        if sum(len(b[1]) for b in two) >= 5 and abs(max(two[-1][1]) - min(two[0][1])) >= 15:
            return True
    return False


def cadenza(evs, ctx):
    """A low octave and a chord together, then the chord hand over hand or a closing run in contrary motion (the right
    hand falling while the left rises, three strokes or more)."""
    ons = _onsets(evs)
    if not ons:
        return False
    first = ons[0][1]
    low = sorted(e['pitch'] for e in first if e['hand'] == 'L')
    start = len(low) >= 2 and low[1] - low[0] == 12 and sum(e['hand'] == 'R' for e in first) >= 2
    both = [
        (min(e['pitch'] for e in g if e['hand'] == 'L'), max(e['pitch'] for e in g if e['hand'] == 'R'))
        for t, g in ons
        if {e['hand'] for e in g} == {'L', 'R'}
    ]
    return start and (
        hands_alternate(evs[1:] if len(evs) > 1 else evs, ctx)
        or any(
            all(both[j + 1][0] > both[j][0] and both[j + 1][1] < both[j][1] for j in range(i, i + 2))
            for i in range(len(both) - 2)
        )
    )


def top_to_bottom(evs, ctx):
    """From the top of the keyboard down: each hand's strokes falling, four strokes or more in all, over two octaves or
    more."""
    ons = _onsets(evs)
    if len(ons) < 4:
        return False
    falls = True
    for h in ('L', 'R'):
        ps = [max(e['pitch'] for e in g if e['hand'] == h) for t, g in ons if any(e['hand'] == h for e in g)]
        if len(ps) >= 2 and sum(y < x for x, y in zip(ps, ps[1:])) < 0.7 * (len(ps) - 1):
            falls = False
    top, bottom = max(e['pitch'] for e in ons[0][1]), min(e['pitch'] for e in ons[-1][1])
    return falls and top - bottom >= 24


def closing_chords(evs, ctx):
    """The close: a chord of three tones or more struck in the row."""
    return any(len({e['pitch'] for e in g}) >= 3 for t, g in _onsets(evs))


def paired(evs, ctx):
    """Hits in both hands together, twice or more."""
    return (
        sum(
            1
            for t, g in _onsets([e for e in evs if e['kind'] == 'pair' or e.get('pair')])
            if {'L', 'R'} <= {e['hand'] for e in g}
        )
        >= 2
        or sum(1 for t, g in _onsets(evs) if {'L', 'R'} <= {e['hand'] for e in g}) >= 2
    )


def answers(evs, ctx):
    """With no tune, the chord answering the left hand high in the right hand, twice or more, or once in a row of one
    bar (and hits in both hands together where the band stops)."""
    one_bar = (
        'start' in ctx and ctx['end'] - ctx['start'] <= max((b.length for b in ctx.get('bars', [])), default=4) + 1e-6
    )
    return sum(
        1 for t, g in _onsets([e for e in evs if e['hand'] == 'R']) if len(g) >= 2 and min(e['pitch'] for e in g) >= 60
    ) >= (1 if one_bar else 2)


# ---- more left-hand figures
def _left_singles(evs, a, b):
    return [
        g[0]['pitch']
        for t, g in _onsets([e for e in evs if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS])
        if len(g) == 1
    ]


def low_high_mid_high(evs, ctx):
    """Alberti: low, high, middle, high in the left hand over one chord, once or more."""
    for a, b in _spans(ctx):
        ps = _left_singles(evs, a, b)
        if any(ps[i] < ps[i + 2] < ps[i + 1] == ps[i + 3] for i in range(len(ps) - 3)):
            return True
    return False


def wide_arch(evs, ctx):
    """The nocturne: single notes over a chord climbing more than an octave and a fifth from its bass and coming back,
    once or more."""
    for a, b in _spans(ctx):
        ps = _left_singles(evs, a, b)
        if len(ps) >= 4:
            top = ps.index(max(ps))
            if 0 < top < len(ps) - 1 and max(ps) - ps[0] >= 19 and ps[top + 1] < max(ps):
                return True
    return False


def boogie_line(evs, ctx):
    """The boogie: four single bass notes or more over a chord rising by its third, fifth and sixth (or seventh) from
    its root, once or more."""
    for a, b in _spans(ctx):
        ps = _left_singles(evs, a, b)
        for i in range(len(ps) - 3):
            d = [p - ps[i] for p in ps[i : i + 4]]
            if d[1] in (3, 4) and d[2] == 7 and d[3] in (9, 10):
                return True
    return False


def a_note_a_pulse(evs, ctx):
    """A walking bass: single low notes on the bar's own pulse starts, one after another, four or more in a row, each
    moving by a fifth or less (evenly spaced notes off the pulse passed, and three notes counted as four)."""
    starts = sorted({round(b.start + o, 4) for b in ctx.get('bars', []) for o, _ in b.pulses})
    index = {t: k for k, t in enumerate(starts)}
    best = run = 0
    last = None
    for t, g in _onsets([e for e in evs if e['hand'] == 'L' and e['pitch'] < 55]):
        k = index.get(round(t, 4))
        if len(g) != 1 or k is None:
            run, last = 0, None
            continue
        p = g[0]['pitch']
        run = run + 1 if last is not None and k == last[0] + 1 and 0 < abs(p - last[1]) <= 7 else 1
        best, last = max(best, run), (k, p)
    return best >= 4


def shell_dyad(evs, ctx):
    """The shell: a bass, then two tones a minor third to a major sixth apart over it in the left hand, in two chords or
    more."""
    n = 0
    for a, b in _spans(ctx):
        gs = [g for t, g in _onsets([e for e in evs if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS])]
        if any(
            len(g) == 2 and 3 <= g[1]['pitch'] - g[0]['pitch'] <= 9 and g[0]['pitch'] > min(e['pitch'] for e in gs[0])
            for g in gs[1:]
        ) or any(len(g) >= 2 and g[1]['pitch'] - g[0]['pitch'] >= 9 for g in gs[:1]):
            n += 1
    return n >= min(2, len(_spans(ctx)))


def open_fifths(evs, ctx):
    """The drone: open fifths (or sixths over an inversion) in the left hand, struck and struck again, twice or more."""
    pairs = [
        g
        for t, g in _onsets([e for e in evs if e['hand'] == 'L'])
        if len(g) == 2 and g[1]['pitch'] - g[0]['pitch'] in (6, 7, 8)
    ]
    return len(pairs) >= 2


def three_halves(evs, ctx):
    """The hemiola: left-hand strokes two beats apart, three of them over two bars of three beats, once or more."""
    starts = sorted({round(e['on'], 4) for e in evs if e['hand'] == 'L' and e['kind'] in ('bass1', 'bass')})
    return any(round(y - x, 3) == 2 and round(z - y, 3) == 2 for x, y, z in zip(starts, starts[1:], starts[2:]))


def stride_leaps(evs, ctx):
    """Stride: a low bass, then a chord of two tones or more at least a sixth over it on the next pulse, twice or more."""
    gs = [(t, g) for t, g in _onsets([e for e in evs if e['hand'] == 'L'])]
    n = 0
    for (t0, g0), (t1, g1) in zip(gs, gs[1:]):
        if (
            max(e['pitch'] for e in g0) <= 52
            and len(g1) >= 2
            and min(e['pitch'] for e in g1) - max(e['pitch'] for e in g0) >= 8
        ):
            n += 1
    return n >= 2


def habanera_rhythm(evs, ctx):
    """The habanera: bass notes on the first, the fourth, the fifth and the seventh sixteenth of two beats (dotted
    eighth, sixteenth, two eighths), once or more."""
    ts = sorted({round(e['on'], 4) for e in evs if e['hand'] == 'L'})
    have = set(ts)
    return any({round(t + 0.75, 4), round(t + 1, 4), round(t + 1.5, 4)} <= have for t in ts)


def offbeat_chords(evs, ctx):
    """The montuno: left-hand chords off the beat (on an eighth between pulses) after a bass on it, twice or more."""
    n = 0
    for t, g in _onsets([e for e in evs if e['hand'] == 'L']):
        if len(g) >= 2 and abs(t * 2 - round(t * 2)) < 1e-6 and abs(t - round(t)) > 1e-6:
            n += 1
    return n >= 2


def _row_tune(evs, ctx):
    """The tune notes the row's setting owns, in its time."""
    return [e for e in evs if e['kind'] == 'tune' and ctx['start'] - EPS <= e['on'] < ctx['end'] - EPS]


def restruck_chords(evs, ctx):
    """Restruck: a close chord under the tune struck again between its notes, three times or more, the tune without its
    octave."""
    tune = _row_tune(evs, ctx)
    octs = [e for e in evs if e['kind'] == 'octave']
    again = [
        g
        for t, g in _onsets([e for e in evs if e['hand'] == 'R' and e['kind'] in ('inner', 'again')])
        if len(g) >= 2 and not any(abs(t - x['on']) < NEAR for x in tune)
    ]
    return len(again) >= 3 and len(octs) < 0.5 * max(1, len(tune))


def inner_voice(evs, ctx):
    """A moving inner voice: the tune in octaves and single notes between them, between its notes, moving, three or
    more."""
    tune = _row_tune(evs, ctx)
    octs = [e for e in evs if e['kind'] == 'octave']
    inner = [
        g[0]['pitch'] for t, g in _onsets([e for e in evs if e['hand'] == 'R' and e['kind'] == 'again']) if len(g) == 1
    ]
    return len(octs) >= 0.5 * max(1, len(tune)) and len(inner) >= 3 and len(set(inner)) >= 2


def ornaments(evs, ctx):
    """Ornaments: a turn (the step above, the note, the step below, the note) or two grace notes or more."""
    orn = sorted((e for e in evs if e.get('orn') and e['hand'] == 'R'), key=lambda e: e['on'])
    ps = [e['pitch'] for e in orn]
    turn = any(ps[i] > ps[i + 1] > ps[i + 2] < ps[i + 3] == ps[i + 1] for i in range(len(ps) - 3))
    return turn or len(orn) >= 2


def locked(evs, ctx):
    """Locked hands: tune notes on top of a close chord of three tones or more (two at settings 1 and 2), the left hand
    an octave under the tune, at a third of them or more."""
    tune = _row_tune(evs, ctx)
    hit = 0
    for t in tune:
        under = [
            e
            for e in evs
            if e['hand'] == 'R'
            and e['kind'] == 'inner'
            and abs(e['on'] - t['on']) < EPS
            and t['pitch'] - 12 < e['pitch'] < t['pitch']
        ]
        low = any(e['hand'] == 'L' and abs(e['on'] - t['on']) < EPS and e['pitch'] == t['pitch'] - 12 for e in evs)
        hit += len(under) >= 2 and low
    return bool(tune) and hit >= max(1, len(tune) / 3)


def octaves_run(evs, ctx):
    """An octave run: run notes struck with their octave under them, four or more."""
    by = {}
    for e in evs:
        if e['kind'] == 'run':
            by.setdefault(round(e['on'], 4), set()).add(e['pitch'])
    return sum(1 for ps in by.values() if any(p - 12 in ps for p in ps)) >= 4


def hands_turns(evs, ctx):
    """Hand over hand: run notes the hands take in turns, the hand changing twice or more, over an octave and a fifth or
    more."""
    runs = sorted((e for e in evs if e['kind'] == 'run'), key=lambda e: e['on'])
    if len(runs) < 5:
        return False
    return (
        sum(1 for a, b in zip(runs, runs[1:]) if a['hand'] != b['hand']) >= 2
        and max(e['pitch'] for e in runs) - min(e['pitch'] for e in runs) >= 19
    )


def accelerating(evs, ctx):
    """A pickup run: four notes or more rising, each gap no longer than the one before it, the last shorter than the
    first."""
    runs = sorted((e for e in evs if e['kind'] == 'run'), key=lambda e: e['on'])
    if len(runs) < 4:
        return False
    gaps = [y['on'] - x['on'] for x, y in zip(runs, runs[1:])]
    return (
        runs[-1]['pitch'] > runs[0]['pitch']
        and all(b <= a + 1e-6 for a, b in zip(gaps, gaps[1:]))
        and gaps[-1] < gaps[0] - 1e-6
    )


def tag_again(evs, ctx):
    """The tag: the row's tune, three notes or more, the same notes as the tune just before it, an octave higher (an
    average an octave up let unrelated notes pass)."""
    tune = sorted(
        (e for e in ctx['events'] if e['kind'] == 'tune' and ctx['start'] - EPS <= e['on'] < ctx['end'] - EPS),
        key=lambda e: (e['on'], -e['pitch']),
    )
    before = (
        sorted(
            (e for e in ctx['events'] if e['kind'] == 'tune' and e['on'] < ctx['start'] - EPS),
            key=lambda e: (e['on'], -e['pitch']),
        )[-len(tune) :]
        if tune
        else []
    )
    if len(tune) < 3 or len(before) < len(tune):
        return False
    return [t['pitch'] for t in tune] == [e['pitch'] + 12 for e in before]


def motor_steps(evs, ctx):
    """The motor: the bass, its fifth, its octave and the fifth again, one after another, once or more."""
    for a, b in _spans(ctx):
        ps = _left_singles(evs, a, b)
        if any(
            ps[i + 1] - ps[i] in (5, 7, 8) and ps[i + 2] - ps[i] == 12 and ps[i + 3] == ps[i + 1]
            for i in range(len(ps) - 3)
        ):
            return True
    return False


def octave_and_dyads(evs, ctx):
    """Deep octaves with light dyads: a bass in octave, then two-note strokes well over it, twice or more."""
    gs = [g for t, g in _onsets([e for e in evs if e['hand'] == 'L'])]
    n = 0
    for x, y in zip(gs, gs[1:]):
        if (
            len(x) == 2
            and x[1]['pitch'] - x[0]['pitch'] == 12
            and len(y) == 2
            and min(e['pitch'] for e in y) - x[1]['pitch'] >= 7
        ):
            n += 1
    return n >= min(2, max(1, len(_spans(ctx))))


def held_and_moving(evs, ctx):
    """A pedal line: a bass held through a chord and over it single notes moving, three or more, in two chords or more."""
    n = 0
    for a, b in _spans(ctx):
        gs = [g for t, g in _onsets([e for e in evs if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS])]
        if (
            gs
            and len(gs[0]) == 1
            and gs[0][0]['dur'] >= 0.75 * (b - a)
            and len([g for g in gs[1:] if len(g) == 1]) >= 2
            and len({g[0]['pitch'] for g in gs[1:]}) >= 2
        ):
            n += 1
    return n >= min(2, len(_spans(ctx)))


def four_parts(evs, ctx):
    """A chorale: the tune's notes of a quarter or more struck with two tones of its own under them in the right hand
    and its own bass in the left, at half of them or more (other notes of the arrangement counted, at a third)."""
    tune = [t for t in _row_tune(evs, ctx) if t['dur'] >= 1 - EPS]

    def four(t):
        at = [e for e in evs if abs(e['on'] - t['on']) < EPS and e['kind'] != 'tune']
        return sum(1 for e in at if e['hand'] == 'R' and e['pitch'] < t['pitch']) >= 2 and any(
            e['hand'] == 'L' for e in at
        )

    return bool(tune) and sum(four(t) for t in tune) >= len(tune) / 2


def rolls_under(evs, ctx):
    """Rolled: a quick roll of two tones or more from below into a tune note, twice or more."""
    tune = {round(t['on'], 4) for t in _row_tune(evs, ctx)}
    rolls = collections.Counter(
        min(tune, key=lambda x: abs(x - e['on'])) for e in evs if e.get('roll') and e['hand'] == 'R' and tune
    )
    return sum(1 for k, v in rolls.items() if v >= 2) >= 2


def chord_steps(evs, ctx):
    """The ladder: run strokes of two notes a third apart, three or more, stepping the same way."""
    by = {}
    for e in evs:
        if e['kind'] == 'run':
            by.setdefault(round(e['on'], 4), []).append(e['pitch'])
    seq = [max(ps) for t, ps in sorted(by.items()) if len(ps) == 2 and max(ps) - min(ps) in (3, 4)]
    return len(seq) >= 3 and (all(y > x for x, y in zip(seq, seq[1:])) or all(y < x for x, y in zip(seq, seq[1:])))


def bell_fifths(evs, ctx):
    """The bell opening: open fifths in both hands struck together, twice or more."""
    by = collections.defaultdict(lambda: {'L': [], 'R': []})
    for e in evs:
        by[round(e['on'], 4)][e['hand']].append(e['pitch'])
    return (
        sum(
            1
            for x in by.values()
            if len(x['L']) == 2 and max(x['L']) - min(x['L']) == 7 and any(b - a == 7 for a in x['R'] for b in x['R'])
        )
        >= 2
    )


def last_arpeggio(evs, ctx):
    """The last arpeggio: single notes rising from the bass over two octaves or more, in both hands, five or more."""
    ps = [g[0] for t, g in _onsets(evs) if len(g) == 1]
    return (
        len(ps) >= 5
        and all(y['pitch'] > x['pitch'] for x, y in zip(ps, ps[1:]))
        and ps[-1]['pitch'] - ps[0]['pitch'] >= 24
        and {e['hand'] for e in ps} == {'L', 'R'}
    )


def one_line(evs, ctx):
    """The idea in a gap: a line of the right hand, one key at a time, two strokes or more."""
    at = _onsets([e for e in evs if e['hand'] == 'R'])
    return len(at) >= 2 and all(len(g) == 1 for _, g in at)


def parts_line(evs, ctx):
    """Another part's own line in a gap of the tune: three strokes of the right hand or more, one key at a time, each a
    note of that part."""
    at = _onsets([e for e in evs if e['hand'] == 'R'])
    return len(at) >= 3 and all(len(g) == 1 and g[0].get('match') for _, g in at)


def climbs(evs, ctx):
    """A run up out of the bass: three strokes of the left hand or more, one key at a time, each above the one before."""
    at = _onsets([e for e in evs if e['hand'] == 'L'])
    keys = [g[0]['pitch'] for _, g in at if len(g) == 1]
    return len(keys) >= 3 and len(keys) == len(at) and all(y > x for x, y in zip(keys, keys[1:]))


def low_and_still(evs, ctx, strokes=2):
    """A bar that stands on its chords: the lowest key of each struck first, and `strokes` strokes a chord at the most."""
    got = []
    for a, b in _spans(ctx):
        mine = _onsets([e for e in evs if e['hand'] == 'L' and a - EPS <= e['on'] < b - EPS])
        if mine:
            low = min(e['pitch'] for _, g in mine for e in g)
            got.append(len(mine) <= strokes and low < 50 and low == min(e['pitch'] for e in mine[0][1]))
    return bool(got) and all(got)


def high_over_low(evs, ctx):
    """The idea alone: three strokes or more of the right hand, all in the upper half of the keyboard, over a low key
    under half the row's chords or more."""
    right = _onsets([e for e in evs if e['hand'] == 'R'])
    spans = _spans(ctx)
    low = sum(any(e['hand'] == 'L' and e['pitch'] < 50 and a - EPS <= e['on'] < b - EPS for e in evs) for a, b in spans)
    return (
        len(right) >= 3 and all(e['pitch'] >= 58 for _, g in right for e in g) and bool(spans) and 2 * low >= len(spans)
    )


def tumbles(evs, ctx):
    """The idea run together: eight notes of the right hand or more, one after another, over an octave or more, and a low
    key under them."""
    right = [g[0]['pitch'] for _, g in _onsets([e for e in evs if e['hand'] == 'R']) if len(g) == 1]
    return len(right) >= 8 and max(right) - min(right) >= 12 and any(e['hand'] == 'L' and e['pitch'] < 50 for e in evs)


SHAPES = {
    f.__name__: f
    for f in (
        one_line,
        parts_line,
        climbs,
        low_and_still,
        high_over_low,
        tumbles,
        motor_steps,
        octave_and_dyads,
        held_and_moving,
        four_parts,
        rolls_under,
        chord_steps,
        bell_fifths,
        last_arpeggio,
        octaves_run,
        hands_turns,
        accelerating,
        tag_again,
        restruck_chords,
        inner_voice,
        ornaments,
        locked,
        low_high_mid_high,
        wide_arch,
        boogie_line,
        a_note_a_pulse,
        shell_dyad,
        open_fifths,
        three_halves,
        stride_leaps,
        habanera_rhythm,
        offbeat_chords,
        answers,
        cadenza,
        held_chord,
        deep_and_high,
        broken,
        arch,
        alternate,
        octave_bass,
        repeated_chords,
        follows_bass,
        opened_chords,
        bass_then_chords,
        bass_where_it_plays,
        kick_snare,
        octave_tremolo,
        octave_steps,
        tune_alone,
        below,
        octave_below,
        chord_under,
        restrike,
        ripple,
        tune_in_left,
        tune_middle,
        layered,
        hammered,
        run_steps,
        run_semitones,
        run_leaps,
        run_leaps_down,
        turned,
        some_notes,
        walked,
        run_up,
        run_down,
        contrary,
        silence,
        slower,
        hands_alternate,
        top_to_bottom,
        closing_chords,
        paired,
    )
}


def check(kind, name, evs, ctx):
    """Whether a technique's defining pattern is in its surviving events of one row; None without a card. A setting of
    the tune is the row's own tune notes first, two of them or more (its one, where the tune has one there): what it
    adds around them counts only with them (eight settings were found without a tune note the row owns)."""
    c = card(kind, name)
    if c is None:
        return None
    if kind == 'tune' and not tune_alone(evs, ctx):
        return False
    p = c['pattern']
    return bool(SHAPES[p['shape']](evs, ctx, **{k: v for k, v in p.items() if k != 'shape'}))


# ---- the arrangement's list
def techniques(en, f):
    """For each row and technique: what was asked, what was played, how many of its events survive, and whether its
    pattern is there."""
    out = []
    ev = en.ev
    kicks = f.kick
    for r in f.rows:
        ctx = {
            'start': r.start,
            'end': r.end,
            'chords': [c for c in f.chords],
            'events': ev,
            'keeps': f.keeps,
            'sec': en.sec,
            'unjoined': getattr(f, 'unjoined', None),
            'bars': f.bars[r.first - 1 : r.last],
            'song_bass': [n.on for n in f.bass],
            'kick': kicks,
            'left until': left_until(r),
        }
        mine = [e for e in ev if e['row'] == r.n]
        spec = r.spec or {}

        def add(kind, asked, played, why=None, bars=None):
            tech = f'{kind}:{played}'
            # a tag's figure writes its strokes under the tag's name (`pieces.tag_ending`): they are the figure's (read
            # as none, a played hold was called incomplete); a setting of the tune owns its row's tune notes
            tag = kind == 'left' and r.piece == 'tag_ending' and played != 'none'
            evs = [
                e
                for e in mine
                if e.get('tech') == tech
                or kind == 'tune'
                and e.get('tech') == 'tune'
                or tag
                and e.get('tech') == 'piece:tag_ending'
            ]
            if bars is not None:  # one of two requests in turn: the events of its own bars only
                evs = [e for e in evs if any(b.start - EPS <= e['on'] < b.end - EPS for b in bars)]
            entry = {
                'row': r.n,
                'kind': kind,
                'asked': asked,
                'played': played,
                'events': len(evs),
                **({'bars': [b.n for b in bars]} if bars is not None else {}),
            }
            why = why or (
                r.left if kind == 'left' else r.join if kind == 'join' else r.tune if kind == 'tune' else {}
            ).get('why')
            if why and asked != played:
                entry['why'] = why
            if kind == 'join' and played in ('breath', 'broaden'):
                entry['pattern'] = check(kind, played, evs, ctx)
            elif bars is not None:  # the patterns are made for whole rows: here, whether anything of it is left
                entry['pattern'] = bool(evs)
            elif card(kind, played) is not None:
                # a setting is held to the tune notes of its row, not to the next row's pickup in its last bar too
                around = {**ctx, 'events': mine} if kind == 'tune' else ctx
                # (a tag is its tune, with a left hand under it or none)
                known = evs or kind == 'tune' or played == 'tag_ending'
                entry['pattern'] = check(kind, played, evs, around) if known else False
            if kind == 'tune' and (
                not any(e['kind'] == 'tune' for e in mine)
                or not any(e['kind'] == 'tune' and r.start - EPS <= e['on'] < r.end - EPS for e in ev)
            ):
                # no tune note sounds in the row (the tune rests, or the row takes none): nothing to set, not played
                entry['played'], entry['why'] = f'{played} (no tune here)', 'rest'
                entry.pop('pattern', None)
            elif entry.get('pattern') is False and asked == played:
                # played, but cleanup left too little of it for its pattern: no instance played as asked, and the
                # arrangement says so; a broadening the song's own tempo leaves no room for
                entry['played'] = f'{played} (incomplete)'
                entry['why'] = 'slows' if (kind, played) == ('join', 'broaden') else 'cleanup'
            out.append(entry)

        if r.piece:
            add('piece', spec.get('piece', r.piece), r.piece)
        # a vamp or a tag plays its row's setting and figure: their outcomes are the row's too
        if not r.piece or r.piece in ('vamp', 'tag_ending'):
            tune = r.tune.get('set', 'none')
            asked = spec.get('tune')
            asked = (asked.get('set') if isinstance(asked, dict) else asked) or tune
            if tune != 'none':
                add('tune', asked, tune)
            fig = r.left.get('fig', 'none')
            # both hands are the tune's and the figure played nothing: said, not lost, its alternate too; where the tune
            # rests and the figure plays, it is read as played
            # (a block that gave way to chords had both hands first)
            both = {asked, tune} & {'tenor', 'layers', 'left', 'hammer', 'block', 'chorale'} and not any(
                e.get('tech', '').startswith('left:') or r.piece == 'tag_ending' and e.get('tech') == 'piece:tag_ending'
                for e in mine
            )
            alt = r.left.get('alternate') if r.left.get('alternate') != fig else None
            asks = [x for x in (fig, alt) if x not in (None, 'none')]
            if asks and both:
                for x in asks:
                    add('left', r.left.get('asked', fig) if x == fig else x, 'none', 'hands')
            elif alt:
                # two figures in turn, bar by bar: each request on its own bars, a give-way as what it became there, no
                # event counted for two requests
                gave = {g['bar']: g for g in r.left.get('gave') or []}
                bars = f.bars[r.first - 1 : r.last]
                for want, own in ((fig, bars[0::2]), (alt, bars[1::2])):
                    by = {}
                    for b in own if want in asks else []:
                        g = gave.get(b.n)
                        by.setdefault((g['played'], g.get('why')) if g else (want, None), []).append(b)
                    for (played, why), bs in by.items():
                        add('left', want, played, why, bars=bs)
            elif asks:
                why = idle(fig, r, f.keeps)
                add('left', r.left.get('asked', fig), 'none' if why else fig, why)
        # each run laid or refused, by its place in the engine's list, in a row with a set piece too
        for k, x in enumerate(getattr(en, 'fills', [])):
            if x['row'] == r.n:
                tech = f'fill:{x["played"]}'
                evs = [e for e in mine if e.get('tech') == tech and e.get('run') == x['run']]
                entry = {
                    'row': r.n,
                    'kind': 'fill',
                    'asked': x['asked'],
                    'played': x['played'],
                    'events': len(evs),
                    'occurrence': k,
                    **({'why': x['why']} if x.get('why') else {}),
                    **({'pattern': check('fill', x['played'], evs, ctx)} if card('fill', x['played']) else {}),
                }
                if entry.get('pattern') is False and x['asked'] == x['played']:
                    entry['played'], entry['why'] = f'{x["played"]} (incomplete)', 'cleanup'
                out.append(entry)
        j = r.join.get('kind', 'none')
        asked_join = spec.get('join') if isinstance(spec.get('join'), str) else (spec.get('join') or {}).get('kind', j)
        if j != 'none' or (asked_join or 'none') != 'none':
            add('join', asked_join or 'none', j)
    return out
