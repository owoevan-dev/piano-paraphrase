"""What goes first when the hands cannot: one staged resolver. New mode only; legacy mode keeps today's relief
(`settle.relieve`, `perform.ease`) as it is.

A conflict is a break of the hand model (`hands.judge`, which names the groups that make it) or an H2a pair (two chord
strokes of one hand under the arm limit). Its groups' optional tones are taken away, or moved, in stages, in this order:
  1  up strokes (`up`);
  2  inner chord tones (`inner`, `mid`); a single-tone `mid` attack only where stage 3 cannot move it;
  3  half-beat attacks of `comp`, the drums variant and `figure`: moved onto the beat, or taken away;
  4  a drums or bass variant leap: replaced by the close root;
  5  `counter`, then `second`;
  6  today's relief, which never touches a protected event;
  7  (never in the pass after performance timing) the one struck tone of a chord H7 needs, which `settle.give_back` then puts where the hands
     can take it, and which chord completion sees as gone and gives elsewhere beforehand: as today's relief does.
Protected: the tune, the chord's first bass key (its root only), the one struck tone of a chord H7 needs (but for stage
7), written notes and set pieces. A locked row is not: it plays its plan again, and what the hands could not keep of it
goes again as it went when the row was liked. At stage k every subset of the optional tones of stages 1 to k in the
conflict's groups is a candidate (all of them up to four tones, else greedily by cost), so a chord can lose tones of
several stages at once. Each candidate is tried on a copy and judged again around the conflict; it is taken only if that
window has fewer breaks and none it did not have. Among the candidates that pass, the one whose most expensive stage is
earliest wins, then the lower cost: the lower priority first, then the tone farther from the tune, then time and pitch.
What is left is named: infeasible where only protected tones remain, unresolved where the budget ran out."""

import collections
import itertools

from . import hands

STAGES = {
    1: 'up strokes',
    2: 'inner chord tones',
    3: 'half-beat attacks',
    4: 'variant leaps',
    5: 'counter, then second',
    6: "today's relief",
    7: 'needed tones given up',
}
MOVABLE = ('comp', 'drums', 'figure')  # the cards whose half-beat attacks stage 3 moves
EXHAUSTIVE = 4  # tones a conflict tries every subset of
SEP = 1500.0  # ms: conflicts farther apart are settled in one pass


def breaks(gs, limits, margin, arm=None):
    """The hand's breaks with their groups: `hands.judge`'s (the song's own leaps left out) and, given `arm` (ms), H2a's
    pairs as ('arm floor', beat, ratio, (earlier, later)): consecutive chord strokes (two keys or more, no ornament;
    single keys between do not part them), the later not a roll, closer than `arm` times `margin` from the earlier's
    last key to the later's first."""
    groups = [g for g, _ in gs]
    out = [b for b in hands.judge(groups, 5, margin, groups=True, limits=limits)[0] if b[0] != 'own move']
    if arm is not None:
        chords = [i for i, g in enumerate(groups) if len(g['keys']) > 1 and not g['orn']]
        for a, b in zip(chords, chords[1:]):
            gap = groups[b]['t'] - groups[a]['end']
            if not groups[b]['roll'] and gap < arm * margin - 1e-6:
                out.append(('arm floor', groups[b]['beat'], arm * margin / max(0.1, gap), (a, b)))
    return out


def stage(e, movable=None):
    """The stage that may take an optional event away (1-5), or None (only today's relief may)."""
    k = e.get('kind')
    can_move = movable(e) if movable is not None else False
    if k == 'up':
        return 1
    if can_move:
        return 3
    if k in ('inner', 'mid'):
        return 2
    if e.get('card') in ('drums', 'bass') and e.get('leap'):
        return 4
    if k in ('counter', 'second'):
        return 5
    return None


def cost(e, group):
    """A tone's cost: its priority, then how close it is to the tune (the tone nearer it costs more), then time and
    pitch."""
    tune = [x['pitch'] for x in group if x.get('kind') == 'tune']
    near = -min((abs(e['pitch'] - t) for t in tune), default=0)
    return (e.get('prio', 0), near, e.get('on', 0), e['pitch'])


def _window(gs, idx, pad=6):
    """The time span [t0, t1] (ms) of the conflict's groups and `pad` groups either side."""
    lo, hi = max(0, min(idx) - pad), min(len(gs) - 1, max(idx) + pad)
    return gs[lo][0]['t'] - 1e-6, gs[hi][0]['end'] + 1e-6


def _inside(gs, span):
    return [x for x in gs if span[0] <= x[0]['t'] <= span[1]]


