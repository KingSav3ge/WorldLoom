"""Prewritten replies (rise-replies-1): Elin and Oren show they heard the player.

The user's rule, 15 December 2026: "For now, the prewritten responses will speak for Oren and Elin".
See runtime/replies.py and data/replies.json. Opt-in; a game without the profile is unchanged.
"""
import _engine_path  # noqa: F401  (puts FulcrumEngine/runtime on the import path)
import json
import unittest

import communication_contract as communication
import household_view
import replies
from core_world import CoreWorld
from runtime_contracts import WorldScope
from settlement_setup import initialize, preview
from test_needs_relief import choices


def world(**overrides):
    c = choices(needs_profile='rise-needs-3', permission='seek', company='sibling', **overrides)
    return initialize(c, preview(c)['review_digest'], 'replies-fixture')


def speak(w, key, to, words='Good morning to you.'):
    request = communication.prepare(w, request_id=key, actor='founder', recipient=to, channel_id='commons-local',
        command='speak', details={}, intention=words, source_ref='explicit-player-speech',
        branch_id='branch-1', restore_id='restore-1')
    scope = WorldScope(w.s['campaign_id'], 'branch-1', 'restore-1', w.checksum())
    return communication.execute(w, request, current_scope=scope, persist=lambda *_: None, explicitly_accepted=True)


