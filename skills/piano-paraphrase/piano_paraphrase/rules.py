"""A plan by rules: rows from the song's sections, a technique for each hand in every row, chosen together for the whole
song, then register, fills, joins, dynamics and the ending.

Fixed are the aims: the tune kept, a rise and fall that follow the song, a return that is recognised and not copied, one
quiet place, one gesture kept for the high point. The means are drawn from the song and from the seed, so two songs, or
two seeds, do not end up alike. The result is an ordinary plan: every line of it can be changed by hand.

Every technique is tried on the row itself before it is chosen (`Trials`): how many notes a second it gives there, and
whether the hand can do it at this setting."""

import collections
import difflib
import math
import random
import re
import statistics

from .chords import TONICS
from . import cards, hands, left, profile
from .engine import CEILING, Engine
from .plan import (
    OF_IDEA,
    Frame,
    chosen_tune,
    fills_of,
    key_of,
    motifs_of,
    motifs_played,
    occurrence_problems,
    occurrences,
    part_of,
    phrase_of,
    shaped,
)
from .song import EPS, clock_of, tail

# what a figure is by its motion, the rhythm it gives a theme, and between which brilliances it is at home (0 plain, 1
# everything the instrument has)
LEFT = {
    'hold': ('singing', 'still', 0.0, 0.24),
    'bells': ('singing', 'still', 0.0, 0.20),
    'rock': ('flowing', 'broken', 0.05, 0.45),
    'wave': ('flowing', 'broken', 0.22, 0.72),
    'rush': ('flowing', 'broken', 0.58, 1.0),
    'bounce': ('leaping', 'bass and chord', 0.10, 0.62),
    'leap': ('leaping', 'bass and chord', 0.52, 1.0),
    'pillar': ('leaping', 'broken', 0.62, 1.0),
    'line': ('singing', 'the band', 0.28, 0.85),
    'kit': ('driving', 'the band', 0.20, 0.75),
    'pulse': ('driving', 'beat', 0.40, 0.80),
    'tremolo': ('driving', 'beat', 0.45, 0.90),
    'march': ('driving', 'steps', 0.50, 0.90),
    'alberti': ('flowing', 'broken', 0.05, 0.45),
    'nocturne': ('flowing', 'broken', 0.12, 0.62),
    'boogie': ('driving', 'bass line', 0.35, 0.85),
    'walking': ('driving', 'bass line', 0.3, 0.8),
    'shell': ('singing', 'jazz', 0.12, 0.6),
    'drone': ('singing', 'still', 0.0, 0.3),
    'hemiola': ('leaping', 'bass and chord', 0.2, 0.7),
    'stride': ('leaping', 'bass and chord', 0.4, 0.95),
    'habanera': ('driving', 'bass line', 0.2, 0.7),
    'montuno': ('driving', 'beat', 0.4, 0.9),
    'motor': ('driving', 'broken', 0.35, 0.85),
    'deep_dyads': ('leaping', 'bass and chord', 0.3, 0.8),
    'pedal_line': ('singing', 'still', 0.05, 0.45),
}
TUNE = {
    'single': (None, 0.0, 0.48),
    'sixths': ('singing', 0.08, 0.45),
    'octaves': ('leaping', 0.22, 0.66),
    'chords': ('leaping', 0.36, 0.90),
    'drive': ('driving', 0.55, 1.0),
    'shake': ('driving', 0.70, 1.0),
    'ripple': ('flowing', 0.18, 0.58),
    'layers': ('flowing', 0.72, 1.0),
    'tenor': ('singing', 0.12, 0.58),
    'left': ('singing', 0.28, 0.72),
    'hammer': ('driving', 0.68, 1.0),
    'thirds': ('singing', 0.08, 0.45),
    'restruck': ('driving', 0.4, 0.85),
    'moving_inner': ('flowing', 0.35, 0.8),
    'ornament': ('singing', 0.1, 0.5),
    'block': ('leaping', 0.4, 0.85),
    'chorale': ('singing', 0.15, 0.55),
    'rolled': ('singing', 0.1, 0.5),
}
# between which strengths of the song each sounds like itself, whatever the setting: a lace round a middle voice is no
# shout, filled octaves no whisper
LOUD = {
    'single': (0, 0.62),
    'sixths': (0.08, 0.62),
    'octaves': (0.34, 0.95),
    'chords': (0.46, 1),
    'drive': (0.58, 1),
    'shake': (0.7, 1),
    'ripple': (0.12, 0.64),
    'layers': (0.75, 1),
    'tenor': (0.1, 0.6),
    'left': (0.2, 0.72),
    'hammer': (0.75, 1),
    'hold': (0, 0.5),
    'bells': (0, 0.3),
    'rock': (0, 0.62),
    'wave': (0.12, 0.85),
    'rush': (0.55, 1),
    'bounce': (0.1, 0.82),
    'leap': (0.5, 1),
    'pillar': (0.6, 1),
    'line': (0.3, 1),
    'kit': (0.28, 0.95),
    'pulse': (0.35, 0.9),
    'tremolo': (0.5, 1),
    'march': (0.45, 1),
    'alberti': (0, 0.6),
    'nocturne': (0, 0.7),
    'boogie': (0.3, 1),
    'walking': (0.2, 0.9),
    'shell': (0, 0.75),
    'drone': (0, 0.45),
    'hemiola': (0.15, 0.9),
    'stride': (0.35, 1),
    'habanera': (0.15, 0.85),
    'montuno': (0.3, 1),
    'thirds': (0.05, 0.6),
    'restruck': (0.35, 1),
    'moving_inner': (0.3, 0.95),
    'ornament': (0, 0.65),
    'block': (0.35, 1),
    'motor': (0.3, 1),
    'deep_dyads': (0.25, 0.95),
    'pedal_line': (0, 0.6),
    'chorale': (0.1, 0.7),
    'rolled': (0, 0.65),
}
OWN = ('tenor', 'layers', 'left', 'hammer', 'block', 'chorale')  # these settings place both hands
VARIANTS = ('leap:gallop',)  # a figure played another way, chosen as a figure of its own (at 5)
# figures whose bass may be struck with its octave, or alone (`octave`)
OCTAVE_BASS = ('kit', 'pulse', 'line', 'leap')
# what is special only while it is seldom, a share of the song
MOST = {
    'hammer': 0.08,
    'layers': 0.14,
    'left': 0.12,
    'tenor': 0.30,
    'shake': 0.15,
    'ripple': 0.22,
    'tremolo': 0.10,
    'march': 0.08,
    'hemiola': 0.1,
    'stride': 0.3,
    'habanera': 0.2,
    'montuno': 0.2,
    'alberti': 0.35,
    'drone': 0.3,
    'ornament': 0.3,
    'block': 0.2,
    'restruck': 0.25,
    'chorale': 0.25,
    'rolled': 0.3,
    'pedal_line': 0.3,
    'deep_dyads': 0.3,
}
KEPT = {
    5: ('layers', 'hammer', 'gallop'),
    4: ('layers', 'hammer', 'pillar'),
    3: ('pillar', 'drive', 'leap'),
    2: ('chords', 'wave'),
    1: ('octaves', 'sixths'),
}
# at setting 1 a song led by these keeps sixths for its high point, any other octaves
SOFT = ('singing', 'flowing')
# fills at 1 and in quiet rows
GENTLE = {
    'flowing': ['arpeggio', 'echo'],
    'leaping': ['turn', 'arpeggio'],
    'driving': ['scale', 'turn'],
    'singing': ['echo', 'turn'],
}
KEEP = 36  # options kept for every row, the cheapest first
MIDDLE = {
    'single': 73,
    'sixths': 76,
    'octaves': 80,
    'chords': 81,
    'drive': 82,
    'shake': 82,
    'ripple': 76,
    'tenor': 61,
    'left': 52,
    'layers': 71,
    'hammer': 80,
    'thirds': 76,
    'restruck': 80,
    'moving_inner': 80,
    'ornament': 73,
    'block': 78,
    'chorale': 72,
    'rolled': 74,
}


def wished(b):
    """Notes a second for a brilliance: our own pieces written by hand run from 4 (hush) over 7 (theme), 19 (verse) and
    28 (chorus) to 29 (the last chorus)."""
    return 3 + 26 * b


# ---- the song in rows
class Phrase:
    def __init__(self, song, section, first, last, turn=0):
        self.song, self.section, self.first, self.last = song, section, first, last
        self.group = (turn, section.first)  # which time through the song, which section
        self.a, self.b = song.bars[first - 1].start, song.bars[last - 1].end
        self.sec = song.seconds(self.b) - song.seconds(self.a)
        self.key, self.energy, self.part = section.key, section.energy, None
        self.read([n for n in song.tune if self.a - EPS <= n.on < self.b - EPS])
        chords = [c for c in song.chords if c.start < self.b - 0.01 and c.end > self.a + 0.01]
        self.pace = len(chords) / (last - first + 1)
        self.drums = sum(self.a <= t < self.b for t in song.kick) + sum(self.a <= t < self.b for t in song.snare)
        self.snares = sum(self.a <= t < self.b for t in song.snare)
        self.basses = sum(self.a <= n.on < self.b for n in song.bass)
        self.stops = [(x, y) for x, y in song.silences if x < self.b and y > self.a]
        self.theme, self.turn, self.does, self.high = None, 0, 'statement', False

    def read(self, notes):
        self.notes = notes
        self.rate = len(notes) / self.sec
        self.sounding = sum(min(n.end, self.b) - n.on for n in notes) / (self.b - self.a)
        self.median = statistics.median([n.pitch for n in notes]) if notes else None
        self.long = sum(min(n.end, self.b) - n.on for n in notes if n.dur >= 1.9) / (self.b - self.a)

    @property
    def bars(self):
        return self.last - self.first + 1

    def spec(self, **more):
        out = {'section': self.section.id, 'from': self.first, 'to': self.last, 'energy': round(self.energy, 2), **more}
        return out


def cut(song, s):
    """A section's bars in rows of about four, cut where the tune breathes and not through a held note."""
    n = s.last - s.first + 1
    if n <= 3:
        return [(s.first, s.last)]
    size = {1: 2.2, 2: 0.7, 3: 0.8, 4: 0.0, 5: 0.9, 6: 1.1}

    def line(bar):  # how bad a cut before this bar is
        t = song.bars[bar - 1].start
        held = any(m.on < t - 0.1 and m.end > t + 0.4 for m in song.tune)
        rest = not any(m.on < t - EPS and m.end > t - 0.45 for m in song.tune)
        new = any(abs(c.start - t) < 0.01 for c in song.chords)
        return (0.9 if held else 0) - (0.2 if rest else 0) + (0 if new else 0.3) + (0.15 if (bar - s.first) % 4 else 0)

    best = {0: (0.0, ())}
    for k in range(1, n + 1):
        options = []
        for d, c in size.items():
            if k - d in best:
                options.append((best[k - d][0] + c + (line(s.first + k - d) if k - d else 0), best[k - d][1] + (k,)))
        best[k] = min(options)
    ends = best[n][1]
    return [(s.first + a, s.first + b - 1) for a, b in zip((0,) + ends, ends)]


def other_line(song, p):
    """Where nobody leads, or the lead hardly plays: the part that has a line of its own there, as (part, notes)."""
    roles = {'melody': 3.0, 'countermelody': 3.0, 'accent': 1.6, 'harmony': 1.2, 'texture': 1.2, 'rhythm': 0.5}
    options = []
    for t in song.project['tracks']:
        if t.get('drums') or t.get('role') not in roles:
            continue
        got = song.line(t['id'], p.a, p.b)
        if len(got) < max(3, 1.2 * p.bars):
            continue
        rate = len(got) / p.sec
        cover = len({song.bar_at(n.on).n for n in got}) / p.bars
        med = statistics.median(n.pitch for n in got)
        if not 0.3 <= rate <= 6 or med < 50 or cover < 0.5:
            continue
        pitches = len({n.pitch for n in got})
        score = round(roles[t['role']] * cover * min(1, pitches / 4) - abs(med - 70) / 30, 6)
        options.append((-score, t['id'], got))
    # equal scores: the part named first in the alphabet, whatever the order of the tracks
    options.sort(key=lambda x: (x[0], x[1]))
    best = options[0] if options else None
    return best[1:] if best and -best[0] > 0.35 else None


# what a row's `why` says where it took another part's line because nobody led there (`other_line`)
NOBODY = '; nobody leads here in the song, so the line of {}'


def borrowed(why, part):
    """Where a row's `why` says its tune is `part`'s line because nobody leads there: the match, of the whole name (not
    tpt in tpt2), or None."""
    return re.search(re.escape(NOBODY.format(part)) + r'(?![\w.-])', why) if part else None


def pinned(before, plan, after=None):
    """The plan's locked rows, and rows that name their tune's phrases or notes but no part, with the part their tune
    came from as the song was read for the plan (`before`), so that the song read another way (a new `--tune`) keeps
    them. In the song as read now (`after`) the same notes (by id, pitch and onset) may lie in a part of another name
    (a MusicXML voice that `--tune` names takes its part's name, its other voices another): the row takes that part,
    and a locked row its notes by their ids. A row whose tune came from more than one part is read anew, without the
    phrases or notes it names: (the plan, the numbers of the rows read anew, those of them that named phrases or
    notes)."""
    held, where = set(), {}
    for p, ns in after.notes.items() if after is not None else ():
        for n in ns:
            held.add((p, n.id, n.pitch, round(n.on, 4)))
            where.setdefault((n.id, n.pitch, round(n.on, 4)), p)

    def now(n):  # the part that holds the note in the song as read now: its own name first
        if not where or (n.part, n.id, n.pitch, round(n.on, 4)) in held:
            return n.part
        return where.get((n.id, n.pitch, round(n.on, 4)), n.part)

    rows, mixed, unnamed = [], [], []
    for k, r in enumerate(plan.get('rows') or []):
        t = r.get('tune') if isinstance(r, dict) else None
        t = t if isinstance(t, dict) else {'set': t} if isinstance(t, str) else None
        whole = isinstance(r, dict) and isinstance(r.get('from'), int) and isinstance(r.get('to'), int)
        if (
            t is None
            or not whole
            or 'insert' in r
            or t.get('part')
            or t.get('set') == 'none'
            or not (r.get('lock') or t.get('phrases') or t.get('notes'))
            or not 1 <= r['from'] <= r['to'] <= len(before.bars)
        ):
            rows.append(r)
            continue
        a, b = before.bars[r['from'] - 1].start, before.bars[r['to'] - 1].end
        got = [n for n in chosen_tune(before, a, b, t) if a - EPS <= n.on < b - EPS]
        parts = sorted({now(n) for n in got})
        if len(parts) == 1:
            moved = {n.part for n in got} != set(parts)  # its notes under another name now
            ids = {'notes': [n.id for n in got]} if moved and not (t.get('phrases') or t.get('notes')) else {}
            r = {**r, 'tune': {**t, 'part': parts[0], **ids}}
        elif parts:
            mixed.append(k + 1)
            if t.get('phrases') or t.get('notes'):
                unnamed.append(k + 1)
                r = {**r, 'tune': {x: y for x, y in t.items() if x not in ('phrases', 'notes')}}
        rows.append(r)
    return {**plan, 'rows': rows}, mixed, unnamed


def stays(r):
    """Whether a row keeps its tune when the song's is read from another part: a locked one, and one that names its part (not
    one its `why` says was taken because nobody led there), its phrases or its notes by hand, or has no tune."""
    t = r.get('tune') if isinstance(r, dict) else None
    if not isinstance(t, dict) or r.get('lock'):
        return True
    named = t.get('part') and not borrowed(str(r.get('why') or ''), t['part'])
    return bool(named or t.get('phrases') or t.get('notes') or t.get('set') == 'none')


def completed(before, plan, kept=lambda r: r.get('lock')):
    """The plan with all that its kept rows play from written into them, as it is read from the song they were made for
    (`before`): the idea and the motifs with their notes, their key, and in a plan of the old way the time it gave them.
    So such a row plays the same in a plan of another idea or key, or when the tune is read from another part."""
    from .idea import KEPT, problems, whole

    design = plan.get('design') if isinstance(plan.get('design'), dict) else {}
    old, rows, key = plan.get('written_by') == 'rules' and not design, [], None
    for r in plan.get('rows') or []:
        bars = isinstance(r, dict) and ('insert' in r or _within(before, r))
        key = key_of(before, r, key) if bars else key
        if not bars or not kept(r):
            rows.append(r)
            continue
        r = {**r, 'key': key}
        own = r.get('idea') or design.get('idea')
        if (set(KEPT) & set(fills_of(r)) or r.get('piece') in OF_IDEA) and own and not problems(own, before):
            r['idea'] = {k: v for k, v in whole(before, own).items() if k not in ('by', 'why')}
        names, found = motifs_played(plan, r), motifs_of(plan, r)
        if names:
            r['motifs'] = {m: noted_motif(before, found[m]) for m in names}
        time = r.get('time') or {}
        if old and isinstance(time, dict) and 'feel' not in time:
            r['time'] = {**time, 'feel': 'steady'}
        rows.append(r)
    return {**plan, 'rows': rows}


def _within(song, r):
    """Whether a row names bars the song has."""
    a, b = r.get('from'), r.get('to')
    return isinstance(a, int) and isinstance(b, int) and 1 <= a <= b <= len(song.bars)


def noted_motif(song, m):
    """A motif with its notes and their key, as the tune has them now; as it is where its places are none of the song's, or
    hold no notes."""
    try:
        a, b = (song._where(p[0], p[1] - 1) for p in (m['from'], m['to']))
    except (KeyError, IndexError, TypeError, ValueError):
        return m
    key = m.get('key') or song.section_at(a).key
    notes = m.get('notes') or [
        [round(n.on - a, 4), round(n.dur, 4), f'{spell(n.pitch, key)}{n.pitch // 12 - 1}']
        for n in song.tune
        if a - EPS <= n.on < b - EPS
    ]
    return {**m, 'key': key, 'notes': notes} if notes else m


def rebased(song, plan):
    """The plan for the song read another way (`build` with a new `--tune`): each row's tune part found again as `auto`
    finds it, the tune as read now where it leads there, else the line `other_line` takes, and its key and steps with it;
    but a row that keeps its tune (`stays`) stays."""
    from .design import keyed

    rows = []
    for r in plan.get('rows') or []:
        t = r.get('tune') if isinstance(r, dict) else None
        whole = isinstance(r, dict) and isinstance(r.get('from'), int) and isinstance(r.get('to'), int)
        if stays(r) or not whole or 'insert' in r or not _within(song, r):
            rows.append(r)
            continue
        old, why = t.get('part'), str(r.get('why') or '')
        q = Phrase(song, song.section_at(song.bars[r['from'] - 1].start), r['from'], r['to'])
        lead_from = min((n.on for n in q.notes), default=q.b)
        part = None
        if q.sounding < 0.35 and lead_from >= song.bars[q.last - 1].start - EPS:  # as `phrases` asks it, on the row
            got = other_line(song, q)
            held = any(n.on < q.b - EPS and n.end > q.a + EPS for n in song.tune)
            if got and not held and sum(min(n.end, q.b) - n.on for n in got[1]) / (q.b - q.a) > q.sounding + 0.1:
                part = got[0]
        if part != old:
            t = {k: v for k, v in t.items() if k != 'part'} | ({'part': part} if part else {})
            gone = borrowed(why, old)
            why = why[: gone.start()] + why[gone.end() :] if gone else why
            r = {**r, 'tune': t, 'why': why + (NOBODY.format(part) if part else '')}
        rows.append(r)
    anew = [
        k for k, r in enumerate(rows) if isinstance(r, dict) and not r.get('lock') and ('insert' in r or not stays(r))
    ]
    return keyed(song, {**plan, 'rows': rows}, anew)


