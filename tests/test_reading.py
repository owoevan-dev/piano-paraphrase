"""Songs as they come: the same tune and chords from every kind of file, and a plain word where a file cannot be read."""

import io
import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

from piano_paraphrase import leadsheet, melody, midifile, musicxml
from piano_paraphrase.parts import meant
from piano_paraphrase.song import Song, load

STEPS = 'C C# D D# E F F# G G# A A# B'.split()


def as_musicxml(song, chords=True):
    """The song's tune and chord symbols as a plain MusicXML part, twelve divisions a quarter."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<score-partwise version="4.0"><part-list><score-part id="P1">']
    out.append('<part-name>Voice</part-name></score-part></part-list><part id="P1">')
    for b in song.bars:
        out.append(f'<measure number="{b.n}">')
        if b.n == 1:
            out.append('<attributes><divisions>12</divisions><key><fifths>0</fifths></key><time>')
            out.append(f'<beats>{b.num}</beats><beat-type>{b.den}</beat-type></time></attributes>')
            out.append(f'<sound tempo="{song.seconds.bpm(0.0)}"/>')
        items = [(c.start, 0, c) for c in song.chords if chords and b.start <= c.start < b.end]
        items += [(n.on, 1, n) for n in song.tune if b.start <= n.on < b.end]
        at = b.start
        for on, kind, x in sorted(items, key=lambda i: i[:2]):
            if on > at + 1e-6 and kind:
                out.append(f'<note><rest/><duration>{round((on - at) * 12)}</duration></note>')
                at = on
            if kind:
                step = STEPS[x.pitch % 12]
                alter = '<alter>1</alter>' if '#' in step else ''
                pitch = f'<step>{step[0]}</step>{alter}<octave>{x.pitch // 12 - 1}</octave>'
                out.append(f'<note><pitch>{pitch}</pitch><duration>{round(x.dur * 12)}</duration></note>')
                at = on + x.dur
            else:
                offset = round((on - at) * 12)
                root = f'<root><root-step>{STEPS[x.root][0]}</root-step>'
                root += '<root-alter>1</root-alter></root>' if '#' in STEPS[x.root] else '</root>'
                kinds = {'': 'major', 'm': 'minor', '7': 'dominant', 'm7': 'minor-seventh', 'maj7': 'major-seventh'}
                quality = x.symbol.split('/')[0].lstrip('ABCDEFG').lstrip('#b')
                out.append(f'<harmony>{root}<kind>{kinds[quality]}</kind>')
                out.append(f'<offset>{offset}</offset></harmony>' if offset else '</harmony>')
        if at < b.end - 1e-6:
            out.append(f'<note><rest/><duration>{round((b.end - at) * 12)}</duration></note>')
        out.append('</measure>')
    return ''.join(out) + '</part></score-partwise>\n'


class Reading(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.song = Song(leadsheet.project(helpers.lead_sheet('3/4', 120)))
        self.tune = [(n.on, n.dur, n.pitch) for n in self.song.tune]

    def put(self, name, data):
        path = self.folder / name
        path.write_bytes(data if isinstance(data, bytes) else data.encode('utf-8'))
        return path

    def same(self, got):
        self.assertEqual([(round(n.on, 3), round(n.dur, 3), n.pitch) for n in got.tune], self.tune)
        self.assertEqual(
            [(round(c.start, 3), c.root, sorted(c.pcs)) for c in got.chords],
            [(c.start, c.root, sorted(c.pcs)) for c in self.song.chords],
        )


class TheSameSong(Reading):
    """One tune with its chords, as each kind of file."""

    def test_a_lead_sheet_with_windows_line_ends_and_a_byte_order_mark(self):
        text = helpers.lead_sheet('3/4', 120)
        self.same(load(self.put('song.txt', ('\ufeff' + text).replace('\n', '\r\n'))))

    def test_a_lead_sheets_lengths_as_decimals_and_as_thirds(self):
        head = 'title: x\nmeter: 4/4\ntempo: 100\nsection: a 1\n'
        song = load(self.put('thirds.txt', head + 'C | C5/1/3 D5/1/3 E5/1/3 r/.5 G5/.5 A5/2\n'))
        self.assertEqual([round(n.on, 4) for n in song.tune], [0, 0.3333, 0.6667, 1.5, 2])
        for wrong in ('C5/1/0', 'C5/x', 'C5/0', 'C5/-1'):
            with self.assertRaisesRegex(ValueError, f'line 5: .{wrong}. has no length'):
                load(self.put('wrong.txt', head + f'C | {wrong} D5/1\n'))

    def test_musicxml_plain_and_compressed(self):
        text = as_musicxml(self.song)
        self.same(load(self.put('song.musicxml', text)))
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr(
                'META-INF/container.xml',
                '<container><rootfiles><rootfile full-path="score.xml"/></rootfiles></container>',
            )
            z.writestr('score.xml', text)
        self.same(load(self.put('song.mxl', packed.getvalue())))

    def test_a_scores_names_over_two_lines(self):
        """A title, a part's name and a rehearsal mark broken over two lines: names of one line in the project."""
        title = '<work><work-title>In the\n  Harbour</work-title></work><part-list>'
        text = as_musicxml(self.song).replace('<part-list>', title, 1).replace('>Voice<', '>First\nvoice<')
        mark = '<direction><direction-type><rehearsal>Verse\n(quietly)</rehearsal></direction-type></direction>'
        at = text.index('<note')
        song = load(self.put('lines.musicxml', text[:at] + mark + text[at:]))
        self.assertEqual(song.sections[0].id, 'Verse (quietly)')
        self.assertEqual(song.title, 'In the Harbour')
        self.assertNotIn('\\n', json.dumps(song.project))

    def test_midi_with_its_chords_as_text(self):
        words = [(c.start, 6, c.symbol) for c in self.song.chords]
        data = helpers.midi_file([self.tune], tempo=120, meter=(3, 4), words=words)
        self.same(load(self.put('song.mid', data)))

    def test_a_file_whose_notes_lie_off_its_beats_says_so(self):
        """As a recording turned into MIDI at a set tempo: nothing in it tells where the music's bars are."""
        for tempo, late in ((120, 0), (97, 0.02), (133, 0.02)):
            put = lambda beat: beat * 120 / tempo + late
            notes = [(put(n.on), n.dur * 120 / tempo, n.pitch) for n in self.song.tune]
            words = [(put(c.start), 6, c.symbol) for c in self.song.chords]
            told = load(self.put('recorded.mid', helpers.midi_file([notes], words=words))).described()
            self.assertEqual("off the file's beats" in told.get('the timing', ''), tempo != 120, tempo)

    def test_a_midi_note_that_nothing_ends_hides_no_other(self):
        """One whose end is left out, or of no length and its end written first: it took the end of the next on its key, that
        one the next one's, and a long note lay over the tune."""
        tune = [(float(k), 1, 67 + 5 * k % 7 if k % 4 else 84) for k in range(32)]
        bass = [(4 * k, 4, (36, 33, 29, 31)[k % 4]) for k in range(8)]
        chords = [(on, 4, pitch + tone) for on, _, pitch in bass for tone in (12, 19, 24)]
        for length in (0, None):
            for some in ([0], [4], [4, 20]):
                notes = [(on, length if on in some else dur, pitch) for on, dur, pitch in tune]
                song = load(self.put('open.mid', helpers.midi_file([notes, bass, chords])))
                self.assertEqual([(n.on, n.pitch) for n in song.tune], [(on, p) for on, _, p in tune], (length, some))
                self.assertEqual(song.reading['notes without an end'], len(some))

    def test_a_midi_file_with_an_end_too_many_keeps_every_length(self):
        """As where two voices leave a key together: the stroke that follows on it at once has an end of its own."""
        on, off = lambda t: (t, 'on', 0, 60, 90), lambda t: (t, 'off', 0, 60)
        self.assertEqual(midifile._unended([on(0), off(480), off(480), on(480), off(960)]), set())
        self.assertEqual(midifile._unended([off(480), on(480), on(960), off(1440)]), {1})
        self.assertEqual(midifile._unended([on(0), on(480), off(960), on(960), off(1440)]), {0})

    def test_of_two_tempi_or_meters_at_one_moment_the_later_holds(self):
        """Some programs write a file's first ones after their own 120 and 4/4."""
        words = [(c.start, 6, c.symbol) for c in self.song.chords]
        words += [(0, 0x51, '\x07S\0'), (0, 0x58, '\x03\x02\x18\x08')]  # 125 beats a minute, in 3/4
        song = load(self.put('twice.mid', helpers.midi_file([self.tune], tempo=60, meter=(4, 4), words=words)))
        self.same(song)
        self.assertEqual({(b.num, b.den) for b in song.bars}, {(3, 4)})
        self.assertAlmostEqual(song.seconds.bpm(0.0), 125, places=3)

    def test_a_midi_files_words_a_little_off_the_beat_are_read_on_it(self):
        """As words laid by another program come: a chord late by a hair would leave the beat to the one before it, a section
        early by a hair would begin a bar too soon. A chord a sixteenth ahead is meant there."""
        sections = [(s.id, s.first) for s in self.song.sections]
        for ticks in (-60, -12, 12, 60):
            words = [(max(0, c.start + ticks / 480), 1, c.symbol) for c in self.song.chords]
            words += [(max(0, self.song.bars[n - 1].start + ticks / 480), 6, name) for name, n in sections]
            song = load(self.put('off.mid', helpers.midi_file([self.tune], tempo=120, meter=(3, 4), words=words)))
            with self.subTest(ticks):
                self.same(song)
                self.assertEqual([(s.id, s.first) for s in song.sections], sections)
        words = [(0, 6, 'Cm'), (2.75, 6, 'F7'), (6, 6, 'Gm')]
        song = load(self.put('push.mid', helpers.midi_file([self.tune], tempo=120, meter=(3, 4), words=words)))
        self.assertEqual([c.start for c in song.chords], [0, 2.75, 6])

    def test_a_midi_files_names_filled_up_with_zeros(self):
        """As some programs write them: they reach the version's title and sections, and no score could hold them."""
        words = [(c.start, 6, c.symbol) for c in self.song.chords] + [(0, 3, 'Night Song\0\0')]
        song = load(self.put('song.mid', helpers.midi_file([self.tune], tempo=120, meter=(3, 4), words=words)))
        self.same(song)
        self.assertEqual(song.title, 'Night Song')

    def test_a_project(self):
        made = leadsheet.project(helpers.lead_sheet('3/4', 120))
        self.same(load(self.put('song.json', json.dumps(made))))


class AnInstrumentsOwnOrnaments(Reading):
    """Strokes too short to be notes, straight before one that is: a whistle's cut, a fiddle's roll."""

    PIANO, FLUTE = 0, 73
    FLICK = 0.08  # beats: 40 ms at this tempo

    @staticmethod
    def played(program, tempo=120):
        """The song as a project, its tune an instrument's."""
        made = leadsheet.project(helpers.lead_sheet('3/4', tempo))
        made['tracks'][0]['program'] = program
        return made

    def flicked(self, flicks, program=FLUTE):
        """That project with such strokes before some of its notes ({a note's number: their pitches}), their time taken
        from the note before where that one lasts until then."""
        made = self.played(program)
        notes, more = made['tracks'][0]['notes'], []
        for k, pitches in flicks.items():
            before, main, took = notes[k - 1], notes[k], self.FLICK * len(pitches)
            if abs(before['on'] + before['duration'] - main['on']) < 1e-6:
                before['duration'] -= took
            for i, pitch in enumerate(pitches):
                on = main['on'] - took + i * self.FLICK
                more.append({'id': f'flick_{k}_{i}', 'on': on, 'duration': self.FLICK, 'pitch': pitch})
        notes += more
        return made

    # one before a note, three before a note, one after a rest
    FLICKS = {2: [74], 6: [76], 9: [71], 12: [79, 76, 79], 16: [74]}

    def midi(self, notes, program=FLUTE):
        words = [(c.start, 6, c.symbol) for c in self.song.chords]
        data = helpers.midi_file([notes], tempo=120, meter=(3, 4), words=words, programs=[program])
        return load(self.put('song.mid', data))

    def test_they_are_none_of_the_tunes_notes(self):
        song = Song(self.flicked(self.FLICKS))
        self.same(song)
        self.assertIn('7 notes (tune 7)', song.described()['ornaments left out'])
        self.assertNotIn('ornaments left out', self.song.described())

    def test_nor_in_a_midi_file(self):
        notes = [(n['on'], n['duration'], n['pitch']) for n in self.flicked(self.FLICKS)['tracks'][0]['notes']]
        self.same(self.midi(notes))
        self.assertEqual(len(self.midi(notes, self.PIANO).tune), len(self.tune) + 7)

    def test_nor_in_a_file_played_in(self):
        """Every note at the place it was meant for: a cut 25 ms before its note was meant for the same."""
        played = [(max(0, n.on + (k * 7 % 11 - 5) * 0.006), n.dur, n.pitch) for k, n in enumerate(self.song.tune)]
        cuts = [(played[k][0] - 0.05, 0.05, played[k][2] + 2) for k in (3, 8, 14)]
        one, other = (meant(self.midi(notes)) for notes in (played, played + cuts))
        self.assertTrue(one.played_in and other.played_in)
        self.assertEqual([(n.on, n.pitch) for n in other.tune], [(n.on, n.pitch) for n in one.tune])
        self.assertIn('3 notes', other.described()['ornaments left out'])

    def test_one_played_on_the_beat_leaves_the_beat_to_its_note(self):
        """As a notation program writes a mordent into a MIDI file: the note and its neighbour, a 32nd each from the
        beat on, and the note again."""
        made = self.played(self.FLUTE, tempo=140)
        notes = made['tracks'][0]['notes']
        for k in (3, 6, 10):  # on a bar line, on another, on half a beat
            for i, step in enumerate((0, 2)):
                on, pitch = notes[k]['on'] + i / 8, notes[k]['pitch'] + step
                notes.append({'id': f'mordent_{k}_{i}', 'on': on, 'duration': 1 / 8, 'pitch': pitch})
            notes[k]['on'] += 1 / 4
            notes[k]['duration'] -= 1 / 4
        self.same(Song(made))

    def test_the_song_is_arranged_as_it_is_without_them(self):
        made = []
        for name, flicks in (('with', self.FLICKS), ('without', {})):
            path = self.put(f'{name}.json', json.dumps(self.flicked(flicks)))
            code, _, err = helpers.run('auto', path, '3', self.folder / name)
            self.assertEqual(code, 0, err)
            made.append((self.folder / name / 'arrangement.mid').read_bytes())
        self.assertEqual(*made)
        self.assertIn('read: ornaments left out: 7 notes', (self.folder / 'with' / 'report.txt').read_text('utf-8'))

    def test_a_pianos_crushed_notes_and_what_a_score_writes_out_stay(self):
        """A piano strikes them too, and a score has a sign of its own for an ornament."""
        song = Song(self.flicked(self.FLICKS, self.PIANO))
        self.assertEqual(len(song.tune), len(self.tune) + 7)
        score = load(self.put('song.musicxml', as_musicxml(song)))
        self.assertEqual([n.pitch for n in score.tune], [n.pitch for n in song.tune])

    def test_a_run_and_a_short_note_before_a_rest_are_notes(self):
        run = self.flicked({2: [65, 67, 69, 71]})
        self.assertEqual(len(Song(run).tune), len(self.tune) + 4)
        short = self.flicked({})
        short['tracks'][0]['notes'][8]['duration'] = self.FLICK
        self.assertEqual(len(Song(short).tune), len(self.tune))


