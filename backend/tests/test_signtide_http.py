"""S!gnT!de over HTTP: the routers and auth.get_current_user against an in-memory Mongo.

server.py is not imported (it needs the engine and outside services), so sign-in itself
is stood in for by auth.create_access_token and tokens.create_session.

Run: cd backend && python -m pytest -n 0 tests/test_signtide_http.py
"""
import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:1")   # never connected to
os.environ.setdefault("DB_NAME", "signtide_test")
os.environ.setdefault("JWT_SECRET", "test-only-" + os.urandom(16).hex())

import pytest  # noqa: E402
from fastapi import FastAPI, Response  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from mongomock_motor import AsyncMongoMockClient  # noqa: E402

import auth  # noqa: E402
import db as db_module  # noqa: E402
from signtide import devices, router as st_router, tokens  # noqa: E402


@pytest.fixture
def ctx(monkeypatch):
    monkeypatch.setenv("SIGNTIDE_PUBLIC_URL", "https://testserver")
    mock = AsyncMongoMockClient()["signtide_test"]
    monkeypatch.setattr(db_module, "db", mock)
    monkeypatch.setattr(auth, "db", mock)
    app = FastAPI()
    app.include_router(st_router.router)
    app.include_router(devices.router)

    @app.post("/test/sign-in")   # what /api/auth/login does for a browser, without the password check
    async def sign_in(response: Response):
        if not await mock.users.find_one({"user_id": "user_1"}):
            await mock.users.insert_one({"user_id": "user_1", "email": "a@example.com", "name": "Ada"})
        user = await mock.users.find_one({"user_id": "user_1"})
        auth.set_access_cookie(response, auth.create_access_token("user_1", "a@example.com", user.get("token_version", 0)))
        st_router.set_refresh_cookie(response, await tokens.create_session(mock, "user_1", "web", "pytest"))
        return {"ok": True}

    def browser():
        client = TestClient(app, base_url="https://testserver")
        assert client.post("/test/sign-in").status_code == 200
        return client

    return app, browser


def test_cookie_refresh_keeps_tokens_out_of_the_page(ctx):
    _, browser = ctx
    c = browser()
    before = c.cookies.get("signtide_refresh")
    r = c.post("/api/signtide/token/refresh", json={})
    assert r.status_code == 200 and set(r.json()) == {"user"}
    assert c.cookies.get("signtide_refresh") != before and c.cookies.get("access_token")
    cookies = r.headers.get_list("set-cookie")
    assert len(cookies) == 2 and all("HttpOnly" in x and "Secure" in x for x in cookies)


def test_app_refresh_returns_tokens_in_the_body(ctx):
    app, browser = ctx
    c = browser()
    token = c.cookies.get("signtide_refresh")
    plain = TestClient(app, base_url="https://testserver")
    r = plain.post("/api/signtide/token/refresh", json={"refresh_token": token})
    assert r.status_code == 200 and set(r.json()) == {"token", "refresh_token", "user"}
    assert "set-cookie" not in r.headers
    assert plain.post("/api/signtide/token/refresh", json={"refresh_token": token}).status_code == 401   # replay


def test_refresh_without_a_session_is_401(ctx):
    app, _ = ctx
    assert TestClient(app, base_url="https://testserver").post("/api/signtide/token/refresh", json={}).status_code == 401


def test_sign_out_everywhere_ends_other_browsers_at_once(ctx):
    _, browser = ctx
    here, there = browser(), browser()
    rows = here.get("/api/signtide/sessions").json()["sessions"]
    assert len(rows) == 2 and sum(r["current"] for r in rows) == 1
    assert there.get("/api/signtide/sessions").status_code == 200
    assert here.post("/api/signtide/signout-everywhere").status_code == 200
    # The other browser still holds an unexpired access token; it no longer works, and cannot be refreshed.
    assert there.get("/api/signtide/sessions").status_code == 401
    assert there.post("/api/signtide/token/refresh", json={}).status_code == 401
    assert browser().get("/api/signtide/sessions").status_code == 200   # signing in again works


