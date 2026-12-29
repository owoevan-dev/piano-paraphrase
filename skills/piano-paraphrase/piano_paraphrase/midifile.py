"""A Standard MIDI File in: formats 0 and 1, read into a project of the music skill's format.

- Parts: one a track and channel (format 0 holds every channel in its one track and is parted by channel); channel 10 is
  the drums.
- The tune: the part a user names, else the parts whose notes read as one, bar by bar (`melody`); the bass: the lowest
  part that is mostly single notes.
- The title: the first track's name, else the file's.
- Chords: every stream of text events (a track's markers, its lyrics, its other texts) is judged on its own, and the
  chords are taken from the stream a user names, else a track named "chords" or "harmony", else the one chord stream;
  two chord streams, or only mixed ones, are named and the user asked. A stream of bare letters with a chord's number
  (C7 F7 G7 C7, or C F G7 C) is a possible chord lane, to be confirmed with chords=. With none, the chords are
  recognised from the notes (`recognise`) on the groupings found without them; a tune alone gets no chords and no plan.
- Sections: a marker stream that is not chords (our writer's names, or A, B, A2).

This program's own metadata (a text event on the first track) is used when it is there.
Standard library only.

    project, report = read(path, tune=None, chords=None)

`tune` is a part's name or 'track:channel'; `chords` is 'track:kind' (the kind markers, lyrics or text).
"""

import json
import re
import struct
from pathlib import Path

from .chords import Chord

CONVENTION = 'piano-paraphrase/lossless-1'
SECTION_LIKE = re.compile(r'^[A-G](\d*)$')
CHORD_NUMBERS = {'6', '7', '9', '11', '13'}


def _vlq(b, j):
    v = 0
    while True:
        x = b[j]
        j += 1
        v = (v << 7) | (x & 127)
        if x < 128:
            return v, j


def parse(data):
    """(format, ticks a quarter, [[event]]) with events (tick, 'on'|'off'|'meta'|'program',...); a file cut short or
    damaged is an input error."""
    try:
        return _parse(data)
    except (IndexError, struct.error) as e:
        raise ValueError(f'the MIDI file is cut short or damaged ({type(e).__name__})') from None


def _parse(data):
    if data[:4] != b'MThd':
        raise ValueError('not a Standard MIDI File')
    if len(data) < 14:  # a header cut short is an input error
        raise ValueError('a MIDI file cut short: its header is incomplete')
    hl = struct.unpack('>I', data[4:8])[0]
    fmt, ntrk, div = struct.unpack('>HHH', data[8:14])
    if div & 0x8000:
        raise ValueError('a file timed in SMPTE frames: export it with ticks a quarter note')
    if div == 0:  # 0 ticks a quarter crashed the reader
        raise ValueError('the MIDI file gives 0 ticks a quarter note: it is damaged')
    tracks, i = [], 8 + hl
    while i + 8 <= len(data) and len(tracks) < ntrk:
        kind, n = data[i : i + 4], struct.unpack('>I', data[i + 4 : i + 8])[0]
        if i + 8 + n > len(data):  # a chunk longer than what is left: cut short
            raise ValueError(f'the MIDI file is cut short: a chunk declares {n} bytes and {len(data) - i - 8} are left')
        body = data[i + 8 : i + 8 + n]
        i += 8 + n
        if kind != b'MTrk':
            continue
        evs, j, t, status = [], 0, 0, None
        while j < len(body):
            delta, j = _vlq(body, j)
            t += delta
            b = body[j]
            if b == 0xFF:
                typ = body[j + 1]
                ln, k = _vlq(body, j + 2)
                if k + ln > len(body):  # a meta event that runs past its track: cut short
                    raise ValueError(
                        'the MIDI file is cut short or damaged (a meta event runs past the end of its track)'
                    )
                evs.append((t, 'meta', typ, body[k : k + ln]))
                j = k + ln
                if typ == 0x2F:
                    break
            elif b in (0xF0, 0xF7):
                ln, k = _vlq(body, j + 1)
                if k + ln > len(body):
                    raise ValueError(
                        'the MIDI file is cut short or damaged (a system exclusive event runs past the end of its track)'
                    )
                j = k + ln
            else:
                if b & 0x80:
                    status = b
                    j += 1
                if status is None:  # a data byte with no status before it
                    raise ValueError('the MIDI file is damaged: a data byte comes before any status byte')
                hi, ch = status & 0xF0, status & 0x0F
                size = 1 if hi in (0xC0, 0xD0) else 2
                d = body[j : j + size]
                # a channel message cut short: a note-off without its velocity
                if len(d) < size or any(x & 0x80 for x in d):
                    raise ValueError('the MIDI file is cut short or damaged (a channel message lacks its data bytes)')
                j += size
                if hi == 0x90 and d[1] > 0:
                    evs.append((t, 'on', ch, d[0], d[1]))
                elif hi == 0x80 or hi == 0x90:
                    evs.append((t, 'off', ch, d[0]))
                elif hi == 0xC0:
                    evs.append((t, 'program', ch, d[0]))
        tracks.append(evs)
    # a track the header declares and the file lacks (it was read without a word)
    if len(tracks) < ntrk:
        raise ValueError(f'the MIDI file declares {ntrk} tracks and holds {len(tracks)}: it is cut short or damaged')
    return fmt, div, tracks