class AScoresSigns(Reading):
    """Signs of a score that say how many notes there are."""

    def score(self, time, bars, ends=''):
        out = ['<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>T</part-name></score-part>']
        out.append('</part-list><part id="P1">')
        for k, steps in enumerate(bars):
            out.append(f'<measure number="{k + 1}">')
            if k == 0:
                out.append(f'<attributes><divisions>2</divisions><time>{time}</time></attributes>')
                out.append('<barline location="left"><repeat direction="forward"/></barline>' if ends else '')
                out.append('<harmony><root><root-step>C</root-step></root><kind>major</kind></harmony>')
            out += [
                f'<note><pitch><step>{s}</step><octave>5</octave></pitch><duration>1</duration></note>' for s in steps
            ]
            out.append(ends if k == 1 else '')
            out.append('</measure>')
        return load(self.put('signs.musicxml', ''.join(out) + '</part></score-partwise>'))

    def test_a_time_signature_of_two_beat_types(self):
        sign = '<beats>2</beats><beat-type>4</beat-type><beats>3</beats><beat-type>8</beat-type>'
        song = self.score(sign, ['CDEFGAB', 'BAGFEDC'])
        self.assertEqual([n.pitch % 12 for n in song.tune], [0, 2, 4, 5, 7, 9, 11, 11, 9, 7, 5, 4, 2, 0])
        self.assertEqual([(b.num, b.den, [p[1] for p in b.pulses]) for b in song.bars], [(7, 8, [1.0, 1.0, 1.5])] * 2)

    def test_a_repeat_is_played_as_often_as_it_says(self):
        sign = '<beats>2</beats><beat-type>4</beat-type>'
        for times, bars in (('', 5), (' times="1"', 3), (' times="2"', 5), (' times="3"', 7)):
            back = f'<barline location="right"><repeat direction="backward"{times}/></barline>'
            self.assertEqual(len(self.score(sign, ['CDEF', 'GAGF', 'EDCC'], back).bars), bars, times)

    def test_a_cue_note_and_a_slash_are_silent(self):
        text = as_musicxml(self.song)
        rest = '<note><rest/><duration>36</duration></note>'
        note = '<pitch><step>B</step><octave>5</octave></pitch><duration>36</duration>'
        last = text.rindex('</part>')
        rested = load(self.put('rest.musicxml', f'{text[:last]}<measure number="99">{rest}</measure>{text[last:]}'))
        for told, silent in (
            ('cue notes', f'<note><cue/>{note}</note>'),
            ('slashes', f'<note>{note}<notehead>slash</notehead></note>'),
        ):
            song = load(
                self.put('silent.musicxml', f'{text[:last]}<measure number="99">{silent}</measure>{text[last:]}')
            )
            self.same(song)
            self.assertEqual(song.reading[f'{told} left out'], 1)
            self.assertEqual(len(song.bars), len(rested.bars))

    def test_a_first_part_of_slashes_is_not_the_tune(self):
        slash = '<note><pitch><step>B</step><octave>4</octave></pitch><duration>1</duration><notehead>slash</notehead></note>'
        time = '<attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>'
        chord = '<harmony><root><root-step>C</root-step></root><kind>major</kind></harmony>'
        sung = ''.join(
            f'<note><pitch><step>{x}</step><octave>5</octave></pitch><duration>1</duration></note>' for x in 'CDEF'
        )
        text = '<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Rhythm</part-name></score-part>'
        text += '<score-part id="P2"><part-name>Lead</part-name></score-part></part-list>'
        for part, notes in (('P1', chord + slash * 4), ('P2', sung)):
            text += f'<part id="{part}"><measure number="1">{time}{notes}</measure></part>'
        song = load(self.put('slashes.musicxml', text + '</score-partwise>'))
        self.assertEqual([n.pitch for n in song.tune], [72, 74, 76, 77])
        self.assertIn('the tune: Lead, the top voice of the first part that has pitches', song.reading['notes'][0])

    def test_a_repeat_played_on_and_on_is_refused(self):
        back = '<barline location="right"><repeat direction="backward" times="999999999"/></barline>'
        with self.assertRaisesRegex(ValueError, 'repeats of the score make more than 10,000 measures'):
            self.score('<beats>2</beats><beat-type>4</beat-type>', ['CDEF', 'GAGF'], back)


class Repeats(Reading):
    """The measures of a score in the order they are played, and the bars that a repeat cuts in two."""

    def score(self, beats, *measures, low=(), first=''):
        """A score of quarters, each measure as it is written: '|: CDEF', '[1 GABC :|', 'GAB ||', '~E' for one that has
        no number and '> C' for one where a repeat begins without its sign. `low`: a second part's measures, '-' a rest;
        `first`: what stands at the head of the last part."""
        parts = [measures] + [low] * bool(low)
        names = ''.join(f'<score-part id="P{p}"><part-name>P{p}</part-name></score-part>' for p in range(len(parts)))
        out = [f'<score-partwise version="4.0"><part-list>{names}</part-list>']
        for p, texts in enumerate(parts):
            out.append(f'<part id="P{p}">')
            for k, (text, notes) in enumerate(zip(measures, texts)):
                bracket = re.search(r'\[([\d, ]*)', text)
                ending = f'<ending number="{bracket[1].strip()}" type="{{}}"/>'.format if bracket else lambda _: ''
                left = ending('start') + '<repeat direction="forward"/>' * ('|:' in text)
                right = '<bar-style>light-light</bar-style>' * ('||' in text) + ending('stop')
                right += '<repeat direction="backward"/>' * (':|' in text)
                out.append(f'<measure number="{k}"' + ' implicit="yes"' * ('~' in text) + '>')
                if k == 0:
                    out.append(f'<attributes><divisions>1</divisions><time><beats>{beats}</beats>')
                    out.append('<beat-type>4</beat-type></time></attributes>' + first * (p == len(parts) - 1))
                    out.append('<harmony><root><root-step>C</root-step></root><kind>major</kind></harmony>')
                out.append(f'<barline location="left">{left}</barline>' if left else '')
                out.append('<sound forward-repeat="yes"/>' * ('>' in text))
                for step in re.sub('[^A-G-]', '', notes):
                    pitch = f'<pitch><step>{step}</step><octave>{3 if p else 5}</octave></pitch>'
                    out.append(f'<note>{pitch if step != "-" else "<rest/>"}<duration>1</duration></note>')
                out.append(f'<barline location="right">{right}</barline>' if right else '')
                out.append('</measure>')
            out.append('</part>')
        return load(self.put('repeats.musicxml', ''.join(out) + '</score-partwise>'))

    def played(self, song):
        return ''.join('C D EF G A B'[n.pitch % 12] for n in song.tune)

    def test_every_ending_is_played_in_its_turn(self):
        for played, *measures in (
            ('CDCEF', '|: C', '[1 D :|', '[2 E ||', 'F'),
            ('CDCECFG', '|: C', '[1 D :|', '[2 E :|', '[3 F ||', 'G'),
            ('CDCDCEF', '|: C', '[1, 2 D :|', '[3 E ||', 'F'),
            ('CDCECDCFG', '|: C', '[1, 3 D :|', '[2 E :|', '[4 F ||', 'G'),
            ('CDCEF', '|: C', '[1 D :|', '[2 E :|', 'F'),  # the last ending's own sign repeats nothing more
            ('CDCEF', '|: C', '[1 D :|', 'E', 'F'),  # the second ending without a bracket
            ('CDCEF', '|: C', '[ D :|', '[ E ||', 'F'),  # brackets without numbers
            ('CDFCEFG', '|: C', '[1 D', '[2 E', 'F :|', 'G'),  # endings inside what is repeated
            ('CDCEF', 'C', '[1 D', '[2 E', 'F'),  # endings and no sign of a repeat
            ('CDCEFEFG', '|: C', '[1 D :|', '[2 |: E', 'F :|', 'G'),  # the last ending begins the next repeat
            ('CDCECFGFG', '|: C', '[1 D :|', '[2 E :|', '[3 |: F', 'G :|'),
            ('CDCDCEE', '|: C', '[1, 2 D :|', '[3 |: E :|'),
            ('CDCEFEGAGA', '|: C', '[1 D :|', '[2 |: E', '[1 F :|', '[2 |: G', 'A :|'),
        ):
            self.assertEqual(self.played(self.score(1, *measures)), played, measures)

    def test_a_repeat_without_a_forward_sign_goes_back_to_where_the_one_before_it_ended(self):
        for played, *measures in (
            ('CDCDEFEFG', 'C', 'D :|', 'E', 'F :|', 'G'),
            ('CDCEFGFGA', '|: C', '[1 D :|', '[2 E', 'F', 'G :|', 'A'),
            ('CDEDEF', 'C', '|: D', 'E :|', 'F'),
            ('CDCDEFGFG', 'C', 'D :|', 'E', '> F', 'G :|'),
        ):
            self.assertEqual(self.played(self.score(1, *measures)), played, measures)

    def test_the_report_names_a_repeat_that_has_no_sign_of_its_own(self):
        told = 'repeats without a start sign, each played from where the one before it ended: '
        for said, *measures in (  # (measures printed from 0)
            ('measures 2-3', 'C', 'D :|', 'E', 'F :|', 'G'),
            ('measures 2-3, measure 4', '|: C', 'D :|', 'E', 'F :|', 'G :|'),
            ('', 'C', 'D :|', 'E'),  # the first goes back to the beginning
            ('', 'C', 'D :|', '|: E', 'F :|', '> G', 'A :|'),
        ):
            notes = [x for x in self.score(1, *measures).reading['notes'] if 'start sign' in x]
            self.assertEqual(notes, [told + said] * bool(said), measures)

    def test_a_repeat_inside_another_is_refused(self):
        for said, *measures in (  # (measures printed from 0)
            ('0-5', '|: C', 'D', '|: E', 'F :|', 'G', 'A :|', 'B'),
            ('0-3', '|: C', '|: D :|', '|: E :|', 'F :|'),
            ('1-3', '|: C', '|: D', '|: E :|', 'F :|', 'G :|'),
            ('0-3', '|: C', '|: D :|', '[1 E :|', '[2 F'),
            ('0-4', '|: C', '|: D', '[1 E :|', '[2 F', 'G :|'),
        ):
            with self.assertRaisesRegex(ValueError, f'a repeat inside another, in measures {said}'):
                self.score(1, *measures)

    def test_a_forward_sign_whose_repeat_never_ends_changes_nothing(self):
        for played, *measures in (
            ('CDDE', '|: C', '|: D :|', 'E'),
            ('CDEDEFFG', '|: C', '|: D', 'E :|', '|: F :|', 'G'),
        ):
            self.assertEqual(self.played(self.score(1, *measures)), played, measures)

    def test_a_bar_cut_in_two_by_a_repeat_is_one_bar(self):
        strains = ('~G', 'CDEF', 'GAB :|', '|: ~E', 'FGAB', 'CDE :|')
        for low in ((), ('-', '----', '---', '-', '----', '---')):  # (alone, and over a part that rests)
            song = self.score(4, *strains, low=low)
            self.assertEqual(self.played(song), 'GCDEFGAB' * 2 + 'EFGABCDE' * 2)
            self.assertEqual([n.on for n in song.tune], [3.0 + k for k in range(32)])
            self.assertEqual(len(song.bars), 9)

    def test_a_pickup_played_again_after_a_full_bar_stands_before_its_phrase(self):
        song = self.score(4, '~G', 'CDEF', 'GABC :|', 'DEFG')
        self.assertEqual(self.played(song), 'GCDEFGABC' * 2 + 'DEFG')
        self.assertEqual([n.on for n in song.tune], [3.0 + k for k in range(9)] + [15.0 + k for k in range(13)])

    def test_a_repeat_that_one_part_alone_shows_is_played(self):
        for played, *measures in (('CDEFG' * 2 + 'A', '|: C', 'DEFG :|', 'A'), ('CDCE', '|: C', '[1 D :|', '[2 E')):
            self.assertEqual(self.played(self.score(4, *measures, low=['C'] * len(measures))), played)
            text = (self.folder / 'repeats.musicxml').read_text(encoding='utf-8')
            for k in (0, 1):  # (without the signs of the first part, and of the second)
                parts = text.split('</part>')
                parts[k] = re.sub('<(repeat|ending)[^>]*>', '', parts[k])
                song = load(self.put(f'one-{k}.musicxml', '</part>'.join(parts)))
                self.assertEqual(self.played(song), played, (measures, k))

    def test_a_measure_longer_than_its_meter_keeps_every_note(self):
        """As a cadenza is written: the bars it fills, the last one longer, and what follows after them."""
        four = (4, 4)
        for bars, *measures in (
            ([four] * 4, 'CDEF', 'GABCDEFG', 'ABCD'),
            ([four, (5, 4), four], 'CDEF', 'GABCD', 'EFGA'),
            ([four] * 3 + [(7, 4), four], 'CDEF', 'GABCDEFGABCDEFG', 'ABCD'),
            ([(6, 4), four], 'CDEFGA', 'BCDE'),
        ):
            for low in ((), ['----'] * len(measures)):
                song = self.score(4, *measures, low=low)
                self.assertEqual([(b.num, b.den) for b in song.bars], bars)
                self.assertEqual(self.played(song), ''.join(measures))
                self.assertEqual([n.on for n in song.tune], [float(k) for k in range(len(song.tune))])
                self.assertTrue(any('more in them than their meter has room for' in x for x in song.reading['notes']))

    def test_a_note_that_only_rings_past_its_measure_moves_nothing(self):
        self.score(4, 'CDEF', 'GABC', 'DEFG')
        text = (self.folder / 'repeats.musicxml').read_text(encoding='utf-8')
        long = text.replace('<duration>1</duration></note></measure>', '<duration>3</duration></note></measure>', 2)
        self.assertNotEqual(long, text)
        song = load(self.put('rings.musicxml', long))
        self.assertEqual([(b.num, b.den) for b in song.bars], [(4, 4)] * 3)
        self.assertEqual([n.on for n in song.tune], [float(k) for k in range(12)])
        self.assertFalse([x for x in song.reading['notes'] if 'more in them' in x])

    def test_the_last_bar_of_a_long_measure_has_a_meter_that_holds_it(self):
        for length, num, den, last in (
            (4.5, 4, 4, ('2+2+2+3', (9, 8))),
            (4.25, 4, 4, ('2+2+2+3', (9, 8))),  # (with a rest at its end)
            (3.5, 3, 4, ('2+2+3', (7, 8))),
            (3.5, 6, 8, ('3+2+2', (7, 8))),
            (4.0, 6, 8, ('3+3+2', (8, 8))),
            (4.5, 6, 8, ('3+3+3', (9, 8))),
            (6.0, 2, 2, ('6', (6, 4))),
        ):
            self.assertEqual(musicxml._fitted(length, num, den), [last])
        self.assertEqual(musicxml._fitted(17.0, 4, 4), [('4', (4, 4))] * 3 + [('5', (5, 4))])

    def test_a_measure_of_the_tune_with_nothing_written_in_it_is_told(self):
        sign = '<attributes><measure-style><measure-repeat type="start">1</measure-repeat></measure-style></attributes>'
        for told, first, *measures in (
            (True, '', 'CDEF', '', 'GABC'),
            (True, sign, 'CDEF', '----', 'GABC'),  # (under the sign of a repeated bar a rest says no more)
            (False, '', 'CDEF', '----', 'GABC'),
        ):
            notes = self.score(4, *measures, first=first).reading['notes']
            self.assertEqual(any('nothing is written in measure 1 of P0' in x for x in notes), told, measures)

    def test_printed_numbers_that_are_not_the_bars_own_are_told(self):
        for said, *measures in (  # (measures printed from 0, as after a pickup)
            ('bars 1-3 are measures 0-2', '~G', 'CDEF', 'GABC'),
            ('bars 1-2 are measures 0-1; bars 3-5 are measures 0-2', '|: CDEF', 'GABC :|', 'DEFG'),
            (
                'bars 1-3 are measures 0-2; bars 4-5 are measures 1-2; bar 6 is measure 4',
                '~G',
                'CDEF',
                'GAB :|',
                '~E',
                'FGAB',
            ),
        ):
            notes = self.score(4, *measures).reading['notes']
            self.assertIn('the bars are counted as played, not as printed: ' + said, notes)
        song = load(self.put('plain.musicxml', as_musicxml(Song(leadsheet.project(helpers.lead_sheet('3/4', 120))))))
        self.assertFalse([x for x in song.reading.get('notes', []) if 'as printed' in x])

    def test_a_section_that_begins_with_its_pickup_is_counted_from_the_bar_after(self):
        song = self.score(4, 'CDEF', 'GAB ||', '~E', 'FGAB', 'CDEF')
        self.assertEqual([n.on for n in song.tune], [float(k) for k in range(16)])
        self.assertEqual([(x['start_bar'], x['bars']) for x in song.project['sections']], [(0, 2), (2, 2)])

    def test_a_short_bar_that_nothing_completes_is_a_whole_bar(self):
        song = self.score(4, 'CDEF', 'GAB ||', 'CDEF', 'GA', 'BC', 'DEFG')
        self.assertEqual([n.on for n in song.tune][4:8], [4.0, 5.0, 6.0, 8.0])
        self.assertEqual([n.on for n in song.tune][11:], [12.0, 13.0, 16.0, 17.0, 20.0, 21.0, 22.0, 23.0])

    def test_the_parts_begin_every_bar_together(self):
        song = self.score(4, '~G', 'CDEF', 'GABC', low=('', 'CDEF', 'GABC'))  # its pickup without the rest
        self.assertEqual([n.on for n in song.notes['P1']], [4.0 + k for k in range(8)])

    def test_a_da_capo_is_told_as_not_written_out(self):
        for first, told in (
            ('<direction><direction-type><words>D.C. al Fine</words></direction-type></direction>', True),
            ('<direction><direction-type><words>D. S. al Coda</words></direction-type></direction>', True),
            ('<direction><direction-type><words>Da capo</words></direction-type></direction>', True),
            ('<direction><direction-type><words>DS</words></direction-type></direction>', True),
            ('<direction><direction-type><words>To Coda</words></direction-type></direction>', True),
            ('<direction><direction-type><segno/></direction-type></direction>', True),
            ('<sound dalsegno="1"/>', True),
            ('<sound tocoda="1"/>', True),
            ('<sound coda="1"/>', True),
            ('<direction><direction-type><words>Dolce, d. = 60</words></direction-type></direction>', False),
            ('<direction><direction-type><words>gli DC</words></direction-type></direction>', False),
            ('<direction><direction-type><words>Coda</words></direction-type></direction>', False),  # a section's name
        ):
            for low in ((), ('CDEF', 'GABC')):
                notes = self.score(4, 'CDEF', 'GABC', low=low, first=first).reading.get('notes', [])
                self.assertEqual(any('are not written out' in x for x in notes), told, (first, low))


