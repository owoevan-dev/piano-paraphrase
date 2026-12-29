"""Which part has the tune, bar by bar, in a file that does not say: a MIDI file of a band, or a score of several parts
without words.

Every pitched part gets a score in every bar from plain measures of its notes over the bars beside it in which it plays on
(two to either side at most), and the tune is followed through the bars by the path with the highest sum. A change of part
costs something where the part that had the tune plays on, and nothing where it has stopped: a tune that goes from the
flute to the oboe and back is one tune. That a tune is found by such measures of each part (how single its notes are, its
height and its intervals, its loudness), measure by measure with a path through them, is the way of the literature on
melodies in MIDI files: Rizo et al. 2006 (ISMIR), Friberg & Ahlbäck 2009 (Journal of New Music Research 38), Jiang &
Dannenberg 2019 (SMC). The weights were fitted on 45 songs whose tune's part is known, our own, written out as plain MIDI
files without names: there it finds .91 of the tune (F1 over its notes), and as much of a tune handed at random to a
second player for one to eight bars at a time, at a bar line or inside a bar; fitted without a song, .90 of that song."""

import bisect
import collections
import itertools
import math
import re

# what each measure adds to a part's score in a bar, for 1 of its own unit
WEIGHTS = {
    'single': 1.8,  # the share of its strokes that are one note (`one_note`): a tune is a line, an accompaniment often chords
    'above': 1.6,  # how far its top line lies over the middle of all parts, in spreads of their heights (at most 2)
    'step': 2.2,  # the share of its moves that are a semitone or a whole tone: a tune walks, a broken chord leaps
    'again': -3.1,  # the share of its bars that repeat another of them note for note: a riff, a pattern
    'loud': 1.9,  # its loudness under the loudest part's, in twenties of MIDI velocity
    'rests': -2.4,  # the share of the time in which it is silent
}
BASE = 0.3
NOBODY = -1.0  # the score of "no part has the tune here"
SILENT = -2.0  # of a part in a bar in which it does not sound
ABSENT = -6.0  # of a part that has only chords, held or struck again, and is no line in the rest of the song either
HELD = 0.5  # strokes a beat: chords that come no oftener are held, and no tune
CHANGE = 2.5  # what a change of part costs where the one that had the tune plays on
TOGETHER = 0.04  # beats: notes struck this near are one stroke (a file played in)

# what a part is called that has the tune, may have it, or goes under it, and what its name adds to its score: words of the
# alphabet, whole, and words of the languages written without spaces
SAYS = (
    (
        -2.0,
        r'back(?:ing|ground|up)?|bgv?s?|bvs?|oohs?|aahs?|harmon(?:y|ies)|drone|fx|riser|noise',
        r'和聲|和声|合聲|合声|コーラス|코러스',
    ),
    (
        -1.0,
        r'pads?|chords?|rhythm|arp(?:eggios?)?|comp(?:ing)?|accomp(?:animent)?|left|lh|linke|gauche|izquierda|esquerda'
        r'|bass(?! (?:trombone|clarinet|flute|oboe|recorder|sax|saxophone|voice))',
        r'和弦|伴奏|貝斯|贝斯|低音|左手|コード|ベース|パッド|코드|반주|베이스|왼손',
    ),
    (
        3.0,
        r'melod(?:y|ies|ie|ia|ía)|mélodie|tune|theme|topline|vocals?|vox|voice|singer|lyrics|gesang|stimme|voz|voix|canto|chant',
        r'主旋律|旋律|主唱|人聲|人声|歌聲|歌声|メロディー?|主メロ|ボーカル|ヴォーカル|멜로디|선율|보컬|노래',
    ),
    (
        1.0,
        r'leads?|solo(?:ist)?|hook|right|rh|rechte|droite|derecha|direita',
        r'主奏|獨奏|独奏|右手|リード|ソロ|리드|솔로|오른손',
    ),
)


