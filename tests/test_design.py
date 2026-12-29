"""The design: four questions that have an answer in every song, what may be ticked, and the rows made of the answers."""

import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers
from helpers import BAND, GREENSLEEVES, INK, run

from piano_paraphrase import cards, check, design, growing, idea, make, parts, profile, rules
from piano_paraphrase.chords import Chord, pitch
from piano_paraphrase.leadsheet import project
from piano_paraphrase.plan import problems
from piano_paraphrase.song import Song, load

# one phrase of one theme in half notes, and nothing beside the tune: a song that can give few answers
BARE = """title: Bare
meter: 4/4
tempo: 90
section: verse 4
C | E5/2 D5/2
Am | C5/2 A4/2
F | A4/2 C5/2
G | D5/4
"""
# a tune and chords with no F in them, and an F sharp nowhere: a row that names its steps adds neither
FIVE = """title: No fourth step
meter: 4/4
tempo: 96
section: verse 4
C | E5/1 G5/1 A5/2
Am | C5/1 E5/1 D5/2
C/E | G4/1 C5/1 E5/1 D5/1
Am G@3 | C5/2 r/2
section: chorus 4
C | G5/1 A5/1 C6/2
Am | E5/1 D5/1 C5/2
C/E | E5/1 G5/1 A5/1 G5/1
C | C5/4
"""
# pulses in threes, in twos and in fours
THREES = """title: Threes and twos
meter: 4/4
tempo: {tempo}
section: verse 4
C | C5/1/3 D5/1/3 E5/1/3 G5/1 E5/1/3 D5/1/3 C5/1/3 E5/1
Am | A4/1/3 B4/1/3 C5/1/3 E5/1 D5/.5 C5/.5 A4/1
F | A4/1 C5/1/3 A4/1/3 F4/1/3 A4/2
G | B4/.75 C5/.25 D5/1 B4/2
section: chorus 4
C | E5/.5 D5/.5 C5/.5 D5/.5 E5/1 G5/1
Am | E5/1 C5/1 A4/1/3 C5/1/3 E5/1/3 A5/1
F | F5/.5 E5/.5 D5/.5 C5/.5 A4/2
C | C5/4
"""
# a meter no technique was tried in, then one they were
THIRTEEN = """title: Thirteen
meter: 13/8 = 3+3+3+2+2
tempo: 100
section: verse 4
C | C5/1.5 E5/1.5 G5/1.5 E5/1 D5/1
Am | C5/3 A4/1.5 B4/2
F | A4/1.5 C5/1.5 F5/1.5 E5/2
G | D5/4.5 r/2
{meter}section: chorus 4
C | E5/1 G5/1 C6/{long}
Am | A5/1 E5/1 C5/{long}
F | F5/1 A5/1 C6/{long}
C | C6/{last}
"""
# a quick song whose chords come in half a beat ahead of the bar
AHEAD = """title: Ahead of the bar
meter: 4/4
tempo: 172
section: verse 8
Am F@4.5 | A4/1 C5/1 E5/1.5 C5/.5
F G@4.5 | r/1 A4/1 C5/1.5 D5/.5
G Em@4.5 | r/1 B4/1 D5/1.5 B4/.5
Em Am@4.5 | r/1 G4/1 B4/1.5 A4/.5
Am F@4.5 | r/1 C5/1 E5/1.5 F5/.5
F G@4.5 | r/1 A4/1 C5/1.5 B4/.5
G Em@4.5 | r/1 D5/1 G5/1.5 E5/.5
Em Am | E5/1 G4/1 A4/2
"""
# a chord whose major seventh lies right under the root the tune holds all through it
UNDER = """title: Right under the tune
meter: 4/4
tempo: 100
section: verse 8
Em7 | G4/1 B4/1 E5/2
Am7 | E5/1 C5/1 A4/2
Cmaj7#11 | C4/4
Bm7 | D4/2 F#4/2
Em7 | G4/1 B4/1 E5/2
Am7 | E5/1 C5/1 A4/2
Cmaj7#11 | C4/4
Em7 | E4/4
"""
# chords that begin a hair before their bar, one of them over at the bar line
SHORT = """title: Chords too short to strike
meter: 4/4
tempo: 100
section: verse 4
C G@3.75 | E5/1 G5/1 A5/2
C Am@4.98 | C5/1 E5/1 D5/2
Am F@4.98 | A4/1 C5/1 E5/1 D5/1
G | C5/2 r/2
section: chorus 4
C | G5/1 A5/1 C6/2
Am | E5/1 D5/1 C5/2
F | E5/1 G5/1 A5/1 G5/1
C | C5/4
"""
WRITTEN = {'bare': BARE, 'ahead': AHEAD, 'under': UNDER, 'short': SHORT}
SONGS, MADE = {}, {}


def song_of(name):
    """One of the songs here: `ink`, `greensleeves`, `band` (a whole song with ten parts), the probe tune in a meter, once
    or three times through (`4/4 x3`), or with a band of its own (`band 3/4`)."""
    if name not in SONGS:
        files = {'ink': INK, 'greensleeves': GREENSLEEVES, 'band': BAND}
        meter, _, times = name.removeprefix('band ').partition(' x')
        if name in files:
            made = load(files[name])
        elif name in WRITTEN:
            made = Song(project(WRITTEN[name]))
        elif name.startswith('band '):
            made = Song(helpers.band_project(meter, times=int(times or 1)))
        else:
            made = Song(project(helpers.lead_sheet(meter, times=int(times or 1))))
        SONGS[name] = parts.meant(made)
    return SONGS[name]


def with_bass(*ways):
    """The probe tune over a bass of its own: for each of its two sections how many equal strokes a bar, and whether they
    walk from key to key."""
    made = helpers.band_project('4/4', times=1)
    song, bass = Song(made), next(t for t in made['tracks'] if t['id'] == 'bass')
    bass['notes'] = []
    for s, (n, walks) in zip(song.sections, ways, strict=True):
        for b in song.bars[s.first - 1 : s.last]:
            for i in range(n):
                at, long = b.start + i * b.length / n, b.length / n
                key = 36 + (song.chord_at(at).bass - 36) % 12 + (0, 7, 5, 3)[i % 4] * walks
                note = {'id': f'bass_{len(bass["notes"]):04d}', 'on': at, 'duration': long, 'pitch': key}
                bass['notes'].append(note)
    return parts.meant(Song(made))


def version(name, setting=3, seed=1, wishes=None, **options):
    """(song, plan, arrangement, report) of a song made with a design, once."""
    key = name, setting, seed, json.dumps([wishes, options], sort_keys=True)
    if key not in MADE:
        song = song_of(name)
        ticked = {k: v for k, v in options.items() if k in design.ANSWERS}
        level = profile.resolve(song, setting, {k: v for k, v in options.items() if k not in ticked})
        MADE[key] = (song, *design.make_plan(song, level, seed, ticked, wishes)[:3])
    return MADE[key]


def notes(arr, row=None):
    """What is struck: [(onset, hand, key)]."""
    return sorted((round(e['on'], 3), e['hand'], e['pitch']) for e in arr['events'] if row in (None, e['row']))


def returned(arr):
    """Where the idea came back, as [(its row, its notes, the tune's note before it in the row, else its next)]."""
    out = []
    for f in arr['fills']:
        if f['played'] == 'idea':
            mine = sorted(
                (e for e in arr['events'] if e['row'] == f['row'] and e['kind'] == 'run'), key=lambda e: e['on']
            )
            tune = [e for e in arr['events'] if e['voice'] == 'tune' and e['kind'] == 'tune']
            before = [e for e in tune if e['row'] == f['row'] and e['on'] < mine[0]['on'] + 0.01]
            after = [e for e in tune if e['on'] > mine[0]['on']] or tune
            near = max(before or after, key=lambda e: (e['on'] if before else -e['on'], e['pitch']))
            out.append((f['row'], mine, near))
    return out