class Words(Reading):
    """In a score the words say who sings the tune."""

    LINE = (
        72,
        74,
        76,
        74,
        71,
        72,
        74,
        79,
        76,
        74,
        72,
        69,
        67,
        71,
        74,
        72,
        76,
        77,
        79,
        76,
        74,
        76,
        77,
        81,
        79,
        77,
        76,
        74,
    )

    def parts(self, given):
        """A score of parts as (name, [each bar's voices]), a voice a list of (pitch, whether it has a word), or None; a
        pitch may be None, a rest, or several, a chord."""
        names, body = '', ''
        for k, (name, bars) in enumerate(given, 1):
            names += f'<score-part id="P{k}"><part-name>{name}</part-name></score-part>'
            body += f'<part id="P{k}">'
            for n, voices in enumerate(bars, 1):
                body += f'<measure number="{n}">'
                if n == 1:
                    time = '<time><beats>4</beats><beat-type>4</beat-type></time>'
                    body += f'<attributes><divisions>1</divisions>{time}</attributes>'
                for v, notes in enumerate(voices, 1):
                    body += '<backup><duration>4</duration></backup>' if v > 1 else ''
                    if notes is None:
                        body += f'<note><rest/><duration>4</duration><voice>{v}</voice></note>'
                        continue
                    for pitch, word in notes:
                        if pitch is None:
                            body += f'<note><rest/><duration>{4 // len(notes)}</duration><voice>{v}</voice></note>'
                            continue
                        for j, p in enumerate(pitch if isinstance(pitch, tuple) else (pitch,)):
                            step = 'C C D D E F F G G A A B'.split()[p % 12]
                            alter = '<alter>1</alter>' if p % 12 in (1, 3, 6, 8, 10) else ''
                            place = f'<pitch><step>{step}</step>{alter}<octave>{p // 12 - 1}</octave></pitch>'
                            lyric = '<lyric><text>la</text></lyric>' if word and not j else ''
                            together = '<chord/>' if j else ''
                            body += f'<note>{together}{place}<duration>{4 // len(notes)}</duration><voice>{v}</voice>{lyric}</note>'
                body += '</measure>'
            body += '</part>'
        text = f'<score-partwise version="4.0"><part-list>{names}</part-list>{body}</score-partwise>'
        return self.put('words.musicxml', text)

    def bar(self, k, word=True, up=0):
        return [(p + up, word) for p in self.LINE[4 * k : 4 * k + 4]]

    def test_the_voice_with_the_words_is_the_tune(self):
        """Under a descant without any, or over a second voice, wherever it is written."""
        low = ('Piano', [[[(48, False)]] for _ in range(7)])
        for name, voices in (
            ('under a descant', lambda k: [self.bar(k, False, 7), self.bar(k)]),
            ('over a second voice', lambda k: [self.bar(k), self.bar(k, False, -5)]),
            ('now in one voice, now in the other', lambda k: [self.bar(k, k % 2 == 0), self.bar(k, k % 2 == 1)]),
        ):
            with self.subTest(words=name):
                path = self.parts([('Choir', [voices(k) for k in range(7)]), low])
                self.assertEqual([n.pitch for n in load(path).tune], list(self.LINE))
        path = self.parts([('Choir', [[self.bar(k, False, 7), self.bar(k)] for k in range(7)]), low])
        self.assertEqual([n.pitch for n in load(path, tune='P1:1').tune], [p + 7 for p in self.LINE])

    def test_singers_take_turns(self):
        low = ('Piano', [[[(48, False)]] for _ in range(7)])
        for first in ({0, 1, 2}, {0, 1, 5}, {0, 2, 4, 6}):
            a = ('Anna', [[self.bar(k) if k in first else None] for k in range(7)])
            b = ('Ben', [[self.bar(k) if k not in first else None] for k in range(7)])
            with self.subTest(first=sorted(first)):
                self.assertEqual([n.pitch for n in load(self.parts([a, b, low])).tune], list(self.LINE))

    def by_turns(self, second, word=True):
        """The tune's beats as two voices: the first sings all but `second`, which the other sings, each resting meanwhile."""
        one, two = [], []
        for k in range(7):
            beats = range(4 * k, 4 * k + 4)
            one.append([(self.LINE[b], word) if b not in second else (None, False) for b in beats])
            two.append([(self.LINE[b], word) if b in second else (None, False) for b in beats])
        return one, two

    def test_two_voices_of_one_staff_sing_by_turns(self):
        """Each where the other rests, inside a bar as from a bar line: the tune is both, with words or without."""
        low = ('Piano', [[[(48, False)]] for _ in range(7)])
        for second in ({6, 7, 8, 9, 10}, {8, 9, 10, 12, 13, 14, 15, 16, 17}, {3, 4, 5, 6, 7, 8, 9, 10, 11}):
            for word in (True, False):
                one, two = self.by_turns(second, word)
                with self.subTest(second=sorted(second), word=word):
                    path = self.parts([('Duet', [[a, b] for a, b in zip(one, two)]), low])
                    self.assertEqual([n.pitch for n in load(path).tune], list(self.LINE))

    def test_singers_take_turns_inside_a_bar(self):
        low = ('Piano', [[[(48, False)]] for _ in range(7)])
        for second in ({10, 11, 12, 13}, {6, 7}, {13, 14, 15, 16, 17}):
            one, two = self.by_turns(second)
            with self.subTest(second=sorted(second)):
                path = self.parts([('Anna', [[a] for a in one]), ('Ben', [[b] for b in two]), low])
                self.assertEqual([n.pitch for n in load(path).tune], list(self.LINE))

    def test_a_voice_alone_before_the_words(self):
        """It sings two bars, then the words and a second voice under it come: the tune from its first note."""
        low = ('Piano', [[[(48, False)]] for _ in range(7)])
        bars = [[self.bar(k, word=k >= 2)] + ([self.bar(k, False, -5)] if k >= 2 else []) for k in range(7)]
        self.assertEqual([n.pitch for n in load(self.parts([('Voices', bars), low])).tune], list(self.LINE))

    def test_a_choir_on_two_staves_is_told_as_it_is_read(self):
        """Words in every voice: the voice taken, and where another is, as the report says; the parts it offers can be
        named (a part of the other voices is no name of the file's)."""
        women = [[self.bar(k), self.bar(k, up=-5)] for k in range(7)]
        men = [[self.bar(k, up=-12), self.bar(k, up=-24)] for k in range(7)]
        held = [
            [[(p, k != 2 or j % 2 == 0) for j, (p, _) in enumerate(self.bar(k))], self.bar(k, up=-5)] for k in range(7)
        ]
        for name, staff, wanted, told in (
            ('a word a note', women, list(self.LINE), 'voice 1;'),
            (
                'the sopranos hold a word in bar 3',
                held,
                [p - 5 * (8 <= k < 12) for k, p in enumerate(self.LINE)],
                'voice 1, voice 2 in bar 3;',
            ),
        ):
            with self.subTest(name):
                path = self.parts([('SA', staff), ('TB', men)])
                song = load(path)
                self.assertEqual([n.pitch for n in song.tune], wanted)
                notes = ' '.join(song.reading['notes'])
                self.assertIn(f'of SA the voice with the words ({told}', notes)
                offered = re.search(r'the parts: ([^;)]*)', notes).group(1).split(', ')
                self.assertEqual(offered, ['SA', 'TB'])
                voices = re.findall(r'--tune=(\S+?)[;,)\s]', notes)
                self.assertEqual(sorted(set(voices)), ['P1:1', 'P1:2', 'P2:1', 'P2:2'])
                for part in offered + voices:
                    self.assertTrue(load(path, tune=part).tune, part)

    def test_the_voices_offered_are_those_a_part_has(self):
        """A staff whose voices are numbered 1 and 3: the report offers those, never a 2, and each can be named."""
        women = [[self.bar(k), None, self.bar(k, up=-5)] for k in range(7)]
        men = [[self.bar(k, up=-12), self.bar(k, up=-24)] for k in range(7)]
        path = self.parts([('SA', women), ('TB', men)])
        song = load(path)
        self.assertEqual([n.pitch for n in song.tune], list(self.LINE))
        voices = re.findall(r'--tune=(\S+?)[;,)\s]', ' '.join(song.reading['notes']))
        self.assertEqual(sorted(set(voices)), ['P1:1', 'P1:3', 'P2:1', 'P2:2'])
        for part in voices:
            self.assertTrue(load(path, tune=part).tune, part)

    def test_the_top_voice_of_the_first_part_keeps_the_tune_in_every_bar(self):
        """Without words: a second voice that comes for a few bars, under the tune or over it, takes no bar from it."""

        def under_a_high_chorus(k):
            return [self.bar(k, False, 12 * (k > 3)), self.bar(k, False, 7) if k > 3 else None]

        def over_the_last_bar(k):
            return [self.bar(k, False), self.bar(k, False, 12) if k == 6 else None]

        def going_on_alone(k):
            return [self.bar(k, False) if k != 3 else None, self.bar(k, False, -4)]

        def after_its_accompaniment(k):
            return [self.bar(k, False) if k > 1 else None, [(p, False) for p in (48, 55, 60, 55)]]

        def in_one_voice_then_in_the_other(k):
            return [self.bar(k, False, -24 * (k > 2)), self.bar(k, False, -24 * (k < 3))]

        line = self.LINE
        for voices, wanted, told in (
            (under_a_high_chorus, [p + 12 * (b > 15) for b, p in enumerate(line)], 'voice 1'),
            (over_the_last_bar, line, 'voice 1'),
            (going_on_alone, [p - 4 * (12 <= b < 16) for b, p in enumerate(line)], 'voice 1, voice 2 in bar 4'),
            (
                after_its_accompaniment,
                line[8:],
                'voice 1, none in bars 1-2, where only a lower voice plays',
            ),
            (in_one_voice_then_in_the_other, line, 'voice 2, voice 1 in bars 1-3'),
        ):
            with self.subTest(voices.__name__):
                low = ('Bass', [[[(36, False)]] for _ in range(7)])
                song = load(self.parts([('Piano', [voices(k) for k in range(7)]), low]))
                self.assertEqual([n.pitch for n in song.tune], list(wanted))
                self.assertIn(f"the tune: Piano, the first part's top voice: {told} (name", song.reading['notes'][0])

    def test_a_voice_over_the_tune_for_four_bars_is_told(self):
        bars = [[self.bar(k % 7, False), self.bar(k % 7, False, 7) if 2 < k < 7 else None] for k in range(9)]
        song = load(self.parts([('Piano', bars), ('Bass', [[[(36, False)]] for _ in range(9)])]))
        self.assertEqual([n.pitch for n in song.tune], [p for k in range(9) for p, _ in self.bar(k % 7)])
        self.assertIn('voice 1, but under voice 2 in bars 4-7 (name', song.reading['notes'][0])

    def test_a_note_held_into_a_bar_is_on_top_there(self):
        """Its voice has the tune on through that bar, over the one that begins there."""
        bars = [(4.0 * k, 4.0 * k + 4) for k in range(3)]
        held = {'1': [(0.0, 8.0, 76), (8.0, 4.0, 74)], '2': [(4.0, 4.0, 60), (8.0, 4.0, 59)]}
        self.assertEqual(melody.leading(held, bars), (['1', '1', '1'], ['1', '1', '1']))

    def test_a_score_of_one_or_two_parts_of_chords_alone_is_refused(self):
        """As a MIDI file is: the top of chords struck again is no tune, with a bass under them or not; named, it is."""
        tops = [((60, 64, 67), (60, 65, 69), (59, 62, 67), (60, 64, 67))[k % 4] for k in range(7)]
        chords = ('Chords', [[[(c, False)] * 4] for c in tops])
        bass = ('Bass', [[[(36 + (0, 5, 7, 0)[k % 4], False)]] for k in range(7)])
        for parts in ([chords], [chords, bass]):
            path = self.parts(parts)
            with self.subTest(parts=len(parts)):
                with self.assertRaises(ValueError) as refused:
                    load(path)
                self.assertIn('has no tune', str(refused.exception))
                self.assertEqual(len(load(path, tune='P1').tune), 28)

    def test_three_parts_of_chords_are_refused(self):
        chords = [(name, [[[(p, False)]] for p in (48, 53, 55, 48) * 2]) for name in ('A', 'B', 'C')]
        struck = [(n, [[v * 4 for v in voices] for voices in bars]) for n, bars in chords]
        with self.assertRaises(ValueError) as refused:
            load(self.parts([(n, [[v, [(p + 4, w) for p, w in v]] for (v,) in bars]) for n, bars in struck]))
        self.assertRegex(str(refused.exception), 'has no tune.*A, B, C')

    def test_a_locked_or_chosen_row_keeps_its_voice_when_another_is_named(self):
        """A choir's descant taken with --tune=P1:1, the plan built with --tune=P1:2 (the voice with the words): a locked
        row, and a row that names notes of the descant, keep its notes (its part now the other voices', a third above it
        among them), and auto --plan keeps the locked row and says so."""
        low = ('Piano', [[[(48, False)]] for _ in range(7)])
        voices = [[self.bar(k, False, 7), self.bar(k), self.bar(k, False, 12)] for k in range(7)]
        path = self.parts([('Choir', voices), low])
        code, _, err = helpers.run('auto', path, '1', self.folder / 'first', '--form=own', '--tune=P1:1')
        self.assertEqual(code, 0, err)

        def row_one(folder):
            arr = json.loads((self.folder / folder / 'arrangement.json').read_text(encoding='utf-8'))
            return [
                (e['tune'].split('/')[-1], e['pitch']) for e in arr['events'] if e['kind'] == 'tune' and e['row'] == 0
            ]

        first = row_one('first')
        self.assertGreaterEqual(len(first), 4)
        plan = json.loads((self.folder / 'first' / 'plan.json').read_text(encoding='utf-8'))
        row = plan['rows'][0]
        self.put('lock.json', json.dumps({**plan, 'rows': [{**row, 'lock': True}] + plan['rows'][1:]}))
        chosen = {**row, 'tune': {**row['tune'], 'notes': [i for i, _ in first[:3]]}}
        self.put('chosen.json', json.dumps({**plan, 'rows': [chosen] + plan['rows'][1:]}))
        for name, kept in (('lock', first), ('chosen', first[:3])):
            code, _, err = helpers.run('build', path, self.folder / f'{name}.json', self.folder / name, '--tune=P1:2')
            self.assertEqual(code, 0, err)
            self.assertEqual(row_one(name), kept, name)
        lock = '--plan=' + str(self.folder / 'lock.json')
        code, _, err = helpers.run('auto', path, '1', self.folder / 'again', '--form=own', lock, '--tune=P1:2')
        self.assertEqual(code, 0, err)
        self.assertEqual(row_one('again'), first)
        said = (self.folder / 'again' / 'report.txt').read_text(encoding='utf-8')
        self.assertIn('locked rows kept as they were: 1\n', said)