def _text(raw):
    """A name or a word as a file holds it, without the zeros some programs fill it up with and other characters that do
    not show."""
    try:
        said = raw.decode('utf-8')
    except UnicodeDecodeError:
        said = raw.decode('latin-1')
    return ''.join(c if c.isprintable() else ' ' if c.isspace() else '' for c in said).strip()


def chordish(s):
    try:
        Chord(s)
        return True
    except ValueError:
        return False


def judge(texts):
    """What a stream of texts is: 'chords', 'section-like', 'possible lane', 'lyrics' or 'mixed'."""
    texts = [s for s in texts if s]
    if not texts:
        return 'empty'
    bare = [SECTION_LIKE.match(s) for s in texts]
    if all(bare):
        return 'possible lane' if any(m.group(1) in CHORD_NUMBERS for m in bare) else 'section-like'
    n = sum(chordish(s) for s in texts)
    if n == len(texts):
        return 'chords'
    return 'lyrics' if n < len(texts) / 2 else 'mixed'


def _unended(evs):
    """The places in a track of the strokes that nothing ends. Such a stroke would take the end of the next one on its key,
    that one the end of the one after it, and the first of them that is long hides the tune under it."""
    keys, out = {}, set()
    for i, e in enumerate(evs):
        if e[1] in ('on', 'off'):
            keys.setdefault(e[2:4], []).append((i, e[0], e[1] == 'on'))
    for strokes in keys.values():
        down = 0
        for _, _, on in strokes:
            down = down + 1 if on else max(0, down - 1)
        if not down:  # each has an end (an end too many, as where two voices leave a key together, does nothing)
            continue
        down, alone, rest = 0, None, []
        for i, t, on in strokes:
            if on and t == alone:  # a note of no length, its end written before it
                out.add(i)
                alone = None
            elif on or down:
                down += 1 if on else -1
                rest.append((i, on))
            else:
                alone = t
        # an end left out: counted from the last one back, it is missing at its own stroke and not at a later one
        ends = 0
        for i, on in reversed(rest):
            if not on:
                ends += 1
            elif ends:
                ends -= 1
            else:
                out.add(i)
    return out


