"""The score a pianist reads: the page, its marks and its fingers, and that it holds every note where it is played."""

import copy
import re
import sys
import tempfile
import types
import unittest
import unittest.mock
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

from piano_paraphrase import fingering, leadsheet, make, marks, musicxml, notation, parts, profile, rules, score, write
from piano_paraphrase.song import Song, load

SHORT = {'whole': '1', 'half': '2', 'quarter': '4', 'eighth': '8', '16th': '16', '32nd': '32', None: 'bar'}


def bars(n=4, num=4, den=4, groups=None):
    length = 4.0 * num / den
    more = {'groups': groups} if groups else {}
    return [{'n': k + 1, 'start': k * length, 'length': length, 'num': num, 'den': den, **more} for k in range(n)]


def arrangement(right=(), left=(), n=4, num=4, den=4, groups=None, tempo=100, rows=None, pedal=()):
    """An arrangement of given strokes: (onset, length, pitch or pitches, {more fields})."""
    bs = bars(n, num, den, groups)
    end = bs[-1]['start'] + bs[-1]['length']
    rows = rows or [{'n': 0, 'section': 'A', 'first': 1, 'last': n, 'start': 0.0, 'end': end}]
    events = []
    for hand, given in (('R', right), ('L', left)):
        for k, (on, dur, pitch, *extra) in enumerate(given):
            for p in pitch if isinstance(pitch, (tuple, list)) else (pitch,):
                event = {
                    'on': float(on),
                    'dur': float(dur),
                    'pitch': p,
                    'hand': hand,
                    'kind': 'tune' if hand == 'R' else 'bass1',
                    'voice': hand,
                    'group': (hand, k),
                    'row': next(r['n'] for r in rows if r['start'] - 1e-6 <= on < r['end'] - 1e-6),
                    'vel': 80,
                    'ms': 0.0,
                    'hold': float(dur) * 60 / tempo * 0.95,
                }
                events.append({**event, **(extra[0] if extra else {})})
    return {
        'title': 'Probe',
        'bars': bs,
        'rows': rows,
        'events': events,
        'tempo': [[0.0, float(tempo)]],
        'pedal': list(pedal),
        'chords': [],
    }


def line(count, gap, pitch=lambda k: 60 + k % 5, length=1.0, **more):
    """So many strokes, one every `gap` beats."""
    return [(k * gap, gap * length, pitch(k), more) for k in range(count)]


def places(arr, hand='R'):
    """The strokes' written places, in beats."""
    return [float(s.on) for s in notation.page(arr)['strokes'][hand]]


def on_page(arr, staff):
    """{pitch: (on, end, voice)} of what a staff writes, a tied note once, in beats from the start (a pitch once)."""
    p = notation.page(arr)
    out, open_ = {}, {}
    for (i, st), made in sorted(p['staves'].items()):
        if st != staff:
            continue
        for number, values in made:
            for v in values:
                if v.rest or v.hidden:
                    continue
                on, end = float(p['bars'][i].start + v.at), float(p['bars'][i].start + v.end)
                for n in v.notes:
                    if v.tie_in and (n[0], number) in open_:
                        out[n[0]] = (out[n[0]][0], end, number)
                    else:
                        out[n[0]] = (on, end, number)
                    if v.tie_out:
                        open_[n[0], number] = True
    return out


def first_voice(arr, staff=1, bar=0):
    return notation.page(arr)['staves'][bar, staff][0][1]


def shown(values):
    """A voice's values as words: r for a rest, the type with its dots, (3) for a triplet's, ~ for a tie."""
    out = []
    for v in values:
        if not v.hidden:
            tuplet = f'({v.tuplet[0]})' if v.tuplet else ''
            out.append(('r' if v.rest else '') + SHORT[v.type] + '.' * v.dots + tuplet + ('~' if v.tie_out else ''))
    return ' '.join(out)


class Grid(unittest.TestCase):
    """Every note stands at the plainest place a reader can give it, at most an eighth of a beat from where it is
    played."""

    def test_a_lone_note_off_its_place_is_not_a_rhythm(self):
        free = arrangement([(0, 0.8, 72), (0.875, 1, 74), (2.4, 0.5, 76), (3.2, 0.5, 77)])
        self.assertEqual(places(free), [0, 1, 2.5, 3.25])
        taken = arrangement([(0, 0.8, 72), (0.875, 0.1, 74), (1, 1, 76)])
        self.assertEqual(places(taken), [0, 0.75, 1])

    def test_rows_of_quick_notes_keep_their_own_value(self):
        for parts_of_a_beat in (8, 6):
            run = arrangement(line(parts_of_a_beat, 1 / parts_of_a_beat, lambda k: 60 + k, kind='run'))
            self.assertEqual(places(run), [float(F(k, parts_of_a_beat)) for k in range(parts_of_a_beat)])
        triplet = arrangement([(0, 0.3, 60), (1 / 3, 0.3, 62), (2 / 3, 0.3, 64), (1, 1, 65)])
        self.assertEqual(places(triplet), [float(F(k, 3)) for k in range(3)] + [1])

    def test_no_two_strokes_of_a_hand_share_a_place(self):
        for a in (0.8, 0.85, 0.9):
            got = places(arrangement([(0, 0.5, 60), (a, 0.1, 62), (1.05, 0.5, 64), (1.2, 0.4, 65)]))
            self.assertEqual((len(set(got)), got), (4, sorted(got)), a)

    def test_what_the_hands_play_apart_stands_apart(self):
        """A run in thirty-seconds that passes from hand to hand: each stroke at its own place, none of two at one."""
        run = lambda *notes: [(on, 0.125, p, {'kind': 'run'}) for on, p in notes]
        arr = arrangement(run((0.625, 53), (0.875, 55)), run((0.5, 48), (0.75, 50)))
        self.assertEqual((places(arr, 'R'), places(arr, 'L')), ([0.625, 0.875], [0.5, 0.75]))

    def test_a_stroke_near_the_beat_is_not_written_on_the_other_hands_beat(self):
        arr = arrangement([(0, 0.8, 72), (0.875, 0.1, 74)], [(1, 1, 48)])
        self.assertLess(places(arr, 'R')[1], 1)

    def test_what_both_hands_strike_together_stands_together(self):
        left = line(5, 1 / 6, lambda k: 40 + k, kind='run') + [(0.84, 0.5, 47)]
        strokes = notation.page(arrangement([(0, 0.8, 72), (0.84, 1, 74)], left))['strokes']
        self.assertEqual(strokes['R'][1].on, strokes['L'][5].on)


