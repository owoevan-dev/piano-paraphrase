"""The settings: which mode a call runs in, and the one profile every part of the plug-in reads.

Legacy mode (one setting, the tune and chords only) keeps giving the notes it always gave: the setting stays a plain
integer and nothing here is used. New mode (the song's own parts, four settings) resolves the settings once into a
`Level`, an `int` whose value is the floridness band, so that every comparison, lookup, format and JSON dump of the
setting sees the same integer as before; it carries the four sliders and the other settings. A consumer of another
slider reads it through `difficulty`, `freedom` or `arc`, which return a plain integer unchanged."""

import collections
import math

from .hands import LEVELS

PARTS = ('double', 'comp', 'drums', 'bass', 'counter')
HANDS = {'octave': 12, 'ninth': 14, 'tenth': 16}
SLIDERS = ('difficulty', 'floridness', 'freedom', 'arc')
# with --parts given families, these make a call new mode
NEW_OPTIONS = SLIDERS + ('hand', 'form', 'colour', 'preset')
PRESETS = {str(n): {s: float(n) for s in SLIDERS} for n in range(1, 6)}
# the estimate's quartiles over 43 songs with parts
BARS_Q1, BARS_Q3 = 40, 96
SPREAD_Q1, SPREAD_Q3 = 0.48, 0.80
FAMILIES_Q1, FAMILIES_Q3 = 3, 5
# the design's caps by the floridness: how full the left hand plays at most, how strong a phrase its tune is set for, and
# how strong one is where the right hand moves on between the tune's notes: up to 4 none is, then the strongest first
HANDS_FULL = {1: 0.25, 2: 0.39, 3: 0.61, 4: 0.91, 5: 1.0}
TUNE_FULL = {1: 0.35, 2: 0.61, 3: 0.89, 4: 0.89, 5: 1.0}
MOVES_FROM = {1: 1.01, 2: 1.01, 3: 1.01, 4: 1.01, 5: 0.36}


class Level(int):
    """The setting in new mode: an int (the floridness band) that carries the profile. Immutable: a copy is itself."""

    def __new__(
        cls,
        floridness,
        difficulty,
        freedom,
        arc,
        parts=PARTS,
        colour=False,
        hand='octave',
        form=None,
        estimated=None,
        reasons=None,
    ):
        for name, v in (('floridness', floridness), ('difficulty', difficulty), ('freedom', freedom), ('arc', arc)):
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not 1.0 <= v <= 5.0:
                raise ValueError(f'{name} is a number from 1.0 to 5.0 (not {v!r})')
        if hand not in HANDS:
            raise ValueError(f'hand is one of {", ".join(HANDS)} (not {hand!r})')
        unknown = [p for p in parts if p not in PARTS]
        if unknown:
            raise ValueError(f'parts are some of {", ".join(PARTS)}, or none (not {", ".join(unknown)})')
        self = super().__new__(cls, int(math.floor(floridness)))
        self.floridness, self.difficulty, self.freedom, self.arc = (
            float(floridness),
            float(difficulty),
            float(freedom),
            float(arc),
        )
        self.parts, self.colour, self.hand, self.form = tuple(p for p in PARTS if p in parts), bool(colour), hand, form
        self.estimated, self.reasons = dict(estimated or {}), dict(reasons or {})
        return self

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        return (
            Level,
            (
                self.floridness,
                self.difficulty,
                self.freedom,
                self.arc,
                self.parts,
                self.colour,
                self.hand,
                self.form,
                self.estimated,
                self.reasons,
            ),
        )

    def settings(self):
        """The profile as the plan and the arrangement keep it: effective values, the estimate and its reasons."""
        return {
            'schema': 'piano-paraphrase/settings-1',
            'difficulty': self.difficulty,
            'floridness': self.floridness,
            'freedom': self.freedom,
            'arc': self.arc,
            'parts': list(self.parts),
            'colour': self.colour,
            'hand': self.hand,
            'form': self.form,
            'estimated': self.estimated,
            'reasons': self.reasons,
        }


