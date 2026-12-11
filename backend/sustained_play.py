"""Sustained-play journey (F-16, REQ-44..53): long play through /api/ww/* only, with a deterministic policy over the
engine-listed actions (no AI). Rise rise-needs-3 for 3 in-game days, a save/reload (Trash and restore through the
engine) and more play, then a 1415 start for 20 turns.

Assertions: no dead ends (every step, some listed action is accepted), stock conserved (engine-reported quantities
only), and the story feed identical after reload. Report: test_reports/sustained_play_<time>.json and
test_reports/sustained_play_latest.json.
    cd /app/backend && python sustained_play.py [--base http://127.0.0.1:8001/api] [--tamper]
"""
import argparse
import os
import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import dotenv_values

ENV_FILE = Path(__file__).resolve().parent / ".env"
REPORTS = Path(__file__).resolve().parents[1] / "test_reports"
LATEST = REPORTS / "sustained_play_latest.json"
DAY = 86400
T = 120
RISE_CHOICES = {"founder_name": "Journey Ada", "household_name": "Journey household", "settlement_name": "Fernhold",
                "region_name": "Greywater Reach", "date_label": "Spring, Year 1", "company": "solo", "permission": "held",
                "supplies": "basic", "needs_profile": "rise-needs-3", "template_id": "R00"}
HYW_OPENING = "quay-contact-decision-v1"
FALLBACK = ["wait_hour", "rest", "inspect"]


