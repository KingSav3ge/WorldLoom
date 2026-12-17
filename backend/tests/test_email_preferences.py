import re

from email_preferences import (
    append_unsubscribe_token,
    hash_unsubscribe_token,
    issue_unsubscribe_token,
    revoke_unsubscribe_tokens,
    unsubscribe_lookup,
)


def test_issued_token_is_random_and_only_digest_is_persisted():
    token, digest = issue_unsubscribe_token()
    assert len(token) >= 40
    assert digest == hash_unsubscribe_token(token)
    assert token != digest
    assert re.fullmatch(r"[0-9a-f]{64}", digest)


def test_hash_is_deterministic_for_link_lookup():
    token = "test-unsubscribe-token"
    assert hash_unsubscribe_token(token) == hash_unsubscribe_token(token)
    assert hash_unsubscribe_token(token) != hash_unsubscribe_token("different-token")


def test_unsubscribe_lookup_supports_legacy_and_multi_token_records():
    query = unsubscribe_lookup("digest")
    assert query == {"$or": [
        {"unsubscribe_token_hashes": "digest"},
        {"unsubscribe_token_hash": "digest"},
    ]}


def test_new_mailout_appends_without_replacing_previous_tokens():
    assert append_unsubscribe_token("digest") == {
        "$addToSet": {"unsubscribe_token_hashes": "digest"}
    }


def test_unsubscribe_revokes_all_issued_tokens():
    assert revoke_unsubscribe_tokens() == {
        "$set": {"devlog_updates": False, "unsubscribe_token_hashes": []},
        "$unset": {"unsubscribe_token_hash": ""},
    }


class FakeUpdateResult:
    def __init__(self, matched_count):
        self.matched_count = matched_count


class FakeCollection:
    def __init__(self, matched_count=1):
        self.matched_count = matched_count
        self.calls = []

    async def update_one(self, query, update):
        self.calls.append((query, update))
        return FakeUpdateResult(self.matched_count)


def test_existing_member_only_opts_in_on_affirmative_request():
    import asyncio
    from email_preferences import update_existing_opt_in

    collection = FakeCollection()
    asyncio.run(update_existing_opt_in(collection, "member@example.com", False))
    assert collection.calls == []

    asyncio.run(update_existing_opt_in(collection, "member@example.com", True))
    assert collection.calls == [(
        {"email": "member@example.com"},
        {"$set": {"devlog_updates": True}},
    )]


def test_unsubscribe_applies_revocation_for_valid_token():
    import asyncio
    from email_preferences import apply_unsubscribe

    collection = FakeCollection(matched_count=1)
    assert asyncio.run(apply_unsubscribe(collection, "valid-token")) is True
    query, update = collection.calls[0]
    assert query == unsubscribe_lookup(hash_unsubscribe_token("valid-token"))
    assert update == revoke_unsubscribe_tokens()


def test_unsubscribe_rejects_empty_or_unknown_token():
    import asyncio
    from email_preferences import apply_unsubscribe

    empty_collection = FakeCollection()
    assert asyncio.run(apply_unsubscribe(empty_collection, "")) is False
    assert empty_collection.calls == []

    unknown_collection = FakeCollection(matched_count=0)
    assert asyncio.run(apply_unsubscribe(unknown_collection, "unknown-token")) is False