def _sig(bs):
    return collections.Counter((b[0], round(b[1], 4)) for b in bs)


def apply(evs, edit):
    """The events with an edit made: [(event, 'remove' | 'move' | 'repitch', value)]; a moved or repitched event is a
    new dict. One that would strike a key another event strikes at its new onset is taken away instead: the key
    sounds there already, and two attacks of one key at once are H3's fault (strokes moved onto beats where the tune,
    an inner tone or another stroke struck the same key; the planner then spent its 14 versions changing the tune).
    Stage 3's words allow it: moved onto the beat, or taken away."""
    by = {id(e): (a, v) for e, a, v in edit}
    out, changed = [], []
    for e in evs:
        a = by.get(id(e))
        if a is None:
            out.append(e)
        elif a[0] == 'move':
            out.append(
                {
                    **{k: v for k, v in e.items() if k != 'match'},
                    'on': a[1]['on'],
                    'dur': a[1]['dur'],
                    'group': a[1].get('group', e.get('group')),
                }
            )
            changed.append(out[-1])  # its card and part stay, not the source's place
        elif a[0] == 'repitch':
            out.append({**e, 'pitch': a[1]})
            changed.append(out[-1])
    if changed:
        mine, pitches = {id(x) for x in changed}, {x['pitch'] for x in changed}
        keys = collections.defaultdict(list)
        for x in out:
            if x['pitch'] in pitches and id(x) not in mine:
                keys[x['pitch']].append(x['on'])
        twins = set()
        # of two edited events on one key and onset, the later goes
        for x in sorted(changed, key=lambda x: (x['on'], x['pitch'])):
            if any(abs(on - x['on']) < 1e-4 for on in keys[x['pitch']]):
                twins.add(id(x))
            else:
                keys[x['pitch']].append(x['on'])
        if twins:
            out = [x for x in out if id(x) not in twins]
    return out