class Journey:
    def __init__(self, base: str, tamper: bool = False):
        self.base, self.tamper = base.rstrip("/"), tamper
        self.h, self.steps, self.assertions, self.milestones, self.findings = {}, [], {}, {}, {}
        self.started = time.monotonic()

    # ------------------------------------------------------------ API (only /api/auth for the player and /api/ww/*)
    def call(self, method, path, body=None):
        r = requests.request(method, f"{self.base}{path}", headers=self.h, json=body, timeout=T)
        return r.status_code, (r.json() if r.content else {})

    def ok(self, method, path, body=None):
        code, data = self.call(method, path, body)
        if code >= 300:
            raise RuntimeError(f"{method} {path} -> {code}: {data}")
        return data

    def register(self):
        email = f"journey-{uuid.uuid4().hex[:10]}@example.com"
        data = self.ok("POST", "/auth/register", {"email": email, "password": f"J-{uuid.uuid4().hex}", "name": "Sustained play"})
        self.h = {"Authorization": f"Bearer {data['token']}"}

    def view(self, cid):
        return self.ok("GET", f"/ww/campaigns/{cid}")["view"]

    @staticmethod
    def listed(v):
        return [c for c in v["intent_control"]["capabilities"] if c["operation_id"] != "record_player_action"]

    def attempt(self, cid, v, cap):
        """Prepare and execute one listed action. Returns (accepted, engine result or refusal text)."""
        rid = f"journey-{uuid.uuid4().hex[:16]}"
        body = {"actor": v["actor_id"], "revision": v["revision"], "view_token": v["intent_control"]["view_token"], "request_id": rid,
                "intention": cap.get("authored_intention") or cap["title"], "capability_id": cap["capability_id"]}
        code, prep = self.call("POST", f"/ww/campaigns/{cid}/engine/intent/prepare", body)
        if code >= 300:
            return False, str(prep.get("detail"))
        code, res = self.call("POST", f"/ww/campaigns/{cid}/engine/intent/execute",
                              {"actor": v["actor_id"], "request_id": prep["request_id"], "explicitly_accepted": True})
        if code >= 300:
            return False, str(res.get("detail"))
        return True, res

    # ------------------------------------------------------------ one step: the policy's first accepted listed action
    def step(self, game, cid, v, prefs):
        caps = self.listed(v)
        by_id = {(c.get("action") or {}).get("action_id") or c["title"]: c for c in caps}
        order = [p for p in dict.fromkeys(prefs + FALLBACK) if p in by_id] + [k for k in by_id if k not in prefs + FALLBACK]
        refused = []
        for key in order:
            accepted, res = self.attempt(cid, v, by_id[key])
            if accepted:
                text = (res.get("presentation") or {}).get("text") or (res.get("outcome") or {}).get("summary") or ""
                rec = {"n": len(self.steps) + 1, "game": game, "action": key, "title": by_id[key]["title"], "status": res.get("status"),
                       "engine_text": text, "listed": len(caps), "refused_first": refused, "request_id": res.get("request_id")}
                self.steps.append(rec)
                return rec
            refused.append({"action": key, "engine_text": res})
            if len(refused) >= 4 and key not in prefs:
                break
        rec = {"n": len(self.steps) + 1, "game": game, "action": None, "title": None, "status": "dead_end",
               "engine_text": refused[-1]["engine_text"] if refused else "no listed actions", "listed": len(caps), "refused_first": refused}
        self.steps.append(rec)
        return rec

    def fail(self, name, step, detail):
        a = self.assertions.setdefault(name, {"passed": True, "failures": []})
        a["passed"] = False
        if len(a["failures"]) < 20:
            a["failures"].append({"step": step and step["n"], "game": step and step["game"], "action": step and step["title"],
                                  "engine_text": step and step["engine_text"], "detail": detail})

    def finding(self, name, step, detail):
        """An engine issue the journey noticed. Reported for the engine, never patched in the app; not an assertion."""
        f = self.findings.setdefault(name, {"first": None, "count": 0})
        f["count"] += 1
        if f["first"] is None:
            f["first"] = {"step": step and step["n"], "game": step and step["game"], "action": step and step["title"],
                          "engine_text": step and step["engine_text"], "detail": detail}

    def check(self, name):
        self.assertions.setdefault(name, {"passed": True, "failures": []})

    # ------------------------------------------------------------ Rise rise-needs-3
    def rise(self):
        pv = self.ok("POST", "/ww/rise/preview", {"choices": RISE_CHOICES})
        model = pv["model"]
        cid = self.ok("POST", "/ww/rise/create", {"name": "Sustained play · Rise", "choices": pv["choices"], "review_digest": pv["review_digest"],
                                                   "request_id": f"journey-{uuid.uuid4().hex[:16]}", "creation_mode": "quick"})["campaign_id"]
        v = self.view(cid)
        ledger = Ledger(self, model)
        ledger.observe(None, v)
        for _ in range(400):
            if v["settlement"]["elapsed_seconds"] >= 3 * DAY and self._rise_done():
                break
            rec = self.step("rise", cid, v, self._rise_prefs(v))
            if rec["status"] == "dead_end":
                self.fail("no_dead_ends", rec, "every listed action was refused")
                break
            v = self.view(cid)
            self._rise_milestones(rec, v)
            ledger.observe(rec, v)
        self.check("no_dead_ends")
        self.rise_elapsed = v["settlement"]["elapsed_seconds"]
        for name in MILESTONES:
            if not self.milestones.get(name):
                self.fail("rise_milestones", None, f"{name} not reached in {self.rise_elapsed / 3600:.1f} in-game hours")
        self.check("rise_milestones")
        if self.rise_elapsed < 3 * DAY:
            self.fail("rise_three_days", None, f"only {self.rise_elapsed / 3600:.1f} in-game hours played")
        self.check("rise_three_days")
        v = self.reload("rise", cid, v, ledger)
        for _ in range(4):  # continue after the reload
            rec = self.step("rise", cid, v, self._rise_prefs(v))
            if rec["status"] == "dead_end":
                self.fail("no_dead_ends", rec, "every listed action was refused after reload")
                break
            v = self.view(cid)
            ledger.observe(rec, v)
        return cid

    def _status(self, v):
        rs = v["settlement"]["receipts"]
        last = max((x.get("recorded_at", -1) for x in rs), default=-1)
        return " ".join(x["text"] for x in rs if x.get("recorded_at", -1) == last)

    def _condition(self, v):
        m = re.search(re.escape(RISE_CHOICES["founder_name"]) + r": ([a-z ]+?) \(", self._status(v))
        return m.group(1) if m else ""

    def _rise_prefs(self, v):
        s, m, cond = v["settlement"], self.milestones, self._condition(v)
        status, loc = self._status(v), s["location"]
        hungry, tired = "hungry" in cond, "tired" in cond
        if tired:
            return ["rest"]
        if not m.get("camp_founded"):
            return ["found"] if loc == "clearing" else ["walk_clearing"]
        if not m.get("shelter_built"):
            if loc != "clearing":
                return ["walk_clearing"]
            active = any(p["kind"] == "shelter" and p["status"] == "active" for p in s["projects"])
            return (["feed_household"] if hungry else []) + (["wait_hour"] if active else ["build", "resume"])
        if not (m.get("relief_taken") and m.get("deal_accepted")):
            if loc != "commons":
                return ["walk_commons"]
            prefs = []
            if "Oren offers you" in status and not m.get("deal_accepted"):
                prefs.append("accept_deal")
            if hungry and not m.get("relief_taken"):
                prefs.append("request_relief")
            return prefs + ["wait_hour"]
        if hungry and not m.get("hunger_handled"):
            return ["feed_household"] if loc == "clearing" else ["walk_clearing"]
        if not m.get("foraged"):
            return ["forage"] if loc == "clearing" else ["walk_clearing"]
        if not m.get("deal_completed"):
            if hungry:
                return ["feed_household"] if loc == "clearing" else ["walk_clearing"]
            if loc != "commons":
                return ["walk_commons"]
            working = any(p["kind"] == "labour" and p["status"] == "active" for p in s["projects"])
            return ["wait_hour"] if working else ["oren_work", "wait_hour"]
        if "owe" in status and "upkeep" in status:  # the relief owed back as footpath upkeep
            return ["path_upkeep", "wait_hour"] if loc == "clearing" else ["walk_clearing"]
        if hungry:
            return ["feed_household", "forage"] if loc == "clearing" else ["walk_clearing"]
        return ["rest", "wait_hour"]

    def _rise_done(self):
        return all(self.milestones.get(k) for k in MILESTONES)

    def _rise_milestones(self, rec, v):
        m, a, text = self.milestones, rec["action"], rec["engine_text"]
        cond_before = getattr(self, "_cond", "")
        if a == "found":
            m.setdefault("camp_founded", rec["n"])
        if (v["settlement"].get("camp") or {}).get("shelter_places", 0) > 0:
            m.setdefault("shelter_built", rec["n"])
        if a == "feed_household" and "hungry" in cond_before:
            m.setdefault("hunger_handled", rec["n"])
        if a == "rest" and "tired" in cond_before:
            m.setdefault("fatigue_handled", rec["n"])
        if a == "request_relief" and "lends" in text:
            m.setdefault("relief_taken", rec["n"])
        if a == "forage" and "bring back" in text:
            m.setdefault("foraged", rec["n"])
        if a == "accept_deal" and "You accept" in text:
            m.setdefault("deal_accepted", rec["n"])
        if m.get("deal_accepted") and any("Oren thanks you" in x["text"] for x in v["settlement"]["receipts"]):
            m.setdefault("deal_completed", rec["n"])
        self._cond = self._condition(v)

    # ------------------------------------------------------------ save, reload, compare
    def feed(self, cid):
        v = self.view(cid)
        results = [{k: r.get(k) for k in ("request_id", "declaration", "text", "status", "elapsed")}
                   for r in self.ok("GET", f"/ww/campaigns/{cid}/results")]
        return {"revision": v["revision"], "results": results, "receipts": (v.get("settlement") or {}).get("receipts"),
                "opening": v.get("opening"), "chronicle": self.ok("GET", f"/ww/campaigns/{cid}/chronicle"),
                "inventory": v.get("inventory"), "settlement_inventory": (v.get("settlement") or {}).get("inventory")}

    def reload(self, game, cid, v, ledger=None):
        before = self.feed(cid)
        if self.tamper:  # test-only: corrupt the saved copy so the feed check must fail and name the step
            before["results"][-1] = {**before["results"][-1], "text": before["results"][-1]["text"] + " [tampered]"}
        self.ok("POST", f"/ww/campaigns/{cid}/trash")  # the engine unloads the save into its Trash
        self.ok("POST", f"/ww/campaigns/{cid}/restore")  # and loads it back
        after = self.feed(cid)
        self.check("feed_identical_after_reload")
        steps = {s.get("request_id"): s for s in self.steps}
        for key in ("revision", "receipts", "opening", "chronicle", "inventory", "settlement_inventory"):
            if before[key] != after[key]:
                self.fail("feed_identical_after_reload", self.steps[-1], f"{game}: {key} differs after reload")
        if len(before["results"]) != len(after["results"]):
            self.fail("feed_identical_after_reload", self.steps[-1], f"{game}: {len(before['results'])} feed entries before, {len(after['results'])} after")
        for b, a in zip(before["results"], after["results"]):
            if b != a:
                step = steps.get(b["request_id"]) or self.steps[-1]
                self.fail("feed_identical_after_reload", step, f"{game}: feed entry {b['request_id']} differs after reload")
        self.reloads = getattr(self, "reloads", []) + [{"game": game, "feed_entries": len(after["results"]), "revision": after["revision"]}]
        return self.view(cid)

    # ------------------------------------------------------------ 1415
    def hyw(self, turns=20):
        opts = self.ok("GET", "/ww/starts/hyw-1415/options")
        cid = self.ok("POST", "/ww/starts/hyw-1415/create", {
            "name": "Sustained play · 1415", "starting_scenario_id": opts.get("default_scenario_id") or "individual",
            "selection_digest": opts["selection_digest"], "creation_mode": "quick", "request_id": f"journey-{uuid.uuid4().hex[:16]}",
            "character": {"kind": "new", "name": "Journey Hal", "species": "human", "background": "", "opening_id": HYW_OPENING}})["campaign_id"]
        v, taken = self.view(cid), []
        stock = HywStock(self)
        stock.observe(None, v)
        for _ in range(turns):
            fresh = [(c.get("action") or {}).get("action_id") or c["title"] for c in self.listed(v)]
            prefs = [k for k in fresh if k not in taken] + [k for k in taken if k in fresh]  # new actions first
            rec = self.step("1415", cid, v, prefs)
            if rec["status"] == "dead_end":
                self.fail("no_dead_ends", rec, "every listed action was refused")
                break
            taken.append(rec["action"])
            v = self.view(cid)
            stock.observe(rec, v)
        self.hyw_turns = sum(s["game"] == "1415" and s["status"] != "dead_end" for s in self.steps)
        if self.hyw_turns < turns:
            self.fail("hyw_twenty_turns", self.steps[-1], f"only {self.hyw_turns} of {turns} turns completed")
        self.check("hyw_twenty_turns")
        self.reload("1415", cid, v)
        return cid