class Voices(unittest.TestCase):
    """The values a bar is made of."""

    def test_the_beat_can_be_seen(self):
        for strokes, words in (
            ([(0, 1.5, 72), (1.5, 2.5, 74)], '4. 8~ 2'),
            ([(0, 0.5, 72), (0.5, 1, 74), (1.5, 0.5, 76), (2, 2, 77)], '8 4 8 2'),
            ([(1, 1, 72)], 'r4 4 r2'),
        ):
            self.assertEqual(shown(first_voice(arrangement(strokes))), words)
        self.assertEqual(shown(first_voice(arrangement([(0, 4, 72)]), bar=1)), 'r1')
        six = arrangement([(0, 1.5, 72), (1.5, 1.5, 74)], num=6, den=8, groups=[3, 3])
        self.assertEqual(shown(first_voice(six)), '4. 4.')

    def test_triplets(self):
        values = first_voice(arrangement([(0, 0.3, 60), (1 / 3, 0.3, 62), (2 / 3, 0.3, 64), (1, 3, 65)]))
        self.assertEqual(shown(values), '8(3) 8(3) 8(3) 2.')
        self.assertEqual([v.bracket for v in values], ['start', None, 'stop', None])

    def test_a_triplet_in_one_half_of_a_beat(self):
        """Beside two or four plain notes in the other half, which stay what they are."""
        three, two, four = (0, 1 / 6, 1 / 3), (0, 0.25), (0, 0.125, 0.25, 0.375)
        for first, second, words in (
            (three, two, '16(3) 16(3) 16(3) 16 16'),
            (two, three, '16 16 16(3) 16(3) 16(3)'),
            (three, four, '16(3) 16(3) 16(3) 32 32 32 32'),
        ):
            ons = [*first, *(0.5 + x for x in second), 1]
            strokes = [(a, b - a, 60 + k) for k, (a, b) in enumerate(zip(ons, ons[1:]))] + [(1, 3, 72)]
            values = first_voice(arrangement(strokes))
            self.assertEqual(shown(values), words + ' 2.')
            self.assertEqual([v.at for v in values], [F(x).limit_denominator(48) for x in ons])

    def test_a_held_tune_over_the_hands_other_notes_is_two_voices(self):
        arr = arrangement([(0, 3.9, 76)] + [(k, 0.9, 64, {'kind': 'again'}) for k in (1, 2, 3)])
        made = notation.page(arr)['staves'][0, 1]
        self.assertEqual([{v.stem for v in values} for _, values in made], [{'up'}, {'down'}])

    def test_nothing_is_written_into_a_silence(self):
        """Where nothing sounds (no key down, the pedal up) the page rests: the left hand's last note is a quarter."""
        arr = arrangement([(0, 2, 72), (4, 1, 74)], [(0, 1, 48), (2, 1, 50), (4, 1, 52)], n=2)
        self.assertEqual(on_page(arr, 2)[50][:2], (2.0, 3.0))

    def test_nothing_is_written_into_a_short_silence(self):
        """A third of a beat where nothing sounds, less than half a beat after the left hand's note lets go: the page
        rests there, the note is not written on to the next one."""
        arr = arrangement([(0, 2, 72), (4, 1, 74)], [(0, 1, 48), (2, 1.5, 50), (3.75, 0.25, 52), (4, 1, 53)], n=2)
        self.assertLessEqual(on_page(arr, 2)[50][1], 3.5)

    def test_an_octave_let_go_under_its_tune_note_is_a_value_of_its_own(self):
        arr = arrangement([(0, 1.5, 83), (0, 0.5, 71, {'kind': 'octave'}), (2, 1, 84)], n=1)
        got = on_page(arr, 1)
        self.assertLess(got[71][1], got[83][1])
        self.assertNotEqual(got[71][2], got[83][2])

    def test_a_note_let_go_before_the_bar_line_is_not_tied_over_it(self):
        right = [(3.5, 2.0, 90), (3.5, 0.5, 81, {'kind': 'inner'}), (5.5, 1, 88)]
        got = on_page(arrangement(right, [(0, 4, 48), (4, 4, 50)], n=2), 1)
        self.assertEqual((got[90][:2], got[81][:2]), ((3.5, 5.5), (3.5, 4.0)))

    def test_a_note_let_go_inside_the_bar_is_not_written_as_long_as_the_rest_of_its_stroke(self):
        """Struck together, one key held and the other up early, the pedal changed on the next beat: the MIDI file sounds
        the other one beat, and so long it is written, under a tune note as in a chord without the tune."""
        pedal = [(0.0, 127), (1.0, 0), (1.1, 127), (4.0, 0)]
        under = [(0, 3, 84), (0, 3, 72, {'hold': 0.3, 'kind': 'inner'}), (3, 1, 83)]
        got = on_page(arrangement(under, [(0, 1, 48), (1, 3, 52)], n=1, pedal=pedal), 1)
        self.assertEqual((got[84][:2], got[72][:2]), ((0.0, 3.0), (0.0, 1.0)))
        low = [(0, 4, 44, {'hold': 2.3}), (0, 4, 32, {'hold': 0.3})]
        got = on_page(arrangement(line(4, 1, lambda k: 72 + k), low, n=1, pedal=pedal), 2)
        self.assertEqual((got[44][:2], got[32][:2]), ((0.0, 4.0), (0.0, 1.0)))

    def test_notes_let_go_at_different_times_do_not_share_a_value(self):
        """Two voices a staff: the octave let go at once has the second, and a note let go a beat after it stays with the
        tune note, or the octave would be written as long as that one sounds."""
        right = [(0, 3, 84), (0, 3, 76, {'hold': 0.9, 'kind': 'inner'}), (0, 0.5, 72, {'kind': 'octave'}), (3, 1, 83)]
        got = on_page(arrangement(right, line(4, 1, lambda k: 48 + k), n=1), 1)
        self.assertEqual((got[84], got[76], got[72]), ((0.0, 3.0, 1), (0.0, 3.0, 1), (0.0, 0.5, 2)))

    def test_a_tied_note_ends_where_it_stops_sounding(self):
        """A tune note of six beats before a rest of two, a bass going on: tied over the bar line as far as it
        sounds, not to the tune's next note."""
        # its key held the whole six beats (at 100 a minute): the MIDI file sounds it to beat 8
        tune = [(2, 6, 76, {'hold': 3.6}), (10, 1, 79)]
        got = on_page(arrangement(tune, [(0, 4, 48), (4, 4, 50), (8, 4, 52)], n=3), 1)
        self.assertEqual(got[76][:2], (2.0, 8.0))

    def test_a_tied_note_is_not_written_on_to_a_note_just_after_its_sound(self):
        """The tune note sounds to beat 8 and its next note comes half a beat later: tied to beat 8, not to the next."""
        tune = [(2, 6, 76, {'hold': 3.6}), (8.5, 1.5, 79)]
        got = on_page(arrangement(tune, [(0, 4, 48), (4, 4, 50), (8, 4, 52)], n=3), 1)
        self.assertEqual(got[76][:2], (2.0, 8.0))

    def test_a_note_is_tied_only_as_far_as_its_key_is_held(self):
        """A tune note written six beats long whose key the MIDI file lets go after two (at 100 a minute, the pedal
        up): not tied over the bar line."""
        tune = [(2, 6, 76, {'hold': 1.2}), (10, 1, 79)]
        got = on_page(arrangement(tune, [(0, 4, 48), (4, 4, 50), (8, 4, 52)], n=3), 1)
        self.assertEqual(got[76][:2], (2.0, 4.0))

    def test_a_chord_is_tied_as_far_as_its_tune_sounds(self):
        """A tune note and a note under it struck together, the tune let go first (a beat and a half after, the other
        three eighths later): the tune not tied past where it stops sounding."""
        right = [(3, 3, 76, {'hold': 0.9}), (3, 3, 72, {'hold': 1.125, 'kind': 'inner'}), (10, 1, 79)]
        got = on_page(arrangement(right, [(0, 4, 48), (4, 4, 50), (8, 4, 52)], n=3), 1)
        self.assertLessEqual(got[76][1], 4.75)

    def test_a_value_inside_its_bar_is_written_as_long_as_it_sounds(self):
        """A tune note of a whole bar whose key goes up after half a beat, the pedal lifted on the second beat: the MIDI
        file sounds it one beat, and so long it is written."""
        tune = [(0, 4, 76, {'hold': 0.3}), (4, 4, 79)]
        pedal = [(0.1, 127), (1.0, 0), (1.1, 127), (8.0, 0)]
        got = on_page(arrangement(tune, [(0, 4, 48), (4, 4, 50)], n=2, pedal=pedal), 1)
        self.assertEqual(got[76][:2], (0.0, 1.0))

    def test_a_key_is_not_held_into_the_page_pedal_that_goes_down_again(self):
        """A bass note whose key goes up early under the pedal, changed on the next beat: written past the change, the
        page's pedal would hold it to the bar's end; it is let go at the change, where it stops sounding."""
        left = [(4, 1.5, 48, {'hold': 0.2}), (5.5, 0.5, 50), (6, 2, 52)]
        pedal = [(0.0, 127), (5.0, 0), (5.1, 127), (8.0, 0)]
        got = on_page(arrangement(line(8, 1, lambda k: 72), left, n=2, pedal=pedal), 2)
        self.assertEqual(got[48][:2], (4.0, 5.0))

    def test_every_voice_fills_its_bar(self):
        for right in (
            [(0.25, 0.25, 60), (3.75, 0.25, 62)],
            [(0, 0.2, 60), (2.5, 2.5, 64)],
            [(1 / 3, 0.3, 60), (2.75, 1.5, 67)],
        ):
            arr = arrangement(right)
            page = notation.page(arr)
            self.assertEqual(notation.faults(arr, page), [])
            for (bar, _), made in page['staves'].items():
                for _, values in made:
                    self.assertEqual(sum((v.end - v.at for v in values), F(0)), page['bars'][bar].length)


