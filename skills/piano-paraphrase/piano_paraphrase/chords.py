"""Chord symbols and scales.

A chord knows its tones as (pitch class, degree): the degree gives the letter, so that a tone outside the key replaces
the scale step of the same letter and no other (C natural over Am6/C in E major takes the place of C sharp; B stays)."""

import re

LETTERS = 'CDEFGAB'
NATURAL = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
TOKEN = {
    '1': (0, 1),
    'b9': (1, 2),
    '9': (2, 2),
    '2': (2, 2),
    '#9': (3, 2),
    'b3': (3, 3),
    '3': (4, 3),
    '4': (5, 4),
    '11': (5, 4),
    '#11': (6, 4),
    'b5': (6, 5),
    '5': (7, 5),
    '#5': (8, 5),
    'b13': (8, 6),
    '6': (9, 6),
    '13': (9, 6),
    'bb7': (9, 7),
    'b7': (10, 7),
    '7': (11, 7),
}
_Q = {
    '': '1 3 5',
    'maj': '1 3 5',
    'M': '1 3 5',
    'm': '1 b3 5',
    'min': '1 b3 5',
    '-': '1 b3 5',
    '5': '1 5',
    '6': '1 3 5 6',
    'm6': '1 b3 5 6',
    '7': '1 3 5 b7',
    'maj7': '1 3 5 7',
    'M7': '1 3 5 7',
    'm7': '1 b3 5 b7',
    'min7': '1 b3 5 b7',
    '-7': '1 b3 5 b7',
    'mMaj7': '1 b3 5 7',
    'mmaj7': '1 b3 5 7',
    'mM7': '1 b3 5 7',
    '9': '1 3 5 b7 9',
    'maj9': '1 3 5 7 9',
    'M9': '1 3 5 7 9',
    'm9': '1 b3 5 b7 9',
    'add9': '1 3 5 9',
    'madd9': '1 b3 5 9',
    '6/9': '1 3 5 6 9',
    '69': '1 3 5 6 9',
    'm6/9': '1 b3 5 6 9',
    'm69': '1 b3 5 6 9',
    '11': '1 3 5 b7 9 11',
    'm11': '1 b3 5 b7 9 11',
    '13': '1 3 5 b7 9 13',
    'maj13': '1 3 5 7 9 13',
    'm13': '1 b3 5 b7 9 13',
    'sus2': '1 2 5',
    'sus4': '1 4 5',
    'sus': '1 4 5',
    '7sus4': '1 4 5 b7',
    '7sus': '1 4 5 b7',
    '9sus4': '1 4 5 b7 9',
    '9sus': '1 4 5 b7 9',
    '13sus': '1 4 5 b7 9 13',
    '13sus4': '1 4 5 b7 9 13',
    'dim': '1 b3 b5',
    'o': '1 b3 b5',
    'dim7': '1 b3 b5 bb7',
    'o7': '1 b3 b5 bb7',
    'm7b5': '1 b3 b5 b7',
    'ø': '1 b3 b5 b7',
    'ø7': '1 b3 b5 b7',
    'm9b5': '1 b3 b5 b7 9',
    'aug': '1 3 #5',
    '+': '1 3 #5',
    '7#5': '1 3 #5 b7',
    '+7': '1 3 #5 b7',
    'aug7': '1 3 #5 b7',
    'maj7#5': '1 3 #5 7',
    '7b5': '1 3 b5 b7',
    '7b9': '1 3 5 b7 b9',
    '7#9': '1 3 5 b7 #9',
    '7#11': '1 3 5 b7 #11',
    'maj7#11': '1 3 5 7 #11',
    '7b13': '1 3 5 b7 b13',
    '7#5#9': '1 3 #5 b7 #9',
    '7b9b13': '1 3 5 b7 b9 b13',
    '9#11': '1 3 5 b7 9 #11',
    'maj9#11': '1 3 5 7 9 #11',
    'maj13#11': '1 3 5 7 9 #11 13',
    '6/9#11': '1 3 5 6 9 #11',
    '69#11': '1 3 5 6 9 #11',
    '7sus4b9': '1 4 5 b7 b9',
    '7susb9': '1 4 5 b7 b9',
    'm7b9': '1 b3 5 b7 b9',
    'maj7sus2': '1 2 5 7',
    'sus2sus4': '1 2 4 5',
    'sus4add9': '1 2 4 5',
    'add11': '1 3 5 11',
    'madd11': '1 b3 5 11',
    'add#11': '1 3 5 #11',
    'maj7sus4': '1 4 5 7',
}
QUALITY = {k: tuple(v.split()) for k, v in _Q.items()}
_NAME = re.compile(r'([A-Ga-g])([#b♯♭]{0,2})')


def note_pc(name):
    m = _NAME.fullmatch(name)
    if not m:
        raise ValueError(f'not a note name: {name!r}')
    return (NATURAL[m.group(1).upper()] + sum(1 if c in '#♯' else -1 for c in m.group(2))) % 12


