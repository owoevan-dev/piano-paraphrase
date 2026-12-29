"""The measures of the cards: what each card found in the song, what it wrote, and what of that is on the song's own
places at the end.

The engine records, before anything is cleaned up, each card's opportunities in each row and window
(`arr['opportunities']`, frozen: the counts of source attacks detected, enabled by the settings and the band, feasible
by the gates, and requested by the plan). Each event a card writes keeps its card, its source part and the source
attacks it was written from (`match`: [[id, onset in the arrangement's beats],...]; a generated anchor, completion or
fallback has none). `count` reads both from the finished arrangement: an event survives on a source attack when it still
starts within a 32nd (an eighth of a quarter) of it, and each source attack is credited once."""

import collections

NEAR = 0.125  # a 32nd, in quarters


def count(arr):
    """{card: detected, enabled, feasible, requested (summed over the opportunities), written (events), on_source
    (events on a place they were written from), surviving (source attacks credited once), both within a 32nd,
    coverage (surviving over detected-and-enabled) and precision (on_source over written), each None where its
    denominator is 0}."""
    out = collections.defaultdict(
        lambda: dict.fromkeys(('detected', 'enabled', 'feasible', 'requested', 'written', 'on_source'), 0)
    )
    for o in arr.get('opportunities') or []:
        for k in ('detected', 'enabled', 'feasible', 'requested'):
            out[o['card']][k] += o.get(k, 0)
    credited = collections.defaultdict(set)
    for e in arr.get('events') or []:
        if e.get('accent') and not e.get('card'):  # an accent at band 1 is the tune note itself, louder
            e = {**e, **e['accent'], 'card': 'accent'}
        if not e.get('card'):
            continue
        c = out[e['card']]
        c['written'] += 1
        # an attack of a part, each time it is played (a note moved off its source's place counted too)
        near = {
            (e.get('src'), src, round(at, 3)) for src, at in e.get('match') or [] if abs(e['on'] - at) <= NEAR + 1e-9
        }
        if near:
            c['on_source'] += 1
            credited[e['card']] |= near
    for card, c in out.items():
        c['surviving'] = len(credited[card])
        c['coverage'] = c['surviving'] / c['enabled'] if c['enabled'] else None
        c['precision'] = c['on_source'] / c['written'] if c['written'] else None
    return {k: out[k] for k in sorted(out)}


WORDS = {
    'drums': 'the kicks and snares in the left hand',
    'bass': 'the bass in the left hand',
    'comp': "chords in the accompaniment's rhythm",
    'held': 'held chords',
    'double': 'the doubling',
    'accent': 'accents',
    'second': 'the second line',
    'figure': 'a figuration',
    'quiet': 'a quiet figuration',
    'riff': 'the riff',
    'counter': 'the counter-line',
    'hit': "the drums' hits",
}


def unplayed(arr):
    """The report's line on the parts a row's `set` named and the row could not take, each with why; None where every
    one was."""
    bits = []
    for r in arr.get('rows', []):
        rec = r.get('parts') or {}
        st = rec.get('set') or {}
        named = {
            k
            for d in (st, *(st.get('windows') or {}).values())
            for k, v in d.items()
            if isinstance(v, dict) and k != 'windows'
        }
        why = [x for x in rec.get('refused') or [] if x.split(':')[0].split(' ')[0] in named]
        if why:
            bits.append(f'row {r["n"] + 1} {"; ".join(why)}')
    return "asked for in the plan's `set`, not played: " + ' | '.join(bits) if bits else None


def taken(arr, counts):
    """The report's line on what the version plays of the song's parts: each card's notes, and how many of the attacks
    it could take there are heard (`count`); the drums' fills by how many found room. None where no card found
    anything. A version with a design leaves most of them out in every row and says so once (`design.said`): only what
    is played is counted there."""
    bits = [
        f'{WORDS[k]} {c["written"]} note{"s" if c["written"] != 1 else ""} ({c["surviving"]} of {c["enabled"]} places)'
        for k, c in counts.items()
        if k in WORDS and c['enabled'] and (c['written'] or 'design' not in arr)
    ]
    fills = [
        t['drum_fill']
        for r in arr.get('rows', [])
        for t in (r.get('parts') or {}).get('played', [])
        if 'drum_fill' in t
    ]
    if fills:
        bits.append(f"the drums' fills {sum(x['written'] for x in fills)} of {sum(x['of'] for x in fills)}")
    return "from the song's parts: " + '; '.join(bits) if bits else None