def alike(p, q):
    """How much two rows have the same tune: the share of notes that fall on the same place and the same step of their
    keys."""
    n = min(p.bars, q.bars)
    if n < 2 and p.bars != q.bars or not p.notes or not q.notes:
        return 0.0
    length = sum(p.song.bars[p.first - 1 + k].length for k in range(n))

    def rel(x):
        t = TONICS[x.key]
        return [(m.on - x.a, (m.pitch - t) % 12) for m in x.notes if m.on - x.a < length - EPS]

    a, b = rel(p), rel(q)
    if min(len(a), len(b)) < 3:
        return 0.0
    used, hit = set(), 0.0
    for on, pc in a:
        j = next((j for j, (o, _) in enumerate(b) if j not in used and abs(o - on) < 0.14), None)
        if j is not None:
            used.add(j)
            hit += 1.0 if b[j][1] == pc else 0.25
    return 2 * hit / (len(a) + len(b))


def times(song):
    """A tune written down alone is short: it is played twice, or three times, as variations."""
    alone = sum(1 for t in song.project['tracks'] if t['notes']) == 1
    total = song.seconds(song.length)
    return 1 if not alone or total >= 75 else 2 if total >= 32 else 3


def phrases(song, own=False):
    """The song's phrases in the order played; a short tune alone is played two or three times (`times`), once in the
    song's own form (`own`)."""
    out = []
    for k in range(1 if own else times(song)):
        for s in song.sections:
            for a, b in cut(song, s):
                out.append(Phrase(song, s, a, b, k))
    split = []
    for p in out:
        lead_from = min((n.on for n in p.notes), default=p.b)
        last_bar = song.bars[p.last - 1].start
        # nobody leads here, or the lead only comes back in the last bar
        if p.sounding < 0.35 and lead_from >= last_bar - EPS:
            q = p
            if p.notes and p.bars >= 2:
                q, back = (
                    Phrase(song, p.section, p.first, p.last - 1, p.group[0]),
                    Phrase(song, p.section, p.last, p.last, p.group[0]),
                )
                split.append((p, [q, back]))
            # only where no tune note starts or still sounds: a sparse tune of one bar was given to the accompaniment,
            # and a note held over from the phrase before was cut there
            got = other_line(song, q)
            held = any(n.on < q.b - EPS and n.end > q.a + EPS for n in song.tune)
            if got and not held and sum(min(n.end, q.b) - n.on for n in got[1]) / (q.b - q.a) > q.sounding + 0.1:
                q.part = got[0]
                q.read(got[1])
            elif q is not p:
                split.pop()
    for p, parts in split:
        k = out.index(p)
        out[k : k + 1] = parts
    themes = []
    for p in out:  # the same tune again is the same theme
        if len(p.notes) < 3:
            continue
        best = max(((max(alike(p, q) for q in group), k) for k, group in enumerate(themes)), default=(0, None))
        if best[0] >= 0.6:
            p.theme = best[1]
            p.turn = len(themes[best[1]])
            themes[best[1]].append(p)
        else:
            p.theme = len(themes)
            themes.append([p])
    shape(song, out)
    seen = collections.Counter()
    for p in out:
        p.slot = seen[p.group]
        seen[p.group] += 1
    return out


def strength(song, middle=0.62):
    """A band that plays nearly full all the time would make a piano that rattles all the time: where the song's middle
    lies close to its strongest, what is weaker is drawn down, so that half of the song stays under about three
    fifths of the top (our own pieces written by hand: a verse at 0.7 of the chorus, a theme at a quarter). Nothing
    is ever lifted: a calm song stays calm."""
    top = max(s.energy for s in song.sections)
    if top <= 1e-6:
        return lambda e: max(e, 0.01)
    bars = sorted((s.energy, s.last - s.first + 1) for s in song.sections)
    half, seen, mid = sum(n for _, n in bars) / 2, 0, bars[-1][0]
    for e, n in bars:
        seen += n
        if seen >= half:
            mid = e
            break
    power = 1.0
    if top >= 0.75 and middle * top < mid < top:
        power = min(2.4, math.log(middle) / math.log(mid / top))
    elif top >= 0.75 and mid >= top:
        power = 2.4
    return lambda e: top * (max(e, 0.01) / top) ** power


def arc(groups, turns):
    """The strengths for a tune that comes without a band, which says nothing about them: plain at first, strongest in
    the last time through, and with three times a quiet place in the middle one."""
    out = []
    for k, g in enumerate(groups):
        turn = g[0].group[0]
        mine = [x for x in groups if x[0].group[0] == turn]
        x = mine.index(g) / max(1, len(mine) - 1) if len(mine) > 1 else 1.0
        if turns == 1:
            out.append(0.38 + 0.5 * (k / max(1, len(groups) - 1) if len(groups) > 1 else 1))
        elif turn == turns - 1:
            out.append(0.70 + 0.24 * x)
        elif turn == 0:
            out.append(0.30 + 0.14 * x)
        else:
            out.append(0.14 if len(mine) > 1 and 0 < mine.index(g) < len(mine) - 1 else 0.54 + 0.06 * x)
    return out


def shape(song, ps):
    """How strong each row is: its section's strength, growing inside the section, the high point on top; and what each
    row does."""
    by = collections.OrderedDict()
    for p in ps:
        by.setdefault(p.group, []).append(p)
    groups = list(by.values())
    curve = strength(song)
    alone = sum(1 for t in song.project['tracks'] if t['notes']) == 1
    own = arc(groups, times(song)) if alone else [curve(g[0].section.energy) for g in groups]
    for k, g in enumerate(groups):
        here = own[k]
        after = own[k + 1] if k + 1 < len(groups) else None
        if after is None and not alone and g[0].section.energy >= 0.6:  # a strong end stays one
            here = (here + g[0].section.energy) / 2
        slope = 0.12 if after is None else 0.22 if after - here > 0.12 else 0.12
        if after is None and here < 0.5:
            slope = -0.08
        for i, p in enumerate(g):
            x = i / (len(g) - 1) - 0.6 if len(g) > 1 else 0
            p.energy = max(0.03, min(1.0, here + slope * x))
    top = (
        [p for p in ps if p.section is song.sections[song.high] and p.notes and not alone]
        or [p for p in ps if p.notes and p.group == max((q for q in ps if q.notes), key=lambda q: q.energy).group]
        if any(p.notes for p in ps)
        else []
    ) or [max(ps, key=lambda p: p.energy)]
    high = max(
        top,
        key=lambda p: (max((n.pitch for n in p.notes), default=0), max((n.dur for n in p.notes), default=0), p.first),
    )
    high.high = True
    high.energy = max(p.energy for p in ps)
    for p in ps:
        if p is not high:
            p.energy = min(p.energy, high.energy - 0.02)
    for i, p in enumerate(ps):
        nxt = ps[i + 1] if i + 1 < len(ps) else None
        before = ps[i - 1] if i else None
        same = before is not None and before.group == p.group
        if not p.notes:
            p.does = 'intro' if i == 0 else 'close' if nxt is None else 'bridge'
        elif p.high or p.group == high.group and p.energy > 0.6:
            p.does = 'peak'
        elif p.group == ps[-1].group and not (same and nxt is not None):
            p.does = 'close'
        elif nxt is not None and nxt.group != p.group and nxt.energy - p.energy > 0.12 and p.energy > 0.35:
            p.does = 'build'
        elif (p.energy if alone else p.section.energy) <= 0.36:
            p.does = 'answer' if same else 'relief' if i and p.turn else 'statement'
        elif p.turn:
            p.does = 'answer' if same else 'return'
        else:
            p.does = 'answer' if same else 'statement'


def quiet_place(song, ps, level):
    """At the two top settings a song that never rests gets one quiet place: its least strong passage that is neither
    first, last nor beside the high point."""
    if profile.arc(level) < 4 or any(p.energy < 0.33 and p.sec >= 4 for p in ps):  # the quiet place is the arc's
        return
    near_high = next(i for i, p in enumerate(ps) if p.high)
    groups = []
    for i, p in enumerate(ps):
        if groups and groups[-1][-1][1].group == p.group and len(groups[-1]) < 2:
            groups[-1].append((i, p))
        else:
            groups.append([(i, p)])
    ok = [
        g
        for g in groups
        if g[0][0] > 0
        and g[-1][0] < len(ps) - 1
        and all(abs(i - near_high) > 0 and p.group != ps[near_high].group and p.notes for i, p in g)
        and sum(p.sec for _, p in g) >= 5
    ]
    if not ok:
        return
    middle = len(ps) * 0.6
    g = min(
        ok,
        key=lambda g: (
            statistics.mean(p.energy for _, p in g)
            + 0.15 * abs(g[0][0] - middle) / len(ps)
            + (0.1 if g[0][1].turn == 0 else 0)
        ),
    )
    for _, p in g:
        p.energy, p.does, p.quiet = 0.14, 'relief', True  # a hush: four notes a second


# ---- what the techniques give on each row
class Trials:
    """Every technique on the row itself: notes a second, and whether the hand can do it at this setting and tempo."""

    def __init__(self, song, level):
        self.song, self.level, self.known = song, level, {}

    def run(self, p, tune, left):
        key = (p.first, p.last, p.part, tune, left, round(p.energy, 2))
        if key not in self.known:
            t = {'set': tune, **({'part': p.part} if p.part else {})}
            spec = {
                'from': p.first,
                'to': p.last,
                'tune': t if p.notes else 'none',
                'left': left_spec(left),
                'fill': 'none',
                'energy': round(p.energy, 2),
            }
            f = Frame(self.song, {'floridness': self.level, 'written_by': 'rules', 'rows': [spec]})
            en = Engine(f)
            en.trial = True  # the technique alone: no clash or breath pass (they would move its costs)
            en.run()
            sec = max(0.5, f.seconds(f.length))
            out = {}
            for h in 'RL':
                ev = [e for e in en.ev if e['hand'] == h]
                gone = sum(en.relieved.get(h, {}).values())
                # new mode: what the resolver could not part counts as what the hand cannot do, as today's relief takes
                # it away
                gone += sum(1 for u in getattr(en, 'unresolved', []) if u['hand'] == h)
                out[h] = (len(ev) / sec, gone / max(1, gone + len({e['group'] for e in ev})))
            out['played'] = f.rows[0].left['fig'] + (
                ' slow' if f.rows[0].left.get('asked') == f.rows[0].left['fig'] else ''
            )
            self.known[key] = out
        return self.known[key]

    def left(self, p, fig):
        return self.run(p, 'single', fig)

    def tune(self, p, how):
        return self.run(p, how, 'hold')


def left_spec(name):
    fig, _, pattern = name.partition(':')
    return {'fig': fig, **({'pattern': pattern} if pattern else {})}


def character(song, rng):
    """Weights of the four motions: what the song asks for, then the seed; two of them lead."""
    bars = song.bars
    bar = collections.Counter((b.num, b.den) for b in bars).most_common(1)[0][0]
    total = song.seconds(song.length)
    beats = sum(len(b.pulses) for b in bars) / total * 60
    w = {'flowing': 1.0, 'leaping': 1.0, 'driving': 1.0, 'singing': 1.0}
    if bar in ((6, 8), (12, 8), (9, 8)):
        w['flowing'] += 0.5
    if bar == (3, 4):
        w['leaping'] += 0.6
        w['flowing'] += 0.3
        w['driving'] -= 0.4
    if beats < 92:
        w['singing'] += 0.6
        w['flowing'] += 0.6
        w['driving'] -= 0.6
    elif beats > 140:
        w['driving'] += 0.4
        w['leaping'] += 0.4
        w['singing'] -= 0.3
    drums = (len(song.kick) + len(song.snare)) / total
    w['driving'] += 0.5 if drums > 1.5 else -0.3 if drums < 0.3 else 0
    pace = len(song.chords) / len(bars)
    w['leaping' if pace >= 1.8 else 'flowing' if pace <= 0.8 else 'singing'] += 0.3
    w = {k: max(0.15, v) * math.exp(0.45 * rng.gauss(0, 1)) for k, v in w.items()}
    order = sorted(w, key=w.get, reverse=True)
    top = w[order[0]]
    return {k: round(w[k] / top * (1 if k in order[:2] else 0.6), 3) for k in w}, order[:2]


# ---- the choice
def zone(b, lo, hi):
    return 7 * (max(0, lo - b, b - hi)) ** 1.0


# Each song's left hand led by its first motion, as a real piece keeps one texture for most of its rows, so that two
# songs share no more of the old scores' families than two old scores do (.47); bass and chord no more than .31 of rows
# at 3 and 5.  Over 45 songs the first came to .465, .424 and .463 at 1, 3 and 5, the second to .20, .26 and .27.
FAMILY_PULL = 6.0  # how strongly a song's motions choose its left hand (it was .55, all motions near alike)
SECOND, REST = 0.5, 0.3  # the weight of the song's second motion, and of the others, beside its first (1.0)
BASS_CHORD_COST = 0.3  # at 3 and 5, a bass and its chord a little dearer
STILL_LINE = 0.5  # at 3 and 5, held chords and bass lines a little cheaper
BROKEN_COST, BROKEN_TOP = 0.25, 0.6  # broken chords a little dearer, more so at 5
# at 1 and 2, held chords and the sparse broken chord, which sounds held, are dearer than what moves: Alberti, the
# nocturne, a bass with its chord
STILL_LOW = 0.8
ZONE_TOP = 0.35  # at 5 the brilliance band weighs less than the song's own motion


# a song led by driving keeps its marching octaves for more than the seldom
DRIVING_MOST = {'march': 0.35, 'tremolo': 0.3}


def most_for(weights):
    """The seldom-shares for a song: a song whose leading motions include driving may march and shake its bass for
    longer."""
    return {**MOST, **DRIVING_MOST} if weights.get('driving', 0) >= 0.99 else MOST


def harmony_of(p):
    """The share of a row's chords with a seventh (or sixth), and of dominant sevenths among them: jazz and blues
    harmony."""
    cs = [c for c in p.song.chords if c.end > p.a + EPS and c.start < p.b - EPS]
    if not cs:
        return 0.0, 0.0
    sev = [c for c in cs if any(t in ('b7', '7', 'bb7', '6') for _, _, t in c.tones)]
    dom = [c for c in sev if any(t == 'b7' for _, _, t in c.tones) and any(t == '3' for _, _, t in c.tones)]
    return len(sev) / len(cs), len(dom) / len(cs)


def tensions_of(p):
    """The share of a row's chords whose symbols carry tensions."""
    cs = [c for c in p.song.chords if c.end > p.a + EPS and c.start < p.b - EPS]
    return sum(1 for c in cs if c.tensions) / len(cs) if cs else 0.0


def ends_section(p, ps):
    """Whether a row is the last of its section (where a cadence, and a hemiola, falls)."""
    return p.last == max(q.last for q in ps if q.section is p.section)


# the figures of a quiet row (strength under .3; under .2 the first three)
QUIET_LEFT = ('hold', 'bells', 'rock', 'wave', 'bounce')
OTHER_STYLES = ('deep_dyads', 'motor', 'pedal_line', 'drone', 'alberti', 'nocturne', 'hemiola')


def left_gate(fig, p, ps, level, bpm, weights):
    """Why a left-hand figure is not offered in this phrase, in words, or None. The planner's own rules (candidates); a
    wish that cannot be kept is told this reason."""
    name = fig.split(':')[0]
    if left.fits(fig, p.song.bars[p.first - 1 : p.last]):  # no pattern for these bars' pulses: refused, no trial
        return f'{name} has no pattern for the pulses of these bars'
    # outside its card's combinations, the meters it plays in included
    why = cards.refused('left', name, level, bpm, {cards.meter_name(b) for b in p.song.bars[p.first - 1 : p.last]})
    if why:
        return why
    if name == 'kit' and p.drums < 2 * p.bars:
        return "kit follows the song's drums, which hardly play here"
    if name == 'line' and p.basses < 1.2 * p.bars:
        return "line follows the song's bass part, which hardly plays here"
    if name == 'bells' and (p.pace > 1.6 or p.energy > 0.3):
        return 'bells are for a quiet place whose chords change slowly'
    if (
        name in ('tremolo', 'march')
        and not (p.does in ('build', 'bridge') or name == 'march' and not p.notes)
        and weights.get('driving', 0) < 0.99
    ):
        # but in a song that drives, wherever it drives
        return f'{name} is for a build or a bridge, or for a song that drives'
    if name in ('hold', 'bells') and not p.notes:
        return f'{name} needs the tune in the row'
    sevenths, dominants = harmony_of(p)  # each figure where its own music asks for it
    if name in ('walking', 'shell') and sevenths < 0.5:
        return f"{name} needs seventh chords (half of the row's chords at least)"
    if name == 'boogie' and dominants < 1 / 3 - 1e-9:  # a third or more
        return "boogie needs dominant chords (a third of the row's at least)"
    if name == 'drone' and (sevenths > 0.15 or p.pace > 1.0):
        return 'drone needs plain chords that change slowly'
    if name == 'hemiola' and not ends_section(p, ps):
        return 'hemiola is for the end of a section'
    if name == 'stride' and bpm < 88:
        return f'stride is played from 88 BPM (this row is at {bpm:.0f})'
    # a jazz row's chords want grips: not the figures of other styles
    if name in OTHER_STYLES and tensions_of(p) >= 0.5:
        return f"{name} is not played under chords with tensions (this row's are jazz chords)"
    # a quiet place is quiet
    if p.energy < 0.3 and name not in QUIET_LEFT or p.energy < 0.2 and name not in QUIET_LEFT[:3]:
        return f'the row is quiet (strength {p.energy:.2f}): {", ".join(QUIET_LEFT if p.energy >= 0.2 else QUIET_LEFT[:3])} only'
    return None


def tune_gate(how, p, level, bpm):
    """Why a setting of the tune is not offered in this phrase, in words, or None (as left_gate)."""
    if p.sounding < 0.2 and how != 'single':  # hardly a tune there: the figure and its answering chords carry the row
        return 'hardly any tune in the row: single only'
    if (
        p.energy < 0.3
        and how not in ('single', 'sixths', 'tenor', 'ripple')
        or p.energy < 0.2
        and how not in ('single', 'sixths')
    ):
        return f'the row is quiet (strength {p.energy:.2f})'
    if how == 'left' and p.median > 65:  # the left hand takes a tune that lies low already, not one brought down
        return 'the left hand takes a tune that lies low already'
    if how in ('layers', 'hammer') and level < 4 or how == 'tenor' and level < 2:
        return cards.refused('tune', how, level) or f'{how} is not played at this setting'
    if how == 'block' and harmony_of(p)[0] < 0.5:  # locked hands for a jazz harmony
        return "locked hands need seventh chords (half of the row's chords at least)"
    if how == 'chorale' and bpm > 112:  # the chorale where every note can carry its chord
        return f'the chorale is played up to 112 BPM (this row is at {bpm:.0f})'
    # outside its card's combinations
    return cards.refused('tune', how, level, bpm, {cards.meter_name(b) for b in p.song.bars[p.first - 1 : p.last]})


