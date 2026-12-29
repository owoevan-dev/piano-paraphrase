"""What is read from a song: clock, tune, harmony, bass, second lines, the drums' kick and snare, the band's silences,
how strong each section is.

The project format counts in several ways: a section's `start_bar` and a chord's `beat` from 0, a chord's `bar` and a
lead span's bars and beats from 1. Here every place is a beat (quarter notes) from the start of the song, and bars are
numbered from 1; the conversions are in `Song._where` and nowhere else."""

import bisect
import collections
import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import swing
from .chords import Chord, find_collection

KICK, SNARE = {35, 36}, {37, 38, 39, 40}
EPS = 1e-6


@dataclass(frozen=True)
class Note:
    id: str
    part: str
    on: float
    dur: float
    pitch: int
    vel: int = 80

    @property
    def end(self):
        return self.on + self.dur


@dataclass
class Bar:
    n: int
    start: float
    length: float
    num: int
    den: int
    pulses: list = field(default_factory=list)  # [(offset in the bar, length)]
    groups: list = field(default_factory=list)  # [[pulse numbers]]
    straight: bool = False  # even in a song that swings

    @property
    def end(self):
        return self.start + self.length

    @property
    def compound(self):
        return any(abs(d - round(d)) > EPS for _, d in self.pulses)

    @property
    def mixed(self):
        """Pulses of more than one length (7/8 as 2+2+3)."""
        return len({round(d, 6) for _, d in self.pulses}) > 1


def pulses(num, den):
    """The beats of a bar as they are felt, and how they group: 4/4 four quarters in two pairs, 12/8 four dotted
    quarters, 7/8 two, two and three eighths."""
    unit = 4 / den
    if den >= 8 and num % 3 == 0:
        lengths = [3 * unit] * (num // 3)
    elif den >= 8:
        parts, left = [], num
        while left > 4:
            parts, left = parts + [2 if num % 3 == 1 else 3], left - (2 if num % 3 == 1 else 3)
        lengths = [x * unit for x in parts + ([2, 2] if left == 4 else [left] if left else [])]
    else:
        lengths = [1.0] * int(num * unit)
    out, at = [], 0.0
    for d in lengths:
        out.append((at, d))
        at += d
    n = len(out)
    sizes = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [2, 2, 3], 8: [2, 2, 2, 2]}.get(n) or [2] * (
        n // 2 - n % 2
    ) + [3] * (n % 2)
    groups, i = [], 0
    for s in sizes:
        groups.append(list(range(i, i + s)))
        i += s
    return out, groups


def tail(bars, starts, at, k):
    """The span of the last `k` pulses before `at`, each by its own length (a pickup's or a join's reach); at a barline,
    the bar before it."""
    got, j = [], bisect.bisect_right(starts, at - 1e-9) - 1
    while j >= 0 and len(got) < k:
        bar = bars[j]
        for o, d in reversed(bar.pulses):
            s = bar.start + o
            if s < at - EPS and len(got) < k:
                got.append(min(d, at - s))
        j -= 1
    return sum(got)


def bars_of(clock):
    changes = {int(b): m for b, m in (clock.get('meters') or [])}
    meter, at, out = clock.get('meter', [4, 4]), 0.0, []
    straight = set((clock.get('swing') or {}).get('straight', ()))
    for n in range(1, clock['bars'] + 1):
        meter = changes.get(n, meter)
        p, g = pulses(*meter)
        length = 4 * meter[0] / meter[1]
        out.append(Bar(n, at, length, meter[0], meter[1], p, g, n in straight))
        at += length
    return out


def stated_bars(clock):
    """The clock's bars in the groupings it states (`groups`, `bar_groups`); one that does not fit its bar is refused
    later, where the song is read."""
    from . import meter

    bars, by_meter, by_bar = bars_of(clock), clock.get('groups') or {}, clock.get('bar_groups') or {}
    for bar in bars:
        said = by_bar.get(str(bar.n)) or by_meter.get(f'{bar.num}/{bar.den}')
        try:
            if said and meter.stated(said):
                bar.pulses, bar.groups = meter.layout(bar.num, bar.den, meter.stated(said))
        except ValueError:
            pass
    return bars


@dataclass
class Section:
    id: str
    first: int
    last: int
    intent: str = ''
    energy: float = 0.5
    key: str = 'C'
    feel: str = ''
    label: str = ''  # the name the input gives it, which another section may share


class Seconds:
    """Beats to seconds by a step map of tempi, and back. With a `swing` the beats are the written ones: each is moved to
    where it is played first."""

    def __init__(self, tempo, swing=None):
        self.swing = swing
        self.tempo = [(float(b), float(v)) for b, v in tempo]
        self.beats = [b for b, _ in self.tempo]
        self.at = [0.0]
        for (a, x), (b, _) in zip(self.tempo, self.tempo[1:]):
            self.at.append(self.at[-1] + (b - a) * 60 / x)

    def __call__(self, beat):
        if self.swing is not None:
            beat = self.swing(beat)
        i = max(0, bisect.bisect_right(self.beats, beat + 1e-9) - 1)
        return self.at[i] + (beat - self.beats[i]) * 60 / self.tempo[i][1]

    def beat(self, sec):
        i = max(0, bisect.bisect_right(self.at, sec + 1e-12) - 1)
        beat = self.beats[i] + (sec - self.at[i]) * self.tempo[i][1] / 60
        return beat if self.swing is None else self.swing.back(beat)

    def bpm(self, beat):
        return self.tempo[max(0, bisect.bisect_right(self.beats, beat + 1e-9) - 1)][1]


def clock_of(arr):
    """The seconds of an arrangement's beats, as it is played."""
    return Seconds([tuple(t) for t in arr['tempo']], swing.of(arr.get('swing'), arr.get('bars')))


LABEL = re.compile(r'^(tune|melody|lead|theme|sung|cantabile|line)\b', re.I)


A_LINE = 0.03  # a part that strikes two keys at once at fewer of its strokes is a line, a key or two caught with it
GRIPS = 1 / 8  # and at fewer than this a line with a grip here and there
DIP = 7  # semitones: how far under both its neighbours a stroke of such a line may be the thumb's bass
FAR = 14  # and how far under both the tune's notes beside it a chord lies that is struck while the tune rests
SOFTER = 12  # and the lower of two registers played this much softer (MIDI velocity) is an accompaniment's


def under(note, held):
    """Whether half of a note or more lies beside one that was struck before it and sounds on: a key struck while another
    is held. (A player's legato holds a key into the next one, which then sounds on alone.)"""
    long = max(1e-6, note.end - note.on)
    return any(min(e, note.end) - note.on >= 0.5 * long for e in held)