MILESTONES = ["camp_founded", "shelter_built", "hunger_handled", "fatigue_handled", "relief_taken", "foraged",
              "deal_accepted", "deal_completed"]


class Ledger:
    """Household stock checked against engine-reported quantities: the inventory, the review's model (grain per
    person, provision interval, shelter timber), elapsed time, and the quantities stated in result texts."""

    def __init__(self, j, model):
        self.j, self.model = j, model
        self.last, self.pending, self.seed, self.prev_elapsed, self.at_stores = None, {"grain": 0, "timber": 0}, None, 0, False
        self.free = 0
        j.check("stock_conserved")

    def observe(self, rec, v):
        s = v["settlement"]
        inv, elapsed = s.get("inventory"), s["elapsed_seconds"]
        every, gpp = self.model["provision_interval_seconds"], self.model["grain_per_person"]
        crossed = [b * every for b in range(self.prev_elapsed // every + 1, elapsed // every + 1)]
        if rec:
            text = rec["engine_text"]
            gained = sum(int(n) for n in re.findall(r"(?:lends|gives you) (\d+) grain portions", text))
            gained += sum(int(n) for n in re.findall(r"bring back (\d+) portion", text))
            self.pending["grain"] += gained
            self.free += gained
            eaten = re.search(r"([^.]+?) eat from the household stores", text)
            if eaten:
                n = len(eaten.group(1).split(", ")) * gpp
                self.pending["grain"] -= n
                self.free -= n
            if self.at_stores and inv is not None:  # provision at each boundary crossed while the founder stayed at the stores
                for _ in crossed:
                    delivered = min(max(0, self.free), gpp)
                    self.pending["grain"] -= delivered
                    self.free -= delivered
                prov = s.get("provision")
                if crossed and (not prov or prov.get("at") != crossed[-1]):
                    self.j.finding("rise_view_latest_provision", rec, f"provision boundary at {crossed[-1]} s was crossed at the stores, "
                                   f"but the view's latest provision is the one at {prov and prov.get('at')} s")
        self.prev_elapsed = elapsed
        self.at_stores = inv is not None
        if inv is None:
            return
        q = {i["material"]: i for i in inv}
        if rec:
            rec["stock"] = {"grain": q["grain"]["quantity"], "available_grain": q["grain"]["available"],
                            "timber": q["timber"]["quantity"], "provision": s.get("provision")}
        for i in inv:
            if i["quantity"] < 0 or i["available"] < 0 or i["available"] > i["quantity"]:
                self.j.fail("stock_conserved", rec, f"{i['material']}: quantity {i['quantity']}, available {i['available']}")
        if self.seed is None:
            self.seed = q["grain"]["protected_seed"]
        if q["grain"]["quantity"] < self.seed:
            self.j.fail("stock_conserved", rec, f"protected seed touched: grain {q['grain']['quantity']} < seed {self.seed}")
        if q.get("axe", {}).get("quantity") != 1:
            self.j.fail("stock_conserved", rec, f"axe quantity {q.get('axe', {}).get('quantity')}")
        shelter = (s.get("camp") or {}).get("shelter_places", 0) > 0
        if shelter and not getattr(self, "shelter_done", False):
            self.pending["timber"] -= self.model["shelter_timber"]  # the completed shelter consumed its reserved timber
            self.shelter_done = True
        if self.last is not None:
            for mat in ("grain", "timber"):
                want = self.last[mat] + self.pending[mat]
                if q[mat]["quantity"] != want:
                    self.j.fail("stock_conserved", rec, f"{mat}: engine reports {q[mat]['quantity']}, the engine-reported movements give {want}")
        self.last = {"grain": q["grain"]["quantity"], "timber": q["timber"]["quantity"]}
        self.free = q["grain"]["available"]
        self.pending = {"grain": 0, "timber": 0}


class HywStock:
    """1415 inventory: quantities stay non-negative and change only on a step whose engine text names the item."""

    def __init__(self, j):
        self.j, self.last = j, None
        j.check("stock_conserved")

    def observe(self, rec, v):
        now = {i.get("material") or i.get("item_id") or i.get("name"): i.get("quantity") for i in v.get("inventory") or []}
        for k, n in now.items():
            if n is not None and n < 0:
                self.j.fail("stock_conserved", rec, f"{k}: quantity {n}")
        if self.last is not None and rec:
            for k in set(now) | set(self.last):
                if now.get(k) != self.last.get(k):
                    words = [w for w in str(k).replace("_", " ").split() if len(w) > 3]
                    if not any(w.lower() in rec["engine_text"].lower() for w in words):
                        self.j.fail("stock_conserved", rec, f"{k}: {self.last.get(k)} -> {now.get(k)} without the engine text naming it")
        self.last = now


def run(base: str, tamper: bool = False, trigger: str = "script") -> dict:
    j = Journey(base, tamper)
    started = datetime.now(timezone.utc)
    error = None
    build = {}
    try:
        j.register()
        build = j.ok("GET", "/ww/status").get("build") or {}
        rise_cid = j.rise()
        hyw_cid = j.hyw()
    except Exception as e:  # a crash is a failed run, recorded with the last step
        error = f"{type(e).__name__}: {e}"
        j.fail("journey_completed", j.steps[-1] if j.steps else None, error)
        rise_cid = hyw_cid = None
    j.check("journey_completed")
    dead = sum(s["status"] == "dead_end" for s in j.steps)
    report = {
        "kind": "sustained_play", "trigger": trigger, "tampered": tamper,
        "started_at": started.isoformat(), "finished_at": datetime.now(timezone.utc).isoformat(),
        "runtime_minutes": round((time.monotonic() - j.started) / 60, 2),
        "engine": {"edition": build.get("edition"), "build": build},
        "passed": all(a["passed"] for a in j.assertions.values()),
        "assertions": j.assertions,
        "engine_findings": j.findings,
        "summary": {"steps": len(j.steps), "rise_steps": sum(s["game"] == "rise" for s in j.steps),
                    "rise_in_game_hours": round(getattr(j, "rise_elapsed", 0) / 3600, 2), "hyw_turns": getattr(j, "hyw_turns", 0),
                    "dead_ends": dead, "refused_attempts": sum(len(s["refused_first"]) for s in j.steps),
                    "milestones": {k: j.milestones.get(k) for k in MILESTONES}, "reloads": getattr(j, "reloads", []),
                    "campaigns": {"rise": rise_cid, "1415": hyw_cid}},
        "error": error,
        "steps": j.steps,
    }
    REPORTS.mkdir(exist_ok=True)
    name = f"sustained_play_{started.strftime('%Y%m%dT%H%M%SZ')}{'_tampered' if tamper else ''}.json"
    (REPORTS / name).write_text(json.dumps(report, indent=1, ensure_ascii=False))
    LATEST.write_text(json.dumps({**report, "report_file": name}, indent=1, ensure_ascii=False))
    report["report_file"] = name
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.environ.get("JOURNEY_API_URL") or dotenv_values(ENV_FILE).get("JOURNEY_API_URL"))
    ap.add_argument("--tamper", action="store_true", help="test only: corrupt the pre-reload copy so the feed check fails")
    args = ap.parse_args()
    rep = run(args.base, args.tamper)
    for k, a in rep["assertions"].items():
        print(("PASS " if a["passed"] else "FAIL ") + k, *[f"\n   step {f['step']} [{f['game']}] {f['action']}: {f['detail']} | engine: {str(f['engine_text'])[:160]}" for f in a["failures"]])
    for k, f in rep["engine_findings"].items():
        print(f"ENGINE FINDING {k} x{f['count']}: step {f['first']['step']} {f['first']['action']}: {f['first']['detail']}")
    print(json.dumps({k: v for k, v in rep["summary"].items() if k != "reloads"}, indent=1))
    print("report:", REPORTS / rep["report_file"], "| runtime", rep["runtime_minutes"], "min | passed:", rep["passed"])
