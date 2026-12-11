import sys, uuid, httpx
from datetime import datetime, timedelta, timezone
from conftest import API, T, mdb, PLAN, new_user
sys.path.insert(0, "/app/backend")


def test_rules_exact_seconds():
    from billing_rules import gift_seconds, remove_gift
    assert gift_seconds(1) == 2_628_000 and gift_seconds(12) == 365 * 86400
    assert remove_gift(2_628_000 + 17, 1) == 17 and remove_gift(5, 1) == 0


def test_claim_banks_seconds_via_api():
    h, uid = new_user("gift")
    exp = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=3, hours=5, seconds=7)
    mdb.entitlements.insert_one({"user_id": uid, "item_id": PLAN, "kind": "subscription", "title": "Narrator Plan", "provider": "stripe",
                                 "subscription_id": f"sub_tscheck_{uid}", "expires_at": exp.isoformat(), "cancelled": False, "revoked": False})
    code = f"tscheck{uuid.uuid4().hex[:8]}"
    mdb.gifts.insert_one({"gift_code": code, "session_id": f"cs_tscheck_{code}", "buyer_id": "tscheck-buyer", "item_id": PLAN,
                          "title": "Narrator Plan", "months": 1, "status": "unclaimed", "created_at": "2026-12-01T00:00:00+00:00"})
    try:
        r = httpx.post(f"{API}/gifts/{code}/claim", headers=h, timeout=T)
        assert r.status_code == 200, r.text
        assert r.json()["banked"] is True and r.json()["gift_seconds"] == 2_628_000
        plan = next(x for x in httpx.get(f"{API}/store/entitlements", headers=h, timeout=T).json() if x["item_id"] == PLAN)
        assert datetime.fromisoformat(plan["effective_expires_at"]) - exp == timedelta(seconds=2_628_000)
    finally:
        mdb.entitlements.delete_many({"user_id": uid}); mdb.gifts.delete_many({"gift_code": code})
