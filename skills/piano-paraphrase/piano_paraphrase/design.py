"""A plan with one idea of its own for every song.

Four questions have an answer in every song: what comes back in it (its idea), what its left hand does, how its strength
runs through the whole, and what happens before its strongest arrival. The song gives each answer, a tick takes its
place (`--idea`, `--left`, `--shape`, `--arrival`), and a seed goes through the sets of answers the song can give. The
answers become the plan's rows. A row says all it needs to be played, so what a check finds wrong is mended in the row
itself, and no other row is chosen anew for it."""

import collections
import copy
import random
import statistics

from . import growing, idea, left, profile, rules
from .chords import TONICS
from .perform import division
from .plan import fills_of, located, occurrences, refused_in
from .song import EPS

SCHEMA = 'piano-paraphrase/design-1'
ANSWERS = {
    'idea': idea.KINDS,
    'left': ('grow', 'sections', 'bass'),
    'shape': ('rise', 'full', 'two', 'thin'),
    'arrival': ('stop', 'push', 'hush'),
}
ROUNDS = 14  # versions tried at most
STRONG = 0.78  # as strong as a phrase is that the song arrives at
QUIET = 0.36  # under this a phrase is quiet, its tune alone
FULL = 0.62  # from here on the tune is doubled
BUSY = 1.6  # notes a beat from which a tune runs: nothing goes under it but its octave
# Where the right hand moves on between the tune's notes: under this strength in eighths, from it on in sixteenths. Of the
# phrases of twenty virtuoso scores, each score alike, 19 in 100 have the tune's own strokes alone, 21 go in eighths and
# 61 quicker, half of those in single keys and half in octaves or chords. The phrases of the library's 36 songs divide so
# at 0.36 (QUIET), 0.5 and between FULL and STRONG.
QUICK = 0.5
# How much of its quickest a hand is asked to keep up through a phrase, ours: nine strokes a second for the hands of 5,
# whose quickest are fourteen. Chopin's own mark for his étude op. 25 no. 1, whose tune lies on a running broken chord in
# the same hand, makes 10.4, and one in seven of 127 recorded performances is as fast (Rector, Empirical Musicology Review
# 15, 2021).
LONG = 9 / 14
WAYS = {  # how a bar can divide, in eighths, where its meter leaves it open
    (4, 4): ((3, 3, 2), (2, 3, 3), (3, 2, 3), (4, 4)),
    (2, 2): ((3, 3, 2), (2, 3, 3), (3, 2, 3), (4, 4)),
    (3, 4): ((6,), (4, 2), (2, 4), (3, 3)),
}
STANDS = ('hold', 'single')  # what every meter has: a held chord, the tune alone
NEW = {  # bars that are not the song's: name, strength, what they do in the form, loudness from and to, time
    'idea_opening': ('opening', 0.12, 'intro', 60, 65, {'rit': 0.1}),
    'idea_passage': ('passage', 0.5, 'build', 62, 80, {'accel': 0.05}),
    'idea_ending': ('ending', 0.12, 'close', 66, 57, {'rit': 0.3}),
}


def asked(options):
    """(Whether the plan is made this way, the answers ticked), from the command line's options; ValueError for a value
    there is not, or a tick beside `--design=off`."""
    on = options.get('design', 'on')
    if on not in ('on', 'off'):
        raise ValueError(f'--design is on or off (not {on!r})')
    ticked = {k: options[k] for k in ANSWERS if k in options}
    for k, v in ticked.items():
        if v not in ANSWERS[k]:
            raise ValueError(f'--{k} is {", ".join(ANSWERS[k][:-1])} or {ANSWERS[k][-1]} (not {v!r})')
    if ticked and on == 'off':
        raise ValueError(
            f'--{next(iter(ticked))} is an answer of the design, which --design=off leaves out: give one of the two'
        )
    return on == 'on', ticked


def problems(x, song=None):
    """What is wrong with a plan's `design`, as sentences. A build plays its idea; the other three answers say what the rows
    were made from."""
    if not isinstance(x, dict) or x.get('schema') != SCHEMA:
        return [f'design is an object with "schema": "{SCHEMA}"']
    bad = [f'design has no field {k!r}' for k in sorted(set(x) - {'schema', 'comment', *ANSWERS})]
    for k in [k for k in ANSWERS if k in x and k != 'idea']:
        if not isinstance(x[k], dict) or x[k].get('kind') not in ANSWERS[k]:
            bad.append(f'design.{k} is an object whose kind is one of {", ".join(ANSWERS[k])} (not {x[k]!r})')
    return bad + ([f'design.idea: {y}' for y in idea.problems(x['idea'], song)] if 'idea' in x else [])


# ---- what the song answers
def line(song, p):
    """The song's bass in a phrase, on its eighths, one note a place."""
    here = sorted({(round(2 * (n.on - p.a)) / 2, n.pitch) for n in song.bass if p.a - 0.01 <= n.on < p.b - 0.2})
    return [x for i, x in enumerate(here) if not i or x[0] > here[i - 1][0] + EPS]


def carried(song, ps):
    """The left hand the song's own bass asks for in these phrases, how many times a bar it strikes where it plays, and how
    much of it moves to another note. A line of its own is played itself (`own_bass`); one that strikes every quarter or
    oftener goes on in chords (`grouped`); over a sparser one, or none, the chords open (`grow`)."""
    strokes = steps = bars = beats = 0
    for p in ps:
        mine = line(song, p)
        for b in song.bars[p.first - 1 : p.last]:
            here = [k for t, k in mine if b.start - EPS <= t + p.a < b.end - EPS]
            if here:
                bars, beats, strokes = bars + 1, beats + b.length, strokes + len(here)
                steps += sum(x % 12 != y % 12 for x, y in zip(here, here[1:]))
    if not bars:
        return 'grow', 0, 0
    n, share = strokes / bars, steps / strokes
    return 'own_bass' if n >= 2 and share >= 0.5 else 'grouped' if strokes >= beats else 'grow', n, share


def by_section(song, ps):
    """The left hands where every kind of section has its own, as its bass asks for: (a figure for each phrase, how many
    kinds the tune is in, whether they differ). Where they do not, the strongest has the other of the two figures that
    need no bass. A tune all in sections of one name is told apart by its themes."""
    kinds = [rules.unnumbered(p.section) for p in ps]
    if len({k for p, k in zip(ps, kinds) if p.theme is not None}) < 2:
        kinds = [p.theme for p in ps]
    of = {k: carried(song, [p for p, x in zip(ps, kinds) if x == k])[0] for k in set(kinds)}
    sung = {k for p, k in zip(ps, kinds) if p.theme is not None}
    apart = len({of[k] for k in sung}) > 1
    if not apart and len(sung) > 1:
        top = max((i for i, p in enumerate(ps) if p.theme is not None), key=lambda i: ps[i].energy)
        of[kinds[top]] = 'grouped' if of[kinds[top]] == 'grow' else 'grow'
    return [of[k] for k in kinds], len(sung), apart


def lefts(song, ps):
    """The left hands a song can have, its own first: {name: why}."""
    fig, n, share = carried(song, ps)
    _, kinds, apart = by_section(song, ps)
    can = {'grow': 'one figure that grows with it' + (', in the pulse of its bass' if fig == 'grouped' else '')}
    if kinds > 1:
        can['sections'] = 'its sections differ in what the bass does' if apart else 'the strongest section has its own'
    if n:
        can['bass'] = f'its bass strikes {n:.1f} times a bar, {share:.0%} of it moving'
    own = 'bass' if fig == 'own_bass' else 'sections' if apart else 'grow'
    return {k: can[k] for k in (own, *ANSWERS['left']) if k in can}


