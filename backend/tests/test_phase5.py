# Phase 5: email log and resend (REQ-63..70), guide state (REQ-74..82), voice cast (REQ-83..88, Q-21).
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

from test_worldward_engine import API, T, admin_login, hdr, login
import rise3_helpers as r3

load_dotenv("/app/backend/.env")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guide  # noqa: E402
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def admin():
    return hdr(login(*admin_login()))


def player():
    email = f"test_p5_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_p5"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    return hdr(r.json()["token"])


# ---------------------------------------------------------------- email log and resend
class TestEmailLog:
    @pytest.fixture(scope="class", autouse=True)
    def rows(self, admin):
        tag = uuid.uuid4().hex[:8]
        now = datetime.now(timezone.utc)
        rows = [
            {"email_id": f"TESTp5a{tag}", "to": f"orig_{tag}@example.com", "subject": f"TEST p5 {tag}", "kind": "refund_receipt",
             "html": "<p>TEST receipt</p>", "status": "failed", "attempts": 4, "http_status": 429, "reason": "rate_limited",
             "provider_id": None, "resend_of": None, "created_at": (now - timedelta(seconds=30)).isoformat()},
            {"email_id": f"TESTp5b{tag}", "to": f"ok_{tag}@example.com", "subject": f"TEST p5 {tag}", "kind": "gift_reminder",
             "html": "<p>TEST</p>", "status": "sent", "attempts": 1, "http_status": 200, "reason": "", "provider_id": "x",
             "resend_of": None, "created_at": (now - timedelta(seconds=20)).isoformat()},
            {"email_id": f"TESTp5c{tag}", "to": f"old_{tag}@example.com", "subject": f"TEST p5 {tag}", "status": "failed",
             "attempts": 3, "http_status": 429, "reason": "rate_limited", "created_at": (now - timedelta(seconds=10)).isoformat()},
        ]
        mdb.email_log.insert_many([dict(r) for r in rows])
        # Resends see a provider 429 (fast backoff), so no real email goes out.
        assert requests.put(f"{API}/admin/email/test-hooks", headers=admin, json={"force_429": True, "fast_backoff": True}, timeout=T).status_code == 200
        yield {r["email_id"][6]: r for r in rows}
        requests.put(f"{API}/admin/email/test-hooks", headers=admin, json={"force_429": False, "fast_backoff": False}, timeout=T)
        mdb.email_log.delete_many({"subject": f"TEST p5 {tag}"})  # test-only cleanup of this test's own rows

    def get(self, admin, **params):
        r = requests.get(f"{API}/admin/email/log", headers=admin, params={"limit": 500, **params}, timeout=T)
        assert r.status_code == 200, r.text
        return r.json()

    def test_newest_first_with_columns_and_no_content(self, admin, rows):
        log = self.get(admin)
        times = [x["created_at"] for x in log]
        assert times == sorted(times, reverse=True)
        mine = {x["email_id"]: x for x in log if x["email_id"] in {r["email_id"] for r in rows.values()}}
        assert len(mine) == 3
        for x in mine.values():
            assert {"created_at", "kind", "to", "status", "attempts", "reason", "resendable"} <= set(x) and "html" not in x
        assert mine[rows["a"]["email_id"]]["resendable"] is True
        assert mine[rows["b"]["email_id"]]["resendable"] is False  # sent
        assert mine[rows["c"]["email_id"]]["resendable"] is False and mine[rows["c"]["email_id"]]["kind"] == "email"  # no stored content

    def test_filters_by_status_and_type(self, admin, rows):
        failed = self.get(admin, status="failed")
        assert failed and all(x["status"] == "failed" for x in failed)
        receipts = self.get(admin, kind="refund_receipt")
        assert receipts and all(x["kind"] == "refund_receipt" for x in receipts)
        assert rows["a"]["email_id"] in {x["email_id"] for x in receipts}
        types = requests.get(f"{API}/admin/email/types", headers=admin, timeout=T).json()
        assert {"gift_reminder", "refund_receipt", "plan_ending", "new_chapter"} <= {t["id"] for t in types}

    def test_resend_same_address_adds_linked_row(self, admin, rows):
        a = rows["a"]
        r = requests.post(f"{API}/admin/email/log/{a['email_id']}/resend", headers=admin, json={"to": a["to"]}, timeout=T)
        assert r.status_code == 200, r.text
        new = r.json()
        assert new["resend_of"] == a["email_id"] and new["to"] == a["to"] and new["email_id"] != a["email_id"]
        assert new["status"] == "failed" and new["reason"] == "rate_limited" and new["attempts"] == 4  # the failure reason is shown
        stored = mdb.email_log.find_one({"email_id": new["email_id"]})
        assert stored["html"] == a["html"] and stored["subject"] == a["subject"] and stored["kind"] == a["kind"]  # same content
        orig = mdb.email_log.find_one({"email_id": a["email_id"]}, {"_id": 0})
        assert orig == a  # the original row is unchanged

    def test_resend_to_changed_address(self, admin, rows):
        a, to = rows["a"], f"new_{uuid.uuid4().hex[:6]}@example.com"
        new = requests.post(f"{API}/admin/email/log/{a['email_id']}/resend", headers=admin, json={"to": to}, timeout=T).json()
        assert new["to"] == to and new["resend_of"] == a["email_id"]
        assert mdb.email_log.find_one({"email_id": a["email_id"]}, {"_id": 0})["to"] == a["to"]

    def test_invalid_address_is_blocked_and_nothing_sent(self, admin, rows):
        a = rows["a"]
        before = mdb.email_log.count_documents({"resend_of": a["email_id"]})
        for bad in ("not-an-email", "a@b", "two@@example.com", ""):
            r = requests.post(f"{API}/admin/email/log/{a['email_id']}/resend", headers=admin, json={"to": bad}, timeout=T)
            assert r.status_code == 400 and r.json()["detail"] == "Enter a valid email address"
        assert mdb.email_log.count_documents({"resend_of": a["email_id"]}) == before

    def test_only_failed_rows_with_content_resend(self, admin, rows):
        assert requests.post(f"{API}/admin/email/log/{rows['b']['email_id']}/resend", headers=admin, json={"to": "x@example.com"}, timeout=T).status_code == 409
        assert requests.post(f"{API}/admin/email/log/{rows['c']['email_id']}/resend", headers=admin, json={"to": "x@example.com"}, timeout=T).status_code == 409

    def test_non_admin_gets_403(self, rows):
        h = player()
        assert requests.get(f"{API}/admin/email/log", headers=h, timeout=T).status_code == 403
        assert requests.get(f"{API}/admin/email/types", headers=h, timeout=T).status_code == 403
        assert requests.post(f"{API}/admin/email/log/{rows['a']['email_id']}/resend", headers=h, json={"to": "x@example.com"}, timeout=T).status_code == 403