WITH = 0.75  # of its length: a note that sounds this much of it while the tune's notes sound on is played with them


def played_with(note, tune):
    """Whether a note is struck with one of the tune's notes, or sounds WITH of its length or more while they sound on:
    the accompaniment on the beats between, a doubling, a key held under them. A player's legato holds a key only a
    little into the next one, which then sounds on alone."""
    if any(abs(m.on - note.on) < EPS for m in tune):
        return True
    long, covered, reach = max(1e-6, note.end - note.on), 0.0, note.on
    for a, b in sorted((max(m.on, note.on), min(m.end, note.end)) for m in tune if m.on < note.end and m.end > note.on):
        a = max(a, reach)
        if b > a:
            covered, reach = covered + b - a, b
    return covered >= WITH * long - 1e-9


def strokes(notes):
    """[(onset, [its notes, the highest first])]."""
    at = collections.defaultdict(list)
    for n in notes:
        at[round(n.on, 4)].append(n)
    return [(on, sorted(at[on], key=lambda n: -n.pitch)) for on in sorted(at)]


SHORTEST = 0.06  # seconds: what sounds for less is no note of its own, to the hand or to the ear
FLICKS = 3  # strokes: a longer row of such notes is a run, no ornament
# the General MIDI programs of what is bowed (a fiddle's too, 110), sung (52 to 54) or blown
BOWED_OR_BLOWN = {*range(40, 45), *range(48, 55), *range(56, 80), 109, 110, 111}


def on_the_beat(begins, on):
    """Whether an ornament takes its note's place and the note comes late, as notation programs play a mordent; else it
    comes before the note's place, as most are played. The coarsest division of the quarter that only one of the two
    falls on decides (both counted from the bar's start)."""
    for parts in (1, 2, 3, 4, 6, 8):
        first, note = (abs(x - round(x * parts) / parts) < 0.01 for x in (begins, on))
        if first != note:
            return first
    return False


def without_ornaments(notes, sec, bar_at):
    """The notes of an instrument that is BOWED_OR_BLOWN without its own ornaments, and these: up to FLICKS strokes in a
    row, each under SHORTEST, straight before a note that is not. A whistle's cut and a fiddle's roll are how such an
    instrument begins a note, their pitch hardly heard (G. Larsen, "Ornamentation and Its Notation"). A piano begins
    every note with a stroke already, and there each of them would be one more note, as loud as the tune. The time they
    took goes back to the note they took it from."""
    kept, row, ornaments = [], [], []  # strokes; `row`: the short ones since the last kept
    every = [struck for _, struck in strokes(notes)]
    for struck, after in zip(every, [*every[1:], None]):
        on = struck[0].on
        lasts = max(sec(n.end) for n in struck) - sec(on)
        if lasts < SHORTEST and after and sec(after[0].on) - sec(on) < SHORTEST:
            row.append(struck)
            continue
        if 0 < len(row) <= FLICKS and lasts >= SHORTEST:
            begins = row[0][0].on
            start, took = bar_at(on).start, on - begins
            if on_the_beat(begins - start, on - start):
                struck = [replace(n, on=begins, dur=round(n.dur + took, 6)) for n in struck]
            elif kept:
                kept[-1] = [
                    replace(n, dur=round(n.dur + took, 6)) if abs(sec(n.end) - sec(begins)) < SHORTEST else n
                    for n in kept[-1]
                ]
            ornaments += row
        else:
            kept += row
        kept.append(struck)
        row = []
    return sorted((n for struck in kept for n in struck), key=lambda n: (n.on, n.pitch)), sum(ornaments, [])


def together(numbers):
    """[[first, last], ...]: numbers as runs of consecutive ones."""
    runs = []
    for k in sorted(numbers):
        if runs and k == runs[-1][1] + 1:
            runs[-1][1] = k
        else:
            runs.append([k, k])
    return runs


def in_words(runs):
    """'1-4, 9' of [[1, 4], [9, 9]]."""
    return ', '.join(f'{a}-{b}' if a != b else str(a) for a, b in runs)


def texture(notes):
    """What a part plays: 'a line', one key at a time or in octaves, every stroke of it the line's, whatever rings on (a
    picked guitar, a harp, a player's legato); 'a line with grips', two keys here and there (a guitar whose thumb plays a
    bass now and then); 'two registers', to and fro between them while keys are held, or with the lower clearly softer (a
    piano's tune over a bass off the beat, on one track); or 'a tune and more', which strikes several keys often or holds
    one over others that are shorter."""
    every = strokes(notes)
    # (a key and the one an octave under it are one note of the line)
    grips = sum({struck[0].pitch - n.pitch for n in struck} - {0, 12} != set() for _, struck in every) / max(
        1, len(every)
    )
    if grips >= GRIPS:
        return 'a tune and more'
    beside, beneath, held, quieter = 0, 0, [], []
    for on, struck in every:
        top = struck[0]
        held = [h for h in held if h.end > on + 1e-6]
        beside += under(top, [h.end for h in held])
        # under a higher key that lasts twice as long: strings that ring last about as long as each other
        over = [h for h in held if h.pitch > top.pitch and h.end - h.on >= 2 * (top.end - on) and under(top, [h.end])]
        if over:
            beneath += 1
            quieter.append(max(h.vel for h in over) - top.vel)
        held += struck
    if grips >= A_LINE and beneath >= len(every) / 3:
        return 'a tune and more'
    plain, two = 'a line' if grips < A_LINE else 'a line with grips', to_and_fro(notes)
    if two is None:
        # one whose keys never meet holds its tune over an accompaniment too, where what lies under it is clearly softer
        held_over = quieter and beneath >= len(every) / 3 and sum(quieter) / len(quieter) >= SOFTER
        return 'a tune and more' if held_over else plain
    low, high = ([struck[0].vel for _, struck in every if a <= struck[0].pitch <= b] for a, b in two)
    softer = sum(high) / len(high) - sum(low) / len(low) >= SOFTER
    return 'two registers' if softer or beside >= GRIPS * len(every) else plain


