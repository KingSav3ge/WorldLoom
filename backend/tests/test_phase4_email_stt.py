# Phase 4 (REQ-57..60, REQ-62): a provider 429 never breaks the user's action; sends retry with backoff up to 3 times,
# then are logged as failed; the gift-reminder job is paced and reports counts; STT rejects unknown language codes.
import io
import os
import struct
import time
import uuid
import wave
from datetime import datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

from test_worldward_engine import API, T, admin_login, hdr, login
from test_phase1_fixes import refund_event, secret, send  # noqa: F401

load_dotenv("/app/backend/.env")
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def player():
    email = f"test_p4_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_p4"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    h = hdr(r.json()["token"])
    return h, requests.get(f"{API}/auth/me", headers=h, timeout=T).json()["user_id"], email


def wait_log(to, n=1, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        rows = list(mdb.email_log.find({"to": to}))
        if len(rows) >= n:
            return rows
        time.sleep(1)
    return list(mdb.email_log.find({"to": to}))


class TestEmail429:
    @pytest.fixture(scope="class")
    def admin(self):
        return hdr(login(*admin_login()))

    @pytest.fixture(scope="class", autouse=True)
    def forced_429(self, admin):
        r = requests.put(f"{API}/admin/email/test-hooks", headers=admin, json={"force_429": True, "fast_backoff": True}, timeout=T)
        assert r.status_code == 200
        yield
        requests.put(f"{API}/admin/email/test-hooks", headers=admin, json={"force_429": False, "fast_backoff": False}, timeout=T)

    def test_hooks_are_admin_only(self):
        h, _, _ = player()
        assert requests.put(f"{API}/admin/email/test-hooks", headers=h, json={"force_429": True}, timeout=T).status_code == 403
        assert requests.get(f"{API}/admin/email/log", headers=h, timeout=T).status_code == 403

    def test_gift_claim_succeeds_and_email_is_logged_failed(self):
        bh, buyer, buyer_email = player()
        fh, _, _ = player()
        code = f"TESTp4{uuid.uuid4().hex[:8]}"
        mdb.gifts.insert_one({"gift_code": code, "session_id": f"cs_TEST_{code}", "buyer_id": buyer, "item_id": "pack-portraits",
                              "title": "TEST portraits", "months": None, "status": "unclaimed", "created_at": datetime.now(timezone.utc).isoformat()})
        try:
            r = requests.post(f"{API}/gifts/{code}/claim", headers=fh, timeout=T)
            assert r.status_code == 200 and r.json()["claimed"] is True, r.text
            rows = wait_log(buyer_email)
            assert rows and rows[0]["status"] == "failed" and rows[0]["attempts"] == 4 and rows[0]["http_status"] == 429
            assert mdb.gifts.find_one({"gift_code": code})["claimed_email_sent"] is False  # retried by the daily job
        finally:
            mdb.gifts.delete_many({"gift_code": code})

    def test_refund_webhook_succeeds_while_receipt_is_rate_limited(self, secret):  # noqa: F811
        _, buyer, buyer_email = player()
        tag = uuid.uuid4().hex[:8]
        sid, pi = f"cs_TEST_p4_{tag}", f"pi_TEST_p4_{tag}"
        mdb.payment_transactions.insert_one({"session_id": sid, "user_id": buyer, "item_id": "pack-portraits", "title": "TEST_p4",
                                             "amount_total": 2.99, "payment_status": "paid", "status": "completed",
                                             "payment_intent_id": pi, "created_at": datetime.now(timezone.utc).isoformat()})
        try:
            r = send(secret, refund_event(tag, 299, 299, payment_intent=pi))
            assert r.status_code == 200, r.text  # the refund is recorded; the receipt email is rate limited
            assert mdb.payment_transactions.find_one({"session_id": sid})["payment_status"] == "refunded"
            rows = wait_log(buyer_email)
            assert rows and rows[0]["status"] == "failed" and rows[0]["attempts"] == 4
        finally:
            mdb.payment_transactions.delete_many({"session_id": sid})

    def test_gift_reminder_job_paced_and_counts(self, admin):
        _, buyer, _ = player()
        codes = [f"TESTp4r{uuid.uuid4().hex[:8]}" for _ in range(3)]
        old = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
        mdb.gifts.insert_many([{"gift_code": c, "session_id": f"cs_TEST_{c}", "buyer_id": buyer, "item_id": "pack-portraits",
                                "title": "TEST reminder", "status": "unclaimed", "reminders_sent": 0, "created_at": old} for c in codes])
        try:
            started = time.time()
            r = requests.post(f"{API}/admin/email/gift-reminders", headers=admin, timeout=T)
            assert r.status_code == 200, r.text
            counts = r.json()
            assert counts["failed"] >= 3 and set(counts) == {"sent", "failed", "skipped"}
            assert time.time() - started >= 3 * 0.7  # paced: one send per 0.7 s at most
            assert all(g["reminders_sent"] == 0 for g in mdb.gifts.find({"gift_code": {"$in": codes}}))  # retried next run
        finally:
            mdb.gifts.delete_many({"gift_code": {"$in": codes}})


def _silence_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(struct.pack("<h", 0) * 16000)
    return buf.getvalue()


def test_stt_rejects_unknown_language_and_accepts_supported():
    h, _, _ = player()
    files = {"file": ("a.wav", _silence_wav(), "audio/wav")}
    r = requests.post(f"{API}/voice/stt", headers=h, files=files, data={"language": "xx"}, timeout=T)
    assert r.status_code == 400 and "does not support the language code 'xx'" in r.json()["detail"]
    r = requests.post(f"{API}/voice/stt", headers=h, files={"file": ("a.wav", _silence_wav(), "audio/wav")}, data={"language": "fr"}, timeout=T)
    assert r.status_code in (200, 422), r.text  # a supported code reaches transcription
