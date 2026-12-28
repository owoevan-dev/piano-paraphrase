"""The arranging plan: what it may hold, its check, and the road map it makes of the song.

A plan is JSON: `floridness`, `seed`, `character`, `motifs` and one row a phrase. `Frame` is the song laid out in the
order of the rows, with bars repeated, left out or inserted: every later step works on the frame and never looks back at
the song's own beats."""

from dataclasses import dataclass, field

from . import swing
from .chords import TONICS, Chord, note_pc, pitch
from .song import EPS, Bar, Note, Seconds, pulses, tail

P, B, N, T, L = 'pitch', 'yes/no', 'number', 'text', 'list'
_REG = {'low': P, 'top': P, 'off': N, 'alternate': T}  # `rate` only on the figures and settings that read it
FIGURES = {
    'none': {'low': P, 'off': N, 'groups': L},
    'hold': {**_REG, 'octave': B, 'roll': B, 'second': B},
    'rock': {**_REG, 'contour': T, 'rate': N},
    'wave': {**_REG, 'contour': T, 'crest': B, 'octave': B, 'rate': N},
    'bounce': {**_REG, 'pattern': T, 'octave': B, 'thick': N, 'short': B, 'fifths': B, 'mid': P},
    'line': {**_REG, 'octave': B, 'chords': B, 'thick': N, 'mid': P},
    'kit': {**_REG, 'octave': B, 'thick': N, 'short': B, 'mid': P},
    'pulse': {**_REG, 'thick': N, 'octave': B, 'grow': N, 'mid': P, 'accent': T, 'rate': N},
    'leap': {**_REG, 'pattern': T, 'thick': N, 'mid': P, 'octave': B, 'short': B},
    'rush': {**_REG, 'contour': T, 'rate': N},
    'pillar': {**_REG, 'from': P, 'contour': T, 'rate': N},
    'tremolo': {**_REG, 'grow': N, 'single': B, 'rate': N},
    'march': {**_REG, 'step': T, 'rate': N},
    'bells': {**_REG},
    'alberti': {**_REG, 'rate': N},
    'nocturne': {**_REG, 'rate': N},
    'boogie': {**_REG},
    'walking': {**_REG},
    'shell': {**_REG},
    'drone': {**_REG},
    'hemiola': {**_REG},
    'stride': {**_REG},
    'habanera': {**_REG, 'short': B},
    'montuno': {**_REG, 'short': B},
    'motor': {**_REG, 'rate': N},
    'deep_dyads': {**_REG},
    'pedal_line': {**_REG},
    # how full it plays, how it divides the bar in eighths, whether it falls from the top, and whether its few strokes
    # stand where the groups begin (`growing`)
    'grow': {**_REG, 'full': N, 'groups': L, 'falls': B, 'rhythm': B},
    'grouped': {**_REG, 'full': N, 'groups': L, 'falls': B, 'rhythm': B},
    'own_bass': {**_REG, 'full': N, 'groups': L, 'falls': B, 'rhythm': B},
}
SETTINGS = {
    'none': {'instead': T},
    'single': {'octave': N, 'inner': N, 'off': N},
    'sixths': {'octave': N, 'off': N},
    'octaves': {'octave': N, 'off': N},
    'chords': {'octave': N, 'inner': N, 'off': N},
    'drive': {'octave': N, 'inner': N, 'off': N},
    'shake': {'octave': N, 'inner': N, 'off': N, 'rate': N},
    'thirds': {'octave': N, 'off': N},
    'restruck': {'octave': N, 'off': N},
    'moving_inner': {'octave': N, 'off': N},
    'ornament': {'octave': N, 'off': N},
    'block': {'octave': N, 'off': N},
    'chorale': {'octave': N, 'off': N},
    'rolled': {'octave': N, 'off': N},
    'ripple': {'octave': N, 'inner': N, 'off': N, 'rate': N, 'contour': T},
    'layers': {'octave': N, 'off': N, 'rate': N},
    'tenor': {'octave': N, 'off': N, 'rate': N, 'lace': T},
    'left': {'octave': N, 'off': N, 'rate': N, 'figure': T},
    'hammer': {'octave': N, 'inner': N, 'off': N},
}
TUNE_FIELDS = {'set': T, 'part': T, 'phrases': L, 'notes': L, 'high': N}
FILLS = (
    'scale',
    'arpeggio',
    'chromatic',
    'cascade',
    'echo',
    'turn',
    'call',
    'octave_run',
    'hand_over_hand',
    'ladder',
    'idea',
    'answer',
)
JOINS = (
    'none',
    'walk',
    'rush_up',
    'fall',
    'closing',
    'swell',
    'breath',
    'broaden',
    'pickup_run',
    'stop',
    'push',
    'hush',
)
OF_IDEA = ('idea_opening', 'idea_passage', 'idea_ending')  # bars made of the song's idea
PIECES = (
    'flourish',
    'cadenza',
    'plunge',
    'last_chords',
    'vamp',
    'tag_ending',
    'bells_intro',
    'final_arpeggio',
    *OF_IDEA,
)
SHAPES = ('level', 'arch', 'grow', 'fade', 'dip')
PEDALS = ('harmony', 'held', 'half', 'pulse', 'bar', 'strokes', 'dry')
MOTIFS = ('low', 'high', 'slow', 'fast', 'sequence')
DOES = ('intro', 'statement', 'answer', 'build', 'peak', 'relief', 'bridge', 'return', 'close')
ROW = {
    'id',
    'section',
    'from',
    'to',
    'insert',
    'piece',
    'chords',
    'meter',
    'groups',
    'does',
    'energy',
    'tune',
    'left',
    'fill',
    'join',
    'dyn',
    'time',
    'pedal',
    'motif',
    'keep',
    'write',
    'why',
    'comment',
    'lock',
}  # a row the agent changed and locks against a new automatic plan
TOP = {
    'schema',
    'title',
    'song',
    'written_by',
    'floridness',
    'seed',
    'character',
    'motifs',
    'read',
    'rows',
    'note',
    'comment',
}
# new mode's plan: a plan with `settings`; `key` and `scale` are what the row is played from, whatever the song's reading,
# `idea` and `motifs` its own in place of the plan's, `of` the first and the last bar of the phrase it is a part of
NEW_ROW = ROW | {'occurrence', 'parts', 'key', 'scale', 'idea', 'of', 'motifs'}
NEW_TOP = TOP | {'settings', 'parts_sections', 'design'}
PURPOSES = ('statement', 'repeat', 'quotation', 'tag', 'insert')
# pieces that add bars: freedom's
ADDED = ('flourish', 'cadenza', 'plunge', 'last_chords', 'tag_ending', 'bells_intro', 'final_arpeggio', *OF_IDEA)


class PlanError(ValueError):
    pass


def steps_named(text):
    """The pitch classes a row's `scale` names ("A B C# D E F#"), or None where it is no such text."""
    if not isinstance(text, str) or not text.split():
        return None
    try:
        return frozenset(note_pc(x) for x in text.split())
    except ValueError:
        return None


def _kinds(r):
    """The kinds of run a row asks for, however it is written; none where that is no list of names."""
    x = r.get('fill')
    x = x.get('kinds') if isinstance(x, dict) else x
    return [x] if isinstance(x, str) else x if isinstance(x, list) else []


def _part(r):
    """Whether a row's `of` holds: the first and the last bar of a phrase, around the row's own."""
    x = r.get('of')
    return isinstance(x, list) and len(x) == 2 and all(map(_whole, x)) and x[0] <= r['from'] <= r['to'] <= x[1]


def motifs_of(plan, r):
    """The motifs a row may play, by name: its own, where it has any, in place of the plan's."""
    mine = r.get('motifs') if 'settings' in plan else None
    return mine if isinstance(mine, dict) and mine else plan.get('motifs') or {}


def _part_wrong(f, song):
    """What is wrong with the part a filling names: `answer` plays one of the song's, and nothing else does."""
    if 'answer' not in f.get('kinds', []):
        return ['fill.part goes with the fill "answer"']
    tracks = [t for t in song.project['tracks'] if not t.get('drums')] if song is not None else []
    if not isinstance(f.get('part'), str) or tracks and f['part'] not in [t['id'] for t in tracks]:
        have = f': {", ".join(t["id"] for t in tracks)}' if tracks else ''
        return [f'the fill "answer" plays a part of the song, named in fill.part{have} (not {f.get("part")!r})']
    return []


