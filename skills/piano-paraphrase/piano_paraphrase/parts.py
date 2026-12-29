"""The song's parts, read. Reading only: nothing here changes what is played.

A part's notes in a span [a, b) of the song are read against the tune's notes there; every count names its denominator;
the first rule that holds decides.

    attacks      notes starting within 1 ms (by the song's tempo map) of an attack's first note join it; its pitch is its highest note
    coincidence  attacks matched one to one to the tune's attacks, the nearest within a 32nd, over all attacks
    octave share matched attacks at a signed interval that is a multiple of 12, over ALL attacks; third share: 3, 4, 8 or 9 mod 12
    poly         the mean of distinct pitches an attack
    repeat       bars on the commonest set of in-bar offsets, over the span's bars with an attack; shape: the same for the steps from each
                 bar's first attack, over bars with two attacks or more
    chord tones  notes on a tone of the chord sounding at their onset, over notes
    kept         over neighbouring bars both with attacks whose ordered chord sequences differ, the share in which the part's pitch classes in
                 order are the same; None below two such pairs

Rules: 1 no attack, silent; one to three, accents if one is matched, else punctuation. 2 the part `nominate_bass` names:
bass. 3 poly 2.0 or more: chords in a rhythm (repeat .5 or more over four bars or more), held chords (median note two
beats or longer), else comping. 4 coincidence .7 or more: doubling (octave share .6 or more), else a second line. 5
repeat .5 over four bars or more and shape .5 or more: a riff (kept .5 or more, or None) or a figuration. 6 repeat .5 over
four bars or more and chord tones .85 or more: figuration. 7 coincidence under .5: a line of its own. 8 between: the row's
four-bar windows are read one by one.

`record(song, plan)` writes new mode's records into a plan: `parts_sections`, every source section with each part read
over the whole section; and in every row of the song's bars, `parts.found`, its four-bar windows with each part's
reading, the bass, and the drums. An agent's `set` and the plug-in's `take` are kept; `played` and `left_out` belong to
the writing steps. Places are [bar, beat], the beat in quarters from 1, as the plan writes them."""

import bisect
import collections
import json
import statistics

NEAR = 0.125  # a 32nd, in quarters
KICK, SNARE = {35, 36}, {37, 38, 39, 40}  # song.py's sets, every path
TOMS, CRASH, TIME = {41, 43, 45, 47, 48, 50}, {49, 57}, {42, 44, 46, 51, 59}
LOWEST = 0.7  # the bass test
FAMILY = {
    'rock': 'broken',
    'wave': 'broken',
    'rush': 'broken',
    'pillar': 'broken',
    'alberti': 'broken',
    'nocturne': 'broken',
    'motor': 'broken',
    'bounce': 'bass and chord',
    'leap': 'bass and chord',
    'stride': 'bass and chord',
    'habanera': 'bass and chord',
    'montuno': 'bass and chord',
    'hemiola': 'bass and chord',
    'kit': 'bass and chord',
    'pulse': 'beat',
    'tremolo': 'beat',
    'deep_dyads': 'beat',
    'line': 'line',
    'march': 'line',
    'walking': 'line',
    'boogie': 'line',
    'pedal_line': 'line',
    'grow': 'broken',
    'grouped': 'bass and chord',
    'own_bass': 'line',
    'hold': 'still',
    'bells': 'still',
    'drone': 'still',
    'shell': 'still',
    'none': 'still',
}
VARIANT = {'bass and chord': 'drums', 'beat': 'drums', 'line': 'bass', 'broken': 'figuration', 'still': 'held chords'}
CARD = {
    'chords in a rhythm': 'comp',
    'comping': 'comp',
    'held chords': 'held',
    'doubling': 'double',
    'second line': 'second',
    'figuration': 'figure',
    'riff': 'riff',
    'a line of its own': 'counter',
    'accents': 'accent',
}
OF_FAMILY = {
    'double': 'double',
    'second': 'double',
    'accent': 'double',
    'comp': 'comp',
    'held': 'comp',
    'figure': 'comp',
    'riff': 'comp',
    'counter': 'counter',
}  # each card's checkbox; bass and drums apart


def performed(song):
    """Whether the song's file was played in, or its times humanised, rather than written: most of its onsets lie on no
    64th and no triplet 32nd of a quarter (within 3 thousandths of a quarter, a tick of the coarser files: onsets at
    random miss them four times in five, a written file's hardly ever), and they keep close to the sixteenths and
    eighth triplets all the same, each part's own lead taken off (`leads`): on average within half of the .049
    quarters onsets at random lie from them (a piece written in free time stays as written). Or most of the pitched
    parts' do: a band played in over straight drums."""
    if '_performed' not in song.__dict__:
        drums = {t['id'] for t in song.project['tracks'] if t.get('drums')}
        song._performed = False
        for group in (song.notes, {p: ns for p, ns in song.notes.items() if p not in drums}):
            ons = [n.on for ns in group.values() for n in ns]
            off = sum(1 for x in ons if min(abs(x * k - round(x * k)) / k for k in (16, 24)) > 0.003)
            song._off_beat = False
            if 2 * off > len(ons):
                lead = leads(song)
                far = statistics.fmean(
                    abs(n.on - lead[p] - straight(song, n.on - lead[p])) for p, ns in group.items() for n in ns
                )
                song._performed, song._off_beat = far < 0.024, far > 0.035
            if song._performed:
                break
    return song._performed


