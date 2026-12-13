"""People tab (F-40): everyone this player's character has met or heard from, built only from engine records in
this player's own campaign: setup introductions and received testimony (communication_control.received_sources),
communication results the app stored (speaker, recipient, utterance), Rise receipt `lines` speakers and household
members from the engine's household sheet. Text is the engine's, word for word. No template, hidden truth or AI.
"""
from fastapi import APIRouter, Depends

import auth
from db import db
from worldward import _owned, host

router = APIRouter(prefix="/api/ww")

NOTE = "WorldLoom shows only what your character has seen or been told."
RELATIONSHIP = "Not recorded yet"
HOW = {"introduction": "Introduced themselves", "testimony": "Told you something", "receipt_line": "Spoke to you",
       "receipt_mention": "Named in a record", "communication": "Spoke to you", "you_said": "You spoke to them",
       "household": "Your household"}
LAST = float("inf")


def _names(view: dict) -> dict:
    s = view.get("settlement") or {}
    sheet = s.get("household") or {}
    names = {m["id"]: m.get("name") for m in sheet.get("members") or [] if m.get("id")}
    for d in (sheet.get("ledger") or {}).get("debts") or []:
        if d.get("to") and d.get("to_name"):
            names.setdefault(d["to"], d["to_name"])
    for r in s.get("receipts") or []:
        for line in r.get("lines") or []:
            if line.get("speaker") and line.get("speaker_name"):
                names.setdefault(line["speaker"], line["speaker_name"])
    for a in view.get("known_actors") or []:
        names.setdefault(a["id"], a.get("name"))
    return names


def collect(view: dict, results: list) -> list:
    me = {a["id"] for a in view.get("controlled_actors") or []} | {view.get("actor_id")}
    seq = {a.get("request_id"): a.get("recorded_sequence") for a in view.get("completed_actions") or []}
    found: dict = {}

    def add(pid, kind, text, said, sequence=None, at_seconds=None, at_start=False, source=None, order=""):
        if not pid or pid in me:
            return
        found.setdefault(pid, []).append({"kind": kind, "text": text, "said": said, "sequence": sequence,
                                          "at_seconds": at_seconds, "at_start": at_start, "source": source, "_order": order})

    for rec in ((view.get("communication_control") or {}).get("received_sources") or {}).get("records") or []:
        setup = str(rec.get("record_id", "")).startswith("setup:")
        add(rec.get("originator"), "introduction" if setup else "testimony", rec.get("text"), True,
            rec.get("received_at"), None, setup, rec.get("record_id"))
    for r in (view.get("settlement") or {}).get("receipts") or []:
        for line in r.get("lines") or []:
            reported = line.get("kind") == "reported"
            add(line.get("speaker"), "receipt_line" if reported else "receipt_mention", line.get("text"), reported,
                r.get("recorded_at"), r.get("elapsed_seconds"), False, "receipt")
    heard = {(pid, e["text"]) for pid, es in found.items() for e in es if e["kind"] in ("introduction", "testimony")}
    for d in results:
        if not d.get("utterance"):
            continue
        at = (d.get("elapsed") or {}).get("seconds") if isinstance(d.get("elapsed"), dict) else None
        sequence = seq.get(d["request_id"])
        if d.get("speaker") in me:
            add(d.get("recipient"), "you_said", d["utterance"], False, sequence, at, False, d["request_id"], d.get("created_at", ""))
        elif (d.get("speaker"), d["utterance"]) not in heard:
            add(d.get("speaker"), "communication", d["utterance"], True, sequence, at, False, d["request_id"], d.get("created_at", ""))
    members = [m.get("id") for m in ((view.get("settlement") or {}).get("household") or {}).get("members") or [] if m.get("id")]
    for mid in members:  # household members from the engine's sheet, the player's own character included; no lines invented
        if not found.get(mid):
            found[mid] = [{"kind": "household", "text": None, "said": False, "sequence": None, "at_seconds": None,
                           "at_start": True, "source": "household sheet", "_order": ""}]

    names = _names(view)
    people = []
    for pid, entries in found.items():
        entries.sort(key=lambda e: (e["sequence"] if e["sequence"] is not None else LAST, e["_order"]))
        for e in entries:
            e.pop("_order")
        first = entries[0]
        people.append({"id": pid, "name": names.get(pid), "relationship": RELATIONSHIP, "household": pid in members, "you": pid in me,
                       "first_met": {"how": HOW[first["kind"]], "at_start": first["at_start"], "at_seconds": first["at_seconds"],
                                     "sequence": first["sequence"]},
                       "line_count": sum(1 for e in entries if e["said"]), "entries": entries})
    people.sort(key=lambda p: (not p["you"], not p["household"], p["first_met"]["sequence"] if p["first_met"]["sequence"] is not None else LAST, p["id"]))
    return people


@router.get("/campaigns/{cid}/people")
async def campaign_people(cid: str, user: dict = Depends(auth.get_current_user)):
    meta = await _owned(cid, user)  # 404 for any campaign this player does not own
    if meta["status"] == "trashed":
        return {"note": NOTE, "people": []}
    view = await host(f"playthrough/{cid}")
    results = await db.ww_results.find({"campaign_id": cid, "user_id": user["user_id"]}, {"_id": 0}).sort("created_at", 1).to_list(2000)
    return {"note": NOTE, "people": collect(view, results)}
