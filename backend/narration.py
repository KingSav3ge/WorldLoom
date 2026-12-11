"""Alpha narration (A4-G08): budgeted, grounded and fail-safe restyling of committed engine text.

The engine result is always the record. Narration is optional presentation: it is capped per user and day,
stops for everyone at the daily spend limit, is discarded when the grounding check finds an invented fact,
and falls back to the engine text when the provider fails. Nothing here ever blocks or re-runs an action.
"""
import asyncio
import json
import logging
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

import auth
from billing_rules import plan_active
from db import db, now_iso

logger = logging.getLogger("irgs.narration")

router = APIRouter(prefix="/api/admin/narration")

LIMIT_NOTICE = "Daily narration limit reached; showing the recorded result."
UNAVAILABLE_NOTICE = "Narration unavailable; the result stands as recorded."
WITHHELD_NOTICE = "Narration withheld: it did not match the recorded result. The result stands as recorded."
NOTICES = {"limited": LIMIT_NOTICE, "unavailable": UNAVAILABLE_NOTICE, "withheld": WITHHELD_NOTICE}
PLAN_ITEM = "sub-elevenlabs-narration"
NARRATOR = ("openai", "gpt-5.6-terra")
CHECKER = ("anthropic", "claude-haiku-5-5")  # the cheap grounding model (phase 3: fewer false withholds than gpt-5.4-mini)
TIMEOUT_SECONDS = 45
SETTINGS_KEY = "narration_settings"
DEFAULTS = {"free_daily_cap": 20, "plan_daily_cap": 200, "daily_spend_limit_usd": 5.0,
            # Admin-only test hooks: they change presentation only, never an engine action.
            "test_force_provider_failure": False, "test_force_limit": False, "test_narration_override": ""}
SERVED = ("narrated", "withheld")  # outcomes that used a narration (they count toward the cap)

NARRATE_SYSTEM = (
    "You restyle a game engine's committed result into 1-2 short paragraphs of second-person prose. "
    "The ENGINE RESULT is the only truth. Do not add events, people, objects, places, numbers, outcomes, feelings of "
    "others, consent, transfers, injuries, time, or any consequence not stated in it. Do not suggest what happens next. "
    "Keep every stated fact, including elapsed time and quantities. Status lines (hunger, fatigue, work done, debts, "
    "deadlines) are facts: keep them, but say them as a storyteller would, not as counters: convert seconds and minutes "
    "into hours and minutes (14400 of 43200 seconds worked = four of twelve hours; 60 of 240 work minutes since rest = "
    "one of your four hours before you must rest; due in 1370 minutes = due in about 23 hours). "
    "Write flowing prose, not a list. Plain prose, no markdown, no headings.")
CHECK_SYSTEM = (
    "You check a narration of a game engine's committed result against its SOURCE (the result, the scene and the "
    "player's attempt). Your only job: find NEW facts the narration adds. Flag a person, name, object, place, event, "
    "action, result, consequence or claim about the future that the SOURCE does not contain. "
    "Never flag: numbers or time spans (a separate exact check verifies them, including unit conversions and roundings "
    "such as \"an hour\" for 1 hour or \"half a day\" for 12 hours); restating the engine's status lines in plain words "
    "(hunger, fatigue, work done since rest and the limit before rest, project progress, residents, shelter places or "
    "shortage, debts and due times); paraphrase; second person; neutral description of what the SOURCE already contains. "
    "When in doubt about a paraphrase, it is supported. "
    'Respond with STRICT JSON only: {"grounded": true|false, "invented": ["short phrase", ...]}.')


class ProviderFailure(Exception):
    pass


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


# ---------------------------------------------------------------- settings
async def get_settings() -> dict:
    doc = await db.app_settings.find_one({"key": SETTINGS_KEY}, {"_id": 0, "value": 1}) or {}
    return {**DEFAULTS, **(doc.get("value") or {})}


class SettingsIn(BaseModel):
    free_daily_cap: Optional[int] = Field(None, ge=0, le=100000)
    plan_daily_cap: Optional[int] = Field(None, ge=0, le=100000)
    daily_spend_limit_usd: Optional[float] = Field(None, ge=0, le=10000)
    test_force_provider_failure: Optional[bool] = None
    test_force_limit: Optional[bool] = None
    test_narration_override: Optional[str] = Field(None, max_length=4000)


def _admin(user: dict):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admins only")


@router.get("/settings")
async def read_settings(user: dict = Depends(auth.get_current_user)):
    _admin(user)
    return await get_settings()


@router.put("/settings")
async def write_settings(body: SettingsIn, user: dict = Depends(auth.get_current_user)):
    _admin(user)
    patch = body.model_dump(exclude_none=True)
    value = {**(await get_settings()), **patch}
    await db.app_settings.update_one({"key": SETTINGS_KEY}, {"$set": {"value": value, "updated_at": now_iso(),
                                                                      "updated_by": user["user_id"]}}, upsert=True)
    return value