def candidates(song, ps, level, trials, weights, noise, kept, bans, exhausted=None, floor=None):
    """For every row: [(cost, left figure, setting of the tune, octave)], the cheapest first. `floor` (new mode): each
    row's notes a second in the plan of the half step of floridness below; a choice under it costs more."""
    out = []
    ts = [tempi(p, level, i == len(ps) - 1) for i, p in enumerate(ps)]  # every tempo each row will be played at
    # the song's first motion leads its left hand, the second follows
    order = sorted(weights, key=weights.get, reverse=True)
    sharp = {m: (1.0 if k == 0 else SECOND if k == 1 else REST) for k, m in enumerate(order)}
    for i, p in enumerate(ps):
        b = profile.between(level, CEILING, 'floridness') * p.energy
        want = wished(b)
        lefts, tunes = {}, {}
        for fig in list(LEFT) + (list(VARIANTS) if level == 5 else []):
            name = fig.split(':')[0]
            fam, rhythm, lo, hi = LEFT[name]
            if fig == 'leap:gallop':
                lo = 0.8
            if (
                (i, fig) in bans
                or kept_out(fig, None, p, kept)
                or first_gate(lambda b: left_gate(fig, p, ps, level, b, weights), ts[i])
            ):
                continue
            got = trials.left(p, fig)
            c = (
                (ZONE_TOP if level == 5 else 1) * zone(b, lo, hi)
                + 0.4 * zone(p.energy, *LOUD[name])
                + FAMILY_PULL * -math.log(max(0.05, sharp[fam]))
                + noise[fig]
                + 3 * max(0, got['L'][1] - 0.04)
            )
            if LEFT[name][1] == 'bass and chord' and level >= 3:
                c += BASS_CHORD_COST  # bass and chord no more than the old scores' share at 3 and 5
            if LEFT[name][1] in ('still', 'bass line', 'steps', 'jazz') and level >= 3:
                c -= STILL_LINE  # held chords and bass lines as often as the old scores have them
            if LEFT[name][1] == 'broken':
                c += BROKEN_COST + (BROKEN_TOP if level == 5 else 0)
            if (LEFT[name][1] == 'still' or name == 'rock') and level <= 2:
                # at the easy settings a sparse broken chord sounds held: Alberti, the nocturne's arch and the bass with
                # its chord move
                c += STILL_LOW
            if got['played'] != name:
                c += 0.35
            # what stands in for a figure may not be the gesture kept for the high point either
            if kept is not None and not p.high and got['played'].split()[0] == kept:
                continue
            lefts[fig] = (c, got['L'][0], got['played'])
        for how, (fam, lo, hi) in TUNE.items():
            if not p.notes:
                tunes['none'] = (0.0, 0.0)
                break
            if (
                (i, how) in bans
                or kept_out(None, how, p, kept)
                or first_gate(lambda b: tune_gate(how, p, level, b), ts[i])
            ):
                continue
            got = trials.tune(p, how)
            c = zone(b, lo, hi) + 0.4 * zone(p.energy, *LOUD[how]) + noise[how] + 3 * max(0, got['R'][1] - 0.06)
            if fam:
                c += 0.3 * -math.log(max(0.05, weights[fam]))
            fast = p.rate - 4.2
            c += (
                max(0, fast)
                * {
                    'single': 0,
                    'octaves': 0.1,
                    'layers': 0.4,
                    'hammer': 0.4,
                    'sixths': 0.2,
                    'chords': 0.2,
                    'drive': 0.5,
                    'shake': 0.8,
                    'ripple': 1.2,
                    'tenor': 0.4,
                    'left': 0.5,
                    'thirds': 0.2,
                    'restruck': 0.5,
                    'moving_inner': 0.4,
                    'ornament': 0.8,
                    'block': 0.5,
                    'chorale': 0.6,
                    'rolled': 0.7,
                }[how]
            )
            if i == 0 or p.group[0] == 0 and times(song) > 1:  # a tune nobody has heard yet is first told plainly
                c += {'single': 0, 'sixths': 0.2, 'octaves': 0.4}.get(how, 0.6) * (1 if p.energy < 0.6 else 0.3)
            if how == 'shake':
                c += 0.8 * max(0, 0.35 - p.long)
            if how == 'ripple':
                c += 0.25 * max(0, p.rate - 2.2) + (0.3 if p.energy > 0.75 else 0)
            if how == 'hammer' and (min(ts[i]) < 110 or p.sec > 9):
                c += 0.8
            if how in ('tenor', 'left') and (
                p.stops or max(n.pitch for n in p.notes) - min(n.pitch for n in p.notes) > 19
            ):
                c += 0.7
            if how == 'left' and (p.high or p.does == 'peak' or p.energy > 0.72):
                c += 1.5
            if how == 'tenor' and p.does in ('build', 'peak'):
                c += 0.6
            tunes[how] = (c, got['R'][0] + (got['L'][0] if how in OWN else 0))
        rows = []
        for how, (ct, rt) in tunes.items():
            for fig, (cl, rl, played) in lefts.items() if how not in OWN else [('own', (0.15, 0.0, 'own'))]:
                name = fig.split(':')[0]
                far = math.log((rt + rl + 2) / (want + 2))
                c = cl + ct + (1.9 * far if far > 0 else -1.2 * far)
                # a higher floridness never plays the row thinner
                if floor is not None and i < len(floor) and rt + rl < floor[i] - 1e-6:
                    c += FLOOR * (floor[i] - rt - rl) / max(1.0, floor[i])
                if p.energy < 0.35 and rt + rl > max(8.0, 1.6 * want):  # what should be quiet may not come out busy
                    c += 1.5
                if how == 'ripple' and name in ('wave', 'rush', 'pillar', 'tremolo', 'pulse', 'leap'):
                    c += 0.8
                if how in ('single', 'sixths') and name in ('rush', 'pillar', 'tremolo', 'march') and p.rate < 3:
                    c += 0.35
                if how in ('drive', 'shake') and name in ('hold', 'bells', 'rock'):
                    c += 0.5
                if (i, ('pair', how, fig)) in bans:  # a setting and figure a repair took away together
                    continue
                for shift, cs in octaves(p, how):
                    if (i, ('shift', shift)) in bans:  # an octave a repair took away
                        continue
                    rows.append((c + cs + crowded(p, name, how, shift), fig, how, shift, played, rt + rl))
        if not rows:  # everything was refused here: the plainest way not taken away by a repair
            plain = [
                (f2, h2, s)
                for f2 in (['hold', 'bells', 'rock', 'bounce'] if p.notes else ['bounce', 'pulse', 'hold'])
                for h2 in (['single', 'sixths'] if p.notes else ['none'])
                for s, _ in octaves(p, h2)
                if (i, f2) not in bans
                and (i, h2) not in bans
                and (i, ('shift', s)) not in bans
                and (i, ('pair', h2, f2)) not in bans
                and not left.fits(f2, p.song.bars[p.first - 1 : p.last])
                and not first_gate(
                    lambda b: cards.refused(
                        'left', f2, level, b, {cards.meter_name(x) for x in p.song.bars[p.first - 1 : p.last]}
                    ),
                    ts[i],
                )
                and not first_gate(
                    lambda b: cards.refused(
                        'tune', h2, level, b, {cards.meter_name(x) for x in p.song.bars[p.first - 1 : p.last]}
                    ),
                    ts[i],
                )
            ]
            # its card's own refusals
            if plain:
                f2, h2, shift = plain[0]
                rows = [(9.0, f2, h2, shift, f2, 0.0)]
            elif exhausted is not None:  # nothing is left that a repair did not take away: no plan is drafted
                exhausted.add(i)
        rows.sort(key=lambda r: (round(r[0], 6), r[1], r[2], r[3]))
        out.append(rows[:KEEP])
    return out


def crowded(p, fig, how, shift):
    """What it costs a left-hand figure that the tune lies low: an arpeggio without room is three notes going round, a
    middle chord has no place."""
    if not p.notes or fig == 'own':
        return 0.0
    low = statistics.quantiles([n.pitch for n in p.notes], n=8)[0] if len(p.notes) > 1 else p.notes[0].pitch
    top = low + shift - (12 if how in ('octaves', 'chords', 'drive', 'shake') else 8 if how == 'sixths' else 0) - 1
    need = {
        'rush': 64,
        'pillar': 64,
        'wave': 61,
        'rock': 58,
        'leap': 60,
        'bounce': 59,
        'pulse': 58,
        'kit': 59,
        'line': 57,
        'hold': 57,
    }.get(fig, 50)
    return (0.13 if fig in ('rush', 'pillar', 'wave', 'rock') else 0.1) * max(0, need - top)


def kept_out(fig, how, p, kept):
    """The gesture kept for the high point is heard nowhere else."""
    if p.high or kept is None:
        return False
    return kept in (fig, how) or fig == 'leap:' + str(kept)


def on_keys(notes, k):
    """Whether a tune's notes, `k` semitones up, all lie on the keyboard (21 to 108), as the plan check asks of a stated
    octave."""
    return bool(notes) and 21 <= min(n.pitch for n in notes) + k and max(n.pitch for n in notes) + k <= 108


def octaves(p, how):
    """The places the tune can take, each with its charge: none that puts a note of it off the keyboard while another
    keeps it on (the plan check refuses such an octave in every plan, this one's included; the engine had dropped the
    notes without a word)."""
    if not p.notes:
        return [(0, 0.0)]
    lo, hi = min(n.pitch for n in p.notes), max(n.pitch for n in p.notes)
    # the stronger, the higher
    goal = MIDDLE[how] + (0 if how in ('tenor', 'left') else max(-5, min(3, 11 * (p.energy - 0.6))))
    out = []
    for k in (-24, -12, 0, 12, 24):
        # the lowest the tune itself goes, its octave below included
        bottom = lo + k - (12 if how in ('left', 'layers') else 0)
        c = (
            (0.14 if how in ('tenor', 'left', 'layers') else 0.05) * abs(p.median + k - goal)
            + (0.25 * max(0, {'tenor': 50, 'left': 43, 'layers': 45}.get(how, 0) - bottom))
            + 0.12 * max(0, hi + k - 97)
            + (0.12 * max(0, 54 - (lo + k - 12)) if how in ('octaves', 'chords', 'drive', 'shake', 'hammer') else 0)
        )
        c += 0.12 * max(0, 61 - (lo + k)) if how in ('single', 'sixths', 'ripple') else 0
        c += 0.02 * abs(k) / 12
        out.append((k, c))
    out = [x for x in out if on_keys(p.notes, x[0])] or out
    out.sort(key=lambda x: x[1])
    return [x for x in out if x[1] < out[0][1] + 0.75][:2]


def runs_on(p, q):
    """Whether the tune runs from one row into the next without a breath."""
    if not p.notes or not q.notes or p.part != q.part or p.notes[-1].part != q.notes[0].part or abs(p.b - q.a) > 0.01:
        return False
    _, d = p.song.bar_at(p.b - 0.01).pulses[-1]
    rests = [y.on - x.end for x, y in zip(p.notes, p.notes[1:]) if x.end > p.b - 2.1 * d] + [
        q.notes[0].on - p.notes[-1].end
    ]
    return max(rests, default=0) < 0.7 * d


def choose(ps, options, level, width=90, most=None):
    """The cheapest way through the whole song: leaving a theme's own rhythm costs, so do a change inside a section, a
    return that changes nothing or everything, and too many figures."""
    total = sum(p.sec for p in ps)
    # cost, choices, what each theme had last, seconds of each technique, how long this pair, this figure, this setting
    # go on
    beam = [(0.0, (), {}, {}, (0, 0.0, 0.0))]
    for i, p in enumerate(ps):
        new = []
        before = ps[i - 1] if i else None
        joined = i and runs_on(before, p)
        near = (
            i
            and before.notes
            and p.notes
            and abs(before.b - p.a) < 0.01
            and p.song.seconds(p.notes[0].on) - p.song.seconds(before.notes[-1].on)
        )
        for cost, path, themes, used, run in beam:
            last = path[-1] if path else None
            for c, fig, how, shift, played, rate in options[i]:
                c += cost
                name = fig.split(':')[0]
                same = last is not None and last[0] == fig and last[1] == how
                if last is not None:
                    # what grows does not thin out
                    if before.group == p.group and p.energy >= before.energy - 0.02 and rate < 0.8 * last[4]:
                        c += 0.5
                    if before.group == p.group:
                        gap = abs(p.energy - before.energy)
                        if not same:
                            c += (0.34 if last[0] != fig else 0) + (0.24 if last[1] != how else 0) - min(0.2, gap)
                        elif p.does == 'relief':
                            c += 0.45
                        else:
                            c += 0.55 * max(0, run[0] - 1)
                    elif same:
                        c += 0.9
                    elif last[0] == fig:
                        c += 0.35
                    if near and near < 0.6 and 'left' not in (how, last[1]):  # the hand has to get there
                        far = abs(before.notes[-1].pitch + last[2] - p.notes[0].pitch - shift)
                        c += (
                            2.5
                            if hands.need(far, level, profile.limits(profile.planning(level))) * 1.05 + 45 > near * 1000
                            else 0
                        )
                    if joined and last[2] != shift:
                        c += 1.4
                    # a melody that goes on does not drop into the bass
                    if joined and (before.median + last[2]) - (p.median + shift) > 9:
                        c += 0.8
                lasts = (
                    run[1] + p.sec if last is not None and last[0] == fig else p.sec,
                    run[2] + p.sec if last is not None and last[1] == how else p.sec,
                )
                # a figure tires after a dozen seconds, a setting a little later
                c += 0.07 * max(0, min(p.sec, lasts[0] - 13)) + 0.05 * max(0, min(p.sec, lasts[1] - 18))
                if p.theme is not None and ((p.theme, p.slot) in themes or p.theme in themes):
                    f0, h0, s0, e0 = themes.get((p.theme, p.slot)) or themes[p.theme]
                    changed = (f0 != fig) + (h0 != how) + (s0 != shift)
                    if changed == 0:
                        c += 1.3
                    # stronger than last time does not go down, weaker does not go up
                    if how not in OWN and h0 not in OWN:
                        c += (
                            1.2
                            if shift < s0 and (p.does == 'peak' or p.energy > e0 + 0.04)
                            else 0.4
                            if shift > s0 and p.energy < e0 - 0.12
                            else 0
                        )
                    if changed == 3:
                        c += 0.5 if abs(e0 - p.energy) < 0.2 else 0.15
                    if fig != 'own' and f0 != 'own' and LEFT[name][1] != LEFT[f0.split(':')[0]][1]:
                        c += 0.3
                mine = [x for x in (name, how) if x not in ('own', 'none')]
                fresh = sum(x not in used for x in mine)
                c += sum((0.12 if len(used) + k < 7 else 0.35 if len(used) + k < 10 else 0.8) for k in range(fresh))
                if total > 40:  # no technique takes over the song
                    c += sum(
                        min(0.9, 4 * max(0, (used.get(x, 0) + p.sec) / total - 0.22))
                        + 9 * max(0, (used.get(x, 0) + p.sec) / total - (most or MOST).get(x, 1))
                        for x in mine
                    )
                new.append(
                    (
                        c,
                        path + ((fig, how, shift, played, rate),),
                        themes,
                        {**used, **{x: used.get(x, 0) + p.sec for x in mine}},
                        (run[0] + 1 if same else 1, *lasts),
                    )
                )
        new.sort(key=lambda x: (round(x[0], 6), x[1]))
        kept, seen = [], collections.Counter()
        for s in new:  # not only the variants of one path
            key = s[1][-1][:2]
            if seen[key] < width // 5:
                seen[key] += 1
                kept.append(s)
            if len(kept) == width:
                break
        beam = [
            (
                c,
                path,
                {
                    **themes,
                    p.theme: (path[-1][0], path[-1][1], path[-1][2], p.energy),
                    (p.theme, p.slot): (path[-1][0], path[-1][1], path[-1][2], p.energy),
                }
                if p.theme is not None
                else themes,
                used,
                run,
            )
            for c, path, themes, used, run in kept
        ]
    return beam[0][1], beam[0][0]


# ---- what the choice leaves open
_SHARP, _FLAT = 'C C# D D# E F F# G G# A A# B'.split(), 'C Db D Eb E F Gb G Ab A Bb B'.split()
_LOUD = {1: 44, 2: 48, 3: 53, 4: 58, 5: 62}


def spell(pc, key):
    return (_FLAT if key in ('F', 'Bb', 'Eb', 'Ab', 'Db', 'Gb', 'Cb') else _SHARP)[pc % 12]


def home(song, section):
    """The chord a section comes home to: the major key's first step or its sixth, by how long each sounds and where it
    ends."""
    a, b = song.span(section)
    t = TONICS[section.key]
    major, minor = 0.0, 0.0
    for c in song.chords:
        d = min(c.end, b) - max(c.start, a)
        if d <= EPS:
            continue
        low = c.quality.startswith('m') and not c.quality.startswith('maj')
        d += 2 if c.end >= b - EPS else 0
        major += d if c.root == t and not low else 0
        minor += d if c.root == (t + 9) % 12 and low else 0.7 * d if c.root == (t + 4) % 12 and not low else 0
    return spell(t + 9, section.key) + 'm' if minor > major else spell(t, section.key)


def leads_to(song, before, after, section):
    """The chord an inserted run stands on: the one the song prepares with, if that one leads, else the dominant of what
    follows or of the key."""
    if before is not None:
        kinds = {t for _, _, t in before.tones}
        if '3' in kinds and 'b7' in kinds or '4' in kinds and 'b7' in kinds:
            return spell(before.root, section.key) + '7'
        if after is not None and (before.root - after.root) % 12 == 7 and 'b3' not in kinds:
            return spell(before.root, section.key) + '7'
    h = home(song, section)
    root = TONICS.get(h.rstrip('m'), None)
    root = root if root is not None else (_SHARP + _FLAT).index(h.rstrip('m')) % 12
    return spell(root + 7, section.key) + '7'


def call_of(song, ps):
    """The song's call: the head of the tune it comes back to most at its strongest, up to its first breath: {from, to}
    in bars and beats, or None."""
    w = collections.Counter()
    for p in ps:
        if p.theme is not None and not p.part:
            w[p.theme] += p.sec * p.energy**2
    if not w:
        return None
    best = w.most_common(1)[0][0]
    p = next(p for p in ps if p.theme == best and not p.part)
    got = []
    for n in p.notes:
        if (
            n.on >= p.a + song.bars[p.first - 1].length - EPS
            or len(got) == 6
            or (len(got) >= 3 and n.on - got[-1].end > 0.9)
        ):
            break
        got.append(n)
    if len(got) < 3:
        return None

    def place(t, end=False):
        bar = song.bar_at(t - (0.01 if end else 0))
        return [bar.n, round(t - bar.start + 1, 4)]

    return {'from': place(got[0].on), 'to': place(got[-1].on + 0.25, True)}


def calls_allowed(level):
    """Whether the song's call may be heard again: it is added material, freedom's, and none is added to the song's own
    form (a run of the kind `call` played it there all the same)."""
    return profile.freedom(level) >= 3 and getattr(level, 'form', None) != 'own'


