# Phase 1 (F-2..F-6, F-8, REQ-4): gift seconds through the API, Narrator Plan refund webhooks (matched and
# unmatched), repeat partial refunds and over-limit rejection, simulated checkout retired, OpenAPI and credits.
import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

from test_worldward_engine import API, T, login, hdr, admin_login

load_dotenv("/app/backend/.env")
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PLAN = "sub-elevenlabs-narration"
TEST_SECRET = "whsec_TEST_phase1_local_only"


def new_player():
    email = f"test_p1_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_p1"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    h = hdr(r.json().get("token") or login(email, "Passw0rd!!"))
    return h, requests.get(f"{API}/auth/me", headers=h, timeout=T).json()["user_id"]


@pytest.fixture(scope="module")
def admin():
    return hdr(login(*admin_login()))


@pytest.fixture(scope="module")
def secret():
    """The configured webhook secret, or a local test secret that is removed afterwards."""
    if os.environ.get("STRIPE_WEBHOOK_SECRET"):
        yield os.environ["STRIPE_WEBHOOK_SECRET"]
        return
    doc = mdb.app_settings.find_one({"key": "stripe_webhook_secret"})
    if doc and doc.get("value"):
        yield doc["value"]
        return
    mdb.app_settings.insert_one({"key": "stripe_webhook_secret", "value": TEST_SECRET, "test_only": True})
    try:
        yield TEST_SECRET
    finally:
        mdb.app_settings.delete_one({"key": "stripe_webhook_secret", "test_only": True})


def send(secret, event):
    payload = json.dumps(event)
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.{payload}".encode(), hashlib.sha256).hexdigest()
    return requests.post(f"{API}/webhook/stripe", data=payload, timeout=T,
                         headers={"Stripe-Signature": f"t={ts},v1={sig}", "Content-Type": "application/json"})


def refund_event(tag, amount, refunded, **charge):
    return {"id": f"evt_TEST_{tag}_{refunded}", "object": "event", "type": "charge.refunded", "data": {"object": {
        "id": f"ch_TEST_{tag}", "object": "charge", "amount": amount, "amount_refunded": refunded,
        "refunded": refunded >= amount, **charge}}}


