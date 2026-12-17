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
