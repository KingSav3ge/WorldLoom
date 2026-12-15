"""Settlements of a region living side by side on several processor cores (speed only, 14 December 2026).

`advance(rw, days, ...)` gives exactly what `region_trade.advance(rw, days)` gives, one settlement after
another: the same people, stocks, records and logs, to the last gram. No rule and no number is changed
here, and none is added; this module only decides which process lives which settlement's day.

Why the result is the same. Within a day, settlements touch each other in three ways only:

- **The carrier's cart.** On a visit day a hub's carrier goes round its circuit in order, and what one place
  sells the next can buy. So on a visit day every circuit is lived whole, in order, by one process (several
  circuits can still go side by side). On other days no cart moves and every settlement is on its own.
- **Moving and founding** (region_migration, region_growth), after every settlement's day. These always run
  in the calling process, on the whole region. Each helper first runs migration's own daily pass on its own
  settlements with the choice of a destination taken away: on most days nobody anywhere reaches that choice
  ("a quiet day"), the pass has only kept each place's own count of hungry days, and nothing needs to cross.
  When any place does reach it, or it is the first day of a month (dues, support, founding, levels), or the
  last day asked for, every settlement comes home first, the counts are put back as they were that morning,
  and migration and growth run here exactly as they always have.
- **The land.** Each settlement draws only on the cells of its own reach, so those cells travel with it.
  The region's weather and wildlife do not depend on what is drawn; the one sum over every cell (the year's
  timber and fish in the region's history) is made after the cells have been brought home.

The helpers are separate, long-lived processes started the way Windows starts them (spawn), so the same
code runs on Windows, macOS and Linux. They call the engine's own `region_trade.advance` on their share of
the settlements; three engine functions are replaced inside the helpers only (never in the calling process):
`region_migration._destinations` (stops the pass: not a quiet day), `region_growth.end_of_day` (growth waits
for the calling process) and `region_trade._abroad` (wrapped, to check a circuit is whole when its carrier
sets out). If the engine ever changes so that one of the assumptions above no longer holds, the check in
tests/test_side_by_side.py (side by side against one at a time, compared in full) fails.

When side by side is not possible (one core, one settlement, no carriers, mixed profiles), the days are run
one settlement at a time, as before.
"""
import hashlib
import multiprocessing
import os
import pickle
import traceback

import region
import region_growth
import region_migration
import region_trade

DAY = 86400
_TRADE_KEYS = {'profile', 'circuits', 'carriers', 'records'}
_MISSING = '\x00missing'


# ---------------------------------------------------------------- comparing two runs

def fingerprint(value):
    """A digest of a whole state (a region run, a world, anything made of plain values), for checking that two
    runs came out the same. The order of dictionaries and lists counts; sets are taken in sorted order."""
    h = hashlib.sha256()

    def walk(v):
        if isinstance(v, dict):
            h.update(b'{')
            for k, x in v.items():
                walk(k)
                walk(x)
            h.update(b'}')
        elif isinstance(v, (list, tuple)):
            h.update(b'[')
            for x in v:
                walk(x)
            h.update(b']')
        elif isinstance(v, (set, frozenset)):
            h.update(b'<')
            for x in sorted(v, key=repr):
                walk(x)
            h.update(b'>')
        else:
            h.update(f'{type(v).__name__}:{v!r};'.encode())

    walk(value)
    return h.hexdigest()


# ---------------------------------------------------------------- packing a settlement to travel

def _pack(sid, rs, memo, carrier, short_run, cells):
    """One settlement with what belongs to it. Its region is left out: each process has its own copy."""
    r = rs['region']
    rs['region'] = None
    try:
        return pickle.dumps({'sid': sid, 'rs': rs, 'memo': memo, 'carrier': carrier, 'short_run': short_run,
                             'cells': cells}, protocol=pickle.HIGHEST_PROTOCOL)
    finally:
        rs['region'] = r


def _each(rw, each_place, memos):
    if each_place:
        for sid, rs in rw['places'].items():
            each_place(sid, rs, memos.setdefault(sid, {}))