# ---- F-3: Narrator Plan subscription refunds from Stripe webhooks
class TestSubscriptionRefundWebhook:
    def test_subscription_invoice_refund_is_matched(self, secret):
        tag = uuid.uuid4().hex[:8]
        uid, sid, inv, sub = f"TEST_sub_{tag}", f"cs_TEST_sub_{tag}", f"in_TEST_{tag}", f"sub_TEST_{tag}"
        mdb.payment_transactions.insert_one({"session_id": sid, "user_id": uid, "item_id": PLAN, "title": "Narrator Plan",
                                             "mode": "subscription", "payment_status": "paid", "status": "completed",
                                             "amount_total": 9.99, "subscription_id": sub, "invoice_id": inv, "payment_intent_id": None,
                                             "created_at": datetime.now(timezone.utc).isoformat()})
        mdb.entitlements.insert_one({"user_id": uid, "item_id": PLAN, "kind": "subscription", "order_id": sid, "provider": "stripe",
                                     "subscription_id": sub, "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False})
        try:
            # Subscription charges have no session payment intent; the invoice identifies the plan purchase.
            r = send(secret, refund_event(tag, 999, 400, payment_intent=f"pi_TEST_renew_{tag}", invoice=inv))
            assert r.status_code == 200, r.text
            t = mdb.payment_transactions.find_one({"session_id": sid})
            assert t["payment_status"] == "partially_refunded" and t["refunded_amount"] == 4.0
            assert mdb.entitlements.find_one({"user_id": uid})["revoked"] is True
            assert not mdb.stripe_unmatched_events.find_one({"charge_id": f"ch_TEST_{tag}"})
            # Then the rest: the same purchase becomes fully refunded.
            assert send(secret, refund_event(tag, 999, 999, payment_intent=f"pi_TEST_renew_{tag}", invoice=inv)).status_code == 200
            assert mdb.payment_transactions.find_one({"session_id": sid})["payment_status"] == "refunded"
        finally:
            mdb.payment_transactions.delete_many({"session_id": sid})
            mdb.entitlements.delete_many({"user_id": uid})

    def test_unmatched_refund_is_logged_for_admin(self, secret, admin):
        tag = uuid.uuid4().hex[:8]
        ev = refund_event(tag, 999, 999, payment_intent=f"pi_TEST_none_{tag}", invoice=f"in_TEST_none_{tag}")
        try:
            assert send(secret, ev).status_code == 200
            assert send(secret, ev).status_code == 200  # a redelivery is logged once
            assert mdb.stripe_unmatched_events.count_documents({"event_id": ev["id"]}) == 1
            rows = requests.get(f"{API}/admin/stripe/unmatched-refunds", headers=admin, timeout=T).json()
            row = next(r for r in rows if r["event_id"] == ev["id"])
            assert row["charge_id"] == f"ch_TEST_{tag}" and row["amount_refunded"] == 9.99 and row["reviewed"] is False
        finally:
            mdb.stripe_unmatched_events.delete_many({"event_id": ev["id"]})

    def test_unmatched_list_is_admin_only(self):
        h, _ = new_player()
        assert requests.get(f"{API}/admin/stripe/unmatched-refunds", headers=h, timeout=T).status_code == 403


# ---- F-4: repeat partial refunds up to the remaining amount, over-limit rejected
class TestRepeatRefunds:
    def _tx(self, uid, **kw):
        sid = f"cs_TEST_p1_{uuid.uuid4().hex[:10]}"
        mdb.payment_transactions.insert_one({"session_id": sid, "user_id": uid, "item_id": "pack-portraits", "title": "TEST_p1",
                                             "amount_total": 9.99, "created_at": "2026-12-01T10:00:00+00:00", **kw})
        return sid

    def test_partly_refunded_row_offers_the_rest(self, admin):
        uid = requests.get(f"{API}/auth/me", headers=admin, timeout=T).json()["user_id"]
        sid = self._tx(uid, payment_status="partially_refunded", refunded_amount=4.0)
        try:
            row = next(r for r in requests.get(f"{API}/admin/payments", headers=admin, timeout=T).json() if r["session_id"] == sid)
            assert row["refundable"] is True and row["remaining"] == 5.99
        finally:
            mdb.payment_transactions.delete_many({"session_id": sid})

    def test_over_limit_rejected_and_nothing_changes(self, admin):
        uid = requests.get(f"{API}/auth/me", headers=admin, timeout=T).json()["user_id"]
        sid = self._tx(uid, payment_status="partially_refunded", refunded_amount=4.0)
        try:
            r = requests.post(f"{API}/admin/payments/{sid}/refund", headers=admin, json={"amount": 6.0}, timeout=T)
            assert r.status_code == 400
            assert r.json()["detail"] == "$6.00 is more than the $5.99 left to refund on this purchase"
            t = mdb.payment_transactions.find_one({"session_id": sid})
            assert t["refunded_amount"] == 4.0 and t["payment_status"] == "partially_refunded" and not t.get("access_ended")
        finally:
            mdb.payment_transactions.delete_many({"session_id": sid})

    def test_fully_refunded_rejects_a_third_refund(self, admin):
        uid = requests.get(f"{API}/auth/me", headers=admin, timeout=T).json()["user_id"]
        sid = self._tx(uid, payment_status="refunded", refunded_amount=9.99)
        try:
            r = requests.post(f"{API}/admin/payments/{sid}/refund", headers=admin, json={"amount": 0.01}, timeout=T)
            assert r.status_code == 400 and r.json()["detail"] == "Nothing is left to refund on this purchase"
        finally:
            mdb.payment_transactions.delete_many({"session_id": sid})


# ---- F-2: gift time through the API is kept in seconds
class TestGiftSeconds:
    def test_claim_banks_and_stacks_in_seconds(self):
        h, uid = new_player()
        exp = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=3, hours=5)
        mdb.entitlements.insert_one({"user_id": uid, "item_id": PLAN, "kind": "subscription", "title": "Narrator Plan",
                                     "provider": "stripe", "subscription_id": f"sub_TEST_{uid}", "expires_at": exp.isoformat(),
                                     "cancelled": False, "revoked": False})
        code = f"TESTp1{uuid.uuid4().hex[:8]}"
        mdb.gifts.insert_one({"gift_code": code, "session_id": f"cs_TEST_{code}", "buyer_id": "TEST_buyer", "item_id": PLAN,
                              "title": "Narrator Plan", "months": 1, "status": "unclaimed", "created_at": "2026-12-01T00:00:00+00:00"})
        try:
            d = requests.post(f"{API}/gifts/{code}/claim", headers=h, timeout=T).json()
            assert d["banked"] is True and d["gift_seconds"] == 2_628_000
            e = mdb.entitlements.find_one({"user_id": uid})
            assert e["gift_seconds"] == 2_628_000 and "gift_days" not in e
            ents = requests.get(f"{API}/store/entitlements", headers=h, timeout=T).json()
            plan = next(x for x in ents if x["item_id"] == PLAN)
            assert datetime.fromisoformat(plan["effective_expires_at"]) - exp == timedelta(seconds=2_628_000)
        finally:
            mdb.entitlements.delete_many({"user_id": uid})
            mdb.gifts.delete_many({"gift_code": code})


# ---- F-6: simulated checkout hidden and rejected where Stripe is configured
class TestSimulatedCheckoutRetired:
    def test_hidden_and_rejected_without_touching_the_plan(self):
        h, uid = new_player()
        items = requests.get(f"{API}/store/items", headers=h, timeout=T).json()
        assert items["stripe_configured"] is True and items["providers"] == []
        mdb.entitlements.insert_one({"user_id": uid, "item_id": PLAN, "kind": "subscription", "provider": "stripe",
                                     "subscription_id": "sub_TEST_keep", "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False})
        try:
            before = mdb.entitlements.find_one({"user_id": uid}, {"_id": 0})
            for prov in ("paypal", "paystack", "razorpay", "card"):
                r = requests.post(f"{API}/store/checkout", headers=h, json={"item_id": PLAN, "provider": prov}, timeout=T)
                assert r.status_code == 410 and "retired" in r.json()["detail"]
            assert mdb.entitlements.find_one({"user_id": uid}, {"_id": 0}) == before
            assert requests.get(f"{API}/store/orders", headers=h, timeout=T).json() == []
        finally:
            mdb.entitlements.delete_many({"user_id": uid})


# ---- REQ-4 and F-8
class TestPublicDocs:
    def test_openapi_json(self):
        r = requests.get(f"{API}/openapi.json", timeout=T)
        assert r.status_code == 200 and "/api/ww/library" in r.json()["paths"]

    def test_credits_list_libraries_and_services(self):
        d = requests.get(f"{API}/public/credits", timeout=T).json()
        libs = {x["name"]: x["licence"] for x in d["libraries"]}
        assert libs["react"] == "MIT" and libs["lucide-react"] == "ISC" and libs["class-variance-authority"] == "Apache-2.0"
        assert len(libs) >= 50
        text = " ".join(d["services"])
        for name in ("Stripe", "fal.ai", "OpenAI", "Anthropic", "Gemini", "Emergent"):
            assert name in text