def said(name):
    """What a part's name adds to its score: the first kind of `SAYS` it holds a word of (a backing vocal is no vocal)."""
    words = re.sub(r'(?<=[a-zà-ÿ])(?=[A-Z])', ' ', str(name or ''))
    words = re.sub(r'[\W_\d]+', ' ', words).lower()
    for worth, latin, others in SAYS:
        if re.search(rf'(?<!\w)(?:{latin})(?!\w)', words) or re.search(others, words):
            return worth
    return 0.0


def strokes(notes):
    """[(onset, [(pitch, length, velocity)])] of one part, notes struck together as one."""
    out = []
    for on, dur, pitch, vel in sorted(notes):
        if out and on - out[-1][0] <= TOGETHER:
            out[-1][1].append((pitch, dur, vel))
        else:
            out.append((on, [(pitch, dur, vel)]))
    return out


def one_note(struck):
    """Whether what is struck together, [(pitch, ...)], is one note of a line: one key, or one with its octaves."""
    return len({pitch % 12 for pitch, *_ in struck}) == 1


def _mean(xs):
    return sum(xs) / len(xs)


def scores(parts, bars):
    """({part: [its score in each bar]}, {part: [whether it sounds there]}); `parts` is {name: [(onset, length, pitch,
    velocity)]}, `bars` [(start, end)]."""
    cells, sounds = {}, {}
    for p, notes in parts.items():
        row, on_here, k = [[] for _ in bars], [False] * len(bars), 0
        for on, struck in strokes(notes):
            while k + 1 < len(bars) and on >= bars[k][1] - 1e-6:
                k += 1
            row[k].append((on, struck))
            on_here[k] = True
            end, j = on + max(x[1] for x in struck), k + 1
            while j < len(bars) and end > bars[j][0] + (bars[j][1] - bars[j][0]) / 4:  # held well into the next bar
                on_here[j] = True
                j += 1
        cells[p], sounds[p] = row, on_here
    height = {p: [_mean([x[0] for _, s in c for x in s]) if c else None for c in row] for p, row in cells.items()}
    level = {p: [_mean([x[2] for _, s in c for x in s]) if c else None for c in row] for p, row in cells.items()}
    # a part that plays a line for most of the song has its tune in chords where it plays chords for a phrase
    lines = {p: _mean([one_note(s) for c in row for _, s in c] or [0]) >= 0.5 for p, row in cells.items()}
    out = {p: [] for p in parts}
    for k in range(len(bars)):
        first, last = max(0, k - 2), min(len(bars), k + 3) - 1
        here = [height[p][j] for p in parts for j in range(first, last + 1) if height[p][j] is not None]
        middle = _mean(here) if here else 60.0
        spread = math.sqrt(_mean([(x - middle) ** 2 for x in here])) + 4 if here else 8.0
        loudest = max((level[p][k] for p in parts if level[p][k] is not None), default=80.0)
        for p in parts:
            if not sounds[p][k]:
                out[p].append(SILENT)
                continue
            a = b = (
                k  # the bars beside this one in which it plays without a break: an answer of two bars is judged as such
            )
            while a > first and sounds[p][a - 1]:
                a -= 1
            while b < last and sounds[p][b + 1]:
                b += 1
            near = range(a, b + 1)
            beats = sum(bars[j][1] - bars[j][0] for j in near)
            mine = [s for j in near for s in cells[p][j]]
            single = sum(one_note(s) for _, s in mine) / len(mine) if mine else 0.0
            chords = single < 0.5 and not lines[p]
            if not mine or chords and len(mine) <= HELD * beats + 1e-6:
                out[p].append(ABSENT)
                continue
            # single notes held as long as chords, bar after bar under every other part: a bass (an answer of a bar is not)
            if len(near) >= 3 and len(mine) <= HELD * beats + 1e-6:
                low = [x[0] for q in parts if q != p for j in near for _, s in cells[q][j] for x in s]
                if low and max(x[0] for _, s in mine for x in s) < min(low):
                    out[p].append(ABSENT)
                    continue
            line = [max(x[0] for x in s) for _, s in mine]
            moves = [abs(a - b) for a, b in zip(line, line[1:])]
            if chords and len(moves) > 3 and sum(x > 0 for x in moves) < len(moves) / 3:
                out[p].append(ABSENT)  # chords struck again and again, whose top hardly moves: an accompaniment
                continue
            playing = [cells[p][j] for j in near if cells[p][j]]
            shapes = set()
            for j in near:
                if cells[p][j]:
                    low = min(x[0] for _, s in cells[p][j] for x in s)
                    shapes.add(
                        tuple((round(on - bars[j][0], 2), x[0] - low) for on, s in cells[p][j] for x in sorted(s))
                    )
            sung = sum(min(next(x[1] for x in s if x[0] == top), 8) for (_, s), top in zip(mine, line))
            got = {
                'single': single,
                'above': max(-2.0, min(2.0, (_mean(line) - middle) / spread)),
                'step': sum(1 <= x <= 2 for x in moves) / len(moves) if moves else 0.3,
                'again': 1 - len(shapes) / len(playing),
                'loud': (_mean([x[2] for _, s in mine for x in s]) - loudest) / 20,
                'rests': 1 - min(1.0, sung / beats),
            }
            out[p].append(BASE + sum(WEIGHTS[m] * v for m, v in got.items()))
    return out, sounds


