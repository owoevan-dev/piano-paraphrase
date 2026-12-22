"""Swing: the second of two eighths (or sixteenths) played late, the pair long and short.

A song that swings is read as a musician writes it, even, with its swing beside it in the clock (`even`): stated by its
file (the `performance.swing` of a music-production part, the `<swing>` or the word of a score, the `swing:` of a lead
sheet), or found in the notes of a file whose off-beats are late throughout. The version is planned and laid on even
places too, so the accompaniment swings with the tune. Only the clock that turns beats into seconds (`song.Seconds`)
knows, and through it the hands' limits, and what is written for a player: the MIDI file's ticks, the project's
`performance.swing` and the word over the score."""

import bisect
import collections
import math
import re
import statistics

LEAST, MOST = 0.5, 0.8  # what music-production takes as a ratio
TRIPLET = round(2 / 3, 4)
WORD = re.compile(r'\b(?:swing|swung|shuffle)\b|スウィング|スイング|シャッフル|搖擺|摇摆|스윙|셔플', re.I)
EVEN = re.compile(r'\b(?:no swing|not swung|straight|even (?:8|16|eighth|sixteenth))|ストレート|不搖擺|不摇摆', re.I)
SEEN = 0.58  # a pair less uneven than this is written without a word: nobody reads it as swing
HARD = 0.74  # and one more uneven is a dotted eighth and a sixteenth, no two thirds and one of a triplet


class Swing:
    """Where a beat as written falls as played: the first of each pair of `unit` takes `ratio` of it. The pairs lie in the
    pulses that hold them whole. A pulse of three eighths has its long and its short one written out, so eighths swing
    in the twos of 7/8 and not at all in 12/8, whatever word stands over it; sixteenths swing in both. Where a pulse is
    one note of the pair (swung quarters), the pairs are counted from the bar line. `bars`: [(start, length, pulses as
    [(offset, length)], none of a bar that is even)], in beats."""

    def __init__(self, ratio, unit, bars):
        self.ratio, self.unit, self.bars = float(ratio), float(unit), bars
        pair, self.spans = 2 * self.unit, []  # the stretches its pairs fill, [(start, end)]
        self.plain = True  # its pairs are those counted from every bar line on, as music-production counts them
        for start, length, pulses in bars:
            if pulses and all(abs(d - self.unit) < 1e-6 for _, d in pulses):
                self.spans.append((start, start + length))
                continue
            whole = [(start + o, start + o + d) for o, d in pulses if d > pair - 1e-6 and _whole(d / pair)]
            self.spans += whole
            self.plain &= sum(b - a for a, b in whole) > math.floor(length / pair + 1e-6) * pair - 1e-6
        self.starts = [a for a, _ in self.spans]
        self.strong = self.ratio >= SEEN - 1e-9  # said on the page
        self.hard = self.ratio > HARD + 1e-9
        self.leans = self.strong and not self.hard  # a triplet beside it leans with it

    def pair(self, beat):
        """Where the pair a beat lies in begins, or None where none does."""
        start, end = self.spans[max(0, bisect.bisect_right(self.starts, beat + 1e-9) - 1)]
        pair = 2 * self.unit
        base = start + math.floor((beat - start) / pair + 1e-9) * pair
        return None if base < start or base + pair > end + 1e-6 else base

    def _moved(self, beat, middle, to):
        """The beat with the middle of its pair moved, and all inside the pair in proportion."""
        base, pair = self.pair(beat), 2 * self.unit
        x = 0 if base is None else (beat - base) / pair
        if x <= 1e-9:
            return beat
        return base + pair * (x * to / middle if x <= middle else to + (x - middle) * (1 - to) / (1 - middle))

    def __call__(self, beat):
        return self._moved(beat, 0.5, self.ratio)

    def back(self, beat):
        """Where a beat as played is written."""
        return self._moved(beat, self.ratio, 0.5)

    def evenly(self, beat, step):
        """The written place of one of a row of equal `step`s from a pulse. Steps in twos are the swing's own long and
        short, and the halves of these. In threes the last third of a pair is the pair's late second note: an even
        triplet where the swing is two to one, and one that leans with it at a ratio near that, so that the hands meet.
        Any other row is played evenly: four in the time of three, a triplet beside a swing too light or too hard to be
        one, sixteenths beside a dotted eighth's."""
        third, twos = 2 * self.unit / 3, self.unit / step
        if _whole(step / self.unit) or _whole(math.log2(max(1.0, twos))) and twos > 1 and not self.hard:
            return beat
        if self.leans and _whole(max(step, third) / min(step, third)):
            return self.leaning(beat)
        return round(self.back(beat), 6)

    def leaning(self, beat):
        """The written place of a third or a sixth of a pair: a quarter or an eighth of it."""
        return round(self._moved(beat, 2 / 3 if self.leans else self.ratio, 0.5), 6)

    def said(self):
        return {'ratio': self.ratio, 'unit': self.unit}


def _whole(x):
    return abs(x - round(x)) < 1e-6


