"""Readable words for the code values in the household sheet and the people data.

The apps' Household and People screens show fields whose value is one of a fixed list of engine
codes (`footpath_upkeep`, `you_owe`, `lent_grain`). So that an app never has to print a code or
invent its own wording, each such field gains a sibling ending in `_text` with plain words from
data/view_words.json. The code itself is never changed, so anything that reads it keeps working.

The words label; they decide nothing, and nothing in the rules reads them. A code with no entry
in the data file is given with its underscores turned to spaces, never as a blank.
"""
import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'view_words.json'
PROFILE = 'view-words-1'


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


def text(group, code):
    """The words for `code` in `group`, or None where there is no code."""
    if code is None:
        return None
    found = data()['words'][group].get(code)
    return found if found is not None else str(code).replace('_', ' ')


def texts(group, codes):
    return [text(group, code) for code in codes]