def off_beat(song):
    """Whether the notes of the song's file lie about its beats as if by chance: on no fine part of them, and about as far
    from the sixteenths and eighth triplets as onsets at random (`performed`). A recording turned into MIDI is often written
    so, at a set tempo whatever its own."""
    return not performed(song) and song.__dict__.get('_off_beat', False)


def leads(song):
    """{part: how far its onsets lie from their places as a whole, in quarters}: a mock-up's strings are written early
    for their slow attack (50 to 120 ms in the files this was found in). The shift, at most .15 either way, that
    leaves the part nearest to its places (200 notes asked at most); of two as near (.13 late is .12 early a sixteenth
    on) the earlier, as such files are."""
    if '_leads' not in song.__dict__:
        song._leads = {}
        for p, ns in song.notes.items():
            ons = [n.on for n in ns][:: max(1, len(ns) // 200)]
            far = (
                {
                    k: sum(abs(x - k / 100 - straight(song, x - k / 100)) for x in ons) / max(1, len(ons))
                    for k in range(-15, 16)
                }
                if ons
                else {0: 0.0}
            )
            best = min(far.values())
            song._leads[p] = (
                min((k for k, v in far.items() if v <= best + 0.002), key=lambda k: (k > 0, abs(k))) / 100
                if min(far[0], 0.5) > best + 0.002
                else 0.0
            )
    return song._leads


def straight(song, beat, by=(4, 3)):
    """The place of its bar nearest to an onset of a played-in file: a sixteenth or an eighth triplet, or what `by` cuts
    the quarter into."""
    bar = song.bars[bar_index(song, beat + 0.125)]  # a note just before the barline belongs to the next bar
    x = beat - bar.start
    return round(bar.start + min((round(x * k) / k for k in by), key=lambda y: (round(abs(y - x), 6), y * 4 % 1)), 6)


def place_meant(song, beat):
    """Where an onset of a played-in file was meant for: the sixteenth or eighth triplet within .06 quarters of it (30 ms
    at 120 a minute), the 32nd or sixteenth triplet within .035; a freer note keeps its own time."""
    for by, near in (((4, 3), 0.06), ((8, 6), 0.035)):
        at = straight(song, beat, by)
        if abs(at - beat) <= near and 0 <= at < song.length - 1e-6:
            return at
    return round(max(0.0, beat), 6)


def without_tail(song, tracks):
    """The clock and the sections of a file played in whose last bar holds nothing but the end of a note let go a moment
    late, that bar left out and the notes ended before it (six thousandths of a second made a whole bar more);
    nothing to change for any other."""
    last, notes = song.bars[-1], [n for t in tracks for n in t['notes']]
    if (
        len(song.bars) < 2
        or not notes
        or max(n['on'] + n['duration'] for n in notes) > last.start + 0.125
        or any(n['on'] >= last.start - 1e-6 for n in notes)
        or any(h.get('bar', 0) >= last.n for h in song.project.get('harmony') or [])
    ):
        return {}
    for t in tracks:
        t['notes'] = [{**n, 'duration': min(n['duration'], round(last.start - n['on'], 9))} for n in t['notes']]
    clock = {**song.project['clock'], 'bars': len(song.bars) - 1}
    if clock.get('meters'):
        clock['meters'] = [m for m in clock['meters'] if m[0] < last.n]
    secs = [dict(s) for s in song.project['sections']]
    secs[-1]['bars'] -= 1
    return {'clock': clock, 'sections': [s for s in secs if s['bars'] > 0]}


def meant(song):
    """The song new mode arranges: the song itself, or, of a file played in (`performed`), the song as it was meant,
    every part's notes at their places (`place_meant`, the part's own lead taken off), one key struck twice at one
    place once, and what the reader had found from the notes found again: the tune's part, where it chose it, and the
    chords where the file states none. The times a player gave the notes part a chord into strokes a few ms after one
    another: the tune's own chords gave its top note 10 ms and the rest to the note under it, a strummed guitar read
    as single notes, and a chord began a 32nd early with the strings. The piano version's timing is its own player's."""
    if not performed(song):
        return song
    if '_meant' not in song.__dict__:
        from . import midifile, recognise
        from .song import Song, no_tune

        lead, tracks = leads(song), []
        for t in song.project['tracks']:
            got = {}
            for n in song.notes[t['id']]:
                # no file starts before its first beat: an early part's first note is cut to it
                key = 0.0 if n.on < 0.02 else place_meant(song, n.on - lead[t['id']]), n.pitch
                if key not in got or n.dur > got[key]['duration']:
                    got[key] = {**song.raw[n.part, n.id], 'on': key[0], 'duration': n.dur}
            tracks.append({**t, 'notes': [got[k] for k in sorted(got)]})
        project, report, read = (
            {**song.project, 'tracks': tracks, **without_tail(song, tracks)},
            {},
            getattr(song, 'reading', None) or {},
        )
        # a chord part strummed by hand had read as one of single notes: as the tune, or, where the user names the tune,
        # as the bass
        if 'format' in read and any(t.get('role_source') == 'inferred' for t in tracks):
            chosen = 'tune_found' in song.project
            report['notes'] = [x for x in read.get('notes') or [] if midifile.FOUND not in x]
            midifile._roles(
                project,
                None,
                report,
                named=None if chosen else next((t for t in tracks if t.get('role') == 'melody'), None),
            )
        if {e.get('origin') for e in project.get('harmony_evidence') or []} - {'none'} == {'recognised'}:
            project.pop('harmony_evidence')
            project.update(harmony=[], clock={k: v for k, v in project['clock'].items() if k != 'found'})
            recognise.fill(project, report)
        new = Song(project, song.source, tune=song._tune)
        if not new.tune:  # the single notes the reader took for the tune were chords struck by hand
            raise no_tune(new)
        if read:
            new.reading = {**read, **report}
        new._performed, new.played_in, new.ornaments = False, True, song.ornaments
        song._meant = new
    return song._meant


def bar_index(song, beat):
    starts = [b.start for b in song.bars]
    return max(0, bisect.bisect_right(starts, beat + 1e-9) - 1)


def place(song, beat):
    """[bar, beat]: the bar's number and the beat in quarters from 1."""
    bar = song.bars[bar_index(song, beat)]
    return [bar.n, round(1 + beat - bar.start, 4)]


def chord_pcs(song, beat):
    c = next((c for c in song.chords if c.start - 1e-6 <= beat < c.end - 1e-6), None)
    return frozenset(c.pcs) if c else None


def cluster(song, notes):
    """{attack beat: [notes]}: notes starting within 1 ms (by the tempo map) of an attack's first note join it."""
    out, last = collections.OrderedDict(), None
    for n in sorted(notes, key=lambda n: (n.on, n.pitch)):
        if last is not None and song.seconds(n.on) - song.seconds(last) <= 0.001 + 1e-12:
            out[last].append(n)
        else:
            last = n.on
            out[last] = [n]
    return out


def chord_sequence(song, k):
    """The chords overlapping bar k (from 0), in order, by the song's chord timeline."""
    bar = song.bars[k]
    return tuple((c.symbol, c.transposed) for c in song.chords if c.start < bar.end - 1e-6 and c.end > bar.start + 1e-6)


def numbers(song, notes, tune, a, b, pairs=False):
    """The measures of one part in [a, b). Notes of no length sound nothing and are left out. `pairs`: also the matched
    attacks, as [the part's note id, the tune's part and note id, `part/id`] of their highest notes."""
    notes = [n for n in notes if n.dur > 0]
    tune = [n for n in tune if n.dur > 0]
    at = cluster(song, [n for n in notes if a - 1e-6 <= n.on < b - 1e-6])
    ons = sorted(at)
    t_at = cluster(song, [n for n in tune if a - 1e-6 <= n.on < b - 1e-6])
    t_ons = sorted(t_at)
    out = {'attacks': len(ons)}
    if not ons:
        return out
    used, matched, octave, third, links = set(), 0, 0, 0, []
    for on in ons:
        cands = [x for x in t_ons if abs(x - on) <= NEAR and x not in used]
        if not cands:
            continue
        x = min(cands, key=lambda x: abs(x - on))
        used.add(x)
        matched += 1
        mine, theirs = max(at[on], key=lambda n: n.pitch), max(t_at[x], key=lambda n: n.pitch)
        iv = mine.pitch - theirs.pitch
        octave += iv % 12 == 0
        third += iv % 12 in (3, 4, 8, 9)
        links.append([mine.id, f'{theirs.part}/{theirs.id}'])  # two leads may number their notes alike
    by_bar, shape = collections.defaultdict(set), collections.defaultdict(list)
    for on in ons:
        k = bar_index(song, on)
        by_bar[k].add(round(on - song.bars[k].start, 3))
        shape[k].append(max(n.pitch for n in at[on]))
    sets = collections.Counter(frozenset(v) for v in by_bar.values())
    shapes = collections.Counter(tuple(x - v[0] for x in v) for v in shape.values() if len(v) >= 2)
    pcs = {k: [p % 12 for p in v] for k, v in shape.items()}
    neighbours = [
        (k, k + 1) for k in sorted(by_bar) if k + 1 in by_bar and chord_sequence(song, k) != chord_sequence(song, k + 1)
    ]
    flat = [n for on in ons for n in at[on]]
    tones = sum(1 for n in flat if (chord_pcs(song, n.on) or frozenset()) and n.pitch % 12 in chord_pcs(song, n.on))
    out.update(
        {
            'coincidence': matched / len(ons),
            'octave': octave / len(ons),
            'third': third / len(ons),
            'poly': statistics.fmean(len({n.pitch for n in at[on]}) for on in ons),
            'repeat': sets.most_common(1)[0][1] / len(by_bar),
            'bars': len(by_bar),
            'shape': shapes.most_common(1)[0][1] / sum(shapes.values()) if shapes else 0.0,
            'chord_tones': tones / len(flat),
            'median_dur': statistics.median(n.dur for n in flat),
            'kept': (sum(1 for k, j in neighbours if pcs[k] == pcs[j]) / len(neighbours))
            if len(neighbours) >= 2
            else None,
            'matched_any': matched > 0,
        }
    )
    if pairs:
        out['matched'] = links
    return out


def classify(m, bass=False):
    """What a part does in a span, from `numbers`; `bass` is whether `nominate_bass` named this part for the span."""
    k = m['attacks']
    if k == 0:
        return 'silent'
    if k < 4:
        return 'accents' if m.get('matched_any') else 'punctuation'
    if bass:
        return 'bass'
    four = m['repeat'] >= 0.5 and m['bars'] >= 4
    if m['poly'] >= 2.0:
        if four:
            return 'chords in a rhythm'
        return 'held chords' if m['median_dur'] >= 2 else 'comping'
    if m['coincidence'] >= 0.7:
        return 'doubling' if m['octave'] >= 0.6 else 'second line'
    if four and m['shape'] >= 0.5:
        return 'riff' if m['kept'] is None or m['kept'] >= 0.5 else 'figuration'
    if four and m['chord_tones'] >= 0.85:
        return 'figuration'
    if m['coincidence'] < 0.5:
        return 'a line of its own'
    return 'between'


def lowest_attack_share(song, part_notes, all_notes, a, b):
    """The bass test's measure: attacks clustered by 1 ms, each at its LOWEST note (the bass's own pitch), against every
    pitched note sounding then (held notes included, the tune included)."""
    at = cluster(song, [n for n in part_notes if a - 1e-6 <= n.on < b - 1e-6 and n.dur > 0])
    if not at:
        return 0.0
    low = 0
    for on, ns in at.items():
        mine = min(n.pitch for n in ns)
        here = [n.pitch for n in all_notes if n.dur > 0 and n.on <= on + 1e-6 and n.on + n.dur > on + 1e-6]
        low += not here or mine <= min(here)
    return low / len(at)


def nominate_bass(song, project, tune_parts, tune_notes, a, b, override=None):
    """(part or None, why, its lowest share or None). Candidates are every pitched part but the span's tune parts, with
    four sounding attacks or more; each needs the lowest share .7. A bass role the file itself gives (`role_source`
    absent or 'file') is authored; a role a reader inferred, or none, must also not double the tune by rule 4. Ties:
    the higher share, then the file's order. An agent's override (a part, or 'none') wins."""
    if override is not None:
        return (None if override == 'none' else override), 'named in the plan', None
    pitched = [t for t in project['tracks'] if not t.get('drums')]
    own = song.notes
    everyone = [n for t in pitched for n in own.get(t['id'], [])]
    best = None
    for t in pitched:
        p = t['id']
        if p in tune_parts or p not in own:
            continue
        mine = [n for n in own[p] if a - 1e-6 <= n.on < b - 1e-6 and n.dur > 0]
        if len(cluster(song, mine)) < 4:
            continue
        share = lowest_attack_share(song, own[p], everyone, a, b)
        if share < LOWEST:
            continue
        authored = t.get('role') == 'bass' and t.get('role_source', 'file') == 'file'
        if not authored and tune_notes:
            m = numbers(song, own[p], tune_notes, a, b)
            if m.get('coincidence', 0) >= 0.7 and m.get('octave', 0) >= 0.6:
                continue
        if best is None or share > best[1] + 1e-9:
            best = (p, share, authored)
    if not best:
        return None, 'no part passes the bass test', None
    return (
        best[0],
        f'lowest at {best[1]:.0%} of its attacks' + ('' if best[2] else ", its role not the file's"),
        best[1],
    )


def drum_reading(song, drums, a, b):
    """(distinct kick times + distinct snare times as today's gate counts them, fill spans [(start, end)], hit places,
    kick places, snare places)."""
    here = [n for n in drums if a - 1e-6 <= n.on < b - 1e-6]
    kicks = sorted({round(n.on, 4) for n in here if n.pitch in KICK})
    snares = sorted({round(n.on, 4) for n in here if n.pitch in SNARE})
    fills, hits = [], []
    for k in range(bar_index(song, a), bar_index(song, b - 1e-3) + 1):
        bar = song.bars[k]
        dr = collections.defaultdict(set)
        for n in here:
            if bar.start - 1e-6 <= n.on < bar.end - 1e-6:
                dr[round(n.on - bar.start, 3)].add(n.pitch)
        strokes = sorted(on for on, ps in dr.items() if ps & (SNARE | TOMS) and on >= bar.length - 3 - 1e-6)
        run = []
        for on in reversed(strokes):
            if (run and run[-1] - on > 0.5 + 1e-6) or (not run and bar.length - on > 0.75 + 1e-6):
                break
            run.append(on)
        run = sorted(run)
        if len(run) >= 3 and (any(y - x < 0.3 for x, y in zip(run, run[1:])) or any(dr[on] & TOMS for on in run)):
            fills.append((bar.start + run[0], bar.end))
        timekeeping = any(ps & TIME for ps in dr.values())
        hits += [
            bar.start + on
            for on, ps in sorted(dr.items())
            if ps & KICK and ps & SNARE and (ps & CRASH or not timekeeping)
        ]
    return len(kicks) + len(snares), fills, hits, kicks, snares


def rest_segments(tune, a, b):
    """The tune's rests in [a, b): [(start, end)]."""
    spans = sorted((n.on, n.on + n.dur) for n in tune if n.on < b and n.on + n.dur > a)
    out, at = [], a
    for s, e in spans:
        if s > at + 1e-6:
            out.append((at, min(s, b)))
        at = max(at, e)
    if b > at + 1e-6:
        out.append((at, b))
    return out


def last_rhythm(song):
    """The rhythm the song's band last strikes together in, as places in quarters from the barline, the first at 0: of
    its last eight bars the last with two to five eighth places where two parts or more strike, and half as many as
    at its fullest (the kick, the snare and the crash are one part). None where no bar has one, as in a tune alone."""
    for bar in reversed(song.bars[-8:]):
        at = collections.defaultdict(set)
        for t in song.project['tracks']:
            for n in song.notes[t['id']]:
                x = round((n.on - bar.start) * 2) / 2
                if (
                    abs(n.on - bar.start - x) <= 0.07
                    and 0 <= x < bar.length - 1e-6
                    and (not t.get('drums') or n.pitch in KICK | SNARE | CRASH)
                ):
                    at[x].add('drums' if t.get('drums') else t['id'])
        most = max((len(v) for v in at.values()), default=0)
        strong = sorted(x for x, v in at.items() if len(v) >= max(2, 0.5 * most))
        if 2 <= len(strong) <= 5:
            return [x - strong[0] for x in strong]
    return None


def last_line(song):
    """Where the tune's last notes go: 'up' or 'down' where its last note lies two and a half semitones or more over or
    under the seven before it on average, else 'level'."""
    ps = [n.pitch for n in song.tune[-8:]]
    if len(ps) < 3:
        return 'level'
    d = ps[-1] - statistics.fmean(ps[:-1])
    return 'up' if d >= 2.5 else 'down' if d <= -2.5 else 'level'


def by_step(song):
    """Whether the tune goes by step: half of its moves or more (two quarters apart at most, the repeated notes left
    out) are a semitone or a tone."""
    moves = [
        abs(b.pitch - a.pitch) for a, b in zip(song.tune, song.tune[1:]) if b.on - a.on <= 2 and b.pitch != a.pitch
    ]
    return bool(moves) and 2 * sum(m <= 2 for m in moves) >= len(moves)


def windows(song, a, b):
    """[(start, end)] of the four-bar windows inside [a, b), the last one shorter; bars from the one holding a to the
    one holding the last beat before b."""
    first, last = bar_index(song, a), bar_index(song, b - 1e-3)
    return [(song.bars[w].start, min(b, song.bars[min(last, w + 3)].end)) for w in range(first, last + 1, 4)]


# the right hand's cards, each of a part read so the left hand's (`set.left`), one for the whole row
RIGHT = ('double', 'second', 'accent', 'comp', 'held', 'figure', 'riff', 'counter')
LEFTS = ('drums', 'bass', 'figure', 'held', 'quiet', 'under')
SETTABLE = (*RIGHT, 'hit', 'drum_fill', 'bass', 'left')


def _rounded(m):
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items() if k != 'matched_any'}


def read_span(song, tune, a, b, override=None, windowed=True):
    """One span read whole (a section, or a row): {'bass', 'bass_why', 'parts': {part: {'reading', numbers...}},
    'drums'}; where a part reads 'between' and `windowed`, its four-bar windows: {'reading': 'between', 'windows':
    [readings]}. Silent parts are left out."""
    project, own = song.project, song.notes
    tune_parts = {n.part for n in tune}
    bass, why, share = nominate_bass(song, project, tune_parts, tune, a, b, override)
    parts = {}
    for t in project['tracks']:
        p = t['id']
        if t.get('drums') or p in tune_parts or p not in own:
            continue
        m = numbers(song, own[p], tune, a, b, pairs=True)
        r = classify(m, bass=(p == bass))
        if r == 'silent':
            continue
        entry = {'reading': r, **_rounded({k: v for k, v in m.items() if k != 'matched'})}
        if r in ('doubling', 'accents'):
            entry['matched'] = m.get('matched', [])
        if p == bass:
            entry.update(
                tag=t.get('role'),
                source=t.get('role_source', 'file'),
                lowest=round(share, 3) if share is not None else None,
            )
        if r == 'between' and windowed:
            entry['windows'] = [
                classify(numbers(song, own[p], tune, x, y), bass=(p == bass)) for x, y in windows(song, a, b)
            ]
        parts[p] = entry
    drums = [n for t in project['tracks'] if t.get('drums') for n in own.get(t['id'], [])]
    out = {'bass': bass, 'bass_why': why, 'parts': parts}
    if drums:
        gate, fills, hits, kicks, snares = drum_reading(song, drums, a, b)
        out['drums'] = {
            'strokes': gate,
            'kick': [place(song, x) for x in kicks],
            'snare': [place(song, x) for x in snares],
            'fills': [[place(song, x), place(song, y)] for x, y in fills],
            'hits': [place(song, x) for x in hits],
        }
    return out


def _bass_of(entry):
    b = entry.get('bass') if isinstance(entry, dict) else None
    return b.get('part') if isinstance(b, dict) else None


def found(song, tune, a, b, set_=None):
    """A row's `found`: one entry a four-bar window, each part's reading there (the row's own where it decides, else the
    window's), the bass nominated over the row (an agent's `set.bass` wins, a window's own over the row's), and the
    window's drums. Kept on the song for the same span, tune and set (the planner's repairs ask again)."""
    set_ = set_ if isinstance(set_, dict) else {}
    key = (round(a, 6), round(b, 6), json.dumps(set_, sort_keys=True), tuple((n.part, n.id) for n in tune))
    cache = song.__dict__.setdefault('_parts_found', {})
    if key not in cache:
        cache[key] = _found(song, tune, a, b, set_)
    return json.loads(json.dumps(cache[key]))


def _found(song, tune, a, b, set_):
    whole = read_span(song, tune, a, b, _bass_of(set_))
    out = []
    for k, (x, y) in enumerate(windows(song, a, b)):
        mine = [n for n in tune if x - 1e-6 <= n.on < y - 1e-6]
        own = _bass_of((set_.get('windows') or {}).get(str(k + 1)))
        parts = {}
        if own is not None:  # a window's own bass: every part read in the window
            for p, e in whole['parts'].items():
                m = numbers(song, song.notes[p], tune, x, y, pairs=True)
                r = classify(m, bass=(p == own))
                if r != 'silent':
                    parts[p] = {
                        'reading': r,
                        'over': 'window',
                        **_rounded({q: v for q, v in m.items() if q != 'matched'}),
                        **({'matched': m.get('matched', [])} if r in ('doubling', 'accents') else {}),
                    }
        for p, e in ({} if own is not None else whole['parts']).items():
            if e['reading'] == 'between':
                m = numbers(song, song.notes[p], tune, x, y, pairs=True)
                r = classify(m, bass=(p == whole['bass']))
                if r == 'silent':
                    continue
                parts[p] = {
                    'reading': r,
                    'over': 'window',
                    **_rounded({q: v for q, v in m.items() if q != 'matched'}),
                    **({'matched': m.get('matched', [])} if r in ('doubling', 'accents') else {}),
                }
            else:
                parts[p] = {**{q: v for q, v in e.items() if q != 'windows'}, 'over': 'row'}
        entry = {
            'window': [place(song, x), place(song, y)],
            'tune': {'parts': sorted({n.part for n in mine}), 'notes': len(mine)},
            'bass': (None if own == 'none' else own) if own is not None else whole['bass'],
            'parts': parts,
        }
        drums = [n for t in song.project['tracks'] if t.get('drums') for n in song.notes.get(t['id'], [])]
        if drums:
            gate, fills, hits, kicks, snares = drum_reading(song, drums, x, y)
            entry['drums'] = {
                'strokes': gate,
                'kick': [place(song, z) for z in kicks],
                'snare': [place(song, z) for z in snares],
                'fills': [[place(song, u), place(song, v)] for u, v in fills],
                'hits': [place(song, z) for z in hits],
            }
        out.append(entry)
    return out


def supplied(r):
    """The checkboxes a section's reading can supply."""
    have = {OF_FAMILY[CARD[e['reading']]] for e in r['parts'].values() if e['reading'] in CARD}
    have |= {OF_FAMILY[CARD[w]] for e in r['parts'].values() for w in e.get('windows', []) if w in CARD}
    if r['bass']:
        have.add('bass')
    if (r.get('drums') or {}).get('strokes'):
        have.add('drums')
    return have


def families(song):
    """The checkboxes the song can supply, read over each section: {family: [the sections that have it]}."""
    out = collections.defaultdict(list)
    for s, r in sections(song):
        for f in supplied(r):
            out[f].append(s.id)
    return dict(out)


def sections(song):
    """[(section, its reading over the whole section)], the tune the song's own there; kept on the song."""
    if '_parts_sections' not in song.__dict__:
        out = []
        for s in song.sections:
            a, b = song.bars[s.first - 1].start, song.bars[s.last - 1].end
            tune = [n for n in song.tune if a - 1e-6 <= n.on < b - 1e-6]
            out.append((s, read_span(song, tune, a, b)))
        song._parts_sections = out
    return [(s, json.loads(json.dumps(r))) for s, r in song._parts_sections]


def frame_tune(song, plan):
    """{row index: the song's tune notes the row plays, as `Frame` lays them, pickups it owns included}."""
    from .plan import Frame

    f = Frame(song, json.loads(json.dumps(plan)))
    by_id = {(n.part, n.id): n for ns in song.notes.values() for n in ns}
    out = collections.defaultdict(list)
    for tn in f.tune:
        key = tn.part, tn.id[len(tn.part) + 1 :]  # (a part's name may hold a slash of its own: `Lead/Vox`)
        if key in by_id:
            out[tn.row].append(by_id[key])
    return dict(out)


def _words(r):
    bits = []
    for p, e in sorted(r['parts'].items()):
        how = (
            e['reading']
            if e['reading'] != 'between' or not e.get('windows')
            else 'by window ' + ', '.join(e['windows'])
        )
        bits.append(
            f'{p} {how}'
            + (f' (lowest at {e["lowest"]:.0%})' if e['reading'] == 'bass' and e.get('lowest') is not None else '')
        )
    d = r.get('drums')
    if d:
        bits.append(
            f'drums {d["strokes"]} kick and snare strokes, {len(d["fills"])} fill{"s" if len(d["fills"]) != 1 else ""}, '
            f'{len(d["hits"])} hit{"s" if len(d["hits"]) != 1 else ""}'
        )
    return '; '.join(bits) or 'no other part plays'


NAMED = {
    'double': 'double (a doubling or a second line)',
    'comp': 'comp (chords in a rhythm, held chords or a figuration)',
    'drums': 'drums',
    'bass': 'bass',
    'counter': 'counter (a line of its own)',
}  # each checkbox in words


def summary(arr):
    """The report's lines: one a source section, then one a row of the song's bars."""
    read = arr.get('parts_sections') or {}
    out = []
    band = any(x['parts'] or x.get('drums') for x in read.get('sections', []))
    if not band and 'design' in arr:
        return out  # a tune alone: no part to say anything of
    have = set().union(
        *(supplied(x) for x in read.get('sections', [])),
        *(supplied(w) for r in arr.get('rows', []) for w in (r.get('parts') or {}).get('found') or []),
    )
    # (a tune alone has no part to find)
    lack = [NAMED[f] for f in (arr.get('settings') or {}).get('parts', []) if f not in have] if band else []
    if lack:  # a family asked for that no section has
        out.append(f'parts: not found in this song: {", ".join(lack)}')
    out += [
        f'parts, section {x["section"]} (bars {x["bars"][0]}-{x["bars"][1]}): {_words(x)}'
        for x in read.get('sections', [])
    ]
    for r in arr.get('rows', []):
        rec = r.get('parts')
        if not rec:
            continue
        ws = rec.get('found', [])
        out.append(
            f'parts, row {r["n"] + 1} (bars {ws[0]["window"][0][0]}-{ws[-1]["window"][1][0] - (ws[-1]["window"][1][1] == 1)}): '
            + ' | '.join(f'window {k + 1}: {_words(w)}' for k, w in enumerate(ws))
            if ws
            else f'parts, row {r["n"] + 1}: no window'
        )
    return out


def taken_families(row):
    """The checkboxes of what a plan row's `take` took from the song (a lock keeps them)."""
    left = {
        'drums': 'drums',
        'bass': 'bass',
        'under': 'bass',
        'figure': 'comp',
        'held': 'comp',
        'quiet': 'comp',
        'unison riff': 'double',
    }
    out = set()
    for t in (row.get('parts') or {}).get('take') or [] if isinstance(row.get('parts'), dict) else []:
        for k in t if isinstance(t, dict) else ():
            if k in OF_FAMILY:
                out.add(OF_FAMILY[k])
            elif k in ('hit', 'drum_fill'):
                out.add('drums')
            elif k == 'left' and isinstance(t[k], dict) and t[k].get('variant') in left:
                out.add(left[t[k]['variant']])
    return sorted(out)


def set_problems(song, r, n_windows):
    """Why a row's `set` cannot stand (stale overrides): a field that is not a card, a part the song does not have or
    the card cannot take, a window the row does not have; each by name, with what to write instead (a name misplaced
    was passed over in silence, and the drums named for the bass were played as one)."""
    st = (r.get('parts') or {}).get('set')
    if st is None:
        return []
    if not isinstance(st, dict):
        return ['parts.set is an object']
    names = {t['id'] for t in song.project['tracks'] if not t.get('drums')}
    kits = {t['id'] for t in song.project['tracks'] if t.get('drums')}
    bad = []

    def one(where, d):
        for k, v in d.items():
            if k == 'windows' and where == 'set':
                continue
            if k in LEFTS and k not in SETTABLE:
                bad.append(
                    f'{where}: {k!r} is the left hand\'s: {{"left": {{"variant": "{k}"}}}} asks for it, {{"left": false}} leaves it out'
                    + (
                        ' (the drums\' hits and fills in the right hand are "hit" and "drum_fill")'
                        if k == 'drums'
                        else ''
                    )
                )
                continue
            if k not in SETTABLE:
                bad.append(f'{where}: no card or family is called {k!r} (they are {", ".join(SETTABLE)})')
                continue
            if k == 'left' and where != 'set':
                bad.append(
                    f'{where}.left: the left hand takes one part for the whole row: name it in `set` itself, not in a window'
                )
                continue
            if k == 'bass' and not isinstance(v, dict):
                bad.append(
                    f'{where}.bass is {{"part": <the part that is the bass there, or "none">}}; {{"left": false}} leaves the song\'s part out of '
                    'the left hand'
                )
                continue
            fields = ('variant', 'part') if k == 'left' else ('part',)
            if not (isinstance(v, dict) or v is False) or isinstance(v, dict) and set(v) - set(fields):
                bad.append(
                    f'{where}.{k} is '
                    + (
                        '{"variant": <one of ' + ', '.join(LEFTS) + '>, "part": <a part>}'
                        if k == 'left'
                        else '{"part": <a part>}'
                    )
                    + ', or false to leave it out'
                )
                continue
            if v is False:
                continue
            if k == 'left' and v.get('variant') is not None and v['variant'] not in LEFTS:
                bad.append(
                    f"{where}.left: no left hand of the song's parts is called {v['variant']!r} (they are {', '.join(LEFTS)})"
                )
                continue
            p = v.get('part')
            if p is None:
                continue
            drums = k in ('hit', 'drum_fill') or k == 'left' and v.get('variant') == 'drums'
            if p not in names | kits | ({'none'} if k == 'bass' else set()) | ({'drums'} if drums and kits else set()):
                bad.append(f'{where}.{k}: the song has no part {p!r} (its parts: {", ".join(sorted(names | kits))})')
            elif drums and (p in names - kits or p in kits and len(kits) > 1):
                bad.append(f'{where}.{k}: it takes the drums, all of them ("drums"), not {p!r}')
            elif not drums and p in kits:
                bad.append(f'{where}.{k}: {p!r} is the drums, which have no pitches to play')

    one('set', st)
    ws = st.get('windows', {})
    if not isinstance(ws, dict):
        bad.append('set.windows is an object of windows by number, "1" first')
    else:
        for w, d in ws.items():
            if not (isinstance(w, str) and w.isdigit() and 1 <= int(w) <= n_windows):
                bad.append(f'set.windows: the row has {n_windows} window{"s" if n_windows > 1 else ""}, not {w!r}')
            elif not isinstance(d, dict):
                bad.append(f'set.windows.{w} is an object')
            else:
                one(f'set.windows.{w}', d)
    return bad


SAID = {
    'double': 'a doubling',
    'second': 'a second line',
    'accent': 'accents',
    'comp': 'chords in a rhythm or comping',
    'held': 'held chords',
    'figure': 'a figuration',
    'riff': 'a riff',
    'counter': 'a line of its own',
}  # each card's readings in words


def unread(found_, st):
    """Why a part that a row's `set` names cannot be taken (a reading the song no longer has), over the windows it is
    named for: the card's reading is not the part's in any of them, or the part named for the bass or the left hand
    does not play there. By name, with what the part plays and the parts that are read so."""
    bad, st = [], st if isinstance(st, dict) else {}
    for where, d, ws in [('set', st, found_)] + [
        (f'set.windows.{k}', v, [found_[int(k) - 1]]) for k, v in sorted((st.get('windows') or {}).items())
    ]:
        for card, v in d.items():
            here = 'there' if where != 'set' else 'in this row'
            if card in ('hit', 'drum_fill'):  # a hit or a fill asked for where the drums play none
                key = 'hits' if card == 'hit' else 'fills'
                if isinstance(v, dict) and not any((w.get('drums') or {}).get(key) for w in ws):
                    bad.append(f'{where}.{card}: the drums play no {key[:-1]} {here}')
                continue
            p = v.get('part') if isinstance(v, dict) and card != 'windows' else None
            if p is None or p == 'none' or card == 'left' and v.get('variant') == 'drums':
                continue
            plays = list(dict.fromkeys(w['parts'][p]['reading'] for w in ws if p in w['parts']))
            if card in ('left', 'bass') and plays or any(CARD.get(x) == card for x in plays):
                continue
            what = ', '.join(plays) if plays else 'the tune' if any(p in w['tune']['parts'] for w in ws) else 'nothing'
            if card in ('left', 'bass'):
                bad.append(f'{where}.{card}: {p} plays {what} {here}')
                continue
            others = sorted({q for w in ws for q, e in w['parts'].items() if CARD.get(e['reading']) == card})
            mine = list(dict.fromkeys(CARD[x] for x in plays if x in CARD))
            bad.append(
                f'{where}.{card} takes {SAID[card]}; {p} plays {what} {here}'
                + (f' (its card: {", ".join(mine)})' if mine else '')
                + (f'; read so {here}: {", ".join(others)}' if others else f'; no part is read so {here}')
            )
    return bad


def asked(row):
    """The left hand and the runs a plan row names, every field of them: what its `take` was taken for (`for`), so that
    a later change of any is seen (with the figure's and the runs' names alone, a wave's new `rate` and runs of
    `amount` 0 changed nothing)."""
    left, fill = row.get('left'), row.get('fill')
    return json.loads(
        json.dumps(
            {
                'left': {'fig': left} if isinstance(left, str) else left,
                'fill': {'kinds': [fill]}
                if isinstance(fill, str)
                else {**fill, 'kinds': [fill['kinds']]}
                if isinstance(fill, dict) and isinstance(fill.get('kinds'), str)
                else fill,
            }
        )
    )


def as_written(row, rec):
    """`rec['set']` for a row someone wrote (`build`'s rows, a locked row): its left hand and its runs play as the row
    names them (SKILL.md: `build` plays every row as written). Where they are those the plug-in took the song's part
    for, the part comes back with them; where they were changed, or nothing was ever taken, the part stays out of
    that hand, unless `set` asks for it (a left hand changed to stride played the drums again)."""
    was, now = rec.get('for') if 'take' in rec else None, asked(row)
    told = dict(rec.get('set') or {})
    for field, card in (('left', 'left'), ('fill', 'drum_fill')):
        if card not in told and (not isinstance(was, dict) or was.get(field) != now[field]):
            told[card] = False
            if card == 'left':  # the planner's own repair was of the figure it chose
                rec.pop('thin', None)
    return told


def record(song, plan, tunes=None, written=()):
    """The plan with new mode's records refreshed: `parts_sections`, and in each row of the song's bars `parts` with its
    `found`, the agent's `set` and the plug-in's `take` kept. A row's tune is the frame's (`tunes`, else
    `frame_tune`), pickups included. `written`: the rows (from 0) someone wrote or locked, whose left hand and runs
    stand as they name them (`as_written`). A `set` that cannot stand is refused by name (ValueError)."""
    song = meant(song)
    frame_tune_ = tunes if tunes is not None else frame_tune(song, plan)
    out = dict(plan)
    out['parts_sections'] = {
        'schema': 'parts-1',
        **({'played_in': True} if getattr(song, 'played_in', False) else {}),
        'sections': [{'section': s.id, 'bars': [s.first, s.last], **r} for s, r in sections(song)],
    }
    rows = []
    for i, r in enumerate(plan['rows']):
        if (
            not isinstance(r, dict)
            or 'insert' in r
            or not isinstance(r.get('from'), int)
            or not isinstance(r.get('to'), int)
        ):
            rows.append(r)
            continue
        a, b = song.bars[r['from'] - 1].start, song.bars[r['to'] - 1].end
        tune = frame_tune_.get(i, [])
        old = r.get('parts') if isinstance(r.get('parts'), dict) else {}
        bad = set_problems(song, r, len(windows(song, a, b)))
        if bad:
            raise ValueError(f'row {i + 1}: ' + '; '.join(bad))
        if i in written:
            old = dict(old)
            told = as_written(r, old)
            old = {**old, 'set': told} if told else old
        rec = {'schema': 'parts-1', 'found': found(song, tune, a, b, old.get('set'))}
        bad = unread(rec['found'], old.get('set'))
        if bad:
            raise ValueError(f'row {i + 1}: ' + '; '.join(bad))
        for k in ('set', 'thin', 'take', 'for'):
            if k in old:
                rec[k] = old[k]
        rows.append({**r, 'parts': rec})
    out['rows'] = rows
    return out


def takes_back(plan, arr):
    """What each row took from the song's parts, as the arrangement played it, written back into the plan it returns:
    `take`, what it was taken `for`, `played` and `refused` (the return path; a row's record in the arrangement is
    the frame's copy)."""
    for x, r in zip(arr.get('rows', []), plan.get('rows', [])):
        if (
            isinstance(r, dict)
            and isinstance(r.get('parts'), dict)
            and isinstance(x.get('parts'), dict)
            and 'take' in x['parts']
        ):
            r['parts'] = {
                **{k: v for k, v in r['parts'].items() if k in ('schema', 'found', 'set', 'thin')},
                **{k: x['parts'][k] for k in ('take', 'for', 'played', 'refused') if k in x['parts']},
            }
    return plan