# ---------------------------------------------------------------- guided first day
def g(h, cid):
    r = requests.get(f"{API}/ww/campaigns/{cid}/guide", headers=h, timeout=T)
    assert r.status_code == 200, r.text
    return r.json()


def take(h, cid, action_id):
    v = r3.view(h, cid)
    cap = next(c for c in r3.caps(v) if (c.get("action") or {}).get("action_id") == action_id)
    res = r3.act(h, cid, v, title=cap["title"])
    assert res.get("status") == "completed_successfully", res


def listed_ids(h, cid):
    return {c["capability_id"]: (c.get("action") or {}).get("action_id") for c in r3.caps(r3.view(h, cid))}


def hyw(h):
    opts = requests.get(f"{API}/ww/starts/hyw-1415/options", headers=h, timeout=T).json()
    r = requests.post(f"{API}/ww/starts/hyw-1415/create", headers=h, timeout=T, json={
        "name": "TEST_p5 1415", "starting_scenario_id": opts.get("default_scenario_id") or "individual", "selection_digest": opts["selection_digest"],
        "creation_mode": "quick", "request_id": r3.rid(),
        "character": {"kind": "new", "name": "TEST Hal", "species": "human", "background": "", "opening_id": "quay-contact-decision-v1"}})
    r.raise_for_status()
    return r.json()["campaign_id"]