# What tells a stroke that is the accompaniment's alone from one that has the tune on top, in a part that plays both:
# plain measures of the stroke's top key and the weight of each. Fitted on 101 of our own piano versions and 46 old piano
# scores whose tune is marked (CREDITS.md), both hands put on one track. Of the 54 scores left out it takes the tune with
# an F1 of .95 over its notes, of 89 versions of other songs .97, or .94 where every key is struck as loud. The top of
# every stroke alone (Uitdenbogerd & Zobel 1998, ACM Multimedia; later papers call it the skyline) takes the
# accompaniment in wherever the tune holds a note: .84 of those scores.
ON_TOP = 3.2
IN_CHORDS = (
    2.0  # more, in a part of which hardly a key (one in twenty) lies under another held: a tune played in chords
)
BESIDE = {
    'held under': -5.4,  # half of it or more lies under a higher key that sounds on
    'below the beat': -1.1,  # how far it lies under the highest key a beat to either side, beyond a third, in eighths
    'below the rest': -0.9,  # and under where the top keys of four beats to either side lie, beyond a fourth
    'among the low': -0.8,  # how far it lies within the keys struck under others there, in fives
    'soft': -4.7,  # how much softer it is than the loudest top key a beat to either side, in twenties
    'alone': -1.0,  # no other key is struck with it
}


RINGS = 0.4  # of the times it goes up: a line whose keys sound on into the next one as often or more


def ringing(notes):
    """Whether the keys of a part's line sound on past their own time, as the pedal holds them in a recording turned into
    notes: of the keys struck under no higher one that sounds on, each that lies less than an octave over the one before is
    asked whether that one still sounds for half of its length. (An accompaniment's keys may ring on under a tune whose own
    do not.) Of 100 old piano scores (CREDITS.md) none does so as written, and 89 to 100 with every key
    held longer, by how long."""
    held, last, up, on_into = [], None, 0, 0
    for on, struck in strokes(notes):
        held = [n for n in held if n.end > on + 1e-6]
        top = struck[0]
        if not under(top, [n.end for n in held if n.pitch > top.pitch]):
            if last and 0 < top.pitch - last.pitch < 12:
                up += 1
                on_into += under(top, [last.end])
            last = top
        held += struck
    return up > 0 and on_into >= RINGS * up


