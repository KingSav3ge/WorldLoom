"""Kickstarter backers: the claim link, what each tier unlocks, and the admin tools (batch 4, parts C and D).

The engine is not involved: a saved game holds nothing about who owns it or what they pledged.
Rules that may change are values in REWARDS, not code. Claim codes are stored scrambled one-way and
never written to a log; the uploaded backer report is never kept.
"""
import asyncio
import csv
import hashlib
import io
import json
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone
from html import escape
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

import auth
import signtide
from db import db, new_id, now_iso

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

SOURCE = "kickstarter-stage-1"
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I/L
CODE_LENGTH = 20
RELAY = "privaterelay.appleid.com"

# One table of rewards (Ian, 11 and 16 December 2026). Each tier includes the ones below it.
TIERS = [
    {"code": "early_supporter", "name": "Early Supporter", "price_cad": 10, "limit": None,
     "adds": ["Playable demo", "Your name in the credits", "400 standard AI turns, once", "100 standard turns a month for a year"],
     "entitlements": {"demo": True, "credits": True, "turns_standard_once": 400, "turns_standard_monthly": 100, "monthly_for_months": 12}},
    {"code": "founding_player", "name": "Founding Player", "price_cad": 20, "limit": None,
     "adds": ["The full game at launch", "400 standard AI turns a month"],
     "entitlements": {"full_game": True, "turns_standard_monthly": 400, "monthly_for_months": None}},
    {"code": "alpha_access", "name": "Alpha Access", "price_cad": 45, "limit": None,
     "adds": ["Alpha builds to download", "1,200 standard and 30 premium turns a month for the first year after AI narration launches"],
     "entitlements": {"alpha_builds": True, "turns_standard_monthly": 1200, "turns_premium_monthly": 30, "monthly_for_months": 12, "after_year_standard_monthly": 400}},
    {"code": "storyteller", "name": "Storyteller", "price_cad": 90, "limit": 40, "adds": ["A personal story written for you"],
     "entitlements": {"personal_reward": "story"}},
    {"code": "living_legend", "name": "Living Legend", "price_cad": 200, "limit": 15, "adds": ["A named character in the world"],
     "entitlements": {"personal_reward": "named_character"}},
    {"code": "portrait_place", "name": "Portrait & Place", "price_cad": 400, "limit": 8, "adds": ["Your portrait and a place in the world"],
     "entitlements": {"personal_reward": "portrait_and_place"}},
]
TIER_CODES = [t["code"] for t in TIERS]
REWARDS = {"narration_launched_at": None, "standard_for_everyone_monthly": 400,
           "rollover_fractions": [0.5, 0.25, 0], "reset": "first day of each calendar month"}
PERSONAL_STATES = ["we_will_write", "in_progress", "done"]
FIELDS = ["backer_ref", "name", "email", "reward", "claim_email", "credits_name"]


