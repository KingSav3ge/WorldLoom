"""Shared, bounded settlement contracts executed inside CoreWorld.apply.

Owner records stay in the one Core state. Model values are selected in setup;
causal sequence is never used as elapsed time. No autonomous PC decisions.
"""
from irgs_reference import InvalidEvent

OPERATION = 'execute_settlement_action'
SAFE_FAILURE = 'This settlement action could not complete. No effects or elapsed work were saved. Inspect your local records and review its requirements.'
ACTIONS = [
    ('request_grant', 'Ask Elin about founding permission', 'At the commons; receive an offer, without accepting it.'),
    ('accept_grant', 'Accept the limited grant', 'At the commons; camp and temporary dwelling only, preserving the seasonal path.'),
    ('walk_clearing', 'Walk to the clearing', 'Five minutes under the selected fictional travel model.'),
    ('walk_commons', 'Walk to the commons', 'Five minutes; active workers remain at their job.'),
    ('found', 'Establish your named camp', 'At the clearing with accepted permission. Creates no building or supplies.'),
    ('build', 'Start building shelter yourself', 'At your camp; reserve three timber bundles and one axe for one hour of work.'),
    ('delegate', 'Ask Rowan to build the shelter', 'Requires the reviewed sibling company, Rowan present and willing, with the same finite inputs.'),
    ('pause', 'Pause the shelter project', 'Retains completed work and releases the worker and unconsumed inputs.'),
    ('resume', 'Resume the shelter project', 'At the camp with its worker, permission, tools and remaining inputs available.'),
    ('invite', 'Discuss moving with Oren', 'At the commons; communicate your established camp and receive Oren’s response.'),
    ('arrange_departure', 'Arrange Oren’s departure', 'At the commons after consent; Oren travels with private goods and joins only on arrival.'),
    ('wait_hour', 'Let one hour pass', 'Advance qualified work, travel and provision; return at the first completion or provision boundary.'),
    ('inspect', 'Inspect your surroundings', 'Read local committed facts. No elapsed time.'),
    # Opt-in reviewed needs profile rise-needs-1. Without it these attempts fail safely.
    ('feed_household', 'Feed your household', 'At your stores; each hungry member present eats one free grain portion, never the protected seed.'),
    ('rest', 'Rest', 'You and idle household members here rest: two hours with a completed shelter, otherwise four.'),
    ('request_relief', 'Ask Elin for relief', 'At the commons after a recorded shortfall; Elin decides, and relief is owed back as footpath upkeep.'),
    ('path_upkeep', 'Work on the footpath', 'At the clearing while relief is owed; up to one hour of upkeep, needing no materials.'),
    ('ford_timber', 'Carry timber across the ford', 'From the clearing to Elin at the commons, 30 minutes; one bundle counts as an hour of upkeep. Hungry or tired, the bundle can be lost.'),
    # Opt-in reviewed profile rise-needs-3.
    ('forage', 'Forage at the clearing', 'One hour of work, possible while hungry: find one portion in the finite wild store.'),
    ('accept_deal', 'Accept Oren\u2019s offer', 'At the commons with Oren: take his grain now and owe the agreed hours of work on his repair.'),
    ('decline_deal', 'Decline Oren\u2019s offer', 'Nothing changes hands; Oren may offer again later.'),
    ('oren_work', 'Work on Oren\u2019s repair', 'At the commons while you owe Oren work; up to one hour, which also advances his repair.'),
    # Opt-in reviewed profile rise-needs-4.
    ('pack_food', 'Pack food', 'At your stores; fill your pack with free grain portions, up to a day\u2019s meals, never the protected seed.')]


def actions_for(s):
    """The action list (id, title, description) in the words this game was started with: the plain
    descriptions of an opted-in wording profile (wording.py), otherwise the list as it always was."""
    import wording
    return wording.actions(s, ACTIONS)


def household_of(s, actor):
    matches = [key for key, h in s['households'].items() if actor in h['members']]
    assert len(matches) == 1, 'one household per physical person'
    return matches[0]


def location(s, actor):
    value = s['actors'][actor]['current'].get('location')
    if isinstance(value, dict): value = value.get('value')
    return value if isinstance(value, str) and value.strip() else None


def said(speaker, text):
    """A part of a receipt that reports a named character's words: what they say, offer, agree to,
    refuse or decide aloud (see notice)."""
    return (speaker, text, 'reported')


def did(speaker, text):
    """A part of a receipt that reports a named character's deed, not their words: goods they hand
    over or take, a right they suspend or restore, their setting out (see notice)."""
    return (speaker, text, 'deed')


def because(code, by=None, **facts):
    """The recorded reason for a result (data set fulcrum-reasons-1, runtime/reasons.py): a code from
    data/reasons.json, the character whose decision it was (None when the campaign's rules settled it),
    and the facts the rule or the character went by, as they stood at that moment. Only things the
    receipt's own reader could know are recorded here. A reason decides nothing: it is written after
    the outcome, from the same values the outcome was decided on."""
    assert all(type(v) in (int, str, bool) for v in facts.values()), 'reasons keep plain values'
    return {'code': code, 'by': by, 'facts': facts}


def notice(s, actor, at, key, text, *, about_site=False, why=None):
    """Record a receipt. `text` is a sentence, or a list of parts: plain sentences (narration),
    said(speaker, sentence) parts (their words) and did(speaker, sentence) parts (their deeds). The
    stored text is the parts joined by a space, exactly as before speakers were labelled; when a part
    names a character the receipt also keeps `lines`, each with that character and its kind: reported
    (words), deed, or narration (display and voice only: a label decides nothing).

    The receipt also keeps `site`, the place the character was in when it was recorded, and
    `about_site` when the receipt is what they saw of that place (arriving, or looking round). Both
    are for the Places list (place_view.py) and decide nothing; older receipts have neither.

    `why` is the recorded reason for the result (see because); older receipts have none."""
    records = s['settlement_receipts'].setdefault(actor, {})
    assert key not in records, 'receipt identity already used'
    parts = [(None, text, 'narration')] if isinstance(text, str) else [(None, p, 'narration') if isinstance(p, str) else p for p in text]
    record = {'text': ' '.join(t for _, t, _ in parts), 'recorded_at': at, 'elapsed_seconds': s['elapsed_time']['seconds']}
    if any(speaker for speaker, _, _ in parts):
        lines = []
        for speaker, sentence, kind in parts:
            if lines and lines[-1]['speaker'] == speaker and lines[-1]['kind'] == kind:
                lines[-1]['text'] += ' ' + sentence
            else:
                lines.append({'text': sentence, 'speaker': speaker,
                              'speaker_name': s['actors'][speaker]['name'] if speaker else None,
                              'kind': kind})
        record['lines'] = lines
    site = location(s, actor) if actor in s['actors'] else None
    if site is not None:
        record['site'] = site
        if about_site: record['about_site'] = True
    if why is not None:
        record['why'] = why
    records[key] = record


def _reserved_material(s, household, material, *, excluding=None):
    """Unconsumed inputs reserved by active projects in this household.

    Internal Core accounting only; this does not reserve a building place,
    establish an allowance, transfer stock, or expose another actor's records.
    """
    return sum(p['timber'] if material == 'timber' else p.get('axe', 1) if material == 'axe' else 0
               for key, p in s['projects'].items()
               if key != excluding and p['household'] == household and p['status'] == 'active')


def _free(s, household, material, *, excluding=None):
    reserved = _reserved_material(s, household, material, excluding=excluding)
    seed = s['households'][household]['seed_reserve'] if material == 'grain' else 0
    return s['stocks'][household].get(material, 0) - reserved - seed


def _consume(s, household, material, quantity, key, purpose):
    assert key not in s['material_flows'] and type(quantity) is int and quantity > 0
    assert s['stocks'][household][material] >= quantity
    s['stocks'][household][material] -= quantity
    s['material_flows'][key] = {'material': material, 'quantity': quantity, 'kind': 'consumption',
        'account': household, 'purpose': purpose, 'elapsed_seconds': s['elapsed_time']['seconds'],
        'source_ref': s['settlement_model']['source_ref']}