def chords_alone(notes, bars):
    """Whether a part plays chords alone, held or struck again, in every bar it sounds in: no tune, though nothing else
    plays. `notes`: [(onset, length, pitch, velocity)]."""
    given, sounds = scores({0: notes}, bars)
    return all(x <= ABSENT for x, s in zip(given[0], sounds[0]) if s)


def carriers(parts, bars, names=None):
    """The part that has the tune in each bar, None where none has."""
    given, sounds = scores(parts, bars)
    states = [*parts, None]
    extra = {p: said((names or {}).get(p)) for p in parts}
    if len(set(extra.values())) < 2:  # every part is called so: the name is the song's, and tells nothing
        extra = dict.fromkeys(parts, 0.0)
    best, steps = [0.0] * len(states), []
    for k in range(len(bars)):
        now = [
            NOBODY if p is None else given[p][k] + (extra[p] if sounds[p][k] and given[p][k] > ABSENT else 0.0)
            for p in states
        ]
        leave = [CHANGE if p is not None and sounds[p][k] else 0.0 for p in states]
        top = max(range(len(states)), key=lambda i: best[i] - leave[i])
        came = [i if k == 0 or best[i] >= best[top] - leave[top] else top for i in range(len(states))]
        best = [best[j] - (leave[j] if j != i else 0.0) + now[i] for i, j in enumerate(came)]
        steps.append(came)
    i, out = max(range(len(states)), key=lambda i: best[i]), []
    for came in reversed(steps):
        out.append(states[i])
        i = came[i]
    out.reverse()
    # no bar is nobody's in which the part that leads beside it sounds: a tune that tolls on one note there is the tune
    for order in (range(1, len(out)), range(len(out) - 2, -1, -1)):
        beside = 1 if order.step < 0 else -1
        for k in order:
            p = out[k + beside]
            if out[k] is None and p is not None and sounds[p][k]:
                out[k] = p
    return out


def passes(old, new, bar, after):
    """Where in the two bars round a change (`bar` and `after`, each (start, end)) the tune passes from one part to
    another, each a list of onsets: the place at which the fewest notes are lost, the new part's before it and the old
    one's after it. A player who begins with an upbeat has the tune from the upbeat."""
    old = [on for on in old if bar[0] - 1e-6 <= on < after[1] - 1e-6]
    new = [on for on in new if bar[0] - 1e-6 <= on < after[1] - 1e-6]

    def lost(at):
        return sum(on > at - 1e-6 for on in old) + sum(on < at - 1e-6 for on in new)

    return min([after[0], *new], key=lambda at: (lost(at), abs(at - after[0])))


def spans(project, bars, among=None):
    """[[from, to, part]] in beats: which part of a project just read has the tune, from where to where; `among`: of
    these parts alone."""
    tracks = [t for t in project['tracks'] if t['notes'] and not t.get('drums') and (among is None or t['id'] in among)]

    def loud(t, n):
        told = (t.get('performance') or {}).get('notes') or {}
        return n.get('_velocity') or (told.get(n['id']) or {}).get('velocity') or 80

    parts = {t['id']: [(n['on'], n['duration'], n['pitch'], loud(t, n)) for n in t['notes']] for t in tracks}
    who = carriers(parts, bars, {t['id']: t.get('_name') or t['id'] for t in tracks})
    return pieces(who, parts, bars)