# ---------------------------------------------------------------- usage and budget
def _cost(provider: str, model: str, tokens_in: int, tokens_out: int) -> Optional[float]:
    import litellm
    price = litellm.model_cost.get(model) or litellm.model_cost.get(f"{provider}/{model}")
    if not price:
        return None
    return round(tokens_in * price.get("input_cost_per_token", 0) + tokens_out * price.get("output_cost_per_token", 0), 8)


async def spend_today() -> float:
    rows = await db.narration_calls.aggregate([{"$match": {"day": today()}},
                                               {"$group": {"_id": None, "usd": {"$sum": "$cost_usd"}}}]).to_list(1)
    return round(rows[0]["usd"], 6) if rows else 0.0


async def used_today(user_id: str) -> int:
    return await db.narration_events.count_documents({"day": today(), "user_id": user_id, "status": {"$in": list(SERVED)}})


async def _on_plan(user_id: str) -> bool:
    ents = await db.entitlements.find({"user_id": user_id, "item_id": PLAN_ITEM}, {"_id": 0}).to_list(20)
    return any(plan_active(e) for e in ents)


async def budget(user: dict) -> dict:
    s = await get_settings()
    plan = await _on_plan(user["user_id"])
    cap = s["plan_daily_cap"] if plan else s["free_daily_cap"]
    used, spent = await used_today(user["user_id"]), await spend_today()
    reason = ("test hook" if s["test_force_limit"] else "user cap" if used >= cap
              else "spend limit" if spent >= s["daily_spend_limit_usd"] else None)
    return {"tier": "narrator_plan" if plan else "free", "cap": cap, "used": used, "spend_usd": spent,
            "spend_limit_usd": s["daily_spend_limit_usd"], "limited": reason is not None, "reason": reason}