SETTINGS_KEYS = {
    'schema',
    'difficulty',
    'floridness',
    'freedom',
    'arc',
    'parts',
    'colour',
    'hand',
    'form',
    'estimated',
    'reasons',
}


def settings_problems(d, band_):
    """What is wrong with a plan's `settings`, each as a sentence; `band_` is the plan's `floridness`."""
    if not isinstance(d, dict):
        return ['settings is an object (what new mode recorded)']
    bad = [f'settings has no field {k!r}' for k in sorted(set(d) - SETTINGS_KEYS)]
    if d.get('schema') != 'piano-paraphrase/settings-1':
        bad.append('settings: schema is "piano-paraphrase/settings-1"')
    for s in SLIDERS:
        v = d.get(s)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 1.0 <= v <= 5.0:
            bad.append(f'settings: {s} is a number from 1.0 to 5.0 (not {v!r})')
    parts = d.get('parts')
    if not isinstance(parts, list) or any(p not in PARTS for p in parts) or len(set(parts)) != len(parts):
        bad.append(f'settings: parts is a list of some of {", ".join(PARTS)} (not {parts!r})')
    if not isinstance(d.get('colour'), bool):
        bad.append('settings: colour is true or false')
    if d.get('hand') not in HANDS:
        bad.append(f'settings: hand is one of {", ".join(HANDS)}')
    if d.get('form') not in (None, 'own'):
        bad.append('settings: form is "own" or null')
    if not isinstance(d.get('estimated', {}), dict) or not isinstance(d.get('reasons', {}), dict):
        bad.append('settings: estimated and reasons are objects')
    f = d.get('floridness')
    if not bad and int(math.floor(f)) != band_:
        bad.append(
            f"settings: floridness {f} is not in band {band_}, the plan's floridness: change the two together (the plan's is the whole "
            "part of the settings')"
        )
    return bad


def restated(d):
    """A plan's `settings` with the reason of each slider true of its value: one the plan's writer changed since says so
    (4.0 stood as `preset 3`)."""
    reasons = dict(d.get('reasons') or {})
    for s in SLIDERS:
        why, v = str(reasons.get(s, '')), d.get(s)
        was = (
            why[7:]
            if why.startswith('preset ')
            else why.split('played at ')[1].split(':')[0]
            if ', played at ' in why
            else None
        )
        if was is None and why not in ('', CHANGED, 'set by you'):
            was = (d.get('estimated') or {}).get(s)  # the song's own estimate
        try:
            if was is not None and abs(float(was) - v) > 1e-9:
                reasons[s] = CHANGED
        except (TypeError, ValueError):
            pass
    return {**d, 'reasons': reasons}


CHANGED = 'changed in the plan'


def from_settings(d):
    """The profile a plan recorded (checked by `settings_problems` first)."""
    return Level(
        d['floridness'],
        d['difficulty'],
        d['freedom'],
        d['arc'],
        d['parts'],
        d['colour'],
        d['hand'],
        d['form'],
        d.get('estimated'),
        d.get('reasons'),
    )


def band(level):
    return int(level)


def difficulty(level):
    """The difficulty band a consumer of the hand's limits reads: the setting itself in legacy mode."""
    return int(math.floor(level.difficulty)) if isinstance(level, Level) else level


def freedom(level):
    return int(math.floor(level.freedom)) if isinstance(level, Level) else level


def planning(level):
    """The hand the planner judges techniques by: the floridness band's own, at every difficulty, so that the plan is
    the floridness's and the difficulty decides only how much of it the hand keeps (and, where the hand cannot hold
    it, how far `give_way` lowers the floridness); a higher difficulty then never plays less. The setting itself in
    legacy mode."""
    if not isinstance(level, Level) or abs(level.difficulty - int(level)) <= 1e-9:
        return level
    if '_planned' not in level.__dict__:  # asked for every technique of every row (a twentieth of the time)
        level._planned = Level(
            level.floridness,
            float(int(level)),
            level.freedom,
            level.arc,
            level.parts,
            level.colour,
            level.hand,
            level.form,
            level.estimated,
            level.reasons,
        )
    return level._planned