REST = 1.0  # beats: a rest of the part that has the tune, at least this long, may be filled by another
JOIN = 1.0  # beats: whose notes begin and end at most this far from where the tune stops and goes on
CLOSE = 9  # semitones: the first and the last of them at most this far from the tune's notes beside the rest (a sixth)
NEAR = 4.0  # beats: and which is silent wherever the tune's part sounds, this far either side of the rest
TOUCH = 0.25  # beats: of sounding together there, what a legato overlaps at most
UNDER = 3  # an accompaniment lies far under another voice in one of so many of its bars, or more


def leading(voices, bars):
    """The voice of a part that has the tune in each bar, by where the voices lie, and the one on top there: `voices`
    {name: [(onset, length, pitch, ...)]}, the first of two that are alike counting first; None in a bar where none has it.
    The voice that is on top, or alone, in most bars has the tune wherever it sounds (a second voice over it in some bars
    takes nothing from it), and where it rests another. A voice that lies more than a sixth under the top (`CLOSE`) in a
    third of its bars or more is an accompaniment, and nobody has the tune where it goes on alone. A voice lies as high as
    the top notes of its strokes in the bar on average, a note held into it counted. Of 90 old piano scores whose tune is
    marked (CREDITS.md), as MuseScore writes them down from MIDI, this takes .92 of the tune (F1 over its notes)."""
    starts, tops = [a for a, _ in bars], [{} for _ in bars]
    for v, notes in voices.items():
        for on, length, pitch, *_ in notes:
            k = max(0, bisect.bisect_right(starts, on + 1e-6) - 1)
            while k < len(bars) and starts[k] < on + length - 1e-6:
                strokes = tops[k].setdefault(v, {})
                strokes[round(on, 6)] = max(strokes.get(round(on, 6), 0), pitch)
                k += 1
    high = [{v: _mean(strokes.values()) for v, strokes in here.items()} for here in tops]
    top = [max(h, key=h.get, default=None) for h in high]
    leads, sounds = collections.Counter(top), collections.Counter(v for h in high for v in h)
    under = {v: [h[t] - h[v] for t, h in zip(top, high) if v in h and h[t] > h[v]] for v in voices}
    low = {v for v, gaps in under.items() if UNDER * len(gaps) >= sounds[v] and sum(gaps) > CLOSE * len(gaps)}
    if len(low) == len(voices):  # they cross, each far under another in its turn: the top one of each bar
        return top, top
    return [max((v for v in h if v not in low), key=lambda v: leads[v], default=None) for h in high], top


def fills(line, others):
    """Where the part with the tune rests and another one takes it: in each rest of `line` of a beat or more, the one part of
    `others` whose notes there are a run of single notes that begins and ends where the tune stops and goes on, a sixth
    at most from its notes beside the rest, and that is silent wherever `line` sounds near it: a tune passed to another
    player inside a bar and back, two singers by turns. A second such part makes the rest no one's. `line`: [(onset,
    length, pitch, ...)], `others` {name: such notes}; [(from, to, name, [the notes it plays there])]."""
    line = sorted(line)
    out, end = [], float('-inf')
    for k in range(len(line) - 1):
        end = max(end, line[k][0] + line[k][1])
        stop, go = end, line[k + 1][0]
        if go - stop < REST - 1e-6:
            continue
        found = []
        for name, notes in others.items():
            run = sorted(n for n in notes if stop - TOUCH - 1e-6 <= n[0] < go - 1e-6)
            struck = [s for _, s in strokes(run)]
            if not run or not all(map(one_note, struck)):
                continue
            if run[0][0] - stop > JOIN or go - (run[-1][0] + run[-1][1]) > JOIN:
                continue
            if abs(max(struck[0])[0] - line[k][2]) > CLOSE or abs(max(struck[-1])[0] - line[k + 1][2]) > CLOSE:
                continue
            lo, hi = stop - NEAR, go + NEAR
            theirs = [n for n in notes if n[0] < hi and n[0] + n[1] > lo]
            mine = [n for n in line if n[0] < hi and n[0] + n[1] > lo]
            if sum(max(0.0, min(a[0] + a[1], b[0] + b[1]) - max(a[0], b[0])) for a in mine for b in theirs) <= TOUCH:
                found.append((run[0][0], go, name, run))
        if len(found) == 1:
            out += found
    return out