def shapes(ps):
    """The ways a song's strength can run, its own first: {name: why}."""
    es = [p.energy for p in ps]
    top = max(es)
    high = [i for i, e in enumerate(es) if e >= 0.75 * top]
    dip = min(es[high[0] : high[-1] + 1]) / top
    can = {
        'rise': 'its strength grows to the end',
        'full': f'it begins at {es[0] / top:.0%} of its strongest',
        'two': f'between its first and its last strong phrase it falls to {dip:.0%}',
        'thin': f'it ends at {es[-1] / top:.0%} of its strongest',
    }
    if sum(bool(p.notes) for p in ps) < 4:
        del can['two']
    if 'two' in can and dip <= 0.45:
        own = 'two'
    elif es[0] >= 0.6 * top:
        own = 'full'
    elif es[-1] < 0.5 * top and high[-1] < 0.6 * len(es):
        own = 'thin'
    else:
        own = 'rise'
    return {k: can[k] for k in (own, *ANSWERS['shape']) if k in can}


def laid(ps, shape):
    """Every phrase's strength, of the strongest one's, with the shape laid over it."""
    n, top = len(ps), max(p.energy for p in ps)
    es = [p.energy / top for p in ps]
    for i in range(n):
        x = i / max(1, n - 1)
        if shape == 'rise':
            es[i] *= 0.82 + 0.18 * x
        elif shape == 'thin':
            es[i] *= 1 - 0.7 * max(0.0, x - 0.55) / 0.45
    if shape == 'full':
        first = next(p for p in ps if p.notes).section
        es = [max(e, 0.86) if p.section is first else e for p, e in zip(ps, es)]
    elif shape == 'two':
        early = [i for i in range(1, n - 1) if i < 0.7 * n]
        tops = [i for i in early if es[i] >= es[i - 1] and es[i] > es[i + 1]]
        k = max(tops or early or [0], key=lambda i: es[i])
        es[k] = max(es[k], 0.9)
        if k + 1 < n:
            es[k + 1] = min(es[k + 1], 0.22)
    return [min(1.0, e) for e in es]


