# Phase 7: People tab (REQ-130..138): only this player's engine records, owner-checked.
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


# ---------------------------------------------------------------- People
def test_people_rise_faithful(played):
    j, cid = played
    d = j.ok("GET", f"/ww/campaigns/{cid}/people")
    assert d["note"] == "WorldLoom shows only what your character has seen or been told."
    ids = {p["id"] for p in d["people"]}
    assert {"elin", "oren", "founder"} <= ids
    sheet = {m["id"]: m["name"] for m in j.ok("GET", f"/ww/campaigns/{cid}")["household"]["members"]}
    for p in d["people"]:
        assert p["household"] == (p["id"] in sheet)
    for mid, name in sheet.items():  # REQ-131: household members from the engine's sheet, no invented lines
        m = next(p for p in d["people"] if p["id"] == mid)
        assert m["name"] == name and m["household"] is True
        if m["entries"][0]["kind"] == "household":
            assert m["first_met"] == {"how": "Your household", "at_start": True, "at_seconds": None, "sequence": None}
            assert m["line_count"] == 0 and m["entries"] == [{"kind": "household", "text": None, "said": False, "sequence": None,
                                                              "at_seconds": None, "at_start": True, "source": "household sheet"}]
    assert next(p for p in d["people"] if p["id"] == "founder")["you"] is True
    view = j.view(cid)
    results = list(DB.ww_results.find({"campaign_id": cid}, {"_id": 0}))
    texts = _engine_texts(view, results)
    for p in d["people"]:
        assert p["relationship"] == "Not recorded yet"
        assert p["first_met"]["how"] and p["line_count"] == sum(1 for e in p["entries"] if e["said"])
        for e in p["entries"]:
            assert e["text"] is None or e["text"] in texts, e  # Q-40: nothing outside this player's engine records
        seqs = [e["sequence"] for e in p["entries"] if e["sequence"] is not None]
        assert seqs == sorted(seqs)  # oldest to newest
    oren = next(p for p in d["people"] if p["id"] == "oren")
    assert oren["first_met"]["at_start"] and oren["entries"][0]["text"] == "I am Oren."
    assert any("Oren gives you 2 grain portions" in e["text"] for e in oren["entries"] if e["text"])


def test_people_other_player_refused(played):
    j, cid = played
    other = player("p7b")
    r = requests.get(f"{API}/ww/campaigns/{cid}/people", headers=other, timeout=T)
    assert r.status_code in (403, 404)
    mine = new_rise(other, "TEST p7 B Rise")
    names = {p["id"] for p in requests.get(f"{API}/ww/campaigns/{mine}/people", headers=other, timeout=T).json()["people"]}
    assert names <= {"elin", "oren", "founder"}  # only B's own records (introductions at B's start, B's household)
    assert requests.get(f"{API}/ww/campaigns/{cid}/people", timeout=T).status_code in (401, 403)


def test_people_1415_only_met():
    h = player("p7c")
    cid = new_1415(h)
    d = requests.get(f"{API}/ww/campaigns/{cid}/people", headers=h, timeout=T).json()
    view = requests.get(f"{API}/ww/campaigns/{cid}", headers=h, timeout=T).json()["view"]
    texts = _engine_texts(view, [])
    me = {a["id"] for a in view["controlled_actors"]}
    for p in d["people"]:
        assert p["id"] not in me and all(e["text"] in texts for e in p["entries"] if e["text"])
        assert p["relationship"] == "Not recorded yet"


def test_people_empty_and_trashed():
    from people import collect
    assert collect({"actor_id": "founder", "controlled_actors": [{"id": "founder"}]}, []) == []
    sheet_only = collect({"actor_id": "founder", "controlled_actors": [{"id": "founder"}],
                          "settlement": {"household": {"members": [{"id": "founder", "name": "Ada"}, {"id": "kin-1", "name": "Bram"}]}}}, [])
    assert [(p["id"], p["name"], p["you"], p["household"], p["line_count"]) for p in sheet_only] == [("founder", "Ada", True, True, 0), ("kin-1", "Bram", False, True, 0)]
    h = player("p7d")
    cid = new_rise(h)
    assert requests.post(f"{API}/ww/campaigns/{cid}/trash", headers=h, timeout=T).status_code == 200
    assert requests.get(f"{API}/ww/campaigns/{cid}/people", headers=h, timeout=T).json()["people"] == []
