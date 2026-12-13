# Save compatibility across an engine refresh (Q-32): `make` plays Rise + 1415 games and records their feeds;
# after the refresh, `check` reopens them, compares the feeds and takes one more action in each.
import json
import sys
from pathlib import Path

import requests
from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sustained_play import Journey, RISE_CHOICES, HYW_OPENING  # noqa: E402

ENV = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
OUT = Path("/app/test_reports/save_compat.json")
EMAIL, PASSWORD = "player.test@worldloom.app", "Passw0rd!"


def journey():
    j = Journey(ENV["JOURNEY_API_URL"])
    r = requests.post(f"{j.base}/auth/login", json={"email": EMAIL, "password": PASSWORD}, timeout=60)
    if r.status_code != 200:
        r = requests.post(f"{j.base}/auth/register", json={"email": EMAIL, "password": PASSWORD, "name": "Test Player"}, timeout=60)
    r.raise_for_status()
    j.h = {"Authorization": f"Bearer {r.json()['token']}"}
    return j


def edition(j):
    return (j.ok("GET", "/ww/status").get("build") or {})


def make():
    j = journey()
    pv = j.ok("POST", "/ww/rise/preview", {"choices": RISE_CHOICES})
    rise = j.ok("POST", "/ww/rise/create", {"name": "Save check · Rise", "choices": pv["choices"], "review_digest": pv["review_digest"],
                                           "request_id": "savecheck-rise-1", "creation_mode": "quick"})["campaign_id"]
    v = j.view(rise)
    for _ in range(40):
        if v["settlement"]["elapsed_seconds"] > 30 * 3600:
            break
        j.step("rise", rise, v, j._rise_prefs(v))
        v = j.view(rise)
    opts = j.ok("GET", "/ww/starts/hyw-1415/options")
    hyw = j.ok("POST", "/ww/starts/hyw-1415/create", {
        "name": "Save check · 1415", "starting_scenario_id": opts.get("default_scenario_id") or "individual",
        "selection_digest": opts["selection_digest"], "creation_mode": "quick", "request_id": "savecheck-hyw-1",
        "character": {"kind": "new", "name": "Save Hal", "species": "human", "background": "", "opening_id": HYW_OPENING}})["campaign_id"]
    v = j.view(hyw)
    for _ in range(3):
        j.step("1415", hyw, v, [])
        v = j.view(hyw)
    OUT.write_text(json.dumps({"build": edition(j), "rise": rise, "hyw": hyw, "feeds": {rise: j.feed(rise), hyw: j.feed(hyw)}}, indent=1))
    print("made", rise, hyw, "on", edition(j))


def check():
    j = journey()
    saved = json.loads(OUT.read_text())
    report = {"made_on": saved["build"], "checked_on": edition(j), "games": {}}
    for game, cid in (("rise", saved["rise"]), ("1415", saved["hyw"])):
        after = j.feed(cid)
        before = saved["feeds"][cid]
        same = {k: before[k] == after[k] for k in before}
        v = j.view(cid)
        rec = j.step(game, cid, v, j._rise_prefs(v) if game == "rise" else [])
        report["games"][game] = {"campaign_id": cid, "identical": same, "next_action": rec["title"], "status": rec["status"]}
    report["passed"] = all(all(g["identical"].values()) and g["status"] != "dead_end" for g in report["games"].values())
    OUT.with_name("save_compat_after.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    {"make": make, "check": check}[sys.argv[1]]()