class Keys(unittest.TestCase):
    """Signatures and the names of the notes."""

    def test_signatures(self):
        for tonic, fifths in ((0, 0), (7, 1), (5, -1), (2, 2), (10, -2), (9, 3), (3, -3), (4, 4), (8, -4)):
            scale = [60 + tonic + d for d in (0, 2, 4, 5, 7, 9, 11, 12)]
            keys = scale + scale[::-1] + scale + scale[::-1]
            page = notation.page(arrangement(line(len(keys), 0.5, lambda k: keys[k])))
            self.assertEqual(page['signatures'][0], fifths, tonic)

    def test_what_the_hands_add_does_not_change_a_song_s_signature(self):
        """A florid left hand full of a song's one raised note, and a plain one without it, stand under one signature; bars
        that are not the song's take the signature of those beside them."""
        tune = line(24, 1, lambda k: (69, 71, 73, 74, 76, 78)[k % 6])  # A major without its G sharp
        rows = [
            {'n': 0, 'section': 'A', 'first': 1, 'last': 6, 'start': 0.0, 'end': 24.0},
            {'n': 1, 'section': 'end', 'first': 7, 'last': 8, 'start': 24.0, 'end': 32.0, 'insert': 2},
        ]
        chord = {'symbol': 'E', 'start': 8.0, 'end': 12.0, 'bass': 4, 'pcs': [4, 8, 11]}
        added = [(24 + k, 1, 61 + k % 7, {'kind': 'inner'}) for k in range(8)]
        found = []
        for left in ([], line(48, 0.5, lambda k: 44 + 12 * (k % 2)), line(48, 0.5, lambda k: 43 + 12 * (k % 2))):
            arr = {**arrangement(tune + added, left, n=8, rows=rows), 'chords': [chord]}
            found.append(notation.page(arr)['signatures'])
        self.assertEqual(found, [[3] * 8] * 3)

    def test_a_song_comes_back_to_its_own_signature(self):
        """Eight bars of D major, five in B flat, and an end that one sharp and two sharps suit alike."""
        d_major, b_flat = (62, 64, 66, 67, 69, 71, 73, 74), (70, 72, 74, 75, 77, 79, 81, 82)
        either = (62, 64, 66, 67, 69, 71, 72, 73)  # D major with its C raised once and plain once
        keys = [*d_major * 8, *b_flat * 5, *either * 4]
        rows = [
            {'n': 0, 'section': 'A', 'first': 1, 'last': 8, 'start': 0.0, 'end': 32.0},
            {'n': 1, 'section': 'B', 'first': 9, 'last': 13, 'start': 32.0, 'end': 52.0},
            {'n': 2, 'section': 'A2', 'first': 14, 'last': 17, 'start': 52.0, 'end': 68.0},
        ]
        arr = arrangement(line(len(keys), 0.5, lambda k: keys[k]), n=17, rows=rows)
        self.assertEqual(notation.page(arr)['signatures'], [2] * 8 + [-2] * 5 + [2] * 4)

    def test_two_signatures_that_suit_alike_take_the_one_the_song_has_elsewhere(self):
        """A chorus without its leading tone, a bridge in another key, and the chorus again with that tone in it."""
        a_major, c_major = (69, 71, 73, 74, 76, 78, 80, 81), (72, 74, 76, 77, 79, 81, 83, 84)
        without = (69, 71, 73, 74, 76, 78, 76, 74)
        keys = [*without * 8, *c_major * 8, *a_major * 4]
        rows = [
            {'n': 0, 'section': 'chorus', 'first': 1, 'last': 8, 'start': 0.0, 'end': 32.0},
            {'n': 1, 'section': 'bridge', 'first': 9, 'last': 16, 'start': 32.0, 'end': 64.0},
            {'n': 2, 'section': 'chorus2', 'first': 17, 'last': 20, 'start': 64.0, 'end': 80.0},
        ]
        arr = arrangement(line(len(keys), 0.5, lambda k: keys[k]), n=20, rows=rows)
        self.assertEqual(notation.page(arr)['signatures'], [3] * 8 + [0] * 8 + [3] * 4)

    def test_a_leading_tone_is_raised_and_a_note_falling_is_lowered(self):
        white = [60, 62, 64, 65, 67, 69, 71, 72] * 3
        for pitch, name in ((66, ('F', 1)), (68, ('A', -1))):
            keys = white + [pitch, 67]
            page = notation.page(arrangement(line(len(keys), 0.5, lambda k: keys[k])))
            found = next(v for v in page['staves'][3, 1][0][1])
            self.assertEqual(found.names[pitch][:2], name)

    def test_very_high_notes_go_under_an_octave_line(self):
        arr = arrangement(line(32, 0.5, lambda k: 100 + k % 5))
        self.assertEqual(notation.page(arr)['clefs'][1][0][2:], ('G', 1))
        text = score.musicxml(arr)
        counts = (text.count('<octave-shift type="down"'), text.count('<octave-shift type="stop"'))
        self.assertEqual(counts, (1, 1))

    def test_threes_are_printed_plain_and_read_back_whole(self):
        text = score.musicxml(arrangement(line(16, 1.5), num=12, den=8, groups=[3, 3, 3, 3]))
        self.assertIn('<beats>12</beats><beat-type>8</beat-type>', text)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'a.musicxml'
            path.write_text(text, encoding='utf-8')
            got, _ = musicxml.read(path)
        self.assertEqual(got['clock']['groups'], {'12/8': '3+3+3+3'})