def pitch(value):
    """60, 'C4' or 'F#5' as a MIDI number (C4 is 60)."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    m = re.fullmatch(r'([A-Ga-g][#b♯♭]{0,2})(-?\d)', str(value).strip())
    if not m:
        raise ValueError(f'not a pitch: {value!r}')
    letter = NATURAL[m.group(1)[0].upper()] + sum(1 if c in '#♯' else -1 for c in m.group(1)[1:])
    return letter + 12 * (int(m.group(2)) + 1)


def name(p):
    return 'C C# D Eb E F F# G G# A Bb B'.split()[p % 12] + str(p // 12 - 1)


TENSIONS = ('9', 'b9', '#9', '11', '#11', '13', 'b13')


class Chord:
    """One chord symbol over a span of beats."""

    def __init__(self, symbol, start=0.0, end=0.0, transpose=0):
        self.symbol, self.start, self.end = symbol, start, end
        text = symbol.strip().replace('Δ', 'maj')
        m = re.fullmatch(r'([A-Ga-g][#b♯♭]{0,2})(.*?)(?:/([A-Ga-g][#b♯♭]{0,2}))?', text)
        if not m or m.group(2) not in QUALITY:
            raise ValueError(f'unknown chord symbol: {symbol!r}')
        self.letter = m.group(1)[0].upper()
        self.root = (note_pc(m.group(1)) + transpose) % 12
        self.bass = (note_pc(m.group(3)) + transpose) % 12 if m.group(3) else self.root
        self.quality = m.group(2)
        self.tones = tuple(((self.root + TOKEN[t][0]) % 12, TOKEN[t][1], t) for t in QUALITY[self.quality])
        self.transposed = transpose % 12
        self.pcs = frozenset(p for p, _, _ in self.tones)
        self.all = self.pcs | {self.bass}
        self.colour = frozenset(p for p, _, t in self.tones if t in ('b3', '3', 'b7', '7', 'bb7', '6', '4', '2'))
        altered = [p for p, _, t in self.tones if t in ('b5', '#5', 'b9', '#9', '#11', 'b13')]
        third = [p for p, _, t in self.tones if t in ('b3', '3')] or [p for p, _, t in self.tones if t in ('4', '2')]
        seventh = [p for p, _, t in self.tones if t in ('b7', '7', 'bb7', '6')]
        self.defining = frozenset(third + seventh + altered)
        self.third = frozenset(third + altered)
        self.core = frozenset(
            p for p, _, t in self.tones if t in ('1', 'b3', '3', '4', '2', '5', 'b5', '#5', 'b7', '7', 'bb7', '6')
        )
        self.fifth = next((p for p, d, _ in self.tones if d == 5), self.root)
        # every written tension: the jazz grip's and the tension check's
        self.tensions = frozenset(p for p, _, t in self.tones if t in TENSIONS)

    def spelled(self):
        """{letter: pitch class} of the tones, as the symbol spells them (nothing when it was transposed: no spelling is
        known then)."""
        if self.transposed:
            return {}
        i = LETTERS.index(self.letter)
        return {LETTERS[(i + d - 1) % 7]: p for p, d, _ in self.tones}

    def __repr__(self):
        return f'{self.symbol}@{self.start:g}-{self.end:g}'


_MAJOR = (0, 2, 4, 5, 7, 9, 11)
TONICS = {
    'C': 0,
    'G': 7,
    'D': 2,
    'A': 9,
    'E': 4,
    'B': 11,
    'F#': 6,
    'C#': 1,
    'F': 5,
    'Bb': 10,
    'Eb': 3,
    'Ab': 8,
    'Db': 1,
    'Gb': 6,
    'Cb': 11,
}


def collection(tonic):
    """The seven steps of a major key, {letter: pitch class}."""
    i, root = LETTERS.index(tonic[0]), TONICS[tonic]
    return {LETTERS[(i + k) % 7]: (root + s) % 12 for k, s in enumerate(_MAJOR)}


def find_collection(weights, flats=0, sharps=0):
    """The major collection (its relative minor is the same one) that holds most of the weighted pitch classes; spelled
    with the accidentals the song's symbols use more."""
    best, score = None, None
    for tonic in TONICS:
        pcs = set(collection(tonic).values())
        s = sum(w for p, w in weights.items() if p in pcs) - sum(w for p, w in weights.items() if p not in pcs)
        s += (
            1e-3
            * (
                (flats - sharps)
                if 'b' in tonic or tonic == 'F'
                else (sharps - flats)
                if '#' in tonic or tonic in 'GDAEB'
                else 0
            )
            / max(1, flats + sharps)
        )
        s -= 1e-6 * len(tonic)
        if score is None or s > score:
            best, score = tonic, s
    return best


def nearest(keys, chord, known):
    """The keys of a stroke as a row may add them (`known`, its `scale`): one that is neither such a step nor a tone of the
    chord, as a figure's approach from a semitone or its own sixth can be, goes to the nearest free key that is."""
    ok = known | chord.all
    out = [p for p in keys if p % 12 in ok]
    for p in sorted(p for p in keys if p % 12 not in ok):
        q = next((q for k in (1, 2, 3) for q in (p - k, p + k) if q % 12 in ok and q not in out), None)
        if q is not None:
            out.append(q)
    return sorted(out)


def scale_over(chord, key, known=None):
    """The pitch classes a run takes over a chord: the key's steps, each chord tone in the place of the step of its own
    letter. A chord with two or more tones outside the key is a visit to another one: the nearest collection that
    holds the whole chord. `known`: the pitch classes a row may add; a step that is none of them, nor a tone of the
    chord, is left out."""
    if known is not None:
        return frozenset(p for p in scale_over(chord, key) if p in known or p in chord.all)
    steps = dict(collection(key)) if isinstance(key, str) else dict(key)
    here = set(steps.values())
    if len(chord.pcs - here) >= 2:
        whole = [set(collection(t).values()) for t in TONICS if chord.pcs <= set(collection(t).values())]
        if whole:
            return frozenset(min(whole, key=lambda c: (len(c - here), sorted(c))))
    letters = chord.spelled()
    if letters:
        for letter, p in letters.items():
            if p not in steps.values() or steps[letter] == p:
                steps[letter] = p
            # a tone the key has under another letter (a sharp written as a flat) changes nothing
    else:
        for p in chord.pcs:
            if p not in steps.values():
                near = [k for k, v in steps.items() if (v - p) % 12 in (1, 11) and v not in chord.pcs]
                if near:
                    steps[near[0]] = p
    return frozenset(steps.values())