HIGHER = 4  # semitones: a player who takes the tune over stands so much above where the same one accompanies
PLAIN = 2.5  # the score of a line that is a tune at any height: of left hands alone for four bars 7 in 100 reach it
RUN = 4  # bars: of a longer rest that does not as a whole, so many together that do


def tops(notes, bars):
    """In each bar the highest note of every stroke that begins there."""
    starts, line, out = [a for a, _ in bars], {}, [[] for _ in bars]
    for on, _, pitch, _ in notes:
        line[round(on, 6)] = max(pitch, line.get(round(on, 6), 0))
    for on, pitch in line.items():
        out[bisect.bisect_right(starts, on + 1e-6) - 1].append(pitch)
    return out


def by_turns(parts, bars, sung=False, among=None):
    """Players who lead by turns. `parts` {name: notes in time}: the tune's own, then the others, of whom these `among`
    them may take it (None: all). [[from, to, name]], who has the tune from where to where, and the bars, from 0, of two
    or more together in which the first rests and others go on without one.
    Another has it where the first rests for a bar or more: of several the one whose notes there read most like a tune
    (`carriers`). A first that is not `sung` has one other beside it, who has the tune too where that first for two bars
    or more only holds long notes under it while it moves twice as much. What the other plays there has to read as a tune
    and stand higher than where it accompanies the first (`HIGHER`), or be a tune beyond doubt (`PLAIN`). A shorter rest
    may be answered (`fills`).
    Of accompaniments left alone for two to eight bars this takes 19 in 100 for the tune (left hands of 90 old piano
    scores) and 7 in 100 (parts of 36 songs); of the same bars with the tune's line put into them it misses 3 and 14.
    With 45 songs' main tune sung and all their other parts beside it, it finds .89 of the 2,195 notes that others have
    of the tune while the singer rests, and takes none of the singer's; with the same piano scores as songs for a voice
    and a piano, .93 of what the piano plays of the tune between the voice's phrases."""
    first, *others = [p for p in parts if among is None or p in among or p == next(iter(parts))]
    given, top = scores(parts, bars)[0], leading(parts, bars)[1]
    starts, ends = [a for a, _ in bars], [b for _, b in bars]
    line = {p: tops(notes, bars) for p, notes in parts.items()}

    rests, stop = [], starts[0]
    for on, length, *_ in [*parts[first], (ends[-1], 0)]:
        whole = range(bisect.bisect_left(starts, stop - 1e-6), bisect.bisect_right(ends, on + 1e-6))
        rests.append([k for k in whole if any(line[q][k] for q in others)])
        stop = max(stop, on + length)
    passages = [ks for ks in rests if ks]
    if not sung:
        held, moves = line[first], line[others[0]]
        under = [top[k] == others[0] and len(held[k]) <= HELD * (b - a) + 1e-6 for k, (a, b) in enumerate(bars)]
        for only_holds, run in itertools.groupby(range(len(bars)), key=under.__getitem__):
            run = list(run)
            many, few = (sum(len(x[k]) for k in run) for x in (moves, held))
            if only_holds and len(run) > 1 and many >= 2 * max(len(run), few):
                passages.append(run)
    alone = {k for ks in passages for k in ks}
    accompanies = {
        q: [x for k in range(len(bars)) if line[first][k] and k not in alone for x in line[q][k]] for q in others
    }

    def leads(q, ks):
        there = [x for k in ks for x in line[q][k]]
        higher = there and (not accompanies[q] or _mean(there) >= _mean(accompanies[q]) + HIGHER)
        return _mean([given[q][k] for k in ks]) >= (0 if higher else PLAIN)

    led = {}
    for passage in passages:
        for q, ks in likeliest({q: parts[q] for q in others}, bars, passage):
            if leads(q, ks):
                led |= dict.fromkeys(ks, q)
                continue
            lone = {}
            for i, k in enumerate(ks):  # (a bar in which a note only rings on goes with the one before it)
                lone[k] = leads(q, [k]) if line[q][k] else i > 0 and lone[ks[i - 1]]
            for plain, run in itertools.groupby(ks, key=lone.__getitem__):
                run = list(run)
                if plain and len(run) >= RUN:
                    led |= dict.fromkeys(run, q)
    return handed(led, parts, bars), {k for ks in rests if len(ks) > 1 for k in ks} - set(led)