class Marks(unittest.TestCase):
    """What the marks say is what the version plays."""

    def directions(self, arr, what):
        page = notation.page(arr)
        marks.put(arr, page)
        self.assertEqual(marks.faults(page), [])
        found = sorted(page['directions'], key=lambda d: (d[0], d[1], d[2]))
        return [(i + 1, float(at), re.search(what, x).group(1)) for i, at, _, x in found if re.search(what, x)]

    def rows(self, *given):
        """Phrases of two bars each: (velocity of the first bar, of the second, the plan's shape)."""
        rows, right = [], []
        for k, (first, second, shape) in enumerate(given):
            start = 8.0 * k
            rows.append({'n': k, 'section': 'A', 'first': 2 * k + 1, 'last': 2 * k + 2, 'start': start})
            rows[-1].update(end=start + 8, dyn={'shape': shape})
            for j, velocity in enumerate((first, second)):
                right += [(start + 4 * j + b, 1, 60 + b, {'vel': velocity}) for b in range(4)]
        return arrangement(right, n=2 * len(given), rows=rows)

    def test_a_dynamic_where_the_loudness_is_another(self):
        arr = self.rows((62, 64, 'arch'), (64, 66, 'arch'), (96, 98, 'arch'), (50, 50, 'arch'))
        got = self.directions(arr, r'<(pp|p|mp|mf|f|ff)/>')
        self.assertEqual(got, [(1, 0.0, 'mp'), (5, 0.0, 'f'), (7, 0.0, 'p')])

    def test_a_hairpin_where_it_leads_somewhere_or_the_plan_means_it(self):
        for given, hairpins in (
            (((60, 70, 'arch'), (62, 64, 'arch')), []),  # every phrase rises a little: nothing to write
            (((60, 70, 'arch'), (96, 96, 'arch')), ['crescendo']),
            (((70, 64, 'fade'), (68, 68, 'arch')), ['diminuendo']),
        ):
            got = self.directions(self.rows(*given), r'wedge type="(crescendo|diminuendo)')
            self.assertEqual([what for _, _, what in got], hairpins)

    def test_the_pedal_line_is_the_pedals(self):
        pedal = [[0.0, 127], [3.9, 0], [4.0, 127], [7.9, 0], [8.0, 127], [10.0, 0], [12.0, 127], [15.5, 0]]
        got = self.directions(arrangement(line(16, 1, lambda k: 60), pedal=pedal), r'pedal type="(\w+)')
        there = [(1, 0, 'start'), (2, 0, 'change'), (3, 0, 'change'), (3, 2, 'stop'), (4, 0, 'start'), (4, 3.5, 'stop')]
        self.assertEqual(got, there)

    def test_a_press_and_a_lift_on_one_place_end_the_press(self):
        """A short press whose lift falls on its own sixteenth draws nothing, and the next press is a line of its own,
        not one drawn on from the short press."""
        pedal = [[0.0, 127], [1.0, 0], [1.6452, 127], [1.86, 0], [2.1448, 127], [3.5, 0]]
        got = self.directions(arrangement(line(16, 1, lambda k: 60), pedal=pedal), r'pedal type="(\w+)')
        self.assertEqual(got, [(1, 0, 'start'), (1, 1, 'stop'), (1, 2.25, 'start'), (1, 3.5, 'stop')])

    def test_a_tempo_the_song_keeps_through_a_phrase_is_written(self):
        """The song goes from 92 to 96 at its second phrase and keeps it: 96 is written, though under the tempo's step for
        a mark. Where the song states 92 throughout, the second phrase played at 96 (its own playing) has none."""
        rows = [
            {'n': 0, 'section': 'A', 'first': 1, 'last': 2, 'start': 0.0, 'end': 8.0},
            {'n': 1, 'section': 'A', 'first': 3, 'last': 4, 'start': 8.0, 'end': 16.0},
        ]
        arr = arrangement(line(16, 1, lambda k: 60), rows=rows)
        arr['tempo'] = [[0.0, 92.0], [8.0, 96.0]]
        for said, marked in (([(0.0, 92), (8.0, 96)], ['92', '96']), ([(0.0, 92)], ['92'])):
            page = notation.page(arr)
            marks.put(arr, page, said)
            got = [
                re.search(r'<per-minute>(\d+)', x).group(1) for _, _, _, x in page['directions'] if 'per-minute' in x
            ]
            self.assertEqual(got, marked, said)

    def test_a_tempo_the_plan_sets_is_written_as_the_plans(self):
        """The song states 96, 92, 88 and 92: a version its plan sets at 90 all through is marked 90 alone, though 92 and
        88 lie near it, and one at 0.98 of the song at 0.98 of each. A plan that leaves the tempo to the song has the
        song's own."""
        text = 'title: Steady\nmeter: 4/4\ntempo: 96\n'
        for name, tempo in (('a', None), ('b', 92), ('c', 88), ('d', 92)):
            text += (f'tempo: {tempo}\n' if tempo else '') + f'section: {name} 8\n' + '\n'.join(helpers.SHEETS['4/4'])
            text += '\n'
        song = Song(leadsheet.project(text))
        plan, _, _, _ = rules.make_plan(song, 1, 1)
        for time, marked in (
            (None, ['96', '92', '88', '92']),
            ({'bpm': 90}, ['90']),
            ({'tempo': 0.98}, ['94', '90', '86', '90']),
        ):
            given = copy.deepcopy(plan)
            for r in given['rows'] if time else ():
                r['time'] = dict(time)
            arr, report = make.arranged(song, given)
            page = write.files(arr, song.project, given, report)['arrangement.musicxml'].decode('utf-8')
            self.assertEqual(re.findall(r'<per-minute>(\d+)</per-minute>', page), marked, time)

    def test_a_tempo_the_plan_sets_for_bars_of_its_own_is_written(self):
        """Two rows added after a song at 92, at 90 or at 0.98 of the song: the page marks the tempo they are played at,
        however near it lies, and once; left to the song they go on at 92, unmarked."""
        song = Song(leadsheet.project(helpers.lead_sheet('4/4', 92)))
        plan, _, _, _ = rules.make_plan(song, 1, 1)
        for time, marked in (({}, ['92']), ({'bpm': 90}, ['92', '90']), ({'tempo': 0.98}, ['92', '90'])):
            given = copy.deepcopy(plan)
            given['rows'] = [r for r in given['rows'] if 'from' in r]
            for r in given['rows']:
                r.pop('time', None)
            for piece in ('vamp', 'last_chords'):
                added = {'insert': 1, 'piece': piece, 'energy': 0.6, 'chords': 'C'}
                given['rows'].append({**added, 'time': {'feel': 'steady', **time}})
            arr, report = make.arranged(song, given)
            page = write.files(arr, song.project, given, report)['arrangement.musicxml'].decode('utf-8')
            self.assertEqual(re.findall(r'<per-minute>(\d+)</per-minute>', page), marked, time)
            played = [next(v for t, v in reversed(arr['tempo']) if t <= r['start'] + 1e-6) for r in arr['rows'][-2:]]
            self.assertEqual([f'{v:.0f}' for v in played], marked[-1:] * 2, time)

    def test_a_slur_binds_the_tune_between_two_breaths(self):
        tune = [(0, 1, 60), (1, 1, 62), (2, 1, 64), (3, 0.4, 65), (5, 1, 67), (6, 1, 65), (7, 1, 64), (8, 2, 62)]
        arr = arrangement(tune)
        page = notation.page(arr)
        marks.put(arr, page)
        found = []
        for bar in range(4):
            for _, values in page['staves'][bar, 1]:
                found += [(float(page['bars'][bar].start + v.at), k) for v in values for k, _ in v.slurs]
        self.assertEqual(found, [(0.0, 'start'), (3.0, 'stop'), (5.0, 'start'), (8.0, 'stop')])


