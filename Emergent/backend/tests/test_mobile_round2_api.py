# Mobile round-2 backend checks: store, Stripe checkout, gifts, billing, email prefs, creator, shares/storybook, paint
import os
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
EMAIL, PW = "tester@worldloom.dev", "Loom-Test-2026"
CID = "d815894343e4a2d87e43033473ac7f54"  # tester's "Will test" campaign
STATE = {}


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    r = sess.post(f"{API}/auth/login", json={"email": EMAIL, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    sess.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    sess.cookies.clear()
    yield sess
    for sid in STATE.get("shares", []):
        sess.delete(f"{API}/shares/{sid}", timeout=30)


# --- store
class TestStore:
    def test_items(self, s):
        r = s.get(f"{API}/store/items", timeout=30)
        assert r.status_code == 200
        items = r.json()["items"]
        assert len(items) >= 1
        STATE["items"] = items

    def test_entitlements_orders(self, s):
        assert isinstance(s.get(f"{API}/store/entitlements", timeout=30).json(), list)
        assert isinstance(s.get(f"{API}/store/orders", timeout=30).json(), list)

    def test_stripe_checkout(self, s):
        item = STATE["items"][0]
        r = s.post(f"{API}/payments/checkout", json={"item_id": item["id"], "origin_url": BASE_URL}, timeout=60)
        assert r.status_code == 200, r.text
        d = r.json()
        assert "checkout.stripe.com" in d["checkout_url"]
        STATE["sid"] = d["session_id"]

    def test_gift_checkout(self, s):
        sub = next((i for i in STATE["items"] if i.get("kind") == "subscription"), STATE["items"][0])
        p = s.get(f"{API}/gifts/prices", params={"item_id": sub["id"]}, timeout=30)
        assert p.status_code == 200, p.text
        r = s.post(f"{API}/payments/checkout", json={"item_id": sub["id"], "origin_url": BASE_URL, "gift": True, "months": 2,
                                                       "recipient_name": "TEST_friend", "message": "TEST_msg"}, timeout=60)
        assert r.status_code == 200, r.text
        assert "checkout.stripe.com" in r.json()["checkout_url"]

    def test_payment_status(self, s):
        r = s.get(f"{API}/payments/status/{STATE['sid']}", timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["payment_status"] in ("unpaid", "open", "pending")

    def test_payment_status_bogus(self, s):
        r = s.get(f"{API}/payments/status/bogus", timeout=30)
        assert 400 <= r.status_code < 500, r.status_code


# --- gifts / billing / email prefs / creator
class TestAccount:
    def test_gift_invalid(self):
        assert requests.get(f"{API}/public/gifts/doesnotexist", timeout=30).status_code == 404

    def test_billing_summary(self, s):
        r = s.get(f"{API}/billing/summary", timeout=30)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), dict)
        assert isinstance(s.get(f"{API}/gifts/mine", timeout=30).json(), list)

    def test_email_prefs_toggle(self, s):
        prefs = s.get(f"{API}/account/email-prefs", timeout=30).json()
        k = next(iter(prefs))
        orig = prefs[k]
        r = s.put(f"{API}/account/email-prefs", json={k: not orig}, timeout=30)
        assert r.status_code == 200 and r.json()[k] == (not orig)
        assert s.get(f"{API}/account/email-prefs", timeout=30).json()[k] == (not orig)
        s.put(f"{API}/account/email-prefs", json={k: orig}, timeout=30)

    def test_creator_me(self, s):
        r = s.get(f"{API}/creators/me", timeout=30)
        assert r.status_code == 200, r.text
        STATE["creator"] = r.json()


# --- storybook shares
class TestShares:
    @pytest.mark.parametrize("mode", ["snapshot", "live"])
    def test_create_read_revoke(self, s, mode):
        r = s.post(f"{API}/ww/campaigns/{CID}/shares", json={"mode": mode}, timeout=60)
        assert r.status_code == 200, r.text
        sid = r.json()["share_id"]
        STATE.setdefault("shares", []).append(sid)
        assert sid in [x["share_id"] for x in s.get(f"{API}/ww/campaigns/{CID}/shares", timeout=30).json()]
        pub = requests.get(f"{API}/public/stories/{sid}", timeout=60)
        assert pub.status_code == 200, pub.text
        assert pub.json()["mode"] == mode
        assert s.delete(f"{API}/shares/{sid}", timeout=30).status_code == 200
        assert requests.get(f"{API}/public/stories/{sid}", timeout=30).status_code == 404

    def test_bad_mode(self, s):
        assert s.post(f"{API}/ww/campaigns/{CID}/shares", json={"mode": "x"}, timeout=30).status_code == 400