class Resolver:
    """The resolver for one arrangement. `build(evs, hand)` gives a hand's groups in time order, [(group, events)];
    `protect(e, events of its group)` says whether an event is protected; `move(e)` gives a half-beat attack's place
    on the beat ({'on', 'dur', 'group'}) or None; `root(e)` the close root for a variant leap, or None; `relief(gs,
    i, kind)` today's victims for a break at group i."""

    def __init__(
        self,
        build,
        limits,
        margin,
        arm=None,
        protect=None,
        move=None,
        root=None,
        relief=None,
        budget=60,
        clip=None,
        spare=None,
    ):
        self.build, self.limits, self.margin, self.arm = build, limits, margin, arm
        self.clip = clip or (lambda evs, span: evs)  # the events near a span: a trial builds only those
        self.protect = protect or (lambda e, g: e.get('kind') == 'tune')
        self.move, self.root, self.relief, self.budget = move, root, relief, budget
        self.spare = spare  # (event, its group): protected only as a chord's needed tone (stage 7)
        self.log = collections.Counter()  # stage name: conflicts it settled
        self.outcomes = []  # (hand, beat, kind, 'infeasible' | 'unresolved within its budget')

    def options(self, e, st):
        """The edits a tone allows at its stage."""
        if st == 3:
            out = []
            where = self.move(e) if self.move else None
            if where is not None:
                out.append((e, 'move', where))
            return out + [(e, 'remove', None)]
        if st == 4:
            p = self.root(e) if self.root else None
            return [(e, 'repitch', p)] if p is not None and p != e['pitch'] else [(e, 'remove', None)]
        return [(e, 'remove', None)]

    def solve(self, evs, hand):
        """Settle every conflict of one hand in `evs` (edited in place), the worst first (the higher ratio, then the
        earlier). The hand is built and judged once a pass, and the pass settles every conflict whose groups are more
        than `SEP` ms from those of the conflicts it has settled (the hand model's look ahead and a stroke moved onto
        its beat); the nearer ones are judged again in the next pass. The budget counts passes, as today's relief
        counts its rounds (60). Judging the whole hand again after each conflict took most of a new-mode version's time,
        and 200 conflicts a hand left a song's comping unsettled."""
        given_up = set()
        for _ in range(self.budget):
            gs = self.build(evs, hand)
            bs = [b for b in breaks(gs, self.limits, self.margin, self.arm) if (b[0], round(b[1], 4)) not in given_up]
            if not bs:
                return
            changed, there = [], {id(e) for e in evs}  # (from, to) in ms: the conflicts this pass has settled
            for b in sorted(bs, key=lambda b: (-b[2], b[1])):
                lo, hi = gs[min(b[3])][0]['t'], gs[max(b[3])][0]['end']
                if any(lo < z + SEP and hi > a - SEP for a, z in changed) or any(
                    id(e) not in there for i in b[3] for e in gs[i][1]
                ):
                    continue  # or a run an earlier conflict took away whole reaches here
                if self.settle(evs, hand, gs, b) or self.today(evs, hand, gs, b) or self.give_up(evs, gs, b):
                    changed.append((lo, hi))
                    there = {id(e) for e in evs}
                    continue
                given_up.add((b[0], round(b[1], 4)))
                self.outcomes.append((hand, b[1], b[0], 'infeasible'))
        gs = self.build(evs, hand)
        for b in breaks(gs, self.limits, self.margin, self.arm):
            if (b[0], round(b[1], 4)) not in given_up:
                self.outcomes.append((hand, b[1], b[0], 'unresolved within its budget'))

    def settle(self, evs, hand, gs, b):
        """Stages 1-5 for one conflict: the best passing candidate, committed; False if none passes."""
        idx = b[3]
        span = _window(gs, idx)
        near = self.clip(evs, span)
        before = _sig(breaks(_inside(self.build(near, hand), span), self.limits, self.margin, self.arm))
        tones = []
        for i in idx:
            group = gs[i][1]
            for e in group:
                if self.protect(e, group):
                    continue
                st = stage(e, (lambda x: self.move(x) is not None) if self.move else None)
                if st is not None:
                    tones.append((st, cost(e, group), e))
        tones.sort(key=lambda t: (t[0], t[1]))
        for k in range(1, 6):
            pool = [t for t in tones if t[0] <= k]
            if not any(t[0] == k for t in pool):
                continue
            if len(pool) <= EXHAUSTIVE:
                subsets = [c for n in range(1, len(pool) + 1) for c in itertools.combinations(pool, n)]
            else:
                ordered = sorted(pool, key=lambda t: t[1])
                subsets = [tuple(ordered[:n]) for n in range(1, len(ordered) + 1)]
            found = []
            for sub in subsets:
                opts = [self.options(e, st) for st, _, e in sub]
                if len(sub) <= EXHAUSTIVE:
                    edits = itertools.product(*opts)
                else:
                    # a wide conflict (a busy comp part): every tone moved where it can be, or every one taken away;
                    # every mix of them ran to thousands
                    edits = [[o[0] for o in opts]] + ([[o[-1] for o in opts]] if any(len(o) > 1 for o in opts) else [])
                for edit in edits:
                    trial = apply(near, list(edit))
                    after = _sig(breaks(_inside(self.build(trial, hand), span), self.limits, self.margin, self.arm))
                    if not (after - before) and sum(after.values()) < sum(before.values()):
                        found.append(((max(st for st, _, _ in sub), sorted(c for _, c, _ in sub)), list(edit)))
            if found:
                (top, _), edit = min(found, key=lambda f: f[0])
                evs[:] = apply(evs, edit)
                self.log[STAGES[top]] += 1
                return True
        return False

    def give_up(self, evs, gs, b):
        """Stage 7: the cheapest tone of the conflict that only H7's need protects, the later group's first."""
        if self.spare is None:
            return False
        for i in sorted(b[3], reverse=True):
            group = gs[i][1]
            free = sorted((e for e in group if self.spare(e, group)), key=lambda e: cost(e, group))
            if free:
                gone = id(free[0])
                evs[:] = [e for e in evs if id(e) != gone]
                self.log[STAGES[7]] += 1
                return True
        return False

    def today(self, evs, hand, gs, b):
        """Stage 6: today's relief for this break, its protected events kept."""
        idx = b[3]
        if b[0] == 'arm floor':  # H2a: the less important chord loses a tone, then the other
            pair = sorted(idx, key=lambda i: max((e.get('prio', 0) for e in gs[i][1]), default=0))
            victims = []
            for i in pair:
                free = sorted((e for e in gs[i][1] if not self.protect(e, gs[i][1])), key=lambda e: cost(e, gs[i][1]))
                if free:
                    victims = [free[0]]
                    break
        else:
            i = min(idx) if b[0] == 'rate' else max(idx)
            group_of = {id(e): g for _, g in gs for e in g}
            victims = [
                e
                for e in ((self.relief(gs, i, b[0]) if self.relief else None) or [])
                if not self.protect(e, group_of.get(id(e), [e]))
            ]
        if not victims:
            return False
        gone = {id(e) for e in victims}
        evs[:] = [e for e in evs if id(e) not in gone]
        self.log[STAGES[6]] += 1
        return True