def stepped_to(level, floridness, why):
    """The profile at another floridness, the slider's reason replaced by `why` (where a hand of this difficulty cannot
    hold what the floridness asks, the floridness gives way, not the difficulty)."""
    reasons = {**level.reasons, 'floridness': why}
    return Level(
        floridness,
        level.difficulty,
        level.freedom,
        level.arc,
        level.parts,
        level.colour,
        level.hand,
        level.form,
        level.estimated,
        reasons,
    )


def arc(level):
    return int(math.floor(level.arc)) if isinstance(level, Level) else level


def width(level):
    """The widest struck chord (W): 12 unless a new-mode profile names a wider hand."""
    return HANDS[level.hand] if isinstance(level, Level) else 12


def between(level, table, slider):
    """A table by band (1-5) read at the setting: `table[level]` for a plain integer; for a profile, the slider's value
    read between its two bands (the brilliance ceiling interpolated, and so the dynamics' level by the arc)."""
    if not isinstance(level, Level):
        return table[level]
    v = getattr(level, slider)
    lo = int(math.floor(v))
    hi = min(5, lo + 1)
    return table[lo] + (table[hi] - table[lo]) * (v - lo)


class Limits(tuple):
    """A row of the hand model's limits that names the hand's span too (`width`)."""

    width = 12


def limits(level):
    """The hand model's row for this setting. Legacy mode: `LEVELS` itself. A profile: its difficulty's row, or between
    two rows the time limits interpolated and rounded up to 0.1 ms, the attack rate rounded down, the roll reach and
    step of the band; with the profile's hand as its span."""
    if not isinstance(level, Level):
        return LEVELS[difficulty(level)]
    if level.difficulty == int(level.difficulty):
        row = LEVELS[difficulty(level)]
    else:
        lo = int(math.floor(level.difficulty))
        t = level.difficulty - lo
        a, b = LEVELS[lo], LEVELS[lo + 1]
        up = [math.ceil((x + (y - x) * t) * 10 - 1e-9) / 10 for x, y in zip(a[1:6], b[1:6])]
        row = (int(math.floor(a[0] + (b[0] - a[0]) * t + 1e-9)), *up, a[6], a[7])
    out = Limits(row)
    out.width = HANDS[level.hand]
    return out


def has_parts(song):
    """Whether a track beside the tune has a note (drums count): the song's own parts can be taken in. A track that
    leads somewhere counts where another leads and it plays beside it (two parts that hand the tune to and fro were
    each taken for the tune alone)."""
    spans = collections.defaultdict(list)
    for s in song.sections:
        for a, b, p in song.leads.get(s.id) or []:
            spans[p].append((a, b))
    if any(ns for p, ns in song.notes.items() if p not in spans):
        return True
    tune = {(n.part, n.id) for n in song.tune}
    return any(
        a - 1e-6 <= n.on < b - 1e-6
        for p, ns in song.notes.items()
        for n in ns
        if (p, n.id) not in tune and not any(a - 1e-6 <= n.on < b - 1e-6 for a, b in spans[p])
        for q, mine in spans.items()
        if q != p
        for a, b in mine
    )


def legacy(setting, options, song, base=None):
    """Legacy mode when the positional setting is given, no phase-four option but `--parts=none` is, and the song has no
    parts or the parts are off. An earlier plan of new mode (`base`, `auto --plan`) is planned again in new mode (a
    lead sheet's locked rows were refused at a positional setting), unless the parts are off."""
    if setting is None or any(k in options for k in NEW_OPTIONS):
        return False
    parts = options.get('parts')
    if parts is None and isinstance(base, dict) and 'settings' in base:
        return False
    if parts is not None and parts != 'none':
        return False
    return parts == 'none' or not has_parts(song)


def parse_parts(word):
    if word is None:
        return None
    if word == 'none':
        return ()
    names = [w.strip() for w in word.split(',') if w.strip()]
    bad = [w for w in names if w not in PARTS]
    if bad or not names or 'none' in names:
        raise ValueError(f'--parts is none, or some of {", ".join(PARTS)} by commas (not {word!r})')
    return tuple(names)