def _motifs_wrong(x, whose=''):
    """What is wrong with the motifs of a plan or a row: each a place in the song, and where it holds its notes, these."""
    if not isinstance(x or {}, dict):
        return [f'{whose}motifs is an object of named motifs']
    bad = []
    for m, spec in (x or {}).items():
        places = isinstance(spec, dict) and {'from', 'to'} <= set(spec) and _place(spec['from']) and _place(spec['to'])
        if not places:
            bad.append(f'{whose}motif {m}: needs "from" and "to", each [bar, beat] of the song, beats from 1')
        elif 'notes' in spec:
            from .idea import noted_wrong

            if noted_wrong(spec['notes'], 1, 64):
                said = '[beats from its beginning, length, key], such as [0, 0.5, "C#5"]'
                bad.append(f'{whose}motif {m}: its notes are {said} (not {spec["notes"]!r})')
            if not isinstance(spec.get('key'), str) or spec['key'] not in TONICS:
                bad.append(f'{whose}motif {m}: with its notes goes their key, such as "A" (not {spec.get("key")!r})')
    return bad


def _span(r):
    """A song row's source span as [[from, 1], [to + 1, 1]] (places [bar, beat], the end not included), the whole phrase's
    where the row is a part of one (`of`); None for an inserted row."""
    if 'insert' in r or not isinstance(r.get('from'), int) or not isinstance(r.get('to'), int):
        return None
    a, b = r['of'] if _part(r) else (r['from'], r['to'])
    return [[a, 1], [b + 1, 1]]


def phrase_of(r):
    """The first and the last bar of the phrase a row of the song's bars is, or is a part of; None for another row."""
    span = _span(r)
    return span and (span[0][0], span[1][0] - 1)


def part_of(r):
    """The bars of a row that is a part of a phrase; None for a whole one."""
    return (r['from'], r['to']) if _span(r) and _part(r) else None


def fills_of(r):
    """The kinds of run a row asks for, however it is written."""
    return _kinds(r)


def motifs_played(plan, r):
    """The names of the motifs a row plays, in the order it has them: those it uses, the one its tune is given to, and for
    a call the first."""
    found, tune = motifs_of(plan, r), r.get('tune')
    if not isinstance(found, dict):
        return []
    mine = {str(m.get('use')) for m in _list(r.get('motif')) if isinstance(m, dict)}
    mine |= {str(tune.get('instead'))} if isinstance(tune, dict) else set()
    mine |= set(list(found)[:1]) if 'call' in _kinds(r) else set()
    return [m for m in found if m in mine]


def key_of(song, r, before=None):
    """The key a row is in: the one it names, else its section's (for bars of the song without one, that of the section they
    lie in), else that of the row before it."""
    sec = next((s for s in song.sections if s.id == r.get('section')), None)
    if sec is None and 'insert' not in r:
        sec = song.section_at(song.bars[r['from'] - 1].start)
    return r.get('key') or (sec.key if sec else before or song.sections[0].key)


def occurrences(rows):
    """Each row's occurrence from the plan's own structure: {span, pass, purpose}, and an inserted row's piece. A row of
    the song's bars before the row that begins the traversal (at the first bar any row starts from) is a quotation; a
    tag ending is a tag; another row of the song's bars is a statement the first time the traversal plays those bars
    and a repeat after; an inserted row is an insert of its piece. `pass` counts from 1 the earlier rows of the same
    purpose (statement and repeat together) and the same bars, or piece. Inserts do not change it, so removing a
    quotation or a run renumbers no statement. The parts of a phrase cut in two are one time through it."""
    songs = [r for r in rows if isinstance(r, dict) and _span(r) is not None and r.get('piece') != 'tag_ending']
    first = min((r['from'] for r in songs), default=None)
    out, seen, begun = [], {}, False
    for r in rows:
        if not isinstance(r, dict):
            out.append(None)
            continue
        span = _span(r)
        if span is None:
            key = ('insert', str(r.get('piece')))
            seen[key] = seen.get(key, 0) + 1
            out.append({'span': None, 'pass': seen[key], 'purpose': 'insert', 'piece': r.get('piece')})
            continue
        if r.get('piece') == 'tag_ending':
            purpose, group = 'tag', 'tag'
        elif not begun and r['from'] != first:
            purpose, group = 'quotation', 'quotation'
        else:
            begun, purpose, group = True, None, 'traversal'
        times = seen.get((group, str(span)), 0)
        times += not times or r['from'] == span[0][0]  # (a later part of the phrase begins after it does)
        seen[group, str(span)] = times
        out.append({'span': span, 'pass': times, 'purpose': purpose or ('repeat' if times > 1 else 'statement')})
    return out


def _shaped(o):
    return (
        isinstance(o, dict)
        and not set(o) - {'span', 'pass', 'purpose', 'piece'}
        and o.get('purpose') in PURPOSES
        and isinstance(o.get('pass'), int)
        and not isinstance(o.get('pass'), bool)
        and o['pass'] >= 1
    )


def shape(plan):
    """What is wrong with a plan before any of its rows is read, as a list of sentences: an earlier plan whose rows were
    null, or a file that is no plan, ended in a Python error or was taken for a plan without rows."""
    if not isinstance(plan, dict) or not isinstance(plan.get('rows'), list) or not plan['rows']:
        return ['a plan is an object with a list of rows, as `auto` writes it']
    bad = [f'row {i + 1} is an object (not {r!r})' for i, r in enumerate(plan['rows']) if not isinstance(r, dict)][:5]
    if not isinstance(plan.get('title', ''), str):
        bad.append(f'title is a text (not {plan["title"]!r})')
    read = plan.get('read', {})
    if (
        not isinstance(read, dict)
        or set(read) - {'tune', 'chords'}
        or not all(isinstance(v, str) for v in read.values())
    ):
        bad.append(f'read is {{"tune": <a part>, "chords": <track:kind>}}, either or both (not {read!r})')
    if 'settings' in plan:
        d = plan['settings']
        if not isinstance(d, dict):
            return [*bad, f'settings is an object (not {d!r})']
        bad += [
            f'settings: {k} is an object (not {d[k]!r})'
            for k in ('reasons', 'estimated')
            if not isinstance(d.get(k, {}), dict)
        ]
        bad += [
            f'settings: {k} is a name (not {d[k]!r})'
            for k in ('hand', 'form', 'schema')
            if not isinstance(d.get(k, ''), str | None)
        ]
        parts = d.get('parts', [])
        if not isinstance(parts, list) or not all(isinstance(p, str) for p in parts):
            bad.append(f'settings: parts is a list of names (not {parts!r})')
    return bad


def located(plan):
    """A new-mode plan whose every row has its occurrence: one that is missing, or that no longer fits because the
    plan's writer changed the row's bars or an insert's piece, is written again from the plan's structure (a row
    split in two was refused for the span it had whole). One of the wrong shape stays, for `problems` to name."""
    if not isinstance(plan, dict) or not isinstance(plan.get('rows'), list):
        return plan
    rows = []
    for r, o in zip(plan['rows'], occurrences(plan['rows'])):
        # a row whose bars cannot be read keeps what it has
        ours = o is not None and (o['purpose'] == 'insert') == ('insert' in r)
        if ours and (r.get('occurrence') is None or _shaped(r['occurrence']) and occurrence_problems(r)):
            r = {**r, 'occurrence': o}
        rows.append(r)
    return {**plan, 'rows': rows}


def occurrence_problems(r):
    """What is wrong with a row's recorded occurrence: its shape, and whether it fits the row (an insert's piece, a song
    row's bars)."""
    o = r['occurrence']
    if not _shaped(o):
        return [f'occurrence is {{"span", "pass" (1 or more), "purpose" (one of {", ".join(PURPOSES)})}}']
    if (o['purpose'] == 'insert') != ('insert' in r):
        return ['occurrence: an inserted row is an insert, and only it']
    if o['purpose'] == 'insert' and o.get('piece') != r.get('piece'):
        return [f'occurrence: this insert is of {o.get("piece")!r}, but the row plays {r.get("piece")!r}']
    if o['purpose'] != 'insert' and o.get('span') != _span(r):
        return [f"occurrence: its span {o.get('span')} is not the row's bars {_span(r)}"]
    if (o['purpose'] == 'tag') != (r.get('piece') == 'tag_ending' and 'insert' not in r):
        return ['occurrence: a tag ending is a tag, and only it']
    return []


def _kind(value, kind):
    if kind == P:
        try:
            return 21 <= pitch(value) <= 108
        except ValueError:
            return False
    return {
        B: isinstance(value, bool),
        N: isinstance(value, (int, float)) and not isinstance(value, bool),
        T: isinstance(value, str),
        L: isinstance(value, list),
    }[kind]


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _whole(x):
    return isinstance(x, int) and not isinstance(x, bool)


