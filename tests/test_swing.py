"""Swing: read from every kind of file, planned even, and played long and short by every hand alike."""

import collections
import copy
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

from piano_paraphrase import leadsheet, rules, swing, write
from piano_paraphrase.song import Seconds, Song, load

CHORUS = (
    ('C6', 'C5 D5 E5 G5 A5 G5 E5 C5'),
    ('A7', 'C#5 E5 G5 A5 G5 E5 C#5 A4'),
    ('Dm7', 'D5 F5 A5 C6 A5 F5 D5 C5'),
    ('G7', 'B4 D5 F5 G5 F5 D5 B4 G4'),
)
LAST = 'C6 | C5/.6667 D5/.6667 E5/.6666 G5/2'  # a triplet of quarters


def sheet(lengths, head='', times=2, tempo=130):
    """The chorus with its eighths in two lengths, and its last bar a triplet of quarters."""
    bars = [f'{c} | ' + ' '.join(f'{p}/{lengths[k % 2]}' for k, p in enumerate(ns.split())) for c, ns in CHORUS * times]
    bars[-1] = LAST
    return f'title: Shuffle\nmeter: 4/4\ntempo: {tempo}\n{head}section: a {len(bars)}\n' + '\n'.join(bars) + '\n'


QUARTER, EVEN, PAIR, TRIPLET, DOTTED = (1,), (0.5, 0.5), (0.6667, 0.3333), (0.3333, 0.3333, 0.3334), (0.75, 0.25)


def beats(tune, under, bars=12):
    """A song whose tune has the lengths of `tune`, a beat each, in every bar, over chords broken as `under` on every beat."""
    pitches = ('C5', 'E5', 'G5', 'F5', 'D5')
    lengths = [x for beat in tune for x in beat]
    line = ' '.join(f'{pitches[k % 5]}/{x}' for k, x in enumerate(lengths))
    text = f'title: Beats\nmeter: 4/4\ntempo: 84\nsection: a {bars}\n' + f'C | {line}\n' * bars
    notes = [(beat + sum(under[:k]), x, (48, 55, 60)[k]) for beat in range(4 * bars) for k, x in enumerate(under)]
    made = leadsheet.project(text)
    made['tracks'].append(
        {
            'id': 'under',
            'name': 'under',
            'role': 'harmony',
            'notes': [
                {'id': f'u{k}', 'on': round(a, 4), 'duration': d, 'pitch': p} for k, (a, d, p) in enumerate(notes)
            ],
        }
    )
    return Song(made)


CHANGES = 'title: Changes\nmeter: 4/4\ntempo: 120\nswing: 0.67\nsection: a 4\nsection: b 4\n{0}{0}swing: 0.5\n{0}{0}swing: 0.67\n{0}{0}{0}{0}'.format(
    'C | C5/.5 E5/.5 G5/.5 E5/.5 A5/.5 G5/.5 E5/1\n'
)