def of(said, bars):
    """The swing a clock or an arrangement states as {"ratio", "unit"}, on its bars (objects or records); None where it
    states none, or where no pulse of any bar holds a pair of its notes."""
    if not said:
        return None

    def read(b):
        if not isinstance(b, dict):
            return float(b.start), float(b.length), [] if b.straight else b.pulses
        from .notation import Bar

        pulses = [] if b.get('straight') else Bar(b).pulses
        return float(b['start']), float(b['length']), [(float(o), float(d)) for o, d in pulses]

    swing = Swing(said['ratio'], said.get('unit', 0.5), [read(b) for b in bars])
    return swing if swing.spans else None


def checked(ratio, unit=0.5):
    """{"ratio", "unit"} of what a file states, or False where it says even; a ValueError where it is no swing."""
    ratio, unit = float(ratio), float(unit)
    if not LEAST <= ratio <= MOST or unit not in (0.25, 0.5, 1.0):
        raise ValueError(
            f'a swing is the share of a pair its first note takes, {LEAST} (even) to {MOST}, the pair of eighths '
            f'or of sixteenths (here {ratio:g} of a pair of {unit:g} beats)'
        )
    if abs(ratio - TRIPLET) < 0.006:
        ratio = TRIPLET
    return {'ratio': round(ratio, 4), 'unit': unit} if ratio > 0.505 else False


def sound(said):
    """A ValueError where the swing in a clock is none: {"ratio", "unit", "straight": [bars]}, False or nothing."""
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if said is None or said is False:
        return
    if (
        not isinstance(said, dict)
        or not number(said.get('ratio'))
        or not number(said.get('unit', 0.5))
        or not isinstance(said.get('straight', []), list)
        or not all(isinstance(b, int) for b in said.get('straight', []))
    ):
        raise ValueError('the swing in the clock is {"ratio", "unit"}, with the bars that stay even as "straight"')
    checked(said['ratio'], said.get('unit', 0.5))


def words(text):
    """What a score's words say of swing: a triplet's, even (False), or nothing (None)."""
    if EVEN.search(text):
        return False
    if not WORD.search(text):
        return None
    sixteenths = re.search(r'(?<!\d)16(?!\d)|sixteenth|十六', text, re.I)  # not the 16 of a tempo of 160
    quarters = re.search(r'\b(?:swing|swung)\s+quarters\b', text, re.I)  # as our own scores say it
    return {'ratio': TRIPLET, 'unit': 0.25 if sixteenths else 1.0 if quarters else 0.5}


def over(states):
    """The clock's swing of a song whose bars state what is in force, each {"ratio", "unit"}, False (even) or None (nothing
    said yet): the one most of them state, and the bars that are even. False where none swings, None where none says
    anything."""
    kinds = collections.Counter((s['ratio'], s['unit']) for s in states if s)
    if not kinds:
        return False if any(s is False for s in states) else None
    ratio, unit = kinds.most_common(1)[0][0]
    straight = [k + 1 for k, s in enumerate(states) if not s]
    return {'ratio': ratio, 'unit': unit, 'from': 'stated', **({'straight': straight} if straight else {})}


