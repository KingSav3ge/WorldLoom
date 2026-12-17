"""Which people are important enough to a character for their records to show in the Personal tab.

Rule `chronicle-tabs-1`, adopted by the user on 13 December 2026 (numbers in data/chronicle.json,
record in docs/engine/LIVING_WORLD_DESIGN.md). A view only: it reads the people view
(people_view.py, `relationship.standing`) and changes nothing. Where a game has no relationship
rule, or an Engine predates the standing number, no one is important and nothing fails.
"""
import json
from pathlib import Path

PROFILE = 'chronicle-tabs-1'
DATA = Path(__file__).resolve().parents[1] / 'data' / 'chronicle.json'
_cache = None


def rules():
    global _cache
    if _cache is None:
        _cache = json.loads(DATA.read_text(encoding='utf-8'))['profiles'][PROFILE]
    return _cache


def important_people(state, actor, people=None):
    """Ids of the people whose standing with this character is at or above the adopted mark, in the
    order first met. `people` is an already built people view (fulcrum-people-1), to save building it twice."""
    if people is None:
        from people_view import people as build
        people = build(state, actor)
    mark = rules()['important_relationship_standing']
    found = []
    for person in people.get('people', []):
        relationship = person.get('relationship')
        standing = relationship.get('standing') if isinstance(relationship, dict) else None
        if type(standing) is int and standing >= mark:
            found.append(person['id'])
    return found
