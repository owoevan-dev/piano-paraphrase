"""The marks of the page: tempo, sections, dynamics, hairpins, accents, pedal and slurs. Every one says what the version
plays: the loudness is the tune's own, the pedal line the pedal's, a slur the tune's from one breath to the next.
`put(arr, p)` adds them to the page of `notation.py`."""

import re
import statistics
from fractions import Fraction as F
from xml.sax.saxutils import escape

from .notation import THREES, bar_index, exact

# up to this velocity: halfway between what notation programs play them at
BANDS = [(41, 'pp'), (57, 'p'), (72, 'mp'), (88, 'mf'), (104, 'f'), (128, 'ff')]
LEAVES = 2  # velocities past its band before a phrase gets a mark of its own
# velocities a phrase climbs or falls by for a hairpin, where it leads to a new mark; half as many where the plan means
# it to grow or fade
GROWS = 8
# a share of the last tempo written, for a new one; of the phrase's, for a ritardando: a phrase that only breathes at
# its end (most do, by less) has no word for it
TEMPO, RIT = 0.06, 0.13
NEAR = 0.04  # as near as this, a phrase is played at the tempo the song states
JUMP, HOLDS = 0.1, 1.9  # a step of the tempo so large that stays for so many beats is the song's own change, no slowing
LIFT = F(1, 3)  # beats the pedal is up for before the line ends


def put(arr, p, tempi=()):
    """`tempi`: [(beat, the song's own tempo from there)], where it is known."""
    p['directions'] = []
    p['doubles'] = set()
    sections(arr, p)
    tempo(arr, p, tempi)
    dynamics(arr, p)
    pedal(arr, p)
    values = {}  # a stroke's values, in order: (bar index, Value)
    for (i, staff), made in sorted(p['staves'].items()):
        for _, vs in made:
            for v in vs:
                if v.item is not None:
                    values.setdefault(id(v.item), []).append((i, v))
    accents(arr, p, values)
    slurs(arr, p, values)


def words(text, staff=1, where='above', style='italic', weight='normal'):
    return f'<direction placement="{where}"><direction-type><words font-style="{style}" font-weight="{weight}">{escape(text)}</words></direction-type><staff>{staff}</staff></direction>'


def sections(arr, p):
    """The song's own sections by name, boxed, with a double bar before each."""
    last = None
    for r in arr['rows']:
        name = str(r.get('section') or '').replace('_', ' ').strip()
        if name and name != last:
            shown = name[:1].upper() + name[1:] if name == name.lower() else name
            p['directions'].append(
                (
                    r['first'] - 1,
                    F(0),
                    4,
                    '<direction placement="above"><direction-type><rehearsal enclosure="square">'
                    f'{escape(shown[:40])}</rehearsal></direction-type><staff>1</staff></direction>',
                )
            )
            if r['first'] > 1:
                p['doubles'].add(r['first'] - 1)
        last = name


def _metronome(bar, quarters):
    """A tempo in quarters a minute as the bar's own beat."""
    unit, per = ('quarter', False), quarters
    if bar.compound and all(n == F(3, 2) for _, n in bar.pulses):
        unit, per = ('quarter', True), quarters / 1.5
    elif bar.compound and all(n == F(3, 4) for _, n in bar.pulses):
        unit, per = ('eighth', True), quarters / 0.75
    elif bar.den == 2:
        unit, per = ('half', False), quarters / 2
    return (
        f'<direction placement="above"><direction-type><metronome><beat-unit>{unit[0]}</beat-unit>{"<beat-unit-dot/>" if unit[1] else ""}<per-minute>{per:.0f}</per-minute>'
        f'</metronome></direction-type><staff>1</staff><sound tempo="{quarters:.1f}"/></direction>'
    )


def _changes(steps, end, stated=lambda beat: False):
    """A phrase's steps of the tempo in the pieces that the song's own changes cut them in (60 to 120 in its second bar was
    one mark, 119): a step of JUMP or more that stays for HOLDS beats, and wherever the song states a change of its own
    (`stated`), however short its bar (a bar of 3/8 at half the speed)."""
    pieces = [[steps[0]]]
    for k in range(1, len(steps)):
        (t, v), before = steps[k], steps[k - 1][1]
        soon = [x for at, x in steps[k:] if at < t + HOLDS]
        # (108 after 120 is a tenth: 0.0999... in floating point)
        held = abs(v / before - 1) >= JUMP - 1e-9 and end - t >= HOLDS and all(abs(x / v - 1) <= TEMPO for x in soon)
        if held or abs(v / before - 1) >= TEMPO and stated(t):
            pieces.append([])
        pieces[-1].append((t, v))
    return pieces


