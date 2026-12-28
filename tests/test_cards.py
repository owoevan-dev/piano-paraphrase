"""The techniques: each card is whole and names its source, and each technique can be played with its own pattern."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

from piano_paraphrase import cards, design, idea, profile, rules
from piano_paraphrase.make import arranged, dry
from piano_paraphrase.plan import FIGURES, FILLS, JOINS, OF_IDEA, PIECES, SETTINGS, problems
from piano_paraphrase.song import Song

KINDS = {'left': FIGURES, 'tune': SETTINGS, 'fill': FILLS, 'join': JOINS, 'piece': PIECES}
PLAIN = {'tune': 'single', 'left': 'rock', 'fill': 'none', 'join': 'none'}


def rows_for(song, kind, name):
    """A plan's rows that ask for one technique, on a song of two sections."""
    half, last = len(song.bars) // 2, len(song.bars)
    if kind == 'left':
        asked = {'left': {'fig': name}, 'tune': 'single', 'fill': 'none', 'join': 'none'}
    elif kind == 'tune':
        asked = {**PLAIN, 'tune': {'set': name}, 'left': {'fig': 'hold'}}
    elif kind == 'fill':
        asked = {**PLAIN, 'tune': 'octaves', 'fill': {'kinds': [name], 'amount': 1.0}}
    elif kind == 'join':
        asked = {**PLAIN, 'join': name}
    else:
        asked = PLAIN
    rows = [{'from': 1, 'to': half, **asked}, {'from': half + 1, 'to': last, **asked}]
    if kind != 'piece':
        return rows
    if name == 'tag_ending':  # the last two bars again, softly and an octave higher
        tag = {'from': last - 1, 'to': last, 'piece': name, 'tune': {'set': 'single', 'octave': 1}, 'dyn': 46}
        return [*rows, {**PLAIN, 'left': 'hold', **tag}]
    if name in OF_IDEA:  # four bars on the chords of the song's first four, before it, inside it or after it
        mine = {**PLAIN, 'insert': 4, 'piece': name, 'chords': design.symbols(song, song.bars[:4]), 'energy': 0.3}
        at = {'idea_opening': 0, 'idea_passage': 1, 'idea_ending': 2}[name]
        return [*rows[:at], mine, *rows[at:]]
    inserted = {'insert': 2 if name == 'cadenza' else 1, 'piece': name, 'energy': 0.8}
    if name == 'bells_intro':
        return [{**inserted, 'chords': song.chords[0].symbol, 'energy': 0.3}, *rows]
    if name == 'final_arpeggio':
        return [*rows, {**inserted, 'chords': song.chords[-1].symbol, 'energy': 0.3}]
    return [rows[0], {**inserted, 'chords': 'G7'}, {**rows[1], 'tune': 'chords', 'left': 'wave'}]


def with_idea(song, plan, name='idea'):
    """The same plan with the song's first notes for its idea, asked for in every place the tune leaves it; or there, by its
    `name`, the answer of another part."""
    notes = idea.of_song(song, rules.phrases(song))[idea.FIRST]['notes']
    plan['settings'] = profile.resolve(song, plan['floridness']).settings()
    plan['design'] = {'schema': design.SCHEMA, 'idea': {'kind': idea.FIRST, 'notes': notes}}
    asked = [r for r in plan['rows'] if r['fill'] != 'none']
    for r in asked:
        r['fill'] = 'none'
    en = dry(song, plan)
    for row, r in zip(en.f.rows, plan['rows']):
        if r in asked:
            own = None if name == 'answer' else idea.of_row(en, row)
            places = sorted(design.named(song, row, at) for at in idea.rooms(en, row, own))
            mine = {'kinds': [name], 'at': places, **({'part': 'viola'} if name == 'answer' else {})}
            r['fill'] = mine if places else 'none'


class Cards(unittest.TestCase):
    def test_every_card_is_whole(self):
        listed = cards.REGISTRY['cards']
        self.assertEqual(len(listed), 81)
        self.assertEqual(len(cards.CARDS), 81)
        settings, tempi = cards.REGISTRY['combinations']['settings'], cards.REGISTRY['combinations']['tempi']
        for c in listed:
            name = c['kind'], c['name']
            self.assertIn(c['name'], KINDS[c['kind']], name)
            self.assertTrue(c['what'] and c['source'] and c['pattern'], name)
            self.assertTrue(set(c['allows']['settings']) <= set(settings) and c['allows']['settings'], name)
            self.assertTrue(set(c['allows']['tempi']) <= set(tempi) and c['allows']['tempi'], name)
            self.assertTrue(all(r['why'] and r['when'] for r in c['refuses']), name)

    def test_every_technique_is_played_with_its_pattern(self):
        """In one of three meters at one of its settings, as asked and with no hard check broken. The whole grid of
        meters, settings and tempi is too long for every change."""
        songs = {}
        for tempo, bpm in (('slow', 80), ('middle', 110), ('fast', 160)):
            for meter in ('4/4', '3/4', '6/8'):
                for name, project in (('band', helpers.band_project), ('answer', helpers.answering_project)):
                    made = project(meter, bpm, times=1)
                    made['tracks'] = [t for t in made['tracks'] if t['id'] != 'guitar']
                    songs[name, tempo, meter] = Song(made)
        missing = []
        for kind, name in cards.CARDS:
            allowed, tempi = (cards.card(kind, name)['allows'][x] for x in ('settings', 'tempi'))
            tempo = 'middle' if 'middle' in tempi else tempi[0]
            tried = []
            for setting in sorted({allowed[-1], allowed[0]}, reverse=True):
                for meter in ('4/4', '3/4', '6/8'):
                    song = songs['answer' if name == 'answer' else 'band', tempo, meter]
                    plan = {'floridness': setting, 'seed': 1, 'rows': rows_for(song, kind, name)}
                    if name == 'call':  # it answers with the plan's motif: the tune of the first bar
                        plan['motifs'] = {'head': {'from': [1, 1], 'to': [2, 1]}}
                    if name in idea.KEPT or name in OF_IDEA:
                        with_idea(song, plan, name)
                    refused = problems(plan, song)
                    if refused:
                        tried.append((meter, setting, refused[0][:80]))
                        continue
                    arr, report = arranged(song, plan)
                    mine = [t for t in arr['techniques'] if (t['kind'], t['asked']) == (kind, name)]
                    if report['ok'] and any(t['played'] == name and t.get('pattern') for t in mine):
                        break
                    tried.append((meter, setting, [(t['played'], t.get('why')) for t in mine][:2]))
                else:
                    continue
                break
            else:
                missing.append((kind, name, tried[:3]))
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
