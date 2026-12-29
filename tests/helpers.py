"""What every test uses: where the skill is, its commands run as a user runs them, and small songs made up here."""

import importlib.util
import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'piano-paraphrase'
PIANO = SKILL / 'scripts' / 'piano.py'
INK = SKILL / 'examples' / 'ink.lead.txt'
GREENSLEEVES = ROOT / 'tests' / 'greensleeves.lead.txt'
BAND = ROOT / 'examples' / 'neon-cloverleaf' / 'song.json'
OUTPUTS = (
    'arrangement.json',
    'arrangement.mid',
    'arrangement.musicxml',
    'plan.json',
    'report.json',
    'report.txt',
    'song.json',
)
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL))


def run(*words, cwd=None, script=PIANO, **environment):
    """A command as a shell gives it: (exit code, stdout, stderr)."""
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1', **environment}
    r = subprocess.run([sys.executable, str(script), *map(str, words)], cwd=cwd, env=env, capture_output=True)
    said = env['PYTHONIOENCODING'].split(':')[0]
    out, err = (text.decode(said, 'replace').replace('\r\n', '\n') for text in (r.stdout, r.stderr))
    return r.returncode, out, err


def commands():
    """The program's script as a module, for what a call from outside cannot show."""
    spec = importlib.util.spec_from_file_location('piano_commands', PIANO)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# One tune with its chords in many meters: it holds, rests, runs and leaps, over one chord a bar or two.
SHEETS = {
    '4/4': (
        'C Am7@3 | G4/1.5 E4/.5 A4/1 C5/1',
        'Fmaj7 | A4/.75 G4/.25 F4/.5 A4/1.5 r/1',
        'Dm7 G7@3 | D5/.5 C5/.5 A4/1 B4/2',
        'C | C5/3 r/1',
        'Am | E5/.5 E5/1 D5/.5 C5/1 B4/.5 C5/.5',
        'E7/G# | B4/1.5 G#4/.5 E4/1 r/1',
        'F C/E@3 | A4/.25 B4/.25 C5/.25 D5/.25 E5/1 G4/2',
        'G7sus4 G7@3 | D5/2 B4/1.5 G4/.5',
    ),
    '3/4': (
        'C | G4/1 E4/1 C5/1',
        'Am7 | A4/2 C5/1',
        'Dm7 | D5/1.5 C5/.5 A4/1',
        'G7 | B4/2 r/1',
        'F | A4/.5 B4/.5 C5/1 F5/1',
        'C/E | E5/2 C5/1',
        'Dm7 G7@3 | D5/1 A4/1 B4/1',
        'C | C5/3',
    ),
    '6/8': (
        'Am | A4/1 C5/.5 E5/.75 D5/.25 C5/.5',
        'G | D5/1 B4/.5 G4/1.5',
        'F | A4/.5 C5/.5 F5/.5 E5/1 C5/.5',
        'E7 | B4/1.5 G#4/1.5',
        'Am | A4/3',
        'Dm Am@2.5 | F4/.5 A4/.5 D5/.5 C5/1 A4/.5',
        'E7 | B4/1 C5/.5 B4/1 G#4/.5',
        'Am | A4/3',
    ),
    '7/8 = 2+2+3': (
        'C | E5/1 D5/1 C5/1.5',
        'F | A4/1 C5/1 F5/1.5',
        'G7 | D5/1 B4/1 G4/1.5',
        'C | C5/3.5',
        'Am | E5/1 D5/1 C5/1.5',
        'Dm7 | F5/1 E5/1 D5/1.5',
        'G7 | B4/2 D5/1.5',
        'C | C5/3.5',
    ),
    '5/4 = 3+2': (
        'C | E5/1 G5/1 E5/1 D5/1 C5/1',
        'Am | A4/2 C5/1 E5/2',
        'F | F5/1.5 E5/.5 D5/1 C5/2',
        'G7 | B4/3 D5/2',
        'C | C5/1 E5/1 G5/1 C6/2',
        'Dm7 | F5/2 E5/1 D5/2',
        'G7 | D5/1 B4/1 G4/3',
        'C | C5/5',
    ),
}


def lead_sheet(meter='4/4', tempo=110, title='Probe', times=1):
    """The tune as a lead sheet's text, in two sections a time through."""
    bars = SHEETS[meter]
    half = len(bars) // 2
    text = f'title: {title}\nmeter: {meter}\ntempo: {tempo}\n'
    for k in range(times):
        for name, part in (('verse', bars[:half]), ('chorus', bars[half:])):
            text += f'section: {name}{k + 1 if k else ""} {half}\n' + '\n'.join(part) + '\n'
    return text


