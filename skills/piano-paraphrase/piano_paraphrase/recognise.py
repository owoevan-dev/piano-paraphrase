"""Chords recognised from the notes of a file that states none (after Pardo and Birmingham 2002: segments scored against
templates). The variant was chosen on one measure fixed before the comparison (the agreement on root and kind pooled
over the 43 development songs with parts beside the tune: .788):

- segments: the bar's groups as found without chord symbols (the chord changes at weight 0, the fours included); nothing
  else cuts them;
- templates: triads, sevenths, ninths and sixths; the tune's notes count; the lowest sounding note weighs as the root
  (weight 1);
- score, in whole ticks (960 a quarter): the template notes' sounding time, minus the other notes', minus one segment's
  length for each template note that does not sound, plus the lowest note's time as the root; ties to the heavier root,
  then the smaller template;
- the lead over the best of another root or kind, exact; a segment is unsure when twice its lead is under its length.

The music uses one list of chords, equal neighbours merged, each lasting until the next; the evidence beside it keeps
every segment's time, its sounding spans, its lead and whether it is unsure, and the gaps where nothing sounds."""

from fractions import Fraction

from . import meter
from .chords import QUALITY, TOKEN

TEMPLATES = ['', 'm', 'dim', 'aug', 'sus4', '7', 'maj7', 'm7', 'm7b5', 'dim7', '6', '9', 'maj9', 'm9', '7sus4']
# the grouping evidence a file without chord symbols has
HIDDEN = {'bass': 1.0, 'kick': 1.0, 'snare': 0.0, 'chord': 0.0, 'tune': 0.5}
TICK = 960
ROOT = 'C C# D Eb E F F# G G# A Bb B'.split()


def kind(tokens):
    t = set(tokens)
    if '3' in t and '#5' in t and 'b7' not in t:
        return 'aug'
    if '3' in t and 'b7' in t:
        return 'dominant'
    if '3' in t:
        return 'major'
    if 'b3' in t and 'b5' in t and 'b7' in t:
        return 'half-diminished'
    if 'b3' in t and 'b5' in t:
        return 'diminished'
    if 'b3' in t:
        return 'minor'
    if '4' in t or '2' in t:
        return 'suspended'
    return 'fifth'


def template_pcs(root, quality):
    return frozenset((root + TOKEN[x][0]) % 12 for x in QUALITY[quality])


def tick(t):
    return int(round(t * TICK))


def weights(notes, a, b):
    """(ticks each pitch class sounds in [a, b), ticks it is the lowest sounding note, the segment's ticks): whole
    numbers."""
    a, b = tick(a), tick(b)
    w, low = [0] * 12, [0] * 12
    spans = [(max(a, tick(n.on)), min(b, tick(n.end)), n.pitch) for n in notes]
    spans = [x for x in spans if x[1] > x[0]]
    for x, y, p in spans:
        w[p % 12] += y - x
    cuts = sorted({a, b} | {x for x, _, _ in spans} | {y for _, y, _ in spans})
    for x, y in zip(cuts, cuts[1:]):
        here = [p for s, e, p in spans if s <= x and e >= y]
        if here:
            low[min(here) % 12] += y - x
    return w, low, b - a


def scored(wl):
    w, low, length = wl
    out = []
    for root in range(12):
        for q in TEMPLATES:
            pcs = template_pcs(root, q)
            s = (
                sum(w[p] for p in pcs)
                - sum(w[p] for p in range(12) if p not in pcs)
                - length * sum(1 for p in pcs if w[p] == 0)
                + low[root]
            )
            out.append((s, w[root], -len(pcs), -root, q))
    out.sort(reverse=True)
    return out


def best(wl):
    """(root, quality, lead as an exact fraction of the segment, unsure)."""
    ranked = scored(wl)
    top = ranked[0]
    other = next((x for x in ranked[1:] if (-x[3], kind(QUALITY[x[4]])) != (-top[3], kind(QUALITY[top[4]]))), None)
    gap = top[0] - other[0] if other else 99 * wl[2]
    return -top[3], top[4], Fraction(gap, wl[2]), 2 * gap < wl[2]


def sounding(notes, a, b):
    spans = sorted((max(a, n.on), min(b, n.end)) for n in notes if min(b, n.end) - max(a, n.on) > 1e-6)
    out = []
    for x, y in spans:
        if out and x <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], y)
        else:
            out.append([x, y])
    return [[round(x, 6), round(y, 6)] for x, y in out]


