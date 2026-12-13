import uuid, httpx
from conftest import API, T, mdb


def _tx(uid, **kw):
    sid = f"cs_tscheck_refund_{uuid.uuid4().hex[:10]}"
    mdb.payment_transactions.insert_one({"session_id": sid, "user_id": uid, "item_id": "pack-portraits", "title": "tscheck-refund",
                                         "amount_total": 9.99, "created_at": "2026-12-01T10:00:00+00:00", **kw})
    return sid


def _me(admin):
    return httpx.get(f"{API}/auth/me", headers=admin, timeout=T).json()["user_id"]


def test_second_partial_offers_rest_and_over_limit_rejected(admin):
    sid = _tx(_me(admin), payment_status="partially_refunded", refunded_amount=4.0)
    try:
        row = next(r for r in httpx.get(f"{API}/admin/payments", headers=admin, timeout=T).json() if r["session_id"] == sid)
        assert row["refundable"] is True and row["remaining"] == 5.99
        r = httpx.post(f"{API}/admin/payments/{sid}/refund", headers=admin, json={"amount": 6.0}, timeout=T)
        assert r.status_code == 400 and r.json()["detail"] == "$6.00 is more than the $5.99 left to refund on this purchase"
        # within the limit passes validation; only the shared Stripe test key blocks the money movement (spec deviation)
        r = httpx.post(f"{API}/admin/payments/{sid}/refund", headers=admin, json={"amount": 5.99}, timeout=T)
        assert r.status_code in (200, 503), r.text
        t = mdb.payment_transactions.find_one({"session_id": sid})
        if r.status_code == 503:
            assert t["refunded_amount"] == 4.0
    finally:
        mdb.payment_transactions.delete_many({"session_id": sid})


def test_fully_refunded_nothing_left(admin):
    sid = _tx(_me(admin), payment_status="refunded", refunded_amount=9.99)
    try:
        r = httpx.post(f"{API}/admin/payments/{sid}/refund", headers=admin, json={"amount": 0.01}, timeout=T)
        assert r.status_code == 400 and r.json()["detail"] == "Nothing is left to refund on this purchase"
    finally:
        mdb.payment_transactions.delete_many({"session_id": sid})