def band_project(meter='4/4', tempo=110, times=2):
    """The same tune as a music-skill project with a band: a bass, drums, chords in a rhythm and a second line."""
    from piano_paraphrase.leadsheet import project
    from piano_paraphrase.song import Song

    made = project(lead_sheet(meter, tempo, 'Probe with a band', times))
    song = Song(made)
    bass, drums, chords, second = [], [], [], []
    for b in song.bars:
        for c in song.chords:
            a, e = max(c.start, b.start), min(c.end, b.end)
            if e > a + 1e-6:
                low = 36 + (c.bass - 36) % 12
                bass += [(a, min(1.0, e - a), low)] + ([(a + 1.5, 0.5, low)] if e - a >= 2 else [])
        for k, (at, length) in enumerate(b.pulses):
            c = song.chord_at(b.start + at)
            tones = [60 + (p - 60) % 12 for p in sorted(c.pcs, key=lambda p: (p - c.root) % 12)[:3]]
            drums.append((b.start + at, 0.25, 36 if k % 2 == 0 else 38))
            chords += [(b.start + at + 0.5, 0.5, p) for p in tones] if length >= 1 else []
            second.append((b.start + at, length, 55 + (tones[1] - 55) % 12))
    for name, role, notes in (
        ('bass', 'bass', bass),
        ('drums', 'drums', drums),
        ('guitar', 'harmony', chords),
        ('viola', 'countermelody', second),
    ):
        made['tracks'].append(
            {
                'id': name,
                'name': name,
                'role': role,
                'drums': role == 'drums',
                'notes': [
                    {'id': f'{name}_{k:04d}', 'on': on, 'duration': d, 'pitch': p} for k, (on, d, p) in enumerate(notes)
                ],
            }
        )
    return made


def answering_project(meter='4/4', tempo=110, times=1):
    """The band's viola plays only where the tune waits a beat and a half or more: eighths on the tones of the chord."""
    from piano_paraphrase.song import Song

    made = band_project(meter, tempo, times)
    song, viola = Song(made), next(t for t in made['tracks'] if t['id'] == 'viola')
    viola['notes'], ons = [], sorted({n.on for n in song.tune})
    for a, b in zip(ons, [*ons[1:], song.bars[-1].end]):
        for i in range(round(2 * (b - a)) if b - a >= 1.5 - 1e-6 else 0):
            c = song.chord_at(a + i / 2)
            tone = sorted(c.pcs, key=lambda p: (p - c.root) % 12)[min((1, 2, 0)[i % 3], len(c.pcs) - 1)]
            note = {'id': f'viola_{len(viola["notes"]):04d}', 'on': a + i / 2, 'duration': 0.5}
            viola['notes'].append({**note, 'pitch': 60 + (tone - 60) % 12})
    return made


def variable(n):
    """A MIDI file's variable-length number."""
    out = bytearray([n & 127])
    while n := n >> 7:
        out.insert(0, n & 127 | 128)
    return bytes(out)


def midi_file(tracks, tempo=110, meter=(4, 4), words=(), division=480, programs=()):
    """A standard MIDI file: tracks as [[(beat, length, pitch), ...]], a loudness after the pitch where it matters, no end
    where the length is None, and words as [(beat, type, text)] in the first; `programs`, the General MIDI number of each
    track's instrument."""

    def chunk(events):
        body, now = b'', 0
        for tick, data in sorted(events, key=lambda e: (e[0], e[1][0] & 240 != 128)):
            body += variable(tick - now) + data
            now = tick
        body += b'\0\xff\x2f\0'
        return b'MTrk' + struct.pack('>I', len(body)) + body

    head = [
        (0, b'\xff\x51\x03' + round(60_000_000 / tempo).to_bytes(3, 'big')),
        (0, bytes([255, 88, 4, meter[0], meter[1].bit_length() - 1, 24, 8])),
    ]
    for beat, kind, text in words:
        said = text.encode('utf-8')
        head.append((round(beat * division), bytes([255, kind]) + variable(len(said)) + said))
    chunks = [chunk(head)]
    for channel, notes in enumerate(tracks):
        events = [(0, bytes([192 + channel, number])) for number in programs[channel : channel + 1]]
        for on, length, pitch, *loud in notes:
            events.append((round(on * division), bytes([144 + channel, pitch, *(loud or [90])])))
            if length is not None:
                events.append((round((on + length) * division), bytes([128 + channel, pitch, 0])))
        chunks.append(chunk(events))
    return b'MThd' + struct.pack('>IHHH', 6, 1, len(chunks), division) + b''.join(chunks)