def load_text(text):
    """A lead sheet read from a file of its own."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'sheet.txt'
        path.write_text(text, encoding='utf-8')
        return load(path)


def made(song, setting=3):
    """(plan, arrangement, its files) of a version."""
    plan, arr, report, _ = rules.make_plan(song, setting, 1)
    return plan, arr, write.files(arr, song.project, plan, report)


class Read(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def load(self, name, data):
        path = self.folder / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8'))
        return load(path)

    def said(self, song):
        return song.project['clock'].get('swing') and {k: song.project['clock']['swing'][k] for k in ('ratio', 'unit')}

    def test_only_long_and_short_pairs_are_swing(self):
        """A ballad over triplets, dotted eighths and a triplet here and there are not."""
        for tune, under in (
            ((QUARTER,) * 4, TRIPLET),
            ((QUARTER, DOTTED) * 2, TRIPLET),
            ((DOTTED, TRIPLET, DOTTED, QUARTER), TRIPLET),
            ((EVEN,) * 4, TRIPLET),
            ((TRIPLET, QUARTER, TRIPLET, TRIPLET), QUARTER),
            ((DOTTED,) * 4, QUARTER),
            ((PAIR,) * 4, EVEN),
        ):
            self.assertIsNone(swing.found(beats(tune, under)), (tune, under))
        for tune, under in (((PAIR,) * 4, QUARTER), ((PAIR, TRIPLET, PAIR, QUARTER), PAIR), ((PAIR,) * 4, TRIPLET)):
            self.assertEqual(swing.found(beats(tune, under))[0], {'ratio': 0.6667, 'unit': 0.5}, (tune, under))

    def test_a_tune_written_in_triplets_and_one_written_even_are_one(self):
        triplets = self.load('triplets.txt', sheet(('.6667', '.3333')))
        even = self.load('even.txt', sheet(('.5', '.5'), 'swing: 0.67\n'))
        for song in (triplets, even):
            self.assertEqual(self.said(song), {'ratio': 0.6667, 'unit': 0.5})
            self.assertEqual({round(n.on % 1, 3) for n in song.tune}, {0.0, 0.25, 0.5})
        one, two = made(triplets)[2], made(even)[2]
        for name in ('arrangement.mid', 'arrangement.musicxml', 'song.json'):
            self.assertEqual(one[name], two[name], name)

    def test_a_quicker_row_on_the_late_eighth_keeps_every_note(self):
        """An eighth and a triplet of sixteenths, six to a beat: the row goes as one, even beside a swing of two to one."""
        for cell, places in (
            ('C5/.5 D5/1/6 E5/1/6 D5/1/6', [0, 0.5, 0.67, 0.83]),
            ('C5/1/6 D5/1/6 E5/1/6 F5/1/6 E5/1/6 D5/1/6', [0, 0.17, 0.33, 0.5, 0.67, 0.83]),
            ('C5/.25 D5/.25 E5/1/6 F5/1/6 E5/1/6', [0, 0.33, 0.5, 0.67, 0.83]),
            ('C5/.5 D5/.0625 E5/.0625 F5/.375', [0, 0.5, 0.56, 0.75]),
        ):
            head = 'title: T\nmeter: 2/4\ntempo: 100\nswing: 0.67\nsection: a 4\n'
            song = self.load('row.txt', head + f'C | {cell} G4/1\n' * 4)
            self.assertEqual([round(song.swing(n.on), 2) for n in song.tune if n.on < 1], places, cell)
            self.assertEqual(len(song.tune), 4 * (len(places) + 1), cell)

    def test_a_midi_file_whose_off_beats_are_late(self):
        song = Song(json.loads(json.dumps(self.load('a.txt', sheet(('.6667', '.3333'))).project)))
        played = [(song.swing(n.on), song.swing(n.on + n.dur) - song.swing(n.on), n.pitch) for n in song.tune]
        words = [(c.start, 6, c.symbol) for c in song.chords]
        got = self.load('a.mid', helpers.midi_file([played], tempo=130, words=words))
        self.assertEqual(self.said(got), {'ratio': 0.6667, 'unit': 0.5})
        for mine, theirs in zip(got.tune, song.tune):
            self.assertAlmostEqual(mine.on, theirs.on, delta=0.02)  # a MIDI file counts in ticks

    def test_a_score_says_it_in_a_word_or_for_a_player_program(self):
        even = self.load('a.txt', sheet(('.5', '.5'), 'swing: 0.67\n'))
        score = made(even, 1)[2]['arrangement.musicxml'].decode('utf-8')
        back = self.load('own.musicxml', score)
        self.assertEqual(self.said(back), {'ratio': 0.6667, 'unit': 0.5})
        light = made(self.load('a.txt', sheet(('.5', '.5'), 'swing: 0.6\n')), 1)[2]['arrangement.musicxml']
        self.assertEqual(self.said(self.load('own.musicxml', light)), {'ratio': 0.6, 'unit': 0.5})  # not the word's
        start = score.index('<sound><swing>')
        worded = score[:start] + score[score.index('</sound>', start) + len('</sound>') :]
        for word, unit in (
            ('Medium Swing', 0.5),
            ('Shuffle feel', 0.5),
            ('Swing 16ths', 0.25),
            ('Swing quarters', 1.0),
            ('Swing, quarter = 120', 0.5),
            ('シャッフル', 0.5),
            ('16分音符搖擺', 0.25),
        ):
            got = self.load('words.musicxml', worded.replace('>Swing<', f'>{word}<'))
            self.assertEqual(self.said(got), {'ratio': 0.6667, 'unit': unit}, word)
        tempo = self.load('words.musicxml', worded.replace('>Swing<', '>Moderate swing, q = 160<'))
        self.assertEqual(self.said(tempo), {'ratio': 0.6667, 'unit': 0.5})
        for word in ('Straight eighths', 'Even 8ths, no swing', 'Moderato'):
            self.assertFalse(self.said(self.load('words.musicxml', worded.replace('>Swing<', f'>{word}<'))), word)

    def test_a_project_states_it_for_the_part_that_sings(self):
        project = helpers.band_project(times=1)
        ratios = {'tune': 0.62, 'bass': 0.7, 'guitar': 0.72, 'viola': 0.7}
        for t in project['tracks']:
            if t['id'] in ratios:
                t.setdefault('performance', {})['swing'] = {'ratio': ratios[t['id']]}
        song = self.load('song.json', json.dumps(project))
        self.assertEqual(self.said(song), {'ratio': 0.62, 'unit': 0.5})
        places = {round(n.on, 4) for n in song.tune}
        self.assertEqual(places, {round(n.on, 4) for n in Song(helpers.band_project(times=1)).tune})

    def test_a_file_that_says_it_is_even_is_even(self):
        """Whatever its notes look like: they stay the triplets they are written as."""
        long_short = sheet(('.6667', '.3333'))
        self.assertEqual(
            self.said(self.load('a.txt', long_short)), {'ratio': 0.6667, 'unit': 0.5}
        )  # found in its notes
        even = self.load('a.txt', sheet(('.6667', '.3333'), 'swing: 0.5\n'))
        self.assertIsNone(even.swing)
        score = made(even, 1)[2]['arrangement.musicxml'].decode('utf-8')
        self.assertNotIn('Swing', score)
        at = score.index('</attributes>') + len('</attributes>')
        word = '<direction placement="above"><direction-type><words>Straight</words></direction-type></direction>'
        self.assertIsNotNone(self.load('b.musicxml', score).swing)
        self.assertIsNone(self.load('b.musicxml', score[:at] + word + score[at:]).swing)

    def test_what_does_not_swing(self):
        dotted = sheet(('.75', '.25'))
        for text in (helpers.lead_sheet(), helpers.lead_sheet('6/8'), dotted, sheet(('.5', '.5'))):
            self.assertIsNone(self.said(self.load('a.txt', text)))

    def test_where_a_beat_is_three_eighths_its_long_and_short_are_written_out(self):
        """A shuffle in 12/8 is played as written, whatever word stands over it; a lead sheet that asks for more is told."""
        blues = (
            'title: Blues\nmeter: 12/8\ntempo: 90\n{}section: a 4\n' + 'C7 | C5/1 E5/.5 G5/1 A5/.5 C6/1.5 r/1.5\n' * 4
        )
        with self.assertRaisesRegex(ValueError, 'line 4: in 12/8 no beat holds a pair of eighths'):
            self.load('a.txt', blues.format('swing: 0.67\n'))
        song = self.load('a.txt', blues.format(''))
        score = made(song, 1)[2]['arrangement.musicxml'].decode('utf-8')
        word = '<direction placement="above"><direction-type><words>Shuffle</words></direction-type></direction>'
        at = score.index('</attributes>') + len('</attributes>')
        self.assertIsNone(self.load('shuffle.musicxml', score[:at] + word + score[at:]).swing)
        sixteenths = self.load('a.txt', blues.format('swing: 0.6 16ths\n'))
        self.assertEqual(
            [round(sixteenths.swing(x), 3) for x in (0.25, 1.0, 1.25, 1.5, 1.75)], [0.3, 1.0, 1.3, 1.5, 1.8]
        )

    def test_the_twos_of_an_uneven_meter_swing_and_its_three_does_not(self):
        bar = 'C | C5/.5 E5/.5 G5/.5 E5/.5 C5/.5 D5/.5 E5/.5\n'
        for groups, moved in (('2+2+3', {0.5: 0.667, 1.5: 1.667}), ('3+2+2', {2.0: 2.167, 3.0: 3.167})):
            song = self.load(
                'a.txt', f'title: T\nmeter: 7/8 = {groups}\ntempo: 120\nswing: 0.67\nsection: a 4\n' + bar * 4
            )
            got = {x / 2: round(song.swing(x / 2), 3) for x in range(7)}
            self.assertEqual({x: y for x, y in got.items() if x != y}, moved)
            _, arr, files = made(song)
            project = json.loads(files['song.json'])  # music-skill would count its pairs from the bar line
            self.assertFalse(any('swing' in t['performance'] for t in project['tracks']))
            self.assertEqual(write.same_as(arr, project, files['arrangement.mid']), [])

    def test_a_swing_that_is_none_is_refused_by_its_line(self):
        for value in ('0.9', '0.3', 'yes', '3'):
            with self.assertRaisesRegex(ValueError, 'line 4: a swing'):
                self.load('a.txt', sheet(('.5', '.5'), f'swing: {value}\n'))
        with self.assertRaisesRegex(
            ValueError, 'line 9: the bars of a song that swing all swing alike, as line 4 says'
        ):
            self.load('a.txt', CHANGES.replace('swing: 0.5\n', 'swing: 0.6\n'))


class Played(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / 'a.txt'
        path.write_text(sheet(('.5', '.5'), 'swing: 0.67\n'), encoding='utf-8')
        self.song = load(path)

    def test_both_hands_swing_with_the_tune(self):
        """No even off-beat is left under the tune's late ones: every onset of the file, its small deviations aside."""
        for setting in (1, 3, 5):
            _, arr, files = made(self.song, setting)
            self.assertEqual(write.same_as(arr, json.loads(files['song.json']), files['arrangement.mid']), [])
            beats = Seconds([tuple(t) for t in arr['tempo']])
            played = [beats.beat(ms / 1000) % 1 for _, ms, *_ in write.read_midi(files['arrangement.mid'])[0]]
            late = sum(0.6 <= x <= 0.73 for x in played)
            even = sum(0.45 <= x <= 0.55 for x in played)
            self.assertGreater(late, len(played) / 10, setting)
            self.assertLess(even, late / 10, setting)

    def test_a_broken_chord_beside_the_eighths_goes_in_threes_and_meets_them(self):
        """Three to the beat: an even triplet where the swing is two to one, and at any ratio its last note falls with
        the late eighth, so that the hands never nearly meet."""
        from piano_paraphrase.make import arranged

        left = {'fig': 'wave', 'rate': 8}
        rows = [{'from': 1, 'to': 8, 'tune': 'single', 'left': left, 'fill': 'none', 'join': 'none'}]
        for ratio in (0.6667, 0.6):
            song = load_text(sheet(('.5', '.5'), f'swing: {ratio}\n'))
            arr, report = arranged(song, {'floridness': 5, 'seed': 1, 'rows': rows})
            self.assertTrue(report['ok'])
            seconds = Seconds([tuple(t) for t in arr['tempo']], swing.of(arr['swing'], arr['bars']))
            ons = {h: sorted({round(e['on'], 6) for e in arr['events'] if e['hand'] == h}) for h in 'LR'}
            beats = collections.defaultdict(list)
            for on in ons['L']:
                beats[int(on + 1e-6)].append(on)
            threes = [b for b in beats.values() if len(b) == 3]
            self.assertGreater(len(threes), 10)
            for a, b, c in threes:
                whole = seconds(int(a) + 1) - seconds(int(a))
                for on, share in ((b, ratio / 2), (c, ratio)):
                    self.assertAlmostEqual((seconds(on) - seconds(a)) / whole, share, places=2)
            for on in ons['L']:
                apart = min(abs(seconds(on) - seconds(x)) for x in ons['R'])
                self.assertFalse(0.005 < apart < 0.08, (ratio, on, apart))
            page = write.files(arr)['arrangement.musicxml'].decode('utf-8')
            self.assertGreaterEqual(page.count('<tuplet type="start"'), len(threes))

    def test_no_figure_goes_in_fours_beside_the_eighths(self):
        from piano_paraphrase.engine import Engine
        from piano_paraphrase.plan import Frame

        plan = {'floridness': 5, 'seed': 1, 'rows': [{'from': 1, 'to': 8, 'tune': 'single', 'left': {'fig': 'hold'}}]}
        for head, places in (('swing: 0.6\n', [0.0, 0.25, 0.5]), ('', [0.0, 0.25, 0.5, 0.75])):
            engine = Engine(Frame(load_text(sheet(('.5', '.5'), head)), plan))
            self.assertEqual(engine.grid(4.0, 5.0, 4), [4 + x for x in places])
            for rate in (2, 5, 8, 11, 16):
                self.assertEqual(
                    engine.division(4.0, rate, uneven=False) in (4, 8), not head and rate > 5, (head, rate)
                )

    def test_rows_that_fit_neither_pairs_nor_thirds_are_played_evenly(self):
        """Four in the time of three beside swung sixteenths, a triplet beside a light swing or beside a hard one."""
        three = [(0, 6.0, [(0, 1.5), (1.5, 1.5), (3.0, 1.5), (4.5, 1.5)])]
        four = [(0, 4.0, [(k, 1.0) for k in range(4)])]
        for ratio, unit, bars, length, parts in (
            (0.62, 0.25, three, 1.5, 4),
            (0.55, 0.5, four, 1.0, 3),
            (0.8, 0.5, four, 1.0, 3),
            (0.8, 0.5, four, 1.0, 4),
        ):
            late = swing.Swing(ratio, unit, bars)
            got = [late(late.evenly(length * k / parts, length / parts)) for k in range(parts)]
            self.assertEqual([round(x, 4) for x in got], [round(length * k / parts, 4) for k in range(parts)], ratio)
        leaning = swing.Swing(0.62, 0.5, four)
        self.assertEqual([round(leaning(leaning.evenly(k / 3, 1 / 3)), 3) for k in range(3)], [0, 0.31, 0.62])

    def test_the_project_states_it_and_keeps_its_notes_even(self):
        _, arr, files = made(self.song)
        project = json.loads(files['song.json'])
        for t in project['tracks']:
            self.assertEqual(t['performance']['swing'], {'ratio': 0.6667, 'unit': 0.5})
        tune = next(t for t in project['tracks'] if t['id'] == 'tune')
        self.assertEqual({round(n['on'] * 4 % 1, 3) for n in tune['notes']}, {0.0})

    def test_where_the_meter_changes_the_notes_stand_where_they_are_played(self):
        """A music-skill project whose meter changes takes no swing for its parts."""
        _, arr, _ = made(self.song)
        arr = copy.deepcopy(arr)
        half = arr['bars'][4]
        half['num'], half['den'] = 8, 8
        project = write.project(arr)
        self.assertIn('meters', project['clock'])
        self.assertFalse(any('swing' in t['performance'] for t in project['tracks']))
        self.assertEqual(write.same_as(arr, project, write.midi(arr)), [])

    def test_the_hands_have_the_time_the_swing_leaves_them(self):
        """From a late off-beat to the next beat is a third of a beat and not a half."""
        seconds = self.song.seconds
        self.assertAlmostEqual(seconds(1.5) - seconds(1), 60 / 130 * 2 / 3, places=3)
        self.assertAlmostEqual(seconds(2) - seconds(1.5), 60 / 130 / 3, places=3)
        for beat in (0, 0.25, 0.5, 1.1, 3.75, 4, 17.5):
            self.assertAlmostEqual(seconds.beat(seconds(beat)), beat, places=6)