def likeliest(others, bars, passage):
    """[(part, [bars])]: who of `others` {name: notes} plays what reads most like a tune in the bars of `passage`, by what
    they play in it alone; one other has it all to itself."""
    if len(others) == 1:
        return [(next(iter(others)), passage)]
    here = [bars[k] for k in passage]
    inside = {q: [n for n in notes if any(a - 1e-6 <= n[0] < b - 1e-6 for a, b in here)] for q, notes in others.items()}
    who = carriers(inside, here)
    return [
        (q, [k for k, _ in run]) for q, run in itertools.groupby(zip(passage, who), key=lambda x: x[1]) if q is not None
    ]


def handed(led, parts, bars):
    """[[from, to, name]]: the bars `led` {bar: part} as passages of those parts, all else the first's. Each from where the
    first stops, so that an upbeat of the other's belongs to its phrase, to where it goes on; from one of the others to
    another as `passes` has it."""
    first, starts, ends = next(iter(parts)), [a for a, _ in bars], [b for _, b in bars]
    out, at = [], starts[0]
    for k in sorted(led):
        q, old = led[k], led.get(k - 1)
        if old is None:
            stop = max((n[0] + n[1] for n in parts[first] if n[0] < starts[k] - 1e-6), default=starts[0])
            start = max(at, min(starts[k], max(stop, starts[max(0, k - 1)])))
            out.append([at, start, first])
        elif old != q:
            start = passes([n[0] for n in parts[old]], [n[0] for n in parts[q]], bars[k - 1], bars[k])
            out[-1][1] = start
        if led.get(k + 1) != q:
            on = min((n[0] for n in parts[first] if n[0] > ends[k] - 1e-6), default=ends[-1])
            at = on if k + 1 < len(bars) and k + 1 not in led and on < ends[k + 1] else ends[k]
            out.append([start, at, q])
    return answered([*out, [at, ends[-1], first]], parts)


def pieces(who, parts, bars):
    """The path as spans of beats, a change of part where the one stops and the other begins, and where its part rests and
    another takes the tune (`fills`)."""
    out = []
    for k, ((start, end), p) in enumerate(zip(bars, who)):
        if p is None:
            continue
        if out and out[-1][2] == p and abs(out[-1][1] - start) < 1e-6:
            out[-1][1] = end
            continue
        if out and abs(out[-1][1] - start) < 1e-6:
            old, new = ([on for on, *_ in parts[x]] for x in (out[-1][2], p))
            start = passes(old, new, bars[k - 1], bars[k])
            out[-1][1] = start
        out.append([start, end, p])
    return answered(out, parts)


def answered(spans, parts):
    """`spans`, [(from, to, part)], cut where their part rests and another one takes the tune (`fills`)."""
    whole = []
    for a, b, p in spans:
        line = [n for n in parts[p] if a - 1e-6 <= n[0] < b - 1e-6]
        others = {q: [n for n in ns if a - 1e-6 <= n[0] < b - 1e-6] for q, ns in parts.items() if q != p}
        for x, y, q, _ in fills(line, others):
            whole += [[a, x, p], [x, y, q]]
            a = y
        whole.append([a, b, p])
    return [s for s in whole if s[1] > s[0] + 1e-6]
