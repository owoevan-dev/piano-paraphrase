"""The versions themselves: what every one of them must keep, at every setting and in many meters."""

import collections
import hashlib
import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers
from helpers import GREENSLEEVES, run

from piano_paraphrase import make, parts, profile, rules
from piano_paraphrase.leadsheet import project
from piano_paraphrase.song import Song, load

MADE = {}


def version(name, setting, seed=1, options=None):
    """(song, plan, arrangement, report) of one of the songs here, made once: `greensleeves`, or the probe tune in a
    meter, with a band where the name says so."""
    key = name, setting, seed, json.dumps(options or {}, sort_keys=True)
    if key not in MADE:
        if name == 'greensleeves':
            song = load(GREENSLEEVES)
        elif name.startswith('band '):
            song = parts.meant(Song(helpers.band_project(name.removeprefix('band '), times=1)))
        else:
            song = Song(project(helpers.lead_sheet(name)))
        level = setting
        if not profile.legacy(setting, options or {}, song, None):
            level = profile.resolve(song, setting, options or {})
        MADE[key] = (song, *rules.make_plan(song, level, seed)[:3])
    return MADE[key]


def tune_of(arr):
    """The tune's notes as the version plays them: {(onset): pitch class}."""
    return {round(e['on'], 3): e['pitch'] % 12 for e in arr['events'] if e['kind'] == 'tune'}


EVERY = [('greensleeves', s) for s in (1, 2, 3, 4, 5)]
EVERY += [(meter, s) for meter, s in zip(helpers.SHEETS, (2, 4, 3, 5, 1))]
EVERY += [('band 4/4', 1), ('band 4/4', 3), ('band 4/4', 5), ('band 3/4', 4), ('band 7/8 = 2+2+3', 2)]


class EveryVersion(unittest.TestCase):
    def test_no_hard_check_finds_a_fault(self):
        for name, setting in EVERY:
            with self.subTest(song=name, setting=setting):
                _, _, _, report = version(name, setting)
                self.assertTrue(report['ok'], {k: v['what'] for k, v in report['hard'].items() if not v['ok']})

    def test_the_tune_is_there_note_for_note(self):
        """Read from the events and the song, not from the plug-in's own check."""
        for name, setting in EVERY:
            with self.subTest(song=name, setting=setting):
                song, plan, arr, _ = version(name, setting)
                played = tune_of(arr)
                at = {b['n']: b['start'] for b in arr['bars']}
                found = 0
                for row in arr['rows']:
                    if not row.get('src'):
                        continue
                    first = song.bars[row['src'] - 1].start
                    last = song.bars[row['src'] - 1 + row['last'] - row['first']].end
                    for n in song.tune:
                        if first <= n.on < last:
                            on = round(at[row['first']] + n.on - first, 3)
                            self.assertEqual(played.get(on), n.pitch % 12, (row['first'], n.on))
                            found += 1
                self.assertGreaterEqual(found, len(song.tune))

    def test_no_hand_holds_more_than_five_keys_or_an_impossible_span(self):
        for name, setting in EVERY:
            _, _, arr, _ = version(name, setting)
            struck = collections.defaultdict(set)
            for e in arr['events']:
                if not e.get('roll') and not e.get('orn'):
                    struck[e['hand'], round(e['on'], 4)].add(e['pitch'])
            for (hand, on), keys in struck.items():
                self.assertLessEqual(len(keys), 5, (name, setting, hand, on))
                self.assertLessEqual(max(keys) - min(keys), 14, (name, setting, hand, on, keys))

    def test_a_chromatic_run_is_not_heaped_up_under_the_pedal(self):
        """Sixteen semitones in a bar, of the tune's own: more than one pulse's pedal may hold."""
        steps = 'C5 C#5 D5 D#5 E5 F5 F#5 G5 G#5 A5 A#5 B5 C6 B5 A#5 A5'.split()
        run = ' '.join(f'{p}/.25' for p in steps)
        text = f'title: T\nmeter: 4/4\ntempo: 60\nC | {run}\nG7 | {run}\nC | C5/4\nF | A4/2 C5/2\n'
        for level in (1, 3, 5):
            plan, _, report, _ = rules.make_plan(Song(project(text)), level, 1)
            self.assertEqual([k for k, v in report['hard'].items() if not v['ok']], [], level)
            self.assertIn('dry', [r.get('pedal') for r in plan['rows']], level)

    def test_the_note_under_a_leading_tone_is_the_chords(self):
        """Under the G sharp of A minor the scale has both B and C, and F and E: over E major one of each rubs."""
        song, plan, _, _ = version('greensleeves', 3)
        for how in ('sixths', 'thirds'):
            rows = [{**row, 'tune': {'set': how, 'octave': 0}} for row in plan['rows']]
            arr, _ = make.arranged(song, {**plan, 'rows': rows})
            raised = {e['group'] for e in arr['events'] if e['kind'] == 'tune' and e['pitch'] % 12 == 8}
            under = []
            for e in arr['events']:
                if e['group'] in raised and e['kind'] == 'inner':
                    chord = next(c for c in arr['chords'] if c['start'] <= e['on'] + 1e-6 < c['end'])
                    if chord['symbol'].startswith('E'):
                        under.append(e['pitch'] % 12 in chord['pcs'])
            self.assertGreater(len(under), 3, how)
            self.assertTrue(all(under), how)

    def test_every_key_is_on_the_piano(self):
        for name, setting in EVERY:
            self.assertTrue(all(21 <= e['pitch'] <= 108 for e in version(name, setting)[2]['events']))

    def test_a_tune_note_let_go_early_is_found(self):
        """The tune's keys let go a tenth of a second after they are struck: the check that the tune sings finds it."""
        from piano_paraphrase.check import check

        bars = ['C | G4/3.5 E5/4.5', 'F | r/4', 'G | D5/4', 'C | C5/4']
        song = Song(project('title: x\nmeter: 4/4\ntempo: 120\n' + '\n'.join(bars)))
        arr, rep = make.arranged(
            song, {'floridness': 5, 'rows': [{'from': 1, 'to': 4, 'tune': 'drive', 'left': 'pillar'}]}
        )
        self.assertTrue(rep['hard']['H1 the tune sings']['ok'], rep['hard']['H1 the tune sings'])
        for e in arr['events']:
            if e['voice'] == 'tune':
                e['hold'] = 0.1
        self.assertFalse(check(arr)['hard']['H1 the tune sings']['ok'])