def tempo(arr, p, tempi=()):
    """The tempo at the beginning, where a phrase's own is another by TEMPO or more, where the song changes it inside
    one, and where a phrase is played at a tempo the song states and keeps all through it, however near the last mark
    (92 after 88, for sixteen bars); `rit.` where a phrase slows at its end by RIT or more, `a tempo` after it. A mark
    gives the number the song states where the phrase is played at it (a phrase that breathes lay at 59 and 122, and the
    song said 60 and 120)."""
    bars, marks = p['bars'], p['directions']
    steps = sorted((float(b), float(v)) for b, v in arr.get('tempo', []))
    if not steps:
        return
    last, slowed, written = None, False, None

    def stated(beat, own):
        said = next((v for t, v in reversed(tempi) if t <= beat + 1e-6), None)
        return said if said and abs(own / said - 1) <= NEAR else own

    def keeps(beat):
        """(the song's tempo before, its tempo here) where it states one here that it keeps for HOLDS beats, or to the end
        of the bar it begins in (a bar of 3/8 is shorter), its equal neighbours one; else None."""
        at = next((k for k, (t, _) in enumerate(tempi) if k and abs(t - beat) < 0.02), None)
        if at is None:
            return None
        if tempi[at][1] is None:  # a bar of the version's own: no tempo of the song's, and none it changes
            return (None, None) if at + 1 == len(tempi) or tempi[at + 1][0] - beat >= HOLDS else None
        bar = bars[bar_index(bars, exact(beat))]
        until = next((t for t, v in tempi[at + 1 :] if v != tempi[at][1]), float('inf'))
        if until - beat < min(HOLDS, float(bar.start + bar.length) - beat) - 1e-6:
            return None
        return next((v for _, v in reversed(tempi[:at]) if v != tempi[at][1]), tempi[at][1]), tempi[at][1]

    def own_change(beat):
        """Whether the song itself has its tempo here and stays there: marked however short the phrase is."""
        return keeps(beat) is not None

    def kept_through(a, b, own):
        """Whether the song states one tempo from a to b and the phrase is played at it."""
        now = next((v for t, v in reversed(tempi) if t <= a + 1e-6), None)
        return (
            now is not None
            and all(v == now for t, v in tempi if a + 1e-6 < t < b - 1e-6)
            and abs(own / now - 1) <= NEAR
        )

    said = []  # the song's own changes of tempo: [(beat, the step)], equal neighbours one
    for (t, v), (_, before) in zip(tempi[1:], tempi):
        if v is not None and before is not None and v != before:
            said.append((t, v / before - 1))

    def its_change(beat):
        """Whether the song itself changes its tempo here, by TEMPO or more, and stays there: by JUMP or more, or by a
        step no change of its own on either side takes further within two bars (a slowing written out bar by bar, whose
        steps the rit. tells, is no change of tempo each bar)."""
        got = keeps(beat)
        if got is None or None in got or abs(got[1] / got[0] - 1) < TEMPO:
            return False
        step = got[1] / got[0] - 1
        if abs(step) >= JUMP - 1e-9:
            return True
        reach = 2 * float(bars[bar_index(bars, exact(beat))].length)
        return not any(0 < abs(t - beat) <= reach + 1e-6 and s * step > 0 for t, s in said)

    def over(a, b):
        """The steps of the tempo from a to b: [(beat, tempo)], the one it begins with included."""
        before = [s for s in steps if s[0] <= a + 1e-9]
        return ([(a, before[-1][1])] if before else []) + [s for s in steps if a + 1e-9 < s[0] < b - 1e-9]

    for r in arr['rows']:
        a, b = r['start'], r['end']
        here = over(a, b)
        if not here:
            continue
        pieces = _changes(here, b, its_change)
        for k, steps_ in enumerate(pieces):
            until = pieces[k + 1][0][0] if k + 1 < len(pieces) else b
            held = [(v, (steps_[j + 1][0] if j + 1 < len(steps_) else until) - t) for j, (t, v) in enumerate(steps_)]
            own = statistics.median([v for v, n in held for _ in range(max(1, round(n * 2)))])
            i = r['first'] - 1 if k == 0 else bar_index(bars, exact(steps_[0][0]))
            at = F(0) if k == 0 else exact(steps_[0][0]) - bars[i].start
            long = b - a >= 1.9 * float(bars[i].length) or len(pieces) > 1 or own_change(steps_[0][0])
            say = stated(steps_[0][0], own)
            if (
                last is None
                or abs(own - last) >= TEMPO * last
                and long
                or round(say) != round(written)
                and kept_through(steps_[0][0], until, own)
            ):
                marks.append((i, at, 2, _metronome(bars[i], say)))
                last, slowed, written = own, False, say
            elif slowed:
                marks.append((i, at, 2, words('a tempo')))
                slowed = False
        here = pieces[-1]
        end = here[-1][1]
        if end <= (1 - RIT) * own and len(here) > 2:
            k = len(here) - 1  # back to where the last slowing began
            while (
                k
                and here[k - 1][1] >= here[k][1]
                and here[k - 1][1] < own * 0.995
                and here[k - 1][0] >= b - 2.1 * float(bars[r['last'] - 1].length)
            ):
                k -= 1
            at = exact(here[k][0])
            j = bar_index(bars, at)
            place = at - bars[j].start
            place = max((s for s, _ in bars[j].pulses if s <= place), default=F(0))
            marks.append((j, place, 2, words('rit.')))
            slowed = True