def _permission(s, household, right):
    grant = s['grants'].get('founding')
    assert grant and grant['household'] == household and grant['status'] == 'accepted' and grant['active'], 'an accepted founding grant is required'
    issuer = s['organizations'][grant['issuer']]
    assert issuer['active'] and issuer['parcel'] == grant['site'] == 'clearing'
    assert right in grant['rights'] and right in issuer['rights'], 'current scoped permission required'
    assert right not in grant.get('suspended_rights', []), 'the steward has suspended this right'


def _worker_free(s, worker, excluding=None):
    from process_runtime import reserved_actors
    assert worker not in reserved_actors(s), 'unfinished process reserves this actor'
    assert not any(p['worker'] == worker and p['status'] == 'active' for key, p in s['projects'].items() if key != excluding), 'someone needed for this is busy with work'
    assert not any(worker in m['members'] and m['status'] == 'transit' for m in s['migrations'].values()), 'someone needed for this is on the road'
    # Shared capacity bookings use a different coordinate. Do not guess a mapping.
    assert not any(worker in a['actors'] for a in s.get('activities', {}).values()), 'unmapped capacity booking holds this worker'


def _needs_on(s):
    return isinstance(s.get('needs_rules'), dict)


def _tired(s, actor):
    return (_needs_on(s) and actor in s['needs']
            and s['needs'][actor]['worked_since_rest'] >= s['needs_rules']['fatigue_work_seconds'])


def _can_work(s, worker):
    if not _needs_on(s) or worker not in s['needs']: return
    assert not s['needs'][worker]['hungry'], 'a hungry person cannot start work until fed'
    assert s['needs'][worker].get('soaked_until', 0) <= s['elapsed_time']['seconds'], 'a soaked person cannot start work yet'
    assert not _tired(s, worker), 'a tired person cannot start work until rested'


def _restore_after_discharge(s, household, at, key):
    """The steward lifts a suspension once no upkeep is owed."""
    grant = s['grants'].get('founding')
    if not grant or grant['household'] != household or not grant.get('suspended_rights'):
        return
    if _open_obligation(s, household):
        return
    grant['suspended_rights'] = []
    notice(s, 'founder', at, key, [did('elin', 'Steward Elin confirms the footpath upkeep is done and restores your temporary-dwelling right.')],
           why=because('steward.restored', 'elin'))


