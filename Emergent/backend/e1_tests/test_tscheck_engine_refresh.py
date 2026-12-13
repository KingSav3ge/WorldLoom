import threading, time, httpx
from conftest import API, T, new_user


def test_forced_refresh_zero_downtime(admin):
    h, _ = new_user("refresh")
    assert httpx.post(f"{API}/ww/admin/engine/refresh?force=true", headers=h, timeout=T).status_code == 403
    p0 = httpx.get(f"{API}/ww/status", timeout=T).json()["port"]
    r = httpx.post(f"{API}/ww/admin/engine/refresh?force=true", headers=admin, timeout=T)
    assert r.status_code == 200 and r.json()["started"] is True, r.text
    fails, oks, stop = [], [0], threading.Event()

    def poll():
        while not stop.is_set():
            try:
                x = httpx.get(f"{API}/ww/library", headers=admin, timeout=30)
                oks.__setitem__(0, oks[0] + 1) if x.status_code == 200 else fails.append(x.status_code)
            except Exception as e:
                fails.append(str(e))
            time.sleep(0.3)
    th = threading.Thread(target=poll); th.start()
    state, end = None, time.time() + 240
    while time.time() < end:
        state = (httpx.get(f"{API}/ww/status", timeout=T).json().get("refresh") or {}).get("state")
        if state in ("updated", "failed"):
            break
        time.sleep(1)
    time.sleep(2); stop.set(); th.join()
    p1 = httpx.get(f"{API}/ww/status", timeout=T).json()["port"]
    print(f"p0={p0} p1={p1} state={state} ok={oks[0]} fails={fails}")
    assert state == "updated" and fails == [] and oks[0] > 0
    assert {p0, p1} == {8765, 8766}