MAJOR, HARMONIC, NATURAL = (0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 11), (0, 2, 3, 5, 7, 8, 10)
# two octaves up from the lowest key, as method books print them: steps, signature, right hand, left hand
SCALES = (
    (60, MAJOR, 0, '123123412312345', '543213214321321'),
    (65, MAJOR, -1, '123412312341234', '543213214321321'),
    (70, MAJOR, -2, '412312341231234', '321432132143213'),
    (69, HARMONIC, 0, '123123412312345', '543213214321321'),
    (69, NATURAL, 0, '123123412312345', '543213214321321'),
    (66, HARMONIC, 3, '341231234123123', '432132143213214'),
)
CHORDS = (
    ((60, 64, 67), 'R', '135'),
    ((48, 52, 55), 'L', '531'),
    ((60, 72), 'R', '15'),
    ((36, 48), 'L', '51'),
    ((60, 64, 67, 72), 'R', '1235'),
)
STEPS = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
# of ten of Burgmüller's 25 Études faciles: the signature, and quarters a minute near the file's mark
PIECES = {
    '02': (0, 152),
    '04': (0, 120),
    '05': (-1, 100),
    '06': (0, 120),
    '08': (-1, 100),
    '16': (-2, 120),
    '09': (0, 150),
    '10': (2, 120),
    '11': (0, 130),
    '15': (-3, 150),
}


def played(tokens, unit):
    """[(seconds, [(pitch, seconds)], {pitch: printed finger})] of a line of tests/data/burgmuller.txt."""
    at, length, got, tied = 0.0, 4.0, [], False
    for token in tokens:
        if token[0] == '|':
            length = float(token[1:])
            continue
        notes = []
        for name in token.rstrip('~').split('+') if token != 'r' else []:
            step, sign, octave, finger = re.fullmatch(r'([a-g])([#b]?)(\d)(?:-(\d))?', name).groups()
            pitch = STEPS[step] + {'#': 1, 'b': -1, '': 0}[sign] + 12 * (int(octave) + 1)
            notes.append((pitch, int(finger or 0)))
        for chord in [notes] if len(notes) <= 4 else [[n] for n in notes]:
            again = chord and tied and got and {p for p, _ in chord} == {p for p, _ in got[-1][1]}
            if chord and not again:
                sounds = [(p, length * unit - 0.02) for p, _ in chord]
                got.append((at, sounds, {p: f for p, f in chord if f}))
            tied = token.endswith('~')
            at += length * unit
    return got


