# Iteration 17 (phase 1 journeys): JRN-8/9 share links 404 in Trash and return after restore (live + snapshot),
# JRN-10 store providers hidden / checkout 410, JRN-11 forced zero-downtime engine refresh flips port twice.
import threading
import time

import pytest
import requests

from test_worldward_engine import API, T, login, hdr, admin_login, create_hyw, view, prepare, execute
import uuid


@pytest.fixture(scope="module")
def admin():
    return hdr(login(*admin_login()))


@pytest.fixture(scope="module")
def player():
    email = f"test_it17_{uuid.uuid4().hex[:8]}@example.com"
    r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_it17"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    return hdr(r.json().get("token") or login(email, "Passw0rd!!"))


# ---- JRN-8/9: share link while in Trash
class TestShareTrash:
    def test_share_404_in_trash_then_same_link_after_restore(self, player):
        cid = create_hyw(player)
        v = view(player, cid)
        req = prepare(player, cid, v, title="Look around the quay")["request_id"]
        assert execute(player, cid, v, req).status_code == 200
        live = requests.post(f"{API}/ww/campaigns/{cid}/shares", headers=player, json={"mode": "live"}, timeout=T).json()["share_id"]
        snap = requests.post(f"{API}/ww/campaigns/{cid}/shares", headers=player, json={"mode": "snapshot"}, timeout=T).json()["share_id"]
        try:
            for s in (live, snap):
                b0 = requests.get(f"{API}/public/stories/{s}", timeout=T)
                assert b0.status_code == 200 and b0.json()["turns"] >= 1
                assert requests.get(f"{API}/s/{s}", timeout=T, allow_redirects=False).status_code == 200
            assert requests.post(f"{API}/ww/campaigns/{cid}/trash", headers=player, timeout=T).json()["status"] == "trashed"
            for s in (live, snap):
                r = requests.get(f"{API}/public/stories/{s}", timeout=T)
                assert r.status_code == 404, (s, r.text)
                assert requests.get(f"{API}/s/{s}", timeout=T, allow_redirects=False).status_code == 404
                assert requests.head(f"{API}/s/{s}", timeout=T, allow_redirects=False).status_code == 404
            assert requests.post(f"{API}/ww/campaigns/{cid}/restore", headers=player, timeout=T).json()["status"] == "active"
            for s in (live, snap):
                b = requests.get(f"{API}/public/stories/{s}", timeout=T)
                assert b.status_code == 200 and b.json()["turns"] >= 1
                assert requests.get(f"{API}/s/{s}", timeout=T, allow_redirects=False).status_code == 200
        finally:
            requests.post(f"{API}/ww/campaigns/{cid}/trash", headers=player, timeout=T)
            requests.delete(f"{API}/ww/campaigns/{cid}", headers=player, timeout=T)


# ---- JRN-10
class TestStoreRetired:
    def test_providers_hidden_and_checkout_410(self, player):
        d = requests.get(f"{API}/store/items", headers=player, timeout=T).json()
        assert d["providers"] == [] and d["stripe_configured"] is True
        before = requests.get(f"{API}/store/entitlements", headers=player, timeout=T).json()
        r = requests.post(f"{API}/store/checkout", headers=player, json={"item_id": d["items"][0]["id"], "provider": "paypal"}, timeout=T)
        assert r.status_code == 410 and "retired" in r.json()["detail"]
        assert requests.get(f"{API}/store/entitlements", headers=player, timeout=T).json() == before

    def test_refresh_admin_only(self, player):
        assert requests.post(f"{API}/ww/admin/engine/refresh?force=true", headers=player, timeout=T).status_code == 403


# ---- JRN-11: forced refresh x2, poll library every 0.5s
def _refresh_once(admin):
    p0 = requests.get(f"{API}/ww/status", timeout=T).json()["port"]
    r = requests.post(f"{API}/ww/admin/engine/refresh?force=true", headers=admin, timeout=T)
    assert r.status_code == 200 and r.json()["started"] is True, r.text
    fails, oks, ports, stop = [], [0], set(), threading.Event()

    def poll():
        while not stop.is_set():
            try:
                x = requests.get(f"{API}/ww/library", headers=admin, timeout=30)
                if x.status_code == 200:
                    oks[0] += 1
                else:
                    fails.append(x.status_code)
            except Exception as e:  # network error counts as failure
                fails.append(str(e))
            time.sleep(0.5)

    th = threading.Thread(target=poll)
    th.start()
    state, deadline = None, time.time() + 240
    while time.time() < deadline:
        s = requests.get(f"{API}/ww/status", timeout=T).json()
        ports.add(s["port"])
        state = (s.get("refresh") or {}).get("state")
        if state in ("updated", "failed"):
            break
        time.sleep(1)
    time.sleep(2)
    stop.set()
    th.join()
    p1 = requests.get(f"{API}/ww/status", timeout=T).json()["port"]
    print(f"refresh p0={p0} p1={p1} state={state} ok={oks[0]} fails={fails}")
    return p0, p1, state, fails, oks[0]


def test_forced_refresh_twice_zero_downtime(admin):
    p0, p1, state, fails, ok = _refresh_once(admin)
    assert state == "updated" and fails == [] and ok > 0
    assert {p0, p1} == {8765, 8766}
    q0, q1, state2, fails2, ok2 = _refresh_once(admin)
    assert state2 == "updated" and fails2 == [] and ok2 > 0
    assert q0 == p1 and q1 == p0