def read(source, tune=None, chords=None, name=None):
    """(project, report) of a Standard MIDI File."""
    data = Path(source).read_bytes() if isinstance(source, (str, Path)) else source
    fmt, div, tracks = parse(data)
    report = {'format': fmt}
    meta = None
    names = []
    streams = []  # (track number, kind, [(tick, text)])
    tempo, meters = [], []
    for k, evs in enumerate(tracks):
        tname = next((_text(e[3]) for e in evs if e[1] == 'meta' and e[2] == 0x03), None)
        names.append(tname)
        by = {'markers': [], 'lyrics': [], 'text': [], 'cues': []}  # cue points: our writers' chord lane in format 0
        for e in evs:
            if e[1] != 'meta':
                continue
            t, typ, raw = e[0], e[2], e[3]
            if typ == 0x51:
                # a tempo of three bytes, above 0; a meter's numerator above 0 and a denominator a power of two to 64 (a
                # numerator of 0 never ended, a short event crashed the reader)
                if len(raw) != 3 or not int.from_bytes(raw, 'big'):
                    raise ValueError(f'the MIDI file is damaged: a tempo event at tick {t} is not three bytes above 0')
                tempo.append((t, int.from_bytes(raw, 'big')))
            elif typ == 0x58:
                if len(raw) != 4 or raw[0] < 1 or raw[1] > 6:  # its four bytes (two were taken)
                    raise ValueError(f'the MIDI file is damaged: the time signature at tick {t} is not a meter')
                meters.append((t, raw[0], 2 ** raw[1]))
            elif typ in (0x06, 0x05, 0x01, 0x07):
                s = _text(raw)
                if typ == 0x01 and s.startswith('{'):
                    try:
                        got = json.loads(s)
                        if got.get('convention') == CONVENTION:
                            meta = got
                            continue
                    except ValueError:
                        pass
                by[{0x06: 'markers', 0x05: 'lyrics', 0x01: 'text', 0x07: 'cues'}[typ]].append((t, s))
        for kind, items in by.items():
            if items:
                streams.append((k, kind, items))
    title = (
        (meta or {}).get('title')
        or next((n for n in names[:1] if n), None)
        or (Path(str(source)).stem if isinstance(source, (str, Path)) else name or 'Untitled')
    )
    q = lambda t: t / div

    # ---- parts: one a track and channel
    parts, order = {}, []
    for k, evs in enumerate(tracks):
        open_, unended = {}, _unended(evs)
        for i, e in enumerate(evs):
            if e[1] == 'on':
                _, _, ch, p, v = e
                key = (k, ch)
                if key not in parts:
                    parts[key] = []
                    order.append(key)
                n = {'on': q(e[0]), 'pitch': p, 'velocity': v, 'duration': None}
                parts[key].append(n)
                if i in unended:
                    n['duration'] = 0.25
                    report['notes without an end'] = report.get('notes without an end', 0) + 1
                else:
                    open_.setdefault((ch, p), []).append(n)
            elif e[1] == 'off':
                _, _, ch, p = e
                held = open_.get((ch, p))
                if held:
                    n = held.pop(0)  # the earliest note of that key ends first
                    n['duration'] = q(e[0]) - n['on']
    if not parts:
        raise ValueError('no notes')

    def program(k, ch):
        """The instrument a part begins with, where the file names one: in its own track, else anywhere on its channel."""
        begins = parts[k, ch][0]['on']
        for among in ([tracks[k]], tracks):
            named = [e for evs in among for e in evs if e[1] == 'program' and e[2] == ch and q(e[0]) <= begins]
            if named:
                return {'program': sorted(named, key=lambda e: e[0])[-1][3]}
        return {}

    # ---- chords: the stream a user names, a track named chords or harmony, else the one chord stream
    judged = [(k, kind, items, judge([s for _, s in items])) for k, kind, items in streams]
    report['text streams'] = [
        {'track': k, 'name': names[k], 'kind': kind, 'reads as': j, 'texts': len(items)} for k, kind, items, j in judged
    ]
    chosen = None
    if chords:
        tk, _, kd = str(chords).partition(':')
        chosen = next((s for s in judged if (str(s[0]) == tk or names[s[0]] == tk) and (not kd or s[1] == kd)), None)
        if chosen is None:
            raise ValueError(f'no text stream {chords!r} (the streams: {report["text streams"]})')
    # a stream named chords or harmony (two of them are for the user to choose), or our own writer's cues, which its
    # metadata names
    if chosen is None:
        named = [
            s
            for s in judged
            if ((names[s[0]] or '').strip().lower() in ('chords', 'harmony') or s[1] == 'cues' and meta is not None)
            and s[3] in ('chords', 'section-like', 'possible lane')
        ]
        if len(named) == 1:
            chosen = named[0]
        elif len(named) > 1:
            report['choose chords'] = [f'{s[0]}:{s[1]}' for s in named]
    if chosen is None and 'choose chords' not in report:
        lanes = [s for s in judged if s[3] == 'chords']
        if len(lanes) == 1:
            chosen = lanes[0]
        elif len(lanes) > 1:
            report['choose chords'] = [f'{s[0]}:{s[1]}' for s in lanes]
        elif any(s[3] == 'mixed' for s in judged):
            report['choose chords'] = [f'{s[0]}:{s[1]}' for s in judged if s[3] == 'mixed']
        possible = [f'{s[0]}:{s[1]}' for s in judged if s[3] == 'possible lane']
        # only where no lane won: a possible one never vetoes the one clean lane
        if possible and chosen is None and 'choose chords' not in report:
            report['confirm chords'] = possible
    # ---- bars from the time signatures
    # the music's extent: its notes, a chord the lane puts at a new bar (its last bar may be a rest under a chord), and
    # the sections our metadata declares
    end = max(n['on'] + (n['duration'] or 0) for ns in parts.values() for n in ns)
    if chosen is not None:
        end = max([end] + [q(t) + 1e-6 for t, s in chosen[2] if chordish(s)])
    need = max(
        (s['start_bar'] + s['bars'] for s in (meta or {}).get('sections') or [] if isinstance(s, dict)), default=0
    )
    # (by their time alone: of two at the same moment the one written later holds, as when the file is played)
    tempo.sort(key=lambda e: e[0])
    meters = sorted(meters, key=lambda e: e[0]) or [(0, 4, 4)]
    if meters[0][0] > 0:
        meters.insert(0, (0, 4, 4))
    bar_meters, starts, at, i = [], [], 0.0, 0
    while at < end - 1e-9 or not bar_meters or len(bar_meters) < need:
        while i + 1 < len(meters) and q(meters[i + 1][0]) <= at + 1e-9:
            i += 1
        num, den = meters[i][1], meters[i][2]
        starts.append(at)
        bar_meters.append((num, den))
        at += 4 * num / den
        if i + 1 < len(meters) and q(meters[i + 1][0]) < at - 1e-9:
            report.setdefault('notes', []).append(
                f'a time signature inside a bar at quarter {q(meters[i + 1][0]):g}: read from the next bar'
            )
    bars = len(bar_meters)

    def bar_beat(t):
        k = max(0, min(bars - 1, next((j for j in range(bars) if j == bars - 1 or starts[j + 1] > t + 1e-9), 0)))
        return k + 1, round(t - starts[k], 9)

    def meant(t):
        """The bar and beat a word of the file belongs to: up to a thirty-second note off an eighth it is meant on it, as
        words played in or laid by another program come a little early or late."""
        k, beat = bar_beat(t)
        length = 4 * bar_meters[k - 1][0] / bar_meters[k - 1][1]
        near = min(round(beat * 2) / 2, length, key=lambda x: abs(x - beat))
        if abs(near - beat) > 0.125 + 1e-9 or near >= length - 1e-9 and k == bars:
            return k, beat
        return (k, round(near, 9)) if near < length - 1e-9 else (k + 1, 0.0)

    clock = {
        'bars': bars,
        'meter': list(bar_meters[0]),
        'tempo': [[round(q(t), 9), round(60e6 / us, 2)] for t, us in dict(tempo).items()] or [[0.0, 120.0]],
    }
    # before the first tempo event, the standard's 120 (the first event's tempo was copied back to the start)
    if clock['tempo'][0][0] > 0:
        clock['tempo'].insert(0, [0.0, 120.0])
    changes = [[k + 1, list(m)] for k, m in enumerate(bar_meters) if k and m != bar_meters[k - 1]]
    if changes:
        clock['meters'] = [[1, list(bar_meters[0])]] + changes

    harmony = []
    if chosen is not None:
        bad, moved = [], 0
        for t, s in chosen[2]:
            if chordish(s):
                b, beat = meant(q(t))
                moved += abs(starts[b - 1] + beat - q(t)) > 1e-6
                harmony.append({'bar': b, 'symbol': s, **({'beat': beat} if beat > 1e-9 else {})})
            else:
                bad.append(s)
        if bad:
            report['texts that are no chord'] = bad[:20]
        if moved:
            report.setdefault('notes', []).append(f'{moved} of the chord words lay a little off the beat: read on it')
        report['chords from'] = f'{chosen[0]}:{chosen[1]}'

    # ---- sections: a marker stream that is not the chords
    secs = []
    marks = next(
        (
            s
            for s in judged
            if s[1] == 'markers' and s is not chosen and s[3] in ('section-like', 'lyrics', 'mixed', 'possible lane')
        ),
        None,
    )
    if marks:
        got = sorted({meant(q(t))[0]: s for t, s in marks[2]}.items())
        if got and got[0][0] != 1:
            got = [(1, 'intro')] + got
        for k, (b, s) in enumerate(got):
            last = got[k + 1][0] if k + 1 < len(got) else bars + 1
            secs.append({'id': s, 'start_bar': b - 1, 'bars': last - b, 'intent': ''})
    if not secs:
        secs = [{'id': 'A', 'start_bar': 0, 'bars': bars, 'intent': ''}]

    # ---- the project's parts
    out = []
    used = set()
    for key in order:
        k, ch = key
        multi = sum(1 for x in order if x[0] == k) > 1
        base = (names[k] if fmt == 1 and names[k] else f'channel {ch + 1}') + (
            f' {ch + 1}' if multi and fmt == 1 else ''
        )
        tid = re.sub(r'[^A-Za-z0-9_]+', '_', base).strip('_') or f'part{len(out) + 1}'
        while tid in used:
            tid += '_'
        used.add(tid)
        ns = sorted(parts[key], key=lambda n: (round(n['on'], 9), n['pitch'], round(n['duration'], 9)))
        out.append(
            {
                'id': tid,
                'role': None,
                'drums': ch == 9,
                **program(k, ch),
                'notes': [
                    {
                        'id': f'{tid}_{j}',
                        'on': round(n['on'], 9),
                        'duration': round(n['duration'], 9),
                        'pitch': n['pitch'],
                        '_velocity': n['velocity'],
                    }
                    for j, n in enumerate(ns)
                ],
                '_key': key,
                '_name': names[k] if fmt == 1 else None,
            }
        )
    project = {
        'schema': 'music-production/v1',
        'title': title,
        'version': '1',
        'clock': clock,
        'sections': secs,
        'tracks': out,
        'harmony': harmony,
    }
    if meta:
        _apply(project, meta, fmt, report)
        # what the user names comes after what metadata restores
        if tune:
            from .sources import user_tune

            user_tune(
                project,
                tune,
                lambda t: str(tune) in (t['id'], t.get('_name') or '', f'{t["_key"][0]}:{t["_key"][1] + 1}'),
                report,
            )
    else:
        _roles(project, tune, report)
    # whose word a role is: our writers' metadata, or this reader's guess
    for t in project['tracks']:
        t['role_source'] = 'file' if meta else 'inferred'
    for t in project['tracks']:
        vel = {}
        for n in t['notes']:
            v = n.pop('_velocity', 80)
            if v != 80:
                vel[n['id']] = {'velocity': v}
        t['performance'] = {'notes': vel}
        if not t.get('drums'):
            t.pop('drums', None)
        for x in [x for x in t if x.startswith('_')]:
            t.pop(x)
    # metadata or not: no chords, recognised
    if not project['harmony'] and 'choose chords' not in report and 'confirm chords' not in report:
        from . import recognise

        recognise.fill(project, report)
    elif project['harmony']:
        from .sources import evidence

        project['harmony_evidence'] = evidence(
            project, 'marker' if chosen is not None and chosen[1] == 'markers' else 'lane'
        )
    return project, report