class Fingers(unittest.TestCase):
    """Where a number is another's, it is the method books' or the edition's."""

    def line(self, pitches, hand, fifths):
        strokes = [(k * 0.25, [(p, 0.24)]) for k, p in enumerate(pitches)]
        known = fingering.habits([[p] for p in pitches], hand, [fifths] * len(pitches))
        return ''.join(str(next(iter(f.values()))) for f in fingering.fingers(strokes, hand, 12, known))

    def chord(self, keys, hand):
        got = fingering.fingers([(0.0, [(k, 1.0) for k in keys])], hand)[0]
        return ''.join(str(finger) for _, finger in sorted(got.items()))

    def test_scales_as_the_method_books_have_them(self):
        for low, steps, fifths, right, left in SCALES:
            scale = [low + 12 * octave + d for octave in (0, 1) for d in steps] + [low + 24]
            self.assertEqual(self.line(scale, 'R', fifths), right, (low, steps))
            self.assertEqual(self.line([p - 24 for p in scale], 'L', fifths), left, (low, steps))

    def test_chords_and_octaves(self):
        self.assertEqual([self.chord(keys, hand) for keys, hand, _ in CHORDS], [want for _, _, want in CHORDS])
        for keys in ((60, 62, 64, 65, 67), (58, 63, 67, 70), (60, 61, 70)):
            got = self.chord(keys, 'R')
            self.assertEqual(got, ''.join(sorted(got)), keys)  # no finger crosses another in a chord

    def test_a_held_key_keeps_its_finger(self):
        strokes = [(0.0, [(60, 4.0)])] + [(0.5 * k, [(p, 0.45)]) for k, p in enumerate((64, 65, 67, 65), 1)]
        got = fingering.fingers(strokes, 'R')
        self.assertEqual(got[0][60], 1)
        self.assertTrue(all(finger > 1 for stroke in got[1:] for finger in stroke.values()), got)

    def test_as_many_printed_fingers_as_published_models_give(self):
        """Ten of Burgmüller's études: the best model Nakamura, Saito and Yoshii (2020) measured agrees with 64.5 % of
        fingers, on other pieces, and two pianists with 71 %."""
        same = total = 0
        for text in (Path(__file__).with_name('data') / 'burgmuller.txt').read_text(encoding='utf-8').splitlines():
            if text.startswith('#'):
                continue
            who, _, body = text.split(' ', 2)
            fifths, tempo = PIECES[who[:2]]
            hand, strokes = who[2], played(body.split(), 15 / tempo)
            lines = [[p for p, _ in sounds] for _, sounds, _ in strokes]
            known = fingering.habits(lines, hand, [fifths] * len(lines))
            mine = fingering.fingers([(at, sounds) for at, sounds, _ in strokes], hand, 12, known)
            for ours, (_, sounds, printed) in zip(mine, strokes):
                fingers = [printed[p] for p, _ in sorted(sounds) if p in printed]
                # a chord numbered from its top, or two keys on one finger, is the typesetting's slip
                if len(sounds) > 1 and fingers != sorted(set(fingers), reverse=hand == 'L'):
                    continue
                total += len(printed)
                same += sum(ours[p] == finger for p, finger in printed.items())
        self.assertGreater(total, 500)
        self.assertGreaterEqual(same / total, 0.645, f'{same} of {total}')

    def test_what_is_printed(self):
        tune = [(0, 1, 60), (1, 1, 60), (2, 1, 67), (3, 1, 67), (4, 1, 69), (5, 1, 69), (6, 2, 67)]
        left = [(2 * k, 1, 36) for k in range(8)] + [(2 * k + 1, 1, (55, 60, 64)) for k in range(8)]
        arr = arrangement(tune, sorted(left, key=lambda x: x[0]))
        none, key, every = (score.musicxml(arr, how).count('<fingering>') for how in ('none', 'key', 'all'))
        self.assertEqual((none, every), (0, len(arr['events'])))
        self.assertTrue(1 <= key <= len(arr['events']) / 3, key)


def written(text):
    """[(staff, onset in beats, MIDI pitch, whether an ornament may have moved it)] of the notes struck in a score's
    text, read without the plug-in's own model of the page."""
    out, led, before = [], False, False
    for e, el in zip(score._elements(text), ET.fromstring(text.split('\n', 2)[2]).iter('note')):
        if el.find('chord') is None:
            led = e[7] or el.find('notations/ornaments') is not None or before
        before = e[7]
        if e[4] is not None and 'stop' not in e[8]:
            step, alter, octave = e[4]
            out.append((int(e[2]), float(e[5]), 12 * (octave + 1) + 'C D EF G A B'.index(step) + alter, led))
    return out


