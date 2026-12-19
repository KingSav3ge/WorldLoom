"""S!gnT!de core: unit tests against an in-memory Mongo (no server, no network).

Run: cd backend && python -m pytest -n 0 tests/test_signtide_core.py
"""
import asyncio
from datetime import datetime, timedelta, timezone

import bcrypt
import pytest
from mongomock_motor import AsyncMongoMockClient

from signtide import passwords, service, tokens


def run(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


@pytest.fixture
def db():
    return AsyncMongoMockClient()["signtide_test"]


class Mail:
    def __init__(self):
        self.sent = []

    async def __call__(self, to, subject, html, kind):
        self.sent.append({"to": to, "subject": subject, "html": html, "kind": kind})

    def token(self):
        return self.sent[-1]["html"].split("token=")[1].split('"')[0]


def user(db, **extra):
    doc = {"user_id": "user_1", "email": "a@example.com", "name": "A", "auth": "password",
           "password_hash": passwords.hash_password("Passw0rd!"), "email_verified_at": None, **extra}
    run(db.users.insert_one(dict(doc)))
    return doc


# ---------------------------------------------------------------- passwords
def test_argon2id_hash_and_verify():
    h = passwords.hash_password("Passw0rd!")
    assert h.startswith("$argon2id$")
    assert passwords.verify("Passw0rd!", h) == (True, False)
    assert passwords.verify("wrong", h)[0] is False


def test_legacy_bcrypt_verifies_and_asks_for_rehash():
    legacy = bcrypt.hashpw(b"Passw0rd!", bcrypt.gensalt()).decode()
    assert passwords.verify("Passw0rd!", legacy) == (True, True)
    assert passwords.verify("nope", legacy) == (False, False)


def test_garbage_hash_is_rejected():
    assert passwords.verify("x", "") == (False, False)
    assert passwords.verify("x", "plaintext") == (False, False)


def test_policy():
    assert passwords.policy_error("short") is not None
    assert passwords.policy_error("aaaaaaaaaa") is not None
    assert passwords.policy_error("x" * 300) is not None
    # 8 or 9 characters need two numbers and two symbols
    assert passwords.policy_error("Passw0rd!") == passwords.RULE
    assert passwords.policy_error("Pa55w-rd!") is None
    assert passwords.policy_error("P4ss-w0!") is None
    assert passwords.policy_error("P4s-w0!") == passwords.RULE          # 7 characters
    # 10 or more need one of each
    assert passwords.policy_error("Passw0rd!!") is None
    assert passwords.policy_error("longpassword") == passwords.RULE
    assert passwords.policy_error("longpassword1") == passwords.RULE
    assert passwords.policy_error("long password 1") == passwords.RULE   # a space is not a symbol
    assert passwords.policy_error("long-password-1") is None
    assert passwords.policy_error("1!1!1!1!1!") is not None               # too few different characters


def test_rehash_upgrade(db):
    legacy = bcrypt.hashpw(b"Passw0rd!", bcrypt.gensalt()).decode()
    u = user(db, password_hash=legacy)
    run(service.upgrade_hash_if_needed(db, u, "Passw0rd!", True))
    stored = run(db.users.find_one({"user_id": "user_1"}))["password_hash"]
    assert stored.startswith("$argon2id$") and passwords.verify("Passw0rd!", stored)[0]


# ---------------------------------------------------------------- refresh sessions
def test_rotation_issues_new_token(db):
    t1 = run(tokens.create_session(db, "user_1", "mobile"))
    uid, t2 = run(tokens.rotate(db, t1))
    assert uid == "user_1" and t2 != t1
    assert run(tokens.rotate(db, t2))[0] == "user_1"


def test_reuse_revokes_family(db):
    t1 = run(tokens.create_session(db, "user_1", "web"))
    _, t2 = run(tokens.rotate(db, t1))
    assert run(tokens.rotate(db, t1)) is None   # replay of a rotated token
    assert run(tokens.rotate(db, t2)) is None   # whole family now revoked


def test_tokens_stored_hashed(db):
    t = run(tokens.create_session(db, "user_1", "web"))
    row = run(db.signtide_sessions.find_one({}))
    assert t not in str(row) and row["token_hash"] == tokens.digest(t)


def test_expired_and_revoked(db):
    t = run(tokens.create_session(db, "user_1", "web"))
    past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    run(db.signtide_sessions.update_one({}, {"$set": {"expires_at": past}}))
    assert run(tokens.rotate(db, t)) is None
    t2 = run(tokens.create_session(db, "user_1", "web"))
    run(tokens.revoke(db, t2))
    assert run(tokens.rotate(db, t2)) is None
    assert run(tokens.rotate(db, "")) is None


# ---------------------------------------------------------------- email flows
def test_verify_flow(db, monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    mail = Mail()
    u = user(db)
    assert run(service.send_verification(db, mail, u)) is True
    assert mail.sent[-1]["html"].count("https://worldloom.example/verify?token=") == 1
    tok = mail.token()
    assert run(service.verify_email(db, tok)) == "user_1"
    assert run(db.users.find_one({"user_id": "user_1"}))["email_verified_at"]
    assert run(service.verify_email(db, tok)) is None   # single use


def test_new_link_supersedes_old(db, monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    mail = Mail()
    u = user(db)
    run(service.send_verification(db, mail, u))
    old = mail.token()
    assert run(service.send_verification(db, mail, u)) is False   # asked again within the minute
    assert len(mail.sent) == 1
    earlier = (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat()
    run(db.signtide_email_tokens.update_many({}, {"$set": {"created_at": earlier}}))
    assert run(service.send_verification(db, mail, u)) is True
    assert run(service.verify_email(db, old)) is None
    assert run(service.verify_email(db, mail.token())) == "user_1"


def test_no_link_without_public_url(db, monkeypatch):
    monkeypatch.delenv("SIGNTIDE_PUBLIC_URL", raising=False)
    mail = Mail()
    assert run(service.send_verification(db, mail, user(db))) is False and not mail.sent


def test_unknown_email_is_silent(db, monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    mail = Mail()
    run(service.resend_verification(db, mail, "nobody@example.com"))
    run(service.request_password_reset(db, mail, "nobody@example.com"))
    assert mail.sent == []


def test_reset_changes_password_and_signs_out_everywhere(db, monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    mail = Mail()
    user(db)
    session = run(tokens.create_session(db, "user_1", "windows"))
    run(service.request_password_reset(db, mail, "A@Example.com"))
    tok = mail.token()
    assert run(service.reset_password(db, tok, "short"))[0] is False   # policy checked first
    assert run(service.reset_password(db, tok, "N3w-passphrase")) == (True, None)
    u = run(db.users.find_one({"user_id": "user_1"}))
    assert passwords.verify("N3w-passphrase", u["password_hash"])[0]
    assert u["email_verified_at"]
    assert run(tokens.rotate(db, session)) is None
    assert service.access_token_stands(u, 0) is False and service.access_token_stands(u, 1) is True
    assert run(service.reset_password(db, tok, "An0ther-pass"))[0] is False


def test_expired_reset_token(db, monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    mail = Mail()
    user(db)
    run(service.request_password_reset(db, mail, "a@example.com"))
    past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    run(db.signtide_email_tokens.update_many({}, {"$set": {"expires_at": past}}))
    assert run(service.reset_password(db, mail.token(), "N3w-passphrase"))[0] is False


def test_html_is_escaped(db, monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://worldloom.example")
    mail = Mail()
    run(service.send_verification(db, mail, user(db, name="<script>x</script>")))
    assert "<script>" not in mail.sent[-1]["html"]


def test_client_of():
    assert service.client_of("Mobile") == "mobile"
    assert service.client_of("evil") == "web"
    assert service.client_of(None) == "web"


# ---------------------------------------------------------------- sign-ins on the account
def test_list_sessions_and_sign_out_everywhere(db):
    u = user(db)
    assert service.access_token_stands(u, 0) and service.access_token_stands(u, None)
    t1 = run(tokens.create_session(db, "user_1", "web", "Firefox"))
    run(tokens.create_session(db, "user_1", "mobile", "Phone"))
    _, t1b = run(tokens.rotate(db, t1))
    rows = run(tokens.list_sessions(db, "user_1", t1b))
    assert len(rows) == 2 and [r["current"] for r in rows].count(True) == 1
    assert "token_hash" not in rows[0] and t1b not in str(rows)
    run(service.sign_out_everywhere(db, "user_1", "signout_everywhere"))
    assert run(tokens.list_sessions(db, "user_1")) == []
    assert run(tokens.rotate(db, t1b)) is None
    assert service.access_token_stands(run(db.users.find_one({"user_id": "user_1"})), 0) is False
