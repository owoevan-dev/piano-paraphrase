"""An arrangement as files: a project of the music skill (three parts on one piano), a two-hand MIDI, the arrangement
itself."""

import heapq
import json
import struct
from pathlib import Path

from . import swing
from .song import EPS, Seconds, clock_of

PPQ = 960
LEVELS = {'tune': -20.0, 'right': -26.0, 'left': -22.5}
MOST_TEMPI = 2048  # the music skill reads a tempo of so many points at most


def meter_there(num, den):
    """A meter as the music skill can hold it, 1 to 16 halves, quarters, eighths or sixteenths: itself, or a bar of the
    same length counted in another of them (16/32 is 8/16); None where there is none (17/8)."""
    ways = [(num * d // den, d) for d in (2, 4, 8, 16) if num * d % den == 0 and 1 <= num * d // den <= 16]
    return (num, den) if (num, den) in ways else min(ways, key=lambda w: abs(w[1] - den)) if ways else None


def fewer(steps, end, most=MOST_TEMPI):
    """A tempo map in `most` points: neighbours are made one, always the two whose joining moves a beat least, each new
    one as long in time as the two were (a song of 172 bars whose tempo breathes had 2,064)."""
    if len(steps) <= most:
        return [list(x) for x in steps]
    at = [t for t, _ in steps] + [max(end, steps[-1][0] + 1)]
    took = [(b - a) * 60 / v for a, b, (_, v) in zip(at, at[1:], steps)]
    after, before, alive = list(range(1, len(steps) + 1)), list(range(-1, len(steps) - 1)), [True] * len(steps)

    def moved(i):
        j = after[i]
        return abs(took[i] - (took[i] + took[j]) * (at[j] - at[i]) / (at[after[j]] - at[i]))

    heap = [(moved(i), i, after[i], took[i], took[i + 1]) for i in range(len(steps) - 1)]
    heapq.heapify(heap)
    count = len(steps)
    while count > most:
        _, i, j, a, b = heapq.heappop(heap)
        if not alive[i] or after[i] != j or j >= len(steps) or (took[i], took[j]) != (a, b):
            continue
        took[i], after[i], alive[j], count = a + b, after[j], False, count - 1
        if after[j] < len(steps):
            before[after[j]] = i
        for k in (before[i], i):
            if k >= 0 and after[k] < len(steps):
                heapq.heappush(heap, (moved(k), k, after[k], took[k], took[after[k]]))
    return [[steps[i][0], round((at[after[i]] - at[i]) * 60 / took[i], 4)] for i in range(len(steps)) if alive[i]]


def cut(text, most=120):
    """A text's UTF-8 bytes, `most` at most, never through a letter (a long Chinese name was read back as Latin ones)."""
    return str(text).encode('utf-8')[:most].decode('utf-8', 'ignore').encode('utf-8')


def part_of(e):
    """The tune, and a motif that stands for it, is one part; the rest goes by hand. Three parts only so that the mix
    can balance them: one piano, one pedal."""
    return 'tune' if e['voice'] in ('tune', 'motif') else 'right' if e['hand'] == 'R' else 'left'


def _at(beat):
    """A beat moved by swing, to the millionth; any other as it is."""
    return round(beat, 6) if isinstance(beat, float) else beat


def _swung(tracks, by, stated):
    """The swing of a version in its project: stated for each part, its notes left where they are written; or, where the
    meter changes, which the music skill takes no swing with, and in meters whose pairs it counts otherwise (7/8), each
    note where it is played."""
    for t in tracks:
        if stated:
            t['performance']['swing'] = by.said()
            continue
        for n in t['notes']:
            on, end = by(n['on']), by(n['on'] + n['duration'])
            n['on'], n['duration'] = round(on, 6), round(max(1e-3, end - on), 6)


def project(arr, source=None, levels=None, c80=6):
    levels = {**LEVELS, **(levels or {})}
    bars = arr['bars']
    sec = clock_of(arr)
    played = sec.swing or (lambda beat: beat)  # where a written beat is played
    meters, last = [], None
    for b in bars:
        m = list(meter_there(b['num'], b['den']) or (b['num'], b['den']))
        if m != last:
            meters.append([b['n'], m])
            last = m
    sections, used = [], {}
    for r in arr['rows']:
        if sections and sections[-1]['name'] == r['section'] and not r.get('piece') and not sections[-1]['piece']:
            sections[-1]['bars'] += r['last'] - r['first'] + 1
            sections[-1]['energy'] = max(sections[-1]['energy'], r['energy'])
            continue
        sections.append(
            {
                'name': r['section'],
                'start_bar': r['first'] - 1,
                'bars': r['last'] - r['first'] + 1,
                'energy': r['energy'],
                'piece': r.get('piece'),
                'why': r.get('why') or '',
            }
        )
    rows = []
    for s in sections:
        # an id no section has yet: a song whose own names include "A 2" gave two sections that id
        sid = base = str(s['name'])[:56] or 'section'
        k = 1
        while sid in used:
            k += 1
            sid = f'{base} {k}'
        used[sid] = 1
        rows.append(
            {
                'id': sid,
                'start_bar': s['start_bar'],
                'bars': s['bars'],
                'intent': (s['why'] or (s['piece'] or 'piano')).strip()[:200],
            }
        )
        s['id'] = sid
    starts = [b['start'] for b in bars]
    harmony = []
    for c in arr['chords']:
        n = next(i for i in range(len(starts) - 1, -1, -1) if starts[i] <= c['start'] + EPS)
        h = {'bar': n + 1, 'beat': round(c['start'] - starts[n], 4), 'symbol': c['symbol']}
        if c.get('transpose'):
            h['transpose_semitones'] = c['transpose']
        harmony.append(h)
    tracks = {}
    for p in ('tune', 'right', 'left'):
        tracks[p] = {
            'id': p,
            'name': {'tune': 'Piano, the tune', 'right': 'Piano, right hand', 'left': 'Piano, left hand'}[p],
            'role': 'melody' if p == 'tune' else 'harmony',
            'engine': 'soundfont',
            'soundfont': 'piano_salamander',  # the music skill's piano from 0.18
            'patch': {'bank': 0, 'program': 0},
            'program': 0,
            'range': [21, 108],
            'notes': [],
            # the music skill swings a part's notes and leaves its controllers where they are written
            'performance': {'notes': {}, 'cc': [[_at(played(b)), 64, v] for b, v in arr['pedal']]},
            'mix': {
                'level_dbfs': levels[p],
                'reverb_db': -16,
                'space': 'hall',
                'bus': 'ensemble',
                'highpass': 15,
                'width': 0.65,
                'eq': [[300, -1.5], {'type': 'high_shelf', 'hz': 2600, 'db': 4.0, 'q': 0.7}],
            },
        }
    count = {}
    for e in arr['events']:
        p = part_of(e)
        n = next(i for i in range(len(starts) - 1, -1, -1) if starts[i] <= e['on'] + EPS)
        tick = int(round((e['on'] - starts[n]) * 480))
        nid = f'{p}_b{n + 1:03d}_t{tick:04d}_p{e["pitch"]}'
        count[nid] = count.get(nid, 0) + 1
        if count[nid] > 1:
            nid += f'_{count[nid]}'
        dur = e['dur']
        long = max(0.01, sec(e['on'] + dur) - sec(e['on']))
        if e['hold'] < 0.06 * long:  # a release far before the written end: the format's gate goes no lower than 0.05
            dur = round(sec.beat(sec(e['on']) + e['hold'] / 0.3) - e['on'], 6)
            long = max(0.01, sec(e['on'] + dur) - sec(e['on']))
        elif e['hold'] > 1.6 * max(
            1e-4, sec(e['on'] + dur) - sec(e['on'])
        ):  # and one held far past it, the gate no higher
            dur = round(sec.beat(sec(e['on']) + e['hold']) - e['on'], 6)
            long = max(1e-4, sec(e['on'] + dur) - sec(e['on']))
        note = {
            'id': nid,
            'on': e['on'],
            'duration': dur,
            'pitch': e['pitch'],
            'comment': e['hand'] + (' roll' if e.get('roll') else ''),
        }
        if p == 'tune':
            note['phrase'] = f'row{e["row"] + 1}'
        tracks[p]['notes'].append(note)
        tracks[p]['performance']['notes'][nid] = {
            'velocity': e['vel'],
            'gate': round(max(0.05, min(1.6, e['hold'] / long)), 4),
            'timing_ms': e['ms'],
        }
    tracks = [t for t in tracks.values() if t['notes']]
    if sec.swing:
        _swung(tracks, sec.swing, stated=len(meters) == 1 and sec.swing.plain)
    high = max(sections, key=lambda s: s['energy'])
    out = {
        'schema': 'music-production/v1',
        'title': f'{arr["title"]} (piano, setting {arr["floridness"]})'[:120],
        'version': '1',
        'brief': 'A solo piano version of an existing song, written from an arranging plan by the piano-paraphrase plug-in',
        'clock': {
            'bars': len(bars),
            'meter': meters[0][1],
            'tempo': fewer(arr['tempo'], arr['length']),
            'tail_seconds': 4,
        },
        'sections': rows,
        'harmony': harmony,
        'tracks': tracks,
        'performance': {'version': 2, 'off': ['tempo', 'swells', 'piano']},
        'mix': {'chain': 'bus', 'rules': 2, 'target_lufs': -16, 'dynamics': 'glue', 'c80_db': c80},
        'association': {'none': 'an arrangement of an existing song, whose own words it keeps'},
        'plan': {
            'identity': "the song's own tune, for two hands",
            'high_point': {'section': high['id'], 'means': 'the fullest setting of the plan'},
            'sections': [
                {'section': s['id'], 'leads': 'tune', 'intensity': round(max(0, min(1, s['energy'])), 3)}
                for s in sections
                if any(
                    n['on'] >= starts[s['start_bar']] - EPS
                    and n['on']
                    < (bars[s['start_bar'] + s['bars'] - 1]['start'] + bars[s['start_bar'] + s['bars'] - 1]['length'])
                    for t in tracks
                    if t['id'] == 'tune'
                    for n in t['notes']
                )
            ],
        },
    }
    if len(meters) > 1:
        out['clock']['meters'] = meters
    if source is not None and source.get('style'):
        style = source['style']
        primary = style if isinstance(style, str) else style.get('primary')
        # a style of a music-skill plug-in (`pack:style`) is refused by its render without that plug-in, and this piano
        # uses nothing of it
        if primary and ':' not in str(primary):
            out['style'] = {
                'primary': primary,
                'borrow': {'timbre': 'orchestral/romantic', 'mix': 'orchestral/romantic'},
            }
    return out


# ---- MIDI
def _var(n):
    out = [n & 127]
    while n > 127:
        n >>= 7
        out.append(n & 127 | 128)
    return bytes(reversed(out))


def _track(events, name):
    data = b'\x00\xff\x03' + _var(len(name)) + name
    last = 0
    for tick, _, msg in sorted(events, key=lambda e: (e[0], e[1])):
        data += _var(max(0, tick - last)) + msg
        last = max(last, tick)
    return b'MTrk' + struct.pack('>I', len(data) + 4) + data + b'\x00\xff\x2f\x00'


def midi(arr):
    """Two staves as two tracks on one channel, with the pedal; times as played, on the tempo map."""
    sec = clock_of(arr)
    played, ticks = sec.swing or (lambda beat: beat), Seconds(arr['tempo'])  # a file's ticks are beats as played
    meta = [
        (int(round(b * PPQ)), 0, b'\xff\x51\x03' + struct.pack('>I', int(round(60e6 / v)))[1:]) for b, v in arr['tempo']
    ]
    last = None
    for b in arr['bars']:
        if (b['num'], b['den']) != last:
            last = (b['num'], b['den'])
            meta.append(
                (
                    int(round(b['start'] * PPQ)),
                    0,
                    b'\xff\x58\x04' + bytes([b['num'], b['den'].bit_length() - 1, 24, 8]),
                )
            )
    for r in arr['rows']:
        text = cut(r['section'])
        meta.append((int(round(r['start'] * PPQ)), 0, b'\xff\x06' + _var(len(text)) + text))
    hands = {'R': [], 'L': []}
    for e in arr['events']:
        t = sec(e['on']) + e['ms'] / 1000
        a = max(0, int(round(ticks.beat(max(0.0, t)) * PPQ)))
        b = max(a + 1, int(round(ticks.beat(max(0.0, t) + e['hold']) * PPQ)))
        hands[e['hand']] += [(a, 2, bytes([0x90, e['pitch'], e['vel']])), (b, 1, bytes([0x80, e['pitch'], 0]))]
    hands['R'] += [(int(round(played(b) * PPQ)), 0 if v == 0 else 3, bytes([0xB0, 64, v])) for b, v in arr['pedal']]
    tracks = [
        _track(meta, cut(arr['title'])),
        _track(hands['R'], b'Right hand'),
        _track(hands['L'], b'Left hand'),
    ]
    return b'MThd' + struct.pack('>IHHH', 6, 1, len(tracks), PPQ) + b''.join(tracks)


def own_tempi(arr, source):
    """[(beat of the version, the tempo it is laid at from there)]: the song's own, times its row's `time.tempo`, or the
    row's own `time.bpm` (a version at 90 all through is marked 90, not the song's 92 and 88 that lie near it). Bars of
    the version's own go on at the tempo before them: None, but where their row names one (an ending at 64 after 66 was
    marked nowhere). Nothing without the song."""
    if not source:
        return []
    from .song import bars_of

    bars = bars_of(source['clock'])
    steps = sorted((float(t), float(v)) for t, v, *_ in source['clock']['tempo'])
    told = {}  # a bar of the version: its row's time
    for r in arr['rows']:
        for n in range(r['first'], r['last'] + 1):
            told[n] = r.get('time') if isinstance(r.get('time'), dict) else {}
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    out, said = [], steps[0][1]  # the song's tempo at the end of the bar of its own before
    for b in arr['bars']:
        own = bars[b['src'] - 1] if b.get('src') else None
        row = told.get(b['n'], {})
        fixed = float(row['bpm']) if number(row.get('bpm')) else None
        times = row['tempo'] if number(row.get('tempo')) else 1
        laid = lambda v: fixed if fixed is not None else v * times
        if own:
            said = next((v for t, v in reversed(steps) if t <= own.start + EPS), steps[0][1])
            out.append((b['start'], laid(said)))
            inside = [(t - own.start, v) for t, v in steps if own.start + EPS < t < own.start + own.length - EPS]
            out += [(b['start'] + t, laid(v)) for t, v in inside]
            said = inside[-1][1] if inside else said
        else:
            out.append((b['start'], laid(said) if fixed is not None or number(row.get('tempo')) else None))
    return out


def files(arr, source=None, plan=None, report=None, levels=None, fingering='key'):
    """{file name: its bytes}: what `save` writes, the same bytes on every system (UTF-8, lines ending in LF), so that a
    round can hash what a user gets without writing it. `fingering`: the fingers the score prints, 'key', 'all' or
    'none'; what went wrong with the score, if anything did, is added to the report given (`report['score']`)."""
    text = lambda x, **kw: json.dumps(x, ensure_ascii=False, **kw).encode('utf-8')
    from .score import delivered

    page, told = delivered(arr, fingering, own_tempi(arr, source))  # the score a pianist reads
    if told and report is not None:
        report['score'] = told
    out = {
        'song.json': text(project(arr, source, levels), indent=1),
        'arrangement.mid': midi(arr),
        'arrangement.json': text(arr),
        **({'arrangement.musicxml': page.encode('utf-8')} if page else {}),
    }
    if plan is not None:
        out['plan.json'] = text(plan, indent=1)
    if report is not None:
        out['report.json'] = text(report, indent=1)
        from .check import text as words

        out['report.txt'] = words(report, arr).encode('utf-8')  # the report in plain words
    return out


def save(arr, folder, source=None, plan=None, report=None, levels=None, exclusive=False, fingering='key'):
    """Write a version's files into `folder`; `exclusive`: each is created new, never written over (FileExistsError; the
    command's way)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files(arr, source, plan, report, levels, fingering).items():
        with open(folder / name, 'xb' if exclusive else 'wb') as fh:
            fh.write(data)
    return folder


# ---- reading the files back
def same_as(arr, song, mid):
    """Problems where song.json or the MIDI does not say what the arrangement says: notes, times within 2 ms,
    velocities, pedal."""
    bad = []
    sec = clock_of(arr)
    pedal = [[_at(sec.swing(b)) if sec.swing else b, v] for b, v in arr['pedal']]
    want = sorted(
        (e['pitch'], round(max(0, sec(e['on']) * 1000 + e['ms']), 1), e['vel'], e['hand'], round(e['hold'] * 1000, 1))
        for e in arr['events']
    )
    got = []
    for t in song['tracks']:
        s2 = Seconds(song['clock']['tempo'], swing.of(t['performance'].get('swing'), arr['bars']))
        for n in t['notes']:
            p = t['performance']['notes'][n['id']]
            a = s2(n['on']) * 1000
            got.append(
                (
                    n['pitch'],
                    round(max(0, a + p['timing_ms']), 1),
                    p['velocity'],
                    n['comment'][0],
                    round((s2(n['on'] + n['duration']) * 1000 - a) * p['gate'], 1),
                )
            )

    def differs(xs, ys):
        return next(
            (
                (a, b)
                for a, b in zip(sorted(xs), sorted(ys))
                if a[0] != b[0] or a[2:4] != b[2:4] or abs(a[1] - b[1]) > 2 or abs(a[4] - b[4]) > max(6, 0.03 * a[4])
            ),
            None,
        )

    if len(want) != len(got):
        bad.append(f'song.json has {len(got)} notes, the arrangement {len(want)}')
    elif differs(want, got):
        bad.append(f'song.json and the arrangement differ in a note: {differs(want, got)}')
    for t in song['tracks']:
        if [[b, v] for b, c, v in t['performance']['cc'] if c == 64] != pedal:
            bad.append(f'the pedal of part {t["id"]} differs')
    ons, ped = read_midi(mid)
    if len(ons) != len(want):
        bad.append(f'the MIDI has {len(ons)} notes, the arrangement {len(want)}')
    elif differs(want, ons):
        bad.append(f'the MIDI and the arrangement differ in a note: {differs(want, ons)}')
    if len(ped) != len(pedal) or any(
        abs(a - b[0] * PPQ) > 1 or (v >= 64) != (b[1] >= 64) for (a, v), b in zip(sorted(ped), sorted(pedal))
    ):
        bad.append('the MIDI has another pedal')
    return bad


def read_midi(data):
    """[(pitch, ms, velocity, hand, how long in ms)] and the pedal of a file written by `midi`."""
    i, tempo, hands, ped, open_ = 14, [], [], [], {}
    tracks = []
    while i < len(data):
        n = struct.unpack('>I', data[i + 4 : i + 8])[0]
        tracks.append(data[i + 8 : i + 8 + n])
        i += 8 + n
    for k, d in enumerate(tracks):
        j = tick = 0
        while j < len(d):
            v = 0
            while True:
                b = d[j]
                j += 1
                v = v << 7 | b & 127
                if b < 128:
                    break
            tick += v
            st = d[j]
            if st == 0xFF:
                kind, n, j = d[j + 1], 0, j + 2
                while True:
                    b = d[j]
                    j += 1
                    n = n << 7 | b & 127
                    if b < 128:
                        break
                if kind == 0x51:
                    tempo.append([tick / PPQ, 60e6 / int.from_bytes(d[j : j + n], 'big')])
                j += n
            else:
                if st == 0x90:
                    open_[(k, d[j + 1])] = len(hands)
                    hands.append([tick, d[j + 1], d[j + 2], 'R' if k == 1 else 'L', tick])
                elif st == 0x80:
                    hands[open_[(k, d[j + 1])]][4] = tick
                elif st == 0xB0 and d[j + 1] == 64:
                    ped.append((tick, d[j + 2]))
                j += 3
    sec = Seconds(tempo)
    return [
        (p, round(sec(t / PPQ) * 1000, 1), v, h, round((sec(u / PPQ) - sec(t / PPQ)) * 1000, 1))
        for t, p, v, h, u in hands
    ], ped