# ---- the engine's arrangement
def fixed(en, e, group):
    """What is never taken away, but for H7's needed tone: the tune, written notes, set pieces, the chord's first bass
    key."""
    if e['kind'] in ('tune', 'written') or e.get('piece'):
        return True
    return e['kind'] == 'bass1' and e['pitch'] == min(x['pitch'] for x in group if x['kind'] == 'bass1')


def protected(en, e, group):
    """`fixed`, and a chord's one struck tone that H7 needs."""
    from .settle import _only_needed

    return fixed(en, e, group) or _only_needed(en, e)


def on_the_beat(en, e, tune=None):
    """Stage 3's move: a half-beat attack of `comp`, the drums variant or `figure` onto the pulse before it, joining the
    hand's group there (its end kept); None for anything else or an attack already on a pulse, or a right-hand one
    the tune there lies under (`tune`: the tune's events in time order: a chord laid under F6 must not go to F#5 and
    cover it)."""
    if e.get('card') not in MOVABLE:
        return None
    bar = en.f.bar_at(e['on'])
    starts = [bar.start + off for off, _ in bar.pulses]
    if any(abs(e['on'] - p) < 1e-4 for p in starts):
        return None
    p = max((x for x in starts if x <= e['on'] + 1e-4), default=None)
    if p is None:
        return None
    if e['hand'] == 'R':
        from .borrow import _under

        top, roof, over = _under(
            tune if tune is not None else sorted((x for x in en.ev if x['kind'] == 'tune'), key=lambda x: x['on']), p
        )
        if top is not None and (e['pitch'] >= roof or over is not None and e['pitch'] <= over):
            return None
    group = next((x['group'] for x in en.ev if x['hand'] == e['hand'] and abs(x['on'] - p) < 1e-4), e.get('group'))
    return {'on': p, 'dur': round(e['dur'] + e['on'] - p, 6), 'group': group}


def close_root(en, e):
    """Stage 4's repitch: the chord's root nearest the left hand's lowest key before the leap."""
    c = en.f.chord_at(e['on'])
    if c is None:
        return None
    before = [x for x in en.ev if x['hand'] == 'L' and x['on'] < e['on'] - 1e-4 and x['kind'] in ('bass1', 'bass')]
    ref = max(before, key=lambda x: (x['on'], -x['pitch']))['pitch'] if before else e['pitch']
    return min((p for p in range(ref - 6, ref + 7) if p % 12 == c.root), key=lambda p: (abs(p - ref), p))


def run(en, changes, ms=False, margin=None, which='RL'):
    """The resolver over both hands of the engine's events, at the profile's difficulty: H2a's pairs at the arm limit,
    the planning margin unless told (perform's timing pass judges at 1.0 with `ms`). Returns {hand: {stage: conflicts
    it settled}}; what this pass could not part is `en.unresolved`, in place of what an earlier pass named for these
    hands (the report once listed a conflict twice that was gone in the end)."""
    from . import profile, settle
    from .engine import MARGIN

    # stage 7, before give_back only
    needed_only = None if ms else lambda e, g: not fixed(en, e, g) and settle._only_needed(en, e)
    limits = profile.limits(en.level)
    tune = sorted((x for x in en.ev if x['kind'] == 'tune'), key=lambda x: x['on'])  # never edited here
    r = Resolver(
        lambda evs, hand: settle.build(en, hand, changes, events=evs, ms=ms),
        limits,
        MARGIN if margin is None else margin,
        limits[3],
        protect=lambda e, g: protected(en, e, g),
        move=lambda e: on_the_beat(en, e, tune),
        root=lambda e: close_root(en, e),
        relief=lambda gs, i, kind: settle.victims(en, gs, i, kind),
        clip=lambda evs, span: [
            e for e in evs if span[0] - 2000 <= en.sec(e['on']) * 1000 + (e.get('ms', 0) if ms else 0) <= span[1] + 2000
        ],
        spare=needed_only,
    )
    out = {}
    for hand in which:
        r.log.clear()
        r.solve(en.ev, hand)
        out[hand] = dict(r.log)
    # in time order
    en.unresolved = [u for u in getattr(en, 'unresolved', []) if u['hand'] not in which] + [
        {'hand': h, 'beat': b, 'kind': k, 'outcome': o}
        for h, b, k, o in sorted(r.outcomes, key=lambda x: (x[1], x[0], x[2]))
    ]
    r.outcomes = []
    return out