def call_places(song, ps, motif, level, how_of):
    """The call heard again where the tune leaves it room: in the quiet place high and soft, at the end low; once each,
    never in a row that places both hands itself."""
    if not motif or not calls_allowed(level):
        return {}
    a = song._where(motif['from'][0], motif['from'][1] - 1)
    b = song._where(motif['to'][0], motif['to'][1] - 1)
    span = b - a + 0.5
    out = {}
    origin = [
        (c.root - TONICS[song.section_at(a).key]) % 12 for c in song.chords if c.end > a + EPS and c.start < b - EPS
    ]
    for want, how in (('relief', 'high'), ('close', 'low')):
        for i, p in enumerate(ps):
            if (
                p.does != want
                or how_of[i] in OWN
                or how_of[i] in ('none', 'ripple')
                or i in out
                or not p.notes
                or p.a <= a < p.b
            ):
                continue
            if how == 'low':  # under the tune, where the chords go as they did under the call
                spots = [(bar.start, bar.start + span) for bar in song.bars[p.first - 1 : p.last]]
            else:
                ends = [p.a] + [n.end for n in p.notes]
                starts = [n.on for n in p.notes] + [p.b]
                spots = [(x, y) for x, y in zip(ends, starts) if y - x >= span and x >= p.a - EPS]
            gap = next(
                (
                    (x, y)
                    for x, y in spots
                    if y <= p.b + EPS
                    and [
                        (c.root - TONICS[p.key]) % 12
                        for c in song.chords
                        if c.end > x + EPS and c.start < x + span - 0.5 - EPS
                    ]
                    == origin
                ),
                None,
            )
            if gap is None:
                continue
            bar = song.bar_at(gap[0] + 0.01)
            beat = gap[0] - bar.start
            beat = math.ceil(beat - EPS) if beat > EPS else 0  # on a beat
            if gap[0] + beat - (gap[0] - bar.start) + span > gap[1] + EPS:
                continue
            out[i] = {
                'use': 'call',
                'as': how if how == 'high' or p.energy >= 0.45 else 'high',
                'at': [bar.n, round(beat + 1, 3)],
            }
            break
    return out


def left_details(p, i, fig, how, level, rng, theme_rng, high_low):
    b = profile.between(level, CEILING, 'floridness') * p.energy
    name, _, pattern = fig.partition(':')
    low = int(round(max(27, min(38, 40 - 14 * b))))
    if p.high:
        low = high_low
    if fig == 'own':
        return {'fig': 'none', 'low': max(24, min(40, low))}
    out = {'fig': name, 'low': low}
    if pattern:
        out['pattern'] = pattern
    if name in ('hold', 'bells'):
        out['low'] = max(33, low)
        if name == 'hold' and b > 0.14 and level >= 2:
            out['octave'] = True
        if name == 'hold' and p.energy < 0.2:  # the hush: a bass and the chord placed after it, nothing rolled
            out['roll'] = False
    elif name == 'rock':
        out.update(low=max(33, low), rate=round(2.6 + 5 * b, 1))
    elif name == 'wave':
        out.update(rate=round(4.4 + 6 * b, 1))
        if b > 0.6:
            out['octave'] = True
    elif name == 'bounce':
        out['low'] = max(33, low)
        bar = p.song.bars[p.first - 1]
        if len(bar.pulses) == 4 and not bar.compound and b > 0.22 and theme_rng.random() < 0.45:
            out['pattern'] = '332'
        if b > 0.4:
            out['octave'] = True
    elif name == 'kit':
        out.update(octave=b >= 0.42, short=b < 0.58)
        if b < 0.42:
            out['low'] = max(33, low)
    elif name == 'line':
        out['octave'] = b >= 0.42
    elif name == 'pulse':
        out.update(octave=b >= 0.4, thick=3)
        if p.does == 'build':
            out['grow'] = 7
    elif name == 'tremolo':
        out['grow'] = 7
    elif name == 'march':
        out['rate'] = round(2.4 + 3.4 * b, 1)
    elif name in ('leap', 'pillar', 'rush'):
        out['low'] = min(low, 30)
        if name == 'leap' and not pattern:
            out['pattern'] = 'leap'
        if name == 'leap' and p.energy >= 0.9 and level >= 4:
            out['thick'] = 4
    return out


