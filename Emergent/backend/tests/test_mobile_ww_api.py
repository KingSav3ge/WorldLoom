# Mobile app (WorldLoom Expo) backend sanity: auth, library, starts, play loop, AI, chronicle, campaign lifecycle, rise
import os
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get("EXPO_PUBLIC_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
EMAIL, PW = "tester@worldloom.dev", "Loom-Test-2026"
STATE = {}


def rid():
    return uuid.uuid4().hex[:20]


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    r = sess.post(f"{API}/auth/login", json={"email": EMAIL, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    sess.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    sess.cookies.clear()
    yield sess
    # cleanup: delete only campaigns created here
    for cid in STATE.get("created", []):
        sess.post(f"{API}/ww/campaigns/{cid}/trash", timeout=30)
        sess.delete(f"{API}/ww/campaigns/{cid}", timeout=30)


# --- auth
class TestAuth:
    def test_login_and_me(self, s):
        r = s.get(f"{API}/auth/me", timeout=30)
        assert r.status_code == 200
        assert r.json().get("email", r.json().get("user", {}).get("email")) == EMAIL

    def test_wrong_password(self):
        r = requests.post(f"{API}/auth/login", json={"email": EMAIL, "password": "wrong-pw-xx"}, timeout=30)
        assert r.status_code in (400, 401)
        assert isinstance(r.json().get("detail"), str)

    def test_register_new(self):
        em = f"test_{uuid.uuid4().hex[:8]}@worldloom.dev"
        r = requests.post(f"{API}/auth/register", json={"email": em, "password": "Loom-Test-2026", "name": "TEST_mobile"}, timeout=30)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["token"] and d["user"]["email"] == em


# --- library / starts
class TestLibrary:
    def test_status_library(self, s):
        assert s.get(f"{API}/ww/status", timeout=30).json()["ready"] is True
        d = s.get(f"{API}/ww/library", timeout=30).json()
        assert d["historical"] and d["rise"]["templates"]
        assert d["build"]["edition"]

    def test_options_preview(self, s):
        o = s.get(f"{API}/ww/starts/hyw-1415/options", timeout=60)
        assert o.status_code == 200, o.text
        o = o.json()
        STATE["opt"] = o
        assert o["selection_digest"] and o["entry"]["year"] == 1415
        params = {"selection_digest": o["selection_digest"], "starting_scenario_id": o.get("default_scenario_id") or "individual",
                  "character_kind": "new", "species": "human"}
        if o.get("playable_openings"):
            params["opening_id"] = o["playable_openings"][0]["id"]
        p = s.get(f"{API}/ww/starts/hyw-1415/preview", params=params, timeout=60)
        assert p.status_code == 200, p.text
        assert p.json()["status"] == "supported_slice"

    def test_create_campaign(self, s):
        o = STATE["opt"]
        ch = {"kind": "new", "name": "TEST_Will", "species": "human", "background": ""}
        if o.get("playable_openings"):
            ch["opening_id"] = o["playable_openings"][0]["id"]
        r = s.post(f"{API}/ww/starts/hyw-1415/create", json={
            "entry_id": "hyw-1415", "name": "TEST_mobile_campaign", "starting_scenario_id": o.get("default_scenario_id") or "individual",
            "selection_digest": o["selection_digest"], "character": ch, "request_id": rid(), "creation_mode": "quick"}, timeout=90)
        assert r.status_code == 200, r.text
        cid = r.json()["campaign_id"]
        STATE["cid"] = cid
        STATE.setdefault("created", []).append(cid)
        g = s.get(f"{API}/ww/campaigns/{cid}", timeout=60).json()
        assert g["meta"]["name"] == "TEST_mobile_campaign" and g["view"]


# --- play loop
class TestPlay:
    def _view(self, s):
        return s.get(f"{API}/ww/campaigns/{STATE['cid']}", timeout=60).json()["view"]

    def test_listed_action_prepare_execute(self, s):
        v = self._view(s)
        caps = v["intent_control"]["capabilities"]
        listed = [c for c in caps if c["operation_id"] != "record_player_action"]
        assert listed, "no listed actions"
        look = next((c for c in listed if (c.get("action") or {}).get("action_id") == "look-quay"), listed[0])
        cid = STATE["cid"]
        p = s.post(f"{API}/ww/campaigns/{cid}/engine/intent/prepare", json={
            "actor": v["actor_id"], "revision": v["revision"], "request_id": rid(), "view_token": v["intent_control"]["view_token"],
            "intention": look.get("authored_intention") or look["title"], "capability_id": look["capability_id"]}, timeout=60)
        assert p.status_code == 200, p.text
        pk = p.json()
        assert pk["status"] == "prepared"
        e = s.post(f"{API}/ww/campaigns/{cid}/engine/intent/execute", json={"actor": v["actor_id"], "request_id": pk["request_id"], "explicitly_accepted": True}, timeout=90)
        assert e.status_code == 200, e.text
        assert e.json()["status"] in ("completed_successfully", "completed_unsuccessfully")
        st = s.post(f"{API}/ww/campaigns/{cid}/engine/intent/status", json={"actor": v["actor_id"], "request_id": pk["request_id"]}, timeout=60)
        assert st.status_code == 200 and st.json()["status"] == e.json()["status"]
        res = s.get(f"{API}/ww/campaigns/{cid}/results", timeout=60).json()
        assert isinstance(res, list) and len(res) >= 1
        STATE["rid"] = res[-1].get("request_id") or res[-1].get("id")

    def test_own_words_declaration_and_withdraw(self, s):
        v = self._view(s)
        rec = next(c for c in v["intent_control"]["capabilities"] if c["operation_id"] == "record_player_action")
        cid = STATE["cid"]
        p = s.post(f"{API}/ww/campaigns/{cid}/engine/intent/prepare", json={
            "actor": v["actor_id"], "revision": v["revision"], "request_id": rid(), "view_token": v["intent_control"]["view_token"],
            "intention": "TEST_ I whistle a tune", "capability_id": rec["capability_id"]}, timeout=60).json()
        assert p["status"] == "prepared"
        e = s.post(f"{API}/ww/campaigns/{cid}/engine/intent/execute", json={"actor": v["actor_id"], "request_id": p["request_id"], "explicitly_accepted": True}, timeout=90)
        assert e.json()["status"] == "declared_not_resolved", e.text
        v2 = self._view(s)
        assert v2.get("pending_declaration")
        w = s.post(f"{API}/ww/campaigns/{cid}/withdraw-declaration", json={"actor": v2["actor_id"], "revision": v2["revision"], "request_id": rid(),
                   "action_request_id": v2["pending_declaration"]["request_id"]}, timeout=60)
        assert w.status_code == 200, w.text
        assert not self._view(s).get("pending_declaration")

    def test_chronicle(self, s):
        r = s.get(f"{API}/ww/campaigns/{STATE['cid']}/chronicle", timeout=60)
        assert r.status_code == 200, r.text
        assert isinstance(r.json(), (dict, list))

    def test_heartbeat(self, s):
        assert s.post(f"{API}/ww/heartbeat", timeout=30).status_code == 200


# --- AI (real LLM)
class TestAI:
    def test_suggest(self, s):
        r = s.post(f"{API}/ww/campaigns/{STATE['cid']}/suggest", timeout=90)
        assert r.status_code == 200, r.text
        assert r.json()["capability_id"] and r.json()["reason"]

    def test_narrate(self, s):
        r = s.post(f"{API}/ww/campaigns/{STATE['cid']}/results/{STATE['rid']}/narrate", timeout=90)
        assert r.status_code == 200, r.text
        assert r.json().get("narration")


# --- lifecycle
class TestLifecycle:
    def test_archive_restore_trash_delete(self, s):
        cid = STATE["cid"]
        assert s.post(f"{API}/ww/campaigns/{cid}/archive", timeout=30).status_code == 200
        assert s.get(f"{API}/ww/campaigns/{cid}", timeout=60).json()["meta"]["status"] == "archived"
        assert s.post(f"{API}/ww/campaigns/{cid}/restore", timeout=30).status_code == 200
        assert s.get(f"{API}/ww/campaigns/{cid}", timeout=60).json()["meta"]["status"] == "active"
        assert s.post(f"{API}/ww/campaigns/{cid}/trash", timeout=30).status_code == 200
        assert s.get(f"{API}/ww/campaigns/{cid}", timeout=60).json()["meta"]["status"] == "trashed"
        d = s.delete(f"{API}/ww/campaigns/{cid}", timeout=30)
        assert d.status_code == 200, d.text
        ids = [c["campaign_id"] for c in s.get(f"{API}/ww/campaigns", timeout=30).json()]
        assert cid not in ids
        STATE["created"].remove(cid)


# --- rise
class TestRise:
    def test_rise_preview_create(self, s):
        choices = {"founder_name": "TEST_Ada", "household_name": "TEST_Ada household", "settlement_name": "Fernhold", "region_name": "Greywater Reach",
                   "date_label": "Spring, Year 1", "company": "solo", "permission": "seek", "supplies": "basic", "template_id": "R00", "needs_profile": "rise-needs-2"}
        p = s.post(f"{API}/ww/rise/preview", json={"choices": choices}, timeout=60)
        assert p.status_code == 200, p.text
        pr = p.json()
        assert pr.get("review_digest")
        c = s.post(f"{API}/ww/rise/create", json={"name": "TEST_Rise", "choices": pr.get("choices", choices), "review_digest": pr["review_digest"],
                   "request_id": rid(), "creation_mode": "quick"}, timeout=90)
        assert c.status_code == 200, c.text
        cid = c.json()["campaign_id"]
        STATE.setdefault("created", []).append(cid)
        g = s.get(f"{API}/ww/campaigns/{cid}", timeout=60).json()
        assert g["meta"]["theme"] == "settlement" and g["view"]