class TheReadmesSheet(Reading):
    def test_every_readmes_lead_sheet_reads_as_it_stands(self):
        """A reader copies it out of the page to try it."""
        pages = sorted(helpers.ROOT.glob('README*.md'))
        self.assertEqual(len(pages), 9)
        for page in pages:
            sheet = re.search(r'(?ms)^```text\n(title: .*?)^```', page.read_text(encoding='utf-8')).group(1)
            song = load(self.put('sheet.txt', sheet))
            self.assertEqual((len(song.bars), len(song.tune), len(song.chords)), (4, 15, 5), page.name)


class Recognised(Reading):
    """A file without chord symbols: the chords are read from its notes."""

    def test_chords_from_the_notes_of_a_band(self):
        chords, bass = [], []
        for c in self.song.chords:
            tones = sorted(60 + (p - 60) % 12 for p in c.pcs)
            chords += [(c.start, c.end - c.start, p) for p in tones]
            bass.append((c.start, c.end - c.start, 36 + (c.bass - 36) % 12))
        song = load(self.put('band.mid', helpers.midi_file([self.tune, chords, bass], tempo=120, meter=(3, 4))))
        self.assertEqual([n.pitch for n in song.tune], [p for _, _, p in self.tune])
        want = {c.start: c.root for c in self.song.chords}
        got = {round(c.start, 3): c.root for c in song.chords}
        agreed = sum(got.get(at) == root for at, root in want.items())
        self.assertGreaterEqual(agreed, len(want) - 2, (want, got))  # a chord of one beat may go by unheard

    def test_the_tune_can_be_named(self):
        words = [(c.start, 6, c.symbol) for c in self.song.chords]
        low = [(on, d, p - 24) for on, d, p in self.tune]
        high = [(b.start, b.end - b.start, 84) for b in self.song.bars]
        path = self.put('two.mid', helpers.midi_file([low, high], tempo=120, meter=(3, 4), words=words))
        names = [str(t['id']) for t in load(path).project['tracks']]
        tunes = {name: [n.pitch for n in load(path, tune=name).tune] for name in names}
        self.assertIn([p for _, _, p in low], tunes.values())
        self.assertIn([84] * len(self.song.bars), tunes.values())