def tune_rate(song):
    """The tune's busiest second: the most tune attacks inside one second, sliding (as H2 counts), over the whole song."""
    ts = sorted({round(song.seconds(n.on), 4) for n in song.tune})
    best, j = 0, 0
    for i, t in enumerate(ts):
        while ts[j] < t - 1.0 + 1e-9:
            j += 1
        best = max(best, i - j + 1)
    return best


def estimate(song, families=None):
    """Each slider from the song alone, with its reason. `families` is how many families of parts the song has
    (parts.py); None leaves the floridness at the difficulty's value."""
    rate = tune_rate(song)
    covering = next((lv for lv in range(1, 6) if LEVELS[lv][0] >= rate), None)
    d = max(3, covering or 5)
    reasons = {
        'difficulty': f'the tune itself strikes {rate} times in its busiest second; band {d} allows '
        f'{LEVELS[d][0]} a second' + ('' if covering else ', which the tune exceeds (its own speed is kept)')
    }
    f = d
    if families is not None and families < FAMILIES_Q1:
        f, reasons['floridness'] = (
            max(1, d - 1),
            f'{families} families of parts, fewer than most songs (3): one band plainer',
        )
    elif families is not None and families >= FAMILIES_Q3:
        f, reasons['floridness'] = min(5, d + 1), f'all {families} families of parts: one band fuller'
    else:
        reasons['floridness'] = 'as the difficulty' + (
            '' if families is None else f' ({families} families of parts, as most songs)'
        )
    bars = len(song.bars)
    fr = 4 if bars < BARS_Q1 else 2 if bars > BARS_Q3 else 3
    reasons['freedom'] = f'{bars} bars' + (
        ': short, room to add' if fr == 4 else ': long, little to add' if fr == 2 else ''
    )
    energies = [s.energy for s in song.sections]
    spread = max(energies) - min(energies) if energies else 0.0
    a = 2 if spread < SPREAD_Q1 else 4 if spread > SPREAD_Q3 else 3
    reasons['arc'] = f"the sections' strength spans {spread:.2f}" + (
        ': gentle' if a == 2 else ': wide' if a == 4 else ''
    )
    return (
        {'difficulty': float(d), 'floridness': float(f), 'freedom': float(fr), 'arc': float(a)},
        reasons,
        {'tune_rate': rate},
    )


def resolve(song, setting=None, options=None, families=None):
    """New mode's profile: a preset or the positional setting first, the estimate for every slider nothing else names,
    explicit sliders last. Conflicting selectors are refused before anything is written."""
    o = dict(options or {})
    if o.get('preset') is not None and setting is not None:
        raise ValueError('give either a setting or --preset, not both')
    base = {}
    if o.get('preset') is not None:
        if o['preset'] not in PRESETS:
            raise ValueError(f'--preset is one of {", ".join(PRESETS)} (not {o["preset"]!r})')
        base = dict(PRESETS[o['preset']])
    elif setting is not None:
        base = dict(PRESETS[str(setting)])
    # the estimate is the song's, whatever else names the floridness
    if families is None:
        from .parts import families as read

        families = len(read(song)) if has_parts(song) else 0
    est, reasons, evidence = estimate(song, families)
    values, why = {}, {}
    for s in SLIDERS:
        if o.get(s) is not None:
            try:
                values[s] = float(o[s])
            except ValueError:
                raise ValueError(f'--{s} is a number from 1.0 to 5.0 (not {o[s]!r})') from None
            why[s] = 'set by you'
        elif s in base:
            values[s] = base[s]
            why[s] = f'preset {o.get("preset") or setting}'
        else:
            values[s] = est[s]
            why[s] = reasons[s]
    parts = parse_parts(o.get('parts'))
    if o.get('form') not in (None, 'own'):
        raise ValueError(f'--form is own (not {o["form"]!r})')
    if o.get('colour') not in (None, 'on', 'off'):
        raise ValueError(f'--colour is on or off (not {o["colour"]!r})')
    return Level(
        values['floridness'],
        values['difficulty'],
        values['freedom'],
        values['arc'],
        PARTS if parts is None else parts,
        o.get('colour') == 'on',
        o.get('hand') or 'octave',
        o.get('form'),
        estimated={**est, **evidence},
        reasons=why,
    )
