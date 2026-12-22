"""The files of a version hold what is played, within what the program that renders them can read."""

import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers  # noqa: F401  (puts the skill on the path)

from piano_paraphrase import leadsheet, marks, profile, rules, write
from piano_paraphrase.song import Seconds, Song


def version(text, setting=2, options=None):
    song = Song(leadsheet.project(text))
    level = profile.resolve(song, setting, options) if options else setting
    plan, arr, report, _ = rules.make_plan(song, level, 1)
    return song, arr, report, write.files(arr, song.project, plan, report)


def sheet(bars, meter='4/4', tempo=120, title='Probe'):
    return f'title: {title}\nmeter: {meter}\ntempo: {tempo}\n' + '\n'.join(bars) + '\n'


class Tempo(unittest.TestCase):
    def test_a_map_of_many_points_is_made_shorter_and_lasts_as_long(self):
        rng = random.Random(1)
        steps = [[k * 0.5, round(90 + 8 * rng.random(), 2)] for k in range(3000)]
        less = write.fewer(steps, 1500)
        self.assertLessEqual(len(less), write.MOST_TEMPI)
        before, after = Seconds([tuple(s) for s in steps]), Seconds([tuple(s) for s in less])
        far = max(abs(before(b) - after(b)) for b in range(0, 1501))
        self.assertLess(far, 0.003)
        self.assertEqual(write.fewer(steps[:100], 50), steps[:100])

    def test_the_songs_own_changes_stand_on_the_page(self):
        """Where they are, with the number the song gives."""
        text = sheet(['C | C5/1 D5/1 E5/1 F5/1', 'tempo: 120', 'G7 | D5/2 B4/2', 'C | C5/4', 'C | E5/4'], tempo=60)
        page = version(text)[3]['arrangement.musicxml'].decode('utf-8')
        marks = []
        for k, bar in enumerate(page.split('<measure ')[1:]):
            marks += [(k + 1, x.split('<')[0]) for x in bar.split('<per-minute>')[1:]]
        self.assertEqual(marks[:2], [(1, '60'), (2, '120')])

    def test_one_bar_at_another_tempo_is_marked(self):
        """A phrase of its own and a bar long: too short for a tempo of the player's, and the song's is marked."""
        one = [
            'section: a 2',
            'C | C5/1 E5/1 G5/1 E5/1',
            'G | D5/2 B4/2',
            'section: b 1',
            'tempo: 60',
            'Am | C5/1 B4/1 A4/1 E5/1',
        ]
        page = version(sheet([*one, 'section: c 2', 'tempo: 120', 'F | A4/2 C5/2', 'C | C5/4']))[3][
            'arrangement.musicxml'
        ]
        marks = []
        for k, bar in enumerate(page.decode('utf-8').split('<measure ')[1:]):
            marks += [(k + 1, x.split('<')[0]) for x in bar.split('<per-minute>')[1:]]
        self.assertEqual([tempo for _, tempo in marks[:3]], ['120', '60', '120'])
        self.assertEqual(marks[2][0] - marks[1][0], 1)  # that bar alone

    def test_a_short_bar_at_half_the_speed_and_a_tenth_slower_are_marked(self):
        """A bar of 3/8 at 60 between bars at 120, and 108 for one bar inside a phrase at 120: marked, and the tempo
        back where it comes back; the score's tempo is the one it is played at."""
        waltz = sheet(
            [
                'section: a 2',
                'C | C5/0.5 E5/0.5 G5/0.5',
                'C | E5/1.5',
                'section: b 1',
                'tempo: 60',
                'F | F5/0.5 A5/0.5 C6/0.5',
                'section: c 2',
                'tempo: 120',
                'G | D5/0.5 F5/0.5 G5/0.5',
                'C | C5/1.5',
            ],
            meter='3/8',
        )
        tenth = sheet(
            ['section: a 5', 'C | C5/1 D5/1 E5/1 F5/1', 'G | G5/2 E5/2', 'tempo: 108', 'F | A5/1 G5/1 F5/1 E5/1']
            + ['tempo: 120', 'G | D5/2 B4/2', 'C | C5/4']
        )
        phrase = sheet(
            ['section: a 5', 'C | C5/0.5 E5/0.5 G5/0.5', 'C | E5/1.5', 'tempo: 60', 'F | F5/0.5 A5/0.5 C6/0.5']
            + ['tempo: 120', 'G | D5/0.5 F5/0.5 G5/0.5', 'C | C5/1.5'],
            meter='3/8',
        )
        for text, slow, near in ((waltz, 60.0, 0), (tenth, 108.0, 0), (phrase, 60.0, 0.05)):
            page = version(text, 1, {'form': 'own'})[3]['arrangement.musicxml'].decode('utf-8')
            got = []
            for k, bar in enumerate(page.split('<measure ')[1:]):
                got += [(k + 1, float(x.split('"')[0])) for x in bar.split('<sound tempo="')[1:]]
            self.assertEqual([k for k, _ in got], [1, 3, 4], slow)
            self.assertEqual(got[:2], [(1, 120.0), (3, slow)])
            # (back at 120, where the phrase also slows to its end: the tempo it is played at, near the song's)
            self.assertLessEqual(abs(got[2][1] / 120 - 1), near, got)

    def test_a_step_of_a_tenth_that_stays_cuts_a_phrase(self):
        """108 after 120 is a tenth, though floating point makes it 0.0999..."""
        self.assertEqual(len(marks._changes([(0.0, 120.0), (4.0, 108.0), (8.0, 120.0)], 12.0)), 3)


