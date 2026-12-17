"""Households in dated starts through a retinue (opt-in profile retinue-1).

The user's rules (13 and 16 December 2026, docs/engine/LIVING_WORLD_DESIGN.md, "Households in dated
starts"): a character in a dated start has the household sheet when they belong to someone's retinue,
join one, or start a household of their own. Anyone may ask to join; the request is passed along, a
steward works the cost and can require an evaluation, and the seneschal or the head gives the answer.

Asking is an attempt. The engine decides every step from the world's own records: the newcomer's real
skill (never the claim), the organisation's coin, the head's standing toward the asker, and one
replayable draw for a near miss in the evaluation (chance.py). All numbers are in data/retinue.json.

A game has none of this unless it was started with the character choice `retinue_profile`. Without it
nothing here runs and the game is exactly as before.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import chance
from irgs_reference import InvalidEvent, digest

DATA = Path(__file__).resolve().parents[1] / 'data' / 'retinue.json'
PROFILE = 'retinue-1'
DATED_START = 'dated-start'
OPERATION = 'execute_retinue_action'
SHEET_SCHEMA = 'fulcrum-household-1'
NOT_KNOWN = 'not known'
DOES = ('ask_to_join', 'wait', 'draw_pay', 'start_household')
UNAVAILABLE = 'This cannot be done now. Nothing changed and no time passed.'


class RetinueActionUnavailable(InvalidEvent):
    def __init__(self, reason):
        super().__init__(UNAVAILABLE)
        self.reason = reason


def _data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def profiles_for(applies_to=DATED_START):
    return sorted(key for key, rules in _data()['profiles'].items() if rules.get('applies_to') == applies_to)


def rules(profile=PROFILE):
    return copy.deepcopy(_data()['profiles'][profile])


def campaign(entry_id):
    """The retinues a dated start's campaign supplies, or None when it supplies none."""
    found = _data()['campaigns'].get(entry_id)
    return copy.deepcopy(found) if found else None


# ---------------------------------------------------------------- the sums (pure, whole farthings)

