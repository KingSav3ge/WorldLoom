# WorldLoom phase 1: name (REQ-91..103), engine 3.5.9.9 (REQ-107..110), last provision (REQ-111),
# per-line speakers (REQ-112..115), household sheet pass-through (REQ-118), openapi (REQ-119).
import json
import sys
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from test_worldward_engine import API, T, hdr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sustained_play import Journey  # noqa: E402

DAY = 86400


def player():
    r = requests.post(f"{API}/auth/register", json={"email": f"test_wl_{uuid.uuid4().hex[:8]}@example.com",
                                                     "password": "Passw0rd!!", "name": "TEST_wl"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    return hdr(r.json()["token"])


def test_status_and_openapi_say_worldloom():
    assert requests.get(f"{API}/", timeout=T).json()["app"] == "WorldLoom"
    spec = requests.get(f"{API}/openapi.json", timeout=T).json()
    assert spec["info"]["title"] == "WorldLoom"
    for path in ("/api/ww/status", "/api/ww/campaigns/{cid}", "/api/ww/campaigns/{cid}/results", "/api/ww/rise/create",
                 "/api/ww/whats-new", "/api/ww/release-notes", "/api/ww/admin/sustained-play"):
        assert path in spec["paths"], path


def test_engine_is_3599_from_worldloom():
    vendor = json.loads(Path("/app/worldward/VENDOR.json").read_text())
    assert vendor["version"] == json.loads(Path("/app/worldward/VERSION.json").read_text())["version"] and vendor["source_repository"] == "KingSav3ge/WorldLoom"
    st = requests.get(f"{API}/ww/status", headers=player(), timeout=T).json()
    assert st["build"]["edition"] == vendor["version"]
    assert st["refresh"]["state"] in ("current", "updated")
    for script in ("refresh_worldward.sh", "vendor_fulcrum.py"):
        text = (Path("/app/scripts") / script).read_text()
        assert "KingSav3ge/WorldLoom" in text and "KingSav3ge/WorldWard" not in text


@pytest.fixture(scope="module")
def rise_game():
    """A rise-needs-3 game played by the sustained-play policy past day 3 (engine-listed actions only)."""
    j = Journey(dotenv_values("/app/backend/.env")["JOURNEY_API_URL"])
    j.register()
    cid = j.rise()
    return j, cid


def test_household_sheet_passed_through(rise_game):
    j, cid = rise_game
    data = j.ok("GET", f"/ww/campaigns/{cid}")
    sheet = data["household"]
    assert sheet == data["view"]["settlement"]["household"]
    assert sheet["schema"] == "fulcrum-household-1" and sheet["campaign"] == "rise-settlement"
    for section in ("health", "skills", "animals"):
        assert sheet["sections"][section]["available"] is False and sheet["sections"][section]["note"]


def test_last_provision_is_the_newest(rise_game):
    j, cid = rise_game
    s = j.view(cid)["settlement"]
    if s["provision"] is None:
        pytest.skip("the founder is away from the stores; the engine shows no provision there")
    assert s["elapsed_seconds"] >= 3 * DAY
    assert s["provision"]["at"] > DAY  # not stuck on day one
    assert s["provision"]["at"] <= s["elapsed_seconds"]


def test_receipts_carry_engine_lines(rise_game):
    j, cid = rise_game
    receipts = j.view(cid)["settlement"]["receipts"]
    labelled = [x for x in receipts if x.get("lines")]
    speakers = {line["speaker"] for x in labelled for line in x["lines"]}
    assert {"elin", "oren"} <= speakers
    for x in labelled:
        assert " ".join(line["text"] for line in x["lines"]) == x["text"]  # wording unchanged
        assert all(line["kind"] in ("reported", "narration") for line in x["lines"])
    results = j.ok("GET", f"/ww/campaigns/{cid}/results")
    elin = next(x for x in labelled if any(line["speaker"] == "elin" for line in x["lines"]))
    assert any(elin["text"] in r["text"] for r in results)  # the feed entry the cast reads from


def test_cast_voices_for_line_speakers():
    h = player()
    for speaker, role in (("elin", "elin"), ("oren", "oren"), (None, "narrator")):
        r = requests.post(f"{API}/voice/tts", headers=h, timeout=T, json={"text": "Test line.", "engine": "openai", "speaker": speaker})
        assert r.status_code == 200, r.text
        assert r.json()["role"] == role
