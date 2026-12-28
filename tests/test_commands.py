"""The commands, run as a user runs them: what they write, what they refuse, and what they say."""

import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers
from helpers import GREENSLEEVES, INK, OUTPUTS, ROOT, SKILL, run
from piano_paraphrase import cards, check, make, perform, profile, rules
from piano_paraphrase.leadsheet import project
from piano_paraphrase.song import Song


# a pickup, a verse, a row of hardly any tune, one where it rests, a chorus
SPARSE = """meter: 4/4
tempo: 100
section: pickup 1
C | r/3.5 G4/0.5
section: verse 4
C | C5/1 D5/1 E5/1 F5/1
Am | E5/1 D5/1 C5/1 A4/1
F | A4/1 C5/1 F5/1 E5/1
G | D5/2 B4/2
section: bridge 4
Am | A4/0.5 r/3.5
F | r/3.5 A4/0.5
C | G4/0.5 r/3.5
G | r/4
section: break 2
F | r/4
G | r/4
section: chorus 4
C | G5/1 E5/1 C5/1 E5/1
C | G5/1 E5/1 C5/1 E5/1
C | G5/1 E5/1 C5/1 G4/1
C | C5/4
"""


def written(song, plan):
    """A version of a plan, its report, its rows as they were played, and by row the marks its notes carry of what wrote
    them."""
    seen, listed = [], perform.techniques

    def look(en, f):
        seen.append((en.ev, f.rows))
        return listed(en, f)

    with unittest.mock.patch.object(perform, 'techniques', look):
        arr, report = make.arranged(song, copy.deepcopy(plan))
    notes, rows = seen[-1]
    return arr, report, rows, {r.n: {e.get('tech') or '' for e in notes if e['row'] == r.n} for r in rows}


class InAFolder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def good(self, *words, **more):
        code, out, err = run(*words, cwd=self.folder, **more)
        self.assertEqual(code, 0, (words, out[-500:], err[-1500:]))
        return out

    def refused(self, *words, says=()):
        code, _, err = run(*words, cwd=self.folder)
        self.assertEqual(code, 2, (words, err[-1500:]))
        self.assertTrue(err.startswith('ERROR: '), err[:300])
        for word in (says,) if isinstance(says, str) else says:
            self.assertIn(word, err)
        return err

    def plan(self, name):
        return json.loads((self.folder / name / 'plan.json').read_text(encoding='utf-8'))