class WhoHasTheTune(Reading):
    """A MIDI file says no more than its notes, and the names of its tracks where it has them."""

    def setUp(self):
        super().setUp()
        self.line = [p for _, _, p in self.tune]
        self.right = [(on, d, p - k) for on, d, p in self.tune for k in (0, 4, 7)]
        self.left = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (40, 47)]

    def tune_in(self, tracks, **more):
        path = self.put('who.mid', helpers.midi_file(tracks, tempo=120, meter=(3, 4)))
        return [n.pitch for n in load(path, **more).tune]

    def test_a_pianos_right_hand_in_chords(self):
        """On top of them, whether the hands are on two tracks or on one."""
        self.assertEqual(self.tune_in([self.left, self.right]), self.line)
        both = self.tune_in([self.left + self.right])
        self.assertNotIn('its line', load(self.folder / 'who.mid').described())  # (every stroke has the tune on top)
        off = [(on + 0.5, d, p) for on, d, p in self.left if p == 40]
        self.tune_in([off + self.right])
        self.assertIn('strokes of', load(self.folder / 'who.mid').described()['its line'])
        self.assertGreater(sum(a == b for a, b in zip(both, self.line)), 0.9 * len(self.line))

    def test_a_players_legato_loses_no_note(self):
        """Keys held a little into the next one: one such overlap in a song lost notes elsewhere in it."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (48, 52, 55)]
        for long in (0.05, 0.07, 0.2, 0.45):
            legato = [(on, d + long, p) for on, d, p in self.tune]
            once = [(on, d + (long if k == 2 else 0), p) for k, (on, d, p) in enumerate(self.tune)]
            for held in (legato, once):
                self.assertEqual(self.tune_in([held, chords]), self.line, long)
                self.assertEqual(self.tune_in([held, chords], tune='channel_1'), self.line, long)
        under = [(b * 3.0, 3.0, p) for b in range(4) for p in (41, 45, 48)]
        for pitches in ((72, 74, 64, 74), (72, 60, 72, 76), (79, 65, 77, 62), (60, 76, 62, 79)):
            leaps = [(k * 1.0, 1.07 if k == 2 else 1.0, p) for k, p in enumerate(pitches * 3)]
            self.assertEqual(self.tune_in([leaps, under], tune='channel_1'), list(pitches * 3), pitches)

    def test_not_the_highest_part(self):
        """Bells over the tune, one pattern in every bar, and chords held under it."""
        bells = [(b.start + k / 2, 0.5, 96 + (0, 4, 7, 4)[k % 4]) for b in self.song.bars for k in range(6)]
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (60, 64, 67)]
        self.assertEqual(self.tune_in([bells, chords, self.tune]), self.line)

    def test_a_tune_that_passes_to_another_part(self):
        half = self.song.bars[len(self.song.bars) // 2].start
        first = [n for n in self.tune if n[0] < half]
        then = [(on, d, p - 12) for on, d, p in self.tune if on >= half]
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (48, 52, 55)]
        got = self.tune_in([first, chords, then])
        self.assertEqual([p % 12 for p in got], [p % 12 for p in self.line])

    def test_a_phrase_of_the_tune_in_octaves_or_chords(self):
        """A note a bar, between two bars of rest, over a pad: it was taken for held chords, and the phrase was lost."""
        end, slow = self.song.bars[-1].end, (77, 74, 71, 72)
        pad = [(k * 3.0, 3.0, p) for k in range(22) for p in (48, 52, 55)]
        after = [(on + end + 18, d, p) for on, d, p in self.tune]
        for name, under in (('octaves', (0, 12)), ('thirds', (0, 4)), ('sixths', (0, 9)), ('chords', (0, 4, 7))):
            with self.subTest(name):
                phrase = [(end + 3 + 3 * k, 3.0, p - d) for k, p in enumerate(slow) for d in under]
                self.assertEqual(self.tune_in([self.tune + phrase + after, pad]), [*self.line, *slow, *self.line])

    def test_the_report_names_bars_in_which_nobody_has_the_tune(self):
        """Where only a pad goes on: a phrase the reader missed would lie there too. One bar's rest is not named."""
        end = self.song.bars[-1].end
        pad = [(k * 3.0, 3.0, p) for k in range(21) for p in (48, 52, 55)]
        for rests, told in ((4, '; none in bars 9-12, where channel_2 plays'), (1, '')):
            with self.subTest(rests=rests):
                after = [(on + end + 3 * rests, d, p) for on, d, p in self.tune]
                self.tune_in([self.tune + after, [n for n in pad if n[0] < 2 * end + 3 * rests]])
                code, _, err = helpers.run('auto', self.folder / 'who.mid', '3', self.folder / f'out{rests}')
                self.assertEqual(code, 0, err)
                said = (self.folder / f'out{rests}' / 'report.txt').read_text(encoding='utf-8')
                self.assertIn(f'read: the tune: channel_1 (melody){told}\n', said)

    def test_a_tune_that_goes_to_another_part_and_back(self):
        """At any bar, for any number of bars: while a player rests the other one has it, and then it comes back."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (48, 52, 55)]
        starts = [b.start for b in self.song.bars]
        for a in range(1, len(starts)):
            for b in range(a + 1, len(starts) + 1):
                end = starts[b] if b < len(starts) else 1e9
                other = [n for n in self.tune if starts[a] <= n[0] < end]
                one = [n for n in self.tune if n not in other]
                with self.subTest(bars=(a + 1, b)):
                    self.assertEqual(self.tune_in([one, chords, other]), self.line)
        said = load(self.folder / 'who.mid').described()['the tune']
        self.assertRegex(
            said, r'^channel_1 in bars 1-7; channel_3 in bar 8$|^channel_1 in bars 1-7; channel_3 in bars 8$'
        )

    def test_an_answer_of_a_bar_far_below(self):
        """Two octaves under the tune, for the one bar in which it rests: nobody else can have it."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (60, 64, 67)]
        for k in range(1, len(self.song.bars) - 1):
            a, b = self.song.bars[k].start, self.song.bars[k].end
            low = [(on, d, p - 24) for on, d, p in self.tune if a <= on < b]
            rest = [n for n in self.tune if not a <= n[0] < b]
            want = [p - 24 * (a <= on < b) for on, _, p in self.tune]
            with self.subTest(bar=k + 1):
                self.assertEqual(self.tune_in([rest, chords, low]), want)

    def test_a_tune_that_passes_away_from_the_bar_line(self):
        """The second player begins with an upbeat, or takes over inside a bar."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (48, 52, 55)]
        for cut in (5.0, 7.5, 8.0, 12.5, 13.0, 17.0, 19.0, 20.0):
            self.assertIn(cut, [on for on, _, _ in self.tune])
            first, then = [n for n in self.tune if n[0] < cut], [n for n in self.tune if n[0] >= cut]
            with self.subTest(cut=cut):
                self.assertEqual(self.tune_in([first, chords, then]), self.line)

    def test_a_tune_passed_on_inside_a_bar_and_back(self):
        """From the last beat of a bar to the second of the next, in a part that plays nothing else, while the first part
        plays on in both bars: the tune keeps those notes."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (48, 52, 55)]
        bars, tried = self.song.bars, 0
        for k in range(1, len(bars) - 2):
            a, b = bars[k].start + 2, bars[k + 1].start + 2
            other = [n for n in self.tune if a <= n[0] < b]
            one = [n for n in self.tune if n not in other]
            if (
                not other
                or not any(bars[k].start <= n[0] < a for n in one)
                or not any(b <= n[0] < bars[k + 1].end for n in one)
            ):
                continue
            tried += 1
            with self.subTest(bar=k + 1):
                self.assertEqual(self.tune_in([one, chords, other]), self.line)
                said = load(self.folder / 'who.mid').described()['the tune']
                self.assertRegex(said, r'^channel_1 in bars? [0-9, -]+; channel_3 in bars? [0-9-]+$')
        self.assertGreaterEqual(tried, 3)

    def test_another_part_in_a_rest_of_the_tune_that_is_no_relay(self):
        """Inside a bar where the tune rests: a run two octaves under it is not the tune; nor, by the rule itself, one close to
        it from a part that sounds with the tune beside the rest, which alone there would be."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (48, 52, 55)]
        bars = self.song.bars
        k = next(
            k for k in range(1, len(bars) - 2) if any(bars[k].start <= n[0] < bars[k].start + 2 for n in self.tune)
        )
        a, b = bars[k].start + 2, bars[k + 1].start + 2
        given = [n for n in self.tune if a <= n[0] < b]
        one = [n for n in self.tune if n not in given]
        low = [(on, d, p - 24) for on, d, p in given]
        self.assertEqual(self.tune_in([one, chords, low]), [p for on, _, p in one])
        line, run = ([(on, d, p, 80) for on, d, p in x] for x in (one, given))
        self.assertEqual([x[2] for x in melody.fills(line, {'alone': run})], ['alone'])
        beside = [(on, d, p - 5, 80) for on, d, p in one if a - 3 <= on < a]
        self.assertEqual(melody.fills(line, {'beside': beside + run}), [])

    def test_a_tune_held_over_softer_notes_it_never_meets(self):
        """One key at a time: the tune's held while the others, softer and close under it, are struck between."""
        tune = [(k * 1.0, 1.0, (76, 77, 79, 76, 74, 76, 77, 79)[k % 8], 96) for k in range(24)]
        between = [(k + 0.5, 0.5, (67, 64)[k % 2], 60) for k in range(24)]
        self.assertEqual(self.tune_in([tune + between]), [p for _, _, p, _ in tune])
        late = [(b * 3 + 0.25, 2.5, (76, 74, 76, 79, 77, 76, 74, 72)[b], 100) for b in range(8)]
        quick = [(b * 3 + k * 0.5, 0.5, (60, 64, 67)[k % 3], 64) for b in range(8) for k in range(6)]
        self.assertEqual(self.tune_in([late + quick]), [p for _, _, p, _ in late])

    def test_long_notes_over_quick_ones_as_loud_are_taken_and_doubted(self):
        """Nothing is struck together and nothing is softer: every note is taken, and the report says which are held under."""
        late = [(b * 3 + 0.25, 2.5, (76, 74, 76, 79, 77, 76, 74, 72)[b]) for b in range(8)]
        quick = [(b * 3 + k * 0.5, 0.5, (60, 64, 67)[k % 3]) for b in range(8) for k in range(6)]
        self.assertEqual(len(self.tune_in([late + quick])), 56)
        said = load(self.folder / 'who.mid').described()['a doubt']
        self.assertIn(
            '40 of the 56 notes of channel_1 are struck while a higher one of it, twice as long, sounds on (bars 1-8)',
            said,
        )

    def test_a_piano_on_one_track(self):
        """The tune over the accompaniments pianists play, struck with it, between its notes or under them."""
        bar = 3.0
        under = {
            'a bass off the beat': lambda b: [(b + k + 0.5, 0.4, 43 if k else 36) for k in range(3)],
            'an Alberti bass': lambda b: [(b + k / 2, 0.5, (48, 55, 52, 55)[k % 4]) for k in range(6)],
            'sixteenths': lambda b: [(b + k / 4, 0.25, (48, 52, 55, 52)[k % 4]) for k in range(12)],
            'bass and chords': lambda b: [(b, 1.0, 36)] + [(b + k, 1.0, p) for k in (1, 2) for p in (52, 55)],
            'chords held': lambda b: [(b, bar, p) for p in (43, 48, 52)],
            'chords off the beat': lambda b: [(b + k + 0.5, 0.5, p) for k in range(3) for p in (52, 55)],
        }
        let_go, legato = [(on, d * 0.95, p) for on, d, p in self.tune], [(on, d + 0.15, p) for on, d, p in self.tune]
        for name, play in under.items():
            for touch, sung in (('let go', let_go), ('legato', legato)):
                with self.subTest(accompaniment=name, touch=touch):
                    got = self.tune_in([sung + [n for b in self.song.bars for n in play(b.start)]])
                    if name == 'sixteenths':  # where the tune rests one of them may be taken for it
                        rest = iter(got)
                        self.assertTrue(all(p in rest for p in self.line), got)
                        self.assertLessEqual(len(got), len(self.line) + 2)
                    else:
                        self.assertEqual(got, self.line)

    def test_a_piano_whose_keys_ring_on_keeps_its_tune(self):
        """A recording turned into notes holds each key as long as the pedal did: half of the tune lay under a higher note
        of it that sounded on, and was taken for the accompaniment."""
        broken = [(k / 2, 0.5, (48, 55, 52, 55)[k % 4]) for b in range(8) for k in range(6 * b, 6 * b + 6)]
        both = sorted(self.tune + broken)
        again = lambda i: next((on for on, _, pitch in both[i + 1 :] if pitch == both[i][2]), 24.0)
        for name, until in (('a beat more', lambda on, d: on + d + 1), ('to the bar', lambda on, d: on - on % 3 + 3)):
            with self.subTest(held=name):
                held = [(on, min(max(d, until(on, d) - on), again(i) - on), p) for i, (on, d, p) in enumerate(both)]
                rest = iter(self.tune_in([held]))
                self.assertTrue(all(p in rest for p in self.line))
                self.assertIn('whose keys ring on', load(self.folder / 'who.mid').described()['its line'])

    def test_the_top_key_of_a_chord_is_its_tune(self):
        """One leap in a right hand that plays in chords: the note under it was nearer, and was taken."""
        tops = [64, 72, 65, 64, 62, 64, 65, 67] * 3
        chords = [(k * 1.0, 1.0, p) for k, t in enumerate(tops) for p in (t, 64 if t == 72 else t - 5)]
        left = [(k * 3.0, 3.0, p) for k in range(8) for p in (36, 43)]
        self.assertEqual(self.tune_in([chords, left]), tops)

    def test_picked_strings_that_ring_keep_every_note(self):
        riff = [(k / 2, 1.5, (73, 69, 64, 71, 69, 64)[k % 6]) for k in range(48)]
        bass = [(k * 3.0, 3.0, 33) for k in range(8)]
        self.assertEqual(self.tune_in([riff, bass], tune='channel_1'), [p for _, _, p in riff])

    def test_a_thumbs_bass_now_and_then_is_not_the_tune(self):
        """A guitar played with the fingers: the thumb's notes lie far under the line, seldom struck with it."""
        line = [(1.0, 57), (1.5, 60), (2.5, 62), (4.0, 57), (6.5, 59), (8.5, 60), (9.5, 59), (10.0, 57), (11.0, 55)]
        bars = [(on + 12 * k, 0.5, p + 12) for k in range(2) for on, p in line]
        thumb = [(on + 12 * k, 0.8, p) for k in range(2) for on, p in ((0.0, 38), (3.0, 45), (6.5, 43), (7.5, 45))]
        pads = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (50, 53)]
        self.assertEqual(self.tune_in([bars + thumb, pads], tune='channel_1'), [p for _, _, p in bars])

    def test_a_low_note_of_the_tune_under_one_that_rings(self):
        """The thumb's register goes; what the fingers play above it is the tune, whatever rings over it."""
        fingers = [(1.0, 0.46, 57), (1.5, 0.96, 59), (2.5, 2.4, 62), (4.0, 1.4, 54)]
        thumb = [(0.0, 1.95, 38), (3.0, 0.8, 45)]
        both = [(on + 6 * k, d, p) for k in range(4) for on, d, p in fingers + thumb]
        pads = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (50, 53)]
        self.assertEqual(self.tune_in([both, pads], tune='channel_1'), [57, 59, 62, 54] * 4)

    def test_a_run_in_octaves_that_dies_away_is_whole(self):
        run = [
            (k / 4, 0.25, 84 - (0, 1, 3, 5, 7, 8, 10, 12)[k % 8] - 12 * (k // 8 % 3), 112 - 3 * (k % 24))
            for k in range(96)
        ]
        low = [(on, d, p - 12, v) for on, d, p, v in run]
        pads = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (50, 53)]
        self.assertEqual(self.tune_in([run + low, pads], tune='channel_1'), [p for _, _, p, _ in run])

    def test_long_notes_over_quick_ones(self):
        """Struck with one key in eight of the accompaniment's, and over all of them."""
        tune = [(k * 2.0, 1.9, p) for k, p in enumerate((76, 74, 72, 74, 76, 79, 77, 76, 74, 72, 71, 72))]
        under = [(k / 4, 0.25, (60, 55, 64, 55)[k % 4]) for k in range(96)]
        self.assertEqual(self.tune_in([tune + under]), [p for _, _, p in tune])

    def test_a_line_in_two_registers_is_taken_whole_and_doubted(self):
        both = sorted([(k * 1.0, 0.4, 72 + k % 5) for k in range(24)] + [(k + 0.5, 0.4, 43 + k % 3) for k in range(24)])
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (55, 59)]
        self.assertEqual(self.tune_in([both, chords], tune='channel_1'), [p for _, _, p in both])
        said = load(self.folder / 'who.mid', tune='channel_1').described()
        self.assertIn('goes to and fro between two registers', said['a doubt'])

    def test_a_soft_bass_between_short_notes_is_not_the_tune(self):
        """Nothing is held, but the low notes are the softer ones."""
        short = [(k * 1.0, 0.4, 72 + k % 5, 96) for k in range(24)]
        bass = [(k + 0.5, 0.4, 43 + k % 3, 60) for k in range(24)]
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (55, 59)]
        self.assertEqual(self.tune_in([short + bass, chords], tune='channel_1'), [p for _, _, p, _ in short])

    def test_chords_struck_again_and_again_are_no_tune(self):
        struck = [(k * 1.0, 0.9, p + k // 6 % 2) for k in range(24) for p in (60, 64, 67)]
        with self.assertRaises(ValueError) as refused:
            self.tune_in([struck])
        self.assertIn('has no tune', str(refused.exception))
        self.assertEqual(len(self.tune_in([struck], tune='channel_1')), 24)

    def test_a_bell_that_tolls_beside_the_tune_is_the_tune(self):
        """One short note a bar over held chords reads as no tune, and it is the part that has the tune before or after it."""
        bars, end = len(self.song.bars), self.song.bars[-1].end
        chords = [(k * 3.0, 3.0, p) for k in range(2 * bars) for p in (48, 52, 55)]
        toll = [(k * 3.0, 0.25, 60) for k in range(bars)]
        for first, then in ((toll, self.tune), (self.tune, toll)):
            part = [*first, *((on + end, d, p) for on, d, p in then)]
            self.assertEqual(self.tune_in([part, chords]), [p for _, _, p in part])

    def test_chords_alone_are_refused_and_the_parts_named(self):
        """Chords over a bass that holds one note, or moves a bar at a time under them: no tune."""
        chords = [(b.start, b.end - b.start, p) for b in self.song.bars for p in (60, 64, 67)]
        moving = [(b.start, b.end - b.start, 36 + (0, 5, 7, 2)[k % 4]) for k, b in enumerate(self.song.bars)]
        for bass in ([(b.start, b.end - b.start, 36) for b in self.song.bars], moving):
            with self.subTest(moves=bass is moving):
                with self.assertRaises(ValueError) as refused:
                    self.tune_in([chords, bass])
                said = str(refused.exception)
                self.assertIn('has no tune', said)
                names = said.rsplit(': ', 1)[1].rstrip(')').split(', ')
                self.assertEqual(len(names), 2, said)
                self.assertEqual(len(self.tune_in([chords, bass], tune=names[0])), len(self.song.bars))


class TwoWhoLeadByTurns(Reading):
    """A score of two players, or of a singer and players: where the one who has the tune rests, the other's line is the
    tune; what an accompaniment plays on alone is not."""

    ASKS = [(72, 1), (76, 1), (79, 1), (76, 1), (69, 1), (72, 1), (76, 2), (77, 1), (76, 1), (74, 1), (72, 1), (74, 4)]
    ANSWERS = [(67, 0.5), (69, 0.5), (72, 1), (74, 1), (76, 1), (76, 2), (72, 2)]
    ANSWERS += [(69, 1), (72, 1), (77, 1), (76, 1), (74, 4)]
    RESTS = [(None, 4)] * 4
    HOLDS = [(60, 4), (60, 4), (65, 4), (62, 4)]
    BASS = [(48, 2), (52, 2), (45, 2), (48, 2), (41, 2), (45, 2), (43, 2), (47, 2)]
    MOVES = [(48, 1), (52, 0.5), (55, 0.5), (57, 1), (55, 1), (45, 1.5), (48, 0.5), (52, 1), (50, 1)]
    MOVES += [(41, 1), (45, 0.5), (48, 0.5), (50, 1), (48, 1), (43, 1), (47, 0.5), (50, 0.5), (47, 2)]

    def score(self, parts, words=0):
        """A MusicXML file of these parts, {name: [(pitch or None, quarters)]}, in 4/4; so many of them have `words`."""
        out = ['<score-partwise version="4.0"><part-list>']
        out += [f'<score-part id="P{k}"><part-name>{name}</part-name></score-part>' for k, name in enumerate(parts, 1)]
        out.append('</part-list>')
        for k, notes in enumerate(parts.values(), 1):
            out.append(f'<part id="P{k}"><measure number="1"><attributes><divisions>4</divisions><time>')
            out.append('<beats>4</beats><beat-type>4</beat-type></time></attributes>')
            at = 0
            for pitches, long in notes:
                if at and at % 4 == 0:
                    out.append(f'</measure><measure number="{at // 4 + 1:.0f}">')
                for i, pitch in enumerate(pitches if isinstance(pitches, tuple) else (pitches,)):
                    step = STEPS[(pitch or 0) % 12]
                    alter = '<alter>1</alter>' if '#' in step else ''
                    key = f'<pitch><step>{step[0]}</step>{alter}<octave>{(pitch or 0) // 12 - 1}</octave></pitch>'
                    word = '<lyric><text>la</text></lyric>' if k <= words and pitch else ''
                    out.append(f'<note>{"<chord/>" if i else ""}{key if pitch else "<rest/>"}')
                    out.append(f'<duration>{long * 4:.0f}</duration>{word}</note>')
                at += long
            out.append('</measure></part>')
        return load(self.put('turns.musicxml', ''.join(out) + '</score-partwise>'))

    def tune_of(self, song):
        return [n.pitch for n in song.tune], next(x for x in song.reading['notes'] if x.startswith('the tune'))

    def test_the_second_player_has_the_tune_where_the_first_rests_or_only_holds(self):
        both = [p for p, _ in self.ASKS + self.ANSWERS] * 2
        for name, first, second in (
            ('rests', self.RESTS, self.HOLDS),
            ('both rest', self.RESTS, self.RESTS),
            ('holds', self.HOLDS, self.BASS),
        ):
            with self.subTest(name):
                song = self.score({'Flute': (self.ASKS + first) * 2, 'Violin': (second + self.ANSWERS) * 2})
                tune, said = self.tune_of(song)
                self.assertEqual(tune, both)
                turns = 'and where it rests or only holds, Violin in bars 5-8, 13-16'
                self.assertEqual(
                    said, f"the tune: Flute, the first part's top voice, {turns} (name another with --tune=)"
                )

    def test_answers_of_a_bar_and_of_two(self):
        """Not the phrases of the song's own rows: a question of a bar or two and its answer in one phrase."""
        asks = [(72, 1), (76, 1), (79, 1), (76, 1), (77, 1), (76, 1), (74, 2)]
        answers = [(67, 0.5), (69, 0.5), (72, 1), (74, 1), (76, 1), (69, 1), (72, 1), (76, 2)]
        two = {'Flute': (asks + self.RESTS[:2]) * 4, 'Violin': (self.RESTS[:2] + answers) * 4}
        self.assertEqual(self.tune_of(self.score(two))[0], [p for p, _ in asks + answers] * 4)
        one = {
            'Flute': [*asks[:4], (None, 4), *asks[4:], (None, 4)] * 4,
            'Violin': [(None, 4), *answers[:5], (None, 4), *answers[5:]] * 4,
        }
        turns = [*asks[:4], *answers[:5], *asks[4:], *answers[5:]]
        self.assertEqual(self.tune_of(self.score(one))[0], [p for p, _ in turns] * 4)

    def test_an_accompaniment_that_goes_on_alone_is_no_tune(self):
        """Before the tune begins, between its phrases and after it, a line of its own among them, no higher there than
        under the tune; the report says who plays there."""
        triads = ((48, 52, 55, 60), (45, 48, 52, 57), (41, 45, 48, 53), (43, 47, 50, 55))
        figures = {
            'broken chords': [(c[k], 0.5) for c in triads for k in (0, 1, 2, 3, 2, 1, 2, 1)],
            'a figure of the left hand': [(c[k] + 12, 0.5) for c in triads for k in (0, 2, 1, 2, 0, 2, 1, 2)],
            'a walking bass': [(c[k] - 12, 1) for c in triads for k in (0, 1, 2, 1)],
            'a bass': self.BASS,
            'chords': [(c[1:], 1) for c in triads for _ in range(4)],
            'a left hand that moves': self.MOVES,
        }
        for name, figure in figures.items():
            with self.subTest(name):
                flute = self.RESTS + self.ASKS * 2 + self.RESTS + self.ASKS + self.RESTS
                tune, said = self.tune_of(self.score({'Flute': flute, 'Guitar': figure * 6}))
                self.assertEqual(tune, [p for p, _ in self.ASKS] * 3)
                self.assertIn('none in bars 1-4, 13-16, 21-24, where only Guitar plays', said)

    def test_a_tune_beside_a_first_player_who_goes_on_is_told(self):
        """With a broken chord: the first part keeps the tune, and the report says where the second reads more like it."""
        chords = ((60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62))
        goes_on = [(c[k], 0.5) for c in chords for k in (0, 1, 2, 1, 0, 1, 2, 1)]
        song = self.score({'Violin 1': (self.ASKS + goes_on) * 2, 'Violin 2': (self.HOLDS + self.ANSWERS) * 2})
        tune, said = self.tune_of(song)
        self.assertEqual(tune, [p for p, _ in self.ASKS + goes_on] * 2)
        self.assertIn(", the first part's top voice, but Violin 2 reads more like it in bars 5-8, 13-16", said)

    def test_two_parts_of_one_name_are_told_apart(self):
        """A piano's hands, each a part of its own: the left hand is named by its number, and only where it has the tune."""
        path = self.folder / 'turns.musicxml'
        goes_on = [(p + 12, long) for p, long in self.MOVES]
        for right, left in (('Piano', 'Piano'), ('Piano, rh', 'Piano, lh'), ('Right Hand', 'Left Hand')):
            for first in (self.RESTS, goes_on):
                with self.subTest(left, rests=first is self.RESTS):
                    self.score({'one': (self.ASKS + first) * 2, 'two': (self.BASS + self.ANSWERS) * 2})
                    named = (
                        path.read_text(encoding='utf-8').replace('>one<', f'>{right}<').replace('>two<', f'>{left}<')
                    )
                    path.write_text(named, encoding='utf-8')
                    tune, said = self.tune_of(load(path))
                    self.assertNotIn('reads more like it', said)
                    if first is self.RESTS:
                        self.assertEqual(tune, [p for p, _ in self.ASKS + self.ANSWERS] * 2)
                        self.assertIn(f'and where it rests or only holds, {left} (P2) in bars 5-8, 13-16 (name', said)

    def test_a_player_between_a_singers_phrases(self):
        """Beside a piano or not. A piano's chords had been played in its place, or nothing."""
        chords = [((48, 52, 55, 60), 1)] * 4 + [((45, 48, 52, 57), 1)] * 4
        chords += [((41, 45, 48, 53), 1)] * 4 + [((43, 47, 50, 55), 1)] * 4
        sings, plays = (self.ASKS + self.RESTS) * 2, (self.HOLDS + self.ANSWERS) * 2
        for more in ({}, {'Piano': chords * 4}):
            tune, said = self.tune_of(self.score({'Voice': sings, 'Violin': plays, **more}, words=1))
            self.assertEqual(tune, [p for p, _ in self.ASKS + self.ANSWERS] * 2)
            self.assertEqual(
                said, 'the tune: Voice, the part with lyrics, and where it rests, Violin in bars 5-8, 13-16'
            )

    def test_every_player_between_a_singers_phrases(self):
        """Not at the bars of the song's own rows: one of two players was asked, and the other's phrase was lost."""
        sings = [(72, 4)] + (self.ASKS + self.RESTS) * 2 + self.ASKS
        violin = self.RESTS[:1] + self.RESTS + self.ANSWERS + self.RESTS * 3
        oboe = self.RESTS[:1] + self.RESTS * 3 + self.ANSWERS + self.RESTS
        asks, answers = ([p for p, _ in x] for x in (self.ASKS, self.ANSWERS))
        for held in ({}, {'Cello': self.BASS * 5 + self.BASS[:2]}):
            tune, said = self.tune_of(self.score({'Voice': sings, 'Violin': violin, 'Oboe': oboe, **held}, words=1))
            self.assertEqual(tune, [72, *asks, *answers, *asks, *answers, *asks])
            turns = 'Violin in bars 6-9, Oboe in bars 14-17'
            self.assertEqual(said, f'the tune: Voice, the part with lyrics, and where it rests, {turns}')

    def test_a_player_after_two_singers(self):
        low = [(p - 5, long) for p, long in self.ASKS]
        parts = {
            'Soprano': self.ASKS + self.RESTS * 2 + self.ASKS,
            'Alto': self.RESTS + low + self.RESTS * 2,
            'Violin': self.HOLDS * 2 + self.ANSWERS + self.HOLDS,
        }
        tune, said = self.tune_of(self.score(parts, words=2))
        self.assertEqual(tune, [p for p, _ in self.ASKS + low + self.ANSWERS + self.ASKS])
        self.assertIn('the parts with lyrics, and where they rest, Violin in bars 9-12; if it is in', said)

    def test_a_pianos_phrase_between_a_singers(self):
        """The piano's chords under the singer are no tune, the top of its own phrase is."""
        chords = [((48, 55, 60), 4), ((45, 52, 60), 4), ((41, 48, 57), 4), ((43, 50, 59), 4)]
        phrase = [((p - 12, p, p + 12), long) for p, long in self.ANSWERS]
        song = self.score({'Voice': (self.ASKS + self.RESTS) * 2, 'Piano': (chords + phrase) * 2}, words=1)
        tune, said = self.tune_of(song)
        self.assertEqual(tune, [p for p, _ in self.ASKS + [(p + 12, 0) for p, _ in self.ANSWERS]] * 2)
        self.assertIn('and where it rests, Piano in bars 5-8, 13-16', said)

    def test_a_singers_long_notes_stay_the_tune(self):
        """Under a player who moves over them."""
        sings = [(72, 2), (76, 2), (74, 4), (77, 2), (74, 2), (72, 4)] * 4
        over = [(p + 12, long) for p, long in self.ANSWERS] * 4
        tune, said = self.tune_of(self.score({'Voice': sings, 'Violin': over}, words=1))
        self.assertEqual((tune, said), ([p for p, _ in sings], 'the tune: Voice, the part with lyrics'))


class NamedInTheProject(Reading):
    """A project's notes may say which are the tune (their phrase or articulation)."""

    def project(self, notes, loud=None):
        """A project of one piano part of four bars, its notes [(onset, length, pitch, phrase or None)]."""
        made = leadsheet.project(
            'title: P\nmeter: 4/4\ntempo: 100\nsection: a 4\n' + 'C | r/4\nG | r/4\nAm | r/4\nG | r/4\n'
        )
        part = made['tracks'][0]
        part['notes'] = [
            {'id': f'n{k}', 'on': on, 'duration': d, 'pitch': p, **({'phrase': said} if said else {})}
            for k, (on, d, p, said) in enumerate(notes)
        ]
        part['range'] = [min(n[2] for n in notes), max(n[2] for n in notes)]
        part['performance'] = {
            'notes': {f'n{k}': {'velocity': (loud or (lambda n: 80))(n)} for k, n in enumerate(notes)}
        }
        return load(self.put('named.json', json.dumps(made)))

    TOPS = (76, 77, 79, 76, 74, 76, 77, 79, 79, 77, 76, 74, 72, 74, 76, 72)

    def test_in_octaves_over_a_bass(self):
        """Every note of the tune in octaves, the bass between them unnamed: the tune, its notes whole."""
        notes = [(k * 1.0, 1.0, p - o, 'melody') for k, p in enumerate(self.TOPS) for o in (0, 12)]
        notes += [(k + 0.5, 0.5, 36 + 7 * (k % 2), None) for k in range(16)]
        song = self.project(notes)
        self.assertEqual(
            [(n.on, n.dur, n.pitch) for n in song.tune], [(k * 1.0, 1.0, p) for k, p in enumerate(self.TOPS)]
        )

    def test_over_notes_struck_between_close_under_it(self):
        """Struck while the tune's notes sound on, as loud as they are or softer: the tune alone, its notes whole."""
        notes = [(k * 1.0, 1.0, p, 'melody') for k, p in enumerate(self.TOPS)]
        notes += [(k + 0.5, 0.5, (67, 64)[k % 2], None) for k in range(16)]
        wanted = [(k * 1.0, 1.0, p) for k, p in enumerate(self.TOPS)]
        for loud in (None, lambda n: 96 if n[3] else 60):
            with self.subTest(softer=loud is not None):
                self.assertEqual([(n.on, n.dur, n.pitch) for n in self.project(notes, loud).tune], wanted)

    def test_phrases_held_a_little_into_the_next_stay_in_the_line(self):
        """A tune's phrase held into the answer's first note, a short one, over it or under it: the answer is the line's
        too, every note where the same line played dry has it."""
        names = ('tune 1', 'answer 1', 'tune 2', 'answer 2')
        for first in ((79, 81), (71, 72)):
            dry = [(0, 1, 72), (1, 1, 74), (2, 1, 76), (3, 1, 74), (4, 0.25, first[0]), (4.25, 0.75, 77), (5, 1, 76)]
            dry += [(6, 2, 72), (8, 1, 76), (9, 1, 77), (10, 1, 79), (11, 1, 76), (12, 0.25, first[1])]
            dry += [(12.25, 0.75, 79), (13, 1, 77), (14, 2, 76)]
            notes = [(on, d + 0.125 * (on in (3, 11)), p, names[int(on // 4)]) for on, d, p in dry]
            with self.subTest(over=first[0] > 74):
                self.assertEqual([(n.on, n.dur, n.pitch) for n in self.project(notes).tune], dry)

    def test_an_accompaniment_in_one_bar_leaves_the_solo_after_it(self):
        """The tune named in two bars, four soft notes under it in the first, a solo of eight after it, unnamed or a
        phrase of its own: the solo stays, only what was struck under the tune is left out."""
        tune = [(k * 1.0, 1.0, p) for k, p in enumerate(self.TOPS[:8])]
        solo = [(8 + k * 1.0, 1.0, p) for k, p in enumerate((79, 77, 76, 74, 72, 74, 76, 72))]
        under = [(k + 0.5, 0.5, (67, 64)[k % 2]) for k in range(4)]
        for said in (None, 'solo'):
            notes = [(*n, 'melody') for n in tune] + [(*n, None) for n in under] + [(*n, said) for n in solo]
            with self.subTest(solo=said):
                song = self.project(notes, lambda n: 50 if n[0] % 1 else 96)
                self.assertEqual([(n.on, n.dur, n.pitch) for n in song.tune], tune + solo)

    def test_a_note_played_with_the_tune_is_left_out(self):
        """One soft note under a named note, nine tenths of it covered or all, or one struck with the last note of a
        phrase an octave over it and held on: the tune, its notes whole."""
        for long in (1.0, 0.95):
            tune = [(k * 1.0, long, p) for k, p in enumerate(self.TOPS)]
            with self.subTest(long=long):
                song = self.project(
                    [(*n, 'melody') for n in tune] + [(4.5, 0.5, 67, None)], lambda n: 96 if n[3] else 50
                )
                self.assertEqual([(n.on, n.dur, n.pitch) for n in song.tune], tune)
        tune = [(k * 1.0, 1.0, p) for k, p in enumerate(self.TOPS) if k not in (4, 5, 6)]
        song = self.project([(*n, 'melody') for n in tune] + [(3.0, 3.0, 88, None)])  # an octave over it
        self.assertEqual([(n.on, n.dur, n.pitch) for n in song.tune], tune)

    def test_a_lead_lines_phrases_named_otherwise_stay_in_it(self):
        """A phrase called 'tune 1', the next 'answer 2', one after the other: one line, every note of it the tune's."""
        notes = [(k * 1.0, 1.0, p, 'tune 1' if k < 8 else 'answer 2') for k, p in enumerate(self.TOPS)]
        self.assertEqual([n.pitch for n in self.project(notes).tune], list(self.TOPS))


class TheLeadsOfAPlan(Reading):
    """A project's plan names the part that leads each section, or leaves some unnamed: there its melody part leads
    where it has a line of its own, as the music skill reads a plan, and the report names every part taken."""

    HIGH = (79, 81, 83, 81, 79, 77, 76, 77)  # the tune: half notes, high
    MIDDLE = (67, 69, 71, 72, 71, 69, 67, 65)  # the answer: quarter notes off the beat, near the middle

    def project(self, rows, high=None, middle=None, harp=()):
        """Two sections of four bars of 4/4: `high` (role melody) and `middle` (role countermelody), each [(onset,
        length, pitch)], `harp` (role harmony), and the plan's `rows` (None: no plan)."""
        high = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(16)] if high is None else high
        middle = [(k + 0.5, 0.5, self.MIDDLE[k % 8]) for k in range(32)] if middle is None else middle
        given = {'tune': ('melody', high), 'answer': ('countermelody', middle), 'harp': ('harmony', harp)}
        return self.band(rows, **{name: part for name, part in given.items() if part[1]})

    def band(self, rows, **parts):
        """The two sections with `parts`, each name=(role, [(onset, length, pitch)]), and the plan's `rows`."""
        made = leadsheet.project(
            'title: P\nmeter: 4/4\ntempo: 100\nsection: a 4\n'
            + 'C | r/4\nG | r/4\n' * 2
            + 'section: b 4\n'
            + 'Am | r/4\nF | r/4\n' * 2
        )
        made['tracks'] = [
            {
                'id': name,
                'name': name,
                'role': role,
                'notes': [
                    {'id': f'{name}_{k:03d}', 'on': on, 'duration': d, 'pitch': p, **({'phrase': x[0]} if x else {})}
                    for k, (on, d, p, *x) in enumerate(notes)
                ],
            }
            for name, (role, notes) in parts.items()
        ]
        if rows is not None:
            made['plan'] = {'sections': rows}
        return self.put('song.json', json.dumps(made))

    def test_a_section_the_plan_names_no_lead_for_is_its_melody_parts(self):
        """The answer, nearer the middle and as busy, does not take the tune where the plan names no lead."""
        path = self.project([{'section': 'a', 'leads': 'tune'}, {'section': 'b', 'answers': ['answer']}])
        self.assertEqual([(n.part, n.pitch) for n in load(path).tune], [('tune', self.HIGH[k % 8]) for k in range(16)])

    def test_a_plan_of_strengths_alone_leaves_the_tune_to_the_melody_part(self):
        path = self.project([{'section': 'a', 'intensity': 0.5}, {'section': 'b', 'intensity': 0.7}])
        self.assertEqual([n.pitch for n in load(path).tune], [self.HIGH[k % 8] for k in range(16)])

    def test_the_bars_a_plans_spans_leave_are_the_melody_parts(self):
        """Section b's lead is the answer's in its first two bars only: the tune leads in the last two."""
        spans = [{'part': 'answer', 'from': [5, 1], 'to': [7, 1]}]
        path = self.project([{'section': 'a', 'leads': 'tune'}, {'section': 'b', 'leads': spans}])
        got = [(n.part, n.on) for n in load(path).tune if n.on > 16 - 1e-6]
        self.assertEqual({p for p, on in got if on < 24 - 1e-6}, {'answer'})
        self.assertEqual([on for p, on in got if on > 24 - 1e-6], [24.0, 26.0, 28.0, 30.0])

    def test_a_section_left_unnamed_is_counted_to_its_bar_line(self):
        """Six notes of the melody part in two of the four bars of a section the plan names nobody for, before a section
        it names: half its bars, a line of its own there (the bar after the section is not one of them)."""
        first = [(k * 1.0, 1.0, (76, 77, 79, 81, 79, 77)[k]) for k in range(6)]
        high = first + [(16.0 + k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(8)]
        path = self.project([{'section': 'a'}, {'section': 'b', 'leads': 'tune'}], high=high)
        self.assertEqual([n.pitch for n in load(path).tune], [p for _, _, p in high])

    def test_a_melody_part_with_no_line_there_does_not_lead_there(self):
        """Two notes of the melody part in a section the plan names nobody for are no line of its own there, nor six
        quick ones in one of its four bars."""
        first = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(8)]
        for more in ([(16.0, 1.0, 79), (26.0, 1.0, 81)], [(16.0 + k * 0.5, 0.5, 76 + k) for k in range(6)]):
            with self.subTest(more=more):
                path = self.project([{'section': 'a', 'leads': 'tune'}, {'section': 'b'}], high=first + more)
                self.assertEqual([n.pitch for n in load(path).tune], [self.HIGH[k % 8] for k in range(8)])

    def test_two_leads_of_a_section_keep_the_plans_order(self):
        """Where two parts the plan names for a section strike together, the tune is the one it names first."""
        high = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(16)]
        rows = [{'section': x, 'leads': ['tune', 'answer']} for x in ('a', 'b')]
        path = self.project(rows, high=high, middle=[(on, d, p - 12) for on, d, p in high])
        self.assertEqual({n.part for n in load(path).tune}, {'tune'})

    KEYS = [(k * 2.0, 2.0, (76, 77, 79, 77)[k % 4]) for k in range(8)]  # bars 1-4
    LEAD2 = [(16.0 + k * 2.0, 2.0, (79, 81, 83, 81, 79, 77, 76, 77)[k % 8]) for k in range(8)]  # bars 5-8
    COUNTER = [
        (k + 0.5, 0.5, (67, 69, 71, 72, 71, 69, 67, 65)[k % 8]) for k in range(32)
    ]  # bars 1-8, nearer the middle

    def built_again(self, mine=None):
        """A plan made with --tune=keys (the counter's line taken where keys rests), built again with --tune=lead2:
        (the plan, the tune's note ids, the report). `mine` changes the plan's rows first, as a hand would."""
        parts = {
            'keys': ('melody', self.KEYS),
            'lead2': ('melody', self.LEAD2),
            'counter': ('countermelody', self.COUNTER),
        }
        path = self.band(None, **parts)
        code, _, err = helpers.run('auto', path, '3', self.folder / 'keys', '--tune=keys')
        self.assertEqual(code, 0, err)
        plan = json.loads((self.folder / 'keys' / 'plan.json').read_text(encoding='utf-8'))
        self.assertIn('counter', {(r.get('tune') or {}).get('part') for r in plan['rows']})
        for r in plan['rows'] if mine else []:
            mine(r)
        self.put('plan.json', json.dumps(plan))
        code, _, err = helpers.run('build', path, self.folder / 'plan.json', self.folder / 'lead2', '--tune=lead2')
        self.assertEqual(code, 0, err)
        arr = json.loads((self.folder / 'lead2' / 'arrangement.json').read_text(encoding='utf-8'))
        said = (self.folder / 'lead2' / 'report.txt').read_text(encoding='utf-8')
        return plan, {t['id'] for t in arr['tune']}, said

    def test_a_plan_built_again_with_another_tune_takes_it(self):
        """The rows that took the counter's line because nobody led there find their part again: the part asked for is
        the tune wherever it plays, and the counter's line is taken where it rests, as auto takes it."""
        _, taken, said = self.built_again()
        self.assertEqual(sum(f'lead2/lead2_{k:03d}' in taken for k in range(8)), 8)
        self.assertIn('read: the tune: counter in bars 1-4; lead2 in bars 5-8, as asked (--tune)\n', said)

    def test_a_part_a_row_names_by_hand_stays_and_is_told(self):
        """A row whose part was set by hand (its why does not say nobody led there) keeps it, and the report names its
        bars instead of saying the part asked for was taken."""

        def by_hand(r):
            r['why'] = r.get('why', '').replace('; nobody leads here in the song, so the line of counter', '')

        _, taken, said = self.built_again(by_hand)
        self.assertEqual(sum(f'lead2/lead2_{k:03d}' in taken for k in range(8)), 0)
        self.assertIn(
            '; --tune=lead2 was asked, but in bars 5-8 the rows of the plan name another part or no tune\n', said
        )

    def leads_to_change(self):
        """lead (its phrases called call, then answer) and lead3, both of role melody, in every bar; a plan made with
        --tune=lead at setting 3: (the song, the plan, its first row's beats)."""
        lead = [(k * 2.0, 2.0, self.HIGH[k % 8], 'call' if k < 8 else 'answer') for k in range(16)]
        lead3 = [(k * 2.0 + 1, 1.0, self.HIGH[k % 8] - 12) for k in range(16)]
        path = self.band(None, lead=('melody', lead), lead3=('melody', lead3), harp=('harmony', self.COUNTER))
        code, _, err = helpers.run('auto', path, '3', self.folder / 'first', '--tune=lead')
        self.assertEqual(code, 0, err)
        plan = json.loads((self.folder / 'first' / 'plan.json').read_text(encoding='utf-8'))
        row = plan['rows'][0]
        return path, plan, ((row['from'] - 1) * 4, row['to'] * 4)

    def tune_of(self, folder, beats):
        """The parts the arranged tune's notes come from in the song's beats [a, b)."""
        arr = json.loads((folder / 'arrangement.json').read_text(encoding='utf-8'))
        song = {
            n['id']: n['on']
            for t in json.loads((folder.parent / 'song.json').read_text(encoding='utf-8'))['tracks']
            for n in t['notes']
        }
        return {
            t['id'].split('/')[0] for t in arr['tune'] if beats[0] <= song.get(t['id'].split('/')[1], -1) < beats[1]
        }

    def test_a_row_that_names_its_phrases_keeps_them_with_another_tune(self):
        """A row that names the phrase it takes (call, of lead): built again with --tune=lead3, it keeps lead's call."""
        path, plan, beats = self.leads_to_change()
        plan['rows'][0]['tune'] = {**plan['rows'][0]['tune'], 'phrases': ['call']}
        self.put('mine.json', json.dumps(plan))
        code, _, err = helpers.run('build', path, self.folder / 'mine.json', self.folder / 'out', '--tune=lead3')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.tune_of(self.folder / 'out', beats), {'lead'})

    def test_a_locked_row_keeps_its_tune_when_the_tune_is_named_anew(self):
        path, plan, beats = self.leads_to_change()
        plan['rows'][0]['lock'] = True
        self.put('mine.json', json.dumps(plan))
        code, _, err = helpers.run('build', path, self.folder / 'mine.json', self.folder / 'built', '--tune=lead3')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.tune_of(self.folder / 'built', beats), {'lead'})
        code, _, err = helpers.run(
            'auto', path, '3', self.folder / 'auto', f'--plan={self.folder / "mine.json"}', '--tune=lead3'
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(self.tune_of(self.folder / 'auto', beats), {'lead'})
        self.assertIn(
            'locked rows kept as they were: 1\n', (self.folder / 'auto' / 'report.txt').read_text(encoding='utf-8')
        )

    def test_a_locked_row_whose_tune_came_from_two_parts_is_told_it_is_read_anew(self):
        """lead3 has the tune in bars 3-4, lead in bars 5-8: one locked row over all eight bars took its tune from both;
        built with --tune=lead, the report says that row's tune is read anew."""
        lead = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(4)]
        lead += [(16 + k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(8)]
        lead3 = [(8 + k * 1.0, 1.0, self.HIGH[k % 8] - 12) for k in range(8)]
        path = self.band(None, lead=('melody', lead), lead3=('melody', lead3), harp=('harmony', self.COUNTER))
        code, _, err = helpers.run('auto', path, '3', self.folder / 'first')
        self.assertEqual(code, 0, err)
        plan = json.loads((self.folder / 'first' / 'plan.json').read_text(encoding='utf-8'))
        self.assertEqual([(r['from'], r['to']) for r in plan['rows']][:2], [(1, 4), (5, 8)])
        plan['rows'] = [{**plan['rows'][0], 'to': 8, 'lock': True}] + plan['rows'][2:]
        self.put('mine.json', json.dumps(plan))
        code, _, err = helpers.run('build', path, self.folder / 'mine.json', self.folder / 'out', '--tune=lead')
        self.assertEqual(code, 0, err)
        self.assertIn(
            "read: the plan's rows: row 1 (bars 1-8): the tune read anew (it came from more than one part)\n",
            (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8'),
        )

    def test_a_locked_row_read_anew_is_not_said_to_be_kept_as_it_was(self):
        """auto --plan with --tune=lead keeps the locked row whose tune came from both parts, its tune read anew: the
        report says so, with the earlier plan's number and the bars, and does not count it among the rows kept."""
        lead = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(4)]
        lead += [(16 + k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(8)]
        lead3 = [(8 + k * 1.0, 1.0, self.HIGH[k % 8] - 12) for k in range(8)]
        halves = [{'part': 'lead', 'from': [1, 1], 'to': [3, 1]}, {'part': 'lead3', 'from': [3, 1], 'to': [5, 1]}]
        rows = [{'section': 'a', 'leads': halves}, {'section': 'b', 'leads': 'lead'}]
        path = self.band(rows, lead=('melody', lead), lead3=('melody', lead3), harp=('harmony', self.COUNTER))
        code, _, err = helpers.run('auto', path, '3', self.folder / 'first')
        self.assertEqual(code, 0, err)
        plan = json.loads((self.folder / 'first' / 'plan.json').read_text(encoding='utf-8'))
        arr = json.loads((self.folder / 'first' / 'arrangement.json').read_text(encoding='utf-8'))
        mixed = [
            k
            for k in range(len(plan['rows']))
            if len({e['tune'].split('/')[0] for e in arr['events'] if e['kind'] == 'tune' and e['row'] == k}) > 1
        ]
        self.assertTrue(mixed)
        k = mixed[0]
        plan['rows'][k]['lock'] = True
        self.put('mine.json', json.dumps(plan))
        lock = '--plan=' + str(self.folder / 'mine.json')
        code, _, err = helpers.run('auto', path, '3', self.folder / 'out', lock, '--tune=lead')
        self.assertEqual(code, 0, err)
        said = (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8')
        r = plan['rows'][k]
        self.assertIn(
            f"read: the plan's rows: the earlier plan's row {k + 1} (bars {r['from']}-{r['to']}): the tune read anew "
            '(it came from more than one part)\n',
            said,
        )
        self.assertNotIn('locked rows kept as they were', said)

    def test_a_row_naming_notes_of_two_parts_is_read_anew_without_them(self):
        """The row over both parts names four of their notes by hand: built with --tune=lead, its tune is read anew,
        without those notes (all twelve of the lead's), and the report says so."""
        lead = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(4)]
        lead += [(16 + k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(8)]
        lead3 = [(8 + k * 1.0, 1.0, self.HIGH[k % 8] - 12) for k in range(8)]
        path = self.band(None, lead=('melody', lead), lead3=('melody', lead3), harp=('harmony', self.COUNTER))
        code, _, err = helpers.run('auto', path, '3', self.folder / 'first')
        self.assertEqual(code, 0, err)
        plan = json.loads((self.folder / 'first' / 'plan.json').read_text(encoding='utf-8'))
        arr = json.loads((self.folder / 'first' / 'arrangement.json').read_text(encoding='utf-8'))
        ids = [e['tune'].split('/', 1)[1] for e in arr['events'] if e['kind'] == 'tune' and e['row'] in (0, 1)]
        picked = [i for i in ids if i.startswith('lead_')][:2] + [i for i in ids if i.startswith('lead3_')][:2]
        self.assertEqual(len(picked), 4)
        row = {**plan['rows'][0], 'to': 8, 'tune': {**plan['rows'][0]['tune'], 'notes': picked}}
        plan['rows'] = [row] + plan['rows'][2:]
        self.put('mine.json', json.dumps(plan))
        code, _, err = helpers.run('build', path, self.folder / 'mine.json', self.folder / 'out', '--tune=lead')
        self.assertEqual(code, 0, err)
        self.assertIn(
            "read: the plan's rows: row 1 (bars 1-8): the phrases or notes named there left out and the tune read anew "
            '(it came from more than one part)\n',
            (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8'),
        )
        arr = json.loads((self.folder / 'out' / 'arrangement.json').read_text(encoding='utf-8'))
        self.assertEqual(len([e for e in arr['events'] if e['kind'] == 'tune' and e['row'] == 0]), 12)

    def test_a_part_whose_name_begins_another_is_not_that_ones_borrowed_line(self):
        from piano_paraphrase import rules

        why = 'the theme; nobody leads here in the song, so the line of tpt2'
        self.assertIsNone(rules.borrowed(why, 'tpt'))
        self.assertIsNotNone(rules.borrowed(why, 'tpt2'))
        self.assertIsNotNone(rules.borrowed(why + '; the left hand as in the row before', 'tpt2'))

    def test_tune_notes_cut_short_by_the_reading_are_not_put_down_to_the_input(self):
        """A lead whose last note begins a hundredth of a beat before the next lead's first: it is cut there, and the
        report says so, not that the input's notes are short."""
        tune = [(k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(7)] + [(15.99, 1.0, 79)]
        lead2 = [(16.0 + k * 2.0, 2.0, self.HIGH[k % 8] - 2) for k in range(8)]
        rows = [{'section': 'a', 'leads': 'tune'}, {'section': 'b', 'leads': 'lead2'}]
        path = self.band(rows, tune=('melody', tune), lead2=('melody', lead2), harp=('harmony', self.COUNTER))
        code, _, err = helpers.run('auto', path, '2', self.folder / 'out')
        self.assertIn(code, (0, 1), err)
        said = (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8')
        self.assertIn('1 of them cut short where the next note of the tune begins', said)
        self.assertNotIn('the input has tune notes under 60 ms', said)

    def test_a_wish_a_locked_row_does_not_take_is_put_down_to_its_lock(self):
        sheet = self.put('song.txt', helpers.lead_sheet('4/4', 100))
        code, _, err = helpers.run('auto', sheet, '3', self.folder / 'first')
        self.assertEqual(code, 0, err)
        plan = json.loads((self.folder / 'first' / 'plan.json').read_text(encoding='utf-8'))
        k = next(
            k
            for k, r in enumerate(plan['rows'])
            if isinstance(r.get('tune'), dict) and r['tune'].get('set') not in ('octaves', 'none')
        )
        plan['rows'][k]['lock'] = True
        self.put('mine.json', json.dumps(plan))
        self.put('wish.json', json.dumps({'wishes': [{'where': 'all', 'tune': 'octaves'}]}))
        code, _, err = helpers.run(
            'auto',
            sheet,
            '3',
            self.folder / 'out',
            f'--plan={self.folder / "mine.json"}',
            f'--wishes={self.folder / "wish.json"}',
        )
        self.assertEqual(code, 0, err)
        said = (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8')
        self.assertRegex(said, rf'not kept in row {k + 1} \(bars \d+-\d+\): the row is locked and keeps its own')
        self.assertNotIn('a repair changed it there', said)

    def test_the_report_names_a_part_taken_where_nobody_leads(self):
        """No plan: the melody part leads where it plays; the harp's line is taken in the bars before it, and named,
        each part's bars whole across a bar where the tune rests."""
        high = [(16.0 + k * 2.0, 2.0, self.HIGH[k % 8]) for k in range(8) if k not in (4, 5)]
        harp = [(k * 1.0, 1.0, (64, 67, 69, 71, 72, 71, 69, 67)[k % 8]) for k in range(16)]
        path = self.project(None, high=high, middle=[], harp=harp)
        code, _, err = helpers.run('auto', path, '2', self.folder / 'out')
        self.assertEqual(code, 0, err)
        said = (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8')
        self.assertIn('read: the tune: harp in bars 1-4; tune in bars 5-8\n', said)
        self.assertIn(
            '(no tune here) no tune note sounds in the row (the tune rests there, or the row takes none)', said
        )

    def test_a_recognised_chords_number_is_its_margin(self):
        """A MIDI file without chord symbols: each chord recognised is given with its margin over the likeliest of another
        root or kind, no length in beats (a gap where nothing sounds has one)."""
        tune = [(k * 1.0, 1.0, (72, 74, 76, 77)[k % 4]) for k in range(16)]
        tones = ((60, 64, 67), (57, 60, 65), (55, 59, 62), (60, 64, 67))
        chords = [(b * 4.0, 4.0, p) for b in range(4) for p in tones[b]]
        path = self.put('band.mid', helpers.midi_file([tune, chords], tempo=100))
        code, _, err = helpers.run('auto', path, '2', self.folder / 'out')
        self.assertEqual(code, 0, err)
        said = (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8')
        line = next(x for x in said.splitlines() if x.startswith('read: chords: '))
        self.assertIn(
            'each chord with its margin over the likeliest of another root or kind (under 0.5 is unsure)', line
        )
        self.assertRegex(line, r'recognised from the notes[^:]*: bar 1 beat 1 \S+ \(margin [0-9.]+\)')
        self.assertNotIn('beats)', line.split('gaps where no pitched note is held')[0])

    def test_a_chords_margin_is_over_another_root_or_kind(self):
        """Cmaj7 and C6 as likely as each other: a recognised chord's margin is over the likeliest of another root or kind
        (Am9 here), as the report says, not over the next one."""
        from piano_paraphrase import recognise
        from piano_paraphrase.song import Note

        given = ((0, 4, 48), (0, 4, 64), (0, 4, 67), (0, 0.5, 69), (0.5, 0.5, 71))
        weights = recognise.weights([Note(f'n{k}', 'p', on, d, p, 80) for k, (on, d, p) in enumerate(given)], 0, 4)
        ranked = recognise.scored(weights)
        self.assertEqual(ranked[0][0], ranked[1][0])
        root, quality, margin, unsure = recognise.best(weights)
        self.assertEqual((recognise.ROOT[root] + quality, float(margin), unsure), ('Cmaj7', 0.75, False))

    def test_silent_segments_and_gaps_are_told_apart(self):
        """A MIDI file whose parts all rest on each bar's last beat: the summary counts the segments with no pitched note,
        the gaps inside segments are listed under their own name, once."""
        tune = [(b * 4.0 + k, 1.0, (72, 74, 76)[k]) for b in range(4) for k in range(3)]
        tones = ((60, 64, 67), (57, 60, 65), (55, 59, 62), (60, 64, 67))
        chords = [(b * 4.0, 3.0, p) for b in range(4) for p in tones[b]]
        path = self.put('rests.mid', helpers.midi_file([tune, chords], tempo=100))
        code, _, err = helpers.run('auto', path, '2', self.folder / 'out')
        self.assertEqual(code, 0, err)
        said = (self.folder / 'out' / 'report.txt').read_text(encoding='utf-8')
        summary = next(x for x in said.splitlines() if x.startswith('read: chords recognised: '))
        self.assertRegex(summary, r'; segments with no pitched note \(no chord read there\): \d+$')
        self.assertEqual(said.count("gaps where no pitched note is held (the song's pedal not counted)"), 1)
        self.assertRegex(
            said, r"gaps where no pitched note is held \(the song's pedal not counted\): bar 1 beat 4 \(1 beats\)"
        )


class Refused(Reading):
    """What cannot be read is refused in plain words, and nothing of it runs."""

    def refused(self, name, data, *words):
        with self.assertRaises(ValueError) as caught:
            load(self.put(name, data))
        for word in words:
            self.assertIn(word, str(caught.exception))

    def test_a_recording(self):
        self.refused('song.mp3', b'ID3\x04\0\xff\xfb\x90d', 'is a recording, and this program reads notes', 'MIDI')

    def test_another_programs_file(self):
        self.refused('song.mscz', b'PK\x03\x04', 'it reads a lead sheet (.txt), MusicXML', 'save its score as MusicXML')

    def test_broken_files_of_the_kinds_it_reads(self):
        self.refused('song.json', '{"a": ', 'song.json is not valid JSON')
        self.refused('other.json', '{"a": 1}', 'a song is an object with its "clock", "tracks" and "harmony"')
        self.refused('song.mid', b'hello', 'not a Standard MIDI File')
        whole = helpers.midi_file([self.tune], words=[(0, 6, 'C')])
        for cut in (10, 20, len(whole) // 2, len(whole) - 3):
            with self.assertRaises(ValueError, msg=cut):
                load(self.put('cut.mid', whole[:cut]))
        self.refused('song.mxl', b'PK no zip', '.mxl')
        self.refused('empty.txt', '', 'the lead sheet has no bars')

    def test_a_lead_sheets_line_is_named(self):
        head = 'title: x\nmeter: 4/4\ntempo: 100\nsection: a 1\n'
        self.refused('late.txt', head + 'C | C4/5 D4/1\n', 'line 5', "after the bar's 4 beats")
        self.refused('chord.txt', head + 'Cfoo | C4/4\n', "line 5: unknown chord symbol: 'Cfoo'")
        self.refused('note.txt', head + 'C | C4/2 H4/2\n', "line 5: not a pitch: 'H4'")
        for given in ('verse', 'verse eight', 'verse 0', '8'):
            text = f'title: x\nsection: {given}\nC | C4/4\n'
            self.refused('section.txt', text, 'line 2: a section is its name and how many bars it has', repr(given))
        for given in ('120 bpm', 'Allegro', '0', 'nan'):
            text = f'title: x\ntempo: {given}\nC | C4/4\n'
            self.refused('tempo.txt', text, 'line 2: a tempo is a number of beats a minute above 0', repr(given))

    def test_a_tune_without_chords_and_chords_without_a_tune(self):
        self.refused('alone.musicxml', as_musicxml(self.song, chords=False), 'no chords')
        self.refused('rests.txt', 'title: x\nmeter: 4/4\ntempo: 100\nsection: a 1\nC | r/4\n', 'no tune')

    def test_musicxml_entities(self):
        bomb = '<!DOCTYPE a [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        outside = '<!DOCTYPE a [<!ENTITY a SYSTEM "file:///etc/hostname">]>'
        for entity in (bomb, outside):
            text = as_musicxml(self.song).replace('<score-partwise', entity + '<score-partwise', 1)
            self.refused('entities.musicxml', text, 'defines entities of its own')
            packed = io.BytesIO()
            with zipfile.ZipFile(packed, 'w') as z:
                z.writestr('META-INF/container.xml', entity + '<container><rootfile full-path="a.xml"/></container>')
                z.writestr('a.xml', as_musicxml(self.song))
            self.refused('entities.mxl', packed.getvalue(), 'defines entities of its own')

    def test_a_compressed_score_that_unpacks_to_too_much(self):
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as z, z.open('score.xml', 'w') as inside:
            for _ in range((musicxml.LARGEST >> 20) + 1):
                inside.write(b' ' * (1 << 20))
        self.refused('large.mxl', packed.getvalue(), 'larger')


if __name__ == '__main__':
    unittest.main()
