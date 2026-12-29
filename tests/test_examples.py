"""The examples are what the skill writes: arranged again here, every note, mark and finger is the same."""

import collections
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import BAND, INK, ROOT, run

EXAMPLES = ROOT / 'examples'


def choices(path):
    """What a plan chose, row by row: the bars, the tune's setting, the left hand, the runs, the join."""
    rows = json.loads(path.read_text(encoding='utf-8'))['rows']

    def get(r, field, key):
        value = r.get(field)
        return value.get(key) if isinstance(value, dict) else value

    return [
        (r.get('from'), r.get('piece'), get(r, 'tune', 'set'), get(r, 'left', 'fig'), get(r, 'fill', 'kinds'))
        for r in rows
    ]


def struck(data):
    """How often each key is struck in a MIDI file of two hands: {(1 or 2, key): times}."""
    out, at, hand = collections.Counter(), 14, 0
    while at < len(data):
        end, at, status = at + 8 + int.from_bytes(data[at + 4 : at + 8], 'big'), at + 8, 0
        keys = collections.Counter()
        while at < end:
            while data[at] & 0x80:  # the time since the last event
                at += 1
            at += 1
            if data[at] & 0x80:
                status, at = data[at], at + 1
            if status in (0xFF, 0xF0, 0xF7):
                at += status == 0xFF
                size = 0
                while data[at] & 0x80:
                    size, at = size << 7 | data[at] & 0x7F, at + 1
                at += 1 + (size << 7 | data[at])
                continue
            keys[data[at]] += status >> 4 == 9 and data[at + 1] > 0
            at += 1 if status >> 4 in (0xC, 0xD) else 2
        hand += bool(keys)
        out.update({(hand, k): n for k, n in keys.items() if n})
    return out


def written(text):
    """The same of a score, a tied note once."""
    out = collections.Counter()
    for note in ET.fromstring(text).iter('note'):
        pitch = note.find('pitch')
        if pitch is not None and 'stop' not in [tie.get('type') for tie in note.findall('tie')]:
            key = 'C D EF G A B'.index(pitch.findtext('step')) + int(pitch.findtext('alter') or 0)
            out[int(note.findtext('staff')), key + 12 * (int(pitch.findtext('octave')) + 1)] += 1
    return out


def varint(data, at):
    """A MIDI file's variable-length number at `at`: (value, where the next byte is)."""
    value = 0
    while True:
        value, at = value << 7 | data[at] & 0x7F, at + 1
        if not data[at - 1] & 0x80:
            return value, at


def played(data):
    """A MIDI file of two hands in quarters: ({1 or 2: [(on, off, key)]}, the pedal [(at, down)])."""
    division = int.from_bytes(data[12:14], 'big')
    notes, pedal, at, hand = {}, [], 14, 0
    while at < len(data):
        end, at = at + 8 + int.from_bytes(data[at + 4 : at + 8], 'big'), at + 8
        t, status, down, mine = 0, 0, {}, []
        while at < end:
            delta, at = varint(data, at)
            t += delta
            if data[at] & 0x80:
                status, at = data[at], at + 1
            if status in (0xFF, 0xF0, 0xF7):
                at += status == 0xFF
                size, at = varint(data, at)
                at += size
                continue
            kind = status >> 4
            if kind == 9 and data[at + 1] > 0:
                down[data[at]] = t
            elif kind in (8, 9) and data[at] in down:
                mine.append((down.pop(data[at]) / division, t / division, data[at]))
            elif kind == 0xB and data[at] == 64:
                pedal.append((t / division, data[at + 1] >= 64))
            at += 1 if kind in (0xC, 0xD) else 2
        if mine:
            hand += 1
            notes[hand] = mine
    return notes, sorted(pedal)