class AutoAndBuild(InAFolder):
    def test_a_version_its_plan_changed_and_a_locked_row_kept(self):
        """The way the README shows: automatic first, then adjust."""
        said = self.good('auto', GREENSLEEVES, 3, 'out1')
        self.assertEqual(sorted(p.name for p in (self.folder / 'out1').iterdir()), sorted(OUTPUTS))
        self.assertIn('H1 tune kept', said)
        self.assertNotIn('FAULT', said)
        self.assertEqual(said.split('written to')[0], (self.folder / 'out1/report.txt').read_text(encoding='utf-8'))

        plan = self.plan('out1')
        row = next(k for k, r in enumerate(plan['rows']) if r.get('section') == 'refrain')
        plan['rows'][row].update(tune={'set': 'octaves'}, left={'fig': 'rock'}, fill={'kinds': ['none']}, lock=True)
        (self.folder / 'mine.json').write_text(json.dumps(plan), encoding='utf-8')
        self.good('build', GREENSLEEVES, 'mine.json', 'out2')
        built = self.plan('out2')['rows'][row]
        self.assertEqual((built['tune']['set'], built['left']['fig']), ('octaves', 'rock'))

        self.good('auto', GREENSLEEVES, 3, 'out3', '--plan=mine.json', '--seed=2')
        kept = [r for r in self.plan('out3')['rows'] if r.get('lock')]
        self.assertEqual([(r['tune']['set'], r['left']['fig']) for r in kept], [('octaves', 'rock')])

        self.good('check', 'out1')
        bars = self.good('bars', 'out1', 1, 2)
        self.assertIn('bar 1 (6/8)', bars)
        self.assertIn('bar 2 (6/8)', bars)
        self.assertNotIn('bar 3 ', bars)

        before = {p: p.read_bytes() for p in (self.folder / 'out1').iterdir()}
        self.refused('auto', GREENSLEEVES, 3, 'out1', says='already holds a version')
        self.refused('build', GREENSLEEVES, 'mine.json', 'out1', says='already holds a version')
        self.assertEqual({p: p.read_bytes() for p in (self.folder / 'out1').iterdir()}, before)

    def test_a_file_played_in_is_put_on_its_beats(self):
        """By the plain setting and by the four alike; the report says so, and says nothing of a file that was written."""
        song = Song(project(helpers.lead_sheet()))
        tune = [(n.on, n.dur, n.pitch) for n in song.tune]
        late = [(max(0, on + (k * 7 % 11 - 5) * 0.006), d, p) for k, (on, d, p) in enumerate(tune)]
        words = [(c.start, 6, c.symbol) for c in song.chords]
        for name, notes in (('written', tune), ('played', late)):  # (one file name, as a file's name is its title)
            (self.folder / name).mkdir()
            (self.folder / name / 'song.mid').write_bytes(helpers.midi_file([notes], words=words))
            self.good('auto', f'{name}/song.mid', 3, f'{name}-one')
            self.good('auto', f'{name}/song.mid', f'{name}-four', '--preset=3')
        said = {}
        for out in ('written-one', 'played-one', 'written-four', 'played-four'):
            told = json.loads((self.folder / out / 'report.json').read_text(encoding='utf-8'))
            made = json.loads((self.folder / out / 'arrangement.json').read_text(encoding='utf-8'))
            said[out] = [(round(e['on'], 4), e['pitch']) for e in made['events'] if e['kind'] == 'tune']
            self.assertEqual('the timing' in told['read'], out.startswith('played'), out)
        self.assertEqual(said['played-one'], said['written-one'])
        self.assertEqual(said['played-four'], said['written-four'])

    def test_wishes_are_kept_or_refused(self):
        wishes = [{'where': 'peak', 'tune': 'octaves'}, {'where': 'section:verse', 'quiet': True}]
        (self.folder / 'wishes.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
        said = self.good('auto', GREENSLEEVES, 3, 'out', '--wishes=wishes.json')
        self.assertRegex(said, r'asked: \{"where": "section:verse", "quiet": true\} -> .*: kept quiet\n')
        song_rows = [r for r in self.plan('out')['rows'] if 'from' in r]
        self.assertEqual(max(song_rows, key=lambda r: r['energy'])['tune']['set'], 'octaves')
        for wish, says in (
            ({'where': 'section:bridge', 'quiet': True}, 'bridge'),
            ({'where': 'all', 'tune': 'polka'}, 'polka'),
            ({'where': 'all', 'energy': 3}, 'energy'),
            ({'where': 'all', 'strong': 'very'}, 'strong'),
            ({'where': 'all', 'strong': True, 'quiet': True}, 'one of'),
            ({'where': 'all', 'colour': 'blue'}, 'colour'),
        ):
            (self.folder / 'bad.json').write_text(json.dumps({'wishes': [wish]}), encoding='utf-8')
            self.refused('auto', GREENSLEEVES, 3, 'out-bad', '--wishes=bad.json', says=says)
            self.assertFalse((self.folder / 'out-bad').exists())

    def test_a_wish_played_as_asked_is_not_said_impossible_for_anothers_sake(self):
        """The tune in octaves everywhere and a drone under the pickup: octaves cannot be played in the pickup, the drone
        is, and only the octaves are said to be impossible there. Wished for the pickup alone it is so too; without a
        design the drone is given up with the octaves there, and says so."""
        played = ': the left hand drone\n'
        for name, where, options, says in (
            ('all', 'all', (), played),
            ('all-off', 'all', ('--design=off',), played),
            ('pickup', 'section:pickup', (), played),
            ('pickup-off', 'section:pickup', ('--design=off',), 'given up with another wish for the row'),
        ):
            wishes = [{'where': where, 'tune': 'octaves'}, {'where': 'section:pickup', 'left': 'drone'}]
            (self.folder / f'{name}.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
            said = self.good('auto', GREENSLEEVES, 3, name + '-out', f'--wishes={name}.json', *options)
            line = next(x for x in said.splitlines() if x.startswith('asked: {"where": "section:pickup", "left"'))
            self.assertIn(says, line + '\n', name)
            if says == played:
                self.assertNotIn('not possible', line, name)

    def test_a_wish_is_held_to_what_it_still_asks_and_given_no_reason_it_lacks(self):
        """Thirds and bells everywhere, octaves in the verses: no row is said to give up the first wish where it plays
        all that wish still asks there (bells in a verse, whose thirds the second wish asks instead), and thirds read as
        kept only where a row they are asked in has them. Chords and a held bass everywhere at setting 2, without a
        design: rows that allow each, given other settings by the plan, are said to be not taken by this plan, and no
        more."""
        over = [{'where': 'all', 'tune': 'thirds', 'left': 'bells'}, {'where': 'section:verse', 'tune': 'octaves'}]
        cases = (
            ('over', 3, over, ()),
            ('over-off', 3, over, ('--design=off',)),
            ('peak', 2, [{'where': 'all', 'tune': 'chords'}, {'where': 'all', 'left': 'hold'}], ('--design=off',)),
        )
        for name, level, wishes, options in cases:
            (self.folder / f'{name}.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
            said = self.good('auto', GREENSLEEVES, level, name + '-out', f'--wishes={name}.json', *options)
            rows = self.plan(name + '-out')['rows']
            lines = [x for x in said.splitlines() if x.startswith('asked: {"where"')]
            self.assertEqual(len(lines), len(wishes))
            for k, (wish, line) in enumerate(zip(wishes, lines)):
                for part in line.split(' -> ', 1)[1].split('; '):
                    if not part.startswith(('not possible in ', 'not taken by this plan in ')):
                        continue
                    for n in map(int, re.findall(r'(\d+) \(bars? ', part.split(':')[0])):
                        row = rows[n - 1]
                        later = [w for w in wishes[k + 1 :] if w['where'] in ('all', 'section:' + row['section'])]
                        asks = {x: wish[x] for x in ('tune', 'left') if x in wish and not any(x in w for w in later)}
                        has = {'tune': (row.get('tune') or {}).get('set'), 'left': (row.get('left') or {}).get('fig')}
                        self.assertNotEqual({x: has[x] for x in asks}, asks, (name, n, part))
            if wishes is over:
                kept = any((r.get('tune') or {}).get('set') == 'thirds' for r in rows)
                self.assertEqual('the tune thirds' in lines[0].split(' -> ', 1)[1].split(';')[0], kept, lines[0])
            else:
                self.assertIn('not taken by this plan in rows ', lines[0])

    def test_a_wish_that_no_row_plays_is_not_said_to_be_taken(self):
        """A left hand wished everywhere: the plan takes it in some rows. Those rows locked at what an earlier plan had
        there, no row plays it, and the report says of each row that it does not, and nowhere that the left hand is so."""
        song = Song(project(helpers.lead_sheet()))

        def told(earlier=None):
            wishes = [{'where': 'all', 'left': 'march'}]
            plan, arr, report, _ = rules.make_plan(song, 3, 1, rounds=1, wishes=wishes, base=earlier)
            own = {k for k, r in enumerate(plan['rows']) if 'from' in r}
            plays = {t['row'] for t in arr['techniques'] if t['kind'] == 'left' and t['played'] == 'march'}
            return own, plays & own, report['asked']['wishes'][0]['taken']

        own, plays, said = told()
        self.assertTrue(plays)
        self.assertIn('the left hand march', said)
        earlier = rules.make_plan(song, 3, 1, rounds=1)[0]
        for r in earlier['rows']:
            r['lock'] = 'from' in r
        own, plays, said = told(earlier)
        self.assertFalse(plays)
        self.assertNotIn('the left hand march', said)
        self.assertEqual({int(n) - 1 for x in said for n in re.findall(r'(\d+) \(bars? ', x)}, own)

    def test_a_wish_a_pickup_plays_is_told(self):
        """A pickup's one note wished plain: it is, both times, and the report says so."""
        (self.folder / 'w.json').write_text('{"wishes": [{"where": "section:pickup", "tune": "single"}]}')
        said = self.good('auto', GREENSLEEVES, 3, 'out', '--wishes=w.json')
        self.assertIn(' -> rows 1 (bars 1-1), 6 (bars 1-1): the tune single\n', said)

    def test_what_is_said_of_a_wish_is_what_its_row_plays(self):
        """Every setting and every figure wished of every row of one version, against the mark each note carries of what
        wrote it: a pickup; a row of two figures in turn; a row of hardly any tune; one whose figure gives way to
        another; and in the pickup a figure whose place a swell takes, so that nothing of it sounds."""
        song = Song(project(SPARSE))
        level = profile.resolve(song, 3, {'form': 'own'})
        plan, _, report, _ = rules.make_plan(song, level, 1, rounds=1, search=False)
        pickup, verse, _, _, chorus = plan['rows']
        pickup.update(left={'fig': 'pedal_line'}, join='swell', lock=True)
        verse.update(tune='octaves', left={'fig': 'rock', 'alternate': 'hold'}, lock=True)
        chorus.update(tune='sixths', left='pedal_line', lock=True)
        arr, _, rows, marks = written(song, plan)
        plays = {}
        for row in rows:
            plays['left', row.n] = {x[5:] for x in marks[row.n] if x.startswith('left:')}
            plays['tune', row.n] = {row.tune['set']} if 'tune' in marks[row.n] else set()
        self.assertEqual([plays['left', k] for k in (0, 1, 4)], [set(), {'rock', 'hold'}, {'hold'}])
        self.assertEqual([row.piece for row in rows], ['vamp', None, 'vamp', 'vamp', None])
        for (kind, k), have in plays.items():
            bars = f'{plan["rows"][k]["from"]}-{plan["rows"][k]["to"]}'
            for name in rules.TUNE if kind == 'tune' else rules.LEFT:
                wish = {'where': f'bars:{bars}', kind: name}
                asked = rules.apply_wishes([wish], rules.phrases(song, True), level, set())
                taken = f'the {"tune" if kind == "tune" else "left hand"} {name}'
                if taken not in asked[0]['taken']:  # not played at this setting, and said so
                    continue
                for given_up in ([], [(k, 'a reason')]):  # as the planner may have, before the row came to it
                    asked[0]['impossible'] = given_up
                    first, second = rules.kept_wishes(asked * 2, plan, arr, report['of'])  # (wished twice: told twice)
                    self.assertEqual(first['taken'], second['taken'])
                    said = ' ; '.join(first['taken'])
                    so = {
                        taken: name in have,
                        f'row {k + 1} (bars {bars})': have != {name},
                        'only in turn with another figure': name in have and len(have) > 1,
                        'not possible': bool(given_up) and name not in have,
                    }
                    self.assertEqual({x: x in said for x in so}, so, (wish, said))
        # one of two in turn gave way to the other, of which too little is left in its own bars: no other figure
        both = [('rock', 'hold', [2, 4], True), ('hold', 'hold (incomplete)', [3, 5], False)]
        keys = ('asked', 'played', 'bars', 'pattern')
        arr['techniques'] = [{'row': 1, 'kind': 'left', **dict(zip(keys, x))} for x in both]
        asked = rules.apply_wishes([{'where': 'bars:2-5', 'left': 'hold'}], rules.phrases(song, True), level, set())
        self.assertEqual(rules.kept_wishes(asked, plan, arr, report['of'])[0]['taken'], ['the left hand hold'])

    def test_a_wish_a_later_one_replaces_changes_nothing(self):
        """A drone wished everywhere, which this song's chords do not allow, and the same after another left hand was
        wished: one version."""
        song, made = Song(helpers.band_project(times=1)), []
        for before in ([], ['bounce']):
            wishes = [{'where': 'all', 'left': fig} for fig in (*before, 'drone')]
            made.append(rules.make_plan(song, profile.resolve(song, 3, {}), 1, 1, wishes, search=False)[1])
        self.assertEqual(made[0]['events'], made[1]['events'])

    def test_the_guides_wishes_are_kept_in_every_section_of_the_name(self):
        """What the guide gives for a user's words, as it stands there: a chorus is every chorus, with its number or not."""
        (self.folder / 'song.txt').write_text(helpers.lead_sheet('4/4', times=2), encoding='utf-8')
        guide = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        wishes = [json.loads(x) for x in re.findall(r'^\|.*\| `(\{"where".*?\})`', guide, re.M)]
        self.assertGreaterEqual(len(wishes), 4)
        (self.folder / 'wishes.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
        said = self.good('auto', 'song.txt', 2, 'out', '--wishes=wishes.json')
        self.assertEqual(len(re.findall(r'^asked: ', said, re.M)), len(wishes))
        self.good('auto', 'song.txt', 2, 'unasked')
        of = {}
        for out in ('unasked', 'out'):
            rows = [r for r in self.plan(out)['rows'] if not r.get('insert')]
            self.assertEqual({r['section'] for r in rows}, {'verse', 'chorus', 'verse2', 'chorus2'})
            of[out] = {(r['section'], r['from']): r['energy'] for r in rows}
        for row, asked in of['out'].items():
            if row[0].startswith('chorus'):
                self.assertTrue(asked > of['unasked'][row] or asked == of['unasked'][row] == 1, row)
            else:
                self.assertLessEqual(asked, 0.22, row)
        chorus = [r for r in of['out'] if r[0].startswith('chorus')]
        self.assertEqual(sorted(chorus, key=of['out'].get), sorted(chorus, key=of['unasked'].get))
        (self.folder / 'one.json').write_text(
            '{"wishes": [{"where": "section:Chorus2", "energy": 0.1}]}', encoding='utf-8'
        )
        self.good('auto', 'song.txt', 2, 'one', '--wishes=one.json')
        weak = {r['section'] for r in self.plan('one')['rows'] if r['energy'] == 0.1}
        self.assertEqual(weak, {'chorus2'})

    def test_one_part_changed_and_the_rest_as_it_was(self):
        """The chorus of a version made fuller: every other row locked, and a wish for the chorus."""
        (self.folder / 'song.json').write_text(json.dumps(helpers.band_project()), encoding='utf-8')
        self.good('auto', 'song.json', 3, 'first')
        plan = self.plan('first')
        for row in plan['rows']:
            row['lock'] = not str(row['section']).startswith('chorus')
        (self.folder / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        wish = {'where': 'section:chorus', 'energy': 1.0}
        (self.folder / 'wishes.json').write_text(json.dumps({'wishes': [wish]}), encoding='utf-8')
        self.good('auto', 'song.json', 3, 'then', '--plan=plan.json', '--wishes=wishes.json', '--seed=2')
        notes = {}
        for out in ('first', 'then'):
            made = json.loads((self.folder / out / 'arrangement.json').read_text(encoding='utf-8'))
            chorus = {i for i, r in enumerate(made['rows']) if str(r.get('section')).startswith('chorus')}
            notes[out] = [
                {(e['on'], e['pitch']) for e in made['events'] if (e['row'] in chorus) is x} for x in (True, False)
            ]
        self.assertNotEqual(*(notes[out][0] for out in notes))
        rest, after = (notes[out][1] for out in notes)
        self.assertLessEqual(len(rest ^ after), len(rest) / 20)

    def test_a_locked_row_of_a_plan_made_without_the_design(self):
        """Kept by the planner that made it, by the other one, and where the tune is read from another part."""
        (self.folder / 'song.json').write_text(json.dumps(helpers.band_project()), encoding='utf-8')
        without = '--design=off', '--parts=none'
        self.good('auto', 'song.json', 3, 'first', *without)
        plan = self.plan('first')
        self.assertNotIn('settings', plan)
        plan['rows'][1]['lock'] = True
        (self.folder / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        said = lambda r: (r['from'], r['to'], r['left']['fig'], r['tune']['set'])
        for k, more in enumerate((without, (without[1],), (*without, '--tune=viola'))):
            self.good('auto', 'song.json', 3, f'again{k}', '--plan=plan.json', '--seed=2', *more)
            kept = [said(r) for r in self.plan(f'again{k}')['rows'] if r.get('lock')]
            self.assertEqual(kept, [said(plan['rows'][1])], more)
        self.good('build', 'song.json', 'plan.json', 'built', '--tune=viola')

    def test_a_phrase_printed_changed_and_written_back(self):
        """What `bars --as=write` prints is what a row's `write` takes: put back as it is the row plays the same notes, and
        a key changed in it is the key played."""
        (self.folder / 'song.json').write_text(json.dumps(helpers.band_project('6/8')), encoding='utf-8')
        self.good('auto', 'song.json', 4, 'first')

        def struck(out, first, last):
            made = json.loads((self.folder / out / 'arrangement.json').read_text(encoding='utf-8'))
            a, b = made['bars'][first - 1]['start'], made['bars'][last - 1]['start'] + made['bars'][last - 1]['length']
            return {(round(e['on'], 2), e['hand'], e['pitch']) for e in made['events'] if a <= e['on'] < b}

        said = self.good('bars', 'first', 1, 8, '--as=write')
        found = [json.loads(x) for x in map(str.strip, said.splitlines()) if x.startswith('{')]
        self.assertIn('L', {x['hand'] for x in found})
        self.assertIn('the tune, which stays', said)
        plan, at = self.plan('first'), -1
        for line in map(str.strip, said.splitlines()):
            if line.startswith('row '):
                at = int(line.split()[1]) - 1
                plan['rows'][at]['write'] = []
            elif line.startswith('{'):
                plan['rows'][at]['write'].append(json.loads(line))
        (self.folder / 'same.json').write_text(json.dumps(plan), encoding='utf-8')
        self.good('build', 'song.json', 'same.json', 'same')
        self.assertEqual(struck('same', 1, 8), struck('first', 1, 8))

        entry = next(x for r in plan['rows'] for x in r.get('write', []) if x['hand'] == 'L' and x.get('over', True))
        first = re.search(r'[A-G][#b]?\d', entry['notes'])[0]
        entry['notes'] = entry['notes'].replace(first, first[:-1] + str(int(first[-1]) + 1), 1)
        (self.folder / 'mine.json').write_text(json.dumps(plan), encoding='utf-8')
        self.good('build', 'song.json', 'mine.json', 'mine')
        new = struck('mine', 1, 8) - struck('first', 1, 8)
        self.assertIn(
            12, {p - q for t, h, p in new for u, g, q in struck('first', 1, 8) if (t, h) == (u, g) == (t, 'L')}
        )
        self.refused('bars', 'first', 1, 8, '--as=text', says='--as is write')

    def test_the_guides_phrase_is_printed_so_and_can_be_written_so(self):
        """The two bars the guide prints are what the program prints, and those it puts in their place are all played."""
        guide = (SKILL / 'SKILL.md').read_text(encoding='utf-8').partition('## Writing a phrase yourself')[2]
        printed = guide.partition('```text\n')[2].partition('```')[0].splitlines()
        mine = json.loads('{' + guide.partition('```json\n')[2].partition('```')[0] + '}')['write']
        self.good('auto', INK, 3, 'first')
        self.assertEqual(self.good('bars', 'first', 5, 6, '--as=write').splitlines()[: len(printed)], printed)
        plan = self.plan('first')
        plan['rows'][int(printed[0].split()[1]) - 1]['write'] = mine
        (self.folder / 'mine.json').write_text(json.dumps(plan), encoding='utf-8')
        self.assertNotIn('not given', self.good('build', INK, 'mine.json', 'mine'))
        again = [json.loads(x) for x in self.good('bars', 'mine', 5, 6, '--as=write').splitlines() if x[2:3] == '{']
        self.assertEqual([x['notes'] for x in again], [x['notes'] for x in mine])

    def test_a_mistake_in_notes_written_out_is_named(self):
        self.good('auto', INK, 2, 'first', '--form=own')
        for wrong, says in (
            ({'notes': 'C4 H5'}, "cannot read 'H5'"),
            ({'notes': 'C4*1.2.3'}, "cannot read 'C4*1.2.3'"),
            ({'notes': ''}, 'notes is text'),
            ({'at': [99, 1]}, "bar 99 is not one of the row's bars"),
            ({'at': 4}, 'at is a place, [bar, beat]'),
            ({'hand': 'both'}, 'hand is "R" or "L"'),
            ({'step': 0}, 'step is a number of quarters above 0'),
            ({'off': 'loud'}, 'off is a loudness offset'),
            ({'over': 1}, 'over is true or false'),
            ({'nots': 'C4'}, "unknown field 'nots'"),
        ):
            plan = self.plan('first')
            plan['rows'][0]['write'] = [{'hand': 'L', 'at': [1, 1], 'step': 1, 'notes': 'C3 | G3', **wrong}]
            (self.folder / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
            self.refused('build', INK, 'plan.json', 'out', says=says)
            self.assertFalse((self.folder / 'out').exists(), wrong)

    def test_stronger_again_is_stronger_and_quiet_stays_quiet(self):
        """A version changed again: the chorus stronger than it was there, or as strong as there is, and the verse, unlocked
        too, as quiet; planned with a design and without."""
        (self.folder / 'song.json').write_text(json.dumps(helpers.band_project()), encoding='utf-8')
        wishes = [{'where': 'section:chorus', 'strong': True}, {'where': 'section:verse', 'quiet': True}]
        (self.folder / 'first.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
        (self.folder / 'then.json').write_text(json.dumps({'wishes': wishes[:1]}), encoding='utf-8')
        for way, top in (('on', 1.0), ('off', 0)):
            one, two, how = f'first-{way}', f'then-{way}', f'--design={way}'
            self.good('auto', 'song.json', 2, one, how, '--wishes=first.json')
            self.good('auto', 'song.json', 2, two, how, f'--plan={one}/plan.json', '--wishes=then.json')
            of = [{r['from']: r for r in self.plan(out)['rows'] if 'from' in r} for out in (one, two)]
            for at, row in of[0].items():
                was, now = row['energy'], of[1][at]['energy']
                strong = now > was or was == now == top
                quiet = now == was <= 0.22
                self.assertTrue(strong if row['section'].startswith('chorus') else quiet, (way, at, was, now))

    def test_a_row_that_cannot_get_stronger_is_told(self):
        """Everything stronger, and again: a row as strong as there is was told as made stronger too."""
        (self.folder / 'w.json').write_text('{"wishes": [{"where": "all", "strong": true}]}', encoding='utf-8')
        self.good('auto', GREENSLEEVES, 1, 'a', '--wishes=w.json')
        said = self.good('auto', GREENSLEEVES, 1, 'b', '--plan=a/plan.json', '--wishes=w.json')
        was, now = ({r['from']: r['energy'] for r in self.plan(x)['rows'] if 'from' in r} for x in 'ab')
        at_the_top = re.findall(r'made stronger: not in row \d+ \(bars (\d+)-\d+\), it had strength 1\.0 already', said)
        self.assertEqual({at for at in now if now[at] <= was[at]}, set(map(int, at_the_top)))
        self.assertTrue(0 < len(at_the_top) < len(now))

    def test_the_plan_keeps_how_the_song_was_read(self):
        """A version built from its plan without `--tune` had another part for its tune."""
        song = Song(project(GREENSLEEVES.read_text(encoding='utf-8')))
        loud = [(n.on, n.dur, n.pitch, 60) for n in song.tune]
        other = [
            (b.start + k, 1.0, 84 + (0, 2, 4)[(k + b.n) % 3], 110) for b in song.bars for k in range(int(b.length))
        ]
        words = [(c.start, 6, c.symbol) for c in song.chords]
        meter = (song.bars[0].num, song.bars[0].den)
        (self.folder / 'two.mid').write_bytes(helpers.midi_file([loud, other], tempo=100, meter=meter, words=words))
        tune = {'channel_1': len(loud), 'channel_2': len(other)}

        def notes(out):
            report = (self.folder / out / 'report.txt').read_text(encoding='utf-8')
            return int(re.search(r'H1 tune kept.*?(\d+) of (\d+) notes', report).group(2))

        self.good('auto', 'two.mid', 1, 'a', '--tune=channel_1', '--form=own')
        self.assertEqual(self.plan('a')['read'], {'tune': 'channel_1'})
        self.good('build', 'two.mid', 'a/plan.json', 'b')
        self.good('auto', 'two.mid', 1, 'c', '--form=own', '--plan=a/plan.json')
        self.good('build', 'two.mid', 'a/plan.json', 'd', '--tune=channel_2')
        self.assertEqual([notes(x) for x in 'abc'], [tune['channel_1']] * 3)
        self.assertEqual((notes('d'), self.plan('d')['read']), (tune['channel_2'], {'tune': 'channel_2'}))
        self.good('auto', 'two.mid', 1, 'e', '--form=own')
        self.assertNotIn('read', self.plan('e'))

    def test_of_two_wishes_the_later_is_kept(self):
        """Octaves everywhere, but chords at the high point: an exception said after the rule."""
        wishes = [
            {'where': 'all', 'tune': 'octaves'},
            {'where': 'peak', 'tune': 'chords'},
            {'where': 'all', 'energy': 0.8},
        ]
        wishes.append({'where': 'section:verse', 'quiet': True})
        (self.folder / 'wishes.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
        said = self.good('auto', GREENSLEEVES, 3, 'out', '--wishes=wishes.json')
        rows = [r for r in self.plan('out')['rows'] if not r.get('insert')]
        peak = [r for r in rows if r.get('does') == 'peak']
        self.assertEqual({r['tune']['set'] for r in peak}, {'chords'})
        others = [r['tune']['set'] for r in rows if r.get('section') == 'refrain' and r not in peak]
        self.assertIn('octaves', others)
        self.assertEqual({r['energy'] <= 0.22 for r in rows if r.get('section') == 'verse'}, {True})
        self.assertIn('a later wish is asked there instead', said)
        self.assertNotIn('a repair left it at strength', said)

    def test_of_two_wishes_that_exclude_each_other_the_later_is_asked(self):
        """A chorale takes both hands, and leaves no left hand to rock."""
        chorale, rock = {'where': 'all', 'tune': 'chorale'}, {'where': 'all', 'left': 'rock'}
        for k, wishes in enumerate(((chorale, rock), (rock, chorale))):
            (self.folder / 'w.json').write_text(json.dumps({'wishes': wishes}), encoding='utf-8')
            said = self.good('auto', GREENSLEEVES, 3, f'out{k}', '--wishes=w.json')
            rows = [
                r for r in self.plan(f'out{k}')['rows'] if r['section'] in ('verse', 'refrain') and not r.get('insert')
            ]
            tunes, lefts = [r['tune']['set'] for r in rows], [r['left']['fig'] for r in rows]
            if k == 0:
                self.assertEqual((tunes.count('chorale'), set(lefts)), (0, {'rock'}))
            else:  # (the first verse is too soft for one)
                self.assertGreaterEqual(tunes.count('chorale'), len(rows) - 2, tunes)
                self.assertNotIn('rock', lefts)
            self.assertIn('a later wish is asked there instead', said)

    def test_a_row_a_card_does_not_allow_is_refused_with_what_there_is(self):
        self.good('auto', GREENSLEEVES, 1, 'out1')
        plan = self.plan('out1')
        row = next(r for r in plan['rows'] if r.get('section') == 'verse')
        row['tune'] = {'set': 'hammer'}
        (self.folder / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        self.refused('build', GREENSLEEVES, 'plan.json', 'out2', says='hammer')
        row['tune'] = {'set': 'whistling'}
        (self.folder / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        self.refused('build', GREENSLEEVES, 'plan.json', 'out2', says=('whistling', 'single'))

    def test_a_folder_with_spaces_and_other_scripts(self):
        place = self.folder / '我的 songs éà'
        place.mkdir()
        song = place / '綠袖子 (demo).txt'
        shutil.copyfile(GREENSLEEVES, song)
        code, out, err = run('auto', song.name, 1, '第一版 a', cwd=place)
        self.assertEqual(code, 0, err[-800:])
        self.assertEqual(len(list((place / '第一版 a').iterdir())), len(OUTPUTS))

    def test_a_console_that_cannot_show_the_songs_names(self):
        """Its title and its sections: the version is written, and the report is printed to its end."""
        text = helpers.lead_sheet(title='夜の歌 – été').replace('section: verse', 'section: Aメロ')
        (self.folder / 'song.txt').write_text(text, encoding='utf-8')
        said = self.good('auto', 'song.txt', 1, 'out', PYTHONIOENCODING='ascii')
        self.assertIn('A\\u30e1\\u30ed', said)
        self.assertIn('written to', said)
        made = json.loads((self.folder / 'out' / 'song.json').read_text(encoding='utf-8'))
        self.assertIn('夜の歌 – été', made['title'])


class TheReport(InAFolder):
    """It is read by an agent that tells the user of it, and that guesses where it finds a code."""

    def test_what_was_mended_is_said_in_words(self):
        from piano_paraphrase.check import repairs

        log = [
            'H1 the tune sings: not tenor in row 4',
            'not kept: H1 the tune sings: no comp, left from the song in row 13',
            "row 8: 3.4 notes a second with the left hand from the song, under the 4.4 of a whole step below: the planner's figure",
            'floridness 4 gave way to 3.5: hands of difficulty 3 play fewer notes of this song at 4',
        ]
        said = repairs(log)
        self.assertIn('a long tune note is cut short: 2', said)
        self.assertIn('in rows 4, 8, 13', said)
        self.assertNotRegex(said, r'H\d|row 8 1|3\.5')

    def test_its_rows_name_what_their_notes_are(self):
        """Every row's setting and figure, or its set piece, against the marks of its notes: two figures in turn; one that
        gave way to another a swell left nothing of; a setting of both hands where the tune rests, so that the left hand
        plays its figure, and any setting of a vamp there; the last bars once more; and closing chords, which are
        neither."""
        song = Song(project(SPARSE))
        plan, *_ = rules.make_plan(song, 3, 1, rounds=1, search=False)
        rows = [r for r in plan['rows'] if 'from' in r][:5]
        rows[0].update(left={'fig': 'pedal_line'}, join='swell')
        rows[1].update(tune='octaves', left={'fig': 'rock', 'alternate': 'hold'})
        rows[3].update(to=10, tune='tenor', left='wave', piece=None)
        rows.insert(4, {'section': 'break', 'from': 11, 'to': 11, 'piece': 'vamp', 'tune': 'thirds', 'left': 'hold'})
        again = {'section': 'chorus', 'from': 12, 'to': 15, 'piece': 'tag_ending', 'tune': 'single', 'left': 'hold'}
        rows += [again, {'section': 'chorus', 'insert': 1, 'piece': 'last_chords', 'chords': 'C'}]
        arr, report, played, marks = written(song, {**plan, 'rows': rows})
        text, named = check.text(report, arr), set()
        known = {name for kind, name in cards.CARDS if kind in ('tune', 'left', 'piece')} - {'vamp', 'tag_ending'}
        for line, row in zip(re.findall(r'^  row .*', text, re.M), played, strict=True):
            of = {x.split(':')[1] for x in marks[row.n] if x.startswith(('left:', 'piece:'))} & known
            of |= {row.tune['set']} if 'tune' in marks[row.n] else set()
            of |= {row.left['fig']} if row.piece == 'tag_ending' else set()
            cells = re.search(r' E\d\.\d\d (.*?) +[\d.]+/s ', line)[1]
            self.assertEqual(set(re.findall(r'\b([a-z_]+)\b(?!>| \(incomplete| \(no tune)', cells)) & known, of, line)
            named |= set(re.findall(r'[a-z_]+', cells)) & known
        self.assertEqual(sorted(marks[3] & {'tune', 'left:wave'}), ['left:wave'])
        self.assertEqual(re.findall(r'^asked for, not given: .* takes both hands.*', text, re.M), [])
        self.assertRegex(text, r'row +7 bars +16- 19 \(added 12-15\) ')
        self.assertIn(" the tag_ending (added: the song's bars 12-15 again), the last_chords (added)\n", text)
        lists = re.findall(r'^the (?:tune settings|left hands) named here: (.*)', text, re.M)
        explained = {x.split(', ')[0] for line in lists for x in line.split('; ')} & known
        self.assertEqual(explained, named - {'last_chords'})
        rows[5].update(piece='tag_ending')  # an ending of bars that were not played before adds none
        arr, report = make.arranged(song, {**plan, 'rows': rows[:6]})
        text = check.text(report, arr)
        self.assertIn("form: 15 bars: the song's bars 1-15\n", text)
        self.assertRegex(text, r'row +6 bars +12- 15 \(12-15\) ')

    def test_a_setting_is_called_incomplete_only_where_it_is(self):
        """A tune too quick for its block chords gives way to chords, which are there, and leaves the left hand no figure;
        and a row with one note of the tune, beside the next row's pickup, has all of its setting."""
        quick = """C | C5/0.5 D5/0.5 E5/0.5 F5/0.5 G5/0.5 F5/0.5 E5/0.5 D5/0.5
G | D5/0.5 E5/0.5 F5/0.5 G5/0.5 A5/0.5 G5/0.5 F5/0.5 E5/0.5
Am | E5/0.5 D5/0.5 C5/0.5 B4/0.5 A4/0.5 B4/0.5 C5/0.5 D5/0.5
F | C5/2 A4/2"""
        sparse = """C | C5/1 r/3
C | r/2 G4/0.5 A4/0.5 B4/1
section: chorus 2
C | C5/1 D5/1 E5/1 F5/1
G | G5/2 D5/2"""
        for tempo, bars, rows, cells in (
            (160, quick, [('verse', 1, 4, 'block', 'rock')], 'block>chords (hand) rock>none (hands)'),
            (100, sparse, [('verse', 1, 2, 'single', 'hold'), ('chorus', 3, 4, 'single', 'rock')], 'single hold'),
            (100, sparse, [('verse', 1, 2, 'sixths', 'hold'), ('chorus', 3, 4, 'single', 'rock')], 'sixths hold'),
        ):
            song = Song(project(f'meter: 4/4\ntempo: {tempo}\nsection: verse {rows[0][2]}\n{bars}\n'))
            rows = [dict(zip(('section', 'from', 'to', 'tune', 'left'), row)) for row in rows]
            arr, report, _, _ = written(song, {'floridness': 3, 'rows': rows})
            line = re.search(r'^  row +1 .* E\d\.\d\d (.*?) +[\d.]+/s ', check.text(report, arr), re.M)[1]
            self.assertEqual(' '.join(line.split()), cells)
            own = [e for e in arr['events'] if e['row'] == 0]
            tune = {e['on']: e['pitch'] for e in own if e['kind'] == 'tune'}
            under = {on: [p - e['pitch'] for e in own if e['on'] == on and e['pitch'] < p] for on, p in tune.items()}
            if 'chords' in cells:
                self.assertGreaterEqual(sum(len(x) >= 2 for x in under.values()), 2)
            else:
                self.assertEqual([8 in x for x in under.values()], ['sixths' in cells])

    def test_nothing_whole_is_called_incomplete(self):
        """Every setting of the tune, read a third of a beat later as it is read here; a figure in turn with another, with
        the notes it has there alone; and the last bars once more, for the right hand."""
        real, words, third = cards.check, [], 1 / 3

        def twice(kind, name, notes, row):
            said = real(kind, name, notes, row)
            if kind == 'tune':
                later = {id(e): {**e, 'on': e['on'] + third} for e in row['events']}
                moved = {'start': row['start'] + third, 'end': row['end'] + third, 'events': list(later.values())}
                words.append((name, said, real(kind, name, [later[id(e)] for e in notes], moved)))
            return said

        bars = 'C | C5/1 D5/1 E5/1 F5/1\nG | D5/0.5 E5/0.5 F5/0.5 G5/0.5 A5/0.5 G5/0.5 F5/0.5 E5/0.5\n'
        names = 'block chorale chords drive left moving_inner octaves ornament restruck ripple shake sixths tenor thirds'.split()
        rows = [
            {'section': 'verse', 'from': k + 1, 'to': k + size, 'tune': name, 'left': 'hold'}
            for size, start in ((2, 0), (1, 2 * len(names)))
            for k, name in zip(range(start, start + size * len(names), size), names)
        ]
        sheet = (
            f'meter: 4/4\ntempo: 100\nsection: verse {3 * len(names)}\n' + bars * len(names) + bars[24:] * len(names)
        )
        with unittest.mock.patch.object(cards, 'check', twice):
            written(Song(project(sheet)), {'floridness': 3, 'rows': rows})
        self.assertEqual({name for name, *_ in words} & set(names), set(names))
        self.assertEqual([x for x in words if x[1] != x[2]], [])

        song, same = Song(helpers.band_project(times=1)), []
        for figure in ('kit', 'pedal_line', 'shell'):
            both = []
            for left in ({'fig': figure}, {'fig': 'hold', 'alternate': figure}):
                rows = [
                    {'section': 'verse', 'from': k, 'to': n, 'tune': 'single', 'left': left}
                    for k, n in ((1, 3), (4, 8))
                ]
                both.append(written(song, {'floridness': 3, 'rows': rows})[0])
            for x in both[1]['techniques']:
                if (x['kind'], x['asked']) == ('left', figure):
                    low = [
                        {
                            (e['on'], e['pitch'])
                            for e in arr['events']
                            if e['hand'] == 'L' and e['on'] // 4 + 1 in x['bars']
                        }
                        for arr in both
                    ]
                    same += [x['played']] if low[0] == low[1] else []
        self.assertEqual(set(same), {'kit', 'pedal_line', 'shell'})
        rows = [{'section': 'verse', 'from': 1, 'to': 2, 'tune': 'single', 'join': 'swell'}]
        rows[0]['left'] = {'fig': 'rock', 'alternate': 'hold'}  # the swell takes the hold's one bar
        arr, *_ = written(
            Song(project('meter: 4/4\ntempo: 100\nsection: verse 4\n' + bars[:24] * 4)),
            {'rows': rows + [{**rows[0], 'from': 3, 'to': 4, 'join': 'none'}], 'floridness': 3},
        )
        self.assertIn('hold (incomplete)', [x['played'] for x in arr['techniques'] if x['row'] == 0])

        song = Song(project(SPARSE))
        chorus = {'section': 'chorus', 'from': 12, 'to': 15, 'tune': 'single', 'left': 'hold'}
        again = {**chorus, 'piece': 'tag_ending', 'tune': {'set': 'single', 'octave': 1}, 'left': 'none'}
        arr, *_ = written(song, {'floridness': 3, 'rows': [chorus, again]})
        tune = [e['pitch'] for e in arr['events'] if e['kind'] == 'tune']
        self.assertEqual(tune[len(tune) // 2 :], [p + 12 for p in tune[: len(tune) // 2]])
        self.assertEqual([x['played'] for x in arr['techniques'] if x['kind'] == 'piece'], ['tag_ending'])

    def test_the_techniques_it_names_are_explained(self):
        (self.folder / 'song.json').write_text(json.dumps(helpers.band_project()), encoding='utf-8')
        said = self.good('auto', 'song.json', 4, 'out')
        rows = json.loads((self.folder / 'out' / 'report.json').read_text(encoding='utf-8'))['soft']['rows']
        for kind, title in (('tune', 'the tune settings named here'), ('left', 'the left hands named here')):
            line = re.search(rf'^{title}: (.*)$', said, re.M)[1]
            for row in rows:
                name = re.sub(r' \(.*', '', row[kind])
                if name != 'none':
                    self.assertRegex(line, rf'(^|; ){name}, \w')


class Words(InAFolder):
    """What a command line may say."""

    def test_mistakes_are_named_and_nothing_is_written(self):
        for words, says in (
            (('auto', 'none.txt', 3, 'out'), 'no such file: none.txt'),
            (('auto', GREENSLEEVES, 7, 'out'), 'from 1 to 5'),
            (('auto', GREENSLEEVES, 'out', 3), 'whole number from 1 to 5'),
            (('auto', GREENSLEEVES, 3), 'give the out folder too'),
            (('auto', GREENSLEEVES, 3, 'out', '--sede=2'), 'did you mean --seed?'),
            (('auto', GREENSLEEVES, 3, 'out', '--seed'), 'needs its value'),
            (('auto', GREENSLEEVES, 3, 'out', '--seed=x'), '--seed is a whole number'),
            (('auto', GREENSLEEVES, 3, 'out', '--fingering=some'), '--fingering is key'),
            (('auto', GREENSLEEVES, 3, 'out', '--floridness=9'), 'floridness'),
            (('auto', GREENSLEEVES, 3, 'out', '--plan=none.json'), 'no such file: none.json'),
            (('build', GREENSLEEVES, 'none.json', 'out'), 'no such file: none.json'),
            (('check', 'out'), 'out'),
            (('render', 'out', '--studio=x', '--config=y'), 'run auto or build first'),
        ):
            self.refused(*words, says=says)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_a_folder_that_cannot_be_made(self):
        (self.folder / 'a file').write_text('here', encoding='utf-8')
        said = self.refused('auto', GREENSLEEVES, 1, 'a file/out', says='out')
        self.assertNotIn('Traceback', said)

    def test_a_folder_that_may_not_be_written(self):
        """Read only, or a disk that is full: the reason in a line, and the exit code of a call that cannot be done."""
        commands = helpers.commands()
        said, closed = io.StringIO(), PermissionError(13, 'Permission denied')
        with unittest.mock.patch('piano_paraphrase.write.save', side_effect=closed), contextlib.redirect_stderr(said):
            with self.assertRaises(SystemExit) as ended:
                commands.auto([str(GREENSLEEVES), '1', str(self.folder / 'closed')])
        self.assertEqual(ended.exception.code, 2)
        self.assertRegex(said.getvalue(), r'^ERROR: .*closed cannot be written \(Permission denied\)')

    def test_a_file_that_may_not_be_read(self):
        """Another program holds it, or it is someone else's: the reason in a line, and not the exit code that says a version
        is written."""
        self.good('auto', GREENSLEEVES, 1, 'one')
        one, wishes, played = self.folder / 'one', self.folder / 'wishes.json', self.folder / 'one/arrangement.mid'
        wishes.write_text('{"wishes": []}', encoding='utf-8')
        commands = helpers.commands()

        def closed(name, real):
            def read(path, *how, **more):
                if path.name == name:
                    raise PermissionError(13, 'Permission denied', str(path))
                return real(path, *how, **more)

            return read

        for name, *words in (
            (GREENSLEEVES.name, 'auto', GREENSLEEVES, 1, self.folder / 'two'),
            (played.name, 'auto', played, 1, self.folder / 'two'),
            ('plan.json', 'build', GREENSLEEVES, one / 'plan.json', self.folder / 'two'),
            (wishes.name, 'auto', GREENSLEEVES, 1, self.folder / 'two', f'--wishes={wishes}'),
            ('arrangement.json', 'check', one),
        ):
            said, shut = io.StringIO(), {k: closed(name, getattr(Path, k)) for k in ('read_text', 'read_bytes')}
            with (
                unittest.mock.patch.multiple(Path, **shut),
                unittest.mock.patch.object(sys, 'argv', ['piano.py', *map(str, words)]),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(said),
                self.assertRaises(SystemExit) as ended,
            ):
                commands.main()
            self.assertEqual(ended.exception.code, 2, name)
            self.assertRegex(said.getvalue(), rf'^ERROR: .*{re.escape(name)} cannot be read \(Permission denied\)')
        self.assertFalse((self.folder / 'two').exists())

    def test_a_reader_that_stops(self):
        """As `| head` does: no traceback, and the version is whole all the same."""
        env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
        for words in (('auto', GREENSLEEVES, 1, 'one'), ('bars', 'one', 1, 8)):
            call = [sys.executable, str(helpers.PIANO), *map(str, words)]
            with subprocess.Popen(
                call, cwd=self.folder, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            ) as reads:
                reads.stdout.close()
                said = reads.stderr.read().decode('utf-8', 'replace')
            self.assertNotIn('Traceback', said)
            self.assertNotIn('Exception ignored', said)
            self.assertEqual(reads.returncode, 141)
        self.good('check', 'one')

    def test_help(self):
        for words in (('--help',), ('auto', '--help'), ('build', '-h')):
            self.assertIn('piano.py auto   <song>', self.good(*words))
        code, out, _ = run('atuo')
        self.assertEqual(code, 2)
        self.assertIn('piano.py auto   <song>', out)

    def test_a_plan_or_a_wish_of_the_wrong_shape(self):
        """Named, with exit code 2 and nothing written; a file that is no plan is not taken for one without rows."""
        self.good('auto', GREENSLEEVES, 'one', '--preset=3', '--form=own')
        right = self.plan('one')
        self.refused(
            'auto',
            helpers.ROOT / 'examples/neon-cloverleaf/song.json',
            3,
            'x',
            '--plan=one/plan.json',
            says='Greensleeves',
        )
        for change, says in (
            ({'rows': None}, 'list of rows'),
            ({'rows': [1, 2]}, 'row 1'),
            ({'settings': [1]}, 'settings is an object'),
            ({'read': {'tune': 3}}, 'read is'),
            ({'read': ['channel_1']}, 'read is'),
            ({'settings': {**right['settings'], 'hand': ['octave']}}, 'hand'),
            ({'settings': {**right['settings'], 'reasons': 3}}, 'reasons'),
        ):
            (self.folder / 'bad.json').write_text(json.dumps({**right, **change}), encoding='utf-8')
            self.refused('auto', GREENSLEEVES, 3, 'x', '--plan=bad.json', says=says)
            self.refused('build', GREENSLEEVES, 'bad.json', 'x', says=says)
        (self.folder / 'bad.json').write_text('{"wishes": []}', encoding='utf-8')
        self.refused('auto', GREENSLEEVES, 3, 'x', '--plan=bad.json', says='list of rows')
        for wish in (
            {'where': 'bars:2-1', 'quiet': True},
            {'where': 'all', 'tune': None},
            {'where': 'all', 'left': None},
        ):
            (self.folder / 'wish.json').write_text(json.dumps({'wishes': [wish]}), encoding='utf-8')
            self.refused('auto', GREENSLEEVES, 3, 'x', '--wishes=wish.json')
        self.assertFalse((self.folder / 'x').exists())

    def test_a_tune_faster_than_the_hand_is_told(self):
        text = 'title: R\nmeter: 4/4\ntempo: 120\nC | ' + ' '.join(['C5/.125'] * 32) + '\nC | C5/4\n'
        (self.folder / 'fast.txt').write_text(text, encoding='utf-8')
        self.assertIn(
            "strikes faster than this setting's hand at", self.good('auto', 'fast.txt', 1, 'fast', '--form=own')
        )


class Doctor(InAFolder):
    def copy(self):
        copied = self.folder / 'copied' / 'piano-paraphrase'
        shutil.copytree(SKILL, copied, ignore=shutil.ignore_patterns('__pycache__'))
        return copied

    def test_this_copy_is_whole(self):
        self.assertIn('doctor: ok', self.good('doctor'))

    def test_a_damaged_copy_is_told(self):
        copied = self.copy()
        with open(copied / 'piano_paraphrase' / 'rules.py', 'ab') as f:
            f.write(b'\n')
        (copied / 'CREDITS.md').rename(self.folder / 'CREDITS.md')
        code, out, _ = run('doctor', script=copied / 'scripts' / 'piano.py')
        self.assertEqual(code, 1)
        self.assertIn('changed since it was built: piano_paraphrase/rules.py', out)
        self.assertIn('missing: CREDITS.md', out)
        self.assertIn('copy the package folder again', out)

    def test_an_emptied_list_is_told(self):
        copied = self.copy()
        (copied / 'MANIFEST.sha256').write_text('', encoding='utf-8')
        (copied / 'CREDITS.md').rename(self.folder / 'gone.md')
        code, out, err = run('doctor', script=copied / 'scripts/piano.py')
        self.assertEqual(code, 1)
        self.assertIn('CREDITS.md', out + err)

    def test_a_checkout_with_windows_line_ends_is_whole(self):
        copied = self.copy()
        for path in copied.rglob('*'):
            if path.suffix in ('.py', '.md', '.json', '.txt', '.yaml'):
                path.write_bytes(path.read_bytes().replace(b'\n', b'\r\n'))
        code, out, err = run('doctor', script=copied / 'scripts' / 'piano.py')
        self.assertEqual(code, 0, (out, err))


class Render(InAFolder):
    """`render` hands the version to the music-production skill; a stand-in here writes down what it is given."""

    def test_what_the_other_program_is_given(self):
        self.good('auto', GREENSLEEVES, 1, 'out')
        studio, config = self.folder / 'studio.py', self.folder / 'config.json'
        studio.write_text(
            'import json, pathlib, sys\njson.dump(sys.argv[1:], open("given.json", "w"))\n'
            'out = pathlib.Path(sys.argv[sys.argv.index("--output") + 1])\nout.mkdir()\n'
            'for name in ("preview.mp3", "master.wav"):\n    (out / name).write_bytes(b"")\n',
            encoding='utf-8',
        )
        config.write_text('{}', encoding='utf-8')
        said = self.good('render', 'out', f'--studio={studio}', f'--config={config}', '--draft')
        self.assertIn('audio: preview.mp3, master.wav in', said)  # what is there: a draft has no FLAC
        given = json.loads((self.folder / 'given.json').read_text(encoding='utf-8'))
        want = ['render', str(Path('out') / 'song.json'), '--config', str(config)]
        self.assertEqual(given, [*want, '--output', str(Path('out') / 'render'), '--draft'])
        self.refused('render', 'out', '--studio=none.py', f'--config={config}', says='no such file: none.py')

    def test_where_the_other_program_stops_the_version_it_must_have_is_named(self):
        self.good('auto', GREENSLEEVES, 1, 'out')
        studio, config = self.folder / 'studio.py', self.folder / 'config.json'
        studio.write_text('import sys\nsys.exit("the bank is not configured")\n', encoding='utf-8')
        config.write_text('{}', encoding='utf-8')
        code, _, err = run('render', 'out', f'--studio={studio}', f'--config={config}', cwd=self.folder)
        self.assertEqual(code, 1, err)  # the other program's own
        needs = json.loads((ROOT / 'music-skill-plugin.json').read_text(encoding='utf-8'))['needs']['skill']
        self.assertIn(f'music-skill {needs.removeprefix(">=")} or newer', err)


if __name__ == '__main__':
    unittest.main()
