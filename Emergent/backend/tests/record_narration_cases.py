# Records real engine results for the narration evaluation set (tests/narration_cases/cases.json).
# Plays a rise-needs-3 game and three 1415 openings through /api/ww/*; the engine decides every outcome.
#   cd /app/backend/tests && REACT_APP_BACKEND_URL=... python record_narration_cases.py
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1]))
from rise3_helpers import API, T, act, caps, create, register, text_of, view  # noqa: E402
from test_worldward_engine import create_hyw  # noqa: E402
from worldward import _scene_text  # noqa: E402

OUT = Path(__file__).parent / "narration_cases" / "cases.json"
RISE = ["Walk to the clearing", "Establish your named camp", "Start building shelter yourself", "Let one hour pass",
        "Walk to the commons", "Rest", "Rest", "Accept Oren’s offer", "Walk to the clearing", "Feed your household",
        "Forage at the clearing", "Walk to the commons", "Work on Oren’s repair", "Let one hour pass",
        "Work on Oren’s repair", "Let one hour pass", "Inspect your surroundings", "Ask Elin for relief",
        "Discuss moving with Oren"]


def record(cases, game, h, cid, v, title):
    scene = _scene_text(v)
    res = act(h, cid, v, title=title)
    if res.get("status") == "refused":
        return view(h, cid)
    cases.append({"id": f"{game}-{len([c for c in cases if c['game'] == game]) + 1:02d}", "game": game,
                  "declaration": res.get("declaration") or res.get("intention") or title, "scene": scene,
                  "engine_text": text_of(res), "engine_status": res.get("status")})
    return view(h, cid)


def main():
    cases = []
    h = register()
    cid, _ = create(h)
    v = view(h, cid)
    for title in RISE:
        if len(cases) < 15:  # a balanced set: 15 Rise and 15 1415 results
            v = record(cases, "rise", h, cid, v, title)
    seen = set()
    for opening in ("quay-delivery-v1", "quay-contact-v1", "quay-contact-decision-v1", "quay-deadline-v1"):
        cid = create_hyw(h, opening=opening)
        v, taken = view(h, cid), set()
        for _ in range(6):  # a different listed action each turn, preferring ones not recorded yet
            listed = sorted((c for c in caps(v) if c["title"] not in taken),
                            key=lambda c: (c["title"] in seen, c["title"].startswith("Look")))
            if not listed or len(cases) >= 30:
                break
            taken.add(listed[0]["title"])
            seen.add(listed[0]["title"])
            v = record(cases, "1415", h, cid, v, listed[0]["title"])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"engine": requests.get(f"{API}/ww/status", timeout=T).json()["build"],
                               "note": "Recorded from the official engine through /api/ww/*; inputs to the narrator only.",
                               "cases": cases[:30]}, indent=1, ensure_ascii=False))
    print(len(cases), {g: sum(c["game"] == g for c in cases) for g in ("rise", "1415")})


if __name__ == "__main__":
    main()