def laid_tempi(r, before, song):
    """The tempi `Frame` lays a row at, in the order it plays them: its own `time.bpm`; else each tempo of the song in
    its bars times its `time.tempo`; an inserted row the tempo the row before it ends at (a change inside the row, an
    insert after it: 170, 90 and 170 again are three), or its own `time.tempo` times the song's there."""
    t = r.get('time') if isinstance(r.get('time'), dict) else {}
    if _number(t.get('bpm')):
        return [float(t['bpm'])]
    if song is None:
        return [None]
    f = float(t['tempo']) if _number(t.get('tempo')) else 1.0
    if (
        'insert' not in r
        and isinstance(r.get('from'), int)
        and isinstance(r.get('to'), int)
        and 1 <= r['from'] <= r['to'] <= len(song.bars)
    ):
        a, b = song.bars[r['from'] - 1].start, song.bars[r['to'] - 1].end
        return [song.seconds.bpm(a) * f] + [v * f for x, v in song.tempo if a + EPS < x < b - EPS]
    own = _number(t.get('tempo'))
    for k in range(len(before) - 1, -1, -1):
        if isinstance(before[k], dict) and not (own and 'insert' in before[k]):
            return [v * f for v in laid_tempi({**before[k], 'time': {}} if own else before[k], before[:k], song)[-1:]]
    return [float(song.tempo[0][1]) * f]


def shaped(bpms, t, join=None):
    """The tempi a row is played at once the performance shapes the laid ones (`perform.shape_tempo`): a free feel
    from .9 to 1.025 times them, a `rit` down to 1 - rit (a broadening join's .12 where the row names none), an `accel`
    up to 1 + accel, within 30 to 300, and the registry's bands that lie between (an accel of .5 took a chorale, its
    card's limit 112, to 148)."""
    t = t if isinstance(t, dict) else {}
    lo = hi = 1.0
    if t.get('feel') == 'free':
        lo, hi = 0.9, 1.025
    rit = t['rit'] if _number(t.get('rit')) else 0.12 if join == 'broaden' else 0
    accel = t['accel'] if _number(t.get('accel')) else 0
    lo *= 1 - min(max(rit, 0), 0.9)
    hi *= 1 + max(accel, 0)
    out = []
    for v in bpms:
        if v is None:
            out.append(None)
            continue
        a, b = max(30.0, min(300.0, v * lo)), max(30.0, min(300.0, v * hi))
        # 90 is the middle band's first tempo, over 150 the fast band's
        out += [v, a, b] + [x for x in (90.0, 150.5) if a < x < b]
    return list(dict.fromkeys(out))


def _join_kind(r):
    j = r.get('join')
    return j if isinstance(j, str) else j.get('kind') if isinstance(j, dict) else None


def tempi_of(r, before, song):
    """Every tempo a row is played at: as `Frame` lays it, and as the performance then shapes it."""
    return shaped(laid_tempi(r, before, song), r.get('time'), _join_kind(r))


def refused_in(kind, name, level, r, before, song, old=False):
    """Why a card refuses a technique in this row, at any tempo it is played at and in the meters of its bars, or None
    (`old`: in a plan of the old mode)."""
    from . import cards as _cards

    meters = sorted({_cards.meter_name(b) for b in bars_of_row(r, before, song) or []}) if song is not None else ()
    for bpm in tempi_of(r, before, song):
        why = _cards.refused(kind, name, level, bpm, meters, old)
        if why:
            return why
    return None


def _instead(kind, level, r, before, song, whose='floridness', old=False):
    """What the cards allow in a row instead of a technique they refuse there, at the plan's setting: a refusal says
    both (it named neither the plan's setting nor what fits). `whose`: the field that setting is (an added piece goes
    by the freedom in new mode)."""
    table = {'tune': SETTINGS, 'left': FIGURES, 'fill': FILLS, 'join': JOINS, 'piece': PIECES}[kind]
    names = [n for n in table if n != 'none' and not refused_in(kind, n, level, r, before, song, old)]
    if kind == 'left' and song is not None:  # and, for a figure, one with a pattern for the row's pulses
        from . import left as _left

        bars = bars_of_row(r, before, song)
        names = [n for n in names if not (bars and _left.fits(n, bars, None))]
    return f' (the plan is at setting {level}, its "{whose}"; allowed in this row: {", ".join(names) or "none of this kind"})'


def chosen_tune(song, a, b, t):
    """The song's tune notes from beat a to b as a row takes them: the part, phrases or notes its tune names
    (`Frame._copy`), else the song's tune. One rule for the frame and the plan's check (a note chosen by its id moved
    the pickup one way in the check, the other in the frame)."""
    if any(k in t for k in ('part', 'phrases', 'notes')):
        spans = (
            [(a, b, t['part'])]
            if t.get('part')
            else [
                (max(a, x), min(b, y), p)
                for sec in song.sections
                for x, y, p in song.leads[sec.id]
                if x < b - EPS and y > a + EPS
            ]
        )
        return [n for x, y, p in spans for n in song.line(p, x, y, t.get('phrases'), t.get('notes'))]
    return list(song.tune)


def _tune_in(r, song, part=None):
    """The song's tune notes in a row's bars, as the row takes them before its octave (`chosen_tune`); none for an
    inserted row, or where what its tune names cannot be read (the check says why)."""
    if 'insert' in r or not (
        isinstance(r.get('from'), int) and isinstance(r.get('to'), int) and 1 <= r['from'] <= r['to'] <= len(song.bars)
    ):
        return []
    t = dict(_setting(r))
    if part:
        t['part'] = part
    if (
        t.get('part') is not None
        and t['part'] not in song.notes
        or not all(_label(y) for y in _list(t.get('phrases')))
        or not all(isinstance(y, str) for y in _list(t.get('notes')))
    ):
        return []
    a, b = song.bars[r['from'] - 1].start, song.bars[r['to'] - 1].end
    try:
        return [n for n in chosen_tune(song, a, b, t) if a - EPS <= n.on < b - EPS]
    except (KeyError, TypeError, ValueError):
        return []


def pickup_count(mine, first, start, two, d):
    """How many of a row's last tune notes lead into the next row, whose first tune note `first` comes at its `start` or
    just after: those that end close to the next (within .35 of a pulse `d`), lie in the last two pulses (`two`
    beats), are of its part and shorter than 1.5 pulses, after a breath of .4 of a pulse; 0 where the phrase simply
    goes on. `Frame._pickups` and the plan's keyboard check read them alike."""
    k, edge = len(mine), first.on
    while (
        k
        and mine[k - 1].end > edge - 0.35 * d
        and mine[k - 1].on > start - two - EPS
        and mine[k - 1].part == first.part
        and mine[k - 1].dur < 1.5 * d
    ):
        k -= 1
        edge = mine[k].on
    if k == len(mine) or not k or edge - mine[k - 1].end < 0.4 * d:
        return 0
    return len(mine) - k


def _label(y):
    """Whether a value is a phrase label as notes carry it: a text (`row1`, as the plug-in's own projects write it) or a
    whole number."""
    return isinstance(y, str) or isinstance(y, int) and not isinstance(y, bool)


def _setting(r):
    t = r.get('tune')
    return t if isinstance(t, dict) else {'set': t} if isinstance(t, str) else {}


def _moved(rows, k, song):
    """The tune notes row k gives the next row as its pickup, as `Frame._pickups` moves them: between two rows of the
    song that follow one another, of one part, neither a set piece, the next with a tune of its own in the right
    hand; not where the next row's octave would take them off the keyboard, where they stay in their own row (a
    pickup took the next row's octave to 120, and the engine dropped it)."""
    if song is None or not 0 <= k < len(rows) - 1 or not (isinstance(rows[k], dict) and isinstance(rows[k + 1], dict)):
        return []
    x, y = rows[k], rows[k + 1]
    tx, ty = _setting(x), _setting(y)

    def whole(r):
        return (
            'insert' not in r
            and isinstance(r.get('from'), int)
            and isinstance(r.get('to'), int)
            and 1 <= r['from'] <= r['to'] <= len(song.bars)
        )

    if (
        not (whole(x) and whole(y))
        or y['from'] != x['to'] + 1
        or tx.get('part') != ty.get('part')
        or ty.get('set') in ('none', 'left')
        or tx.get('set') == 'none'
        or y.get('piece')
        or x.get('piece')
    ):
        return []
    part = tx['part'] if isinstance(tx.get('part'), str) and tx['part'] in song.notes else None
    mine, theirs = _tune_in(x, song, part), _tune_in(y, song, part)
    start = song.bars[y['from'] - 1].start
    if not mine or not theirs or theirs[0].on > start + 0.1:
        return []
    m = pickup_count(
        mine, theirs[0], start, tail(song.bars, song.starts, start, 2), song.bars[x['to'] - 1].pulses[-1][1]
    )
    moved = mine[len(mine) - m :] if m else []
    o = ty.get('octave')
    if moved and _number(o) and o == int(o) and not all(21 <= n.pitch + 12 * int(o) <= 108 for n in moved):
        return []
    return moved