def arrives(es):
    """Which phrase the song arrives at: the largest rise into a strong one in its second half, else its last."""
    n = len(es)
    rises = [(es[i] - es[i - 1], i) for i in range(max(1, n // 2), n) if es[i] >= STRONG]
    return max(rises)[1] if rises else n - 1


def arrivals(ps, es):
    """The ways into the phrase a song arrives at, the tune's own first: {name: why}; none where nothing comes before."""
    k = arrives(es)
    if not k:
        return {}
    p, there = ps[k - 1], 'the strongest arrival' if es[k] >= STRONG else 'the last phrase'
    late = [n for n in p.notes if n.on >= p.b - 2 - EPS]
    if not late or not any(n.on < p.b - 1.5 and n.end > p.b - 3.5 for n in p.notes):
        own, why = 'stop', f'its tune rests before {there}'
    else:
        before = [n for n in p.notes if n.on < p.b - 2 - EPS][-1:] + late
        if before[-1].pitch > before[0].pitch:
            own, why = 'push', f'its tune climbs into {there}'
        else:
            own, why = 'hush', f'its tune goes on into {there} without climbing'
    return {x: why for x in (own, *ANSWERS['arrival'])}


def refusal(k, v, can, ps):
    """Why a song cannot give a ticked answer, and what it can."""
    why = {
        ('idea', 'returning'): 'no phrase of this song comes back with three pitches in its first notes',
        ('idea', 'rhythm'): 'no bar of its tune has three strokes',
        ('left', 'bass'): 'the song has no bass line',
        ('left', 'sections'): 'it is one section with one theme',
        ('shape', 'two'): f'it takes four phrases with a tune, and this song has {sum(bool(p.notes) for p in ps)}',
    }.get((k, v), 'nothing comes before the only phrase of this song' if k == 'arrival' else 'this song has none')
    return f'--{k}={v}: {why}' + (f'; it can have {", ".join(can)}' if can else '')


class Earlier:
    """What an earlier plan brings to a new one of the same song: the answers it was made from, its rows' strengths, and its
    locked rows, by the phrase each is or is a part of. With a seed given now only what an agent ticked is kept."""

    def __init__(self, song, ps, base, seeded=False, anew=False):
        self.rows = [r for r in (base or {}).get('rows') or [] if isinstance(r, dict)]
        design = (base or {}).get('design')
        bad = [] if design is None else problems(design, None if anew else song)
        if bad:
            raise ValueError(f"the earlier plan's design has mistakes: {'; '.join(bad)}")
        self.designed, self.anew = design is not None, anew
        self.answers = {
            k: x
            for k, x in (design or {}).items()
            if k in ANSWERS and (not seeded or x.get('by') not in ('song', 'seed', 'plan'))
        }
        seed = (base or {}).get('seed')
        self.seed = seed if self.designed and isinstance(seed, int) else 1
        self.strengths = rules.strengths(ps, base)
        self.locks = collections.defaultdict(list)
        mine = occurrences([{'from': p.first, 'to': p.last} for p in ps])
        at = {(str(o['span']), o['pass']): i for i, o in enumerate(mine)}
        for r, o in zip(self.rows, rules.came(self.rows)):
            i = at.get((str(o['span']), o['pass'])) if o['purpose'] in ('statement', 'repeat') else None
            if r.get('lock') and i is not None:
                self.locks[i].append(r)

    def held(self, i):
        """The strength a phrase keeps, as its row is locked; None where none is."""
        e = next((r.get('energy') for r in self.locks.get(i, []) if r['from'] == r.get('of', [r['from']])[0]), None)
        return float(e) if isinstance(e, (int, float)) else None

    def keep(self, ps):
        """The locked rows' strengths in their phrases, whatever a shape or a wish made of them."""
        for i in self.locks:
            if self.held(i) is not None:
                ps[i].energy = self.held(i)


def answers(song, ps, ticked, seed, earlier=None):
    """(The four answers as the plan holds them, each with who gave it and why; every phrase's strength under the shape).
    Seed 1 gives the song's own; seed n the n-th set of those it can give, the left hand changing fastest, then the
    shape, the idea, the arrival. An earlier plan's answers stand where none is ticked now and the song can still give
    them; its shape is not laid a second time, its idea is read again only where the tune is another part's now."""
    turn, out, given = seed - 1, {}, earlier.answers if earlier else {}

    def pick(k, can):
        nonlocal turn
        if k in ticked:
            if ticked[k] not in can:
                raise ValueError(refusal(k, ticked[k], can, ps))
            return ticked[k], 'you', 'ticked'
        if k in given and given[k]['kind'] in can:
            kind, by = given[k]['kind'], given[k].get('by', 'you')
            if by != 'song':
                return kind, by, given[k].get('why') or ''
            return (kind, by, None) if next(iter(can)) == kind else (kind, 'plan', '')
        names = list(can)
        turn, n = divmod(turn, len(names))
        return names[n], 'seed' if n else 'song', f'set {seed} of those it can have' if n else None

    can = lefts(song, ps)
    kind, by, why = pick('left', can)
    out['left'] = {'kind': kind, 'by': by, 'why': can[kind] if why is None else why}
    can = shapes(ps)
    kind, by, why = pick('shape', can)
    out['shape'] = {'kind': kind, 'by': by, 'why': can[kind] if why is None else why}
    if 'idea' in given and 'idea' not in ticked and not earlier.anew:
        out['idea'] = {'by': 'you', **idea.whole(song, given['idea'])}
    else:
        can = idea.of_song(song, ps)
        kind, by, why = pick('idea', can)
        own = can[kind]
        why = 'ticked' if by == 'you' else why
        out['idea'] = {**own, 'by': by, 'why': f'{why}: {own["why"]}' if why else own['why']}
    es = laid(ps, out['shape']['kind'])
    if 'shape' in given and 'shape' not in ticked and out['shape']['kind'] == given['shape']['kind']:
        was = earlier.strengths  # (a plan holds two decimals: what nobody changed stays as the shape has it)
        es = [was[i] if i in was and was[i] != round(e, 2) else e for i, e in enumerate(es)]
    can = arrivals(ps, es)
    if can or 'arrival' in ticked:
        kind, by, why = pick('arrival', can)
        out['arrival'] = {'kind': kind, 'by': by, 'why': can[kind] if why is None else why}
    return {'schema': SCHEMA, **{k: out[k] for k in ANSWERS if k in out}}, es


def divisions(song, ps, got):
    """{meter: how its bars divide, in eighths}: where the tune's long notes begin the groups, or by the idea's own
    strokes where the idea is a rhythm of that meter."""
    weight, bars = collections.defaultdict(collections.Counter), {}
    for n in song.tune:
        b = song.bar_at(n.on + 0.01)
        weight[b.num, b.den][round(2 * (n.on - b.start))] += min(n.dur, 2.0)
    for b in song.bars:
        bars.setdefault((b.num, b.den), b)
    out = {}
    for m, b in bars.items():
        ways = WAYS.get(m) or (tuple(growing.own(b)),)
        w = weight[m]
        out[m] = max(ways, key=lambda g, w=w: sum(w[sum(g[:k])] for k in range(len(g))) / len(g))
    if got['kind'] == idea.RHYTHM:
        for m, b in bars.items():
            own = idea.strokes(got, [b])
            if own:
                out[m] = tuple(own)
    return out


def scales(song, ps):
    """{key: the steps the song's tune and chords sound anywhere in it, as names from its first step up}: a tune that
    never touches its seventh step leaves open which key it is in, so nothing is played there that the song does not
    have."""
    known = collections.defaultdict(set)
    for p in ps:
        known[p.key] |= {n.pitch % 12 for n in p.notes}
        for c in song.chords:
            if c.start < p.b - 0.01 and c.end > p.a + 0.01:
                known[p.key] |= set(c.all)
    return {
        key: ' '.join(rules.spell(q, key) for q in sorted(got, key=lambda q, t=TONICS[key]: (q - t) % 12))
        for key, got in known.items()
    }


def keyed(song, plan, ks):
    """The plan with the key, and the steps, that some of its rows (from 0) name read from the song again: another part has
    its tune now, or their bars were changed by hand. Bars that are not the song's go with the phrase before them, an
    opening with the song's last."""
    steps, rows, last = scales(song, rules.phrases(song, True)), list(plan['rows']), song.sections[-1].key
    key = last
    for k, r in enumerate(rows):
        if not isinstance(r, dict):
            continue
        if 'insert' not in r and rules._within(song, r):
            key = song.section_at(song.bars[r['from'] - 1].start).key
        if k in ks and 'key' in r:
            now = last if r.get('piece') == 'idea_opening' and 'insert' in r else key
            rows[k] = {**r, 'key': now, **({'scale': steps[now]} if 'scale' in r and now in steps else {})}
    return {**plan, 'rows': rows}


def replaced(song, plan):
    """An earlier plan as its writer left it: where a row's bars were changed by hand, its occurrence is found again and its
    key and steps are read there."""
    new = located(plan)
    moved = [
        k
        for k, (r, q) in enumerate(zip(plan['rows'], new['rows']))
        if isinstance(r, dict) and 'insert' not in r and 'occurrence' in r and r['occurrence'] != q.get('occurrence')
    ]
    return keyed(song, new, moved) if moved else new


# ---- places and chords as a plan writes them
def named(song, row, at):
    """The place a room's idea begins at, as [bar, beat] of the song."""
    return idea.place(song, at.on - row.start + song.bars[row.src - 1].start)


def symbol(c, key):
    """A chord's symbol as it sounds: one written for a part that transposes is spelled again."""
    if not c.transposed:
        return c.symbol.strip()
    return rules.spell(c.root, key) + c.quality + (f'/{rules.spell(c.bass, key)}' if c.bass != c.root else '')


def symbols(song, bars):
    """The chords of some bars of the song as an inserted row names them: "Am G@3 | F", one bar after another."""
    out = []
    for b in bars:
        key = song.section_at(b.start).key
        mine = [(c.start - b.start, c) for c in song.chords if c.start < b.end - EPS and c.end > b.start + EPS]
        out.append(' '.join(symbol(c, key) + (f'@{t + 1:g}' if t > EPS else '') for t, c in mine))
    return ' | '.join(out)


# ---- what the report says of them
ADDED = {'idea_opening': 'an opening', 'idea_passage': 'a passage', 'idea_ending': 'an ending'}
WHOSE = {'song': "the song's own", 'you': 'as asked', 'seed': "the seed's"}


def said(arr):
    """What the report says of a design: its answers, the bars its idea is heard in, the bars that are not the song's, and
    what the version plays of the song's band and what it leaves out."""
    from .parts import supplied

    out, rows = {k: dict(v) for k, v in arr['design'].items() if k in ANSWERS}, arr['rows']
    bars = {x['bar'] for x in arr.get('fills', []) if x['played'] == 'idea' and 'bar' in x}
    if 'idea' in out:
        out['idea']['bars'] = [[n, n] for n in sorted(bars)]
        out['idea']['bars'] = sorted(
            out['idea']['bars'] + [[x['first'], x['last']] for x in rows if x.get('piece') in ADDED]
        )
    if 'arrival' in out and out['arrival'].get('row', 0) <= len(rows):
        k = out['arrival'].get('row', 1) - 1
        out['arrival']['bar'] = rows[k]['first']
        got = next((t for t in arr['techniques'] if t['kind'] == 'join' and t['row'] == k - 1), None)
        if k and (got is None or got['played'] != out['arrival']['kind']):  # what became of it
            out['arrival']['instead'] = instead(got, k, out['arrival']['kind'])
    for name, new in (('added', True), ('without a tune', False)):
        mine = [x for x in rows if x.get('piece') in ADDED and bool(x.get('insert')) == new]
        out[name] = [{'piece': x['piece'], 'bars': [x['first'], x['last']]} for x in mine]
    sections = (arr.get('parts_sections') or {}).get('sections', [])
    have = set().union(*(supplied(x) for x in sections)) & set((arr.get('settings') or {}).get('parts', []))
    if have:
        cards = {e.get('card') for e in arr['events']}
        played = {'double'} & have if cards & {'double', 'second', 'accent'} else set()
        if 'bass' in cards:
            played |= {'bass'} | {'drums'} & have
        if 'counter' in cards:
            played |= {'counter'}
        out['band'] = {'played': sorted(played), 'left out': sorted(have - played)}
    return out


def instead(got, k, kind):
    """Why the way into the arrival is not heard, from what the join of row `k` became."""
    from .cards import REGISTRY

    asked, played = (got['asked'], got['played']) if got else ('none', 'none')
    if asked != kind:
        return f'row {k} goes into it by the {asked}' if asked != 'none' else f'row {k} goes into it with no join'
    why = REGISTRY['reasons'].get(got.get('why'), '')
    return why + (f'{"; " if why else ""}the {played} in its place' if played != 'none' else '')


def lines(x):
    """The report's lines on a design, from what `said` gives."""

    def bars(a, b):
        return f'{a}' if a == b else f'{a}-{b}'

    def whose(y):
        why = str(y.get('why') or '').removeprefix('ticked').removeprefix(': ')
        return f'({WHOSE.get(y.get("by"), "from the plan")}{": " + why if why else ""})'

    out, own = [], x.get('idea')
    if own:
        notes = ' '.join(n[2] for n in own['notes']) if own.get('notes') else None
        beats = (
            f'the rhythm of beats {", ".join(f"{a:g}" for a in own["at"])} in {own["meter"]}' if own.get('at') else None
        )
        heard = ', '.join(bars(*b) for b in own.get('bars', []))
        out.append(
            f'design, the idea: {own["kind"]}, {notes or beats} {whose(own)}; heard in {"bars " + heard if heard else "no bar"}'
        )
    for k, name in (('left', 'the left hand'), ('shape', 'the strength')):
        if k in x:
            out.append(f'design, {name}: {x[k]["kind"]} {whose(x[k])}')
    if 'arrival' in x:
        at = f' into bar {x["arrival"]["bar"]}' if 'bar' in x['arrival'] else ''
        no = f'; not laid: {x["arrival"]["instead"]}' if x['arrival'].get('instead') else ''
        out.append(f'design, the arrival: {x["arrival"]["kind"]}{at} {whose(x["arrival"])}{no}')
    for name, which in (('added', "bars that are not the song's"), ('without a tune', "the song's bars with no tune")):
        if x.get(name):
            out.append(f'design, {which}: ' + ', '.join(f'{ADDED[y["piece"]]} in {bars(*y["bars"])}' for y in x[name]))
    if x.get('band'):
        names = {
            'double': 'what doubles its tune',
            'bass': 'its bass',
            'drums': 'its snare, as the place of the chords',
            'counter': 'a line of its own where the tune rests',
        }
        rest = {
            'double': 'what doubles its tune',
            'bass': 'its bass line',
            'drums': 'the drums',
            'comp': 'chords, held or in a rhythm, and figurations',
            'counter': 'lines of their own',
        }
        played, gone = ([t[k] for k in x['band'][w]] for w, t in (('played', names), ('left out', rest)))
        out.append(
            f"design, the song's band: played {'; '.join(played) or 'nothing'}"
            + (f"; left out: {'; '.join(gone)} (a row's parts.set asks for one)" if gone else '')
        )
    return out


# ---- from the answers to rows
def loud(level, e):
    return 50 + profile.between(level, rules._LOUD, 'arc') * min(1.0, e) ** 0.9


def seconds(p):
    """How long a beat lasts in a phrase."""
    return p.sec / (p.b - p.a)


def moving(p, e, runs, arriving, quick):
    """A phrase's tune with the right hand moving on between its notes: on a broken chord in eighths, then in sixteenths;
    from there on thicker and never slower, the tune in octaves, in chords, and at the arrival in chords shaken under it.
    Where no hand keeps up sixteenths (`quick`) it stays in eighths, and the strong phrases have their chords struck again
    in them. A tune in threes has its broken chord in threes. None where the tune itself goes as quickly. (`runs`: the tune
    leaves no hand for chords.)"""
    beat = seconds(p)
    bars = p.song.bars[p.first - 1 : p.last]
    pulses = [(b.start + o, d) for b in bars for o, d in b.pulses]
    ways = [
        left.cut_in([(n.on - a) / d for n in p.notes if a < n.on < a + d - EPS]) for a, d in pulses if d < 1.5 - EPS
    ]
    threes = ways.count(3) > ways.count(2)
    steps = 3 if threes else 4 if quick and e >= QUICK else 2
    if len(p.notes) / (p.b - p.a) > BUSY / 2 * steps:
        return None
    out = {'set': 'ripple', 'octave': 0, 'rate': round(steps / beat, 1)}
    if e < FULL:
        return out
    out['inner'] = 0 if e < STRONG or runs else 1
    if out['inner'] and not threes and not quick:
        out = {'set': 'drive', 'octave': 0, 'inner': 2}
    elif out['inner'] and not threes and arriving:
        out = {**out, 'set': 'shake', 'inner': 2}
    return out


def tune_of(level, p, e, arriving, song, quick):
    """How a phrase's tune is set: fuller with its strength, never in chords where it runs, and as high as leaves the
    hand under it room; the arrival, and what follows it as strong, an octave higher where there is one. `quick`: whether
    the right hand keeps up sixteenths there."""
    if not p.notes:
        return {'set': 'none'}
    keys = sorted(n.pitch for n in p.notes)
    runs = len(keys) / (p.b - p.a) > BUSY
    t = min(e, profile.between(level, profile.TUNE_FULL, 'floridness'))
    if t < QUIET:
        out = {'set': 'single', 'octave': 0, 'inner': 0}
    elif t < FULL:
        out = {'set': 'single', 'octave': 0, 'inner': 0 if runs else 1}
    elif t < 0.9 or runs:
        out = {'set': 'octaves', 'octave': 0}
    else:
        out = {'set': 'chords', 'octave': 0, 'inner': 2}
    if e >= profile.between(level, profile.MOVES_FROM, 'floridness'):
        out = moving(p, t, runs, arriving, quick) or out
    up, want = 0, 60 if e < QUIET else 66 if e < FULL else 74

    def fits(k, top=108):
        return keys[-1] + 12 * k <= top

    while (
        up < 2
        and fits(up + 1)
        and (keys[len(keys) // 2] + 12 * up < want or e >= QUIET and keys[0] + 12 * up < 62 and fits(up, 84))
    ):
        up += 1
    if arriving and fits(up + 1, 98):
        up += 1
    # a tune note struck a semitone over its chord's bass: as far from it as goes, and without its lower octave
    at = {round(n.on, 3): n.pitch for n in p.notes}
    near = []
    for b in song.bars[p.first - 1 : p.last]:
        for c in song.chords:
            a = max(c.start, b.start)
            if c.start < b.end - 0.01 and c.end > b.start + 0.01 and (at.get(round(a, 3), c.bass) - c.bass) % 12 == 1:
                near.append((at[round(a, 3)], c.bass))
    if near:
        while up < 2 and fits(up + 1, 98) and any(k + 12 * up - (24 + b) < 49 for k, b in near):
            up += 1
        if out['set'] in ('octaves', 'shake', 'drive'):
            out = {'set': 'single', 'octave': 0, 'inner': 0}
        elif out['set'] == 'ripple':
            out.pop('inner', None)
    out['octave'] = up
    if p.part:
        out['part'] = p.part
    return out


def left_of(level, fig, e, bass):
    """(The figure of a phrase's left hand, how full it plays): the song's or its section's, thin where the phrase is quiet.
    Where the bass rests that it would play, the chords open, no fuller than in a quiet place."""
    full = min(e, profile.between(level, profile.HANDS_FULL, 'floridness'))
    return ('grow', min(full, growing.FULLEST[1])) if fig == 'own_bass' and not bass else (fig, full)


def part_of(p, first, last, e=None):
    """A part of a phrase, as strong as the whole; or as strong as `e`, on the way out and no arrival."""
    q, bars = copy.copy(p), p.song.bars
    q.first, q.last, q.a, q.b = first, last, bars[first - 1].start, bars[last - 1].end
    q.sec = p.song.seconds(q.b) - p.song.seconds(q.a)
    q.read([n for n in p.notes if q.a - EPS <= n.on < q.b - EPS])
    q.out = e is not None
    if q.out:
        q.energy, q.high, q.does = e, False, 'close'
    return q


def meant_for(told):
    """({phrase: the figure wished for it}, {phrase: the setting of the tune}): the later wish holds, as
    `rules.apply_wishes` reads them, and one a card refuses is none."""
    out = {}, {}
    for t in told:
        for got, kind, name in zip(out, ('left', 'tune'), ('the left hand', 'the tune')):
            v = t['wish'].get(kind)
            if v and f'{name} {v}' in t['taken']:
                got.update({i - 1: v for i in t['rows'] if i - 1 not in t['over'].get(kind, ())})
    return out


class Drawer:
    """What every row of one plan is drawn from."""

    def __init__(self, song, level, seed, ps, got, told, locks):
        self.song, self.level, self.seed, self.ps, self.got, self.told = song, level, seed, ps, got, told
        self.locks = locks
        self.divide, self.scale = divisions(song, ps, got['idea']), scales(song, ps)
        falls = idea.of_song(song, ps)
        self.falls = idea.falls(
            got['idea'] if 'notes' in got['idea'] else falls.get(idea.RETURNING) or falls[idea.FIRST]
        )
        self.figures, self.settings = meant_for(told)
        one = (
            'own_bass' if got['left']['kind'] == 'bass' else 'grouped' if carried(song, ps)[0] == 'grouped' else 'grow'
        )
        self.hands = by_section(song, ps)[0] if got['left']['kind'] == 'sections' else [one] * len(ps)
        self.weights = None
        self.beat = statistics.median(seconds(p) for p in [p for p in ps if p.energy >= QUICK] or ps)

    def can(self, kind, name, row, before, level=None):
        return refused_in(kind, name, int(level or self.level), row, before, self.song) is None

    def quick(self, p):
        """Whether the right hand keeps up sixteenths in a phrase: one answer for all that go about as fast as the song does
        where it is strong, so that no pace is lost where the music presses on."""
        beat = self.beat if 0.8 < seconds(p) / self.beat < 1.25 else seconds(p)
        return 4 / beat <= LONG * profile.limits(self.level)[0]

    def form(self):
        """What the version is made of, in order, as [(the phrase or a part of it, its number, None)], and for bars that are
        not the song's (the phrase whose chords they stand on, -1, the piece). These come only where the song lacks
        something, and as many as the freedom gives: an ending after a song that stops at its strongest; to a tune on its
        own an opening too, and a passage before each new time through. None in a meter their cards were not tried in."""
        ps, freedom, out = self.ps, 0 if self.level.form == 'own' else self.level.freedom, []
        alone = sum(bool(t['notes']) for t in self.song.project['tracks']) == 1
        home = [p for p in ps if not p.group[0]][-1]  # the end of the song as it stands

        def fits(p, piece):
            return self.can('piece', piece, self.new_row(p, piece, [p]), [], freedom)

        if alone and freedom >= 4 and ps[0].notes and fits(home, 'idea_opening'):
            out.append((home, -1, 'idea_opening'))
        for i, p in enumerate(ps):
            again = i and p.group[0] != ps[i - 1].group[0]
            if alone and freedom >= 5 and again and fits(ps[i - 1], 'idea_passage'):
                out.append((ps[i - 1], -1, 'idea_passage'))
            ends = freedom >= 3 and p is ps[-1] and p.given >= 0.6 and fits(home, 'idea_ending')
            out += [(q, i, None) for q in self.divided(i, ends)]
        return [*out, (home, -1, 'idea_ending')] if ends else out

    def divided(self, i, ends):
        """A phrase as its rows have it: where an earlier plan locks parts of it, those and what is left beside them; else
        whole. One loud to its end where an ending comes after it (`ends`) lets go in its last part: its last two units,
        if nothing locks it and no wish names it."""
        p, mine = self.ps[i], self.locks.get(i, [])
        whole, last = part_of(p, p.first, p.last), len(idea.tail(self.song.bars[p.first - 1 : p.last], 2))
        if mine:
            cuts = {p.first, p.last + 1} | {x for r in mine for x in (r['from'], r['to'] + 1)}
        elif ends and p.energy >= 0.8 and p.bars >= 2 * last and not any(i + 1 in t['rows'] for t in self.told):
            cuts = {p.first, p.last - last + 1, p.last + 1}
        else:
            cuts = {p.first, p.last + 1}
        cuts = sorted(cuts)
        if len(cuts) == 2:
            return [whole if any('of' in r for r in mine) else p]
        out = [part_of(p, a, b - 1) for a, b in zip(cuts, cuts[1:])]
        if ends and p.energy >= 0.8:
            out[-1] = part_of(p, cuts[-2], p.last, 0.45)
        return out

    def figure(self, p):
        """How a phrase's bars divide and whether its strokes fall, for its left hand."""
        bars = self.song.bars[p.first - 1 : p.last]
        meter = collections.Counter((b.num, b.den) for b in bars).most_common(1)[0][0]
        mine = next(b for b in bars if (b.num, b.den) == meter)
        out = {'groups': list(self.divide[meter])}
        if self.falls:
            out['falls'] = True
        if self.got['idea']['kind'] == idea.RHYTHM and idea.strokes(self.got['idea'], [mine]):
            out['rhythm'] = True
        return out

    def wished(self, i, row, up):
        """A figure or a setting wished for a phrase, with the old planner's details; where its own gates refuse it, the
        reason, and the row stays as it is. What a gate says of a quiet row it says of the strength the song or a wish
        gives the phrase, not of what the shape leaves of it."""
        p, level, last = self.ps[i], self.level, i == len(self.ps) - 1
        if any(r['from'] <= row['from'] and row['to'] <= r['to'] for r in self.locks.get(i, [])):
            return  # a locked row takes its place
        at = copy.copy(p)
        at.energy = p.energy if any(i in t['aim'] for t in self.told) else max(p.energy, p.given)
        rng = random.Random(f'{self.song.title}:{self.seed}')
        if self.weights is None:
            self.weights = rules.character(self.song, rng)[0]
        tempi = rules.tempi(p, level, last)
        fig, how = self.figures.get(i), self.settings.get(i)

        def refused(name, why):
            for t in self.told:
                if t['wish'].get(name) and i + 1 in t['rows'] and i not in t['over'].get(name, ()):
                    t.setdefault('impossible', []).append((i, why))

        if how and p.notes:
            why = rules.first_gate(lambda b: rules.tune_gate(how, at, level, b), tempi)
            if why:
                refused('tune', why)
                how = None
            else:
                row['tune'] = rules.tune_details(p, how, up, level)
        if fig in growing.FIGURES:
            row['left'] = {**row['left'], 'fig': fig}
            if fig == 'own_bass' and not line(self.song, p):
                refused('left', "the song's bass rests there")
                row['left']['fig'] = 'grow'
        elif fig or how in rules.OWN:
            why = fig and rules.first_gate(lambda b: rules.left_gate(fig, at, self.ps, level, b, self.weights), tempi)
            if why:
                refused('left', why)
            else:
                low = {5: 23, 4: 24, 3: 26, 2: 30, 1: 36}[int(level)]
                theme = random.Random(f'{self.seed}:{self.song.title}:{p.theme}')
                row['left'] = rules.left_details(p, i, fig or 'own', how or 'single', level, rng, theme, low)
                del row['pedal']  # the figure's own
                if rules.on_every_beat(self.song, p, row['left'].get('fig')):
                    row['pedal'] = 'pulse'

    def song_row(self, p, i, time, follows, before):
        """The row of the i-th phrase, or of a part of it. `follows`: what comes after it, as `form` gives it."""
        whole, e, nxt = self.ps[i], p.energy, follows[0] if follows and not follows[2] else None
        out = p is not whole and p.out  # the part that lets go
        fig, full = left_of(self.level, self.hands[i], e, line(self.song, p))
        arriving = p.high or self.carried and e >= 0.9
        self.carried = arriving and e >= 0.9  # as long as the song stays there
        now = loud(self.level, 0.7 if out else e)
        if out:
            to = 60
        elif nxt is None:
            to = now + 4
        else:
            to = now + 0.45 * (loud(self.level, nxt.energy) - now) if nxt.energy > e else now - 3
        row = {
            **p.spec(key=p.key, scale=self.scale[p.key], does=p.does),
            **({} if p is whole else {'of': [whole.first, whole.last]}),
            'tune': tune_of(self.level, p, e, arriving, self.song, self.quick(p)),
            'left': {'fig': fig, 'full': round(full, 2), **self.figure(p)},
            'fill': {'kinds': ['none']},
            'join': {'kind': 'none'},
            'time': {'feel': 'steady', **{k: v for k, v in time.items() if k != 'rit'}},
            'pedal': 'pulse' if fig == 'own_bass' and e >= 0.3 else 'held',
        }
        if follows is None:
            row['time']['rit'] = 0.2 if e < 0.5 else 0.12
        way = 'hush' if out else self.got['arrival']['kind'] if i + 1 < len(self.ps) and self.ps[i + 1].high else None
        if way and self.can('join', way, row, before):
            row['join'] = {'kind': way}
            if way == 'stop':
                row['time']['rit'] = 0.18
            elif way == 'push':
                row['time']['accel'], to = 0.04, max(to, loud(self.level, self.ps[i + 1].energy) - 6)
            elif not out:
                row['time']['rit'], to = 0.06, 58
        row['dyn'] = sloped(now, to)
        if not p.notes and not before and i not in self.figures and self.can('piece', 'idea_opening', row, before, 5):
            # the song's own way in, played by the idea over its own chords
            row.update(piece='idea_opening', left={'fig': 'none'}, dyn=sloped(60, 65), pedal='held')
            row['time']['rit'] = 0.1
        self.wished(i, row, 12 * row['tune'].get('octave', 0))
        # in a meter no card was tried in, a held chord and the tune alone
        if not self.can('left', row['left']['fig'], row, before) and row['left']['fig'] != 'none':
            row['left'] = {'fig': STANDS[0]}
        if row['tune']['set'] != 'none' and not self.can('tune', row['tune']['set'], row, before):
            row['tune'] = {**{k: v for k, v in row['tune'].items() if k in ('octave', 'part')}, 'set': STANDS[1]}
        if p.part:
            row['why'] = f'a {p.does}{rules.NOBODY.format(p.part)}'
        from .parts import SETTABLE

        # the band is in the figures already: of its parts only a doubling of the tune is laid beside them
        row['parts'] = {
            'schema': 'parts-1',
            'set': {k: False for k in SETTABLE if k not in ('double', 'bass')},
        }
        return row

    def new_row(self, p, piece, follows):
        """A row of bars that are not the song's, on the chords a phrase ends with: as fast as what is beside it, and
        free."""
        name, e, does, now, to, time = NEW[piece]
        bars = self.song.bars[p.first - 1 : p.last]
        one = bars[-1]  # a row has one meter: the phrase's last
        bars = [b for b in bars if (b.num, b.den, b.pulses) == (one.num, one.den, one.pulses)]
        if piece == 'idea_ending':  # its last bar's first chord and its last, a unit each, twice
            mine = idea.tail(bars, 1)
            ends = [symbol(self.song.chord_at(t), p.key) for t in (mine[0].start, mine[-1].end - 0.01)]
            chords = ' | '.join(x for x in ends * 2 for _ in mine)
            mine = mine * 4
        else:
            mine = idea.tail(bars, 2) * 2 if piece == 'idea_opening' else idea.tail(bars, 4)
            chords = symbols(self.song, mine)
        if piece == 'idea_passage':
            to = max(to, loud(self.level, follows[0].energy))
        divided = division(one)
        return {
            'section': name,
            'insert': len(mine),
            'piece': piece,
            'chords': chords,
            'meter': [one.num, one.den],
            **({'groups': divided} if divided else {}),
            'energy': e,
            'key': p.key,
            'scale': self.scale[p.key],
            'does': does,
            'tune': {'set': 'none'},
            'left': {'fig': 'none', **({'groups': list(self.divide[one.num, one.den])} if does == 'build' else {})},
            'fill': {'kinds': ['none']},
            'join': {'kind': 'none'},
            'dyn': sloped(now, to),
            'time': {'feel': 'free', **time},
            'pedal': 'held',
        }

    def rows(self, times):
        """(The rows, what each of them is, as `form` gives it)."""
        form, out, self.carried = self.form(), [], False
        for (p, i, piece), follows in zip(form, [*form[1:], None]):
            out.append(self.new_row(p, piece, follows) if piece else self.song_row(p, i, times[i], follows, out))
        return out, form


def returns(plan, form, drawer):
    """The rows the idea comes back in, each with its place, written into them. Old scores answer their tune in one of
    nine places where it stands still, and those that do it at all in one bar of sixteen: so often, no more, and never in
    two rows running. The last row first, then the ways into something stronger, then phrases heard before, then others;
    not the song's first phrase. A locked row keeps its own, which counts with the others."""
    from .make import dry

    for r in plan['rows']:
        if fills_of(r) in (['idea'], ['answer']) and not r.get('lock'):
            r['fill'] = {'kinds': ['none']}
    rows, song, en = plan['rows'], drawer.song, dry(drawer.song, rules._copy(plan))
    e = [p.energy if not piece else NEW[piece][1] for p, _, piece in form]
    label = [p.section.label if not piece else piece for p, _, piece in form]
    want = []
    for k in [k for k, r in enumerate(en.f.rows) if r.tune.get('set') != 'none'][1:]:
        if rows[k].get('lock'):
            continue
        p, i, _ = form[k]
        found = idea.rooms(en, en.f.rows[k], idea.of_row(en, en.f.rows[k]))
        if not found or not drawer.can('fill', 'idea', rows[k], rows[:k]):
            continue
        rise = e[k + 1] - e[k] if k + 1 < len(rows) and label[k + 1] != label[k] else 0
        into = i + 1 < len(drawer.ps) and drawer.ps[i + 1].high
        want.append(
            (3 if k == len(rows) - 1 else 2 + rise if rise >= 0.1 or into else e[k] + (p.turn > 0), k, found[0])
        )
    out = {k: None for k, r in enumerate(rows) if set(idea.KEPT) & set(fills_of(r))}
    most = max(2, round(len(en.f.bars) / 16))
    for _, k, at in sorted(want, key=lambda x: x[:2], reverse=True):
        if k - 1 not in out and k + 1 not in out and len(out) < most:
            out[k] = at
            rows[k]['fill'] = {'kinds': ['idea'], 'at': [named(song, en.f.rows[k], at)]}
    if drawer.level.floridness >= 3 and 'counter' in drawer.level.parts:
        answered(plan, en, drawer, out)


def answered(plan, en, drawer, out):
    """Another part of the band in place of the idea, where it has a line of its own in the room chosen: never twice
    running, and never the last time, which is the idea's. `out`: the rows chosen, each with its room, None in a locked
    one."""
    rows, before = plan['rows'], None
    for k in sorted(out)[:-1]:
        part = idea.answering(en, en.f.rows[k], out[k]) if out[k] is not None and before != 'answer' else None
        if part and drawer.can('fill', 'answer', rows[k], rows[:k]):
            rows[k]['fill'] = {**rows[k]['fill'], 'kinds': ['answer'], 'part': part}
        before = fills_of(rows[k])[-1]


def goes_so(plan, arr):
    """Where the idea came and how it went, as the version plays it, written into the plan: so it goes again whatever
    changes beside it. A locked row stays as it is. Whether another part's answer could not be played or kept: its row
    says the idea from here on."""
    instead = False
    for x in arr.get('fills', []):
        row = plan['rows'][x['row']]
        if row.get('lock') or x['asked'] not in idea.KEPT:
            continue
        f = row['fill']
        if x['asked'] == 'answer' != x['played']:
            f['kinds'], instead = ['idea'], True
            f.pop('part', None)
        if x['played'] == 'idea' and 'how' in x:
            f['at'][x['place']] = x['at']
            f.setdefault('how', [None] * len(f['at']))[x['place']] = x['how']
    return instead


def sloped(a, b):
    """A row's loudness from its first bar to its last, to a hundredth."""
    a, b = round(a, 2), round(b, 2)
    return {'from': a, 'to': b, 'shape': 'grow' if b > a else 'fade' if b < a else 'level'}


# ---- what a check finds wrong
def rubs(arr, x):
    """The share of a row's tune notes that lie a semitone or a minor ninth from a note struck before them in their own
    chord and bar, which a pedal held through both would keep."""
    ev = [e for e in arr['events'] if x['start'] - EPS <= e['on'] < x['end'] - EPS]
    tune = [e for e in ev if e['kind'] == 'tune']
    marks = sorted([b['start'] for b in arr['bars']] + [c['start'] for c in arr['chords']])
    hit = 0
    for t in tune:
        since = max(m for m in marks if m <= t['on'] + EPS)
        hit += any(
            since - EPS <= e['on'] < t['on'] - EPS and abs(t['pitch'] - e['pitch']) in (1, 13, 25, 37)
            for e in ev
            if e['kind'] != 'tune'
        )
    return hit / max(1, len(tune))


def clear_pedals(plan, arr):
    """The pedal on every pulse in the rows where one held would rub against more of the tune than the old scores do.
    Whether any row changed."""
    from .check import HELD_P95

    changed = False
    for x, r in zip(arr['rows'], plan['rows']):
        if r.get('pedal') == 'held' and not r.get('lock') and r['energy'] >= 0.3 and 'insert' not in r:
            if rubs(arr, x) > HELD_P95:
                r['pedal'], changed = 'pulse', True
    return changed


def thinner(row, level):
    """A row's left hand a stage lower, or, at the lowest, a held chord. What was done, or None."""
    x = row['left']
    if x['fig'] in growing.FIGURES:
        k = growing.stage_of(x.get('full', row['energy']))
        if k:
            x['full'] = growing.FULLEST[k - 1]
            return 'the left hand a stage plainer'
    return held(row)


def held(row):
    if row['left'].get('fig') in ('hold', 'none'):
        return None
    row['left'] = {k: v for k, v in row['left'].items() if k in ('low', 'top', 'off')} | {'fig': 'hold'}
    return 'a held chord in the left hand'


def plainer(row):
    """A row's tune one setting plainer."""
    x = row['tune']
    how = x.get('set')
    if how == 'none' or how == 'single' and not x.get('inner'):
        return None
    down = 'octaves' if how in ('chords', 'shake', 'drive') or how == 'ripple' and 'inner' in x else 'single'
    row['tune'] = {k: v for k, v in x.items() if k in ('octave', 'part')} | {
        'set': down,
        **({'inner': 0} if down == 'single' else {}),
    }
    return f'the tune {"in octaves" if down == "octaves" else "alone"}'


def moved(row, n, level):
    """A row's left hand n semitones higher or lower."""
    from .chords import pitch

    x = row['left']
    if x['fig'] not in growing.FIGURES:
        low = x.get('low', 36)
        low = low if isinstance(low, (int, float)) else pitch(low)
    else:
        low = pitch(x['low']) if 'low' in x else growing.low_of(x['fig'], x.get('full', row['energy']))
    if not 21 <= low + n <= 57:
        return None
    x['low'] = f'{rules.spell(int(low + n), row.get("key", "C"))}{int(low + n) // 12 - 1}'
    return f'the left hand an octave {"higher" if n > 0 else "lower"}'


def raised(row, arr, n):
    """A row's tune an octave higher, where the keyboard and a clear sound have room."""
    keys = [e['pitch'] for e in arr['events'] if e['row'] == n and e['kind'] == 'tune']
    if row['tune'].get('set') in (None, 'none') or not keys or max(keys) + 12 > 98:
        return None
    row['tune'] = {**row['tune'], 'octave': row['tune'].get('octave', 0) + 1}
    return 'the tune an octave higher'


def nearer(row, before):
    """A row's tune an octave towards the row before it, whose last note the hand comes from."""
    a, b = before['tune'].get('octave', 0), row['tune'].get('octave', 0)
    if a == b or 'none' in (before['tune'].get('set'), row['tune'].get('set')):
        return None
    row['tune'] = {**row['tune'], 'octave': b + (1 if a > b else -1)}
    return f'the tune an octave {"higher" if a > b else "lower"}, nearer to the row before'


def pulsed(row):
    if row.get('pedal') == 'pulse':
        return None
    row['pedal'] = 'pulse'
    return 'the pedal changed on every pulse'


def softer(row):
    row['left']['off'] = row['left'].get('off', 0) - 4
    return 'the left hand softer'


def emptied(row):
    if row['fill'].get('kinds') in (None, [], ['none']):
        return None
    row['fill'] = {'kinds': ['none']}
    return 'its filling out'


def unjoined(row, whose='its'):
    kind = row['join'].get('kind', 'none')
    if kind == 'none':
        return None
    row['join'] = {'kind': 'none'}
    return f'{whose} way into the next row, the {kind}, out'


def steps(name, row, arr, n, level, bars, before=None):
    """What can be done about a fault in a row, in order: [(the step, whether it may be taken again, how)]. `bars`: where
    in the row it lies; `before`: the row before, where that is the first bar of this one."""
    thin = ('thin', True, lambda: thinner(row, level))
    plain = ('plain', False, lambda: plainer(row))
    near = {x['bar'] + d for x in arr.get('fills', []) if x['row'] == n and 'bar' in x for d in (-1, 0, 1)}
    out = [('fill', False, lambda: emptied(row))] if near & bars else []
    if arr['rows'][n]['last'] in bars:
        out.append(('join', False, lambda: unjoined(row)))
    filling, joined = [x for x in out if x[0] == 'fill'], [x for x in out if x[0] == 'join']
    if name.startswith('H1'):
        return [*out, plain]
    if name.startswith('H2') and 'left' in name:
        late = [('join before', False, lambda: unjoined(before, "the row before's"))] if before else []
        return [*joined, *late, thin]
    if name.startswith('H2'):
        back = [('nearer', True, lambda: nearer(row, before))] if before else []
        return [*filling, *back, plain, ('plain again', True, lambda: plainer(row))]
    if name.startswith('H4'):
        return [*joined, *filling]
    if name.startswith('H5'):
        return [('up', False, lambda: moved(row, 12, level)), thin]
    if name.startswith('H6'):
        return [
            *filling,
            ('pulse', False, lambda: pulsed(row)),
            ('higher', False, lambda: raised(row, arr, n)),
            ('down', False, lambda: moved(row, -12, level)),
            thin,
        ]
    if name.startswith('H7'):
        # what the right hand does between the tune's notes goes before the left hand's figure does
        between = [plain] if row['tune'].get('set') in ('ripple', 'shake', 'drive') else []
        return [*joined, *between, ('hold', False, lambda: held(row))]
    if name.startswith('H8'):
        return [('softer', True, lambda: softer(row) if row['left'].get('off', 0) > -20 else None)]
    if name.startswith('H9'):
        return [('pulse', False, lambda: pulsed(row)), *filling]
    return []


def mend(faults, arr, plan, done, log, level, of, high):
    """Every row a hard check finds a fault in changed by one step, never a locked one's; whether anything was. A row that
    is not the song's goes. `done`: the steps each row has had; `of`: which phrase each row is, and `high` which of them
    the song arrives at."""
    changed, gone = set(), set()
    for name, v in sorted(faults.items()):
        for n in rules.rows_at(name, v, arr):
            row = plan['rows'][n]
            if row.get('lock') or n in changed:
                continue
            if 'insert' in row:
                log.append(f'{name}: {ADDED.get(row.get("piece"), "an added row")} out, row {n + 1}')
                changed.add(n)
                gone.add(n)
                continue
            places = [p for p in v['places'] or [] if isinstance(p, (list, tuple)) and p]
            bars = {p[0] for p in places if arr['rows'][n]['first'] <= p[0] <= arr['rows'][n]['last']}
            before = plan['rows'][n - 1] if n and arr['rows'][n]['first'] in bars else None
            todo = steps(name, row, arr, n, level, bars, before if before and not before.get('lock') else None)
            whose = str(row.get('occurrence')), row.get('from')
            todo.append(('last', False, lambda row=row: plainest_of(row)))
            if name.startswith('H7'):
                todo.append(('below', False, lambda row=row: below(row)))
            for step, again, do in todo:
                if not again and (whose, step) in done:
                    continue
                done.add((whose, step))
                what = do()
                if what:
                    log.append(f'{name}: {what} in row {n + 1}')
                    changed.add(n)
                    break
    if gone:
        plan['rows'] = [r for n, r in enumerate(plan['rows']) if n not in gone]
        of[:] = [i for n, i in enumerate(of) if n not in gone]
        numbered(plan, of, high)
    return bool(changed)


def plainest_of(row):
    """All that is left to do for a row: the tune alone over a held chord, and nothing between."""
    return ' and '.join(x for x in (emptied(row), unjoined(row), plainest(row), held(row)) if x) or None


def below(row):
    """A row's tune in the left hand under the right one's chords: a chord's own tone a semitone under the tune, which has
    no place there, is a seventh over it."""
    if row['tune'].get('set') in ('none', 'left'):
        return None
    row['tune'] = {k: v for k, v in row['tune'].items() if k == 'part'} | {'set': 'left', 'octave': 0}
    row['left'] = {'fig': 'none'}
    return ' and '.join(x for x in (emptied(row), unjoined(row), 'the tune in the left hand') if x)


def numbered(plan, of, high):
    """Each row's occurrence, and the row the song arrives at (`high`: which phrase that is), written by the rows there
    are."""
    for r, o in zip(plan['rows'], occurrences(plan['rows'])):
        r['occurrence'] = o
    if 'arrival' in plan['design']:
        plan['design']['arrival']['row'] = of.index(high) + 1


def plainest(row):
    if row['tune'].get('set') in ('single', 'none') and not row['tune'].get('inner'):
        return None
    row['tune'] = {k: v for k, v in row['tune'].items() if k in ('octave', 'part')} | {'set': 'single', 'inner': 0}
    return 'the tune alone'


# ---- the plan
def draft(song, level, seed, ps, got, told, times, base, locks):
    """One plan with the rows an earlier one locks in their places, which phrase each of its rows is, and what looks for the
    idea's places in it."""
    drawer = Drawer(song, level, seed, ps, got, told, locks)
    rows, form = drawer.rows(times)
    plan = {
        'schema': 'piano-paraphrase/plan-1',
        'title': song.title,
        'written_by': 'rules',
        'floridness': level,
        'settings': level.settings(),
        'seed': seed,
        'design': got,
        'rows': rows,
    }
    of = [i for _, i, _ in form]
    numbered(plan, of, next(i for i, p in enumerate(ps) if p.high))
    for k in rules.apply_locks(plan, base):
        row = plan['rows'][k - 1]
        if same_idea(row.get('idea'), got['idea']):
            del row['idea']
    return plan, of, lambda: returns(plan, form, drawer)


def same_idea(x, own):
    """Whether two ideas are played alike."""
    return x is not None and all(x.get(k) == own.get(k) for k in ('kind', 'notes', 'at', 'meter'))


def mark(ps, es):
    """The strengths and the arrival written into the phrases; the arrival alone is the peak."""
    for p, e in zip(ps, es):
        p.energy = e
    k = arrives(es)
    for i, p in enumerate(ps):
        p.high = i == k
        if p.high:
            p.does = 'peak'
        elif p.does == 'peak':
            p.does = 'return' if p.turn else 'statement'


def wished(ps, wishes, level, earlier):
    """What was wished, and the phrases' strengths and arrival as the wishes leave them. Where a strength moves the arrival,
    the wishes are read once more, so that `peak` means the arrival there is."""
    figures, es, high = (*rules.LEFT, *growing.FIGURES), [p.energy for p in ps], [p.high for p in ps]

    def read():
        told = rules.apply_wishes(wishes, ps, level, set(), figures)
        earlier.keep(ps)
        return told

    told = read()
    if any(t['aim'] for t in told):
        mark(ps, [p.energy for p in ps])
        if [p.high for p in ps] != high and any(w.get('where') == 'peak' for w in wishes):
            for p, e in zip(ps, es):
                p.energy = e
            told = read()
            mark(ps, [p.energy for p in ps])
    return told


def make_plan(song, level, seed=None, ticked=None, wishes=None, base=None, progress=None, anew=False):
    """(plan, arrangement, report, notes on what was changed on the way), as `rules.make_plan` gives them: the whole
    piece written and checked, and where a hard check finds a fault, the rows it lies in mended and the piece made again.
    `base`: an earlier plan (`rules.completed`), whose answers, strengths and locked rows the new one starts from, `anew`
    where the tune is read from another part than it was for that plan. Without a seed the song answers, or that plan."""
    from . import parts
    from .make import arranged

    song = parts.meant(song)
    ps = rules.phrases(song, level.form == 'own')
    earlier = Earlier(song, ps, base, seed is not None, anew)
    seed = earlier.seed if seed is None else seed
    if not earlier.designed:  # a plan of the old way: the song, as strong as its rows are there
        for i, e in earlier.strengths.items():
            ps[i].energy = ps[i].energy if e == round(ps[i].energy, 2) else e
    times = [rules.time_details(p, song, level, False) for p in ps]  # by the strengths the song has
    for p in ps:
        p.given = p.energy
    got, es = answers(song, ps, ticked or {}, seed, earlier)
    mark(ps, es)
    if earlier.locks:
        earlier.keep(ps)
        mark(ps, [p.energy for p in ps])
    told = wished(ps, wishes, level, earlier)
    plan, of, place = draft(song, level, seed, ps, got, told, times, base, earlier.locks)
    high = next(i for i, p in enumerate(ps) if p.high)
    place()
    log, best, done, settled = [], None, set(), False
    for k in range(ROUNDS):
        plan.update(parts.record(song, plan, written={n for n, r in enumerate(plan['rows']) if r.get('lock')}))
        arr, rep = arranged(song, rules._copy(plan))
        parts.takes_back(plan, arr)
        if not settled:  # the pedals, by what the first version sounds
            settled = True
            if clear_pedals(plan, arr):  # by them the hand is free sooner or later: the places anew
                place()
                arr, rep = arranged(song, rules._copy(plan))
                parts.takes_back(plan, arr)
        if goes_so(plan, arr):
            arr, rep = arranged(song, rules._copy(plan))
            parts.takes_back(plan, arr)
            goes_so(plan, arr)
        faults = {name: v for name, v in rep['hard'].items() if not v['ok']}
        if progress is not None:
            progress(k + 1, ROUNDS, faults)
        score = len(faults), sum(v['count'] for v in faults.values())
        rep['of'] = list(of)
        if best is None or score < best[0]:
            best = score, rules._copy(plan), arr, rep, len(log)
        if not faults:
            break
        if k == ROUNDS - 1:
            log.append(f'{ROUNDS} versions tried: no further repair')
        elif not mend(faults, arr, plan, done, log, level, of, high):
            log.append(f'no repair left for {", ".join(sorted(faults))}')
            break
    _, plan, arr, rep, made = best
    plan['floridness'], plan['settings'] = level, level.settings()
    if told or base:
        mended = rules.mended(log[:made])
        wishes = rules.kept_wishes(told, plan, arr, rep.get('of'), mended)
        locked = [n + 1 for n, r in enumerate(plan['rows']) if r.get('lock')]
        rep = {**rep, 'asked': {'wishes': wishes, 'locked rows': locked}}
    rep = {**rep, 'read': song.described(arr)}
    found = rules.reading(song)
    if found is not None:
        rep = {**rep, 'reading': found}
    log = log[:made] + [f'not kept: {x}' for x in log[made:]]
    if log:
        rep = {**rep, 'repairs': log}
    return plan, arr, rep, log