def test_link_a_computer_over_http(ctx):
    app, browser = ctx
    computer = TestClient(app, base_url="https://testserver")   # the Windows app: never signed in
    started = computer.post("/api/devices/link/start", json={"device_name": "DESK-1", "app_edition": "4.2.0"}).json()
    assert computer.post("/api/devices/link/poll", json={"device_code": started["device_code"]}).json() == {"status": "pending"}
    assert computer.get(f"/api/devices/link/{started['user_code']}").status_code == 401   # approving needs a sign-in
    assert computer.post("/api/devices/link/approve", json={"user_code": started["user_code"]}).status_code == 401

    player = browser()
    assert player.get(f"/api/devices/link/{started['user_code']}").json()["device_name"] == "DESK-1"
    assert player.post("/api/devices/link/approve", json={"user_code": started["user_code"]}).status_code == 200
    linked = computer.post("/api/devices/link/poll", json={"device_code": started["device_code"]}).json()
    key = {"Authorization": "Bearer " + linked["device_token"]}
    assert linked["account"]["name"] == "Ada"
    assert computer.get("/api/devices/me", headers=key).json() == {"linked": True, "account": {"name": "Ada"}}
    # The computer's key is not a sign-in.
    assert computer.get("/api/devices", headers=key).status_code == 401
    assert computer.get("/api/signtide/sessions", headers=key).status_code == 401

    listed = player.get("/api/devices").json()["devices"]
    assert [d["name"] for d in listed] == ["DESK-1"]
    assert player.post("/api/signtide/signout-everywhere").status_code == 200
    assert computer.get("/api/devices/me", headers=key).status_code == 200   # stays linked
    player = browser()
    assert player.delete(f"/api/devices/{listed[0]['device_id']}").status_code == 200
    assert computer.get("/api/devices/me", headers=key).status_code == 401
    assert player.delete(f"/api/devices/{listed[0]['device_id']}").status_code == 404


def test_jwks_route_and_es256_sign_in(ctx, monkeypatch):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    app, browser = ctx
    plain = TestClient(app, base_url="https://testserver")
    assert plain.get("/api/signtide/jwks.json").json() == {"keys": []}
    old = browser()   # signed in with an HS256 token
    key = ec.generate_private_key(ec.SECP256R1()).private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    monkeypatch.setenv("SIGNTIDE_SIGNING_KEY", key)
    assert len(plain.get("/api/signtide/jwks.json").json()["keys"]) == 1
    assert old.get("/api/signtide/sessions").status_code == 200      # not signed out by the switch
    assert browser().get("/api/signtide/sessions").status_code == 200  # new ES256 token accepted


def test_export_and_delete_over_http(ctx):
    app, browser = ctx
    here, there = browser(), browser()
    r = here.get("/api/signtide/account/export")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert r.json()["account"]["email"] == "a@example.com" and len(r.json()["sign_ins"]) == 2
    assert TestClient(app, base_url="https://testserver").get("/api/signtide/account/export").status_code == 401
    # This stand-in account has no password, so it confirms by typing its email, as a Google account does.
    assert here.post("/api/signtide/account/delete", json={"confirm_email": "someone@else.example"}).status_code == 403
    assert here.get("/api/signtide/sessions").status_code == 200           # nothing was deleted
    assert here.post("/api/signtide/account/delete", json={"confirm_email": "a@example.com"}).status_code == 200
    assert there.get("/api/signtide/sessions").status_code == 401            # every sign-in ended at once
    assert there.post("/api/signtide/token/refresh", json={}).status_code == 401


def test_link_start_answers_429_after_the_limit(ctx):
    app, _ = ctx
    computer = TestClient(app, base_url="https://testserver")
    for _ in range(devices.START_LIMIT):
        assert computer.post("/api/devices/link/start", json={}, headers={"X-Forwarded-For": "spoofed, 203.0.113.9"}).status_code == 200
    assert computer.post("/api/devices/link/start", json={}, headers={"X-Forwarded-For": "other, 203.0.113.9"}).status_code == 429
    assert computer.post("/api/devices/link/start", json={}, headers={"X-Forwarded-For": "203.0.113.10"}).status_code == 200


def test_link_start_without_public_address_is_503(ctx, monkeypatch):
    app, _ = ctx
    monkeypatch.delenv("SIGNTIDE_PUBLIC_URL")
    assert TestClient(app, base_url="https://testserver").post("/api/devices/link/start", json={}).status_code == 503