def _owned(rows, k, song, part=None):
    """The song's tune notes row k plays: those of its bars, less its pickup into the next row, with the pickup of the
    row before it."""
    out = [n for n in _tune_in(rows[k], song, part) if n not in _moved(rows, k, song)]
    return _moved(rows, k - 1, song) + out if k > 0 else out


def _place(x):
    """Whether a value is a place [bar, beat]: a whole bar from 1 and a beat, a number."""
    return (
        isinstance(x, list)
        and len(x) == 2
        and isinstance(x[0], int)
        and not isinstance(x[0], bool)
        and x[0] >= 1
        and _number(x[1])
    )


def _meter_ok(m):
    """Whether a value is a meter [beats, note value]: a whole number from 1 to 32 over 1, 2, 4, 8, 16 or 32."""
    return (
        isinstance(m, list)
        and len(m) == 2
        and all(isinstance(x, int) and not isinstance(x, bool) for x in m)
        and 1 <= m[0] <= 32
        and m[1] in (1, 2, 4, 8, 16, 32)
    )


def _where(x, r, before, song, end=False):
    """Why a place [bar, beat] does not lie in its row, or None: a bar of the song the row plays (an inserted row's own
    bars, from 1), a beat from 1 inside that bar; where `end`, the end of a span, which may also be the bar's end
    and, in a row of the song, a later bar of the song (a note that rings on into the next row) (a keep at bar 32 of
    a song of four was taken, a run there blamed bar 4)."""
    if not _place(x) or song is None:
        return None
    bar, beat = x
    if 'insert' in r:
        if not (isinstance(r.get('insert'), int) and 1 <= bar <= r['insert']):
            return f"bar {bar} is not one of the row's {r.get('insert')} inserted bars"
        m = r['meter'] if _meter_ok(r.get('meter')) else meter_before(before, song)
        length = 4 * m[0] / m[1]
    else:
        if not (
            isinstance(r.get('from'), int)
            and isinstance(r.get('to'), int)
            and r['from'] <= bar <= (len(song.bars) if end else r['to'])
            and bar <= len(song.bars)
        ):
            return (
                f"bar {bar} is not one of the row's bars ({r.get('from')}-{r.get('to')})"
                if not end or bar < r.get('from', 1)
                else f"bar {bar} is past the song's {len(song.bars)} bars"
            )
        length = song.bars[bar - 1].length
    if not 1 - EPS <= beat <= length + 1 + EPS if end else not 1 - EPS <= beat < length + 1 - EPS:
        return f'beat {beat:g} is not inside bar {bar} (beats 1 to {length + 1:g}{"" if end else ", not its end"})'
    return None


def meter_before(before, song):
    """The meter an inserted row without its own takes, as `Frame` lays it: that of the bar laid last, an inserted row's
    own included (an inserted 5/8 escaped the alberti's card)."""
    meter = [song.bars[0].num, song.bars[0].den]
    for x in before:
        if not isinstance(x, dict):
            continue
        if 'insert' in x:
            if _meter_ok(x.get('meter')):
                meter = list(x['meter'])
        elif isinstance(x.get('to'), int) and 1 <= x['to'] <= len(song.bars):
            meter = [song.bars[x['to'] - 1].num, song.bars[x['to'] - 1].den]
    return meter


def bars_of_row(r, before, song):
    """The bars a row plays: the song's, or an inserted row's own in its meter and grouping (as `Frame` lays them); None
    when they cannot be told."""
    from .song import Bar

    if isinstance(r.get('from'), int) and isinstance(r.get('to'), int) and 'insert' not in r:
        return song.bars[r['from'] - 1 : r['to']] if 1 <= r['from'] <= r['to'] <= len(song.bars) else None
    if not isinstance(r.get('insert'), int) or not 1 <= r['insert'] <= 32:
        return None
    # a meter written wrong lays no bars (its own problem is named)
    if r.get('meter') is not None and not _meter_ok(r['meter']):
        return None
    meter = r.get('meter') if isinstance(r.get('meter'), list) and len(r['meter']) == 2 else meter_before(before, song)
    from . import meter as metre

    try:
        sizes = metre.stated(
            '+'.join(map(str, r['groups'])) if isinstance(r.get('groups'), list) else r.get('groups')
        ) or getattr(song, 'meter_choice', {}).get(tuple(meter))
        p, g = metre.layout(meter[0], meter[1], sizes) if sizes else pulses(*meter)
    except ValueError:
        return None
    return [Bar(0, 0, 4 * meter[0] / meter[1], meter[0], meter[1], p, g) for _ in range(r['insert'])]