def timeline(text):
    """A score's notes in quarters: [(on, end, key, staff, rolled)], a tied note once; its bar lines; and its pedal line:
    [(where, 'start', 'change' or 'stop')]."""
    out, lines, pedal, root = [], [], [], ET.fromstring(text)
    part = root.find('part')
    t, division, tied = 0.0, 1, {}
    for measure in part.iter('measure'):
        lines.append(t)
        last = t
        for el in measure:
            if el.tag == 'attributes' and el.find('divisions') is not None:
                division = int(el.findtext('divisions'))
            elif el.tag in ('backup', 'forward'):
                t += (-1 if el.tag == 'backup' else 1) * int(el.findtext('duration')) / division
            elif el.tag == 'direction' and el.find('direction-type/pedal') is not None:
                kind = el.find('direction-type/pedal').get('type')
                pedal.append((t + int(el.findtext('offset') or 0) / division, kind))
            elif el.tag == 'note' and el.find('grace') is None:
                d = int(el.findtext('duration')) / division
                on = last if el.find('chord') is not None else t
                if el.find('chord') is None:
                    last, t = t, t + d
                pitch = el.find('pitch')
                if pitch is None:
                    continue
                key = 'C D EF G A B'.index(pitch.findtext('step')) + int(pitch.findtext('alter') or 0)
                key += 12 * (int(pitch.findtext('octave')) + 1)
                staff, ties = int(el.findtext('staff')), {x.get('type') for x in el.findall('tie')}
                if 'stop' in ties and (key, staff) in tied:
                    k = tied.pop((key, staff))
                    out[k] = (*out[k][:1], on + d, *out[k][2:])
                else:
                    out.append((on, on + d, key, staff, el.find('notations/arpeggiate') is not None))
                    k = len(out) - 1
                if 'start' in ties:
                    tied[key, staff] = k
    return out, lines, sorted(pedal)


HALF = 0.5 + 1e-6  # of a beat, with what adding up a page of values leaves over


def unlike(midi, score):
    """Where a score says otherwise than its MIDI file: a note in a silence (no key down, the pedal up, a quarter of a
    beat or more), a note tied over a bar line further than it sounds, a note written more than half a beat past where
    it stops sounding, or held by the page's own pedal line more than half a beat past it (each up to where its key is
    struck again), two strokes played apart in two hands written at one place."""
    notes, pedal = played(midi)
    page, lines, marks = timeline(score)
    downs, since = [], None  # where the page's pedal is down
    for x, kind in marks:
        if kind in ('stop', 'change') and since is not None:
            downs.append((since, x))
            since = None
        if kind in ('start', 'change'):
            since = x
    held = sorted((a, b) for v in notes.values() for a, b, _ in v)
    down = None
    for x, on in pedal:
        if on and down is None:
            down = x
        elif not on and down is not None:
            held.append((down, x))
            down = None
    quiet, edge = [], None
    for a, b in sorted(held):
        if edge is not None and a - edge >= 0.25:
            quiet.append((edge, a))
        edge = b if edge is None else max(edge, b)
    found = [
        f'{n[2]} at {n[0]:g} sounds into the silence at {a:g}'
        for a, b in quiet
        for n in page
        if n[0] < b - 0.125 and n[1] > a + 0.125
    ]

    def match(n):
        near = [x for x in notes.get(n[3], []) if x[2] == n[2] and abs(x[0] - n[0]) <= 0.546]
        return min(near, key=lambda x: abs(x[0] - n[0]) + abs((x[1] - x[0]) - (n[1] - n[0])) / 4, default=None)

    def sounds_to(x):
        end, on = x[1], False
        for at, down in pedal:
            if at > end:
                return at if on else end
            on = down
        return end

    def page_sounds_to(end):  # a key let go where the page's pedal is down sounds on until it lifts
        return next((b for a, b in downs if a + 0.001 < end < b - 0.001), end)

    def crowded(n):
        """A note of a chord with both voices of its staff in use: let go before the others it has no value of its own, and
        stands as long as they do (the README's limits: half a beat past its sound at most)."""
        beside = [m for m in page if m[3] == n[3] and m[0] <= n[0] < m[1] and m[2] != n[2]]
        return any(m[:2] == n[:2] for m in beside) and any(m[:2] != n[:2] for m in beside)

    for n in page:
        x = match(n)
        if not x or n[4] or n[1] - sounds_to(x) <= HALF and crowded(n):
            continue
        again_at = min(
            [y[0] for y in notes.get(n[3], []) if y[2] == n[2] and y[0] > x[0] + 0.01]
            + [m[0] for m in page if m[3] == n[3] and m[2] == n[2] and m[0] > n[0] + 0.01],
            default=float('inf'),
        )
        heard, real = min(page_sounds_to(n[1]), again_at), min(sounds_to(x), again_at)
        if heard - real > HALF:
            found.append(f"{n[2]} at {n[0]:g} sounds to {heard:g} with the page's pedal, it sounds to {real:g}")
        # a key struck again before the written end: an ornament, or a note repeated, in one value on the page
        again = any(y[2] == n[2] and x[0] + 0.01 < y[0] < n[1] - 0.01 for y in notes.get(n[3], []))
        if any(n[0] + 0.01 < line < n[1] - 0.01 for line in lines) and n[1] - sounds_to(x) > 0.25:
            found.append(f'{n[2]} at {n[0]:g} is tied to {n[1]:g}, it sounds to {sounds_to(x):g}')
        elif not again and n[1] - sounds_to(x) > HALF:
            found.append(f'{n[2]} at {n[0]:g} is written to {n[1]:g}, it sounds to {sounds_to(x):g}')
    at = collections.defaultdict(dict)
    for n in page:
        x = [y for y in notes.get(n[3], []) if y[2] == n[2] and abs(y[0] - n[0]) <= 0.126]
        if x and not n[4]:
            at[n[0]].setdefault(n[3], []).append(min(x, key=lambda y: abs(y[0] - n[0]))[0])
    for place, hands in at.items():
        if len(hands) == 2 and min(abs(r - l) for r in hands[1] for l in hands[2]) >= 0.125:
            found.append(f'two strokes played apart stand together at {place:g}')
    return found