class TestGuide:
    def test_first_rise_game_walkthrough_highlights_only_listed_actions(self):
        h = player()
        assert g(h, hyw(h)) == {"show": False}  # never in 1415
        cid, _ = r3.create(h)
        path = [("camp", "walk_clearing"), ("camp", "found"), ("shelter", "build"), ("shelter", "wait_hour"), ("food", "forage")]
        for step, action in path:
            out = g(h, cid)
            assert out["show"] and not out["complete"] and out["next"]["id"] == step, out
            assert [s["label"] for s in out["steps"]] == ["Found your camp", "Build shelter", "Get food"]
            assert out["next"]["highlight"] == action and out["next"]["tip"]
            assert listed_ids(h, cid).get(out["next"]["highlight_capability_id"]) == action  # an action the engine lists now
            take(h, cid, action)
        done = g(h, cid)
        assert done["show"] and done["complete"] and all(s["done"] for s in done["steps"])
        assert g(h, cid) == {"show": False}  # closed after "First day complete"
        assert requests.get(f"{API}/ww/guide", headers=h, timeout=T).json()["status"] == "complete"
        cid2, _ = r3.create(h)
        assert g(h, cid2) == {"show": False}

    def test_skip_is_permanent_until_replay(self):
        h = player()
        cid, _ = r3.create(h)
        assert g(h, cid)["show"]
        assert requests.post(f"{API}/ww/guide/skip", headers=h, timeout=T).json()["status"] == "skipped"
        assert g(h, cid) == {"show": False}
        cid2, _ = r3.create(h)
        assert g(h, cid2) == {"show": False}
        st = requests.post(f"{API}/ww/guide/replay", headers=h, timeout=T).json()
        assert st["status"] == "active" and st["replay"] is True
        out = g(h, cid2)  # the next Rise game opened gets the guide, from its first unticked step
        assert out["show"] and out["next"]["id"] == "camp"
        assert g(h, cid) == {"show": False}

    def test_no_highlight_when_the_engine_does_not_list_the_action(self):
        view = {"settlement": {"location": "clearing", "camp": None, "projects": []},
                "intent_control": {"capabilities": [{"capability_id": "cap-1", "operation_id": "x", "action": {"action_id": "wait_hour"}}]}}
        nxt = guide.next_step(view, guide.progress(view, []))
        assert nxt["id"] == "camp" and nxt["highlight"] is None and nxt["highlight_capability_id"] is None and nxt["tip"]

    def test_food_ticks_only_from_engine_text(self):
        v = {"settlement": {"camp": {"shelter_places": 2}}}
        assert guide.progress(v, ["You spend an hour foraging at the edge of the clearing and bring back 1 portion to your stores."])["food"]
        assert guide.progress(v, ["Steward Elin lends you 4 grain portions."])["food"]
        assert not guide.progress(v, ["TEST_Ada and household eat from the household stores.", "3600 elapsed seconds pass."])["food"]


# ---------------------------------------------------------------- voices
class TestVoices:
    def test_four_distinct_voices_in_tts_requests(self):
        h = player()
        got = {}
        for speaker in ("elin", "oren", None, "founder"):
            r = requests.post(f"{API}/voice/tts", headers=h, json={"text": "Good day.", "speaker": speaker}, timeout=T)
            assert r.status_code == 200, r.text
            got[speaker] = (r.json()["role"], r.json()["voice"])
        assert got == {"elin": ("elin", "shimmer"), "oren": ("oren", "onyx"), None: ("narrator", "fable"), "founder": ("default", "alloy")}
        assert len({v for _, v in got.values()}) == 4

    def test_cast_is_admin_only_and_must_stay_distinct(self, admin):
        h = player()
        body = {"elin": "shimmer", "oren": "onyx", "narrator": "fable", "default": "alloy"}
        assert requests.put(f"{API}/admin/voice/cast", headers=h, json=body, timeout=T).status_code == 403
        r = requests.put(f"{API}/admin/voice/cast", headers=admin, json={**body, "default": "fable"}, timeout=T)
        assert r.status_code == 400
        assert requests.get(f"{API}/voice/cast", headers=h, timeout=T).json()["cast"] == body

    def test_forced_tts_failure_is_a_clean_503(self, admin):
        body = {"elin": "shimmer", "oren": "onyx", "narrator": "fable", "default": "alloy"}
        assert requests.put(f"{API}/admin/voice/cast", headers=admin, json={**body, "force_tts_failure": True}, timeout=T).status_code == 200
        try:
            r = requests.post(f"{API}/voice/tts", headers=player(), json={"text": "Good day.", "speaker": "elin"}, timeout=T)
            assert r.status_code == 503 and "play continues" in r.json()["detail"]
        finally:
            requests.put(f"{API}/admin/voice/cast", headers=admin, json=body, timeout=T)