class Answers(unittest.TestCase):
    NAMES = ('ink', 'greensleeves', 'band', '4/4 x3', '3/4 x3', '7/8 = 2+2+3', 'band 3/4 x2')

    def answers(self, name, seed=1, **ticked):
        song = song_of(name)
        return design.answers(song, rules.phrases(song), ticked, seed)[0]

    def test_a_song_answers_each_question_and_says_why(self):
        for name in self.NAMES:
            got = self.answers(name)
            self.assertEqual(design.problems(got), [], name)
            for k in design.ANSWERS:
                self.assertIn(got[k]['kind'], design.ANSWERS[k], (name, k))
                self.assertEqual(got[k]['by'], 'song', (name, k))
                self.assertGreater(len(got[k]['why']), 10, (name, k))

    def test_an_idea_is_the_songs_own(self):
        """Its notes are the tune's, where it says; a rhythm is a unit of the tune."""
        for name in self.NAMES:
            song = song_of(name)
            for kind, own in idea.of_song(song, rules.phrases(song)).items():
                self.assertEqual(idea.problems({**own, 'by': 'song'}), [], (name, kind))
                bar, beat = own['from']
                at = song.bars[bar - 1].start + beat - 1
                tune = {round(n.on - at, 3): n.pitch for n in song.tune}
                if kind == 'rhythm':
                    self.assertTrue(all(round(x - 1, 3) in tune for x in own['at']), (name, own))
                    self.assertGreaterEqual(len(own['at']), 3, name)
                else:
                    self.assertEqual(
                        [tune.get(round(t, 3)) for t, _, _ in own['notes']],
                        [pitch(k) for _, _, k in own['notes']],
                        name,
                    )
                    self.assertTrue(3 <= len(own['notes']) <= 6, (name, own))

    def test_a_tick_takes_the_place_of_one_answer(self):
        own = self.answers('band')
        for k, names in design.ANSWERS.items():
            for v in names:
                got = self.answers('band', **{k: v})
                self.assertEqual((got[k]['kind'], got[k]['by']), (v, 'you'))
                others = [x for x in design.ANSWERS if x != k and (k, x) != ('shape', 'arrival')]
                self.assertEqual([got[x] for x in others], [own[x] for x in others], (k, v))

    def test_only_a_strong_phrase_is_called_the_strongest(self):
        ps = rules.phrases(song_of('ink'))
        rises = [(i + 1) / len(ps) for i in range(len(ps))]
        self.assertIn('the strongest arrival', design.arrivals(ps, rises)['push'])
        self.assertIn('the last phrase', design.arrivals(ps, rises[::-1])['push'])

    def test_the_left_hand_goes_by_what_the_bass_does(self):
        """One that drives goes on in chords, one that walks is played itself, over a sparse one the chords open; and
        where the sections differ in it, every section has its own, in its quiet places too."""
        for ways, kind, figures in (
            (((8, False), (8, False)), 'grow', ('grouped', 'grouped')),
            (((4, True), (4, True)), 'bass', ('own_bass', 'own_bass')),
            (((1, False), (2, False)), 'grow', ('grow', 'grow')),
            (((0, False), (0, False)), 'grow', ('grow', 'grow')),
            (((8, False), (1, False)), 'sections', ('grouped', 'grow')),
            (((1, False), (4, False)), 'sections', ('grow', 'grouped')),
        ):
            song = with_bass(*ways)
            for quiet in ('verse', 'chorus'):
                told = [{'where': f'section:{quiet}', 'energy': 0.2}]
                plan, _, report, _ = design.make_plan(song, profile.resolve(song, 4, {}), wishes=told)
                self.assertTrue(report['ok'], ways)
                self.assertEqual((plan['design']['left']['kind'], plan['design']['left']['by']), (kind, 'song'), ways)
                for r in (r for r in plan['rows'] if 'insert' not in r):
                    second = r['from'] >= song.sections[1].first
                    self.assertEqual(r['left']['fig'], figures[second], (ways, quiet, r['from']))

    def test_sections_all_alike_still_have_two_left_hands(self):
        """Ticked in a song whose bass is the same everywhere: the strongest section has the other figure. Without names
        for its sections a tune is told apart by its themes."""
        one = Song(project(helpers.lead_sheet('4/4').replace('section: chorus', 'section: verse')))
        for song in (song_of('4/4 x3'), song_of('ink'), with_bass((8, False), (8, False)), parts.meant(one)):
            ps = rules.phrases(song)
            hands, kinds, apart = design.by_section(song, ps)
            self.assertEqual((len(set(hands)), apart), (2, False), song.title)
            self.assertGreater(kinds, 1)
            top = max((i for i, p in enumerate(ps) if p.theme is not None), key=lambda i: ps[i].energy)
            self.assertNotEqual(hands[top], 'grouped' if design.carried(song, ps)[0] == 'grouped' else 'grow')

    def test_a_seed_goes_through_the_sets_a_song_can_give(self):
        def kinds(got):
            return tuple(got[k]['kind'] for k in design.ANSWERS)

        song = song_of('band')
        ps = rules.phrases(song)
        n = math.prod(
            map(len, (idea.of_song(song, ps), design.lefts(song, ps), design.shapes(ps), design.ANSWERS['arrival']))
        )
        self.assertEqual(n, 108)
        self.assertEqual(len({kinds(self.answers('band', seed)) for seed in range(1, n + 1)}), n)
        self.assertEqual(kinds(self.answers('band', n + 1)), kinds(self.answers('band')))
        for seed in range(1, 9):  # what is ticked stays, whatever the seed
            got = self.answers('band', seed, left='bass', shape='thin')
            self.assertEqual((got['left']['kind'], got['shape']['kind']), ('bass', 'thin'))