def problems(plan, song=None):
    """Everything wrong with a plan, as sentences; an empty list when it can be used."""
    bad = []

    def names(where, given, known):
        for k in given:
            if k not in known:
                bad.append(f'{where}: unknown field {k!r} (known: {", ".join(sorted(known))})')

    if not isinstance(plan, dict) or not isinstance(plan.get('rows'), list) or not plan['rows']:
        return ['a plan is an object with a list of rows']
    new = 'settings' in plan  # legacy plans are checked, and told, as before
    names('plan', plan, NEW_TOP if new else TOP)
    if not (isinstance(plan.get('floridness', 3), int) and 1 <= plan.get('floridness', 3) <= 5):
        bad.append('floridness is a whole number from 1 to 5')
    elif 'settings' in plan:  # new mode's profile
        from .profile import settings_problems

        bad += settings_problems(plan['settings'], plan.get('floridness', 3))
    if new and 'design' in plan:
        from .design import problems as design_problems

        bad += design_problems(plan['design'], song)
    # fields of the wrong kind are named, never a crash
    bad += _motifs_wrong(plan.get('motifs'))
    if not isinstance(plan.get('motifs') or {}, dict):
        return bad
    for i, r in enumerate(plan['rows'], 1):
        w = f'row {i}' + (
            (
                ' (inserted)'
                if 'insert' in r
                else f' ({r["section"] if isinstance(r.get("section"), str) else "bars"} {r.get("from", "")}-{r.get("to", "")})'
            )
            if isinstance(r, dict)
            else ''
        )
        if not isinstance(r, dict):
            bad.append(f'{w}: not an object')
            continue
        names(w, r, NEW_ROW if new else ROW)
        if new and 'occurrence' in r:
            bad += [f'{w}: {x}' for x in occurrence_problems(r)]
        if new and 'parts' in r and not (isinstance(r['parts'], dict) and r['parts'].get('schema') == 'parts-1'):
            bad.append(f'{w}: parts is the record of the song\'s parts, an object with "schema": "parts-1"')
        if 'lock' in r and not isinstance(r['lock'], bool):
            bad.append(f'{w}: lock is true or false')
        if new and r.get('key') is not None and not (isinstance(r['key'], str) and r['key'] in TONICS):
            bad.append(
                f'{w}: key is a major key, a minor one by its relative major: {", ".join(TONICS)} (not {r["key"]!r})'
            )
        if new and r.get('scale') is not None and steps_named(r['scale']) is None:
            bad.append(f'{w}: scale is the notes the row may add, as text such as "A B C# D E F#" (not {r["scale"]!r})')
        if new and 'of' in r and not (_span(r) and _part(r)):
            bad.append(
                f"{w}: of is the first and the last bar of the phrase the row is a part of, around the row's own (not {r['of']!r})"
            )
        if new and 'motifs' in r:
            bad += _motifs_wrong(r['motifs'], f'{w}: ')
        if new and 'idea' in r:
            from .idea import problems as idea_problems

            bad += [f'{w}: {x}' for x in idea_problems(r['idea'], song)]
        elif 'idea' in _kinds(r) or r.get('piece') in OF_IDEA:
            if not (new and isinstance(plan.get('design'), dict) and 'idea' in plan['design']):
                what = f'the piece {r["piece"]}' if r.get('piece') in OF_IDEA else 'the fill "idea"'
                bad.append(f"{w}: {what} plays an idea, and neither the row nor the plan's design names one")
        # a grouping written wrong is named, and one that cannot lay the row's bar, with its row, before any frame is
        # laid
        if r.get('groups') is not None:
            from . import meter as metre

            try:
                sizes = metre.stated('+'.join(map(str, r['groups'])) if isinstance(r['groups'], list) else r['groups'])
                meter = (
                    r.get('meter')
                    if isinstance(r.get('meter'), list)
                    else meter_before(plan['rows'][: i - 1], song)
                    if song is not None
                    else None
                )
                if (
                    sizes
                    and isinstance(meter, list)
                    and len(meter) == 2
                    and all(isinstance(x, int) and x > 0 for x in meter)
                ):
                    metre.layout(meter[0], meter[1], sizes)
            except ValueError as e:
                bad.append(f'{w}: {e}')
        if r.get('meter') is not None and not _meter_ok(r['meter']):  # [4, 0] is no bar
            bad.append(
                f'{w}: meter is [beats, note value], beats 1 to 32 over 1, 2, 4, 8, 16 or 32 (not {r["meter"]!r})'
            )
        for k2 in ('section', 'id', 'why', 'comment'):
            if r.get(k2) is not None and not isinstance(r[k2], str):
                bad.append(f'{w}: {k2} is text (not {r[k2]!r})')
        if r.get('energy') is not None and not (_number(r['energy']) and 0 <= r['energy'] <= 1):
            bad.append(f'{w}: energy is a number from 0 to 1 (not {r["energy"]!r})')
        if r.get('write') is not None and not (
            isinstance(r['write'], list) and all(isinstance(x, dict) for x in r['write'])
        ):
            bad.append(f'{w}: write is a list of notes, each an object')
        elif r.get('write'):
            from .pieces import misread, WRITES

            for n, x in enumerate(r['write'], 1):
                if new:
                    names(f'{w}, write {n}', x, WRITES)
                wrong, at = misread(x), x.get('at')
                if not _place(at):
                    wrong.append(f'at is a place, [bar, beat] (not {at!r})')
                elif new and _where(at, r, plan['rows'][: i - 1], song):
                    wrong.append(f'at {at}: {_where(at, r, plan["rows"][: i - 1], song)}')
                bad += [f'{w}, write {n}: {y}' for y in wrong]
        if 'insert' in r:
            if not (isinstance(r['insert'], int) and 1 <= r['insert'] <= 32):
                bad.append(f'{w}: insert is a number of bars')
            if not r.get('chords') and not r.get('from'):
                bad.append(f'{w}: an inserted row names its chords')
            elif r.get('chords') is not None and not isinstance(r['chords'], str):
                # nested values checked before they are used
                bad.append(f'{w}: chords is the chords written as text, "C G7" (not {r["chords"]!r})')
            else:
                # each symbol read, and its beat (X7 crashed the frame)
                for item in (r.get('chords') or '').replace('|', ' ').split():
                    symbol, _, beat = item.partition('@')
                    try:
                        Chord(symbol, 0.0, 1.0)
                        if beat:
                            float(beat)
                    except ValueError as e:
                        bad.append(f'{w}: {e} (in "{r["chords"]}")')
        elif not (isinstance(r.get('from'), int) and isinstance(r.get('to'), int) and r['from'] <= r['to']):
            bad.append(f'{w}: from and to are bars of the song')
        elif song is not None and not (1 <= r['from'] and r['to'] <= len(song.bars)):
            bad.append(f'{w}: the song has {len(song.bars)} bars')
        elif r.get('chords') is not None:
            bad.append(f"{w}: chords are an inserted row's: a row of the song's bars plays the song's own chords")
        for key, table in (('tune', SETTINGS), ('left', FIGURES)):
            x = r.get(key)
            if x is None:
                continue
            if not isinstance(x, (str, dict)):
                bad.append(f'{w}: {key} is a name or an object (not {x!r})')
                continue
            x = {'set' if key == 'tune' else 'fig': x} if isinstance(x, str) else x
            kind = x.get('set' if key == 'tune' else 'fig')
            if kind is not None and not isinstance(kind, str):  # a list where a name goes
                bad.append(f'{w}: {key}.{"set" if key == "tune" else "fig"} is a name (not {kind!r})')
                continue
            if key == 'left' and x.get('alternate') is not None and not isinstance(x['alternate'], str):
                bad.append(f'{w}: left.alternate is a name (not {x["alternate"]!r})')
                continue
            if kind is not None and kind not in table:
                bad.append(f'{w}: {key} {kind!r} is none of {", ".join(table)}')
                continue
            known = {
                **(table.get(kind) or {}),
                **(TUNE_FIELDS if key == 'tune' else {'fig': T, 'asked': T}),
                'comment': T,
            }
            names(f'{w}, {key} {kind}', x, known)
            for k, v in x.items():
                if k in known and not _kind(v, known[k]):
                    bad.append(f'{w}: {key}.{k} = {v!r} is no {known[k]}')
                elif k == 'rate' and _number(v) and v <= 0:  # notes a second, above 0 (0 divided by zero)
                    bad.append(f'{w}: {key}.rate is a number of notes a second above 0 (not {v!r})')
                elif k == 'off' and _number(v) and not -60 <= v <= 60:
                    # a loudness offset; tones under the tune, whole
                    bad.append(f'{w}: {key}.off is a loudness offset from -60 to 60 (not {v!r})')
                elif k == 'full' and _number(v) and not 0 <= v <= 1:
                    bad.append(f'{w}: left.full is how full the hand plays, from 0 to 1 (not {v!r})')
                elif k == 'groups' and isinstance(v, list) and not (v and all(_whole(y) and 1 <= y <= 16 for y in v)):
                    bad.append(f'{w}: left.groups is how a bar divides, in eighths, such as [3, 3, 2] (not {v!r})')
                elif k == 'inner' and _number(v) and not (v == int(v) and 0 <= v <= 4):
                    bad.append(f'{w}: {key}.inner is a whole number of tones from 0 to 4 (not {v!r})')
            # the labels the notes carry, text or number
            if key == 'tune' and x.get('phrases') is not None and not all(_label(y) for y in _list(x['phrases'])):
                bad.append(
                    f"{w}: tune.phrases is a list of the notes' phrase labels, each a text or a whole number (not {x['phrases']!r})"
                )
            if key == 'tune' and x.get('notes') is not None and not all(isinstance(y, str) for y in _list(x['notes'])):
                bad.append(f'{w}: tune.notes is a list of note ids (not {x["notes"]!r})')
            if key == 'tune' and song is not None and isinstance(x.get('part'), str) and x['part'] not in song.notes:
                bad.append(f'{w}: the song has no part {x["part"]!r} (it has {", ".join(song.notes)})')
            # whole octaves, and the tune on the keyboard (an octave of 5 was taken, and its fault pointed elsewhere)
            if key == 'tune' and _number(x.get('octave')):
                octave = x['octave']
                if octave != int(octave):
                    bad.append(f'{w}: tune.octave is a whole number of octaves up or down (not {octave!r})')
                elif song is not None:
                    ps = [
                        n.pitch + 12 * int(octave)
                        for n in _owned(
                            plan['rows'],
                            i - 1,
                            song,
                            x['part'] if isinstance(x.get('part'), str) and x['part'] in song.notes else None,
                        )
                    ]
                    if ps and (min(ps) < 21 or max(ps) > 108):
                        bad.append(
                            f'{w}: tune octave {int(octave)} puts the tune {"above" if max(ps) > 108 else "below"} the keyboard (its notes would run '
                            f'from {min(ps)} to {max(ps)}; the keys are 21 to 108)'
                        )
            if (
                key == 'tune'
                and x.get('instead') is not None
                and (
                    not isinstance(x['instead'], str)
                    or x['instead'] not in motifs_of(plan, r)
                    and not (x['instead'] == 'write' and r.get('write'))
                )
            ):
                bad.append(
                    f'{w}: tune.instead names a motif of the plan, or "write" in a row that writes its notes out'
                )
            elif (
                key == 'tune'
                and isinstance(x.get('instead'), str)
                and x['instead'] != 'write'
                and not any(isinstance(m, dict) and m.get('use') == x['instead'] for m in _list(r.get('motif')))
            ):
                # the tune was waived with nothing in its place
                bad.append(
                    f'{w}: tune.instead names the motif {x["instead"]!r}, which this row does not play: add "motif": {{"use": "{x["instead"]}"}} '
                    'to the row, or give it a setting of the tune'
                )
            if (
                key == 'left'
                and kind not in (None, 'none')
                and x.get('alternate') is not None
                and x['alternate'] not in table
            ):
                bad.append(f'{w}: left.alternate {x["alternate"]!r} is none of {", ".join(table)}')
            # the registry's own combinations (cards.json), at every tempo the row is played at, in the meters it plays,
            # for its alternate too
            if kind not in (None, 'none'):
                for k2 in [kind] + ([x['alternate']] if key == 'left' and x.get('alternate') in table else []):
                    why = refused_in(key, k2, plan.get('floridness', 3), r, plan['rows'][: i - 1], song)
                    if why:
                        bad.append(
                            f'{w}: {why}{_instead(key, plan.get("floridness", 3), r, plan["rows"][: i - 1], song)}'
                        )
            if key == 'left' and song is not None and kind not in (None, 'none'):
                # a figure that cannot follow the bars' pulses, an inserted row's bars too
                from . import left as _left

                bars = bars_of_row(r, plan['rows'][: i - 1], song)
                for fig in ([kind] + ([x['alternate']] if x.get('alternate') in table else [])) if bars else []:
                    why = _left.fits(fig, bars, x.get('pattern') if fig == kind else None)
                    if why:
                        bad.append(f'{w}: left {fig}: {why}')
        f = r.get('fill')
        if f is not None and (
            not isinstance(f, (str, dict)) or isinstance(f, dict) and not isinstance(f.get('kinds', []), list)
        ):
            bad.append(f'{w}: fill is a name or an object with a list of kinds (not {f!r})')
            f = None
        if f is not None:
            f = {'kinds': [f]} if isinstance(f, str) else f
            names(f'{w}, fill', f, {'kinds', 'amount', 'rate', 'off', 'at'} | ({'how', 'part'} if new else set()))
            if new and ('part' in f or 'answer' in f.get('kinds', [])):
                bad += [f'{w}: {x}' for x in _part_wrong(f, song)]
            # the share of a row's room the runs take (3 was taken) each a place, [bar, beat]
            if 'amount' in f and not (_number(f['amount']) and 0 <= f['amount'] <= 1):
                bad.append(f'{w}: fill.amount is a number from 0 to 1 (not {f["amount"]!r})')
            if 'at' in f and not (isinstance(f['at'], list) and all(_place(x) for x in f['at'])):
                bad.append(f'{w}: fill.at is a list of places, each [bar, beat] (not {f["at"]!r})')
            if new and 'how' in f:
                from .idea import how_problems

                bad += [f'{w}: {x}' for x in how_problems(f['how'], f.get('at'))]
            if 'rate' in f and not (_number(f['rate']) and f['rate'] > 0):
                bad.append(f'{w}: fill.rate is a number of notes a second above 0 (not {f["rate"]!r})')
            if 'off' in f and not (_number(f['off']) and -60 <= f['off'] <= 60):
                bad.append(f'{w}: fill.off is a loudness offset from -60 to 60 (not {f["off"]!r})')
            for x in f.get('at') if isinstance(f.get('at'), list) else ():
                why = _where(x, r, plan['rows'][: i - 1], song)
                if why:
                    bad.append(f'{w}: fill.at {x}: {why}')
            for k in f.get('kinds', []):
                if not isinstance(k, str):
                    bad.append(f'{w}: a fill is a name (not {k!r})')
                elif k not in FILLS and k != 'none':
                    bad.append(f'{w}: fill {k!r} is none of {", ".join(FILLS)}')
                elif k != 'none':
                    why = refused_in('fill', k, plan.get('floridness', 3), r, plan['rows'][: i - 1], song)
                    if why:
                        bad.append(
                            f'{w}: {why}{_instead("fill", plan.get("floridness", 3), r, plan["rows"][: i - 1], song)}'
                        )
        j = r.get('join')
        if j is not None and not isinstance(j, (str, dict)):
            bad.append(f'{w}: join is a name or an object (not {j!r})')
            j = None
        if j is not None:
            j = {'kind': j} if isinstance(j, str) else j
            names(f'{w}, join', j, {'kind', 'beats', 'off', 'to', 'both', 'end'})
            for k2, ok, said in (
                ('beats', lambda v: _number(v) and 0 < v <= 8, 'a number of beats above 0, at most 8'),
                ('off', lambda v: _number(v) and -60 <= v <= 60, 'a loudness offset from -60 to 60'),
                ('both', lambda v: isinstance(v, bool), 'true or false'),
                ('end', lambda v: _number(v) and v >= 0, 'a beat of the version'),
                ('to', lambda v: isinstance(v, str), 'a name'),
            ):
                if k2 in j and not ok(j[k2]):  # beats "two" crashed
                    bad.append(f'{w}: join.{k2} is {said} (not {j[k2]!r})')
            if not isinstance(j.get('kind'), str) or j.get('kind') not in JOINS:
                bad.append(f'{w}: join {j.get("kind")!r} is none of {", ".join(JOINS)}')
            elif j.get('kind') != 'none':
                why = refused_in('join', j['kind'], plan.get('floridness', 3), r, plan['rows'][: i - 1], song)
                if why:
                    bad.append(
                        f'{w}: {why}{_instead("join", plan.get("floridness", 3), r, plan["rows"][: i - 1], song)}'
                    )
        if r.get('piece') is not None and not isinstance(r['piece'], str):
            bad.append(f'{w}: piece is a name (not {r["piece"]!r})')
        elif r.get('piece') is not None and r['piece'] not in PIECES:
            bad.append(f'{w}: piece {r["piece"]!r} is none of {", ".join(PIECES)}')
        elif r.get('piece') is not None:
            band, whose = plan.get('floridness', 3), 'floridness'  # in new mode a piece that adds bars is freedom's
            if (
                new
                and r['piece'] in ADDED
                and isinstance(plan.get('settings'), dict)
                and isinstance(plan['settings'].get('freedom'), (int, float))
            ):
                band, whose = max(1, min(5, int(plan['settings']['freedom']))), 'settings.freedom'
                # freedom 4-5's fallback for a run that failed is judged where the bells' card verifies them, as extras
                # does
                if r['piece'] == 'bells_intro':
                    band = min(band, 3)
                # bars of the song's own are none added: a row without a tune plays the opening at any freedom
                if r['piece'] == 'idea_opening' and 'insert' not in r:
                    band = 5
            why = refused_in('piece', r['piece'], band, r, plan['rows'][: i - 1], song, not new)
            if why:
                bad.append(f'{w}: {why}{_instead("piece", band, r, plan["rows"][: i - 1], song, whose, not new)}')
        d = r.get('dyn')
        if (
            d is not None
            and not isinstance(d, (int, float, dict))
            or isinstance(d, bool)
            or _number(d)
            and not 1 <= d <= 127
        ):
            bad.append(f'{w}: dyn is a loudness from 1 to 127 or an object (not {d!r})')
        elif d is not None and not isinstance(d, (int, float)):
            names(f'{w}, dyn', d, {'from', 'to', 'shape', 'depth'})
            for k2 in ('from', 'to'):  # a loudness, 1 to 127 (a word was taken)
                if k2 in d and not (_number(d[k2]) and 1 <= d[k2] <= 127):
                    bad.append(f'{w}: dyn.{k2} is a loudness from 1 to 127 (not {d[k2]!r})')
            if 'depth' in d and not _number(d['depth']):
                bad.append(f'{w}: dyn.depth is a number (not {d["depth"]!r})')
            if not isinstance(d.get('shape', 'level'), str) or d.get('shape', 'level') not in SHAPES:
                bad.append(f'{w}: dyn shape {d["shape"]!r} is none of {", ".join(SHAPES)}')
        t = r.get('time')
        if t is not None:
            names(f'{w}, time', t if isinstance(t, dict) else {'?': 0}, {'feel', 'tempo', 'bpm', 'rit', 'accel'})
            for k2, lo, hi in (
                (('tempo', 0, 10), ('bpm', 0, 400), ('rit', 0, 0.9), ('accel', 0, 1)) if isinstance(t, dict) else ()
            ):
                # a rit or an accel slows
                if k2 in t and not (
                    _number(t[k2]) and (lo < t[k2] <= hi if k2 in ('tempo', 'bpm') else lo <= t[k2] <= hi)
                ):
                    # or speeds, never the other way (a rit of -0.5 sped a chorale past its card's limit)
                    bad.append(
                        f'{w}: time.{k2} is a number {"above" if k2 in ("tempo", "bpm") else "from"} {lo} {"up to" if k2 in ("tempo", "bpm") else "to"} '
                        f'{hi} (not {t[k2]!r})'
                    )
            if isinstance(t, dict) and t.get('feel') is not None and t['feel'] not in ('steady', 'free'):
                bad.append(f'{w}: time.feel is "steady" or "free" (not {t["feel"]!r})')
        if r.get('pedal') is not None and (not isinstance(r['pedal'], str) or r['pedal'] not in PEDALS):
            bad.append(f'{w}: pedal {r["pedal"]!r} is none of {", ".join(PEDALS)}')
        for m in _list(r.get('motif')):
            if not isinstance(m, dict):
                bad.append(f'{w}: a motif is an object (not {m!r})')
                continue
            names(f'{w}, motif', m, {'use', 'as', 'at', 'octave', 'off', 'transpose', 'times'})
            if not isinstance(m.get('use'), str) or not isinstance(m.get('as', 'low'), str):
                bad.append(f"{w}: a motif's use and as are names")
                continue
            if m.get('use') not in motifs_of(plan, r):
                bad.append(f'{w}: motif {m.get("use")!r} is not defined in the plan')
            if m.get('as', 'low') not in MOTIFS:
                bad.append(f'{w}: a motif is used as one of {", ".join(MOTIFS)}')
            for k2, ok, said in (
                ('octave', lambda v: _number(v) and v == int(v), 'a whole number of octaves'),
                ('transpose', lambda v: _number(v) and v == int(v), 'a whole number of semitones'),
                ('times', lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 1, 'a whole number from 1'),
                ('off', lambda v: _number(v) and -60 <= v <= 60, 'a loudness offset from -60 to 60'),
            ):
                if k2 in m and not ok(m[k2]):
                    bad.append(f'{w}: motif.{k2} is {said} (not {m[k2]!r})')
            if m.get('at') is not None and (not _place(m['at']) or _where(m['at'], r, plan['rows'][: i - 1], song)):
                bad.append(
                    f'{w}: motif.at is a place [bar, beat] in the row: {_where(m["at"], r, plan["rows"][: i - 1], song) or m["at"]}'
                )
        for k in _list(r.get('keep')):
            if not isinstance(k, dict):
                bad.append(f'{w}: a keep is an object (not {k!r})')
                continue
            names(f'{w}, keep', k, {'from', 'to', 'scope', 'why'})
            if not all(_place(k.get(e)) for e in ('from', 'to')):  # both ends, each [bar, beat]
                bad.append(
                    f'{w}: a keep has "from" and "to", each [bar, beat] (not {k.get("from")!r} to {k.get("to")!r})'
                )
            else:  # inside the row, its end at most the row's end
                for e in ('from', 'to'):
                    why = _where(k[e], r, plan['rows'][: i - 1], song, end=e == 'to')
                    if why:
                        bad.append(f'{w}: keep.{e} {k[e]}: {why}')
            if k.get('scope', 'all') not in ('tune', 'all'):
                bad.append(f'{w}: keep scope is "tune" or "all"')
        if r.get('does') is not None and (not isinstance(r['does'], str) or r['does'] not in DOES):
            bad.append(f'{w}: does {r["does"]!r} is none of {", ".join(DOES)}')
    return bad


