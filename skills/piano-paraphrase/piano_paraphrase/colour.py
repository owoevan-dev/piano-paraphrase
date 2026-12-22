"""Harmony colour: off by default, on with `--colour=on`.

At most two cadences change, both in the section label with the most rows (ties: the later) and never the first time it
is played, which is as the song has it: the last cadence of its last occurrence that can take the change, and the last
such of an earlier one (with the last cadence alone six songs of six stayed as they were). A dominant (V or V7 going to
I) becomes its tritone substitute, IV going to I becomes minor iv, each with the tensions of it the tune asks for
(`WITH`); only where every tune note over the chord is one of the new chord's tones or written tensions, the chord has
no written slash bass, and the row is not locked. Where none can, nothing changes, and the record says why the last
could not. The original chord is kept beside the effective one (`original`), through the checks, the report and the
exports."""

from .chords import TONICS, Chord

FLAT = ('C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B')
DOMINANT = ('', '7', '9', '13', 'maj')
MAJOR = ('', 'maj', 'M', 'maj7', 'M7', '6', 'add9', 'maj9')
# the new chord, the plainest the tune allows: a substitute dominant's own tensions are 9, #11 and 13
WITH = {'dominant': ('7', '9', '7#11', '13'), 'subdominant': ('m', 'm6', 'm7', 'madd9', 'm9')}


def cadences(frame, rows):
    """[(index in frame.chords, 'dominant' | 'subdominant')] of the chords in these rows that go to their key's tonic."""
    out = []
    for r in rows:
        tonic = TONICS.get(r.key.rstrip('m'), 0) if isinstance(r.key, str) else 0
        mine = [(i, c) for i, c in enumerate(frame.chords) if r.start - 1e-6 <= c.start < r.end - 1e-6]
        for i, c in mine:
            # the next chord, in the next phrase too (a plan cut between G7 and C had no cadence)
            d = frame.chords[i + 1] if i + 1 < len(frame.chords) else None
            if d is None or d.root != tonic or abs(d.start - c.end) > 1e-6 or d.start > rows[-1].end - 1e-6:
                continue
            if c.root == (tonic + 7) % 12 and c.quality in DOMINANT:
                out.append((i, 'dominant'))
            elif c.root == (tonic + 5) % 12 and c.quality in MAJOR:
                out.append((i, 'subdominant'))
    return out


def apply(frame):
    """Change the chosen cadences in `frame.chords`; returns the records [{start, original, effective, made, why}]."""
    level = frame.floridness
    if not getattr(level, 'colour', False):
        return []
    song = frame.song
    label = {s.id: (s.label or s.id) for s in song.sections}
    rows = [r for r in frame.rows if r.src is not None and 'insert' not in r.spec and not r.spec.get('piece')]
    if not rows:
        return []
    count = {}
    for r in rows:
        name = label.get(r.section, r.section)
        count[name] = count.get(name, 0) + 1
    top = max(count.values())
    name = [r for r in rows if count[label.get(r.section, r.section)] == top][-1]
    name = label.get(name.section, name.section)
    # the label's occurrences: each section of it, its rows in a row (the same section again begins at its first bars
    # again)
    groups, prev = [], None
    for r in frame.rows:
        if r in rows and label.get(r.section, r.section) == name:
            if prev is not None and r.n == prev[0] + 1 and r.section == prev[1] and r.src > prev[2]:
                groups[-1].append(r)
            else:
                groups.append([r])
            prev = (r.n, r.section, r.src)

    def change(i, kind, g):
        """The cadence's record, and its new chord or None."""
        c = frame.chords[i]
        root = (c.root + 6) % 12 if kind == 'dominant' else c.root
        row = next((r for r in g if r.start - 1e-6 <= c.start < r.end - 1e-6), g[-1])
        tune = [n for n in frame.tune if n.on < c.end - 1e-6 and n.on + n.dur > c.start + 1e-6]
        news = [Chord(FLAT[root] + q, c.start, c.end) for q in WITH[kind]]
        new = next((x for x in news if all(n.pitch % 12 in x.pcs | x.tensions for n in tune)), None)
        why = (
            'a written slash bass'
            if c.bass != c.root
            else 'a locked row'
            if row.spec.get('lock')
            else None
            if new is not None
            else next(
                f'the tune note {n.pitch} is not a tone of {news[0].symbol} nor a tension it takes'
                for n in tune
                if all(n.pitch % 12 not in x.pcs | x.tensions for x in news) or n is tune[-1]
            )
        )
        record = {
            'start': c.start,
            'original': c.symbol,
            'effective': new.symbol if why is None else c.symbol,
            'made': why is None,
        }
        return ({**record, 'why': why}, None) if why is not None else (record, new)

    def last_that_can(found):
        """Of [(cadence, its rows)], the latest first: the first that can change; else the first asked, with why it
        cannot."""
        first = None
        for (i, kind), g in found:
            record, new = change(i, kind, g)
            if new is not None:
                return i, record, new
            first = first or (i, record, None)
        return first

    out = []
    if len(groups) > 1:  # (a section played once had its one cadence changed)
        for part in ([groups[-1]], groups[1:-1][::-1]):
            got = last_that_can([(x, g) for g in part for x in reversed(cadences(frame, g))])
            if got is None:
                continue
            i, record, new = got
            if new is not None:
                new.original, new.transposed = frame.chords[i].symbol, 0
                frame.chords[i] = new
            out.append(record)
    return out