def tune_details(p, how, shift, level):
    b = profile.between(level, CEILING, 'floridness') * p.energy
    out = {'set': how, 'octave': shift // 12}
    if p.part:
        out['part'] = p.part
    if how == 'single':
        inner = 0 if b < 0.07 or p.rate > 4.5 or p.energy < 0.2 else 1 if b < 0.34 or p.rate > 3 else 2
        if inner:
            out['inner'] = inner
    elif how in ('chords', 'drive', 'shake', 'hammer'):
        out['inner'] = 1 if b < 0.48 else 2
    return out


def kept_order(level, leading, rng):
    """The gestures the high point may keep, in the order they are tried: at setting 1 one, chosen by the song's first
    leading motion; above it the level's own, shuffled by the seed."""
    if level == 1:
        return ['sixths' if leading[0] in SOFT else 'octaves']
    order = list(KEPT[level])
    rng.shuffle(order)
    return order


def fill_details(p, how, level, weights, last_return, last=False):
    if how in OWN or how in ('ripple', 'none') or getattr(p, 'quiet', False) or p.energy < 0.18:
        return {'kinds': ['none'], 'amount': 0}
    lead = sorted(weights, key=weights.get, reverse=True)
    if level == 1 or p.energy < 0.34:  # gentle, and the song's own: its two leading motions choose
        kinds = list(dict.fromkeys(GENTLE[lead[0]] + GENTLE[lead[1]]))[:3]
    elif level == 2:
        kinds = ['echo', 'scale', 'turn']
    else:
        by = {
            'flowing': ['arpeggio', 'cascade'],
            'leaping': ['scale', 'arpeggio'],
            'driving': ['scale', 'call'],
            'singing': ['echo', 'arpeggio'],
        }
        kinds = list(dict.fromkeys(by[lead[0]] + by[lead[1]]))[:3]
        if p.does == 'peak' and level >= 4:
            kinds = list(dict.fromkeys(['call'] + kinds + ['cascade']))[:4]
        if level >= 4 and p.energy > 0.65 and 'scale' in kinds:  # a strong row's scale in octaves
            kinds[kinds.index('scale')] = 'octave_run'
        if p.does == 'peak' and level >= 3:  # the hands in turn across the keyboard at the peak
            kinds = list(dict.fromkeys(['hand_over_hand'] + kinds))[:4]
        if p.does == 'build' and level >= 3:  # the chord ladder where the music builds
            kinds = list(dict.fromkeys(kinds + ['ladder']))[:4]
        if last_return and level == 5:
            kinds[-1] = 'chromatic'
    amount = {1: 0.2, 2: 0.3, 3: 0.45, 4: 0.65, 5: 0.8}[level] * (0.35 + 0.75 * p.energy)
    meters = {cards.meter_name(b) for b in p.song.bars[p.first - 1 : p.last]}  # none its card refuses here
    kinds = [
        k for k in kinds if not first_gate(lambda b: cards.refused('fill', k, level, b, meters), tempi(p, level, last))
    ]
    if not kinds:
        return {'kinds': ['none'], 'amount': 0}
    return {'kinds': kinds, 'amount': round(min(1.0, amount), 2)}


def free_end(p, beats):
    """Whether the tune leaves the row's last beats alone."""
    return not any(n.on >= p.b - beats - EPS for n in p.notes)


def join_details(ps, i, level, rng, count, how, after, fig=None, kinds=(), tune=None):
    p, q = ps[i], ps[i + 1] if i + 1 < len(ps) else None
    if (
        q is None
        or any(y > p.b - p.song.bars[p.last - 1].length + EPS for x, y in p.stops if x < p.b)
        or any(abs(x - p.b) < 0.1 for x, _ in q.stops)
    ):
        return None  # the band stops there: the stop is the join
    step, change = q.energy - p.energy, q.group != p.group
    if how == 'left' or after == 'left':  # the left hand has, or is about to take, the tune
        return None
    two = tail(p.song.bars, p.song.starts, p.b, 2)  # the last two pulses by their own lengths
    free = free_end(p, two)
    options = []
    if change and step <= -0.25:
        if free:
            options += [('breath', 1.0), ('fall', 0.8 if level >= 4 and p.energy > 0.6 else 0)]
        else:
            options += [('broaden', 0.7)]
    elif change and step >= 0.1 and level >= 2:
        options += [('walk', 1.0)]
        if level >= 3:
            options += [
                ('rush_up', 1.1 if free else 0.3),
                (
                    'swell',
                    0.8
                    if p.song.chords
                    and not any(p.b - p.song.bars[p.last - 1].length + 0.1 < c.start < p.b - 0.1 for c in p.song.chords)
                    else 0,
                ),
            ]
        if free:  # a run that speeds up into the new section
            options += [('pickup_run', 0.7)]
        if level >= 4 and free and not count['closing']:
            options += [('closing', 0.6)]
    elif change and level >= 3 and p.energy > 0.45:
        options += [('walk', 0.7), ('none', 0.5), ('rush_up', 0.5 if free and level >= 4 else 0)]
    elif not change and level >= 3 and p.energy > 0.4:
        options += [('walk', 0.5 * p.energy), ('none', 1.0)]
    if how in OWN:  # both hands are busy with the tune
        options = [(k, w) for k, w in options if k in ('breath', 'broaden', 'none')]
    meters = {cards.meter_name(b) for b in p.song.bars[p.first - 1 : p.last]}  # none its card refuses here
    options = [
        (k, w)
        for k, w in options
        if k == 'none'
        or not first_gate(lambda b: cards.refused('join', k, level, b, meters), tempi(p, level, False, k))
    ]
    # a broadening join slows the row's end: what the row plays holds there too
    if fig is not None:
        mine = [('tune', tune or how), ('left', fig)] + [('fill', x) for x in kinds if x != 'none']
        options = [
            (k, w)
            for k, w in options
            if k != 'broaden'
            or not first_gate(
                lambda b: next(
                    (y for y in (cards.refused(kind, name, level, b, meters) for kind, name in mine) if y), None
                ),
                tempi(p, level, False, k),
            )
        ]
    options = [(k, w / (1 + 0.8 * count[k])) for k, w in options if w > 0]
    if not options:
        return None
    x = rng.random() * sum(w for _, w in options)
    for k, w in options:
        x -= w
        if x <= 0:
            break
    if k == 'none':
        return None
    count[k] += 1
    return {'kind': k}


def dyn_details(p, level, loud_end):
    v = 50 + profile.between(level, _LOUD, 'arc') * p.energy

    # new mode: a hundredth (rounded whole, a soft row rose by two and a loud one by one, and half a step more arc was
    # less)
    def whole(x):
        return round(x, 2) if hasattr(level, 'settings') else round(x)

    if p.does == 'build':
        return {'from': whole(v - 6), 'to': whole(v + 6), 'shape': 'grow'}
    if p.does == 'close' and not loud_end:
        return {'from': whole(v + 3), 'to': whole(v - 9), 'shape': 'fade'}
    return {'from': whole(v - 1), 'to': whole(v + 3), 'shape': 'arch'}


def tempi(p, level, last, join=None):
    """Every tempo a phrase's row may be played at: the song's tempi in its bars, as its trials play them, and times the
    row's own shaping, as the frame lays the plan and the performance shapes it (a tempo may change inside the row: a
    free feel, a rit and a broadening join move it too, `plan.shaped`). A choice the cards allow at all of them is
    refused neither by a trial nor by the plan's check."""
    t = time_details(p, p.song, level, last)
    f = t.get('tempo', 1.0)
    raw = [p.song.seconds.bpm(p.a)] + [v for x, v in p.song.tempo if p.a + EPS < x < p.b - EPS]
    return shaped(raw + [v * f for v in raw], t, join)


def first_gate(gate, ts):
    """The first refusal of a gate over these tempi, or None."""
    return next((w for w in map(gate, ts) if w), None)


def time_details(p, song, level, last):
    out = {}
    alone = sum(1 for t in song.project['tracks'] if t['notes']) == 1
    own = {v for b, v in song.tempo if p.a - EPS <= b < p.b - EPS}
    bar = song.bars[p.first - 1]
    beats = song.seconds.bpm(p.a) / bar.pulses[0][1]
    quiet = (p.section.energy if not alone else p.energy) < 0.36 or getattr(p, 'quiet', False)
    if quiet or beats < 92 and not p.drums:
        out['feel'] = 'free'
        if quiet and len(own) <= 1 and beats > 120 and level >= 3:
            out['tempo'] = 0.86
    if last:
        out['rit'] = 0.2 if p.energy < 0.5 else 0.12
    return out


def why(p, before, choice, ps):
    words = {
        'statement': 'the theme',
        'answer': 'the phrase goes on',
        'return': 'the theme again',
        'build': 'it gathers',
        'peak': 'the strong place',
        'relief': 'a quiet place',
        'bridge': 'between two themes',
        'intro': 'the way in',
        'close': 'the way out',
    }
    text = 'the high point, with the gesture kept for it' if p.high else words[p.does]
    if p.part:
        text += NOBODY.format(p.part)
    if before is not None:
        same = [
            w
            for w, x, y in (
                ('left hand', before[0], choice[0]),
                ('setting', before[1], choice[1]),
                ('octave', before[2], choice[2]),
            )
            if x == y
        ]
        new = [
            w
            for w, x, y in (
                ('left hand', before[0], choice[0]),
                ('setting', before[1], choice[1]),
                ('octave', before[2], choice[2]),
            )
            if x != y
        ]
        text += (
            f'; kept from last time: {", ".join(same) or "the tune only"}; new: {", ".join(new) or "only the loudness"}'
        )
    return text


# ---- the plan
def draft(song, level, seed, ps, trials, bans, off, floor=None, rates=None):
    """One plan; `bans` are (row, technique) not to be used, `off` {(row, 'fill' or 'join' or...)} details to leave out.
    `floor`: see `candidates`; `rates` (a list): filled with each row's chosen notes a second, and nothing more is
    made."""
    rng = random.Random(f'{song.title}:{seed}')
    weights, leading = character(song, rng)
    noise = {k: 0.16 * rng.gauss(0, 1) for k in list(LEFT) + ['leap:gallop'] + list(TUNE)}
    high = next(i for i, p in enumerate(ps) if p.high)
    order = kept_order(level, leading, rng)
    best, spent = None, set()
    for kept in order:  # the gesture kept back: one that the high point can have
        options = candidates(song, ps, level, trials, weights, noise, kept, bans, spent, floor)
        if spent:
            # a row with every choice taken away: no plan, and the rows that are spent
            return None, sorted(spent), 0.0
        mine = [
            r
            for r in options[high]
            if (kept in (r[1], r[2]) or r[1] == 'leap:' + kept)
            and (r[1] in ('own',) or kept == r[2] or r[4].split()[0] == kept.split(':')[0] and ' slow' not in r[4])
        ]
        if not mine or not all(options):
            continue
        base = options[high][0][0]
        options[high] = mine
        path, cost = choose(ps, options, level, most=most_for(weights))
        cost += mine[0][0] - base
        if best is None or cost < best[1] - 0.6:
            best = (path, cost, kept)
    if best is None:
        options = candidates(song, ps, level, trials, weights, noise, None, bans, spent, floor)
        if spent:
            return None, sorted(spent), 0.0
        path, cost = choose(ps, options, level, most=most_for(weights))
        best = (path, cost, None)
    path, cost, kept = best
    if rates is not None:
        rates[:] = [x[4] for x in path]
        return None, [], cost
    motif = call_of(song, ps)
    themes, rows, count = {}, [], collections.Counter()
    loud_end = ps[-1].energy >= 0.55
    high_low = {5: 23, 4: 24, 3: 26, 2: 30, 1: 36}[level]
    returns = [i for i, p in enumerate(ps) if p.does == 'peak']
    again = call_places(song, ps, motif, level, [x[1] for x in path])
    for i, (p, (fig, how, shift, _, _)) in enumerate(zip(ps, path)):
        theme_rng = random.Random(f'{seed}:{song.title}:{p.theme}')
        row = p.spec(does=p.does)
        if p.notes:
            row['tune'] = tune_details(p, how, shift, level)
            if p.sounding < 0.2 and how == 'single':
                row['piece'] = 'vamp'
        else:
            row['tune'], row['piece'] = 'none', 'vamp'
        row['left'] = left_details(p, i, fig, how, level, rng, theme_rng, high_low)
        if not row.get('pedal') and on_every_beat(song, p, row['left'].get('fig')):
            row['pedal'] = 'pulse'
        # a repair spread the hands apart: the left hand an octave lower
        if (i, 'deep') in off and 'low' in row['left']:
            row['left']['low'] = max(28, row['left']['low'] - 12)
        # and its bass without the octave above it, which a clash still reached
        if (i, 'lone bass') in off and row['left'].get('fig') in OCTAVE_BASS:
            row['left']['octave'] = False
        # a heap of the tune's own steps under one pedal: changed on every pulse, and where that is too seldom, none
        if (i, 'pedal') in off and row.get('pedal') in (None, 'harmony'):
            row['pedal'] = 'pulse'
        if (i, 'dry') in off and row.get('pedal') == 'pulse':
            row['pedal'] = 'dry'
        f = fill_details(p, how, level, weights, i == (returns or [-1])[-1], i == len(ps) - 1)
        if not motif or hasattr(level, 'settings') and not calls_allowed(level):
            f['kinds'] = [k for k in f['kinds'] if k != 'call'] or ['none']
        row['fill'] = {'kinds': ['none'], 'amount': 0} if (i, 'fill') in off or not p.notes else f
        if i in again and (i, 'motif') not in off:
            row['motif'] = again[i]
            row['why'] = ''
        played = (row['tune'].get('set') if isinstance(row.get('tune'), dict) else row.get('tune')) or how
        j = join_details(
            ps,
            i,
            level,
            rng,
            count,
            how,
            path[i + 1][1] if i + 1 < len(path) else None,
            row['left'].get('fig') or fig,
            row['fill']['kinds'],
            played,
        )
        if j and (i, 'join') not in off:
            row['join'] = j
        row['dyn'] = dyn_details(p, level, loud_end)
        t = time_details(p, song, level, i == len(ps) - 1)
        if t:
            row['time'] = t
        if p.high:
            top = max(p.notes, key=lambda n: (n.pitch, n.dur))
            _, d = song.bar_at(top.on).pulses[0]
            if top.dur >= 1.9 * d and (i, 'keep') not in off:
                bar = song.bar_at(top.on)
                end = top.end - 0.1
                eb = song.bar_at(end)
                row['keep'] = {
                    'from': [bar.n, round(top.on - bar.start + 1, 4)],
                    'to': [eb.n, round(end - eb.start + 1, 4)],
                    'scope': 'tune',
                    'why': 'the highest note rings',
                }
        row['why'] = why(p, themes.get(p.theme) if p.theme is not None else None, path[i], ps) + (
            '; the call of the song again, ' + ('high and soft' if row['motif']['as'] == 'high' else 'in the bass')
            if row.get('motif')
            else ''
        )
        if p.theme is not None:
            themes[p.theme] = path[i]
        rows.append((i, row))
    rows = extras(song, ps, rows, level, rng, off)
    settings = {'settings': level.settings()} if hasattr(level, 'settings') else {}  # new mode's profile
    plan = {
        'schema': 'piano-paraphrase/plan-1',
        'title': song.title,
        'written_by': 'rules',
        'floridness': level,
        **settings,
        'seed': seed,
        'character': {'leading': leading, 'weights': weights, 'kept': kept},
        'rows': [r for _, r in rows],
    }
    if motif:
        plan['motifs'] = {'call': motif}
    # new mode: each row's occurrence, before any repair moves rows
    if settings:
        from .plan import occurrences

        for r, o in zip(plan['rows'], occurrences(plan['rows'])):
            r['occurrence'] = o
    return plan, [i for i, _ in rows], cost


def prelude_shift(q):
    """The shift the prelude plays its tune at: its middle note nearest 75, on the keyboard where a shift keeps it
    there."""
    return min([k for k in (-12, 0, 12) if on_keys(q.notes, k)] or [-12, 0, 12], key=lambda k: abs(q.median + k - 75))


def extras(song, ps, rows, level, rng, off):
    """Bars the song does not have: a quiet quotation first, a run into the high point, an ending."""
    total = song.seconds(song.length)
    first, last, out = ps[0], ps[-1], list(rows)
    bar = song.bars[0]
    beats = song.seconds.bpm(0) / bar.pulses[0][1]
    high = next(p for p in ps if p.high)
    # added material is freedom's: in new mode a place is drawn once a song, admitted by band; the song's own form adds
    # nothing (0.5)
    new, fr = hasattr(level, 'settings'), profile.freedom(level)
    key = (lambda name: f'{song.title}:{name}') if new else (lambda name: f'{song.title}:{name}:{level}')
    if getattr(level, 'form', None) == 'own':
        off = set(off) | {'prelude', 'cadenza', 'ending', 'tag'}
    chance = {1: 0, 2: 0, 3: 0.35, 4: 0.6, 5: 0.75}[fr]
    draws = [rng.random() for _ in range(4)]
    home_of_high = [p for p in ps if p.theme is not None and p.theme == high.theme and not p.part]
    if (
        first.energy >= 0.5
        and beats >= 100
        and total >= 70
        and draws[0] < chance
        and home_of_high
        and first.theme != high.theme
        and 'prelude' not in off
    ):
        q = home_of_high[0]
        slow = round(max(0.45, min(0.85, 90 / beats)), 2)
        shift = prelude_shift(q)
        before = [
            (
                -1,
                {
                    'section': 'Prelude',
                    'from': q.first,
                    'to': q.last,
                    'does': 'intro',
                    'energy': 0.2,
                    'tune': {'set': 'single', 'octave': shift // 12},
                    'left': {'fig': 'hold', 'low': 36},
                    'fill': {'kinds': ['none'], 'amount': 0},
                    'dyn': {'from': 62, 'to': 68, 'shape': 'arch'},
                    'time': {'tempo': slow, 'feel': 'free', **({} if level >= 4 else {'rit': 0.15})},
                    'why': 'not in the song at this place: the strongest tune once, slow and alone, before it begins',
                },
            )
        ]
        if fr >= 4 and 'prelude flourish' not in off:  # new mode: a run that failed leaves the quotation
            after = next((c for c in song.chords), None)
            prior = song.chord_at(q.b - 0.01)
            before.append(
                (
                    -1,
                    {
                        'section': 'Prelude',
                        'insert': 1,
                        'piece': 'flourish',
                        'chords': leads_to(song, prior, after, song.sections[0]),
                        'energy': 0.6,
                        'dyn': {'from': 64, 'to': 98, 'shape': 'grow'},
                        'time': {'bpm': round(max(60, beats * bar.pulses[0][1] * 0.65), 1), 'accel': 0.4},
                        'why': 'both hands gather and run up',
                    },
                )
            )
        out = before + out
    elif (
        (fr <= 3 or new)
        and first.energy < 0.4
        and 'prelude' not in off
        and song.chords
        and random.Random(key('bells')).random() < 0.35
    ):
        if fr <= 3 or 'prelude flourish' in off:  # the run's fallback is the bells the band below plays
            out = [
                (
                    -1,
                    {
                        'section': 'Prelude',
                        'insert': 1,
                        'piece': 'bells_intro',
                        'chords': song.chords[0].symbol,
                        'energy': 0.15,
                        'dyn': 52,
                        'why': 'not in the song: open fifths like bells before it begins',
                    },
                )
            ] + out
        else:  # new mode, from freedom 4: the bells' place keeps, as a run
            out = [
                (
                    -1,
                    {
                        'section': 'Prelude',
                        'insert': 1,
                        'piece': 'flourish',
                        'chords': song.chords[0].symbol,
                        'energy': 0.3,
                        'dyn': {'from': 50, 'to': 64, 'shape': 'grow'},
                        'why': 'not in the song: a run up before it begins',
                    },
                )
            ] + out
    starts = [k for k, (i, r) in enumerate(out) if i >= 0 and ps[i].group == high.group]
    if starts and fr >= 4 and beats >= 96 and total >= 70 and high.energy >= 0.8 and 'cadenza' not in off:
        k = starts[0]
        i = out[k][0]
        prior = ps[i - 1] if i > 0 else None
        if prior is not None and prior.energy >= 0.4:
            chord = leads_to(song, song.chord_at(prior.b - 0.01), song.chord_at(ps[i].a + 0.01), ps[i].section)
            e = round(high.energy - 0.1, 2)
            v = 50 + profile.between(level, _LOUD, 'arc') * high.energy
            # a cadenza that failed gives way to band 4's run
            if fr == 5 and draws[1] < 0.8 and 'cadenza piece' not in off:
                run = {
                    'section': ps[i].section.id,
                    'insert': 2,
                    'piece': 'cadenza',
                    'chords': chord,
                    'energy': e,
                    'dyn': {'from': round(v - 16), 'to': round(v + 2), 'shape': 'grow'},
                    'time': {'bpm': round(song.seconds.bpm(ps[i].a) * 0.8, 1), 'accel': 0.2},
                    'pedal': 'half',
                    'why': 'not in the song: the chord that leads into the high point, over the whole keyboard',
                }
            elif draws[1] < 0.6:
                run = {
                    'section': ps[i].section.id,
                    'insert': 1,
                    'piece': 'flourish',
                    'chords': chord,
                    'energy': e,
                    'dyn': {'from': round(v - 22), 'to': round(v - 2), 'shape': 'grow'},
                    'time': {'bpm': round(song.seconds.bpm(ps[i].a) * 0.75, 1), 'accel': 0.25},
                    'why': 'not in the song: one run up into the high point',
                }
            else:
                run = None
            if run:  # `run`, not `new`: that is the mode
                for m, (j, r) in enumerate(out):  # the run takes the place of the join before it
                    if j == i - 1:
                        r.pop('join', None)
                out.insert(k, (-1, run))
    tail = song.chord_at(last.b - 0.01)
    rest = song.bars[last.last - 1]
    settled = tail is not None and (tail.end - tail.start >= 0.9 * rest.length or tail.start <= rest.start + EPS)
    # the song's own last chord, when it ends on one
    end = (spell(tail.root, last.section.key) + tail.quality) if settled else home(song, last.section)
    # and its tune holds a long note there, up to the ending bar's own last pulse
    ended = (
        settled and last.notes and last.notes[-1].end > last.b - 1.1 * rest.pulses[-1][1] and last.notes[-1].dur >= 1.9
    )
    if 'ending' not in off:
        if last.energy >= 0.55 and (fr >= 2 or new):  # new mode: the song's own close chooses the ending, every band
            out[-1][1].get('time', {}).pop('rit', None)
            v = round(50 + profile.between(level, _LOUD, 'arc') * max(0.7, last.energy))
            if fr >= 4 and draws[2] < 0.65 and 'plunge' not in off:  # a plunge that failed leaves the closing chords
                out.append(
                    (
                        -1,
                        {
                            'section': last.section.id,
                            'insert': 1,
                            'piece': 'plunge',
                            'chords': end,
                            'energy': 0.85,
                            'dyn': {'from': v - 4, 'to': v + 4},
                            'time': {'rit': 0.06},
                            'why': 'not in the song: the last chord from top to bottom',
                        },
                    )
                )
            out.append(
                (
                    -1,
                    {
                        'section': last.section.id,
                        'insert': 1,
                        'piece': 'last_chords',
                        'chords': end,
                        'energy': 0.9,
                        'dyn': v + 2,
                        'time': {'rit': 0.16},
                        'pedal': 'pulse',
                        'why': 'not in the song: the close',
                    },
                )
            )
        else:
            v = round(48 + profile.between(level, _LOUD, 'arc') * min(0.3, last.energy))
            top = max((n.pitch for n in last.notes), default=127)
            # the last phrase again, softly, higher, in half the songs an octave over the phrase as it was
            tag = random.Random(key('tag')).random() < 0.5
            was = (out[-1][1].get('tune') or {}).get('octave', 0) if isinstance(out[-1][1].get('tune'), dict) else 0
            if (
                (fr <= 3 or new)
                and tag
                and 'tag' not in off
                and last.notes
                and top + 12 * (was + 1) <= 93
                and last.last - last.first <= 3
            ):
                out[-1][1].get('time', {}).pop('rit', None)
                out.append(
                    (
                        -1,
                        {
                            'section': last.section.id,
                            'from': last.first,
                            'to': last.last,
                            'piece': 'tag_ending',
                            'tune': {'set': 'single', 'octave': was + 1},
                            'left': {'fig': 'hold'},
                            'fill': {'kinds': ['none'], 'amount': 0},
                            'dyn': v - 6,
                            'time': {'rit': 0.12},
                            'why': 'not in the song: the last phrase again, softly and an octave higher',
                        },
                    )
                )
            if not ended:
                out[-1][1].get('time', {}).pop('rit', None)
                # the last chord broken up the keyboard
                arp = fr >= 3 and random.Random(key('arpeggio')).random() < 0.4 and 'final_arpeggio' not in off
                out.append(
                    (
                        -1,
                        {
                            'section': last.section.id,
                            'insert': 1,
                            'piece': 'final_arpeggio' if arp else 'last_chords',
                            'chords': end,
                            'energy': min(0.4, round(last.energy, 2)),
                            'dyn': v,
                            'time': {'rit': 0.2, 'feel': 'free'},
                            'why': 'not in the song: '
                            + ('the last chord broken up the keyboard' if arp else 'one soft chord to end on'),
                        },
                    )
                )
    from .plan import refused_in

    # a piece its card refuses at a tempo or in a meter it would be played in is not added; an added one is judged at
    # freedom's band (the bells, band 4's fallback, where they are verified)
    kept = []
    for i, r in out:
        band = min(fr, 3) if r.get('piece') == 'bells_intro' else fr
        if r.get('piece') is not None and refused_in(
            'piece', r['piece'], band if i < 0 else level, r, [x for _, x in kept], song
        ):
            if i < 0:
                continue
            # a row of the song keeps its bars and its tune, without the set piece (its bars went unplayed and H1 saw
            # none of them)
            r = {k: v for k, v in r.items() if k != 'piece'}
            r['why'] = (r.get('why') or '') + '; no vamp: its card refuses it here'
        kept.append((i, r))
    return kept


# ---- tried as a whole, and mended
def reading(song):
    """What a reader of MusicXML or MIDI found, its chords' evidence with it, for the report; None for other inputs. One
    for `auto` and `build` alike (a rebuild dropped what the reader left out)."""
    if getattr(song, 'reading', None) is None:
        return None
    from .sources import summary

    return {
        **{k: v for k, v in song.reading.items() if k != 'text streams'},
        **({'chords': summary(song.project)} if song.project.get('harmony_evidence') else {}),
    }


OVER_ROUNDS = 4  # versions a half step gets that a floridness gives way to
FLOOR = 6.0  # the cost of a row thinner than the half step below, a whole shortfall


def floor_rates(song, level, seed, ps, trials, known=None):
    """New mode: each row's notes a second in the plan the next half step of floridness down chooses (itself above its
    own half step down), with the same trials; None at 1 or for a plain integer."""
    if not isinstance(level, profile.Level) or level.floridness <= 1.0 + 1e-9:
        return None
    known = {} if known is None else known
    lower = profile.Level(
        max(1.0, level.floridness - 0.5),
        level.difficulty,
        level.freedom,
        level.arc,
        level.parts,
        level.colour,
        level.hand,
        level.form,
    )
    key = round(lower.floridness, 3)
    if key not in known:
        below = floor_rates(song, lower, seed, ps, trials, known)
        # a band's own trials: a technique another band refuses is not tried there (one set of trials a band)
        band = int(lower)
        if band == int(trials.level):
            mine = trials
        else:
            mine = known.setdefault(
                ('trials', band),
                Trials(
                    song,
                    profile.planning(
                        profile.Level(
                            float(band),
                            level.difficulty,
                            level.freedom,
                            level.arc,
                            level.parts,
                            level.colour,
                            level.hand,
                            level.form,
                        )
                    ),
                ),
            )
        rates = []
        draft(song, lower, seed, ps, mine, set(), set(), below, rates)
        known[key] = rates
    return known[key]


def make_plan(song, floridness=3, seed=1, rounds=14, wishes=None, base=None, progress=None, search=True):
    """(plan, arrangement, report, notes on what was changed on the way). The whole piece is written and checked; where
    a hard check finds a fault the row's detail, then its technique, is replaced. `wishes` (told before,
    `apply_wishes`) steer the choice; the rows `base` (an earlier plan) locks stand as they were. `progress`, if
    given, is told each version tried: (its number, the most there will be, {check: result} of its hard faults). New
    mode, a floridness above the difficulty that keeps a hard fault after every version: the highest half step below
    it that has none (`give_way`; `search` False in its own trials)."""
    from .make import arranged

    if hasattr(floridness, 'settings'):  # new mode: a file played in, as it was meant
        from .parts import meant

        song = meant(song)
    full, over = rounds, hasattr(floridness, 'settings') and floridness.floridness > floridness.difficulty + 1e-9
    ps = phrases(song, getattr(floridness, 'form', None) == 'own')
    quiet_place(song, ps, floridness)
    trials = Trials(song, profile.planning(floridness))  # the hand the planner judges by
    bans, off, log, best, tried = set(), set(), [], None, set()
    for i, e in strengths(ps, base).items():  # planned again around the locked rows, as strong as it was
        if e != round(ps[i].energy, 2):  # (a plan holds two decimals: what nobody changed stays as the song has it)
            ps[i].energy = e
    told = apply_wishes(wishes, ps, floridness, bans)
    wished = set(bans)
    below, easy = {}, None  # the rates of the plans of every lower half step, by its value
    floor = floor_rates(song, floridness, seed, ps, trials, below)
    for k in range(rounds):
        plan, rows, cost = draft(song, floridness, seed, ps, trials, bans, off, *([floor] if floor is not None else []))
        # a wish leaves a row no choice at all: that wish gives way there, and says so; row by row, as a draft may name
        # one such row at a time (the second of two left no plan at all)
        while plan is None and best is None and any(b[0] in rows for b in wished & bans):
            for i in rows:
                bans -= {b for b in wished if b[0] == i}
                found = []  # each wish there, with why it cannot be played there, if its own gates say
                for t in told:
                    asked = [
                        kind for kind in ('tune', 'left') if t['wish'].get(kind) and i not in t['over'].get(kind, ())
                    ]
                    if i + 1 in t['rows'] and asked:
                        w, p = {kind: t['wish'][kind] for kind in asked}, ps[i]
                        ts = tempi(p, floridness, i == len(ps) - 1)
                        why = (
                            w.get('left')
                            and first_gate(
                                lambda b: left_gate(
                                    w['left'],
                                    p,
                                    ps,
                                    floridness,
                                    b,
                                    character(song, random.Random(f'{song.title}:{seed}'))[0],
                                ),
                                ts,
                            )
                        ) or (w.get('tune') and first_gate(lambda b: tune_gate(w['tune'], p, floridness, b), ts))
                        found.append((t, why))
                for t, why in found:
                    t.setdefault('impossible', []).append(
                        (
                            i,
                            why
                            or (
                                'given up with another wish for the row, which cannot be played there'
                                if any(w2 for _, w2 in found)
                                else None  # the row allows each wish there: the plan took another (one kept for the peak)
                            ),
                        )
                    )
            plan, rows, cost = draft(
                song, floridness, seed, ps, trials, bans, off, *([floor] if floor is not None else [])
            )
        if plan is None:  # every choice of a row has been taken away: the repairs stop here
            log.append(
                f'every choice tried in row{"s" if len(rows) > 1 else ""} {", ".join(str(i + 1) for i in rows)} of the song: no further repair'
            )
            break
        locked = apply_locks(plan, base)
        retag(plan, rows, song, locked, ps)  # a locked phrase before the tag moves the tag
        if 'settings' in plan:  # new mode: the song's parts, read for every section and row
            from . import parts

            # a wished left hand plays as it is named, not filled with the song's drums or bass
            for t in told:
                for r, i in zip(plan['rows'], rows):
                    if (  # (where a later wish asks another left hand, this one asks nothing)
                        t['wish'].get('left')
                        and i + 1 in t['rows']
                        and i not in t['over'].get('left', ())
                        and not r.get('lock')
                        and (parts.asked(r)['left'] or {}).get('fig') == t['wish']['left']
                    ):
                        r['parts'] = {'schema': 'parts-1', 'set': {'left': False}}
            plan.update(parts.record(song, plan, written={k for k, r in enumerate(plan['rows']) if r.get('lock')}))
            for i, what in sorted(
                (
                    x
                    for x in off
                    if isinstance(x, tuple) and isinstance(x[1], tuple) and x[1][0] in ('card off', 'card thin')
                ),
                key=lambda x: (x[1][0] != 'card off', str(x)),
            ):
                # a card a repair set off in its row; a left hand too thin goes back to the planner's figure, over the
                # song's bass
                for r, j in zip(plan['rows'], rows):
                    if j == i and isinstance(r.get('parts'), dict):
                        if what[0] == 'card off':
                            r['parts'].setdefault('set', {})[what[1]] = False
                        else:
                            r['parts']['thin'] = True
        arr, rep = arranged(song, _copy(plan))
        deep = below.get(round(max(1.0, getattr(floridness, 'floridness', 1) - 1), 3))
        if 'settings' in plan:
            parts.takes_back(plan, arr)
            easy = easier(song, plan, rows, floor, deep) if easy is None else easy
        faults = {name: v for name, v in rep['hard'].items() if not v['ok']}
        thin = thin_rows(arr, plan, rows, floor, deep, off, easy)  # new mode: rows too thin
        if progress is not None:
            progress(k + 1, rounds, faults)
        score = (len(faults), sum(v['count'] for v in faults.values()), len(thin))
        rep['of'] = rows
        if best is None or score < best[0]:
            best = score, plan, arr, rep, len(log)  # how much of the log made this version
        if thin and k < rounds - 1:
            off.update((rows[n], ('card thin', 'left')) for n, *_ in thin)
            whose = {True: 'a whole step below', False: 'the half step below', None: 'a hand half a step easier'}
            log += [
                f"row {n + 1}: {now:.1f} notes a second with the left hand from the song, under the {was:.1f} of {whose[of]}: the planner's figure, over the "
                "song's bass"
                for n, now, was, of in thin
            ]
            if not faults:
                continue
        if not faults:
            break
        seen = (frozenset((name, json_places(v)) for name, v in faults.items()), json_places({'places': plan['rows']}))
        if seen in tried:  # the same plan with the same faults again: the repairs go round in a circle
            log.append('the same plan and faults again: no further repair')
            break
        tried.add(seen)
        if k == rounds - 1:
            log.append(f'{rounds} versions tried: no further repair')
            break
        if not mend(faults, arr, plan, rows, bans, off, log, ps):
            log.append(f'no repair left for {", ".join(sorted(faults))}')
            break
    if best is None:
        raise ValueError('no plan can be made for this song at this setting with these wishes')
    _, plan, arr, rep, made = best
    if told or base:
        rep = {
            **rep,
            'asked': {
                'wishes': kept_wishes(told, plan, arr, rep.get('of'), mended(log[:made])),
                'locked rows': apply_locks(_copy(plan), base),
            },
        }
    rep = {**rep, 'read': song.described(arr)}  # what was read, for every input
    found = reading(song)  # a file read from MusicXML or MIDI: what the reader found
    if found is not None:
        rep = {**rep, 'reading': found}
    log = log[:made] + [f'not kept: {x}' for x in log[made:]]
    # the report is final here: what the command delivers and a round hashes are the same
    if log:
        rep = {**rep, 'repairs': log}
    # the hand cannot hold this floridness here
    if over and search and not rep['ok'] and not _locked_alone(rep['hard'], arr, plan):
        lower = give_way(
            song,
            floridness,
            seed,
            full,
            wishes,
            base,
            progress,
            sorted(k for k, v in rep['hard'].items() if not v['ok']),
        )
        # where no step helps, the floridness asked stays
        if lower is not None and (lower[2]['ok'] or _score(lower[2]) < _score(rep)):
            plan, arr, rep, log = lower
    # nor does a higher floridness play fewer notes than a lower one (a preset is what it says)
    if search and hasattr(floridness, 'settings') and abs(floridness.floridness - floridness.difficulty) > 1e-9:
        now = per_second(arr)
        to = fuller_below(song, floridness, plan['settings']['floridness'], seed, ps, trials, below, now)
        if to is not None:
            few = f'hands of difficulty {floridness.difficulty:g} play fewer notes of this song at {plan["settings"]["floridness"]:g} ({now:.1f} a second'
            try:
                lower = make_plan(
                    song,
                    profile.stepped_to(floridness, to, f'asked {floridness.floridness:g}, played at {to:g}: {few})'),
                    seed,
                    full,
                    wishes,
                    base,
                    progress,
                    search=False,
                )
            except ValueError:  # a wish or a lock that step has no place for
                lower = None
            if lower is not None and _score(lower[2]) <= _score(rep) and now < FEWER * per_second(lower[1]):
                log = [
                    f'floridness {floridness.floridness:g} gave way to {to:g}: {few}, {per_second(lower[1]):.1f} at {to:g})'
                ] + list(lower[3])
                return lower[0], lower[1], {**lower[2], 'repairs': log}, log
    return plan, arr, rep, log


FEWER = 0.97  # up to 3 % fewer notes a second is no fall


def per_second(arr):
    """An arrangement's notes a second, unrounded: by the report's two decimals 3.03 % fewer is 3 %."""
    return len(arr['events']) / max(1e-6, clock_of(arr)(arr['length']))


def fuller_below(song, asked, played, seed, ps, trials, known, now):
    """The half step under the one played (`played`, which has `now` notes a second) that this difficulty's hand seems
    to play more notes at, or None. The planner chooses by the floridness band's own hand, so that above the
    difficulty a higher band's textures, thinned to what the hand keeps, may come to fewer notes than a lower band's
    that it plays whole (Wren at difficulty 3: 11.2 notes a second at 3.5, 10.6 at 4). The half steps from the
    difficulty up, each as drafted, its thin rows mended (`laid`): a step counts where it has no fewer notes than the
    last that counted, within what is no fall. `make_plan` makes the version and compares the two. Where the
    floridness is under the difficulty the hand plays all of it, and only the half step under it is tried: a few notes
    more are no reason for another texture than the one asked for (one short tune in five, played once, had gone from
    4 to 2.5 or less at difficulty 5)."""
    least = asked.difficulty if asked.floridness > asked.difficulty else max(1.0, played - 0.5)
    if played <= least + 1e-9:
        return None
    steps, x = [], played - 0.5
    while x > least + 1e-9:
        steps.append(round(x, 6))
        x -= 0.5
    best = None
    for f in [least] + steps[::-1]:
        level = profile.stepped_to(asked, f, 'a half step tried')
        mine = trials if int(level) == int(trials.level) else known.get(('trials', int(level)))
        if mine is None:  # a difficulty between the half steps of the floridness asked
            mine = known.setdefault(('trials', int(level)), Trials(song, profile.planning(level)))
        floor = known.get(round(max(1.0, f - 0.5), 3)) if f > 1 + 1e-9 else None
        rate = laid(song, level, seed, ps, mine, floor, known.get(round(max(1.0, f - 1), 3)))
        if rate is not None and (best is None or rate >= FEWER * best[1]):
            best = f, rate
    return best[0] if best is not None and now < best[1] else None


def laid(song, level, seed, ps, trials, floor, deep):
    """The notes a second of a half step's plan as drafted, its rows with too thin a left hand from the song mended as
    `make_plan` does (without it Terracotta at 4.5 seemed to have 7.6 a second, and has 10.2); no hard fault is
    looked for. None where it has no plan."""
    from . import make, parts

    plan, rows, _ = draft(song, level, seed, ps, trials, set(), set(), *([floor] if floor is not None else []))
    if plan is None:
        return None
    plan.update(parts.record(song, plan))
    for _ in range(3):
        arr = make.arrange(song, _copy(plan))
        parts.takes_back(plan, arr)
        thin = thin_rows(arr, plan, rows, floor, deep, set())
        if not thin:
            break
        for n, *_ in thin:
            plan['rows'][n]['parts']['thin'] = True
    return per_second(arr)


def easier(song, plan, rows, floor, deep):
    """{phrase: its notes a second} where the hand half a step easier plays this plan, its thin rows mended, held itself
    to the hands easier still from difficulty 1 up, so that a harder hand does not play less (`thin_rows`: a bass
    line of the song that only the harder hand keeps may have fewer notes than the figure the easier one played in
    its place: 10.5 a second at 4, 10.9 at 3.5). Empty at difficulty 1, where the difficulty is the floridness (a
    preset is nobody's half step), and where it is the song's own estimate (nobody has moved it, and the laying takes
    time)."""
    from . import make, parts

    st, best = plan['settings'], {}
    why = str((st.get('reasons') or {}).get('difficulty') or 'set by you')
    if abs(st['difficulty'] - st['floridness']) <= 1e-9 or not why.startswith(
        ('set by you', 'preset ', profile.CHANGED)
    ):
        return best
    steps, x = [], st['difficulty'] - 0.5
    while x > 1 + 1e-9:
        steps.append(round(x, 6))
        x -= 0.5
    for d in ([1.0] if st['difficulty'] > 1 + 1e-9 else []) + steps[::-1]:
        low = _copy(plan)
        low['settings'] = {**st, 'difficulty': d}
        arr = make.arrange(song, _copy(low))
        parts.takes_back(low, arr)
        notes, sec = collections.Counter(e['row'] for e in arr['events']), clock_of(arr)
        now = {
            i: notes[x['n']] / max(0.5, sec(x['end']) - sec(x['start'])) for i, x in zip(rows, arr['rows']) if i >= 0
        }
        # a row mended plays about what it lacked of
        for n, _, was, _ in thin_rows(arr, low, rows, floor, deep, set(), best):
            now[rows[n]] = max(now[rows[n]], was)
        best = now
    return best


def _score(rep):
    """How faulty a version is: its hard checks that fail, then their places."""
    bad = [v for v in rep['hard'].values() if not v['ok']]
    return len(bad), sum(v['count'] for v in bad)


def _locked_alone(hard, arr, plan):
    """Whether every hard fault lies in rows the user locked: they stand at any floridness, so giving it way would not
    mend them."""
    rows = [set(rows_at(k, v, arr)) for k, v in hard.items() if not v['ok']]
    return all(r and all(plan['rows'][n].get('lock') for n in r) for r in rows)


def give_way(song, level, seed, rounds, wishes, base, progress, faults):
    """The plan at the highest half step under the floridness asked, down to the difficulty, that has no hard fault, the
    steps searched by halves (each with `OVER_ROUNDS` versions), then the step over the one found with every round;
    the difficulty itself, with every round, where none has (None where the wishes or the locks leave it no plan). A
    step that gives way plays as the step below would on its own, so a higher floridness never plays less."""
    from . import profile

    first, steps, x = level.floridness, [], level.floridness - 0.5
    while x > level.difficulty + 1e-9:
        steps.append(round(x, 6))
        x -= 0.5

    def at(f, n):
        why = f'asked {first:g}, played at {f:g}: a hand of difficulty {level.difficulty:g} could not hold more in this song ({", ".join(faults)})'
        try:
            return make_plan(song, profile.stepped_to(level, f, why), seed, n, wishes, base, progress, search=False)
        except ValueError:  # a wish or a lock this step has no place for
            return None

    got, lo, hi, best = {}, 0, len(steps) - 1, None
    while lo <= hi:
        mid = (lo + hi) // 2
        got[mid] = at(steps[mid], OVER_ROUNDS)
        if got[mid] is not None and got[mid][2]['ok']:
            best, hi = mid, mid - 1
        else:
            lo = mid + 1
    over = (best if best is not None else len(steps)) - 1
    if over >= 0 and got.get(over) is not None:
        more = at(steps[over], rounds)
        if more is not None and more[2]['ok']:
            best, got[over] = over, more
    last = got[best] if best is not None else at(level.difficulty, rounds)
    if last is None:
        return None
    plan, arr, rep, log = last
    to = steps[best] if best is not None else level.difficulty
    log = [
        f'floridness {first:g} gave way to {to:g}: {", ".join(faults)} at {first:g} with a hand of difficulty {level.difficulty:g}'
    ] + list(log)
    return plan, arr, {**rep, 'repairs': log}, log


# ---- the agent's wishes and locked rows
WHERE = ('all', 'peak', 'section:<name>', 'bars:<first>-<last>')
WISH = ('where', 'tune', 'left', 'quiet', 'strong', 'energy')  # what a wish may say
# `strong` leaves a row this share of its way to the fullest: a chorus planned at .54 goes to .82 and a last one at .94
# to .98, so the song still grows (one strength for all made the last chorus weaker than planned); our choice
LEFT_OF_WAY = 0.4


def unnumbered(section):
    """A section's name without the number after it ("chorus" for "Chorus 2"); a number alone is its name."""
    name = str(section.label or section.id).lower()
    return re.sub(r'[\s_.-]*\d+$', '', name) or name


def wished_rows(where, ps):
    """The phrases a wish names: 'all', 'peak' (every row of the high point), 'section:<name>' (every section of that
    name, whatever number follows it, every time it comes; with its number, that one), 'bars:<first>-<last>' (every
    phrase touching those bars of the song, every time they come). A wish that names no row is an error that
    says what there is: nothing asked is dropped silently."""
    if where == 'all':
        return [i for i, _ in enumerate(ps)]
    if where == 'peak':
        rows = [i for i, p in enumerate(ps) if p.does == 'peak' or getattr(p, 'high', False)]
        if not rows:
            raise ValueError('a wish names the peak, but this song has none at this setting')
        return rows
    if isinstance(where, str) and where.startswith('section:'):
        sid = where.split(':', 1)[1].strip().lower()

        def called(s):
            """Its name with and without the number after it ("chorus1", "chorus"), and its own id ("chorus 2")."""
            return {str(s.id).lower(), str(s.label or '').lower(), unnumbered(s)} - {''}

        rows = [i for i, p in enumerate(ps) if sid in called(p.section)]
        if not rows:
            names = ', '.join(dict.fromkeys(str(p.section.id) for p in ps))
            raise ValueError(f'a wish names the section {sid!r}, which this song does not have; its sections: {names}')
        return rows
    if isinstance(where, str) and where.startswith('bars:'):
        a, _, b = where.split(':', 1)[1].strip().partition('-')
        try:
            a, b = int(a), int(b or a)
        except ValueError:
            raise ValueError(f'a wish names bars as bars:<first>-<last>, whole numbers (not {where!r})') from None
        if b < a:
            raise ValueError(f'a wish names bars from the first to the last (not {where!r})')
        rows = [i for i, p in enumerate(ps) if p.first <= b and p.last >= a]
        if not rows:
            raise ValueError(f'a wish names bars {a}-{b}, but the song as written has bars 1-{max(p.last for p in ps)}')
        return rows
    raise ValueError(f'a wish names its rows by {", ".join(WHERE)} (not {where!r})')


def strengths(ps, base):
    """{phrase: the strength its row has in an earlier plan}, the two read side by side in their order: an opening that
    quotes the song's bars is none of its phrases, and of a phrase cut in parts the first says how strong it is. What
    was made quiet or strong in a version stays so where the version is planned again, and stronger is stronger than it
    was there."""
    rows = [
        (*phrase_of(r), float(r['energy']))
        for r in (base.get('rows') or [] if isinstance(base, dict) else [])
        if isinstance(r, dict) and isinstance(r.get('energy'), (int, float)) and phrase_of(r)
        if r['from'] == phrase_of(r)[0]
    ]
    same = difflib.SequenceMatcher(None, [(p.first, p.last) for p in ps], [r[:2] for r in rows], autojunk=False)
    return {i + k: max(0.0, min(1.0, rows[j + k][2])) for i, j, size in same.get_matching_blocks() for k in range(size)}


def _asks(w):
    """What a wish is about: the strength of its rows, the setting of their tune, their left hand."""
    strength = w.get('quiet') or w.get('strong') or 'energy' in w
    return [k for k, has in (('strength', strength), ('tune', w.get('tune')), ('left', w.get('left'))) if has]


def apply_wishes(wishes, ps, level, bans, figures=None):
    """Wishes told before the automatic plan: a tune setting or a left-hand figure (of `figures`, all of them where none are
    given) for some rows, or rows kept quiet, made stronger or given a strength. A setting or figure is wished by banning the
    others in those rows (the repairs only add bans, so the wish stands while it can); a refused one is said so in the report.
    Returns [(wish, rows, what came of it)]."""
    from . import cards

    figures = tuple(figures or LEFT)

    if wishes is not None and not isinstance(wishes, list):
        raise ValueError('the wishes are a list: {"wishes": [{"where": "peak", "tune": "octaves"}, ...]}')
    out, read = [], []
    for w in wishes or []:
        if not isinstance(w, dict):
            raise ValueError(f'a wish is an object such as {{"where": "peak", "tune": "octaves"}} (not {w!r})')
        unknown = sorted(set(w) - set(WISH))
        if unknown:
            raise ValueError(f'a wish may say {", ".join(WISH)} (not {", ".join(unknown)}): {w}')
        if not set(w) - {'where'}:
            raise ValueError(f'a wish says what it wants (tune, left, quiet, strong or energy): {w}')
        # a name, before it is looked up (a list crashed it)
        if 'tune' in w and (not isinstance(w['tune'], str) or w['tune'] not in TUNE):
            raise ValueError(f'no tune setting is called {w["tune"]!r}; the settings are {", ".join(TUNE)}')
        if 'left' in w and (not isinstance(w['left'], str) or w['left'] not in figures):
            raise ValueError(f'no left-hand figure is called {w["left"]!r}; the figures are {", ".join(figures)}')
        if w.get('left') and w.get('tune') in OWN:
            raise ValueError(
                f'the tune setting {w["tune"]} places both hands, so no left-hand figure can go with it: {w}'
            )
        for word in ('quiet', 'strong'):
            if word in w and not isinstance(w[word], bool):
                raise ValueError(f'{word} is true or false: {w}')
        if w.get('strong') and (w.get('quiet') or 'energy' in w):
            raise ValueError(f'a wish says one of quiet, strong and energy for its rows: {w}')
        if 'energy' in w and not (
            isinstance(w['energy'], (int, float)) and not isinstance(w['energy'], bool) and 0 <= w['energy'] <= 1
        ):
            raise ValueError(f"a wish's energy is a number from 0 to 1: {w}")
        read.append((w, wished_rows(w.get('where', 'all'), ps)))
    last = {}
    for n, (w, rows) in enumerate(read):
        for i in rows:
            # a setting that places both hands and a left-hand figure leave no room for each other: the later is kept
            if w.get('tune') in OWN:
                last.pop((i, 'left'), None)
            if w.get('left') and (i, 'tune') in last and read[last[i, 'tune']][0]['tune'] in OWN:
                last.pop((i, 'tune'))
            last.update(((i, kind), n) for kind in _asks(w))
    for n, (w, rows) in enumerate(read):
        said = []
        mine = {kind: [i for i in rows if last.get((i, kind)) == n] for kind in _asks(w)}
        was = {i: round(ps[i].energy, 2) for i in mine.get('strength', ())}
        if w.get('quiet') and mine['strength']:
            for i in mine['strength']:
                ps[i].energy = min(ps[i].energy, 0.22)
            said.append('kept quiet')
        if w.get('strong') and mine['strength']:
            for i in mine['strength']:
                ps[i].energy = 1 - LEFT_OF_WAY * (1 - ps[i].energy)
            said.append('made stronger')
        if 'energy' in w and mine['strength']:
            for i in mine['strength']:
                ps[i].energy = max(0.0, min(1.0, float(w['energy'])))
            said.append(f'strength {w["energy"]}')
        if w.get('tune') and mine['tune']:
            why = (
                cards.refused('tune', w['tune'], level)
                if w['tune'] in TUNE
                else f'no tune setting is called {w["tune"]!r}'
            )
            if why:
                said.append(f'not {w["tune"]}: {why}')
            else:
                for i in mine['tune']:
                    bans.update((i, h) for h in TUNE if h != w['tune'])
                said.append(f'the tune {w["tune"]}')
        if w.get('left') and mine['left']:
            why = (
                cards.refused('left', w['left'], level)
                if w['left'] in figures
                else f'no left-hand figure is called {w["left"]!r}'
            )
            if why:
                said.append(f'not {w["left"]}: {why}')
            else:
                for i in mine['left']:
                    # its other ways too (leap:gallop)
                    bans.update((i, f) for f in figures + VARIANTS if f.split(':')[0] != w['left'])
                    # a tune setting that places both hands would leave the figure out (stride wished, hammer chosen)
                    bans.update(
                        (i, h) for h in OWN if last.get((i, 'tune')) is None or h != read[last[i, 'tune']][0]['tune']
                    )
                said.append(f'the left hand {w["left"]}')
        over = {kind: [i for i in rows if i not in ours] for kind, ours in mine.items() if len(ours) < len(rows)}
        aim = {i: ps[i].energy for i in mine.get('strength', ())}
        out.append({'wish': w, 'rows': [i + 1 for i in rows], 'taken': said, 'over': over, 'was': was, 'aim': aim})
    return out


def on_every_beat(song, p, fig):
    """Whether a phrase is a jazz one whose left hand strikes every beat: the pedal changes at every beat there too; under a
    held figure it changes at every chord, as everywhere."""
    return (
        harmony_of(p)[0] >= 0.5
        and any(c.tensions for c in song.chords if c.end > p.a + EPS and c.start < p.b - EPS)
        and fig in ('walking', 'boogie', 'stride', 'pulse', 'kit', 'march', 'line', 'bounce', 'leap')
    )


def _place(r):
    """What a row stands for: a song row its bars, an inserted row its piece."""
    return ('insert', r.get('piece')) if r.get('insert') else ('song', r.get('from'), r.get('to'))


def asks_for(r):
    """Whether a plan row's `set` asks for a part of the song."""
    st = (r.get('parts') or {}).get('set') if isinstance(r.get('parts'), dict) else None
    sets = [st, *(st.get('windows') or {}).values()] if isinstance(st, dict) else []
    return any(
        isinstance(v, dict) for d in sets if isinstance(d, dict) for k, v in d.items() if k not in ('windows', 'bass')
    )


def apply_locks(plan, base):
    """Rows the agent locked in an earlier plan (`"lock": true`) stand as they were: a song row by its bars and by which
    time those bars come (a song played twice has two rows of the same bars), an inserted row by its piece and which
    time it comes. Returns the locked rows' numbers in this plan; a locked row this plan has no place for is an error
    that names it."""
    if not base:
        return []
    if 'settings' in plan:
        return _locks_by_occurrence(plan, base)
    rows = base.get('rows', []) if isinstance(base, dict) else []
    from .parts import taken_families

    with_parts = [
        str(j + 1)
        for j, r in enumerate(rows)
        if isinstance(r, dict) and r.get('lock') and (taken_families(r) or asks_for(r))
    ]
    if with_parts:  # a version with the song's parts, asked for without them
        raise ValueError(
            f'the locked row{"s" if len(with_parts) > 1 else ""} {", ".join(with_parts)} of the earlier plan {"were" if len(with_parts) > 1 else "was"} '
            "made with the song's own parts, or asks for them, which this version leaves out (--parts=none): leave that option out, or unlock the rows"
        )
    kept, lost = [], []
    for j, r in enumerate(rows):
        if not isinstance(r, dict) or not r.get('lock'):
            continue
        # which time these bars (or this piece) come
        n = sum(1 for x in rows[:j] if isinstance(x, dict) and _place(x) == _place(r))
        hits = [k for k, x in enumerate(plan['rows']) if _place(x) == _place(r)]
        if n < len(hits):
            # (new mode's records, of nothing taken)
            plan['rows'][hits[n]] = {k: v for k, v in _objects(r).items() if k not in ('parts', 'occurrence')}
            kept.append(hits[n] + 1)
        else:  # with this plan's rows over its bars
            there = sorted(
                {
                    (x['from'], x['to'])
                    for x in plan['rows']
                    if isinstance(x, dict)
                    and 'insert' not in x
                    and isinstance(x.get('from'), int)
                    and isinstance(x.get('to'), int)
                    and not r.get('insert')
                    and isinstance(r.get('from'), int)
                    and isinstance(r.get('to'), int)
                    and x['from'] <= r['to']
                    and x['to'] >= r['from']
                }
            )
            lost.append(
                f'{j + 1} ({"the " + str(r.get("piece")) if r.get("insert") else "bars " + str(r.get("from")) + "-" + str(r.get("to"))}'
                + (f"; this plan's rows there are bars {', '.join(f'{a}-{b}' for a, b in there)})" if there else ')')
            )
    if lost:
        raise ValueError(
            f'the locked {"rows" if len(lost) > 1 else "row"} {", ".join(lost)} of the earlier plan {"have" if len(lost) > 1 else "has"} no place '
            'in this one: a locked row keeps its place only where this plan has a row of the same bars (or the same piece at the same time); '
            "one of bars this song does not have, or of another song's plan, has none"
        )
    return kept


def came(rows):
    """Which of a plan's times through its bars each row is: the occurrence recorded in it, else the one the plan's
    structure gives."""
    return [
        r['occurrence']
        if isinstance(r, dict) and isinstance(r.get('occurrence'), dict) and not occurrence_problems(r)
        else o
        for r, o in zip(rows, occurrences(rows))
    ]


def _locks_by_occurrence(plan, base):
    """New mode's locks: a locked row of the earlier plan goes to the one row of this plan with its occurrence (its
    purpose, its bars or piece, its pass, and of a phrase cut in parts its own bars); its recorded occurrence, else the
    one its plan's structure gives. A lock whose occurrence this plan does not have, or has more than once, is refused
    by name before any row is copied."""
    rows = base.get('rows', []) if isinstance(base, dict) else []
    old = came(rows)
    new = [
        x['occurrence'] if isinstance(x.get('occurrence'), dict) else o
        for x, o in zip(plan['rows'], occurrences(plan['rows']))
    ]

    def key(o, r):
        return o['purpose'], str(o.get('piece') if o['purpose'] == 'insert' else o['span']), o['pass'], part_of(r)

    def named(j, o):
        what = (
            f'the {o.get("piece")}'
            if o['purpose'] == 'insert'
            else f'the {o["purpose"]} of bars {o["span"][0][0]}-{o["span"][1][0] - 1}'
        )
        return f'{j + 1} ({what}' + (f', pass {o["pass"]})' if o['pass'] > 1 else ')')

    from .borrow import over_band
    from .parts import taken_families

    have, goes, lost, off, high, calls = set(plan['settings'].get('parts', profile.PARTS)), {}, [], [], [], []
    own, free = plan['settings'].get('form') == 'own', plan['settings'].get('freedom', 5)
    for j, r in enumerate(rows):
        if not isinstance(r, dict) or not r.get('lock') or old[j] is None:
            continue
        missing = [f for f in taken_families(r) if f not in have]  # a part the settings now leave out
        if missing:
            off.append(f'{named(j, old[j])}: {", ".join(missing)}')
        over = over_band(r, int(plan['floridness']))
        if over:
            high.append(f'{named(j, old[j])}: {", ".join(f"{k} from {b}" for k, b in over)}')
        fill = r.get('fill')
        if (own or free < 3) and (
            r.get('motif') or 'call' in (fill.get('kinds') or [] if isinstance(fill, dict) else [fill])
        ):
            calls.append(named(j, old[j]))
        hits = [k for k, o in enumerate(new) if o is not None and key(o, plan['rows'][k]) == key(old[j], r)]
        if len(hits) == 1 and hits[0] not in goes.values():
            goes[j] = hits[0]
        else:
            lost.append(
                named(j, old[j])
                + (
                    ': this plan has it more than once'
                    if len(hits) > 1
                    else ': another locked row is the same occurrence'
                    if hits
                    else ': this plan does not have it'
                )
            )
    if lost:
        way = 'design' in plan and 'design' not in base
        raise ValueError(
            f'{"locked rows" if len(lost) > 1 else "a locked row"} of the earlier plan cannot be kept: row {"; row ".join(lost)}. A locked row '
            'keeps its place only where this plan plays the same occurrence (purpose, bars or piece, and pass); unlock it, or edit this plan'
            + (
                '; the earlier plan is of the old way, and --design=off plans that way, with its openings and endings'
                if way
                else ''
            )
        )
    if off:
        raise ValueError(
            f'the locked {"rows take" if len(off) > 1 else "row takes"} song parts these settings leave out: row {"; row ".join(off)}; '
            'take them in (--parts), or unlock it'
        )
    if high:
        raise ValueError(
            f'the locked {"rows took" if len(high) > 1 else "row took"} song parts that come only at a higher floridness: row {"; row ".join(high)}; '
            'raise the setting (--floridness), or unlock it'
        )
    if calls:  # (the lock brought it back in silence)
        why = (
            "the song's own form (--form=own) leaves out: leave that option out"
            if own
            else 'a freedom under 3 leaves out: raise it (--freedom)'
        )
        raise ValueError(
            f"the locked {'rows' if len(calls) > 1 else 'row'} {'; '.join(calls)} {'answer' if len(calls) > 1 else 'answers'} with the song's call "
            f'("motif", or the run "call"), which {why}, take the call out of the row, or unlock it'
        )
    from .parts import asked

    for j, k in goes.items():
        plan['rows'][k] = {**_objects(rows[j]), 'occurrence': new[k]}
        # a plan of the old mode: its rows took nothing from the song's parts
        if 'settings' not in base and 'insert' not in rows[j]:
            plan['rows'][k]['parts'] = {'schema': 'parts-1', 'take': [], 'for': asked(plan['rows'][k])}
    return [k + 1 for k in goes.values()]


def retag(plan, rows, song, locked=(), ps=None):
    """The tag ending an octave over the phrase before it as that row plays it, its octave stated or chosen by the
    engine (a lock may have moved it), or no tag where that octave goes past the top the tag keeps (93): never the
    same phrase twice at one pitch. A locked tag keeps what it plays: the phrase before it, unlocked, moves under it
    where it can; else the two locks conflict, and the plan says so."""
    from .engine import implied_octave
    from .plan import Frame

    for k in range(len(plan['rows']) - 1, 0, -1):
        tag = plan['rows'][k]
        if tag.get('piece') != 'tag_ending':
            continue
        prev = plan['rows'][k - 1] = _objects(plan['rows'][k - 1])
        f = Frame(song, _copy(plan))
        from .engine import Engine

        # its setting as the engine fills it in where the row leaves it out
        Engine(f).complete(f.rows[k - 1])
        was = implied_octave(f.rows[k - 1].tune, f.rows[k - 1].energy, [n for n in f.tune if n.row == k - 1]) // 12
        if k + 1 in locked:
            mine = _objects(tag).get('tune') or {'set': 'single'}
            # the lock keeps what the tag states; an octave it leaves out is the tag's own: one over the phrase as
            # played (it was read as 0, and the engine played the tag at the phrase's pitch)
            if 'octave' not in mine:
                notes = [
                    n
                    for n in song.tune
                    if song.bars[tag['from'] - 1].start - EPS <= n.on < song.bars[tag['to'] - 1].end - EPS
                ]
                if notes and on_keys(notes, 12 * (was + 1)):
                    tag['tune'] = {**mine, 'octave': was + 1}
                    continue
            # its octave as the engine plays it
            have = implied_octave(mine, f.rows[k].energy, [n for n in f.tune if n.row == k]) // 12
            if have == was + 1:
                continue
            if k in locked:  # two locks that cannot both hold
                raise ValueError(
                    f'the locked rows {k} and {k + 1} conflict: the tag plays at octave {have} and the phrase before it at octave {was}, and a '
                    f'tag is the phrase one octave over it; unlock one of them, or give the tag octave {was + 1}'
                )
            i = rows[k - 1]
            if (
                ps is not None
                and i >= 0
                and any(s == 12 * (have - 1) for s, _ in octaves(ps[i], f.rows[k - 1].tune.get('set', 'single')))
            ):
                # the phrase before it moves under the locked tag where it can; else the lock is refused: a tag is never
                # the phrase at its pitch or under it
                prev['tune'] = {
                    **(prev.get('tune') or {}),
                    'set': f.rows[k - 1].tune.get('set', 'single'),
                    'octave': have - 1,
                }
                continue
            raise ValueError(
                f'the locked tag (row {k + 1}) plays at octave {have} and the phrase before it (row {k}) at octave {was}, and that phrase '
                f'cannot go to octave {have - 1}: a tag is the phrase one octave over it; unlock the tag, or give it octave {was + 1}'
            )
        top = max(
            (
                n.pitch
                for n in song.tune
                if song.bars[tag['from'] - 1].start - EPS <= n.on < song.bars[tag['to'] - 1].end - EPS
            ),
            default=127,
        )
        if top + 12 * (was + 1) <= 93:
            tag['tune'] = {
                **(tag.get('tune') if isinstance(tag.get('tune'), dict) else {'set': 'single'}),
                'octave': was + 1,
            }
        else:
            del plan['rows'][k]
            del rows[k]


def _objects(r):
    """A plan row with its tune, left, fill and join in the object form, as the plan check reads the string form
    (`"left": "hold"`): a locked row is looked into by the repairs and the wishes' report."""
    out = dict(r)
    for key, name in (('tune', 'set'), ('left', 'fig'), ('join', 'kind')):
        if isinstance(out.get(key), str):
            out[key] = {name: out[key]}
    if isinstance(out.get('fill'), str):
        out['fill'] = {'kinds': [out['fill']]}
    return out


def row_name(plan, k):
    """A row as the report names it: its number in plan.json, counted from 1, and its bars of the song."""
    r = plan['rows'][k]
    return f'{k + 1} (the {r.get("piece")})' if r.get('insert') else f'{k + 1} (bars {r.get("from")}-{r.get("to")})'


def mended(log):
    """The rows (numbers in plan.json) the repairs of a version's log name, as the report's repairs line reads them."""
    return {int(m) for x in log if not x.startswith('not kept') for m in re.findall(r'\brows? (\d+)', x)}


def kept_wishes(told, plan, arr, of=None, repaired=()):
    """What came of each wish, by what each row plays, whatever the plan asked there: the rows by their numbers in
    plan.json, each phrase by the row the planner wrote for it (`of`, the version's map: the i-th row not inserted
    need not be the i-th phrase, as an opening that quotes the song's bars comes first); where a repair or a lock
    changed a wished setting, figure or strength, or it gave way when played, the report says so row by row."""
    from .check import outcome

    if of is not None and len(of) == len(plan['rows']):
        where = {}
        for k, i in enumerate(of):
            if i >= 0:
                where.setdefault(i, k)
    else:
        where = dict(enumerate(k for k, r in enumerate(plan['rows']) if not r.get('insert')))
    # every outcome of a row's kind (an alternation read as the last outcome alone)
    played = collections.defaultdict(list)
    for t in arr.get('techniques', []):
        played[(t['row'], t['kind'])].append(t)

    def have(k, kind):
        """A row's setting or figure in the plan, written as a name or an object (a resting vamp's "none" crashed the
        wish's report)."""
        x = plan['rows'][k].get(kind)
        return x if isinstance(x, str) else (x or {}).get('set' if kind == 'tune' else 'fig')

    def plays(k, kind):
        """The settings or figures a row plays, without one that cleanup or a join left too little of."""
        return {x['played'] for x in played.get((k, kind), []) if x.get('pattern') is not False}

    def another(want, x):
        """Whether a record is of another setting or figure, however little of either is left."""
        return x['played'].split(' (')[0] != want

    # each row's strength as played, its own or its section's (a locked row without one was read as kept quiet)
    energy = {x['n']: x['energy'] for x in arr.get('rows', []) if isinstance(x.get('energy'), (int, float))}
    out = []
    for t in told:
        ks = [where[i - 1] for i in t['rows'] if i - 1 in where]
        w, said = t['wish'], list(t['taken'])
        over = {kind: {where[i] for i in rows if i in where} for kind, rows in t.get('over', {}).items()}

        def has_it(k, w=w, over=over):
            """Whether the row plays all the wish still asks there of the tune and the left hand (not what a later wish
            asks instead), in some of its bars at least (a row given up for one wish's sake while another's field was
            played as asked)."""
            asks = [(kind, w[kind]) for kind in ('tune', 'left') if w.get(kind) and k not in over.get(kind, ())]
            return bool(asks) and all(want in plays(k, kind) for kind, want in asks)

        given_up = [(i, why) for i, why in t.get('impossible', []) if i in where and not has_it(where[i])]
        gone = [where[i] for i, _ in given_up]
        for why in dict.fromkeys(why for _, why in given_up):
            ks2 = [where[i] for i, w2 in given_up if w2 == why]
            rows_ = f'row{"s" if len(ks2) > 1 else ""} {", ".join(row_name(plan, k) for k in ks2)}'
            said.append(f'not possible in {rows_}: {why}' if why else f'not taken by this plan in {rows_}')
        was, aim = ({where[i]: e for i, e in t.get(x, {}).items() if i in where} for x in ('was', 'aim'))
        for name, ok in (
            ('kept quiet', lambda e, k: e <= 0.22 + 1e-6),
            ('made stronger', lambda e, k, was=was, aim=aim: e >= aim.get(k, 0) - 0.005 and e > was.get(k, -1)),
            (f'strength {w.get("energy")}', lambda e, k, w=w: abs(e - float(w['energy'])) < 0.005),
        ):
            if name not in said:  # a strength wished, read in the final plan: a locked row keeps its own
                continue
            mine = [k for k in ks if k not in over.get('strength', ())]
            off = [k for k in mine if k in energy and not ok(energy[k], k)]
            for k in off:
                said.append(
                    f'{name[0].lower() + name[1:]}: not in row {row_name(plan, k)}, '
                    + (
                        f'locked at strength {round(energy[k], 2)}'
                        if plan['rows'][k].get('lock')
                        else 'it had strength 1.0 already, the most there is'
                        if name == 'made stronger' and was.get(k) == energy[k] == 1
                        else f'a repair left it at strength {round(energy[k], 2)}'
                        if k + 1 in repaired
                        else f'the plan has strength {round(energy[k], 2)} there'
                    )
                )
            if mine and set(mine) <= set(off):
                said.remove(name)
        for kind, want in (('tune', w.get('tune')), ('left', w.get('left'))):
            line = f'the {"tune" if kind == "tune" else "left hand"} {want}'
            if not want or line not in t['taken']:
                continue
            asking = [k for k in ks if k not in over.get(kind, ())]
            # a wish no row plays where it still asks it (a later wish asks the others) does not read as kept
            if not any(want in plays(k, kind) for k in asking):
                said.remove(line)
            turns = [k for k in asking if want in plays(k, kind) and any(another(want, x) for x in played[k, kind])]
            changed = [k for k in asking if k not in gone and want not in plays(k, kind) and have(k, kind) != want]
            # why, row by row: its lock, the tune resting there, a repair, else the plan as it stands
            locked = [k for k in changed if plan['rows'][k].get('lock')]
            rests = [k for k in changed if k not in locked and kind == 'tune' and have(k, kind) == 'none']
            fixed = [k for k in changed if k not in locked + rests and k + 1 in repaired]
            other = [k for k in changed if k not in locked + rests + fixed]
            for ks_, how, why in (
                (turns, 'only in turn with another figure in', 'the row is locked and keeps its own'),
                (locked, 'not kept in', 'the row is locked and keeps its own'),
                (rests, 'not kept in', "the song's tune rests there, so the row has none to set"),
                (fixed, 'not kept in', 'a repair changed it there (the repairs are listed in report.json)'),
                (other, 'not kept in', 'the plan has another there'),
            ):
                if ks_:
                    said.append(
                        f'{kind} {want} {how} row{"s" if len(ks_) > 1 else ""} {", ".join(row_name(plan, k) for k in ks_)}: {why}'
                    )
            for k in asking:
                # only what was asked as the wish and played otherwise, with its bars
                for x in played.get((k, kind), []):
                    if have(k, kind) == want and x['asked'] == want and x['played'] != want:
                        bars = (
                            f' (bar{"s" if len(x["bars"]) > 1 else ""} {",".join(map(str, x["bars"]))})'
                            if x.get('bars')
                            else ''
                        )
                        said.append(
                            f'{kind} {want} in row {row_name(plan, k)}{bars} gave way to {outcome(x)} when played'
                            + (f' ({x["why"]})' if x.get('why') else '')
                        )
        for kind, rows in over.items():
            if rows:
                what = {'strength': 'strength', 'tune': 'setting of the tune', 'left': 'left hand'}[kind]
                said.append(
                    f'not the {what} in row{"s" if len(rows) > 1 else ""} {", ".join(row_name(plan, k) for k in sorted(rows))}: '
                    'a later wish is asked there instead'
                )
        out.append({'wish': w, 'rows': [row_name(plan, k) for k in ks], 'taken': said})
    return out


def json_places(v):
    import json

    return json.dumps(v.get('places') or [], sort_keys=True)


def _copy(x):
    import json

    return json.loads(json.dumps(x))


def _side(name):
    """The hands whose parts a hard check's fault can come of: the bass, the chord's tones, the low register and the
    left hand are the left's; the right hand's the right's; a hole (H4) none, since a part taken away only widens it;
    else either."""
    if name.startswith('H4'):
        return ''
    if name.startswith(('H5', 'H7')) or 'left hand' in name:
        return 'L'
    return 'R' if 'right hand' in name else 'LR'


def cards_at(arr, fault, n, side='LR', locked=()):
    """[(row, card)]: the song's parts a hard fault's places in row n hold, a beat either side, in the hands of `side`,
    each with the row that plays it: the right hand's cards by name, the left hand's variant as `left` (the names a
    row's `parts.set` takes); never one of a locked row's (`locked`). A fault that names rows, not places, holds
    those of the whole row."""
    row = next((x for x in arr['rows'] if x['n'] == n), None)
    if row is None:
        return []
    locked = set(locked)
    spans = []
    for p in fault.get('places') or []:
        if (
            isinstance(p, (list, tuple))
            and len(p) >= 2
            and isinstance(p[0], int)
            and 1 <= p[0] <= len(arr['bars'])
            and row['first'] <= p[0] <= row['last']
        ):
            at = arr['bars'][p[0] - 1]['start'] + p[1] - 1
            spans.append((at - 1, at + 1))
        elif isinstance(p, int) and p == n:
            first, last = arr['bars'][row['first'] - 1], arr['bars'][row['last'] - 1]
            spans.append((first['start'], last['start'] + last['length']))
    found = set()
    for e in arr['events']:
        if (
            e.get('card')
            and e['hand'] in side
            and e.get('row', n) not in locked
            and any(a - EPS <= e['on'] <= b + EPS for a, b in spans)
        ):
            found.add(
                (
                    e.get('row', n),
                    'left'
                    if e['hand'] == 'L' and e['card'] in ('drums', 'bass', 'figure', 'held', 'quiet')
                    else e['card'],
                )
            )
    return sorted(found)


def thin_rows(arr, plan, rows, floor, deep, off, easy=None):
    """New mode: [(row, its notes a second, those it lacks of, whose those are: True a whole step's below, False the
    half step's, None an easier hand's)] of the rows whose left hand from the song gives way to the figure the
    planner chose (a sparse bass part at preset 5 had taken the place of octaves in quavers), so that the song's
    parts never make a higher floridness thinner: a row thinner than the plan a whole step below plays it (`deep`),
    and, where the whole version would come more than 3 % under the plan of the half step below (`floor`), the rows
    farthest under theirs until it does not; and the same where it has fewer notes than a hand half a step easier
    plays (`easy`, {phrase: notes a second}). Never a locked row, nor one whose plan asks for the part."""
    if floor is None and not easy:
        return []
    notes = collections.Counter(e['row'] for e in arr['events'])
    sec, out, may, less = clock_of(arr), [], [], []
    total = want = own = 0.0
    for n, (i, r, x) in enumerate(zip(rows, plan['rows'], arr['rows'])):
        if i < 0 or floor is not None and i >= len(floor):
            continue
        long = max(0.5, sec(x['end']) - sec(x['start']))
        now = notes[x['n']] / long
        total, want = total + notes[x['n']], want + (floor[i] if floor is not None else 0) * long
        own += (easy or {}).get(i, now) * long
        take = ((r.get('parts') or {}).get('take') or [{}])[0].get('left') or {}
        if (
            take.get('variant') in (None, 'under')
            or r.get('lock')
            or isinstance((r['parts'].get('set') or {}).get('left'), dict)
            or (i, ('card off', 'left')) in off
        ):
            continue
        if floor is not None and deep is not None and i < len(deep) and now < deep[i] - 1e-9:
            out.append((n, now, deep[i], True))
            total += (floor[i] - now) * long  # the planner's figure brings at least the half step below's
        elif floor is not None and now < floor[i] - 1e-9:
            may.append(((floor[i] - now) * long, n, now, floor[i]))
        if easy and now < easy.get(i, 0) - 1e-9:
            less.append(((easy[i] - now) * long, n, now, easy[i]))
    for lack, n, now, was in sorted(may, reverse=True):
        if total >= 0.97 * want - 1e-9:
            break
        out.append((n, now, was, False))
        total += lack
    for lack, n, now, was in sorted(less, reverse=True):
        if total >= own - 1e-9:
            break
        if all(n != x[0] for x in out):
            out.append((n, now, was, None))
            total += lack
    return sorted(out, key=lambda x: x[0])


STEP_DOWN = {
    'cadenza piece': 'a run up in place of the cadenza',
    'prelude flourish': "the prelude without its run (the band below's)",
    'plunge': 'the closing chords without the plunge',
    'final_arpeggio': 'closing chords in place of the final arpeggio',
}


def rows_at(name, v, arr):
    """{row: how many} of a hard fault's places (`v['places']`): a tune note (H1) belongs to the row that sets it, a
    pickup to the phrase it leads into; another place to the row of its bar; a whole number is a row."""
    hits = collections.Counter()
    for place in v['places'] or []:
        if name.startswith('H1') and isinstance(place, (list, tuple)) and len(place) >= 2:
            at = arr['bars'][place[0] - 1]['start'] + place[1] - 1
            n = next((t['row'] for t in arr['tune'] if abs(t['on'] - at) < 0.01), None)
            if n is None:
                n = next((x['n'] for x in arr['rows'] if x['first'] <= place[0] <= x['last']), None)
        elif isinstance(place, (list, tuple)) and len(place) >= 2:
            n = next((x['n'] for x in arr['rows'] if x['first'] <= place[0] <= x['last']), None)
        else:
            n = place if isinstance(place, int) else None
        if n is not None:
            hits[n] += 1
    return hits


def mend(faults, arr, plan, rows, bans, off, log, ps=None):
    """Decide what to change for the faults found: first the details at that place, then the technique of the hand that
    fails. Held clashes (H6) are a matter of where the hands lie: the tune an octave higher where its row allows it,
    then the left hand an octave lower as well, then other techniques."""
    changed, stepped = False, set()  # stepped: the rows given the band below's piece this round
    for name, v in sorted(faults.items()):
        hits = rows_at(name, v, arr)
        # held clashes are a row's own matter: every such row at once
        for n, _ in hits.most_common(None if name.startswith('H6 no clash held') or 'settings' in plan else 2):
            i, row = rows[n], plan['rows'][n]
            # a locked row stands as written: its fault is reported, never repaired
            if row.get('lock'):
                continue
            if i < 0:
                step = (
                    {
                        'cadenza': 'cadenza piece',
                        'plunge': 'plunge',
                        'final_arpeggio': 'final_arpeggio',
                        'flourish': 'prelude flourish' if n < 2 else None,
                    }.get(row.get('piece'))
                    if 'settings' in plan
                    else None
                )
                # new mode: the piece the band below plays there first, so that a step up never leaves fewer bars than
                # the step below
                if step and step not in off:
                    off.add(step)
                    stepped.add(n)
                    log.append(f'{name}: {STEP_DOWN[step]}')
                    changed = True
                    continue
                if n in stepped:  # another fault of the same piece: its step down is tried first
                    continue
                what = {
                    'flourish': 'prelude' if n < 2 else 'cadenza',
                    'cadenza': 'cadenza',
                    'plunge': 'ending',
                    'last_chords': 'ending',
                    'tag_ending': 'tag',
                    'bells_intro': 'prelude',
                    'final_arpeggio': 'ending',
                }.get(row.get('piece'), 'prelude')
                if what not in off:
                    off.add(what)
                    log.append(f'{name}: left out the {what}')
                    changed = True
                continue
            if 'settings' in plan:  # new mode: what the song's parts laid at the fault goes first
                kept, fresh = {k for k, r in enumerate(plan['rows']) if r.get('lock')}, []
                # a tone a chord lacks: the left's part first, then the right's, whose strokes can hold the place
                for side in (_side(name), 'R' if name.startswith(('H7 tensions', 'H7 defining')) else ''):
                    fresh = fresh or [
                        (m, c)
                        for m, c in cards_at(arr, v, n, side, kept)
                        if rows[m] >= 0 and (rows[m], ('card off', c)) not in off
                    ]
                # card refused there, in the row that plays it: the next row's first hit can take the hand off a long
                # note of this one
                if fresh:
                    off.update((rows[m], ('card off', c)) for m, c in fresh)
                    log += [
                        f'{name}: no {", ".join(c for x, c in fresh if x == m)} from the song in row {m + 1}'
                        for m in sorted({m for m, _ in fresh})
                    ]
                    changed = True
                    continue
            # a chord's tones are the left hand's to give when the tune is busy (its tensions too)
            left = 'left hand' in name or name.startswith(('H4', 'H5', 'H7'))
            late = [p for p in v['places'] if isinstance(p, (list, tuple)) and arr['rows'][n]['last'] == p[0]]
            # the plan's setting and figure, the row as played only where the plan leaves them out: to ban what was
            # played in place of what was planned would leave the fault standing
            done = arr['rows'][n] if n < len(arr['rows']) else {}
            t_, l_ = row.get('tune') or done.get('tune') or {}, row.get('left') or done.get('left') or {}
            how = t_ if isinstance(t_, str) else t_.get('set') or 'single'
            fig = (l_ if isinstance(l_, str) else l_.get('fig') or 'hold') + (
                ':gallop' if isinstance(l_, dict) and l_.get('pattern') == 'gallop' else ''
            )
            spans = [h for h in arr.get('hand_over_hand', []) if h['row'] == n]
            places = (
                [
                    arr['bars'][p[0] - 1]['start'] + p[1] - 1
                    for p in v['places']
                    if isinstance(p, (list, tuple)) and len(p) >= 2 and 1 <= p[0] <= len(arr['bars'])
                ]
                if spans
                else []
            )
            if (
                spans
                and (i, 'fill') not in off
                and any(
                    c['start'] - EPS <= t < c['end'] and c['start'] < h['to'] and c['end'] > h['from']
                    for t in places
                    for c in arr['chords']
                    for h in spans
                )
            ):
                # a chord the hands' arpeggio displaced: the fill goes first
                off.add((i, 'fill'))
                log.append(f"{name}: no runs in row {n + 1} (the hands' arpeggio)")
                changed = True
                continue
            if row.get('motif') and (i, 'motif') not in off:
                off.add((i, 'motif'))
                log.append(f'{name}: no call in row {n + 1}')
            elif late and row.get('join') and (i, 'join') not in off:
                off.add((i, 'join'))
                log.append(f'{name}: no {row["join"]["kind"]} at the end of row {n + 1}')
            elif not left and row['fill'].get('kinds') != ['none'] and (i, 'fill') not in off:
                off.add((i, 'fill'))
                log.append(f'{name}: no runs in row {n + 1}')
            elif (
                name.startswith('H7 tensions')
                and not [
                    p
                    for p in v.get('defining missing') or []
                    if arr['rows'][n]['first'] <= p[0] <= arr['rows'][n]['last']
                ]
                and isinstance(row['tune'], dict)
                and not any(b[0] == i and isinstance(b[1], tuple) and b[1][0] == 'shift' for b in bans)
                and ps is not None
                and any(s > 12 * int(row['tune'].get('octave', 0)) for s, _ in octaves(ps[i], how))
            ):
                for s, _ in octaves(ps[i], how):  # a tension the grip has no room for under the tune: the tune higher
                    if s <= 12 * int(row['tune'].get('octave', 0)):
                        bans.add((i, ('shift', s)))
                log.append(f'{name}: the tune an octave higher in row {n + 1}')
            elif name.startswith('H6 no heap') and (i, 'pedal') not in off and row.get('pedal') in (None, 'harmony'):
                # the tune's own steps heap up under a pedal that waits for the harmony: it changes on every pulse there
                off.add((i, 'pedal'))
                log.append(f'{name}: the pedal changed on every pulse in row {n + 1}')
            elif name.startswith('H6 no heap') and (i, 'dry') not in off and row.get('pedal') == 'pulse':
                off.add((i, 'dry'))  # a chromatic run inside one pulse
                log.append(f'{name}: no pedal in row {n + 1}')
            elif (
                name.startswith(('H6 no clash held', 'H6 no semitone'))
                and isinstance(row['tune'], dict)
                and not any(b[0] == i and isinstance(b[1], tuple) and b[1][0] == 'shift' for b in bans)
                and ps is not None
                and any(s > 12 * int(row['tune'].get('octave', 0)) for s, _ in octaves(ps[i], how))
            ):
                for s, _ in octaves(ps[i], how):  # the tune higher, away from the left hand
                    if s <= 12 * int(row['tune'].get('octave', 0)):
                        bans.add((i, ('shift', s)))
                log.append(f'{name}: the tune an octave higher in row {n + 1}')
            elif (
                name.startswith(('H6 no clash held', 'H6 no semitone'))
                and (i, 'deep') not in off
                and (row.get('left') or {}).get('low', 0) > 28
            ):
                # a struck one too with the tune's octave kept: the hands further apart than a clash reaches
                off.add((i, 'deep'))
                log.append(f'{name}: the left hand an octave lower in row {n + 1}')
            elif (
                name.startswith('H6 no clash held')
                and (i, 'deep') in off
                and (i, 'lone bass') not in off
                and row['left'].get('fig') in OCTAVE_BASS
                and row['left'].get('octave', True) is not False
            ):
                # deep, the bass's own octave above it may still lie a minor ninth from the tune
                off.add((i, 'lone bass'))
                log.append(f"{name}: the left hand's bass without its octave in row {n + 1}")
            elif (
                name.startswith('H6 no clash held')
                and (i, 'pedal') not in off
                and row.get('pedal') in (None, 'harmony')
            ):
                off.add((i, 'pedal'))  # a clash the pedal holds over: it changes on every pulse there
                log.append(f'{name}: the pedal changed on every pulse in row {n + 1}')
            elif (
                name.startswith('H6 no clash held')
                and how not in OWN
                and fig != 'none'
                and (i, ('pair', how, fig)) not in bans
            ):
                # then this setting and figure together, every other pair still open
                bans.add((i, ('pair', how, fig)))
                log.append(f'{name}: not {fig} with {how} in row {n + 1}')
            elif (
                name.startswith('H2 right')
                and isinstance(row['tune'], dict)
                and n > 0
                and isinstance(plan['rows'][n - 1].get('tune'), dict)
                and ps is not None
                and int(row['tune'].get('octave', 0)) != int(plan['rows'][n - 1]['tune'].get('octave', 0))
                and len(octaves(ps[i], how)) > 1
                and (i, ('shift', 12 * int(row['tune'].get('octave', 0)))) not in bans
            ):
                # the tune leapt into this row's octave faster than the hand moves
                bans.add((i, ('shift', 12 * int(row['tune'].get('octave', 0)))))
                log.append(f'{name}: the tune out of the octave it leapt to in row {n + 1}')
            elif (
                name.startswith('H7 tensions')
                and how not in ('single', 'none')
                and (i, how) not in bans
                and not [
                    p
                    for p in v.get('defining missing') or []
                    if arr['rows'][n]['first'] <= p[0] <= arr['rows'][n]['last']
                ]
            ):
                # a tension with no room under the tune, its chord's defining tones there: a thinner setting of the tune
                # first, the figure that holds the grip kept (the short G9 lost its hold first)
                bans.add((i, how))
                log.append(f'{name}: not {how} in row {n + 1}')
            elif (left and how not in OWN or how == 'none') and (i, fig) not in bans:
                bans.add((i, fig))
                log.append(f'{name}: not {fig} in row {n + 1}')
            elif how != 'none' and (i, how) not in bans:
                bans.add((i, how))
                log.append(f'{name}: not {how} in row {n + 1}')
            elif (i, fig) not in bans and fig != 'none':
                bans.add((i, fig))
                log.append(f'{name}: not {fig} in row {n + 1}')
            else:
                continue
            changed = True
    return changed


# ---- what the soft checks say
def soft(song, plan, arr, rep):
    """Five measures of one arrangement, as numbers to look at and never to trade a hard check for."""
    if 'settings' in plan:
        from .parts import meant

        song = meant(song)
    rows = rep['soft']['rows']
    own = [(r, x) for i, r, x in zip(rep['of'], plan['rows'], rows) if i >= 0]
    total = sum(x['bars'][1] - x['bars'][0] + 1 for _, x in own)
    top = max(x['notes_per_s'] for _, x in own)
    pairs = collections.Counter()
    for r, x in own:
        pairs[_pair(r)] += (x['bars'][1] - x['bars'][0] + 1) / total
    ps = phrases(song, (plan.get('settings') or {}).get('form') == 'own')
    of = {i: r for i, r in zip(rep['of'], plan['rows']) if i >= 0}
    high = next(i for i, p in enumerate(ps) if p.high)
    mine = _gestures(of[high])
    others = set().union(*[_gestures(r) for i, r in of.items() if i != high]) if len(of) > 1 else set()
    changed, seen = [], {}
    for i, p in enumerate(ps):
        r = of.get(i)
        if r is None or p.theme is None:
            continue
        now = {
            'left': (r['left'] or {}).get('fig'),
            'setting': _pair(r)[1],
            'octave': r['tune'].get('octave') if isinstance(r['tune'], dict) else None,
            'level': round((r['dyn']['from'] if isinstance(r['dyn'], dict) else r['dyn']) / 8),
        }
        if p.theme in seen:
            changed.append(sum(now[k] != seen[p.theme][k] for k in now))
        seen[p.theme] = now
    return {
        'rate': rep['soft']['notes_per_s'],
        'top_rate': top,
        'low_rate': min(x['notes_per_s'] for _, x in own),
        'top_share': round(
            sum(x['bars'][1] - x['bars'][0] + 1 for _, x in own if x['notes_per_s'] >= 0.85 * top) / total, 2
        ),
        'quiet': quiet_bars(own, top) >= 4,
        'own_gesture': bool(mine - others),
        'gesture': sorted(mine - others),
        'returns_changed': round(sum(1 <= c <= 2 for c in changed) / len(changed), 2) if changed else None,
        'returns_the_same': sum(c == 0 for c in changed),
        'demanding': rep['soft']['demanding moves'],
        'pairs': {' + '.join(map(str, k)): round(v, 3) for k, v in pairs.items()},
    }


def quiet_bars(own, top):
    """The longest run of bars, one row after another, under a third of the busiest row."""
    best = run = 0
    for _, x in own:
        run = run + x['bars'][1] - x['bars'][0] + 1 if x['notes_per_s'] <= top / 3 else 0
        best = max(best, run)
    return best


def _pair(r):
    return (r.get('left') or {}).get('fig'), r['tune'] if isinstance(r.get('tune'), str) else (r.get('tune') or {}).get(
        'set'
    )


def _gestures(r):
    """What a listener could take for the mark of a passage: its figure with its pattern, its setting, the depth of its
    bass, a note left to ring."""
    left, how = r.get('left') or {}, _pair(r)[1]
    low = left.get('low')
    return {
        x
        for x in (
            left.get('fig') + ':' + str(left.get('pattern', '')),
            how,
            f'bass from {low}' if isinstance(low, int) and low <= 26 else None,
            'the note rings' if r.get('keep') else None,
        )
        if x
    }
