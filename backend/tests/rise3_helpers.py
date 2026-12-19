# Helpers to drive a rise-needs-3 game through /api/ww/* (the engine decides every outcome).
import json
import os
import uuid
from pathlib import Path

import requests

from dotenv import dotenv_values

# The preview URL from the environment, else from frontend/.env (so the helpers run without exporting it).
BASE = (os.environ.get("REACT_APP_BACKEND_URL") or dotenv_values(Path(__file__).resolve().parents[2] / "frontend" / ".env")["REACT_APP_BACKEND_URL"]).rstrip("/")
API = f"{BASE}/api"
T = 120


def rid():
    return f"TEST-{uuid.uuid4().hex[:16]}"


def register():
    email = f"test_r3_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_r3"}, timeout=T)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['token']}"}


CHOICES = {"founder_name": "TEST_Ada", "household_name": "TEST_Ada household", "settlement_name": "Fernhold",
           "region_name": "Greywater Reach", "date_label": "Spring, Year 1", "company": "solo", "permission": "held",
           "supplies": "basic", "needs_profile": "rise-needs-3", "template_id": "R00"}


def preview(h, **over):
    return requests.post(f"{API}/ww/rise/preview", headers=h, json={"choices": {**CHOICES, **over}}, timeout=T)


def create(h, **over):
    pv = preview(h, **over)
    pv.raise_for_status()
    pv = pv.json()
    r = requests.post(f"{API}/ww/rise/create", headers=h, timeout=T, json={
        "name": "TEST_rise3", "choices": pv["choices"], "review_digest": pv["review_digest"], "request_id": rid(), "creation_mode": "quick"})
    r.raise_for_status()
    return r.json()["campaign_id"], pv


def view(h, cid):
    r = requests.get(f"{API}/ww/campaigns/{cid}", headers=h, timeout=T)
    r.raise_for_status()
    return r.json()["view"]


def caps(v):
    return [c for c in v["intent_control"]["capabilities"] if c["operation_id"] != "record_player_action"]


def act(h, cid, v, op_id=None, title=None):
    cap = next(c for c in caps(v) if (op_id and c["operation_id"] == op_id) or (title and c["title"] == title))
    body = {"actor": v["actor_id"], "revision": v["revision"], "view_token": v["intent_control"]["view_token"],
            "request_id": rid(), "intention": cap.get("authored_intention") or cap["title"], "capability_id": cap["capability_id"]}
    p = requests.post(f"{API}/ww/campaigns/{cid}/engine/intent/prepare", headers=h, json=body, timeout=T)
    p.raise_for_status()
    e = requests.post(f"{API}/ww/campaigns/{cid}/engine/intent/execute", headers=h, timeout=T,
                      json={"actor": v["actor_id"], "request_id": p.json()["request_id"], "explicitly_accepted": True})
    if e.status_code == 400:  # the engine refused: nothing changed
        return {"status": "refused", "error": e.json().get("detail")}
    e.raise_for_status()
    return e.json()


def text_of(res):
    return (res.get("presentation") or {}).get("text") or (res.get("outcome") or {}).get("summary") or ""


if __name__ == "__main__":
    h = register()
    cid, pv = create(h)
    v = view(h, cid)
    print(json.dumps({k: (type(x).__name__) for k, x in v.items()}, indent=0))
    print([(c["operation_id"], c["title"]) for c in caps(v)])
    print(json.dumps(v.get("settlement"), indent=1)[:4000])
