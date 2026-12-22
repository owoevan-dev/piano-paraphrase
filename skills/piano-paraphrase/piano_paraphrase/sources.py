"""What both readers (`musicxml`, `midifile`) share: our own test writers' metadata, applied to the parts a file was
read into.

Where a part holds the notes the metadata lists, they take back their ids, labels and exact times by order, and the
project is the song file's again. Where another program changed a part's notes (a real export: MuseScore's MusicXML, a
sequencer's MIDI), only what still fits is used: the parts' ids and roles, the sections, the plan's inputs, the clock's
statements, and the tune's own notes, found by onset and pitch, which keep their ids and are marked as the tune; the
report names the parts whose notes differ."""

LABEL = 'tune'


def apply_meta(project, meta, found, report):
    """`found`: [(metadata part, the track read for it or None)], in the metadata's order."""
    tune = {}
    for part, nid, on, pitch in meta.get('tune') or []:
        tune.setdefault(part, {})[(round(float(on), 4), int(pitch))] = nid
    tracks, changed = [], []
    for p, t in found:
        if t is None:
            if p['notes']:
                report.setdefault('notes', []).append(f'the metadata names a part the file does not have: {p["id"]}')
            continue
        t['id'], t['role'], t['drums'] = p['id'], p['role'], p['drums']
        if len(t['notes']) == len(p['notes']):
            exact = {int(k): v for k, v in (p.get('exact') or {}).items()}
            for k, (n, (nid, phrase, art)) in enumerate(zip(t['notes'], p['notes'])):
                n['id'] = nid
                if phrase is not None:
                    n['phrase'] = phrase
                if art is not None:
                    n['articulation'] = art
                if k in exact:
                    n['on'], n['duration'] = exact[k]
        else:
            changed.append(p['id'])
            mine = tune.get(p['id'], {})
            for k, n in enumerate(t['notes']):
                nid = mine.get((round(n['on'], 4), n['pitch']))
                n['id'] = nid if nid is not None else f'{p["id"]}_{k}'
                if nid is not None:
                    n['phrase'] = LABEL
        tracks.append(t)
    ids = {t['id'] for t in tracks}
    tracks += [t for t in project['tracks'] if t['id'] not in ids and all(t is not x for _, x in found)]
    project['tracks'] = tracks
    if changed:
        report['notes changed from the metadata'] = changed
    project['title'] = meta.get('title') or project['title']
    project['sections'] = meta['sections']
    if meta.get('plan'):
        project['plan'] = meta['plan']
    for k, v in (meta.get('clock') or {}).items():
        project['clock'][k] = v
    if meta.get('tempo'):
        project['clock']['tempo'] = meta['tempo']
    for h in meta.get('harmony') or []:
        if h['i'] < len(project['harmony']):
            project['harmony'][h['i']].update({k: v for k, v in h.items() if k != 'i'})


def user_tune(project, tune, match, report):
    """The part the user names carries the tune, over what a writer's metadata restored: it alone has the melody role,
    and the metadata's leads give way."""
    named = next((t for t in project['tracks'] if not t.get('drums') and t['notes'] and match(t)), None)
    if named is None:
        raise ValueError(
            f'no part {tune!r} (the parts: {", ".join(t["id"] for t in project["tracks"] if t["notes"] and not t.get("drums"))})'
        )
    for t in project['tracks']:
        if t is named:
            t['role'] = 'melody'
        elif t.get('role') == 'melody':
            t['role'] = 'countermelody'
    project.pop('plan', None)
    report.setdefault('notes', []).append(f"the tune: {named['id']}, as asked (--tune), over the metadata's")


def evidence(project, origin):
    """The evidence of stated chords: every span from a chord to the next with its exact time, its origin ('symbol',
    'lane' or 'marker') and the spans inside it where notes sound, so that the gaps where nothing sounded are kept
    beside the music's one list."""
    from .recognise import sounding
    from .song import Song

    if not project.get('harmony'):
        return []
    song = Song(project)
    drums = {t['id'] for t in project['tracks'] if t.get('drums')}
    notes = [n for part, ns in song.notes.items() if part not in drums for n in ns]
    rows = sorted(project['harmony'], key=lambda h: (int(h['bar']), float(h.get('beat') or 0)))
    starts = [song._where(int(h['bar']), float(h.get('beat') or 0)) for h in rows]
    out = []
    for k, (h, a) in enumerate(zip(rows, starts)):
        b = starts[k + 1] if k + 1 < len(starts) else song.length
        if b - a > 1e-9:
            out.append(
                {
                    'from': round(a, 6),
                    'to': round(b, 6),
                    'origin': origin,
                    'symbol': h['symbol'],
                    'sounding': sounding(notes, a, b),
                }
            )
    return out


def summary(project):
    """What a report says of the chords' evidence: the recognised spans, the unsure ones and the gaps where nothing
    sounded, by bar and beat (from 1)."""
    from .song import Song

    ev = project.get('harmony_evidence') or []
    if not ev:
        return None
    song = Song(project)

    def at(x):
        bar = song.bar_at(x)
        return [bar.n, round(x - bar.start + 1, 4)]

    gaps = []
    for e in ev:
        if e['origin'] == 'none':
            gaps.append(at(e['from']) + [round(e['to'] - e['from'], 4)])
            continue
        edge = e['from']
        for a, b in e.get('sounding') or []:
            if a > edge + 1e-6:
                gaps.append(at(edge) + [round(a - edge, 4)])
            edge = max(edge, b)
        if e['to'] > edge + 1e-6:
            gaps.append(at(edge) + [round(e['to'] - edge, 4)])
    rec = [e for e in ev if e['origin'] == 'recognised']
    return {
        'origins': sorted({e['origin'] for e in ev if e['origin'] != 'none'}),
        'recognised': [at(e['from']) + [e['symbol'], e['lead']] for e in rec],
        'unsure': [at(e['from']) + [e['symbol'], e['lead']] for e in rec if e['unsure']],
        'gaps': gaps,
    }