def follow(notes, plays='a tune and more', rung=False):
    """One line out of what a part plays (`texture`): the top key of its strokes, but for those that are the
    accompaniment's alone. Of a line it is every stroke, and of two registers what the upper one plays. In a line with
    grips only a stroke that dips a fifth or more under both the one before and the one after can be the accompaniment's,
    and what rings on over a stroke says nothing of it. `rung`: the part's keys sound on past their time (`ringing`), and
    one is over, for the line, once another within a fifth of it is struck. (With the keys of the old scores held half a
    beat to two beats longer, .44 to .64 of the tune were taken without that, and .91 or .92 with it.)"""
    every = strokes(notes)
    if plays == 'two registers' and to_and_fro(notes) is None:  # of fewer notes than were read so: what these play
        plays = texture(notes)
    if plays == 'a line' or not every:
        return [struck[0] for _, struck in every]
    if plays == 'two registers':
        upper = [n for n in notes if n.pitch > to_and_fro(notes)[0][1]]
        return follow(upper, texture(upper), rung)
    rings = plays == 'a line with grips'
    rung = rung and not rings
    ons, tops, loud = ([x[i] for x in ((on, g[0].pitch, g[0].vel) for on, g in every)] for i in range(3))
    held, below, covered = [], [], []
    for on, struck in every:
        held = [
            (e, p) for e, p in held if e > on + 1e-6 and not (rung and any(abs(n.pitch - p) <= DIP for n in struck))
        ]
        covered.append(under(struck[0], [e for e, p in held if p > struck[0].pitch]))
        low = [n.pitch for n in struck[1:]] + ([struck[0].pitch] if covered[-1] else [])
        below.append(max(low) if low else None)
        held += [(n.end, n.pitch) for n in struck]
    sure = ON_TOP + (IN_CHORDS if not rings and sum(covered) < len(every) / 20 else 0.0)
    out = []
    for i, (on, struck) in enumerate(every):
        if rings and tops[i] > min(x for x in (*tops[max(0, i - 1) : i], *tops[i + 1 : i + 2], 127)) - DIP:
            out.append((struck[0], 0.0))
            continue
        a, b = bisect.bisect_left(ons, on - 1 - EPS), bisect.bisect_right(ons, on + 1 + EPS)
        c, d = bisect.bisect_left(ons, on - 4 - EPS), bisect.bisect_right(ons, on + 4 + EPS)
        wide = sorted(tops[c:d])
        lows = sorted(p for p in below[c:d] if p is not None)
        got = {
            'held under': covered[i] and not rings,
            'below the beat': min(1.5, max(0, max(tops[a:b]) - tops[i] - 4) / 8),
            'below the rest': min(1.5, max(0, wide[len(wide) * 3 // 4] - tops[i] - 5) / 8),
            'among the low': max(-1.0, min(1.0, (lows[len(lows) * 9 // 10] + 1 - tops[i]) / 5)) if lows else 0.0,
            'soft': (max(loud[a:b]) - loud[i]) / 20,
            'alone': len(struck) == 1,
        }
        if sure + sum(BESIDE[k] * v for k, v in got.items()) > 0:
            out.append((struck[0], got['among the low']))
    line = []
    for i, (n, low) in enumerate(out):  # a chord struck while the tune rests lies far under the tune's notes beside it
        beside = [x.pitch for x, _ in (*out[max(0, i - 1) : i], *out[i + 1 : i + 2])]
        if not (low > 0 and beside and n.pitch <= min(beside) - FAR):
            line.append(n)
    return line or [struck[0] for _, struck in every]


def held_under(notes):
    """The top keys of a line's strokes that lie, half of each or more, under a higher key of it struck before them that
    lasts twice as long: a tune held over the notes of its accompaniment, where no two of them are struck together."""
    out, held = [], []
    for on, struck in strokes(notes):
        top = struck[0]
        held = [h for h in held if h.end > on + 1e-6]
        if any(h.pitch > top.pitch and h.end - h.on >= 2 * (top.end - on) and under(top, [h.end]) for h in held):
            out.append(top)
        held += struck
    return out


def to_and_fro(notes):
    """((low, high) of the lower keys, (low, high) of the upper ones) of a line that goes to and fro between two
    registers with a fifth or more between them, at a quarter of its moves or more; None of any other."""
    line = [struck[0].pitch for _, struck in strokes(notes)]
    used = sorted(set(line))
    for low, high in sorted(zip(used, used[1:]), key=lambda gap: gap[0] - gap[1]):  # the widest gap first
        if high - low >= 7 and 0.2 <= sum(p <= low for p in line) / len(line) <= 0.8:
            if sum((x <= low) != (y <= low) for x, y in zip(line, line[1:])) >= (len(line) - 1) / 4:
                return (used[0], low), (high, used[-1])
    return None


class Song:
    def __init__(self, project, source=None, need_chords=True, tune=None):
        # what a song is, checked before it is read (a file holding [] crashed)
        if not isinstance(project, dict) or not isinstance(project.get('clock'), dict):
            raise ValueError('a song is an object with its "clock", "tracks" and "harmony"')
        # tune: the part a user names to carry the tune (--tune)
        self.project, self.source, self._tune = project, source, tune
        self.title = project.get('title', 'Untitled')
        clock = project['clock']
        changes = clock.get('meters') or []

        def whole(x):
            return isinstance(x, int) and not isinstance(x, bool)

        meters = [clock.get('meter', [4, 4])] + (
            [x[1] if isinstance(x, list) and len(x) == 2 and whole(x[0]) else None for x in changes]
            if isinstance(changes, list)
            else [None]
        )
        if (
            not all(
                isinstance(m, list)
                and len(m) == 2
                and whole(m[0])
                and whole(m[1])
                and 1 <= m[0] <= 64
                and m[1] in (1, 2, 4, 8, 16, 32, 64)
                for m in meters
            )
            or not whole(clock.get('bars'))
            or clock['bars'] < 1
        ):
            raise ValueError(
                'the clock has its bars, a whole number from 1, and each meter as [beats, note value], the note value 1, 2, 4, 8, 16, 32 or 64'
            )
        if not isinstance(clock.get('tempo'), list) or not all(
            isinstance(x, list)
            and len(x) == 2
            and all(isinstance(y, (int, float)) and not isinstance(y, bool) for y in x)
            for x in clock['tempo']
        ):
            # [4, 0], [100] and [null] crashed
            raise ValueError("the clock's tempo is a list of [beat, beats a minute] pairs")

        def note_ok(n):
            return (
                isinstance(n, dict)
                and isinstance(n.get('id'), str)
                and all(
                    isinstance(n.get(k), (int, float)) and not isinstance(n.get(k), bool)
                    for k in ('on', 'duration', 'pitch')
                )
                and 0 <= n['pitch'] <= 127
                and n['duration'] >= 0
            )

        if not isinstance(project.get('tracks'), list) or not all(
            isinstance(t, dict)
            and isinstance(t.get('id'), str)
            and isinstance(t.get('notes', []), list)
            and all(note_ok(n) for n in t.get('notes', []))
            for t in project['tracks']
        ):
            raise ValueError(
                'the tracks are objects, each with its id and a list of notes, each note with its id, on, duration and pitch'
            )
        swing.sound(clock.get('swing'))
        self.bars = bars_of(clock)
        if not self.bars:
            raise ValueError('the song has no bars')
        self.starts = [b.start for b in self.bars]
        self.length = self.bars[-1].end
        self.tempo = [(float(b), float(v)) for b, v in clock['tempo']]
        if not self.tempo or not all(0 < v < 1e4 for _, v in self.tempo):
            raise ValueError(
                f'every tempo is a number of beats a minute above 0 (here {", ".join(f"{v:g}" for _, v in self.tempo) or "none"})'
            )
        self.swing = swing.of(clock.get('swing'), self.bars)
        self.seconds = Seconds(self.tempo, self.swing)
        self.tracks = {t['id']: t for t in project['tracks']}
        self.notes = {
            t['id']: [
                Note(
                    n['id'],
                    t['id'],
                    float(n['on']),
                    float(n['duration']),
                    n['pitch'],
                    (t.get('performance', {}).get('notes', {}).get(n['id']) or {}).get('velocity', 80),
                )
                for n in sorted(t['notes'], key=lambda n: (n['on'], n['pitch']))
            ]
            for t in project['tracks']
        }
        # {part: its instrument's own ornaments, left out of its notes}. A piano, a harp or a guitar strikes its crushed
        # notes too: they stay. So does all that a sheet or a score writes out, whose readers name no instrument: a score
        # has a sign of its own for an ornament.
        self.ornaments = {}
        for t in project['tracks']:
            if t.get('program') in BOWED_OR_BLOWN and not t.get('drums'):
                p = t['id']
                self.notes[p], self.ornaments[p] = without_ornaments(self.notes[p], self.seconds, self.bar_at)
        # a note's id is its own only inside its part
        self.raw = {(t['id'], n['id']): n for t in project['tracks'] for n in t['notes']}
        self.plan = project.get('plan') or {}
        # every section its own id: a name that comes again ("A", "B", "A") is numbered from its second time ("A 2"),
        # keeping the name as its label; one id for two sections lost the first one's tune
        self.sections, used = [], set()
        for s in project['sections']:
            sid, k = s['id'], 1
            while sid in used:
                k += 1
                sid = f'{s["id"]} {k}'
            used.add(sid)
            self.sections.append(
                Section(
                    sid,
                    s['start_bar'] + 1,
                    s['start_bar'] + s['bars'],
                    s.get('intent') or '',
                    label=s.get('label') or s['id'],
                )
            )
        self._plan_rows = {r.get('section'): r for r in self.plan.get('sections') or [] if isinstance(r, dict)}
        if tune is not None and tune not in self.notes:
            raise NoPlan(
                f'the song has no part {tune!r} for the tune; its parts: {", ".join(t for t in self.notes if self.notes[t]) or "none"}'
            )
        self.chords = self._chords()
        # a reader that recognises chords reads the notes first (need_chords=False)
        if not self.chords and need_chords:
            raise ValueError(
                f'{self.title}: the song has no chord symbols (project field "harmony"); the arrangement is built on them'
            )
        self.bass = self._role('bass')
        self.second = [
            n
            for t in project['tracks']
            if t.get('role') in ('countermelody', 'accent') and not t.get('drums')
            for n in self.notes[t['id']]
        ]
        self.second.sort(key=lambda n: (n.on, n.pitch))
        drums = [n for t in project['tracks'] if t.get('drums') for n in self.notes[t['id']]]
        self.kick = sorted({round(n.on, 4) for n in drums if n.pitch in KICK})
        self.snare = sorted({round(n.on, 4) for n in drums if n.pitch in SNARE})
        self.silences = self._silences()
        self.leads = {s.id: self._leads(s) for s in self.sections}
        self.tune = self.read_tune()
        self._keys()
        self._energy()
        if self._group():  # the bars' pulses changed: the tune's pickups are read again on them, and the swing's pairs
            self.swing = swing.of(clock.get('swing'), self.bars)
            self.seconds = Seconds(self.tempo, self.swing)
            self.tune = self.read_tune()

    def _group(self):
        """Each section's bars take the division the input states for their meter (the clock's `groups`, as {"7/8":
        "2+2+3"}), else the one the song's own parts favour (`meter.find`). Whether any bar changed."""
        from . import meter

        said = {k: meter.stated(v) for k, v in (self.project['clock'].get('groups') or {}).items()}
        self.groupings, self.meter_choice = meter.find(self)
        # a reader found them before recognising chords
        for sec, num, den, sizes in self.project['clock'].get('found') or []:
            self.groupings[(sec, int(num), int(den))] = tuple(sizes)
        for k, v in said.items():
            if v:
                num, den = (int(x) for x in k.split('/'))
                if sum(v) != meter.unit_and_count(num, den)[1]:  # a stated grouping fills its bar
                    raise ValueError(f'the grouping {"+".join(map(str, v))} stated for {k} does not fill its bar')
                self.meter_choice[(num, den)] = v
        # a grouping stated for its own bar (MusicXML measure by measure)
        by_bar = {int(k): meter.stated(v) for k, v in (self.project['clock'].get('bar_groups') or {}).items()}
        for b, v in by_bar.items():
            if (
                v
                and 1 <= b <= len(self.bars)
                and sum(v) != meter.unit_and_count(self.bars[b - 1].num, self.bars[b - 1].den)[1]
            ):
                raise ValueError(f'the grouping {"+".join(map(str, v))} stated for bar {b} does not fill it')
        changed = False
        for bar in self.bars:
            sizes = (
                by_bar.get(bar.n)
                or said.get(f'{bar.num}/{bar.den}')
                or self.groupings.get((self.section_at(bar.start).id, bar.num, bar.den))
            )
            if sizes and tuple(sizes) != meter.default(bar.num, bar.den):
                bar.pulses, bar.groups = meter.layout(bar.num, bar.den, sizes)
                changed = True
        return changed

    # ---- places
    def _where(self, bar, beat=0.0):
        """Bar from 1, beat (quarters) from 0 -> beats from the start."""
        b = self.bars[min(max(bar, 1), len(self.bars)) - 1]
        return b.start + beat + (bar - b.n) * b.length

    def bar_at(self, beat):
        return self.bars[min(len(self.bars), max(1, bisect.bisect_right(self.starts, beat + EPS))) - 1]

    def section_at(self, beat):
        n = self.bar_at(beat).n
        return next((s for s in self.sections if s.first <= n <= s.last), self.sections[-1])

    def span(self, section):
        return self._where(section.first), self.bars[section.last - 1].end

    def chord_at(self, beat):
        i = bisect.bisect_right([c.start for c in self.chords], beat + EPS) - 1
        return self.chords[max(0, i)] if self.chords else None

    # ---- what the parts give
    def _role(self, *roles):
        out = [
            n
            for t in self.project['tracks']
            if t.get('role') in roles and not t.get('drums')
            for n in self.notes[t['id']]
        ]
        return sorted(out, key=lambda n: (n.on, n.pitch))

    def _chords(self):
        rows = self.project.get('harmony')
        out = []
        for h in rows if isinstance(rows, list) else []:
            c = Chord(h['symbol'], self._where(h['bar'], h.get('beat') or 0.0), 0.0, h.get('transpose_semitones') or 0)
            if out and out[-1].start > c.start - EPS:
                out.pop()
            if not out or out[-1].symbol != c.symbol or out[-1].transposed != c.transposed:
                out.append(c)
        for a, b in zip(out, out[1:]):
            a.end = b.start
        if out:
            out[-1].end = self.length
            out[0].start = 0.0  # a pickup before the first chord takes that chord
        return out

    def _silences(self, least=0.5):
        """Where no part sounds, inside the song: the band's own stops. A tune alone (a lead sheet) has rests, not
        stops."""
        if len([t for t in self.project['tracks'] if t['notes'] and t.get('role') not in ('effect', 'texture')]) < 2:
            return []
        spans = sorted(
            (n.on, n.end)
            for t in self.project['tracks']
            if t.get('role') not in ('effect', 'texture')
            for n in self.notes[t['id']]
        )
        out, end = [], spans[0][0] if spans else 0.0
        for a, b in spans:
            if a > end + least - EPS:
                out.append((round(end, 4), round(a, 4)))
            end = max(end, b)
        return out

    def described(self, arr=None):
        """What was read, in words for the report: which part carries the tune and where the chords come from; a meter
        outside those the techniques are verified in, and, given the arrangement, the song's bars it leaves out."""
        from .parts import off_beat

        parts = sorted({p for v in self.leads.values() for _, _, p in v})
        role = {t['id']: t.get('role') for t in self.project.get('tracks', [])}
        spans = self._took(arr)
        if spans is None:  # without an arrangement: as the song's leads have it
            spans = collections.defaultdict(list)
            for v in self.leads.values():
                for a, b, p in v:
                    first, last = self.bar_at(a).n, self.bar_at(max(a, b - 10 * EPS)).n
                    if spans[p] and first <= spans[p][-1][1] + 1:
                        spans[p][-1][1] = max(spans[p][-1][1], last)
                    else:
                        spans[p].append([first, last])
        tune = ', '.join(f'{p} ({role[p]})' if role.get(p) else p for p in spans) or 'none found'
        if len(spans) > 1:  # several parts carry it in turn: which, in which bars of the song
            tune = '; '.join(
                f'{p} in bars ' + ', '.join(f'{x}-{y}' if x != y else str(x) for x, y in v)
                for p, v in sorted(spans.items(), key=lambda kv: kv[1][0][0])
            )
        origins = {e.get('origin') for e in self.project.get('harmony_evidence') or []} - {'none'}
        stated = {'symbol', 'lane', 'marker'}  # chords the file states (sources.evidence), or recognised
        how = (
            "the song's chord symbols"
            if origins <= stated
            else 'recognised from the notes'
            if not origins & stated
            else "the song's chord symbols, and recognised from the notes where it has none"
        )
        some = []  # a part that also plays chords: not every stroke of it is the tune's
        twofold = []  # one key at a time, in two registers: one line, or a tune and its bass on one track
        name = lambda p: f'{"C C# D Eb E F F# G Ab A Bb B".split()[p % 12]}{p // 12 - 1}'
        for p in parts:
            led = [(a, b) for v in self.leads.values() for a, b, q in v if q == p]
            struck = {round(n.on, 3) for a, b in led for n in self.notes[p] if a - EPS <= n.on < b - EPS}
            taken = struck & {round(n.on, 3) for n in self.tune if n.part == p}
            if len(taken) < len(struck):
                less_sure = ', whose keys ring on over the next ones, which makes this less sure'
                some.append(f'{len(taken)} of the {len(struck)} strokes of {p}' + less_sure * ringing(self.notes[p]))
            line = [n for a, b in led for n in self.notes[p] if a - EPS <= n.on < b - EPS]
            apart = to_and_fro(line) if len(taken) == len(struck) >= 16 else None
            below = held_under(line) if len(taken) == len(struck) >= 8 and not apart else []
            if apart:
                (a, b), (c, d) = apart
                twofold.append(
                    f'{p} goes to and fro between two registers, {name(a)}-{name(b)} and {name(c)}-{name(d)}'
                )
            elif below and len(below) * 4 >= len(struck):
                bars = []
                for n in below:
                    k = self.bar_at(n.on).n
                    if bars and k <= bars[-1][1] + 1:
                        bars[-1][1] = k
                    else:
                        bars.append([k, k])
                twofold.append(
                    f'{len(below)} of the {len(struck)} notes of {p} are struck while a higher one of it, twice as long, sounds on '
                    f'(bars {", ".join(f"{x}-{y}" if x != y else str(x) for x, y in bars)})'
                )
        ornaments = {p: len(ns) for p, ns in self.ornaments.items() if ns}
        timing = None
        if getattr(self, 'played_in', False):
            timing = (
                "played in, so every note, the tune's too, is read at the place it was meant for (the sixteenth or eighth "
                'triplet near it)'
            )
        elif off_beat(self):
            timing = (
                "the notes lie off the file's beats as if by chance: if a recording was turned into MIDI at a set tempo, the "
                "bars, the rhythms on the page and the chords by the bar are not the music's; put its own beats into the file "
                'first, and read it again'
            )
        out = {
            'the tune': tune + self._without_a_tune(arr) + self._asked(arr),
            **(
                {
                    'ornaments left out': f'{sum(ornaments.values())} notes '
                    f'({", ".join(f"{p} {n}" for p, n in ornaments.items())}), each under {1000 * SHORTEST:.0f} ms and straight '
                    'before a longer one; a piano would strike each as a note of its own'
                }
                if ornaments
                else {}
            ),
            **({'its line': f'{"; ".join(some)}; the others are taken for its accompaniment'} if some else {}),
            **(
                {
                    'a doubt': f'{"; ".join(twofold)}, and every note is taken for the tune; where the low ones are its '
                    'accompaniment, put them in a part of their own'
                }
                if twofold
                else {}
            ),
            **({'the timing': timing} if timing else {}),
            **({'the swing': swing.told(self.project['clock']['swing'], self.bars)} if self.swing else {}),
            'the chords': f'{len(self.chords)} chords, {how}',
        }
        from . import cards

        verified = cards.REGISTRY['combinations']['meters']
        other = [m for m in dict.fromkeys(cards.meter_name(b) for b in self.bars) if m not in verified]
        if other:
            out['the meters'] = (
                f'{", ".join(other)}: outside the {len(verified)} meters the techniques are verified in, so the tune is played alone over '
                'held chords there'
            )
        if arr is not None:
            from .write import meter_there

            far = dict.fromkeys(
                f'{b["num"]}/{b["den"]}' for b in arr.get('bars', []) if not meter_there(b['num'], b['den'])
            )
            if far:
                out['the project'] = (
                    f'song.json is in {", ".join(far)}, which the music skill does not read (a bar there is 1 to 16 halves, quarters, '
                    'eighths or sixteenths): `render` is refused; the score and the MIDI file are whole'
                )
            played = {b.get('src') for b in arr.get('bars', [])}
            gone = [b.n for b in self.bars if b.n not in played]
            if gone:
                out['not played'] = f"the song's bars {in_words(together(gone))}"
        return out

    def _asked(self, arr):
        """What the tune's line adds for a part named with `--tune`: that it was taken as asked, or the bars where it plays
        but the plan's rows name another part or no tune (a part a row names by hand, a locked row)."""
        if self._tune is None:
            return ''
        mine, other = {self.bar_at(n.on).n for n in self.tune}, set()
        for r in (arr or {}).get('rows', []):
            t = r.get('tune') if isinstance(r.get('tune'), dict) else {}
            if (t.get('part') not in (None, self._tune) or t.get('set') == 'none') and isinstance(r.get('src'), int):
                other.update(range(r['src'], r['src'] + r['last'] - r['first'] + 1))
        if not mine & other:
            return ', as asked (--tune)'
        bars = in_words(together(mine & other))
        return f'; --tune={self._tune} was asked, but in bars {bars} the rows of the plan name another part or no tune'

    def _sounding(self, arr):
        """{part: the song's bars, by number, in which the arranged tune's notes of it sound}, a part taken where nobody
        leads (`rules.other_line`) as well as the leads; nothing without an arrangement."""
        if arr is None:
            return {}
        by_id = {f'{n.part}/{n.id}': n for v in self.notes.values() for n in v}
        bars = collections.defaultdict(set)
        for t in arr.get('tune') or []:
            n = by_id.get(t.get('id'))
            if n is not None:  # as long as the arrangement holds it, where a row's end cuts it
                end = n.on + min(n.dur, t.get('dur', n.dur))
                bars[n.part].update(range(self.bar_at(n.on).n, self.bar_at(max(n.on, end - 10 * EPS)).n + 1))
        return bars

    def _took(self, arr):
        """{part: [[first, last], ...]}: the bars of `_sounding`, joined across bars where no tune note sounds, but not
        across those the report names (`_unled`); None without an arrangement."""
        bars = self._sounding(arr)
        apart = set().union(*bars.values(), self._unled(arr))
        out = {}
        for p, v in bars.items():
            out[p] = []
            for k in sorted(v):
                if out[p] and not apart.intersection(range(out[p][-1][1] + 1, k)):
                    out[p][-1][1] = k
                else:
                    out[p].append([k, k])
        return out or None

    def _unled(self, arr):
        """{bar of the song, by number: the parts that play in it}, two bars or more together, in which none of the
        arranged tune sounds though a part plays. The tune may rest there; but a phrase its reader missed lies there too,
        and the checks, which know the tune only as it was read, cannot tell."""
        bars = self._sounding(arr)
        if not bars:
            return {}
        plays = collections.defaultdict(set)
        for t in self.project['tracks']:
            if not t.get('drums'):
                for n in self.notes[t['id']]:
                    plays[self.bar_at(n.on).n].add(t['id'])
        rests = {b.get('src') for b in arr.get('bars', [])} - set().union(*bars.values())
        runs = [[k for k in range(a, b + 1) if k in plays] for a, b in together(k for k in rests if k is not None)]
        return {k: plays[k] for run in runs if len(run) > 1 for k in run}

    def _without_a_tune(self, arr):
        """What the tune's line adds for the bars of `_unled`: '; none in bars 7-10, where Piano, Strings play'."""
        bars = self._unled(arr)
        if not bars:
            return ''
        who = sorted(set().union(*bars.values()))
        some = ', '.join(who[:4]) + (f' and {len(who) - 4} more' if len(who) > 4 else '')
        return f'; none in bars {in_words(together(bars))}, where {some} {"plays" if len(who) == 1 else "play"}'

    def _leads(self, s):
        """[(from, to, part)] of a section as the project's plan has it. Where the plan names nobody (a section it leaves
        out or names no lead for, the part of a section its spans leave), its melody part leads, as the music skill
        reads a plan, there where that part has a line of its own (`_unnamed`)."""
        a, b = self.span(s)
        if self._tune is not None:  # the part the user named carries the tune wherever it plays
            return [(a, b, self._tune)] if any(a - EPS <= n.on < b - EPS for n in self.notes[self._tune]) else []
        leads = (self._plan_rows.get(s.label or s.id) or {}).get('leads')
        if (
            leads is None and 'tune_found' in self.project
        ):  # a file that does not say: as its reader found it in the notes
            led = self.project['tune_found']
            return [(max(a, x), min(b, y), p) for x, y, p in led if x < b - EPS and y > a + EPS and p in self.notes]
        if leads is None and not self._plan_rows:  # a project without a plan: its one melody part leads
            parts = [t['id'] for t in self.project['tracks'] if t.get('role') == 'melody' and not t.get('drums')]
            playing = {p: sum(a - EPS <= n.on < b - EPS for n in self.notes[p]) for p in parts}
            best = max(playing, key=lambda p: (playing[p], p), default=None)
            return [(a, b, best)] if best and playing[best] else []
        out = []
        for x in [leads] if isinstance(leads, str) else leads or []:
            if isinstance(x, str):
                if x in self.notes:
                    out.append((a, b, x))
            elif x.get('part') in self.notes:
                out.append(
                    (
                        self._where(x['from'][0], x['from'][1] - 1) if x.get('from') else a,
                        self._where(x['to'][0], x['to'][1] - 1) if x.get('to') else b,
                        x['part'],
                    )
                )
        return sorted(out + self._unnamed(a, b, out), key=lambda x: x[:2])  # in time, the plan's order kept

    def _unnamed(self, a, b, named):
        """[(from, to, part)] where the spans `named` leave [a, b): the part of role melody that has a line of its own
        there (3 notes or more, 1.2 a bar, in half its bars, as `rules.other_line` asks of a part), the one with most
        notes, of equals the first in the tracks; where none has, the parts are left to `rules.other_line`."""
        holes, at = [], a
        for x, y, _ in sorted(named):
            if x > at + EPS:
                holes.append((at, x))
            at = max(at, y)
        if at < b - EPS:
            holes.append((at, b))
        melody = [t['id'] for t in self.project['tracks'] if t.get('role') == 'melody' and not t.get('drums')]
        out = []
        for x, y in holes:
            bars = self.bar_at(max(x, y - 10 * EPS)).n - self.bar_at(x).n + 1  # to a bar line: not the next bar
            best = (0, None)
            for p in melody:
                got = self.line(p, x, y)
                if len(got) > best[0] and len(got) >= max(3, 1.2 * bars):
                    if 2 * len({self.bar_at(n.on).n for n in got}) >= bars:
                        best = (len(got), p)
            if best[1]:
                out.append((x, y, best[1]))
        return out

    def line(self, part, a, b, phrases=None, ids=None):
        """The tune's notes of one part in [a, b): named ids or phrases, else the part's own labels, else the line
        followed through its chords; overlaps inside the line cut."""
        here = [n for n in self.notes[part] if a - EPS <= n.on < b - EPS]

        def tag(n):
            return self.raw[part, n.id].get('phrase')

        def is_tune(n):
            return bool(
                LABEL.match(str(tag(n) or '')) or LABEL.match(str(self.raw[part, n.id].get('articulation') or ''))
            )

        if ids:
            got = [n for n in here if n.id in set(ids)]
        elif phrases:
            got = [
                n for n in here if tag(n) in set(phrases) or self.raw[part, n.id].get('articulation') in set(phrases)
            ]
        else:
            got = here
            plays = texture(here)
            named = [n for n in here if is_tune(n)]
            if plays == 'a line' and named:
                # a line that calls notes of it its tune, but for what it plays with them (`played_with`): its other
                # notes are phrases of its own (an answer, the harp's turn), its accompaniment only where it sounds
                # with the tune
                got = [n for n in here if is_tune(n) or not played_with(n, named)]
            elif plays != 'a line' or any(len(struck) > 1 for _, struck in strokes(here)):
                # the notes the part calls its tune, or its phrases, where it plays more than a line or in chords
                all_ = self.notes[part]
                if any(is_tune(n) for n in all_):
                    got = named
                elif any(tag(n) for n in here) and any(not tag(n) for n in all_):
                    got = [n for n in here if tag(n)]
                if got is here or len({round(n.on, 4) for n in got}) < len(got):
                    got = follow(got, plays if got is here else texture(got), ringing(all_))
        got.sort(key=lambda n: (n.on, -n.pitch))
        out = []
        for n in got:
            if out and n.on < out[-1].on + EPS:
                continue
            if out and out[-1].end > n.on + EPS:
                p = out[-1]
                out[-1] = Note(p.id, p.part, p.on, round(n.on - p.on, 6), p.pitch, p.vel)
            out.append(n)
        return out

    def read_tune(self):
        """The whole tune by the project's leads, with the pickups a new lead plays while nobody leads or the old one
        rests."""
        out = []
        for i, s in enumerate(self.sections):
            for a, b, part in self.leads[s.id]:
                got = self.line(part, a, b)
                if got and got[0].on < a + self.bar_at(a).pulses[0][1] + EPS:
                    out += [n for n in self._pickup(part, a, out) if not out or n.on > out[-1].on + EPS]
                out += got
        out.sort(key=lambda n: n.on)
        clean = []
        for n in out:
            if clean and n.on < clean[-1].on + EPS:
                continue
            if clean and clean[-1].end > n.on + EPS:
                p = clean[-1]
                clean[-1] = Note(p.id, p.part, p.on, round(n.on - p.on, 6), p.pitch, p.vel)
            clean.append(n)
        return clean

    def _pickup(self, part, at, so_far):
        """Notes of `part` that run into `at` from at most two pulses before it, while the tune so far is silent there."""
        if at < EPS:
            return []
        reach = tail(self.bars, self.starts, at, 2)  # the bar before a barline, its pulses by their own lengths
        got, edge = [], at
        for n in reversed([n for n in self.notes[part] if at - reach - EPS <= n.on < at - EPS]):
            if n.end < edge - 0.3 or (got and n.on > got[-1].on - EPS):
                break
            got.append(n)
            edge = n.on
        got = got[::-1]
        if not got or (so_far and so_far[-1].end > got[0].on + EPS):
            return []
        if any(x.on < n.on < x.end - EPS for x in got for n in got):
            return []
        return got

    # ---- keys and strength
    def _keys(self):
        signs = collections.Counter(c for ch in self.chords for c in ch.symbol.split('/')[0][1:2] if c in '#b')
        for s in self.sections:
            a, b = self.span(s)
            w = collections.Counter()
            for n in self.tune:
                if a - EPS <= n.on < b - EPS:
                    w[n.pitch % 12] += min(n.dur, 2)
            for c in self.chords:
                d = min(c.end, b) - max(c.start, a)
                if d > EPS:
                    for p in c.core:
                        w[p] += 0.5 * d
            if not w:
                for part in self.notes.values():
                    for n in part:
                        if a - EPS <= n.on < b - EPS:
                            w[n.pitch % 12] += min(n.dur, 2)
            s.key = find_collection(w, flats=signs['b'], sharps=signs['#']) or 'C'

    def _energy(self):
        rows = self._plan_rows
        given = [rows.get(s.label or s.id, {}).get('intensity') for s in self.sections]
        if all(isinstance(g, (int, float)) for g in given):
            for s, g in zip(self.sections, given):
                s.energy = float(g)
            self.energy_from = 'plan'
        else:
            raw = []
            for s in self.sections:
                a, b = self.span(s)
                sec = max(0.1, self.seconds(b) - self.seconds(a))
                here = {p: [n for n in ns if a - EPS <= n.on < b - EPS] for p, ns in self.notes.items()}
                notes = [n for ns in here.values() for n in ns]
                loud = sum(n.vel for n in notes) / max(1, len(notes))
                raw.append(
                    (
                        len(notes) / sec,
                        loud,
                        sum(1 for ns in here.values() if ns),
                        sum(len(ns) for p, ns in here.items() if self.tracks[p].get('drums')) / sec,
                    )
                )
            scaled = []
            for k in range(4):
                lo, hi = min(r[k] for r in raw), max(r[k] for r in raw)
                scaled.append([(r[k] - lo) / (hi - lo) if hi - lo > 1e-9 else 0.5 for r in raw])
            for i, s in enumerate(self.sections):
                s.energy = round(
                    0.15
                    + 0.8 * (0.35 * scaled[0][i] + 0.25 * scaled[1][i] + 0.25 * scaled[2][i] + 0.15 * scaled[3][i]),
                    3,
                )
            self.energy_from = 'computed'
        for s in self.sections:
            s.feel = rows.get(s.label or s.id, {}).get('feel') or ''
        named = (self.plan.get('high_point') or {}).get('section')
        self.high = next((i for i, s in enumerate(self.sections) if named in (s.id, s.label)), None)
        if self.high is None:
            self.high = max(range(len(self.sections)), key=lambda i: (self.sections[i].energy, i))

    def tune_list(self):
        return [
            {
                'id': n.id,
                'part': n.part,
                'bar': self.bar_at(n.on).n,
                'on': round(n.on, 4),
                'dur': round(n.dur, 4),
                'pitch': n.pitch,
            }
            for n in self.tune
        ]


class NoPlan(ValueError):
    """An input the plug-in reads but cannot plan from: a tune alone without chords, or chords the user must choose or
    confirm."""


def no_tune(song, tune=None):
    """The refusal of a song no tune was found in, with the parts a user may name: a piano's right hand in chords holds
    the tune on top, and nothing in the file says so."""
    there = [str(t['id']) for t in song.project.get('tracks') or [] if t.get('notes') and not t.get('drums')]
    return NoPlan(
        f'the song has no tune: no note of it was found to arrange{f" in the part {tune!r}" if tune else ""} (a song of chords '
        'alone is not arranged; give a tune, or name the part that holds it with --tune='
        + (f', its top line is taken: {", ".join(there)}' if there else '')
        + ')'
    )


READS = 'a lead sheet (.txt), MusicXML (.musicxml, .xml, .mxl), MIDI (.mid, .midi) and a music-production project (song.json)'
RECORDED = ('.mp3', '.wav', '.flac', '.m4a', '.aac', '.ogg', '.opus', '.wma', '.aif', '.aiff', '.mp4', '.mov', '.webm')


def load(path, tune=None, chords=None):
    """A song from a music skill project (.json), a lead sheet (.txt), MusicXML (.musicxml, .xml, .mxl) or a Standard MIDI
    File (.mid, .midi). `tune` names the part (and voice) that carries the tune, `chords` the MIDI text stream that
    holds the chords ('track:kind'). A song with no tune note at all is refused, with what was read (a sheet of rests
    passed every check)."""
    song = swing.even(_load(path, tune, chords))
    if not song.tune:
        raise no_tune(song, tune)
    return song


def _load(path, tune=None, chords=None):
    path = str(path)
    low = path.lower()
    if low.endswith('.txt'):
        if tune is not None or chords is not None:
            raise NoPlan(
                'a lead sheet has one tune and its own chords: --tune and --chords are for MusicXML, MIDI and music-production projects'
            )
        from .leadsheet import project

        # a byte-order mark as Windows editors write it is no title
        return Song(project(Path(path).read_text(encoding='utf-8-sig')), path)
    if low.endswith(('.musicxml', '.xml', '.mxl', '.mid', '.midi')):
        if low.endswith(('.mid', '.midi')):
            from . import midifile

            project, report = midifile.read(path, tune=tune, chords=chords)
        else:
            from . import musicxml

            project, report = musicxml.read(path, tune=tune)
        if chords is not None and not low.endswith(('.mid', '.midi')):
            raise NoPlan('--chords names a text stream of a MIDI file; MusicXML has its chord symbols in the score')
        for key, say in (
            ('no chords', 'no chords: '),
            ('choose chords', 'two or more text streams read as chords; choose one with --chords=: '),
            ('confirm chords', 'a possible chord lane; confirm it with --chords=: '),
        ):
            if key in report:
                raise NoPlan(say + str(report[key]))
        song = Song(project, path)
        song.reading = report
        return song
    if chords is not None:
        raise NoPlan(
            '--chords names a text stream of a MIDI file; a music-production project has its chord symbols in "harmony"'
        )
    name = Path(path).name
    try:
        project = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except ValueError as e:
        if low.endswith(RECORDED):
            raise NoPlan(
                f'{name} is a recording, and this program reads notes: {READS}; transcribe it to MIDI or MusicXML first'
            )
        if not low.endswith('.json'):
            raise NoPlan(
                f'{name} is not a file this program reads: it reads {READS}; a notation program can save its score as MusicXML'
            )
        raise ValueError(f'{name} is not valid JSON: {e}')
    return Song(project, path, tune=tune)
