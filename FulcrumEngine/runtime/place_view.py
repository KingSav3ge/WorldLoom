"""The places a player's character has records about, and a readable name for where they stand.

Schema `fulcrum-places-1`, documented in docs/engine/RISE_WORLD_API.md ("Places view").
This is a view only. It reads the game and changes nothing, it decides nothing, and it lists a
place only when the character holds a record of it: somewhere they stood when something was
recorded, or something they saw or were told of the place itself. A place that exists in the
campaign's rules but that the character has no record of is never listed, and a place's
description is only ever the character's own latest record of it, never the campaign's template.

`places(state, actor)` serves every campaign kept in the one Core state:

- the first Rise (Steward Elin, Oren, the clearing): the character's own receipts, each stamped
  with the place it was recorded at (settlement_runtime.notice). Receipts written before the stamp
  existed name no place, so an older game lists places only from what is recorded after it;
- the dated starts such as 1415: the evidence the character received at the start and from their
  own actions, and the results of those actions.

Each record is tied to a place in one of two ways: `about` (what they saw or were told of the place:
an arrival, a look round, an opening placement) or `at` (something else that happened while there).

`scene(state, actor)` gives the current place a readable title and its description in one shape,
`{value, evidence_id, at}`, for every campaign.
"""
import json
from pathlib import Path

SCHEMA = 'fulcrum-places-1'
DATA = Path(__file__).resolve().parents[1] / 'data' / 'places.json'
NO_SCENE = 'No character-observed scene record is available.'
_NO_PLACES = 'This game keeps no record of where its people have been.'
_cache = None


def data():
    global _cache
    if _cache is None:
        _cache = json.loads(DATA.read_text(encoding='utf-8'))
    return _cache


def _location(state, actor):
    value = state.get('actors', {}).get(actor, {}).get('current', {}).get('location')
    if isinstance(value, dict): value = value.get('value')
    return value if isinstance(value, str) and value.strip() else None


def _settlement(state):
    return 'settlement_receipts' in state and 'settlement_model' in state


def title(state, place):
    """A readable name for a place, or None when the engine has none (callers then show the short name)."""
    if not isinstance(place, str) or not place: return None
    authored = state.get('scene_rules', {}).get('places', {}).get(place, {}).get('title')
    if isinstance(authored, str) and authored.strip(): return authored
    if _settlement(state):
        named = data()['rise_settlement']['places'].get(place, {}).get('title')
        if named: return named
    return None


def _settlement_records(state, actor):
    for key, receipt in state['settlement_receipts'].get(actor, {}).items():
        site = receipt.get('site')
        if isinstance(site, str) and site:
            yield {'source': 'settlement_receipt', 'key': key, 'place': site,
                   'relation': 'about' if receipt.get('about_site') is True else 'at',
                   'text': receipt['text'], 'recorded_at': receipt['recorded_at']}


def _core_records(state, actor):
    rules = state.get('scene_rules', {})
    known = rules.get('places', {})
    clock = state.get('clock', 0)
    received = {}
    for key, receipt in state.get('knowledge', {}).get(actor, {}).items():
        evidence = state.get('evidence', {}).get(key)
        if evidence and evidence['recorded_at'] <= receipt['received_at'] <= clock:
            received[key] = (evidence, receipt['received_at'])

    def row(source, key, place, relation, text, at):
        if place in known:
            return {'source': source, 'key': key, 'place': place, 'relation': relation, 'text': text, 'recorded_at': at}

    # Where the opening put this character: the engine's own confirmation of it, not the wording.
    for event in state.get('journal', []):
        params = event.get('params', {})
        if (event['op'].removeprefix('ast_') == 'confirm_character_field' and params.get('subject') == actor
                and params.get('field') == 'location' and params.get('evidence_id') == 'setup:scene-location'):
            for key in ('setup:scene-location', 'setup:scene-activity'):
                if key in received:
                    yield row('evidence', key, params.get('value'), 'about', received[key][0]['assertion'], received[key][1])
            break
    # The character's own actions: where each happened, and what they saw on arriving or looking.
    for event_id, result in state.get('scene_action_results', {}).items():
        if result.get('actor') != actor: continue
        action = rules.get('actions', {}).get(result.get('receipt', {}).get('action_id'), {})
        kind, moved = action.get('kind'), False
        if kind == 'move' and result.get('status') == 'completed_successfully':
            moved = True
        place = action.get('to') if moved else action.get('from')
        at = result['receipt'].get('at')
        yield row('scene_action', event_id, place, 'at', result['outcome']['summary'], at)
        key = 'scene:' + event_id
        if key in received:
            yield row('evidence', key, place, 'about' if kind == 'observe' else 'at', received[key][0]['assertion'], received[key][1])
        if moved and key + ':arrival' in received:
            yield row('evidence', key + ':arrival', place, 'about', received[key + ':arrival'][0]['assertion'], received[key + ':arrival'][1])


def _records(state, actor):
    rows = _settlement_records(state, actor) if _settlement(state) else _core_records(state, actor)
    rows = [r for r in rows if r is not None]
    return sorted(rows, key=lambda r: (r['recorded_at'] if type(r['recorded_at']) is int else -1, r['source'], r['key']))


def places(state, actor):
    """Every place this character has a record of, in the order first recorded, with those records."""
    settlement = _settlement(state)
    supported = settlement or isinstance(state.get('scene_rules', {}).get('places'), dict)
    here = _location(state, actor)
    listed = {}
    records = _records(state, actor) if supported and actor in state.get('actors', {}) else []
    for record in records:
        place = listed.setdefault(record['place'], {
            'id': record['place'], 'title': title(state, record['place']) or record['place'],
            'here': record['place'] == here, 'first_recorded_at': record['recorded_at'],
            'last_recorded_at': record['recorded_at'], 'description': None, 'record_count': 0, 'records': []})
        place['last_recorded_at'] = record['recorded_at']
        place['record_count'] += 1
        place['records'].append({k: record[k] for k in ('source', 'key', 'relation', 'recorded_at')})
        if record['relation'] == 'about':
            place['description'] = {'value': record['text'], 'source': record['source'], 'key': record['key'],
                                    'at': record['recorded_at']}
    return {'schema': SCHEMA, 'campaign': 'rise-settlement' if settlement else 'core', 'actor': actor,
            'available': supported, 'note': None if supported else _NO_PLACES,
            'here': here if here in listed else None, 'places': list(listed.values())}


def scene(state, actor):
    """Where the character stands, with a readable title and a description in one shape for every campaign.

    The description is the character's own confirmed record where the campaign keeps one (dated starts),
    otherwise their latest record of this place (the first Rise), otherwise a plain statement that there
    is none: always `{value, evidence_id, at}`, with `evidence_id` None when no record backs it."""
    here = _location(state, actor)
    current = state.get('actors', {}).get(actor, {}).get('current', {})
    described = current.get('current_activity', current.get('last_confirmed_activity'))
    if isinstance(described, dict) and isinstance(described.get('value'), str):
        description = {'value': described['value'], 'evidence_id': described.get('evidence_id'), 'at': described.get('at')}
    elif isinstance(described, str) and described:
        description = {'value': described, 'evidence_id': None, 'at': None}
    else:
        description = {'value': NO_SCENE, 'evidence_id': None, 'at': None}
        if _settlement(state) and here:
            for record in _records(state, actor):
                if record['place'] == here and record['relation'] == 'about':
                    description = {'value': record['text'], 'evidence_id': 'settlement-receipt:' + record['key'],
                                   'at': record['recorded_at']}
    return {'location': here, 'title': title(state, here) or here, 'description': description}