def stated(song):
    """The swing a music-production project gives the part that sings its tune, or, where that part has none, at least
    half of its pitched parts: the middle one of theirs. False where it says even, None where it says nothing."""
    by = {}
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    for t in song.project['tracks']:
        said = (t.get('performance') or {}).get('swing') if not t.get('drums') else None
        if isinstance(said, dict) and number(said.get('ratio')) and number(said.get('unit', 0.5)):
            by[t['id']] = (float(said.get('unit', 0.5)), float(said['ratio']))
    if not by:
        return None
    tune = collections.Counter(n.part for n in song.tune).most_common(1)
    if tune and tune[0][0] in by:
        unit, ratio = by[tune[0][0]]
    else:
        pitched = [t for t in song.project['tracks'] if t.get('notes') and not t.get('drums')]
        if 2 * len(by) < len(pitched):
            return None
        unit, ratio = sorted(by.values())[len(by) // 2]
    return checked(ratio, unit)


def found(song):
    """The swing of a song whose notes themselves are late, and each part's own: ({"ratio", "unit"}, {part: ratio}).
    In the beats of meters in quarters and halves nearly every off-beat stands alone between .58 and .78 of its beat, and
    their middle is no dotted eighth's. A whole triplet says nothing: a ballad over triplets does not swing. None where the
    song does not."""
    late, other = {}, 0
    for part, notes in song.notes.items():
        beats = collections.defaultdict(set)
        for n in notes:
            bar = song.bar_at(n.on + 0.06)  # a note played just before its beat belongs to it
            if bar.den in (2, 4):
                x = n.on + 0.06 - bar.start
                beats[bar.n, math.floor(x)].add(round(x % 1 - 0.06, 4))
        for places in beats.values():
            inner = [x for x in places if x > 0.1]
            early = [x for x in inner if x < 0.58]
            if not inner:
                continue
            if not 0.58 <= max(inner) <= 0.78 or not all(0.26 <= x <= 0.4 for x in early):
                other += 1
            elif not early:
                late.setdefault(part, []).append(max(inner))
    every = [x for xs in late.values() for x in xs]
    if len(every) < 12 or len(every) < 5 * other or statistics.median(every) > 0.73:
        return None
    near = lambda ratio: TRIPLET if abs(ratio - TRIPLET) < 0.02 else ratio
    own = {part: statistics.median(xs) for part, xs in late.items() if len(xs) >= 6}  # a band's players differ
    tune = collections.Counter(n.part for n in song.tune).most_common(1)
    return checked(near(own.get(tune[0][0] if tune else None, statistics.median(every)))), own


def settled(project):
    """A score or a lead sheet that states its swing writes its triplets as triplets: their places and ends are moved to
    the even ones beside the eighths, so that the last third falls with the late eighth (`Swing.evenly`). What lies on
    32nds is written even, and anything else goes where the swing plays it as written. A quicker row inside a pair (an
    eighth, then a triplet of sixteenths) goes as a whole: its first note lies on a 32nd too, and left there it would
    meet the next."""
    said = project['clock'].get('swing')
    if not said:
        return project
    from .song import stated_bars

    swing = of(said, stated_bars(project['clock']))
    if swing is None:  # a shuffle in 12/8 is written out
        del project['clock']['swing']
    if swing is None or said['unit'] > 0.5:
        return project

    def place(beat, first=()):
        if abs(beat * 8 - round(beat * 8)) < 0.02 and round(beat, 3) not in first:
            return beat
        sixths = round(beat * 6 / (2 * swing.unit)) * 2 * swing.unit / 6  # of a pair
        return swing.leaning(sixths) if abs(beat - sixths) < 0.004 else round(swing.back(beat), 6)

    for t in project['tracks']:
        first = set()  # the places on a 32nd at which such a row begins
        for n in t['notes']:
            end, base = n['on'] + n['duration'], swing.pair(n['on'])
            if base is not None and n['on'] > base + 1e-6 and swing.pair(end) == base and place(end) != end:
                first.add(round(n['on'], 3))
        for n in t['notes']:
            end = place(n['on'] + n['duration'], first)
            n['on'] = place(n['on'], first)
            n['duration'] = round(max(0.0, end - n['on']), 6)
    return project


def even(song):
    """The song as it is written even, its swing in its clock: the song itself where it does not swing, or where its clock
    says so already (False: its file says that it is even, whatever its notes look like)."""
    if song.swing is not None or song.project['clock'].get('swing') is False:
        return song
    from .song import Song

    said, how = stated(song), 'stated'
    tracks, harmony = song.project['tracks'], song.project.get('harmony')
    if said is False or said and of(said, song.bars) is None:
        return song
    if said is None:
        got, how = found(song), 'found'
        if got is None or not got[0]:
            return song
        said, own = got
        swing = of(said, song.bars)

        def written(by, beat):
            """The even place of a played one; a moment before a beat is that beat's own note, struck early."""
            place = beat if math.ceil(beat - 1e-9) - beat < 0.14 else by.back(beat)
            exact = round(place * 8) / 8  # a triplet written as .6667 of a beat
            return exact if abs(place - exact) < 0.001 else round(place, 6)

        def moved(n, by):
            on = written(by, float(n['on']))
            return {**n, 'on': on, 'duration': round(max(0.0, written(by, float(n['on']) + n['duration']) - on), 6)}

        tracks = [
            {**t, 'notes': [moved(n, Swing(own.get(t['id'], said['ratio']), 0.5, swing.bars)) for n in t['notes']]}
            for t in tracks
        ]

        def chord(h):
            start = song.bars[min(max(h['bar'], 1), len(song.bars)) - 1].start
            return {**h, 'beat': round(swing.back(start + h['beat']) - start, 6)} if h.get('beat') else h

        harmony = [chord(h) for h in harmony] if isinstance(harmony, list) else harmony
    clock = {**song.project['clock'], 'swing': {**said, 'from': how}}
    new = Song({**song.project, 'clock': clock, 'tracks': tracks, 'harmony': harmony}, song.source, tune=song._tune)
    if getattr(song, 'reading', None) is not None:
        new.reading = song.reading
    return new


def told(said, bars):
    """What the report says of it."""
    pair = {0.25: 'sixteenths', 0.5: 'eighths', 1.0: 'quarters'}[said['unit']]
    where = {'stated': 'as its file states', 'found': 'found in its notes'}.get(said.get('from'), 'as its file states')
    runs = []
    for b in bars:
        if not b.straight:
            if runs and runs[-1][1] == b.n - 1:
                runs[-1][1] = b.n
            else:
                runs.append([b.n, b.n])
    there = f', in bars {", ".join(f"{a}-{b}" if a != b else str(a) for a, b in runs)}' if said.get('straight') else ''
    return f'its {pair} are played long and short, {said["ratio"]:.2g} of each pair to the first ({where}{there}); the version is written even and swings with it'