class Meters(unittest.TestCase):
    def test_a_bar_counted_in_a_unit_the_project_can_hold(self):
        for given, wanted in (
            ((7, 8), (7, 8)),
            ((1, 1), (2, 2)),
            ((16, 32), (8, 16)),
            ((6, 32), (3, 16)),
            ((18, 16), (9, 8)),
            ((17, 8), None),
            ((5, 32), None),
        ):
            self.assertEqual(write.meter_there(*given), wanted, given)

    def test_one_it_cannot_hold_is_told(self):
        bars = ['C | C5/8.5', 'G7 | D5/8.5', 'C | C5/8.5']
        song, arr, _, _ = version(sheet(bars, '17/8'))
        self.assertIn('17/8', song.described(arr)['the project'])
        song, arr, _, _ = version(sheet(['C | C5/4', 'G7 | D5/4', 'C | C5/4']))
        self.assertNotIn('the project', song.described(arr))


class Notes(unittest.TestCase):
    def test_the_project_and_the_midi_file_say_what_is_played(self):
        """Very short notes too: a key is down for longer than they are written."""
        _, arr, _, files = version(sheet(['C | C5/.03 r/.97 E5/1 G5/2', 'G7 | D5/2 B4/2', 'C | C5/4']))
        self.assertEqual(write.same_as(arr, json.loads(files['song.json']), files['arrangement.mid']), [])

    def test_the_pedal_is_up_at_the_end(self):
        for text in (sheet(['C | C5/.125'], '1/32', 210), sheet(['C | C5/4', 'G7 | B4/4', 'C | C5/4'])):
            for options in (None, {'form': 'own'}):
                _, arr, _, _ = version(text, options=options)
                self.assertTrue(arr['pedal'])
                self.assertEqual(arr['pedal'][-1][1], 0)

    def test_a_long_name_is_never_cut_through_a_letter(self):
        name = 'A' + '很長的中文段落名稱' * 12
        self.assertLessEqual(len(write.cut(name)), 120)
        self.assertTrue(name.startswith(write.cut(name).decode('utf-8')))
        self.assertGreater(len(write.cut(name)), 110)


if __name__ == '__main__':
    unittest.main()