def segments(song, found):
    """The bars' groups: as the input states them, bar by bar or for their meter, else as found without chord symbols (a
    stated 2+3 was split 3+2)."""
    clock = song.project['clock']
    by_bar = {int(k): meter.stated(v) for k, v in (clock.get('bar_groups') or {}).items()}
    said = {k: meter.stated(v) for k, v in (clock.get('groups') or {}).items()}
    for bar in song.bars:
        sec = song.section_at(bar.start).id
        sizes = (
            by_bar.get(bar.n)
            or said.get(f'{bar.num}/{bar.den}')
            or found.get((sec, bar.num, bar.den))
            or meter.default(bar.num, bar.den)
        )
        pulses, groups = meter.layout(bar.num, bar.den, sizes)
        edges = [bar.start + pulses[g[0]][0] for g in groups] + [bar.end]
        for a, b in zip(edges, edges[1:]):
            yield a, b


def recognise(song):
    """(harmony rows, evidence, groupings found) of a song whose project states no chords. `song` is a Song of the
    project without harmony."""
    found = meter.find(song, HIDDEN)[0]
    drums = {t['id'] for t in song.project['tracks'] if t.get('drums')}
    notes = [n for part, ns in song.notes.items() if part not in drums for n in ns]
    evidence, chords = [], []
    for a, b in segments(song, found):
        wl = weights(notes, a, b)
        if sum(wl[0]) == 0:
            evidence.append({'from': round(a, 6), 'to': round(b, 6), 'origin': 'none'})
            continue
        root, q, lead, unsure = best(wl)
        sym = ROOT[root] + q
        evidence.append(
            {
                'from': round(a, 6),
                'to': round(b, 6),
                'origin': 'recognised',
                'symbol': sym,
                'lead': round(float(lead), 6),
                'unsure': unsure,
                'sounding': sounding(notes, a, b),
            }
        )
        if not chords or chords[-1][1] != sym:
            chords.append((a, sym))
    rows = []
    for a, sym in chords:
        bar = song.bar_at(a)
        beat = round(a - bar.start, 6)
        rows.append({'bar': bar.n, 'symbol': sym, **({'beat': beat} if beat > 1e-9 else {})})
    return rows, evidence, found


def alone(notes):
    """Whether a part is one line: two keys or more are down for less than a tenth of the time it sounds. (A piano on one
    track has its chords under its tune, struck together or not.)"""
    turns = sorted([(n['on'], 1) for n in notes] + [(n['on'] + n['duration'], -1) for n in notes])
    down, one, more, last = 0, 0.0, 0.0, 0.0
    for at, turn in turns:
        one += (at - last) * (down > 0)
        more += (at - last) * (down > 1)
        down, last = down + turn, at
    return more < 0.1 * max(1e-9, one)


def fill(project, report):
    """A project read from a file with no chords stated: the groupings found without them, then the chords recognised on
    those groups (kept in the project's clock as `found`, and the evidence as `harmony_evidence`); a tune alone gets
    none and the report says "no chords"."""
    from .song import Song

    pitched = [t for t in project['tracks'] if t['notes'] and t.get('role') != 'drums']
    if all(t.get('role') == 'melody' and alone(t['notes']) for t in pitched):
        streams = '; '.join(
            f'{s["track"]}:{s["kind"]}, {s["texts"]} texts read as {s["reads as"]}'
            for s in report.get('text streams') or []
        )
        report['no chords'] = (
            (
                f'the file has a tune alone, and none of its text streams was taken for chords ({streams}): name the one that holds them '
                'with --chords=TRACK:KIND, or add chord symbols'
                if streams
                else 'the file has a tune alone and no chord symbols: add chord symbols'
            )
            + ' (MusicXML <harmony>, or in MIDI a track named "chords" with a text event a chord) or the parts that play them'
        )
        return
    song = Song(project, need_chords=False)
    rows, evidence, found = recognise(song)
    project['harmony'] = rows
    project['clock']['found'] = [[s, n, d, list(z)] for (s, n, d), z in sorted(found.items())]
    project['harmony_evidence'] = evidence
    report['chords recognised'] = {
        'segments': sum(1 for e in evidence if e['origin'] == 'recognised'),
        'unsure': sum(1 for e in evidence if e.get('unsure')),
        'silent': sum(1 for e in evidence if e['origin'] == 'none'),  # segments with no note: no gap inside one
    }