class Settings(unittest.TestCase):
    def test_a_higher_setting_is_fuller(self):
        count = [len(version('greensleeves', s)[2]['events']) for s in (1, 3, 5)]
        self.assertEqual(count, sorted(count))
        self.assertGreater(count[2], 1.5 * count[0])

    def test_a_higher_floridness_never_plays_fewer_notes(self):
        rates = []
        for floridness in (1, 2, 3, 4, 5):
            arr = version('band 4/4', 3, options={'floridness': str(floridness), 'form': 'own'})[2]
            rates.append(len(arr['events']))
        self.assertEqual(rates, sorted(rates))

    def test_a_floridness_the_hands_can_play_keeps_its_texture(self):
        """Under the difficulty it gives way by half a step at most, whatever a lower one would play."""
        for difficulty, floridness in ((5, 4), (4, 3)):
            asked = {'difficulty': str(difficulty), 'floridness': str(floridness), 'form': 'own'}
            for meter in ('4/4', '6/8'):
                _, plan, _, _ = version(meter, None, options=asked)
                self.assertEqual(plan['settings']['difficulty'], difficulty)
                self.assertGreaterEqual(plan['settings']['floridness'], floridness - 0.5, (meter, difficulty))

    def test_easier_hands(self):
        """The same texture asked of easier hands: fewer keys a second in the busiest hand."""
        busiest = {}
        for difficulty in ('1', '5'):
            arr = version('band 4/4', 4, options={'difficulty': difficulty, 'form': 'own'})[2]
            busiest[difficulty] = len(arr['events'])
        self.assertLess(busiest['1'], busiest['5'])

    def test_the_songs_own_form(self):
        song, _, arr, _ = version('band 4/4', 3, options={'form': 'own'})
        self.assertEqual(len(arr['bars']), len(song.bars))