def daily_wage(r, skill, gear_grade, veterancy_years):
    """Daily wage in farthings: (skill + gear quality + veterancy) divided by 2 (user, 13 December 2026),
    on the scales he chose on 16 December 2026."""
    w = r['wage']
    assert type(skill) is int and 0 <= skill <= 100, 'skills run 0 to 100'
    assert type(gear_grade) is int and 0 <= gear_grade <= w['gear_grades'], 'gear comes in grades'
    assert type(veterancy_years) is int and veterancy_years >= 0
    skill_part = min(w['skill_cap'], skill * 10 // w['skill_divisor_tenths'])
    gear_part = gear_grade * w['gear_per_grade']
    years_part = min(veterancy_years, w['veterancy_years_cap']) * w['veterancy_per_year']
    return (skill_part + gear_part + years_part) // w['halve']


def wage_in_year(r, first_wage, year):
    """The daily wage in a member's year of service (1, 2, 3 ...): the first wage, then half of it more
    each year. Halves of a farthing round down."""
    assert type(year) is int and year >= 1
    return first_wage * (2 + (year - 1) * r['yearly_rise']['step_halves_of_first_wage']) // 2


def year_cost(r, first_wage, year, gear_cost=0):
    """What one member costs the organisation in a year of service: food and wage, and in year 1 the gear."""
    c = r['cost']
    food = c['food_farthings_per_person_day'] * c['days_in_year']
    wage = wage_in_year(r, first_wage, year) * c['days_in_year']
    gear = gear_cost if year == 1 else 0
    return {'year': year, 'gear': gear, 'food': food, 'wage': wage, 'total': gear + food + wage}


def shortfall(real, required):
    """The newcomer's worst shortfall against the required skills (0 when every need is met)."""
    return max([0] + [need - real.get(skill, 0) for skill, need in required.items()])


def evaluate(r, real, required, draw):
    """The evaluation's verdict from the newcomer's REAL skills. `draw` is one chance draw; it is used
    only for a near miss."""
    e = r['evaluation']
    short = shortfall(real, required)
    if short <= 0:
        return {'passed': True, 'short_by': 0, 'by_chance': False}
    if short <= e['near_miss_points']:
        return {'passed': chance.succeeds(e['near_miss_odds'], draw), 'short_by': short, 'by_chance': True}
    return {'passed': False, 'short_by': short, 'by_chance': False}


def decide(r, treasury, first_year_total, passed, standing):
    """The head's or seneschal's answer, with the reason."""
    a = r['approval']
    if a['evaluation_must_pass'] and passed is False:
        return {'yes': False, 'reason': 'evaluation_failed'}
    if treasury < first_year_total:
        return {'yes': False, 'reason': 'cannot_afford'}
    if standing < a['standing_at_least']:
        return {'yes': False, 'reason': 'poor_standing'}
    return {'yes': True, 'reason': 'accepted'}


def pass_seconds(r, step):
    """How long one hand-on of the request takes: any wait for the carrier or the superior, then the way
    at the speed of its means. Whole seconds, rounded up."""
    assert step['means'] == 'walk', 'only walking has a speed in this profile'
    speed = r['passing_along']['walk_metres_per_hour']
    return step.get('wait_seconds', 0) + -(-step['distance_m'] * 3600 // speed)


# ---------------------------------------------------------------- setup (new game only)

def choice(character, state):
    """The retinue rules chosen for this new game, or None."""
    profile = character.get('retinue_profile')
    if profile is None:
        return None
    if character.get('opening_id') in (None, '') or character.get('kind') != 'new':
        raise ValueError('Retinue rules need a new character and an opening; choose both with them')
    if not isinstance(profile, str) or profile not in profiles_for():
        raise ValueError('Select a supported optional retinue profile for a dated start')
    entry = state.get('historical_start', {}).get('entry_id') or state.get('binding', {}).get('entry_id')
    if campaign(entry) is None:
        raise ValueError('This dated start supplies no retinue yet')
    return profile


def install(result, apply, actor_id, profile, place_ids):
    """Put the campaign's retinues into a new game: their people, their coin, and the rules."""
    s = result.s
    entry = s.get('historical_start', {}).get('entry_id') or s.get('binding', {}).get('entry_id')
    r, camp = rules(profile), campaign(entry)
    source, money = camp['source_ref'], r['money']
    organisations = {}
    for org_id, org in camp['organisations'].items():
        for person, row in org['people'].items():
            apply('retinue-' + person, 'register_actor', actor_id=person, name=row['name'],
                  species='human', player_controlled=False)
            if row['place'] is not None:
                assert row['place'] in place_ids, 'a retinue member must stand in a place of this opening'
                apply('retinue-' + person + '-seen', 'record_evidence', evidence_id='setup:retinue-place-' + person,
                      subject=person, assertion=row['name'] + ' begins at this place.', status='established')
                apply('retinue-' + person + '-place', 'confirm_character_field', subject=person, field='location',
                      value=row['place'], evidence_id='setup:retinue-place-' + person, authority_ref=source)
        apply('retinue-' + org_id + '-coin', 'establish_stock', location=org_id, material=money,
              quantity=org['treasury_farthings'], inventory_evidence_ref=source)
        kept = {key: copy.deepcopy(org[key]) for key in
                ('name', 'type', 'size', 'head', 'seneschal', 'steward', 'evaluator', 'steward_requires_evaluation',
                 'people', 'ask', 'passes', 'posts', 'standing')}
        kept['members'] = sorted(org['people'])
        organisations[org_id] = kept
    if money not in result.s['stocks'].get(actor_id, {}):
        apply('retinue-own-coin', 'establish_stock', location=actor_id, material=money, quantity=0,
              inventory_evidence_ref=source)
    new = camp['new_character']
    result.s['retinue'] = {
        'schema_version': 1, 'profile': profile, 'rules': r, 'source_ref': source, 'actor_id': actor_id,
        'organisations': organisations,
        'characters': {actor_id: {'skills': copy.deepcopy(new['skills']), 'veterancy_years': new['veterancy_years']}},
        'requests': {}, 'memberships': {}, 'households': {}, 'dwellings': {}, 'known': {}, 'results': {}}


def validate(s):
    if 'retinue' not in s:
        return
    t = s['retinue']
    assert t['schema_version'] == 1 and t['profile'] in _data()['profiles'] and t['actor_id'] in s['actors']
    money = t['rules']['money']
    for org_id, org in t['organisations'].items():
        assert type(s['stocks'][org_id][money]) is int and s['stocks'][org_id][money] >= 0
        assert org['head'] in org['people'] and all(member in s['actors'] for member in org['members'])
    for actor, m in t['memberships'].items():
        assert actor in s['actors'] and m['organisation'] in t['organisations'] and m['paid_days'] >= 0
    for request in t['requests'].values():
        assert request['status'] in ('waiting', 'accepted', 'refused') and 0 <= request['next_step'] <= len(request['steps'])


# ---------------------------------------------------------------- play

def _seconds(state):
    return state.get('elapsed_time', {}).get('seconds', 0)


def _location(state, actor):
    from settlement_runtime import location
    return location(state, actor)


def _draw(state, request_id, label):
    # One draw for this request, fixed by the game's history so a replay gives the same answer.
    journal = state['journal']
    seed = digest({'campaign': state['campaign_id'], 'events': len(journal),
                   'last': state['processed'][journal[-1]['id']] if journal else ''})
    return chance.draw(seed, request_id, label)


def _name(t, org, person):
    return org['people'][person]['name'] if person in org['people'] else person


def _learn(t, actor, org_id, *facts):
    known = t['known'].setdefault(actor, {}).setdefault(org_id, [])
    for fact in facts:
        if fact not in known:
            known.append(fact)


def learn(state, actor, org_id, fact):
    """A campaign or scene shows or tells the character something about a retinue household: a member
    ('member:<id>'), 'coin' (what its treasury holds) or 'posts'. The sheet then shows it."""
    t = state['retinue']
    assert org_id in t['organisations'] and isinstance(fact, str) and fact
    _learn(t, actor, org_id, fact)


def _steps(r, org, post):
    steps, evaluated = [], False
    for hop in org['passes']:
        steps.append({'kind': 'pass', 'from': hop['from'], 'to': hop['to'], 'seconds': pass_seconds(r, hop)})
        if hop['to'] == org['steward']:
            if org['steward_requires_evaluation']:
                steps.append({'kind': 'evaluation', 'by': org['evaluator'], 'seconds': r['evaluation']['seconds']})
                evaluated = True
            steps.append({'kind': 'steward_sum', 'by': org['steward'], 'seconds': 0})
    decider = org['seneschal'] or org['head']
    steps.append({'kind': 'decision', 'by': decider, 'seconds': 0})
    back = sum(pass_seconds(r, {**hop, 'wait_seconds': 0}) for hop in org['passes'])
    steps.append({'kind': 'answer', 'seconds': back})
    return steps, evaluated


def _pay_due(core, state, at, actor, reference):
    """Pay a member the whole days of service not yet paid, from the organisation's coin. What the
    treasury cannot cover stays owed."""
    t = state['retinue']
    m = t['memberships'].get(actor)
    if m is None:
        return 0
    r, money = t['rules'], t['rules']['money']
    days_in_year = r['cost']['days_in_year']
    served = (_seconds(state) - m['joined_seconds']) // 86400
    paid = 0
    while m['paid_days'] < served:
        year = m['paid_days'] // days_in_year + 1
        wage = wage_in_year(r, m['first_wage'], year)
        if state['stocks'][m['organisation']][money] < wage:
            break
        if wage:
            core._operate(state, at, 'transfer_stock', {
                'from': m['organisation'], 'to': actor, 'material': money, 'quantity': wage,
                'authority_ref': t['source_ref'], 'source_ref': reference})
        m['paid_days'] += 1
        m['paid_farthings'] += wage
        paid += wage
    return paid


def owed(state, actor):
    """Wages earned by whole days served and not yet paid, in farthings."""
    t = state['retinue']
    m = t['memberships'].get(actor)
    if m is None:
        return 0
    days_in_year = t['rules']['cost']['days_in_year']
    served = (_seconds(state) - m['joined_seconds']) // 86400
    return sum(wage_in_year(t['rules'], m['first_wage'], day // days_in_year + 1) for day in range(m['paid_days'], served))


_ANSWERS = {
    'accepted': '{decider} takes you into {org} as {post}, at {wage} farthings a day, with your food, and issues you {gear}.',
    'evaluation_failed': '{evaluator} has tried your skill and will not put you forward. You are not taken into {org}.',
    'cannot_afford': 'Word comes back from {decider}: {org} cannot keep another this year. You are not taken in.',
    'poor_standing': 'Word comes back from {decider}: they will not have you in {org}.',
}


def operate(core, state, at, params):
    """Executed inside Core's transaction."""
    assert set(params) == {'campaign_id', 'source_ref', 'instruction_ref', 'actor', 'action', 'action_event_id'}
    from player_actions import _controlled
    t = state['retinue']
    actor, action, event_id, reference = params['actor'], params['action'], params['action_event_id'], params['source_ref']
    assert _controlled(state, actor) and actor == t['actor_id'], 'actual current player control required'
    assert isinstance(action, dict) and action.get('kind') == 'retinue_action' and action.get('do') in DOES
    assert event_id not in t['results'], 'result already exists'
    r, money = t['rules'], t['rules']['money']
    began = _seconds(state)
    told, facts = [], {}

    def tell(text, speaker=None, key=None):
        key = key or 'retinue:' + event_id + ':' + str(len(told))
        core._operate(state, at, 'record_evidence', {
            'evidence_id': key, 'subject': actor, 'assertion': text,
            'status': 'testimony' if speaker else 'established', 'source_ref': reference, 'originator': speaker or actor})
        core._operate(state, at, 'receive_evidence', {'evidence_id': key, 'recipient': actor, 'source_ref': reference})
        told.append({'text': text, 'speaker': speaker})

    def spend(seconds):
        if seconds:
            assert 'elapsed_time' in state, 'this game counts no time'
            state['elapsed_time']['seconds'] += seconds

    do = action['do']
    status = 'done'
    if do == 'ask_to_join':
        assert set(action) == {'kind', 'do', 'organisation', 'post', 'declared'}
        org_id, post_id, declared = action['organisation'], action['post'], action['declared']
        org = t['organisations'][org_id]
        post = org['posts'][post_id]
        assert isinstance(declared, dict) and all(isinstance(k, str) and type(v) is int and 0 <= v <= 100 for k, v in declared.items())
        assert actor not in t['memberships'], 'already in a retinue'
        assert not any(q['status'] == 'waiting' for q in t['requests'].values()), 'an earlier request is still waiting'
        here = _location(state, actor)
        asked = org['ask']
        assert here is not None and _location(state, asked) == here, 'nobody of this retinue is here to ask'
        words = 'I ask to join ' + org['name'] + ' as ' + post['title'] + '.'
        import clock
        if clock.settlement_rules(state):
            spend(len(words.split()) * clock.settlement_rules(state)['conversation']['seconds_per_word'])
        steps, _ = _steps(r, org, post)
        request_id = 'request:' + event_id
        t['requests'][request_id] = {
            'actor': actor, 'organisation': org_id, 'post': post_id, 'declared': copy.deepcopy(declared),
            'asked': asked, 'asked_at_seconds': _seconds(state), 'steps': steps, 'next_step': 0,
            'status': 'waiting', 'evaluation': None, 'sum': None, 'decision': None}
        _learn(t, actor, org_id, 'member:' + asked)
        core._operate(state, at, 'record_evidence', {
            'evidence_id': 'retinue:' + event_id + ':asked', 'subject': asked, 'assertion': words,
            'status': 'testimony', 'originator': actor, 'source_ref': reference})
        core._operate(state, at, 'receive_evidence', {
            'evidence_id': 'retinue:' + event_id + ':asked', 'recipient': asked, 'source_ref': reference})
        first = steps[0]
        if first['kind'] == 'pass':
            tell(_name(t, org, asked) + ' hears you out and goes to pass your request along. Nothing is promised.')
        else:
            tell(_name(t, org, asked) + ' hears your request. Nothing is promised.')
        facts = {'request_id': request_id, 'organisation': org_id, 'post': post_id}
    elif do == 'wait':
        assert set(action) == {'kind', 'do', 'request_id'}
        request = t['requests'][action['request_id']]
        assert request['actor'] == actor and request['status'] == 'waiting', 'no request is waiting'
        org_id = request['organisation']
        org = t['organisations'][org_id]
        post = org['posts'][request['post']]
        real = t['characters'][actor]['skills']
        facts = {'request_id': action['request_id'], 'organisation': org_id}
        while request['status'] == 'waiting':
            step = request['steps'][request['next_step']]
            request['next_step'] += 1
            spend(step['seconds'])
            step['done_at_seconds'] = _seconds(state)
            if step['kind'] == 'evaluation':
                verdict = evaluate(r, real, post['required_skills'], _draw(state, action['request_id'], 'retinue:evaluation'))
                verdict.update(declared=copy.deepcopy(request['declared']), required=copy.deepcopy(post['required_skills']),
                               by=step['by'], why='The evaluation compares the newcomer\'s real skills with the skills required.')
                request['evaluation'] = verdict
                _learn(t, actor, org_id, 'member:' + step['by'])
                evaluator = _name(t, org, step['by'])
                if verdict['passed']:
                    tell(evaluator + ' tries your skill and is satisfied. Your request goes on.', step['by'])
                    break  # the character has lived through the trial: the wait ends here
                request['status'] = 'refused'
                request['decision'] = {'yes': False, 'reason': 'evaluation_failed', 'by': step['by']}
                tell(_ANSWERS['evaluation_failed'].format(evaluator=evaluator, org=org['name']), step['by'])
            elif step['kind'] == 'steward_sum':
                request['sum'] = _sum(t, state, org, post, real, request)
            elif step['kind'] == 'decision':
                if request['sum'] is None:
                    request['sum'] = _sum(t, state, org, post, real, request)
                standing = org['standing'].get(actor, r['approval']['standing_of_a_stranger'])
                passed = request['evaluation']['passed'] if request['evaluation'] else None
                answer = decide(r, state['stocks'][org_id][money], request['sum']['first_year']['total'], passed, standing)
                answer.update(by=step['by'], standing=standing, treasury=state['stocks'][org_id][money],
                              first_year_cost=request['sum']['first_year']['total'])
                request['decision'] = answer
            elif step['kind'] == 'answer':
                answer = request['decision']
                decider = _name(t, org, answer['by'])
                gear = post['gear']
                if answer['yes']:
                    request['status'] = 'accepted'
                    wage = request['sum']['first_wage']
                    t['memberships'][actor] = {
                        'organisation': org_id, 'post': request['post'], 'request_id': action['request_id'],
                        'joined_seconds': _seconds(state), 'first_wage': wage, 'gear': copy.deepcopy(gear),
                        'paid_days': 0, 'paid_farthings': 0}
                    org['members'] = sorted(set(org['members']) | {actor})
                    _learn(t, actor, org_id, 'member:' + answer['by'])
                    tell(_ANSWERS['accepted'].format(decider=decider, org=org['name'], post='an ' + post['title']
                         if post['title'][0] in 'aeiou' else 'a ' + post['title'], wage=wage, gear=gear['type']), answer['by'])
                else:
                    request['status'] = 'refused'
                    tell(_ANSWERS[answer['reason']].format(decider=decider, org=org['name']), answer['by'])
        facts['request_status'] = request['status']
    elif do == 'draw_pay':
        assert set(action) == {'kind', 'do'} and actor in t['memberships'], 'only a member draws pay'
        m = t['memberships'][actor]
        org = t['organisations'][m['organisation']]
        paid = _pay_due(core, state, at, actor, reference)
        left = owed(state, actor)
        if paid:
            tell('You are paid ' + str(paid) + ' farthings for your days of service.'
                 + (' ' + str(left) + ' more are owed to you: the coin is not there today.' if left else ''))
        elif left:
            tell('No pay can be had today: ' + org['name'] + ' has not the coin. ' + str(left) + ' farthings are owed to you.')
            status = 'not_done'
        else:
            tell('No pay is due yet: wages are paid for each whole day served.')
            status = 'not_done'
        facts = {'paid_farthings': paid, 'owed_farthings': left}
    else:  # start_household
        assert set(action) == {'kind', 'do', 'dwelling'}
        assert not any(actor in h['members'] for h in t['households'].values()), 'already keeps a household'
        rule = r['start_household']
        dwelling = t['dwellings'].get(actor, {}).get(action['dwelling']) if isinstance(action['dwelling'], str) else None
        members = [actor]
        need = rule['food_days_per_member'] * rule['food_g_per_person_day'] * len(members)
        have = sum(state['stocks'].get(actor, {}).get(food, 0) for food in t.get('foods', []))
        if dwelling is None or dwelling['tenure'] not in rule['tenures']:
            status = 'not_done'
            tell('You have no roof of your own: a household needs a dwelling you own, rent or were granted.')
        elif have < need:
            status = 'not_done'
            tell('You have not the food to keep a household: ' + str(rule['food_days_per_member'])
                 + ' days\' food is needed for each of its people, and you hold less.')
        else:
            household_id = 'household:' + event_id
            t['households'][household_id] = {'head': actor, 'members': members, 'dwelling': action['dwelling'],
                                             'tenure': dwelling['tenure'], 'started_seconds': _seconds(state)}
            tell('You set up your own household under your own roof.')
            facts = {'household_id': household_id}
        facts.update(food_needed_g=need, food_held_g=have)
    outcome = {'summary': ' '.join(line['text'] for line in told), 'lines': told, 'kind': do, 'status': status,
               'elapsed_seconds': _seconds(state) - began, 'elapsed_total': _seconds(state), **facts}
    import clock
    if clock.settlement_rules(state):
        outcome['began_clock'] = clock.game_stamp(state, began)
        outcome['clock'] = clock.game_stamp(state, _seconds(state))
    t['results'][event_id] = {'actor': actor, 'outcome': outcome,
                              'receipt': {'event_id': event_id, 'at': at, 'operation': OPERATION, 'actor': actor, 'do': do}}


def _sum(t, state, org, post, real, request):
    """The steward's sum (the head's, where there is no steward): the wage and what a member costs.
    The skill counted is the real one when it was tried, otherwise the one declared."""
    r = t['rules']
    main = post['main_skill']
    skill = real.get(main, 0) if request['evaluation'] else request['declared'].get(main, 0)
    years = t['characters'][request['actor']]['veterancy_years']
    wage = daily_wage(r, skill, post['gear']['grade'], years)
    return {'by': org['steward'] or org['head'], 'skill_counted': skill, 'skill_from': 'evaluation' if request['evaluation'] else 'declared',
            'gear_grade': post['gear']['grade'], 'veterancy_years': years, 'first_wage': wage,
            'first_year': year_cost(r, wage, 1, post['gear']['cost_farthings']), 'second_year': year_cost(r, wage, 2),
            'why': 'Daily wage = (skill + gear quality + veterancy) divided by 2; first year = gear + a year\'s food + a year\'s wage.'}


def grant_dwelling(state, actor, dwelling_id, tenure, food=None):
    """A campaign or scene records that the character holds a dwelling (owned, rented or granted), and
    which of the materials they carry count as food. Setup data, not a player action."""
    t = state['retinue']
    assert tenure in t['rules']['start_household']['tenures']
    t['dwellings'].setdefault(actor, {})[dwelling_id] = {'tenure': tenure}
    if food:
        t['foods'] = sorted(set(t.get('foods', [])) | set(food))


def options(state, actor):
    """What the character could try now, without saying whether it would succeed."""
    t = state.get('retinue')
    if not t or actor != t['actor_id']:
        return []
    found = []
    waiting = [key for key, q in t['requests'].items() if q['status'] == 'waiting']
    here = _location(state, actor)
    if actor in t['memberships']:
        found.append({'kind': 'retinue_action', 'do': 'draw_pay', 'title': 'Ask for your pay'})
    elif waiting:
        found.append({'kind': 'retinue_action', 'do': 'wait', 'request_id': waiting[0], 'title': 'Wait for word on your request'})
    else:
        for org_id, org in t['organisations'].items():
            if here is not None and _location(state, org['ask']) == here:
                for post_id, post in org['posts'].items():
                    found.append({'kind': 'retinue_action', 'do': 'ask_to_join', 'organisation': org_id, 'post': post_id,
                                  'title': 'Ask to join ' + org['name'] + ' as ' + post['title'],
                                  'declare_skills': sorted(post['required_skills'])})
    return found


def execute(world, event_id, actor_id, action, instruction_ref):
    """Carry out one retinue action as one event; a repeat of the same event is refused."""
    from core_world import CoreWorld
    if not isinstance(world, CoreWorld) or 'retinue' not in world.s:
        raise InvalidEvent('This game was not started with retinue rules')
    if event_id in world.s['processed']:
        raise InvalidEvent('Retrieve the original request result instead of repeating this event')
    candidate = CoreWorld(state=world.s)
    try:
        candidate.apply(event_id, world.s['clock'] + 1, OPERATION, campaign_id=world.s['campaign_id'],
                        source_ref=instruction_ref, instruction_ref=instruction_ref, actor=actor_id,
                        action=copy.deepcopy(action), action_event_id=event_id)
    except InvalidEvent as error:
        raise RetinueActionUnavailable(str(error)) from error
    world.s = candidate.s
    result = copy.deepcopy(candidate.s['retinue']['results'][event_id])
    result.pop('actor')
    return result


# ---------------------------------------------------------------- the household sheet

def household_sheet(state, actor):
    """The character's household in a dated start, in the `fulcrum-household-1` field set, or None when
    they are in no retinue and keep no household. Only what the character knows is shown: the rest is
    listed under `not_known` and never shown as empty."""
    t = state.get('retinue')
    if not t:
        return None
    import clock
    m = t['memberships'].get(actor)
    own = next((h for h in t['households'].values() if actor in h['members']), None)
    if m is None and own is None:
        return None
    money = t['rules']['money']
    coins = state['stocks'].get(actor, {}).get(money, 0)
    timed = bool(clock.settlement_rules(state))
    now = _seconds(state)

    def member(person, name, post=None):
        return {'id': person, 'name': name, 'player': person == actor,
                'here': (_location(state, person) == _location(state, actor)) if _location(state, person) else None,
                'age': None, 'job': post, 'needs': None, 'health': None, 'stats': None,
                'skills': copy.deepcopy(t['characters'][actor]['skills']) if person == actor else None}

    no_rules = 'Dated starts keep no {what} rules yet. Nothing is hidden: the engine keeps no such record here.'
    sections = {'health': {'available': False, 'note': no_rules.format(what='health')},
                'skills': {'available': True, 'note': 'Your own skills only.'},
                'ledger': {'available': True, 'note': None},
                'animals': {'available': False, 'note': no_rules.format(what='animal')}}
    debts, entries, not_known = [], [], []
    me = state['actors'][actor]['name']
    if m is not None:
        org_id = m['organisation']
        org = t['organisations'][org_id]
        known = t['known'].get(actor, {}).get(org_id, [])
        members = [member(actor, me, org['posts'][m['post']]['title'])]
        for person in org['members']:
            if person != actor and 'member:' + person in known:
                members.append(member(person, org['people'][person]['name'], org['people'][person]['office']))
        if len(members) < len(org['members']):
            not_known.append('other members of the household')
        if 'coin' not in known:
            not_known.append('what the household holds in coin and stores')
        left = owed(state, actor)
        if left:
            debts.append({'id': 'wages:' + org_id, 'kind': 'wages', 'status': 'owed_to_you', 'to': actor, 'to_name': me,
                          'owed_farthings': left, 'owed_text': str(left) + ' farthings of wages are owed to you.'})
        entries.append({'id': 'joined:' + m['request_id'], 'at_seconds': m['joined_seconds'],
                        'at_clock': clock.game_stamp(state, m['joined_seconds']) if timed else None,
                        'direction': 'in', 'material': 'gear', 'quantity': 1, 'with': org_id, 'with_name': org['name'],
                        'why': 'Issued on joining: ' + m['gear']['type'] + '.'})
        if m['paid_farthings']:
            entries.append({'id': 'pay:' + org_id, 'at_seconds': now, 'at_clock': clock.game_stamp(state, now) if timed else None,
                            'direction': 'in', 'material': money, 'quantity': m['paid_farthings'], 'with': org_id,
                            'with_name': org['name'], 'why': 'Wages paid so far.'})
        days_in_year = t['rules']['cost']['days_in_year']
        year = (now - m['joined_seconds']) // (86400 * days_in_year) + 1
        keep = {'organisation': org_id, 'organisation_name': org['name'], 'post': org['posts'][m['post']]['title'],
                'year_of_service': year, 'wage_farthings_per_day': wage_in_year(t['rules'], m['first_wage'], year),
                'food': 'provided by the household', 'gear': m['gear']['type'],
                'coin_known': state['stocks'][org_id][money] if 'coin' in known else None}
        name, kind = org['name'], 'retinue'
    else:
        members = [member(person, state['actors'][person]['name']) for person in own['members']]
        keep = None
        name, kind = me + '’s household', 'own'
    return {'schema': SHEET_SCHEMA, 'campaign': 'core', 'name': name, 'elapsed_seconds': now,
            'clock': clock.of_game(state) if timed else None, 'members': members, 'sections': sections,
            'ledger': {'money': {'coins': coins, 'text': str(coins) + ' farthings'}, 'debts': debts,
                       'entries': entries, 'entries_total': len(entries)},
            'animals': [], 'household_kind': kind, 'keep': keep, 'not_known': not_known,
            'not_known_text': NOT_KNOWN}
