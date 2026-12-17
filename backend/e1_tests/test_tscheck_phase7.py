import json
import re
import subprocess
import time

import httpx
from conftest import API, T, create_hyw, login, mdb, new_user

RISE = "65d6c21abfe57af1e0243714dad0a7ae"
TOK = re.compile(r"(ghp_|gho_|ghs_|ghu_|github_pat_)[A-Za-z0-9_]{20,}|x-access-token:[^@\s]+@")


def player():
    return login("player.test@worldloom.app", "Passw0rd!")


def test_people_rise_lists_elin_oren_oldest_first():
    r = httpx.get(f"{API}/ww/campaigns/{RISE}/people", headers=player(), timeout=T)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["note"] == "WorldLoom shows only what your character has seen or been told."
    ppl = {p["id"]: p for p in d["people"]}
    assert {"elin", "oren"} <= set(ppl)
    for p in ppl.values():
        assert p["relationship"] == "Not recorded yet" and p["first_met"]["how"]
        seqs = [e["sequence"] for e in p["entries"]]
        assert seqs == sorted(seqs)


def test_people_other_user_rejected(admin):
    h, _ = new_user("people")
    assert httpx.get(f"{API}/ww/campaigns/{RISE}/people", headers=h, timeout=T).status_code in (403, 404)


def test_people_1415_new_game_no_template_people():
    h, _ = new_user("people1415")
    cid = create_hyw(h)
    r = httpx.get(f"{API}/ww/campaigns/{cid}/people", headers=h, timeout=T)
    assert r.status_code == 200, r.text
    for p in r.json()["people"]:
        assert p["entries"], p  # only people actually heard from


def test_tour_skip_persists_and_replay():
    h, _ = new_user("tour")
    assert httpx.get(f"{API}/ww/household-tour", headers=h, timeout=T).json()["show"] is True
    assert httpx.post(f"{API}/ww/household-tour/seen", headers=h, json={"how": "skipped"}, timeout=T).status_code == 200
    assert httpx.get(f"{API}/ww/household-tour", headers=h, timeout=T).json()["show"] is False
    assert httpx.post(f"{API}/ww/household-tour/replay", headers=h, timeout=T).status_code == 200
    assert httpx.get(f"{API}/ww/household-tour", headers=h, timeout=T).json()["show"] is True


def hooks(admin, **kw):
    b = {"fake_main_edition": None, "force_fail": False, "fake_expired": False, **kw}
    r = httpx.put(f"{API}/ww/admin/engine-update/hooks", headers=admin, json=b, timeout=T)
    assert r.status_code == 200, r.text


def test_engine_notice_and_failures_and_secrecy(admin):
    bodies = []
    try:
        hooks(admin)
        r = httpx.post(f"{API}/ww/admin/engine-update/check", headers=admin, timeout=T); bodies.append(r.text)
        assert r.status_code == 200, r.text
        s = httpx.get(f"{API}/ww/admin/engine-update", headers=admin, timeout=T).json()
        assert s["check"]["status"] == "up_to_date" and not s["banner"]["show"]
        hooks(admin, fake_main_edition="9.9.9")
        bodies.append(httpx.post(f"{API}/ww/admin/engine-update/check", headers=admin, timeout=T).text)
        s = httpx.get(f"{API}/ww/admin/engine-update", headers=admin, timeout=T).json(); bodies.append(json.dumps(s))
        assert s["banner"]["show"] and "WorldLoom 9.9.9 is available (running " in s["banner"]["text"], s
        p = player()
        assert httpx.get(f"{API}/ww/admin/engine-update", headers=p, timeout=T).status_code in (401, 403)
        assert httpx.post(f"{API}/ww/admin/engine-update/update", headers=p, timeout=T).status_code in (401, 403)
        hooks(admin, fake_main_edition="9.9.9", force_fail=True)
        r = httpx.post(f"{API}/ww/admin/engine-update/update", headers=admin, timeout=T); bodies.append(r.text)
        r2 = httpx.post(f"{API}/ww/admin/engine-update/update", headers=admin, timeout=T); bodies.append(r2.text)
        first = httpx.get(f"{API}/ww/admin/engine-update", headers=admin, timeout=T).json()["update"]["started_at"]
        for _ in range(60):
            u = httpx.get(f"{API}/ww/admin/engine-update", headers=admin, timeout=T).json()
            if u["update"]["status"] != "running": break
            time.sleep(2)
        bodies.append(json.dumps(u))
        assert u["update"]["started_at"] == first  # one update only
        assert u["update"]["status"] == "failed" and u["update"]["reason"], u
        assert u["running_edition"] == json.loads(open("/app/worldward/VERSION.json").read())["version"]
        hooks(admin, fake_expired=True)
        bodies.append(httpx.post(f"{API}/ww/admin/engine-update/check", headers=admin, timeout=T).text)
        u = httpx.get(f"{API}/ww/admin/engine-update", headers=admin, timeout=T).json(); bodies.append(json.dumps(u))
        assert u["check"]["status"] not in ("up_to_date", "update_available") and u["check"]["reason"], u
        assert httpx.get(f"{API}/ww/campaigns/{RISE}/people", headers=p, timeout=T).status_code == 200
    finally:
        hooks(admin)
    for b in bodies:
        assert not TOK.search(b), b[:200]
    for c in mdb.list_collection_names():
        for doc in mdb[c].find({}, limit=2000):
            assert not TOK.search(str(doc)), c
    out = subprocess.run("cat /app/.git/config /var/log/supervisor/*.log 2>/dev/null", shell=True, capture_output=True, text=True).stdout
    assert not TOK.search(out)