def _hash(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()


def _norm_code(code: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (code or "").upper())


def new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def shown(code: str) -> str:
    return "-".join(code[i:i + 5] for i in range(0, len(code), 5))


def tier_summary(code: str) -> dict:
    """Everything a tier includes: its own additions plus every tier below it; monthly allowances replace, not add."""
    idx = TIER_CODES.index(code)
    ent, includes, personal = {}, [], []
    for t in TIERS[: idx + 1]:
        includes += t["adds"]
        for k, v in t["entitlements"].items():
            if k == "personal_reward":
                personal.append(v)
            else:
                ent[k] = v
    if code != "early_supporter":
        ent["monthly_for_months"] = 12 if ent.get("alpha_builds") else None
    ent["personal_rewards"] = personal
    return {"tier": code, "tier_name": TIERS[idx]["name"], "includes": includes, "entitlements": ent}


async def _event(kind: str, pledge_id: Optional[str], by: Optional[str], why: str = "", **extra):
    await db.claim_events.insert_one({"event_id": new_id("ev"), "kind": kind, "pledge_id": pledge_id, "by": by, "why": why,
                                      "at": now_iso(), **extra})


def _admin(user: dict = Depends(auth.get_current_user)) -> dict:
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admins only")
    return user


def _out(p: dict) -> dict:
    return {k: v for k, v in p.items() if k != "_id"}


# ---------------------------------------------------------------- C3: loading the backer report
def _read_csv(raw: bytes) -> tuple:
    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise HTTPException(status_code=400, detail="The file is empty")
    return rows[0], rows[1:]


GUESS = {"backer_ref": ["backer number", "backer id", "backer uid", "backer_id"], "name": ["backer name", "name"],
         "email": ["email", "backer email"], "reward": ["reward title", "reward", "reward tier"],
         "claim_email": ["claim email", "survey email", "account email"], "credits_name": ["credits name", "name in credits", "credit name"]}


def _guess(headers: list) -> dict:
    low = [h.strip().lower() for h in headers]
    out = {}
    for f, names in GUESS.items():
        for n in names:
            if n in low:
                out[f] = headers[low.index(n)]
                break
    return out


def _guess_tier(reward: str) -> Optional[str]:
    r = reward.lower()
    for t in sorted(TIERS, key=lambda t: -len(t["name"])):
        if t["name"].lower() in r or t["code"].replace("_", " ") in r:
            return t["code"]
    m = re.search(r"(\d+)", r.replace(",", ""))
    if m:
        for t in TIERS:
            if t["price_cad"] == int(m.group(1)):
                return t["code"]
    return None


def _parse(headers: list, rows: list, mapping: dict, reward_map: dict) -> dict:
    col = {f: headers.index(mapping[f]) for f in FIELDS if mapping.get(f) in headers}
    if "email" not in col or "reward" not in col:
        raise HTTPException(status_code=400, detail="Match at least the email and reward columns")
    good, unreadable, no_email, relay, unmapped = [], [], [], [], set()
    seen, dupes = {}, []
    for n, r in enumerate(rows, start=2):
        if not any(c.strip() for c in r):
            continue
        try:
            get = lambda f: (r[col[f]].strip() if f in col and col[f] < len(r) else "")  # noqa: E731
            email = (get("claim_email") or get("email")).lower()
            reward = get("reward")
            tier = reward_map.get(reward)
            row = {"line": n, "backer_ref": get("backer_ref") or None, "backer_name": get("name"), "pledge_email": email,
                   "reward": reward, "tier": tier, "credits_name": get("credits_name") or None}
        except Exception:
            unreadable.append(n)
            continue
        if not tier:
            unmapped.add(reward)
            continue
        if not email or "@" not in email:
            no_email.append(n)
            continue
        if email.endswith("@" + RELAY):
            relay.append(n)
            row["relay"] = True
        if email in seen:
            dupes.append(n)
        seen[email] = n
        good.append(row)
    return {"rows": good, "unreadable": unreadable, "no_email": no_email, "relay": relay, "duplicates": dupes, "unmapped": sorted(unmapped)}


def _key(row: dict) -> str:
    return f"{SOURCE}:{row['backer_ref']}" if row.get("backer_ref") else f"{SOURCE}:email:{row['pledge_email']}:{row['tier']}"


@router.post("/admin/backers/import/preview")
async def import_preview(file: UploadFile = File(...), mapping: str = Form("{}"), reward_map: str = Form("{}"), admin: dict = Depends(_admin)):
    headers, rows = _read_csv(await file.read())
    saved = await db.settings.find_one({"_id": "backer_import_mapping"}) or {}
    m = json.loads(mapping) or saved.get("mapping") or _guess(headers)
    rewards_seen = sorted({r[headers.index(m["reward"])].strip() for r in rows if m.get("reward") in headers and headers.index(m["reward"]) < len(r)} - {""})
    rmap = json.loads(reward_map) or {}
    saved_r = saved.get("reward_map") or {}
    rmap = {rw: rmap.get(rw) or saved_r.get(rw) or _guess_tier(rw) for rw in rewards_seen}
    parsed = _parse(headers, rows, m, rmap) if m.get("email") in headers and m.get("reward") in headers else None
    out = {"headers": headers, "fields": FIELDS, "mapping": m, "rewards": rewards_seen, "reward_map": rmap, "tiers": [{"code": t["code"], "name": t["name"], "limit": t["limit"]} for t in TIERS],
           "total_rows": len(rows)}
    if parsed:
        existing = {p["import_key"] async for p in db.pledges.find({"source": SOURCE}, {"import_key": 1})}
        new = [r for r in parsed["rows"] if _key(r) not in existing]
        counts = {t: sum(1 for r in parsed["rows"] if r["tier"] == t) for t in TIER_CODES}
        out["preview"] = {"counts": counts, "new": len(new), "already_loaded": len(parsed["rows"]) - len(new),
                          "no_email_lines": parsed["no_email"], "relay_lines": parsed["relay"], "duplicate_email_lines": parsed["duplicates"],
                          "unreadable_lines": parsed["unreadable"], "unmapped_rewards": parsed["unmapped"],
                          "over_limit": [t["code"] for t in TIERS if t["limit"] and counts[t["code"]] > t["limit"]]}
    return out


@router.post("/admin/backers/import")
async def import_backers(file: UploadFile = File(...), mapping: str = Form(...), reward_map: str = Form(...), admin: dict = Depends(_admin)):
    headers, rows = _read_csv(await file.read())
    m, rmap = json.loads(mapping), json.loads(reward_map)
    parsed = _parse(headers, rows, m, rmap)
    batch = new_id("import")
    added = 0
    for r in parsed["rows"]:
        k = _key(r)
        # Loading the same report twice changes nothing; a claimed pledge is never altered.
        res = await db.pledges.update_one({"import_key": k}, {"$setOnInsert": {
            "pledge_id": new_id("pledge"), "import_key": k, "source": SOURCE, "source_backer_ref": r["backer_ref"], "backer_name": r["backer_name"],
            "pledge_email": r["pledge_email"], "tier": r["tier"], "credits_name": r["credits_name"], "relay": bool(r.get("relay")),
            "state": "unclaimed", "claimed_by": None, "claimed_at": None, "imported_at": now_iso(), "import_batch": batch,
            "personal_status": "we_will_write" if tier_summary(r["tier"])["entitlements"]["personal_rewards"] else None,
            "last_sent_at": None, "send_status": None}}, upsert=True)
        if res.upserted_id:
            added += 1
    await db.settings.update_one({"_id": "backer_import_mapping"}, {"$set": {"mapping": m, "reward_map": rmap}}, upsert=True)
    await _event("load", None, admin["user_id"], f"{added} new of {len(parsed['rows'])} rows", batch=batch)
    return {"added": added, "rows": len(parsed["rows"]), "batch": batch}


async def import_rows(rows: list, by: str = "script") -> int:
    """Fallback for the manual import script: rows already matched to {backer_ref, backer_name, pledge_email, tier, credits_name}."""
    added = 0
    for r in rows:
        r = {**r, "pledge_email": (r.get("pledge_email") or "").strip().lower()}
        if r.get("tier") not in TIER_CODES or "@" not in r["pledge_email"]:
            continue
        k = _key(r)
        res = await db.pledges.update_one({"import_key": k}, {"$setOnInsert": {
            "pledge_id": new_id("pledge"), "import_key": k, "source": SOURCE, "source_backer_ref": r.get("backer_ref"), "backer_name": r.get("backer_name"),
            "pledge_email": r["pledge_email"], "tier": r["tier"], "credits_name": r.get("credits_name"), "relay": r["pledge_email"].endswith("@" + RELAY),
            "state": "unclaimed", "claimed_by": None, "claimed_at": None, "imported_at": now_iso(), "import_batch": "script",
            "personal_status": "we_will_write" if tier_summary(r["tier"])["entitlements"]["personal_rewards"] else None,
            "last_sent_at": None, "send_status": None}}, upsert=True)
        added += bool(res.upserted_id)
    await _event("load", None, by, f"script: {added} new of {len(rows)} rows")
    return added


# ---------------------------------------------------------------- C4: claim emails
async def _issue(pledge: dict, by: str, why: str) -> str:
    """Make a fresh code for a pledge and retire the old one. The clear code exists only in the email or admin reply."""
    code = new_code()
    now = now_iso()
    await db.claim_codes.update_many({"pledge_id": pledge["pledge_id"], "used_at": None, "superseded_by": None}, {"$set": {"superseded_by": _hash(code)[:16], "superseded_at": now}})
    await db.claim_codes.insert_one({"pledge_id": pledge["pledge_id"], "code_hash": _hash(code), "issued_at": now, "used_at": None, "superseded_by": None})
    await _event("issue", pledge["pledge_id"], by, why)
    return code


def _claim_email(pledge: dict, link: str, code: str, help_url: str) -> str:
    t = tier_summary(pledge["tier"])
    return signtide.emails._letter(pledge.get("backer_name") or "", [
        f"Thank you for backing WorldLoom on Kickstarter as a <b>{escape(t['tier_name'])}</b>.",
        "Use the button to attach your pledge to your S!gnT!de account (the same account for the web app, the phone app and the studio site).",
        f"If the button does not work, open the claim page and type this backer code: <b style=\"font-family:monospace\">{shown(code)}</b>",
        f"You can forward this email to the person who should own the pledge until it is claimed. Help: <a href=\"{escape(help_url)}\">{escape(help_url)}</a>"],
        "You received this because you backed WorldLoom.", button=("Claim my pledge", link))


async def _send_one(pledge: dict, origin: str, by: str, why: str) -> bool:
    code = await _issue(pledge, by, why)
    link = f"{origin}/claim#{code}"
    ok = await signtide._send(pledge["pledge_email"], "Claim your WorldLoom Kickstarter pledge", _claim_email(pledge, link, code, f"{origin}/claim/help"), "backer_claim")
    await db.pledges.update_one({"pledge_id": pledge["pledge_id"]}, {"$set": {"last_sent_at": now_iso(), "send_status": "sent" if ok else "failed"}})
    await _event("send" if ok else "bounce", pledge["pledge_id"], by, why)
    return ok


class SendIn(BaseModel):
    pledge_ids: Optional[list] = None
    tier: Optional[str] = None
    only_never_sent: bool = True
    dry_run: bool = True


async def _send_batch(pledges: list, origin: str, by: str):
    for p in pledges:
        await _send_one(p, origin, by, "batch send")
        await asyncio.sleep(signtide.emails.SEND_GAP_SECONDS)  # stay inside the mail service limits


@router.post("/admin/backers/send")
async def send_claims(body: SendIn, request: Request, tasks: BackgroundTasks, admin: dict = Depends(_admin)):
    q = {"state": "unclaimed"}
    if body.pledge_ids:
        q["pledge_id"] = {"$in": body.pledge_ids}
    if body.tier:
        q["tier"] = body.tier
    if body.only_never_sent and not body.pledge_ids:
        q["last_sent_at"] = None
    pledges = await db.pledges.find(q, {"_id": 0}).to_list(10000)
    if body.dry_run:
        return {"dry_run": True, "would_send": len(pledges), "recipients": [{"pledge_id": p["pledge_id"], "email": p["pledge_email"], "tier": p["tier"], "relay": p.get("relay")} for p in pledges[:500]]}
    tasks.add_task(_send_batch, pledges, signtide.account_origin(request), admin["user_id"])
    return {"dry_run": False, "sending": len(pledges)}


@router.post("/admin/backers/send-test")
async def send_test(request: Request, admin: dict = Depends(_admin)):
    sample = {"pledge_id": None, "backer_name": admin.get("name") or "Test", "tier": "alpha_access"}
    origin = signtide.account_origin(request)
    code = "TESTX" * 4  # not a real code: it never claims anything
    ok = await signtide._send(admin["email"], "[Test] Claim your WorldLoom Kickstarter pledge", _claim_email(sample, f"{origin}/claim#{code}", code, f"{origin}/claim/help"), "backer_claim_test")
    return {"sent": ok, "to": admin["email"]}


class ReissueIn(BaseModel):
    email: Optional[str] = None
    send: bool = True
    why: str = ""


@router.post("/admin/backers/{pledge_id}/reissue")
async def reissue(pledge_id: str, body: ReissueIn, request: Request, admin: dict = Depends(_admin)):
    p = await db.pledges.find_one({"pledge_id": pledge_id}, {"_id": 0})
    if not p:
        raise HTTPException(status_code=404, detail="No such pledge")
    if p["state"] == "claimed":
        raise HTTPException(status_code=400, detail="This pledge is claimed. Use Move to detach it first.")
    if body.email:
        e = body.email.strip().lower()
        await db.pledges.update_one({"pledge_id": pledge_id}, {"$set": {"pledge_email": e, "relay": e.endswith("@" + RELAY)}})
        await _event("email_corrected", pledge_id, admin["user_id"], body.why)
        p["pledge_email"] = e
    origin = signtide.account_origin(request)
    if body.send and not p.get("relay"):
        return {"sent": await _send_one(p, origin, admin["user_id"], body.why or "re-issue")}
    # Apple relay (or "copy only"): the admin copies the link to send by Kickstarter message. Shown once, never stored.
    code = await _issue(p, admin["user_id"], body.why or "re-issue for copying")
    return {"sent": False, "link": f"{origin}/claim#{code}", "code": shown(code)}


class MoveIn(BaseModel):
    why: str


async def release_pledges(user_id: str, reason: str, by: str = "system"):
    async for p in db.pledges.find({"claimed_by": user_id, "state": "claimed"}, {"_id": 0}):
        await db.pledges.update_one({"pledge_id": p["pledge_id"]}, {"$set": {"state": "unclaimed", "claimed_by": None, "claimed_at": None}})
        await _event("release", p["pledge_id"], by, reason)


@router.post("/admin/backers/{pledge_id}/move")
async def move(pledge_id: str, body: MoveIn, request: Request, admin: dict = Depends(_admin)):
    if not body.why.strip():
        raise HTTPException(status_code=400, detail="Give a reason")
    p = await db.pledges.find_one({"pledge_id": pledge_id}, {"_id": 0})
    if not p or p["state"] != "claimed":
        raise HTTPException(status_code=400, detail="Only a claimed pledge can be moved")
    await db.pledges.update_one({"pledge_id": pledge_id}, {"$set": {"state": "unclaimed", "claimed_by": None, "claimed_at": None}})
    await _event("move", pledge_id, admin["user_id"], body.why, from_account=p["claimed_by"])
    code = await _issue(p, admin["user_id"], "fresh code after move")
    return {"ok": True, "link": f"{signtide.account_origin(request)}/claim#{code}", "code": shown(code)}


class PersonalIn(BaseModel):
    status: str


@router.put("/admin/backers/{pledge_id}/personal")
async def set_personal(pledge_id: str, body: PersonalIn, admin: dict = Depends(_admin)):
    if body.status not in PERSONAL_STATES:
        raise HTTPException(status_code=400, detail="Unknown status")
    await db.pledges.update_one({"pledge_id": pledge_id}, {"$set": {"personal_status": body.status}})
    await _event("personal_status", pledge_id, admin["user_id"], body.status)
    return {"ok": True}


@router.get("/admin/backers")
async def list_backers(tier: Optional[str] = None, state: Optional[str] = None, q: Optional[str] = None, admin: dict = Depends(_admin)):
    f = {}
    if tier:
        f["tier"] = tier
    if state == "bounced":
        f["send_status"] = "failed"
    elif state == "not_claimed_after_send":
        f.update({"state": "unclaimed", "last_sent_at": {"$ne": None}})
    elif state:
        f["state"] = state
    if q:
        f["$or"] = [{"pledge_email": {"$regex": re.escape(q.lower())}}, {"backer_name": {"$regex": re.escape(q), "$options": "i"}}]
    rows = await db.pledges.find(f, {"_id": 0}).sort("imported_at", 1).to_list(5000)
    totals = {t: await db.pledges.count_documents({"tier": t}) for t in TIER_CODES}
    claimed = await db.pledges.count_documents({"state": "claimed"})
    return {"pledges": rows, "totals": totals, "claimed": claimed, "all": sum(totals.values()), "tiers": TIERS, "personal_states": PERSONAL_STATES}


@router.get("/admin/backers/credits.csv")
async def credits_csv(admin: dict = Depends(_admin)):
    rows = await db.pledges.find({"credits_name": {"$nin": [None, ""]}, "state": {"$ne": "revoked"}}, {"_id": 0}).to_list(10000)
    rows.sort(key=lambda p: (-TIER_CODES.index(p["tier"]), p["credits_name"].lower()))
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["tier", "credits_name", "claimed"])
    for p in rows:
        w.writerow([tier_summary(p["tier"])["tier_name"], p["credits_name"], p["state"] == "claimed"])
    return Response(out.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="worldloom-backer-credits.csv"'})


# ---------------------------------------------------------------- C5-C7: claiming
GENERIC = "That code can't be used. It may already be claimed, replaced by a newer email, or typed wrongly. See the claim help page."


async def _check_lock(user_id: str):
    lock = await db.rate_limits.find_one({"key": f"claim:{user_id}"}) or {}
    if lock.get("count", 0) >= 5 and lock.get("since", "") > (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat():
        raise HTTPException(status_code=429, detail="Too many wrong codes. Wait 15 minutes and try again.")
    return lock


async def _wrong(user_id: str, lock: dict):
    window = lock.get("since", "") > (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat()
    await db.rate_limits.update_one({"key": f"claim:{user_id}"}, {"$set": {"since": lock["since"] if window else now_iso(), "count": (lock.get("count", 0) + 1) if window else 1}}, upsert=True)


async def _live_code(code: str, user: dict) -> tuple:
    lock = await _check_lock(user["user_id"])
    c = await db.claim_codes.find_one({"code_hash": _hash(_norm_code(code)), "used_at": None, "superseded_by": None}, {"_id": 0})
    p = await db.pledges.find_one({"pledge_id": c["pledge_id"], "state": "unclaimed"}, {"_id": 0}) if c else None
    if not p:
        await _wrong(user["user_id"], lock)
        await _event("claim_refused", None, user["user_id"])
        raise HTTPException(status_code=400, detail=GENERIC)
    return c, p


class CodeIn(BaseModel):
    code: Optional[str] = None
    pledge_id: Optional[str] = None  # the "we found your pledge" path (same confirmed email)
    credits_name: Optional[str] = None
    credits_opt_out: bool = False


async def _by_email(pledge_id: str, user: dict) -> dict:
    p = await db.pledges.find_one({"pledge_id": pledge_id, "state": "unclaimed"}, {"_id": 0})
    if not p or not user.get("email_verified") or p["pledge_email"] != (user.get("email") or "").strip().lower():
        raise HTTPException(status_code=400, detail=GENERIC)
    return p


@router.post("/backers/claim/preview")
async def claim_preview(body: CodeIn, user: dict = Depends(auth.get_current_user)):
    p = await _by_email(body.pledge_id, user) if body.pledge_id else (await _live_code(body.code or "", user))[1]
    return {**tier_summary(p["tier"]), "credits_name": p.get("credits_name") or p.get("backer_name"), "email_verified": user["email_verified"]}


@router.post("/backers/claim")
async def claim(body: CodeIn, user: dict = Depends(auth.get_current_user)):
    if not user["email_verified"]:
        raise HTTPException(status_code=403, detail="Confirm your email address first. We sent you a link; you can ask for a new one on your account page.")
    if body.pledge_id:
        p = await _by_email(body.pledge_id, user)
        code_q = None
    else:
        c, p = await _live_code(body.code or "", user)
        # One transaction-like step: only the first press marks the code used.
        res = await db.claim_codes.update_one({"code_hash": c["code_hash"], "used_at": None, "superseded_by": None}, {"$set": {"used_at": now_iso()}})
        if not res.modified_count:
            raise HTTPException(status_code=400, detail=GENERIC)
        code_q = c["code_hash"]
    credits = None if body.credits_opt_out else ((body.credits_name or "").strip()[:80] or p.get("credits_name") or p.get("backer_name"))
    res = await db.pledges.update_one({"pledge_id": p["pledge_id"], "state": "unclaimed"},
                                      {"$set": {"state": "claimed", "claimed_by": user["user_id"], "claimed_at": now_iso(), "credits_name": credits}})
    if not res.modified_count:
        raise HTTPException(status_code=400, detail=GENERIC)
    if not code_q:
        await db.claim_codes.update_many({"pledge_id": p["pledge_id"], "used_at": None}, {"$set": {"used_at": now_iso()}})
    await _event("claim", p["pledge_id"], user["user_id"], "code" if code_q else "same email")
    return await rewards(user)


class CreditsIn(BaseModel):
    credits_name: Optional[str] = None
    opt_out: bool = False


@router.put("/account/rewards/credits")
async def set_credits(body: CreditsIn, user: dict = Depends(auth.get_current_user)):
    name = None if body.opt_out else (body.credits_name or "").strip()[:80] or None
    await db.pledges.update_many({"claimed_by": user["user_id"], "state": "claimed"}, {"$set": {"credits_name": name}})
    return await rewards(user)


class ResendIn(BaseModel):
    email: str


RESEND_REPLY = {"ok": True, "message": "If that email has a pledge, we have sent the link to it."}


@router.post("/backers/resend")
async def resend(body: ResendIn, request: Request, tasks: BackgroundTasks):
    email = (body.email or "").strip().lower()
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
    for key, limit in ((f"resend:{_hash(email)}", 3), (f"resend-ip:{_hash(ip)}", 10)):
        rl = await db.rate_limits.find_one({"key": key}) or {}
        if rl.get("count", 0) >= limit and rl.get("since", "") > (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat():
            return RESEND_REPLY
        await db.rate_limits.update_one({"key": key}, {"$set": signtide._next_window(rl)}, upsert=True)
    origin = signtide.account_origin(request)
    for p in await db.pledges.find({"pledge_email": email, "state": "unclaimed"}, {"_id": 0}).to_list(10):
        tasks.add_task(_send_one, p, origin, "resend form", "resend my link")
    return RESEND_REPLY


# ---------------------------------------------------------------- D: rewards on the account
def _next_month_start() -> str:
    n = datetime.now(timezone.utc)
    return (datetime(n.year + (n.month == 12), n.month % 12 + 1, 1, tzinfo=timezone.utc)).date().isoformat()


async def rewards(user: dict) -> dict:
    pledges = await db.pledges.find({"claimed_by": user["user_id"], "state": "claimed"}, {"_id": 0}).to_list(20)
    best = max(pledges, key=lambda p: TIER_CODES.index(p["tier"]), default=None)
    found = None
    if not pledges and user.get("email_verified"):
        f = await db.pledges.find_one({"pledge_email": (user.get("email") or "").lower(), "state": "unclaimed"}, {"_id": 0})
        if f:
            found = {"pledge_id": f["pledge_id"], **tier_summary(f["tier"])}
    summary = tier_summary(best["tier"]) if best else None
    ent = summary["entitlements"] if summary else {}
    launched = REWARDS["narration_launched_at"]
    starts = launched or "when AI narration launches"
    monthly = ent.get("turns_standard_monthly") or REWARDS["standard_for_everyone_monthly"]
    out = {
        "pledges": [{"pledge_id": p["pledge_id"], "tier": p["tier"], "tier_name": tier_summary(p["tier"])["tier_name"], "claimed_at": p["claimed_at"],
                     "credits_name": p.get("credits_name"), "personal_status": p.get("personal_status")} for p in pledges],
        "tier": summary,
        "turns": {"standard": {"monthly": monthly, "left": None if not launched else monthly, "resets_on": _next_month_start(), "once": ent.get("turns_standard_once", 0)},
                  "premium": {"monthly": ent.get("turns_premium_monthly", 0), "left": None if not launched else ent.get("turns_premium_monthly", 0)},
                  "packs": {"standard": 0, "premium": 0}, "starts": starts,
                  "note": "Turns refill on the first day of each month. With no turns left, the game carries on with plain commands."},
        "alpha": {"available": bool(ent.get("alpha_builds")), "edition": None, "download": None,
                  "note": "The Alpha installer is released once Link this computer is ready. Windows may warn about an unsigned installer."} if ent.get("alpha_builds") else None,
        "personal_rewards": [{"kind": k, "status": best.get("personal_status") or "we_will_write"} for k in ent.get("personal_rewards", [])] if best else [],
        "credits_name": best.get("credits_name") if best else None,
        "found_pledge": found,
    }
    return out


@router.get("/account/rewards")
async def get_rewards(user: dict = Depends(auth.get_current_user)):
    return await rewards(user)


async def ensure_indexes():
    await db.pledges.create_index("import_key", unique=True)
    await db.pledges.create_index("pledge_email")
    await db.claim_codes.create_index("code_hash", unique=True)