def band(v):
    return next(k for k, (top, _) in enumerate(BANDS) if v < top)


def loudness(arr, row, a=None, b=None):
    """The mean velocity of a phrase's tune (of all it plays, where the tune rests), between two beats of it."""
    mine = [e for e in arr['events'] if e['row'] == row['n'] and (a is None or a - 1e-6 <= e['on'] < b - 1e-6)]
    tune = [e['vel'] for e in mine if e['kind'] == 'tune' and e.get('vel')]
    every = tune or [e['vel'] for e in mine if e.get('vel')]
    return statistics.mean(every) if every else None


def dynamics(arr, p):
    bars, marks = p['bars'], p['directions']
    now, plans = None, []
    for r in arr['rows']:
        v = loudness(arr, r)
        if v is None:
            continue
        k = band(v)
        if now is not None and k != now:
            low = BANDS[now - 1][0] if now else 0
            if low - LEAVES < v < BANDS[now][0] + LEAVES:  # hardly out of its band: no new mark
                k = now
        if k != now:
            first = min((e['on'] for e in arr['events'] if e['row'] == r['n']), default=r['start'])
            i = bar_index(bars, exact(first))
            place = exact(first) - bars[i].start
            place = max((s for s, _ in bars[i].pulses if s <= place), default=F(0))
            plans.append((i, place, k, r))
            marks.append(
                (
                    i,
                    place,
                    6,
                    f'<direction placement="below"><direction-type><dynamics><{BANDS[k][1]}/></dynamics></direction-type><staff>1</staff></direction>',
                )
            )
            now = k
    for r, nxt in zip(arr['rows'], arr['rows'][1:] + [None]):  # the phrases that climb or fall as they go
        spans = [
            (b, b + float(bars[i].length)) for i in range(r['first'] - 1, r['last']) for b in [float(bars[i].start)]
        ]
        if len(spans) < 2:
            continue
        loud = [x for x in (loudness(arr, r, *s) for s in spans) if x is not None]
        if len(loud) < 2:
            continue
        most = loud[-1] - loud[0]
        meant = {'grow': 1, 'fade': -1}.get((r.get('dyn') or {}).get('shape'), 0)
        if meant:
            if most * meant < GROWS / 2:
                continue
        else:  # every phrase rises a little to its middle: only a climb to somewhere is written
            then = loudness(arr, nxt) if nxt else None
            steady = sum((y > x) == (most > 0) for x, y in zip(loud, loud[1:])) >= 0.6 * (len(loud) - 1)
            if abs(most) < GROWS or not steady or then is None or (band(then) - band(loudness(arr, r))) * most <= 0:
                continue
        a = max(r['first'] - 1, r['last'] - 1 - (2 if len(spans) > 2 else 1))
        if any(i == a and place == 0 for i, place, _, _ in plans):
            marks.append(
                (
                    a,
                    bars[a].pulses[min(1, len(bars[a].pulses) - 1)][0],
                    7,
                    wedge('crescendo' if most > 0 else 'diminuendo'),
                )
            )
        else:
            marks.append((a, F(0), 7, wedge('crescendo' if most > 0 else 'diminuendo')))
        e = r['last'] - 1
        marks.append((e, bars[e].pulses[-1][0] if len(bars[e].pulses) > 1 else bars[e].length, 5, wedge('stop')))


