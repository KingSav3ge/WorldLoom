"""Carrying a saved game between devices: one checked file, an identity for every game and copy, and
telling two copies of one game apart.

Schema `fulcrum-carry-1`, documented in docs/engine/RISE_WORLD_API.md ("A saved game between devices").

Ian's rule, 16 December 2026 (LIVING_WORLD_DESIGN.md, "Games between devices"): devices sync by hand or
by a per-device auto-sync setting; the newest dated save takes precedence, and the player is offered the
other copy as a second save, to follow a different path another time.

This module is the engine's part of that, and only that part:

- `new_identity` / `stamp`: every game gets an identity card. It names the playthrough, the game (one
  line of saves) and the copy (this device's), and is stamped with the date at each save.
- `pack` / `inspect` / `unpack`: a saved game, whatever files it is made of, becomes one file that
  carries its card and a check on every byte. A damaged file, or a file that is not one of ours, is
  refused with its reason and nothing is unpacked.
- `compare`: two cards of one game are told apart: the same, one further along, or two different paths;
  and which one the rule takes.
- `second_save`: the card for the copy that lost, kept as a game of its own in the same playthrough.

It decides no outcome in any game, never reads the inside of a save, and never moves time. It knows no
account, no network and no secret: the apps move the file. The check finds damage; it is not a lock, and
it cannot prove who wrote a file.

Numbers and the clash settings are in data/save_carry.json. Those still Ian's to confirm are marked there.
"""
import copy
import gzip
import hashlib
import io
import json
import re
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 'fulcrum-carry-1'
IDENTITY_SCHEMA = 'fulcrum-save-identity-1'
MAGIC = 'WorldLoom saved game'
FORMAT = 1
MANIFEST = 'manifest.json'
PART_FOLDER = 'parts/'
SUGGESTED_EXTENSION = '.worldloom-save'
DATA = Path(__file__).resolve().parents[1] / 'data' / 'save_carry.json'

_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
_ID = re.compile(r'[0-9a-f]{32}')
_SHA = re.compile(r'[0-9a-f]{64}')
_WHEN = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z')
_FIXED_DATE = (1980, 1, 1, 0, 0, 0)  # the zip's own dates say nothing; the card carries the real ones

REASONS = {
    'foreign': 'This is not a WorldLoom saved game.',
    'damaged': 'This saved game file is damaged, so nothing was taken from it.',
    'too_new': 'This saved game was written by a newer WorldLoom. Update this device, then try again.',
    'too_large': 'This file is larger than a saved game can be, so it was not opened.',
}


class CarryError(ValueError):
    """A file or card the engine refuses. `code` is one of REASONS; `text` is for the player; `detail`
    says what the check found, for a log."""

    def __init__(self, code, detail=''):
        self.code, self.text, self.detail = code, REASONS[code], detail
        super().__init__(f'{self.text} ({detail})' if detail else self.text)


def data():
    return json.loads(DATA.read_text(encoding='utf-8'))


# ---------------------------------------------------------------- dates

def _when(value=None):
    """A real date and time as UTC text, whole seconds. None means now, by this device's clock."""
    if value is None:
        value = datetime.now(timezone.utc)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise ValueError('a save date needs its time zone')
        return value.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if isinstance(value, str) and _WHEN.fullmatch(value):
        datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
        return value
    raise ValueError('a save date is a datetime with a time zone, or text like 2026-12-17T01:08:27Z')


# ---------------------------------------------------------------- what a save holds

def _parts(parts):
    limits = data()['limits']
    if not isinstance(parts, dict) or not parts:
        raise ValueError('a saved game has at least one part')
    if len(parts) > limits['max_parts']:
        raise ValueError(f'a saved game has at most {limits["max_parts"]} parts')
    total = 0
    for name, body in parts.items():
        if not isinstance(name, str) or not _NAME.fullmatch(name) or len(name) > limits['max_name_chars'] \
                or name == MANIFEST:
            raise ValueError(f'not a usable part name: {name!r}')
        if not isinstance(body, (bytes, bytearray)):
            raise ValueError(f'part {name} must be bytes')
        if len(body) > limits['max_part_bytes']:
            raise ValueError(f'part {name} is too large')
        total += len(body)
    if total > limits['max_total_bytes']:
        raise ValueError('the saved game is too large')
    if len({n.lower() for n in parts}) != len(parts):
        raise ValueError('two parts differ only by capital letters')
    return {n: bytes(parts[n]) for n in sorted(parts)}