def _steward_inspection(s, at):
    """Rule rise-needs-2: Elin acts on her own relief records and grant only."""
    rules = s['needs_rules']
    now = s['elapsed_time']['seconds']
    steward = s['organizations'].get('steward', {})
    grant = s['grants'].get('founding')
    if steward.get('active') and grant and grant.get('status') == 'accepted':
        owed = _open_obligation(s, grant['household'])
        if (owed and now - owed['created_at'] > rules['inspection_grace_seconds']
                and 'temporary_dwelling' not in grant.get('suspended_rights', [])):
            grant['suspended_rights'] = ['temporary_dwelling']
            notice(s, 'founder', at, f'steward-inspection:{now}',
                   [did('elin', 'Steward Elin finds your footpath upkeep overdue and suspends your temporary-dwelling right.'),
                    said('elin', 'Your camp right stays. She will restore it when the owed upkeep is done.')],
                   why=because('steward.suspended', 'elin', grace_hours=rules['inspection_grace_seconds'] // 3600,
                               owed_for_hours=(now - owed['created_at']) // 3600,
                               left_minutes=max(0, owed['owed_seconds'] - owed['discharged_seconds']) // 60))
    s['steward_inspection']['next_at'] += rules['inspection_interval_seconds']


def _oren_on(s):
    return _needs_on(s) and 'oren_routine' in s


def _pack_on(s):
    return _needs_on(s) and 'pack_grain_limit' in s['needs_rules']


def pack_of(s, actor):
    """The account of what `actor` carries (rule rise-needs-4), or None when they carry no pack."""
    account = 'pack:' + actor
    return account if _pack_on(s) and account in s['stocks'] else None


def _move_own(s, key, source, to, quantity):
    """Move grain between a household's stores and its founder's pack. Nothing is made or used up."""
    assert type(quantity) is int and 0 < quantity <= s['stocks'][source].get('grain', 0) and key not in s['relief_transfers']
    s['stocks'][source]['grain'] -= quantity
    s['stocks'][to]['grain'] = s['stocks'][to].get('grain', 0) + quantity
    s['relief_transfers'][key] = {'material': 'grain', 'quantity': quantity, 'from': source, 'to': to,
        'elapsed_seconds': s['elapsed_time']['seconds'], 'source_ref': s['needs_rules']['source_ref']}


def _receiving(s, actor, household, site):
    """Where grain handed to `actor` goes: the household stores when they are where the actor stands
    (and always without the pack rule, as before it), otherwise the actor's pack."""
    pack = pack_of(s, actor)
    return household if pack is None or s['stock_accounts'][household]['site'] == site else pack


def _current_deal(s):
    """Oren keeps at most one live deal with the founder household."""
    live = [(k, d) for k, d in s.get('oren_deals', {}).items() if d['status'] in ('offered', 'open', 'lapsed')]
    assert len(live) <= 1
    return live[0] if live else (None, None)


def _day_need(s, household):
    model = s['settlement_model']
    per_day = s['needs_rules']['oren_day_seconds'] // model['provision_interval_seconds']
    return per_day * model['grain_per_person'] * len(s['households'][household]['members'])


def _complete_shelter_like(s, key, project, end):
    model = s['settlement_model']
    h = project['household']
    _consume(s, h, 'timber', project['timber'], 'project:' + key, 'accepted ' + project['kind'])
    project['status'] = 'complete'
    s['assets'][key] = {'kind': 'shelter', 'household': h, 'site': project['site'],
        'places': model['shelter_places'], 'accepted_at': end, 'project': key}


def _credit_deal(s, deal_key, seconds, end, at):
    """Work done for Oren counts toward the deal and advances his repair."""
    deal = s['oren_deals'][deal_key]
    deal['worked_seconds'] += seconds
    repair = s['projects']['oren-repair']
    if repair['status'] != 'complete':
        repair['worked'] = min(repair['duration'], repair['worked'] + seconds)
        if repair['worked'] == repair['duration']:
            _complete_shelter_like(s, 'oren-repair', repair, end)
    if deal['worked_seconds'] >= deal['labour_seconds']:
        late = deal['status'] == 'lapsed'
        deal['status'] = 'settled_late' if late else 'settled'
        deal['settled_at'] = end
        notice(s, 'founder', at, f'oren-deal-settled:{deal_key}:{end}',
               [said('oren', 'Oren thanks you: the work you owed him is done.' + (' He no longer holds the lapse against you.' if late else ''))],
               why=because('deal.settled_late' if late else 'deal.settled', 'oren', hours=deal['labour_seconds'] // 3600))


def _oren_day_start(s, at):
    """Rule rise-needs-3: Oren rests overnight, takes up his repair and may offer a deal."""
    rules = s['needs_rules']
    now = s['elapsed_time']['seconds']
    s['needs']['oren']['worked_since_rest'] = 0
    repair = s['projects']['oren-repair']
    if repair['status'] == 'held' and location(s, 'oren') == repair['site'] and not s['needs']['oren']['hungry']:
        try:
            _worker_free(s, 'oren', 'oren-repair')
            if s['stocks']['oren-home'].get('timber', 0) >= repair['timber'] and s['stocks']['oren-home'].get('axe', 0) >= 1:
                repair['status'] = 'active'
        except AssertionError:
            pass
    founder_home = household_of(s, 'founder')
    assessments = [a for a in s['provision']['assessments'].values() if a['household'] == founder_home]
    latest = max(assessments, key=lambda a: a['at']) if assessments else None
    _, deal = _current_deal(s)
    spare = _free(s, 'oren-home', 'grain') - rules['deal_grain']
    if (latest and latest['deficit'] > 0 and deal is None and 'oren' in s['needs']
            and not s['needs']['oren']['hungry'] and spare > _day_need(s, 'oren-home')):
        s['oren_deals'][f'deal:{now}'] = {'status': 'offered', 'grain': rules['deal_grain'],
            'labour_seconds': rules['deal_labour_seconds'], 'worked_seconds': 0, 'offered_at': now,
            'told': False, 'creditor': 'oren-home', 'debtor': founder_home, 'source_ref': rules['source_ref']}
    s['oren_routine']['next_start'] += rules['oren_day_seconds']


def _oren_day_end(s):
    repair = s['projects']['oren-repair']
    if repair['status'] == 'active':
        repair['status'] = 'held'
    s['oren_routine']['next_end'] += s['needs_rules']['oren_day_seconds']


def _open_obligation(s, household):
    found = [o for o in s.get('relief_obligations', {}).values()
             if o['debtor'] == household and o['status'] == 'open']
    assert len(found) <= 1
    return found[0] if found else None


def _start(s, household, worker, *, resume=False):
    model = s['settlement_model']
    _can_work(s, worker)
    _permission(s, household, 'temporary_dwelling')
    assert location(s, worker) == 'clearing', 'the worker must be at the clearing'
    assert household in s['settlements']['camp']['households']
    assert worker in s['households'][household]['members']
    _worker_free(s, worker, 'shelter' if resume else None)
    assert s['stock_accounts'][household]['site'] == 'clearing', 'your household stores must be at the clearing'
    assert _free(s, household, 'timber', excluding='shelter') >= model['shelter_timber'], 'not enough free timber for the shelter'
    assert _free(s, household, 'axe', excluding='shelter') >= 1, 'a free axe is required'
    if resume:
        project = s['projects']['shelter']
        assert project['status'] == 'paused' and project['worker'] == worker
        project['status'] = 'active'
    else:
        assert 'shelter' not in s['projects'], 'new identity cannot duplicate this physical project'
        s['projects']['shelter'] = {'household': household, 'worker': worker, 'site': 'clearing',
            'kind': 'shelter', 'duration': model['shelter_seconds'], 'worked': 0,
            'timber': model['shelter_timber'], 'status': 'active', 'source_ref': model['source_ref'],
            'authority': 'explicit-player-request' if worker == 'founder' else 'reviewed-bounded-consent'}


def inspect_local(s, actor, at, key):
    import wording
    words = wording.of(s)  # opt-in plain wording; None keeps every sentence below as it always was
    site = location(s, actor)
    messages = []
    for project in s['projects'].values():
        if project['site'] == site and words:
            messages.append(wording.work_line(words, s['actors'][project['worker']]['name'], project['kind'],
                                              project['status'], project['worked'], project['duration']))
        elif project['site'] == site:
            messages.append(f"{s['actors'][project['worker']]['name']}'s {project['kind']} project is {project['status']} ({project['worked']}/{project['duration']} seconds worked).")
    if site == 'clearing' and 'camp' in s['settlements']:
        members = sum(len(s['households'][h]['members']) for h in s['settlements']['camp']['households'])
        places = sum(a['places'] for a in s['assets'].values() if a['site'] == site)
        messages.append(wording.camp_line(words, members, places) if words else
                        f'The camp has {members} residents and {places} completed shelter places. Shelter shortage: {max(0, members-places)}.')
    if _needs_on(s) and actor in s['needs']:
        # Only the actor's own household members who are here are described.
        household = household_of(s, actor)
        limit = s['needs_rules']['fatigue_work_seconds']
        for member in s['households'][household]['members']:
            if location(s, member) != site: continue
            need = s['needs'][member]
            state = [w for w, on in (('hungry', need['hungry']), ('tired', need['worked_since_rest'] >= limit)) if on]
            messages.append(f"{s['actors'][member]['name']}: {' and '.join(state) if state else 'fed and rested'} "
                            f"({need['worked_since_rest'] // 60} of {limit // 60} work minutes since rest).")
        pack = pack_of(s, actor)
        if pack and s['stocks'][pack].get('grain', 0):
            messages.append(f"Your pack holds {s['stocks'][pack]['grain']} grain portion(s).")
        obligation = _open_obligation(s, household)
        if obligation:
            left = max(0, obligation['owed_seconds'] - obligation['discharged_seconds'])
            messages.append(f'You owe Steward Elin {left // 60} minutes of footpath upkeep for relief grain.')
        if s['grants'].get('founding', {}).get('suspended_rights'):
            messages.append('Your temporary-dwelling right is suspended until the owed upkeep is done.')
        if _oren_on(s):
            deal_key, deal = _current_deal(s)
            if deal and deal['status'] == 'offered' and site == 'commons' and location(s, 'oren') == 'commons':
                if not deal['told']:
                    deal['told'] = True
                messages.append(said('oren', f"Oren offers you {deal['grain']} grain portions now for {deal['labour_seconds'] // 3600} hours "
                                             'of work on his repair, due within a day of accepting.'))
            elif deal and deal['status'] == 'open':
                left = deal['labour_seconds'] - deal['worked_seconds']
                due = deal['due_at'] - s['elapsed_time']['seconds']
                messages.append(f'You owe Oren {left // 60} minutes of work on his repair, due in {max(0, due) // 60} minutes.')
            elif deal and deal['status'] == 'lapsed':
                left = deal['labour_seconds'] - deal['worked_seconds']
                messages.append(said('oren', f'Oren remembers the work you did not do: you still owe him {left // 60} minutes.'))
        soaked = s['needs'][actor].get('soaked_until', 0) - s['elapsed_time']['seconds']
        if soaked > 0:
            messages.append(f'You are soaked; you can start work again in {soaked // 60} minutes.')
    notice(s, actor, at, key, messages or 'You inspect the local surroundings; no new physical effects occur.',
           about_site=True, why=because('looked'))


def _advance(s, seconds, *, causal_at=None):
    from process_runtime import advance_travel, travel_boundaries
    model = s['settlement_model']
    assert type(seconds) is int and 0 < seconds <= model['max_advance_seconds']
    now = s['elapsed_time']['seconds']
    target = now + seconds
    # An elapsed request returns at the earliest material boundary. Movement
    # runs the same scheduler but completes its already selected short route.
    candidates = [target, s['provision']['next_at']]
    candidates.extend(travel_boundaries(s, now))
    candidates.extend(now + p['duration'] - p['worked'] for p in s['projects'].values() if p['status'] == 'active')
    candidates.extend(m['arrive_at'] for m in s['migrations'].values() if m['status'] == 'transit')
    if _needs_on(s):
        # Fatigue is a material boundary: work stops when the limit is reached.
        limit = s['needs_rules']['fatigue_work_seconds']
        candidates.extend(now + limit - s['needs'][p['worker']]['worked_since_rest']
                          for p in s['projects'].values()
                          if p['status'] == 'active' and p['worker'] in s['needs']
                          and s['needs'][p['worker']]['worked_since_rest'] < limit)
    if 'steward_inspection' in s:
        candidates.append(s['steward_inspection']['next_at'])
    if _oren_on(s):
        candidates += [s['oren_routine']['next_start'], s['oren_routine']['next_end']]
        candidates += [d['due_at'] for d in s['oren_deals'].values() if d['status'] == 'open']
    end = min(candidates)
    assert end > now
    delta = end - now
    s['elapsed_time']['seconds'] = end
    advance_travel(s, delta, s['clock'] if causal_at is None else causal_at)
    labour_done = []
    for key, project in list(s['projects'].items()):
        if project['status'] != 'active': continue
        h = project['household']
        worker = project['worker']
        if project['kind'] in ('upkeep', 'labour'):
            # Footpath upkeep and work owed to Oren need only the worker on site.
            if location(s, worker) != project['site']:
                project['status'] = 'held'; continue
        # Revocation or unavailable inputs holds only this project. Retain work.
        elif (location(s, worker) != project['site']
                or s['stock_accounts'][h]['site'] != project['site']
                or s['stocks'][h].get('timber', 0) < project['timber']
                or s['stocks'][h].get('axe', 0) < 1):
            project['status'] = 'held'; continue
        if _needs_on(s) and worker in s['needs'] and (s['needs'][worker]['hungry'] or _tired(s, worker)):
            project['status'] = 'held'; continue
        if project['kind'] == 'shelter':
            try: _permission(s, h, 'temporary_dwelling')
            except (AssertionError, KeyError):
                project['status'] = 'held'; continue
        project['worked'] += delta
        if _needs_on(s) and worker in s['needs']:
            s['needs'][worker]['worked_since_rest'] += delta
        if project['kind'] == 'upkeep':
            if project['worked'] == project['duration']:
                project['status'] = 'complete'
                obligation = s['relief_obligations'][project['obligation']]
                obligation['discharged_seconds'] += project['duration']
                if obligation['discharged_seconds'] >= obligation['owed_seconds']:
                    obligation['status'] = 'discharged'
                    obligation['discharged_at'] = end
                    _restore_after_discharge(s, h, s['clock'] if causal_at is None else causal_at, f'steward-restore:{end}')
            elif _tired(s, worker):
                project['status'] = 'held'
            continue
        if project['kind'] == 'labour':
            if project['worked'] == project['duration']:
                project['status'] = 'complete'
                labour_done.append((project['deal'], project['duration']))
            elif _tired(s, worker):
                project['status'] = 'held'
            continue
        if project['worked'] != project['duration'] and _tired(s, worker):
            project['status'] = 'held'
        if project['worked'] == project['duration']:
            _complete_shelter_like(s, key, project, end)
    # Arrival is physical movement of existing people and goods, not new stock.
    for migration in s['migrations'].values():
        if migration['status'] == 'transit' and migration['arrive_at'] == end:
            h = migration['household']
            for actor in migration['members']: s['actors'][actor]['current']['location'] = migration['to']
            s['stock_accounts'][h]['site'] = migration['to']
            migration['status'] = 'arrived'
            s['households'][h]['settlement'] = 'camp'
            s['settlements']['camp']['households'].append(h)
    if end == s['provision']['next_at']:
        for h, household in s['households'].items():
            demand = len(household['members']) * model['grain_per_person']
            local = sum(location(s, a) == s['stock_accounts'][h]['site'] for a in household['members'])
            delivered = min(max(0, _free(s, h, 'grain')), local * model['grain_per_person'])
            if delivered: _consume(s, h, 'grain', delivered, f'provision:{end}:{h}', 'household provision')
            if _needs_on(s):
                # Delivered portions go to local members in membership order.
                present = [a for a in household['members'] if location(s, a) == s['stock_accounts'][h]['site']]
                fed = set(present[:delivered // model['grain_per_person']])
                for member in household['members']:
                    # Rule rise-needs-4: whoever the stores did not feed eats from their own pack.
                    pack = pack_of(s, member)
                    if member not in fed and pack and s['stocks'][pack].get('grain', 0) >= model['grain_per_person']:
                        _consume(s, pack, 'grain', model['grain_per_person'], f'provision:{end}:{h}:pack:{member}', 'meal from the pack')
                        fed.add(member)
                        delivered += model['grain_per_person']
                for member in household['members']:
                    s['needs'][member]['hungry'] = member not in fed
                    if member not in fed:
                        for project in s['projects'].values():
                            if project['worker'] == member and project['status'] == 'active':
                                project['status'] = 'held'
            s['provision']['assessments'][f'{end}:{h}'] = {'household': h, 'at': end, 'demand': demand,
                'delivered': delivered, 'deficit': demand-delivered}
        s['provision']['next_at'] += model['provision_interval_seconds']
    if 'steward_inspection' in s and end == s['steward_inspection']['next_at']:
        _steward_inspection(s, s['clock'] if causal_at is None else causal_at)
    if _oren_on(s):
        at = s['clock'] if causal_at is None else causal_at
        for deal_key, seconds in labour_done:
            _credit_deal(s, deal_key, seconds, end, at)
        for deal_key, deal in s['oren_deals'].items():
            if deal['status'] == 'open' and deal['due_at'] == end:
                deal['status'] = 'lapsed'
                deal['lapsed_at'] = end
                notice(s, 'founder', at, f'oren-deal-lapsed:{deal_key}',
                       ['The day has passed without the work you promised Oren.',
                        said('oren', 'He will remember it: no more deals, '
                                     'and no move to your camp, until you have done the work.')],
                       why=because('deal.lapsed', 'oren', due_hours=s['needs_rules']['deal_due_seconds'] // 3600,
                                   left_minutes=(deal['labour_seconds'] - deal['worked_seconds']) // 60))
        if end == s['oren_routine']['next_end']:
            _oren_day_end(s)
        if end == s['oren_routine']['next_start']:
            _oren_day_start(s, at)
    return delta


def operate_settlement_action(core, s, at, p):
    actor, action = p['actor'], p['action']
    assert s['binding']['campaign_profile'] == 'rise' and s['rise']['review_digest']
    assert s['settlement_model']['id'] == s['rise']['version'] and s['settlement_model']['source_ref']
    assert actor in core.player_ids(s) and actor == 'founder', 'explicit current founder control required'
    assert action in {key for key, _, _ in ACTIONS} and p['instruction_ref']
    assert isinstance(p['request_id'], str) and p['request_id']
    household = household_of(s, actor)
    site = location(s, actor)
    key = p['request_id']
    if action == 'request_grant':
        assert site == 'commons' and location(s, 'elin') == site, 'you must be at the commons with Elin'
        issuer = s['organizations']['steward']
        assert issuer['active'] and issuer['parcel'] == 'clearing'
        assert 'founding' not in s['grants'], 'a founding grant has already been offered or given'
        reason = because('grant.offered', 'elin')
        s['grants']['founding'] = {'issuer': 'steward', 'household': household, 'site': 'clearing',
            'rights': ['camp', 'temporary_dwelling'], 'status': 'offered', 'active': True,
            'source_ref': p['source_ref'], 'offered_to': actor}
        message = [said('elin', 'Elin offers camp and temporary-dwelling rights at the clearing. Preserve the seasonal footpath. No supplies, forest rights or government authority are included.'), 'You have not accepted.']
    elif action == 'accept_grant':
        assert site == 'commons' and location(s, 'elin') == site, 'you must be at the commons with Elin'
        assert 'founding' in s['grants'], 'Elin has made you no offer'
        g = s['grants']['founding']
        assert g['status'] == 'offered' and g['offered_to'] == actor and g['active'], 'there is no open offer to accept'
        reason = because('grant.accepted')
        assert s['organizations'][g['issuer']]['active']
        g['status'] = 'accepted'; g['accepted_ref'] = p['instruction_ref']
        message = 'You accept the limited grant and its obligation to preserve the seasonal footpath. No goods change hands.'
    elif action in ('walk_clearing', 'walk_commons'):
        _worker_free(s, actor)
        destination = 'clearing' if action == 'walk_clearing' else 'commons'
        assert site != destination, 'you are already there'
        companions = s['households'][household]['members'] if 'camp' not in s['settlements'] else [actor]
        reason = because('walked.with_household' if 'camp' not in s['settlements'] else 'walked.alone',
                         minutes=s['settlement_model']['travel_seconds'] // 60, to=destination)
        for member in companions:
            _worker_free(s, member)
            s['actors'][member]['current']['location'] = 'route:' + site + '-' + destination
        if 'camp' not in s['settlements']:
            s['stock_accounts'][household]['site'] = 'route:' + site + '-' + destination
        # A route is already selected. Process intermediate boundaries before arrival.
        remaining = s['settlement_model']['travel_seconds']
        while remaining: remaining -= _advance(s, remaining, causal_at=at)
        s['actors'][actor]['current']['location'] = destination
        if 'camp' not in s['settlements']:
            for member in s['households'][household]['members']:
                _worker_free(s, member); s['actors'][member]['current']['location'] = destination
            s['stock_accounts'][household]['site'] = destination
        message = 'You arrive at the ' + destination + '.'
        pack = pack_of(s, actor)
        if pack and s['stock_accounts'][household]['site'] == destination and s['stocks'][pack].get('grain', 0):
            carried = s['stocks'][pack]['grain']
            _move_own(s, key + ':unpack', pack, household, carried)
            reason['facts']['unpacked'] = carried
            message += f' You put the {carried} grain portion(s) you carried into your stores.'
    elif action == 'found':
        assert site == 'clearing', 'you must be at the clearing'
        assert 'camp' not in s['settlements'], 'your camp is already established'
        _permission(s, household, 'camp')
        reason = because('camp.founded')
        s['settlements']['camp'] = {'name': s['rise']['choices']['settlement_name'], 'site': site,
            'households': [household], 'founded_at': s['elapsed_time']['seconds']}
        s['households'][household]['settlement'] = 'camp'
        message = 'You establish ' + s['settlements']['camp']['name'] + '. The path remains in use; the camp has no completed shelter yet.'
    elif action in ('build', 'delegate', 'resume'):
        assert site == 'clearing', 'you must be at the clearing'
        assert action != 'resume' or 'shelter' in s['projects'], 'there is no shelter work to resume'
        assert action != 'delegate' or s['rise']['choices']['company'] == 'sibling', 'Rowan is not with you in this game'
        worker = 'rowan' if action == 'delegate' else (s['projects']['shelter']['worker'] if action == 'resume' else actor)
        if worker != actor:
            assert worker == 'rowan' and s['rise']['choices']['company'] == 'sibling', 'bounded reviewed consent required'
        _start(s, household, worker, resume=action == 'resume')
        reason = because('shelter.resumed' if action == 'resume' else 'shelter.delegated' if worker != actor else 'shelter.started',
                         worker if worker != actor else None, worker_name=s['actors'][worker]['name'],
                         timber=s['settlement_model']['shelter_timber'], hours=s['settlement_model']['shelter_seconds'] // 3600)
        begins = s['actors'][worker]['name'] + ' begins the shelter work.'
        message = [begins if worker == actor else did(worker, begins), 'Inputs are reserved; the shelter is not complete.']
    elif action == 'pause':
        assert 'shelter' in s['projects'], 'there is no shelter work to pause'
        project = s['projects']['shelter']
        assert site == project['site'], 'local instruction required'
        assert project['household'] == household and project['status'] in ('active', 'held'), 'the shelter work is not under way'
        project['status'] = 'paused'
        reason = because('shelter.paused', done_minutes=project['worked'] // 60)
        message = 'The shelter work is paused. Its progress is retained and its inputs are released.'
    elif action == 'invite':
        # This selected decision belongs to the actual NPC, never to a player.
        # Recheck current existence/control instead of assuming the setup persists.
        from player_actions import _present
        assert 'oren' not in core.player_ids(s) and _present(s, 'oren')
        assert site == 'commons' and location(s, 'oren') == site, 'you must be at the commons with Oren'
        assert 'camp' in s['settlements'], 'you have no camp to invite anyone to'
        assert 'oren-move' not in s['migrations'], 'Oren has already agreed to move'
        _permission(s, household, 'camp')
        notice(s, 'oren', at, key + ':invitation', 'The founder describes an established camp at the clearing and invites your household to move there, retaining your goods and control of your labor.',
               why=because('invite.heard'))
        # An authored local choice: Oren requires a completed repair and means
        # to move, and retains control of household labor and property.
        lapsed = _oren_on(s) and (_current_deal(s)[1] or {}).get('status') == 'lapsed'
        ready = (not lapsed and s['projects']['oren-repair']['status'] == 'complete'
                 and s['stocks']['oren-home']['grain'] > s['households']['oren-home']['seed_reserve'])
        if ready:
            s['migrations']['oren-move'] = {'household': 'oren-home', 'members': ['oren'], 'from': site,
                'to': 'clearing', 'status': 'agreed', 'source_ref': p['source_ref'],
                'consent': 'authored-local-choice:finished-repair-and-provisioned'}
            message = ['You describe the camp.', said('oren', 'Oren agrees to move after finishing the repair, bringing private goods.'),
                       'Oren has not departed and offers no labor delegation.']
            reason = because('invite.agreed', 'oren')
        else:
            # The received refusal does not disclose private stock or project state.
            # No migration or continuing obligation is created; a later invitation
            # is a new explicit request and is evaluated against the then-current state.
            message = (['You describe the camp.', said('oren', 'Oren declines: not while you still owe him the work you promised.')] if lapsed else
                       ['You describe the camp.', said('oren', 'Oren declines to move at this time.'), 'No departure or labor agreement is made.'])
            reason = because('invite.declined_owed' if lapsed else 'invite.declined', 'oren')
    elif action == 'arrange_departure':
        # The founder cannot direct a now-player-controlled or absent person,
        # even when an earlier NPC agreement remains in history.
        from player_actions import _present
        assert 'oren' not in core.player_ids(s) and _present(s, 'oren')
        assert site == 'commons', 'you must be at the commons'
        _permission(s, household, 'camp')
        assert 'oren-move' in s['migrations'], 'Oren has not agreed to move'
        migration = s['migrations']['oren-move']
        assert migration['status'] == 'agreed', 'Oren has already set out'
        assert location(s, 'oren') == site, 'Oren is not here'
        reason = because('departure.arranged', 'oren', minutes=s['settlement_model']['migration_seconds'] // 60)
        _worker_free(s, 'oren')
        migration['status'] = 'transit'
        migration['depart_at'] = s['elapsed_time']['seconds']
        migration['arrive_at'] = migration['depart_at'] + s['settlement_model']['migration_seconds']
        s['actors']['oren']['current']['location'] = 'route:commons-clearing'
        s['stock_accounts']['oren-home']['site'] = 'route:commons-clearing'
        message = [did('oren', 'Oren departs with private supplies.'), 'Membership and local service demand change only on arrival.']
    elif action == 'feed_household':
        assert _needs_on(s), 'the reviewed needs profile is required'
        model = s['settlement_model']
        pack = pack_of(s, actor)
        hungry = [a for a in s['households'][household]['members']
                  if location(s, a) == site and s['needs'][a]['hungry']]
        if pack and s['stock_accounts'][household]['site'] != site:
            # Rule rise-needs-4: away from the stores, those here eat from the founder's pack.
            count = min(len(hungry), s['stocks'][pack].get('grain', 0) // model['grain_per_person'])
            assert count >= 1, 'a hungry member and grain in your pack are required'
            for member in hungry[:count]:
                _consume(s, pack, 'grain', model['grain_per_person'], f'feed:{key}:{member}', 'eating from the pack after a shortfall')
                s['needs'][member]['hungry'] = False
            names = ', '.join(s['actors'][a]['name'] for a in hungry[:count])
            unfed = len(hungry) - count
            reason = because('fed.pack', eaters=count, each=model['grain_per_person'], unfed=unfed, pack_left=s['stocks'][pack]['grain'])
            message = (f'{names} eat from your pack. {s["stocks"][pack]["grain"]} portion(s) are left in it.'
                       + (f' {unfed} remain hungry; the pack is empty.' if unfed else ''))
        else:
            assert s['stock_accounts'][household]['site'] == site, 'your household stores must be here'
            count = min(len(hungry), max(0, _free(s, household, 'grain')) // model['grain_per_person'])
            assert count >= 1, 'a hungry member and free grain are required'
            for member in hungry[:count]:
                _consume(s, household, 'grain', model['grain_per_person'], f'feed:{key}:{member}', 'eating after a shortfall')
                s['needs'][member]['hungry'] = False
            names = ', '.join(s['actors'][a]['name'] for a in hungry[:count])
            unfed = len(hungry) - count
            reason = because('fed', eaters=count, each=model['grain_per_person'], unfed=unfed,
                             seed=s['households'][household]['seed_reserve'], free_left=max(0, _free(s, household, 'grain')))
            message = (f'{names} eat from the household stores. The protected seed grain is untouched.'
                       + (f' {unfed} remain hungry; no free grain is left.' if unfed else ''))
    elif action == 'pack_food':
        assert _pack_on(s), 'the reviewed rise-needs-4 profile is required'
        pack = pack_of(s, actor)
        assert pack and s['stock_accounts'][household]['site'] == site, 'your household stores must be here'
        limit = s['needs_rules']['pack_grain_limit']
        room = limit - s['stocks'][pack].get('grain', 0)
        assert room > 0, 'your pack is full'
        taken = min(room, max(0, _free(s, household, 'grain')))
        assert taken >= 1, 'your stores hold no free grain to pack'
        _move_own(s, key, household, pack, taken)
        reason = because('packed', taken=taken, limit=limit, pack=s['stocks'][pack]['grain'],
                         seed=s['households'][household]['seed_reserve'], free_left=max(0, _free(s, household, 'grain')))
        message = (f'You pack {taken} grain portion(s). Your pack holds {s["stocks"][pack]["grain"]} of the {limit} it can take. '
                   'The protected seed grain is untouched.')
    elif action == 'rest':
        assert _needs_on(s), 'the reviewed needs profile is required'
        _worker_free(s, actor)
        resting = []
        for member in s['households'][household]['members']:
            if location(s, member) != site: continue
            try: _worker_free(s, member)
            except AssertionError: continue
            resting.append(member)
        rules = s['needs_rules']
        sheltered = any(a['household'] == household and a['site'] == site and a['kind'] == 'shelter'
                        for a in s['assets'].values())
        remaining = rules['rest_seconds_sheltered' if sheltered else 'rest_seconds_unsheltered']
        total = remaining
        while remaining: remaining -= _advance(s, remaining, causal_at=at)
        for member in resting:
            s['needs'][member]['worked_since_rest'] = 0
        names = ', '.join(s['actors'][a]['name'] for a in resting)
        reason = because('rested.sheltered' if sheltered else 'rested.unsheltered', hours=total // 3600,
                         sheltered_hours=rules['rest_seconds_sheltered'] // 3600,
                         unsheltered_hours=rules['rest_seconds_unsheltered'] // 3600)
        message = (f'{names} rest for {total // 3600} hours' + (' in your shelter.' if sheltered else ' without shelter.')
                   + ' Fatigue is cleared.' + (' Hunger is not changed by resting.' if any(s['needs'][a]['hungry'] for a in resting) else ''))
    elif action == 'request_relief':
        assert _needs_on(s), 'the reviewed needs profile is required'
        # Elin's relief decision belongs to the actual NPC. Recheck current
        # existence and control rather than assuming the setup persists.
        from player_actions import _present
        assert 'elin' not in core.player_ids(s) and _present(s, 'elin')
        assert site == 'commons' and location(s, 'elin') == site, 'you must be at the commons with Elin'
        steward = s['organizations']['steward']
        assert steward['active'] and steward.get('store') == 'steward-store'
        rules = s['needs_rules']
        assessments = [a for k, a in s['provision']['assessments'].items() if a['household'] == household]
        latest = max(assessments, key=lambda a: a['at']) if assessments else None
        latest_key = f"{latest['at']}:{household}" if latest else None
        relieved = {o['shortfall'] for o in s['relief_obligations'].values() if o['debtor'] == household}
        store = s['stocks']['steward-store'].get('grain', 0)
        # Steward Elin's authored decision, made from her own records and store.
        if latest is None or latest['deficit'] <= 0:
            message = [said('elin', 'Elin declines. The commons store gives relief only after a recorded provision shortfall.')]
            reason = because('relief.declined.no_shortfall', 'elin')
        elif latest_key in relieved:
            message = [said('elin', 'Elin declines. She has already given relief for this shortfall.')]
            reason = because('relief.declined.already_given', 'elin')
        elif _open_obligation(s, household):
            message = [said('elin', 'Elin declines. She will give no further relief until the footpath upkeep you owe is finished.')]
            left = _open_obligation(s, household)
            reason = because('relief.declined.upkeep_owed', 'elin',
                             left_minutes=max(0, left['owed_seconds'] - left['discharged_seconds']) // 60)
        elif store <= 0:
            message = [said('elin', 'Elin declines. The commons relief store is empty.')]
            reason = because('relief.declined.store_empty', 'elin')
        else:
            members = len(s['households'][household]['members'])
            grain = min(rules['relief_grain_per_member'] * members, store)
            into = _receiving(s, actor, household, site)
            s['stocks']['steward-store']['grain'] -= grain
            s['stocks'][into]['grain'] = s['stocks'][into].get('grain', 0) + grain
            s['relief_transfers'][key] = {'material': 'grain', 'quantity': grain, 'from': 'steward-store',
                'to': into, 'elapsed_seconds': s['elapsed_time']['seconds'], 'source_ref': rules['source_ref']}
            owed = -(-grain // 2) * rules['upkeep_seconds_per_two_grain']
            s['relief_obligations'][key] = {'debtor': household, 'creditor': 'steward', 'kind': 'footpath_upkeep',
                'grain': grain, 'owed_seconds': owed, 'discharged_seconds': 0, 'status': 'open',
                'shortfall': latest_key, 'created_at': s['elapsed_time']['seconds'], 'source_ref': rules['source_ref']}
            message = [did('elin', f'Elin lends {grain} grain portions from the commons store, and you carry them to your household stores.'
                                   if into == household else
                                   f'Elin lends {grain} grain portions from the commons store, and you put them in your pack.'),
                       said('elin', f'You owe {owed // 3600} hour(s) of footpath upkeep at the clearing. She will give no further relief until it is done.')]
            reason = because('relief.given', 'elin', short=latest['deficit'], members=members, grain=grain,
                             per_member=rules['relief_grain_per_member'], owed_hours=owed // 3600,
                             upkeep_minutes_per_two=rules['upkeep_seconds_per_two_grain'] // 60,
                             store_limited=grain < rules['relief_grain_per_member'] * members)
    elif action == 'path_upkeep':
        assert _needs_on(s), 'the reviewed needs profile is required'
        assert site == 'clearing', 'the footpath upkeep is at the clearing'
        obligation_key = next((k for k, o in s['relief_obligations'].items()
                               if o['debtor'] == household and o['status'] == 'open'), None)
        assert obligation_key is not None, 'no footpath upkeep is owed'
        obligation = s['relief_obligations'][obligation_key]
        _can_work(s, actor)
        unfinished = [k for k, p in s['projects'].items() if p['kind'] == 'upkeep'
                      and p['obligation'] == obligation_key and p['status'] in ('held', 'paused')]
        if unfinished:
            project_key = unfinished[0]
            assert s['projects'][project_key]['worker'] == actor
            _worker_free(s, actor, project_key)
            s['projects'][project_key]['status'] = 'active'
        else:
            _worker_free(s, actor)
            scheduled = sum(p['duration'] for p in s['projects'].values()
                            if p['kind'] == 'upkeep' and p['obligation'] == obligation_key)
            remaining = obligation['owed_seconds'] - scheduled
            assert remaining > 0, 'all owed upkeep is already scheduled'
            project_key = 'upkeep:' + key
            s['projects'][project_key] = {'household': household, 'worker': actor, 'site': 'clearing',
                'kind': 'upkeep', 'duration': min(s['needs_rules']['upkeep_project_seconds'], remaining),
                'worked': 0, 'timber': 0, 'axe': 0, 'status': 'active', 'obligation': obligation_key,
                'source_ref': s['needs_rules']['source_ref'], 'authority': 'explicit-player-request'}
        reason = because('upkeep.started', minutes=s['projects'][project_key]['duration'] // 60,
                         left_minutes=max(0, obligation['owed_seconds'] - obligation['discharged_seconds']) // 60)
        message = 'You begin footpath upkeep at the clearing. The owed work is not finished until the time is worked.'
    elif action == 'ford_timber':
        assert _needs_on(s) and s['needs_rules'].get('ford_seconds'), 'the reviewed rise-needs-2 profile is required'
        rules = s['needs_rules']
        assert site == 'clearing' and s['stock_accounts'][household]['site'] == 'clearing', 'you and your stores must be at the clearing'
        obligation = _open_obligation(s, household)
        assert obligation, 'no footpath upkeep is owed'
        assert _free(s, household, 'timber') >= rules['ford_timber'], 'a free timber bundle is required'
        _worker_free(s, actor)
        # The outcome follows the founder's condition on setting out (adopted rule; no dice).
        unfit = s['needs'][actor]['hungry'] or _tired(s, actor)
        reason = because('ford.lost' if unfit else 'ford.crossed', hungry=s['needs'][actor]['hungry'], tired=_tired(s, actor),
                         soaked_minutes=rules['soaked_seconds'] // 60, credit_minutes=rules['ford_upkeep_credit_seconds'] // 60,
                         minutes=rules['ford_seconds'] // 60)
        s['actors'][actor]['current']['location'] = 'route:ford'
        remaining = rules['ford_seconds']
        while remaining: remaining -= _advance(s, remaining, causal_at=at)
        s['actors'][actor]['current']['location'] = 'commons'
        if unfit:
            _consume(s, household, 'timber', rules['ford_timber'], 'ford:' + key, 'swept away at the ford')
            s['needs'][actor]['soaked_until'] = s['elapsed_time']['seconds'] + rules['soaked_seconds']
            message = ('The current takes the timber bundle from you at the ford. You reach the commons soaked; '
                       'you cannot start work for an hour. No upkeep is credited.')
        else:
            s['stocks'][household]['timber'] -= rules['ford_timber']
            s['stocks']['steward-store']['timber'] = s['stocks']['steward-store'].get('timber', 0) + rules['ford_timber']
            s['relief_transfers'][key] = {'material': 'timber', 'quantity': rules['ford_timber'], 'from': household,
                'to': 'steward-store', 'elapsed_seconds': s['elapsed_time']['seconds'], 'source_ref': rules['source_ref']}
            obligation['discharged_seconds'] += rules['ford_upkeep_credit_seconds']
            if obligation['discharged_seconds'] >= obligation['owed_seconds']:
                obligation['status'] = 'discharged'
                obligation['discharged_at'] = s['elapsed_time']['seconds']
            left = max(0, obligation['owed_seconds'] - obligation['discharged_seconds'])
            message = [did('elin', 'You carry a timber bundle across the ford and Steward Elin takes it as an hour of footpath upkeep.'),
                       f'{left // 60} minutes of upkeep remain.' if left else 'Your upkeep is complete.']
            _restore_after_discharge(s, household, at, key + ':restore')
    elif action == 'forage':
        assert _oren_on(s), 'the reviewed rise-needs-3 profile is required'
        rules = s['needs_rules']
        assert site == 'clearing' and s['stock_accounts'][household]['site'] == 'clearing', 'forage at the clearing, with your stores there'
        assert s['stocks']['wild-store'].get('grain', 0) >= rules['forage_grain'], 'the woods here are foraged out'
        _worker_free(s, actor)
        # Hunger does not prevent foraging; fatigue and being soaked do.
        assert not _tired(s, actor), 'a tired person cannot forage until rested'
        assert s['needs'][actor].get('soaked_until', 0) <= s['elapsed_time']['seconds'], 'a soaked person cannot forage yet'
        remaining = rules['forage_seconds']
        while remaining: remaining -= _advance(s, remaining, causal_at=at)
        limit = rules['fatigue_work_seconds']
        s['needs'][actor]['worked_since_rest'] = min(limit, s['needs'][actor]['worked_since_rest'] + rules['forage_seconds'])
        s['stocks']['wild-store']['grain'] -= rules['forage_grain']
        s['stocks'][household]['grain'] = s['stocks'][household].get('grain', 0) + rules['forage_grain']
        s['relief_transfers'][key] = {'material': 'grain', 'quantity': rules['forage_grain'], 'from': 'wild-store',
            'to': household, 'elapsed_seconds': s['elapsed_time']['seconds'], 'source_ref': rules['source_ref']}
        left = s['stocks']['wild-store']['grain']
        reason = because('foraged', grain=rules['forage_grain'], hours=rules['forage_seconds'] // 3600, left=left)
        message = (f'You spend an hour foraging at the edge of the clearing and bring back {rules["forage_grain"]} portion to your stores. '
                   + (f'The woods here could yield about {left} more.' if left else 'The woods here are now foraged out.'))
    elif action in ('accept_deal', 'decline_deal'):
        assert _oren_on(s), 'the reviewed rise-needs-3 profile is required'
        from player_actions import _present
        assert 'oren' not in core.player_ids(s) and _present(s, 'oren')
        deal_key, deal = _current_deal(s)
        assert deal and deal['status'] == 'offered' and deal['told'], 'Oren has made you no offer'
        assert site == 'commons' and location(s, 'oren') == 'commons', 'answer Oren at the commons'
        if action == 'decline_deal':
            deal['status'] = 'declined'
            reason = because('deal.declined')
            message = 'You decline Oren\u2019s offer. Nothing changes hands.'
        else:
            assert _free(s, 'oren-home', 'grain') >= deal['grain'], 'Oren no longer has the grain to spare'
            into = _receiving(s, actor, household, site)
            s['stocks']['oren-home']['grain'] -= deal['grain']
            s['stocks'][into]['grain'] = s['stocks'][into].get('grain', 0) + deal['grain']
            s['relief_transfers'][key] = {'material': 'grain', 'quantity': deal['grain'], 'from': 'oren-home',
                'to': into, 'elapsed_seconds': s['elapsed_time']['seconds'], 'source_ref': deal['source_ref']}
            deal['status'] = 'open'
            deal['accepted_at'] = s['elapsed_time']['seconds']
            deal['due_at'] = deal['accepted_at'] + s['needs_rules']['deal_due_seconds']
            reason = because('deal.accepted', grain=deal['grain'], hours=deal['labour_seconds'] // 3600,
                             due_hours=s['needs_rules']['deal_due_seconds'] // 3600)
            message = ['You accept.', did('oren', f"Oren gives you {deal['grain']} grain portions, and you carry them to your stores." if into == household else
                                               f"Oren gives you {deal['grain']} grain portions, and you put them in your pack."),
                       said('oren', f"You owe him {deal['labour_seconds'] // 3600} hours of work on his repair within a day.")]
    elif action == 'oren_work':
        assert _oren_on(s), 'the reviewed rise-needs-3 profile is required'
        deal_key, deal = _current_deal(s)
        assert deal and deal['status'] in ('open', 'lapsed'), 'you owe Oren no work'
        assert site == 'commons', 'Oren\u2019s repair is at the commons'
        _can_work(s, actor)
        unfinished = [k for k, p in s['projects'].items() if p['kind'] == 'labour'
                      and p['deal'] == deal_key and p['status'] in ('held', 'paused')]
        if unfinished:
            project_key = unfinished[0]
            _worker_free(s, actor, project_key)
            s['projects'][project_key]['status'] = 'active'
        else:
            _worker_free(s, actor)
            scheduled = sum(p['duration'] for p in s['projects'].values() if p['kind'] == 'labour' and p['deal'] == deal_key)
            remaining = deal['labour_seconds'] - scheduled
            assert remaining > 0, 'all owed work is already scheduled'
            project_key = 'labour:' + key
            s['projects'][project_key] = {'household': household, 'worker': actor, 'site': 'commons',
                'kind': 'labour', 'duration': min(s['needs_rules']['labour_project_seconds'], remaining),
                'worked': 0, 'timber': 0, 'axe': 0, 'status': 'active', 'deal': deal_key,
                'source_ref': deal['source_ref'], 'authority': 'explicit-player-request'}
        reason = because('deal.work_started', minutes=s['projects'][project_key]['duration'] // 60,
                         left_minutes=(deal['labour_seconds'] - deal['worked_seconds']) // 60)
        message = 'You begin work on Oren\u2019s repair. What you owe is settled only as the time is worked.'
    elif action == 'wait_hour':
        delta = _advance(s, 3600, causal_at=at)
        reason = because('waited.full' if delta == 3600 else 'waited.stopped_early', minutes=delta // 60, seconds=delta)
        import clock, wording
        if wording.of(s):
            now = clock.settlement_stamp(s, s['elapsed_time']['seconds'])
            message = wording.waited(wording.of(s), delta, 3600, now['text'] if now else None)
        else:
            message = f'{delta} elapsed seconds pass. You retain control at this process boundary.'
    else:
        message = 'You inspect the local situation.'
        reason = because('looked')
    notice(s, actor, at, key, message, about_site=action in ('walk_clearing', 'walk_commons'), why=reason)
    inspect_local(s, actor, at, key + ':inspection')


def validate_settlement(s):
    import clock
    clock.validate(s)
    import replies
    replies.validate(s)
    import wording
    wording.validate(s)
    if 'settlement_model' not in s: return
    assert s['binding']['campaign_profile'] == 'rise'
    assert s['elapsed_time']['axis'] == 'settlement-seconds'
    assert type(s['elapsed_time']['seconds']) is int and s['elapsed_time']['seconds'] >= 0
    all_members = [a for h in s['households'].values() for a in h['members']]
    assert len(all_members) == len(set(all_members)) and set(all_members) <= set(s['actors'])
    assert set(s['stocks']) == set(s['stock_accounts']) and set(s['households']) <= set(s['stocks'])
    for account in set(s['stocks']) - set(s['households']):
        if account.startswith('pack:'):
            # Rule rise-needs-4: a pack belongs to its carrier's own household and holds only grain.
            carrier = s['stock_accounts'][account]['carrier']
            assert _pack_on(s) and account == 'pack:' + carrier
            assert carrier in s['households'][s['stock_accounts'][account]['household']]['members']
            assert set(s['stocks'][account]) == {'grain'} and type(s['stocks'][account]['grain']) is int and s['stocks'][account]['grain'] >= 0
            continue
        # Only a reviewed institution store may hold stock outside a household.
        assert _needs_on(s) and (account == 'steward-store' or (account == 'wild-store' and _oren_on(s)))
        assert s['stock_accounts'][account]['institution'] in s['organizations']
    if _needs_on(s):
        rules = s['needs_rules']
        all_people = {a for h in s['households'].values() for a in h['members']}
        assert set(s['needs']) == all_people
        for need in s['needs'].values():
            assert type(need['hungry']) is bool and type(need['worked_since_rest']) is int
            assert 0 <= need['worked_since_rest'] <= rules['fatigue_work_seconds']
        for o in s['relief_obligations'].values():
            assert o['debtor'] in s['households'] and o['status'] in ('open', 'discharged')
            assert 0 <= o['discharged_seconds'] and o['owed_seconds'] > 0
            assert (o['status'] == 'discharged') == (o['discharged_seconds'] >= o['owed_seconds'])
        assert all(sum(o['status'] == 'open' for o in s['relief_obligations'].values() if o['debtor'] == h) <= 1
                   for h in s['households'])
        for p in s['projects'].values():
            if p['status'] == 'active' and p['worker'] in s['needs']:
                assert not s['needs'][p['worker']]['hungry'] and not _tired(s, p['worker']), 'needs hold work'
            if p['kind'] == 'upkeep':
                assert p['obligation'] in s['relief_obligations'] and p['timber'] == 0 and p['axe'] == 0
            if p['kind'] == 'labour':
                assert _oren_on(s) and p['deal'] in s['oren_deals'] and p['timber'] == 0 and p['axe'] == 0
        if _oren_on(s):
            _current_deal(s)
            for d in s['oren_deals'].values():
                assert d['status'] in ('offered', 'declined', 'open', 'settled', 'lapsed', 'settled_late')
                assert 0 <= d['worked_seconds'] and (d['status'] in ('settled', 'settled_late')) == (d['worked_seconds'] >= d['labour_seconds'])
    else:
        assert not any(p['kind'] in ('upkeep', 'labour') for p in s['projects'].values())
    for h, household in s['households'].items():
        assert type(household['seed_reserve']) is int and household['seed_reserve'] >= 0
        assert s['stock_accounts'][h]['household'] == h
    active = [p for p in s['projects'].values() if p['status'] == 'active']
    assert len({p['worker'] for p in active}) == len(active)
    assert not any(p['worker'] in a['actors'] for p in active for a in s.get('activities', {}).values()), 'unmapped shared capacity booking conflicts with settlement work'
    for p in s['projects'].values():
        assert p['worker'] in s['households'][p['household']]['members']
        assert type(p['worked']) is int and 0 <= p['worked'] <= p['duration']
        assert p['status'] in ('active', 'paused', 'held', 'complete')
        assert (p['worked'] == p['duration']) == (p['status'] == 'complete')
    for h in s['households']:
        assert _free(s, h, 'timber') >= 0 and _free(s, h, 'axe') >= 0, 'finite shared reservations'
    for key, a in s['assets'].items():
        assert s['projects'][a['project']]['kind'] not in ('upkeep', 'labour')
        assert s['projects'][a['project']]['status'] == 'complete'
        assert 'project:' + key in s['material_flows']
    for m in s['migrations'].values():
        assert m['members'] == s['households'][m['household']]['members']
        assert m['status'] in ('agreed', 'transit', 'arrived')
    for camp in s['settlements'].values():
        assert len(camp['households']) == len(set(camp['households']))


def _refusal_cause(err, refused):
    """The engine check that failed, with the refusal's own wording as the result text."""
    cause = err
    while cause is not None and not isinstance(cause, AssertionError):
        cause = cause.__cause__ or cause.__context__
    shown = AssertionError(str(cause) if cause is not None else '')
    shown.__cause__ = None
    outer = InvalidEvent(str(refused))
    outer.__cause__ = shown
    return outer


def execute(world, request_id, actor, action, source_ref):
    """One ordinary observed operation; failures disclose no private validator facts."""
    from r9_runtime import observe
    event = {'id': 'settlement:' + request_id, 'at': world.s['clock'] + 1, 'op': OPERATION,
        'params': {'campaign_id': world.s['campaign_id'], 'source_ref': source_ref,
                   'instruction_ref': source_ref, 'actor': actor, 'action': action, 'request_id': request_id}}
    try:
        certificate = observe(world.s, event)
        world.apply(event['id'], event['at'], event['op'], **event['params'])
    except (InvalidEvent, AssertionError, KeyError, TypeError, ValueError) as err:
        # The message shown is unchanged. The cause the character could know, if any, travels with the
        # refusal for an app's "why?" (reasons.refusal reads it from the engine check that failed).
        # A game with an opted-in wording profile shows that cause in the message itself.
        import reasons, wording
        refused = InvalidEvent(SAFE_FAILURE)
        why = reasons.refusal(_refusal_cause(err, refused))
        words = wording.of(world.s)
        if words:
            refused = InvalidEvent(wording.refusal(words, ' '.join(why['because']) if why['recorded'] else None))
            why = reasons.refusal(_refusal_cause(err, refused))
        refused.why = why
        raise refused from err
    from offline_responses import render_receipt
    return {'event_id': event['id'], 'certificate': certificate,
            'presentation': render_receipt(world, actor, event['id'])}