class WholeVersions(unittest.TestCase):
    """The promise of the page, read from the file a user opens."""

    @classmethod
    def setUpClass(cls):
        cls.versions = {}
        for setting in (1, 3, 5):
            cls.versions['greensleeves', setting] = rules.make_plan(load(helpers.GREENSLEEVES), setting, 1)[1]
        for meter, setting in (('4/4', 4), ('7/8 = 2+2+3', 3), ('6/8', 5)):
            song = parts.meant(Song(helpers.band_project(meter, times=1)))
            level = profile.resolve(song, setting, {})
            cls.versions[meter, setting] = rules.make_plan(song, level, 1)[1]

    def test_every_note_once_where_it_is_played(self):
        for name, arr in self.versions.items():
            before = copy.deepcopy(arr)
            text = score.musicxml(arr)
            self.assertEqual(arr, before, name)  # what sounds is not touched
            self.assertEqual(score.tie_faults(text), [], name)
            have, want = {}, {}
            for staff, on, pitch, ornament in written(text):
                have.setdefault((staff, pitch), []).append((on, ornament))
            for e in arr['events']:
                reach = 0.5 if e.get('roll') else 0.126
                want.setdefault((1 if e['hand'] == 'R' else 2, e['pitch']), {})[round(e['on'], 3)] = reach
            lost = spare = 0
            for key in {*have, *want}:
                left = sorted(want.get(key, {}).items())
                # the plain notes first, then those an ornament may have moved, each to the nearest left
                for at, ornament in sorted(have.get(key, []), key=lambda x: (x[1], x[0])):
                    reach = 0.45 if ornament else 0
                    near = [(abs(on - at), k) for k, (on, r) in enumerate(left) if abs(on - at) <= r + reach]
                    spare += not near
                    if near:
                        left.pop(min(near)[1])
                lost += len(left)
            signs = text.count('mordent ')  # a mordent's sign stands for its first two notes
            self.assertEqual((lost, spare), (2 * signs, 0), name)

    def test_a_rolled_chord_strikes_each_key_once(self):
        """A note moved away from a clash with the tune does not land on a key its roll has: an arpeggio's sign cannot
        show a key struck twice."""
        bars = '\n'.join(f'{chord} | E5/.5 F5/.5 G5/.5 E5/.5 D5/.5 C5/.5' for chord in ('C', 'F', 'G7', 'C'))
        song = Song(leadsheet.project(f'title: x\nmeter: 3/4\ntempo: 84\nsection: a 4\n{bars}\n'))
        row = {'from': 1, 'to': 4, 'tune': 'single', 'left': 'hold', 'fill': 'none', 'join': 'none'}
        for setting in (3, 4, 5):
            arr, _ = make.arranged(song, {'floridness': setting, 'seed': 1, 'rows': [dict(row)]})
            keys = [(e['hand'], e['group'], e['pitch']) for e in arr['events'] if e.get('roll')]
            self.assertTrue(keys)
            self.assertEqual(len(keys), len(set(keys)), setting)

    def test_the_bars_add_up(self):
        for name, arr in self.versions.items():
            root = ET.fromstring(score.musicxml(arr).split('\n', 2)[2])
            division = int(root.findtext('.//divisions'))
            for bar, measure in zip(arr['bars'], root.iter('measure')):
                at = reach = 0
                for el in measure:
                    if el.tag == 'backup':
                        at -= int(el.findtext('duration'))
                        self.assertGreaterEqual(at, 0)
                    elif el.tag == 'forward' or (
                        el.tag == 'note' and el.find('chord') is None and el.find('grace') is None
                    ):
                        at += int(el.findtext('duration'))
                    reach = max(reach, at)
                whole = round(bar['length'] * division)
                self.assertEqual((reach, at), (whole, whole), (name, measure.get('number')))

    def test_marks_begin_and_end(self):
        for name, arr in self.versions.items():
            text = score.musicxml(arr)
            for kind in ('slur', 'tuplet', 'pedal'):
                begun, ended = (text.count(f'<{kind} type="{x}"') for x in ('start', 'stop'))
                self.assertEqual(begun, ended, (name, kind))
            begun = len(re.findall(r'<wedge type="(?:cr|dim)', text))
            self.assertEqual(begun, text.count('<wedge type="stop"'), name)

    def test_no_slurs_number_is_open_twice_in_the_order_of_the_file(self):
        """A reader takes a bar's voices one after another, and knows a slur by its number alone."""
        for name, arr in self.versions.items():
            going = set()
            for note in ET.fromstring(score.musicxml(arr).split('\n', 2)[2]).iter('note'):
                for slur in sorted(note.iter('slur'), key=lambda s: s.get('type') == 'start'):
                    begins = slur.get('type') == 'start'
                    self.assertNotEqual(begins, slur.get('number') in going, name)
                    going ^= {slur.get('number')}
            self.assertEqual(going, set(), name)


class Mordents(unittest.TestCase):
    """The note, its neighbour and the note again, before a longer one: a sign, and which neighbour it is."""

    def told(self, first, near, chord='C'):
        """(the sign as it is printed, the pitch it tells a reader) of a song that begins with this mordent."""
        text = f'title: T\nmeter: 4/4\ntempo: 90\n{chord} | {first}/.125 {near}/.125 {first}/.75 {first}/1 {first}/2\n'
        _, arr, _, _ = rules.make_plan(Song(leadsheet.project(text + f'{chord} | {first}/4\n')), 2, 1)
        page = notation.page(arr)
        v = next(v for _, vs in page['staves'][0, 1] for v in vs if v.sign)
        bar = score.musicxml(arr).split('<measure ')[1]
        printed = bar.split('<ornaments>')[1].split('</ornaments>')[0]
        return printed, notation.turned_to(v.names[v.turn[0][0][0]], v.sign, page['signatures'][0])

    def test_the_keys_own_neighbour_has_a_sign(self):
        self.assertEqual(self.told('C5', 'D5'), ('<inverted-mordent trill-step="whole"/>', 74))
        for first, near, chord, pitch in (
            ('E5', 'F5', 'C', 77),
            ('C5', 'B4', 'C', 71),
            ('F#5', 'G5', 'D', 79),
            ('F#5', 'E5', 'D', 76),
            ('Bb4', 'A4', 'Bb', 69),
            ('A4', 'G#4', 'A', 68),
        ):
            self.assertEqual(self.told(first, near, chord)[1], pitch, (first, near, chord))

    def test_any_other_is_written_in_short_notes(self):
        """Programs that play a score pass over the accidental at a sign, and turned to the key's own step."""
        rest = 'G7 | B4/1 D5/1 F5/1 B4/1\nC | C5/2 E5/2\n'
        for first, near in (('C5', 'Db5'), ('C5', 'Bb4'), ('E5', 'F#5')):
            text = f'title: T\nmeter: 4/4\ntempo: 90\nC | {first}/.125 {near}/.125 {first}/.75 {first}/1 {first}/2\n'
            _, arr, _, _ = rules.make_plan(Song(leadsheet.project(text + rest)), 1, 1)
            page = notation.page(arr)
            self.assertEqual((notation.faults(arr, page), page['signatures'][0]), ([], 0))
            self.assertEqual([float(s.on) for s in page['strokes']['R'][:4]], [0, 0.125, 0.25, 1], (first, near))
            self.assertNotIn('mordent', score.musicxml(arr))

    def test_a_note_that_comes_again_with_a_chord_has_no_sign(self):
        """The sign stood at the chord's lowest note, and the chord a quarter of a beat before its time."""
        right = [(0, 0.125, 72), (0.125, 0.125, 74), (0.25, 0.75, (60, 64, 67, 72)), (1, 1, 72), (2, 2, 76)]
        arr = arrangement(right, [(0, 4, 48)], n=1)
        page = notation.page(arr)
        self.assertEqual([float(s.on) for s in page['strokes']['R']], [0, 0.125, 0.25, 1, 2])
        self.assertEqual((notation.faults(arr, page), 'mordent' in score.musicxml(arr)), ([], False))

    def test_the_close_of_the_last_note_comes_after_it(self):
        """The short notes that end it led to nothing, and stood before the note they close."""
        turn = [
            (13.25, 0.1875, 74, {'orn': True}),
            (13.4375, 0.1875, 72, {'orn': True}),
            (13.8125, 0.1875, 72, {'orn': True}),
        ]
        arr = arrangement([*line(11, 1), (11, 3, 72), *turn], line(7, 2, lambda k: 48), n=4)
        page = notation.page(arr)
        self.assertEqual(notation.faults(arr, page), [])
        self.assertEqual([float(s.on) for s in page['strokes']['R']][11:], [11, 13.25, 13.5, 13.75])
        self.assertNotIn('<grace', score.musicxml(arr))

    def test_what_a_sign_tells_is_what_is_played(self):
        """The page's own check reads each sign as a pianist does, by the signature."""
        for name, sign, fifths, pitch in (
            (('C', 0, 5), 'inverted-mordent', 0, 74),
            (('B', 0, 4), 'inverted-mordent', 0, 72),
            (('C', 0, 5), 'mordent', 0, 71),
            (('C', 0, 5), 'mordent', -2, 70),
            (('E', 0, 5), 'inverted-mordent', 1, 78),
        ):
            self.assertEqual(notation.turned_to(name, sign, fifths), pitch, (name, sign, fifths))

    def test_no_sign_after_an_accidental_on_the_neighbours_letter(self):
        """An F sharp before it in the bar holds for the F a sign would turn to."""
        rest = 'G7 | B4/1 D5/1 F5/1 B4/1\nC | C5/2 E5/2\n'
        for first, signs in (('F#5', 0), ('G5', 1)):
            text = f'title: T\nmeter: 4/4\ntempo: 90\nC | {first}/1 E5/1 E5/.125 F5/.125 E5/1.75\n'
            _, arr, _, _ = rules.make_plan(Song(leadsheet.project(text + rest)), 1, 1)
            page = notation.page(arr)
            self.assertEqual((notation.faults(arr, page), page['signatures'][0]), ([], 0))
            self.assertEqual(score.musicxml(arr).split('<measure ')[1].count('mordent '), signs, first)


