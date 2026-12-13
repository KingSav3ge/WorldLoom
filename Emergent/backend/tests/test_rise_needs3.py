# Phase 2 Rise rise-needs-3 (REQ-24..32): the engine review lists the profile before creation, and a created game
# lists forage, accept_deal, decline_deal and oren_work, with Oren's offer and due time in the engine's own text.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rise3_helpers import act, caps, create, preview, register, text_of, view  # noqa: E402

LISTED = {"forage", "accept_deal", "decline_deal", "oren_work"}


def action_ids(v):
    return {(c.get("action") or {}).get("action_id") for c in caps(v)}


def test_rise_needs_3_review_create_and_listed_actions():
    h = register()
    pv = preview(h).json()
    needs = pv["needs_setup"]
    assert needs["id"] == "rise-needs-3" and needs["summary"] and needs["limits"]
    bad = preview(h, needs_profile="rise-needs-99")
    assert bad.status_code in (400, 422)  # the engine refuses an unknown profile; nothing is created
    cid, _ = create(h)
    v = view(h, cid)
    assert LISTED <= action_ids(v), action_ids(v)
    # Oren's offer comes from the engine after a shortfall: stores stay at the camp while the founder waits at the commons.
    for title in ("Walk to the clearing", "Establish your named camp", "Walk to the commons", "Rest", "Rest"):
        act(h, cid, v, title=title)
        v = view(h, cid)
    offer = [x["text"] for x in v["settlement"]["receipts"] if "Oren offers you" in x["text"]]
    assert offer, [x["text"] for x in v["settlement"]["receipts"][-4:]]
    res = act(h, cid, v, title="Accept Oren’s offer")
    assert res["status"].startswith("completed"), res
    v = view(h, cid)
    last = max(x["recorded_at"] for x in v["settlement"]["receipts"])
    latest = " ".join(x["text"] for x in v["settlement"]["receipts"] if x["recorded_at"] == last)
    assert "You owe Oren" in latest and "due in" in latest, latest
    assert LISTED <= action_ids(v)
    assert "Oren" in text_of(res)
