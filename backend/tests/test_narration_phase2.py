# Phase 2 narration (REQ-33..39, Q-7, Q-8): caps, spend limit, provider-failure fallback, grounding check,
# retry without re-running the engine, call logging, and the admin-only settings. One class: shared settings.
import os
import sys
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, str(Path(__file__).parents[1]))
from narration import LIMIT_NOTICE, UNAVAILABLE_NOTICE, WITHHELD_NOTICE, rule_check  # noqa: E402
from test_worldward_engine import API, T, admin_login, create_hyw, hdr, login  # noqa: E402
from rise3_helpers import act, caps, register, view  # noqa: E402

load_dotenv("/app/backend/.env")
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PLAN = "sub-elevenlabs-narration"


def results(h, cid):
    return requests.get(f"{API}/ww/campaigns/{cid}/results", headers=h, timeout=T).json()


def take_actions(h, cid, n):
    for _ in range(n):
        v = view(h, cid)
        assert act(h, cid, v, title=caps(v)[0]["title"])["status"] != "refused"
    return [r for r in results(h, cid) if r.get("text")]


def narrate(h, cid, rid):
    r = requests.post(f"{API}/ww/campaigns/{cid}/results/{rid}/narrate", headers=h, timeout=150)
    assert r.status_code == 200, r.text  # narration problems never become errors that block play
    return r.json()


