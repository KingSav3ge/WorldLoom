import uuid, httpx
from datetime import datetime, timezone
from conftest import API, T, mdb, PLAN, send_webhook, new_user


def ev(tag, amount, refunded, **charge):
    return {"id": f"evt_tscheck_{tag}_{refunded}", "object": "event", "type": "charge.refunded", "data": {"object": {
        "id": f"ch_tscheck_{tag}", "object": "charge", "amount": amount, "amount_refunded": refunded, "refunded": refunded >= amount, **charge}}}


def test_plan_invoice_refund_marks_payment(webhook_secret):
    tag = uuid.uuid4().hex[:8]
    uid, sid, inv = f"tscheck-sub-{tag}", f"cs_tscheck_sub_{tag}", f"in_tscheck_{tag}"
    mdb.payment_transactions.insert_one({"session_id": sid, "user_id": uid, "item_id": PLAN, "title": "Narrator Plan", "mode": "subscription",
                                         "payment_status": "paid", "status": "completed", "amount_total": 9.99, "subscription_id": f"sub_tscheck_{tag}",
                                         "invoice_id": inv, "payment_intent_id": None, "created_at": datetime.now(timezone.utc).isoformat()})
    try:
        r = send_webhook(webhook_secret, ev(tag, 999, 999, payment_intent=f"pi_tscheck_{tag}", invoice=inv))
        assert r.status_code == 200, r.text
        assert mdb.payment_transactions.find_one({"session_id": sid})["payment_status"] == "refunded"
    finally:
        mdb.payment_transactions.delete_many({"session_id": sid})


def test_unmatched_listed_for_admin_only(webhook_secret, admin):
    tag = uuid.uuid4().hex[:8]
    e = ev(tag, 500, 500, payment_intent=f"pi_tscheck_none_{tag}", invoice=f"in_tscheck_none_{tag}")
    try:
        assert send_webhook(webhook_secret, e).status_code == 200
        rows = httpx.get(f"{API}/admin/stripe/unmatched-refunds", headers=admin, timeout=T).json()
        assert any(r["event_id"] == e["id"] for r in rows)
        h, _ = new_user("unmatched")
        assert httpx.get(f"{API}/admin/stripe/unmatched-refunds", headers=h, timeout=T).status_code == 403
    finally:
        mdb.stripe_unmatched_events.delete_many({"event_id": e["id"]})