class Graces(unittest.TestCase):
    def test_a_group_of_grace_notes_is_slashed(self):
        """Played before the note they lead to, quickly, one or a group: slashed (a program that plays the score back left
        out every note of a group without it)."""
        text = 'title: T\nmeter: 4/4\ntempo: 90\nC | E5/1 D5/1 C5/0.75 F5/1/12 G5/1/12 A5/1/12 G5/1\nG | F5/0.5 E5/0.5 D5/1 C5/2\n'
        _, arr, _, _ = rules.make_plan(Song(leadsheet.project(text)), 1, 1)
        graces = re.findall(r'<grace[^>]*>', score.musicxml(arr))
        self.assertGreaterEqual(len(graces), 3)
        self.assertEqual(set(graces), {'<grace slash="yes"/>'})


class SmallMeters(unittest.TestCase):
    """Bars of sixteenths and of thirty-seconds: every value has a name, and every file is written."""

    def test_bars_of_sixteenths_and_thirty_seconds(self):
        for meter, bar in (
            ('6/16', 'C5/.125 E5/.125 G5/.5 C5/.75'),
            ('9/16', 'C5/.25 E5/.5 G5/.75 C5/.75'),
            ('5/16', 'C5/.25 E5/.25 G5/.75'),
            ('6/32', 'C5/.25 E5/.125 G5/.375'),
        ):
            bars = '\n'.join(f'{chord} | {bar}' for chord in ('C', 'F', 'G7', 'C'))
            text = f'title: x\nmeter: {meter}\ntempo: 60\nsection: a 4\n{bars}\n'
            song = Song(leadsheet.project(text))
            for setting in (1, 3):
                plan, arr, report, _ = rules.make_plan(song, setting, 1)
                files = write.files(arr, song.project, plan, report)
                self.assertNotIn('score', report, (meter, setting))
                kinds = {t.text for t in ET.fromstring(files['arrangement.musicxml'].split(b'\n', 2)[2]).iter('type')}
                self.assertLessEqual(kinds, {k for k in SHORT if k} | {'64th'}, meter)
                beats = int(meter.split('/')[1]).bit_length() - 1
                self.assertIn(bytes([0xFF, 0x58, 4, int(meter.split('/')[0]), beats]), files['arrangement.mid'])


class Delivered(unittest.TestCase):
    """A version does not hang on its page: what goes wrong with the score is said, and the rest is whole."""

    def test_a_page_that_fails_is_written_plain_and_said(self):
        arr = arrangement(line(16, 1))
        self.assertIsNone(score.delivered(arr)[1])
        with unittest.mock.patch.object(marks, 'put', side_effect=KeyError('dyn')):
            text, told = score.delivered(arr)
        self.assertEqual(len(written(text)), 16)
        self.assertNotIn('<fingering>', text)
        self.assertIn("without its marks and fingers (KeyError: 'dyn'); its notes are all there", told)
        with unittest.mock.patch.object(notation, 'page', side_effect=ValueError('no bars')):
            text, told = score.delivered(arr)
        self.assertIsNone(text)
        self.assertIn('could not be written (ValueError: no bars)', told)

    def test_a_place_no_value_reaches_is_written_at_the_nearest_one(self):
        """A length without a name would make a file that programs refuse."""
        bar, stroke = notation.Bar(bars(1)[0]), types.SimpleNamespace(arp=False, graces=[], sign=None, turn=None)
        places = [F(0), F(1, 4), F(1, 3), F(2, 3), F(7, 8), F(9, 5), F(4)]  # sixteenths, a triplet's and a quintuplet's
        items = [notation.Item(a, z, stroke, [[60, 1.0, 'tune', [0], 1]]) for a, z in zip(places, places[1:])]
        values = notation.bar_voice(bar, items, True)
        self.assertNotIn(None, [v.type for v in values])
        self.assertEqual([v.at for v in values] + [4], [0] + [v.end for v in values])  # the bar is filled
        begins = [v.at for v in values if not v.tie_in]
        self.assertEqual(len(begins), len(items))
        self.assertLessEqual(max(abs(at - it.on) for at, it in zip(begins, items)), F(1, 16))

    def test_the_titles_signs_are_written_safely(self):
        arr = arrangement(line(4, 1))
        arr['title'] = 'Salt & <Vinegar> "live"'
        self.assertEqual(ET.fromstring(score.musicxml(arr).split('\n', 2)[2]).findtext('.//work-title'), arr['title'])


class Sheets(unittest.TestCase):
    def test_the_probe_songs_are_read_whole(self):
        for meter in helpers.SHEETS:
            song = Song(leadsheet.project(helpers.lead_sheet(meter)))
            self.assertEqual(len(song.bars), 8, meter)


if __name__ == '__main__':
    unittest.main()