def _list(x):
    return [] if x is None else x if isinstance(x, list) else [x]


def _dict(x, key):
    return {} if x is None else {key: x} if isinstance(x, str) else dict(x)


@dataclass
class Row:
    n: int
    spec: dict
    section: str
    first: int  # output bars, from 1
    last: int
    start: float  # output beats
    end: float
    src: int = None  # the song's first bar, or None for inserted bars
    energy: float = 0.5
    does: str = 'statement'
    key: str = 'C'
    tune: dict = field(default_factory=dict)
    left: dict = field(default_factory=dict)
    fill: dict = field(default_factory=dict)
    join: dict = field(default_factory=dict)
    dyn: dict = field(default_factory=dict)
    time: dict = field(default_factory=dict)
    pedal: str = 'harmony'
    piece: str = None
    motifs: list = field(default_factory=list)
    write: list = field(default_factory=list)
    scale: frozenset = None  # the pitch classes the row may add (its `scale`), or None: any step of its key


class Frame:
    """The song laid out by a plan. Beats are output beats; a tune note keeps its source id and the row it belongs to."""

    def __init__(self, song, plan):
        bad = problems(plan, song)
        if bad:
            raise PlanError('\n'.join(bad))
        if 'settings' in plan:  # new mode: a file played in, as it was meant
            from .parts import meant

            song = meant(song)
        self.song, self.plan = song, plan
        self.floridness = plan.get('floridness', 3)
        if 'settings' in plan:  # and the band carries the profile
            from .profile import from_settings

            self.floridness = from_settings(plan['settings'])
        self.seed = plan.get('seed', 1)
        self.rows, self.bars, self.chords, self.tune = [], [], [], []
        self.bass, self.second, self.kick, self.snare, self.keeps = [], [], [], [], []
        tempo, said = [], song.tempo[0][1]  # as laid; as the song has it at the end of the last row of its own
        at = 0.0
        energies = {s.id: s for s in song.sections}
        rows = plan['rows']
        for i, spec in enumerate(rows):
            inserted = 'insert' in spec
            sec = energies.get(spec.get('section'))
            if not inserted:
                a, b = song.bars[spec['from'] - 1].start, song.bars[spec['to'] - 1].end
                source = song.bars[spec['from'] - 1 : spec['to']]
                sec = sec or song.section_at(a)
            else:
                meter = (
                    spec.get('meter') or [song.bars[0].num, song.bars[0].den]
                    if not self.bars
                    else spec.get('meter') or [self.bars[-1].num, self.bars[-1].den]
                )
                from . import meter as metre  # the row's own groups, else the song's for that meter, else the default

                try:
                    sizes = metre.stated(
                        '+'.join(map(str, spec['groups']))
                        if isinstance(spec.get('groups'), list)
                        else spec.get('groups')
                    ) or getattr(song, 'meter_choice', {}).get(tuple(meter))
                    p, g = metre.layout(meter[0], meter[1], sizes) if sizes else pulses(*meter)
                except ValueError as e:  # a grouping that does not fill the row's bar
                    raise PlanError(f'row {i + 1}: {e}') from None
                even = (self.bars or song.bars)[
                    -1 if self.bars else 0
                ].straight  # as the bar before it, or the song's first
                source = [
                    Bar(0, 0, 4 * meter[0] / meter[1], meter[0], meter[1], p, g, even) for _ in range(spec['insert'])
                ]
            first = len(self.bars) + 1
            start = at
            for x in source:
                bar = Bar(len(self.bars) + 1, at, x.length, x.num, x.den, x.pulses, x.groups, x.straight)
                bar.src, bar.row = (x.n or None), i
                self.bars.append(bar)
                at += x.length
            end = at
            time = dict(spec.get('time') or {})
            factor = time.get('tempo', 1.0)
            if inserted:  # at the tempo before it, or at one of its own: a number, or a share of the song's there
                goes_on = tempo[-1][1] if tempo else song.tempo[0][1]
                tempo.append((start, float(time.get('bpm') or (said * factor if 'tempo' in time else goes_on))))
            else:
                inside = [(start, song.seconds.bpm(a))] + [
                    (start + t - a, v) for t, v in song.tempo if a + EPS < t < b - EPS
                ]
                tempo += [(t, round((time['bpm'] if 'bpm' in time else v * factor), 3)) for t, v in inside]
                said = inside[-1][1]
            row = Row(
                i,
                spec,
                spec.get('section') or (sec.id if sec else 'inserted'),
                first,
                len(self.bars),
                start,
                end,
                None if inserted else spec['from'],
                spec.get('energy', sec.energy if sec else 0.5),
                spec.get('does', 'statement'),
                key_of(song, spec, self.rows[-1].key if self.rows else None),
                _dict(spec.get('tune'), 'set'),
                _dict(spec.get('left'), 'fig'),
                _dict(spec.get('fill'), 'kinds'),
                _dict(spec.get('join'), 'kind'),
                {'from': spec['dyn'], 'to': spec['dyn']}
                if isinstance(spec.get('dyn'), (int, float))
                else dict(spec.get('dyn') or {}),
                time,
                spec.get('pedal'),
                spec.get('piece'),
                _list(spec.get('motif')),
                _list(spec.get('write')),
                steps_named(spec['scale']) if 'scale' in spec else None,
            )
            if isinstance(row.fill.get('kinds'), str):
                row.fill['kinds'] = [row.fill['kinds']]
            self.rows.append(row)
            for k in _list(spec.get('keep')):
                self.keeps.append((self._place(row, k['from']), self._place(row, k['to']), k.get('scope', 'all')))
            if inserted:
                self._insert(row, spec)
            else:
                follows = (
                    i + 1 < len(rows) and rows[i + 1].get('from') == spec['to'] + 1 and 'insert' not in rows[i + 1]
                )
                self._copy(row, a, b, follows)
        self.length = at
        self.dropped = []  # what the frame itself sets aside, as sentences (into the report's `missing`)
        for row in self.rows:
            kind = row.join.get('kind', 'none')
            # a stop-time row ends on its stop: no join is laid there
            if (
                row.piece == 'vamp'
                and kind not in ('none', 'breath', 'broaden')
                and any(s == 'all' and row.start - EPS <= x < row.end - EPS for x, y, s in self.keeps)
            ):
                self.dropped.append(f"bar {row.last}: no {kind} at the end of row {row.n + 1}: the band's stop ends it")
                row.join = {'kind': 'none', 'why': 'silence'}  # its outcome says why, a reason its card names
        self._pickups()
        self._mend_chords()
        merged = []
        for t, v in tempo:
            if merged and abs(merged[-1][1] - v) < 1e-9:
                continue
            merged.append((t, v))
        self.tempo = merged
        self.swing = swing.of(song.project['clock'].get('swing'), self.bars)
        self.seconds = Seconds(merged, self.swing)
        self.starts = [b.start for b in self.bars]
        self.colour = []
        if 'settings' in plan:  # new mode's harmony colour, off unless asked
            from .colour import apply

            self.colour = apply(self)

    # ---- laying out
    def motif(self, row, name=None):
        """A motif a row plays, the one named or the first it has: (where it begins and where it ends, in the song's beats,
        its notes there, the key they are in), or None. One that holds its notes plays those, whatever the tune is now."""
        found = motifs_of(self.plan, row.spec)
        spec = found.get(name) if name is not None else next(iter(found.values()), None)
        if spec is None:
            return None
        song = self.song
        a, b = (song._where(p[0], p[1] - 1) for p in (spec['from'], spec['to']))
        if spec.get('notes'):
            line = [Note(f'motif_{k}', '', a + t, d, pitch(q)) for k, (t, d, q) in enumerate(spec['notes'])]
        else:
            line = [n for n in song.tune if a - EPS <= n.on < b - EPS]
        return a, b, line, spec.get('key') or song.section_at(a).key

    def _place(self, row, place):
        """[bar, beat] of the song (beats in quarters from 1) as an output beat; in an inserted row, bars count from 1
        inside it."""
        bar, beat = place
        if row.src is None:
            return self.bars[row.first - 1 + int(bar) - 1].start + beat - 1
        return self.bars[row.first - 1].start + self.song._where(int(bar), beat - 1) - self.song.bars[row.src - 1].start

    def _copy(self, row, a, b, follows):
        s, d = self.song, row.start - a

        def cut(n):
            end = n.end if follows or n.end <= b + EPS else b
            return Note(n.id, n.part, round(n.on + d, 6), round(end - n.on, 6), n.pitch, n.vel)

        tune = chosen_tune(s, a, b, row.tune)
        if any(k in row.tune for k in ('part', 'phrases', 'notes')):
            spans = (
                [(a, b, row.tune['part'])]
                if row.tune.get('part')
                else [
                    (max(a, x), min(b, y), p)
                    for sec in s.sections
                    for x, y, p in s.leads[sec.id]
                    if x < b - EPS and y > a + EPS
                ]
            )
            if not tune and row.tune.get('set') != 'none':
                raise PlanError(
                    f'row {row.n + 1}: no note of {", ".join(sorted({p for _, _, p in spans})) or "any lead"} answers to the tune this row names'
                )
        for n in tune:
            if a - EPS <= n.on < b - EPS:
                m = cut(n)
                self.tune.append(TuneNote(f'{m.part}/{m.id}', m.part, m.on, m.dur, m.pitch, m.vel, row.n))
        for mine, theirs in ((self.bass, s.bass), (self.second, s.second)):
            mine += [cut(n) for n in theirs if a - EPS <= n.on < b - EPS]
        self.kick += [round(x + d, 4) for x in s.kick if a - EPS <= x < b - EPS]
        self.snare += [round(x + d, 4) for x in s.snare if a - EPS <= x < b - EPS]
        for c in s.chords:
            x, y = max(c.start, a), min(c.end, b)
            if y > x + EPS:
                self.chords.append(Chord(c.symbol, round(x + d, 6), round(y + d, 6), c.transposed))
                self.chords[-1].of = (c.start, c.end, x, y)  # the song's chord this is a piece of, and the piece
        # the song's stops, half a beat or longer (`Song._silences`): their share of this row, short as it may be where
        # a row's edge cuts one (a stop across the edge, a quarter beat each side, was dropped and filled); a sliver a
        # late note leaves is not
        for x, y in s.silences:
            x, y = max(x, a), min(y, b)
            if y > x + 0.1:
                self.keeps.append((round(x + d, 6), round(y + d, 6), 'all'))

    def _pickups(self):
        """Notes at a row's end that lead into the next row belong to it: they take its octave and its setting (not
        where the next row has no tune, another part's, or the tune in the left hand)."""
        for x, y in zip(self.rows, self.rows[1:]):
            if (
                x.src is None
                or y.src != x.spec['to'] + 1
                or x.tune.get('part') != y.tune.get('part')
                or y.tune.get('set') in ('none', 'left')
                or x.tune.get('set') in ('none',)
                or y.piece
                or x.piece
            ):
                continue
            first = next((n for n in self.tune if n.row == y.n), None)
            mine = [i for i, n in enumerate(self.tune) if n.row == x.n]
            if first is None or first.on > y.start + 0.1 or not mine:
                continue
            _, d = self.bars[x.last - 1].pulses[-1]
            # the last two pulses before the row, by their own lengths
            two = tail(self.bars, [b.start for b in self.bars], y.start, 2)
            m = pickup_count([self.tune[i] for i in mine], first, y.start, two, d)
            o = y.tune.get('octave')
            if (
                not m
                or _number(o)
                and o == int(o)
                and not all(21 <= self.tune[i].pitch + 12 * int(o) <= 108 for i in mine[len(mine) - m :])
            ):
                continue  # none, or the next row's octave would take it off the keyboard
            for i in mine[len(mine) - m :]:
                n = self.tune[i]
                self.tune[i] = TuneNote(n.id, n.part, n.on, n.dur, n.pitch, n.vel, y.n)

    def _insert(self, row, spec):
        """An inserted row's chords: "B7" or "E@1 B7@3 | E", one bar after another."""
        text = spec.get('chords') or ''
        bars = [x.split() for x in text.split('|')]
        last = None
        for k, bar in enumerate(self.bars[row.first - 1 : row.last]):
            items = bars[k] if k < len(bars) else []
            for item in items or ([last] if last and k else []):
                symbol, _, beat = item.partition('@')
                at = bar.start + (float(beat) - 1 if beat else 0.0)
                if self.chords and self.chords[-1].start > row.start - EPS and self.chords[-1].end > at:
                    self.chords[-1].end = at
                self.chords.append(Chord(symbol, at, bar.end))
                last = symbol

    def _mend_chords(self):
        out = []
        for c in sorted(self.chords, key=lambda c: c.start):
            if c.end <= c.start + EPS:
                continue
            if (
                out
                and out[-1].symbol == c.symbol
                and out[-1].transposed == c.transposed
                and abs(out[-1].end - c.start) < EPS
                and self.row_at(c.start) is self.row_at(out[-1].start)
            ):
                out[-1].end = c.end
                continue
            out.append(c)
        self.chords = out

    # ---- asking
    def row_at(self, beat):
        return next((r for r in self.rows if r.start - EPS <= beat < r.end - EPS), self.rows[-1])

    @property
    def tune_pitch(self):
        """{tune note id: its written pitch}: what the plan moved a tune note by is its pitch less this."""
        got = getattr(self, '_tune_pitch', None)
        if got is None:
            got = self._tune_pitch = {n.id: n.pitch for n in self.tune}
        return got

    def bar_at(self, beat):
        import bisect

        return self.bars[min(len(self.bars), max(1, bisect.bisect_right(self.starts, beat + EPS))) - 1]

    def chord_at(self, beat):
        import bisect

        i = bisect.bisect_right([c.start for c in self.chords], beat + EPS) - 1
        return self.chords[max(0, i)] if self.chords else None

    def chords_in(self, a, b):
        return [(max(a, c.start), min(b, c.end), c) for c in self.chords if c.end > a + EPS and c.start < b - EPS]

    def protected(self, a, b=None, scope='all'):
        """Whether [a, b) touches a protected place: a silence for everybody, or (scope 'tune') a note that should ring."""
        mine = [(x, y) for x, y, s in self.keeps if s == 'all' or s == scope]
        if b is None:
            return any(x - EPS <= a < y - EPS for x, y in mine)
        return any(a < y - EPS and b > x + EPS for x, y in mine)


@dataclass(frozen=True)
class TuneNote(Note):
    row: int = 0