def wedge(kind):
    return f'<direction placement="below"><direction-type><wedge type="{kind}" number="1"/></direction-type><staff>1</staff></direction>'


def held(bars, pedal):
    """Where the page's pedal line holds the pedal down: [[from, to]], each a (bar index, beats into it), every step at
    the nearest sixteenth (a triplet's third where that is clearly nearer). A lift caught again within LIFT is one change,
    at the lift, where that lift ends a line (or none has been drawn yet); a press and a lift that fall on one place are
    none, and join nothing."""
    steps = [(float(b), bool(v)) for b, v in pedal]
    end = bars[-1].start + bars[-1].length

    def place(t):
        t = min(max(exact(t), F(0)), end)
        i = bar_index(bars, t)
        x = t - bars[i].start
        a, n = bars[i].pulse_at(x)
        parts = 6 if n in THREES else 4
        x = a + n * F(round(float((x - a) / n) * parts), parts)
        return (i + 1, F(0)) if x >= bars[i].length and i + 1 < len(bars) else (i, min(x, bars[i].length))

    out, since = [], None  # the pedal down from one place to another
    for k, (t, on) in enumerate(steps):
        if on and since is None:
            before = steps[k - 1][0] if k and not steps[k - 1][1] else None
            again = before is not None and t - before <= float(LIFT) + 0.05 and (not out or out[-1][1] == place(before))
            since = place(before) if again else place(t)  # caught again at once: one change, where it lifts
        elif not on and since is not None:
            at = place(t)
            if at > since:
                out.append([since, at])
            since = None
    if since is not None and since < (len(bars) - 1, bars[-1].length):
        out.append([since, (len(bars) - 1, bars[-1].length)])
    return out


def pedal(arr, p):
    """The pedal as a line with a notch at each change (`held`), ended where it stays up."""
    bars, marks = p['bars'], p['directions']
    held_ = held(bars, arr.get('pedal', []))
    first = True
    for k, (a, b) in enumerate(held_):
        joined = k and held_[k - 1][1] == a
        kind = 'change' if joined else 'start'
        sign = 'yes' if first else 'no'
        first = False
        marks.append(
            (
                *a,
                8,
                f'<direction placement="below"><direction-type><pedal type="{kind}" line="yes" sign="{sign}"/></direction-type><staff>2</staff></direction>',
            )
        )
        if k + 1 == len(held_) or held_[k + 1][0] != b:
            marks.append(
                (
                    *b,
                    8,
                    '<direction placement="below"><direction-type><pedal type="stop" line="yes" sign="no"/></direction-type><staff>2</staff></direction>',
                )
            )


def accents(arr, p, values):
    """The band's hits, and the strokes the version plays as accents."""
    for own in values.values():
        i, v = own[0]
        events = [arr['events'][e] for n in v.notes for e in n[3]]
        if any(e.get('kind') == 'hit' or e.get('card') in ('hit', 'accent') for e in events):
            v.marks.append('accent')