async def call_model(purpose: str, provider: str, model: str, system: str, prompt: str, ctx: dict,
                     hooks: Optional[dict] = None) -> str:
    """One model call, always logged with provider, model, tokens and cost. Raises ProviderFailure."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    hooks = hooks or {}
    entry = {"call_id": uuid.uuid4().hex, "day": today(), "created_at": now_iso(), "purpose": purpose,
             "provider": provider, "model": model, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
             "user_id": ctx.get("user_id"), "campaign_id": ctx.get("campaign_id"), "request_id": ctx.get("request_id")}
    started = time.monotonic()
    text, outcome = "", "ok"
    try:
        if hooks.get("test_force_provider_failure"):
            raise ProviderFailure("test hook: forced provider failure")
        if hooks.get("test_narration_override"):
            entry.update(provider="test-hook", model="override")
            text = hooks["test_narration_override"]
        else:
            chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"{purpose}-{entry['call_id'][:8]}",
                           system_message=system).with_model(provider, model)
            resp = await asyncio.wait_for(chat.send_message_with_tools(UserMessage(text=prompt)), TIMEOUT_SECONDS)
            text = (resp.content or "").strip()
            entry.update(input_tokens=resp.usage.input_tokens, output_tokens=resp.usage.output_tokens)
            cost = _cost(provider, model, resp.usage.input_tokens, resp.usage.output_tokens)
            entry.update(cost_usd=cost or 0.0, cost_known=cost is not None)
            if resp.finish_reason == "content_filter" or not text or re.match(r"^(I'm sorry|I can(no|')t|Sorry)", text):
                outcome = "refused"
    except asyncio.TimeoutError:
        outcome = "timeout"
    except ProviderFailure as e:
        outcome, entry["error"] = "test_failure", str(e)
    except Exception as e:
        outcome, entry["error"] = "error", str(e)[:300]
    entry.update(outcome=outcome, latency_ms=int((time.monotonic() - started) * 1000))
    await db.narration_calls.insert_one(entry)
    if outcome != "ok":
        logger.warning(f"narration {purpose} call {outcome}: {entry.get('error', '')}")
        raise ProviderFailure(outcome)
    return text


# ---------------------------------------------------------------- grounding check
SMALL = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
         "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
         "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"hundred": 100, "thousand": 1000}
SPECIAL = {"dozen": 12, "twice": 2, "pair": 2, "couple": 2, "half": 0.5}
COMMON_CAPS = {"I", "You", "Your", "Yours", "Yourself", "The", "A", "An", "It", "Its", "He", "She", "They", "We", "His",
               "Her", "Their", "Our", "My", "Me", "This", "That", "These", "Those", "There", "Here", "Now", "Then",
               "When", "While", "As", "At", "In", "On", "By", "For", "With", "Without", "From", "To", "Of", "And",
               "But", "Or", "So", "No", "Not", "Nothing", "Still", "Only", "All", "Each", "Every", "One", "None",
               "After", "Before", "Once", "Yet", "Steward"}


def _word_value(run: list) -> Optional[float]:
    total, current = 0, 0
    for w in run:
        if w in SMALL:
            current += SMALL[w]
        elif w == "hundred":
            current = (current or 1) * 100
        elif w == "thousand":
            total, current = total + (current or 1) * 1000, 0
    return float(total + current)


def _numbers(text: str) -> set:
    found = set()
    for m in re.finditer(r"\d+(?:[.,]\d+)*", text):
        try:
            found.add(float(m.group().replace(",", "")))
        except ValueError:
            pass
    run = []
    for w in re.findall(r"[a-z]+|[^a-z\s-]", text.lower()) + [""]:  # punctuation ends a run
        if w in SMALL or w in SCALES or (w == "and" and run):
            run.append(w)
            continue
        while run and run[-1] == "and":
            run.pop()
        if run and run != ["one"]:  # a lone "one" is usually "no one" or "one of", not a quantity
            found.add(_word_value(run))
        run = []
        if w in SPECIAL:
            found.add(float(SPECIAL[w]))
    return found


def _derived(nums: set) -> set:
    """Engine counts seconds and minutes; a narration may say the same span in larger units."""
    out = set(nums)
    for n in nums:
        for div in (60, 3600, 86400, 1440, 24):
            x = n / div
            if (x * 4).is_integer():  # quarter spans: "half a day" for 12 hours or 43200 seconds, "half an hour" for 30 minutes
                out.add(x)
            if n >= div:  # rounded and whole spans ("about 23 hours" for 1370 minutes), plus the remainder
                out.update({float(round(x)), float(int(n // div)), round(x * 2) / 2, n % div})
        if n >= 3600:
            out.add((n % 3600) // 60)
        if n > 0 and n * 2 in nums:
            out.add(n)
    return out | {1.0}


def rule_check(narration: str, sources: list) -> list:
    """Deterministic part of the grounding check: numbers and proper names must come from the sources."""
    src = " ".join(s for s in sources if s)
    reasons = []
    known = _derived(_numbers(src))
    for n in sorted(_numbers(narration) - known):
        reasons.append(f"number {n:g} is not in the engine text")
    words = {w.lower() for w in re.findall(r"[A-Za-z’']+", src)}
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", narration):
        tokens = re.findall(r"[A-Za-z’']+", sentence)
        for t in tokens[1:]:
            base = re.sub(r"[’']s$", "", t)
            if base[:1].isupper() and base not in COMMON_CAPS and base.lower() not in words:
                reasons.append(f"name '{base}' is not in the engine text")
    if re.search(r"(^|\n)\s*(#|\*|-\s)|\*\*", narration):
        reasons.append("uses markdown formatting")
    return sorted(set(reasons))


async def ground(narration: str, engine_text: str, scene: str, declaration: str, ctx: dict, purpose="grounding") -> dict:
    """Rules first (free), then the cheap model. Any doubt fails closed."""
    rules = rule_check(narration, [engine_text, scene, declaration])
    if rules:
        return {"grounded": False, "rule_reasons": rules, "model_invented": [], "checked_by": "rules"}
    prompt = (f"SOURCE\nScene:\n{scene}\n\nPlayer attempt: {declaration[:800]}\n\nEngine result:\n{engine_text[:3000]}"
              f"\n\nNARRATION\n{narration[:3000]}")
    try:
        raw = await call_model(purpose, *CHECKER, CHECK_SYSTEM, prompt, ctx)
        data = parse_json(raw)
        invented = [str(x)[:200] for x in data.get("invented") or []]
        ok = bool(data.get("grounded")) and not invented
    except (ProviderFailure, ValueError, AttributeError) as e:
        return {"grounded": False, "rule_reasons": [], "model_invented": [], "checked_by": "unavailable", "error": str(e)}
    return {"grounded": ok, "rule_reasons": [], "model_invented": invented, "checked_by": "rules+model"}


def parse_json(raw: str) -> dict:
    """The first JSON object in a model reply (models sometimes wrap it in prose or fences)."""
    m = re.search(r"\{.*\}", raw or "", re.S)
    if not m:
        raise ValueError("no JSON object in the reply")
    return json.loads(m.group())


def narrate_prompt(scene: str, declaration: str, engine_text: str) -> str:
    return f"CONTEXT:\n{scene}\n\nPLAYER ATTEMPT: {declaration[:800]}\n\nENGINE RESULT:\n{engine_text[:3000]}"


# ---------------------------------------------------------------- the narration flow
_user_locks: dict = {}


async def _event(user: dict, doc: dict, status: str, extra: Optional[dict] = None):
    await db.narration_events.insert_one({"day": today(), "created_at": now_iso(), "user_id": user["user_id"],
                                          "campaign_id": doc["campaign_id"], "request_id": doc["request_id"],
                                          "status": status, **(extra or {})})
    update = {"narration_status": status, "narration_notice": NOTICES.get(status), "narration_at": now_iso()}
    await db.ww_results.update_one({"campaign_id": doc["campaign_id"], "request_id": doc["request_id"]}, {"$set": update})
    return {"request_id": doc["request_id"], "status": status, "narration": None, "notice": NOTICES.get(status)}


async def narrate(user: dict, doc: dict, scene: str) -> dict:
    """Narrate one stored engine result. Never calls the engine; a retry re-narrates the same stored text."""
    if doc.get("narration"):
        return {"request_id": doc["request_id"], "status": "narrated", "narration": doc["narration"], "notice": None}
    async with _user_locks.setdefault(user["user_id"], asyncio.Lock()):
        b = await budget(user)
        if b["limited"]:
            return await _event(user, doc, "limited", {"reason": b["reason"]})
        hooks = await get_settings()
        ctx = {"user_id": user["user_id"], "campaign_id": doc["campaign_id"], "request_id": doc["request_id"]}
        declaration = doc.get("declaration") or ""
        try:
            text = await call_model("narrate", *NARRATOR, NARRATE_SYSTEM, narrate_prompt(scene, declaration, doc["text"]), ctx, hooks)
        except ProviderFailure as e:
            return await _event(user, doc, "unavailable", {"reason": str(e)})
        verdict = await ground(text, doc["text"], scene, declaration, ctx)
        if verdict["checked_by"] == "unavailable":
            return await _event(user, doc, "unavailable", {"reason": "grounding check unavailable"})
        if not verdict["grounded"]:
            await db.narration_grounding_failures.insert_one({
                **ctx, "day": today(), "created_at": now_iso(), "narration": text, "engine_text": doc["text"],
                "scene": scene, "declaration": declaration, **verdict})
            logger.warning(f"narration withheld for {doc['request_id']}: {verdict['rule_reasons'] or verdict['model_invented']}")
            return await _event(user, doc, "withheld", {"reason": "grounding"})
        await db.ww_results.update_one({"campaign_id": doc["campaign_id"], "request_id": doc["request_id"]},
                                       {"$set": {"narration": text}})
        out = await _event(user, doc, "narrated")
        return {**out, "narration": text, "notice": None}


# ---------------------------------------------------------------- admin views
@router.get("/usage")
async def usage(day: Optional[str] = None, user: dict = Depends(auth.get_current_user)):
    _admin(user)
    day = day or today()
    calls = await db.narration_calls.find({"day": day}, {"_id": 0}).sort("created_at", -1).to_list(200)
    per_user = await db.narration_events.aggregate([
        {"$match": {"day": day}}, {"$group": {"_id": {"user": "$user_id", "status": "$status"}, "n": {"$sum": 1}}}]).to_list(500)
    spent = await db.narration_calls.aggregate([{"$match": {"day": day}},
                                                {"$group": {"_id": None, "usd": {"$sum": "$cost_usd"}, "n": {"$sum": 1}}}]).to_list(1)
    return {"day": day, "spend_usd": round(spent[0]["usd"], 6) if spent else 0.0, "calls_total": spent[0]["n"] if spent else 0,
            "events": [{"user_id": r["_id"]["user"], "status": r["_id"]["status"], "count": r["n"]} for r in per_user],
            "calls": calls}


@router.get("/grounding-failures")
async def grounding_failures(user: dict = Depends(auth.get_current_user)):
    _admin(user)
    return await db.narration_grounding_failures.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)



_eval_tasks: set = set()


@router.post("/eval")
async def start_eval(user: dict = Depends(auth.get_current_user)):
    """Run the 30-case evaluation in the background; poll /eval/latest for the pass rate."""
    import narration_eval
    _admin(user)
    if any(not t.done() for t in _eval_tasks):
        return {"started": False, "detail": "An evaluation is already running"}
    run_id = uuid.uuid4().hex[:12]
    task = asyncio.create_task(narration_eval.run_eval(run_id, user["user_id"]))
    _eval_tasks.add(task)
    task.add_done_callback(_eval_tasks.discard)
    return {"started": True, "run_id": run_id, "total": len(narration_eval.load_cases())}


@router.get("/eval/latest")
async def latest_eval(user: dict = Depends(auth.get_current_user)):
    _admin(user)
    return await db.narration_eval_runs.find_one({}, {"_id": 0}, sort=[("started_at", -1)]) or {}