def one_at_a_time(rw, days, each_place=None, memos=None):
    """The same call without helpers: region_trade.advance (or, without carriers, region_settlement.advance_all)
    with each_place(sid, rs, memo) called for every settlement at each day's end."""
    memos = {} if memos is None else memos
    if 'trade' in rw:
        region_trade.advance(rw, days, after_day=lambda rw: _each(rw, each_place, memos))
    else:
        import region_settlement
        region_settlement.advance_all(rw, days, after_day=lambda rw: _each(rw, each_place, memos))


# ---------------------------------------------------------------- the helper process

class _NotQuiet(Exception):
    """Migration reached the choice of a destination: the day's moving must be done on the whole region."""


def _not_quiet(*args, **kwargs):
    raise _NotQuiet()


class _Hand:
    """What one helper process holds: a copy of the region and some of its settlements."""

    def __init__(self):
        self.region = None
        self.common = None
        self.places = {}
        self.memos = {}
        self.carriers = {}
        self.records = []
        self.before = None  # this morning's hungry-day counts, until the day is confirmed
        self.visited = []

    def base(self, region_bytes, common_bytes):
        self.region = pickle.loads(region_bytes)
        self.common = pickle.loads(common_bytes)
        self.places, self.memos, self.carriers, self.records, self.before = {}, {}, {}, [], None

    def rebase(self, common_bytes):
        """After settlements came home on a day the region itself was not changed: keep the region, take the
        caller's new notes (migration's, the circuits)."""
        assert not self.places and not self.records
        self.common = pickle.loads(common_bytes)
        self.memos, self.carriers, self.before = {}, {}, None

    def give(self, bundles):
        mig = self.common['migration']
        for raw in bundles:
            b = pickle.loads(raw)
            sid, rs = b['sid'], b['rs']
            rs['region'] = self.region
            self.places[sid] = rs
            self.memos[sid] = b['memo']
            if b['carrier'] is not None:
                self.carriers[sid] = b['carrier']
            if b['cells'] is not None:
                for i, cell in b['cells'].items():
                    self.region['cells'][i] = cell
            if mig is not None and b['short_run'] is not None:
                if b['short_run'] == _MISSING:
                    mig['short_run'].pop(sid, None)
                else:
                    mig['short_run'][sid] = b['short_run']

    def _restore(self):
        if self.before is not None:
            mig = self.common['migration']
            for sid, run in pickle.loads(self.before).items():
                if run == _MISSING:
                    mig['short_run'].pop(sid, None)
                else:
                    mig['short_run'][sid] = run
            self.before = None

    def take(self, sids):
        """Hand settlements back (all of them when sids is None), as they stood before an unconfirmed day's
        migration pass."""
        self._restore()
        mig = self.common['migration']
        out = []
        for sid in (sorted(self.places) if sids is None else sids):
            rs = self.places.pop(sid)
            run = None if mig is None else mig['short_run'].get(sid, _MISSING)
            cells = {i: self.region['cells'][i] for i in rs['reach']}
            out.append(_pack(sid, rs, self.memos.pop(sid), self.carriers.pop(sid, None), run, cells))
        return out

    def take_records(self):
        out, self.records = self.records, []
        return out

    def cells(self):
        return {i: self.region['cells'][i] for rs in self.places.values() for i in rs['reach']}

    def _rw(self, today):
        """The helper's share as a region run of its own, for the engine's functions."""
        ids = sorted(self.places, key=lambda s: (self.places[s]['world']['seconds'] // DAY != today, s))
        full = self.common['circuits']
        rw = {'schema_version': 1, 'region': self.region, 'places': {s: self.places[s] for s in ids},
              'focus': self.common['focus'],
              'trade': {'profile': self.common['profile'], 'records': self.records, 'carriers': self.carriers,
                        'circuits': {h: [m for m in full[h] if m in self.places] for h in full if h in self.carriers}}}
        if self.common['migration'] is not None:
            rw['migration'] = self.common['migration']
        if self.carriers and ids:  # the carriers' calendar is read from the first settlement's clock
            assert self.places[ids[0]]['world']['seconds'] // DAY == today, 'no settlement here keeps the first clock'
        return rw

    def visits(self, today):
        """Whether any carrier whose hub is here sets out today (the test region_trade.advance makes)."""
        if not self.carriers:
            return False
        rw = self._rw(today)
        spec = region_trade.data()['profiles'][self.common['profile']]
        usual = region_trade.materials.data()['trader']['every_days']
        for hub in self.carriers:
            every = region_trade._every_days(rw, hub, spec, usual)
            if today % every == every - 1:
                return True
        return False

    def day(self, today):
        """Live one day. Returns True when it was a quiet day for migration here."""
        if not self.places:
            region.advance(self.region, 1)
            return True
        mig = self.common['migration']
        if mig is not None:
            self.before = pickle.dumps({s: mig['short_run'].get(s, _MISSING) for s in self.places})
        del self.visited[:]
        quiet = True
        try:
            region_trade.advance(self._rw(today), 1)
        except _NotQuiet:
            quiet = False
        full = self.common['circuits']
        for hub in self.visited:
            assert all(m in self.places for m in full[hub]), (
                f'the carrier of {hub} set out on a day its circuit was not together: side_by_side\'s reading of '
                f'visit days is out of step with region_trade.advance')
        return quiet

    def commit(self):
        """The day stands as lived (a quiet day everywhere): the caller's end-of-day function runs here."""
        self.before = None
        f = self.common['each_place']
        if f:
            for sid in sorted(self.places):
                f(sid, self.places[sid], self.memos[sid])


def _serve(conn):
    region_migration._destinations = _not_quiet
    region_growth.end_of_day = lambda rw: None
    hand = _Hand()
    abroad = region_trade._abroad

    def _abroad(rw, hub, spec):
        hand.visited.append(hub)
        return abroad(rw, hub, spec)

    region_trade._abroad = _abroad
    while True:
        try:
            msg = conn.recv()
        except (EOFError, OSError):
            break
        if msg[0] == 'stop':
            break
        try:
            reply = ('ok', getattr(hand, msg[0])(*msg[1:]))
        except BaseException:  # the caller raises it again
            reply = ('error', traceback.format_exc())
        conn.send(reply)
    conn.close()


# ---------------------------------------------------------------- the calling process

class Team:
    """Helper processes kept for as long as they are wanted (use as `with Team(4) as team:`), so many calls
    to advance() share one start-up."""

    def __init__(self, workers=None):
        self.workers = max(1, workers if workers else (os.cpu_count() or 1))
        self._conns, self._procs = [], []
        self.days = {'side_by_side': 0, 'brought_home': 0, 'one_at_a_time': 0}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        for c in self._conns:
            try:
                c.send(('stop',))
                c.close()
            except (OSError, ValueError):
                pass
        for p in self._procs:
            p.join(timeout=10)
            if p.is_alive():
                p.terminate()
        self._conns, self._procs = [], []

    def _start(self, n):
        ctx = multiprocessing.get_context('spawn')
        while len(self._procs) < n:
            mine, theirs = ctx.Pipe()
            p = ctx.Process(target=_serve, args=(theirs,), daemon=True)
            p.start()
            theirs.close()
            self._conns.append(mine)
            self._procs.append(p)

    def _recv(self, k):
        try:
            status, value = self._conns[k].recv()
        except (EOFError, OSError):
            self.close()
            raise RuntimeError(f'side-by-side helper {k + 1} stopped unexpectedly') from None
        if status == 'error':
            self.close()
            raise RuntimeError(f'side-by-side helper {k + 1} failed:\n{value}')
        return value

    def _ask(self, ks, *msg):
        for k in ks:
            self._conns[k].send(msg)
        return [self._recv(k) for k in ks]

    # ---- planning who lives where

    def _plan(self, rw):
        """{'n', 'ordinary': {sid: helper}, 'visit': {sid: helper}} or None when these days must be run one
        settlement at a time."""
        places = rw['places']
        n = min(self.workers, len(places))
        if n < 2 or 'trade' not in rw or set(rw['trade']) - _TRADE_KEYS:
            return None
        if len({rs['profile'] for rs in places.values()}) != 1:
            return None  # migration and growth read their rules from the first settlement's profile
        weight = {sid: 1 + sum(1 for p in rs['world']['people'].values() if p['alive']) for sid, rs in places.items()}
        circuits = rw['trade']['circuits']
        if any(h not in places or h not in rw['trade']['carriers'] for h in circuits):
            return None
        unit_of = {}
        for hub, members in sorted(circuits.items()):  # circuits that share a settlement go together
            units = {unit_of[m] for m in [hub] + members if m in unit_of} or {hub}
            unit = min(units)
            for m, u in list(unit_of.items()):
                if u in units:
                    unit_of[m] = unit
            for m in [hub] + members:
                unit_of[m] = unit
        ordinary = self._share({sid: [sid] for sid in places}, weight, n)
        visit = self._share({u: [s for s in sorted(places) if unit_of.get(s, s) == u]
                             for u in {unit_of.get(s, s) for s in places}}, weight, n)
        first = next(iter(places.values()))['world']['seconds'] // DAY
        for layout in (ordinary, visit):
            for k in range(n):
                here = [s for s, at in layout.items() if at == k]
                if any(s in circuits for s in here) and not any(
                        places[s]['world']['seconds'] // DAY == first for s in here):
                    return None  # a carrier's calendar is read from the first settlement's clock
        return {'n': n, 'ordinary': ordinary, 'visit': visit, 'first_day': first}

    @staticmethod
    def _share(units, weight, n):
        """Largest first, each to the helper with the least to do."""
        load = [0] * n
        out = {}
        for u in sorted(units, key=lambda u: (-sum(weight[s] for s in units[u]), u)):
            k = load.index(min(load))
            load[k] += sum(weight[s] for s in units[u])
            for s in units[u]:
                out[s] = k
        return out

    # ---- sending settlements out and bringing them home

    def _push(self, rw, memos, plan, each_place, light=False):
        """Send every settlement out. light: the helpers' copies of the region are still right (they were sent
        the region this call, and only migration has run here since), so only each settlement's own cells go."""
        self._start(plan['n'])
        ks = range(plan['n'])
        cells = rw['region']['cells']
        common = pickle.dumps({'profile': rw['trade']['profile'], 'circuits': rw['trade']['circuits'],
                               'migration': rw.get('migration'), 'focus': rw.get('focus'),
                               'each_place': each_place}, protocol=pickle.HIGHEST_PROTOCOL)
        if light:
            for k in ks:
                self._conns[k].send(('rebase', common))
        else:
            region_bytes = pickle.dumps(rw['region'], protocol=pickle.HIGHEST_PROTOCOL)
            for k in ks:
                self._conns[k].send(('base', region_bytes, common))
        self._where = dict(plan['ordinary'])
        for sid in rw['places']:
            memos.setdefault(sid, {})
        for k in ks:
            self._conns[k].send(('give', [
                _pack(sid, rs, memos[sid], rw['trade']['carriers'].get(sid), None,
                      {i: cells[i] for i in rs['reach']} if light else None)
                for sid, rs in rw['places'].items() if self._where[sid] == k]))
        for k in ks:
            self._recv(k)
            self._recv(k)

    def _arrange(self, plan, layout):
        """Move settlements between helpers so each is where `layout` puts it (their bytes pass straight through)."""
        moves = {}
        for sid, k in layout.items():
            if self._where[sid] != k:
                moves.setdefault(self._where[sid], []).append(sid)
        if not moves:
            return
        for k, sids in moves.items():
            self._conns[k].send(('take', sids))
        arriving = {}
        for k, sids in moves.items():
            for sid, raw in zip(sids, self._recv(k)):
                arriving.setdefault(layout[sid], []).append(raw)
                self._where[sid] = layout[sid]
        for k, raws in arriving.items():
            self._conns[k].send(('give', raws))
        for k in arriving:
            self._recv(k)

    def _pull_cells(self, rw, plan):
        for cells in self._ask(range(plan['n']), 'cells'):
            for i, cell in cells.items():
                rw['region']['cells'][i] = cell

    def _pull(self, rw, memos, plan):
        ks = range(plan['n'])
        for k in ks:
            self._conns[k].send(('take', None))
            self._conns[k].send(('take_records',))
        bundles, records = {}, []
        for k in ks:
            for raw in self._recv(k):
                b = pickle.loads(raw)
                bundles[b['sid']] = b
            records.append(self._recv(k))
        r = rw['region']
        for sid in sorted(bundles):
            b = bundles[sid]
            new, old = b['rs'], rw['places'][sid]
            world = old['world']  # the caller's own objects stay the ones in use
            world.clear()
            world.update(new['world'])
            new['world'], new['region'] = world, r
            old.clear()
            old.update(new)
            for i, cell in b['cells'].items():
                r['cells'][i] = cell
            if b['carrier'] is not None:
                c = rw['trade']['carriers'][sid]
                c.clear()
                c.update(b['carrier'])
            if b['short_run'] is not None:
                if b['short_run'] == _MISSING:
                    rw['migration']['short_run'].pop(sid, None)
                else:
                    rw['migration']['short_run'][sid] = b['short_run']
            memo = memos.setdefault(sid, {})
            memo.clear()
            memo.update(b['memo'])
        self._merge_records(rw, records)

    @staticmethod
    def _merge_records(rw, records):
        """The carriers' records made in the helpers, put in the order one process would have written them: by
        day, then hub by hub in id order. A record that names no hub (a beast of the team dying) belongs to the
        hub whose turn it was, which the next record that does name one tells."""
        keyed = []
        for k, recs in enumerate(records):
            hub = None
            keys = [None] * len(recs)
            for i in range(len(recs) - 1, -1, -1):
                if i + 1 < len(recs) and recs[i + 1]['day'] != recs[i]['day']:
                    hub = None
                hub = recs[i].get('hub', hub)
                keys[i] = hub
            last = ''
            for i, rec in enumerate(recs):
                if keys[i] is None:
                    keys[i] = last
                last = keys[i]
                keyed.append((rec['day'], keys[i], k, i, rec))
        log = rw['trade']['records']
        for *_, rec in sorted(keyed, key=lambda x: x[:4]):
            log.append(rec)
        if len(log) > 1000:
            del log[:len(log) - 1000]

    # ---- the days

    def advance(self, rw, days, each_place=None, memos=None):
        """Run the region and its settlements by whole days, as region_trade.advance does, with the settlements'
        days lived side by side. each_place(sid, rs, memo), if given, is called for every settlement at each
        day's end (after migration and growth), as an after_day function would be; it must be a function a
        helper process can import (defined at a module's top level), must look only at the settlement it is
        given, and keeps what it gathers in memo, a dictionary of its own for each settlement: memos[sid]."""
        assert type(days) is int and days >= 0
        memos = {} if memos is None else memos
        cal = region.data()['calendar']
        out = None  # the plan while the helpers hold the settlements
        based = None  # how many helpers hold a copy of the region that is still right
        for d in range(days):
            if out is None:
                out = self._plan(rw)
                if out is None:
                    one_at_a_time(rw, 1, each_place, memos)
                    self.days['one_at_a_time'] += 1
                    based = None
                    continue
                self._push(rw, memos, out, each_place, light=based == out['n'])
                based = out['n']
                today = out['first_day']
            ks = range(out['n'])
            if (rw['region']['day'] + 1) % cal['year_days'] == 0:
                self._pull_cells(rw, out)  # the region sums every cell's timber and fish as the year ends
            region.advance(rw['region'], 1)
            visit = any(self._ask(ks, 'visits', today))
            self._arrange(out, out['visit'] if visit else out['ordinary'])
            quiet = all(self._ask(ks, 'day', today))
            today += 1
            self.days['side_by_side'] += 1
            doy = rw['region']['day'] % cal['year_days']
            if quiet and d < days - 1 and doy not in cal['month_start_day']:
                self._ask(ks, 'commit')
                continue
            self._pull(rw, memos, out)
            if doy in cal['month_start_day']:
                based = None  # growth may found a settlement or change levels: the region goes out afresh
            out = None
            self.days['brought_home'] += 1
            region_migration.advance(rw)
            region_growth.end_of_day(rw)
            _each(rw, each_place, memos)


def advance(rw, days, each_place=None, memos=None, workers=None, team=None):
    """As Team.advance, with a team made for this one call when none is given."""
    if team is not None:
        return team.advance(rw, days, each_place, memos)
    with Team(workers) as t:
        return t.advance(rw, days, each_place, memos)