class RepliesTests(unittest.TestCase):
    def test_without_the_profile_nothing_changes_and_nobody_answers(self):
        c = choices(needs_profile='rise-needs-3')
        self.assertNotIn('reply_setup', preview(c))
        w = world()
        self.assertNotIn('reply_rules', w.s)
        result = speak(w, 's1', 'elin')
        self.assertNotIn('reply', result)
        self.assertNotIn('reply:s1', w.s['settlement_receipts']['founder'])
        with self.assertRaises(ValueError):
            preview(choices(reply_profile='rise-replies-0'))

    def test_the_profile_is_reviewed_and_copied_into_the_save(self):
        c = choices(reply_profile=replies.PROFILE)
        review = preview(c)
        self.assertEqual(review['reply_setup']['id'], 'rise-replies-1')
        self.assertNotEqual(review['review_digest'], preview(choices())['review_digest'])
        w = world(reply_profile=replies.PROFILE)
        self.assertEqual(w.s['reply_rules'], replies.rules())
        self.assertEqual(set(w.s['reply_rules']['lines']), {'elin', 'oren'})

    def test_elin_and_oren_answer_with_one_of_their_own_prewritten_lines(self):
        w = world(reply_profile=replies.PROFILE, clock_profile='clock-1')
        for key, who in (('s1', 'elin'), ('s2', 'oren')):
            result = speak(w, key, who)
            own = [line['text'] for line in w.s['reply_rules']['lines'][who]]
            self.assertIn(result['reply']['text'], own)
            self.assertEqual(result['reply']['speaker'], who)
            self.assertEqual(result['reply']['speaker_name'], w.s['actors'][who]['name'])
            receipt = next(r for r in household_view.settlement_receipts(w.s, 'founder') if r['id'] == result['reply']['receipt_id'])
            self.assertEqual(receipt['text'], result['reply']['text'])
            self.assertEqual([(l['speaker'], l['kind']) for l in receipt['lines']], [(who, 'deed')])
            self.assertEqual(receipt['clock']['text'], '06:00')

    def test_a_reply_is_words_only_it_moves_nothing_and_takes_no_time_of_its_own(self):
        plain, answering = world(clock_profile='clock-1'), world(clock_profile='clock-1', reply_profile=replies.PROFILE)
        for w in (plain, answering):
            speak(w, 's1', 'elin', 'May I have relief grain and the founding grant?')
        self.assertEqual(answering.s['stocks'], plain.s['stocks'])
        self.assertEqual(answering.s['grants'], plain.s['grants'])
        self.assertEqual(answering.s['elapsed_time'], plain.s['elapsed_time'], 'only the speaker\'s words are timed')
        self.assertEqual(answering.s['needs'], plain.s['needs'])

    def test_the_same_request_gives_the_same_line_and_a_save_keeps_it(self):
        first, second = world(reply_profile=replies.PROFILE), world(reply_profile=replies.PROFILE)
        self.assertEqual(speak(first, 's1', 'oren')['reply'], speak(second, 's1', 'oren')['reply'])
        loaded = CoreWorld.load(json.loads(json.dumps(first.save())))
        self.assertEqual(loaded.checksum(), first.checksum())
        self.assertEqual(household_view.settlement_receipts(loaded.s, 'founder'), household_view.settlement_receipts(first.s, 'founder'))

    def test_every_line_can_be_drawn_and_the_draw_is_recorded(self):
        w = world(reply_profile=replies.PROFILE)
        seen = set()
        for i in range(40):
            speak(w, f's{i}', 'elin')
            stored = w.s['communication_results'][f's{i}']['reply']
            self.assertTrue(0 <= stored['draw'] < 10000 and stored['profile'] == 'rise-replies-1')
            seen.add(stored['line'])
        self.assertEqual(seen, {0, 1, 2})

    # ---- rise-replies-2: heard you, an answer by topic, and what to ask (the user, 15 December 2026: "A + B + C")

    def test_the_combined_reply_has_a_heard_line_a_topic_line_and_a_pointer(self):
        w = world(reply_profile='rise-replies-2', clock_profile='clock-1')
        rules = w.s['reply_rules']
        result = speak(w, 's1', 'elin', 'May I settle at the clearing?')
        parts = result['reply']['parts']
        self.assertEqual([p['kind'] for p in parts], ['heard', 'topic', 'pointer'])
        self.assertIn(parts[0]['text'], [line['text'] for line in rules['lines']['elin']])
        self.assertEqual((parts[1]['topic'], parts[1]['text']), ('grant', rules['topic_lines']['elin']['grant']))
        self.assertEqual((parts[2]['pointer'], parts[2]['text']), ('ask_grant', rules['pointers']['elin']['ask_grant']))
        self.assertEqual(result['reply']['text'], ' '.join(p['text'] for p in parts))
        receipt = next(r for r in household_view.settlement_receipts(w.s, 'founder') if r['id'] == 'reply:s1')
        self.assertEqual(receipt['text'], result['reply']['text'])
        self.assertEqual([(l['speaker'], l['kind']) for l in receipt['lines']],
                         [('elin', 'deed'), ('elin', 'reported'), (None, 'narration')])

    def test_no_topic_spotted_gives_no_topic_line_and_whole_words_only(self):
        w = world(reply_profile='rise-replies-2')
        self.assertEqual([p['kind'] for p in speak(w, 's1', 'oren', 'Good morning to you.')['reply']['parts']], ['heard'])
        self.assertIsNone(replies.topic_of(w.s['reply_rules'], 'A workshop of pathfinders, comely and landed.'))
        self.assertEqual(replies.topic_of(w.s['reply_rules'], 'Is there WORK? And food?'), 'food', 'the first topic in the order')
        self.assertEqual(replies.topic_of(w.s['reply_rules'], 'How is the repair?'), 'repair')

    def test_each_person_answers_each_topic_in_their_own_line(self):
        w = world(reply_profile='rise-replies-2')
        rules = w.s['reply_rules']
        self.assertEqual(len(rules['topics']), 6)
        for i, topic in enumerate(rules['topic_order']):
            for who in ('elin', 'oren'):
                parts = speak(w, f'{who}-{i}', who, 'Tell me of the ' + rules['topics'][topic][0])['reply']['parts']
                self.assertEqual(parts[1], {'kind': 'topic', 'topic': topic, 'text': rules['topic_lines'][who][topic]})
                self.assertTrue(parts[1]['text'].startswith(w.s['actors'][who]['name'].split()[-1] + ' says'))

    def test_the_pointer_follows_what_the_person_can_do_now(self):
        from settlement_runtime import execute
        from test_needs_relief import _NeedsHelpers
        helper = _NeedsHelpers()
        helper.fail = self.fail
        w = world(reply_profile='rise-replies-2')
        pointer = lambda who: replies.pointer_for(w.s, who)
        self.assertEqual((pointer('elin'), pointer('oren')), ('ask_grant', None))
        helper.act(w, 'request_grant')
        self.assertEqual(pointer('elin'), 'accept_grant')
        helper.act(w, 'accept_grant')
        self.assertIsNone(pointer('elin'))
        helper.until_shortfall(w)
        self.assertEqual(pointer('elin'), 'ask_relief')
        helper.act(w, 'request_relief')
        self.assertEqual(pointer('elin'), 'owed_upkeep')
        for _ in range(60):
            if any(d['status'] == 'offered' for d in w.s['oren_deals'].values()): break
            helper.act(w, 'wait_hour')
        self.assertEqual(pointer('oren'), 'hear_offer')
        helper.act(w, 'inspect')
        helper.act(w, 'accept_deal')
        self.assertEqual(pointer('oren'), 'owed_work')
        self.assertEqual(speak(w, 's9', 'oren', 'Hello.')['reply']['parts'][-1]['pointer'], 'owed_work')

    def test_the_combined_reply_also_moves_nothing_and_takes_no_time(self):
        plain, answering = world(clock_profile='clock-1'), world(clock_profile='clock-1', reply_profile='rise-replies-2')
        for w in (plain, answering):
            speak(w, 's1', 'elin', 'Give me relief grain and the founding grant, and tell Oren to move.')
        for key in ('stocks', 'grants', 'elapsed_time', 'needs', 'migrations', 'relief_obligations', 'oren_deals'):
            self.assertEqual(answering.s[key], plain.s[key], key)

    def test_the_combined_reply_replays_and_survives_a_save(self):
        first, second = world(reply_profile='rise-replies-2'), world(reply_profile='rise-replies-2')
        self.assertEqual(speak(first, 's1', 'oren', 'How is the repair?')['reply'], speak(second, 's1', 'oren', 'How is the repair?')['reply'])
        loaded = CoreWorld.load(json.loads(json.dumps(first.save())))
        self.assertEqual(loaded.checksum(), first.checksum())
        first.s['communication_results']['s1']['reply']['parts'][1]['text'] = 'Oren says he will move tomorrow.'
        with self.assertRaises(AssertionError):
            replies.validate(first.s)

    def test_a_tampered_reply_fails_validation(self):
        w = world(reply_profile=replies.PROFILE)
        speak(w, 's1', 'elin')
        w.s['communication_results']['s1']['reply']['text'] = 'Elin grants you the whole valley.'
        with self.assertRaises(AssertionError):
            replies.validate(w.s)


if __name__ == '__main__':
    unittest.main()