class Again(unittest.TestCase):
    def same(self, song, name, setting):
        shown = EXAMPLES / name / f'setting-{setting}'
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'out'
            code, _, err = run('auto', song, setting, out)
            self.assertEqual(code, 0, err[-800:])
            for file in ('arrangement.musicxml', 'arrangement.mid'):
                self.assertEqual((out / file).read_bytes(), (shown / file).read_bytes(), (name, setting, file))
            self.assertEqual(choices(out / 'plan.json'), choices(shown / 'plan.json'))

    def test_the_song_in_the_package_at_three_settings(self):
        for setting in (1, 3, 5):
            with self.subTest(setting=setting):
                self.same(INK, 'while-the-ink-is-still-wet', setting)

    def test_a_song_with_a_band(self):
        self.same(BAND, 'neon-cloverleaf', 3)

    def test_every_example_is_whole(self):
        found = sorted(p.parent for p in EXAMPLES.rglob('plan.json'))
        self.assertEqual(len(found), 9)
        for folder in found:
            names = sorted(p.name for p in folder.iterdir())
            want = ['arrangement.mid', 'arrangement.musicxml', 'arrangement.pdf', 'plan.json', 'report.txt']
            self.assertEqual(names, want, folder)
            report = (folder / 'report.txt').read_text(encoding='utf-8')
            self.assertNotIn('FAULT', report, folder)

    def test_every_examples_score_holds_the_notes_of_its_midi_file(self):
        for path in EXAMPLES.rglob('arrangement.mid'):
            with self.subTest(example=path.parent.relative_to(EXAMPLES).as_posix()):
                score = path.with_suffix('.musicxml').read_bytes()
                played, page = struck(path.read_bytes()), written(score)
                self.assertGreater(sum(played.values()), 100)
                self.assertEqual(page - played, collections.Counter())
                missing = 2 * score.count(b'mordent ')  # its sign stands for the first two notes
                self.assertEqual(sum((played - page).values()), missing, played - page)

    def test_every_examples_score_sounds_as_its_midi_file(self):
        """No silence of the MIDI file sounds on the page, no tie holds a note further than the MIDI file does, no
        note is written more than half a beat past its sound, and what the hands play apart stands apart (a rolled
        chord's notes, an ornament, share their value)."""
        for path in EXAMPLES.rglob('arrangement.mid'):
            with self.subTest(example=path.parent.relative_to(EXAMPLES).as_posix()):
                self.assertEqual(unlike(path.read_bytes(), path.with_suffix('.musicxml').read_bytes()), [])


if __name__ == '__main__':
    unittest.main()
