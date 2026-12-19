# Phase 7: Household tour (REQ-140..147), engine update notice (REQ-150..162).
# The update tests run real engine refreshes (about 1-2 min each); run this file on its own (-n 0).
import base64
import json
import os
import subprocess
import time
import uuid
from pathlib import Path

import httpx
import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

from test_worldward_engine import API, T, hdr, admin_login, login

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sustained_play import Journey, RISE_CHOICES as RISE  # noqa: E402

ENV = {**dotenv_values("/app/backend/.env"), **os.environ}
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def player(tag="p7"):
    r = requests.post(f"{API}/auth/register", json={"email": f"test_{tag}_{uuid.uuid4().hex[:8]}@example.com", "password": "Passw0rd!!", "name": f"TEST_{tag}"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    return hdr(r.json()["token"])


def new_rise(h, name="TEST p7 Rise"):
    pv = requests.post(f"{API}/ww/rise/preview", headers=h, json={"choices": RISE}, timeout=T).json()
    r = requests.post(f"{API}/ww/rise/create", headers=h, timeout=T, json={"name": name, "choices": pv["choices"], "review_digest": pv["review_digest"],
                                                                     "request_id": uuid.uuid4().hex[:20], "creation_mode": "quick"})
    assert r.status_code == 200, r.text
    return r.json()["campaign_id"]


def new_1415(h):
    opts = requests.get(f"{API}/ww/starts/hyw-1415/options", headers=h, timeout=T).json()
    r = requests.post(f"{API}/ww/starts/hyw-1415/create", headers=h, timeout=T, json={
        "name": "TEST p7 1415", "starting_scenario_id": opts.get("default_scenario_id") or "individual", "selection_digest": opts["selection_digest"],
        "creation_mode": "quick", "request_id": uuid.uuid4().hex[:20],
        "character": {"kind": "new", "name": "TEST Hal", "species": "human", "background": "", "opening_id": "quay-contact-decision-v1"}})
    assert r.status_code == 200, r.text
    return r.json()["campaign_id"]


@pytest.fixture(scope="module")
def played():
    """A Rise game played past 3 days by the sustained-play policy (engine-listed actions only)."""
    j = Journey(ENV["JOURNEY_API_URL"])
    j.register()
    return j, j.rise()


def _engine_texts(view, results):
    cc = (view.get("communication_control") or {}).get("received_sources") or {}
    texts = {r["text"] for r in cc.get("records") or []}
    texts |= {line["text"] for x in (view.get("settlement") or {}).get("receipts") or [] for line in x.get("lines") or []}
    texts |= {r.get("utterance") for r in results if r.get("utterance")}
    return texts


# ---------------------------------------------------------------- Household tour
def test_household_tour_state():
    h = player("p7t")
    assert requests.get(f"{API}/ww/household-tour", headers=h, timeout=T).json()["show"] is True
    assert requests.post(f"{API}/ww/household-tour/seen", headers=h, json={"how": "later"}, timeout=T).status_code == 422
    r = requests.post(f"{API}/ww/household-tour/seen", headers=h, json={"how": "skipped"}, timeout=T).json()
    assert r["show"] is False and r["status"] == "seen" and r["how"] == "skipped"
    assert requests.get(f"{API}/ww/household-tour", headers=h, timeout=T).json()["show"] is False  # any game, any device
    assert requests.post(f"{API}/ww/household-tour/replay", headers=h, timeout=T).json()["show"] is True
    assert requests.post(f"{API}/ww/household-tour/seen", headers=h, json={"how": "finished"}, timeout=T).json()["how"] == "finished"


# ---------------------------------------------------------------- Engine update notice
U = f"{API}/ww/admin/engine-update"


@pytest.fixture(scope="module")
def admin():
    h = hdr(login(*admin_login()))
    yield h
    requests.put(f"{U}/hooks", headers=h, json={}, timeout=T)


def _wait(h, limit=600):
    for _ in range(limit // 3):
        d = requests.get(U, headers=h, timeout=T).json()
        if not d["updating"]:
            return d
        time.sleep(3)
    raise AssertionError("update did not finish")


def test_startup_only_checks():
    """REQ-160: backend start checks main and never swaps; only Update now installs a new engine."""
    text = Path("/app/backend/server.py").read_text()
    src = text[text.index("async def _start_engine"):text.index('@app.on_event("shutdown")')]
    assert "refresh_engine" not in src and "run_check" in src
    st = DB.engine_update.find_one({"key": "startup"})
    assert st and st["status"] in ("up_to_date", "update_available", "failed")
    refreshed = json.loads(Path("/app/worldward_data/refresh_status.json").read_text())["checked_at"]
    if refreshed > st["checked_at"]:
        pytest.skip("an admin or test refresh ran after the last backend start")
    assert refreshed < st["checked_at"]


def test_update_admin_only(admin):
    p = player("p7u")
    assert requests.get(U, headers=p, timeout=T).status_code == 403
    assert requests.post(f"{U}/update", headers=p, timeout=T).status_code == 403
    assert requests.put(f"{U}/hooks", headers=p, json={"force_fail": True}, timeout=T).status_code == 403


def test_check_up_to_date(admin):
    requests.put(f"{U}/hooks", headers=admin, json={}, timeout=T)
    d = requests.post(f"{U}/check", headers=admin, timeout=60).json()
    assert d["check"]["status"] == "up_to_date", d["check"]
    assert d["check"]["main_edition"] == d["running_edition"] and not d["banner"]["show"] and d["check"]["checked_at"]


def test_newer_main_banner_admin_only(admin):
    requests.put(f"{U}/hooks", headers=admin, json={"fake_main_edition": "9.9.9"}, timeout=T)
    d = requests.post(f"{U}/check", headers=admin, timeout=60).json()
    assert d["banner"] == {"show": True, "text": f"WorldLoom 9.9.9 is available (running {d['running_edition']})"}
    assert requests.get(U, headers=player("p7v"), timeout=T).status_code == 403


def test_expired_connection_check_fails(admin):
    requests.put(f"{U}/hooks", headers=admin, json={"fake_expired": True}, timeout=T)
    d = requests.post(f"{U}/check", headers=admin, timeout=60).json()
    assert d["check"]["status"] == "failed" and "connection_expired" in d["check"]["reason"]
    assert requests.get(f"{API}/ww/status", headers=admin, timeout=T).json()["ready"] is True
    requests.put(f"{U}/hooks", headers=admin, json={}, timeout=T)


def test_forced_failure_keeps_engine_and_single_flight(admin, played):
    j, cid = played
    running = requests.get(U, headers=admin, timeout=T).json()["running_edition"]
    requests.put(f"{U}/hooks", headers=admin, json={"force_fail": True, "fake_main_edition": "9.9.9"}, timeout=T)
    first = requests.post(f"{U}/update", headers=admin, timeout=T).json()
    second = requests.post(f"{U}/update", headers=admin, timeout=T).json()
    assert first["started"] is True and second["started"] is False and second["updating"] is True
    d = _wait(admin)
    assert d["update"]["status"] == "failed" and "forced failure" in d["update"]["reason"]
    assert d["running_edition"] == running and d["update"]["from_edition"] == running
    assert j.view(cid)["id"] == cid  # Q-44: campaigns still open


def test_update_success_hides_banner(admin, played):
    j, cid = played
    requests.put(f"{U}/hooks", headers=admin, json={"fake_main_edition": "9.9.9"}, timeout=T)
    assert requests.post(f"{U}/update", headers=admin, timeout=T).json()["started"] is True
    d = _wait(admin)
    assert d["update"]["status"] == "succeeded", d["update"]
    assert d["update"]["to_edition"] == d["running_edition"] and not d["banner"]["show"]
    assert d["hooks"]["fake_main_edition"] is None
    assert j.view(cid)["id"] == cid


def test_cron_engine_check():
    assert requests.post(f"{API}/cron/engine-check", json={"run_id": "x"}, timeout=T).status_code == 401
    r = requests.post(f"{API}/cron/engine-check", timeout=T, json={"run_id": f"test-{uuid.uuid4().hex}"},
                      headers={"Authorization": f"Bearer {ENV['WEBHOOK_CRON_SECRET']}"})
    assert r.status_code == 200 and r.json()["accepted"] is True


def test_token_found_nowhere(admin):
    """Q-45: after a check and an update, the GitHub token is in no file, log, git config, Mongo or API response."""
    tok = httpx.post(f"{ENV.get('INTEGRATION_PROXY_URL') or 'https://integrations.emergentagent.com'}/connectors/v2/access-token",
                     headers={"Authorization": f"Bearer {ENV['EMERGENT_LLM_KEY']}"}, json={"connection_id": ENV["GITHUB_CONNECTION_ID"]}, timeout=20).json()["access_token"]
    needles = [tok, base64.b64encode(f"x-access-token:{tok}".encode()).decode()]
    api_text = json.dumps(requests.get(U, headers=admin, timeout=T).json()) + json.dumps(requests.get(f"{API}/ww/status", headers=admin, timeout=T).json())
    mongo_text = "".join(json.dumps(list(DB[c].find({}, {"_id": 0}).limit(5000)), default=str) for c in DB.list_collection_names())
    for n in needles:
        assert n not in api_text and n not in mongo_text
        hits = subprocess.run(["grep", "-rlF", "--binary-files=text", n, "/app/backend", "/app/scripts", "/app/worldward_data", "/var/log/supervisor",
                               "/app/upstream_ww/WorldWard/.git/config", "/app/.git/config", "/app/memory", "/app/test_reports"], capture_output=True, text=True)
        assert hits.stdout.strip() == "", hits.stdout