class TestNarration:
    @pytest.fixture(scope="class")
    def admin(self):
        return hdr(login(*admin_login()))

    @pytest.fixture(scope="class", autouse=True)
    def keep_settings(self, admin):
        before = requests.get(f"{API}/admin/narration/settings", headers=admin, timeout=T).json()
        yield
        requests.put(f"{API}/admin/narration/settings", headers=admin, json=before, timeout=T)

    @pytest.fixture(scope="class")
    def game(self):
        h = register()
        cid = create_hyw(h)
        rows = take_actions(h, cid, 4)
        return h, cid, rows

    def put(self, admin, **kw):
        base = {"free_daily_cap": 20, "plan_daily_cap": 200, "daily_spend_limit_usd": 5.0, "test_force_provider_failure": False,
                "test_force_limit": False, "test_narration_override": ""}
        r = requests.put(f"{API}/admin/narration/settings", headers=admin, json={**base, **kw}, timeout=T)
        assert r.status_code == 200, r.text
        return r.json()

    def test_settings_are_admin_only_and_default(self, admin):
        h = register()
        assert requests.get(f"{API}/admin/narration/settings", headers=h, timeout=T).status_code == 403
        assert requests.put(f"{API}/admin/narration/settings", headers=h, json={"free_daily_cap": 999}, timeout=T).status_code == 403
        s = self.put(admin)
        assert (s["free_daily_cap"], s["plan_daily_cap"], s["daily_spend_limit_usd"]) == (20, 200, 5.0)

    def test_provider_failure_fallback_then_retry_without_rerun(self, admin, game):
        h, cid, rows = game
        r0 = rows[0]
        self.put(admin, test_force_provider_failure=True)
        before_rev, before_n = view(h, cid)["revision"], len(results(h, cid))
        out = narrate(h, cid, r0["request_id"])
        assert out["status"] == "unavailable" and out["notice"] == UNAVAILABLE_NOTICE and out["narration"] is None
        row = next(x for x in results(h, cid) if x["request_id"] == r0["request_id"])
        assert row["narration_notice"] == UNAVAILABLE_NOTICE and row["text"] == r0["text"]
        # Retry: the stored result is narrated again; the engine action is not re-run.
        self.put(admin, test_narration_override=r0["text"])
        out = narrate(h, cid, r0["request_id"])
        assert out["status"] == "narrated" and out["narration"] == r0["text"]
        assert view(h, cid)["revision"] == before_rev and len(results(h, cid)) == before_n
        calls = list(mdb.narration_calls.find({"request_id": r0["request_id"]}))
        assert [c["outcome"] for c in calls if c["purpose"] == "narrate"] == ["test_failure", "ok"]
        for c in calls:
            assert {"provider", "model", "input_tokens", "output_tokens", "cost_usd", "user_id", "created_at"} <= set(c)
        assert any(c["purpose"] == "grounding" and c["provider"] == "anthropic" and c["input_tokens"] > 0 for c in calls)

    def test_grounding_failure_discards_and_logs(self, admin, game):
        h, cid, rows = game
        r1 = rows[1]
        self.put(admin, test_narration_override="Marta hands you 7 gold coins and the gate opens.")
        out = narrate(h, cid, r1["request_id"])
        assert out["status"] == "withheld" and out["notice"] == WITHHELD_NOTICE and out["narration"] is None
        row = next(x for x in results(h, cid) if x["request_id"] == r1["request_id"])
        assert row["narration"] is None and row["text"] == r1["text"]
        fail = mdb.narration_grounding_failures.find_one({"request_id": r1["request_id"]})
        assert fail and "Marta" in fail["narration"] and fail["rule_reasons"]

    def test_user_cap_then_limit_notice(self, admin, game):
        h, cid, rows = game
        me = requests.get(f"{API}/auth/me", headers=h, timeout=T).json()["user_id"]
        served = mdb.narration_events.count_documents({"user_id": me, "status": {"$in": ["narrated", "withheld"]}})
        self.put(admin, free_daily_cap=served, test_narration_override=rows[2]["text"])
        out = narrate(h, cid, rows[2]["request_id"])
        assert out["status"] == "limited" and out["notice"] == LIMIT_NOTICE
        assert mdb.narration_events.count_documents({"user_id": me, "status": {"$in": ["narrated", "withheld"]}}) == served
        # Play is not blocked: the next action still commits.
        assert len(take_actions(h, cid, 1)) == len(rows) + 1
        # The Narrator Plan cap applies to plan members.
        mdb.entitlements.insert_one({"user_id": me, "item_id": PLAN, "kind": "subscription", "provider": "stripe",
                                     "subscription_id": "sub_TEST_cap", "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False})
        try:
            self.put(admin, free_daily_cap=0, plan_daily_cap=served + 1, test_narration_override=rows[2]["text"])
            assert narrate(h, cid, rows[2]["request_id"])["status"] == "narrated"
            assert narrate(h, cid, rows[3]["request_id"])["status"] == "limited"
        finally:
            mdb.entitlements.delete_many({"user_id": me, "subscription_id": "sub_TEST_cap"})

    def test_spend_limit_and_forced_limit(self, admin, game):
        h, cid, rows = game
        self.put(admin, daily_spend_limit_usd=0)
        out = narrate(h, cid, rows[3]["request_id"])
        assert out["status"] == "limited" and out["notice"] == LIMIT_NOTICE
        ev = mdb.narration_events.find_one({"request_id": rows[3]["request_id"], "status": "limited"}, sort=[("created_at", -1)])
        assert ev["reason"] == "spend limit"
        self.put(admin, test_force_limit=True)
        assert narrate(h, cid, rows[3]["request_id"])["status"] == "limited"
        usage = requests.get(f"{API}/admin/narration/usage", headers=admin, timeout=T).json()
        assert usage["spend_usd"] >= 0 and usage["calls"]


def test_rule_check_numbers_and_names():
    src = ["Oren offers you 2 grain portions now for 2 hours of work (14400/43200 seconds worked), due in 1370 minutes."]
    assert rule_check("Oren offers you two grain portions for two hours; four of twelve hours are done, due in about 23 hours.", src) == []
    reasons = rule_check("Oren offers you five grain portions, and Marta agrees.", src)
    assert "number 5 is not in the engine text" in reasons and "name 'Marta' is not in the engine text" in reasons


def test_rule_check_accepts_faithful_time_spans():
    src = ["You owe 1 hour(s) of footpath upkeep. Oren's repair project is held (43200/86400 seconds worked). "
           "You rest for 12 hours, then walk over 30 minutes. Due in 1370 minutes."]
    ok = "You owe an hour of upkeep; half a day of his repair is done. You rest half a day, walk half an hour, due in about 23 hours."
    assert rule_check(ok, src) == []
    assert rule_check("You owe five hours of upkeep.", src) == ["number 5 is not in the engine text"]


def test_checker_flags_invented_events_and_passes_status_paraphrase():
    import asyncio
    import json as _json
    import narration as nar
    cases = {c["id"]: c for c in _json.loads((Path(__file__).parent / "narration_cases" / "cases.json").read_text())["cases"]}
    c = cases["rise-08"]
    ctx = {"user_id": "TEST_checker"}

    async def both():
        bad = await nar.ground("You accept. Oren gives you two grain portions and a lantern, and rain begins to fall.",
                               c["engine_text"], c["scene"], c["declaration"], ctx)
        good = await nar.ground(c["engine_text"].replace("(", "").replace(")", ""), c["engine_text"], c["scene"], c["declaration"], ctx)
        return bad, good
    bad, good = asyncio.run(both())
    assert bad["grounded"] is False and bad["checked_by"] == "rules+model" and bad["model_invented"]
    assert good["grounded"] is True, good