class PartsOfTheSong(unittest.TestCase):
    """A band's parts are taken into the piano, each note with the part and the notes it came from."""

    def test_notes_name_the_part_they_came_from(self):
        song, _, arr, _ = version('band 4/4', 4)
        notes = {t['id']: {n['id'] for n in t['notes']} for t in song.project['tracks']}
        taken = [e for e in arr['events'] if e.get('src')]
        self.assertGreater(len(taken), len(arr['events']) / 10)
        self.assertGreaterEqual({e['src'] for e in taken}, {'bass', 'drums'})
        for e in taken:
            for note, _ in e.get('match', []):
                self.assertIn(note, notes[e['src']])

    def test_a_bass_held_under_other_chords_is_not_lifted_to_the_tune(self):
        """A bassoon that doubles a C under C, B flat and D flat goes with the tune but for D flat, a semitone from it."""
        home, away = 'C Bb/C@2 | E4/1 G4/1 F4/1 D5/1', 'Db/C | F4/1 Ab4/1 Db5/1 Ab4/1'
        made = project('title: A held bass\nmeter: 4/4\ntempo: 80\nsection: a 8\n' + f'{home}\n{away}\n' * 4)
        held = {'bass': [(b * 4.0, 4.0, 36) for b in range(8)], 'bassoon': [(k * 1.0, 1.0, 48) for k in range(32)]}
        for name, notes in held.items():
            listed = [{'id': f'{name}_{k}', 'on': a, 'duration': d, 'pitch': p} for k, (a, d, p) in enumerate(notes)]
            made['tracks'].append({'id': name, 'role': 'bass' if name == 'bass' else 'harmony', 'notes': listed})
        song = parts.meant(Song(made))
        plan = rules.make_plan(song, profile.resolve(song, 3, {}), 1)[0]
        asked = {'schema': 'parts-1', 'set': {'second': {'part': 'bassoon'}}}
        rows = [
            {**r, 'tune': {'set': 'single', 'octave': 0}, **({'parts': asked} if 'parts' in r else {})}
            for r in plan['rows']
        ]
        arr, _ = make.arranged(song, parts.record(song, {**plan, 'rows': rows}))
        over = [
            next(c['symbol'] for c in arr['chords'] if c['start'] <= e['on'] + 1e-6 < c['end'])
            for e in arr['events']
            if e.get('card') == 'second'
        ]
        self.assertGreater(len(over), 4)
        self.assertEqual(set(over), {'C', 'Bb/C'})

    def test_parts_none_takes_nothing(self):
        events = version('band 4/4', 4, options={'parts': 'none'})[2]['events']
        self.assertEqual([e for e in events if e.get('src')], [])


class Wishes(unittest.TestCase):
    def test_what_two_rows_cannot_keep_gives_way_in_both(self):
        """A draft names such rows one at a time, and the second of two left no plan at all. Every row of the wish has
        it in the final plan, or the report says it gave way there."""
        real, named = rules.draft, []

        def draft(song, level, seed, ps, trials, bans, off, *more):
            stuck = sorted({b[0] for b in bans if b[1] == 'rock'})  # wishing `hold` bans every other figure
            named.extend(stuck[:1])
            return (None, stuck[:1], 0.0) if stuck else real(song, level, seed, ps, trials, bans, off, *more)

        with unittest.mock.patch.object(rules, 'draft', draft):
            wish = {'where': 'section:verse', 'left': 'hold'}
            plan, _, report, _ = rules.make_plan(load(GREENSLEEVES), 2, 1, wishes=[wish])
        self.assertGreater(len(set(named)), 1)
        told = report['asked']['wishes'][0]
        self.assertTrue(any(x.startswith('not taken by this plan in rows ') for x in told['taken']), told)
        for row in told['rows']:
            fig = (plan['rows'][int(row.split()[0]) - 1].get('left') or {}).get('fig')
            self.assertTrue(fig == 'hold' or any(row in x for x in told['taken']), (row, fig, told))

    def test_an_opening_that_quotes_the_song_is_not_taken_for_it(self):
        """An earlier plan's strengths go to the song's phrases in order, whatever was added before, after or between."""
        song = load(GREENSLEEVES)
        phrases = rules.phrases(song, True)
        rows = [{'from': p.first, 'to': p.last, 'energy': 0.1 + k / 20} for k, p in enumerate(phrases)]
        quote = {**rows[-1], 'energy': 0.03}
        for plan in (rows, [quote, *rows], [*rows, quote], [{'insert': 2, 'piece': 'cadenza', 'energy': 0.9}, *rows]):
            self.assertEqual(rules.strengths(phrases, {'rows': plan}), {k: r['energy'] for k, r in enumerate(rows)})
        self.assertEqual(rules.strengths(phrases, None), {})


class TheSameAgain(unittest.TestCase):
    def test_every_run_of_python_gives_the_same_files(self):
        """Python orders sets of words another way in every process, unless it is told how: no file may hang on it."""
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / 'band.json').write_text(json.dumps(helpers.band_project(times=1)), encoding='utf-8')
            sums = {}
            for song in (GREENSLEEVES, folder / 'band.json'):
                for order in ('0', '1', '2'):
                    out = folder / f'{song.stem}-{order}'
                    self.assertEqual(run('auto', song, 3, out, PYTHONHASHSEED=order)[0], 0)
                    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())}
                    self.assertEqual(sums.setdefault(song.stem, files), files, order)

    def test_another_seed_is_another_version(self):
        one, two = (version('greensleeves', 3, seed)[2]['events'] for seed in (1, 2))
        notes = [sorted((round(e['on'], 3), e['pitch']) for e in events) for events in (one, two)]
        self.assertNotEqual(*notes)


if __name__ == '__main__':
    unittest.main()
