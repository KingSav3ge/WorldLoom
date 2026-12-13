"""Guided first day in Rise (F-22): a checklist, a tip for the next step and a highlight on a matching action.

Steps tick only from the engine's committed view and recorded results. The highlight is an action the engine lists
right now, or nothing; the guide never invents an action. Shown only in the player's first Rise game (or the one
opened after "Replay guide"); the state lives on the account (users.guide).
"""
import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

import auth
from db import db, now_iso
from worldward import _owned, host

router = APIRouter(prefix="/api/ww")

STEPS = [("camp", "Found your camp"), ("shelter", "Build shelter"), ("food", "Get food")]
# Food the engine records as gained: foraging, Elin's relief, or Oren's grain (the sustained-play journey's patterns).
FOOD_GAINED = re.compile(r"bring back \d+ portion|lends (?:you )?\d+ grain portions|gives you \d+ grain portions")
TIPS = {
    ("camp", "walk_clearing"): "Your camp goes in the clearing. Walk there first.",
    ("camp", "found"): "You are in the clearing. Establish your named camp here.",
    ("shelter", "walk_clearing"): "Your shelter is built at the camp. Walk back to the clearing.",
    ("shelter", "build"): "Start building a shelter so your household has somewhere to sleep.",
    ("shelter", "wait_hour"): "The shelter work is under way. Let time pass until the engine reports it complete.",
    ("food", "walk_clearing"): "Food grows at the edge of the clearing. Walk there to forage.",
    ("food", "forage"): "Forage at the clearing to bring food back to your stores.",
}


def progress(view: dict, texts: list) -> dict:
    """Which steps the engine's records show done."""
    camp = (view.get("settlement") or {}).get("camp")
    return {"camp": bool(camp), "shelter": int((camp or {}).get("shelter_places") or 0) > 0,
            "food": any(FOOD_GAINED.search(t or "") for t in texts)}


def next_step(view: dict, done: dict) -> Optional[dict]:
    """The first unticked step, its tip, and the engine-listed action to highlight (or None)."""
    sid = next((k for k, _ in STEPS if not done[k]), None)
    if not sid:
        return None
    s = view.get("settlement") or {}
    at_clearing = s.get("location") == "clearing"
    if not at_clearing:
        want = "walk_clearing"
    elif sid == "camp":
        want = "found"
    elif sid == "shelter":
        active = any(p.get("kind") == "shelter" and p.get("status") == "active" for p in s.get("projects") or [])
        want = "wait_hour" if active else "build"
    else:
        want = "forage"
    listed = {(c.get("action") or {}).get("action_id"): c["capability_id"]
              for c in (view.get("intent_control") or {}).get("capabilities") or [] if c.get("operation_id") != "record_player_action"}
    if sid == "shelter" and want == "build" and "build" not in listed and "resume" in listed:
        want = "resume"
    return {"id": sid, "label": dict(STEPS)[sid], "tip": TIPS.get((sid, want), TIPS.get((sid, "build"), "")),
            "highlight": want if want in listed else None, "highlight_capability_id": listed.get(want)}


async def _state(user_id: str) -> dict:
    return (await db.users.find_one({"user_id": user_id}, {"_id": 0, "guide": 1}) or {}).get("guide") or {}


async def _set(user_id: str, **fields):
    await db.users.update_one({"user_id": user_id}, {"$set": {f"guide.{k}": v for k, v in {**fields, "updated_at": now_iso()}.items()}})


HIDDEN = {"show": False}


@router.get("/campaigns/{cid}/guide")
async def campaign_guide(cid: str, user: dict = Depends(auth.get_current_user)):
    meta = await _owned(cid, user)
    if meta.get("kind") != "rise" or meta["status"] == "trashed":
        return HIDDEN
    g = await _state(user["user_id"])
    if g.get("status") in ("skipped", "complete"):
        return HIDDEN
    bound = g.get("campaign_id")
    if not bound:
        if g.get("replay"):
            bound = cid
        else:
            first = await db.ww_campaigns.find({"user_id": user["user_id"], "kind": "rise"}, {"_id": 0, "campaign_id": 1}) \
                .sort("created_at", 1).limit(1).to_list(1)
            bound = first[0]["campaign_id"] if first else cid
        await _set(user["user_id"], campaign_id=bound, status="active", replay=False)
    if bound != cid:
        return HIDDEN
    view = await host(f"playthrough/{cid}")
    texts = [d.get("text") for d in await db.ww_results.find({"campaign_id": cid}, {"_id": 0, "text": 1}).to_list(2000)]
    done = progress(view, texts)
    steps = [{"id": k, "label": label, "done": done[k]} for k, label in STEPS]
    nxt = next_step(view, done)
    if nxt is None:
        await _set(user["user_id"], status="complete", completed_at=now_iso())
        return {"show": True, "complete": True, "steps": steps, "next": None}
    return {"show": True, "complete": False, "steps": steps, "next": nxt}


@router.get("/guide")
async def guide_state(user: dict = Depends(auth.get_current_user)):
    g = await _state(user["user_id"])
    return {"status": g.get("status") or "not_started", "campaign_id": g.get("campaign_id"), "replay": bool(g.get("replay"))}


@router.post("/guide/skip")
async def skip(user: dict = Depends(auth.get_current_user)):
    await _set(user["user_id"], status="skipped", skipped_at=now_iso())
    return await guide_state(user)


@router.post("/guide/replay")
async def replay(user: dict = Depends(auth.get_current_user)):
    """Show the guide again in the next Rise game opened (or the current one), from its first unticked step."""
    await _set(user["user_id"], status="active", campaign_id=None, replay=True)
    return await guide_state(user)


# ---------------------------------------------------------------- Household tour (F-42), state on users.household_tour
class TourSeenIn(BaseModel):
    how: Literal["skipped", "finished"]


async def _tour(user_id: str) -> dict:
    t = (await db.users.find_one({"user_id": user_id}, {"_id": 0, "household_tour": 1}) or {}).get("household_tour") or {}
    seen = t.get("status") == "seen"
    return {"show": not seen, "status": "seen" if seen else "not_seen", "how": t.get("how"), "seen_at": t.get("seen_at")}


@router.get("/household-tour")
async def household_tour(user: dict = Depends(auth.get_current_user)):
    return await _tour(user["user_id"])


@router.post("/household-tour/seen")
async def household_tour_seen(body: TourSeenIn, user: dict = Depends(auth.get_current_user)):
    """Skip or finishing step 3: never start again on any campaign or device."""
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"household_tour": {"status": "seen", "how": body.how, "seen_at": now_iso()}}})
    return await _tour(user["user_id"])


@router.post("/household-tour/replay")
async def household_tour_replay(user: dict = Depends(auth.get_current_user)):
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"household_tour": {"status": "replay", "replay_at": now_iso()}}})
    return await _tour(user["user_id"])
