"""Song and plan in, arrangement out."""

from . import perform, pieces
from .check import check
from .engine import Engine
from .plan import Frame


def arrange(song, plan, stand_down=None, variants=True, lifted=(), withheld=()):
    """The arrangement; `stand_down` (bar numbers, or 'all') names where the passes that take clashes away leave the
    music alone. New mode: `variants` False writes today's figures everywhere; `lifted` rows play the drums variant's
    snare an octave higher, `withheld` rows keep today's figure."""
    frame = Frame(song, plan)
    engine = Engine(frame)
    engine.stand_down = set() if stand_down is None else stand_down
    engine.variants, engine.lifted, engine.withheld = variants, set(lifted), set(withheld)
    for row in frame.rows:
        engine.row = row
        engine.complete(row)
    perform.shape_tempo(frame)
    engine.sec = frame.seconds
    engine.run()
    return perform.play(engine)


def dry(song, plan):
    """A plan's engine with its tune set out and the joins' places taken, before a note is laid."""
    engine = Engine(Frame(song, plan))
    engine.stand_down, engine.variants, engine.lifted, engine.withheld = set(), True, set(), set()
    for row in engine.f.rows:
        engine.row = row
        engine.complete(row)
    perform.shape_tempo(engine.f)
    engine.sec = engine.f.seconds
    engine.lay_tune()
    for row in engine.f.rows:
        engine.row = row
        pieces.reserve(engine, row)
    return engine


def labelled(song, plan, stand_down=None):
    """The arrangement. The families the left hand plays are compared with old scores' over many versions, not row by
    row here: held to its row's own label, most of what the song's parts give the left hand would be withheld,
    although keeping it makes the versions less alike."""
    return arrange(song, plan, stand_down)


def _bars(arr, name, v):
    """The bars a fault names: each place's bar and the bar before it; for a row of held clashes, the whole row."""
    out = set()
    for p in v['places'] or []:
        if not isinstance(p, (list, tuple)) or not p:
            continue
        n = int(p[0])
        row = next((x for x in arr['rows'] if x['first'] == n), None) if name.startswith('H6 no clash held') else None
        out |= set(range(row['first'], row['last'] + 1)) if row else {n - 1, n}
    return out


def arranged(song, plan):
    """The arrangement and its report. The passes that take clashes away (`settle.clear_clashes`, `perform.let_go`,
    `perform.catch_after_runs`) may not add a hard fault that the same plan without them does not have: where they
    do, they stand down in the bars of that fault and the bar before each, at most three times, and everywhere if
    that is not enough. The arrangement then says where (`stood_down`)."""
    arr = labelled(song, plan)
    rep = check(arr)
    if rep['ok']:
        return arr, rep
    plain = labelled(song, plan, 'all')
    base = check(plain)

    def new(r):
        return {k: v for k, v in r['hard'].items() if not v['ok'] and base['hard'][k]['ok']}

    bars, now = set(), (arr, rep)
    for _ in range(3):
        added = new(now[1])
        if not added:
            break
        more = set().union(*[_bars(now[0], k, v) for k, v in added.items()]) - bars
        if not more:
            break
        bars |= more
        a = labelled(song, plan, set(bars))
        now = (a, check(a))
    if not new(now[1]):
        if bars:
            now[0]['stood_down'] = sorted(bars)
        return now
    plain['stood_down'] = 'all'
    return plain, base