def _apply(project, meta, fmt, report):
    """Our writers' metadata: parts by name (format 1) or by the writer's channels (format 0)."""
    from .sources import apply_meta

    if fmt == 1:
        by = {t['_name']: t for t in project['tracks']}
        found = [(p, by.get(p['id'])) for p in meta['parts']]
    else:
        pitched = [p for p in meta['parts'] if not p['drums']]
        channel = {
            p['id']: (9 if p['drums'] else [c for c in range(16) if c != 9][pitched.index(p) % 15])
            for p in meta['parts']
        }
        by = {t['_key'][1]: t for t in project['tracks']}
        found = [(p, by.get(channel[p['id']])) for p in meta['parts']]
    apply_meta(project, meta, found, report)


FOUND = 'found from the notes, bar by bar'  # how a reader chose the tune's parts, in its words


def found(project, report, among=None):
    """The tune's parts in a project just read, from its notes (`melody`), written into it: the part that has the tune
    longest, None where no part reads as one. `among`: the parts with words, where several sing."""
    from . import melody
    from .song import bars_of

    led = melody.spans(project, [(b.start, b.start + b.length) for b in bars_of(project['clock'])], among)
    if not led:
        return None
    project['tune_found'] = led
    long = {}
    for a, b, p in led:
        long[p] = long.get(p, 0.0) + b - a
    # the parts as the user may name them: a voice a part was cut down to, as part:voice, one of the voices it has that
    # was left out (a part made of the other voices of one is no name the file knows)
    from .musicxml import in_order

    tracks = [t for t in project['tracks'] if t['notes'] and not t.get('drums')]
    parts = [t['id'] for t in tracks if not t.get('_voices_of')]
    cut = [
        f'{t["_voices_of"]}:{in_order({str(n["_voice"]) for n in t["notes"]})[0]}'
        for t in tracks
        if t.get('_voices_of') and all(n.get('_voice') is not None for n in t['notes'])
    ]
    if len(tracks) > 1:
        report.setdefault('notes', []).append(
            f'the tune: {FOUND}{" among the parts with lyrics" if among else ""}; if it is in another part, name that one '
            f'with --tune= (the parts: {", ".join(parts)}'
            + (f'; a voice of one as --tune={cut[0]}' if cut else '')
            + ')'
        )
    return next(t for t in project['tracks'] if t['id'] == max(long, key=long.get))


def _single(notes):
    ons = [round(n['on'], 6) for n in notes]
    return sum(ons.count(o) > 1 for o in set(ons)) < 0.2 * len(set(ons))


def _roles(project, tune, report, named=None):
    """The tune: the part a user names (or `named`, the track itself), else the parts whose notes read as one, bar by
    bar (`found`); the bass the lowest part that is mostly single notes; the rest harmony."""
    project.pop('tune_found', None)
    pitched = [t for t in project['tracks'] if not t.get('drums') and t['notes']]
    if tune:
        named = next(
            (t for t in pitched if str(tune) in (t['id'], t['_name'] or '', f'{t["_key"][0]}:{t["_key"][1] + 1}')), None
        )
        if named is None:
            raise ValueError(f'no part {tune!r} (the parts: {", ".join(t["id"] for t in pitched)})')
    singles = [t for t in pitched if _single(t['notes'])]
    middle = lambda t: sorted(n['pitch'] for n in t['notes'])[len(t['notes']) // 2]
    if named is None:
        named = found(project, report)
    low = min((t for t in singles if t is not named), key=middle, default=None)
    for t in project['tracks']:
        t['role'] = 'drums' if t.get('drums') else 'melody' if t is named else 'bass' if t is low else 'harmony'