class OnThePage(unittest.TestCase):
    def test_even_eighths_under_the_word_and_triplets_as_triplets(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'a.txt'
            path.write_text(sheet(('.5', '.5'), 'swing: 0.67\n', times=1), encoding='utf-8')
            song = load(path)
        rows = [{'from': 1, 'to': 4, 'tune': 'single', 'left': 'hold', 'fill': 'none', 'join': 'none'}]
        from piano_paraphrase.make import arranged

        arr, report = arranged(song, {'floridness': 1, 'seed': 1, 'rows': rows})
        root = ET.fromstring(write.files(arr)['arrangement.musicxml'].decode('utf-8').split('\n', 2)[2])
        self.assertEqual([w.text for w in root.iter('words') if w.get('font-weight') == 'bold'], ['Swing'])
        kinds = collections.Counter()
        for k, measure in enumerate(root.iter('measure')):
            for n in measure.iter('note'):
                if n.findtext('staff') == '1' and n.find('rest') is None:
                    kinds[k < 3, n.findtext('type'), n.find('time-modification') is not None] += 1
        self.assertGreaterEqual(kinds[True, 'eighth', False], 24)
        self.assertFalse(any(tuplet for first, _, tuplet in kinds if first))
        self.assertTrue(any(tuplet for first, _, tuplet in kinds if not first))

    def test_bars_that_swing_and_bars_that_do_not(self):
        """A lead sheet's swing: between bars holds from the next bar on; the score says so where the feel changes."""
        song = load_text(CHANGES)
        self.assertEqual([b.n for b in song.bars if b.straight], [3, 4])
        self.assertEqual([round(song.swing(x), 3) for x in (0.5, 8.5, 12.5, 16.5)], [0.667, 8.5, 12.5, 16.667])
        self.assertIn('in bars 1-2, 5-8', song.described()['the swing'])
        _, arr, files = made(song)
        played = [bar for bar in arr['bars'] if bar.get('straight')]
        self.assertTrue(played and {bar['src'] for bar in played} == {3, 4})
        project = json.loads(files['song.json'])  # music-skill swings a part as a whole or not at all
        self.assertFalse(any('swing' in t['performance'] for t in project['tracks']))
        self.assertEqual(write.same_as(arr, project, files['arrangement.mid']), [])
        score = files['arrangement.musicxml'].decode('utf-8')
        said = [(int(m.get('number')), w.text) for m in ET.fromstring(score).iter('measure') for w in m.iter('words')]
        said = [(n, w) for n, w in said if w in ('Swing', 'Straight')]
        want, now = [], True
        for bar in arr['bars']:
            if bool(bar.get('straight')) != now:
                now = not now
                want.append((bar['n'], 'Straight' if now else 'Swing'))
        self.assertEqual(said, want)
        self.assertGreater(len(said), 2)
        with tempfile.TemporaryDirectory() as folder:  # and read back, bar by bar
            path = Path(folder) / 'back.musicxml'
            path.write_text(score, encoding='utf-8')
            back = load(path)
        self.assertEqual([b.n for b in back.bars if b.straight], [bar['n'] for bar in played])

    def test_a_triplet_beside_swung_sixteenths_is_one_on_the_page_and_to_the_ear(self):
        bar = ' '.join(['C5/.1667 D5/.1666 E5/.1667 G5/.25 F5/.25'] * 4)
        text = 'title: x\nmeter: 4/4\ntempo: 60\n{}section: a 4\n' + f'C | {bar}\n' * 4
        row = {'from': 1, 'to': 4, 'tune': 'single', 'left': 'hold', 'fill': 'none', 'join': 'none'}
        plan = {'floridness': 3, 'seed': 1, 'rows': [{**row, 'time': {'feel': 'steady'}}]}
        from piano_paraphrase.make import arranged

        for head, late in (('swing: 0.67 16ths\n', 0.833), ('swing: 0.55 16ths\n', 0.775), ('', 0.75)):
            arr, _ = arranged(load_text(text.format(head)), copy.deepcopy(plan))
            clock = Seconds([tuple(t) for t in arr['tempo']], swing.of(arr.get('swing'), arr['bars']))
            played = [round(clock(e['on']) - clock(0), 2) for e in arr['events'] if e['kind'] == 'tune'][:5]
            self.assertEqual(played, [0, 0.17, 0.33, 0.5, round(late, 2)], head)
            page = ET.fromstring(write.files(arr)['arrangement.musicxml'])
            notes = [n for n in page.find('part/measure').iter('note') if n.findtext('staff') == '1'][:5]
            self.assertEqual([n.findtext('type') for n in notes], ['16th'] * 5, head)
            threes = [n.findtext('time-modification/actual-notes') for n in notes]
            self.assertEqual(threes, ['3', '3', '3', None, None], head)

    def test_in_a_beat_of_three_eighths_a_triplet_stands_in_its_own_eighth(self):
        """Swung sixteenths in 6/8: a triplet of the tune beside plain sixteenths in one beat, and a run whose last three
        notes are one."""
        head = 'title: x\nmeter: 6/8\ntempo: 76\nswing: 0.6 16ths\n'
        bar = 'Am | C5/.25 D5/.25 E5/.5 G5/.1667 F5/.1666 E5/.1667 D5/1 C5/.5\n'
        kinds = {}
        for name, text, setting in (('tune', bar * 2, 1), ('run', 'Am | A4/3\n', 5)):
            _, _, files = made(load_text(head + text), setting)
            self.assertNotIn(
                b'\nscore: ', files['report.txt'], name
            )  # the page keeps its marks: nothing on it is wrong
            kinds[name] = [
                (n.findtext('type'), n.findtext('time-modification/actual-notes'))
                for m in ET.fromstring(files['arrangement.musicxml']).iter('measure')
                for n in m.iter('note')
                if n.findtext('staff') == '1' and n.findtext('voice') == '1' and n.find('chord') is None
            ]
        self.assertEqual(kinds['tune'][:6], [('16th', None)] * 2 + [('eighth', None)] + [('16th', '3')] * 3)
        self.assertIn(('32nd', None), kinds['run'])
        self.assertIn(('16th', '3'), kinds['run'])

    def test_a_version_that_does_not_swing_never_says_so(self):
        """A tune in long and short notes over even ones: both are written as they are played."""
        _, arr, files = made(beats((PAIR,) * 4, EVEN))
        self.assertNotIn('swing', arr)
        score = files['arrangement.musicxml'].decode('utf-8')
        self.assertNotIn('Swing', score)
        self.assertGreater(score.count('<tuplet type="start"'), 20)

    def test_a_light_swing_of_sixteenths_is_played_and_not_written(self):
        self.assertIs(swing.checked(0.5), False)
        song_text = sheet(('.5', '.5'), 'swing: 0.55 16ths\n')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'a.txt'
            path.write_text(song_text, encoding='utf-8')
            song = load(path)
        _, arr, files = made(song)
        self.assertEqual(arr['swing'], {'ratio': 0.55, 'unit': 0.25})
        self.assertNotIn(b'<swing>', files['arrangement.musicxml'])
        self.assertEqual(json.loads(files['song.json'])['tracks'][0]['performance']['swing'], arr['swing'])


if __name__ == '__main__':
    unittest.main()