def _meaning(name, body):
    """The bytes that say what a part holds. A gzipped part is read unpacked, because gzip writes the time
    of packing into its bytes: the same game saved twice must count as the same content."""
    if name.endswith('.gz'):
        try:
            limit = data()['limits']['max_part_bytes']
            with gzip.GzipFile(fileobj=io.BytesIO(body)) as f:
                out = f.read(limit + 1)
            if len(out) <= limit:
                return out
        except (OSError, EOFError):
            pass
    return body


def content_digest(parts):
    """One fingerprint of what a saved game holds. Two saves with the same fingerprint are the same game at
    the same point."""
    h = hashlib.sha256()
    for name, body in _parts(parts).items():
        h.update(name.encode() + b'\0' + hashlib.sha256(_meaning(name, body)).digest())
    return h.hexdigest()


def read_parts(folder_or_files):
    """Parts from files on disk: a folder (every file directly inside it) or a {name: path} map."""
    if isinstance(folder_or_files, dict):
        return {n: Path(p).read_bytes() for n, p in folder_or_files.items()}
    return {p.name: p.read_bytes() for p in sorted(Path(folder_or_files).iterdir()) if p.is_file()}


def write_parts(parts, folder):
    """Write unpacked parts into a folder. Returns {name: path}."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, body in _parts(parts).items():
        (folder / name).write_bytes(body)
        out[name] = str(folder / name)
    return out


# ---------------------------------------------------------------- the identity card

def _new_id():
    return uuid.uuid4().hex


def new_identity(now=None, device=''):
    """The card for a game that has none yet: a new game, or an older save meeting this for the first time.
    `device` is a name the player would recognise ('Ian's phone'); it is only ever shown, never compared.
    Stamp it before the first pack."""
    game = _new_id()
    return {'schema': IDENTITY_SCHEMA, 'playthrough_id': game, 'game_id': game, 'copy_id': _new_id(),
            'device': _label(device), 'created_at': _when(now), 'revision': 0, 'saved_at': None,
            'progress_seconds': None, 'content': None, 'history': [], 'second_save_of': None}


def _label(text):
    if not isinstance(text, str):
        raise ValueError('a device name is text')
    return ' '.join(text.split())[:80]


def check_identity(card):
    """Raise ValueError unless this is a well-formed card. Returns it."""
    if not isinstance(card, dict) or card.get('schema') != IDENTITY_SCHEMA:
        raise ValueError('not a saved-game identity card')
    for key in ('playthrough_id', 'game_id', 'copy_id'):
        if not isinstance(card.get(key), str) or not _ID.fullmatch(card[key]):
            raise ValueError(f'identity card: bad {key}')
    if type(card.get('revision')) is not int or card['revision'] < 0:
        raise ValueError('identity card: bad revision')
    for key in ('created_at', 'saved_at'):
        if card.get(key) is not None or key == 'created_at':
            _when(card.get(key))
    if card.get('content') is not None and not (isinstance(card['content'], str) and _SHA.fullmatch(card['content'])):
        raise ValueError('identity card: bad content fingerprint')
    if (card['revision'] == 0) != (card.get('content') is None) or (card.get('content') is None) != (card.get('saved_at') is None):
        raise ValueError('identity card: stamp is incomplete')
    p = card.get('progress_seconds')
    if p is not None and (type(p) is not int or p < 0):
        raise ValueError('identity card: bad progress')
    if not isinstance(card.get('history'), list) or any(not (isinstance(h, str) and _SHA.fullmatch(h)) for h in card['history']):
        raise ValueError('identity card: bad history')
    if not isinstance(card.get('device', ''), str):
        raise ValueError('identity card: bad device name')
    s = card.get('second_save_of')
    if s is not None and not (isinstance(s, dict) and isinstance(s.get('game_id'), str) and _ID.fullmatch(s['game_id'])):
        raise ValueError('identity card: bad second-save record')
    return card


def stamp(card, parts, saved_at=None, progress_seconds=None):
    """The card after a save. Call it at every save, or at least before packing, with the real date and time
    of the save (None: now, by this device's clock). `progress_seconds` is how far the game itself has run
    (its own clock), if the app knows it.

    Stamping the very same content again changes nothing: the save keeps its date. Returns a new card."""
    card = copy.deepcopy(check_identity(card))
    fingerprint = content_digest(parts)
    if progress_seconds is not None and (type(progress_seconds) is not int or progress_seconds < 0):
        raise ValueError('progress is a whole number of game seconds')
    if fingerprint == card['content']:
        return card
    if card['content'] is not None:
        keep = data()['limits']['history_kept']
        card['history'] = (card['history'] + [card['content']])[-keep:]
    card.update(content=fingerprint, saved_at=_when(saved_at), revision=card['revision'] + 1,
                progress_seconds=progress_seconds)
    return card


def received(card, device='', now=None):
    """The card for a copy that has just arrived on another device: the same game, a copy of its own."""
    card = copy.deepcopy(check_identity(card))
    card.update(copy_id=_new_id(), device=_label(device))
    return card


# ---------------------------------------------------------------- one checked file

def _seal(manifest):
    body = {k: v for k, v in manifest.items() if k != 'seal'}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def pack(parts, card, name='', kind='', edition='', packed_at=None):
    """One file (bytes) holding a saved game and its card. `parts` is {part name: bytes}: whatever the app
    keeps for the game (its record, the engine's game file). The card must be stamped for exactly these
    parts, so a card can never travel with a save it does not describe.

    `name` is the game's name as the player sees it, `kind` the kind of game ('living-rise', 'first-rise',
    ...), `edition` the WorldLoom edition that wrote it. All three are carried and shown, never judged."""
    parts = _parts(parts)
    card = copy.deepcopy(check_identity(card))
    if card['content'] is None:
        raise ValueError('stamp the identity card before packing')
    if card['content'] != content_digest(parts):
        raise ValueError('the identity card was stamped for a different save; stamp it again')
    for label, value in (('name', name), ('kind', kind), ('edition', edition)):
        if not isinstance(value, str) or len(value) > 200:
            raise ValueError(f'{label} is text of at most 200 characters')
    manifest = {'magic': MAGIC, 'schema': SCHEMA, 'format': FORMAT, 'name': name, 'kind': kind, 'edition': edition,
                'packed_at': _when(packed_at), 'identity': card,
                'parts': [{'name': n, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()} for n, b in parts.items()]}
    manifest['seal'] = _seal(manifest)
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr(zipfile.ZipInfo(MANIFEST, _FIXED_DATE), json.dumps(manifest, sort_keys=True, indent=1),
                   compress_type=zipfile.ZIP_DEFLATED)
        for n, b in parts.items():
            # a part that is already gzipped is stored as it is; packing it twice gains nothing
            z.writestr(zipfile.ZipInfo(PART_FOLDER + n, _FIXED_DATE), b,
                       compress_type=zipfile.ZIP_STORED if n.endswith('.gz') else zipfile.ZIP_DEFLATED)
    return out.getvalue()


def _open(blob):
    limits = data()['limits']
    if not isinstance(blob, (bytes, bytearray)):
        raise CarryError('foreign', 'not bytes')
    if len(blob) > limits['max_total_bytes'] + 1048576:
        raise CarryError('too_large', f'{len(blob)} bytes')
    try:
        z = zipfile.ZipFile(io.BytesIO(bytes(blob)))
    except zipfile.BadZipFile as e:
        raise CarryError('foreign', f'not a packed file: {e}')
    except Exception as e:  # a damaged byte can make the packing look like anything; none of it is trusted
        raise CarryError('damaged', f'packing unreadable: {type(e).__name__}: {e}')
    names = z.namelist()
    if MANIFEST not in names:
        raise CarryError('foreign', 'no manifest')
    if names.count(MANIFEST) != 1:
        raise CarryError('damaged', 'more than one manifest')
    if z.getinfo(MANIFEST).file_size > 4 * 1048576:
        raise CarryError('too_large', 'manifest')
    try:
        manifest = json.loads(z.read(MANIFEST).decode('utf-8'))
    except Exception as e:
        raise CarryError('damaged', f'manifest unreadable: {type(e).__name__}: {e}')
    if not isinstance(manifest, dict) or manifest.get('magic') != MAGIC:
        raise CarryError('foreign', 'not marked as a WorldLoom saved game')
    if type(manifest.get('format')) is not int or manifest['format'] < 1:
        raise CarryError('damaged', 'no format number')
    if manifest['format'] > FORMAT:
        raise CarryError('too_new', f'format {manifest["format"]}, this engine reads {FORMAT}')
    if manifest.get('schema') != SCHEMA:
        raise CarryError('damaged', 'unknown schema')
    if manifest.get('seal') != _seal(manifest):
        raise CarryError('damaged', 'the manifest does not match its seal')
    try:
        check_identity(manifest.get('identity'))
        listed = manifest['parts']
        want = _parts({p['name']: b'' for p in listed})
        if len(want) != len(listed) or any(type(p['bytes']) is not int or p['bytes'] < 0 or not _SHA.fullmatch(p['sha256'])
                                           for p in listed):
            raise ValueError('bad part list')
        for key in ('name', 'kind', 'edition'):
            if not isinstance(manifest.get(key), str):
                raise ValueError(f'bad {key}')
        _when(manifest.get('packed_at'))
    except (ValueError, KeyError, TypeError) as e:
        raise CarryError('damaged', f'manifest: {e}')
    if sorted(names) != sorted([MANIFEST] + [PART_FOLDER + p['name'] for p in listed]):
        raise CarryError('damaged', 'the file holds parts its manifest does not list, or lacks some')
    if any(p['bytes'] > limits['max_part_bytes'] for p in listed) or sum(p['bytes'] for p in listed) > limits['max_total_bytes']:
        raise CarryError('too_large', 'parts')
    for p in listed:
        if z.getinfo(PART_FOLDER + p['name']).file_size != p['bytes']:
            raise CarryError('damaged', f'part {p["name"]} has the wrong size')
    return z, manifest


def _summary(manifest):
    return {'schema': SCHEMA, 'name': manifest['name'], 'kind': manifest['kind'], 'edition': manifest['edition'],
            'packed_at': manifest['packed_at'], 'identity': copy.deepcopy(manifest['identity']),
            'parts': [{'name': p['name'], 'bytes': p['bytes']} for p in manifest['parts']]}


def unpack(blob):
    """Check a packed file completely and take it apart. Returns (summary, parts); the summary holds the
    identity card. Raises CarryError (foreign, damaged, too_new, too_large) and unpacks nothing if any byte
    is not what the file says it should be."""
    z, manifest = _open(blob)
    parts = {}
    for p in manifest['parts']:
        try:
            with z.open(PART_FOLDER + p['name']) as f:
                body = f.read(p['bytes'] + 1)
        except Exception as e:
            raise CarryError('damaged', f'part {p["name"]} unreadable: {type(e).__name__}: {e}')
        if len(body) != p['bytes'] or hashlib.sha256(body).hexdigest() != p['sha256']:
            raise CarryError('damaged', f'part {p["name"]} does not match its check')
        parts[p['name']] = body
    if content_digest(parts) != manifest['identity']['content']:
        raise CarryError('damaged', 'the identity card does not describe this save')
    return _summary(manifest), parts


def inspect(blob):
    """The summary of a packed file after the same complete check as `unpack`, without keeping the parts.
    Use it to list a file or to compare it before deciding to take it."""
    return unpack(blob)[0]


def pack_file(path, parts, card, **about):
    blob = pack(parts, card, **about)
    Path(path).write_bytes(blob)
    return len(blob)


def unpack_file(path):
    limit = data()['limits']['max_total_bytes'] + 1048576
    p = Path(path)
    if p.stat().st_size > limit:
        raise CarryError('too_large', f'{p.stat().st_size} bytes')
    return unpack(p.read_bytes())


# ---------------------------------------------------------------- two copies of one game

SAME, AHEAD, BEHIND, DIFFERENT_PATHS, DIFFERENT_GAMES = 'same', 'ahead', 'behind', 'different-paths', 'different-games'


def _newer(mine, theirs, by):
    """'mine' or 'theirs' by the rule, and what decided it."""
    if by == 'progress' and mine['progress_seconds'] is not None and theirs['progress_seconds'] is not None \
            and mine['progress_seconds'] != theirs['progress_seconds']:
        return ('mine' if mine['progress_seconds'] > theirs['progress_seconds'] else 'theirs'), 'progress'
    if mine['saved_at'] != theirs['saved_at']:
        return ('mine' if mine['saved_at'] > theirs['saved_at'] else 'theirs'), 'saved_at'
    if mine['revision'] != theirs['revision']:  # saved in the same second: the one saved more often
        return ('mine' if mine['revision'] > theirs['revision'] else 'theirs'), 'revision'
    return ('mine' if mine['content'] > theirs['content'] else 'theirs'), 'fingerprint'  # any fixed order


def compare(mine, theirs):
    """Tell two stamped cards apart. `mine` is the copy on this device, `theirs` the one that arrived.

    Returns relation (same, ahead, behind, different-paths, different-games: `mine` is ahead or behind),
    take ('mine', 'theirs' or None when there is nothing to choose), offer_second_save (the copy not taken
    holds play the other lacks, so the player is offered it as a second save), decided_by, and reason in
    plain words. Nothing is changed: the app acts on the answer."""
    mine, theirs = check_identity(mine), check_identity(theirs)
    if mine['content'] is None or theirs['content'] is None:
        raise ValueError('stamp both identity cards before comparing')
    rules = data()['clash']
    out = {'schema': SCHEMA, 'relation': None, 'take': None, 'offer_second_save': False, 'decided_by': None,
           'reason': '', 'mine': _brief(mine), 'theirs': _brief(theirs)}
    if mine['game_id'] != theirs['game_id']:
        related = mine['playthrough_id'] == theirs['playthrough_id']
        out.update(relation=DIFFERENT_GAMES, decided_by='identity',
                   reason='These are two saves of one playthrough that follow different paths; both are kept.' if related
                   else 'These are different games; both are kept.')
        return out
    if mine['content'] == theirs['content']:
        out.update(relation=SAME, decided_by='fingerprint', reason='Both devices hold the same save.')
        return out
    if theirs['content'] in mine['history']:
        relation = AHEAD
    elif mine['content'] in theirs['history']:
        relation = BEHIND
    else:
        relation = DIFFERENT_PATHS
    out['relation'] = relation
    if relation != DIFFERENT_PATHS and rules['continued_copy_is_taken']:
        out.update(take='mine' if relation == AHEAD else 'theirs', decided_by='continuation',
                   reason='One copy is the other played further, so nothing is lost by taking it.')
        return out
    take, by = _newer(mine, theirs, rules['newest_by'])
    out.update(take=take, decided_by=by)
    loser_is_earlier_point = (relation == AHEAD and take == 'mine') or (relation == BEHIND and take == 'theirs')
    out['offer_second_save'] = not loser_is_earlier_point
    words = {'saved_at': 'was saved most recently', 'progress': 'is furthest along in the game',
             'revision': 'was saved at the same moment but more often',
             'fingerprint': 'was saved at the same moment (the choice between them is arbitrary but always the same)'}[by]
    which = 'The copy on this device' if take == 'mine' else 'The copy that arrived'
    out['reason'] = f'{which} {words}, so it becomes the game.' + (
        ' The other copy can be kept as a second save.' if out['offer_second_save'] else '')
    return out


def _brief(card):
    return {k: card.get(k) for k in ('copy_id', 'device', 'saved_at', 'revision', 'progress_seconds')}


def second_save(card, existing_second_saves=0, device=None):
    """The card for a copy kept as a second save: a game of its own in the same playthrough, so it never
    clashes with the game it parted from. `existing_second_saves` is how many second saves this playthrough
    already has on the account; at the limit in data/save_carry.json this returns None and the app must ask
    the player which to replace, or to let this copy go. The save's own date and content are kept."""
    card = copy.deepcopy(check_identity(card))
    if card['content'] is None:
        raise ValueError('stamp the identity card first')
    if type(existing_second_saves) is not int or existing_second_saves < 0:
        raise ValueError('existing_second_saves is a count')
    limit = data()['clash']['second_saves_per_playthrough']
    if limit is not None and existing_second_saves >= limit:
        return None
    card['second_save_of'] = {'game_id': card['game_id'], 'copy_id': card['copy_id'], 'revision': card['revision'],
                              'content': card['content']}
    card.update(game_id=_new_id(), copy_id=_new_id())
    if device is not None:
        card['device'] = _label(device)
    return card


def second_save_limit():
    return data()['clash']['second_saves_per_playthrough']
