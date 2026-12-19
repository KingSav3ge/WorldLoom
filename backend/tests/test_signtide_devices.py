"""S!gnT!de 'Link this computer': unit tests against an in-memory Mongo, held to the
limits the Windows app enforces (WorldWard/device_link.py on main).

Run: cd backend && python -m pytest -n 0 tests/test_signtide_devices.py
"""
import asyncio
import re
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from mongomock_motor import AsyncMongoMockClient

from signtide import devices, tokens

# Copied from the app's own checks.
TOKEN_PATTERN = re.compile(r'[\x21-\x7e]{20,4096}')
CODE_PATTERN = re.compile(r'[\x21-\x7e]{8,512}')
USER_CODE_PATTERN = re.compile(r'[A-Za-z0-9][A-Za-z0-9 -]{2,23}')


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    d = AsyncMongoMockClient()["signtide_test"]
    run(d.users.insert_one({"user_id": "user_1", "email": "a@example.com", "name": "Ada"}))
    run(d.users.insert_one({"user_id": "user_2", "email": "b@example.com", "name": None}))
    return d


def start(db):
    return run(devices.start_link(db, "DESK-1", "4.2.0"))


def test_start_reply_fits_the_apps_limits(db):
    r = start(db)
    assert CODE_PATTERN.fullmatch(r["device_code"]) and USER_CODE_PATTERN.fullmatch(r["user_code"])
    assert r["verify_url"] == f"https://worldloom.example/link?code={r['user_code']}"
    assert 30 <= r["expires_in"] <= 3600 and 1 <= r["interval"] <= 60
    row = run(db.signtide_device_links.find_one({}))
    assert r["device_code"] not in str(row)   # only the digest is stored


def test_start_needs_the_public_address(db, monkeypatch):
    monkeypatch.delenv("SIGNTIDE_PUBLIC_URL")
    assert start(db) is None


def test_approve_then_token_is_given_once(db):
    r = start(db)
    assert run(devices.poll_link(db, r["device_code"])) == {"status": "pending"}
    seen = run(devices.describe_link(db, "user_1", r["user_code"].lower().replace("-", " ")))
    assert seen["device_name"] == "DESK-1" and seen["app_edition"] == "4.2.0"
    run(devices.decide_link(db, "user_1", r["user_code"], True))
    reply = run(devices.poll_link(db, r["device_code"]))
    assert TOKEN_PATTERN.fullmatch(reply["device_token"])
    assert reply["account"] == {"user_id": "user_1", "name": "Ada"}
    assert run(devices.poll_link(db, r["device_code"])) == {"status": "expired"}
    assert reply["device_token"] not in str(run(db.signtide_devices.find_one({})))
    assert run(devices.device_status(db, reply["device_token"])) == {"linked": True, "account": {"name": "Ada"}}


def test_account_without_a_name_still_gets_one(db):
    r = start(db)
    run(devices.decide_link(db, "user_2", r["user_code"], True))
    assert run(devices.poll_link(db, r["device_code"]))["account"]["name"] == "b"


def test_refuse(db):
    r = start(db)
    run(devices.decide_link(db, "user_1", r["user_code"], False))
    assert run(devices.poll_link(db, r["device_code"])) == {"status": "refused"}
    assert run(db.signtide_devices.find_one({})) is None


def test_expired_and_unknown_codes(db):
    r = start(db)
    past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    run(db.signtide_device_links.update_many({}, {"$set": {"expires_at": past}}))
    assert run(devices.poll_link(db, r["device_code"])) == {"status": "expired"}
    assert run(devices.poll_link(db, "nonsense")) == {"status": "expired"}
    with pytest.raises(HTTPException) as e:
        run(devices.decide_link(db, "user_1", r["user_code"], True))
    assert e.value.status_code == 404


def test_a_code_cannot_be_decided_twice(db):
    r = start(db)
    run(devices.decide_link(db, "user_1", r["user_code"], False))
    with pytest.raises(HTTPException):
        run(devices.decide_link(db, "user_2", r["user_code"], True))
    assert run(devices.poll_link(db, r["device_code"])) == {"status": "refused"}


def test_wrong_codes_are_limited_per_account(db):
    r = start(db)
    for _ in range(devices.WRONG_CODE_LIMIT):
        with pytest.raises(HTTPException) as e:
            run(devices.describe_link(db, "user_1", "ZZZZ-ZZZZ"))
        assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        run(devices.describe_link(db, "user_1", r["user_code"]))   # even the right code now waits
    assert e.value.status_code == 429
    assert run(devices.describe_link(db, "user_2", r["user_code"]))["device_name"] == "DESK-1"


def test_list_and_unlink_take_effect_at_once(db):
    r = start(db)
    run(devices.decide_link(db, "user_1", r["user_code"], True))
    key = run(devices.poll_link(db, r["device_code"]))["device_token"]
    listed = run(devices.list_devices(db, "user_1"))
    assert [d["name"] for d in listed] == ["DESK-1"] and "token_hash" not in listed[0]
    assert run(devices.list_devices(db, "user_2")) == []
    assert run(devices.unlink_device(db, "user_2", listed[0]["device_id"])) is False   # not theirs
    assert run(devices.device_status(db, key)) is not None
    assert run(devices.unlink_device(db, "user_1", listed[0]["device_id"])) is True
    assert run(devices.device_status(db, key)) is None
    assert run(devices.list_devices(db, "user_1")) == []
    assert run(devices.device_status(db, "")) is None


def test_starts_are_limited_per_network_address(db):
    for _ in range(devices.START_LIMIT):
        assert run(devices.start_allowed(db, "203.0.113.5")) is True
    assert run(devices.start_allowed(db, "203.0.113.5")) is False
    assert run(devices.start_allowed(db, "203.0.113.6")) is True
    assert "203.0.113.5" not in str(run(db.signtide_rate.find_one({})))


def test_device_name_is_cleaned(db):
    run(devices.start_link(db, "A\x00B\n" + "x" * 200, None))
    row = run(db.signtide_device_links.find_one({}))
    assert len(row["device_name"]) == 64 and "\n" not in row["device_name"] and tokens.digest("") != row["device_code_hash"]