class Commands(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def refused(self, *words, says=()):
        code, _, err = run('auto', *words, cwd=self.folder)
        self.assertEqual(code, 2, (words, err[-900:]))
        for x in says:
            self.assertIn(x, err, words)

    def test_what_a_song_cannot_give_is_refused_with_what_it_can(self):
        (self.folder / 'bare.txt').write_text(BARE, encoding='utf-8')
        for option, says in (
            ('--idea=returning', 'first'),
            ('--idea=rhythm', 'first'),
            ('--left=bass', 'grow'),
            ('--left=sections', 'grow'),
            ('--shape=two', 'it can have full, rise, thin'),
            ('--arrival=stop', 'nothing comes before'),
        ):
            self.refused('bare.txt', 3, 'out', '--form=own', option, says=(option, says))
        self.assertEqual([p.name for p in self.folder.iterdir()], ['bare.txt'])

    def test_an_answer_is_ticked_once_and_by_its_name(self):
        for options, says in (
            (['--idea=mine'], 'returning, first or rhythm'),
            (['--left=stride'], 'grow, sections or bass'),
            (['--shape=up'], 'rise, full, two or thin'),
            (['--arrival=loud'], 'stop, push or hush'),
            (['--design=maybe'], 'on or off'),
            (['--left=grow', '--left=bass'], '--left'),
            (['--design=off', '--shape=rise'], '--design=off'),
            (['--idee=first'], 'did you mean --idea?'),
        ):
            self.refused(GREENSLEEVES, 3, 'out', *options, says=(says,))
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_the_report_says_the_four_answers(self):
        code, out, err = run('auto', GREENSLEEVES, 3, 'out', '--shape=thin', cwd=self.folder)
        self.assertEqual(code, 0, err[-900:])
        for x in (
            'design, the idea: ',
            'design, the left hand: ',
            'design, the strength: thin (as asked)',
            'design, the arrival: ',
        ):
            self.assertIn(x, out)
        self.assertNotIn('no other part plays', out)
        report = json.loads((self.folder / 'out/report.json').read_text(encoding='utf-8'))
        self.assertLessEqual({'idea', 'left', 'shape', 'arrival'}, set(report['design']))
        code, again, _ = run('check', 'out', cwd=self.folder)
        self.assertEqual(code, 0)
        self.assertIn('design, the strength: thin (as asked)', again)

    def test_the_way_out_of_a_fault_is_one_that_helps(self):
        """The next seed asks for other answers, which meet the same chord with the same hands; hands a little quicker may
        have the time. The quickest there are have no such way."""
        for setting, way in ((1, '(--difficulty=1.5)'), (5, '(--seed=2, 3, ...)')):
            report = json.loads(json.dumps(version('ink', setting)[3], default=str))
            report['hard']['H7 tensions'] = {'ok': False, 'what': '1 of 2 chords', 'places': [[2, 1.0]]}
            report['repairs'] = [
                'H7 tensions: a held chord in the left hand in row 1',
                'no repair left for H7 tensions',
            ]
            self.assertIn(f'{way} may pass', check.show(report))

    def test_a_way_into_the_arrival_that_is_not_laid_is_told_with_its_reason(self):
        for name, setting, laid in (('band', 1, False), ('band', 5, True), ('ink', 3, True)):
            _, plan, arr, _ = version(name, setting)
            row = plan['design']['arrival']['row'] - 1
            join = next(t for t in arr['techniques'] if t['kind'] == 'join' and t['row'] == row - 1)
            self.assertEqual(join['asked'] == join['played'], laid, (name, setting))
            line = next(x for x in design.lines(design.said(arr)) if x.startswith('design, the arrival: '))
            why = '' if laid else f'; not laid: {cards.REGISTRY["reasons"][join["why"]]}'
            self.assertEqual(line.partition(')')[2], why, line)

    def test_the_report_tells_the_songs_own_bars_from_added_ones(self):
        """An opening before a tune on its own is new; over an introduction the song has it is not."""
        for name, own, new in (('band', ['opening'], []), ('ink', [], ['opening', 'passage', 'ending'])):
            _, _, arr, _ = version(name, 5)
            said = {x.partition(': ')[0]: x for x in design.lines(design.said(arr))}
            for title, want in (
                ("design, the song's bars with no tune", own),
                ("design, bars that are not the song's", new),
            ):
                self.assertEqual([x for x in ('opening', 'passage', 'ending') if x in said.get(title, '')], want, name)
                self.assertEqual(title in said, bool(want), name)

    def test_without_a_design_a_version_is_planned_as_before(self):
        code, out, err = run('auto', GREENSLEEVES, 3, 'out', '--design=off', cwd=self.folder)
        self.assertEqual(code, 0, err[-900:])
        self.assertNotIn('design, ', out)
        plan = json.loads((self.folder / 'out/plan.json').read_text(encoding='utf-8'))
        self.assertNotIn('design', plan)
        own = {r['left']['fig'] for r in plan['rows'] if isinstance(r.get('left'), dict)}
        self.assertFalse(own & set(growing.FIGURES), own)


class Rows(unittest.TestCase):
    def test_no_hard_check_finds_a_fault(self):
        every = [(m, s) for m, s in zip(helpers.SHEETS, (2, 4, 3, 5, 1))]
        every += [('greensleeves', s) for s in (1, 2, 3, 4, 5)]
        every += [('ink', 1), ('ink', 5), ('band 4/4 x2', 3), ('band 6/8 x2', 5), ('band', 1), ('band', 4)]
        for name, setting in every:
            _, _, arr, report = version(name, setting)
            faults = {k: v['places'][:3] for k, v in report['hard'].items() if not v['ok']}
            self.assertEqual(faults, {}, (name, setting))

    def test_a_tone_right_under_the_tune_sounds_over_it(self):
        """There is no place for it below, and a chord with tensions sounds every tone it names."""
        for setting in (3, 5):
            _, _, arr, report = version('under', setting)
            self.assertTrue(report['ok'], (setting, report['hard']['H7 tensions']))
            self.assertIn('left', [r['tune']['set'] for r in arr['rows']], setting)
            tune = {round(e['on'], 2): e['pitch'] for e in arr['events'] if e['kind'] == 'tune'}
            held = [c for c in arr['chords'] if c.get('tensions') and tune.get(round(c['start'], 2), 1) % 12 == 0]
            self.assertTrue(held, setting)
            for c in held:
                under = tune[round(c['start'], 2)] - 1
                there = {e['pitch'] for e in arr['events'] if c['start'] - 0.01 <= e['on'] < c['end'] - 0.01}
                self.assertTrue([q for q in there if q % 12 == 11 and q != under], (setting, c['start']))

    def test_a_chord_too_short_to_strike_is_passed_over(self):
        for setting in (1, 2, 3, 4, 5):
            self.assertTrue(version('short', setting)[3]['ok'], setting)

    def test_a_plan_with_a_design_is_built_as_it_was_made(self):
        for name, setting in (('greensleeves', 4), ('band', 4), ('7/8 = 2+2+3', 3)):
            song, plan, arr, _ = version(name, setting)
            self.assertEqual(problems(plan, song), [])
            again, _ = make.arranged(song, json.loads(json.dumps(plan)))
            self.assertEqual(notes(again), notes(arr), name)

    def test_a_row_says_all_it_needs(self):
        """Its key, the steps it may take, how full its left hand is and how its bars divide; and every step is one that the
        song's tune or a chord sounds in that key."""
        for name in ('ink', 'greensleeves', 'band'):
            song, plan, _, _ = version(name, 4)
            for r in (r for r in plan['rows'] if 'insert' not in r):
                steps = {pitch(x + '4') % 12 for x in r['scale'].split()}
                a, b = song.bars[r['from'] - 1].start, song.bars[r['to'] - 1].end
                heard = {n.pitch % 12 for n in song.tune if a <= n.on < b}
                heard |= {p for c in song.chords if c.start < b - 0.01 and c.end > a + 0.01 for p in c.all}
                self.assertLessEqual(heard, steps, (name, r['from']))
                if r['left']['fig'] in growing.FIGURES:
                    self.assertTrue(0 <= r['left']['full'] <= 1)
                    self.assertEqual(sum(r['left']['groups']) % 1, 0)
            known = {n.pitch % 12 for n in song.tune} | {p for c in song.chords for p in c.all}
            for r in plan['rows']:
                self.assertLessEqual({pitch(x + '4') % 12 for x in r['scale'].split()}, known, name)

    def test_a_row_plays_the_same_whatever_changes_beside_it(self):
        """Another seed in the plan, and another figure in every other row but the neighbours."""
        for name in ('ink', 'band'):
            song, plan, arr, _ = version(name, 4)
            k = len(plan['rows']) // 2
            other = json.loads(json.dumps(plan))
            other['seed'] = 77
            for i, r in enumerate(other['rows']):
                if abs(i - k) > 1:
                    r['left'], r['tune'] = (
                        {'fig': 'hold'},
                        {**r['tune'], 'set': 'none' if r['tune']['set'] == 'none' else 'single'},
                    )
            again, _ = make.arranged(song, other)
            self.assertNotEqual(notes(again), notes(arr))
            self.assertEqual(notes(again, k), notes(arr, k), name)

    def test_a_wish_is_kept_beside_the_design(self):
        told = [{'where': 'section:refrain', 'left': 'leap'}, {'where': 'section:refrain', 'energy': 0.9}]
        song, plan, arr, report = version('greensleeves', 4, wishes=told)
        self.assertIn('design', plan)
        asked = report['asked']['wishes']
        rows = asked[0]['rows']
        self.assertTrue(rows)
        rows = [int(x.split()[0]) for x in rows]
        self.assertEqual({plan['rows'][n - 1]['left']['fig'] for n in rows}, {'leap'})
        self.assertEqual({plan['rows'][n - 1]['energy'] for n in rows}, {0.9})
        others = [r for n, r in enumerate(plan['rows'], 1) if n not in rows and not r.get('piece')]
        self.assertTrue(others and all(r['left']['fig'] in (*growing.FIGURES, 'hold') for r in others))

    def test_a_wish_for_the_high_point_finds_it(self):
        """Everything as strong as everything, and quiet verses: the arrival moves, and what was wished for it goes with it."""
        told = [
            {'where': 'peak', 'tune': 'chords'},
            {'where': 'all', 'energy': 0.8},
            {'where': 'section:verse', 'quiet': True},
        ]
        plan = version('greensleeves', 3, wishes=told)[1]
        peak = [r for r in plan['rows'] if r['does'] == 'peak']
        self.assertEqual([r['tune']['set'] for r in peak], ['chords'])
        self.assertEqual(plan['rows'][plan['design']['arrival']['row'] - 1], peak[0])

    def test_two_wishes_for_a_row_are_kept_each_for_itself(self):
        """A pickup of one note: no octaves there, and the drone wished with them all the same."""
        told = [{'where': 'section:pickup', 'tune': 'octaves', 'left': 'drone'}]
        _, plan, _, report = version('greensleeves', 3, wishes=told)
        first = plan['rows'][0]
        self.assertEqual((first['tune']['set'], first['left']['fig']), ('single', 'drone'))
        said = ' ; '.join(report['asked']['wishes'][0]['taken'])
        self.assertIn('hardly any tune in the row', said)

    def test_what_is_wrong_with_a_design_is_said(self):
        song, plan, _, _ = version('greensleeves', 3)
        for change, says in (
            ({'schema': 'mine'}, 'schema'),
            ({'left': {'kind': 'boogie'}}, 'design.left'),
            ({'idea': {'kind': 'returning', 'notes': [[0, 1, 'H5'], [1, 1, 'C5']]}}, 'design.idea'),
            ({'idea': {'kind': 'rhythm', 'at': [3, 1]}}, 'design.idea'),
            ({'colour': 'red'}, "'colour'"),
        ):
            other = copy.deepcopy(plan)
            other['design'].update(change)
            self.assertTrue(any(says in p for p in problems(other, song)), (change, problems(other, song)))
        other = copy.deepcopy(plan)
        other['rows'][0]['scale'] = 'C D H'
        self.assertTrue(any('scale' in p for p in problems(other, song)))


class Returns(unittest.TestCase):
    """The song's idea where its tune waits."""

    NAMES = ('ink', 'greensleeves', 'band', '4/4 x3', '3/4 x3', '7/8 = 2+2+3', 'band 3/4 x2')

    def test_it_comes_seldom_and_near_the_tune(self):
        """Once in sixteen bars or twice in a short song, never in two rows running, within an octave of the tune beside it,
        softer than the tune there, in the row's own steps and on the sixteenths of its bars."""
        heard = 0
        for name in self.NAMES:
            for setting in (2, 3, 5):
                _, plan, arr, _ = version(name, setting)
                back = returned(arr)
                heard += len(back)
                rows = [k for k, _, _ in back]
                self.assertLessEqual(len(rows), max(2, round(len(arr['bars']) / 16)), (name, setting))
                self.assertFalse([k for k in rows if k + 1 in rows], (name, setting))
                for k, mine, before in back:
                    where = name, setting, k + 1
                    self.assertGreaterEqual(len({e['on'] for e in mine}), 2, where)
                    self.assertLessEqual(abs(mine[0]['pitch'] - before['pitch']), 12, where)
                    self.assertLessEqual(max(e['vel'] for e in mine), before['vel'], where)
                    steps = {pitch(x + '4') % 12 for x in plan['rows'][k]['scale'].split()}
                    self.assertLessEqual({e['pitch'] % 12 for e in mine}, steps, where)
                    for e in mine:
                        bar = next(b for b in arr['bars'] if b['start'] + b['length'] > e['on'] + 0.001)
                        self.assertAlmostEqual((e['on'] - bar['start']) * 4 % 1, 0, 2, where)
        self.assertGreater(heard, 20)

    def test_no_two_are_alike(self):
        for name in self.NAMES:
            _, _, arr, _ = version(name, 5)
            first = [tuple(e['pitch'] % 12 for e in mine[:3]) for _, mine, _ in returned(arr)]
            self.assertEqual(len(first), len(set(first)), (name, first))

    def test_a_plan_says_how_each_goes(self):
        """Its place and its way, so that a plan built again needs to look for neither."""
        for name in ('ink', 'greensleeves', 'band'):
            _, plan, arr, _ = version(name, 5)
            asked = [k for k, r in enumerate(plan['rows']) if r['fill']['kinds'] == ['idea']]
            self.assertEqual(sorted(k for k, _, _ in returned(arr)), asked, name)
            for k in asked:
                fill = plan['rows'][k]['fill']
                self.assertEqual(len(fill['at']), len(fill['how']), (name, k + 1))

    def test_an_idea_can_be_a_rows_own(self):
        song, plan, arr, _ = version('ink', 5)
        k = returned(arr)[0][0]
        other = json.loads(json.dumps(plan))
        other['rows'][k]['idea'] = {'kind': 'rhythm', 'at': [1, 1.5, 2.5], 'meter': '4/4'}
        del other['rows'][k]['fill']['how']
        self.assertEqual(problems(other, song), [])
        again, report = make.arranged(song, other)
        self.assertTrue(report['ok'])
        self.assertNotEqual(notes(again, k), notes(arr, k))
        for r in (k - 2, k + 2):
            self.assertEqual(notes(again, r), notes(arr, r), r + 1)

    def test_an_idea_of_two_notes_can_run(self):
        """The fewest an idea has: a run made of it goes from the one to the other, over and over."""
        song, plan, _, _ = version('ink', 3)
        other = copy.deepcopy(plan)
        k = next(k for k, r in enumerate(plan['rows']) if any(h['as'] == 'run' for h in r['fill'].get('how') or []))
        other['rows'][k]['idea'] = {'kind': 'first', 'notes': [[0, 1.5, 'B4'], [1.5, 1.5, 'F#5']]}
        del other['rows'][k]['fill']['how']
        self.assertEqual(problems(other, song), [])
        again, report = make.arranged(song, other)
        self.assertTrue(report['ok'])
        self.assertIn(k, [row for row, _, _ in returned(again)])


class PartsAnswer(unittest.TestCase):
    """A part of the band in the idea's place, where it has a line of its own while the tune waits."""

    @classmethod
    def setUpClass(cls):
        SONGS['answering'] = parts.meant(Song(helpers.answering_project(times=3)))

    def test_its_own_notes_all_in_one_octave(self):
        song, plan, arr, report = version('answering', 5)
        self.assertTrue(report['ok'])
        there = {n.id: n for n in song.notes['viola']}
        mine = [(k, r) for k, r in enumerate(plan['rows']) if r['fill']['kinds'] == ['answer']]
        self.assertTrue(mine)
        for k, r in mine:
            self.assertEqual(r['fill']['part'], 'viola')
            got = [e for e in arr['events'] if e['row'] == k and e.get('src') == 'viola']
            self.assertGreaterEqual(len(got), 3)
            self.assertEqual(len({e['pitch'] - there[e['match'][0][0]].pitch for e in got}), 1, k + 1)
        places = [k for k, r in enumerate(plan['rows']) if r['fill']['kinds'][0] in idea.KEPT]
        said = [plan['rows'][k]['fill']['kinds'][0] for k in places]
        self.assertEqual(said[-1], 'idea')  # the last time is the idea's
        self.assertNotIn(('answer', 'answer'), list(zip(said, said[1:])))
        self.assertIn('a line of its own where the tune rests', '\n'.join(design.lines(design.said(arr))))

    def test_not_of_a_family_left_out_nor_of_a_plain_version(self):
        for setting, options in (
            (5, {'parts': 'none'}),
            (5, {'parts': 'double,bass'}),
            (5, {'floridness': 2}),
            (2, {}),
        ):
            plan = version('answering', setting, **options)[1]
            self.assertNotIn(['answer'], [r['fill']['kinds'] for r in plan['rows']], options)

    def test_one_that_is_not_there_gives_way_to_the_idea(self):
        song, plan, _, _ = version('answering', 5)
        k, r = next((k, r) for k, r in enumerate(plan['rows']) if r['fill']['kinds'] == ['answer'])
        other = copy.deepcopy(plan)
        other['rows'][k]['fill']['part'] = 'guitar'  # it plays chords there
        arr, _ = make.arranged(song, parts.record(song, other, written=range(len(other['rows']))))
        got = next(t for t in arr['techniques'] if (t['row'], t['kind']) == (k, 'fill'))
        self.assertEqual((got['asked'], got['played'], got['why']), ('answer', 'idea', 'line'))
        for part, says in (('flute', 'viola'), (None, 'viola'), ('drums', 'viola')):
            other['rows'][k]['fill']['part'] = part
            self.assertIn(says, ' '.join(problems(other, song)), part)
        other['rows'][k]['fill'] = {**r['fill'], 'kinds': ['idea']}
        self.assertIn('fill.part goes with the fill "answer"', ' '.join(problems(other, song)))

    def test_planned_again_it_is_the_same_and_a_locked_one_is_kept(self):
        _, plan, arr, _ = version('answering', 5)
        self.assertEqual(notes(planned_again('answering', 5, plan)[1]), notes(arr))
        k = next(k for k, r in enumerate(plan['rows']) if r['fill']['kinds'] == ['answer'])
        other, changed, report = planned_again('answering', 5, locked(plan, k + 1), seed=3, idea='rhythm')
        self.assertTrue(report['ok'])
        kept = next(n for n, r in enumerate(other['rows']) if r.get('lock'))
        self.assertEqual(notes(changed, kept), notes(arr, k))
        self.assertEqual(other['design']['idea']['kind'], 'rhythm')
        self.assertEqual(other['rows'][kept]['idea']['kind'], plan['design']['idea']['kind'])


class NewBars(unittest.TestCase):
    """The bars a song does not have, and the way into its arrival."""

    def added(self, name, **options):
        plan = version(name, 5, **options)[1]
        return [r['piece'] for r in plan['rows'] if 'insert' in r]

    def test_they_come_with_the_freedom(self):
        """To a tune on its own an ending, an opening and passages; to a song with a band an ending at most, and that only
        where it stops at its strongest; and none in its own form."""
        for freedom, want in ((1, set()), (2, set()), (3, {'ending'}), (4, {'ending', 'opening'})):
            got = {x.removeprefix('idea_') for x in self.added('ink', freedom=freedom)}
            self.assertEqual(got, want, freedom)
        self.assertEqual(set(self.added('ink')), {'idea_opening', 'idea_passage', 'idea_ending'})
        self.assertLessEqual(set(self.added('band 4/4 x2')), {'idea_ending'})
        self.assertEqual(self.added('ink', form='own'), [])

    def test_they_stand_on_the_songs_chords(self):
        for name in ('ink', 'greensleeves', '4/4 x3'):
            song, plan, arr, _ = version(name, 5)
            known = {n.pitch % 12 for n in song.tune} | {p for c in song.chords for p in c.all}
            for k, r in enumerate(plan['rows']):
                if 'insert' in r:
                    mine = [e for e in arr['events'] if e['row'] == k]
                    self.assertTrue(mine, (name, k + 1))
                    self.assertLessEqual({e['pitch'] % 12 for e in mine}, known, (name, k + 1))
                    self.assertFalse([e for e in mine if e['kind'] == 'tune'], (name, k + 1))

    def test_no_tone_comes_before_a_chord_shorter_than_an_eighth(self):
        """Where such a chord lies under a phrase put before the song or into it, its tones are struck with it."""
        for bar in (5, 6, 7):
            made = project(helpers.lead_sheet('4/4'))
            made['harmony'].append({'bar': bar, 'beat': 0.25, 'symbol': 'Bdim'})
            made['harmony'].sort(key=lambda h: (h['bar'], h.get('beat', 0)))
            song = Song(made)
            _, arr, report = design.make_plan(song, profile.resolve(song, 5, {}), 1, {}, [])[:3]
            self.assertTrue(report['ok'], bar)
            self.assertGreaterEqual(min(e['on'] for e in arr['events']), 0, bar)
            for e in (e for e in arr['events'] if e['voice'] == 'left'):
                over = next(c for c in reversed(arr['chords']) if c['start'] < e['on'] + 0.001)
                self.assertIn(e['pitch'] % 12, over['pcs'], (bar, e['on']))

    def test_in_a_meter_nothing_was_tried_in_a_version_stays_plain(self):
        """The tune alone over held chords there, and no bars of its own; what is in another meter goes on as ever."""
        for meter, long, last, there in (('', 4.5, 6.5, 'hold'), ('meter: 4/4\n', 2, 4, 'grow')):
            song = parts.meant(Song(project(THIRTEEN.format(meter=meter, long=long, last=last))))
            for setting in (1, 3, 5):
                plan, arr, report, _ = design.make_plan(song, profile.resolve(song, setting, {}))
                self.assertTrue(report['ok'], (meter, setting))
                figures = {}
                for r in plan['rows']:
                    if 'insert' not in r:
                        figures.setdefault(song.bars[r['from'] - 1].num, set()).add(r['left']['fig'])
                self.assertEqual(figures.pop(13), {'hold'}, (meter, setting))
                self.assertLessEqual(set().union(*figures.values()), {there}, (meter, setting))
                self.assertFalse([b for b in arr['bars'] if b['src'] is None and b['num'] == 13], (meter, setting))

    def test_a_song_that_stops_at_its_strongest_lets_go(self):
        """Its last phrase in two: the second part softer, and the same phrase still."""
        song, plan, _, _ = version('ink', 5)
        a, b, end = plan['rows'][-3:]
        self.assertEqual(end['piece'], 'idea_ending')
        self.assertEqual((a['of'], b['of'], a['to'] + 1), ([a['from'], b['to']], [a['from'], b['to']], b['from']))
        self.assertLess(b['energy'], a['energy'])
        self.assertEqual(b['join']['kind'], 'hush')
        self.assertEqual(
            (a['occurrence']['span'], a['occurrence']['pass']), (b['occurrence']['span'], b['occurrence']['pass'])
        )

    def test_the_way_into_the_arrival_is_the_one_chosen(self):
        for name in ('ink', 'band', '3/4 x3', '7/8 = 2+2+3'):
            for kind in ('stop', 'push', 'hush'):
                try:
                    _, plan, arr, _ = version(name, 5, arrival=kind)
                except ValueError:  # one the song cannot give
                    continue
                k = plan['design']['arrival']['row'] - 1
                self.assertEqual(plan['rows'][k]['does'], 'peak', (name, kind))
                self.assertEqual(plan['rows'][k - 1]['join']['kind'], kind, (name, kind))
                played = next(t for t in arr['techniques'] if (t['row'], t['kind']) == (k - 1, 'join'))
                self.assertTrue(played['played'] == kind or played.get('why'), (name, kind, played))


def planned_again(name, setting, base, seed=None, **options):
    """(plan, arrangement, report) of a song planned from an earlier plan of it, as `auto --plan` does."""
    song = song_of(name)
    ticked = {k: v for k, v in options.items() if k in design.ANSWERS}
    level = profile.resolve(song, setting, {k: v for k, v in options.items() if k not in ticked})
    base = rules.completed(song, design.replaced(song, copy.deepcopy(base)))
    return design.make_plan(song, level, seed, ticked, None, base)[:3]


def locked(plan, *rows):
    """A plan with some of its rows (from 1) locked."""
    out = copy.deepcopy(plan)
    for n in rows:
        out['rows'][n - 1]['lock'] = True
    return out


class EarlierPlans(unittest.TestCase):
    """A version planned again from its plan: what nobody asks stays, and a locked row stays whole."""

    @staticmethod
    def kinds(plan):
        return {k: (x['kind'], x['by']) for k, x in plan['design'].items() if k in design.ANSWERS}

    @staticmethod
    def struck(arr, row):
        """What a row (from 0) strikes, from its own beginning."""
        start = arr['rows'][row]['start']
        return {(round(t - start, 2), hand, key) for t, hand, key in notes(arr, row)}

    def test_with_nothing_asked_it_is_the_same_version(self):
        for name, setting in (('ink', 5), ('band', 3), ('7/8 = 2+2+3', 4)):
            _, plan, arr, _ = version(name, setting)
            again, made, _ = planned_again(name, setting, plan)
            self.assertEqual(notes(made), notes(arr), name)
            self.assertEqual(self.kinds(again), self.kinds(plan), name)

    def test_what_is_ticked_now_takes_the_place_of_one_answer(self):
        _, plan, _, _ = version('ink', 4, left='sections')
        again, _, _ = planned_again('ink', 4, plan, shape='thin')
        want = {**self.kinds(plan), 'shape': ('thin', 'you')}
        self.assertEqual(
            {k: v for k, v in self.kinds(again).items() if k != 'arrival'},
            {k: v for k, v in want.items() if k != 'arrival'},
        )
        self.assertEqual(again['design']['idea'], plan['design']['idea'])
        self.assertLess(again['rows'][-2]['energy'], plan['rows'][-2]['energy'])  # it thins out to the end
        # a seed asks for another set, and what was ticked stays
        again, _, _ = planned_again('ink', 4, plan, seed=2)
        self.assertEqual(self.kinds(again)['left'], ('sections', 'you'))
        self.assertNotEqual(self.kinds(again), self.kinds(plan))

    def test_a_row_made_quiet_stays_quiet_until_a_shape_is_ticked(self):
        _, plan, _, _ = version('ink', 4)
        mine = copy.deepcopy(plan)
        k = next(k for k, r in enumerate(plan['rows']) if 'from' in r and r['energy'] > 0.5 and r['does'] != 'peak')
        mine['rows'][k]['energy'] = 0.1
        again, _, _ = planned_again('ink', 4, mine)
        self.assertEqual(again['rows'][k]['energy'], 0.1)
        self.assertEqual([r['energy'] for r in again['rows'][:k]], [r['energy'] for r in plan['rows'][:k]])
        again, _, _ = planned_again('ink', 4, mine, shape='full')
        self.assertGreater(again['rows'][k]['energy'], 0.1)

    def test_a_locked_row_is_kept_whole(self):
        """Each kind of row a design makes, locked while every answer changes: its notes and all it says."""
        _, plan, arr, _ = version('ink', 5)
        other = {'idea': 'rhythm', 'left': 'sections', 'shape': 'full', 'arrival': 'push'}
        self.assertFalse({k: v for k, v in other.items() if plan['design'][k]['kind'] == v})
        rows = plan['rows']
        kinds = {
            'opening': lambda r: r.get('piece') == 'idea_opening',
            'passage': lambda r: r.get('piece') == 'idea_passage',
            'ending': lambda r: r.get('piece') == 'idea_ending',
            'the idea': lambda r: r['fill']['kinds'] == ['idea'],
            'a part of a phrase': lambda r: 'of' in r,
            'the arrival': lambda r: r['does'] == 'peak',
        }
        ks = {what: next(k for k, r in enumerate(rows) if holds(r)) for what, holds in kinds.items()}
        again, made, report = planned_again('ink', 5, locked(plan, *(k + 1 for k in ks.values())), **other)
        self.assertEqual({k: v[0] for k, v in self.kinds(again).items()}, other)
        self.assertTrue(report['ok'])
        now = [n - 1 for n in report['asked']['locked rows']]
        for (what, k), n in zip(sorted(ks.items(), key=lambda x: x[1]), now):
            mine = {x: y for x, y in again['rows'][n].items() if x not in ('lock', 'idea', 'parts', 'occurrence')}
            self.assertEqual(mine, {x: y for x, y in rows[k].items() if x not in ('parts', 'occurrence')}, what)
            was, new = self.struck(arr, k), self.struck(made, n)
            self.assertLessEqual(len(was ^ new), 0.1 * len(was), (what, was ^ new))
            if what in ('opening', 'passage', 'ending', 'the idea'):  # and the idea it was made of
                self.assertEqual(again['rows'][n]['idea']['notes'], plan['design']['idea']['notes'], what)

    def test_only_the_last_part_of_a_phrase_lets_go(self):
        """Also where the song's highest point is earlier, and its last phrase as a whole is its close."""
        made = helpers.band_project('4/4', times=2)
        for t in made['tracks']:
            if t['id'] == 'viola':  # the last time a little thinner than the first
                t['notes'] = [n for n in t['notes'] if n['on'] < 63]
        SONGS['thinner'] = parts.meant(Song(made))
        self.assertEqual(rules.phrases(SONGS['thinner'])[-1].does, 'close')
        mine = copy.deepcopy(version('thinner', 5)[1])
        for r in mine['rows']:
            r['energy'] = {5: 0.5, 9: 1.0, 13: 0.85}.get(r.get('from'), r['energy'])
        a, b = planned_again('thinner', 5, mine)[0]['rows'][-3:-1]
        self.assertEqual((a['of'], a['does'], b['does']), (b['of'], 'close', 'close'))
        self.assertEqual((a['energy'], b['energy']), (0.85, 0.45))
        self.assertEqual((a['join']['kind'], b['join']['kind']), ('none', 'hush'))
        self.assertGreater(a['dyn']['to'], b['dyn']['to'] + 20)

    def test_a_locked_part_says_where_its_phrase_is_cut(self):
        _, plan, _, _ = version('ink', 5)
        a, b = len(plan['rows']) - 2, len(plan['rows']) - 1
        self.assertEqual([plan['rows'][k - 1].get('of') for k in (a, b)], [[15, 19], [15, 19]])
        mine = copy.deepcopy(plan)
        mine['rows'][a - 1]['to'], mine['rows'][b - 1]['from'] = 15, 16  # cut elsewhere by hand
        for k in (a, b):
            mine['rows'][k - 1]['fill'] = {'kinds': ['none']}
        for rows in ((a,), (b,), (a, b)):
            again, _, _ = planned_again('ink', 5, locked(mine, *rows), shape='full')
            parts_of = [(r['from'], r['to']) for r in again['rows'] if 'of' in r]
            self.assertEqual(parts_of, [(15, 15), (16, 19)], rows)
        whole = version('ink', 2)[1]  # without an ending the phrase is one row; locked, it stays one before an ending
        n = max(k for k, r in enumerate(whole['rows'], 1) if 'from' in r)
        self.assertNotIn('of', whole['rows'][n - 1])
        again, _, report = planned_again('ink', 5, locked(whole, n))
        self.assertEqual(again['rows'][-1]['piece'], 'idea_ending')
        self.assertEqual(report['asked']['locked rows'], [len(again['rows']) - 1])

    def test_a_locked_row_without_a_place_is_refused_by_name(self):
        _, plan, _, _ = version('ink', 5)
        for rows, options, says in (
            ((1,), {'freedom': 1}, 'the idea_opening'),
            ((len(plan['rows']) - 1,), {'form': 'own'}, 'pass 2'),
        ):
            with self.assertRaises(ValueError) as told:
                planned_again('ink', 5, locked(plan, *rows), **options)
            self.assertIn(says, str(told.exception))
            self.assertNotIn('--design=off', str(told.exception))
        name, song = 'band 4/4 x2', song_of('band 4/4 x2')
        old = rules.make_plan(song, profile.resolve(song, 5, {}), 1, rounds=1)[0]
        n = next(k for k, r in enumerate(old['rows'], 1) if 'insert' in r)
        with self.assertRaises(ValueError) as told:
            planned_again(name, 5, locked(old, n))
        self.assertIn(old['rows'][n - 1]['piece'], str(told.exception))
        self.assertIn('--design=off', str(told.exception))

    def test_a_locked_row_of_an_old_plan_brings_what_it_plays_from(self):
        """Its key, the motifs it plays with their notes, and the time it was given, which such a plan left out."""
        name, song = 'band 4/4 x2', song_of('band 4/4 x2')
        old = rules.make_plan(song, profile.resolve(song, 3, {}), 1)[0]
        calls = [k for k, r in enumerate(old['rows'], 1) if 'call' in r.get('fill', {}).get('kinds', [])]
        self.assertGreater(len(calls), 1)
        mine = copy.deepcopy(old)
        mine['rows'][calls[0] - 1]['motif'] = {'use': next(iter(old['motifs'])), 'as': 'low'}
        arr = make.arranged(song, parts.record(song, copy.deepcopy(mine), written=range(len(mine['rows']))))[0]
        again, made, report = planned_again(name, 3, locked(mine, *calls))
        now = [n - 1 for n in report['asked']['locked rows']]
        self.assertEqual(len(now), len(calls))
        for k, n in zip(calls, now):
            row = again['rows'][n]
            self.assertIn('key', row)
            self.assertNotIn('scale', row)
            self.assertIn('feel', row['time'])
            self.assertTrue(all(m['notes'] and m['key'] for m in row['motifs'].values()), row['motifs'])
            was, new = self.struck(arr, k - 1), self.struck(made, n)
            self.assertLessEqual(len(was ^ new), 0.2 * len(was), (k, was ^ new))
        # and in a plan of the old way a row of a design keeps its idea
        plan = version(name, 4)[1]
        k = next(k for k, r in enumerate(plan['rows'], 1) if r['fill']['kinds'] == ['idea'])
        base = rules.completed(song, locked(plan, k))
        got = rules.make_plan(song, profile.resolve(song, 3, {}), 1, base=base)[0]
        kept = next(r for r in got['rows'] if r.get('lock'))
        self.assertEqual(kept['idea']['kind'], plan['design']['idea']['kind'])

    def test_a_row_moved_by_hand_is_in_the_key_of_its_new_bars(self):
        song, plan, _, _ = version('ink', 3)
        rows, k = plan['rows'], next(k for k, r in enumerate(plan['rows']) if r.get('from') == 9)
        self.assertNotEqual(rows[k]['key'], rows[k + 1]['key'])
        mine = copy.deepcopy(plan)
        mine['rows'][k + 1] = {**copy.deepcopy(rows[k]), 'from': rows[k + 1]['from'], 'to': rows[k + 1]['to']}
        got = design.replaced(song, mine)['rows'][k + 1]
        self.assertEqual((got['key'], got['scale']), (rows[k + 1]['key'], rows[k + 1]['scale']))
        self.assertEqual(design.replaced(song, plan), plan)

    def test_the_tune_read_from_another_part(self):
        """Built again with the second line as the tune: a locked row keeps its tune, its idea and its key; the others are
        read again. Planned again, the idea is the new tune's, and the locked row keeps its own."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            made = helpers.band_project('4/4', times=2)
            for n in (n for t in made['tracks'] if t['id'] == 'viola' for n in t['notes']):
                n['pitch'] += 12
            made['tracks'][0]['notes'][1]['pitch'] = 78  # a step that only the first line has
            (folder / 'song.json').write_text(json.dumps(made), encoding='utf-8')

            def done(*words):
                code, out, err = run(*words, cwd=folder)
                self.assertEqual(code, 0, (out + err)[-1500:])
                return [
                    json.loads((folder / words[-1] / f).read_text(encoding='utf-8'))
                    for f in ('plan.json', 'arrangement.json')
                ]

            plan, arr = done('auto', 'song.json', 5, 'one')
            song = parts.meant(load(folder / 'song.json', tune='viola'))
            lead = plan['rows'][0]['tune'].get('part')
            k = next(k for k, r in enumerate(plan['rows']) if r['fill']['kinds'] == ['idea'])
            (folder / 'mine.json').write_text(json.dumps(locked(plan, k + 1)), encoding='utf-8')
            for words, own in (
                (('build', 'song.json', 'mine.json', '--tune=viola', 'two'), plan['design']['idea']),
                (('auto', 'song.json', 5, '--plan=mine.json', '--tune=viola', 'three'), None),
            ):
                again, new = done(*words)
                n = next(n for n, r in enumerate(again['rows']) if r.get('lock'))
                was, now = self.struck(arr, k), self.struck(new, n)
                self.assertLessEqual(len(was ^ now), 0.1 * len(was), (words[0], was ^ now))
                self.assertEqual(again['rows'][n]['idea']['notes'], plan['design']['idea']['notes'])
                self.assertNotEqual(
                    {e['tune'].split('/')[0] for e in new['events'] if e['kind'] == 'tune' and e['row'] != n}, {lead}
                )
                if own:
                    self.assertEqual(again['design']['idea'], own)
                else:
                    self.assertNotEqual(again['design']['idea']['notes'], plan['design']['idea']['notes'])
                steps = design.scales(song, rules.phrases(song, True))
                self.assertNotEqual(plan['rows'][k]['scale'], steps[plan['rows'][k]['key']])
                for m, r in enumerate(again['rows']):
                    self.assertEqual(r['scale'], plan['rows'][k]['scale'] if m == n else steps[r['key']], (words, m))

    def test_a_design_with_mistakes_is_refused(self):
        _, plan, _, _ = version('ink', 3)
        with self.assertRaises(ValueError) as told:
            planned_again('ink', 3, {**plan, 'design': {**plan['design'], 'left': {'kind': 'both'}}})
        self.assertIn("the earlier plan's design has mistakes", str(told.exception))


class WhatARowSays(unittest.TestCase):
    """What a row names holds for every note that is added in it, and what it leaves out is filled in by one rule."""

    LEVEL = profile.Level(5, 5, 5, 5, parts=()).settings()

    def made(self, song, rows, setting=None, **more):
        settings = setting and profile.resolve(song, setting, {'parts': 'none'}).settings() or self.LEVEL
        plan = {'title': song.title, 'settings': settings, 'floridness': setting or 5, 'rows': rows, **more}
        self.assertEqual(problems(json.loads(json.dumps(plan)), song), [])
        return make.arranged(song, plan)

    def row(self, first, last, **more):
        plain = {
            'tune': {'set': 'single'},
            'left': {'fig': 'wave'},
            'fill': {'kinds': ['none']},
            'join': {'kind': 'none'},
        }
        return {'from': first, 'to': last, 'energy': 0.8, 'key': 'C', **plain, **more}

    def test_nothing_is_added_beside_the_steps_it_names(self):
        """Every left hand, setting, run, join and piece in a song without an F: with the row's steps named none is
        played, but by the three that go by semitones; without them some are."""
        song, tried, open_ones = Song(project(FIVE)), 0, 0
        for kind, name in cards.CARDS:
            if name.startswith('idea') or name == 'answer' or cards.refused(kind, name, 5, 96, {'4/4'}):
                continue  # (an idea is the song's own notes, an answer another part's, and this song has one part)
            for steps in ('C D E G A B', None):
                scale = {'scale': steps} if steps else {}
                rows = [self.row(1, 4, **scale), self.row(5, 8, **scale)]
                if kind == 'piece' and name != 'tag_ending':
                    rows.insert(1, {'insert': 2, 'piece': name, 'chords': 'Am G@3 | C', 'key': 'C', **scale})
                elif kind == 'piece':
                    rows[1]['piece'] = name
                else:
                    field = {'left': 'fig', 'tune': 'set', 'fill': 'kinds', 'join': 'kind'}[kind]
                    rows[0][kind] = {field: [name] if kind == 'fill' else name}
                arr, _ = self.made(song, rows, motifs={'call': {'from': [1, 1], 'to': [2, 1]}})
                here = [(c['start'], c['end'], Chord(c['symbol'], 0, 1).all) for c in arr['chords']]
                outside = [
                    e['pitch']
                    for e in arr['events']
                    if e['pitch'] % 12 in (1, 3, 5, 6, 8, 10)
                    and not any(a - 0.01 <= e['on'] < b - 0.01 and e['pitch'] % 12 in all_ for a, b, all_ in here)
                ]
                if steps and name not in ('chromatic', 'closing', 'cadenza'):
                    self.assertEqual(outside, [], (kind, name))
                    tried += 1
                open_ones += bool(outside) and not steps
        self.assertGreater(tried, 50)
        self.assertGreater(open_ones, 10)

    def test_a_motif_of_its_own_goes_before_the_plans(self):
        """With its notes and their key it sounds as it did, whatever the plan's motif of that name is now."""
        song = Song(project(FIVE))
        rows = [self.row(1, 4, fill={'kinds': ['call']}), self.row(5, 8, motif={'use': 'call', 'as': 'high'})]
        arr, _ = self.made(song, rows, motifs={'call': {'from': [1, 1], 'to': [2, 1]}})
        tune = [n for n in song.tune if n.on < 4]
        own = {'from': [1, 1], 'to': [2, 1], 'key': 'C', 'notes': [[n.on, n.dur, n.pitch] for n in tune]}
        other = {'call': {'from': [5, 1], 'to': [6, 3]}}
        changed, _ = self.made(song, rows, motifs=other)
        kept, _ = self.made(song, [{**r, 'motifs': {'call': own}} for r in rows], motifs=other)
        self.assertNotEqual(notes(changed), notes(arr))
        self.assertEqual(notes(kept), notes(arr))
        bad = problems({'settings': self.LEVEL, 'floridness': 5, 'rows': [{**rows[0], 'motifs': {'call': {}}}]}, song)
        self.assertTrue(any('motif call' in x for x in bad), bad)

    def test_a_row_of_the_song_names_no_chords(self):
        song = Song(project(FIVE))
        plan = {'settings': self.LEVEL, 'floridness': 5, 'rows': [self.row(1, 8, chords='F G')]}
        self.assertTrue(any("the song's own chords" in x for x in problems(plan, song)))

    def test_an_easy_hand_never_goes_in_threes_against_twos(self):
        """At settings 1 and 2, under each left hand and at three tempi, no pulse is cut in three by one hand and in two by
        the other; at setting 4 some are."""

        def crossed(arr):
            out = 0
            for b in arr['bars']:
                for a in (b['start'] + k for k in range(4)):
                    ways = []
                    for hand in 'RL':
                        at = [
                            e['on'] - a
                            for e in arr['events']
                            if e['hand'] == hand and a + 0.02 < e['on'] < a + 0.98 and not e.get('roll')
                        ]
                        ways.append(
                            [
                                any(abs(x - y) < 0.03 for x in at for y in ys)
                                for ys in ((1 / 3, 2 / 3), (0.25, 0.5, 0.75))
                            ]
                        )
                    out += [True, False] in ways and [False, True] in ways
            return out

        easy, able = 0, 0
        for tempo in (56, 88, 126):
            song = Song(project(THREES.format(tempo=tempo)))
            for kind, name in cards.CARDS:
                for setting in (1, 2, 4):
                    if kind != 'left' or cards.refused(kind, name, setting, tempo, {'4/4'}):
                        continue
                    arr, _ = self.made(song, [self.row(1, 8, left={'fig': name})], setting)
                    if setting == 4:
                        able += crossed(arr)
                    else:
                        self.assertEqual(crossed(arr), 0, (name, setting, tempo))
                        easy += 1
        self.assertGreater(easy, 30)
        self.assertGreater(able, 10)

    def test_written_notes_are_played_as_written_or_named(self):
        """An open fifth and a single key stay what they are, and so do two written notes a ninth apart; a grip too wide
        for a hand is named, by bar, beat and key."""
        song = Song(project(FIVE.replace('Am | C5/1', 'Am9 | C5/1')))
        wide = {'at': [4, 1], 'hand': 'L', 'step': 2, 'notes': 'A1,E3,C4'}
        write = [
            {'at': [1, 1], 'hand': 'L', 'step': 4, 'notes': 'C3,G3'},
            {'at': [2, 1], 'hand': 'L', 'step': 1, 'notes': 'B2'},
            {'at': [2, 1], 'hand': 'R', 'step': 1, 'notes': 'C4', 'over': False},
            {'at': [3, 1], 'hand': 'L', 'step': 4, 'notes': 'E3'},
            wide,
        ]
        arr, report = self.made(song, [self.row(1, 4, left={'fig': 'none'}, write=write), self.row(5, 8)])
        said = [x for x in arr['missing'] if 'written out' in x]
        for w in write:
            at = (w['at'][0] - 1) * 4 + w['at'][1] - 1
            have = {e['pitch'] for e in arr['events'] if abs(e['on'] - at) < 0.01}
            for key in w['notes'].split(','):
                named = any(x.startswith(f'bar {w["at"][0]} beat {w["at"][1]}:') and key in x for x in said)
                self.assertNotEqual(pitch(key) in have, named, (w, key, said))
        self.assertTrue(said and all(x.startswith('bar 4 beat 1: ') for x in said), said)

    def test_a_feel_left_out_is_the_planners(self):
        """Free where a row is quiet, or slow without drums; steady elsewhere; as before in a plan the older planner wrote."""
        for tempo, energy, want in ((96, 0.2, 'free'), (96, 0.8, 'steady'), (70, 0.8, 'free')):
            song = Song(project(FIVE.replace('tempo: 96', f'tempo: {tempo}')))
            rows = [self.row(1, 8, energy=energy)]
            for more, feel in (({}, want), ({'written_by': 'rules'}, 'steady')):
                arr, _ = self.made(song, copy.deepcopy(rows), **more)
                self.assertEqual(arr['rows'][0]['time']['feel'], feel, (tempo, energy, more))
            rows[0]['time'] = {'feel': 'steady'}
            self.assertEqual(self.made(song, rows)[0]['rows'][0]['time']['feel'], 'steady')


class Hands(unittest.TestCase):
    """The three left hands that grow with the music."""

    def played(self, name, fig, full, **left):
        song = song_of(name)
        plan = {
            'floridness': profile.resolve(song, 5, {}),
            'rows': [{'from': 1, 'to': len(song.bars), 'tune': 'single', 'left': {'fig': fig, 'full': full, **left}}],
        }
        arr, report = make.arranged(song, plan)
        self.assertTrue(
            report['ok'], (name, fig, full, {k: v['places'][:3] for k, v in report['hard'].items() if not v['ok']})
        )
        self.assertTrue(all(t['pattern'] for t in arr['techniques'] if t['kind'] == 'left'), (name, fig, full))
        return [e for e in arr['events'] if e['hand'] == 'L']

    def test_a_fuller_row_plays_more(self):
        for name in ('4/4', '3/4', '6/8', '7/8 = 2+2+3', '5/4 = 3+2'):
            for fig in ('grow', 'grouped'):
                count = [len(self.played(name, fig, full)) for full in (0.2, 0.35, 0.6, 0.9, 1.0)]
                self.assertEqual(count, sorted(count), (name, fig))
                self.assertGreater(count[-1], count[0], (name, fig))

    def test_a_hand_that_cannot_keep_a_figure_plays_it_less_full(self):
        """Another figure comes after that, so to ask for more never gives less."""
        song = song_of('band 3/4 x2')
        got = []
        for full in (0.61, 0.8, 1.0):
            row = {'from': 1, 'to': len(song.bars), 'tune': 'single', 'left': {'fig': 'own_bass', 'full': full}}
            arr, report = make.arranged(
                song, {'floridness': profile.resolve(song, 5, {'difficulty': '2'}), 'rows': [row]}
            )
            self.assertTrue(report['ok'], full)
            played = arr['rows'][0]['left']
            got.append((len([1 for _, hand, _ in notes(arr) if hand == 'L']), played['fig'], played['full']))
        self.assertEqual([fig for _, fig, _ in got], ['own_bass'] * 3)
        self.assertLess(got[-1][2], 1.0)
        self.assertEqual(got, sorted(got))

    def test_an_easy_hand_opens_its_chords_in_a_quick_song(self):
        """In quarters, where it has no time for eighths; and it holds no chord instead."""
        song = parts.meant(Song(project(helpers.lead_sheet('4/4', 170, 'Quick', 2))))
        plan, arr, report, _ = design.make_plan(song, profile.resolve(song, 1, {}))
        self.assertTrue(report['ok'])
        self.assertEqual({t['played'] for t in arr['techniques'] if t['kind'] == 'left'}, {'grow'})
        for row in arr['rows']:
            on = sorted({t for t, hand, _ in notes(arr, arr['rows'].index(row)) if hand == 'L'})
            self.assertGreaterEqual(len(on), 2 * (row['last'] - row['first'] + 1), row)
            self.assertGreaterEqual(min(y - x for x, y in zip(on, on[1:])), 1 - 0.01, row)

    def test_a_chord_ahead_of_the_bar_is_not_struck_again_in_it(self):
        """Not by a hand that has no time for the same key twice; the chord still comes in where the song has it."""
        song, ahead = song_of('ahead'), 0
        for setting in (1, 2):
            _, _, arr, report = version('ahead', setting)
            self.assertTrue(report['ok'], (setting, report['hard']['H2 left hand']))
            on = {}
            for e in arr['events']:
                if e['hand'] == 'L':
                    on.setdefault(round(e['on'], 2), []).append(e['pitch'] % 12)
            for c in (c for c in song.chords if c.start % 4):
                if c.bass in on.get(round(c.start, 2), []):
                    ahead += 1
                    self.assertNotIn(c.bass, on.get(round(c.start + 0.5, 2), []), (setting, c.start))
        self.assertGreater(ahead, 3)

    def test_a_bar_divides_as_its_row_says(self):
        """Every group begins with the bass of its chord."""
        for groups in ([3, 3, 2], [2, 3, 3], [4, 4]):
            song = song_of('4/4')
            evs = self.played('4/4', 'grouped', 0.6, groups=groups)
            whole = [
                b
                for b in song.bars[:-1]
                if len([c for c in song.chords if c.start < b.end - 0.01 and c.end > b.start + 0.01]) == 1
            ]
            for b in whole:
                bass = song.chord_at(b.start).bass
                for k in range(len(groups)):
                    at = b.start + sum(groups[:k]) / 2
                    self.assertTrue(
                        any(abs(e['on'] - at) < 0.01 and e['pitch'] % 12 == bass for e in evs), (groups, b.n, k)
                    )

    def test_a_quiet_pulse_is_the_bars_own(self):
        """A stroke a pulse, a bass where a group of them begins and the chord on the others, never two on a quarter."""
        for name in ('4/4', '3/4', '6/8', '7/8 = 2+2+3', '5/4 = 3+2'):
            song = song_of(name)
            on = {}
            for e in self.played(name, 'grouped', 0.3):
                on.setdefault(round(e['on'], 3), []).append(e['pitch'])
            for b in song.bars[:-1]:
                cs = [c for c in song.chords if c.start < b.end - 0.01 and c.end > b.start + 0.01]
                if len(cs) > 1:
                    continue
                self.assertEqual(
                    [t for t in sorted(on) if b.start <= t < b.end], [b.start + t for t, _ in b.pulses], b.n
                )
                for k, (t, _) in enumerate(b.pulses):
                    keys = on[round(b.start + t, 3)]
                    if any(k == g[0] for g in b.groups):
                        self.assertEqual({p % 12 for p in keys}, {cs[0].bass}, (name, b.n, k))
                    else:
                        self.assertGreater(min(keys), min(on[round(b.start, 3)]), (name, b.n, k))

    def test_its_own_bass_is_the_songs(self):
        song = song_of('band 4/4 x2')
        evs = [e for e in self.played('band 4/4 x2', 'own_bass', 0.8) if e['kind'] in ('bass1', 'bass')]
        bass = {(round(n.on, 2), n.pitch % 12) for n in song.bass}
        mine = [(round(e['on'], 2), e['pitch'] % 12) in bass for e in evs]
        self.assertGreater(len(mine), 20)
        self.assertGreaterEqual(sum(mine), 0.9 * len(mine))
        self.assertTrue(any(e.get('card') == 'bass' and e.get('match') for e in evs))


class RightHand(unittest.TestCase):
    """What it plays between the tune's notes, at the hardest setting alone."""

    MOVES = ('ripple', 'shake', 'drive')

    def played(self, name, strong):
        """(strokes a beat, keys a beat) of a version's right hand where the song is as strong all through as told, but for
        the row it arrives at."""
        _, plan, arr, report = version(name, 5, wishes=[{'where': 'all', 'energy': strong}])
        self.assertTrue(report['ok'], (name, strong))
        rows = [k for k, r in enumerate(plan['rows']) if 'insert' not in r and r['does'] != 'peak']
        beats = sum(arr['rows'][k]['end'] - arr['rows'][k]['start'] for k in rows)
        right = [e for e in arr['events'] if e['hand'] == 'R' and e['row'] in rows]
        return len({round(e['on'], 2) for e in right}) / beats, len(right) / beats

    def test_it_is_fuller_and_never_slower_where_the_song_is_stronger(self):
        for name in ('4/4 x2', '3/4 x2', '6/8 x2', 'ahead'):
            got = [self.played(name, strong) for strong in (0.2, 0.4, 0.55, 0.7, 0.85)]
            for (strokes, keys), (more, thicker) in zip(got, got[1:]):
                self.assertGreaterEqual(more, 0.95 * strokes, (name, got))
                self.assertGreaterEqual(thicker, keys, (name, got))
            self.assertGreater(got[-1][1], 3 * got[0][1], (name, got))

    def test_sixteenths_come_where_a_hand_keeps_them_up(self):
        """At a hundred and ten beats a minute, and not at a hundred and seventy-two."""
        self.assertGreater(self.played('4/4 x2', 0.7)[0], 3)
        self.assertLess(self.played('ahead', 0.7)[0], 2.5)

    def test_beside_a_tune_in_threes_it_goes_in_threes_at_any_tempo(self):
        bars = 'C | C5/2/3 D5/1/3 E5/1 G5/1/3 E5/1/3 D5/1/3 C5/1\n' * 8
        for tempo in range(90, 151, 5):
            song = Song(project(f'title: In threes\nmeter: 4/4\ntempo: {tempo}\nsection: verse 8\n{bars}'))
            tune = design.moving(rules.phrases(song)[0], 0.55, False, False, True)
            row = {'from': 1, 'to': 8, 'tune': tune, 'left': {'fig': 'grow', 'full': 0.6}}
            arr, _ = make.arranged(song, {'floridness': profile.resolve(song, 5, {}), 'rows': [row]})
            on = [3 * e['on'] for e in arr['events'] if e['hand'] == 'R' and e['kind'] == 'again']
            self.assertGreater(len(on), 20, tempo)
            self.assertFalse([t for t in on if abs(t - round(t)) > 0.05], tempo)

    def test_it_comes_with_the_floridness_the_strongest_phrases_first(self):
        for name in ('greensleeves', '4/4 x3'):
            count = []
            for florid in (4, 4.25, 4.5, 4.75, 5):
                _, plan, _, report = version(name, 5, floridness=florid)
                self.assertTrue(report['ok'], (name, florid))
                rows = [r for r in plan['rows'] if 'insert' not in r and r['tune']['set'] != 'none']
                count.append(sum(r['tune']['set'] in self.MOVES for r in rows))
            self.assertEqual(count, sorted(count), name)
            self.assertEqual(count[0], 0, name)
            self.assertGreater(count[-1], 0, name)

    def test_it_makes_way_for_the_idea(self):
        met = 0
        for name in Returns.NAMES:
            _, plan, arr, _ = version(name, 5)
            for k, mine, _ in returned(arr):
                if plan['rows'][k]['tune']['set'] in self.MOVES:
                    met += 1
                    on = [e['on'] for e in mine if e['hand'] == 'R']
                    under = [e['on'] for e in arr['events'] if e['hand'] == 'R' and e['kind'] == 'again']
                    self.assertFalse([t for t in under if on[0] - 0.01 < t < on[-1] + 0.01], (name, k + 1))
        self.assertGreater(met, 5)

    def test_a_chord_without_its_bass_loses_the_right_hands_work_first(self):
        """The left hand's figure stays where that was the reason."""
        _, plan, arr, _ = version('ink', 5)
        k = next(k for k, r in enumerate(plan['rows']) if r['tune']['set'] in self.MOVES)
        row = copy.deepcopy(plan['rows'][k])
        todo = design.steps('H7 bass on the chord', row, arr, k, 5, {arr['rows'][k]['first']})
        do = {name: way for name, _, way in todo}
        self.assertLess(list(do).index('plain'), list(do).index('hold'))
        do['plain']()
        self.assertNotIn(row['tune']['set'], self.MOVES)
        self.assertEqual(row['left'], plan['rows'][k]['left'])

    def test_a_plan_that_says_no_more_plays_no_more(self):
        """A broken chord lies under the tune alone unless its row names tones for the tune, and chords are shaken under held
        notes alone unless it names a pace."""
        song = song_of('4/4')

        def right(**tune):
            row = {'from': 1, 'to': len(song.bars), 'tune': tune, 'left': {'fig': 'grow', 'full': 0.6}}
            arr, report = make.arranged(song, {'floridness': profile.resolve(song, 5, {}), 'rows': [row]})
            self.assertTrue(report['ok'], tune)
            return [e['kind'] for e in arr['events'] if e['hand'] == 'R']

        self.assertNotIn('octave', right(set='ripple', rate=7))
        self.assertIn('octave', right(set='ripple', rate=7, inner=0))
        self.assertIn('inner', right(set='ripple', rate=7, inner=1))
        self.assertGreater(len(right(set='shake', inner=2, rate=7)), len(right(set='shake', inner=2)))


if __name__ == '__main__':
    unittest.main()
