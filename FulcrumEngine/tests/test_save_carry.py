"""Carrying a saved game between devices (runtime/save_carry.py, fulcrum-carry-1)."""
import _engine_path  # noqa: F401
import gzip
import io
import json
import os
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone

import rise_world as R
import save_carry as C

T1, T2, T3, T4 = ('2026-12-17T10:00:00Z', '2026-12-17T11:00:00Z', '2026-12-17T12:00:00Z', '2026-12-17T13:00:00Z')


def gz(text):
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode='wb') as f:
        f.write(text.encode())
    return out.getvalue()


def save(text):
    return {'record.json': json.dumps({'name': 'Aldith', 'log': text}).encode(), 'game.json.gz': gz(text)}


class Identity(unittest.TestCase):
    def test_new_card_and_stamp(self):
        card = C.new_identity(now=T1, device="  Ian's   phone ")
        self.assertEqual(card['playthrough_id'], card['game_id'])
        self.assertNotEqual(card['game_id'], card['copy_id'])
        self.assertEqual((card['revision'], card['saved_at'], card['content'], card['device']), (0, None, None, "Ian's phone"))
        a = C.stamp(card, save('one'), saved_at=T1, progress_seconds=3600)
        self.assertEqual((a['revision'], a['saved_at'], a['progress_seconds'], a['history']), (1, T1, 3600, []))
        self.assertEqual(card['revision'], 0, 'stamp returns a new card')
        b = C.stamp(a, save('two'), saved_at=T2)
        self.assertEqual((b['revision'], b['saved_at'], b['history']), (2, T2, [a['content']]))

    def test_same_content_keeps_its_date(self):
        a = C.stamp(C.new_identity(now=T1), save('one'), saved_at=T1)
        self.assertEqual(C.stamp(a, save('one'), saved_at=T3), a)

    def test_gzip_time_does_not_change_the_fingerprint(self):
        one, two = save('one'), save('one')
        out = io.BytesIO()
        with gzip.GzipFile(fileobj=out, mode='wb', mtime=12345) as f:
            f.write(b'one')
        two['game.json.gz'] = out.getvalue()
        self.assertNotEqual(one['game.json.gz'], two['game.json.gz'])
        self.assertEqual(C.content_digest(one), C.content_digest(two))
        self.assertNotEqual(C.content_digest(one), C.content_digest(save('two')))

    def test_dates(self):
        halifax = datetime(2026, 12, 16, 21, 2, 0, tzinfo=timezone.utc).astimezone()
        self.assertEqual(C.stamp(C.new_identity(now=T1), save('x'), saved_at=halifax)['saved_at'], '2026-12-16T21:02:00Z')
        for bad in (datetime(2026, 1, 1), '2026-12-17 10:00', '2026-13-40T10:00:00Z', 5):
            with self.assertRaises(ValueError):
                C.stamp(C.new_identity(now=T1), save('x'), saved_at=bad)
        self.assertRegex(C.new_identity()['created_at'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')

    def test_history_is_bounded(self):
        keep = C.data()['limits']['history_kept']
        card = C.new_identity(now=T1)
        for i in range(keep + 5):
            card = C.stamp(card, save(str(i)), saved_at=T1)
        self.assertEqual(len(card['history']), keep)
        self.assertEqual(card['revision'], keep + 5)

    def test_bad_cards_and_parts(self):
        good = C.stamp(C.new_identity(now=T1), save('one'), saved_at=T1)
        for change in ({'schema': 'x'}, {'game_id': 'ABC'}, {'revision': -1}, {'revision': True}, {'saved_at': 'soon'},
                       {'content': 'zz'}, {'history': ['q']}, {'progress_seconds': -4}, {'content': None},
                       {'second_save_of': {'game_id': 5}}):
            with self.assertRaises(ValueError, msg=change):
                C.check_identity({**good, **change})
        for parts in ({}, {'../x': b''}, {'a/b': b''}, {'manifest.json': b''}, {'a': 'text'}, {'A': b'', 'a': b''}, {'.hidden': b''}):
            with self.assertRaises(ValueError, msg=parts):
                C.content_digest(parts)


class Packing(unittest.TestCase):
    def setUp(self):
        self.parts = save('the game so far')
        self.card = C.stamp(C.new_identity(now=T1, device='computer'), self.parts, saved_at=T2, progress_seconds=86400)
        self.blob = C.pack(self.parts, self.card, name='Aldith of the Reach', kind='living-rise', edition='4.1.0', packed_at=T3)

    def test_round_trip_loses_nothing(self):
        summary, parts = C.unpack(self.blob)
        self.assertEqual(parts, self.parts)
        self.assertEqual(summary['identity'], self.card)
        self.assertEqual((summary['name'], summary['kind'], summary['edition'], summary['packed_at'], summary['schema']),
                         ('Aldith of the Reach', 'living-rise', '4.1.0', T3, C.SCHEMA))
        self.assertEqual([p['name'] for p in summary['parts']], sorted(self.parts))
        self.assertEqual(C.inspect(self.blob), summary)

    def test_same_save_packs_to_the_same_bytes(self):
        again = C.pack(self.parts, self.card, name='Aldith of the Reach', kind='living-rise', edition='4.1.0', packed_at=T3)
        self.assertEqual(again, self.blob)

    def test_card_must_describe_the_save(self):
        with self.assertRaises(ValueError):
            C.pack(save('another'), self.card)
        with self.assertRaises(ValueError):
            C.pack(self.parts, C.new_identity(now=T1))

    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            src = C.write_parts(self.parts, os.path.join(d, 'src'))
            self.assertEqual(C.read_parts(os.path.join(d, 'src')), self.parts)
            self.assertEqual(C.read_parts(src), self.parts)
            path = os.path.join(d, 'game' + C.SUGGESTED_EXTENSION)
            self.assertEqual(C.pack_file(path, self.parts, self.card, name='A'), os.path.getsize(path))
            self.assertEqual(C.unpack_file(path)[1], self.parts)

    def test_every_damaged_byte_is_refused(self):
        """Flip every byte in turn: the file is never accepted with other content."""
        blob = bytearray(self.blob)
        spots = range(len(blob))
        refused = 0
        for i in spots:
            bad = bytearray(blob)
            bad[i] ^= 0x55
            try:
                summary, parts = C.unpack(bytes(bad))
            except C.CarryError as e:
                self.assertIn(e.code, C.REASONS)
                self.assertEqual(e.text, C.REASONS[e.code])
                refused += 1
            else:  # a byte the zip format does not use (a spare header field): the save itself must be whole
                self.assertEqual(parts, self.parts, i)
                self.assertEqual(summary['identity'], self.card, i)
        self.assertGreater(refused, len(spots) * 3 // 4)
        self.refused = (refused, len(spots))

    def test_cut_short_is_refused(self):
        for n in (0, 10, len(self.blob) // 2, len(self.blob) - 1):
            with self.assertRaises(C.CarryError):
                C.unpack(self.blob[:n])

    def test_foreign_files(self):
        other = io.BytesIO()
        with zipfile.ZipFile(other, 'w') as z:
            z.writestr('holiday.txt', 'sand')
        marked = io.BytesIO()
        with zipfile.ZipFile(marked, 'w') as z:
            z.writestr('manifest.json', json.dumps({'magic': 'Some other game'}))
        for blob in (b'', b'hello', b'PK\x03\x04 not really', other.getvalue(), marked.getvalue(), 'text', None):
            with self.assertRaises(C.CarryError) as c:
                C.unpack(blob)
            self.assertEqual(c.exception.code, 'foreign', blob)

    def _rewrite(self, change, extra=None, reseal=True):
        z = zipfile.ZipFile(io.BytesIO(self.blob))
        manifest = json.loads(z.read('manifest.json'))
        change(manifest)
        if reseal:
            manifest['seal'] = C._seal(manifest)
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as o:
            o.writestr('manifest.json', json.dumps(manifest))
            for n in z.namelist():
                if n != 'manifest.json':
                    o.writestr(n, z.read(n))
            for n, b in (extra or {}).items():
                o.writestr(n, b)
        return out.getvalue()

    def test_newer_format_is_refused_plainly(self):
        with self.assertRaises(C.CarryError) as c:
            C.unpack(self._rewrite(lambda m: m.update(format=C.FORMAT + 1)))
        self.assertEqual(c.exception.code, 'too_new')
        self.assertIn('Update', c.exception.text)

    def test_tampering_that_reseals_is_still_caught_by_the_parts(self):
        def other_card(m):
            m['identity']['content'] = 'a' * 64
        cases = {
            'changed name without reseal': self._rewrite(lambda m: m.update(name='Other'), reseal=False),
            'card for another save': self._rewrite(other_card),
            'extra file': self._rewrite(lambda m: None, extra={'parts/extra.bin': b'x'}),
            'stray file': self._rewrite(lambda m: None, extra={'readme.txt': b'x'}),
            'wrong part check': self._rewrite(lambda m: m['parts'][0].update(sha256='b' * 64)),
            'wrong size': self._rewrite(lambda m: m['parts'][0].update(bytes=3)),
            'path escape': self._rewrite(lambda m: m['parts'][0].update(name='../../evil')),
            'missing part': self._rewrite(lambda m: m['parts'].pop()),
            'huge claim': self._rewrite(lambda m: m['parts'][0].update(bytes=10 ** 12)),
        }
        for what, blob in cases.items():
            with self.assertRaises(C.CarryError, msg=what) as c:
                C.unpack(blob)
            self.assertIn(c.exception.code, ('damaged', 'too_large'), what)


class TwoCopies(unittest.TestCase):
    """Computer and phone. The phone receives the game at T1, then both may play on."""

    def setUp(self):
        self.base = C.stamp(C.new_identity(now=T1, device='computer'), save('day 1'), saved_at=T1, progress_seconds=100)
        self.phone = C.received(self.base, device='phone')

    def test_received_copy(self):
        self.assertEqual(self.phone['game_id'], self.base['game_id'])
        self.assertNotEqual(self.phone['copy_id'], self.base['copy_id'])
        r = C.compare(self.base, self.phone)
        self.assertEqual((r['relation'], r['take'], r['offer_second_save']), ('same', None, False))

    def test_one_played_further_is_taken_without_an_offer(self):
        further = C.stamp(self.base, save('day 2'), saved_at=T2, progress_seconds=200)
        r = C.compare(self.phone, further)
        self.assertEqual((r['relation'], r['take'], r['offer_second_save'], r['decided_by']),
                         ('behind', 'theirs', False, 'continuation'))
        r = C.compare(further, self.phone)
        self.assertEqual((r['relation'], r['take'], r['offer_second_save']), ('ahead', 'mine', False))

    def test_further_copy_is_taken_even_when_a_clock_is_wrong(self):
        further = C.stamp(self.base, save('day 2'), saved_at='2020-01-01T00:00:00Z')  # a device with a wrong clock
        r = C.compare(self.phone, further)
        self.assertEqual((r['take'], r['offer_second_save']), ('theirs', False))

    def test_clash_newest_dated_save_wins_and_the_other_is_offered(self):
        computer = C.stamp(self.base, save('computer to day 40'), saved_at=T2, progress_seconds=4000)
        phone = C.stamp(self.phone, save('phone to day 15'), saved_at=T3, progress_seconds=1500)
        r = C.compare(computer, phone)
        self.assertEqual((r['relation'], r['take'], r['offer_second_save'], r['decided_by']),
                         ('different-paths', 'theirs', True, 'saved_at'))
        self.assertIn('saved most recently', r['reason'])
        self.assertIn('second save', r['reason'])
        r2 = C.compare(phone, computer)  # the same answer whichever device asks
        self.assertEqual((r2['relation'], r2['take'], r2['offer_second_save']), ('different-paths', 'mine', True))
        self.assertEqual(r2['mine']['device'], 'phone')

    def test_same_second_has_one_fixed_answer(self):
        a = C.stamp(self.base, save('a'), saved_at=T2)
        b = C.stamp(self.phone, save('b'), saved_at=T2)
        b2 = C.stamp(b, save('b2'), saved_at=T2)
        self.assertEqual(C.compare(a, b2)['take'], 'theirs')
        self.assertEqual(C.compare(a, b2)['decided_by'], 'revision')
        one, other = C.compare(a, b), C.compare(b, a)
        self.assertEqual(one['decided_by'], 'fingerprint')
        self.assertEqual({one['take'], other['take']}, {'mine', 'theirs'})

    def test_different_games(self):
        other = C.stamp(C.new_identity(now=T1), save('another game'), saved_at=T4)
        r = C.compare(self.base, other)
        self.assertEqual((r['relation'], r['take'], r['offer_second_save']), ('different-games', None, False))

    def test_unstamped_cards_cannot_be_compared(self):
        with self.assertRaises(ValueError):
            C.compare(self.base, C.new_identity(now=T1))

    def test_second_save_is_a_game_of_its_own_in_the_same_playthrough(self):
        computer = C.stamp(self.base, save('computer'), saved_at=T2)
        phone = C.stamp(self.phone, save('phone'), saved_at=T3)
        kept = C.second_save(computer, existing_second_saves=0)
        self.assertEqual(kept['playthrough_id'], computer['playthrough_id'])
        self.assertNotEqual(kept['game_id'], computer['game_id'])
        self.assertEqual((kept['content'], kept['saved_at'], kept['revision']), (computer['content'], T2, computer['revision']))
        self.assertEqual(kept['second_save_of']['game_id'], computer['game_id'])
        r = C.compare(phone, kept)
        self.assertEqual(r['relation'], 'different-games')
        self.assertIn('one playthrough', r['reason'])
        # it packs and plays on like any game
        blob = C.pack(save('computer'), kept, name='Aldith (other path)')
        self.assertEqual(C.unpack(blob)[0]['identity'], kept)
        self.assertEqual(C.stamp(kept, save('computer, later'), saved_at=T4)['revision'], kept['revision'] + 1)

    def test_second_save_limit_comes_from_the_data_file(self):
        limit = C.second_save_limit()
        card = C.stamp(self.base, save('x'), saved_at=T2)
        if limit is None:
            self.assertIsNotNone(C.second_save(card, existing_second_saves=1000))
        else:
            self.assertIsNotNone(C.second_save(card, existing_second_saves=limit - 1))
            self.assertIsNone(C.second_save(card, existing_second_saves=limit))

    def test_forgotten_common_point_is_treated_as_a_clash(self):
        keep = C.data()['limits']['history_kept']
        far = self.base
        for i in range(keep + 2):
            far = C.stamp(far, save(f'far {i}'), saved_at=T2)
        r = C.compare(self.phone, far)
        self.assertEqual((r['relation'], r['take'], r['offer_second_save']), ('different-paths', 'theirs', True))


class LivingRiseGame(unittest.TestCase):
    def test_a_living_rise_game_crosses_devices_and_plays_on_identically(self):
        options = {'founder_name': 'Aldith', 'company': 'solo', 'city_people': 0, 'seed': 'carry-test'}
        game = R.new_game(options)
        R.command(game, 'c1', 'wait', hours=3)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'g.json.gz')
            R.save(game, path)
            parts = {**C.read_parts({'game.json.gz': path}),
                     'record.json': json.dumps({'name': 'Aldith', 'log': game['log']}).encode()}
            card = C.stamp(C.new_identity(device='computer'), parts, progress_seconds=R.clock_now(game)['elapsed_seconds'])
            blob = C.pack(parts, card, name='Aldith', kind='living-rise')
            # the other device
            summary, got = C.unpack(blob)
            C.write_parts(got, os.path.join(d, 'phone'))
            there = R.load(os.path.join(d, 'phone', 'game.json.gz'))
            phone_card = C.received(summary['identity'], device='phone')
        self.assertEqual(R._digest(there), R._digest(game))
        self.assertEqual(there['log'], game['log'])
        a = R.command(game, 'c2', 'wait', hours=2)
        b = R.command(there, 'c2', 'wait', hours=2)
        self.assertEqual(a['digest'], b['digest'])
        self.assertEqual(C.compare(card, phone_card)['relation'], 'same')


if __name__ == '__main__':
    unittest.main()