def slurs(arr, p, values):
    """The tune from one breath to the next, four bars at most, and every run: as `slurs` on the values."""
    bars, bows = p['bars'], []  # the values of each one's strokes, in order
    for hand in 'RL':
        items = {}
        for own in values.values():
            it = own[0][1].item
            if any(arr['events'][e]['hand'] == hand for n in it.notes for e in n[3]):
                items[id(it)] = (it, own)
        line = sorted(items.values(), key=lambda x: x[0].on)
        tune = [
            (it, own, next(n for n in reversed(it.notes) if n[2] == 'tune'))
            for it, own in line
            if any(n[2] == 'tune' for n in it.notes)
        ]
        phrase = []

        def close():
            mine = phrase[:]
            phrase.clear()
            # too long for one bow: parted at its longest note
            while len(mine) > 3 and mine[-1][0].on - mine[0][0].on > 4 * bars[0].length:
                cut = max(
                    range(2, len(mine) - 1),
                    key=lambda k: (float(mine[k][0].end - mine[k][0].on), -abs(k - len(mine) / 2)),
                )
                bow(mine[: cut + 1])
                mine = mine[cut + 1 :]
            bow(mine)

        def bow(mine):
            if (
                len(mine) < 3
                or len({n[0] for _, _, n in mine}) < 2
                or sum(len(it.notes) > 2 for it, _, _ in mine) * 2 > len(mine)
            ):
                return  # chords are not bound by the fingers
            bows.append([own[0][1] for _, own, _ in mine[:-1]] + [mine[-1][1][-1][1]])

        for k, (it, own, n) in enumerate(tune):
            if phrase:
                before, _, m = phrase[-1]
                gap = float(it.on - before.on)
                if it.on - before.end >= F(1, 2) or m[1] < 0.72 * gap and gap >= 0.5 or before.end - before.on >= 2:
                    close()
            phrase.append((it, own, n))
        close()
        run = []
        for it, own in line + [(None, None)]:
            if (
                it is not None
                and all(n[2] == 'run' for n in it.notes)
                and len(it.notes) <= 2
                and (not run or it.on - run[-1][0].on <= F(1, 2))
            ):
                run.append((it, own))
                continue
            if len(run) >= 4:
                if it is not None and it.on - run[-1][0].on <= F(1, 2):  # into the note it leads to
                    run.append((it, own))
                bows.append([own[0][1] for _, own in run])
            run = [(it, own)] if it is not None and all(n[2] == 'run' for n in it.notes) and len(it.notes) <= 2 else []
    numbered(p, bows)


def numbered(p, bows):
    """Put the slurs on their values, each with the smallest number that no other holds meanwhile. The file gives a bar's
    voices one after another, so a slur that begins where another ends may stand before that end in it: a number is free
    for the next only once its slur has ended both in the file and in time."""
    place, when = {}, {}
    for k, (i, staff) in enumerate(sorted(p['staves'])):
        for j, (_, vs) in enumerate(p['staves'][i, staff]):
            for m, v in enumerate(vs):
                place[id(v)], when[id(v)] = (k, j, m), p['bars'][i].start + v.at
    ends = []
    for bow in bows:
        # a run in the second voice that leads into the first one's note ends on its own last
        last = next((v for v in reversed(bow[1:]) if place[id(v)] > place[id(bow[0])]), None)
        if last is not None:
            ends.append((bow[0], last))
    held = []  # (number, from, to) in the file, and in time
    for a, b in sorted(ends, key=lambda e: (place[id(e[0])], place[id(e[1])])):
        file_, time = (place[id(a)], place[id(b)]), (when[id(a)], when[id(b)])
        taken = {n for n, f, t in held if f[0] <= file_[1] and file_[0] <= f[1] or t[0] <= time[1] and time[0] <= t[1]}
        number = next(n for n in range(1, len(held) + 2) if n not in taken)
        held.append((number, file_, time))
        a.slurs.append(('start', number))
        b.slurs.append(('stop', number))


def faults(p):
    """Marks that begin and do not end, or end and did not begin."""
    bad = []
    order = sorted(p.get('directions', []), key=lambda d: (d[0], d[1], d[2]))
    open_ = {'wedge': False, 'pedal': False}
    for i, at, _, text in order:
        for what in open_:
            m = re.search(rf'<{what} type="([a-z]+)"', text)
            if m:
                kind = m.group(1)
                if kind in ('stop', 'change') and not open_[what] or kind not in ('stop', 'change') and open_[what]:
                    bad.append(f'bar {i + 1}: a {what} {kind} out of turn')
                open_[what] = kind != 'stop'
    bad += [f'a {what} that does not end' for what, on in open_.items() if on]
    for hand in (1, 2):
        going = {}
        for i in range(len(p['bars'])):
            vs = sorted((v for _, made in p['staves'][i, hand] for v in made), key=lambda v: v.at)
            for v in vs:
                for kind, n in sorted(v.slurs, key=lambda s: s[0] == 'start'):
                    if (kind == 'start') == going.get(n, False):
                        bad.append(f'bar {i + 1}: a slur {kind} out of turn')
                    going[n] = kind == 'start'
        bad += [f'slur {n} does not end' for n, on in going.items() if on]
    return bad
