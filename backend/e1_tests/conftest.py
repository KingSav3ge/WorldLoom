import hashlib, hmac, json, os, time, uuid
import httpx, pytest
from dotenv import dotenv_values
from pymongo import MongoClient

API = "http://localhost:8001/api"
T = 90
ENV = {**dotenv_values("/app/backend/.env"), **os.environ}
mdb = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
PLAN = "sub-elevenlabs-narration"


def rid():
    return "tscheck" + uuid.uuid4().hex[:16]


def hdr(tok):
    return {"Authorization": f"Bearer {tok}"}


def login(email, pw):
    r = httpx.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=T)
    assert r.status_code == 200, r.text
    return hdr(r.json()["token"])


def new_user(slug):
    email = f"tscheck-{slug}-{uuid.uuid4().hex[:8]}@example.com"
    r = httpx.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": f"tscheck-{slug}"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    h = hdr(r.json()["token"]) if r.json().get("token") else login(email, "Passw0rd!!")
    return h, httpx.get(f"{API}/auth/me", headers=h, timeout=T).json()["user_id"]


@pytest.fixture(scope="session")
def admin():
    return login(ENV["ADMIN_USERNAME"], ENV["ADMIN_PASSWORD"])


def create_hyw(h):
    o = httpx.get(f"{API}/ww/starts/hyw-1415/options", headers=h, timeout=T).json()
    r = httpx.post(f"{API}/ww/starts/hyw-1415/create", headers=h, timeout=T, json={
        "name": "tscheck-share", "starting_scenario_id": o.get("default_scenario_id") or "individual",
        "selection_digest": o["selection_digest"], "request_id": rid(), "creation_mode": "quick",
        "character": {"kind": "new", "name": "tscheck Will", "species": "human", "background": "", "opening_id": "quay-deadline-v1"}})
    assert r.status_code == 200, r.text
    return r.json()["campaign_id"]


def view(h, cid):
    r = httpx.get(f"{API}/ww/campaigns/{cid}", headers=h, timeout=T)
    assert r.status_code == 200, r.text
    return r.json()["view"]


def play_one(h, cid):
    v = view(h, cid)
    cap = v["intent_control"]["capabilities"][0]
    body = {"actor": v["actor_id"], "revision": v["revision"], "view_token": v["intent_control"]["view_token"],
            "request_id": rid(), "intention": cap.get("authored_intention") or "tscheck intent", "capability_id": cap["capability_id"]}
    r = httpx.post(f"{API}/ww/campaigns/{cid}/engine/intent/prepare", headers=h, json=body, timeout=T)
    assert r.status_code == 200, r.text
    r = httpx.post(f"{API}/ww/campaigns/{cid}/engine/intent/execute", headers=h, timeout=T,
                   json={"actor": v["actor_id"], "request_id": r.json()["request_id"], "explicitly_accepted": True})
    assert r.status_code == 200, r.text


@pytest.fixture(scope="session")
def webhook_secret():
    if ENV.get("STRIPE_WEBHOOK_SECRET"):
        yield ENV["STRIPE_WEBHOOK_SECRET"]; return
    doc = mdb.app_settings.find_one({"key": "stripe_webhook_secret"})
    if doc and doc.get("value"):
        yield doc["value"]; return
    s = "whsec_tscheck_local_only"
    mdb.app_settings.insert_one({"key": "stripe_webhook_secret", "value": s, "tscheck": True})
    try:
        yield s
    finally:
        mdb.app_settings.delete_one({"key": "stripe_webhook_secret", "tscheck": True})


def send_webhook(secret, event):
    payload = json.dumps(event); ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.{payload}".encode(), hashlib.sha256).hexdigest()
    return httpx.post(f"{API}/webhook/stripe", content=payload, timeout=T,
                      headers={"Stripe-Signature": f"t={ts},v1={sig}", "Content-Type": "application/json"})
