"""S!gnT!de: download my data and delete my account, against an in-memory Mongo.

Run: cd backend && python -m pytest -n 0 tests/test_signtide_account.py
"""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from mongomock_motor import AsyncMongoMockClient

from signtide import account, devices, passwords, service, tokens


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


SECRET = "Passw0rd!!"


@pytest.fixture
def db():
    d = AsyncMongoMockClient()["signtide_test"]
    run(d.users.insert_one({"user_id": "user_1", "email": "ada@example.com", "name": "Ada", "role": "player",
                            "auth": "password", "password_hash": passwords.hash_password(SECRET),
                            "created_at": "2026-12-01T00:00:00+00:00", "email_prefs": {"new_chapters": True}}))
    run(d.users.insert_one({"user_id": "user_2", "email": "bo@example.com", "name": "Bo", "auth": "google"}))
    for owner in ("user_1", "user_2"):
        run(d.ww_campaigns.insert_one({"campaign_id": f"c_{owner}", "user_id": owner, "name": "Rise", "status": "active"}))
        run(d.ww_results.insert_one({"campaign_id": f"c_{owner}", "user_id": owner, "text": "I build a shelter", "created_at": "1"}))
        run(d.shares.insert_one({"share_id": f"s_{owner}", "user_id": owner, "campaign_id": f"c_{owner}", "active": True}))
        run(d.orders.insert_one({"order_id": f"o_{owner}", "user_id": owner, "title": "Campaign"}))
        run(d.wishlists.insert_one({"user_id": owner, "concept_id": "k", "removed_at": None}))
    run(d.gifts.insert_one({"gift_code": "g1", "buyer_id": "user_1", "session_id": "cs_secret", "claimed_by": "user_2"}))
    run(d.email_log.insert_one({"to": "ada@example.com", "subject": "Receipt", "html": "<p>Hi Ada</p>", "kind": "receipt"}))
    run(d.email_log.insert_one({"to": "bo@example.com", "subject": "Receipt", "html": "<p>Hi Bo</p>", "kind": "receipt"}))
    return d


def me(db, user_id="user_1"):
    return run(db.users.find_one({"user_id": user_id}, {"_id": 0}))


def test_export_holds_the_accounts_own_data_and_no_secret(db):
    run(tokens.create_session(db, "user_1", "web", "Firefox"))
    data = run(account.export_account(db, "user_1"))
    assert data["account"]["email"] == "ada@example.com" and "password_hash" not in data["account"]
    assert [g["campaign_id"] for g in data["games"]] == ["c_user_1"]
    assert [r["text"] for r in data["story_results"]] == ["I build a shelter"] and data["story_results_cut_short"] is False
    assert [o["order_id"] for o in data["orders"]] == ["o_user_1"]
    assert data["gifts_bought"] == [{"gift_code": "g1", "buyer_id": "user_1"}]
    assert data["emails_sent_to_you"] == [{"to": "ada@example.com", "subject": "Receipt", "kind": "receipt"}]
    assert len(data["sign_ins"]) == 1
    text = str(data)
    assert "user_2" not in text and "bo@example.com" not in text and "cs_secret" not in text
    assert "argon2" not in text and "token_hash" not in text


def test_confirming_who_is_asking(db):
    assert account.confirmed(me(db), SECRET, None) is True
    assert account.confirmed(me(db), "wrong", "ada@example.com") is False   # a password account needs the password
    assert account.confirmed(me(db, "user_2"), None, " Bo@Example.com ") is True
    assert account.confirmed(me(db, "user_2"), None, "ada@example.com") is False
    assert account.confirmed(me(db, "user_2"), "anything", None) is False


def test_delete_empties_the_account_and_ends_what_hangs_off_it(db):
    session = run(tokens.create_session(db, "user_1", "web"))
    run(db.signtide_devices.insert_one({"device_id": "d1", "user_id": "user_1", "name": "DESK", "app_edition": "4.2.0",
                                        "token_hash": tokens.digest("k" * 30), "linked_at": "1", "last_seen_at": "1", "revoked_at": None}))
    before = me(db)
    assert run(account.deletion_blocker(db, before)) is None
    run(account.delete_account(db, before))

    after = me(db)
    assert after["email"] == "deleted:user_1" and after["name"] == "Deleted player" and after["deleted_at"]
    assert "password_hash" not in after and "email_prefs" not in after
    assert run(db.users.find_one({"email": "ada@example.com"})) is None        # the address is free again
    assert service.access_token_stands(after, before.get("token_version", 0)) is False
    assert run(tokens.rotate(db, session)) is None
    assert run(devices.device_status(db, "k" * 30)) is None
    assert run(db.shares.find_one({"share_id": "s_user_1"}))["active"] is False
    assert run(db.ww_campaigns.find_one({"campaign_id": "c_user_1"}))["status"] == "deleted"
    assert run(db.wishlists.find_one({"user_id": "user_1"}))["removed_at"]
    log = run(db.email_log.find_one({"subject": "Receipt", "to": "deleted"}))
    assert log["html"] == ""
    assert run(db.orders.find_one({"order_id": "o_user_1"}))["user_id"] == "user_1"   # purchase records are kept

    # Nobody else is touched.
    assert me(db, "user_2")["email"] == "bo@example.com"
    assert run(db.shares.find_one({"share_id": "s_user_2"}))["active"] is True
    assert run(db.ww_campaigns.find_one({"campaign_id": "c_user_2"}))["status"] == "active"
    assert run(db.email_log.find_one({"to": "bo@example.com"}))["html"] == "<p>Hi Bo</p>"


def test_two_deleted_accounts_do_not_collide(db):
    run(account.delete_account(db, me(db)))
    run(account.delete_account(db, me(db, "user_2")))
    assert {me(db)["email"], me(db, "user_2")["email"]} == {"deleted:user_1", "deleted:user_2"}


def test_what_holds_a_deletion_back(db):
    soon = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    past = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
    plan = {"user_id": "user_1", "item_id": "plan", "provider": "stripe", "subscription_id": "sub_1", "expires_at": soon}
    run(db.entitlements.insert_one(dict(plan)))
    assert "Cancel your plan" in run(account.deletion_blocker(db, me(db)))
    run(db.entitlements.update_one({}, {"$set": {"cancelled": True}}))          # cancelled: runs out by itself
    assert run(account.deletion_blocker(db, me(db))) is None
    run(db.entitlements.update_one({}, {"$set": {"cancelled": False, "expires_at": past}}))
    assert run(account.deletion_blocker(db, me(db))) is None
    run(db.entitlements.insert_one({"user_id": "user_1", "item_id": "gift", "provider": "gift", "expires_at": soon}))
    assert run(account.deletion_blocker(db, me(db))) is None                    # gift time renews nothing

    run(db.creators.insert_one({"user_id": "user_1", "mode": "test"}))
    assert "creator payouts" in run(account.deletion_blocker(db, me(db)))
    run(db.users.update_one({"user_id": "user_2"}, {"$set": {"role": "admin"}}))
    assert "Game Master" in run(account.deletion_blocker(db, me(db, "user_2")))
